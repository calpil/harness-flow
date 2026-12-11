#!/usr/bin/env python3
"""Memory Hub PostgreSQL. MISMO esquema que el arnes Rust (graph_nodes /
graph_edges), asi que el historico existente se conserva y se sigue usando.

  hub.py mapa
  hub.py descubrir [--aplicar]
  hub.py impacto   --microservicio <proyecto>/<servicio>
  hub.py vincular  --consumer <a> --target <b> [--tipo DEPENDE_DE]
  hub.py registrar --agente <a> --accion <x> --artefacto <f> [--estado ok]
  hub.py derivar-graphify
  hub.py consultar --artefacto <id>
  hub.py desarrollo [--proyecto <nombre> | --todos]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import hub_env, now_iso, paths, servicios_del_proyecto  # noqa: E402

SERVICE_RE = re.compile(r"(ms-[a-z0-9-]+-service|[a-z0-9-]+-ui)")
DEP_RELATIONS = {"references", "implements", "shares_data_with",
                 "depends_on", "uses", "cites"}
# tipo de arista que el hub ya usa para dependencias entre microservicios
TIPO_DEPENDENCIA = "DEPENDE_DE"
CONVENTION_RE = re.compile(
    r"convention|policy|guideline|standard|lint|layout", re.IGNORECASE)


def hub_desactivado() -> bool:
    """HARNESS_SIN_HUB=1: ningun comando toca la base (CI y tests del arnes)."""
    return os.environ.get("HARNESS_SIN_HUB", "").strip().lower() not in ("", "0", "false", "no", "off")


def _escape_like(valor: str) -> str:
    """Escapa comodines de LIKE (`\\`, `%`, `_`) para usar con `ESCAPE '\\'`."""
    return valor.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def conectar(crear_tablas: bool = True):
    """Conexion al hub. Solo los comandos que escriben crean las tablas: leer no
    debe exigir permiso de DDL (un usuario de solo lectura puede consultar)."""
    if hub_desactivado():
        sys.exit("[!!] hub desactivado por HARNESS_SIN_HUB: no se conecta a la base.")
    try:
        import psycopg
    except ImportError:
        sys.exit("[!!] falta psycopg en este interprete. Instalalo donde corresponde a tu host:\n"
                 "     python3 <skill>/scripts/entorno.py --instalar-deps   (y usa $PY, no python3)")
    e = hub_env()
    faltan = [k for k in ("DB_HOST", "DB_USER", "DB_PASSWORD") if not e.get(k)]
    if faltan:
        sys.exit(f"[!!] el Memory Hub requiere: {', '.join(faltan)}\n"
                 "     Ponlos en ~/.harness-hub/.env o en el entorno.")
    # Parametros sueltos, NO un DSN concatenado: en el formato keyword/value
    # un espacio, una comilla simple o una barra invertida en la password
    # parte la cadena y psycopg termina leyendo basura (o conectando a otro
    # host). psycopg escapa cada valor por su cuenta.
    try:
        conn = psycopg.connect(
            host=e["DB_HOST"], port=e["DB_PORT"], dbname=e["DB_NAME"],
            user=e["DB_USER"], password=e["DB_PASSWORD"],
            sslmode=e["DB_SSL_MODE"], connect_timeout=20)
    except getattr(psycopg, "Error", ()) as exc:
        # Una linea, sin traza: el brief muestra la primera linea de este error.
        sys.exit(f"[!!] no se pudo conectar al hub: {str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__}")
    if not crear_tablas:
        return conn
    with conn.cursor() as cur:   # mismo DDL que el arnes Rust: IF NOT EXISTS
        cur.execute("""
            CREATE TABLE IF NOT EXISTS graph_nodes (
                id TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                props JSONB NOT NULL DEFAULT '{}'::jsonb
            );
            CREATE TABLE IF NOT EXISTS graph_edges (
                source TEXT NOT NULL,
                target TEXT NOT NULL,
                type TEXT NOT NULL,
                props JSONB NOT NULL DEFAULT '{}'::jsonb,
                PRIMARY KEY (source, target, type)
            );""")
    conn.commit()
    return conn


def project_name(p: dict) -> str:
    import comun
    return comun.load_backlog(p).get("project") or p["root"].name


def qualify(project: str, name: str) -> str:
    return name if "/" in name else f"{project}/{name}"


def upsert_node(cur, nid: str, label: str, props: dict) -> None:
    from psycopg.types.json import Jsonb
    cur.execute(
        "INSERT INTO graph_nodes (id,label,props) VALUES (%s,%s,%s) "
        "ON CONFLICT (id) DO UPDATE SET label=EXCLUDED.label, "
        "props = graph_nodes.props || EXCLUDED.props",
        (nid, label, Jsonb(props)))


def upsert_edge(cur, etype: str, src: str, tgt: str, props: dict | None = None) -> None:
    from psycopg.types.json import Jsonb
    cur.execute(
        "INSERT INTO graph_edges (source,target,type,props) VALUES (%s,%s,%s,%s) "
        "ON CONFLICT (source,target,type) DO UPDATE SET "
        "props = graph_edges.props || EXCLUDED.props",
        (src, tgt, etype, Jsonb(props or {})))


# --- comandos --------------------------------------------------------------

def cmd_mapa(args) -> None:
    conn = conectar(crear_tablas=False)
    try:
        e = hub_env()
        with conn.cursor() as cur:
            cur.execute("SELECT id,label,props FROM graph_nodes ORDER BY id")
            nodes = cur.fetchall()
            cur.execute("SELECT source,target,type FROM graph_edges")
            edges = cur.fetchall()
    finally:
        conn.close()
    micros = [n for n in nodes if n[1] == "Microservicio"]
    n_commits = sum(1 for _i, l, _p in nodes if l == "Commit")
    proyectos: dict[str, list] = {}
    for nid, _l, props in micros:
        proj = nid.split("/")[0] if "/" in nid else "(sin proyecto)"
        proyectos.setdefault(proj, []).append((nid.split("/")[-1], props or {}))
    deps = [x for x in edges if x[2] == TIPO_DEPENDENCIA]

    print(f"== Mapa del Hub PostgreSQL ({e['DB_NAME']}@{e['DB_HOST']}:{e['DB_PORT']}) ==")
    print(f"Proyectos: {len(proyectos)} | Microservicios: {len(micros)} | "
          f"Dependencias: {len(deps)} | Commits: {n_commits}\n")
    for proj in sorted(proyectos):
        print(f"[{proj}]")
        for name, props in sorted(proyectos[proj]):
            extra = []
            if props.get("commits"):
                extra.append(f"{props['commits']} commits")
            if props.get("transversal"):
                extra.append("transversal")
            print(f"   - {name}" + (f"  ({', '.join(extra)})" if extra else ""))
        print()


def cmd_descubrir(args) -> None:
    """Servicios del proyecto: los repos de CADA raiz declarada, no solo la del arnes."""
    p = paths()
    project = project_name(p)
    servicios = servicios_del_proyecto(p)
    if not servicios:
        print("[i]  no se encontraron repos git en las raices del proyecto")
        return
    print(f"Microservicios detectados en {project}: {len(servicios)}")
    for nombre, info in servicios.items():
        print(f"   - {nombre}" + ("  (la raiz)" if info["es_raiz"] else ""))
    if not args.aplicar:
        print("\n[i]  solo lectura. Para registrarlos en el hub: --aplicar")
        return
    conn = conectar()
    try:
        with conn.cursor() as cur:
            upsert_node(cur, project, "Proyecto", {"root": str(p["root"])})
            for nombre, info in servicios.items():
                nid = f"{project}/{nombre}"
                upsert_node(cur, nid, "Microservicio",
                            {"servicio": nombre, "proyecto": project, "path": str(info["path"])})
                upsert_edge(cur, "CONTIENE", project, nid)
        conn.commit()
    finally:
        conn.close()
    print(f"\n[ok] {len(servicios)} microservicio(s) registrados en el hub")


def cmd_impacto(args) -> None:
    conn = conectar(crear_tablas=False)
    target = args.microservicio
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT source,type FROM graph_edges WHERE target=%s", (target,))
            entrantes = cur.fetchall()
            cur.execute("SELECT target,type FROM graph_edges WHERE source=%s", (target,))
            salientes = cur.fetchall()
            cur.execute("SELECT props FROM graph_nodes WHERE id=%s", (target,))
            row = cur.fetchone()
    finally:
        conn.close()
    if not row:
        print(f"[!] {target} no existe en el hub. Corre: hub.py descubrir --aplicar")
    consumidores = [s for s, t in entrantes if t == TIPO_DEPENDENCIA]
    print(f"== Impacto de {target} ==\n")
    print(f"Si tocas esto, se puede romper ({len(consumidores)}):")
    for s, t in entrantes:
        if t != "CONTIENE":
            print(f"   <- {s}  [{t}]")
    if not consumidores:
        print("   (nadie declarado depende de el)")
    print(f"\nDepende de ({len([1 for _x,t in salientes if t!='CONTIENE'])}):")
    for tg, t in salientes:
        if t != "CONTIENE":
            print(f"   -> {tg}  [{t}]")


def cmd_vincular(args) -> None:
    p = paths(); project = project_name(p)
    c = qualify(project, args.consumer); t = qualify(project, args.target)
    conn = conectar()
    try:
        with conn.cursor() as cur:
            for nid in (c, t):
                upsert_node(cur, nid, "Microservicio",
                            {"servicio": nid.split("/")[-1],
                             "proyecto": nid.split("/")[0]})
            upsert_edge(cur, args.tipo, c, t, {"origen": "manual", "at": now_iso()})
        conn.commit()
    finally:
        conn.close()
    print(f"[ok] {c} --[{args.tipo}]--> {t}")


def cmd_registrar(args) -> None:
    p = paths(); project = project_name(p)
    conn = conectar()
    art = f"{project}/{args.artefacto}"
    try:
        with conn.cursor() as cur:
            upsert_node(cur, args.agente, "Agente", {})
            upsert_node(cur, art, "Artefacto",
                        {"estado": args.estado, "at": now_iso()})
            upsert_edge(cur, args.accion.upper(), args.agente, art,
                        {"estado": args.estado, "at": now_iso()})
        conn.commit()
    finally:
        conn.close()
    print(f"[Memoria] {args.agente} --[{args.accion}]--> {art} ({args.estado})")


def cmd_consultar(args) -> None:
    conn = conectar(crear_tablas=False)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id,label,props FROM graph_nodes WHERE id LIKE %s ESCAPE '\\'",
                        (f"%{_escape_like(args.artefacto)}%",))
            rows = cur.fetchall()
    finally:
        conn.close()
    print(json.dumps([{"id": r[0], "label": r[1], "props": r[2]} for r in rows],
                     ensure_ascii=False, indent=2))


def cmd_desarrollo(args) -> None:
    """Lista las features marcadas como `desarrollando` en el Memory Hub Postgres."""
    proyecto = args.proyecto
    if not args.todos and not proyecto:
        try:
            proyecto = project_name(paths())
        except SystemExit:
            proyecto = None
    conn = conectar(crear_tablas=False)
    try:
        with conn.cursor() as cur:
            if proyecto and not args.todos:
                cur.execute(
                    "SELECT id, props FROM graph_nodes "
                    "WHERE label = 'Feature' AND props->>'proyecto' = %s "
                    "AND props->>'desarrollo_estado' = 'desarrollando' ORDER BY id",
                    (proyecto,),
                )
            else:
                cur.execute(
                    "SELECT id, props FROM graph_nodes "
                    "WHERE label = 'Feature' AND props->>'desarrollo_estado' = 'desarrollando' "
                    "ORDER BY id"
                )
            rows = cur.fetchall()
    finally:
        conn.close()
    titulo = f"proyecto {proyecto}" if proyecto and not args.todos else "todos los proyectos"
    print(f"== Features en desarrollo en el Hub ({titulo}) ==")
    if not rows:
        print("   (ninguna feature marcada como desarrollando)")
        return
    for nid, props in rows:
        props = props or {}
        proj = props.get("proyecto") or str(nid).split("/", 1)[0]
        fid = props.get("feature_id") or str(nid).rsplit("/", 1)[-1]
        nombre = props.get("nombre") or ""
        quien = props.get("desarrollador") or props.get("desarrollador_id") or "(sin dueno)"
        host = f" ({props['host']})" if props.get("host") else ""
        rama = props.get("branch") or "-"
        desde = props.get("desde") or "-"
        print(f"   - [{proj}] #{fid} {nombre} · {quien}{host} · rama {rama} · desde {desde}")


def resolver_servicios(p: dict, nodes: dict) -> dict:
    """id de nodo -> nombre de servicio, usando los repos reales del proyecto.

    Antes solo contaban los nombres `ms-*-service` y `*-ui`: un servicio llamado
    de otra forma (`front-portal`, `billing-api`) nunca tenia dependencias. Ahora:
    1. el primer segmento de `source_file` que sea un repo del proyecto;
    2. si el nodo pertenece a una raiz que ES un repo (el front en la raiz), esa raiz;
    3. por ultimo, la convencion de nombres de antes, para grafos sin repos conocidos.
    """
    servicios = servicios_del_proyecto(p)
    raiz_por_etiqueta: dict[str, str] = {}
    for nombre, info in servicios.items():
        if info["es_raiz"]:
            ruta = info["path"]
            # graphify etiqueta cada grafo combinado con <carpeta padre>_<carpeta>.
            for etiqueta in (nombre, ruta.name, f"{ruta.parent.name}_{ruta.name}"):
                raiz_por_etiqueta.setdefault(etiqueta, nombre)
    raices = [n for n, i in servicios.items() if i["es_raiz"]]
    unica_raiz = raices[0] if len(raices) == 1 else None

    def servicio(n: dict) -> str | None:
        src = str(n.get("source_file") or "").replace("\\", "/")
        # La ruta es relativa a su raiz: el servicio es el primer directorio. Con una
        # ruta absoluta (otra version de graphify) puede estar en cualquier nivel.
        dirs = [x for x in src.split("/")[:-1] if x]
        for segmento in (dirs if src.startswith("/") else dirs[:1]):
            if segmento in servicios and not servicios[segmento]["es_raiz"]:
                return segmento
        etiqueta = n.get("repo")
        if etiqueta in raiz_por_etiqueta:
            return raiz_por_etiqueta[etiqueta]
        if etiqueta is None and src and unica_raiz:
            return unica_raiz  # grafo de una sola raiz: sin etiqueta de repo
        m = SERVICE_RE.search(src)
        return m.group(1) if m else None

    return {nid: s for nid, n in nodes.items() if (s := servicio(n))}


def cmd_derivar_graphify(args) -> None:
    """graphify-out/graph.json -> dependencias entre microservicios en el hub.

    Solo cuentan las relaciones de dependencia que no sean convenciones. Las
    dependencias de origen graphify que ya no estan en el grafo se retiran, pero
    solo entre servicios que el grafo SI contiene: si un servicio falta en el
    grafo (raiz sin refrescar, merge a medias) sus aristas no se tocan.
    """
    p = paths(); project = project_name(p)
    if not p["graph"].exists():
        print(f"[i]  no existe {p['graph']}; nada que derivar.")
        return
    g = json.loads(p["graph"].read_text(encoding="utf-8"))
    nodes = {n.get("id"): n for n in g.get("nodes", [])}
    de_nodo = resolver_servicios(p, nodes)
    presentes = {f"{project}/{s}" for s in de_nodo.values()}

    def servicio(nid):
        s = de_nodo.get(nid)
        return f"{project}/{s}" if s else None

    pares: dict[tuple[str, str], str] = {}
    for e in g.get("edges", []) or g.get("links", []):
        rel = str(e.get("relation") or e.get("type") or "").lower()
        if rel not in DEP_RELATIONS:
            continue
        s, t = servicio(e.get("source")), servicio(e.get("target"))
        if not s or not t or s == t:
            continue
        etiqueta = f"{nodes.get(e.get('source'),{}).get('label','')} {nodes.get(e.get('target'),{}).get('label','')}"
        if CONVENTION_RE.search(etiqueta):
            continue
        pares[(s, t)] = rel.upper()

    if not pares and len(presentes) < 2:
        print("[i]  el grafo no revelo dependencias entre microservicios.")
        return
    conn = conectar()
    retiradas = []
    try:
        with conn.cursor() as cur:
            upsert_node(cur, project, "Proyecto", {"graphify": str(p["graph"].parent)})
            for (s, t), rel in pares.items():
                for nid in (s, t):
                    upsert_node(cur, nid, "Microservicio",
                                {"servicio": nid.split("/")[-1],
                                 "proyecto": nid.split("/")[0]})
                upsert_edge(cur, TIPO_DEPENDENCIA, s, t,
                            {"origen": "graphify", "relacion": rel, "at": now_iso()})
            cur.execute("SELECT source,target FROM graph_edges "
                        "WHERE type=%s AND props->>'origen'='graphify' AND source LIKE %s ESCAPE '\\'",
                        (TIPO_DEPENDENCIA, f"{_escape_like(project)}/%"))
            for s, t in cur.fetchall():
                if (s, t) not in pares and s in presentes and t in presentes:
                    cur.execute("DELETE FROM graph_edges WHERE source=%s AND target=%s AND type=%s "
                                "AND props->>'origen'='graphify'", (s, t, TIPO_DEPENDENCIA))
                    retiradas.append((s, t))
        conn.commit()
    finally:
        conn.close()
    if pares:
        print(f"[ok] {len(pares)} dependencia(s) derivadas al hub:")
        for (s, t), rel in sorted(pares.items()):
            print(f"   {s} --[{rel}]--> {t}")
    else:
        print("[i]  el grafo no revelo dependencias entre microservicios.")
    if retiradas:
        print(f"[ok] {len(retiradas)} dependencia(s) que ya no estan en el grafo, retiradas del hub:")
        for s, t in sorted(retiradas):
            print(f"   {s} -x-> {t}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Memory Hub PostgreSQL del harness-flow")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("mapa").set_defaults(fn=cmd_mapa)
    s = sub.add_parser("descubrir"); s.add_argument("--aplicar", action="store_true")
    s.set_defaults(fn=cmd_descubrir)
    s = sub.add_parser("impacto"); s.add_argument("--microservicio", required=True)
    s.set_defaults(fn=cmd_impacto)
    s = sub.add_parser("vincular"); s.add_argument("--consumer", required=True)
    s.add_argument("--target", required=True); s.add_argument("--tipo", default=TIPO_DEPENDENCIA)
    s.set_defaults(fn=cmd_vincular)
    s = sub.add_parser("registrar"); s.add_argument("--agente", required=True)
    s.add_argument("--accion", required=True); s.add_argument("--artefacto", required=True)
    s.add_argument("--estado", default="ok"); s.set_defaults(fn=cmd_registrar)
    s = sub.add_parser("consultar"); s.add_argument("--artefacto", required=True)
    s.set_defaults(fn=cmd_consultar)
    s = sub.add_parser("desarrollo", help="lista features actualmente en desarrollo en el Hub")
    s.add_argument("--proyecto", help="filtrar por nombre de proyecto")
    s.add_argument("--todos", action="store_true", help="mostrar todos los proyectos del Hub")
    s.set_defaults(fn=cmd_desarrollo)
    sub.add_parser("derivar-graphify").set_defaults(fn=cmd_derivar_graphify)
    args = ap.parse_args()
    try:
        args.fn(args)
    except Exception as exc:
        # Un error de la base sale en una linea: el brief muestra la primera.
        if type(exc).__module__.split(".")[0] != "psycopg":
            raise
        linea = str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__
        sys.exit(f"[!!] hub: {linea}")


if __name__ == "__main__":
    main()
