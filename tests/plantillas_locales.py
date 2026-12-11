"""Las plantillas oficiales de cada stack en esta maquina, si estan.

Los repos de plantillas son privados: sus nombres y rutas no van en este repo.
El mapa {stack: ruta} se lee de HARNESS_PLANTILLAS (la ruta de un JSON) o de
~/.harness-flow/plantillas.json. Sin ese archivo, o sin la plantilla de un stack,
los tests que miden una plantilla real no tienen nada que medir y no corren.

    {"golang-hexagonal": "~/plantillas/<repo de la plantilla Go>", ...}
"""
from __future__ import annotations

import json
import os
from pathlib import Path


def plantillas() -> dict[str, Path]:
    ruta = os.environ.get("HARNESS_PLANTILLAS") or str(Path.home() / ".harness-flow" / "plantillas.json")
    try:
        datos = json.loads(Path(ruta).expanduser().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(datos, dict):
        return {}
    return {str(k): Path(v).expanduser() for k, v in datos.items() if isinstance(v, str) and v.strip()}


def plantilla(stack_id: str) -> Path:
    """La carpeta de la plantilla del stack, o una ruta que no existe si no esta configurada."""
    return plantillas().get(stack_id) or Path("/plantilla-no-configurada") / stack_id
