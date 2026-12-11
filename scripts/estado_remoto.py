#!/usr/bin/env python3
"""Migrar y consultar el estado de un proyecto en Firestore (almacen.py).

  estado_remoto.py migrar --raiz <carpeta> --firebase calpil [--proyecto MiProyecto] --yes --por <nombre>
  estado_remoto.py subir     [--raiz <carpeta>] [--proyecto MiProyecto] [--firebase calpil]
  estado_remoto.py estado    [--raiz <carpeta>]
  estado_remoto.py historial [--raiz <carpeta>] [-n 20] [--feature <id>]
  estado_remoto.py exportar  [--raiz <carpeta>] --a <carpeta destino>
  estado_remoto.py proyectos --firebase calpil
  estado_remoto.py copia     --firebase calpil [--a <carpeta>] [--proyecto MiProyecto]
  estado_remoto.py copia     --firebase calpil --en-firestore [--coleccion harness-flow-copia-<fecha>]

`migrar` sube TODO lo que hay en `harness/` (backlog, configuracion, registros,
outbox, mediciones, bitacora y notas), lo vuelve a leer desde Firestore con un
cliente nuevo y compara cada archivo byte a byte y el backlog campo a campo.
Solo si todo coincide escribe el marcador `harness/proyecto.toml` y mueve los
archivos locales a `~/.harness-flow/respaldos/migracion-<proyecto>-<fecha>/`.
No borra nada ni commitea: si la carpeta es un repo git, el cambio (archivos de
harness/ quitados, marcador agregado) queda para que el usuario lo revise y lo
commitee.

`subir` es para otra maquina con archivos de harness/ de un proyecto que ya vive
en Firestore: los fusiona sin perder nada (almacen.EstadoProyecto.fusionar), los
verifica y los borra. El arnes lo hace solo al abrir sesion (estado.py) cuando el
proyecto coincide en nombre y remoto git, y en cualquier comando cuando el
marcador llego por git y quedaron archivos; este comando sirve para una carpeta
sin remoto o para hacerlo a mano.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import almacen  # noqa: E402

RESPALDOS = Path.home() / ".harness-flow" / "respaldos"
_BASURA = (".DS_Store", "Thumbs.db")


def _archivos_locales(h: Path) -> dict[str, bytes]:
    """Cada archivo de harness/ salvo el backlog, el marcador y la basura del sistema."""
    out = {}
    for ruta in sorted(h.rglob("*")):
        if not ruta.is_file() or ruta.name in _BASURA:
            continue
        rel = ruta.relative_to(h).as_posix()
        if rel in (almacen.BACKLOG, almacen.MARCADOR) or (ruta.name.startswith(".") and ruta.name.endswith(".tmp")):
            continue
        out[rel] = ruta.read_bytes()
    return out


def _remoto_git(raiz: Path) -> str | None:
    import subprocess
    try:
        r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=str(raiz), capture_output=True,
                           text=True, timeout=10)
    except (OSError, ValueError):
        return None
    url = r.stdout.strip() if r.returncode == 0 else ""
    return url if almacen.es_remoto_de_red(url) else None


def _tam(n: int) -> str:
    return f"{n / 1048576:.1f} MB" if n >= 1048576 else f"{n / 1024:.0f} KB"


def migrar(raiz: Path, firebase: str, proyecto: str | None, base: str, yes: bool, por: str | None,
           reemplazar: bool = False, respaldos: Path = RESPALDOS) -> dict:
    raiz = raiz.resolve()
    h = raiz / "harness"
    backlog_local = h / almacen.BACKLOG
    if almacen.ruta_marcador(raiz).is_file():
        raise almacen.ErrorAlmacen(f"{raiz} ya esta migrado: tiene {almacen.ruta_marcador(raiz)}")
    if not backlog_local.is_file():
        raise almacen.ErrorAlmacen(f"{raiz} no tiene {backlog_local}: no hay nada que migrar")
    texto = backlog_local.read_text(encoding="utf-8")
    backlog = json.loads(texto)
    proyecto = proyecto or backlog.get("project") or raiz.name
    archivos = _archivos_locales(h)
    resumen = {"raiz": str(raiz), "proyecto": proyecto, "firebase": firebase,
               "features": len(backlog.get("features") or []), "archivos": len(archivos),
               "bytes": len(texto.encode("utf-8")) + sum(len(b) for b in archivos.values())}
    if not (yes and por and por.strip()):
        resumen["pedido"] = True
        return resumen
    estado = almacen.EstadoProyecto(proyecto, firebase, base)
    estado.crear(backlog, archivos, reemplazar=reemplazar, git_remoto=_remoto_git(raiz))
    code, head = almacen._git(raiz, "rev-parse", "HEAD")
    if code == 0 and head:
        estado.anotar_git_commit(head)         # base de las fusiones de otras maquinas

    # Verificar con un estado nuevo: nada de lo que este proceso tiene en cache cuenta.
    verificado = almacen.EstadoProyecto(proyecto, firebase, base)
    backlog_remoto, archivos_remotos = verificado.exportar()
    diferencias = []
    if backlog_remoto != backlog:
        diferencias.append("el backlog leido de Firestore no es igual al local")
    for rel, crudo in archivos.items():
        if archivos_remotos.get(rel) != crudo:
            diferencias.append(f"{rel}: lo leido de Firestore no coincide byte a byte")
    sobran = sorted(set(archivos_remotos) - set(archivos))
    if sobran and not reemplazar:
        diferencias.append(f"Firestore tiene archivos que no estaban en local: {', '.join(sobran[:5])}")
    if diferencias:
        raise almacen.ErrorAlmacen("la verificacion fallo; los archivos locales NO se tocaron:\n     - "
                                   + "\n     - ".join(diferencias))

    sello = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    destino = respaldos / f"migracion-{almacen._id_doc(proyecto)}-{sello}" / "harness"
    destino.mkdir(parents=True, exist_ok=True)
    movidos = 0
    for ruta in sorted(h.iterdir()):
        if ruta.name == almacen.MARCADOR:
            continue
        shutil.move(str(ruta), str(destino / ruta.name))
        movidos += 1
    marcador = almacen.escribir_marcador(raiz, proyecto, firebase, base)
    resumen.update({"respaldo": str(destino.parent), "marcador": str(marcador), "movidos": movidos,
                    "git": (raiz / ".git").exists()})
    return resumen


SUBCOLECCIONES = ("features", "archivos", "trozos", "historial")


def copia(firebase: str, destino: Path, solo: str | None = None, base: str = almacen.BASE_POR_DEFECTO) -> dict:
    """Copia de todo `harness-flow` (o de un proyecto): exacta y legible, y verificada.

    - `documentos.jsonl`: cada documento con su ruta y sus campos (los bytes en base64). Con esto
      se puede volver a escribir Firestore tal cual estaba.
    - `<proyecto>/harness/`: el backlog y cada archivo como eran en la carpeta del proyecto.
    - `manifiesto.json`: cuantos documentos, features y archivos tiene cada proyecto, y el sha256
      de cada archivo, comprobado contra lo que se leyo de Firestore.
    """
    import base64
    import hashlib
    docs = almacen.crear_docs(firebase, base)
    proyectos = docs.listar(almacen.COLECCION, ["proyecto"])
    if solo:
        proyectos = {k: v for k, v in proyectos.items() if v.get("proyecto", k) == solo or k == solo}
        if not proyectos:
            raise almacen.ErrorAlmacen(f"'{solo}' no existe en {almacen.COLECCION} de {firebase}")
    destino.mkdir(parents=True, exist_ok=True)

    def _plano(v):
        if isinstance(v, (bytes, bytearray)):
            return {"__bytes__": base64.b64encode(bytes(v)).decode()}
        if isinstance(v, dict):
            return {k: _plano(x) for k, x in v.items()}
        if isinstance(v, list):
            return [_plano(x) for x in v]
        if hasattr(v, "isoformat"):
            return {"__fecha__": v.isoformat()}
        return v

    manifiesto = {"firebase": firebase, "coleccion": almacen.COLECCION, "proyectos": {}}
    with (destino / "documentos.jsonl").open("w", encoding="utf-8") as fh:
        for pid in sorted(proyectos):
            raiz = f"{almacen.COLECCION}/{pid}"
            cuenta = 0
            d = docs.leer(raiz)
            fh.write(json.dumps({"ruta": raiz, "datos": _plano(d)}, ensure_ascii=False) + "\n")
            cuenta += 1
            for col in SUBCOLECCIONES:
                for did, datos in sorted(docs.listar(f"{raiz}/{col}").items()):
                    fh.write(json.dumps({"ruta": f"{raiz}/{col}/{did}", "datos": _plano(datos)},
                                        ensure_ascii=False) + "\n")
                    cuenta += 1
            nombre = (d or {}).get("proyecto", pid)
            estado = almacen.EstadoProyecto(nombre, firebase, base, docs=docs)
            backlog, archivos = estado.exportar()
            h = destino / almacen._id_doc(nombre) / "harness"
            h.mkdir(parents=True, exist_ok=True)
            (h / almacen.BACKLOG).write_text(json.dumps(backlog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            hashes = {}
            for rel, crudo in archivos.items():
                (h / rel).parent.mkdir(parents=True, exist_ok=True)
                (h / rel).write_bytes(crudo)
                if (h / rel).read_bytes() != crudo:
                    raise almacen.ErrorAlmacen(f"la copia de {nombre}/{rel} no quedo igual a lo leido")
                hashes[rel] = hashlib.sha256(crudo).hexdigest()
            manifiesto["proyectos"][nombre] = {"documentos": cuenta, "features": len(backlog.get("features") or []),
                                               "archivos": len(archivos), "sha256": hashes,
                                               "version": (d or {}).get("version")}
    (destino / "manifiesto.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
    return manifiesto


def copia_en_firestore(firebase: str, coleccion: str, base: str = almacen.BASE_POR_DEFECTO) -> dict:
    """Copia cada documento de `harness-flow` a `coleccion`, en la misma base, y la verifica.

    La copia tiene la misma estructura ({proyecto}/features, archivos, trozos, historial). El
    arnes no la lee: es una foto. No pisa una coleccion que ya tiene documentos.
    """
    if not coleccion or "/" in coleccion or coleccion == almacen.COLECCION:
        raise almacen.ErrorAlmacen(f"nombre de coleccion invalido para la copia: {coleccion!r}")
    docs = almacen.crear_docs(firebase, base)
    if docs.listar(coleccion, ["proyecto"]):
        raise almacen.ErrorAlmacen(f"la coleccion {coleccion} ya tiene documentos: no se pisa")
    origen: list[tuple[str, dict]] = []
    for pid in sorted(docs.listar(almacen.COLECCION, ["proyecto"])):
        raiz = f"{almacen.COLECCION}/{pid}"
        origen.append((pid, docs.leer(raiz)))
        for col in SUBCOLECCIONES:
            for did, datos in sorted(docs.listar(f"{raiz}/{col}").items()):
                origen.append((f"{pid}/{col}/{did}", datos))
    docs.lote([(f"{coleccion}/{rel}", datos) for rel, datos in origen])
    distintos = [rel for rel, datos in origen if docs.leer(f"{coleccion}/{rel}") != datos]
    if distintos:
        raise almacen.ErrorAlmacen(f"la copia en {coleccion} no coincide en {len(distintos)} documentos: "
                                   + ", ".join(distintos[:5]))
    por_proyecto: dict[str, int] = {}
    for rel, _ in origen:
        por_proyecto[rel.split("/")[0]] = por_proyecto.get(rel.split("/")[0], 0) + 1
    return {"coleccion": coleccion, "documentos": len(origen), "por_proyecto": por_proyecto}


def _estado_de_raiz(raiz: Path) -> almacen.EstadoProyecto:
    from comun import find_root
    raiz = find_root(raiz)
    m = almacen.leer_marcador(raiz)
    if m is None:
        sys.exit(f"[!!] {raiz} no esta en Firestore: no tiene harness/{almacen.MARCADOR}. "
                 "Para llevarlo: estado_remoto.py migrar")
    return almacen.estado_de(m)


def main() -> None:
    ap = argparse.ArgumentParser(description="El estado del arnes en Firestore: migrar y consultar")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pm = sub.add_parser("migrar", help="sube harness/ a Firestore, lo verifica y deja el marcador")
    pm.add_argument("--raiz", default=".")
    pm.add_argument("--firebase", required=True, help="proyecto de Firebase (p. ej. calpil)")
    pm.add_argument("--proyecto", help="nombre en Firestore; por defecto el `project` del backlog")
    pm.add_argument("--base", default=almacen.BASE_POR_DEFECTO)
    pm.add_argument("--reemplazar", action="store_true", help="pisa un proyecto que ya existe en Firestore")
    pm.add_argument("--yes", action="store_true", help="el SI del usuario")
    pm.add_argument("--por", help="quien lo decidio")
    for nombre in ("estado", "historial", "exportar"):
        s = sub.add_parser(nombre)
        s.add_argument("--raiz", default=".")
        if nombre == "historial":
            s.add_argument("-n", type=int, default=20)
            s.add_argument("--feature")
        if nombre == "exportar":
            s.add_argument("--a", required=True, help="carpeta donde escribir el backlog y los archivos")
    ps = sub.add_parser("subir", help="lleva a Firestore lo que esta maquina tiene en harness/ de un proyecto "
                                      "que ya vive alla, sin perder nada, y lo borra de aqui")
    ps.add_argument("--raiz", default=".")
    ps.add_argument("--proyecto", help="nombre en Firestore; por defecto el del marcador o el `project` del backlog")
    ps.add_argument("--firebase", help="por defecto el del marcador, HARNESS_FIREBASE o calpil")
    pc = sub.add_parser("copia", help="copia exacta y legible de harness-flow (todos los proyectos o uno)")
    pc.add_argument("--firebase", required=True)
    pc.add_argument("--base", default=almacen.BASE_POR_DEFECTO)
    pc.add_argument("--a", help="carpeta destino (por defecto ~/.harness-flow/copias/firestore-<fecha>)")
    pc.add_argument("--proyecto", help="solo este proyecto")
    pc.add_argument("--en-firestore", action="store_true",
                    help="la copia va a otra coleccion de la misma base, no a una carpeta")
    pc.add_argument("--coleccion", help="con --en-firestore: nombre (por defecto harness-flow-copia-<fecha>)")
    pp = sub.add_parser("proyectos", help="los proyectos que hay en Firestore")
    pp.add_argument("--firebase", required=True)
    pp.add_argument("--base", default=almacen.BASE_POR_DEFECTO)
    a = ap.parse_args()

    try:
        if a.cmd == "migrar":
            res = migrar(Path(a.raiz), a.firebase, a.proyecto, a.base, a.yes, a.por, a.reemplazar)
            if res.get("pedido"):
                print(f"Se subiria {res['raiz']} como harness-flow/{res['proyecto']} en {res['firebase']}: "
                      f"{res['features']} features y {res['archivos']} archivos ({_tam(res['bytes'])}).",
                      file=sys.stderr)
                sys.exit("[!!] migrar el estado de un proyecto lo decide el USUARIO. Con su SI, repite con "
                         "--yes --por <su nombre>.")
            print(f"[ok] {res['proyecto']}: {res['features']} features y {res['archivos']} archivos "
                  f"({_tam(res['bytes'])}) en firestore://{res['firebase']}/harness-flow/{res['proyecto']}, "
                  "verificados byte a byte")
            print(f"[ok] marcador: {res['marcador']}")
            print(f"[ok] {res['movidos']} entradas de harness/ movidas a {res['respaldo']}")
            if res["git"]:
                print("[i]  La carpeta es un repo git: el cambio (harness/ quitado, marcador agregado) queda "
                      "sin commit para que lo revises. Commitealo: los worktrees y los clones encuentran el "
                      "proyecto por el marcador.")
        elif a.cmd == "estado":
            e = _estado_de_raiz(Path(a.raiz))
            d = e._exigir()
            data = e.leer_backlog()
            por_estado: dict[str, int] = {}
            for f in data.get("features") or []:
                por_estado[str(f.get("status"))] = por_estado.get(str(f.get("status")), 0) + 1
            print(f"{e}")
            print(f"  version {d.get('version')} · ultimo cambio {d.get('actualizado_at')} por {d.get('actualizado_por')}")
            print(f"  features: {len(data.get('features') or [])} ("
                  + ", ".join(f"{k} {v}" for k, v in sorted(por_estado.items())) + ")")
            print(f"  archivos: {len(e.listado(fresco=True))}")
        elif a.cmd == "historial":
            e = _estado_de_raiz(Path(a.raiz))
            for h in e.historial(500 if a.feature else a.n):
                cambios = [c for c in h.get("cambios") or []
                           if not a.feature or (c.get("tipo") == "feature" and str(c.get("clave")) == str(a.feature))]
                if not cambios:
                    continue
                print(f"{h.get('at')}  {h.get('por')}  v{h.get('version')}  {h.get('comando', '')[:90]}")
                for c in cambios:
                    campos = ", ".join((c.get("campos") or {}).keys())
                    marca = " (borrada)" if c.get("borrada") or c.get("borrado") else " (nueva)" if c.get("creada") or c.get("creado") else ""
                    print(f"    {c.get('tipo')} {c.get('clave')}{marca}{': ' + campos if campos else ''}")
        elif a.cmd == "exportar":
            e = _estado_de_raiz(Path(a.raiz))
            backlog, archivos = e.exportar()
            destino = Path(a.a) / "harness"
            destino.mkdir(parents=True, exist_ok=True)
            (destino / almacen.BACKLOG).write_text(json.dumps(backlog, ensure_ascii=False, indent=2) + "\n",
                                                   encoding="utf-8")
            for rel, crudo in archivos.items():
                (destino / rel).parent.mkdir(parents=True, exist_ok=True)
                (destino / rel).write_bytes(crudo)
            print(f"[ok] {len(backlog.get('features') or [])} features y {len(archivos)} archivos en {destino}")
        elif a.cmd == "subir":
            raiz = Path(a.raiz).resolve()
            m = almacen.leer_marcador(raiz)
            if m:
                estado = almacen.estado_de(m)
            else:
                backlog, _ = almacen.leer_local(raiz)
                nombre = a.proyecto or (backlog or {}).get("project") or raiz.name
                estado = almacen.EstadoProyecto(nombre, a.firebase or almacen.firebase_por_defecto())
                if not estado.existe():
                    sys.exit(f"[!!] '{nombre}' no existe en Firestore ({estado}): no hay donde fusionar. Si es un "
                             "proyecto nuevo alla, usa: estado_remoto.py migrar")
            if not almacen.hay_restos(raiz):
                print(f"[i]  {raiz / 'harness'} no tiene nada que subir")
                return
            res = almacen.subir_local(raiz, estado)
            if res is None:
                sys.exit("[!!] otro proceso esta subiendo esta carpeta ahora (harness/.subiendo): espera y repite")
            print("\n".join(almacen.lineas_resumen(res, estado, raiz)))
        elif a.cmd == "copia" and a.en_firestore:
            coleccion = a.coleccion or f"{almacen.COLECCION}-copia-{datetime.now(timezone.utc).strftime('%Y%m%d')}"
            res = copia_en_firestore(a.firebase, coleccion, a.base)
            for pid, n in sorted(res["por_proyecto"].items()):
                print(f"[ok] {pid:20} {n:5} documentos")
            print(f"[ok] {res['documentos']} documentos copiados a {coleccion} en {a.firebase} y verificados uno a uno")
        elif a.cmd == "copia":
            sello = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
            destino = Path(a.a) if a.a else Path.home() / ".harness-flow" / "copias" / f"firestore-{sello}"
            m = copia(a.firebase, destino, a.proyecto, a.base)
            for nombre, info in m["proyectos"].items():
                print(f"[ok] {nombre:20} {info['features']:4} features  {info['archivos']:4} archivos  "
                      f"{info['documentos']:5} documentos")
            total = sum(i["documentos"] for i in m["proyectos"].values())
            print(f"[ok] copia en {destino}: {total} documentos en documentos.jsonl, y cada proyecto legible en "
                  "<proyecto>/harness/ (manifiesto.json con los sha256)")
        elif a.cmd == "proyectos":
            docs = almacen.crear_docs(a.firebase, a.base)
            for pid, d in sorted(docs.listar(almacen.COLECCION, ["proyecto", "version", "actualizado_at"]).items()):
                print(f"{d.get('proyecto', pid):30} v{d.get('version')}  {d.get('actualizado_at')}")
    except almacen.ErrorAlmacen as exc:
        sys.exit(f"[!!] {exc}")


if __name__ == "__main__":
    main()
