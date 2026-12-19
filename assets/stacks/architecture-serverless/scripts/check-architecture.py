#!/usr/bin/env python3
"""Validador normativo de arquitectura Serverless Hexagonal Ligero Polyrepo (CALPIL).

Detecta automáticamente TODOS los núcleos compartidos (`services/pkg-*-core`) y todas las
funciones (`services/*fn-*`, el mismo patrón que la detección del stack, o cualquier módulo
de `services/` con `function.go`), verificando:
1. Pureza de `pkg-*-core/contracts/**`: Go puro sin net/http, chi, SQL ni SDKs GCP/Firebase
   (directo + transitivo vía `go list`).
2. Núcleo no monolítico: sin `function.go` ni `internal/{domain,application}` en `pkg-*-core`,
   y `firestore.rules` sin escritura abierta `allow write: if true`.
3. Pureza de `internal/domain/**` y aislamiento de `internal/application/**` en cada función
   (directo + transitivo vía `go list`).
4. Composition Root Gen 2: existencia de `function.go` registrando `functions.HTTP` o
   `functions.CloudEvent`.
5. Cero drivers SQL/ORM en código de producción Go (arquitectura 100% Firestore Native).
6. Pruebas deterministas: cero `time.Sleep(` ni pausas `<-time.After(` sueltas en tests Go.
"""
from __future__ import annotations

import argparse
import fnmatch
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

DIRS_IGNORADOS = frozenset({"vendor", ".git", "node_modules", ".terraform"})
DIRS_APOYO_TESTS = frozenset({"testsupport", "testutil", "testhelpers"})
_NO_MEDIDO = "__transitivo_no_medido__"

IMPORT_BLOCK_RE = re.compile(r'^\s*import\s*\((.*?)\)', re.DOTALL | re.MULTILINE)
SINGLE_IMPORT_RE = re.compile(r'^\s*import\s+(?:[A-Za-z_]\w*\s+|[_.]\s+)?"([^"]+)"', re.MULTILINE)
SLEEP_RE = re.compile(r'\btime\.Sleep\s*\(')
PAUSA_AFTER_RE = re.compile(r'^\s*<-\s*time\.After\s*\(')
ENTRYPOINT_RE = re.compile(r'\bfunctions\.(HTTP|CloudEvent)\s*\(')
MODULE_RE = re.compile(r'^module\s+(\S+)', re.MULTILINE)
CORE_NON_CONTRACT_RE = re.compile(r'/pkg-[^/]+-core(?:\.git)?/(?:platform|adapters)(?:/|$)')
OPEN_WRITE_RE = re.compile(r'\ballow\s+(?:read\s*,\s*)?write\s*:\s*if\s+true\b')
# El mismo patron que `detection.requires_any` y `layout.normalizado` del manifest.
FN_DIR_GLOB = "*fn-*"
CORE_DIR_GLOB = "pkg-*-core"


def es_funcion(carpeta: Path) -> bool:
    """Una función del workspace: `services/*fn-*`, o un módulo de `services/` con `function.go`.

    Antes se exigía `^(prefijo-)?fn-`: `acme-billing-fn-x` calzaba en la detección y en el
    layout, pero el verificador no la miraba y daba verde sin medirla.
    """
    if not carpeta.is_dir() or fnmatch.fnmatch(carpeta.name, CORE_DIR_GLOB):
        return False
    return fnmatch.fnmatch(carpeta.name, FN_DIR_GLOB) or (carpeta / "function.go").is_file()


def read_go_module(mod_dir: Path) -> str:
    gomod = mod_dir / "go.mod"
    if not gomod.is_file():
        return ""
    m = MODULE_RE.search(gomod.read_text(encoding="utf-8", errors="replace"))
    return m.group(1) if m else ""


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


def grafo_go_list(mod_dir: Path, pattern: str) -> tuple[dict[str, tuple[list[str], set[str]]] | None, str]:
    go = shutil.which("go")
    if not go:
        return None, "sin toolchain Go en el PATH"
    try:
        proc = subprocess.run(
            [go, "list", "-e", "-deps", "-f",
             '{{.ImportPath}}\t{{join .Imports " "}}\t{{join .Deps " "}}', pattern],
            cwd=mod_dir, capture_output=True, text=True, timeout=300,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, f"go list no corrio: {exc}"
    if proc.returncode != 0 or not proc.stdout.strip():
        detalle = (proc.stderr.strip().splitlines() or ["sin salida"])[0]
        return None, f"go list fallo: {detalle}"
    grafo: dict[str, tuple[list[str], set[str]]] = {}
    for linea in proc.stdout.splitlines():
        partes = linea.split("\t")
        if len(partes) != 3:
            continue
        ruta, imps, deps = partes
        grafo[ruta] = (imps.split(), set(deps.split()))
    return grafo, ""


def check_deterministic_tests(root_dir: Path, mod_dir: Path, errors: list[str]) -> None:
    for go_file in sorted(mod_dir.rglob("*.go")):
        rel_mod = go_file.relative_to(mod_dir)
        if any(p in DIRS_IGNORADOS or p.startswith(".") for p in rel_mod.parts[:-1]):
            continue
        es_test = go_file.name.endswith("_test.go")
        es_apoyo = any(p in DIRS_APOYO_TESTS for p in rel_mod.parts[:-1])
        if not (es_test or es_apoyo):
            continue
        rel = go_file.relative_to(root_dir)
        for idx, line in enumerate(go_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if line.strip().startswith("//"):
                continue
            if SLEEP_RE.search(line):
                errors.append(f"{rel}:{idx}: uso prohibido de time.Sleep en test")
            elif PAUSA_AFTER_RE.search(line):
                errors.append(f"{rel}:{idx}: pausa <-time.After suelta en test")


def check_no_sql_prod(root_dir: Path, mod_dir: Path, errors: list[str]) -> None:
    for go_file in sorted(mod_dir.rglob("*.go")):
        rel_mod = go_file.relative_to(mod_dir)
        if any(p in DIRS_IGNORADOS or p.startswith(".") for p in rel_mod.parts[:-1]) or go_file.name.endswith("_test.go"):
            continue
        rel = go_file.relative_to(root_dir)
        for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
            if is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                errors.append(f"{rel}: driver SQL/ORM prohibido en arquitectura serverless ('{imp}')")


def check_pkg_core(root_dir: Path, services_dir: Path, errors: list[str],
                   warnings: list[str]) -> list[tuple[str, str]]:
    """Mide TODOS los núcleos `services/pkg-*-core`; devuelve (nombre, módulo Go) de cada uno.

    Antes solo el primero en orden alfabético: un segundo núcleo con contracts impuros o
    `allow write: if true` pasaba en verde sin medirse.
    """
    core_dirs = sorted(p for p in services_dir.glob(CORE_DIR_GLOB) if p.is_dir())
    if not core_dirs:
        errors.append("No se encontró módulo compartido services/pkg-*-core")
        return []
    return [(c.name, check_un_core(root_dir, c, errors, warnings)) for c in core_dirs]


def check_un_core(root_dir: Path, core_dir: Path, errors: list[str], warnings: list[str]) -> str:
    """Mide un núcleo compartido y devuelve su módulo Go ('' si no tiene go.mod)."""
    rel_core = core_dir.relative_to(root_dir)
    core_mod = read_go_module(core_dir)

    if (core_dir / "function.go").is_file():
        errors.append(f"{rel_core}/function.go: prohibido en núcleo compartido")
    for prohibido in ("internal/domain", "internal/application"):
        if (core_dir / prohibido).is_dir():
            errors.append(f"{rel_core}/{prohibido}: prohibido en núcleo compartido no monolítico")

    rules_file = core_dir / "firestore.rules"
    if rules_file.is_file():
        for idx, line in enumerate(rules_file.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            stripped = line.strip()
            if not stripped.startswith("//") and OPEN_WRITE_RE.search(stripped):
                errors.append(f"{rules_file.relative_to(root_dir)}:{idx}: escritura cliente abierta prohibida")

    check_no_sql_prod(root_dir, core_dir, errors)
    check_deterministic_tests(root_dir, core_dir, errors)

    contracts_dir = core_dir / "contracts"
    if not contracts_dir.is_dir():
        errors.append(f"{rel_core}/contracts ausente")
        return core_mod

    for go_file in sorted(contracts_dir.rglob("*.go")):
        if go_file.name.endswith("_test.go"):
            continue
        for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
            if is_forbidden(imp) and not is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                errors.append(f"{go_file.relative_to(root_dir)}: import prohibido en contracts: '{imp}'")
            if core_mod and (imp.startswith(core_mod + "/platform") or imp.startswith(core_mod + "/adapters")):
                errors.append(f"{go_file.relative_to(root_dir)}: contracts no puede importar platform/adapters ('{imp}')")

    if core_mod:
        grafo, motivo = grafo_go_list(core_dir, "./contracts/...")
        if grafo is None:
            warnings.append(f"{rel_core}: dependencias transitivas de contracts NO medidas ({motivo})")
            warnings.append(_NO_MEDIDO)
        else:
            for ruta in sorted(grafo):
                if not (ruta == core_mod + "/contracts" or ruta.startswith(core_mod + "/contracts/")):
                    continue
                directos, _ = grafo[ruta]
                vistos: set[str] = set()
                for imp in directos:
                    if is_forbidden(imp):
                        continue
                    _, deps_imp = grafo.get(imp, ([], set()))
                    for dep in sorted(d for d in deps_imp if is_forbidden_transitive(d)):
                        if dep not in vistos:
                            vistos.add(dep)
                            errors.append(f"{ruta}: dependencia transitiva prohibida en contracts: '{dep}'")
    return core_mod


def check_function_module(root_dir: Path, fn_dir: Path, core_mods: list[str], errors: list[str],
                          warnings: list[str]) -> None:
    rel_fn = fn_dir.relative_to(root_dir)
    fn_mod = read_go_module(fn_dir)

    fn_go = fn_dir / "function.go"
    if not fn_go.is_file():
        errors.append(f"{rel_fn}: falta Composition Root function.go")
    else:
        content = fn_go.read_text(encoding="utf-8", errors="replace")
        if not ENTRYPOINT_RE.search(content):
            errors.append(f"{rel_fn}/function.go: no registra functions.HTTP ni functions.CloudEvent")

    check_no_sql_prod(root_dir, fn_dir, errors)
    check_deterministic_tests(root_dir, fn_dir, errors)

    for layer in ("domain", "application"):
        layer_dir = fn_dir / "internal" / layer
        if not layer_dir.is_dir():
            errors.append(f"{rel_fn}: falta capa hexagonal obligatoria internal/{layer}/")
            continue
        for go_file in sorted(layer_dir.rglob("*.go")):
            if go_file.name.endswith("_test.go"):
                continue
            for imp in extract_imports(go_file.read_text(encoding="utf-8", errors="replace")):
                if is_forbidden(imp) and not is_forbidden(imp, FORBIDDEN_SQL_IMPORTS):
                    errors.append(f"{go_file.relative_to(root_dir)}: import prohibido en {layer}: '{imp}'")
                if "/internal/adapter" in imp:
                    errors.append(f"{go_file.relative_to(root_dir)}: {layer} no puede importar adapter ('{imp}')")
                if layer == "domain" and "/internal/application" in imp:
                    errors.append(f"{go_file.relative_to(root_dir)}: domain no puede importar application ('{imp}')")
                de_un_core = any(imp.startswith(m + "/platform") or imp.startswith(m + "/adapters")
                                 for m in core_mods if m)
                if de_un_core or CORE_NON_CONTRACT_RE.search(imp):
                    errors.append(f"{go_file.relative_to(root_dir)}: {layer} no puede importar platform/adapters del core ('{imp}')")

    if fn_mod and (fn_dir / "internal").is_dir():
        grafo, motivo = grafo_go_list(fn_dir, "./internal/...")
        if grafo is None:
            warnings.append(f"{rel_fn}: dependencias transitivas de domain/application NO medidas ({motivo})")
            warnings.append(_NO_MEDIDO)
        else:
            for ruta in sorted(grafo):
                if not ruta.startswith(fn_mod + "/internal/"):
                    continue
                rel_parts = tuple(ruta[len(fn_mod) + 1:].split("/"))
                if len(rel_parts) < 2 or rel_parts[1] not in ("domain", "application"):
                    continue
                layer = rel_parts[1]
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
                            errors.append(f"{ruta}: dependencia transitiva prohibida en {layer}: '{dep}'")
                        elif "/internal/adapter" in dep:
                            vistos.add(dep)
                            errors.append(f"{ruta}: {layer} depende transitivamente de adapter ('{dep}')")
                        elif CORE_NON_CONTRACT_RE.search(dep):
                            vistos.add(dep)
                            errors.append(f"{ruta}: {layer} depende transitivamente de platform/adapters del core ('{dep}')")


def check_serverless_architecture(root_dir: Path) -> tuple[list[str], list[str], str, int]:
    errors: list[str] = []
    warnings: list[str] = []
    services_dir = root_dir / "services"

    if not services_dir.is_dir():
        warnings.append("Directorio 'services/' ausente: límites Go de núcleo compartido y funciones NO se midieron.")
        return errors, warnings, "", 0

    cores = check_pkg_core(root_dir, services_dir, errors, warnings)
    fn_dirs = sorted(p for p in services_dir.iterdir() if es_funcion(p))
    if not fn_dirs:
        errors.append("No se encontraron funciones services/*fn-*")
    for fn_dir in fn_dirs:
        check_function_module(root_dir, fn_dir, [m for _, m in cores], errors, warnings)

    return errors, warnings, ", ".join(n for n, _ in cores), len(fn_dirs)


def main() -> None:
    ap = argparse.ArgumentParser(description="Valida arquitectura Serverless Hexagonal Ligero Polyrepo")
    ap.add_argument("--repo", default=".", help="Ruta del workspace serverless a inspeccionar")
    args = ap.parse_args()

    repo_path = Path(args.repo).resolve()
    if not repo_path.is_dir():
        print(f"[ARCH-ERROR] Directorio de repositorio inexistente: {repo_path}", file=sys.stderr)
        sys.exit(2)

    errors, warnings, core_name, fn_count = check_serverless_architecture(repo_path)
    sin_transitivo = _NO_MEDIDO in warnings
    warnings = [w for w in warnings if w != _NO_MEDIDO]

    for w in warnings:
        print(f"[WARN] {w}", file=sys.stderr)

    if errors:
        print(f"[ARCH-ERROR] Se encontraron {len(errors)} infracciones arquitectónicas:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    if not (repo_path / "services").is_dir():
        print(f"[ARCH-OK] Workspace serverless inspeccionado en {repo_path.name}. Sin 'services/': límites Go NO medidos.")
        sys.exit(0)

    if sin_transitivo:
        print(f"[ARCH-OK] {core_name} + {fn_count} funciones verificadas en {repo_path.name}, salvo dependencias "
              "transitivas que NO se midieron (ver aviso).")
        sys.exit(0)

    print(
        f"[ARCH-OK] {core_name} + {fn_count} funciones verificadas en {repo_path.name} "
        f"(pureza domain/contracts, aislamiento application directo+transitivo, "
        f"composition root function.go, cero SQL y tests deterministas)."
    )
    sys.exit(0)


if __name__ == "__main__":
    main()
