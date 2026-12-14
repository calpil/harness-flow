#!/usr/bin/env python3
"""Validador normativo del núcleo compartido Go Serverless (pkg-*-core).

Verifica:
1. Pureza de `contracts/**`: solo Go estándar, sin net/http, chi, SDKs GCP/Firebase,
   SQL ni imports de `platform/` o `adapters/` (directo + transitivo vía `go list`).
2. Núcleo transversal no monolítico: prohíbe `function.go`, `internal/domain/` y
   `internal/application/` (la lógica de negocio pertenece a cada función `fn-*`).
3. Arquitectura 100% Firestore Native: cero drivers SQL/ORM en código de producción.
4. `firestore.rules` server-authoritative: si existe, rechaza `allow write: if true`
   o `allow read, write: if true`.
5. Tests deterministas: sin `time.Sleep(` ni pausas `<-time.After(` sueltas.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

FORBIDDEN_CONTRACT_IMPORTS = [
    "net/http",
    "github.com/go-chi/chi",
    "cloud.google.com/go",
    "firebase.google.com/go",
    "github.com/GoogleCloudPlatform/functions-framework-go",
    "github.com/cloudevents/sdk-go",
    "google.golang.org/api",
    "google.golang.org/grpc",
    "database/sql",
    "github.com/jackc/pgx",
    "github.com/jmoiron/sqlx",
    "gorm.io/gorm",
    "github.com/golang-jwt/jwt",
    "github.com/MicahParks/keyfunc",
]

FORBIDDEN_SQL_IMPORTS = [
    "database/sql",
    "github.com/jackc/pgx",
    "github.com/jmoiron/sqlx",
    "gorm.io/gorm",
]

DIRS_IGNORADOS = frozenset({"vendor", ".git", "node_modules"})
DIRS_APOYO_TESTS = frozenset({"testsupport", "testutil", "testhelpers"})
_NO_MEDIDO = "__transitivo_no_medido__"

IMPORT_BLOCK_RE = re.compile(r'^\s*import\s*\((.*?)\)', re.DOTALL | re.MULTILINE)
SINGLE_IMPORT_RE = re.compile(r'^\s*import\s+(?:[A-Za-z_]\w*\s+|[_.]\s+)?"([^"]+)"', re.MULTILINE)
SLEEP_RE = re.compile(r'\btime\.Sleep\s*\(')
PAUSA_AFTER_RE = re.compile(r'^\s*<-\s*time\.After\s*\(')
OPEN_WRITE_RE = re.compile(r'\ballow\s+(?:read\s*,\s*)?write\s*:\s*if\s+true\b')


def extract_imports(source: str) -> list[str]:
    imports: list[str] = []
    for match in IMPORT_BLOCK_RE.finditer(source):
        for line in match.group(1).splitlines():
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            m = re.search(r'"([^"]+)"', line)
            if m:
                imports.append(m.group(1))
    for match in SINGLE_IMPORT_RE.finditer(source):
        imports.append(match.group(1))
    return imports


def is_forbidden(imp: str, prohibidos: list[str] | None = None) -> bool:
    lista = prohibidos if prohibidos is not None else FORBIDDEN_CONTRACT_IMPORTS
    return any(imp == f or imp.startswith(f + "/") for f in lista)


def is_forbidden_transitive(dep: str) -> bool:
    if dep.startswith("database/sql/"):
        return False
    return is_forbidden(dep, FORBIDDEN_CONTRACT_IMPORTS)


def modulo_go(root_dir: Path) -> str | None:
    gomod = root_dir / "go.mod"
    if not gomod.is_file():
        return None
    m = re.search(r'^module\s+(\S+)', gomod.read_text(encoding="utf-8", errors="replace"), re.MULTILINE)
    return m.group(1) if m else None


def grafo_go_list(root_dir: Path) -> tuple[dict[str, tuple[list[str], set[str]]] | None, str]:
    go = shutil.which("go")
    if not go:
        return None, "sin toolchain Go en el PATH"
    try:
        r = subprocess.run(
            [go, "list", "-e", "-deps", "-f",
             '{{.ImportPath}}\t{{join .Imports " "}}\t{{join .Deps " "}}', "./contracts/..."],
            cwd=root_dir, capture_output=True, text=True, timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, f"go list no corrio: {exc}"
    if r.returncode != 0 or not r.stdout.strip():
        detalle = (r.stderr.strip().splitlines() or ["sin salida"])[0]
        return None, f"go list fallo: {detalle}"
    grafo: dict[str, tuple[list[str], set[str]]] = {}
    for linea in r.stdout.splitlines():
        partes = linea.split("\t")
        if len(partes) != 3:
            continue
        ruta, imps, deps = partes
        grafo[ruta] = (imps.split(), set(deps.split()))
    return grafo, ""


def check_transitivo(root_dir: Path, errors: list[str], warnings: list[str]) -> bool:
    modulo = modulo_go(root_dir)
    if not modulo:
        warnings.append("Sin go.mod con 'module': dependencias transitivas de contracts NO medidas")
        return False
    grafo, motivo = grafo_go_list(root_dir)
    if grafo is None:
        warnings.append(f"Dependencias transitivas de contracts NO medidas ({motivo})")
        return False
    for ruta in sorted(grafo):
        if not (ruta == modulo + "/contracts" or ruta.startswith(modulo + "/contracts/")):
            continue
        rel = ruta[len(modulo) + 1:]
        directos, _ = grafo[ruta]
        vistos: set[str] = set()
        for imp in directos:
            if is_forbidden(imp) or imp.startswith(modulo + "/platform") or imp.startswith(modulo + "/adapters"):
                continue
            _, deps_imp = grafo.get(imp, ([], set()))
            for dep in sorted(deps_imp):
                if dep in vistos:
                    continue
                if is_forbidden_transitive(dep):
                    vistos.add(dep)
                    errors.append(f"{rel}: contracts trae '{dep}' de forma transitiva (por '{imp}')")
                elif dep.startswith(modulo + "/platform") or dep.startswith(modulo + "/adapters"):
                    vistos.add(dep)
                    errors.append(f"{rel}: contracts depende transitivamente de '{dep}'")
    return True


def check_esperas(root_dir: Path, errors: list[str]) -> None:
    for go_file in sorted(root_dir.rglob("*.go")):
        rel = go_file.relative_to(root_dir)
        if any(p in DIRS_IGNORADOS or p.startswith(".") for p in rel.parts[:-1]):
            continue
        es_test = go_file.name.endswith("_test.go")
        es_apoyo = any(p in DIRS_APOYO_TESTS for p in rel.parts[:-1])
        if not (es_test or es_apoyo):
            continue
        try:
            lineas = go_file.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lineas, start=1):
            if line.strip().startswith("//"):
                continue
            if SLEEP_RE.search(line):
                errors.append(f"{rel}:{idx}: uso de time.Sleep prohibido en tests deterministas")
            elif PAUSA_AFTER_RE.search(line):
                errors.append(f"{rel}:{idx}: pausa '<-time.After(...)' suelta prohibida en tests deterministas")


def check_serverless_core_architecture(root_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    modulo = modulo_go(root_dir) or ""

    # 1. Núcleo no monolítico: sin function.go ni lógica de negocio de función
    if (root_dir / "function.go").is_file():
        errors.append("function.go prohibido en el núcleo compartido (solo pertenece a funciones fn-*)")
    for prohibido in ("internal/domain", "internal/application"):
        if (root_dir / prohibido).is_dir():
            errors.append(f"{prohibido}/ prohibido en el núcleo compartido (mantener core no monolítico)")

    # 2. Cero drivers SQL/ORM en código de producción
    for go_file in sorted(root_dir.rglob("*.go")):
        rel = go_file.relative_to(root_dir)
        if any(p in DIRS_IGNORADOS or p.startswith(".") for p in rel.parts[:-1]) or go_file.name.endswith("_test.go"):
            continue
        for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
            if is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                errors.append(f"{rel}: driver SQL/ORM prohibido en núcleo serverless ('{imp}')")

    # 3. firestore.rules server-authoritative
    rules_file = root_dir / "firestore.rules"
    if rules_file.is_file():
        for idx, line in enumerate(rules_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("//"):
                continue
            if OPEN_WRITE_RE.search(stripped):
                errors.append(f"firestore.rules:{idx}: escritura cliente abierta prohibida ('{stripped}')")

    # 4. Tests deterministas
    check_esperas(root_dir, errors)

    # 5. Pureza de contracts/
    contracts_dir = root_dir / "contracts"
    if not contracts_dir.is_dir():
        warnings.append("Directorio 'contracts/' ausente: pureza de contratos NO se midió.")
        return errors, warnings

    for go_file in sorted(contracts_dir.rglob("*.go")):
        if go_file.name.endswith("_test.go"):
            continue
        rel = go_file.relative_to(root_dir)
        for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
            if is_forbidden(imp) and not is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                errors.append(f"{rel}: import prohibido en contracts: '{imp}'")
            if modulo and (imp == modulo + "/platform" or imp.startswith(modulo + "/platform/")
                           or imp == modulo + "/adapters" or imp.startswith(modulo + "/adapters/")):
                errors.append(f"{rel}: contracts no puede importar platform ni adapters ('{imp}')")

    if not check_transitivo(root_dir, errors, warnings):
        warnings.append(_NO_MEDIDO)
    return errors, warnings


def main() -> None:
    ap = argparse.ArgumentParser(description="Valida arquitectura del núcleo compartido Go Serverless")
    ap.add_argument("--repo", default=".", help="Ruta del repositorio a inspeccionar")
    args = ap.parse_args()

    repo_path = Path(args.repo).resolve()
    if not repo_path.is_dir():
        print(f"[ARCH-ERROR] Directorio de repositorio inexistente: {repo_path}", file=sys.stderr)
        sys.exit(2)

    errors, warnings = check_serverless_core_architecture(repo_path)
    sin_transitivo = _NO_MEDIDO in warnings
    warnings = [w for w in warnings if w != _NO_MEDIDO]

    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)

    if errors:
        print(f"[ARCH-ERROR] Se encontraron {len(errors)} infracciones en el núcleo serverless:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    if not (repo_path / "contracts").is_dir():
        print(f"[ARCH-OK] Núcleo serverless verificado en {repo_path.name}. Sin 'contracts/': pureza NO medida.")
        sys.exit(0)

    if sin_transitivo:
        print(f"[ARCH-OK] Núcleo serverless verificado en {repo_path.name}, salvo dependencias transitivas de "
              "contracts, que NO se midieron (ver aviso).")
        sys.exit(0)

    print(f"[ARCH-OK] Núcleo compartido Go Serverless verificado correctamente en {repo_path.name}.")
    sys.exit(0)


if __name__ == "__main__":
    main()
