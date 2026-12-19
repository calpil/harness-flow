#!/usr/bin/env python3
"""Lifecycle hooks nativos de Antigravity (AGY) para harness-flow.

Cumple estrictamente el contrato protojson camelCase de `hooks.json`:
  - `session-start`: si el workspace es un proyecto harness-flow, inyecta un
    `systemMessage` compacto recordando arrancar con `estado.py`, el perfil
    arquitectonico activo (o pedirlo una vez en `ask_question`) y los modelos
    Gemini 4 del flujo. Si no es un proyecto harness-flow devuelve `{}`.
  - `pre-tool-use`: en proyectos harness-flow bloquea (`"decision": "deny"`)
    ediciones directas sobre rutas protegidas del usuario (`docs/prd/**`,
    `docs/sdd.md`, `docs/constitution.md`, `.env`) y secretos hardcodeados
    (`sin-secretos`, OWASP A07:2025) sin imprimir jamas el valor del secreto.

Sin red, sin dependencias externas, ejecucion rapida (<30ms).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import seguridad  # noqa: E402

_RUTAS_PROTEGIDAS_EXACTAS = frozenset({
    "docs/sdd.md",
    "docs/constitution.md",
    ".env",
})
_PREFIJOS_PROTEGIDOS = ("docs/prd/",)
_ENV_PERMITIDOS = frozenset({
    ".env.example",
    ".env.sample",
    ".env.template",
    ".env.dist",
})


def _leer_payload() -> dict[str, Any]:
    try:
        crudo = sys.stdin.read()
        if not crudo.strip():
            return {}
        data = json.loads(crudo)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _buscar_raiz_harness(inicio: Path) -> tuple[Path | None, str | None]:
    """Devuelve `(raiz, modo)` con modo `'local'` o `'firestore'`; `(None, None)` si no hay arnes."""
    try:
        cur = inicio.expanduser().resolve()
    except OSError:
        return None, None
    if cur.is_file():
        cur = cur.parent
    for d in (cur, *cur.parents):
        if (d / "harness" / "proyecto.toml").is_file():
            return d, "firestore"
        if (d / "harness" / "feature_list.json").is_file():
            return d, "local"
    return None, None


def _cwd_desde_payload(payload: dict[str, Any]) -> Path | None:
    for cand in (payload.get("cwd"), *(payload.get("workspacePaths") or [])):
        if isinstance(cand, str) and cand.strip():
            p = Path(cand).expanduser()
            if p.exists():
                return p
    return None


def _buscar_raiz_git(inicio: Path) -> Path | None:
    """Devuelve la raiz de un repo o worktree git (donde existe `.git` archivo o carpeta)."""
    try:
        cur = inicio.expanduser().resolve()
    except OSError:
        return None
    if cur.is_file():
        cur = cur.parent
    for d in (cur, *cur.parents):
        if (d / ".git").exists():
            return d
    return None


def _ruta_skill() -> Path:
    """Conserva `PLUGIN_ROOT` o el symlink del host (no resuelve hacia `~/.hermes`)."""
    env_root = (os.environ.get("PLUGIN_ROOT") or "").strip()
    if env_root:
        return Path(env_root).expanduser()
    return Path(__file__).absolute().parent.parent


def _es_env_protegido(nombre: str) -> bool:
    low = nombre.lower()
    if low == ".env":
        return True
    return low.startswith(".env.") and low not in _ENV_PERMITIDOS


def _es_ruta_protegida(rel_posix: str) -> bool:
    norm = rel_posix.strip()
    while norm.startswith("./"):
        norm = norm[2:]
    if norm in _RUTAS_PROTEGIDAS_EXACTAS:
        return True
    if any(norm.startswith(pref) for pref in _PREFIJOS_PROTEGIDOS):
        return True
    partes = norm.split("/")
    if _es_env_protegido(partes[-1]):
        return True
    return False


def _extraer_ruta_destino(args: dict[str, Any], cwd: Path | None) -> Path | None:
    for clave in ("Path", "TargetFile", "AbsolutePath", "file_path", "path"):
        val = args.get(clave)
        if isinstance(val, str) and val.strip():
            p = Path(val).expanduser()
            if not p.is_absolute() and cwd is not None:
                p = cwd / p
            return p.resolve()
    return None


def _extraer_texto_escrito(args: dict[str, Any]) -> str:
    bloques: list[str] = []
    for clave in ("Content", "Replacement", "ReplacementContent", "CodeContent", "content"):
        val = args.get(clave)
        if isinstance(val, str) and val:
            bloques.append(val)
    for lista_k, sub_k in (("Edits", "Replacement"), ("ReplacementChunks", "ReplacementContent")):
        items = args.get(lista_k)
        if isinstance(items, list):
            for it in items:
                if isinstance(it, dict) and isinstance(it.get(sub_k), str):
                    bloques.append(it[sub_k])
    return "\n".join(bloques)


def _diff_sintetico(rel_posix: str, texto: str) -> str:
    lineas = texto.splitlines()
    if not lineas:
        return ""
    encabezado = [
        f"diff --git a/{rel_posix} b/{rel_posix}",
        "--- /dev/null",
        f"+++ b/{rel_posix}",
        f"@@ -0,0 +1,{len(lineas)} @@",
    ]
    return "\n".join(encabezado + [f"+{ln}" for ln in lineas]) + "\n"


def handle_session_start(payload: dict[str, Any]) -> dict[str, Any]:
    cwd = _cwd_desde_payload(payload)
    if cwd is None:
        return {}
    raiz, modo = _buscar_raiz_harness(cwd)
    if raiz is None:
        return {}

    proyecto = raiz.name
    perfil_txt = "sin definir (pregunta al usuario una vez en ask_question: microservices | serverless | hibrida)"
    if modo == "local":
        try:
            bk = json.loads((raiz / "harness" / "feature_list.json").read_text(encoding="utf-8"))
            if isinstance(bk, dict):
                proyecto = str(bk.get("project") or proyecto)
                perfil = (bk.get("rules") or {}).get("arquitectura_proyecto")
                if perfil:
                    perfil_txt = str(perfil)
        except (OSError, ValueError):
            pass
    else:
        perfil_txt = "en Firestore (consulta estado.py)"

    skill_dir = _ruta_skill()
    msg = (
        f"[harness-flow] Proyecto detectado: {proyecto} ({raiz}, almacén={modo}). "
        f"Perfil arquitectura: {perfil_txt}. "
        f"Antes de responder nada sustantivo ejecuta: "
        f"eval \"$(python3 {skill_dir}/scripts/entorno.py --shell)\" && \"$PY\" \"$H/estado.py\". "
        "Recuerda: rutas protegidas (docs/prd/**, docs/sdd.md, docs/constitution.md, .env) no se editan directo; "
        "usa ask_question para decisiones del usuario y respeta la politica Gemini 4 (Carbon High Producto/Leader, "
        "Neon High Implementer, Neon XHigh/High Revisor, Hydrogen Medium/Low Cierre/Estado)."
    )
    return {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": msg,
                }
            }
        ]
    }


def handle_pre_tool_use(payload: dict[str, Any]) -> dict[str, Any]:
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {"decision": "allow"}
    args = tool_call.get("args")
    if not isinstance(args, dict):
        return {"decision": "allow"}
    cwd = _cwd_desde_payload(payload)
    destino = _extraer_ruta_destino(args, cwd)
    if destino is None:
        return {"decision": "allow"}

    raiz, _ = _buscar_raiz_harness(destino.parent)
    if raiz is None and cwd is not None:
        raiz, _ = _buscar_raiz_harness(cwd)
    if raiz is None:
        return {"decision": "allow"}

    try:
        rel_posix = destino.relative_to(raiz.resolve()).as_posix()
    except ValueError:
        git_root = _buscar_raiz_git(destino.parent)
        if git_root is not None:
            try:
                rel_posix = destino.relative_to(git_root.resolve()).as_posix()
            except ValueError:
                rel_posix = destino.as_posix().lstrip("/")
        else:
            rel_posix = destino.as_posix().lstrip("/")
            # Incluso sin .git (ej. ruta temporal o carpeta hermana), protege sufijos docs/sdd.md y docs/prd/
            for marca in ("docs/prd/", "docs/sdd.md", "docs/constitution.md"):
                idx = rel_posix.find(marca)
                if idx != -1 and (idx == 0 or rel_posix[idx - 1] == "/"):
                    rel_posix = rel_posix[idx:]
                    break

    if _es_ruta_protegida(rel_posix):
        return {
            "decision": "deny",
            "reason": (
                f"[harness-flow] Ruta protegida del usuario ({rel_posix}): prohibido editarla directamente. "
                "Para PRD/SDD redacta docs/borrador-prd.md o docs/borrador-sdd.md y sella con "
                "`producto.py aprobar --doc prd|sdd --yes` tras el SI del usuario."
            ),
        }

    texto = _extraer_texto_escrito(args)
    if texto:
        diff = _diff_sintetico(rel_posix, texto)
        hallazgos = seguridad.escanear_diff_seguridad(diff).get("secrets") or []
        if hallazgos:
            regla = hallazgos[0].get("rule", "secreto hardcodeado")
            linea = hallazgos[0].get("line", 1)
            return {
                "decision": "deny",
                "reason": (
                    f"[harness-flow] Bloqueado por `sin-secretos` (OWASP A07:2025): posible {regla} "
                    f"en {rel_posix}:{linea}. Usa variables de entorno o Secret Manager; si es un valor "
                    "sintetico de prueba agrega `# harness-ignore-secret` en esa linea."
                ),
            }

    return {"decision": "allow"}


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    modo = args[0] if args else ""
    payload = _leer_payload()
    if modo == "session-start":
        res = handle_session_start(payload)
    elif modo == "pre-tool-use":
        res = handle_pre_tool_use(payload)
    else:
        res = {}
    sys.stdout.write(json.dumps(res, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
