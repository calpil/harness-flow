#!/usr/bin/env python3
"""Validador normativo de arquitectura hexagonal para NestJS BFF (CALPIL).

Verifica:
1. Composition Root: existencia de `src/main.ts` o `src/app.module.ts`.
2. Pureza del Dominio (`src/**/domain/**`): sin @nestjs, express, fastify, axios, ORMs,
   application, adapter ni platform.
3. Aislamiento de Aplicación (`src/**/application/**`): sin @nestjs, express, fastify,
   axios, ORMs, adapter ni platform.
4. Frontera BFF `adapter/in` -> `application`: prohíbe importar `adapter/out` o
   `application/ports/out` directamente desde `adapter/in`.
5. `adapter/out` sin `@nestjs/swagger` y sin cruce de adapters internos entre capabilities.
6. Tests deterministas: sin llamadas a `sleep` o `setTimeout` arbitrarios sin fake timers.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FORBIDDEN_CORE_PACKAGES = (
    "@nestjs/",
    "@prisma/client",
    "typeorm",
    "express",
    "fastify",
    "axios",
    "mongodb",
    "mongoose",
    "redis",
)

IMPORT_RE = re.compile(r'from\s+["\']([^"\']+)["\']')
SLEEP_RE = re.compile(r'\b(?:setTimeout|sleep)\s*\(')
FAKE_TIMER_RE = re.compile(r'\b(?:useFakeTimers|advanceTimersByTime|runAllTimers)\b')
IGNORED_DIRS = frozenset({"node_modules", "dist", "coverage", ".git", "build"})


def extract_imports(ts_source: str) -> list[str]:
    return [m.group(1).strip() for m in IMPORT_RE.finditer(ts_source)]


def _es_paquete_prohibido(imp: str) -> bool:
    for pkg in FORBIDDEN_CORE_PACKAGES:
        if pkg.endswith("/"):
            if imp.startswith(pkg):
                return True
        elif imp == pkg or imp.startswith(pkg + "/"):
            return True
    return False


def _resolver_relativo(archivo: Path, imp: str, root_dir: Path) -> str | None:
    if not imp.startswith("."):
        return None
    try:
        destino = (archivo.parent / imp).resolve().relative_to(root_dir.resolve()).as_posix()
        return destino
    except ValueError:
        return None


def _segmentos(ruta: str) -> list[str]:
    """Segmentos de una ruta de import, en minusculas, sin `.` ni `..`.

    Las capas se comparan por segmento entero: buscar `/platform` o `/application` como
    subcadena marcaba `./platform-fee` o `./application-status` (value objects del propio
    dominio) como acoples a otra capa.
    """
    return [s for s in ruta.lower().split("/") if s not in ("", ".", "..")]


def _tiene_capa(ruta: str, *capas: str) -> bool:
    segs = _segmentos(ruta)
    return any(c in segs for c in capas)


def _tiene_tramo(ruta: str, *tramo: str) -> bool:
    """True si la ruta contiene esos segmentos seguidos (`adapter`, `out`); `adapter/outbox` no."""
    segs, n = _segmentos(ruta), len(tramo)
    return any(tuple(segs[i:i + n]) == tramo for i in range(len(segs) - n + 1))


def _capability_de(rel_posix: str) -> tuple[str, str] | None:
    m = re.match(r"^src/([^/]+)/(.+)$", rel_posix)
    if not m:
        return None
    cap, resto = m.group(1), m.group(2)
    if cap in ("platform", "bootstrap", "scripts"):
        return None
    return cap, resto


def check_nestjs_bff_architecture(root_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    main_ts = root_dir / "src" / "main.ts"
    app_module = root_dir / "src" / "app.module.ts"
    if not (main_ts.exists() or app_module.exists()):
        errors.append("Composition Root ausente: se esperaba 'src/main.ts' o 'src/app.module.ts'")

    src_dir = root_dir / "src"
    src_ts = [
        f for f in (src_dir.rglob("*.ts") if src_dir.is_dir() else [])
        if not (IGNORED_DIRS & set(f.relative_to(root_dir).parts[:-1]))
    ]
    if not src_ts:
        warnings.append("No se encontraron archivos TypeScript bajo src/: pureza y límites BFF NO se midieron.")

    for f in sorted(src_ts):
        rel = f.relative_to(root_dir)
        rel_posix = rel.as_posix()
        parts_lower = [p.lower() for p in rel.parts]
        is_test = f.name.endswith((".spec.ts", ".e2e-spec.ts", ".test.ts"))
        if is_test:
            continue

        try:
            content = f.read_text(encoding="utf-8", errors="ignore")
        except OSError as exc:
            warnings.append(f"No se pudo leer {rel}: {exc}")
            continue

        imports = extract_imports(content)
        cap_origen = _capability_de(rel_posix)

        # 1. Pureza de domain
        if "domain" in parts_lower:
            for imp in imports:
                if _es_paquete_prohibido(imp):
                    errors.append(f"{rel}: domain no debe importar framework/infra ('{imp}')")
                dest = _resolver_relativo(f, imp, root_dir) or imp
                if _tiene_capa(dest, "application", "adapter", "infrastructure", "platform"):
                    errors.append(f"{rel}: domain no debe acoplarse a capas externas ('{imp}')")

        # 2. Aislamiento de application
        elif "application" in parts_lower:
            for imp in imports:
                if _es_paquete_prohibido(imp):
                    errors.append(f"{rel}: application no debe importar framework/infra ('{imp}')")
                dest = _resolver_relativo(f, imp, root_dir) or imp
                if _tiene_capa(dest, "adapter", "infrastructure", "platform"):
                    errors.append(f"{rel}: application no debe importar adaptadores ni platform ('{imp}')")

        # 3. adapter/in no salta application hacia adapter/out o ports/out
        elif "adapter" in parts_lower and "in" in parts_lower:
            for imp in imports:
                dest = _resolver_relativo(f, imp, root_dir) or imp
                if _tiene_tramo(dest, "adapter", "out"):
                    errors.append(f"{rel}: adapter/in no debe llamar directamente a adapter/out ('{imp}')")
                elif _tiene_tramo(dest, "application", "ports", "out"):
                    errors.append(f"{rel}: adapter/in no debe depender de puertos de salida ('{imp}')")

        # 4. adapter/out sin @nestjs/swagger
        elif "adapter" in parts_lower and "out" in parts_lower:
            for imp in imports:
                if imp == "@nestjs/swagger" or imp.startswith("@nestjs/swagger/"):
                    errors.append(f"{rel}: adapter/out no debe importar '@nestjs/swagger'")

        # 5. Sin cruce de adapters internos entre capabilities
        if cap_origen:
            for imp in imports:
                dest = _resolver_relativo(f, imp, root_dir)
                if not dest:
                    continue
                cap_dest = _capability_de(dest)
                if cap_dest and cap_dest[0] != cap_origen[0] and re.search(r"(^|/)adapter/(in|out)/", cap_dest[1]):
                    errors.append(
                        f"{rel}: capability '{cap_origen[0]}' no puede importar adapter interno de '{cap_dest[0]}' ('{imp}')"
                    )

    # 6. Tests deterministas (omitiendo fixtures negativos)
    for f in sorted(root_dir.rglob("*.ts")):
        rel = f.relative_to(root_dir)
        parts_lower = [p.lower() for p in rel.parts]
        if IGNORED_DIRS & set(rel.parts[:-1]) or "fixtures" in parts_lower:
            continue
        is_test = f.name.endswith((".spec.ts", ".e2e-spec.ts", ".test.ts"))
        if not is_test:
            continue
        content = f.read_text(encoding="utf-8", errors="ignore")
        if FAKE_TIMER_RE.search(content):
            continue
        es_mock_http_timeout = "createServer" in content and "req.url" in content and "timeout" in content.lower()
        if es_mock_http_timeout:
            continue
        for idx, ln in enumerate(content.splitlines(), start=1):
            s = ln.strip()
            if s.startswith(("//", "/*", "*")):
                continue
            if SLEEP_RE.search(s):
                errors.append(
                    f"{rel}:{idx}: uso de sleep/setTimeout arbitrario prohibido en tests deterministas; "
                    "usa fake timers (jest.useFakeTimers) o sincronización explícita"
                )
                break

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verificador de arquitectura NestJS BFF (CALPIL)")
    parser.add_argument("--repo", default=".", help="Ruta de la raíz del repositorio a verificar")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"[X] Fallo normativo: directorio de repositorio inexistente: {repo}", file=sys.stderr)
        return 2

    errors, warnings = check_nestjs_bff_architecture(repo)

    if warnings:
        print("[!] Advertencias de arquitectura:", file=sys.stderr)
        for w in warnings:
            print(f"  - {w}", file=sys.stderr)

    if errors:
        print(f"[X] Fallo normativo: {len(errors)} infracción(es) de arquitectura NestJS BFF:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    if any("NO se midieron" in w for w in warnings):
        print("[WARN] Arquitectura NestJS BFF sin archivos fuente bajo src/: límites hexagonales NO se midieron.")
        return 0

    print("[OK] Arquitectura hexagonal NestJS BFF validada: Dominio puro, Application aislada y fronteras BFF íntegras.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
