#!/usr/bin/env python3
"""El estado del arnes en Firestore: todo lo que vivia en `harness/`.

Un proyecto con el marcador `harness/proyecto.toml` no guarda su estado en la
carpeta de desarrollo. El backlog, la configuracion (grafos, feature-map,
guardrails, atlassian, arquitectura-base), los registros, el outbox, las
mediciones archivadas, la bitacora y las notas de progreso viven en Firestore,
agrupados por el nombre del proyecto:

    harness-flow/{proyecto}                    version, backlog sin features, quien y cuando
    harness-flow/{proyecto}/features/{id}      una ficha por feature, con su revision
    harness-flow/{proyecto}/archivos/{ruta}    cada archivo de harness/ (json, jsonl, md...)
    harness-flow/{proyecto}/trozos/{clave~n}   lo que pasa de ~900 KB, comprimido y partido
    harness-flow/{proyecto}/historial/{...}    cada escritura: quien, cuando, comando y que cambio

Decisiones del usuario (2026-12-10):
- Todo lo de `harness/` va a Firestore, JSON y markdown. En la carpeta queda solo
  el marcador, que viaja con git: los worktrees y los clones lo encuentran solos.
- Sin red o sin sesion de gcloud, los gates fallan con un mensaje claro. No hay
  cache que responda por Firestore: un gate que no puede medir no devuelve verde.
- Cada escritura deja historial.

Sin marcador nada cambia: el estado sigue en `harness/` como antes. Asi conviven
los proyectos migrados con los que no, y los tests siguen usando archivos.

El resto del arnes no sabe donde vive el estado. `comun.paths()` entrega, para un
proyecto con marcador, rutas `RutaRemota` que se comportan como `pathlib.Path`
para lo que el arnes usa (leer, escribir, agregar, listar, mover, borrar), y
`comun.load_backlog` / `save_backlog` pasan por `EstadoProyecto`.

Concurrencia: cada feature tiene su revision. `guardar_backlog` escribe solo lo
que cambio, en una transaccion, y exige que cada feature que cambia siga en la
revision que tenia cuando este proceso la leyo. Si otro proceso la cambio en el
medio, no se escribe nada y el comando falla diciendo quien y cuando
(`ErrorConflicto`). Antes, con un archivo, el ultimo en escribir ganaba.
"""
from __future__ import annotations

import base64
import copy
import fnmatch
import getpass
import gzip
import hashlib
import io
import json
import os
import re
import socket
import sys
import time
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import Any, Callable
from urllib.parse import quote

MARCADOR = "proyecto.toml"
COLECCION = "harness-flow"
BASE_POR_DEFECTO = "(default)"
BACKLOG = "feature_list.json"
# Un documento de Firestore admite 1 MiB. Lo que pase de esto se guarda comprimido
# y partido en documentos `trozos`.
TOPE = 900_000
TOPE_HISTORIAL = 2_000          # caracteres de un valor antes/despues en el historial
ESPERA = 30.0                   # segundos por llamada: sin red se falla, no se cuelga
ENV_FALSO = "HARNESS_FIRESTORE_FALSO"


class ErrorAlmacen(SystemExit):
    """Firestore no responde, falta acceso o el proyecto no existe. El mensaje dice que hacer.

    Es una salida del programa, no una excepcion comun: un `except Exception` del
    camino no la traga (un gate que no pudo leer el estado no sigue como si nada),
    y si nadie la atrapa el script termina con exit 1 y el mensaje, sin Traceback.
    """

    def __init__(self, mensaje: str):
        super().__init__(f"[!!] {mensaje}")
        self.mensaje = mensaje

    def __str__(self) -> str:
        return self.mensaje


class ErrorConflicto(ErrorAlmacen):
    """Otro proceso cambio lo mismo mientras este corria. No se escribio nada."""


# --- el marcador -----------------------------------------------------------

def ruta_marcador(raiz: Path) -> Path:
    return Path(raiz) / "harness" / MARCADOR


def leer_marcador(raiz: Path) -> dict | None:
    """{proyecto, firebase, base, ruta} del marcador de `raiz`; None si no tiene."""
    ruta = ruta_marcador(raiz)
    if not ruta.is_file():
        return None
    import tomllib
    try:
        datos = tomllib.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ErrorAlmacen(f"{ruta} no se puede leer: {exc}") from exc
    proyecto, firebase = datos.get("proyecto"), datos.get("firebase")
    base = datos.get("base", BASE_POR_DEFECTO)
    for nombre, valor in (("proyecto", proyecto), ("firebase", firebase), ("base", base)):
        if not isinstance(valor, str) or not valor.strip():
            raise ErrorAlmacen(f"{ruta}: falta `{nombre} = \"...\"`")
    if "/" in proyecto or proyecto in (".", "..") or re.fullmatch(r"__.*__", proyecto):
        raise ErrorAlmacen(f"{ruta}: `proyecto = {proyecto!r}` no sirve como nombre de documento")
    return {"proyecto": proyecto.strip(), "firebase": firebase.strip(), "base": base.strip(), "ruta": ruta}


def escribir_marcador(raiz: Path, proyecto: str, firebase: str, base: str = BASE_POR_DEFECTO) -> Path:
    ruta = ruta_marcador(raiz)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    texto = ("# harness-flow: el estado de este proyecto vive en Firestore, no en esta carpeta.\n"
             "# Backlog, configuracion, bitacora y registros: harness-flow/<proyecto> en la base de abajo.\n"
             f"proyecto = {json.dumps(proyecto)}\n"
             f"firebase = {json.dumps(firebase)}\n")
    if base != BASE_POR_DEFECTO:
        texto += f"base = {json.dumps(base)}\n"
    ruta.write_text(texto, encoding="utf-8")
    return ruta


# --- documentos: el puerto y sus dos adaptadores ---------------------------
#
# Una ruta de documento es un texto "harness-flow/ADR/features/12". El puerto
# tiene lo minimo que el estado necesita: leer, listar y una transaccion donde
# primero se lee y despues se escribe.

class Docs:
    def leer(self, ruta: str, campos: list[str] | None = None) -> dict | None:
        raise NotImplementedError

    def listar(self, coleccion: str, campos: list[str] | None = None) -> dict[str, dict]:
        raise NotImplementedError

    def transaccion(self, fn: Callable[["Tx"], Any]) -> Any:
        raise NotImplementedError

    def lote(self, escrituras: list[tuple[str, dict | None]]) -> None:
        """Escrituras sin control de version, en tandas. Solo para crear un proyecto o migrarlo."""
        raise NotImplementedError


class Tx:
    def leer(self, ruta: str) -> dict | None:
        raise NotImplementedError

    def escribir(self, ruta: str, datos: dict) -> None:
        raise NotImplementedError

    def borrar(self, ruta: str) -> None:
        raise NotImplementedError


def _mensaje_acceso(firebase: str, exc: Exception) -> str:
    return (f"sin acceso a Firestore (proyecto de Firebase '{firebase}'): {type(exc).__name__}: {exc}\n"
            "     El estado de este proyecto vive en Firestore y sin el ningun gate lee ni escribe.\n"
            "     Si la sesion vencio: gcloud auth application-default login\n"
            "     Si falta la libreria: entorno.py --instalar-deps")


class DocsFirestore(Docs):
    """Firestore de verdad, con las credenciales por defecto de la maquina (gcloud ADC)."""

    def __init__(self, firebase: str, base: str = BASE_POR_DEFECTO):
        self.firebase, self.base = firebase, base
        try:
            from google.cloud import firestore
        except ImportError as exc:
            raise ErrorAlmacen(_mensaje_acceso(firebase, exc)) from exc
        self._fs = firestore
        try:
            # Las credenciales se refrescan aqui: una sesion vencida falla al instante. Sin esto
            # el cliente reintenta la llamada durante minutos antes de rendirse.
            import google.auth
            import google.auth.transport.requests
            from google.api_core.retry import Retry
            cred, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/datastore"])
            cred.refresh(google.auth.transport.requests.Request())
            self.db = firestore.Client(project=firebase, database=base, credentials=cred)
            self._retry = Retry(timeout=ESPERA)
        except Exception as exc:  # credenciales ausentes o vencidas
            raise ErrorAlmacen(_mensaje_acceso(firebase, exc)) from exc

    def _llamar(self, fn):
        try:
            return fn()
        except ErrorAlmacen:
            raise
        except Exception as exc:
            # Solo lo que viene del cliente de Google es un problema de acceso. Un error del
            # propio arnes (FileExistsError de open("x"), un ValueError) sale tal cual.
            if not type(exc).__module__.startswith(("google", "grpc")):
                raise
            nombre = type(exc).__name__
            if nombre in ("NotFound",) and "database" in str(exc).lower():
                raise ErrorAlmacen(f"la base Firestore '{self.base}' no existe en el proyecto '{self.firebase}'. "
                                   "Creala en la consola de Firebase (Firestore Database) y vuelve a intentar.") from exc
            raise ErrorAlmacen(_mensaje_acceso(self.firebase, exc)) from exc

    def leer(self, ruta, campos=None):
        def f():
            snap = self.db.document(ruta).get(field_paths=campos, retry=self._retry, timeout=ESPERA)
            return snap.to_dict() if snap.exists else None
        return self._llamar(f)

    def listar(self, coleccion, campos=None):
        def f():
            consulta = self.db.collection(coleccion)
            if campos:
                consulta = consulta.select(campos)
            return {d.id: (d.to_dict() or {}) for d in consulta.stream(retry=self._retry, timeout=ESPERA)}
        return self._llamar(f)

    def transaccion(self, fn):
        db, fs, retry = self.db, self._fs, self._retry

        class _Abortar(Exception):
            """Lleva un ErrorAlmacen (SystemExit) a traves de @transactional, que solo
            libera la transaccion ante un Exception: sin liberar, Firestore deja
            bloqueados los documentos leidos hasta que la transaccion vence."""

            def __init__(self, error):
                super().__init__(str(error))
                self.error = error

        class _Tx(Tx):
            def __init__(self, t):
                self.t = t

            def leer(self, ruta):
                snap = db.document(ruta).get(transaction=self.t, retry=retry, timeout=ESPERA)
                return snap.to_dict() if snap.exists else None

            def escribir(self, ruta, datos):
                self.t.set(db.document(ruta), datos)

            def borrar(self, ruta):
                self.t.delete(db.document(ruta))

        @fs.transactional
        def correr(t):
            try:
                return fn(_Tx(t))
            except ErrorAlmacen as exc:
                raise _Abortar(exc) from exc

        try:
            return self._llamar(lambda: correr(db.transaction()))
        except _Abortar as a:
            raise a.error from None

    def lote(self, escrituras):
        def f():
            for tanda in tandas(escrituras):
                b = self.db.batch()
                for ruta, datos in tanda:
                    if datos is None:
                        b.delete(self.db.document(ruta))
                    else:
                        b.set(self.db.document(ruta), datos)
                b.commit(retry=self._retry, timeout=ESPERA * 4)
        self._llamar(f)


class DocsArchivoFalso(Docs):
    """Firestore de mentira en un archivo JSON: para los tests y entre procesos.

    `HARNESS_FIRESTORE_FALSO=<ruta>` lo activa. `HARNESS_FIRESTORE_FALSO=sin-acceso`
    simula una sesion vencida: cada llamada falla como lo haria Firestore.
    """

    def __init__(self, ruta: str, firebase: str = "falso"):
        self.firebase = firebase
        self.sin_acceso = ruta == "sin-acceso"
        self.ruta = Path(ruta) if not self.sin_acceso else None

    def _fallar(self):
        if self.sin_acceso:
            raise ErrorAlmacen(_mensaje_acceso(self.firebase, RuntimeError("Reauthentication failed (simulado)")))

    def _cargar(self) -> dict:
        try:
            return json.loads(self.ruta.read_text(encoding="utf-8"), object_hook=_de_json)
        except FileNotFoundError:
            return {}

    def _guardar(self, docs: dict) -> None:
        tmp = self.ruta.with_name(f".{self.ruta.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(docs, default=_a_json, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.ruta)

    def _con_candado(self, fn):
        import fcntl
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with open(f"{self.ruta}.lock", "w") as candado:
            fcntl.flock(candado, fcntl.LOCK_EX)
            try:
                return fn()
            finally:
                fcntl.flock(candado, fcntl.LOCK_UN)

    @staticmethod
    def _proyectar(datos: dict, campos):
        return {k: v for k, v in datos.items() if k in campos} if campos else datos

    def leer(self, ruta, campos=None):
        self._fallar()
        d = self._con_candado(self._cargar).get(ruta)
        return copy.deepcopy(self._proyectar(d, campos)) if d is not None else None

    def listar(self, coleccion, campos=None):
        self._fallar()
        pref = coleccion.rstrip("/") + "/"
        docs = self._con_candado(self._cargar)
        return {r[len(pref):]: copy.deepcopy(self._proyectar(d, campos)) for r, d in docs.items()
                if r.startswith(pref) and "/" not in r[len(pref):]}

    def transaccion(self, fn):
        self._fallar()

        def correr():
            docs = self._cargar()
            pendientes: dict[str, dict | None] = {}

            class _Tx(Tx):
                def leer(self, ruta):
                    return copy.deepcopy(docs.get(ruta))

                def escribir(self, ruta, datos):
                    pendientes[ruta] = copy.deepcopy(datos)

                def borrar(self, ruta):
                    pendientes[ruta] = None

            res = fn(_Tx())
            for ruta, datos in pendientes.items():
                if datos is None:
                    docs.pop(ruta, None)
                else:
                    docs[ruta] = datos
            self._guardar(docs)
            return res
        return self._con_candado(correr)

    def lote(self, escrituras):
        self._fallar()

        def correr():
            docs = self._cargar()
            for ruta, datos in escrituras:
                if datos is None:
                    docs.pop(ruta, None)
                else:
                    docs[ruta] = copy.deepcopy(datos)
            self._guardar(docs)
        self._con_candado(correr)


def _a_json(v):
    if isinstance(v, (bytes, bytearray)):
        return {"__bytes__": base64.b64encode(bytes(v)).decode()}
    raise TypeError(type(v).__name__)


def _de_json(d):
    return base64.b64decode(d["__bytes__"]) if set(d) == {"__bytes__"} else d


# Firestore admite 500 escrituras y 10 MiB por pedido. Con trozos de ~900 KB el tope
# que manda es el de bytes: una tanda se corta en lo que llegue primero.
MAX_ESCRITURAS = 400
MAX_BYTES_TANDA = 8 * 1024 * 1024


def _peso(datos: dict | None) -> int:
    if datos is None:
        return 64
    total = 0
    for k, v in datos.items():
        total += len(k) + (len(v) if isinstance(v, (bytes, bytearray, str)) else 16)
    return total + 64


def tandas(escrituras: list[tuple[str, dict | None]]):
    """Parte las escrituras en tandas que Firestore acepta."""
    tanda, peso = [], 0
    for ruta, datos in escrituras:
        p = _peso(datos) + len(ruta)
        if tanda and (len(tanda) >= MAX_ESCRITURAS or peso + p > MAX_BYTES_TANDA):
            yield tanda
            tanda, peso = [], 0
        tanda.append((ruta, datos))
        peso += p
    if tanda:
        yield tanda


def crear_docs(firebase: str, base: str = BASE_POR_DEFECTO) -> Docs:
    falso = os.environ.get(ENV_FALSO)
    if falso:
        return DocsArchivoFalso(falso, firebase)
    return DocsFirestore(firebase, base)


# --- utilidades --------------------------------------------------------------

def _ahora() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _id_doc(texto: str) -> str:
    """Un id de documento valido para cualquier clave: sin '/', sin '.' ni '..' ni __x__."""
    t = quote(str(texto), safe="-_.~ #+=,;@()[]{}!$&'")
    if t in (".", "..") or re.fullmatch(r"__.*__", t):
        t = "%" + t
    return t or "%vacio"


def _json(v) -> str:
    return json.dumps(v, ensure_ascii=False, separators=(",", ":"))


def _quien() -> str:
    for k in ("HARNESS_POR", "GIT_AUTHOR_NAME"):
        if os.environ.get(k):
            return os.environ[k]
    try:
        import subprocess
        r = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True, timeout=5)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except (OSError, ValueError):
        pass
    return getpass.getuser()


def _comando() -> str:
    partes = [Path(sys.argv[0]).name if sys.argv and sys.argv[0] else "python", *sys.argv[1:]]
    return " ".join(partes)[:500]


def _recortar(texto: str | None) -> str | None:
    if texto is None or len(texto) <= TOPE_HISTORIAL:
        return texto
    return f"<{len(texto.encode('utf-8'))} bytes, sha256 {hashlib.sha256(texto.encode('utf-8')).hexdigest()[:16]}>"


# --- el estado de un proyecto --------------------------------------------------

class EstadoProyecto:
    """Todo lo que vivia en `harness/`, para un proyecto, en Firestore."""

    def __init__(self, proyecto: str, firebase: str, base: str = BASE_POR_DEFECTO, docs: Docs | None = None):
        self.proyecto, self.firebase, self.base = proyecto, firebase, base
        self._docs = docs
        self.raiz = f"{COLECCION}/{_id_doc(proyecto)}"
        # Cada backlog que entrega `leer_backlog` lleva su base (revision de cada
        # feature cuando se leyo). Se guarda junto al objeto: guardar una copia
        # vieja compara contra SU base, no contra la ultima lectura.
        self._bases: dict[int, tuple[dict, dict]] = {}
        self._cache_backlog: tuple[int, dict, dict] | None = None
        self._cache_listado: tuple[float, dict[str, dict]] | None = None
        self._cache_contenido: dict[str, tuple[int, bytes]] = {}

    # -- acceso -----------------------------------------------------------
    @property
    def docs(self) -> Docs:
        if self._docs is None:
            self._docs = crear_docs(self.firebase, self.base)
        return self._docs

    def __str__(self) -> str:
        return f"firestore://{self.firebase}/{COLECCION}/{self.proyecto}"

    def _r(self, *partes: str) -> str:
        return "/".join([self.raiz, *partes])

    def doc_proyecto(self) -> dict | None:
        return self.docs.leer(self.raiz)

    def existe(self) -> bool:
        return self.doc_proyecto() is not None

    def _exigir(self) -> dict:
        d = self.doc_proyecto()
        if d is None:
            raise ErrorAlmacen(f"el proyecto '{self.proyecto}' no existe en Firestore ({self}). "
                               "Migralo (estado_remoto.py migrar) o crealo (init.py --project <nombre>).")
        return d

    # -- contenido grande ----------------------------------------------------
    def _empacar(self, clave: str, crudo: bytes, campo_texto: str, es_texto: bool) -> tuple[dict, list]:
        """(campos del documento, documentos de trozos) para `crudo`."""
        sha = hashlib.sha256(crudo).hexdigest()
        if es_texto and len(crudo) <= TOPE:
            return {campo_texto: crudo.decode("utf-8"), "trozos": 0, "sha256": sha, "bytes": len(crudo)}, []
        if not es_texto and len(crudo) <= TOPE:
            return {"binario": crudo, "trozos": 0, "sha256": sha, "bytes": len(crudo)}, []
        comprimido = gzip.compress(crudo, mtime=0)
        partes = [comprimido[i:i + TOPE] for i in range(0, len(comprimido), TOPE)] or [b""]
        trozos = [(self._r("trozos", f"{_id_doc(clave)}~{i:04d}"), {"datos": parte, "clave": clave, "n": i})
                  for i, parte in enumerate(partes)]
        return {"comprimido": True, "trozos": len(partes), "sha256": sha, "bytes": len(crudo)}, trozos

    def _desempacar(self, clave: str, d: dict, campo_texto: str) -> bytes:
        if d.get(campo_texto) is not None:
            return d[campo_texto].encode("utf-8")
        if d.get("binario") is not None:
            return bytes(d["binario"])
        n = int(d.get("trozos") or 0)
        partes = []
        for i in range(n):
            t = self.docs.leer(self._r("trozos", f"{_id_doc(clave)}~{i:04d}"))
            if t is None:
                raise ErrorAlmacen(f"falta el trozo {i} de {clave} en {self}: el documento esta incompleto")
            partes.append(bytes(t["datos"]))
        crudo = gzip.decompress(b"".join(partes)) if d.get("comprimido") else b"".join(partes)
        if d.get("sha256") and hashlib.sha256(crudo).hexdigest() != d["sha256"]:
            raise ErrorAlmacen(f"{clave} en {self} no coincide con su sha256: el contenido esta corrupto")
        return crudo

    def _trozos_viejos(self, clave: str, antes: int, ahora: int) -> list[str]:
        return [self._r("trozos", f"{_id_doc(clave)}~{i:04d}") for i in range(ahora, antes)]

    # -- el backlog -----------------------------------------------------------
    def leer_backlog(self) -> dict:
        proy = self._exigir()
        version = int(proy.get("version_backlog") or proy.get("version") or 0)
        if self._cache_backlog and self._cache_backlog[0] == version:
            _, datos, base = self._cache_backlog
            data, base = copy.deepcopy(datos), copy.deepcopy(base)
        else:
            meta = json.loads(proy.get("meta_json") or "{}")
            feats = self.docs.listar(self._r("features"))
            orden = sorted(feats.items(), key=lambda kv: (int(kv[1].get("orden") or 0), str(kv[1].get("id"))))
            features, base_feats = [], {}
            for doc_id, d in orden:
                crudo = self._desempacar(f"feature-{d.get('id')}", d, "datos_json")
                texto = crudo.decode("utf-8")
                features.append(json.loads(texto))
                base_feats[str(d.get("id"))] = {"rev": int(d.get("rev") or 0), "json": texto,
                                                "orden": int(d.get("orden") or 0), "trozos": int(d.get("trozos") or 0)}
            data = {}
            for k, v in meta.items():
                data[k] = features if k == "features" else v
            data.setdefault("features", features)
            base = {"version": version, "meta_rev": int(proy.get("meta_rev") or 0),
                    "meta_json": proy.get("meta_json") or "{}", "features": base_feats}
            self._cache_backlog = (version, copy.deepcopy(data), copy.deepcopy(base))
        self._bases[id(data)] = (data, base)
        return data

    def _base_de(self, data: dict) -> dict | None:
        par = self._bases.get(id(data))
        return par[1] if par and par[0] is data else None

    def guardar_backlog(self, data: dict) -> int:
        """Escribe lo que cambio frente a lo que este `data` leyo. Devuelve la version nueva."""
        base = self._base_de(data)
        if base is None:
            # Un backlog armado a mano (no salio de leer_backlog): se compara contra lo
            # ultimo leido. Sin ninguna lectura, contra lo que hay ahora en Firestore.
            if self._cache_backlog is None:
                self.leer_backlog()
            base = copy.deepcopy(self._cache_backlog[2])
        meta = {k: (None if k == "features" else v) for k, v in data.items()}
        meta_json = _json(meta)
        nuevos: dict[str, tuple[int, dict, str]] = {}
        for i, f in enumerate(data.get("features") or []):
            fid = str(f.get("id"))
            if fid in nuevos:
                raise ErrorAlmacen(f"el backlog tiene dos features con id {fid}")
            nuevos[fid] = (i, f, _json(f))
        cambian = [fid for fid, (i, f, j) in nuevos.items()
                   if fid not in base["features"] or base["features"][fid]["json"] != j
                   or base["features"][fid]["orden"] != i]
        borradas = [fid for fid in base["features"] if fid not in nuevos]
        meta_cambia = meta_json != base["meta_json"]
        if not (cambian or borradas or meta_cambia):
            return base["version"]
        quien, cuando, comando = _quien(), _ahora(), _comando()

        def tx_fn(tx: Tx):
            proy = tx.leer(self.raiz)
            if proy is None:
                raise ErrorAlmacen(f"el proyecto '{self.proyecto}' ya no existe en Firestore ({self})")
            conflictos = []
            if meta_cambia and int(proy.get("meta_rev") or 0) != base["meta_rev"]:
                conflictos.append(f"la configuracion del backlog (rules, project) cambio: "
                                  f"{proy.get('actualizado_por', '?')} {proy.get('actualizado_at', '')}")
            actuales = {}
            for fid in cambian + borradas:
                actual = tx.leer(self._r("features", _id_doc(fid)))
                actuales[fid] = actual
                rev_actual = int(actual.get("rev") or 0) if actual else None
                rev_base = base["features"][fid]["rev"] if fid in base["features"] else None
                if rev_actual != rev_base:
                    que = ("otro proceso la creo" if rev_base is None
                           else "otro proceso la borro" if actual is None else "otro proceso la cambio")
                    por = f" ({actual.get('actualizado_por', '?')}, {actual.get('actualizado_at', '')})" if actual else ""
                    conflictos.append(f"feature #{fid}: {que}{por}")
            if conflictos:
                raise ErrorConflicto(
                    "no se escribio nada: mientras corria este comando, otro proceso cambio el mismo estado en "
                    f"Firestore ({self}):\n     - " + "\n     - ".join(conflictos)
                    + "\n     Vuelve a correr el comando: leera lo vigente.")
            version = int(proy.get("version") or 0) + 1
            version_backlog = int(proy.get("version_backlog") or proy.get("version") or 0) + 1
            revs = {}
            cambios = []
            for fid in cambian:
                i, f, j = nuevos[fid]
                actual = actuales.get(fid)
                rev = (int(actual.get("rev") or 0) if actual else 0) + 1
                campos, trozos = self._empacar(f"feature-{fid}", j.encode("utf-8"), "datos_json", True)
                doc = {"id": fid, "nombre": str(f.get("name") or ""), "estado": str(f.get("status") or ""),
                       "tipo": str(f.get("kind") or "feature"), "orden": i, "rev": rev,
                       "actualizado_at": cuando, "actualizado_por": quien, **campos}
                tx.escribir(self._r("features", _id_doc(fid)), doc)
                for ruta, t in trozos:
                    tx.escribir(ruta, t)
                antes = int(actual.get("trozos") or 0) if actual else 0
                for ruta in self._trozos_viejos(f"feature-{fid}", antes, len(trozos)):
                    tx.borrar(ruta)
                revs[fid] = (rev, j, i, len(trozos))
                previo = json.loads(base["features"][fid]["json"]) if fid in base["features"] else None
                cambios.append(_diff("feature", fid, previo, f))
            for fid in borradas:
                actual = actuales.get(fid) or {}
                tx.borrar(self._r("features", _id_doc(fid)))
                for ruta in self._trozos_viejos(f"feature-{fid}", int(actual.get("trozos") or 0), 0):
                    tx.borrar(ruta)
                cambios.append({"tipo": "feature", "clave": fid, "borrada": True})
            meta_rev = int(proy.get("meta_rev") or 0) + (1 if meta_cambia else 0)
            if meta_cambia:
                cambios.append(_diff("backlog", "config", json.loads(base["meta_json"]), meta))
            nuevo_proy = dict(proy)
            nuevo_proy.update({"version": version, "version_backlog": version_backlog, "meta_rev": meta_rev,
                               "meta_json": meta_json, "actualizado_at": cuando, "actualizado_por": quien})
            tx.escribir(self.raiz, nuevo_proy)
            self._historial(tx, version, quien, cuando, comando, cambios)
            return version_backlog, meta_rev, revs

        version, meta_rev, revs = self.docs.transaccion(tx_fn)
        # La base de este objeto pasa a ser lo que se escribio: guardarlo otra vez no choca consigo mismo.
        for fid in borradas:
            base["features"].pop(fid, None)
        for fid, (rev, j, i, n) in revs.items():
            base["features"][fid] = {"rev": rev, "json": j, "orden": i, "trozos": n}
        base.update({"version": version, "meta_rev": meta_rev, "meta_json": meta_json})
        self._bases[id(data)] = (data, base)
        self._cache_backlog = (version, copy.deepcopy(data), copy.deepcopy(base))
        return version

    def _historial(self, tx: Tx, version: int, quien: str, cuando: str, comando: str, cambios: list) -> None:
        doc_id = f"{cuando.replace(':', '').replace('-', '')}-{version:08d}-{os.getpid()}-{int(time.time()*1000)%100000}"
        try:
            host = socket.gethostname()
        except OSError:
            host = ""
        entrada = {"at": cuando, "por": quien, "host": host, "comando": comando, "version": version,
                   "cambios": cambios[:200]}
        if len(_json(entrada).encode("utf-8")) > TOPE:
            entrada["cambios"] = [{k: v for k, v in c.items() if k != "campos"} | {"recortado": True}
                                  for c in cambios[:200]]
        tx.escribir(self._r("historial", doc_id), entrada)

    # -- archivos ------------------------------------------------------------------
    def listado(self, fresco: bool = False) -> dict[str, dict]:
        """{ruta: {rev, bytes, actualizado_at}} de cada archivo. Se refresca cada pocos segundos."""
        if (not fresco and self._cache_listado is not None
                and time.monotonic() - self._cache_listado[0] < 3.0):
            return self._cache_listado[1]
        docs = self.docs.listar(self._r("archivos"), ["ruta", "rev", "bytes", "actualizado_at"])
        listado = {d["ruta"]: d for d in docs.values() if d.get("ruta")}
        self._cache_listado = (time.monotonic(), listado)
        return listado

    def _olvidar_listado(self) -> None:
        self._cache_listado = None

    def existe_archivo(self, rel: str) -> bool:
        return rel in self.listado()

    def es_carpeta(self, rel: str) -> bool:
        if rel in ("", "."):
            return True
        pref = rel.rstrip("/") + "/"
        return any(r.startswith(pref) for r in self.listado())

    def leer_archivo(self, rel: str) -> bytes | None:
        d = self.docs.leer(self._r("archivos", _id_doc(rel)))
        if d is None:
            return None
        rev = int(d.get("rev") or 0)
        cache = self._cache_contenido.get(rel)
        if cache and cache[0] == rev:
            return cache[1]
        crudo = self._desempacar(f"archivo-{rel}", d, "contenido")
        self._cache_contenido[rel] = (rev, crudo)
        return crudo

    def escribir_archivo(self, rel: str, crudo: bytes, agregar: bool = False, solo_si_no_existe: bool = False) -> None:
        quien, cuando, comando = _quien(), _ahora(), _comando()
        es_texto = _parece_texto(rel, crudo)

        def tx_fn(tx: Tx):
            ruta = self._r("archivos", _id_doc(rel))
            actual = tx.leer(ruta)
            proy = tx.leer(self.raiz)            # Firestore: todas las lecturas antes de la primera escritura
            if proy is None:
                raise ErrorAlmacen(f"el proyecto '{self.proyecto}' no existe en Firestore ({self})")
            if solo_si_no_existe and actual is not None:
                raise FileExistsError(rel)
            previo = b""
            if agregar and actual is not None:
                previo = self._desempacar(f"archivo-{rel}", actual, "contenido")
            final = previo + crudo if agregar else crudo
            campos, trozos = self._empacar(f"archivo-{rel}", final, "contenido", es_texto)
            rev = (int(actual.get("rev") or 0) if actual else 0) + 1
            tx.escribir(ruta, {"ruta": rel, "rev": rev, "actualizado_at": cuando, "actualizado_por": quien,
                               **campos})
            for r, t in trozos:
                tx.escribir(r, t)
            antes = int(actual.get("trozos") or 0) if actual else 0
            for r in self._trozos_viejos(f"archivo-{rel}", antes, len(trozos)):
                tx.borrar(r)
            cambio = {"tipo": "archivo", "clave": rel, "bytes": len(final)}
            if agregar:
                cambio["agregado"] = _recortar(crudo.decode("utf-8", "replace"))
            elif actual is None:
                cambio["creado"] = True
            version = int(proy.get("version") or 0) + 1
            tx.escribir(self.raiz, dict(proy, version=version, actualizado_at=cuando, actualizado_por=quien))
            self._historial(tx, version, quien, cuando, comando, [cambio])
            return rev, final

        rev, final = self.docs.transaccion(tx_fn)
        self._cache_contenido[rel] = (rev, final)
        self._olvidar_listado()

    def borrar_archivo(self, rel: str) -> bool:
        quien, cuando, comando = _quien(), _ahora(), _comando()

        def tx_fn(tx: Tx):
            ruta = self._r("archivos", _id_doc(rel))
            actual = tx.leer(ruta)
            if actual is None:
                return False
            proy = tx.leer(self.raiz)
            tx.borrar(ruta)
            for r in self._trozos_viejos(f"archivo-{rel}", int(actual.get("trozos") or 0), 0):
                tx.borrar(r)
            if proy is not None:
                version = int(proy.get("version") or 0) + 1
                tx.escribir(self.raiz, dict(proy, version=version, actualizado_at=cuando, actualizado_por=quien))
                self._historial(tx, version, quien, cuando, comando,
                                [{"tipo": "archivo", "clave": rel, "borrado": True}])
            return True

        hecho = self.docs.transaccion(tx_fn)
        self._cache_contenido.pop(rel, None)
        self._olvidar_listado()
        return hecho

    def mover_archivo(self, origen: str, destino: str) -> None:
        crudo = self.leer_archivo(origen)
        if crudo is None:
            raise FileNotFoundError(origen)
        self.escribir_archivo(destino, crudo)
        self.borrar_archivo(origen)

    # -- crear y migrar -----------------------------------------------------------
    def crear(self, backlog: dict, archivos: dict[str, bytes], reemplazar: bool = False,
              git_remoto: str | None = None) -> None:
        """Sube un proyecto entero: el backlog y cada archivo. Sin control de version: el proyecto es nuevo."""
        if self.existe() and not reemplazar:
            raise ErrorAlmacen(f"el proyecto '{self.proyecto}' ya existe en Firestore ({self}): no se pisa")
        quien, cuando, comando = _quien(), _ahora(), _comando()
        escrituras: list[tuple[str, dict | None]] = []
        if reemplazar:
            for col in ("features", "archivos", "trozos"):
                escrituras += [(self._r(col, i), None) for i in self.docs.listar(self._r(col), ["rev"])]
        meta = {k: (None if k == "features" else v) for k, v in backlog.items()}
        for i, f in enumerate(backlog.get("features") or []):
            fid = str(f.get("id"))
            campos, trozos = self._empacar(f"feature-{fid}", _json(f).encode("utf-8"), "datos_json", True)
            escrituras.append((self._r("features", _id_doc(fid)),
                               {"id": fid, "nombre": str(f.get("name") or ""), "estado": str(f.get("status") or ""),
                                "tipo": str(f.get("kind") or "feature"), "orden": i, "rev": 1,
                                "actualizado_at": cuando, "actualizado_por": quien, **campos}))
            escrituras += trozos
        for rel, crudo in sorted(archivos.items()):
            campos, trozos = self._empacar(f"archivo-{rel}", crudo, "contenido", _parece_texto(rel, crudo))
            escrituras.append((self._r("archivos", _id_doc(rel)),
                               {"ruta": rel, "rev": 1, "actualizado_at": cuando, "actualizado_por": quien, **campos}))
            escrituras += trozos
        escrituras.append((self._r("historial", f"{cuando.replace(':', '').replace('-', '')}-00000001-alta"),
                           {"at": cuando, "por": quien, "comando": comando, "version": 1,
                            "cambios": [{"tipo": "proyecto", "clave": self.proyecto, "creado": True,
                                         "features": len(backlog.get("features") or []),
                                         "archivos": len(archivos)}]}))
        # El documento del proyecto va al final: hasta que existe, el proyecto no se da por creado.
        doc = {"proyecto": self.proyecto, "firebase": self.firebase, "version": 1,
               "version_backlog": 1, "meta_rev": 1, "meta_json": _json(meta), "creado_at": cuando,
               "creado_por": quien, "actualizado_at": cuando, "actualizado_por": quien}
        if git_remoto:
            doc["git_remoto"] = normalizar_remoto(git_remoto)
        escrituras.append((self.raiz, doc))
        self.docs.lote(escrituras)
        self._cache_backlog = None
        self._olvidar_listado()

    def anotar_git_commit(self, sha: str) -> None:
        """El commit de git cuyo harness/ ya esta contenido en Firestore: la base de la proxima fusion."""
        def tx_fn(tx: Tx):
            proy = tx.leer(self.raiz)
            if proy is not None and proy.get("git_commit") != sha:
                tx.escribir(self.raiz, dict(proy, git_commit=sha))
        self.docs.transaccion(tx_fn)

    def anotar_remoto(self, git_remoto: str) -> None:
        """Deja en el proyecto el remoto git de donde viene: con el, otra maquina lo reconoce por nombre."""
        url = normalizar_remoto(git_remoto)

        def tx_fn(tx: Tx):
            proy = tx.leer(self.raiz)
            if proy is None:
                raise ErrorAlmacen(f"el proyecto '{self.proyecto}' no existe en Firestore ({self})")
            if proy.get("git_remoto") != url:
                tx.escribir(self.raiz, dict(proy, git_remoto=url))
        self.docs.transaccion(tx_fn)

    def fusionar(self, backlog_local: dict | None, archivos_locales: dict[str, bytes], origen: str,
                 base: dict | None = None) -> dict:
        """Lleva a este proyecto lo que tiene una copia local, sin perder nada (decision del usuario, 2026-12-10).

        - Lo que esta solo en local se sube.
        - La misma feature distinta, con `base` (la version de la que partieron las dos, sacada de
          git): fusion de tres vias campo a campo. Si solo un lado cambio un campo respecto de la
          base, gana ese lado; si cambiaron los dos, gana la feature de fecha mas reciente (el mayor
          `*_at`) y la otra version queda entera en `fusiones/<sello>-<origen>/`.
        - Sin base: lo local gana solo si su fecha es estrictamente mas reciente; si no, manda
          Firestore y lo local queda guardado. "Tener mas campos" no es "ser mas nueva": una copia
          vieja puede tener campos que alguien quito despues (paso con realestate: `requiere`).
        - Mismo id con otro nombre es otra feature: queda la de Firestore, la local se guarda en
          `fusiones/` y el resumen lo marca como colision.
        - La configuracion del backlog (todo lo que no es `features`): tres vias por dentro de los
          mapas, contra la base de git. Lo que cambio un solo lado gana. Un registro con fecha
          (`*_at`, como la aprobacion del PRD en `documentos.prd`) va entero: si cambiaron los dos,
          gana el mas reciente. Otro valor que cambiaron los dos: manda Firestore. Sin base, lo
          que falta en Firestore se agrega y lo distinto se decide igual que un choque. Si algo
          local no quedo, la configuracion local entera queda en `fusiones/` (paso con la VM de
          DEREC: la regla anterior, "manda Firestore", perdia la aprobacion del PRD de la VM).
        - Bitacora y registros (`progress/history.md`, `*.jsonl`): se unen linea a linea.
        - Otro archivo distinto se sube aparte, como `<ruta>.local-<origen>-<sello>`.
        """
        sello = _ahora().replace(":", "").replace("-", "")
        etiqueta = re.sub(r"[^A-Za-z0-9._-]+", "-", origen).strip("-") or "local"
        carpeta = f"fusiones/{sello}-{etiqueta}"
        res = {"features_nuevas": [], "gana_local": [], "gana_firestore": [], "fusionadas": [], "choques": [],
               "colisiones": [], "iguales": 0, "base": base is not None,
               "config_agregada": [], "archivos_nuevos": [], "archivos_unidos": [], "archivos_aparte": [],
               "archivos_reemplazados": [], "archivos_contenidos": [], "archivos_iguales": 0, "guardadas": []}
        if backlog_local is not None:
            for intento in range(3):
                for k in ("features_nuevas", "gana_local", "gana_firestore", "fusionadas", "choques", "colisiones",
                          "config_agregada", "guardadas"):
                    res[k] = []
                res["config_perdio_local"] = False
                res["iguales"] = 0
                data = self.leer_backlog()
                perdedoras: dict[str, bytes] = {}
                remotas = {str(f.get("id")): f for f in data.get("features") or []}
                bases = {str(f.get("id")): f for f in (base or {}).get("features") or []}
                cfg_l = _config(backlog_local)
                cfg_r = _config(data)
                nueva, tomadas, choques_cfg, perdio = _fusionar_config(_config(base), cfg_l, cfg_r, base is not None)
                for k in [k for k in data if k != "features" and k not in nueva]:
                    del data[k]                  # en el mismo objeto: guardar_backlog sigue lo que este leyo
                for k, v in nueva.items():
                    data[k] = v
                res["config_agregada"] = tomadas
                res["choques"].extend(f"config {r}" for r in choques_cfg)
                if "firestore" in perdio:
                    perdedoras["config-firestore.json"] = _json(cfg_r).encode("utf-8")
                if "local" in perdio or (base is None and not _contiene(nueva, cfg_l)):
                    perdedoras["config-local.json"] = _json(cfg_l).encode("utf-8")
                    res["config_perdio_local"] = True
                for f in backlog_local.get("features") or []:
                    fid = str(f.get("id"))
                    r = remotas.get(fid)
                    if r is None:
                        data.setdefault("features", []).append(copy.deepcopy(f))
                        res["features_nuevas"].append(fid)
                    elif r == f:
                        res["iguales"] += 1
                    elif str(r.get("name") or "") != str(f.get("name") or ""):
                        perdedoras[f"feature-{fid}-local.json"] = _json(f).encode("utf-8")
                        res["colisiones"].append(fid)
                    elif fid in bases:
                        fusionada, choques = _tres_vias(bases[fid], f, r)
                        if fusionada == r:
                            res["gana_firestore"].append(fid)
                        else:
                            data["features"][data["features"].index(r)] = fusionada
                            res["gana_local" if fusionada == f else "fusionadas"].append(fid)
                        if choques:
                            res["choques"].append(f"#{fid}: {', '.join(choques)}")
                            perdida = f if fusionada.get(choques[0]) == r.get(choques[0]) else r
                            origen_p = "local" if perdida is f else "firestore"
                            perdedoras[f"feature-{fid}-{origen_p}.json"] = _json(perdida).encode("utf-8")
                    elif _fecha(f) > _fecha(r):
                        if not _contiene(f, r):
                            perdedoras[f"feature-{fid}-firestore.json"] = _json(r).encode("utf-8")
                        data["features"][data["features"].index(r)] = copy.deepcopy(f)
                        res["gana_local"].append(fid)
                    else:
                        if not _contiene(r, f):
                            perdedoras[f"feature-{fid}-local.json"] = _json(f).encode("utf-8")
                        res["gana_firestore"].append(fid)
                for nombre, crudo in perdedoras.items():
                    self.escribir_archivo(f"{carpeta}/{nombre}", crudo)
                    res["guardadas"].append(f"{carpeta}/{nombre}")
                try:
                    self.guardar_backlog(data)
                    break
                except ErrorConflicto:
                    if intento == 2:
                        raise
        for rel, crudo in sorted(archivos_locales.items()):
            remoto = self.leer_archivo(rel)
            if remoto is None:
                self.escribir_archivo(rel, crudo)
                res["archivos_nuevos"].append(rel)
            elif remoto == crudo:
                res["archivos_iguales"] += 1
            elif rel.endswith(".json") and _json_o_none(crudo) is not None and _json_o_none(remoto) is not None \
                    and (_contiene(_json_o_none(crudo), _json_o_none(remoto))
                         or _contiene(_json_o_none(remoto), _json_o_none(crudo))):
                if _contiene(_json_o_none(crudo), _json_o_none(remoto)):
                    self.escribir_archivo(rel, crudo)          # lo local tiene todo lo de Firestore y mas
                    res["archivos_reemplazados"].append(rel)
                else:
                    res["archivos_contenidos"].append(rel)     # Firestore ya tiene todo lo local
            elif _es_registro(rel) and _parece_texto(rel, crudo) and _parece_texto(rel, remoto):
                vistas = set(remoto.decode("utf-8").splitlines())
                nuevas = [ln for ln in crudo.decode("utf-8").splitlines() if ln not in vistas]
                if nuevas:
                    sep = "" if remoto.endswith(b"\n") or not remoto else "\n"
                    self.escribir_archivo(rel, (sep + "\n".join(nuevas) + "\n").encode("utf-8"), agregar=True)
                res["archivos_unidos"].append(rel)
            else:
                aparte = f"{rel}.local-{etiqueta}-{sello}"
                self.escribir_archivo(aparte, crudo)
                res["archivos_aparte"].append(aparte)
        return res

    def verificar_fusion(self, backlog_local: dict | None, archivos_locales: dict[str, bytes], res: dict) -> list[str]:
        """Lo que de la copia local NO quedo en Firestore. Vacio: se puede borrar lo local."""
        faltas = []
        if backlog_local is not None:
            ahora = self.leer_backlog()
            remotas = {str(f.get("id")): f for f in ahora.get("features") or []}
            guardadas = set()
            for g in res.get("guardadas", []):
                crudo = self.leer_archivo(g)
                if crudo is not None:
                    guardadas.add(crudo)
            cfg_l = _config(backlog_local)
            if not (_contiene(_config(ahora), cfg_l)
                    or (res.get("base") and not res.get("config_perdio_local"))
                    or _json(cfg_l).encode("utf-8") in guardadas):
                faltas.append("la configuracion del backlog")
            for f in backlog_local.get("features") or []:
                fid = str(f.get("id"))
                r = remotas.get(fid)
                if r == f or (r is not None and _contiene(r, f)):
                    continue
                if fid in res.get("fusionadas", []) or (fid in res.get("gana_firestore", []) and res.get("base")):
                    continue                     # tres vias: lo local que no quedo es lo que ya se habia quitado
                if _json(f).encode("utf-8") in guardadas:
                    continue
                faltas.append(f"feature #{fid}")
        for rel, crudo in archivos_locales.items():
            remoto = self.leer_archivo(rel)
            if remoto == crudo:
                continue
            if remoto is not None and rel.endswith(".json") and _json_o_none(remoto) is not None \
                    and _contiene(_json_o_none(remoto), _json_o_none(crudo)):
                continue
            if remoto is not None and _es_registro(rel):
                vistas = set(remoto.decode("utf-8", "replace").splitlines())
                if all(ln in vistas for ln in crudo.decode("utf-8", "replace").splitlines()):
                    continue
            if any(self.leer_archivo(a) == crudo for a in res.get("archivos_aparte", []) if a.startswith(rel + ".local-")):
                continue
            faltas.append(rel)
        return faltas

    def exportar(self) -> tuple[dict, dict[str, bytes]]:
        """(backlog, {ruta: contenido}) tal como esta en Firestore."""
        backlog = self.leer_backlog()
        archivos = {}
        for rel in sorted(self.listado(fresco=True)):
            crudo = self.leer_archivo(rel)
            if crudo is not None:
                archivos[rel] = crudo
        return backlog, archivos

    def historial(self, n: int = 20) -> list[dict]:
        docs = self.docs.listar(self._r("historial"))
        return [docs[k] for k in sorted(docs, reverse=True)[:n]]


def _diff(tipo: str, clave: str, antes: dict | None, despues: dict | None) -> dict:
    """Los campos de primer nivel que cambiaron, con su antes y despues (recortados)."""
    antes, despues = antes or {}, despues or {}
    campos = {}
    for k in list(dict.fromkeys([*antes.keys(), *despues.keys()])):
        a, d = antes.get(k, None), despues.get(k, None)
        if a != d:
            campos[str(k)] = {"antes": _recortar(_json(a)) if k in antes else None,
                              "despues": _recortar(_json(d)) if k in despues else None}
    out = {"tipo": tipo, "clave": clave, "campos": campos}
    if not antes:
        out["creada"] = True
    return out


_FALTA = object()


def _config(backlog: dict | None) -> dict:
    """Lo que no es `features` en un backlog."""
    return {k: v for k, v in (backlog or {}).items() if k != "features"}


def _fusionar_config(base: dict, local: dict, remota: dict, hay_base: bool
                     ) -> tuple[dict, list[str], list[str], set[str]]:
    """(config fusionada, rutas que vinieron de lo local, rutas que cambiaron los dos, lados que perdieron algo).

    Tres vias por dentro de los mapas. Un mapa con fecha (`*_at`) es un registro: va entero
    y, si cambiaron los dos, gana el mas reciente. Otro valor que cambiaron los dos: Firestore.
    Sin base, lo que falta de un lado se toma del otro y lo distinto es un choque.
    """
    tomadas: list[str] = []
    choques: list[str] = []
    perdio: set[str] = set()

    def _copia(x):
        return x if x is _FALTA else copy.deepcopy(x)   # el centinela no se copia: deepcopy haria otro objeto

    def unir(b, l, r, ruta: str):
        if l == r:
            return _copia(l)
        if hay_base and l == b:
            return _copia(r)
        if (hay_base and r == b) or (not hay_base and r is _FALTA):
            tomadas.append(ruta)
            return _copia(l)
        if not hay_base and l is _FALTA:
            return _copia(r)
        if isinstance(l, dict) and isinstance(r, dict):
            fl, fr = _fecha(l), _fecha(r)
            if not (fl and fr and fl != fr):
                bb = b if isinstance(b, dict) else {}
                out = {}
                for k in dict.fromkeys([*r, *l, *bb]):
                    v = unir(bb.get(k, _FALTA), l.get(k, _FALTA), r.get(k, _FALTA), f"{ruta}.{k}" if ruta else str(k))
                    if v is not _FALTA:
                        out[k] = v
                return out
            choques.append(ruta)
            if fl > fr:
                perdio.add("firestore")
                tomadas.append(ruta)
                return _copia(l)
            perdio.add("local")
            return _copia(r)
        choques.append(ruta or "(toda)")
        perdio.add("local")
        return _copia(r)

    out = unir(base if hay_base else _FALTA, local, remota, "")
    return (out if isinstance(out, dict) else {}), tomadas, choques, perdio


def _tres_vias(base: dict, local: dict, remota: dict) -> tuple[dict, list[str]]:
    """(feature fusionada, campos que cambiaron los dos lados de distinta forma).

    Campo a campo contra la version de la que partieron: lo que cambio un solo lado
    gana; un campo que un lado quito y el otro no toco queda quitado. Si los dos
    cambiaron el mismo campo, gana la feature de fecha mas reciente (Firestore si empatan).
    """
    falta = object()
    gana_local = _fecha(local) > _fecha(remota)
    out: dict = {}
    choques = []
    for k in dict.fromkeys([*remota.keys(), *local.keys(), *base.keys()]):
        b, l, r = base.get(k, falta), local.get(k, falta), remota.get(k, falta)
        if l == r:
            v = l
        elif l == b:
            v = r
        elif r == b:
            v = l
        else:
            choques.append(str(k))
            v = l if gana_local else r
        if v is not falta:
            out[k] = copy.deepcopy(v)
    return out, choques


def _contiene(a, b) -> bool:
    """True si `a` tiene todo lo de `b` (y quiza mas), mirando adentro de mapas y listas.

    Una feature cuyo `acceptance` gano un AC, o un feature-map que gano entradas,
    contiene a su version anterior: tomarla no pierde nada.
    """
    if isinstance(a, dict) and isinstance(b, dict):
        return all(k in a and _contiene(a[k], v) for k, v in b.items())
    if isinstance(a, list) and isinstance(b, list):
        return all(any(_contiene(x, y) for x in a) for y in b)
    return a == b


def _json_o_none(crudo: bytes):
    try:
        return json.loads(crudo.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return None


def _fecha(f: dict) -> str:
    """La fecha mas reciente que dice la feature: el mayor campo `*_at` (ISO 8601 se ordena como texto)."""
    return max((str(v) for k, v in f.items() if str(k).endswith("_at") and isinstance(v, str)), default="")


def _es_registro(rel: str) -> bool:
    """Archivos que solo crecen: se unen linea a linea en vez de elegir uno."""
    return rel.endswith(".jsonl") or rel == "progress/history.md"


def normalizar_remoto(url: str) -> str:
    """git@gitlab.com:a/b.git, https://gitlab.com/a/b y ssh://git@gitlab.com/a/b.git -> gitlab.com/a/b."""
    u = url.strip()
    u = re.sub(r"^[a-z+]+://", "", u)
    u = re.sub(r"^[^@/]+@", "", u)
    u = u.replace(":", "/", 1) if re.match(r"^[^/]+:[^/]", u) else u
    u = re.sub(r"\.git$", "", u.rstrip("/"))
    return u.lower()


def es_remoto_de_red(url: str | None) -> bool:
    """Un remoto en un servidor (ssh o https), no una carpeta local como las de los tests."""
    if not url:
        return False
    return bool(re.match(r"^(https?|ssh|git)://", url) or re.match(r"^[\w.-]+@[\w.-]+:", url))


_TEXTO = (".json", ".jsonl", ".md", ".txt", ".toml", ".yaml", ".yml", ".csv", ".log")


def _parece_texto(rel: str, crudo: bytes) -> bool:
    if not rel.lower().endswith(_TEXTO):
        return False
    try:
        crudo.decode("utf-8")
        return True
    except UnicodeDecodeError:
        return False


# Un estado por proyecto y proceso: la cache de lecturas se comparte entre modulos.
_estados: dict[tuple[str, str, str], EstadoProyecto] = {}


def estado_de(marcador: dict) -> EstadoProyecto:
    clave = (marcador["firebase"], marcador["base"], marcador["proyecto"])
    if clave not in _estados:
        _estados[clave] = EstadoProyecto(marcador["proyecto"], marcador["firebase"], marcador["base"])
    return _estados[clave]


def olvidar_estados() -> None:
    """Para los tests: el proximo acceso vuelve a crear el cliente y la cache."""
    _estados.clear()


# --- la ruta que se comporta como pathlib.Path ------------------------------

class RutaRemota:
    """Una ruta dentro de `harness/` de un proyecto en Firestore.

    Imita lo que el arnes usa de `pathlib.Path`. Lo que no imita falla en voz
    alta: `open(ruta)` del sistema u `os.replace` con una RutaRemota levantan
    TypeError, en vez de escribir un archivo local que nadie leeria.
    """

    def __init__(self, estado: EstadoProyecto, rel: str = ""):
        self._e = estado
        partes = [p for p in PurePosixPath(rel).parts if p not in ("", ".")]
        if ".." in partes:
            raise ValueError(f"ruta fuera de harness/: {rel}")
        self._rel = "/".join(partes)

    # -- forma ---------------------------------------------------------------
    @property
    def estado(self) -> EstadoProyecto:
        return self._e

    @property
    def rel(self) -> str:
        return self._rel

    def __truediv__(self, otra) -> "RutaRemota":
        return RutaRemota(self._e, f"{self._rel}/{otra}" if self._rel else str(otra))

    def __str__(self) -> str:
        return f"{self._e}/harness/{self._rel}".rstrip("/")

    def __repr__(self) -> str:
        return f"RutaRemota({str(self)!r})"

    def __eq__(self, otra) -> bool:
        return isinstance(otra, RutaRemota) and otra._e is self._e and otra._rel == self._rel

    def __hash__(self) -> int:
        return hash((id(self._e), self._rel))

    def __lt__(self, otra) -> bool:
        return str(self) < str(otra)

    @property
    def name(self) -> str:
        return PurePosixPath(self._rel).name

    @property
    def stem(self) -> str:
        return PurePosixPath(self._rel).stem

    @property
    def suffix(self) -> str:
        return PurePosixPath(self._rel).suffix

    @property
    def parts(self) -> tuple:
        return ("harness", *PurePosixPath(self._rel).parts)

    @property
    def parent(self) -> "RutaRemota":
        return RutaRemota(self._e, str(PurePosixPath(self._rel).parent))

    @property
    def parents(self) -> list:
        # Ninguna ruta remota cuelga de la raiz local: no hay symlinks que auditar.
        return []

    def with_name(self, nombre: str) -> "RutaRemota":
        return self.parent / nombre

    def with_suffix(self, sufijo: str) -> "RutaRemota":
        return self.with_name(self.stem + sufijo)

    def resolve(self, strict: bool = False) -> "RutaRemota":
        return self

    def absolute(self) -> "RutaRemota":
        return self

    def is_symlink(self) -> bool:
        return False

    def relative_to(self, *otras):
        raise ValueError(f"{self} vive en Firestore: no es relativa a una carpeta local")

    def as_posix(self) -> str:
        return f"harness/{self._rel}".rstrip("/")

    # -- consulta ---------------------------------------------------------------
    def _es_backlog(self) -> bool:
        return self._rel == BACKLOG

    def exists(self) -> bool:
        return self.is_file() or self.is_dir()

    def is_file(self) -> bool:
        if self._es_backlog():
            return self._e.existe()
        return bool(self._rel) and self._e.existe_archivo(self._rel)

    def is_dir(self) -> bool:
        if self._es_backlog():
            return False
        return self._e.es_carpeta(self._rel)

    def stat(self):
        if self._es_backlog():
            d = self._e._exigir()
            return SimpleNamespace(st_size=len(d.get("meta_json") or ""), st_mtime=_a_epoch(d.get("actualizado_at")),
                                   st_mode=_MODO_ARCHIVO)
        info = self._e.listado().get(self._rel)
        if info is None:
            if self.is_dir():
                return SimpleNamespace(st_size=0, st_mtime=time.time(), st_mode=_MODO_CARPETA)
            raise FileNotFoundError(str(self))
        return SimpleNamespace(st_size=int(info.get("bytes") or 0), st_mtime=_a_epoch(info.get("actualizado_at")),
                               st_mode=_MODO_ARCHIVO)

    def iterdir(self):
        pref = f"{self._rel}/" if self._rel else ""
        vistos = set()
        for r in sorted(self._e.listado()):
            if not r.startswith(pref):
                continue
            hijo = r[len(pref):].split("/", 1)[0]
            if hijo not in vistos:
                vistos.add(hijo)
                yield self / hijo

    def glob(self, patron: str):
        pref = f"{self._rel}/" if self._rel else ""
        recursivo = patron.startswith("**/")
        base = patron[3:] if recursivo else patron
        for r in sorted(self._e.listado()):
            if not r.startswith(pref):
                continue
            cola = r[len(pref):]
            if recursivo:
                if fnmatch.fnmatchcase(cola.rsplit("/", 1)[-1], base):
                    yield RutaRemota(self._e, r)
            elif "/" not in patron:
                if "/" not in cola and fnmatch.fnmatchcase(cola, patron):
                    yield RutaRemota(self._e, r)
            elif fnmatch.fnmatchcase(cola, patron):
                yield RutaRemota(self._e, r)

    def rglob(self, patron: str):
        return self.glob(f"**/{patron}")

    # -- lectura y escritura ------------------------------------------------------
    def read_bytes(self) -> bytes:
        if self._es_backlog():
            return (json.dumps(self._e.leer_backlog(), ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        crudo = self._e.leer_archivo(self._rel)
        if crudo is None:
            raise FileNotFoundError(str(self))
        return crudo

    def read_text(self, encoding: str | None = "utf-8", errors: str | None = None) -> str:
        return self.read_bytes().decode(encoding or "utf-8", errors or "strict")

    def write_bytes(self, datos: bytes) -> int:
        if self._es_backlog():
            self._e.guardar_backlog(json.loads(datos.decode("utf-8")))
            return len(datos)
        self._e.escribir_archivo(self._rel, bytes(datos))
        return len(datos)

    def write_text(self, texto: str, encoding: str | None = "utf-8", errors: str | None = None,
                   newline: str | None = None) -> int:
        return self.write_bytes(texto.encode(encoding or "utf-8", errors or "strict"))

    def mkdir(self, mode: int = 0o777, parents: bool = False, exist_ok: bool = False) -> None:
        return None          # en Firestore una carpeta existe cuando tiene un archivo

    def rmdir(self) -> None:
        if any(True for _ in self.iterdir()):
            raise OSError(f"{self} no esta vacia")

    def chmod(self, mode: int) -> None:
        return None          # Firestore no guarda permisos: el rollback del cierre restaura el contenido

    def touch(self, exist_ok: bool = True) -> None:
        if not self.is_file():
            self.write_bytes(b"")

    def unlink(self, missing_ok: bool = False) -> None:
        if self._es_backlog():
            raise PermissionError("el backlog de un proyecto en Firestore no se borra con unlink")
        if not self._e.borrar_archivo(self._rel) and not missing_ok:
            raise FileNotFoundError(str(self))

    def rename(self, destino) -> "RutaRemota":
        if not isinstance(destino, RutaRemota) or destino._e is not self._e:
            raise TypeError(f"{self} solo se mueve dentro de su proyecto en Firestore, no a {destino}")
        self._e.mover_archivo(self._rel, destino._rel)
        return destino

    replace = rename

    def open(self, mode: str = "r", encoding: str | None = None, errors: str | None = None, newline=None):
        binario = "b" in mode
        if "r" in mode and "+" not in mode:
            crudo = self.read_bytes()
            return io.BytesIO(crudo) if binario else io.StringIO(crudo.decode(encoding or "utf-8", errors or "strict"))
        if any(c in mode for c in "wax"):
            return _Escritor(self, agregar="a" in mode, exclusivo="x" in mode, binario=binario,
                             encoding=encoding or "utf-8")
        raise ValueError(f"modo no soportado para {self}: {mode!r}")


class _Escritor:
    """Lo que devuelve RutaRemota.open para escribir: junta y escribe al cerrar."""

    def __init__(self, ruta: RutaRemota, agregar: bool, exclusivo: bool, binario: bool, encoding: str):
        self.ruta, self.agregar, self.binario, self.encoding = ruta, agregar, binario, encoding
        if exclusivo and ruta.is_file():
            raise FileExistsError(str(ruta))
        self.exclusivo = exclusivo
        self._buf: list[bytes] = []
        self.closed = False

    def write(self, datos) -> int:
        crudo = datos if isinstance(datos, (bytes, bytearray)) else str(datos).encode(self.encoding)
        self._buf.append(bytes(crudo))
        return len(datos)

    def writelines(self, lineas) -> None:
        for linea in lineas:
            self.write(linea)

    def flush(self) -> None:
        return None

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        crudo = b"".join(self._buf)
        if self.ruta._es_backlog():
            self.ruta.write_bytes(crudo)
        else:
            self.ruta._e.escribir_archivo(self.ruta._rel, crudo, agregar=self.agregar,
                                          solo_si_no_existe=self.exclusivo)

    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, traza):
        if tipo is None:
            self.close()
        else:
            self.closed = True       # una excepcion a mitad no deja medio archivo escrito
        return False


_MODO_ARCHIVO = 0o100644
_MODO_CARPETA = 0o040755


def _a_epoch(iso: str | None) -> float:
    if not iso:
        return 0.0
    try:
        return datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except ValueError:
        return 0.0


def es_remota(ruta) -> bool:
    return isinstance(ruta, RutaRemota)


# --- lo que quedo en local en otra maquina ---------------------------------------
#
# Decision del usuario (2026-12-10): si una maquina tiene archivos de harness/ de un
# proyecto que ya vive en Firestore (una VM con un clon viejo de DEREC), el arnes los
# detecta y los sube. Por dos caminos: el marcador llego por git y quedaron archivos
# en harness/ (`subir_restos`, en cada comando), o la carpeta no tiene marcador pero
# Firestore tiene un proyecto con el mismo nombre Y el mismo remoto git
# (`buscar_por_nombre`, al abrir sesion). Lo local se fusiona sin perder nada, se
# verifica, y se borra.

FIREBASE_POR_DEFECTO = "calpil"
_IGNORAR = {MARCADOR, ".DS_Store", "Thumbs.db", ".subiendo"}


def firebase_por_defecto() -> str:
    """HARNESS_FIREBASE, o `[firestore] firebase` de ~/.harness-flow/config.toml, o calpil."""
    if os.environ.get("HARNESS_FIREBASE"):
        return os.environ["HARNESS_FIREBASE"]
    cfg = Path.home() / ".harness-flow" / "config.toml"
    if cfg.is_file():
        import tomllib
        try:
            valor = (tomllib.loads(cfg.read_text(encoding="utf-8")).get("firestore") or {}).get("firebase")
            if isinstance(valor, str) and valor.strip():
                return valor.strip()
        except (OSError, ValueError):
            pass
    return FIREBASE_POR_DEFECTO


def leer_local(raiz: Path) -> tuple[dict | None, dict[str, bytes]]:
    """(backlog local o None, {ruta: contenido}) de lo que hay en harness/, sin el marcador."""
    h = Path(raiz) / "harness"
    backlog = None
    if (h / BACKLOG).is_file():
        backlog = json.loads((h / BACKLOG).read_text(encoding="utf-8"))
    archivos = {}
    for ruta in sorted(h.rglob("*")) if h.is_dir() else []:
        if not ruta.is_file() or ruta.name in _IGNORAR or (ruta.name.startswith(".") and ruta.name.endswith(".tmp")):
            continue
        rel = ruta.relative_to(h).as_posix()
        if rel != BACKLOG:
            archivos[rel] = ruta.read_bytes()
    return backlog, archivos


def hay_restos(raiz: Path) -> bool:
    """True si harness/ tiene algo mas que el marcador (rapido: no lee contenidos)."""
    h = Path(raiz) / "harness"
    if not h.is_dir():
        return False
    for ruta in h.rglob("*"):
        if ruta.is_file() and ruta.name not in _IGNORAR and not (ruta.name.startswith(".") and ruta.name.endswith(".tmp")):
            return True
    return False


def _borrar_local(raiz: Path) -> int:
    h = Path(raiz) / "harness"
    borrados = 0
    for ruta in sorted(h.rglob("*"), key=lambda x: len(x.parts), reverse=True):
        if ruta.is_file() and ruta.name not in (MARCADOR, ".subiendo"):
            ruta.unlink()
            borrados += 1
        elif ruta.is_dir() and not any(ruta.iterdir()):
            ruta.rmdir()
    return borrados


def _git(raiz: Path, *args: str, timeout: int = 30) -> tuple[int, str]:
    import subprocess
    try:
        r = subprocess.run(["git", *args], cwd=str(raiz), capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout.strip()
    except (OSError, ValueError, subprocess.SubprocessError):
        return 1, ""


def base_git(raiz: Path, estado: EstadoProyecto | None = None) -> tuple[dict | None, str | None]:
    """(backlog de la version de la que partieron lo local y Firestore, de donde salio), o (None, None).

    - Con un merge en curso: harness/feature_list.json en la base comun de HEAD y MERGE_HEAD.
    - Si no: la base comun de HEAD y el commit del que viene lo que hay en Firestore
      (`git_commit` del proyecto); si ese commit no esta en esta maquina, un `git fetch` y otra vez.
    """
    raiz = Path(raiz)
    code, arriba = _git(raiz, "rev-parse", "--show-toplevel")
    if code != 0 or not arriba:
        return None, None
    try:
        rel = (raiz.resolve().relative_to(Path(arriba).resolve()) / "harness" / BACKLOG).as_posix()
    except ValueError:
        return None, None
    otro = None
    code, merge = _git(raiz, "rev-parse", "-q", "--verify", "MERGE_HEAD")
    if code == 0 and merge:
        otro = merge
    elif estado is not None:
        d = estado.doc_proyecto() or {}
        otro = d.get("git_commit")
        if otro and _git(raiz, "cat-file", "-e", f"{otro}^{{commit}}")[0] != 0:
            _git(raiz, "fetch", "-q", "origin", timeout=120)
    if not otro:
        return None, None
    code, mb = _git(raiz, "merge-base", "HEAD", otro)
    if code != 0 or not mb:
        return None, None
    code, texto = _git(raiz, "show", f"{mb}:{rel}")
    if code != 0 or not texto:
        return None, None
    try:
        return json.loads(texto), mb
    except ValueError:
        return None, None


def subir_local(raiz: Path, estado: EstadoProyecto, origen: str | None = None) -> dict | None:
    """Fusiona harness/ de `raiz` en `estado`, verifica y borra lo local. None si no habia nada o otro lo hace.

    Antes de borrar, cada feature y cada archivo local tiene que estar en Firestore: igual, contenido
    en una version mas completa, guardado en `fusiones/`, unido linea a linea o subido aparte. Si
    falta algo, no se borra nada y se dice que.
    """
    raiz = Path(raiz)
    h = raiz / "harness"
    candado = h / ".subiendo"
    try:
        fd = os.open(str(candado), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
    except FileExistsError:
        if time.time() - candado.stat().st_mtime < 600:
            return None                          # otro proceso esta subiendo lo mismo
        candado.unlink(missing_ok=True)
        return subir_local(raiz, estado, origen)
    try:
        backlog_local, archivos = leer_local(raiz)
        if backlog_local is None and not archivos:
            return None
        try:
            origen = origen or socket.gethostname()
        except OSError:
            origen = origen or "local"
        base, de_donde = base_git(raiz, estado) if backlog_local is not None else (None, None)
        res = estado.fusionar(backlog_local, archivos, origen, base)
        res["base_de"] = de_donde
        faltas = estado.verificar_fusion(backlog_local, archivos, res)
        if faltas:
            raise ErrorAlmacen("se subio lo local a Firestore pero la verificacion no encontro: "
                               + ", ".join(faltas[:10]) + f". No se borro nada de {h}.")
        res["borrados"] = _borrar_local(raiz)
        code, merge = _git(raiz, "rev-parse", "-q", "--verify", "MERGE_HEAD")
        if code == 0 and merge:
            estado.anotar_git_commit(merge)       # lo que trajo el merge ya esta en Firestore
        if leer_marcador(raiz) is None:
            escribir_marcador(raiz, estado.proyecto, estado.firebase, estado.base)
            res["marcador_nuevo"] = True
        return res
    finally:
        candado.unlink(missing_ok=True)


def buscar_por_nombre(raiz: Path) -> EstadoProyecto | None:
    """Sin marcador: el proyecto de Firestore con el mismo nombre Y el mismo remoto git, o None.

    El remoto es la prueba de que es el mismo proyecto: los fixtures de los tests se
    llaman igual que proyectos reales (DEREC, Online-Invoice) pero su remoto es una
    carpeta local, y una carpeta local nunca se busca. Sin remoto de red no se busca.
    """
    if os.environ.get("HARNESS_SIN_FIRESTORE"):
        return None
    raiz = Path(raiz)
    if leer_marcador(raiz) is not None or not (raiz / "harness" / BACKLOG).is_file():
        return None
    try:
        import subprocess
        r = subprocess.run(["git", "remote", "get-url", "origin"], cwd=str(raiz), capture_output=True,
                           text=True, timeout=10)
        url = r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, ValueError):
        url = ""
    if not es_remoto_de_red(url):
        return None
    try:
        nombre = json.loads((raiz / "harness" / BACKLOG).read_text(encoding="utf-8")).get("project")
    except (OSError, ValueError):
        return None
    if not isinstance(nombre, str) or not nombre.strip():
        return None
    estado = EstadoProyecto(nombre.strip(), firebase_por_defecto())
    d = estado.doc_proyecto()
    if d and d.get("git_remoto") == normalizar_remoto(url):
        return estado
    return None


def lineas_resumen(res: dict, estado: EstadoProyecto, raiz: Path) -> list[str]:
    L = [f"[ok] lo que esta maquina tenia en {Path(raiz) / 'harness'} quedo en {estado}:"]
    for clave, texto in (("features_nuevas", "features nuevas"), ("gana_local", "features donde gano lo local"),
                         ("gana_firestore", "features donde gano Firestore"),
                         ("fusionadas", "features fusionadas campo a campo (tres vias)"),
                         ("choques", "campos que cambiaron los dos lados (gano la fecha mas reciente)"),
                         ("config_agregada", "configuracion que vino de lo local"),
                         ("archivos_nuevos", "archivos nuevos"), ("archivos_unidos", "registros unidos linea a linea"),
                         ("archivos_reemplazados", "archivos donde lo local contenia a Firestore (gano lo local)"),
                         ("archivos_contenidos", "archivos que Firestore ya contenia"),
                         ("archivos_aparte", "archivos distintos subidos aparte")):
        if res.get(clave):
            L.append(f"     {texto}: {', '.join(map(str, res[clave][:12]))}{'...' if len(res[clave]) > 12 else ''}")
    L.append(f"     base de la fusion: {'git ' + res['base_de'][:10] + ' (tres vias)' if res.get('base_de') else 'sin base en git: manda Firestore salvo fecha local mas reciente'}")
    if res.get("iguales") or res.get("archivos_iguales"):
        L.append(f"     iguales a Firestore: {res.get('iguales', 0)} features, {res.get('archivos_iguales', 0)} archivos")
    if res.get("guardadas"):
        L.append(f"     versiones que no ganaron, guardadas enteras en Firestore: {', '.join(res['guardadas'][:6])}")
    if res.get("colisiones"):
        L.append(f"[!]  mismo id con otro nombre en {', '.join('#' + c for c in res['colisiones'])}: quedo la de "
                 "Firestore y la local esta en fusiones/. Decide si es otra feature (add.py) y con que id.")
    L.append(f"     {res.get('borrados', 0)} archivos locales verificados y borrados; en harness/ queda el marcador.")
    if res.get("marcador_nuevo"):
        L.append("[i]  harness/proyecto.toml es nuevo en esta maquina: si el repo ya trae el commit del marcador, "
                 "al hacer pull coincide; si no, commitealo.")
    return L
