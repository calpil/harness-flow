#!/usr/bin/env python3
"""Validador normativo de arquitectura hexagonal en .NET / C# (CALPIL).

Verifica:
1. Pureza del Dominio: proyectos/carpetas Domain sin dependencias de transporte (ASP.NET Core), persistencia (Dapper, EF, Npgsql) ni bases de datos.
2. Aislamiento de Application: proyectos/carpetas Application sin referencias a Infrastructure o WebApi.
3. Tests deterministas: sin llamadas a Thread.Sleep en proyectos de tests.
4. Composition Root: existencia de Program.cs en WebApi o src/.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_DOMAIN_USINGS = [
    "Microsoft.AspNetCore",
    "Dapper",
    "Npgsql",
    "Microsoft.EntityFrameworkCore",
    "System.Data",
]

FORBIDDEN_DOMAIN_PACKAGES = [
    "dapper",
    "npgsql",
    "microsoft.aspnetcore",
    "microsoft.entityframeworkcore",
]

FORBIDDEN_APPLICATION_USINGS = [
    "Microsoft.AspNetCore.Mvc",
]

USING_RE = re.compile(r'^\s*using\s+([A-Za-z0-9_.]+)\s*;', re.MULTILINE)
SLEEP_RE = re.compile(r'\bThread\.Sleep\s*\(')
PROJECT_REF_RE = re.compile(r'<ProjectReference\s+Include=["\']([^"\']+)["\']', re.IGNORECASE)
PACKAGE_REF_RE = re.compile(r'<PackageReference\s+Include=["\']([^"\']+)["\']', re.IGNORECASE)


def extract_usings(cs_source: str) -> list[str]:
    return [m.group(1) for m in USING_RE.finditer(cs_source)]


# Se vacian al empezar cada medicion: el disco y el .gitignore cambian entre una y otra.
_CON_GIT: dict[Path, bool] = {}
_IGNORADOS: dict[Path, frozenset[str]] = {}


def _tiene_git(carpeta: Path) -> bool:
    if carpeta not in _CON_GIT:
        _CON_GIT[carpeta] = (carpeta / ".git").exists()
    return _CON_GIT[carpeta]


def _ignorados(root: Path) -> frozenset[str]:
    """Lo que git ignora en `root`, relativo a el ('.local-dev/', 'Local.slnx'); vacio fuera de git."""
    _vistos = _IGNORADOS
    if root not in _vistos:
        try:
            salida = subprocess.run(["git", "-C", str(root), "ls-files", "--others", "--ignored",
                                     "--exclude-standard", "--directory"],
                                    capture_output=True, text=True, timeout=60)
            _vistos[root] = frozenset(salida.stdout.splitlines()) if salida.returncode == 0 else frozenset()
        except (OSError, subprocess.SubprocessError):
            _vistos[root] = frozenset()
    return _vistos[root]


def _en_otro_repo(root: Path, archivo: Path) -> bool:
    """Lo que no es codigo de este repo no se mide: un sub-repo o un worktree, o algo que git ignora.

    Un sub-repo o un worktree es una carpeta con su propio `.git`. Sin esto, la raiz de un
    proyecto multi-repo media el codigo de cada repo hermano con la norma de la raiz, el de
    cada worktree de feature una vez mas, y un script local ignorado (`.local-dev/`) como si
    fuera del producto.
    """
    partes = archivo.relative_to(root).parts
    ignorados = _ignorados(root)
    if ignorados and ("/".join(partes) in ignorados
                      or any("/".join(partes[:i]) + "/" in ignorados for i in range(1, len(partes)))):
        return True
    return any(_tiene_git(root.joinpath(*partes[:i])) for i in range(1, len(partes)))


SIN_CODIGO_PROPIO = ("Sin codigo .NET propio: todo vive en sub-repos o worktrees (carpetas con su propio .git), "
                     "que se miden en su repo. Aqui no se midio nada.")


def _solo_en_otros_repos(root: Path, patrones: tuple[str, ...] = ("**/*.cs", "**/*.csproj")) -> bool:
    """La carpeta no tiene codigo .NET propio y sus sub-repos o worktrees si (la raiz de un multi-repo)."""
    en_otros = False
    for patron in patrones:
        for f in root.glob(patron):
            if {"obj", "bin"} & set(f.relative_to(root).parts[:-1]):
                continue
            if not _en_otro_repo(root, f):
                return False
            en_otros = True
    return en_otros


def check_dotnet_architecture(root_dir: Path) -> tuple[list[str], list[str]]:
    """Devuelve (errores, advertencias)."""
    errors: list[str] = []
    warnings: list[str] = []
    _CON_GIT.clear()
    _IGNORADOS.clear()

    if _solo_en_otros_repos(root_dir):
        return errors, [SIN_CODIGO_PROPIO]

    # 1. Composition Root (Program.cs)
    program_files = list({p for p in root_dir.glob("**/Program.cs")
                          if "obj" not in p.parts and "bin" not in p.parts and not _en_otro_repo(root_dir, p)})
    if not program_files:
        errors.append("Composition Root ausente: se esperaba 'src/**/*.WebApi/Program.cs' o 'Program.cs'")
    else:
        has_webapi_program = any(any("webapi" in p_part.lower() or "api" in p_part.lower() for p_part in p.parts) for p in program_files)
        if not has_webapi_program:
            warnings.append(f"Composition Root no canónico: encontrado en {[str(p.relative_to(root_dir)) for p in program_files]}, se recomienda bajo WebApi/")

    # 2. Domain & Application Projects (.csproj y .cs)
    cs_files = [f for f in root_dir.glob("**/*.cs")
                if "obj" not in f.parts and "bin" not in f.parts and not _en_otro_repo(root_dir, f)]
    csproj_files = [f for f in root_dir.glob("**/*.csproj")
                    if "obj" not in f.parts and "bin" not in f.parts and not _en_otro_repo(root_dir, f)]

    # Verificar proyectos .csproj
    for csproj in csproj_files:
        rel = csproj.relative_to(root_dir)
        text = csproj.read_text(encoding="utf-8", errors="ignore")
        p_refs = PROJECT_REF_RE.findall(text)
        pkg_refs = [pkg.lower() for pkg in PACKAGE_REF_RE.findall(text)]

        # Proyecto Domain
        if "Domain" in csproj.stem and "Test" not in csproj.stem:
            for pref in p_refs:
                pref_norm = pref.replace("\\", "/")
                if any(k in pref_norm for k in ["Application", "Infrastructure", "WebApi", "Api"]):
                    errors.append(f"{rel}: el proyecto Domain no debe referenciar otros proyectos ('{pref}')")
            for pkg in pkg_refs:
                for forbidden in FORBIDDEN_DOMAIN_PACKAGES:
                    if pkg == forbidden or pkg.startswith(forbidden + "."):
                        errors.append(f"{rel}: el proyecto Domain no debe incluir el paquete externo '{pkg}'")

        # Proyecto Application
        elif "Application" in csproj.stem and "Test" not in csproj.stem:
            for pref in p_refs:
                pref_norm = pref.replace("\\", "/")
                if any(k in pref_norm for k in ["Infrastructure", "WebApi"]):
                    errors.append(f"{rel}: el proyecto Application no debe referenciar capas externas ('{pref}')")

    # Verificar código fuente .cs
    for cs in cs_files:
        rel = cs.relative_to(root_dir)
        parts = rel.parts
        is_test = any("Test" in p for p in parts) or cs.name.endswith("Test.cs") or cs.name.endswith("Tests.cs")

        try:
            content = cs.read_text(encoding="utf-8", errors="ignore")
        except Exception as exc:
            warnings.append(f"No se pudo leer {rel}: {exc}")
            continue

        usings = extract_usings(content)

        # Regla: Dominio puro (debe pertenecer al directorio/proyecto Domain, no Application ni Infrastructure)
        dir_parts = [p for p in parts[:-1]]
        is_domain = any("Domain" in p for p in dir_parts) and not any("Infrastructure" in p or "Application" in p or "WebApi" in p for p in dir_parts) and not is_test
        if is_domain:
            for u in usings:
                for forbidden in FORBIDDEN_DOMAIN_USINGS:
                    if u == forbidden or u.startswith(forbidden + "."):
                        errors.append(f"{rel}: Domain no permite dependencia externa '{u}'")
                if "Application" in u or "Infrastructure" in u or "WebApi" in u:
                    errors.append(f"{rel}: Domain no debe acoplarse a capas externas ('{u}')")

        # Regla: Application aislado
        is_application = any("Application" in p for p in dir_parts) and not any("Infrastructure" in p or "WebApi" in p for p in dir_parts) and not is_test
        if is_application:
            for u in usings:
                for forbidden in FORBIDDEN_APPLICATION_USINGS:
                    if u == forbidden or u.startswith(forbidden + "."):
                        errors.append(f"{rel}: Application no debe importar '{u}'")
                if "Infrastructure" in u or "WebApi" in u:
                    errors.append(f"{rel}: Application no debe importar adaptadores concretos ('{u}')")

        # Regla: Tests deterministas
        if is_test:
            if SLEEP_RE.search(content):
                errors.append(f"{rel}: uso de 'Thread.Sleep' prohibido en pruebas deterministas; usar mocks, FakeClock o sincronización explícita")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Verificador de arquitectura .NET Hexagonal (CALPIL)")
    parser.add_argument("--repo", default=".", help="Ruta de la raíz del repositorio a verificar")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"[X] Fallo normativo: directorio de repositorio inexistente: {repo}", file=sys.stderr)
        return 2
    errors, warnings = check_dotnet_architecture(repo)

    if warnings:
        print("[!] Advertencias de arquitectura:")
        for w in warnings:
            print(f"  - {w}")

    if errors:
        print(f"[X] Fallo normativo: {len(errors)} infracción(es) de límites hexagonales .NET:")
        for e in errors:
            print(f"  - {e}")
        return 1

    print("[OK] Arquitectura hexagonal .NET validada: Pureza de Dominio, Aislamiento de Application y Tests Deterministas.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
