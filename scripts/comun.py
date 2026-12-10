"""Nucleo compartido del harness-flow: rutas, backlog, firmas, AC y sellos."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

# --- rutas -----------------------------------------------------------------

def es_raiz_arnes(d: Path) -> bool:
    """True si `d` es la raiz de un proyecto con harness-flow: backlog local o marcador de Firestore."""
    import almacen
    return (Path(d) / "harness" / "feature_list.json").exists() or almacen.ruta_marcador(d).is_file()


def _raiz_principal_con_marcador(d: Path) -> Path | None:
    """Si `d` esta en un worktree enlazado de git y la raiz principal ya migro a Firestore, esa raiz.

    Un worktree creado antes de migrar conserva su `harness/feature_list.json` viejo
    (la rama no trae el marcador). Leerlo seria trabajar con un backlog que nadie
    mas ve: se sigue al marcador de la raiz principal.
    """
    import almacen
    if not (d / ".git").is_file():
        return None
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel", "--git-common-dir"], cwd=str(d),
                           capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    lineas = r.stdout.splitlines()
    if r.returncode != 0 or len(lineas) < 2:
        return None
    arriba = Path(lineas[0]).resolve()
    comun_git = Path(lineas[1])
    comun_git = (d / comun_git).resolve() if not comun_git.is_absolute() else comun_git.resolve()
    principal = comun_git.parent
    if principal == arriba:
        return None
    try:
        candidata = principal / d.resolve().relative_to(arriba)
    except ValueError:
        return None
    return candidata if almacen.ruta_marcador(candidata).is_file() else None


def find_root(start: Path | None = None) -> Path:
    """Sube desde cwd hasta encontrar la raiz del proyecto (harness/feature_list.json o el marcador)."""
    import almacen
    cur = (start or Path.cwd()).resolve()
    for d in [cur, *cur.parents]:
        if almacen.ruta_marcador(d).is_file():
            return d
        if (d / "harness" / "feature_list.json").exists():
            return _raiz_principal_con_marcador(d) or d
    raise SystemExit(
        "No se encontro harness/feature_list.json desde " + str(cur) +
        "\nEstas fuera de un proyecto con harness-flow, o falta inicializarlo:\n"
        "  python <skill>/scripts/init.py --project <NOMBRE>"
    )

def paths(root: Path | None = None) -> dict:
    r = root or find_root()
    import almacen
    # Con el marcador, todo lo de harness/ vive en Firestore (almacen.py): las rutas son
    # RutaRemota y se comportan como Path. Sin marcador, archivos locales como siempre.
    try:
        marcador = almacen.leer_marcador(r)
    except almacen.ErrorAlmacen as exc:
        raise SystemExit(f"[!!] {exc}")
    h = almacen.RutaRemota(almacen.estado_de(marcador)) if marcador else r / "harness"
    if marcador:
        _subir_restos_una_vez(r, h.estado)
    p = {
        "root": r,
        "harness": h,
        "backlog": h / "feature_list.json",
        "progress": h / "progress",
        "docs": r / "docs",
        "vault": r / "docs" / "vault",
        "grafos": h / "grafos.json",
        "atlassian": h / "atlassian.json",
        "feature_map": h / "feature-map.json",
        "guardrails": h / "guardrails.json",
        "evals": h / "evals",
        "almacen": h.estado if marcador else None,
    }
    # "graph" es el grafo que TODO el arnes consulta. Con varias raices
    # declaradas es el combinado; con una sola, el de esa raiz. Nunca se
    # inventa: si no hay combinado se cae al de la raiz del arnes.
    p["graph"] = graph_path(p)
    return p

# --- grafos (una o varias raices) ------------------------------------------

def grafos_config(p: dict) -> dict:
    """harness/grafos.json: raices declaradas. Ausente = solo la raiz del arnes.

    Formato:
      {"max_horas": 12,
       "raices": [{"nombre": "front", "path": "."},
                  {"nombre": "micros", "path": "~/GolandProjects/realestate"}],
       "combinado": "graphify-out/merged-graph.json"}
    Se DECLARA a proposito: autodetectar graphify-out por el disco mete repos
    ajenos al proyecto en el grafo y en el hub sin que nadie lo pida.
    """
    f = p.get("grafos") or ruta_arnes(p["root"], "grafos.json")
    f = f if hasattr(f, "read_text") else Path(f)
    if not f.exists():
        return {}
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise SystemExit(f"[!!] harness/grafos.json ilegible: {exc}")
    if not isinstance(d, dict):
        raise SystemExit("[!!] harness/grafos.json debe ser un objeto JSON")
    return d

def raices_grafo(p: dict) -> list[dict]:
    cfg = grafos_config(p)
    raices = cfg.get("raices") or []
    if not raices:
        return [{"nombre": p["root"].name, "path": p["root"], "declarada": False}]
    out = []
    for r in raices:
        if not isinstance(r, dict) or not r.get("path"):
            raise SystemExit("[!!] cada raiz de grafos.json necesita 'path'")
        ruta = Path(str(r["path"])).expanduser()
        if not ruta.is_absolute():
            ruta = (p["root"] / ruta).resolve()
        if not ruta.exists():
            raise SystemExit(f"[!!] raiz de grafo inexistente: {ruta}\n"
                             "     corrige harness/grafos.json; no la ignoro en silencio.")
        out.append({"nombre": r.get("nombre") or ruta.name, "path": ruta,
                    "declarada": True})
    return out

def _es_clon(d: Path) -> bool:
    """Un repo propio o un submodulo; NO un worktree (trabajo en curso de otro repo)."""
    g = d / ".git"
    if g.is_dir():
        return True
    if g.is_file():
        try:
            return "/worktrees/" not in g.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return False
    return False


def servicios_del_proyecto(p: dict) -> dict[str, dict]:
    """Servicios del proyecto por nombre: {nombre: {"path", "raiz", "es_raiz"}}.

    Salen de los repos reales, no de una convencion de nombres: cada repo dentro
    de una raiz declarada en harness/grafos.json (o de la raiz del arnes), y la
    propia raiz cuando es un repo, con el `nombre` que se le declaro. docs/ y
    harness/ son del proceso; un worktree es trabajo en curso, no un servicio.
    """
    try:
        raices = raices_grafo(p)
    except SystemExit:
        raices = [{"nombre": p["root"].name, "path": p["root"]}]
    servicios: dict[str, dict] = {}
    for r in raices:
        raiz = Path(r["path"]).resolve()
        if not raiz.is_dir():
            continue
        for d in sorted(raiz.iterdir()):
            if (d.is_dir() and not d.name.startswith(".")
                    and d.name not in ("docs", "harness", "node_modules") and _es_clon(d)):
                servicios.setdefault(d.name, {"path": d, "raiz": raiz, "es_raiz": False})
        if (raiz / ".git").exists():
            servicios.setdefault(str(r["nombre"]), {"path": raiz, "raiz": raiz, "es_raiz": True})
    return servicios


def graph_path(p: dict) -> Path:
    cfg = grafos_config(p)
    if len(cfg.get("raices") or []) > 1:
        rel = cfg.get("combinado") or "graphify-out/merged-graph.json"
        q = Path(str(rel)).expanduser()
        return q if q.is_absolute() else p["root"] / q
    raices = raices_grafo(p)
    return raices[0]["path"] / "graphify-out" / "graph.json"

def hub_env() -> dict:
    """Credenciales del hub: entorno gana sobre ~/.harness-hub/.env."""
    hub = Path(os.environ.get("HARNESS_HUB", Path.home() / ".harness-hub"))
    vals: dict[str, str] = {}
    f = hub / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                vals[k.strip()] = v.strip().strip("'\"")
    for k in ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME", "DB_PORT", "DB_SSL_MODE"):
        if os.environ.get(k):
            vals[k] = os.environ[k]
    vals.setdefault("DB_NAME", "postgres")
    vals.setdefault("DB_PORT", "5432")
    vals.setdefault("DB_SSL_MODE", "require")
    return vals

# --- backlog ---------------------------------------------------------------

DEFAULT_RULES = {
    # Rama de la que SALEN las features y contra la que se miden los diffs.
    # Se declara aqui porque "el HEAD del repo" es la rama de quien hizo
    # checkout ultimo: arrancar desde ahi mete trabajo ajeno en la feature.
    "rama_base": "develop",
    "require_spec_approved": True,
    "require_review": True,
    "require_leccion": True,
    "require_verify_green": True,
    # Documentos del rol producto que approve-spec exige con cuerpo antes de
    # sellar una feature (kind=feature). `true` es el valor que escribian los
    # backlogs viejos, cuando la regla no hacia nada: exige solo el PRD.
    "require_docs_al_dia": ["prd", "sdd"],
    # Sincronizacion multi-dev del estado `desarrollando` en `origin/<rama_base>`
    # y espejo en Memory Hub Postgres. `"auto"` se activa sola si hay remoto `origin`.
    "require_sync_remoto": "auto",
    # Mecanismo 1 (Feedback Loop + Feature Map): obligatorio por defecto para
    # features que exponen UI/endpoints y para evidencia de reproduccion en bugs.
    "require_feature_map": True,
    # Mecanismo 2 (Agent Evals de skills/lecciones): opt-in por proyecto.
    "require_skill_eval": False,
    # Cadena de suministro (OWASP A03:2025): una feature cuyo diff toca manifiestos o
    # lockfiles no cierra sin `stack.py auditar --feature` vigente sobre esas dependencias.
    "require_auditoria_deps": True,
    # Una norma que el acta marca "si" exige que su referencia se haya leido para la
    # feature (`normas.py --ref <id> --seccion|--completa --feature <id>`). La norma
    # Una norma con skills de libro (`construccion`, `diseno`, `patrones`) se lee en todas ellas.
    "require_consulta_normas": True,
    "rutas_protegidas": ["docs/prd/**", "docs/sdd.md", "docs/constitution.md", ".env"],
}

_restos_revisados: set[str] = set()


def _subir_restos_una_vez(raiz: Path, estado) -> None:
    """El marcador llego (por git) pero harness/ conserva archivos locales: se suben y se borran.

    Una vez por proceso y raiz. Decision del usuario (2026-12-10): lo que una maquina tiene
    en local de un proyecto que vive en Firestore se fusiona sin perder nada.
    """
    import almacen
    clave = str(Path(raiz).resolve())
    if clave in _restos_revisados:
        return
    _restos_revisados.add(clave)
    if not almacen.hay_restos(raiz):
        return
    res = almacen.subir_local(raiz, estado)
    if res is not None:
        print("\n".join(almacen.lineas_resumen(res, estado, raiz)), file=sys.stderr)


def ruta_arnes(raiz: Path, rel: str = ""):
    """La ruta de `harness/<rel>` de un proyecto: local, o en Firestore si tiene marcador."""
    import almacen
    try:
        marcador = almacen.leer_marcador(raiz)
    except almacen.ErrorAlmacen as exc:
        raise SystemExit(f"[!!] {exc}")
    if marcador:
        h = almacen.RutaRemota(almacen.estado_de(marcador))
        return h / rel if rel else h
    return Path(raiz) / "harness" / rel if rel else Path(raiz) / "harness"


def _raiz_de(p: dict) -> Path:
    """La raiz del proyecto: `root`, o la carpeta que contiene harness/ (un `p` armado a mano)."""
    if p.get("root") is not None:
        return Path(p["root"])
    return Path(p["backlog"]).resolve().parent.parent


def rel_desde_raiz(p: dict, ruta) -> str:
    """`ruta` relativa a la raiz del proyecto (harness/progress/x.md), viva en disco o en Firestore."""
    import almacen
    if almacen.es_remota(ruta):
        return ruta.as_posix()
    return Path(ruta).resolve().relative_to(_raiz_de(p).resolve()).as_posix()


def desde_raiz(p: dict, rel: str):
    """Lo inverso de `rel_desde_raiz`: harness/... va al almacen del proyecto; lo demas, a la carpeta."""
    partes = Path(rel).parts
    if partes and partes[0] == "harness" and p.get("almacen") is not None:
        return p["harness"] / "/".join(partes[1:])
    return _raiz_de(p) / rel


def escribir_atomico(destino, texto: str) -> None:
    """Escribe `texto` sin que otro proceso lea medio archivo, viva en disco o en Firestore.

    En disco: temporal al lado y `os.replace`. En Firestore la escritura ya es una
    transaccion; un temporal ahi quedaba como basura si el `os.replace` fallaba con
    una RutaRemota (paso en Online-Invoice con `feature_map.py registrar`).
    """
    import almacen
    if almacen.es_remota(destino):
        destino.write_text(texto, encoding="utf-8")
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    tmp = destino.with_name(f".{destino.name}.{os.getpid()}.tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, destino)


def _salir_sin_almacen(exc) -> None:
    raise SystemExit(f"[!!] {exc}")


def load_backlog(p: dict) -> dict:
    if p.get("almacen") is not None:
        import almacen
        try:
            d = p["almacen"].leer_backlog()
        except almacen.ErrorAlmacen as exc:
            _salir_sin_almacen(exc)
        d.setdefault("rules", {})
        for k, v in DEFAULT_RULES.items():
            d["rules"].setdefault(k, v)
        d.setdefault("features", [])
        return d
    d = json.loads(p["backlog"].read_text(encoding="utf-8"))
    d.setdefault("rules", {})
    for k, v in DEFAULT_RULES.items():
        d["rules"].setdefault(k, v)
    d.setdefault("features", [])
    return d

def save_backlog(p: dict, data: dict) -> None:
    if p.get("almacen") is not None:
        # Firestore: solo lo que cambio, en una transaccion, y nunca encima de un cambio
        # de otro proceso sobre la misma feature (almacen.ErrorConflicto).
        import almacen
        try:
            p["almacen"].guardar_backlog(data)
        except almacen.ErrorAlmacen as exc:
            _salir_sin_almacen(exc)
        return
    # Escritura atomica: otro gate que lee a mitad de la escritura veria un
    # JSON truncado.
    destino = p["backlog"]
    tmp = destino.with_name(f".{destino.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, destino)

def get_feature(data: dict, fid) -> dict:
    for f in data["features"]:
        if str(f.get("id")) == str(fid):
            return f
    raise SystemExit(f"Feature #{fid} no existe en el backlog.")


def requiere_declarados(f: dict) -> list[str]:
    """Dependencias declaradas por una feature ('#1', 'F-1'). Lista limpia y sin duplicados."""
    crudo = f.get("requiere")
    if crudo is None or crudo == "" or crudo == []:
        crudo = f.get("bloqueada_por")
    if crudo is None:
        crudo = []
    if isinstance(crudo, (str, int)) and not isinstance(crudo, bool):
        crudo = [str(crudo)]
    elif isinstance(crudo, bool):
        crudo = []
    out: list[str] = []
    for item in crudo:
        val_str = "" if item is None else str(item).strip()
        for trozo in re.split(r"[,;\s]+", val_str):
            trozo = trozo.strip()
            if not trozo or trozo.lower() in ("ninguna", "ninguno", "none", "n/a", "-"):
                continue
            if re.fullmatch(r"#?\d+", trozo):
                norm = f"#{trozo.lstrip('#')}"
            elif re.fullmatch(r"[Ff]-\d+", trozo):
                norm = f"F-{trozo.split('-', 1)[1]}"
            else:
                norm = trozo
            if norm not in out:
                out.append(norm)
    return out


def bloqueos_feature(data: dict, f: dict) -> list[str]:
    """Dependencias de `f` que aun NO estan en status=done (frontera de vertical slices)."""
    reqs = requiere_declarados(f)
    if not reqs:
        return []
    feats = data.get("features") or []
    bloqueos: list[str] = []
    for req in reqs:
        if req.startswith("#"):
            tid = req[1:]
            match = next((x for x in feats if str(x.get("id")) == tid), None)
            if match is None:
                bloqueos.append(f"{req} (inexistente)")
            elif match.get("status") != "done":
                bloqueos.append(f"#{match['id']} ({match.get('status')})")
        elif req.startswith("F-"):
            matches = [x for x in feats
                       if x.get("prd_candidata") == req and x.get("status") != "superseded"]
            if not matches:
                bloqueos.append(f"{req} (sin feature)")
            else:
                for m in matches:
                    if m.get("status") != "done":
                        bloqueos.append(f"#{m['id']} ({req} {m.get('status')})")
        else:
            bloqueos.append(req)
    return list(dict.fromkeys(bloqueos))


def detectar_ciclos_dependencias(data: dict) -> list[list[str]]:
    """Detecta ciclos en el grafo de dependencias de features usando DFS de 3 colores (CLRS).
    
    Devuelve lista de ciclos encontrados, o [] si el grafo es un DAG valido.
    """
    feats = data.get("features") or []
    id_map = {str(f.get("id")): f for f in feats if f.get("id") is not None}

    adj: dict[str, list[str]] = {}
    for fid, f in id_map.items():
        deps: list[str] = []
        for req in requiere_declarados(f):
            if req.startswith("#"):
                tid = req[1:]
                if tid in id_map:
                    deps.append(tid)
            elif req.startswith("F-"):
                matches = [str(x["id"]) for x in feats
                           if x.get("prd_candidata") == req and str(x.get("id")) in id_map]
                deps.extend(matches)
        adj[fid] = list(dict.fromkeys(deps))

    WHITE, GRAY, BLACK = 0, 1, 2
    color: dict[str, int] = {fid: WHITE for fid in id_map}
    ciclos: list[list[str]] = []
    path: list[str] = []

    def dfs(u: str) -> None:
        color[u] = GRAY
        path.append(u)
        for v in adj.get(u, []):
            if color.get(v, WHITE) == GRAY:
                idx = path.index(v)
                ciclos.append(path[idx:] + [v])
            elif color.get(v, WHITE) == WHITE:
                dfs(v)
        path.pop()
        color[u] = BLACK

    for fid in id_map:
        if color[fid] == WHITE:
            dfs(fid)

    return ciclos


def orden_topologico_features(data: dict) -> list[str]:
    """Calcula el orden topologico de features usando el algoritmo de Kahn (CLRS Topological Sort).
    
    Devuelve la secuencia lineal valida de ejecucion. Sube ValueError si hay ciclos.
    """
    ciclos = detectar_ciclos_dependencias(data)
    if ciclos:
        ciclo_str = " -> ".join(f"#{x}" for x in ciclos[0])
        raise ValueError(f"Ciclo de dependencias detectado en el backlog: {ciclo_str}")

    feats = data.get("features") or []
    id_map = {str(f.get("id")): f for f in feats if f.get("id") is not None}

    adj_prec: dict[str, list[str]] = {fid: [] for fid in id_map}
    in_degree: dict[str, int] = {fid: 0 for fid in id_map}

    for fid, f in id_map.items():
        for req in requiere_declarados(f):
            if req.startswith("#"):
                tid = req[1:]
                if tid in id_map:
                    adj_prec[tid].append(fid)
                    in_degree[fid] += 1
            elif req.startswith("F-"):
                matches = [str(x["id"]) for x in feats
                           if x.get("prd_candidata") == req and str(x.get("id")) in id_map]
                for tid in matches:
                    adj_prec[tid].append(fid)
                    in_degree[fid] += 1

    from collections import deque
    queue = deque([fid for fid, deg in in_degree.items() if deg == 0])
    orden: list[str] = []

    while queue:
        u = queue.popleft()
        orden.append(u)
        for v in adj_prec[u]:
            in_degree[v] -= 1
            if in_degree[v] == 0:
                queue.append(v)

    return orden

SERVICE_RE = re.compile(r"(ms-[a-z0-9-]+-service|[a-z0-9-]+-ui|fn-[a-z0-9-]+)")

def micros_declarados(f: dict) -> list[str]:
    """Nombres de servicio de la feature.

    El backlog real trae de todo: listas limpias, pero tambien una sola cadena
    con comas y comentarios entre parentesis ("admin, ms-payment-service
    (proxy)") o el prefijo del hub ("demo/ms-foo-service"). Se extraen los
    nombres de servicio reconocibles; lo que no matchea se queda con su ultimo
    segmento de ruta. Si no hay ninguno, se devuelve vacio para que el brief no
    filtre por un nombre que no existe en el grafo (filtrar por basura devuelve
    cero y parece un grafo vacio: el sintoma que trajo todo esto).
    """
    crudo = f.get("microservicios") or []
    if isinstance(crudo, str):
        crudo = [crudo]
    out: list[str] = []
    for item in crudo:
        # Los comentarios traen comas propias ("docs (SUBMODULO, mode 160000)"):
        # se quitan ANTES de partir, o la mitad del comentario sale como nombre.
        item = re.sub(r"\([^)]*\)", "", str(item))
        for trozo in re.split(r"[,\n;]", item):
            trozo = trozo.split("(")[0].strip().strip("/")
            if not trozo:
                continue
            if trozo.lower() in ("ninguno", "ninguna", "n/a", "-"):
                continue  # declara que no toca ninguno; no es un nombre
            m = SERVICE_RE.search(trozo)
            nombre = m.group(1) if m else trozo.split("/")[-1]
            if nombre and nombre not in out:
                out.append(nombre)
    return out


SPEC_MICROS_RE = re.compile(r"^[^\S\n]*(?:[-*][^\S\n]*)?microservicios?[^\S\n]*:[^\S\n]*(.+)$", re.M | re.I)


def spec_micros(text: str) -> list[str]:
    """Microservicios declarados en el cuerpo del spec (`Microservicios: a, b`)."""
    crudo = [m.group(1).strip().strip("`") for m in SPEC_MICROS_RE.finditer(text or "")]
    return micros_declarados({"microservicios": crudo}) if crudo else []


def micros_de_contexto(f: dict, spec_text: str) -> list[str]:
    """Repos cuya norma reciben el brief y el briefing: los del backlog y los del spec.

    El backlog manda en el registro multi-repo (su lista exacta), pero no puede
    callar un repo que el spec declara: `add.py --microservicio ms-pagos` y un spec
    con `Microservicios: front, ms-pagos` dejaban al front sin reglas ni skills.
    """
    out = micros_declarados(f)
    return out + [m for m in spec_micros(spec_text) if m not in out]


def slugify(name: str) -> str:
    n = unicodedata.normalize("NFKD", name or "").encode("ascii", "ignore").decode()
    n = re.sub(r"[^a-zA-Z0-9]+", "-", n).strip("-").lower()
    return n[:60] or "feature"

def spec_path(p: dict, f: dict) -> Path:
    return p["docs"] / f"spec-feature-{f['id']}-{slugify(f.get('name',''))}.md"

def impl_path(p: dict, f: dict) -> Path:
    return p["docs"] / f"impl-{f['id']}.md"

def tests_path(p: dict, f: dict) -> Path:
    """La lista de tests del modo pair, que quien implementa sella antes de escribir codigo."""
    return p["docs"] / f"tests-{f['id']}.md"

def review_path(p: dict, f: dict) -> Path:
    return p["docs"] / f"review-{f['id']}.md"

# --- firmas (freshness) ----------------------------------------------------

def sign(path: Path) -> dict:
    b = path.read_bytes()
    return {
        "path": str(path),
        "size": len(b),
        "hash": hashlib.sha256(b).hexdigest()[:16],
        "at": now_iso(),
    }

def sig_fresh(path: Path, sig: dict | None) -> bool:
    """El sello sigue valido solo si el archivo no cambio desde que se firmo."""
    if not sig or not path.is_file():
        return False
    b = path.read_bytes()
    return (sig.get("size") == len(b)
            and sig.get("hash") == hashlib.sha256(b).hexdigest()[:16])

def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


ENLACES_POR_DEFECTO = ("node_modules",)


def enlazar_dependencias(data: dict, raiz: Path, destino: Path) -> list[str]:
    """Enlaza al worktree las dependencias no versionadas de la raiz.

    Un worktree nuevo no trae `node_modules` (esta en .gitignore): sin el, un AC
    del front cae con exit 1 sin medir nada, y el verify entero hay que repetirlo.
    `rules.worktree_enlaces` cambia la lista ([] la desactiva). Solo enlaza lo
    que existe en la raiz y falta en el worktree: nunca pisa lo propio.
    Devuelve los nombres enlazados; un fallo del SO se avisa y no tumba nada.
    """
    nombres = (data.get("rules") or {}).get("worktree_enlaces", ENLACES_POR_DEFECTO)
    hechos = []
    for nombre in nombres or ():
        origen, enlace = raiz / nombre, destino / nombre
        if not origen.is_dir() or os.path.lexists(enlace):
            continue
        try:
            enlace.symlink_to(origen.resolve(), target_is_directory=True)
            hechos.append(nombre)
        except OSError as exc:
            print(f"[!] no pude enlazar {nombre} en {destino}: {exc}")
            continue
        _excluir_si_no_se_ignora(destino, nombre)
    return hechos


CARPETAS_NORMATIVA = (".claude/rules", ".claude/skills", ".agents/rules", ".agents/skills",
                      ".gemini/rules", ".gemini/skills")


def enlazar_normativa(repo: Path, destino: Path) -> list[str]:
    """Enlaza al worktree las rules y skills del stack que el repo NO versiona.

    `stack.py normalizar` las instala en el checkout principal. Si el repo las
    ignora (`.gitignore` con `.*`), un worktree nace sin ninguna: el host que
    trabaja dentro del worktree no carga la norma del stack. Una carpeta que el
    repo si versiona no se toca: la trae la rama. Solo enlaza lo que existe en
    el checkout principal y falta en el worktree.
    """
    hechos = []
    if repo.resolve() == destino.resolve():
        return hechos
    for rel in CARPETAS_NORMATIVA:
        origen, enlace = repo / rel, destino / rel
        if not origen.is_dir() or os.path.lexists(enlace):
            continue
        code, versionados = git(["ls-files", "--", rel], repo)
        if code != 0 or versionados.strip():
            continue
        try:
            enlace.parent.mkdir(parents=True, exist_ok=True)
            enlace.symlink_to(origen.resolve(), target_is_directory=True)
            hechos.append(rel)
        except OSError as exc:
            print(f"[!] no pude enlazar {rel} en {destino}: {exc}")
            continue
        _excluir_si_no_se_ignora(destino, rel)
    return hechos


def worktrees_abiertos(data: dict, abiertos=("in_progress", "review", "blocked")) -> list[tuple[Path, Path]]:
    """[(checkout principal, worktree)] de las features en curso, sin repetir."""
    pares: list[tuple[Path, Path]] = []
    for f in data.get("features", []):
        if f.get("status") not in abiertos:
            continue
        filas = [(r.get("repo"), r.get("worktree")) for r in (f.get("multi_repo") or {}).get("repos", [])]
        filas.append((None, f.get("worktree")))
        for repo, arbol in filas:
            if not arbol or not Path(str(arbol)).is_dir():
                continue
            arbol = Path(str(arbol))
            principal = Path(str(repo)) if repo else checkout_principal(arbol)
            if principal and principal.is_dir() and (principal, arbol) not in pares:
                pares.append((principal, arbol))
    return pares


def checkout_principal(arbol: Path) -> Path | None:
    """El checkout del que cuelga un worktree; None si no se puede saber."""
    code, out = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], arbol)
    comun_dir = Path(out.strip()) if code == 0 and out.strip() else None
    return comun_dir.parent if comun_dir and comun_dir.name == ".git" else None


def _excluir_si_no_se_ignora(destino: Path, nombre: str) -> None:
    """`node_modules/` en .gitignore no ignora un ENLACE (git no lo ve como
    directorio): el worktree quedaria con un `??` y `close` abortaria por arbol
    sucio. Se agrega al info/exclude local del repo, que no se versiona."""
    code, _ = git(["check-ignore", "-q", nombre], destino)
    if code == 0:
        return
    code, ruta = git(["rev-parse", "--git-path", "info/exclude"], destino)
    if code != 0:
        return
    exclude = Path(ruta.strip())
    if not exclude.is_absolute():
        exclude = destino / exclude
    linea = f"/{nombre}"
    previo = exclude.read_text(encoding="utf-8") if exclude.is_file() else ""
    if linea in previo.splitlines():
        return
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text(previo + ("" if previo.endswith("\n") or not previo else "\n")
                       + linea + "\n", encoding="utf-8")
    print(f"[i]  {nombre} agregado a {exclude}: el .gitignore no ignora el enlace")

# --- spec: el AC declarado --------------------------------------------------
#
# Una sola gramatica para declarar un AC, la misma que reconoce declara_ac para
# abrir su seccion en la evidencia. Eran dos: "## AC-3: ..." abria seccion pero
# NO declaraba el AC en el spec, asi que ese criterio desaparecia del flujo
# entero -- sellado, review, PRD -- con el check en verde.
#
#   adorno   citas, encabezados, filas de tabla, listas y enfasis
#   titulo   cero o mas grupos (...) o [...], con un nivel de anidamiento
#   [^\S\n]  espacio que NO es salto de linea: todo tiene que caber en UNA
#            linea. Con \s a secas el match arrancaba en la linea anterior (y
#            la devolvia como la linea del AC) y aceptaba un 'AC-5' suelto cuyos
#            dos puntos estaban en la siguiente.
#
# Lo que esta gramatica NO entiende no pasa en silencio: acs_no_reconocidos lo
# denuncia y approve-spec se niega.
_H = r"[^\S\n]*"
_GRUPO = r"\((?:[^()\n]|\([^()\n]*\))*\)|\[[^\[\]\n]*\]"
_TITULO = rf"(?:{_H}(?:{_GRUPO}))*"
_ADORNO = (rf"{_H}(?:>{_H})*(?:#{{1,6}}{_H})?(?:\|{_H})?"
           rf"(?:(?:[-*+]|\d+[.)]){_H})?[*_`]*")
AC_RE = re.compile(
    rf"^{_ADORNO}(AC-\d+)[*_`]*{_H}{_TITULO}{_H}:", re.MULTILINE)
# --- la cita archivo:linea --------------------------------------------------
#
# Una cita es `archivo.ext:linea`, no cualquier cosa con dos puntos y un numero.
# El regex anterior daba por cubierto un AC citado con la URL del ticket
# (`https://jira.empresa.com:8080/...` casa como `//jira.empresa.com:8080`) o
# con una version (`1.2:34`): el falso verde exacto que este gate existe para
# impedir, y con atlassian.py en el flujo pegar URLs de Jira es lo natural.
#
# URL_RE borra las URL antes de buscar. No usa \S+ porque se llevaba por delante
# la cita que venia pegada detras ('[ABC-1](https://jira.io/x)<br>src/pago.ts:88'):
# corta en los cierres que en markdown no pueden ser parte del enlace.
URL_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]*://[^\s)\]|<>\"']+")
# El cuerpo puede estar vacio antes del punto: '.env:3' y 'src/.env:12' son
# citas legitimas (y .env es una ruta protegida, asi que se citan). La
# extension empieza por letra -- eso es lo que mata '1.2:34' -- y se deja
# margen para extensiones largas tipo '.cloudformation'.
CITA_RE = re.compile(r"[\w.\\/-]*\.[A-Za-z][A-Za-z0-9]{0,15}:\d+(?!\d*/)")


# Sufijos de red: nunca son la extension de un archivo que se cite. Sin esto,
# la misma URL de Jira pegada SIN esquema ('jira.empresa.com:8080') o un
# 'pagos.svc:8443' contaban como cita, que es el falso verde que URL_RE mata
# solo cuando el autor escribio 'https://'.
_SUFIJOS_DE_RED = frozenset((
    "com", "net", "org", "io", "dev", "app", "local", "svc", "internal",
    "cluster", "cloud", "es", "cl", "ar", "co", "uk", "ai", "me", "info", "tv",
))


def hay_cita(linea: str) -> bool:
    """True si la linea trae una cita archivo:linea real (sin contar URLs)."""
    for m in CITA_RE.finditer(URL_RE.sub(" ", linea or "")):
        token = m.group(0)
        ext = token.rsplit(".", 1)[1].split(":", 1)[0].lower()
        # 'src/schema.io:12' SI es un archivo; 'pagos.svc:8443' es un host.
        if ext in _SUFIJOS_DE_RED and "/" not in token and "\\" not in token:
            continue
        return True
    return False

_HTML_COMENTARIO_RE = re.compile(r"<!--.*?-->", re.S)
_FENCE_RE = re.compile(r"^[^\S\n]*(`{3,}|~{3,})(.*)$")


def _sin_comentarios_html(text: str) -> str:
    return _HTML_COMENTARIO_RE.sub("", text or "")


def _mapa_fences(lines: list[str]) -> list[bool]:
    """True para cada linea que forma parte de un bloque de codigo fenced (``` o ~~~)."""
    en_fence: tuple[str, int] | None = None
    out: list[bool] = []
    for ln in lines:
        m = _FENCE_RE.match(ln)
        if m:
            tok, resto = m.group(1), m.group(2)
            if en_fence is None:
                en_fence = (tok[0], len(tok))
                out.append(True)
                continue
            if tok[0] == en_fence[0] and len(tok) >= en_fence[1] and not resto.strip():
                en_fence = None
                out.append(True)
                continue
        out.append(en_fence is not None)
    return out


def spec_estado(text: str) -> str:
    m = re.search(r"^Estado:\s*(\w+)", _sin_comentarios_html(text), re.MULTILINE)
    return (m.group(1).lower() if m else "desconocido")

def spec_acs(text: str) -> list[str]:
    """IDs de AC declarados en el spec, en orden y sin duplicados."""
    limpio = _sin_comentarios_html(text)
    out: list[str] = []
    lines = limpio.splitlines()
    fences = _mapa_fences(lines)
    for i, ln in enumerate(lines):
        if fences[i]:
            continue
        m = AC_RE.match(ln)
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out

def spec_ac_lineas(text: str) -> dict[str, str]:
    """AC-n -> su linea declarada, ya sin el adorno de lista.

    Existe porque cada consumidor se habia escrito su propio parser: el PRD
    (documentacion.py) exigia `AC-n:` pegado y perdia los AC con titulo entre
    parentesis, y el brief/briefing casaban con startswith, que hace que
    'AC-1' enganche la linea de 'AC-10'. Un solo parser, el de spec_acs.
    """
    limpio = _sin_comentarios_html(text)
    out: dict[str, str] = {}
    lines = limpio.splitlines()
    fences = _mapa_fences(lines)
    for i, ln in enumerate(lines):
        if fences[i]:
            continue
        m = AC_RE.match(ln)
        if not m:
            continue
        ac = m.group(1)
        if ac in out:
            continue
        out[ac] = _sin_adorno(ln.strip())
    return out


def acs_no_reconocidos(text: str, acs: list[str] | None = None) -> list[str]:
    """Ids que una linea parece declarar y que spec_acs NO reconocio.

    acs_faltantes solo ve huecos por debajo del mayor declarado: si el AC que el
    parser se comio es el ultimo, no hay hueco y nadie se entera. Esto compara
    contra la gramatica laxa de declara_ac, asi que cualquier "- AC-7 ..." mal
    escrito sale a la luz aunque sea el de numero mas alto.
    """
    limpio = _sin_comentarios_html(text)
    declarados = set(acs if acs is not None else spec_acs(limpio))
    sospechosos: list[str] = []
    lines = limpio.splitlines()
    fences = _mapa_fences(lines)
    for i, linea in enumerate(lines):
        if fences[i]:
            continue
        for ac in set(re.findall(r"AC-\d+", linea)):
            if ac in declarados or ac in sospechosos:
                continue
            if declara_ac(linea, ac):
                sospechosos.append(ac)
    return sorted(sospechosos, key=lambda x: int(x.split("-", 1)[1]))


def acs_faltantes(acs: list[str]) -> list[str]:
    """Numeros ausentes entre AC-1 y el mayor declarado.

    templates/spec.md promete "sin saltos". Es una senal debil y complementaria
    a acs_no_reconocidos: solo ve el hueco cuando el AC que falta esta por
    debajo del mayor declarado, y no distingue un borrado a proposito.
    """
    numeros = sorted(int(x.split("-", 1)[1]) for x in acs)
    if not numeros:
        return []
    return [f"AC-{n}" for n in range(1, numeros[-1]) if n not in numeros]


ENCABEZADO_RE = re.compile(r"^\s{0,3}#{1,6}\s")


def ac_comandos(text: str) -> dict[str, str]:
    """AC-n -> comando declarado bajo el, si lo hay."""
    out: dict[str, str] = {}
    lines = _sin_comentarios_html(text).splitlines()
    fences = _mapa_fences(lines)
    actual = None
    # dos formas validas:
    #   Comando: `pytest -q`            (palabra fuera del backtick)
    #   `verificar: pytest -q`          (palabra dentro del backtick)
    inline_re = re.compile(
        r"(?:(?:Comando|verificar|verify)\s*:\s*`([^`]+)`"
        r"|`\s*(?:Comando|verificar|verify)\s*:\s*([^`]+)`)",
        re.IGNORECASE)

    def extraer(ln: str) -> str | None:
        m = inline_re.search(ln)
        if not m:
            return None
        return (m.group(1) or m.group(2) or "").strip() or None

    for i, ln in enumerate(lines):
        if fences[i]:
            continue
        m = AC_RE.match(ln)
        if m:
            actual = m.group(1)
            # el comando puede venir en la MISMA linea del AC; si vino, el AC
            # queda cerrado: nada posterior (otra seccion, el titulo de una
            # enmienda que nombra un comando) puede pisarlo.
            ci = extraer(ln)
            if ci:
                out[actual] = ci
                actual = None
            continue
        if ENCABEZADO_RE.match(ln):
            # Un encabezado cierra el AC: lo que sigue no es suyo.
            actual = None
            continue
        c = extraer(ln)
        if c and actual:
            out[actual] = c
            actual = None
    return out


def ac_costuras(text: str) -> dict[str, str]:
    """AC-n -> costura/seam de prueba declarada en la linea del AC o debajo."""
    out: dict[str, str] = {}
    actual = None
    # Formas admitidas:
    #   - AC-1 [costura: endpoint]: ...  /  - AC-1 (seam: servicio): ...
    #   Costura: endpoint  /  `costura: endpoint`  /  Seam: ui
    inline_re = re.compile(
        r"(?:\[\s*(?:costura|seam|frontera)\s*:\s*([^\]\n]+)\]"
        r"|\(\s*(?:costura|seam|frontera)\s*:\s*([^)\n]+)\)"
        r"|`\s*(?:costura|seam|frontera)\s*:\s*([^`\n]+)`"
        r"|(?:^|·|\|)\s*(?:costura|seam|frontera)\s*:\s*`?([^`\n|·]+)`?)",
        re.IGNORECASE,
    )

    def extraer(ln: str) -> str | None:
        m = inline_re.search(ln)
        if not m:
            return None
        val = next((g for g in m.groups() if g is not None), "").strip()
        return val or None

    for ln in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        m = AC_RE.match(ln)
        if m:
            actual = m.group(1)
            ci = extraer(ln)
            if ci:
                out[actual] = ci
            continue
        if ENCABEZADO_RE.match(ln):
            actual = None
            continue
        if actual and actual not in out:
            c = extraer(ln)
            if c:
                out[actual] = c
    return out


_COSTURA_INTERNA_RE = re.compile(
    r"\b(?:intern[ao]s?|privad[ao]s?|mock\w*|detalle\s+interno)\b", re.IGNORECASE
)
_PLAN_VERTICAL_RE = re.compile(r"^##[^\S\n]+Plan\s+vertical\b.*$", re.IGNORECASE | re.MULTILINE)


def avisos_vertical_spec(text: str, rules: dict | None = None) -> list[str]:
    """Avisos (no bloqueantes) de vertical slice sobre un spec: tamano de AC, plan y costuras."""
    limpio = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    acs = spec_acs(limpio)
    reglas = rules or {}
    max_acs = int(reglas.get("max_acs_por_slice", 5))
    avisos: list[str] = []
    if len(acs) > max_acs:
        avisos.append(
            f"vertical-slice: el spec declara {len(acs)} AC (recomendado <= {max_acs} por slice); "
            "considera dividir la feature en slices verticales mas chicos "
            "(partirla es una propuesta al usuario: una ficha nueva exige add.py --yes --peso)"
        )
    m_plan = _PLAN_VERTICAL_RE.search(limpio)
    if m_plan:
        resto = limpio[m_plan.end():]
        fin = re.search(r"^#{1,2}[^\S\n#]", resto, re.MULTILINE)
        cuerpo_plan = resto[:fin.start()] if fin else resto
        pasos = [ln for ln in cuerpo_plan.splitlines()
                 if re.match(r"^[^\S\n]*(?:[-*+]|\d+[.)])[^\S\n]+\S", ln)]
        if len(pasos) > 5:
            avisos.append(
                f"vertical-slice: '## Plan vertical' tiene {len(pasos)} pasos (maximo recomendado: 5); "
                "manten el plan en el minimo que atraviesa las capas sin sobreingenieria"
            )
    costuras = ac_costuras(limpio)
    if (m_plan is not None or reglas.get("warn_sin_costura")) and acs and not costuras:
        avisos.append(
            "vertical-slice: ningun AC declara su costura de prueba (seam: endpoint, servicio, ui, "
            "integracion, manual); agrega '[costura: <seam>]' o 'Costura: <seam>'"
        )
    internas = [ac for ac, val in costuras.items() if _COSTURA_INTERNA_RE.search(val)]
    if internas:
        detalle = ", ".join(f"{ac}={costuras[ac]}" for ac in internas)
        avisos.append(
            f"vertical-slice: costura acoplada a detalles internos ({detalle}); "
            "prueba comportamiento en la interfaz publica mas alta practica"
        )
    falta = falta_ac_negativo(limpio)
    if falta:
        avisos.append(falta)
    return avisos


def falta_ac_negativo(text: str) -> str | None:
    """El motivo si el spec expone un endpoint y no dice que pasa cuando NO debe funcionar.

    `check-spec` y `enmienda` lo muestran como aviso (a un spec ya sellado no se le
    cambia la regla). `approve-spec` no sella un spec nuevo con este hueco: el revisor
    lo marca como hallazgo mayor, y a esa altura el codigo ya esta escrito sin el rechazo.
    """
    limpio = _HTML_COMENTARIO_RE.sub("", text)
    expuestos = [ac for ac, val in ac_costuras(limpio).items() if _COSTURA_EXPUESTA_RE.search(val)]
    if expuestos and not ac_negativos(limpio) and not _fuera_de_alcance_exime_negativo(limpio):
        return (
            f"seguridad: {', '.join(expuestos)} exponen un endpoint y ningun AC es negativo; el revisor "
            "marca como MAYOR un endpoint sin test de rechazo. Agrega un AC '[negativo]' (sin permiso, "
            "entrada invalida, fuera de limite) o di en '## Fuera de alcance' por que no aplica"
        )
    return None


# Un AC negativo dice que pasa cuando NO debe funcionar: sin permiso, con entrada
# invalida, fuera del limite. Se marca en su linea o en una linea hija del AC.
_AC_NEGATIVO_RE = re.compile(
    r"(?:\[\s*negativ[oa]?\s*\]|\(\s*negativ[oa]?\s*\)|`\s*negativ[oa]?\s*`"
    r"|\[\s*negative\s*\]|\(\s*negative\s*\)|(?:^|·|\|)\s*tipo\s*:\s*`?negativ[oa]?`?)",
    re.IGNORECASE,
)
_COSTURA_EXPUESTA_RE = re.compile(
    r"\b(endpoint|api|http|rest|grpc|webhook|graphql|websocket|ws|bff|auth|login|controller|action)\b",
    re.IGNORECASE,
)
_FUERA_ALCANCE_SEC_RE = re.compile(
    r"^##[^\S\n]+Fuera\s+de\s+alcance\b.*$", re.IGNORECASE | re.MULTILINE,
)
_EXENCION_NEGATIVO_RE = re.compile(
    r"\b(?:negativ\w*|rechaz\w*|401|403|sin\s+permisos?|sin\s+autenticaci[oó]n|"
    r"p[uú]blic[oa]\s+sin\s+auth|no\s+aplica\w*\s+(?:seguridad|auth|negativ\w*))\b",
    re.IGNORECASE,
)


def _fuera_de_alcance_exime_negativo(limpio: str) -> bool:
    """True si '## Fuera de alcance' explica explicitamente por que no aplica un AC negativo."""
    m = _FUERA_ALCANCE_SEC_RE.search(limpio)
    if not m:
        return False
    resto = limpio[m.end():]
    fin = re.search(r"^#{1,2}[^\S\n#]", resto, re.MULTILINE)
    cuerpo = resto[:fin.start()] if fin else resto
    return bool(_EXENCION_NEGATIVO_RE.search(cuerpo))


def ac_negativos(text: str) -> list[str]:
    """Los AC marcados `[negativo]` (o `(negativo)` / `[negative]` / `Tipo: negativo`)."""
    out: list[str] = []
    actual: str | None = None
    for ln in re.sub(r"<!--.*?-->", "", text, flags=re.S).splitlines():
        m = AC_RE.match(ln)
        if m:
            actual = m.group(1)
            if _AC_NEGATIVO_RE.search(ln):
                out.append(actual)
            continue
        if ENCABEZADO_RE.match(ln):
            actual = None
            continue
        if actual and actual not in out and _AC_NEGATIVO_RE.search(ln):
            out.append(actual)
    return out

# --- huella del spec por partes ---------------------------------------------
#
# last_spec_sig dice SI el spec cambio, no DONDE. Sellar una enmienda exige
# saber que AC toco, y sin la version aprobada eso se reconstruia a mano: en
# ADR #13 (AC-29) hubo que restituir el AC viejo en memoria hasta cuadrar la
# firma del backlog. La huella guarda un hash por AC -- su linea, el comando y
# las notas que cuelgan debajo -- y uno para el resto, sin los sellos ni la
# seccion de enmiendas, que escribe el propio gate.

ENMIENDAS_RE = re.compile(
    r"^##[^\S\n]+Enmiendas posteriores a la aprobaci[oó]n[^\S\n]*$", re.M)


def _h16(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def spec_huella(text: str) -> dict:
    """{'acs': {AC-n: hash}, 'resto': hash}.

    El bloque de un AC va de la linea que lo declara hasta la que declara otro
    AC o abre un encabezado fuera de un bloque de codigo.
    """
    limpio = _sin_comentarios_html(text)
    lines = limpio.splitlines()
    fences = _mapa_fences(lines)
    bloques: dict[str, list[str]] = {}
    resto: list[str] = []
    actual = None
    en_enmiendas = False
    for i, linea in enumerate(lines):
        if not fences[i]:
            m = AC_RE.match(linea)
            if m:
                actual = m.group(1)
                bloques.setdefault(actual, [])
            elif re.match(r"^[^\S\n]*#{1,6}[^\S\n]", linea):
                actual = None
                if re.match(r"^#{1,2}[^\S\n#]", linea):
                    en_enmiendas = bool(ENMIENDAS_RE.match(linea))
        if actual is not None:
            bloques[actual].append(linea.rstrip())
        elif not en_enmiendas and not re.match(r"^(?:Estado|Aprobado):", linea):
            resto.append(linea.rstrip())
    return {"acs": {ac: _h16("\n".join(b).strip()) for ac, b in bloques.items()},
            "resto": _h16("\n".join(resto).strip())}


def comparar_huellas(antes: dict, ahora: dict) -> dict:
    """Que AC cambio, entro o salio entre dos huellas, y si cambio el resto."""
    a, b = antes.get("acs") or {}, ahora.get("acs") or {}

    def orden(xs):
        return sorted(xs, key=lambda x: int(x.split("-", 1)[1]))
    return {"cambiados": orden(x for x in a if x in b and a[x] != b[x]),
            "nuevos": orden(x for x in b if x not in a),
            "retirados": orden(x for x in a if x not in b),
            "resto": antes.get("resto") != ahora.get("resto")}


def enmiendas_posteriores(f: dict, vistas) -> list[str]:
    """Ids de las enmiendas selladas despues de un veredicto que vio `vistas`.

    review y verify guardan cuantas enmiendas tenia la feature al sellarse; las
    que llegaron despues hablan de un spec que ese veredicto no leyo. Un sello
    anterior a este campo cuenta como 0: vio el spec sin ninguna.
    """
    todas = [e for e in (f.get("enmiendas") or []) if isinstance(e, dict)]
    n = vistas if type(vistas) is int and vistas >= 0 else 0
    return [str(e.get("id", "?")) for e in todas[n:]]


def n_enmiendas(f: dict) -> int:
    return len(enmiendas_posteriores(f, 0))


def _sin_adorno(linea: str) -> str:
    """Quita el adorno markdown del principio de la linea. Uno solo, compartido."""
    limpia = linea.strip()
    limpia = re.sub(r"^[>\s]*", "", limpia)                 # citas
    limpia = re.sub(r"^#{1,6}\s*", "", limpia)              # encabezados
    limpia = re.sub(r"^\|\s*", "", limpia)                  # filas de tabla
    limpia = re.sub(r"^(?:[-*+]|\d+[.)])\s+", "", limpia)   # listas
    return re.sub(r"^[*_`]+", "", limpia)                   # enfasis


def declara_ac(linea: str, ac: str) -> bool:
    """True si la linea DECLARA la seccion del AC, no si solo lo menciona.

    Una mencion en prosa ('...que tambien cubre lo pedido en AC-1') no puede
    abrir una seccion: heredaba la cita de la seccion vecina y daba por
    cubierto un AC sin evidencia propia, mientras truncaba la seccion del AC
    que si la tenia. Declarar es empezar la linea con el AC, admitiendo el
    adorno de markdown: '## AC-1', '- AC-1:', '* AC-1', '| AC-1 |', '3. AC-1'.
    """
    return bool(re.match(re.escape(ac) + r"\b", _sin_adorno(linea)))


def cubre_acs(text: str, acs: list[str]) -> tuple[list[str], list[str]]:
    """Devuelve (cubiertos, faltantes).

    Un AC esta cubierto si DECLARA una seccion (ver declara_ac) y hay una cita
    archivo:linea en ella: la misma linea, o las que le siguen hasta que
    empieza otro AC o un nuevo encabezado (fuera de bloques de codigo fenced).
    Asi vale tanto '- AC-1: ... (src/a.ts:42)' como un '## AC-1' con la cita debajo.
    """
    lines = text.splitlines()
    fences = _mapa_fences(lines)
    # indice de arranque de cada AC DECLARADO (no de cada mencion ni dentro de fences)
    arranques: list[tuple[int, str]] = []
    for i, ln in enumerate(lines):
        if fences[i]:
            continue
        for ac in acs:
            if declara_ac(ln, ac):
                arranques.append((i, ac))
                break
    cubiertos, faltan = [], []
    for ac in acs:
        propios = [i for i, a in arranques if a == ac]
        ok = False
        for ini in propios:
            # la seccion termina en el proximo AC distinto o el proximo heading fuera de fence
            fin = len(lines)
            for j, a in arranques:
                if j > ini and a != ac:
                    fin = min(fin, j)
                    break
            for j in range(ini + 1, len(lines)):
                if not fences[j] and lines[j].startswith("#"):
                    fin = min(fin, j)
                    break
            if any(hay_cita(l) for l in lines[ini:fin]):
                ok = True
                break
        (cubiertos if ok else faltan).append(ac)
    return cubiertos, faltan

# --- sellos ----------------------------------------------------------------

REVISADO_RE = re.compile(
    r"^Revisado:\s*(approved|changes_requested|blocked)\s*·\s*"
    r"\d{4}-\d{2}-\d{2}T[\d:]+Z\s*·\s*.+?\s*·\s*"
    r"estampado por gate\.py revision\s*$",
    re.MULTILINE)

def sello_revision(text: str) -> str | None:
    """Solo reconoce el sello COMPLETO que estampa gate.py revision.

    Antes bastaba 'Revisado: approved -' para pasar por sellado: cualquiera
    podia tipear el veredicto a mano, que es justo lo que el sello existe para
    impedir. Se exige la firma entera (fecha ISO, autor y la frase del gate).
    """
    m = REVISADO_RE.search(text or "")
    return m.group(1) if m else None

# --- git / bitacora --------------------------------------------------------

def git(args: list[str], cwd: Path) -> tuple[int, str]:
    """Datos de stdout al tener exito; diagnostico completo al fallar."""
    try:
        # LC_ALL=C: el codigo compara mensajes de git ("already exists"). Con
        # git localizado (gettext en Linux) esas ramas nunca disparaban.
        env = dict(os.environ, LC_ALL="C", LANGUAGE="")
        # errors="replace": un diff puede traer archivos que no son UTF-8 (un
        # CSV en latin-1). Sin esto la decodificacion lanzaba y el revisor se
        # quedaba sin diff; con reemplazo solo ese byte sale como U+FFFD.
        r = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True,
                           text=True, encoding="utf-8", errors="replace",
                           timeout=60, env=env)
        if r.returncode != 0:
            return r.returncode, (r.stdout + r.stderr).strip()
        # Los consumidores parsean status, ramas y SHAs. Una advertencia en
        # stderr (p.ej. confstr en el sandbox macOS) no es parte de esos datos.
        if r.stderr:
            print(r.stderr, file=sys.stderr, end="")
        return 0, r.stdout
    except Exception as e:  # git ausente o repo raro: no es fatal
        return 1, str(e)

def bitacora(p: dict, linea: str) -> None:
    p["progress"].mkdir(parents=True, exist_ok=True)
    h = p["progress"] / "history.md"
    entrada = f"- {now_iso()} · {linea}\n"
    if not h.exists():
        try:
            with h.open("x", encoding="utf-8") as fh:
                fh.write("# Bitacora\n\n" + entrada)
            return
        except FileExistsError:
            pass
    with h.open("a", encoding="utf-8") as fh:
        fh.write(entrada)

# --- salida ----------------------------------------------------------------

OK, WARN, BAD, INFO = "[ok]", "[!]", "[!!]", "[i]"

class Reporte:
    def __init__(self) -> None:
        self.fallos: list[str] = []
        self.avisos: list[str] = []

    def ok(self, msg: str) -> None:
        print(f"{OK} {msg}")

    def info(self, msg: str) -> None:
        print(f"{INFO} {msg}")

    def aviso(self, msg: str, remedio: str = "") -> None:
        print(f"{WARN} {msg}" + (f"\n     Remedio: {remedio}" if remedio else ""))
        self.avisos.append(msg)

    def fallo(self, msg: str, remedio: str = "") -> None:
        print(f"{BAD} {msg}" + (f"\n     Remedio: {remedio}" if remedio else ""))
        self.fallos.append(msg)

    def salir(self) -> None:
        print()
        if self.fallos:
            print(f"{BAD} {len(self.fallos)} bloqueo(s), {len(self.avisos)} aviso(s).")
            raise SystemExit(1)
        print(f"{OK} check limpio" + (f" ({len(self.avisos)} aviso(s))" if self.avisos else "."))
        raise SystemExit(0)
