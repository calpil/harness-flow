#!/usr/bin/env python3
"""Validador normativo de arquitectura Hexagonal Ligera para Cloud Run Functions Go (CALPIL).

Verifica:
1. Composition Root Gen 2: existencia de `function.go` registrando `functions.HTTP`
   o `functions.CloudEvent`.
2. Pureza del Dominio (`internal/domain/**`): solo Go estándar + `pkg-*-core/contracts`,
   sin transporte (net/http, chi, cloudevents), sin SDKs GCP/Firebase, sin SQL ni adapters
   (directo + transitivo vía `go list`).
3. Aislamiento de Aplicación (`internal/application/**`): sin imports de `internal/adapter`,
   sin transporte, SQL ni SDKs GCP/Firebase ni `pkg-*-core/{platform,adapters}`
   (directo + transitivo vía `go list`).
4. Arquitectura 100% Firestore Native: cero drivers SQL/ORM en código de producción.
5. Tests deterministas: sin `time.Sleep(` ni pausas `<-time.After(` sueltas.

Adopción progresiva: si `internal/` aún no existe, se emite advertencia explícita y el
verde informa que los límites de domain/application NO se midieron. Lo mismo aplica si el
toolchain Go no está disponible o `go list` falla para las dependencias transitivas.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

FORBIDDEN_CORE_IMPORTS = [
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
ENTRYPOINT_RE = re.compile(r'\bfunctions\.(HTTP|CloudEvent)\s*\(')
CORE_NON_CONTRACT_RE = re.compile(r'/pkg-[^/]+-core(?:\.git)?/(?:platform|adapters)(?:/|$)')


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
    lista = prohibidos if prohibidos is not None else FORBIDDEN_CORE_IMPORTS
    return any(imp == f or imp.startswith(f + "/") for f in lista)


def is_forbidden_transitive(dep: str) -> bool:
    if dep.startswith("database/sql/"):
        return False
    return is_forbidden(dep, FORBIDDEN_CORE_IMPORTS)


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
             '{{.ImportPath}}\t{{join .Imports " "}}\t{{join .Deps " "}}', "./internal/..."],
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
        warnings.append("Sin go.mod con 'module': dependencias transitivas de domain/application NO medidas")
        return False
    grafo, motivo = grafo_go_list(root_dir)
    if grafo is None:
        warnings.append(f"Dependencias transitivas de domain/application NO medidas ({motivo})")
        return False
    for ruta in sorted(grafo):
        if not ruta.startswith(modulo + "/"):
            continue
        rel = tuple(ruta[len(modulo) + 1:].split("/"))
        if len(rel) < 2 or rel[0] != "internal" or rel[1] not in ("domain", "application"):
            continue
        layer = rel[1]
        directos, _ = grafo[ruta]
        vistos: set[str] = set()
        for imp in directos:
            if is_forbidden(imp) or "/internal/adapter" in imp or CORE_NON_CONTRACT_RE.search(imp):
                continue
            _, deps_imp = grafo.get(imp, ([], set()))
            for dep in sorted(deps_imp):
                if dep in vistos:
                    continue
                if is_forbidden_transitive(dep):
                    vistos.add(dep)
                    errors.append(f"{'/'.join(rel)}: {layer} trae '{dep}' de forma transitiva (por '{imp}')")
                elif "/internal/adapter" in dep:
                    vistos.add(dep)
                    errors.append(f"{'/'.join(rel)}: {layer} depende transitivamente de adapter ('{dep}')")
                elif CORE_NON_CONTRACT_RE.search(dep):
                    vistos.add(dep)
                    errors.append(f"{'/'.join(rel)}: {layer} depende transitivamente de platform/adapters del core ('{dep}')")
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
                errors.append(f"{rel}:{idx}: uso de time.Sleep prohibido en tests deterministas "
                              "(usa sincronización, channels o reloj inyectable)")
            elif PAUSA_AFTER_RE.search(line):
                errors.append(f"{rel}:{idx}: pausa '<-time.After(...)' suelta prohibida en tests deterministas")


def check_fn_golang_architecture(root_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    fn_go = root_dir / "function.go"
    if not fn_go.is_file():
        errors.append("Composition Root ausente: falta 'function.go' (Cloud Run Function Gen 2)")
    else:
        content = fn_go.read_text(encoding="utf-8", errors="replace")
        if not ENTRYPOINT_RE.search(content):
            errors.append("function.go no registra functions.HTTP ni functions.CloudEvent")

    check_esperas(root_dir, errors)

    # Cero drivers SQL/ORM en código de producción (arquitectura 100% Firestore Native)
    for go_file in sorted(root_dir.rglob("*.go")):
        rel = go_file.relative_to(root_dir)
        if any(p in DIRS_IGNORADOS or p.startswith(".") for p in rel.parts[:-1]) or go_file.name.endswith("_test.go"):
            continue
        for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
            if is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                errors.append(f"{rel}: driver SQL/ORM prohibido en función serverless ('{imp}')")

    internal_dir = root_dir / "internal"
    if not internal_dir.is_dir():
        warnings.append("Directorio 'internal/' ausente (adopción progresiva): pureza de domain y "
                        "aislamiento de application NO se midieron.")
        return errors, warnings

    for layer in ("domain", "application"):
        layer_dir = internal_dir / layer
        if not layer_dir.is_dir():
            errors.append(f"capa obligatoria internal/{layer}/ ausente")
            continue
        for go_file in sorted(layer_dir.rglob("*.go")):
            if go_file.name.endswith("_test.go"):
                continue
            rel = go_file.relative_to(root_dir)
            for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
                if is_forbidden(imp):
                    if not is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                        errors.append(f"{rel}: import prohibido en {layer}: '{imp}'")
                if "/internal/adapter" in imp:
                    errors.append(f"{rel}: {layer} no puede importar adapter ('{imp}')")
                if layer == "domain" and "/internal/application" in imp:
                    errors.append(f"{rel}: domain no puede importar application ('{imp}')")
                if CORE_NON_CONTRACT_RE.search(imp):
                    errors.append(f"{rel}: {layer} no puede importar platform/adapters del core ('{imp}')")

    if not check_transitivo(root_dir, errors, warnings):
        warnings.append(_NO_MEDIDO)
    return errors, warnings


def main() -> None:
    ap = argparse.ArgumentParser(description="Valida arquitectura Hexagonal Ligera en Cloud Run Functions Go")
    ap.add_argument("--repo", default=".", help="Ruta del repositorio a inspeccionar")
    args = ap.parse_args()

    repo_path = Path(args.repo).resolve()
    if not repo_path.is_dir():
        print(f"[ARCH-ERROR] Directorio de repositorio inexistente: {repo_path}", file=sys.stderr)
        sys.exit(2)

    errors, warnings = check_fn_golang_architecture(repo_path)
    sin_transitivo = _NO_MEDIDO in warnings
    warnings = [w for w in warnings if w != _NO_MEDIDO]

    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)

    if errors:
        print(f"[ARCH-ERROR] Se encontraron {len(errors)} infracciones arquitectónicas:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        sys.exit(1)

    if not (repo_path / "internal").is_dir():
        print(f"[ARCH-OK] Composition root y tests deterministas verificados en {repo_path.name}. "
              "Sin 'internal/': límites de domain/application NO medidos.")
        sys.exit(0)

    if sin_transitivo:
        print(f"[ARCH-OK] Arquitectura Cloud Run Function Go verificada en {repo_path.name}, salvo dependencias "
              "transitivas de domain/application, que NO se midieron (ver aviso).")
        sys.exit(0)

    print(f"[ARCH-OK] Arquitectura Cloud Run Function Go verificada correctamente en {repo_path.name}.")
    sys.exit(0)


if __name__ == "__main__":
    main()
