#!/usr/bin/env python3
"""Utilidades de seguridad OWASP para harness-flow (versiones, ZAP DAST, diff).

Concentra tres piezas que usan stack.py, gate.py y revision.py:
  1. Comparacion semantica de versiones minimas (sin comparacion lexicografica).
  2. Reescritura de URL local para Docker Desktop y parseo de alertas OWASP ZAP
     (JSON `-J` con respaldo sobre stdout; alertas High => status='failed').
  3. Escaneo ligero de secretos hardcodeados y deteccion de manifiestos de
     dependencias tocados sobre el diff de la feature (monorepo y multi-repo).
     Nunca imprime el valor del secreto encontrado: solo archivo, linea y regla.
  4. Registro de la auditoria de dependencias de una feature (`stack.py auditar
     --feature`): que dijo el escaner y sobre que manifiestos. `gate.py close`
     no cierra una feature que toco dependencias sin esa auditoria vigente.

Las etiquetas OWASP son del Top 10:2025 y llevan el ano: la numeracion cambio
respecto de 2021 (secretos A07, inyeccion A05, cadena de suministro A03).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse, urlunparse


# --- 1. Comparacion semantica de versiones ----------------------------------

def parse_version(ver: str) -> tuple[int, ...]:
    """Extrae tupla numerica de una cadena de version ('^19.2.1' -> (19, 2, 1))."""
    return tuple(int(x) for x in re.findall(r"\d+", str(ver or "")))


def version_menor(actual: str, minima: str) -> bool:
    """True si `actual` es estrictamente menor que `minima`.

    Si `actual` declara menos segmentos que `minima` (ej. '8.0' contra '8.0.0',
    o '1.23' contra '1.23.0'), compara contra el prefijo de igual largo para no
    reportar la version minima misma como inferior.
    """
    det = parse_version(actual)
    req = parse_version(minima)
    if not det or not req:
        return False
    return det < req[:len(det)]


# --- 2. OWASP ZAP DAST (URL Docker + parseo de alertas) ---------------------

_ZAP_RISK_MAP = {
    "3": "High",
    "2": "Medium",
    "1": "Low",
    "0": "Informational",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "informational": "Informational",
    "info": "Informational",
}

_LOCALHOST_HOSTS = frozenset({"localhost", "127.0.0.1", "0.0.0.0", "::1"})


def es_url_localhost(url: str) -> bool:
    try:
        host = (urlparse(url).hostname or "").lower()
    except ValueError:
        return False
    return host in _LOCALHOST_HOSTS


def reescribir_url_docker(url: str, plataforma: str | None = None) -> str:
    """En macOS/Windows (Docker Desktop), localhost dentro del contenedor es el
    propio contenedor ZAP, no el host: reescribe a host.docker.internal.
    """
    plat = plataforma if plataforma is not None else sys.platform
    if plat not in ("darwin", "win32"):
        return url
    try:
        parsed = urlparse(url)
    except ValueError:
        return url
    host = (parsed.hostname or "").lower()
    if host not in _LOCALHOST_HOSTS:
        return url
    netloc = "host.docker.internal"
    if parsed.port is not None:
        netloc = f"{netloc}:{parsed.port}"
    if parsed.username:
        auth = parsed.username + (f":{parsed.password}" if parsed.password else "")
        netloc = f"{auth}@{netloc}"
    return urlunparse(parsed._replace(netloc=netloc))


def parsear_reporte_zap_json(data: dict[str, Any]) -> dict[str, Any]:
    """Parsea el JSON generado por `zap-api-scan.py -J` / `zap-baseline.py -J`."""
    counts = {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    high_alerts: list[dict[str, Any]] = []
    vistas_high: set[str] = set()

    sites = data.get("site") or []
    if isinstance(sites, dict):
        sites = [sites]
    for site in sites:
        if not isinstance(site, dict):
            continue
        for alert in site.get("alerts") or []:
            if not isinstance(alert, dict):
                continue
            raw_risk = str(alert.get("riskcode", "")).strip()
            level = _ZAP_RISK_MAP.get(raw_risk)
            if not level:
                riskdesc = str(alert.get("riskdesc", "")).strip().split(" ", 1)[0].lower()
                level = _ZAP_RISK_MAP.get(riskdesc, "Informational")
            counts[level] += 1
            if level == "High":
                nombre = str(alert.get("name") or alert.get("alert") or "Alerta High sin nombre").strip()
                if nombre not in vistas_high:
                    vistas_high.add(nombre)
                    high_alerts.append({
                        "name": nombre,
                        "cweid": str(alert.get("cweid") or ""),
                        "count": str(alert.get("count") or "1"),
                    })
    return {"counts": counts, "high_alerts": high_alerts, "source": "json"}


_ZAP_FAIL_NEW_RE = re.compile(r"FAIL-NEW:\s*(\d+)", re.IGNORECASE)
_ZAP_FAIL_INPROG_RE = re.compile(r"FAIL-INPROG:\s*(\d+)", re.IGNORECASE)
_ZAP_WARN_NEW_RE = re.compile(r"WARN-NEW:\s*(\d+)", re.IGNORECASE)
_ZAP_WARN_INPROG_RE = re.compile(r"WARN-INPROG:\s*(\d+)", re.IGNORECASE)
_ZAP_INFO_RE = re.compile(r"\bINFO:\s*(\d+)", re.IGNORECASE)
_ZAP_HIGH_LINE_RE = re.compile(
    r"^\s*(?:FAIL-NEW|FAIL-INPROG):\s+(.+?)(?:\s+\[\d+\])?\s*$"
    r"|^\s*(?:WARN-NEW|FAIL-NEW).*?\bHigh\b.*?:\s*(.+?)\s*$",
    re.IGNORECASE,
)


def parsear_salida_zap_texto(output: str) -> dict[str, Any]:
    """Respaldo sobre stdout de ZAP cuando el reporte JSON no existe."""
    counts = {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}
    high_alerts: list[dict[str, Any]] = []
    txt = output or ""

    m_fn = _ZAP_FAIL_NEW_RE.search(txt)
    m_fi = _ZAP_FAIL_INPROG_RE.search(txt)
    m_wn = _ZAP_WARN_NEW_RE.search(txt)
    m_wi = _ZAP_WARN_INPROG_RE.search(txt)
    m_in = _ZAP_INFO_RE.search(txt)

    fail_total = (int(m_fn.group(1)) if m_fn else 0) + (int(m_fi.group(1)) if m_fi else 0)
    warn_total = (int(m_wn.group(1)) if m_wn else 0) + (int(m_wi.group(1)) if m_wi else 0)
    info_total = int(m_in.group(1)) if m_in else 0

    counts["High"] = fail_total
    counts["Medium"] = warn_total
    counts["Informational"] = info_total

    vistas: set[str] = set()
    for ln in txt.splitlines():
        m = _ZAP_HIGH_LINE_RE.match(ln)
        if not m:
            continue
        nombre = (m.group(1) or m.group(2) or "").strip()
        if nombre and not nombre.isdigit() and nombre not in vistas:
            vistas.add(nombre)
            high_alerts.append({"name": nombre, "cweid": "", "count": "1"})
    if high_alerts and counts["High"] < len(high_alerts):
        counts["High"] = len(high_alerts)

    parsed_summary = any(x is not None for x in (m_fn, m_fi, m_wn, m_wi, m_in)) or bool(high_alerts)
    return {
        "counts": counts,
        "high_alerts": high_alerts,
        "source": "stdout" if parsed_summary else "none",
    }


def evaluar_dast_zap(
    exit_code: int,
    output: str,
    report_json: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Determina veredicto DAST ('passed' | 'warnings' | 'failed' | 'error').

    Regla acordada (references/seguridad-owasp-y-zap.md):
      - Alertas High > 0 => 'failed' (bloquea `stack.py auditar` con exit 1).
      - Alertas Medium/Low > 0 sin High => 'warnings' (no cambia exit de SCA).
      - exit_code != 0 sin resumen ni JSON parseable => 'error' (Docker/target caido).
      - exit_code == 0 y sin alertas => 'passed'.
    """
    parsed = parsear_reporte_zap_json(report_json) if isinstance(report_json, dict) else parsear_salida_zap_texto(output)
    counts = parsed["counts"]
    high_alerts = parsed["high_alerts"]

    if counts["High"] > 0:
        status = "failed"
    elif counts["Medium"] > 0 or counts["Low"] > 0:
        status = "warnings"
    elif exit_code == 0:
        status = "passed"
    elif parsed["source"] == "none":
        status = "error"
    else:
        status = "warnings"

    return {
        "status": status,
        "alerts": counts,
        "high_alerts": high_alerts,
        "source": parsed["source"],
    }


# --- 3. Escaneo ligero de secretos y manifiestos de dependencias en diff ----

_IGNORE_MARKER = "harness-ignore-secret"

# Patrones de alta precision (prefijos reales de proveedor / claves privadas).
_SECRET_PATTERNS_STRICT: tuple[tuple[str, re.Pattern], ...] = (
    ("clave privada PEM/OpenSSH", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY-----")),
    ("AWS Access Key ID", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{22,}\b")),
    ("GitLab PAT", re.compile(r"\bglpat-[A-Za-z0-9\-_]{20,}\b")),
    ("Stripe Live Key", re.compile(r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b")),
    ("Slack Token", re.compile(r"\bxox[baprs]-[0-9]{10,}-[A-Za-z0-9-]{10,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z\-_]{35}\b")),
    ("LLM Provider Key (Anthropic/OpenAI/xAI)", re.compile(r"\b(?:sk-ant-[A-Za-z0-9\-_]{20,}|sk-proj-[A-Za-z0-9\-_]{20,}|xai-[A-Za-z0-9]{30,})\b")),
)

# Patrones contextuales (solo en archivos de codigo/config, excluyendo tests/docs/examples).
_SECRET_CONNSTR_RE = re.compile(
    r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?|mssql)://[^:\s/@\"']+:([^@\s$%{}\"'`]{8,})@([^\s/\"'`]+)",
    re.IGNORECASE,
)
_SECRET_ASSIGN_RE = re.compile(
    r"""(?i)\b(?:api[_-]?key|secret[_-]?key|client[_-]?secret|jwt[_-]?secret|signing[_-]?key|access[_-]?token|auth[_-]?token|private[_-]?key|db[_-]?password|database[_-]?password)\b\s*[:=]\s*["']([^"'\s]{12,})["']"""
)

_PLACEHOLDER_RE = re.compile(
    r"(?:example|dummy|fake|test|sample|changeme|placeholder|your[_-]|replace[_-]?me|redacted|"
    r"secret[_-]?here|token[_-]?here|password|postgres|localhost|127\.0\.0\.1|\$\{|\{\{|xxxx|0000|123456)",
    re.IGNORECASE,
)
_LOCAL_DB_HOSTS = frozenset({"localhost", "127.0.0.1", "postgres", "db", "mysql", "mongo", "redis", "sqlserver", "host.docker.internal"})

_NON_PROD_FILE_RE = re.compile(
    r"(?:^|/)(?:tests?|__tests__|spec|fixtures?|mocks?|docs?|examples?)/"
    r"|(?:_test\.go|\.test\.[jt]sx?|\.spec\.[jt]sx?|Tests?\.cs|Test\.java|Test\.kt|Tests?\.swift)$"
    r"|\.(?:md|txt|rst|example|sample|template)$"
    r"|(?:^|/)\.env\.example$",
    re.IGNORECASE,
)

# Manifiestos y lockfiles de dependencias de los 17 stacks.
_DEP_EXACT_NAMES = frozenset({
    "go.mod", "go.sum",
    "package.json", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
    "cargo.toml", "cargo.lock",
    "directory.packages.props", "packages.lock.json", "nuget.config",
    "pom.xml", "build.gradle", "build.gradle.kts", "libs.versions.toml",
    "pyproject.toml", "poetry.lock", "uv.lock", "pipfile", "pipfile.lock",
    "package.swift", "package.resolved",
    ".terraform.lock.hcl",
})


def es_archivo_dependencias(ruta_rel: str) -> bool:
    """True si `ruta_rel` corresponde a un manifiesto o lockfile de dependencias."""
    nombre = Path(ruta_rel).name.lower()
    if nombre in _DEP_EXACT_NAMES:
        return True
    if nombre.endswith(".csproj") or nombre.endswith(".fsproj"):
        return True
    if re.fullmatch(r"requirements(?:[-_.\w]*)?\.txt", nombre):
        return True
    return False


def _es_placeholder(valor: str) -> bool:
    if not valor or _PLACEHOLDER_RE.search(valor):
        return True
    if len(set(valor)) <= 3:  # ej. 'aaaaaaaaaaaa'
        return True
    return False


_HUNK_HEADER_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_MAX_UNTRACKED_BYTES = 2 * 1024 * 1024
_GIT_C_ESCAPES = {
    "a": b"\a", "b": b"\b", "f": b"\f", "n": b"\n",
    "r": b"\r", "t": b"\t", "v": b"\v", "\\": b"\\", '"': b'"',
}


def _desescapar_ruta_git(texto: str) -> str:
    """Decodifica una ruta C-quoted emitida por git (p. ej. `"b/dise\\303\\261o.ts"`)."""
    buf = bytearray()
    i, n = 0, len(texto)
    while i < n:
        ch = texto[i]
        if ch == "\\" and i + 1 < n:
            nxt = texto[i + 1]
            if nxt in _GIT_C_ESCAPES:
                buf.extend(_GIT_C_ESCAPES[nxt])
                i += 2
                continue
            if "0" <= nxt <= "7":
                j = i + 1
                while j < n and j < i + 4 and "0" <= texto[j] <= "7":
                    j += 1
                buf.append(int(texto[i + 1:j], 8) & 0xFF)
                i = j
                continue
        buf.extend(ch.encode("utf-8", errors="replace"))
        i += 1
    return buf.decode("utf-8", errors="replace")


def _decodificar_ruta_diff(raw_ppp: str) -> str | None:
    """Extrae la ruta destino de una cabecera `+++ ...` de unified diff; None para `/dev/null`."""
    resto = raw_ppp[4:]
    if resto.startswith("/dev/null"):
        return None
    if resto.startswith('"'):
        # Buscar comilla de cierre sin escapar
        i, n = 1, len(resto)
        while i < n:
            if resto[i] == "\\" and i + 1 < n:
                i += 2
                continue
            if resto[i] == '"':
                break
            i += 1
        ruta = _desescapar_ruta_git(resto[1:i])
    else:
        ruta = resto.split("\t", 1)[0].strip()
    if ruta == "/dev/null":
        return None
    if ruta.startswith("b/"):
        return ruta[2:]
    return None


def iterar_diff_unificado(diff_text: str) -> tuple[list[str], list[tuple[str, int, str]]]:
    """Parsea un unified diff con maquina de estados de hunk exacta.

    Devuelve `(archivos_destino, [(archivo, num_linea, contenido_linea), ...])`.
    Soporta:
    - Rutas no-ASCII C-quoted (`+++ "b/..."`) y sin comillas (`+++ b/...`).
    - Lineas de codigo agregadas que empiezan por `++` (`+++...` dentro del hunk).
    - Lineas `\\ No newline at end of file` sin desfasar el contador de linea.
    """
    archivos: list[str] = []
    archivos_vistos: set[str] = set()
    agregadas: list[tuple[str, int, str]] = []

    archivo_actual: str | None = None
    linea_actual = 0
    en_hunk = False
    restantes_old = 0
    restantes_new = 0

    for raw in (diff_text or "").splitlines():
        if en_hunk:
            if raw.startswith("\\"):
                continue
            if raw.startswith("+") and restantes_new > 0:
                if archivo_actual is not None:
                    agregadas.append((archivo_actual, linea_actual, raw[1:]))
                linea_actual += 1
                restantes_new -= 1
                if restantes_old == 0 and restantes_new == 0:
                    en_hunk = False
                continue
            if raw.startswith("-") and restantes_old > 0:
                restantes_old -= 1
                if restantes_old == 0 and restantes_new == 0:
                    en_hunk = False
                continue
            if raw.startswith(" ") and restantes_old > 0 and restantes_new > 0:
                linea_actual += 1
                restantes_old -= 1
                restantes_new -= 1
                if restantes_old == 0 and restantes_new == 0:
                    en_hunk = False
                continue
            # Hunk sintetico truncado o cabecera inesperada: salir del hunk y reprocesar.
            en_hunk = False
            restantes_old = 0
            restantes_new = 0

        if raw.startswith("diff --git "):
            archivo_actual = None
            linea_actual = 0
            continue
        if raw.startswith("+++ "):
            archivo_actual = _decodificar_ruta_diff(raw)
            linea_actual = 0
            if archivo_actual and archivo_actual not in archivos_vistos:
                archivos_vistos.add(archivo_actual)
                archivos.append(archivo_actual)
            continue
        if raw.startswith("@@ "):
            m = _HUNK_HEADER_RE.match(raw)
            if m:
                restantes_old = int(m.group(2)) if m.group(2) is not None else 1
                linea_actual = int(m.group(3))
                restantes_new = int(m.group(4)) if m.group(4) is not None else 1
                en_hunk = (restantes_old > 0 or restantes_new > 0)
            else:
                m2 = re.search(r"\+(\d+)", raw)
                linea_actual = int(m2.group(1)) if m2 else 0
            continue

    return archivos, agregadas


def escanear_diff_seguridad(diff_text: str, prefijo_repo: str = "") -> dict[str, Any]:
    """Analiza un unified diff buscando secretos en lineas agregadas y cambios en dependencias.

    Devuelve:
      {
        "secrets": [{"file": str, "line": int, "rule": str}],
        "dep_files": [str, ...],
      }
    Nunca incluye el valor del secreto en el resultado.
    """
    secrets: list[dict[str, Any]] = []
    archivos, agregadas = iterar_diff_unificado(diff_text)
    dep_files = [a for a in archivos if es_archivo_dependencias(a)]

    for archivo_actual, num, linea in agregadas:
        if _IGNORE_MARKER in linea:
            continue
        etiqueta = f"{prefijo_repo}/{archivo_actual}" if prefijo_repo else archivo_actual
        encontrado = False
        for nombre_regla, patron in _SECRET_PATTERNS_STRICT:
            m = patron.search(linea)
            if m and not _es_placeholder(m.group(0)):
                secrets.append({"file": etiqueta, "line": num, "rule": nombre_regla})
                encontrado = True
                break
        if encontrado:
            continue
        if _NON_PROD_FILE_RE.search(archivo_actual):
            continue
        m_cs = _SECRET_CONNSTR_RE.search(linea)
        if m_cs:
            pwd, host = m_cs.group(1), m_cs.group(2).split(":", 1)[0].lower()
            if host not in _LOCAL_DB_HOSTS and not _es_placeholder(pwd):
                secrets.append({"file": etiqueta, "line": num, "rule": "credencial en cadena de conexion"})
                continue
        m_as = _SECRET_ASSIGN_RE.search(linea)
        if m_as and not _es_placeholder(m_as.group(1)):
            secrets.append({"file": etiqueta, "line": num, "rule": "secreto/token hardcodeado"})

    return {"secrets": secrets, "dep_files": dep_files}


def _diff_untracked_repo(repo: Path) -> str:
    """Sintetiza un unified diff con los archivos sin trackear (no ignorados) del working tree."""
    import subprocess
    try:
        r = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-files", "--others", "--exclude-standard", "-z"],
            cwd=str(repo), capture_output=True, timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if r.returncode != 0 or not r.stdout:
        return ""
    bloques: list[str] = []
    for raw_rel in r.stdout.split(b"\x00"):
        if not raw_rel:
            continue
        rel = raw_rel.decode("utf-8", errors="replace").replace("\\", "/")
        ruta = repo / rel
        try:
            if not ruta.is_file() or ruta.is_symlink():
                continue
            if ruta.stat().st_size > _MAX_UNTRACKED_BYTES:
                continue
            datos = ruta.read_bytes()
        except OSError:
            continue
        if b"\x00" in datos:
            continue
        lineas = datos.decode("utf-8", errors="replace").splitlines()
        if not lineas:
            continue
        bloques.append(f"diff --git a/{rel} b/{rel}")
        bloques.append("--- /dev/null")
        bloques.append(f"+++ b/{rel}")
        bloques.append(f"@@ -0,0 +1,{len(lineas)} @@")
        bloques.extend(f"+{ln}" for ln in lineas)
    return "\n".join(bloques) + ("\n" if bloques else "")


def _git_diff_repo_ext(
    repo: Path,
    base: str,
    head: str = "HEAD",
    *,
    incluir_working_tree: bool = False,
    permitir_fallback_base: bool = False,
) -> tuple[str, str | None]:
    """Diff base..head (o base..working_tree) con deteccion de errores de medicion.

    Devuelve `(diff_text, error_medicion)`.
    """
    import subprocess
    if not repo.is_dir():
        return "", f"repositorio inexistente: {repo}"
    try:
        r_git = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            cwd=str(repo), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=15,
        )
        if r_git.returncode != 0:
            return "", None  # no es un repo git

        candidatos = [base]
        if permitir_fallback_base:
            for alt in (f"origin/{base}", "main", "origin/main", "master", "origin/master"):
                if alt not in candidatos:
                    candidatos.append(alt)

        base_resuelta: str | None = None
        for cand in candidatos:
            rv = subprocess.run(
                ["git", "rev-parse", "--verify", "--quiet", f"{cand}^{{commit}}"],
                cwd=str(repo), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=15,
            )
            if rv.returncode == 0 and rv.stdout.strip():
                base_resuelta = cand
                break

        if base_resuelta is None:
            r_head = subprocess.run(
                ["git", "rev-parse", "--verify", "--quiet", f"{head}^{{commit}}"],
                cwd=str(repo), capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=15,
            )
            if r_head.returncode != 0:
                # Repo vacio sin commits todavia: si hay working tree untracked, escanearlo.
                if incluir_working_tree:
                    return _diff_untracked_repo(repo), None
                return "", None
            return "", f"no se pudo resolver la rama base '{base}' en {repo.name}"

        r_mb = subprocess.run(
            ["git", "merge-base", base_resuelta, head],
            cwd=str(repo), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=30,
        )
        ref = r_mb.stdout.strip() if r_mb.returncode == 0 and r_mb.stdout.strip() else base_resuelta
        cmd = ["git", "-c", "core.quotepath=false", "diff", "--no-ext-diff", "--no-textconv", "-U0", ref]
        if not incluir_working_tree:
            cmd.append(head)
        cmd.append("--")
        r = subprocess.run(
            cmd, cwd=str(repo), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=60,
        )
        if r.returncode != 0:
            detalle = (r.stderr or r.stdout).strip().splitlines()[:1]
            return "", f"git diff fallo en {repo.name}: {detalle[0] if detalle else f'exit {r.returncode}'}"
        diff_total = r.stdout
        if incluir_working_tree:
            untracked = _diff_untracked_repo(repo)
            if untracked:
                diff_total = (diff_total + ("\n" if diff_total and not diff_total.endswith("\n") else "") + untracked)
        return diff_total, None
    except (OSError, subprocess.TimeoutExpired) as exc:
        return "", f"no se pudo ejecutar git diff en {repo.name}: {exc}"


def _git_diff_repo(repo: Path, base: str, head: str = "HEAD") -> str:
    """Diff base..head de un repo git; cadena vacia si no se puede resolver."""
    diff, _ = _git_diff_repo_ext(repo, base, head, incluir_working_tree=False, permitir_fallback_base=False)
    return diff


def auditar_diff_feature(p: dict, data: dict, f: dict) -> dict[str, Any]:
    """Audita el diff real de la feature (monorepo o multi-repo).

    Devuelve:
      {
        "secrets": [{"file", "line", "rule"}],
        "deps_por_repo": [{"repo_name", "repo_path", "files": [...]}],
        "errores_medicion": [str, ...],
        "diffs": [(prefijo_repo, diff_text), ...],   # para quien necesita mirar el diff (normas.materias_detectadas)
      }
    """
    secrets: list[dict[str, Any]] = []
    deps_por_repo: list[dict[str, Any]] = []
    errores_medicion: list[str] = []
    diffs: list[tuple[str, str]] = []

    if "multi_repo" in f:
        try:
            from multirepo import check_registered
            manifest = check_registered(p, f, data.get("rules") or {})
        except Exception as exc:
            return {
                "secrets": [],
                "deps_por_repo": [],
                "errores_medicion": [f"multi-repo invalido al auditar diff: {exc}"],
                "diffs": [],
            }
        for row in manifest.get("repos") or []:
            ruta = Path(row["repo"])
            nombre = row.get("microservicio") or ruta.name
            diff, err = _git_diff_repo_ext(ruta, row["base_sha"], row["source_sha"])
            if err:
                errores_medicion.append(err)
                continue
            if not diff:
                continue
            diffs.append((nombre, diff))
            res = escanear_diff_seguridad(diff, prefijo_repo=nombre)
            secrets.extend(res["secrets"])
            if res["dep_files"]:
                # El arbol que tiene las dependencias de la feature es su worktree, no el
                # repo parado en la rama de integracion: ahi se audita.
                wt = row.get("worktree")
                arbol_dep = Path(wt) if wt and Path(wt).is_dir() else ruta
                deps_por_repo.append({"repo_name": nombre, "repo_path": str(arbol_dep), "files": res["dep_files"]})
        return {"secrets": secrets, "deps_por_repo": deps_por_repo, "errores_medicion": errores_medicion,
                "diffs": diffs}

    wt = f.get("worktree")
    arbol = Path(wt) if wt and Path(wt).is_dir() else Path(p["root"])
    base_explicita = bool(f.get("base_sha") or f.get("base_branch"))
    base = (
        f.get("base_sha")
        or f.get("base_branch")
        or (data.get("rules") or {}).get("rama_base")
        or "develop"
    )
    diff, err = _git_diff_repo_ext(
        arbol, base, "HEAD",
        incluir_working_tree=True,
        permitir_fallback_base=not base_explicita,
    )
    if err:
        errores_medicion.append(err)
        return {"secrets": [], "deps_por_repo": [], "errores_medicion": errores_medicion, "diffs": []}
    if not diff:
        return {"secrets": [], "deps_por_repo": [], "errores_medicion": [], "diffs": []}
    res = escanear_diff_seguridad(diff)
    secrets.extend(res["secrets"])
    if res["dep_files"]:
        deps_por_repo.append({"repo_name": arbol.name, "repo_path": str(arbol), "files": res["dep_files"]})
    return {"secrets": secrets, "deps_por_repo": deps_por_repo, "errores_medicion": errores_medicion,
            "diffs": [("", diff)]}


# --- 4. Auditoria de dependencias registrada por feature --------------------

SECRETOS_ID = "sin-secretos"
ETIQUETA_SECRETOS = "OWASP A07:2025"
ETIQUETA_DEPENDENCIAS = "OWASP A03:2025"
_DIRS_AJENOS = frozenset({".git", "node_modules", "vendor", "target", "dist", "build", ".venv", "venv",
                          "__pycache__", ".gradle", "bin", "obj"})


def archivos_dependencias(repo: Path) -> list[str]:
    """Manifiestos y lockfiles del repo, relativos y ordenados. Sin git, recorre el arbol."""
    import os
    import subprocess
    repo = Path(repo)
    rels: set[str] = set()
    try:
        r = subprocess.run(
            ["git", "-c", "core.quotepath=false", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=str(repo), capture_output=True, timeout=60,
        )
        salida = r.stdout if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        salida = None
    if salida is not None:
        for raw in salida.split(b"\x00"):
            rel = raw.decode("utf-8", errors="replace").replace("\\", "/")
            if rel and es_archivo_dependencias(rel) and (repo / rel).is_file():
                rels.add(rel)
    else:
        for base, dirs, files in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in _DIRS_AJENOS]
            for nombre in files:
                if es_archivo_dependencias(nombre):
                    rels.add((Path(base) / nombre).relative_to(repo).as_posix())
    return sorted(rels)


def firma_dependencias(repo: Path) -> str | None:
    """Huella de los manifiestos y lockfiles del repo. None si no tiene ninguno.

    La auditoria vale para las dependencias con las que se corrio: si un
    manifiesto cambia despues, la huella cambia y la auditoria ya no cuenta.
    """
    import hashlib
    repo = Path(repo)
    rels = archivos_dependencias(repo)
    if not rels:
        return None
    h = hashlib.sha256()
    for rel in rels:
        try:
            contenido = (repo / rel).read_bytes()
        except OSError:
            contenido = b""
        h.update(rel.encode("utf-8") + b"\x00" + hashlib.sha256(contenido).digest())
    return h.hexdigest()[:32]


def _clave_repo(repo) -> str:
    return str(Path(repo).resolve())


def registrar_auditoria(f: dict, repo: Path, estado: str, comando: str | None, cuando: str,
                        aceptada: dict | None = None) -> dict:
    """Deja en la feature que dijo el escaner sobre `repo` y con que dependencias."""
    reg = {"estado": estado, "firma": firma_dependencias(repo), "at": cuando, "comando": comando or ""}
    if aceptada:
        reg["aceptada"] = aceptada
    f.setdefault("auditoria_deps", {})[_clave_repo(repo)] = reg
    return reg


def linea_auditoria(f: dict, dep: dict, *extra: str) -> str:
    """El comando listo para pegar que audita las dependencias de `dep` y lo registra en la feature."""
    import normas
    return normas.comando("stack.py", "auditar", "--repo", dep["repo_path"], "--feature", str(f["id"]), *extra)


def estado_auditoria(f: dict, dep: dict) -> tuple[bool, str]:
    """(vale, texto) para un repo cuyo diff toco dependencias.

    Vale si el escaner corrio limpio sobre las dependencias actuales, o si el
    usuario acepto con su SI un resultado que no es limpio (escaner ausente,
    vulnerabilidad heredada). Lo demas no es un verde.
    """
    nombre = dep["repo_name"]
    reg = (f.get("auditoria_deps") or {}).get(_clave_repo(dep["repo_path"]))
    cmd = linea_auditoria(f, dep)
    if not isinstance(reg, dict):
        return False, (f"el diff en {nombre} toco dependencias y nadie corrio el escaner sobre ellas. "
                       f"Corre: {cmd}")
    if reg.get("firma") != firma_dependencias(Path(dep["repo_path"])):
        return False, (f"las dependencias de {nombre} cambiaron despues de la auditoria del {reg.get('at')}: "
                       f"ese resultado habla de otros manifiestos. Vuelve a correr: {cmd}")
    estado = reg.get("estado")
    if estado == "limpio":
        return True, ""
    acc = reg.get("aceptada")
    if isinstance(acc, dict) and acc.get("por") and acc.get("motivo"):
        return True, (f"auditoria de dependencias de {nombre} '{estado}', aceptada por {acc['por']}: "
                      f"{acc['motivo']}")
    que = ("el escaner reporto vulnerabilidades" if estado == "hallazgos"
           else "la auditoria no se pudo medir (escaner ausente o repo sin stack)")
    return False, (f"{que} en {nombre}. Corrige o instala el escaner y vuelve a correr: {cmd}\n"
                   "       Si el USUARIO decide cerrar igual (vulnerabilidad heredada, sin escaner en esta "
                   "maquina), preguntale por formulario y, con su SI: "
                   + linea_auditoria(f, dep, "--aceptar", "<motivo>", "--yes", "--por", "<su nombre>"))
