#!/usr/bin/env python3
"""Detecta host, H (scripts) y PY (Python) en Windows/Linux/macOS.

Uso tipico al abrir sesion, sin hardcodear rutas por SO:

    eval "$(python <skill>/scripts/entorno.py --shell)"      # bash/zsh
    python <skill>/scripts/entorno.py --powershell | iex     # PowerShell

Sin flags imprime un diagnostico legible. Exit!=0 si algo no se pudo resolver.
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ES_WINDOWS = os.name == "nt"


HOSTS_VALIDOS = ("hermes", "claude", "gpt", "codex", "gemini", "agy", "grok", "kimi", "generic")

# GROK_AGENT lo pone el proceso de Grok. 0/false/off/no no cuentan: si no, un
# valor apagado seguido de la ruta del clone clasificaria la sesion como grok.
_MARCA_APAGADA = frozenset({"", "0", "false", "off", "no"})


def _canon_host(host: str) -> str:
    if host == "codex":
        return "gpt"
    if host == "agy":
        return "gemini"
    return host


def _marca_encendida(valor: str | None) -> bool:
    if valor is None:
        return False
    return valor.strip().lower() not in _MARCA_APAGADA


def _en_proceso_grok() -> bool:
    """True cuando este proceso es una sesion de Grok, no cuando el archivo vive ahi.

    El clone esta en ~/.hermes y Grok lo carga por symlink desde ~/.agents/skills.
    La ruta diria hermes o gpt. GROK_AGENT dice quien esta ejecutando.
    """
    return _marca_encendida(os.environ.get("GROK_AGENT"))


def host_agente() -> str:
    """Host de ejecucion, no necesariamente el dueno del archivo enlazado."""
    explicit = os.environ.get("HARNESS_HOST")
    if explicit:
        if explicit not in HOSTS_VALIDOS:
            raise ValueError("HARNESS_HOST debe ser " + ", ".join(HOSTS_VALIDOS))
        return _canon_host(explicit)
    # Antes que la ruta: el proceso puede ejecutar el symlink o el clone.
    if _en_proceso_grok():
        return "grok"
    if any(_marca_encendida(os.environ.get(k)) for k in ("CODEX_THREAD_ID", "CODEX_SESSION_ID")):
        return "gpt"
    if any(_marca_encendida(os.environ.get(k))
           for k in ("ANTIGRAVITY_AGENT", "ANTIGRAVITY_CLI_ALIAS", "GEMINI_CLI", "GEMINI_AGENT")):
        return "gemini"
    # No resolve(): un symlink en .grok, .gemini, .agents o .claude puede apuntar al clone de Hermes.
    for padre in Path(__file__).absolute().parents:
        if padre.name == "skills" and padre.parent.name == ".grok":
            return "grok"
    for padre in Path(__file__).absolute().parents:
        if padre.name in ("skills", "plugins") and (
            padre.parent.name == ".gemini" or padre.parent.parent.name == ".gemini"
        ):
            return "gemini"
    codex_home = os.environ.get("CODEX_HOME")
    codex_home = Path(codex_home).expanduser().absolute() if codex_home else None
    for padre in Path(__file__).absolute().parents:
        if padre.name == "skills" and (padre.parent.name in (".agents", ".codex")
                                       or padre.parent == codex_home):
            return "gpt"
    # Kimi Code no exporta marca de proceso al shell: la identidad es la ruta.
    # Cubre la skill suelta ($KIMI_CODE_HOME/skills) y la copia managed que Kimi
    # hace del plugin al instalarlo (plugins/managed/<id>/), que corre fuera de
    # cualquier raiz 'skills'.
    kimi_home = os.environ.get("KIMI_CODE_HOME")
    kimi_home = Path(kimi_home).expanduser().absolute() if kimi_home else None
    for padre in Path(__file__).absolute().parents:
        if padre.name == "skills" and padre.parent.name == ".kimi-code":
            return "kimi"
        if (padre.name == "managed" and padre.parent.name == "plugins"
                and padre.parent.parent.name == ".kimi-code"):
            return "kimi"
        if kimi_home is not None and padre == kimi_home:
            return "kimi"
    if os.environ.get("CLAUDECODE") == "1" or os.environ.get("CLAUDE_CONFIG_DIR"):
        return "claude"
    for padre in Path(__file__).absolute().parents:
        if padre.name == "skills" and padre.parent.name == ".claude":
            return "claude"
    if any(os.environ.get(k) for k in ("HERMES_HOME", "HERMES_PYTHON", "HERMES_SKILLS_DIR")):
        return "hermes"
    if _home_instalacion() is not None:
        return "hermes"
    return "generic"


def _home_instalacion() -> Path | None:
    for padre in Path(__file__).absolute().parents:
        if padre.name != "skills":
            continue
        home = padre.parent
        if home.name in (".hermes", "hermes") or (
            home.parent.name == "profiles" and home.parent.parent.name == ".hermes"
        ):
            return home
    return None


def scripts_dir() -> Path:
    """El directorio de scripts de ESTA skill (donde vive este archivo)."""
    return Path(__file__).resolve().parent


def _es_archivo(ruta: Path) -> bool:
    """`is_file()` tolerante a OSError/PermissionError (p.ej. sandbox de AGY sobre ~/.harness-flow)."""
    try:
        return ruta.is_file()
    except OSError:
        return False


def _es_dir(ruta: Path) -> bool:
    """`is_dir()` tolerante a OSError/PermissionError (p.ej. sandbox de AGY)."""
    try:
        return ruta.is_dir()
    except OSError:
        return False


def hermes_home() -> Path | None:
    """Raiz de datos de Hermes (~/.hermes y equivalentes historicos)."""
    env = os.environ.get("HERMES_HOME")
    if env:
        return Path(env).expanduser().absolute()
    instalada = _home_instalacion()
    if instalada is not None:
        return instalada
    home = Path.home()
    candidatos = [
        home / ".hermes",
        home / "AppData" / "Local" / "hermes",                # Windows
        home / ".local" / "share" / "hermes",                 # Linux (XDG)
        home / "Library" / "Application Support" / "hermes",  # macOS
    ]
    for c in candidatos:
        if _es_dir(c):
            return c
    return None


def _bin_python(venv: Path) -> Path:
    """bin/python en POSIX, Scripts/python.exe en Windows."""
    return venv / ("Scripts/python.exe" if ES_WINDOWS else "bin/python")


def _desde_launcher() -> Path | None:
    """Lee el interprete del launcher `hermes` del PATH (el mas fiable)."""
    launcher = shutil.which("hermes") or shutil.which("hermes-agent")
    if not launcher:
        return None
    try:
        texto = Path(launcher).read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    # Soportar rutas con espacios entre comillas (p. ej. "C:\Program Files\Python312\python.exe")
    # y rutas sin comillas ni espacios.
    pat = (
        r'(?P<q>["\'])(?P<ruta_q>[^"\'\r\n]+?(?:pythonw\.exe|python\.exe|python3(?:\.\d+)?|python))(?P=q)'
        r'|(?P<ruta>[^"\'\s]+?(?:pythonw\.exe|python\.exe|python3(?:\.\d+)?|python))(?=[\s"\']|$)'
    )
    for m in re.finditer(pat, texto):
        cruda = m.group("ruta_q") or m.group("ruta")
        cand = Path(os.path.expandvars(cruda)).expanduser()
        if cand.is_absolute() and _es_archivo(cand):
            return cand
    return None


def venv_neutro() -> Path:
    return Path(os.environ.get("HARNESS_VENV", str(Path.home() / ".harness-flow/venv"))).expanduser().absolute()


def python_harness() -> Path:
    """Python seleccionado; psycopg solo es necesario para el hub."""
    host = host_agente()
    env = os.environ.get("HARNESS_PYTHON")
    if env:
        py = Path(env).expanduser().absolute()
        if not py.is_file():
            raise ValueError("HARNESS_PYTHON no apunta a un archivo Python")
        return py
    actual = Path(sys.executable)
    neutral = _bin_python(venv_neutro())
    # Un venv neutro a medio instalar no debe ganarle a un interprete que si
    # trae psycopg: si no, una instalacion interrumpida degrada en silencio.
    # `_es_archivo` tolera PermissionError del sandbox (p.ej. AGY) para caer a `actual`.
    if _es_archivo(neutral) and (tiene_psycopg(neutral) or not tiene_psycopg(actual)):
        return neutral
    if tiene_psycopg(actual):
        return actual
    if host == "hermes":
        # Extras del host, DESPUES del venv neutro (el orden que documenta SKILL.md).
        env = os.environ.get("HERMES_PYTHON")
        if env:
            py = Path(env).expanduser().absolute()
            if _es_archivo(py):
                return py
        v = _desde_launcher()
        if v and _es_archivo(v):
            return v
        hh = hermes_home()
        if hh:
            for venv in (hh / "hermes-agent" / "venv", hh / "venv", hh / ".venv"):
                p = _bin_python(venv)
                if _es_archivo(p):
                    return p
    return actual


def tiene_firestore(py: Path) -> bool:
    """El cliente de Firestore: lo necesitan los proyectos con harness/proyecto.toml (almacen.py)."""
    try:
        r = subprocess.run([str(py), "-c", "import google.cloud.firestore"],
                           capture_output=True, timeout=60)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def tiene_psycopg(py: Path) -> bool:
    try:
        r = subprocess.run([str(py), "-c", "import psycopg"],
                           capture_output=True, timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--shell", action="store_true", help="exports para bash/zsh (usar con eval)")
    g.add_argument("--powershell", action="store_true", help="asignaciones para PowerShell")
    ap.add_argument("--host", choices=HOSTS_VALIDOS,
                    help="host explicito; gana sobre la autodeteccion")
    ap.add_argument("--hub", action="store_true",
                    help="exige psycopg (el Memory Hub Postgres): exit!=0 si falta")
    ap.add_argument("--instalar-deps", action="store_true",
                    help="instala psycopg[binary] en un venv, nunca en el Python global")
    args = ap.parse_args()

    if args.host:
        os.environ["HARNESS_HOST"] = args.host
    h = scripts_dir()
    try:
        host = host_agente()
        py = python_harness()
        cmd_probe = ["-c", "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"]
        try:
            probe = subprocess.run([str(py), *cmd_probe],
                                   capture_output=True, timeout=30)
            ok_probe = probe.returncode == 0
        except (OSError, subprocess.SubprocessError):
            if os.environ.get("HARNESS_PYTHON"):
                raise
            ok_probe = False
        if not ok_probe and not os.environ.get("HARNESS_PYTHON"):
            actual = Path(sys.executable)
            if actual != py:
                probe_actual = subprocess.run([str(actual), *cmd_probe],
                                              capture_output=True, timeout=30)
                if probe_actual.returncode == 0:
                    py = actual
                    ok_probe = True
        if not ok_probe:
            raise ValueError("PY requiere Python 3.10+ ejecutable; revisa HARNESS_PYTHON")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"[!!] Python no disponible: {exc}", file=sys.stderr)
        return 1

    if args.instalar_deps:
        if tiene_psycopg(py):
            print(f"[ok] psycopg ya presente en {py}", file=sys.stderr)
        else:
            try:
                # Nunca se instala en un interprete que no sea el venv neutro:
                # ni el python del sistema (host hermes lo resolvia global) ni el
                # venv del proyecto del usuario, que quedaria contaminado.
                # Comparar sin resolver el symlink final del binario: en POSIX
                # venv/bin/python suele ser un symlink al interprete base.
                venv = venv_neutro()
                py_neutro = _bin_python(venv)
                if py.parent.resolve() != py_neutro.parent.resolve():
                    if not py_neutro.is_file():
                        r = subprocess.run([str(py), "-m", "venv", str(venv)], stdout=sys.stderr)
                        if r.returncode != 0:
                            return r.returncode
                    py = py_neutro
                r = subprocess.run([str(py), "-m", "pip", "install", "psycopg[binary]"], stdout=sys.stderr)
                if r.returncode != 0:
                    return r.returncode
            except OSError as exc:
                print(f"[!!] no se pudo preparar el venv: {exc}", file=sys.stderr)
                return 1
            if not tiene_psycopg(py):
                print("[!!] pip termino pero psycopg no se puede importar", file=sys.stderr)
                return 1
            print(f"[ok] psycopg instalado en {py}", file=sys.stderr)
        if tiene_firestore(py):
            print(f"[ok] google-cloud-firestore ya presente en {py}", file=sys.stderr)
        elif py.parent.resolve() != _bin_python(venv_neutro()).parent.resolve():
            print("[!!] google-cloud-firestore va en el venv neutro, no en este Python: corre de nuevo "
                  "entorno.py --instalar-deps cuando el venv exista", file=sys.stderr)
            return 1
        else:
            r = subprocess.run([str(py), "-m", "pip", "install", "google-cloud-firestore>=2.19"],
                               stdout=sys.stderr)
            if r.returncode != 0 or not tiene_firestore(py):
                print("[!!] no se pudo instalar google-cloud-firestore", file=sys.stderr)
                return 1
            print(f"[ok] google-cloud-firestore instalado en {py}", file=sys.stderr)

    if args.shell:
        for key, value in (("H", h), ("PY", py), ("HARNESS_HOST", host), ("HARNESS_PYTHON", py)):
            print(f"export {key}={shlex.quote(str(value))}")
        return 0

    if args.powershell:
        for key, value in (("H", h), ("PY", py), ("env:HARNESS_HOST", host), ("env:HARNESS_PYTHON", py)):
            literal = str(value).replace("'", "''")
            print(f"${key} = '{literal}'")
        return 0

    so = "Windows" if ES_WINDOWS else sys.platform
    print(f"SO            : {so}")
    print(f"HARNESS_HOST  : {host}")
    if host == "hermes":
        print(f"HERMES_HOME   : {hermes_home() or '(no encontrado)'}")
    print(f"H  (scripts)  : {h}")
    print(f"PY (python)   : {py or '(no encontrado)'}")

    ok = tiene_psycopg(py)
    print(f"psycopg (hub) : {'ok' if ok else 'FALTA -> --instalar-deps; gates locales disponibles'}")
    print(f"firestore     : {'ok' if tiene_firestore(py) else 'FALTA -> --instalar-deps (solo proyectos con harness/proyecto.toml)'}")
    # Solo es un error si declaras que necesitas el hub: quien usa unicamente los
    # gates locales no debe recibir exit!=0 permanente de un diagnostico correcto.
    return 0 if (ok or not args.hub) else 1


if __name__ == "__main__":
    raise SystemExit(main())
