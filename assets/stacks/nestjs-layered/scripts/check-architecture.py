#!/usr/bin/env python3
"""Validador normativo de arquitectura en capas por módulo en NestJS (CALPIL).

Verifica:
1. Composition Root: existencia de `src/main.ts` o `src/app.module.ts`.
2. Carpetas por feature: prohíbe carpetas técnicas en raíz de `src/`
   (`src/controllers`, `src/services`, `src/repositories`, `src/entities`).
3. Dirección de capas `Controller -> Service -> Repository (TypeORM)`:
   - `src/<feature>/*.controller.ts` no importa `typeorm`, `@nestjs/typeorm`,
     `*.entity`, `*.repository` ni usa `@InjectRepository`.
   - `src/<feature>/*.service.ts` no importa `*.controller`.
   - `src/<feature>/*.entity.ts` no importa `*.controller` ni `*.service`.
   - `src/platform/**` no importa `*.controller` ni `*.service` de features.
4. Seguridad de esquema TypeORM: prohíbe `synchronize: true` en `src/**/*.ts`.
5. Tests deterministas: sin `sleep` ni `setTimeout` arbitrarios sin fake timers.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

FORBIDDEN_LAYER_DIRS = ("controllers", "services", "repositories", "entities")
IMPORT_RE = re.compile(r'from\s+["\']([^"\']+)["\']')
INJECT_REPO_RE = re.compile(r'@InjectRepository\s*\(')
SYNC_TRUE_RE = re.compile(r'\bsynchronize\s*:\s*true\b')
SLEEP_RE = re.compile(r'\b(?:setTimeout|sleep)\s*\(')
FAKE_TIMER_RE = re.compile(r'\b(?:useFakeTimers|advanceTimersByTime|runAllTimers)\b')
IGNORED_DIRS = frozenset({"node_modules", "dist", "coverage", ".git", "build"})


def extract_imports(ts_source: str) -> list[str]:
    return [m.group(1).strip() for m in IMPORT_RE.finditer(ts_source)]


def check_nestjs_layered_architecture(root_dir: Path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    main_ts = root_dir / "src" / "main.ts"
    app_module = root_dir / "src" / "app.module.ts"
    if not (main_ts.exists() or app_module.exists()):
        errors.append("Composition Root ausente: se esperaba 'src/main.ts' o 'src/app.module.ts'")

    src_dir = root_dir / "src"
    if src_dir.is_dir():
        for bad_dir in FORBIDDEN_LAYER_DIRS:
            if (src_dir / bad_dir).is_dir():
                errors.append(
                    f"src/{bad_dir}/: carpeta por capa técnica prohibida; organiza por módulo de negocio (src/<feature>/)"
                )

    src_ts = [
        f for f in (src_dir.rglob("*.ts") if src_dir.is_dir() else [])
        if not (IGNORED_DIRS & set(f.relative_to(root_dir).parts[:-1]))
    ]
    if not src_ts:
        warnings.append("No se encontraron archivos TypeScript bajo src/: dirección de capas NO se midió.")

    for f in sorted(src_ts):
        rel = f.relative_to(root_dir)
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
        en_platform = len(parts_lower) >= 2 and parts_lower[1] == "platform"
        nombre = f.name.lower()

        # synchronize: true prohibido en todos los entornos
        for idx, ln in enumerate(content.splitlines(), start=1):
            s = ln.strip()
            if s.startswith(("//", "/*", "*")):
                continue
            if SYNC_TRUE_RE.search(s):
                errors.append(f"{rel}:{idx}: 'synchronize: true' prohibido; usa migraciones de TypeORM")

        if en_platform:
            for imp in imports:
                imp_l = imp.lower()
                if imp_l.endswith((".controller", ".service")) or ".controller." in imp_l or ".service." in imp_l:
                    errors.append(f"{rel}: platform no debe depender de controllers/services de features ('{imp}')")
            continue

        if nombre.endswith(".controller.ts"):
            if INJECT_REPO_RE.search(content):
                errors.append(f"{rel}: controller no debe usar @InjectRepository; delega en el service")
            for imp in imports:
                imp_l = imp.lower()
                if imp_l in ("typeorm", "@nestjs/typeorm") or imp_l.startswith(("typeorm/", "@nestjs/typeorm/")):
                    errors.append(f"{rel}: controller no debe importar TypeORM directamente ('{imp}')")
                elif imp_l.endswith((".entity", ".repository")):
                    errors.append(f"{rel}: controller no debe importar entidades ni repositorios directamente ('{imp}')")

        elif nombre.endswith(".service.ts"):
            for imp in imports:
                if imp.lower().endswith(".controller"):
                    errors.append(f"{rel}: service no debe importar controllers ('{imp}')")

        elif nombre.endswith(".entity.ts"):
            for imp in imports:
                if imp.lower().endswith((".controller", ".service")):
                    errors.append(f"{rel}: entity no debe importar controllers ni services ('{imp}')")

    # Tests deterministas
    for f in sorted(root_dir.rglob("*.ts")):
        rel = f.relative_to(root_dir)
        parts_lower = [p.lower() for p in rel.parts]
        if IGNORED_DIRS & set(rel.parts[:-1]) or "fixtures" in parts_lower:
            continue
        if not f.name.endswith((".spec.ts", ".e2e-spec.ts", ".test.ts")):
            continue
        content = f.read_text(encoding="utf-8", errors="ignore")
        if FAKE_TIMER_RE.search(content):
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
    parser = argparse.ArgumentParser(description="Verificador de arquitectura NestJS Layered (CALPIL)")
    parser.add_argument("--repo", default=".", help="Ruta de la raíz del repositorio a verificar")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"[X] Fallo normativo: directorio de repositorio inexistente: {repo}", file=sys.stderr)
        return 2

    errors, warnings = check_nestjs_layered_architecture(repo)

    if warnings:
        print("[!] Advertencias de arquitectura:", file=sys.stderr)
        for w in warnings:
            print(f"  - {w}", file=sys.stderr)

    if errors:
        print(f"[X] Fallo normativo: {len(errors)} infracción(es) de arquitectura NestJS Layered:", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    if any("NO se midió" in w for w in warnings):
        print("[WARN] Arquitectura NestJS Layered sin archivos fuente bajo src/: dirección de capas NO se midió.")
        return 0

    print("[OK] Arquitectura en capas NestJS validada: Controller -> Service -> Repository y migraciones íntegras.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
