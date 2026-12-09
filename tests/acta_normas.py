"""La seccion `## Normas auditadas` que toda acta de review necesita para sellarse.

`gate.py revision` no sella un acta que no responde por cada norma del registro.
Las fixtures que sellan un review para probar OTRA cosa (el cierre, una enmienda,
los retirados) agregan esta seccion con `sellable`: todas las normas en "si | ok"
y su referencia consultada. Asi vale cualquiera sea lo que el diff de la fixture
toque (una norma detectada no puede ir como "no aplica") y una norma nueva del
registro no rompe esas fixtures. `SECCION` (todo "no aplica") es para probar el
formato del acta.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import normas  # noqa: E402


def seccion(**filas: str) -> str:
    """La seccion completa. `filas` cambia la fila de una norma: seccion(seguridad="si | ok | a.go:1")."""
    L = ["", f"## {normas.ACTA_TITULO}", "",
         "| Norma | Aplica | Resultado | Cita o motivo |",
         "|-------|--------|-----------|---------------|"]
    for n in normas.NORMAS:
        L.append(f"| {n['id']} | " + filas.get(n["id"], "no | - | la fixture no toca esta materia") + " |")
    return "\n".join(L) + "\n"


SECCION = seccion()


def sellable(raiz, feature) -> str:
    """La seccion que `gate.py revision` sella en la fixture de `raiz`: todo auditado y consultado."""
    for n in normas.NORMAS:
        assert normas.registrar_consulta(Path(raiz), feature, n["ref"], "completa")
    for s in normas.SKILLS_LIBRO:          # las skills de libro que el acta exige segun lo que el diff active
        assert normas.registrar_consulta(Path(raiz), feature, s["id"], "completa")
    return seccion(**{n["id"]: "si | ok | fixture: referencia leida y diff mirado" for n in normas.NORMAS})
