"""Archiva las mediciones postmerge de las features cerradas fuera del backlog.

`gate.py close --integrated` guarda en la feature la medicion completa del destino (`mediciones_destino`: cada test medido
de cada repo). Son ~1,5 MB por feature y el gate no las vuelve a leer despues del cierre. Con cientos de features cerradas
el backlog pasa los 100 MiB que GitLab acepta por archivo (Epsilon, 2026-11-29: 102 MiB y push rechazado).

`archivar` mueve la medicion de cada feature cerrada a `harness/progress/archive/mediciones-<id>.json` y deja en el
backlog un puntero con la ruta relativa a la raiz, el sha256 y el tamano del archivo. La feature que se esta cerrando
(`excepto`) conserva su medicion en linea hasta el cierre siguiente: quien acaba de cerrar la puede leer sin abrir otro
archivo. Un puntero ya archivado no se toca.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

ESTADOS_CERRADOS = ("done", "superseded")


def es_puntero(valor) -> bool:
    """True si la medicion ya esta archivada (dict con `archivo` y `sha256`)."""
    return isinstance(valor, dict) and set(valor) >= {"archivo", "sha256"} and isinstance(valor.get("archivo"), str)


def archivar(p: dict, data: dict, excepto=None) -> list:
    """Archiva las mediciones en linea de las features cerradas, salvo `excepto`. Devuelve los ids archivados."""
    import almacen
    from comun import rel_desde_raiz
    destino_dir = p["progress"] / "archive"
    archivados = []
    for f in data.get("features", []):
        fid = f.get("id")
        medicion = f.get("mediciones_destino")
        if medicion is None or es_puntero(medicion):
            continue
        if f.get("status") not in ESTADOS_CERRADOS or str(fid) == str(excepto):
            continue
        destino_dir.mkdir(parents=True, exist_ok=True)
        destino = destino_dir / f"mediciones-{fid}.json"
        contenido = (json.dumps(medicion, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        if almacen.es_remota(destino):
            destino.write_bytes(contenido)          # Firestore: la escritura ya es atomica (transaccion)
        else:
            tmp = destino.with_name(f".{destino.name}.{os.getpid()}.tmp")
            tmp.write_bytes(contenido)
            os.replace(tmp, destino)
        f["mediciones_destino"] = {
            "archivo": rel_desde_raiz(p, destino),
            "sha256": hashlib.sha256(contenido).hexdigest(),
            "bytes": len(contenido),
        }
        archivados.append(fid)
    return archivados


def leer(p: dict, f: dict):
    """La medicion de una feature, este en linea o archivada. Falla si el archivo no coincide con su sha256."""
    medicion = f.get("mediciones_destino")
    if not es_puntero(medicion):
        return medicion
    from comun import desde_raiz
    contenido = desde_raiz(p, medicion["archivo"]).read_bytes()
    if hashlib.sha256(contenido).hexdigest() != medicion["sha256"]:
        raise ValueError(f"medicion archivada de #{f.get('id')} no coincide con su sha256: {medicion['archivo']}")
    return json.loads(contenido)
