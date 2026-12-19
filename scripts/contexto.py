#!/usr/bin/env python3
"""Contexto del proyecto: grafo combinado, hub y vault, con briefing compacto.

  contexto.py estado [--json]
  contexto.py refrescar [--forzar] [--max-horas N] [--sin-vault] [--sin-hub]
  contexto.py brief --feature <id> [--max-lineas N] [--max-relacionados N]

Por que existe: la raiz del arnes puede ser UN repo (p.ej. el front) mientras
los microservicios viven en otra raiz del disco. Con un solo graphify-out el
grafo no ve la mitad del sistema y las consultas vuelven vacias o con ruido de
la mitad equivocada. Las raices se DECLARAN en harness/grafos.json y se
combinan con `graphify merge-graphs`; nada se autodetecta en silencio.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (SERVICE_RE, _es_clon, ac_comandos, ac_costuras, bloqueos_feature,  # noqa: E402
                   get_feature, grafos_config, graph_path, impl_path,
                   load_backlog, now_iso, paths, raices_grafo,
                   requiere_declarados, review_path, spec_ac_lineas, spec_acs,
                   spec_path)
from comun import micros_declarados as _micros_declarados  # noqa: E402

# Relaciones que dicen "esto usa aquello". `contains`/`method` son estructura
# interna: inflan el brief sin explicar acoplamiento.
REL_UTILES = {"imports", "imports_from", "calls", "references", "implements",
              "depends_on", "uses", "shares_data_with", "re_exports",
              "dynamic_import"}


# --- frescura ---------------------------------------------------------------

def _edad_h(f: Path) -> float | None:
    return None if not f.exists() else (time.time() - f.stat().st_mtime) / 3600


# `graphify update` sin cambios sale 0 y NO reescribe graph.json: medir la raiz
# solo por el mtime del grafo la dejaba "vencida" para siempre aunque estuviera
# al dia. `refrescar` deja este sello al lado cuando el update sale bien, y la
# edad de la raiz es la del MAS NUEVO de los dos (un sello viejo no rejuvenece).
SELLO_VERIFICADO = ".harness_verificado"


def _edad_raiz_h(g: Path) -> float | None:
    if not g.exists():
        return None
    sello = g.parent / SELLO_VERIFICADO
    mtime = g.stat().st_mtime
    if sello.exists():
        mtime = max(mtime, sello.stat().st_mtime)
    return (time.time() - mtime) / 3600


# La edad sola no dice si el grafo corresponde al codigo: un cierre integra una
# feature y el grafo, con menos de `max_horas`, seguia "fresco" sin ella. El sello
# guarda ademas el HEAD de cada repo que el grafo cubre; si alguno cambio, la raiz
# esta vencida aunque sea de hace cinco minutos.
_PREFIJO_HUELLA = "head "
_NO_SON_REPOS = ("docs", "harness", "node_modules", "graphify-out")


def _git_lee(carpeta: Path, *args: str) -> str | None:
    """Una lectura de git, corta y sin efectos. No pasa por `_run`: esa es la via de
    los comandos del refresco (graphify, hub, vault), y medir el HEAD no es refrescar."""
    try:
        r = subprocess.run(["git", "-C", str(carpeta), *args], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def _huella_raiz(raiz: Path) -> str | None:
    """HEAD de la raiz y de sus repos hijos, en una linea. None si ninguno es un repo git.

    Una raiz puede ser un repo (el front) o una carpeta con un repo por servicio:
    el grafo de esa carpeta cubre a todos. Los worktrees no cuentan: son trabajo
    en curso de otro repo.
    """
    raiz = Path(raiz)
    # La raiz cuenta si esta dentro de un repo (ella misma, o una carpeta de un monorepo).
    candidatos = [raiz] if _git_lee(raiz, "rev-parse", "--is-inside-work-tree") == "true" else []
    try:
        hijos = sorted(raiz.iterdir())
    except OSError:
        hijos = []
    for d in hijos:
        if (d.is_dir() and not d.is_symlink() and not d.name.startswith(".")
                and not d.name.endswith("-wt") and d.name not in _NO_SON_REPOS and _es_clon(d)):
            candidatos.append(d)
    partes = []
    for d in candidatos:
        head = _git_lee(d, "rev-parse", "HEAD")
        if head:
            partes.append(f"{'.' if d == raiz else d.name}={head}")
    return ";".join(partes) or None


def _huella_sellada(g: Path) -> str | None:
    """La huella que dejo el ultimo refresco correcto; None si el sello no la trae."""
    try:
        lineas = (g.parent / SELLO_VERIFICADO).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for linea in lineas:
        if linea.startswith(_PREFIJO_HUELLA):
            return linea[len(_PREFIJO_HUELLA):].strip() or None
    return None


def _codigo_cambio(g: Path, raiz: Path) -> bool:
    """True si el grafo existe y algun repo de la raiz ya no esta en el HEAD con que se refresco.

    Sin git no hay huella y manda la edad. Un grafo sin huella sellada (hecho antes
    de este control, o a mano) no prueba a que codigo corresponde: cuenta como cambio.
    """
    if not g.exists():
        return False
    actual = _huella_raiz(raiz)
    return bool(actual) and actual != _huella_sellada(g)


def _vault_vencido(p: dict) -> bool:
    """El vault sale del backlog y de spec/tests/evidencia/review/verify/PRD/SDD, no del grafo.

    Mirar solo la edad del grafo lo dejaba mostrando estados viejos toda la
    feature: con el grafo fresco, `start` no lo regeneraba, y aprobar un spec
    o sellar un review tampoco. Vencido = el Indice es anterior a su fuente
    mas nueva.
    """
    indice = p["vault"] / "Indice.md"
    if not indice.exists():
        return True
    fuentes = [p["backlog"], p["docs"] / "sdd.md", p["docs"] / "prd" / "PRD-master.md",
               *p["docs"].glob("spec-feature-*.md"), *p["docs"].glob("tests-*.md"),
               *p["docs"].glob("impl-*.md"), *p["docs"].glob("review-*.md"),
               *p["docs"].glob("verify-*.md")]
    nueva = max((f.stat().st_mtime for f in fuentes if f.exists()), default=0)
    return indice.stat().st_mtime < nueva


def _subrepos_sin_grafos(p: dict, *, incluir_enlaces: bool = False) -> list[Path]:
    """Sub-repos git bajo la raiz cuando aun no existe harness/grafos.json.

    Una raiz multi-repo sin `harness/grafos.json` deja a graphify indexando
    worktrees (`*-wt/`) o ignorando los sub-repos que su `.gitignore` excluye, y
    a cbm omitiendo la raiz si no es git. Se excluyen `docs/`, `harness/`,
    `node_modules/`, carpetas ocultas y worktrees (`*-wt`).
    """
    if grafos_config(p).get("raices"):
        return []
    raiz = p["root"].resolve()
    if not raiz.is_dir():
        return []
    encontrados: list[Path] = []
    for d in sorted(raiz.iterdir()):
        if (not d.is_dir() or d.name.startswith(".") or d.name.endswith("-wt")
                or d.name in ("docs", "harness", "node_modules")):
            continue
        if d.is_symlink() and not incluir_enlaces:
            continue
        if _es_clon(d):
            encontrados.append(d)
    return encontrados


def _grafo_avisos(p: dict, subrepos: list[str]) -> list[str]:
    """Problemas estructurales medidos sobre el grafo (y sus raices) ya existentes en disco."""
    avisos: list[str] = []
    vistas: set[Path] = set()
    comb = graph_path(p)
    if comb.exists():
        vistas.add(comb.resolve())
        ok, motivo = _grafo_utilizable(comb, subrepos=subrepos or None)
        if not ok:
            avisos.append(motivo)
    for r in raices_grafo(p):
        g = Path(r["path"]) / "graphify-out" / "graph.json"
        if not g.exists() or g.resolve() in vistas:
            continue
        vistas.add(g.resolve())
        ok, motivo = _grafo_utilizable(g)
        if not ok:
            avisos.append(f"[{r['nombre']}] {motivo}")
    return avisos


def estado_contexto(p: dict) -> dict:
    cfg = grafos_config(p)
    raices = raices_grafo(p)
    comb = graph_path(p)
    subrepos = [d.name for d in _subrepos_sin_grafos(p)]
    out = {
        "max_horas": cfg.get("max_horas", 12),
        "combinado": {"path": str(comb), "edad_h": _edad_h(comb),
                      "existe": comb.exists()},
        "raices": [],
        # El vault NO entra en 'vencidas': eso es lo que dice si el brief (grafo
        # y hub) miente, y el brief no lee el vault.
        "vault": {"path": str(p["vault"]), "existe": p["vault"].exists(),
                  "edad_h": _edad_h(p["vault"] / "Indice.md"),
                  "vencido": _vault_vencido(p)},
        "graphify": bool(shutil.which("graphify")),
        "graphify_mcp": bool(shutil.which("graphify-mcp")),
        "subrepos_sin_grafos": subrepos,
        "grafo_avisos": _grafo_avisos(p, subrepos),
        # Lectura de un archivo local: estado no llama al daemon. No entra en
        # 'vencidas': el brief y el vault no dependen de cbm.
        "cbm_pendientes": _cbm_pendientes(p),
        # Estado en vivo (no lo guardado): un daemon sin socket o sin `.sock.identity`
        # se ve al arrancar la sesion aunque ningun cierre haya quedado pendiente todavia.
        # Una lectura de `ps` y `lsof`; vacio si cbm esta apagado o no esta instalado.
        "cbm_aislado": _cbm_aislado_activo(p),
        "cbm_daemon_sin_socket": (_cbm_daemon_sin_socket(p)
                                  if not _cbm_desactivado() and shutil.which("codebase-memory-mcp")
                                  else []),
        "cbm_daemon_sin_identidad": (_cbm_daemon_sin_identidad(p)
                                     if not _cbm_desactivado() and shutil.which("codebase-memory-mcp")
                                     else []),
    }
    for r in raices:
        g = r["path"] / "graphify-out" / "graph.json"
        out["raices"].append({
            "nombre": r["nombre"], "path": str(r["path"]),
            "graph": str(g), "existe": g.exists(), "edad_h": _edad_raiz_h(g),
            "declarada": r.get("declarada", True),
            "cambio": _codigo_cambio(g, Path(r["path"])),
        })
    vencidas = [r["nombre"] for r in out["raices"]
                if not r["existe"] or (r["edad_h"] or 0) > out["max_horas"] or r["cambio"]]
    if not out["combinado"]["existe"] and len(out["raices"]) > 1:
        vencidas.append("(combinado)")
    elif out["combinado"]["existe"] and len(out["raices"]) > 1:
        # el combinado tiene que ser POSTERIOR a cada raiz o miente.
        for r in out["raices"]:
            if r["edad_h"] is not None and out["combinado"]["edad_h"] is not None \
                    and out["combinado"]["edad_h"] > r["edad_h"]:
                vencidas.append("(combinado)")
                break
    out["vencidas"] = sorted(set(vencidas))
    out["fresco"] = not out["vencidas"]
    return out


def _graphify_mcp_registrado(p: dict) -> bool | None:
    """True/False si la configuracion MCP de este host nombra a graphify; None si no se puede saber.

    El registro es opcional (las consultas van por la CLI con `--graph`), pero los
    comandos lo ofrecen: si el binario esta y el host no lo tiene, se dice una vez
    en vez de dejar que el agente busque tools que no existen.
    """
    host = _host()
    casa = Path.home()
    if host == "claude":
        servidores: dict = {}
        for ruta, del_proyecto in ((casa / ".claude.json", False), (p["root"] / ".mcp.json", True)):
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(datos, dict):
                continue
            servidores.update(datos.get("mcpServers") or {})
            if not del_proyecto:
                propio = (datos.get("projects") or {}).get(str(p["root"])) or {}
                servidores.update(propio.get("mcpServers") or {})
        return any("graphify" in json.dumps([k, v]).lower() for k, v in servidores.items())
    if host == "gemini":
        servidores_g: dict = {}
        for ruta in (
            casa / ".gemini" / "config" / "mcp_config.json",
            casa / ".gemini" / "settings.json",
            p["root"] / ".gemini" / "settings.json",
            p["root"] / ".mcp.json",
        ):
            try:
                datos = json.loads(ruta.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(datos, dict):
                continue
            servidores_g.update(datos.get("mcpServers") or {})
        return any("graphify" in json.dumps([k, v]).lower() for k, v in servidores_g.items())
    archivo = {
        "gpt": casa / ".codex" / "config.toml",
        "codex": casa / ".codex" / "config.toml",
        "hermes": casa / ".hermes" / "config.yaml",
        "grok": casa / ".grok" / "config.toml",
    }.get(host)
    if archivo is None:
        return None
    try:
        return "graphify" in archivo.read_text(encoding="utf-8", errors="ignore").lower()
    except OSError:
        return False


def lineas_graphify_mcp(p: dict, e: dict, grafo: Path) -> list[str]:
    """Una linea si graphify-mcp esta instalado y este host no lo tiene registrado.

    Solo lo piden `estado.py` y `contexto.py estado`: leer la configuracion del host
    no entra en `estado_contexto`, que el brief llama en cada feature.
    """
    if not e.get("graphify_mcp") or _graphify_mcp_registrado(p) is not False:
        return []
    return [f"[i] graphify-mcp esta instalado pero no registrado en este host: las consultas van por la CLI "
            f"(graphify query|affected|path --graph {grafo}). Registro opcional: references/contexto.md"]


def _estado_vault(e: dict) -> str:
    if not e["vault"]["existe"]:
        return "ausente (vault.py build)"
    return "desactualizado (vault.py build)" if e["vault"]["vencido"] else "ok"


def cmd_estado(args) -> None:
    p = paths()
    e = estado_contexto(p)
    if args.json:
        print(json.dumps(e, ensure_ascii=False, indent=2))
        return
    print("== Contexto del proyecto ==")
    if not e["graphify"]:
        print("   [!] graphify no esta en el PATH: el grafo no se puede refrescar aqui.")
    for r in e["raices"]:
        edad = "ausente" if not r["existe"] else f"{r['edad_h']:.1f}h"
        marca = ("" if r["existe"] and r["edad_h"] <= e["max_horas"] and not r["cambio"]
                 else "  <- vencido (el codigo cambio desde el ultimo refresco)" if r["existe"] and r["cambio"]
                 else "  <- vencido")
        origen = "" if r["declarada"] else "  (raiz del arnes, no declarada)"
        print(f"   grafo[{r['nombre']}]: {edad}{marca}{origen}")
    c = e["combinado"]
    if len(e["raices"]) > 1:
        edad_c = "ausente" if not c["existe"] else f"{c['edad_h']:.1f}h"
        print(f"   combinado: {edad_c}  {c['path']}")
    print(f"   vault: {_estado_vault(e)}")
    if e.get("subrepos_sin_grafos"):
        muestra = ", ".join(e["subrepos_sin_grafos"][:6])
        extra = f" (+{len(e['subrepos_sin_grafos']) - 6})" if len(e["subrepos_sin_grafos"]) > 6 else ""
        print(f"   [!] raiz multi-repo sin harness/grafos.json (sub-repos: {muestra}{extra}):\n"
              "       graphify y cbm pueden omitir sub-repos o indexar worktrees (*-wt/).\n"
              "       corre: contexto.py init-grafos")
    for aviso in e.get("grafo_avisos") or []:
        print(f"   [!] grafo con problemas: {aviso}")
    for linea in lineas_graphify_mcp(p, e, graph_path(p)):
        print("   " + linea)
    for linea in lineas_cbm_pendiente(e["cbm_pendientes"], e["cbm_daemon_sin_socket"],
                                      e.get("cbm_daemon_sin_identidad")):
        print("  " + linea)
    for linea in lineas_cbm_sin_indexar(p):
        print("   " + linea)
    if e["fresco"]:
        print("   [ok] contexto fresco")
    else:
        print(f"   [!] vencido: {', '.join(e['vencidas'])}\n"
              "       corre: contexto.py refrescar")


# --- refresco ---------------------------------------------------------------

def _run(cmd: list[str], cwd: Path, *, env_extra: dict[str, str] | None = None) -> tuple[int, str]:
    env = dict(os.environ, **env_extra) if env_extra else None
    try:
        r = subprocess.run(cmd, cwd=str(cwd), stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=1800, env=env)
        return r.returncode, (r.stdout + r.stderr).strip()
    except FileNotFoundError:
        return 127, f"no encontrado: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"timeout: {' '.join(cmd)}"


def _desactivado() -> bool:
    """HARNESS_SIN_CONTEXTO=1 apaga el refresco automatico.

    Existe para CI y para tests del propio arnes: refrescar el grafo lanza
    graphify sobre el arbol real, que en un test es carisimo y ajeno a lo que
    se esta probando. No cambia el veredicto de ningun gate.
    """
    return os.environ.get("HARNESS_SIN_CONTEXTO", "").strip().lower() not in ("", "0", "false", "no", "off")


def _nodos_en_worktrees(nodos: list) -> int:
    """Nodos cuyo archivo fuente cuelga de un directorio de worktrees (`*-wt`)."""
    n = 0
    for nodo in nodos:
        if not isinstance(nodo, dict):
            continue
        ruta = str(nodo.get("source_file") or nodo.get("file") or "")
        partes = [x for x in ruta.replace("\\", "/").split("/")[:-1] if x]
        if any(seg.endswith("-wt") for seg in partes):
            n += 1
    return n


def _nodos_en_subrepos(nodos: list, subrepos: list[str]) -> int:
    """Nodos cuyo archivo fuente pertenece a alguno de los sub-repos git."""
    nombres = set(subrepos)
    n = 0
    for nodo in nodos:
        if not isinstance(nodo, dict):
            continue
        ruta = str(nodo.get("source_file") or nodo.get("file") or "").replace("\\", "/")
        partes = [x for x in ruta.split("/")[:-1] if x]
        if partes and (partes[0] in nombres or (ruta.startswith("/") and any(seg in nombres for seg in partes))):
            n += 1
    return n


def _grafo_utilizable(g: Path, *, subrepos: list[str] | None = None) -> tuple[bool, str]:
    """Decide si un grafo recien generado sirve, sin confiar en el exit code.

    graphify puede salir 0 y no dejar nada util: raiz sin codigo que reconozca,
    escritura interrumpida, JSON truncado, contaminacion por worktrees (`*-wt/`)
    o raiz multi-repo cuyo `.gitignore` oculta los sub-repos. Contar esos casos
    como exito es el falso verde: el parte dice "actualizada" y el brief sale
    vacio o lleno de ruido de ramas viejas.
    """
    if not g.exists():
        return False, f"no dejo el grafo en {g}"
    try:
        datos = json.loads(g.read_text(encoding="utf-8"))
    except OSError as exc:
        return False, f"el grafo no se puede leer: {exc}"
    except ValueError as exc:
        return False, f"el grafo no es JSON valido: {exc}"
    if not isinstance(datos, dict):
        return False, "el grafo no es un objeto JSON"
    if not datos.get("nodes"):
        return False, "el grafo quedo sin nodos"
    dentro = _nodos_en_node_modules(datos["nodes"])
    if dentro:
        return False, (f"el grafo indexo {dentro} nodos dentro de node_modules: "
                       "agrega node_modules/ a .graphifyignore o actualiza graphify")
    en_wt = _nodos_en_worktrees(datos["nodes"])
    if en_wt:
        return False, (f"el grafo indexo {en_wt} nodos dentro de worktrees (*-wt): "
                       "declara las raices reales en harness/grafos.json (contexto.py init-grafos) "
                       "o agrega '*-wt/' a .graphifyignore")
    if subrepos and _nodos_en_subrepos(datos["nodes"], subrepos) == 0:
        muestra = ", ".join(subrepos[:5]) + ("..." if len(subrepos) > 5 else "")
        return False, (f"el grafo no contiene ningun nodo de los sub-repos ({muestra}): "
                       "declara las raices en harness/grafos.json (contexto.py init-grafos)")
    return True, ""


def _nodos_en_node_modules(nodos: list) -> int:
    """Nodos cuyo archivo fuente cuelga de un directorio node_modules (a cualquier
    profundidad; separador / o \\). graphify y cbm lo excluyen por diseno; esto
    existe para que una version nueva que lo rompa no pase en silencio."""
    n = 0
    for nodo in nodos:
        if not isinstance(nodo, dict):
            continue
        ruta = str(nodo.get("source_file") or nodo.get("file") or "")
        if "node_modules" in ruta.replace("\\", "/").split("/"):
            n += 1
    return n


def _cbm_desactivado() -> bool:
    """HARNESS_SIN_CBM=1 apaga solo el indexado de codebase-memory-mcp."""
    return os.environ.get("HARNESS_SIN_CBM", "").strip().lower() not in ("", "0", "false", "no", "off")


def _cbm_aislado_activo(p: dict | None = None) -> bool:
    try:
        import cbm_proyecto
        raiz = Path(p["root"]) if p and p.get("root") else None
        return cbm_proyecto.modo_aislado_activo(raiz)
    except Exception:
        return False


def _cbm_env_proyecto(p: dict | None = None, *, preparar: bool = True) -> dict[str, str]:
    try:
        import cbm_proyecto
        raiz = Path(p["root"]) if p and p.get("root") else None
        return cbm_proyecto.env_si_aislado(raiz, preparar=preparar)
    except Exception:
        return {}


def _cbm_cli(tool: str, args: dict, cwd: Path, *, env_extra: dict[str, str] | None = None) -> tuple[int, str]:
    cmd = ["codebase-memory-mcp", "cli", "--quiet", tool, json.dumps(args)]
    return _run(cmd, cwd, env_extra=env_extra) if env_extra else _run(cmd, cwd)


RAMAS_CBM = ("develop", "main", "master", "release", "release/*", "release-*")


def _git_out(raiz: Path, *args: str) -> str | None:
    code, out = _run(["git", "-C", str(raiz), *args], raiz)
    return out.strip() if code == 0 else None


def _rama_indexable(raiz: Path, permitidas) -> tuple[bool, str]:
    """cbm indexa solo ramas estables en la raiz real, nunca un worktree.

    Un worktree de feature es trabajo en curso: indexarlo mete en el grafo
    codigo que aun no se integro y, peor, lo deja bajo otro proyecto que nadie
    limpia. Se decide por git, no por el nombre de la carpeta.
    """
    from fnmatch import fnmatch
    gitdir = _git_out(raiz, "rev-parse", "--absolute-git-dir")
    comun = _git_out(raiz, "rev-parse", "--git-common-dir")
    if gitdir is None or comun is None:
        return False, "no es un repo git: no se puede probar la rama"
    comun_abs = Path(comun) if Path(comun).is_absolute() else raiz / comun
    if Path(gitdir).resolve() != comun_abs.resolve():
        # En la raiz real ambos coinciden; en un worktree el gitdir cuelga de
        # <repo>/.git/worktrees/<n> y el common-dir apunta al .git principal.
        return False, "es un worktree (trabajo en desarrollo)"
    rama = _git_out(raiz, "branch", "--show-current")
    if not rama:
        return False, "HEAD desacoplado: no hay rama"
    if not any(fnmatch(rama, pat) for pat in permitidas):
        return False, f"rama '{rama}' no es develop/release/main/master"
    return True, rama


# El daemon de cbm es UN proceso compartido por todas las sesiones y agentes de la
# maquina (y su watcher reindexa por su cuenta). Que no atienda en un momento dado
# es transitorio; el cierre no puede depender de eso ni un agente improvisar la
# salida. Por eso: se evita llamarlo si no hay nada nuevo, se reintenta con espera
# creciente, y si sigue sin atender se anota como PENDIENTE y se reintenta solo.
CBM_ESTADO = ".cbm_estado.json"
CBM_INTENTOS = 3
CBM_ESPERA_S = 5.0            # base de la espera: 5s, 15s, 45s...
CBM_ENFRIAMIENTO_S = 600      # entre reintentos AUTOMATICOS de un pendiente

# Lo que reintentar no arregla: seguir golpeando solo suma carga al daemon.
CBM_PERMANENTE = ("fingerprint_mismatch", "different build", "binary image",
                  "different cache directory", "conflicting cbm process",
                  "pre-coordination", "unverified cbm daemon",
                  "likely dead", "allow-root", "no encontrado")
# Lo que si pasa con el tiempo: daemon ocupado, arrancando, parandose o con otra
# mutacion del mismo proyecto en curso. Son los textos del propio binario.
CBM_TRANSITORIO = ("could not accept this client", "connection capacity",
                   "could not start", "is stopping", "connection failed",
                   "session initialization failed", "startup failed",
                   "blocked by another mutation", "another index operation",
                   "coordination could not be verified", "worker_cancelled",
                   "timeout:")


CAUSA_SIN_SOCKET = "daemon_sin_socket"         # el proceso vive pero su socket ya no existe
CAUSA_SIN_IDENTIDAD = "daemon_sin_identidad"   # conserva `.sock` pero perdio `.sock.identity` (unverified)


def _env_num(nombre: str, defecto: float) -> float:
    try:
        return float(os.environ.get(nombre, "").strip() or defecto)
    except ValueError:
        return defecto


def _cbm_estado_path(p: dict) -> Path:
    return p["root"] / "graphify-out" / CBM_ESTADO


def _cbm_estado(p: dict) -> dict:
    """Sello de lo ya indexado y de lo pendiente. Es un atajo, no una verdad:
    ausente o ilegible = vacio, y lo peor que pasa es indexar de mas."""
    try:
        d = json.loads(_cbm_estado_path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    d = d if isinstance(d, dict) else {}
    d.setdefault("indexado", {})
    d.setdefault("pendientes", {})
    return d


def _cbm_pendientes(p: dict) -> dict:
    """{nombre: pendiente} de lo que el arnes va a reintentar. Vacio si cbm esta
    apagado o ya no esta instalado: decir "se reintenta solo" cuando nada lo va a
    reintentar seria una mentira que nadie corregiria."""
    if _cbm_desactivado() or not shutil.which("codebase-memory-mcp"):
        return {}
    return {v.get("nombre", k): v for k, v in _cbm_estado(p)["pendientes"].items()}


def _cbm_guardar(p: dict, estado: dict) -> None:
    f = _cbm_estado_path(p)
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        tmp = f.with_suffix(".tmp")
        tmp.write_text(json.dumps(estado, ensure_ascii=False, indent=2) + "\n",
                       encoding="utf-8")
        tmp.replace(f)
    except OSError:
        pass  # sin sello solo se pierde el atajo; nunca tumba el refresco


def _cbm_huella(raiz: Path) -> tuple[str, bool] | None:
    """(HEAD, arbol limpio). None si git no responde: sin huella no hay atajo."""
    head = _git_out(raiz, "rev-parse", "HEAD")
    sucio = _git_out(raiz, "status", "--porcelain")
    if not head or sucio is None:
        return None
    return head, not sucio


def _cbm_clasificar(code: int, out: str) -> str:
    """'permanente', 'transitorio' o 'desconocido'. Lo desconocido se trata como
    fallo visible, igual que antes: solo se difiere lo que se SABE transitorio."""
    bajo = out.lower()
    if code == 127 or any(m in bajo for m in CBM_PERMANENTE):
        return "permanente"
    if code == 124 or any(m in bajo for m in CBM_TRANSITORIO):
        return "transitorio"
    return "desconocido"


def _cbm_indexar_raiz(raiz: Path, intentos: int, *,
                      env_extra: dict[str, str] | None = None) -> tuple[bool, str, str, int, str]:
    """(ok, ultimo_error, clase, intentos_usados, salida_del_exito). Reintenta solo
    lo transitorio."""
    espera = _env_num("HARNESS_CBM_ESPERA_S", CBM_ESPERA_S)
    err, clase = "", "desconocido"
    for n in range(1, max(intentos, 1) + 1):
        code, out = (_cbm_cli("index_repository", {"repo_path": str(raiz)}, raiz, env_extra=env_extra)
                     if env_extra else
                     _cbm_cli("index_repository", {"repo_path": str(raiz)}, raiz))
        # El exit code solo no alcanza: se exige el status que reporta la tool.
        if code == 0 and '"status":"indexed"' in out.replace(" ", ""):
            return True, "", "", n, out
        err = out[-300:] or f"exit {code}"
        clase = _cbm_clasificar(code, out)
        if clase != "transitorio":
            return False, err, clase, n, ""
        if n < intentos:
            time.sleep(espera * 3 ** (n - 1) * random.uniform(0.8, 1.2))
    return False, err, clase, max(intentos, 1), ""


def _tiene_node_modules(raiz: Path, profundidad: int = 4) -> bool:
    """Hay un node_modules en la raiz o dentro de sus primeros niveles (monorepos)."""
    base = len(raiz.parts)
    for d, dirs, _ in os.walk(raiz):
        if "node_modules" in dirs:
            return True
        dirs[:] = [x for x in dirs if x not in (".git", "graphify-out")
                   and len(Path(d).parts) - base < profundidad]
    return False


def _cbm_node_modules_indexado(raiz: Path, salida: str) -> str | None:
    """Motivo si cbm pudo haber indexado node_modules; None si no hay indicio.

    cbm lo excluye por diseno y no se puede re-incluir ni con `!node_modules/` en
    .cbmignore (comprobado en 0.11.0); esto lo vigila para que un cambio de version
    no lo rompa en silencio. No llama al daemon: lee `excluded` del propio resultado
    del indexado. Sin ese dato, o con la lista truncada, no afirma nada.
    """
    if not _tiene_node_modules(raiz):
        return None
    try:
        ex = json.loads(salida).get("excluded")
    except (ValueError, AttributeError):
        return None
    if not isinstance(ex, dict):
        return None
    dirs = ex.get("dirs") or []
    if any(Path(str(d)).name == "node_modules" for d in dirs) or ex.get("truncated"):
        return None
    return f"cbm no excluyo node_modules (excluded.dirs={dirs[:6]})"


def _cbm_en_enfriamiento(pendiente: dict | None) -> bool:
    if not pendiente:
        return False
    tope = _env_num("HARNESS_CBM_ENFRIAMIENTO_S", CBM_ENFRIAMIENTO_S)
    return (time.time() - float(pendiente.get("ts") or 0)) < tope


def _cbm_daemons_relevantes(p: dict | None = None) -> list[dict]:
    import cbm_procesos
    if cbm_procesos.ES_WINDOWS:
        return []
    procs = cbm_procesos.leer_procesos()[0]
    env_p = _cbm_env_proyecto(p, preparar=False)
    rt = env_p.get("CBM_RUNTIME_DIR") or os.environ.get("CBM_RUNTIME_DIR")
    if rt:
        return [x for x in procs if x["rol"] == "daemon"
                and cbm_procesos._daemon_pertenece_a_runtime(x["pid"], rt)]
    return procs


def _cbm_daemon_sin_socket(p: dict | None = None) -> list[int]:
    """Pids de daemons cbm vivos sin socket: ningun cliente puede conectar, pero el
    proceso sostiene el lock, asi que tampoco arranca otro. Reintentar solo gasta 30 s
    por intento. Una lectura de `ps` y de `lsof`; nunca toca el daemon."""
    try:
        import cbm_procesos
        if cbm_procesos.ES_WINDOWS:
            return []
        return cbm_procesos.daemon_sin_socket(_cbm_daemons_relevantes(p))
    except (OSError, subprocess.SubprocessError, ValueError):
        return []


def _cbm_daemon_sin_identidad(p: dict | None = None) -> list[int]:
    """Pids de daemons cbm vivos con `.sock` en disco pero sin `.sock.identity` (unverified)."""
    try:
        import cbm_procesos
        if cbm_procesos.ES_WINDOWS:
            return []
        return cbm_procesos.daemon_sin_identidad(_cbm_daemons_relevantes(p))
    except (OSError, subprocess.SubprocessError, ValueError):
        return []


def _cbm_diagnostico(sin_socket: list[int] | None = None,
                     sin_identidad: list[int] | None = None) -> dict:
    """Foto barata de la maquina cuando cbm no atiende. No toca el daemon.

    Deja datos en vez de hipotesis: el "no acepta clientes" tiene mas de una causa
    (daemon ocupado, vivo sin socket, o sin `.sock.identity`) y el texto del cliente es
    similar. Es telemetria: cualquier fallo al medir se omite.
    """
    d: dict = {"at": now_iso()}
    cbm: list = []
    try:
        d["carga"] = [round(x, 1) for x in os.getloadavg()]
    except (OSError, AttributeError):
        pass
    try:
        import cbm_procesos
        cbm, _ = cbm_procesos.leer_procesos()
        roles: dict[str, int] = {}
        for p in cbm:
            roles[p["rol"]] = roles.get(p["rol"], 0) + 1
        d["procesos"] = roles
        d["rss_cbm_mb"] = round(sum(p["rss_mb"] for p in cbm))
        d["sesiones_cortadas"] = len(cbm_procesos.enlaces_cortados(
            [p["pid"] for p in cbm if p["rol"] == "sesion"]))
        sin_socket = cbm_procesos.daemon_sin_socket(cbm) if sin_socket is None else sin_socket
        sin_identidad = cbm_procesos.daemon_sin_identidad(cbm) if sin_identidad is None else sin_identidad
        log = cbm_procesos.cache_dir() / "logs" / "cbm-daemon.log"
        with open(log, "rb") as fh:  # solo la cola: el log crece sin limite
            fh.seek(0, os.SEEK_END)
            fh.seek(max(0, fh.tell() - 65536))
            cola = fh.read().decode("utf-8", "replace")
        d["log_64KB"] = {m: cola.count(f"msg={m}")
                         for m in ("watcher.changed", "daemon.start", "ui.unavailable")}
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    rotos = list(sin_socket or []) + [x for x in (sin_identidad or []) if x not in (sin_socket or [])]
    if sin_socket:
        d[CAUSA_SIN_SOCKET] = list(sin_socket)
    if sin_identidad:
        d[CAUSA_SIN_IDENTIDAD] = list(sin_identidad)
    if rotos:
        try:
            import cbm_procesos
            d["runtime_dir"] = cbm_procesos.huella_runtime(rotos[0])
            d["daemon_desde"] = next((p.get("etime") for p in cbm if p["pid"] == rotos[0]), None)
        except (OSError, subprocess.SubprocessError, ValueError):
            pass
    if sys.platform == "darwin":
        try:
            r = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True,
                               text=True, timeout=5)
            m = re.search(r"used = ([\d.]+)M", r.stdout)
            if m:
                d["swap_usado_mb"] = round(float(m.group(1)))
        except (OSError, subprocess.SubprocessError):
            pass
    return d


def _resumen_diagnostico(d: dict) -> str:
    partes = []
    if "procesos" in d:
        partes.append(f"{d['procesos'].get('sesion', 0)} sesiones cbm "
                      f"({d.get('sesiones_cortadas', 0)} cortadas)")
    if "carga" in d:
        partes.append(f"carga {d['carga'][0]}")
    if "swap_usado_mb" in d:
        partes.append(f"swap {d['swap_usado_mb']} MB")
    if d.get("log_64KB"):
        partes.append(f"{d['log_64KB'].get('watcher.changed', 0)} reindexados del watcher en el log reciente")
    rt = d.get("runtime_dir") or {}
    if rt.get("dir_mtime"):
        partes.append(f"carpeta del daemon cambio por ultima vez {rt['dir_mtime']}"
                      + (f", daemon vivo desde hace {d['daemon_desde']}" if d.get("daemon_desde") else ""))
    return ", ".join(partes)


def lineas_cbm_pendiente(pendientes: dict, sin_socket: list[int] | None = None,
                         sin_identidad: list[int] | None = None) -> list[str]:
    """Texto para quien lee el cierre: que paso, que NO hacer y cuando se resuelve.

    `sin_socket` y `sin_identidad` son los daemons rotos medidos AHORA (estado/arranque).
    Con None (el cierre) se usa lo que dejo la foto del fallo; con una lista, esa lista
    manda: si ya reiniciaron el daemon, un pendiente viejo no puede seguir acusandolo.
    """
    if sin_socket is None:
        sin_socket = sorted({pid for v in (pendientes or {}).values()
                             for pid in (v.get("diagnostico") or {}).get(CAUSA_SIN_SOCKET, [])})
    if sin_identidad is None:
        sin_identidad = sorted({pid for v in (pendientes or {}).values()
                                for pid in (v.get("diagnostico") or {}).get(CAUSA_SIN_IDENTIDAD, [])})
    if not pendientes and not sin_socket and not sin_identidad:
        return []
    cuales = ", ".join(f"{n} ({(v.get('motivo') or '?')[:110]})"
                       for n, v in pendientes.items())
    if sin_socket:
        pids = ", ".join(map(str, sorted(sin_socket)))
        cab = ([f"[i]  cbm pendiente (el cierre no depende de el): {cuales}."] if pendientes else [])
        return cab + [
            f"{'     ' if cab else '[!]  '}El daemon cbm (pid {pids}) esta vivo pero su socket "
            "ya no existe: ningun cliente nuevo puede conectar y esto NO se arregla solo.",
            "     Reintentar no sirve. Avisa a la persona usuaria: reiniciarlo corta cbm en las "
            "sesiones conectadas hasta `/mcp`, asi que no lo hagas por tu cuenta.",
            "     Con su aprobacion: `contexto.py limpiar-cbm --reiniciar-daemon` (`--solo-avisar` "
            "muestra a quien afecta). El pendiente se reintenta solo despues."] + _lineas_diagnostico(pendientes)
    if sin_identidad:
        pids = ", ".join(map(str, sorted(sin_identidad)))
        cab = ([f"[i]  cbm pendiente (el cierre no depende de el): {cuales}."] if pendientes else [])
        return cab + [
            f"{'     ' if cab else '[!]  '}El daemon cbm (pid {pids}) conserva su `.sock` pero "
            "perdio `.sock.identity` (unverified CBM daemon): ningun cliente CLI nuevo puede conectar.",
            "     Reintentar no sirve. Avisa a la persona usuaria: reiniciarlo corta cbm en las "
            "sesiones conectadas hasta `/mcp`, asi que no lo hagas por tu cuenta.",
            "     Con su aprobacion: `contexto.py limpiar-cbm --reiniciar-daemon` (`--solo-avisar` "
            "muestra a quien afecta), o aisla cada proyecto fuera de `/tmp` con "
            "`cbm_proyecto.py --harness-config-mcp`."] + _lineas_diagnostico(pendientes)
    return [f"[i]  cbm pendiente (el cierre no depende de el): {cuales}.",
            "     El arnes lo reintenta solo en el proximo `worktree start` o cierre."
            " No lo reintentes a mano",
            "     ni toques el daemon (`daemon stop`, kill a mano): puede cortar el"
            " indexado en curso y las sesiones MCP conectadas.",
            "     Para procesos huerfanos: `contexto.py limpiar-cbm` (mata solo los"
            " que no tienen sesion viva)."] + _lineas_diagnostico(pendientes)


def _lineas_diagnostico(pendientes: dict) -> list[str]:
    for v in pendientes.values():
        resumen = _resumen_diagnostico(v.get("diagnostico") or {})
        if resumen:
            return [f"     Al fallar: {resumen}."]
    return []


def _cbm_unidades(p: dict) -> list[dict]:
    """Lo que cbm indexa: UN repo por proyecto. [{nombre, path}].

    Una raiz declarada puede ser un repo (el front) o una carpeta con un repo por
    servicio. cbm exige probar la rama, y una carpeta no tiene: antes se omitia
    entera ("no es un repo git") y el backend no se reindexaba nunca. Ahora cada
    repo hijo es su propia unidad, con su guarda de rama y su sello por HEAD.
    """
    unidades: list[dict] = []
    vistas: set[str] = set()

    def agregar(nombre: str, ruta: Path) -> None:
        if str(ruta) not in vistas:
            vistas.add(str(ruta))
            unidades.append({"nombre": nombre, "path": ruta})

    for r in raices_grafo(p):
        raiz = Path(r["path"])
        hijos = []
        if not (raiz / ".git").exists():
            try:
                hijos = [d for d in sorted(raiz.iterdir())
                         if d.is_dir() and not d.is_symlink() and not d.name.startswith(".")
                         and not d.name.endswith("-wt") and d.name not in _NO_SON_REPOS and _es_clon(d)]
            except OSError:
                hijos = []
        if hijos:
            for d in hijos:
                agregar(d.name, d)
        else:
            agregar(r["nombre"], raiz)   # un repo, o una carpeta sin repos: lo dira la guarda de rama
    return unidades


def _cbm_proyecto_de(salida: str) -> str | None:
    """El nombre de proyecto que cbm le dio a lo indexado: es el parametro `project` de sus tools."""
    try:
        valor = json.loads(salida).get("project")
    except (ValueError, AttributeError):
        hallado = re.search(r'"project"\s*:\s*"([^"]+)"', salida or "")
        valor = hallado.group(1) if hallado else None
    return valor if isinstance(valor, str) and valor else None


def lineas_cbm_sin_indexar(p: dict) -> list[str]:
    """Lo que cbm no tiene y por que, medido ahora. Vacio si cbm esta apagado o no instalado.

    Una raiz que cbm no indexa quedaba en una linea del refresco y en ningun otro
    lado: el agente consultaba un indice de hace meses, o ninguno, sin saberlo.
    """
    if _cbm_desactivado() or not shutil.which("codebase-memory-mcp"):
        return []
    permitidas = tuple(grafos_config(p).get("ramas_indexables") or RAMAS_CBM)
    indexado = _cbm_estado(p)["indexado"]
    lineas, nunca = [], []
    for u in _cbm_unidades(p):
        ok, motivo = _rama_indexable(Path(u["path"]), permitidas)
        if not ok:
            lineas.append(f"[i] codebase-memory no indexa {u['nombre']}: {motivo}")
        elif str(u["path"]) not in indexado:
            nunca.append(u["nombre"])
    if nunca:
        lineas.append(f"[i] codebase-memory aun no indexo {', '.join(nunca)}: lo hace el proximo "
                      "refresco o cierre (o ahora: contexto.py cbm)")
    return lineas


def lineas_cbm_proyectos(p: dict, micros: list[str]) -> list[str]:
    """El `project` de cbm de cada repo de la feature, para que el agente no lo adivine."""
    indexado = _cbm_estado(p)["indexado"]
    nombres = {m.split("/")[-1] for m in micros}
    raiz = str(p["root"].resolve())
    todos = [(s.get("nombre") or Path(clave).name, s["project"], clave)
             for clave, s in indexado.items() if isinstance(s, dict) and s.get("project")]
    propios = [x for x in todos if x[0] in nombres or Path(x[2]).name in nombres
               or str(Path(x[2]).resolve()) == raiz]
    filas = propios if nombres and propios else todos
    if not filas:
        return []
    return ["  proyectos de codebase-memory (parametro `project` de sus tools): "
            + "; ".join(f"{n} = {proy}" for n, proy, _ in filas[:8])
            + (f" (+{len(filas) - 8})" if len(filas) > 8 else "")]


def cbm_indexar(p: dict, parte: dict, verboso: bool, *, forzar=False,
                intentos: int | None = None, respetar_enfriamiento=False) -> None:
    """Indexa (o reindexa) cada raiz declarada en codebase-memory-mcp.

    Complementa a graphify, no lo reemplaza. `index_repository` es incremental:
    la primera vez sobre una raiz indexa el proyecto entero y despues solo lo
    que cambio, asi que el mismo llamado sirve para "primera vez" y para
    "tras implementar una feature". Nunca lanza ni bloquea.

    Cada raiz termina en una de cuatro: al dia (HEAD sin cambios y arbol limpio
    desde el ultimo indexado: ni se llama al daemon), indexada, PENDIENTE (el
    daemon no atendio tras reintentar: queda anotado y se reintenta solo; no es
    un fallo) o fallo (algo que reintentar no arregla, o desconocido: va a
    `fallos` y alguien lo mira). Si una raiz queda pendiente el daemon esta mal
    para todas, asi que las que faltan se anotan sin llamarlo: cinco raices no
    pagan cinco veces la espera.
    """
    cbm = parte["cbm"] = {"indexadas": [], "nuevas": [], "omitido": None,
                          "ramas_omitidas": {}, "al_dia": [], "pendientes": {}}
    if _cbm_desactivado():
        cbm["omitido"] = "HARNESS_SIN_CBM"
        return
    if not shutil.which("codebase-memory-mcp"):
        cbm["omitido"] = "codebase-memory-mcp no esta en el PATH"
        if verboso:
            print("   cbm: omitido (codebase-memory-mcp no esta en el PATH)")
        return
    intentos = intentos or int(_env_num("HARNESS_CBM_INTENTOS", CBM_INTENTOS))
    permitidas = tuple(grafos_config(p).get("ramas_indexables") or RAMAS_CBM)
    estado = _cbm_estado(p)
    raices = _cbm_unidades(p)
    claves = {str(Path(r["path"])) for r in raices}
    # Un sello "al dia" vale contra el daemon donde se indexo: al pasar al modo aislado
    # el cache del proyecto arranca vacio, y sin esto se seguia dando por indexado.
    aislado = bool(_cbm_aislado_activo(p))
    for k in [k for k in estado["pendientes"] if k not in claves]:
        del estado["pendientes"][k]  # raiz que ya no se declara

    plan = []
    for r in raices:
        raiz, nombre = Path(r["path"]), r["nombre"]
        clave = str(raiz)
        ok, motivo = _rama_indexable(raiz, permitidas)
        if not ok:
            cbm["ramas_omitidas"][nombre] = motivo
            if verboso:
                print(f"   cbm index {nombre}: omitido ({motivo})")
            continue
        huella = _cbm_huella(raiz)
        sello = estado["indexado"].get(clave) or {}
        if (not forzar and huella and huella[1] and sello.get("head") == huella[0]
                and bool(sello.get("aislado")) == aislado):
            cbm["al_dia"].append(nombre)
            estado["pendientes"].pop(clave, None)
            if verboso:
                print(f"   cbm index {nombre}: al dia (HEAD {huella[0][:7]}, "
                      "sin llamar al daemon)")
            continue
        previo = estado["pendientes"].get(clave)
        # Con el daemon sin socket o sin identidad no hay nada que enfriar: re-mirar es
        # una lectura de lsof, y en cuanto lo reinicien el siguiente refresco ya indexa.
        if (respetar_enfriamiento and _cbm_en_enfriamiento(previo)
                and (previo or {}).get("causa") not in (CAUSA_SIN_SOCKET, CAUSA_SIN_IDENTIDAD)):
            cbm["pendientes"][nombre] = previo
            if verboso:
                print(f"   cbm index {nombre}: pendiente, en espera antes de reintentar")
            continue
        plan.append((r, raiz, clave, huella))

    if plan:
        env_cbm = _cbm_env_proyecto(p, preparar=True)
        sin_socket = _cbm_daemon_sin_socket(p)
        sin_identidad = [] if sin_socket else _cbm_daemon_sin_identidad(p)
        circuito_abierto = bool(sin_socket or sin_identidad)
        motivo_circuito = (
            f"daemon cbm (pid {', '.join(map(str, sin_socket))}) vivo pero sin "
            "socket: ningun cliente puede conectar"
            if sin_socket else
            f"daemon cbm (pid {', '.join(map(str, sin_identidad))}) vivo pero sin "
            "`.sock.identity` (unverified): ningun cliente CLI puede conectar"
            if sin_identidad else
            "daemon no disponible (sin llamarlo de nuevo)"
        )
        diag = None
        for r, raiz, clave, huella in plan:
            nombre = r["nombre"]
            previo = estado["pendientes"].get(clave) or {}
            # "Nueva" sale del sello local, no de `list_projects`: esa tool
            # abrevia las rutas (@2+sufijo), asi que buscar la ruta en su salida
            # nunca coincidia, y la llamada solo daba otra ocasion de esperar al daemon.
            nueva = clave not in estado["indexado"]
            if circuito_abierto:
                ok, clase, usados = False, "transitorio", 0
                err = motivo_circuito
            else:
                ok, err, clase, usados, salida = (_cbm_indexar_raiz(raiz, intentos, env_extra=env_cbm)
                                                  if env_cbm else _cbm_indexar_raiz(raiz, intentos))
            if ok:
                indicio = _cbm_node_modules_indexado(raiz, salida)
                if indicio:
                    parte["fallos"].append(
                        f"cbm index {nombre}: {indicio}; excluyelo con .cbmignore "
                        "(node_modules/) o revisa la version de cbm")
                cbm["indexadas"].append(nombre)
                if nueva:
                    cbm["nuevas"].append(nombre)
                estado["pendientes"].pop(clave, None)
                # Solo sella si el arbol estaba limpio y sigue igual: un indexado
                # con cambios sin commit no prueba que HEAD este al dia.
                estable = bool(huella and huella[1] and _cbm_huella(raiz) == huella)
                estado["indexado"][clave] = {
                    "nombre": nombre, "at": now_iso(),
                    "head": huella[0] if estable else None,
                    "project": _cbm_proyecto_de(salida) or (estado["indexado"].get(clave) or {}).get("project"),
                    "aislado": aislado}
                resultado = "completo (primera vez)" if nueva else "incremental"
            elif clase == "transitorio":
                if diag is None:
                    diag = _cbm_diagnostico(sin_socket or None)
                    if sin_identidad and isinstance(diag, dict):
                        diag.setdefault(CAUSA_SIN_IDENTIDAD, list(sin_identidad))
                    previas = estado.get("diagnosticos") or []
                    estado["diagnosticos"] = (previas + [{"raiz": nombre, "motivo": err, **diag}])[-20:]
                circuito_abierto = True
                pend = {"nombre": nombre, "motivo": err, "ts": time.time(),
                        "desde": previo.get("desde") or now_iso(),
                        "intentos": int(previo.get("intentos") or 0) + usados,
                        "diagnostico": diag}
                if diag.get(CAUSA_SIN_SOCKET):
                    pend["causa"] = CAUSA_SIN_SOCKET
                elif diag.get(CAUSA_SIN_IDENTIDAD):
                    pend["causa"] = CAUSA_SIN_IDENTIDAD
                estado["pendientes"][clave] = pend
                cbm["pendientes"][nombre] = pend
                resultado = (
                    "PENDIENTE (daemon vivo sin socket: no se arregla solo, ver abajo)"
                    if pend.get("causa") == CAUSA_SIN_SOCKET else
                    "PENDIENTE (daemon vivo sin .sock.identity / unverified: no se arregla solo, ver abajo)"
                    if pend.get("causa") == CAUSA_SIN_IDENTIDAD else
                    f"PENDIENTE ({usados} intento(s); se reintenta solo)"
                )
            else:
                estado["pendientes"].pop(clave, None)
                remedio = ""
                bajo_err = err.lower()
                if "pre-coordination" in bajo_err or "unverified cbm daemon" in bajo_err:
                    remedio = (" -> daemon sin `.sock.identity` o de version incompatible: corre "
                               "`contexto.py limpiar-cbm --reiniciar-daemon` (con aprobacion), "
                               "`codebase-memory-mcp daemon stop`, o aisla cada proyecto con "
                               "`cbm_proyecto.py --harness-config-mcp`")
                parte["fallos"].append(f"cbm index {nombre}: {err}{remedio}")
                resultado = "FALLO"
            if verboso:
                print(f"   cbm index {nombre}: {resultado}")
    _cbm_guardar(p, estado)
    if cbm["pendientes"]:
        if any((v.get("diagnostico") or {}).get(CAUSA_SIN_SOCKET)
               for v in cbm["pendientes"].values()):
            cbm["accion"] = ("el daemon cbm esta vivo sin socket y no se arregla solo: avisa a la "
                             "persona usuaria y, con su aprobacion, "
                             "`contexto.py limpiar-cbm --reiniciar-daemon`")
        elif any((v.get("diagnostico") or {}).get(CAUSA_SIN_IDENTIDAD)
                 for v in cbm["pendientes"].values()):
            cbm["accion"] = ("el daemon cbm perdio `.sock.identity` (unverified) y no se arregla solo: "
                             "avisa a la persona usuaria y, con su aprobacion, "
                             "`contexto.py limpiar-cbm --reiniciar-daemon`")
        else:
            cbm["accion"] = ("pendiente: se reintenta solo en el proximo worktree start o "
                             "cierre; no lo reintentes a mano ni toques el daemon "
                             "(daemon stop / kill)")


def _drenar_cbm(p: dict) -> None:
    """Reintenta, una vez y con enfriamiento, lo que un cierre dejo pendiente."""
    if not _cbm_pendientes(p):
        return
    parte = {"fallos": []}
    cbm_indexar(p, parte, verboso=True, intentos=1, respetar_enfriamiento=True)
    for x in parte["fallos"]:
        print(f"[!] {x}")
    for linea in lineas_cbm_pendiente(parte["cbm"]["pendientes"]):
        print(linea)


def refrescar(p: dict, *, forzar=False, max_horas=None, con_vault=True,
              con_hub=True, verboso=True) -> dict:
    """Actualiza grafos vencidos, combina, deriva al hub y regenera el vault.

    Nunca lanza: devuelve un parte con lo que se hizo y lo que fallo. Un
    refresco fallido no debe tumbar el flujo, pero TAMPOCO puede reportarse
    como exito: el parte lo dice y quien llama decide.

    HARNESS_SIN_CONTEXTO NO se mira aqui: esa variable apaga el refresco
    AUTOMATICO (start/close), no una invocacion explicita. Si apagara esta
    tambien, `contexto.py refrescar` mentiria en silencio en CI.
    """
    e = estado_contexto(p)
    tope = max_horas if max_horas is not None else e["max_horas"]
    parte = {"at": now_iso(), "actualizadas": [], "omitidas": [],
             "fallos": [], "combinado": None, "hub": None, "vault": None}

    # Independiente de graphify: se indexa aunque graphify falte.
    cbm_indexar(p, parte, verboso, forzar=forzar)

    if not shutil.which("graphify"):
        parte["fallos"].append("graphify no esta en el PATH")
        # El vault no necesita graphify (sale del backlog y los docs): cortar
        # aqui lo dejaba sin regenerar nunca en una maquina sin graphify. El
        # hub si se salta: derivaria del mismo grafo viejo.
        if con_vault:
            _construir_vault(p, parte, verboso)
        return parte

    subrepos = e.get("subrepos_sin_grafos") or []
    for r in e["raices"]:
        raiz = Path(r["path"])
        vencido = forzar or not r["existe"] or (r["edad_h"] or 0) > tope or r.get("cambio")
        if not vencido:
            parte["omitidas"].append(r["nombre"])
            continue
        huella = _huella_raiz(raiz)   # antes de correr: es el codigo que graphify va a leer
        sub = "update" if r["existe"] else "extract"
        cmd = ["graphify", sub, str(raiz)] + (["--code-only"] if sub == "extract" else [])
        code, out = _run(cmd, raiz)
        # exit 0 no alcanza: graphify puede salir limpio sin dejar el grafo
        # (raiz sin codigo reconocible, permisos, escritura a medias). Si lo
        # contaramos por el codigo de salida, el parte diria "actualizadas" y
        # el merge de mas abajo se saltearia en silencio sobre datos viejos.
        comprobar_sub = subrepos if (not r.get("declarada", True) and subrepos) else None
        ok, motivo = (False, "") if code != 0 else _grafo_utilizable(
            Path(r["graph"]), subrepos=comprobar_sub)
        if code != 0:
            parte["fallos"].append(f"graphify {sub} {r['nombre']}: {out[-400:]}")
        elif not ok:
            parte["fallos"].append(
                f"graphify {sub} {r['nombre']}: salio 0 pero {motivo}")
        else:
            parte["actualizadas"].append(r["nombre"])
            # Verificado al dia aunque graphify no haya reescrito nada.
            (Path(r["graph"]).parent / SELLO_VERIFICADO).write_text(
                now_iso() + "\n" + (f"{_PREFIJO_HUELLA}{huella}\n" if huella else ""), encoding="utf-8")
        if verboso:
            print(f"   graphify {sub} {r['nombre']}: {'ok' if ok else 'FALLO'}")

    # Combinar solo si hay mas de una raiz declarada. Ojo: se comparan los
    # grafos PRESENTES contra los DECLARADOS. Si una raiz no dejo el suyo,
    # 'len(grafos) > 1' podia ser falso y el merge se salteaba sin dejar
    # rastro: el parte quedaba con combinado=None y sin un solo fallo, o
    # peor, combinaba un subconjunto silencioso y el briefing salia mocho.
    declaradas = [Path(r["graph"]) for r in e["raices"]]
    grafos = [g for g in declaradas if g.exists()]
    faltantes = [str(g) for g in declaradas if not g.exists()]
    if len(declaradas) > 1 and faltantes:
        parte["fallos"].append(
            "no se combina el grafo: faltan " + ", ".join(faltantes))
        if verboso:
            print(f"   merge-graphs: OMITIDO, faltan {len(faltantes)} grafo(s)")
    elif len(grafos) > 1:
        destino = graph_path(p)
        destino.parent.mkdir(parents=True, exist_ok=True)
        # cwd neutro y rutas ABSOLUTAS: graphify etiqueta los repos por el
        # nombre del directorio y con rutas relativas los etiqueta como 'repo'.
        code, out = _run(["graphify", "merge-graphs", *[str(g) for g in grafos],
                          "--out", str(destino)], Path(destino.parent))
        parte["combinado"] = str(destino) if code == 0 else None
        if code != 0:
            parte["fallos"].append(f"merge-graphs: {out[-400:]}")
        elif verboso:
            print(f"   merge-graphs -> {destino.name}: ok")

    if con_hub and os.environ.get("HARNESS_SIN_HUB", "").strip().lower() not in ("", "0", "false", "no"):
        parte["hub"] = "omitido (HARNESS_SIN_HUB)"   # se dice: no es un ok
    elif con_hub:
        code, out = _run([sys.executable, str(Path(__file__).parent / "hub.py"),
                          "derivar-graphify"], p["root"])
        parte["hub"] = "ok" if code == 0 else out[-300:]
        if code != 0:
            parte["fallos"].append(f"hub derivar-graphify: {out[-300:]}")
        elif verboso:
            print("   hub derivar-graphify: ok")

    if con_vault:
        _construir_vault(p, parte, verboso)
    return parte


def _construir_vault(p: dict, parte: dict, verboso: bool) -> None:
    code, out = _run([sys.executable, str(Path(__file__).parent / "vault.py"),
                      "build"], p["root"])
    parte["vault"] = "ok" if code == 0 else out[-300:]
    if code != 0:
        parte["fallos"].append(f"vault build: {out[-300:]}")
    elif verboso:
        print("   vault build: ok")


def refrescar_si_vencido(p: dict, *, etiqueta: str, bloqueante=False) -> dict | None:
    """Gancho para worktree start / gate close. Avisa, no miente, no bloquea."""
    if _desactivado():
        print(f"[i]  HARNESS_SIN_CONTEXTO: sin refresco automatico ({etiqueta}).")
        return None
    e = estado_contexto(p)
    if e["fresco"] and not e["vault"]["vencido"]:
        _drenar_cbm(p)  # el grafo fresco no dice nada de un cbm que quedo pendiente
        print(f"[i]  contexto fresco ({etiqueta}); no hay nada que refrescar.")
        return None
    if e["fresco"]:
        # Solo cambio el backlog o un doc: regenerar el vault basta, sin
        # relanzar el merge de grafos ni el hub.
        _drenar_cbm(p)
        print(f"[i]  grafo fresco, vault desactualizado; regenerandolo antes de {etiqueta}...")
        parte = {"at": now_iso(), "fallos": [], "vault": None}
        _construir_vault(p, parte, verboso=True)
    else:
        print(f"[i]  contexto vencido ({', '.join(e['vencidas'])}); refrescando antes de {etiqueta}...")
        parte = refrescar(p, con_vault=True, con_hub=True)
    if parte["fallos"]:
        print("[!] el refresco de contexto no quedo completo:")
        for x in parte["fallos"]:
            print(f"     - {x}")
        if bloqueante:
            sys.exit("[!!] contexto no refrescado y se pidio bloqueante")
    for linea in lineas_cbm_pendiente((parte.get("cbm") or {}).get("pendientes")):
        print(linea)
    return parte


def cmd_refrescar(args) -> None:
    p = paths()
    parte = refrescar(p, forzar=args.forzar, max_horas=args.max_horas,
                      con_vault=not args.sin_vault, con_hub=not args.sin_hub)
    print(json.dumps(parte, ensure_ascii=False, indent=2))
    sys.exit(1 if parte["fallos"] else 0)


def cmd_cbm(args) -> None:
    parte = {"fallos": []}
    cbm_indexar(paths(), parte, verboso=True, forzar=args.forzar)
    print(json.dumps(parte, ensure_ascii=False, indent=2))
    # Omitido (sin binario / apagado) o pendiente no son exito silencioso: este
    # es el comando explicito, asi que sale con 1. El cierre automatico no.
    sys.exit(1 if parte["fallos"] or parte["cbm"]["omitido"]
             or parte["cbm"]["pendientes"] else 0)


def cmd_limpiar_cbm(args) -> None:
    import cbm_procesos
    if args.reiniciar_daemon:
        env_cbm: dict[str, str] = {}
        try:
            env_cbm = _cbm_env_proyecto(paths(), preparar=False)
        except SystemExit:
            pass
        sys.exit(cbm_procesos.reiniciar_daemon(solo_avisar=args.solo_avisar,
                                               env_cbm=env_cbm or None))
    sys.exit(cbm_procesos.limpiar(matar_huerfanos=not args.solo_avisar))


_DIRS_CODIGO_RAIZ = frozenset(("src", "projects", "app", "apps", "packages", "cmd", "internal", "Sources", "lib"))
_EXTS_CODIGO_RAIZ = frozenset((".go", ".ts", ".tsx", ".js", ".jsx", ".cs", ".py", ".rs", ".java", ".kt", ".swift"))


def _raiz_tiene_codigo_propio(raiz: Path, subrepos: list[Path]) -> bool:
    """True si la raiz tiene codigo fuente propio fuera de sus sub-repos git.

    Evita incluir como raiz de grafo un meta-repo que solo tiene una solucion
    agregadora (`Alfa.local.slnx`), `deploy/` y `docs/`, mientras si incluye
    raices reales como `proyectos/Epsilon` (`projects/`, `angular.json`).
    """
    nombres_sub = {s.name for s in subrepos}
    ignorar = nombres_sub | {"docs", "harness", "graphify-out", "deploy", "node_modules", "dist", "build", "bin", "obj"}
    for item in raiz.iterdir():
        if item.name.startswith(".") or item.name.endswith("-wt") or item.name in ignorar:
            continue
        if item.is_dir() and item.name in _DIRS_CODIGO_RAIZ:
            return True
        if item.is_file() and item.suffix.lower() in _EXTS_CODIGO_RAIZ:
            return True
    return False


def construir_grafos_config(p: dict, *, incluir_raiz: bool = False,
                            incluir_enlaces: bool = False,
                            extras: list[str] | None = None,
                            max_horas: int = 12) -> dict:
    """Construye el contenido de harness/grafos.json con los sub-repos reales."""
    raiz = p["root"].resolve()
    raices: list[dict[str, str]] = []
    vistas: set[Path] = set()

    def agregar(nombre: str, ruta_cfg: str, abs_path: Path) -> None:
        res = abs_path.resolve()
        if res in vistas:
            return
        vistas.add(res)
        raices.append({"nombre": nombre, "path": ruta_cfg})

    subrepos: list[Path] = []
    for d in sorted(raiz.iterdir()):
        if (not d.is_dir() or d.name.startswith(".") or d.name.endswith("-wt")
                or d.name in ("docs", "harness", "node_modules")):
            continue
        if d.is_symlink() and not incluir_enlaces:
            continue
        if _es_clon(d):
            subrepos.append(d)

    if incluir_raiz:
        agregar(raiz.name, ".", raiz)
    else:
        try:
            import stack
            if (_es_clon(raiz) and _raiz_tiene_codigo_propio(raiz, subrepos)
                    and stack.detectar_stack_directorio(raiz)["stack"] != "generico"):
                agregar(raiz.name, ".", raiz)
        except Exception:
            pass

    for d in subrepos:
        agregar(d.name, d.name, d)

    for item in extras or []:
        if "=" in item:
            nombre, crudo = item.split("=", 1)
            nombre = nombre.strip()
            crudo = crudo.strip()
        else:
            crudo = item.strip()
            nombre = Path(crudo).expanduser().name
        ruta = Path(crudo).expanduser()
        abs_ruta = ruta.resolve() if ruta.is_absolute() else (raiz / ruta).resolve()
        if not abs_ruta.is_dir():
            sys.exit(f"[!!] raiz de grafo inexistente: {abs_ruta}")
        if not nombre:
            nombre = abs_ruta.name
        agregar(nombre, crudo, abs_ruta)

    if not raices:
        agregar(raiz.name, ".", raiz)

    cfg: dict = {"max_horas": max_horas, "raices": raices}
    if len(raices) > 1:
        cfg["combinado"] = "graphify-out/merged-graph.json"
    return cfg


def cmd_init_grafos(args) -> None:
    """Genera harness/grafos.json con los repos reales del proyecto multi-repo."""
    p = paths()
    destino = p["grafos"]
    if destino.exists() and not args.forzar and not args.dry_run:
        sys.exit(f"[!!] {destino} ya existe. Usa --forzar para regenerarlo o --dry-run para previsualizar.")
    cfg = construir_grafos_config(
        p, incluir_raiz=args.incluir_raiz, incluir_enlaces=args.incluir_enlaces,
        extras=args.raices, max_horas=args.max_horas)
    texto = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    if args.dry_run:
        print(texto, end="")
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(texto, encoding="utf-8")
    nombres = ", ".join(r["nombre"] for r in cfg["raices"])
    print(f"[ok] {destino} generado con {len(cfg['raices'])} raiz(ces): {nombres}")
    print("[i]  Siguiente paso: contexto.py refrescar")


# --- briefing compacto ------------------------------------------------------

def _cargar_grafo(p: dict):
    g = graph_path(p)
    if not g.exists():
        return None
    try:
        return json.loads(g.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _servicio_de(src: str) -> str | None:
    m = SERVICE_RE.search(str(src or "").replace("\\", "/"))
    return m.group(1) if m else None


# Lo que el arnes genera o instala no es codigo del producto: el vault, la normativa
# de cada host y los validadores. Vale a cualquier profundidad: en una raiz con un
# repo por servicio la ruta es `ms-x/.claude/skills/...`, no `.claude/...`.
_RUIDO_SUPERFICIE = re.compile(
    r"(^|/)(docs/vault|\.claude|\.agents|\.gemini|\.grok)/"
    r"|(^|/)scripts/(check-architecture\.(py|mjs)|validate-agent-skills\.mjs)$")


def superficie(graph: dict, micros: list[str], tope=12, *,
               unica_raiz: str | None = None,
               alias_repos: dict[str, str] | None = None) -> dict:
    """Archivos del/los micros con mas acoplamiento HACIA AFUERA.

    El grafo crudo (`graphify query`) devuelve decenas de nodos sin jerarquia y
    se trunca a mitad de camino. Aqui se agrega por archivo y se ordena por
    aristas utiles que cruzan el limite del archivo: es lo que un implementer o
    un revisor necesita mirar primero, en una fraccion de los tokens.

    Soporta tanto grafos monorepo/carpeta (`source_file: ms-foo/internal/...`)
    como grafos combinados por servicio (`repo: ms-foo`, `source_file: internal/...`)
    y proyectos de una sola raiz (`unica_raiz`), descartando notas generadas del
    vault y carpetas de reglas de agentes para no tapar el codigo real.
    """
    nodes = {n.get("id"): n for n in graph.get("nodes", []) if isinstance(n, dict)}
    edges = graph.get("edges") or graph.get("links") or []
    ambitos = [m.strip("/").replace("\\", "/") for m in micros if m.strip("/")]
    mapa_alias = alias_repos or {}

    def _repo_canonico(n: dict) -> str:
        crudo = str(n.get("repo") or "").strip()
        return mapa_alias.get(crudo, crudo)

    def _repo_coincide(repo: str, crudo: str, ambito: str) -> bool:
        for etiqueta in (repo, crudo):
            if etiqueta and (etiqueta == ambito or etiqueta.endswith("_" + ambito)):
                return True
        return False

    def _quitar_prefijo_rel(valor: Any) -> str:
        ruta = str(valor or "").replace("\\", "/")
        while ruta.startswith("./"):
            ruta = ruta[2:]
        return ruta.lstrip("/")

    def archivo_de(n: dict) -> str:
        ruta = _quitar_prefijo_rel(n.get("source_file"))
        if not ruta or _RUIDO_SUPERFICIE.search(ruta):
            return ""
        repo = _repo_canonico(n)
        if repo and not ruta.startswith(repo + "/") and repo not in ruta.split("/")[:2]:
            return f"{repo}/{ruta}"
        return ruta

    def ambito_de(n: dict) -> str | None:
        ruta = _quitar_prefijo_rel(n.get("source_file"))
        if not ruta or _RUIDO_SUPERFICIE.search(ruta):
            return None
        crudo = str(n.get("repo") or "").strip()
        repo = _repo_canonico(n)
        if not ambitos:
            return repo or _servicio_de(ruta) or unica_raiz
        for a in ambitos:
            if _repo_coincide(repo, crudo, a):
                return a
            if not crudo and unica_raiz and a == unica_raiz:
                return a
            if a == _servicio_de(ruta) or re.search(
                    rf"(^|/){re.escape(a)}(/|$)", ruta):
                return a
        return None

    dentro, salientes = {}, {}
    vistos: set[str] = set()
    for e in edges:
        rel = str(e.get("relation") or e.get("type") or "").lower()
        if rel not in REL_UTILES:
            continue
        ns, nt = nodes.get(e.get("source")), nodes.get(e.get("target"))
        if not ns or not nt:
            continue
        fs, ft = archivo_de(ns), archivo_de(nt)
        if fs == ft or not fs or not ft:
            # Un nodo sin source_file no ubica nada: contarlo produce filas
            # "a --references--> " que ocupan lugar y no dicen adonde ir.
            continue
        ss, st = ambito_de(ns), ambito_de(nt)
        if ambitos and ss is None and st is None:
            continue
        for x in (ss, st):
            if x:
                vistos.add(x)
        if ss is not None:
            dentro[fs] = dentro.get(fs, 0) + 1
            if st != ss:
                # Solo interesa lo que CRUZA el limite del ambito: dentro de un
                # mismo servicio el acoplamiento ya lo resume 'archivos'.
                salientes[(fs, ft, rel)] = salientes.get((fs, ft, rel), 0) + 1
        if st is not None and st != ss:
            dentro[ft] = dentro.get(ft, 0) + 1
    top_arch = sorted(dentro.items(), key=lambda x: -x[1])[:tope]
    top_cross = sorted(salientes.items(), key=lambda x: -x[1])[:tope]
    return {"archivos": top_arch, "cruces": top_cross,
            "n_archivos": len(dentro), "n_cruces": len(salientes),
            "sin_match": [a for a in ambitos if a not in vistos]}


TOPE_IMPACTO = 4   # servicios cuyo impacto entra al brief; el resto se nombra


def _hub_apagado() -> str | None:
    """Variable que impide consultar el hub, o None. Los tests y el CI del arnes no
    deben abrir conexiones a la base real por generar un brief."""
    for var in ("HARNESS_SIN_HUB", "HARNESS_SIN_CONTEXTO"):
        if os.environ.get(var, "").strip().lower() not in ("", "0", "false", "no"):
            return var
    return None


def _impacto_hub(micro: str) -> list[str]:
    apagado = _hub_apagado()
    if apagado:
        return [f"(hub no disponible: no se consulta con {apagado})"]
    code, out = _run([sys.executable, str(Path(__file__).parent / "hub.py"),
                      "impacto", "--microservicio", micro], Path.cwd())
    if code != 0:
        return [f"(hub no disponible: {out.splitlines()[0][:120] if out else 'sin salida'})"]
    return [l for l in out.splitlines() if l.strip()]


def _impacto_compacto(proyecto: str, micro: str) -> list[str]:
    """Una linea por servicio en vez del reporte entero del hub.

    `hub.py impacto` imprime cabecera, secciones y una linea por dependencia:
    x4 servicios son ~40 lineas para decir dos listas de nombres. El brief se
    lee entero en cada arranque, asi que aqui gana la densidad.
    """
    nombre = micro.split("/")[-1]
    filas = _impacto_hub(f"{proyecto}/{nombre}")
    rompe, depende, seccion = [], [], None
    for l in filas:
        s = l.strip()
        if s.startswith("Si tocas esto"):
            seccion = rompe
        elif s.startswith("Depende de"):
            seccion = depende
        elif s.startswith(("<-", "->")) and seccion is not None:
            seccion.append(s[2:].split("[")[0].strip().split("/")[-1])
        elif "no disponible" in s:
            return [f"  [{nombre}] {s}"]
        elif "no existe en el hub" in s:
            # No es lo mismo que "nadie depende de el": el hub no lo conoce.
            return [f"  [{nombre}] NO esta en el hub: su impacto no se conoce (hub.py descubrir --aplicar)"]
    if not rompe and not depende:
        return [f"  [{nombre}] sin dependencias declaradas en el hub"]
    return [f"  [{nombre}] rompe a: {', '.join(rompe) or '-'} | usa: {', '.join(depende) or '-'}"]


def _lineas_impacto(proyecto: str, micros: list[str]) -> list[str]:
    if not micros:
        return []
    L = ["", "impacto cross-repo (Memory Hub):"]
    for m in micros[:TOPE_IMPACTO]:
        L += _impacto_compacto(proyecto, m)
    if len(micros) > TOPE_IMPACTO:
        # Un conteo parcial nunca se reporta como total.
        L.append(f"  (+{len(micros) - TOPE_IMPACTO} sin consultar: {', '.join(micros[TOPE_IMPACTO:])}; "
                 "hub.py impacto --microservicio <proyecto>/<servicio>)")
    return L


def _lecciones(data: dict | None = None) -> list[str]:
    """Lecciones RELEVANTES: las que este proyecto ya declaro en algun cierre.

    `leccion.py list` enumera todas las skills instaladas del perfil (>100 en
    una maquina usada): pegarlas en cada brief es ruido caro que empuja fuera
    lo que si importa. El indice completo sigue a un comando de distancia.
    """
    usadas = sorted({str(f["leccion"]) for f in (data or {}).get("features", [])
                     if f.get("leccion") and f["leccion"] != "ninguna"})
    code, out = _run([sys.executable, str(Path(__file__).parent / "leccion.py"),
                      "list"], Path.cwd())
    if code != 0:
        return [f"{c}  (no se pudo verificar si esta instalada)" for c in usadas]
    catalogo = {}
    for ln in out.splitlines():
        if ln.startswith("   ") and "lineas" in ln:
            nombre = ln.strip().split()[0].split("/")[-1]
            catalogo[nombre] = ln.strip()
    filas = []
    for c in usadas:
        filas.append(catalogo.get(c, f"{c}  <- FALTA: declarada en un cierre pero no instalada"))
    return filas


# Documentos que registran una decision ya tomada: cambian lo que se puede
# disenar, y el spec es el momento de enterarse.
PREFIJOS_DECISION = ("decision", "enmienda", "acta", "adr", "errata")


def _docs_humanos(p: dict) -> list[Path]:
    """Los .md de docs/ que escribio alguien: sin .git/.obsidian ni el vault
    generado (sale del mismo backlog que el brief), pero con vault/notas/."""
    docs = p["docs"]
    out: list[Path] = []
    for raiz, dirs, archivos in os.walk(docs):
        rel = Path(raiz).relative_to(docs).parts
        dirs[:] = [d for d in dirs if not d.startswith(".")
                   and (rel != ("vault",) or d == "notas")]
        if rel == ("vault",):
            continue
        out += [Path(raiz) / a for a in archivos if a.endswith(".md") and (Path(raiz) / a).is_file()]
    return out


def _menciona(texto: str, nombres: list[str]) -> bool:
    # Con borde: 'admin' no debe enganchar 'administrador' ni 'front-admin'.
    return any(re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", texto)
               for n in nombres)


def _mtime_seguro(q: Path) -> float:
    try:
        return q.stat().st_mtime
    except OSError:
        return 0.0


def _relacionados(p: dict, data: dict, f: dict, micros: list[str],
                  tope: int) -> list[str]:
    """Rutas de docs/ que conviene abrir ANTES de disenar. Solo rutas.

    Buscar por nombre de servicio a secas no sirve: en un proyecto real
    `ms-tenant-service` aparece en 539 archivos (~2,7M tokens). Aqui se
    recorren NOMBRES de archivo y solo se lee el texto de los pocos que son
    decisiones o notas propias; el resto del ranking sale del backlog.
    """
    if tope <= 0:
        return []
    fid = str(f["id"])
    tok = re.compile(rf"(?:^|[-_]){re.escape(fid)}(?:[-_]|$)")
    propios = {spec_path(p, f).resolve(), impl_path(p, f).resolve()}  # ya en el pie
    docs = sorted(_docs_humanos(p), key=lambda q: -_mtime_seguro(q))

    def rel(q: Path) -> str:
        return q.relative_to(p["root"]).as_posix()

    def leer(q: Path) -> str:
        try:
            return q.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    notas, de_esta, decisiones = [], [], []
    vistos: set[str] = set()
    for q in docs:
        partes = q.relative_to(p["docs"]).parts
        if partes[:2] == ("vault", "notas"):
            t = leer(q)
            if re.search(rf"Feature-{re.escape(fid)}(?!\d)", t) or _menciona(t, micros):
                notas.append(("tuya", rel(q)))
            continue
        # la primera carpeta o archivo cuyo nombre lleva el id: una carpeta
        # entera de artefactos de la feature es UNA entrada, no veinte.
        i = next((k for k, x in enumerate(partes)
                  if tok.search(Path(x).stem if k == len(partes) - 1 else x)), None)
        if i is not None and q.resolve() not in propios:
            ruta = (p["docs"].joinpath(*partes[:i + 1]))
            clave = rel(ruta) + ("/" if i < len(partes) - 1 else "")
            if clave not in vistos:
                vistos.add(clave)
                de_esta.append(("feature", clave))
            continue
        if q.stem.lower().startswith(PREFIJOS_DECISION):
            t = leer(q)
            if re.search(rf"#{re.escape(fid)}\b", t) or _menciona(t, micros):
                decisiones.append(("decision", rel(q)))

    previas = []
    comunes = set(micros)
    otras = [x for x in data["features"] if str(x.get("id")) != fid
             and x.get("status") == "done" and comunes & set(_micros_declarados(x))]
    for x in sorted(otras, key=lambda x: str(x.get("closed_at") or ""), reverse=True):
        doc = next((d for d in (review_path(p, x), spec_path(p, x)) if d.exists()), None)
        if doc:
            svc = ", ".join(sorted(comunes & set(_micros_declarados(x))))
            previas.append(("previa", f"{rel(doc)}  (#{x['id']} "
                                      f"{str(x.get('name', ''))[:50]}; {svc})"))

    # Cupo por tipo en orden de prioridad: lo tuyo, lo de esta feature, las
    # decisiones y al final las features vecinas (las hay por decenas).
    filas, sobran = [], 0
    for grupo, cupo in ((notas, 2), (de_esta, 3), (decisiones, 3), (previas, 3)):
        toma = grupo[:max(0, min(cupo, tope - len(filas)))]
        filas += toma
        sobran += len(grupo) - len(toma)
    if not filas:
        return []
    L = ["", "documentos relacionados (solo rutas; abre los que toquen el diseno):"]
    L += [f"  {tipo:<8}  {ruta}" for tipo, ruta in filas]
    if sobran:
        L.append(f"  (+{sobran} mas sin listar)")
    return L


def _repos_de_la_feature(p: dict, f: dict, micros: list[str]) -> tuple[list[tuple[str, Path]], list[str]]:
    """([(nombre, ruta)], microservicios sin repo localizable). El primero es el arbol de la feature."""
    import stack
    raiz = p["root"]
    principal = raiz
    wt = f.get("worktree")
    if wt and (raiz / wt).exists():
        principal = raiz / wt
    repos: list[tuple[str, Path]] = [(principal.name, principal.resolve())]

    def agregar(nombre: str, ruta: Path) -> None:
        ruta = ruta.resolve()
        if ruta.is_dir() and all(ruta != r for _, r in repos):
            repos.append((nombre, ruta))

    for fila in (f.get("multi_repo") or {}).get("repos", []):
        arbol = Path(str(fila.get("worktree") or fila.get("repo") or ""))
        if str(arbol) not in ("", "."):
            agregar(str(fila.get("microservicio") or arbol.name), arbol)
    # Los microservicios se declaran por nombre: se buscan entre los repos del proyecto
    # (raices de harness/grafos.json incluidas), que pueden vivir fuera de la raiz.
    por_nombre = {Path(d["path"]).name: Path(d["path"]) for d in stack.detectar_todos_los_destinos(raiz)}
    from comun import servicios_del_proyecto
    for nombre_servicio, info in servicios_del_proyecto(p).items():
        por_nombre.setdefault(nombre_servicio, info["path"])   # incluye la raiz por su nombre declarado
    sin_repo = []
    for m in micros:
        nombre = m.split("/")[-1]
        if any(n == nombre for n, _ in repos[1:]):
            continue   # ya entro con su worktree: el checkout esta en la rama de integracion
        ruta = por_nombre.get(nombre) or (raiz / nombre if (raiz / nombre).is_dir() else None)
        if ruta is None:
            sin_repo.append(m)
        elif ruta.resolve() != raiz.resolve() or principal == raiz:
            agregar(nombre, ruta)
    sin_alcance_fijado = (
        not f.get("last_spec_sig")
        and f.get("status") in ("todo", "pending")
        and not f.get("worktree")
        and not (f.get("multi_repo") or {}).get("repos")
    )
    if (len(repos) == 1 and not micros and not sin_repo
            and (stack.detectar_stack_directorio(principal)["stack"] == "generico"
                 or sin_alcance_fijado)):
        for d in stack.detectar_todos_los_destinos(raiz):
            if d["stack"] != "generico":
                agregar(Path(d["path"]).name, Path(d["path"]))
        for nombre_servicio, info in servicios_del_proyecto(p).items():
            if stack.detectar_stack_directorio(info["path"])["stack"] != "generico":
                agregar(nombre_servicio, info["path"])
    return repos, sin_repo


def _lineas_stack(p: dict, data: dict, f: dict, micros: list[str]) -> list[str]:
    import stack
    repos, sin_repo = _repos_de_la_feature(p, f, micros)
    L: list[str] = []
    vistos: set[str] = set()
    otros: list[str] = []
    detectados = [(nombre, ruta, stack.detectar_stack_directorio(ruta)) for nombre, ruta in repos]
    normativos = [x for x in detectados if x[2]["stack"] != "generico"]
    for i, (nombre, ruta, det) in enumerate(normativos):
        sid = det["stack"]
        normativa = stack.cargar_manifest(sid).get("normative", {})
        reglas = normativa.get("rules", [])
        excluidas = stack.skills_excluidas(data.get("rules"), sid)
        skills = [x for x in normativa.get("skills", []) if x not in excluidas]
        if i == 0:
            L.append("")
            # El primero con stack normativo: el arbol de la feature o, si la raiz
            # no tiene stack propio, el primer microservicio que si lo tiene.
            donde = "" if ruta == repos[0][1] else f" · en {nombre}"
            L.append(f"stack detectado: {det['name']} ({sid}, confianza {det['confidence']}%){donde}")
            if reglas:
                L.append("reglas del stack: " + ", ".join(reglas))
            if skills:
                L.append(f"skills del stack ({len(skills)}): " + ", ".join(skills))
            vistos.add(sid)
            continue
        otros.append(f"  {nombre}: {det['name']} ({sid}) · {ruta}")
        if sid in vistos:
            otros.append(f"      mismas reglas y skills de {sid} que arriba")
        else:
            vistos.add(sid)
            if reglas:
                otros.append("      reglas: " + ", ".join(reglas))
            if skills:
                otros.append(f"      skills ({len(skills)}): " + ", ".join(skills))
        if not any((ruta / d / "rules").is_dir() for d in (".claude", ".agents", ".gemini")):
            otros.append("      [!] reglas y skills del stack NO instaladas en ese repo: este brief las trae "
                         f"desde la plantilla; para dejarlas en el repo: stack.py normalizar --repo {ruta}")
    if otros:
        L.append("")
        L.append("otros repos de la feature con stack normativo (cada uno con SUS reglas y skills):")
        L += otros
    if sin_repo:
        L.append(f"[i] microservicios declarados sin repo localizable: {', '.join(sin_repo)} "
                 "(su stack NO se detecto)")
    return L


def lineas_modo(f: dict) -> list[str]:
    """El modo de implementacion, como lo registro worktree.py start.

    Antes el brief "activaba" el modo pair solo si detectaba un stack, y nada lo
    registraba. Ahora pair es el modo por defecto en cualquier repo, queda en el
    backlog, y close exige su rastro: la lista de tests sellada. En pair el agente
    avanza solo: el brief le dice cuando un formulario hace falta y cuando no.
    """
    import normas
    modo = f.get("modo")
    # El protocolo va en el brief, no solo en el prompt del host: un agente al que
    # se le delega con el brief pegado no tiene commands/ ni agents/.
    protocolo = [
        "  protocolo (TDD vertical): un test a la vez en la costura publica -> Red -> codigo minimo -> "
        "Green -> refactor en verde. Nunca todos los tests primero.",
        "  5 paradas: (1) decision de diseno fuera del plan/spec, (2) alcance que ningun AC pide, "
        "(3) pasar exige cambiar, saltar o borrar un test, (4) dos intentos sin verde, "
        "(5) el paso supera ~50 lineas o 3 archivos.",
        "  que hace cada una: (1), (3) y (4) preguntan. (2) no pregunta: no lo agregues, anotalo como "
        "hallazgo y sigue. (5) no pregunta: parte el paso tu y sigue.",
        "  detalle: " + normas.comando("normas.py", "--ref", "vertical-slice", "--completa"),
        "  hallazgos: lo que encuentres fuera de los AC no abre una ficha. Si es de esta feature, "
        "arreglalo aqui (enmienda si cambia un AC); si no, anotalo: "
        + normas.comando("hallazgo.py", "anotar", "--texto", "<hallazgo>") + " [--feature <id>]",
    ]
    if modo == "pair":
        herramienta = (
            " (en AGY usa ask_question; en Gemini CLI usa formulario Markdown)"
            if _host() == "gemini" else ""
        )
        return ["modo pair automatico: ACTIVADO (por defecto en cualquier repo; registrado en el backlog)",
                f"  antes de escribir codigo: lista de tests en docs/tests-{f['id']}.md (un test por AC). "
                "Sellala tu: " + normas.comando("gate.py", "sellar-tests", "--feature", str(f["id"]))
                + ". Muestrala en el chat y empieza: no esperes aprobacion (close exige el sello).",
                "  ritmo: avanza ciclo tras ciclo, sin preguntar si sigues. Reporta cada ciclo en una "
                "linea. Commitea en la rama de la feature sin pedir permiso, funcionalidad y refactor "
                "en commits separados. Pausa tras cada ciclo solo si el usuario pide \"paso a paso\".",
                *protocolo,
                "  formulario SOLO para: las paradas (1), (3) y (4); quitar un test sellado; un AC que "
                "queda solo con verificacion manual; lo que sella el usuario (enmienda, ficha nueva, "
                "cierre, un guardrail); y los AC manuales que no pudiste comprobar tu en la aplicacion. "
                "Lo demas lo decides tu y lo reportas.",
                f"  como preguntar: junta las preguntas pendientes en UN formulario{herramienta}, con la opcion "
                "recomendada primero. Mientras esperas, sigue con lo que no depende de la respuesta.",
                "  si eres un subagente: no puedes preguntar al usuario. Devuelve la pregunta a quien te lanzo."]
    if modo == "delegado":
        return ["modo delegado: el usuario lo pidio o la sesion no tiene usuario (subagente implementer)",
                *protocolo,
                "  en una parada que pregunta: detente y devuelve la pregunta a quien te delego; no decidas tu.",
                "  este brief es tu paquete completo: reglas del stack, indice de skills con el comando "
                "para leer cada una, y normas con el comando para leer cada referencia."]
    return ["modo de implementacion: sin registrar (spec aprobado antes de que el modo se registrara): "
            f"fijalo con worktree.py modo --feature {f['id']} --pair (o --delegado --yes con el SI del usuario)",
            *protocolo,
            "  en una parada que pregunta: detente y pregunta (al usuario, o a quien te delego)."]


def _sin_declarar(item: dict) -> str:
    """Lo que el origen agrega cuando se entrega una edicion del proyecto que nadie declaro."""
    import copias
    if item.get("estado") == copias.MODIFICADA and not item.get("declarada"):
        return "; edicion del proyecto SIN DECLARAR: stack.py declarar-edicion"
    return ""


def _texto_regla(repos_del_stack: list[Path], sid: str, nombre: str) -> tuple[str, str]:
    """(cuerpo, origen) de una regla: la copia del proyecto si existe, si no la de la skill."""
    import stack
    viejas = False
    for repo in repos_del_stack:
        for carpeta in (".claude", ".agents", ".gemini"):
            ruta = repo / carpeta / "rules" / nombre
            if not ruta.is_file():
                continue
            # Una copia que quedo vieja no se entrega: el implementer leeria una norma
            # que la plantilla ya corrigio. La que el proyecto edito si manda.
            item = stack.copia_vigente(repo, sid, f"{carpeta}/rules/{nombre}")
            if item:
                return stack._leer_cuerpo_sin_frontmatter(ruta), f"{repo.name}/{carpeta}/rules" + _sin_declarar(item)
            viejas = True
    ruta = stack.STACKS_DIR / sid / "rules" / nombre
    origen = ("plantilla de la skill; la copia del repo esta desactualizada: stack.py normalizar"
              if viejas else "plantilla de la skill")
    return (stack._leer_cuerpo_sin_frontmatter(ruta), origen) if ruta.is_file() else ("", "")


def _skill_md(repos_del_stack: list[Path], sid: str, nombre: str) -> tuple[Path | None, str]:
    """(SKILL.md, origen) de una skill del stack: la copia del proyecto si existe, si no la plantilla."""
    import stack
    for repo in repos_del_stack:
        for carpeta in (".claude", ".agents", ".gemini"):
            ruta = repo / carpeta / "skills" / nombre / "SKILL.md"
            item = stack.copia_vigente(repo, sid, f"{carpeta}/skills/{nombre}") if ruta.is_file() else None
            if item:
                return ruta, f"{repo.name}/{carpeta}/skills" + _sin_declarar(item)
    ruta = stack.STACKS_DIR / sid / "skills" / nombre / "SKILL.md"
    return (ruta, "plantilla de harness-flow") if ruta.is_file() else (None, "")


def _descripcion_skill(ruta: Path, tope: int = 160) -> str:
    """La `description` del frontmatter, en una linea. Vacia si no la tiene."""
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        return ""
    if not texto.startswith("---"):
        return ""
    lineas = texto.split("---", 2)[1].splitlines()
    for i, linea in enumerate(lineas):
        if not linea.startswith("description:"):
            continue
        valor = linea.split(":", 1)[1].strip()
        if valor in ("", ">", "|", ">-", "|-"):   # escalar de bloque: sigue en las lineas indentadas
            trozos = []
            for sig in lineas[i + 1:]:
                if sig.strip() and not sig.startswith((" ", "\t")):
                    break
                trozos.append(sig.strip())
            valor = " ".join(t for t in trozos if t)
        valor = " ".join(valor.strip("'\"").split())
        return valor if len(valor) <= tope else valor[:tope - 3].rstrip() + "..."
    return ""


def _lineas_skills(repos_del_stack: list[Path], sid: str, skills: list[str]) -> list[str]:
    """Indice de las skills de un stack: nombre, descripcion y la ruta de su SKILL.md.

    El brief solo nombraba unas pocas y dependia de que el host las tuviera
    instaladas en el repo de la sesion. Con la ruta en la mano, cualquier host
    abre la que aplique, este o no instalada: nombre y descripcion siempre a la
    vista, el cuerpo cuando la tarea lo pide.
    """
    if not skills:
        return []
    import stack
    grupos: dict[tuple[str, str], list[str]] = {}
    con_anexos: set[tuple[str, str]] = set()
    sin_archivo: list[str] = []
    for nombre in skills:
        ruta, origen = _skill_md(repos_del_stack, sid, nombre)
        if ruta is None:
            sin_archivo.append(nombre)
            continue
        desc = _descripcion_skill(ruta)
        grupo = (str(ruta.parent.parent), origen)
        grupos.setdefault(grupo, []).append(f"  - {nombre}: {desc}" if desc else f"  - {nombre}")
        if stack.anexos_skill(ruta):
            con_anexos.add(grupo)
    import normas
    L = [f"--- SKILLS DEL STACK {sid} ({len(skills)}): antes de una tarea que una de ellas cubre, "
         "ABRE su SKILL.md y siguela"]
    for (base, origen), filas in grupos.items():
        L.append(f"    en {base}/<nombre>/SKILL.md ({origen}):")
        # El comando la imprime entera: vale para un agente delegado, que puede no
        # tener permiso para abrir un archivo fuera del proyecto.
        repo = ["--repo", str(Path(base).parent.parent)] if origen != "plantilla de harness-flow" else []
        L.append("    para leer una: " + normas.comando("stack.py", "skill", "<nombre>", "--stack", sid, *repo))
        if (base, origen) in con_anexos:
            # Varias skills enlazan un playbook o una matriz ("leer al ejecutar"): se leen igual.
            L.append("    sus anexos (references/, examples/): el mismo comando con --archivo <ruta>; "
                     "la salida de la skill los lista")
        L += filas
    if sin_archivo:
        L.append(f"  [!] sin SKILL.md localizable: {', '.join(sin_archivo)}")
    return L


def texto_restriccion(valor) -> str:
    """Una restriccion de arquitectura del manifest, en una linea que diga algo.

    Unas traen `rationale`; otras son un objeto con sus sub-reglas (limites de
    capas, cabeceras, estandares de test). De esas se imprimia `rationale`, que
    no tienen: el revisor recibia el nombre de la restriccion y nada mas.
    """
    if not isinstance(valor, dict):
        return str(valor)
    if valor.get("rationale"):
        return str(valor["rationale"])

    def plano(v) -> str:
        if isinstance(v, (list, tuple)):
            return ", ".join(str(x) for x in v)
        if isinstance(v, bool):
            return "si" if v else "no"
        return str(v)
    return "; ".join(f"{k}: {plano(v)}" for k, v in valor.items())


def _host() -> str:
    """El host del agente, o '' si no se puede resolver: el brief no se cae por esto."""
    try:
        import entorno
        return entorno.host_agente()
    except Exception:
        return ""


def lineas_documentacion(sid: str, manifest: dict) -> list[str]:
    """Donde contrastar versiones y APIs de un stack: doc oficial, Context7 y su escaner.

    Solo lo recibia el revisor, y solo en los stacks cuyo manifest lo declaraba:
    el resto salia con el id de Context7 vacio. Un stack sin el bloque lo dice
    en vez de callarlo.
    """
    doc = manifest.get("documentation") or {}
    c7 = doc.get("context7") or {}
    sec = manifest.get("security_audit") or {}
    L = [f"--- DOCUMENTACION VIGENTE DEL STACK {sid}: contrasta aqui cada API o dependencia nueva"]
    if not doc:
        L.append("  [!] el manifest del stack no declara `documentation`: usa la documentacion oficial "
                 "del framework y dilo en la evidencia")
        return L
    if doc.get("official_docs"):
        L.append(f"  documentacion oficial: {doc['official_docs']}")
    if c7.get("library_id"):
        L.append(f"  Context7: {c7['library_id']} (resolve-library-id / query-docs)")
        if _host() == "hermes":
            # En Hermes el MCP entra como tools diferidas, con otro nombre.
            L.append("    en Hermes: mcp__context7__query_docs con ese libraryId "
                     "(tool_describe y tool_call; mcp__context7__resolve_library_id si no hay id)")
        elif _host() == "gemini":
            # En AGY el MCP entra lazy-loaded; en Gemini CLI se invoca directo desde ~/.gemini/settings.json.
            L.append("    en AGY: context7 es MCP lazy-loaded -> lee <appDataDir>/mcp/context7/ y llama "
                     "call_mcp_tool(ServerName='context7', ToolName='query-docs'|'resolve-library-id', Arguments=...)")
            L.append("    en Gemini CLI: invoca las tools MCP resolve-library-id / query-docs "
                     "(configuradas en ~/.gemini/settings.json)")
    for q in c7.get("suggested_queries", [])[:3]:
        L.append(f"    consulta sugerida: {q}")
    if doc.get("security_advisories"):
        L.append(f"  avisos de seguridad: {doc['security_advisories']}")
    if sec.get("command"):
        L.append(f"  escaner de dependencias: stack.py auditar --repo <repo> (corre `{sec['command']}`)")
    return L


def lineas_normativa(por_stack: dict[str, list[tuple[str, Path]]], rules: dict | None) -> list[str]:
    """Por cada stack: el TEXTO de sus reglas y el indice de sus skills, una vez por stack."""
    import stack
    L: list[str] = []
    for sid, lista in por_stack.items():
        manifest = stack.cargar_manifest(sid)
        normativa = manifest.get("normative", {})
        reglas = normativa.get("rules", [])
        excluidas = stack.skills_excluidas(rules, sid)
        skills = [x for x in normativa.get("skills", []) if x not in excluidas]
        if not reglas and not skills and not manifest.get("documentation"):
            continue
        rutas = [r for _, r in lista]
        L += ["", "=" * 72,
              f"REGLAS DEL STACK {sid} ({manifest.get('name', sid)}) - texto completo",
              f"obligatorias en: {', '.join(n for n, _ in lista)}",
              "=" * 72]
        for nombre in reglas:
            cuerpo, origen = _texto_regla(rutas, sid, nombre)
            if not cuerpo:
                L.append(f"--- {nombre}: [!] no se encontro el archivo de la regla")
                continue
            L += [f"--- {nombre} ({origen})", cuerpo]
        L += _lineas_skills(rutas, sid, skills)
        L += lineas_documentacion(sid, manifest)
    return L


def _por_stack(repos: list[tuple[str, Path]]) -> tuple[dict[str, list[tuple[str, Path]]], list[str]]:
    """({stack: [(nombre, ruta)]}, repos sin stack normativo)."""
    import stack
    por_stack: dict[str, list[tuple[str, Path]]] = {}
    genericos: list[str] = []
    for nombre, ruta in repos:
        det = stack.detectar_stack_directorio(ruta)
        if det["stack"] == "generico":
            genericos.append(nombre)
        else:
            por_stack.setdefault(det["stack"], []).append((nombre, ruta))
    return por_stack, genericos


def _para_grok(p: dict, f: dict | None, por_stack: dict, rules: dict | None, rol: str) -> list[str]:
    """En Grok, deja en .grok/ las rules y skills de este rol. En otro host no hace nada."""
    try:
        import grok_sesion
        extras = grok_sesion.arboles_extra(p["root"], f) if f else []
        return grok_sesion.publicar(p["root"], por_stack, rules, rol, extras)
    except Exception as exc:
        return [f"[!] grok sesion: no se pudieron publicar las skills y rules ({exc})"]


def _para_gemini(p: dict, f: dict | None, por_stack: dict, rules: dict | None, rol: str) -> list[str]:
    """En Gemini (AGY/CLI), publica en .agents/ y .gemini/ las rules y skills de repos hermanos."""
    try:
        import gemini_sesion
        extras = gemini_sesion.arboles_extra(p["root"], f) if f else []
        return gemini_sesion.publicar(p["root"], por_stack, rules, rol, extras)
    except Exception as exc:
        return [f"[!] gemini sesion: no se pudieron publicar las skills y rules ({exc})"]


def lineas_reglas(p: dict, data: dict, f: dict, micros: list[str],
                  rol: str = "feature",
                  repos_extra: list[tuple[str, Path]] | None = None) -> list[str]:
    """El TEXTO de las reglas y el indice de skills de cada stack que la feature toca.

    El brief solo las nombraba. En un repo fuera del proyecto de la sesion, o en
    un worktree, el host no las carga solo: el implementer podia escribir sin
    haberlas visto. Aqui llegan por la salida del script, en cualquier host.
    """
    repos, _ = _repos_de_la_feature(p, f, micros)
    for nombre, ruta in repos_extra or []:
        res = Path(ruta).resolve()
        if res.is_dir() and all(res != r for _, r in repos):
            repos.insert(0, (nombre, res))
    por_stack, _ = _por_stack(repos)
    rol_grok = "feature" if rol in ("leader", "implementer", "revisor") else rol
    return (_para_grok(p, f, por_stack, data.get("rules"), rol_grok)
            + _para_gemini(p, f, por_stack, data.get("rules"), rol)
            + lineas_normativa(por_stack, data.get("rules")))


def _repos_del_proyecto(p: dict) -> list[tuple[str, Path]]:
    """Todos los repos del proyecto: la raiz, los de harness/grafos.json y los servicios declarados."""
    import stack
    from comun import servicios_del_proyecto
    raiz = p["root"].resolve()
    repos: list[tuple[str, Path]] = []

    def agregar(nombre: str, ruta: Path) -> None:
        ruta = Path(ruta).resolve()
        if ruta.is_dir() and all(ruta != r for _, r in repos):
            repos.append((nombre, ruta))

    agregar(raiz.name, raiz)
    for d in stack.detectar_todos_los_destinos(raiz):
        agregar(Path(d["path"]).name, Path(d["path"]))
    for nombre, info in servicios_del_proyecto(p).items():
        agregar(nombre, info["path"])
    return repos


def lineas_stacks_proyecto(p: dict, data: dict, resumen: bool = False) -> list[str]:
    """Los stacks de TODO el proyecto, con sus reglas y skills: lo que el SDD tiene que respetar.

    El rol producto no pasa por el brief de una feature (todavia no hay
    features): redactaba la arquitectura sin ver la norma de los stacks que el
    proyecto ya usa. `resumen` deja solo que stack hay en cada repo (PRD).
    """
    import stack
    por_stack, genericos = _por_stack(_repos_del_proyecto(p))
    proyecto = data.get("project") or p["root"].name
    L = [f"== STACKS DEL PROYECTO ({proyecto}) =="]
    if not por_stack:
        disponibles = ", ".join(sorted(m.get("id", "") for m in stack.listar_stacks_disponibles() if m.get("id")))
        L += ["ningun repo del proyecto tiene un stack normativo detectado.",
              f"stacks con norma en harness-flow: {disponibles}",
              "si el SDD elige uno de ellos, su norma es la de assets/stacks/<stack>/rules (stack.py stacks)."]
        return L
    for sid, lista in por_stack.items():
        manifest = stack.cargar_manifest(sid)
        L.append(f"{sid} ({manifest.get('name', sid)}): {', '.join(n for n, _ in lista)}")
        if resumen:
            continue
        for ck, cv in manifest.get("normative", {}).get("architecture_constraints", {}).items():
            L.append(f"    * {ck}: {texto_restriccion(cv)}")
    if genericos:
        L.append(f"sin stack normativo: {', '.join(genericos)}")
    if resumen:
        L.append("(la norma completa de cada stack: contexto.py stacks)")
        return L
    L.append("El SDD no contradice estas reglas: una decision que se aparte de ellas va como D-n, "
             "con su alternativa descartada.")
    return (_para_grok(p, None, por_stack, data.get("rules"), "sdd")
            + _para_gemini(p, None, por_stack, data.get("rules"), "sdd")
            + L + lineas_normativa(por_stack, data.get("rules")))


def cmd_stacks(args) -> None:
    p = paths()
    print("\n".join(lineas_stacks_proyecto(p, load_backlog(p), resumen=args.resumen)))


def _lineas_playbook(p: dict, data: dict, f: dict, stext: str) -> list[str]:
    """Los pasos del implementador para el tipo de la feature, sus skills y lo que el gate le va a exigir."""
    import normas
    import playbook
    tipo = f.get("kind") or "feature"
    try:
        pasos = playbook.seccion(tipo, "implementer")
    except ValueError as exc:
        return ["", f"[!] {exc}"]
    L = [""]
    import relevo
    nota = relevo.lineas(f)
    if nota:
        L += ["RETOMAS ESTA FEATURE: lee la nota de quien la dejo antes de tocar nada.", *[f"  {x}" for x in nota], ""]
    try:
        import formal
        critica, por_que = formal.es_critica(data, f, stext)
        if critica:
            L += [f"[!] DOMINIO CRITICO ({por_que}): el spec declara `## Propiedades` y un AC [formal] las comprueba; "
                  "la aprueba y la integra siempre una persona (formal.py guia).", ""]
    except ValueError as exc:
        L += [f"[!] {exc}", ""]
    L.append(f"PLAYBOOK {tipo.upper()} (references/playbooks/{tipo}.md):")
    L += [f"  {x.strip()}" for x in pasos]
    skills = playbook.lineas_skills(p, data, f, stext, "implementer")
    if skills:
        exige = " (gate.py revision las exige leidas)" if f.get("playbook") else ""
        L.append(f"SKILLS DEL PLAYBOOK para implementar{exige}:")
        L += skills
    if f.get("playbook"):
        L.append("LO QUE EL GATE MIDE POR EL PLAYBOOK:")
        if f.get("tdd_rojo") and tipo in playbook.CON_ROJO:
            L.append("  verify: cada AC con comando tiene que FALLAR sobre el codigo de la base con tus tests "
                     "(una guarda de regresion se marca [invariante])")
        L.append(f"  revision: sin relleno pendiente (relleno.py check --feature {f['id']}); la base al dia en "
                 "los archivos que compartes; las skills de arriba leidas")
        L.append(f"  revision: el review responde por el codigo fuera del diff que depende de lo que cambies "
                 f"(impacto.py --feature {f['id']})")
        L.append(f"  si pausas o sueltas la feature: relevo.py dejar --feature {f['id']} --hecho \"...\" --sigue \"...\"")
        L.append("  una decision que el spec no cubre: " + normas.comando(
            "decision.py", "anotar", "--feature", str(f["id"]), "--titulo", "<que>", "--porque", "<motivo>")
            + "  (si se aparta del spec o del SDD: --se-aparta spec|sdd --de <AC-n|D-n>)")
    return L


def cmd_brief(args) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    proyecto = data.get("project") or p["root"].name
    e = estado_contexto(p)
    sp = spec_path(p, f)
    stext = sp.read_text(encoding="utf-8") if sp.exists() else ""
    acs = spec_acs(stext)
    cmds = ac_comandos(stext)
    costuras = ac_costuras(stext)
    from comun import micros_de_contexto
    micros = micros_de_contexto(f, stext)

    L: list[str] = []
    L.append(f"== BRIEF #{f['id']} {f.get('name')} ({proyecto}) ==")
    des_txt = ""
    try:
        import sync_remoto
        d = sync_remoto.dueno_activo(f)
        if d:
            des_txt = f" · desarrollando por: {sync_remoto.formato_dueno(d)}"
    except Exception:
        pass
    L.append(f"estado: {f.get('status')}{des_txt} · rama: {f.get('branch') or '-'} · "
             f"worktree: {f.get('worktree') or '(sin worktree)'}")
    if getattr(args, "con_modo", True):
        L += lineas_modo(f)
        try:
            import modelo
            rol_gemini = "leader" if not f.get("last_spec_sig") else "implementer"
            L += modelo.lineas_modelo_gemini(rol_gemini)
        except Exception:
            pass
    else:
        # El revisor: sabe como se implemento, sin las ordenes del implementer
        # (sellar la lista, commitear sin pedir permiso) que el no debe cumplir.
        L.append(f"modo de implementacion: {f.get('modo') or 'sin registrar'} "
                 "(las instrucciones del implementer no aplican al revisor)")
    reqs = requiere_declarados(f)
    if reqs:
        bloq = bloqueos_feature(data, f)
        estado_dep = f"[!] bloqueada por {', '.join(bloq)}" if bloq else "ok (todas cerradas)"
        L.append(f"dependencias: {', '.join(reqs)} -> {estado_dep}")
    if not e["fresco"]:
        L.append(f"[!] contexto VENCIDO ({', '.join(e['vencidas'])}): lo de abajo "
                 "puede no reflejar el arbol actual. Corre contexto.py refrescar.")
    if e["cbm_pendientes"]:
        L.append("[i] el indice de codebase-memory-mcp esta atrasado en "
                 f"{', '.join(e['cbm_pendientes'])}: orienta menos; confirma leyendo el archivo.")

    # Lo que otra feature o un review dejo anotado para resolver aqui, sin ficha nueva.
    # El revisor no los recibe: juzga spec contra codigo.
    if getattr(args, "con_hallazgos", True):
        import hallazgo
        L += hallazgo.lineas_brief(data, f, micros)

    L.append("")
    L.append(f"AC ({len(acs)}):")
    lineas_ac = spec_ac_lineas(stext)
    for ac in acs:
        L.append(f"  {lineas_ac.get(ac, ac)[:200]}")
        if ac in costuras:
            L.append(f"      costura: {costuras[ac]}")
        if ac in cmds:
            L.append(f"      comando: {cmds[ac]}")

    reglas = [k for k, v in data["rules"].items()
              if k.startswith("require_") and v]
    L.append("")
    L.append("reglas activas: " + (", ".join(reglas) or "ninguna"))
    L.append("rutas protegidas (NO editar): " +
             ", ".join(data["rules"].get("rutas_protegidas", [])))

    # Stack y normativa de CADA repo que la feature declara. Antes se detectaba uno
    # solo (el arbol de la feature): en un proyecto con el front en la raiz y los
    # servicios fuera de ella, el brief anunciaba un stack y callaba los demas.
    try:
        L += _lineas_stack(p, data, f, micros)
    except Exception as exc:
        L.append(f"[!] no se pudo detectar el stack de la feature: {exc}")

    # Lo que el PRD/SDD dice de esta feature; el revisor no lo recibe por la
    # misma razon que no recibe los relacionados.
    if getattr(args, "con_producto", True):
        import producto
        L += producto.lineas_brief(p, data, f)

    L += _lineas_impacto(proyecto, micros)

    g = _cargar_grafo(p)
    gp = graph_path(p)
    if g is None:
        L.append("")
        L.append(f"[!] sin grafo en {gp}: corre contexto.py refrescar")
    else:
        raices_g = raices_grafo(p)
        unica_raiz = raices_g[0]["nombre"] if len(raices_g) == 1 else None
        alias_repos: dict[str, str] = {}
        for r in raices_g:
            ruta_r = Path(r["path"]).resolve()
            nombre_r = str(r["nombre"])
            for etq in (nombre_r, ruta_r.name, f"{ruta_r.parent.name}_{ruta_r.name}"):
                alias_repos.setdefault(etq, nombre_r)
        s = superficie(g, micros, tope=args.max_archivos,
                       unica_raiz=unica_raiz, alias_repos=alias_repos)
        L.append("")
        L.append(f"superficie de contacto (grafo: {gp}, {len(g.get('nodes', []))} nodos; "
                 f"{s['n_archivos']} archivos y {s['n_cruces']} cruces, top {args.max_archivos}):")
        for aviso in e.get("grafo_avisos") or []:
            L.append(f"  [!] {aviso}")
        for arch, n in s["archivos"]:
            L.append(f"  {n:>4}  {arch}")
        if s["sin_match"]:
            L.append("  [!] sin nodos en el grafo: " + ", ".join(s["sin_match"]) +
                     " (ambito mal declarado o raiz de grafo faltante en harness/grafos.json)")
        if s["cruces"]:
            L.append("  cruces entre servicios/paquetes:")
            for (fs, ft, rel), n in s["cruces"]:
                L.append(f"    {fs} --{rel}--> {ft}  (x{n})")
    if e.get("subrepos_sin_grafos"):
        L.append(f"  [!] multi-repo sin harness/grafos.json ({', '.join(e['subrepos_sin_grafos'][:5])}): "
                 "contexto.py init-grafos")
    L.append(f"  consulta estructural: codebase-memory-mcp (search_graph, trace_path, get_code_snippet, "
             f"check_index_coverage) | graphify por CLI: `graphify query|affected|path|explain --graph {gp}` "
             f"(graphify-mcp solo si esta registrado con ese grafo)")
    L += lineas_cbm_proyectos(p, micros)

    lec = _lecciones(data)
    if lec:
        instaladas = [x for x in lec if "FALTA" not in x]
        faltan = [x.split("  <-")[0] for x in lec if "FALTA" in x]
        L.append("")
        L.append("lecciones ya aplicadas aqui (leelas si tocan tu caso; "
                 "catalogo completo: leccion.py list):")
        L += [f"  {x}" for x in instaladas[:args.max_lecciones]]
        if faltan:
            # Declaradas en un cierre pero sin SKILL instalada: no se pueden
            # leer, y nombrarlas una por linea gasta el brief sin aportar.
            L.append(f"  ({len(faltan)} declaradas sin skill instalada: "
                     f"{', '.join(faltan[:4])}{' ...' if len(faltan) > 4 else ''})")

    # 0 lo apaga: el revisor juzga spec contra codigo, no la historia.
    L += _relacionados(p, data, f, micros, getattr(args, "max_relacionados", 8))

    ip = impl_path(p, f)
    pie = ["",
           f"spec: {sp if sp.exists() else '(AUSENTE)'}",
           f"evidencia: {ip if ip.exists() else '(aun no existe)'}",
           "",
           "Este brief es un INDICE, no evidencia: abre los archivos que cites."]

    # Las reglas del stack van aparte del indice: --max-lineas recorta el indice,
    # no las reglas. Un brief recortado que las perdiera volveria al problema.
    reglas = []
    if getattr(args, "con_reglas", True):
        try:
            rol_sesion = "leader" if not f.get("last_spec_sig") else "implementer"
            reglas = lineas_reglas(p, data, f, micros, rol=rol_sesion)
        except Exception as exc:
            reglas = ["", f"[!] no se pudieron cargar las reglas del stack: {exc}"]
        # Las normas de ingenieria salen del mismo registro que el briefing del
        # revisor: quien escribe ve lo que despues se le audita, en pair o delegado
        # y en cualquier host. Lo del spec se pide mientras el spec no esta sellado.
        import normas
        # Lo del spec se pide mientras no esta sellado y tambien con una enmienda en curso:
        # el spec cambio despues del sello y quien reescribe un AC es otra vez el leader.
        from comun import sig_fresh
        firma = f.get("last_spec_sig")
        en_enmienda = isinstance(firma, dict) and sp.exists() and not sig_fresh(sp, firma)
        try:
            detectadas, activadas, _ = normas.detectar(p, data, f, stext, en_enmienda=en_enmienda)
        except Exception:
            detectadas, activadas = {}, {}
        reglas += normas.lineas_para_construir(con_spec=not f.get("last_spec_sig") or en_enmienda,
                                               feature=f["id"], raiz=p["root"], detectadas=detectadas,
                                               activadas=activadas)
        try:
            import arquitectura_proyecto
            reglas = arquitectura_proyecto.lineas_contexto(p["root"], data, rol="brief") + reglas
        except Exception:
            pass
        if getattr(args, "con_modo", True):
            # El playbook del tipo va con las reglas, fuera del indice: --max-lineas no lo recorta.
            # El revisor no lo recibe aqui: su parte va en el briefing (revision.py).
            try:
                reglas += _lineas_playbook(p, data, f, stext)
            except Exception as exc:
                reglas.append(f"[!] playbook no disponible: {exc}")
            try:
                import feature_map
                reglas += feature_map.lineas_brief(p, data, f, micros, stext)
            except Exception as exc:
                reglas.append(f"[!] feature-map no disponible: {exc}")
            try:
                import guardrails
                reglas += guardrails.lineas_brief(p, data, f)
            except Exception as exc:
                reglas.append(f"[!] guardrails no disponible: {exc}")

    if args.max_lineas and len(L) + len(pie) > args.max_lineas:
        # El recorte va por el MEDIO: truncar por el final se comia las rutas
        # de spec y evidencia, que son justo lo que el agente tiene que abrir.
        cupo = max(1, args.max_lineas - len(pie) - 1)
        recorte = len(L) - cupo
        L = L[:cupo] + [f"... {recorte} linea(s) recortadas (sube --max-lineas)"]
    print("\n".join(L + reglas + pie))


def main() -> None:
    ap = argparse.ArgumentParser(description="Contexto (grafo/hub/vault) del harness-flow")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("estado"); s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_estado)
    s = sub.add_parser("refrescar")
    s.add_argument("--forzar", action="store_true")
    s.add_argument("--max-horas", type=float, dest="max_horas")
    s.add_argument("--sin-vault", action="store_true", dest="sin_vault")
    s.add_argument("--sin-hub", action="store_true", dest="sin_hub")
    s.set_defaults(fn=cmd_refrescar)
    s = sub.add_parser("cbm", help="indexa/reindexa las raices en codebase-memory-mcp")
    s.add_argument("--forzar", action="store_true",
                   help="reindexa aunque HEAD no haya cambiado desde el ultimo indexado")
    s.set_defaults(fn=cmd_cbm)
    s = sub.add_parser("limpiar-cbm", help="avisa que procesos cbm estan en uso y mata "
                                           "solo los huerfanos")
    s.add_argument("--solo-avisar", action="store_true", dest="solo_avisar")
    s.add_argument("--reiniciar-daemon", action="store_true", dest="reiniciar_daemon",
                   help="termina el daemon cbm SOLO si su socket desaparecio (vivo pero "
                        "inalcanzable) y comprueba que un cliente nuevo conecta; con "
                        "--solo-avisar dice a quien afectaria")
    s.set_defaults(fn=cmd_limpiar_cbm)
    s = sub.add_parser("init-grafos", help="genera harness/grafos.json con los sub-repos reales del proyecto")
    s.add_argument("--dry-run", action="store_true", dest="dry_run")
    s.add_argument("--forzar", action="store_true")
    s.add_argument("--incluir-raiz", action="store_true", dest="incluir_raiz",
                   help="incluye la raiz del arnes ('.') aunque no tenga stack propio")
    s.add_argument("--incluir-enlaces", action="store_true", dest="incluir_enlaces",
                   help="incluye enlaces simbolicos a otros repos bajo la raiz")
    s.add_argument("--raiz", action="append", default=[], dest="raices",
                   help="raiz adicional (NOMBRE=RUTA o RUTA; repetible)")
    s.add_argument("--max-horas", type=int, default=12, dest="max_horas")
    s.set_defaults(fn=cmd_init_grafos)
    s = sub.add_parser("stacks", help="stacks de todo el proyecto con sus reglas y skills (rol producto)")
    s.add_argument("--resumen", action="store_true", help="solo que stack hay en cada repo")
    s.set_defaults(fn=cmd_stacks)
    s = sub.add_parser("brief"); s.add_argument("--feature", required=True)
    s.add_argument("--max-lineas", type=int, default=90, dest="max_lineas")
    s.add_argument("--max-archivos", type=int, default=12, dest="max_archivos")
    s.add_argument("--max-lecciones", type=int, default=12, dest="max_lecciones")
    s.add_argument("--max-relacionados", type=int, default=8, dest="max_relacionados",
                   help="rutas de docs/ relacionadas (0 = sin la seccion)")
    s.add_argument("--sin-producto", action="store_false", dest="con_producto",
                   help="sin la seccion del PRD/SDD (el briefing del revisor la omite)")
    s.set_defaults(fn=cmd_brief)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
