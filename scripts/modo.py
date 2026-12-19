#!/usr/bin/env python3
"""Modo guia: para una feature y un paso, el objetivo, el playbook, las skills que tocan y lo que el gate va a medir.

  modo.py --feature <id> [--paso leader|implementer|revisor|cierre]
  modo.py --tipo bug [--paso implementer]        # antes de que exista la feature

Junta en una sola salida lo que antes habia que armar a mano:
- el objetivo y el cambio minimo que dice el spec;
- los pasos del playbook del tipo para ese rol, como lista de tareas;
- las skills del paso: la del stack de cada repo de la feature, las de principios y las de libro;
- lo que el proximo gate va a exigir, con lo que hoy falta.

No decide nada ni reemplaza a los gates: ordena el trabajo. Sin --paso, lo deduce del
estado de la feature.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, load_backlog, paths, spec_estado, spec_path  # noqa: E402

import playbook  # noqa: E402


_VINETA = re.compile(r"^\s*(?:[-*]|\d+\.)\s*")


def paso_actual(f: dict, spec_text: str) -> str:
    estado = f.get("status")
    if estado == "todo" or not spec_text or spec_estado(spec_text) != "approved":
        return "leader"
    if estado == "review":
        return "revisor"
    if f.get("veredicto") == "approved":
        return "cierre"
    return "implementer"


def _objetivo(spec_text: str) -> str:
    cuerpo = playbook._cuerpo_seccion(spec_text, "Objetivo y cambio m[ií]nimo")
    return re.sub(r"<[^>\n]*>", "", cuerpo).strip()


def pendientes(p: dict, data: dict, f: dict, spec_text: str, paso: str) -> list[str]:
    """Lo que el gate del paso va a rechazar hoy. Solo lo que se puede medir sin correr la feature."""
    import arena
    out = []
    try:
        con_playbook = bool(f.get("playbook")) or (not f.get("last_spec_sig") and playbook.regla(data.get("rules")))
    except ValueError as exc:
        return [str(exc)]
    if paso == "leader":
        out += arena.problemas_decisiones(f, spec_text)
        if con_playbook and spec_text:
            import formal
            out += playbook.problemas_spec(p, f, spec_text) + formal.problemas_spec(data, f, spec_text)
        return out
    if paso in ("implementer", "revisor"):
        if f.get("anti_relleno"):
            import relleno
            pend, _ = relleno.pendientes(p, data, f)
            if pend:
                out.append(f"{len(pend)} hallazgo(s) de relleno: relleno.py check --feature {f['id']}")
        if f.get("playbook"):
            import enjambre
            import normas
            atras = enjambre.base_atrasada(p, data, f)
            if atras:
                out.append(f"la base cambio {len(atras)} archivo(s) que la feature tambien cambia: "
                           + ", ".join(atras[:4]))
            out += playbook.problemas_rendimiento(p, f, spec_text)
            if playbook.etiquetadas(spec_text, "rendimiento"):
                import optimizar
                out += optimizar.problemas(f)
            if paso == "revisor":
                import impacto
                deps, _ = impacto.medir(p, data, f)
                codigo = [d for d in deps or [] if not d["es_test"]]
                if codigo:
                    out.append(f"{len(codigo)} archivo(s) fuera del diff dependen de lo cambiado: el review responde "
                               f"por ellos en `## Radio de impacto` (impacto.py --feature {f['id']})")
            try:
                sin = playbook.skills_sin_leer(p, data, f, spec_text, normas.consultadas(p["root"], f["id"]))
                if sin:
                    out.append(f"{len(sin)} skill(s) del playbook sin leer (abajo, con su comando)")
            except Exception as exc:
                out.append(f"no pude resolver las skills del stack: {exc}")
    return out


def guia(p: dict, data: dict, f: dict, paso: str | None) -> list[str]:
    import normas
    sp = spec_path(p, f)
    stext = sp.read_text(encoding="utf-8") if sp.exists() else ""
    tipo = f.get("kind") or "feature"
    paso = paso or paso_actual(f, stext)
    L = [f"== MODO GUIA #{f['id']} {f.get('name')} · tipo {tipo} · paso {paso} =="]
    es_gemini = False
    try:
        import entorno
        import modelo
        es_gemini = entorno.host_agente() == "gemini"
        if es_gemini:
            L += modelo.lineas_modelo_gemini(paso)
    except Exception:
        pass
    objetivo = _objetivo(stext)
    L.append("")
    L.append("OBJETIVO Y CAMBIO MINIMO:")
    L += [f"  {x}" for x in objetivo.splitlines() if x.strip()] or [
        "  [!] el spec no lo dice todavia: escribe `## Objetivo y cambio minimo` (que cambia y para quien, y el "
        "cambio mas chico que lo logra)"]
    L.append("")
    nota_lista = "en AGY usa update_steps o copiala a tu lista" if es_gemini else "copiala a tu lista"
    L.append(f"LISTA DE TAREAS (playbook {tipo}, {paso}; {nota_lista}):")
    for x in playbook.seccion(tipo, paso):
        L.append("  [ ] " + _VINETA.sub("", x))
    L.append("")
    L.append("SKILLS DEL PASO (leelas con el comando: queda registrado para el gate):")
    L += playbook.lineas_skills(p, data, f, stext, paso, con_diff=(paso in ("revisor", "cierre")))
    paso_libro = {"leader": "leader", "implementer": "implementer", "revisor": "revisor", "cierre": "cierre"}[paso]
    for sid, motivo in normas.skills_exigidas(paso_libro).items():
        L.append(f"  libro: {sid} — {motivo}")
    L.append("      (las de libro, con su comando: " + normas.comando("normas.py", "--rol",
             "revisor" if paso in ("revisor", "cierre") else paso, "--feature", str(f["id"])) + ")")
    falta = pendientes(p, data, f, stext, paso)
    L.append("")
    if falta:
        L.append("LO QUE EL GATE VA A RECHAZAR HOY:")
        L += [f"  [!] {x}" for x in falta]
    else:
        L.append("LO QUE EL GATE VA A RECHAZAR HOY: nada de lo que se puede medir sin correr la feature")
    if not f.get("playbook") and not playbook.regla(data.get("rules")):
        L.append("")
        L.append("[i] este proyecto no tiene rules.require_playbook: el playbook guia pero los gates no lo exigen.")
    siguiente = {"leader": f"gate.py approve-spec --feature {f['id']} --yes  (solo con el SI del usuario)",
                 "implementer": f"contexto.py brief --feature {f['id']}; al terminar: relleno.py check --feature {f['id']}",
                 "revisor": f"revision.py --feature {f['id']} --briefing  (para el subagente revisor)",
                 "cierre": f"gate.py verify --feature {f['id']} y despues gate.py close"}[paso]
    L.append("")
    L.append(f"SIGUIENTE: {siguiente}")
    return L


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--feature")
    ap.add_argument("--tipo", choices=playbook.TIPOS)
    ap.add_argument("--paso", choices=playbook.PASOS)
    a = ap.parse_args()
    if a.feature:
        p = paths()
        data = load_backlog(p)
        print("\n".join(guia(p, data, get_feature(data, a.feature), a.paso)))
        return
    if a.tipo:
        playbook.imprimir(a.tipo, a.paso)
        return
    print("Elige el tipo de la tarea y da de alta la feature (add.py --kind <tipo>):\n")
    for t in playbook.TIPOS:
        print(f"  {t:14} {playbook.resumen(t)}")
    print("\nDespues: modo.py --feature <id>")


if __name__ == "__main__":
    main()
