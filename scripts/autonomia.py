#!/usr/bin/env python3
"""Autonomia: cuanto puede hacer el arnes sin una persona, segun lo que la evidencia del proyecto sostiene.

  autonomia.py estado                     # nivel, metricas y lo que falta para el siguiente
  autonomia.py evaluar                    # recalcula el nivel y lo cambia si corresponde
  autonomia.py briefing --feature <id>    # contexto para el aprobador aislado
  autonomia.py informe                    # lo que se aprobo sin una persona y espera su mirada
  autonomia.py incidente --feature <id> --tipo rojo-postmerge|rechazo|revert --motivo "<que paso>"

Decisiones del usuario (2026-12-19). La meta es llegar a trabajar sin intervencion
humana, ganando esa confianza con evidencia y perdiendola igual de rapido.

Niveles, por proyecto:
- asistido: todo spec y toda ficha necesitan el SI de una persona (como siempre).
- supervisado: ademas, un aprobador aislado da su veredicto antes que la persona. Cada
  coincidencia o diferencia entre los dos queda anotada: es la medida de si se le puede creer.
- autonomo: el veredicto del aprobador, con todos los gates en verde, reemplaza el SI para
  aprobar un spec y dar de alta una ficha. Queda registro, y la persona lo ve despues.

El nivel sube y baja SOLO, con las metricas de las ultimas features cerradas. Una
persona habilita la autonomia en el proyecto (`rules.autonomia: true`) y puede ajustar
los umbrales (`rules.autonomia_umbrales`); dentro de eso, nadie sube el nivel a mano.

Siempre decide una persona, en cualquier nivel:
- produccion y datos: desplegar, borrar datos, migraciones destructivas, mensajes a clientes;
- el PRD, el SDD y las reglas del proyecto;
- el dominio critico (pagos, cobros, folios: formal.py);
- integrar a la rama base: con la autonomia habilitada, `gate.py close` exige --yes.
"""
from __future__ import annotations

import argparse
import getpass
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (bitacora, get_feature, load_backlog, now_iso, paths, save_backlog,  # noqa: E402
                   spec_huella, spec_path)

NIVELES = ("asistido", "supervisado", "autonomo")
UMBRALES = {
    "ventana": 10,              # features cerradas que se miran
    "limpias_supervisado": 8,   # de la ventana, para pasar a supervisado
    "limpias_autonomo": 9,      # de la ventana, para pasar a autonomo
    "veredictos": 10,           # veredictos del aprobador contrastados con una persona
    "coincidencias": 9,         # de esos, cuantos tienen que coincidir
    "limpias_minimo": 6,        # por debajo de esto en la ventana, baja un nivel
}
TIPOS_INCIDENTE = ("rojo-postmerge", "rechazo", "revert")
CRITERIOS = {
    "objetivo": "el objetivo dice que cambia y para quien, y el spec lo resuelve",
    "alcance": "el cambio es el minimo: nada que el objetivo no pida",
    "criterios": "cada AC se puede verificar y juntos cubren el objetivo, con su caso negativo",
    "riesgo": "las dependencias, los datos y las fallas entre servicios estan cubiertos",
    "reversible": "se puede deshacer sin una persona; nada de produccion, datos ni dominio critico",
}


# --- reglas ------------------------------------------------------------------

def habilitada(rules: dict | None) -> bool:
    v = (rules or {}).get("autonomia", False)
    if not isinstance(v, bool):
        raise ValueError(f"rules.autonomia invalido ({v!r}): debe ser true o false")
    return v


def umbrales(rules: dict | None) -> dict[str, int]:
    propios = (rules or {}).get("autonomia_umbrales") or {}
    if not isinstance(propios, dict):
        raise ValueError("rules.autonomia_umbrales invalido: un mapa de umbral a numero")
    out = dict(UMBRALES)
    for k, v in propios.items():
        if k not in UMBRALES or isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise ValueError(f"rules.autonomia_umbrales.{k} invalido ({v!r}): umbrales validos: {', '.join(UMBRALES)}")
        out[k] = v
    return out


def nivel(data: dict) -> str:
    """El nivel vigente. Sin la regla habilitada es siempre asistido, diga lo que diga el registro."""
    if not habilitada(data.get("rules")):
        return "asistido"
    n = (data.get("autonomia") or {}).get("nivel")
    return n if n in NIVELES else "asistido"


def cierre_exige_persona(data: dict) -> bool:
    """Integrar a la rama base es de una persona cuando el proyecto tiene la autonomia habilitada."""
    return habilitada(data.get("rules"))


# --- metricas ----------------------------------------------------------------

def limpia(f: dict) -> tuple[bool, str]:
    """Una feature cerrada sin tropiezos: aprobada a la primera, sin enmiendas, verify en verde y sin incidentes."""
    if f.get("incidentes"):
        return False, "tuvo un incidente: " + str(f["incidentes"][-1].get("tipo"))
    if f.get("enmiendas"):
        return False, "el spec se enmendo despues de aprobarse"
    revs = [r.get("veredicto") for r in f.get("revisiones") or []]
    if not revs:
        return False, "no hay registro de sus revisiones"
    if revs[0] != "approved":
        return False, f"el primer review fue {revs[0]}"
    if (f.get("last_verify") or {}).get("fallos"):
        return False, "cerro con fallos en verify"
    return True, ""


def metricas(data: dict) -> dict:
    u = umbrales(data.get("rules"))
    cerradas = sorted((f for f in data.get("features", []) if f.get("status") == "done" and f.get("playbook")),
                      key=lambda f: str(f.get("closed_at") or ""), reverse=True)
    ventana = cerradas[:u["ventana"]]
    limpias = [f for f in ventana if limpia(f)[0]]
    desde = str((data.get("autonomia") or {}).get("desde") or "")
    incidentes = [(f, i) for f in data.get("features", []) for i in f.get("incidentes") or []]
    nuevos = [(f, i) for f, i in incidentes if str(i.get("at") or "") > desde]
    contrastadas = sorted((f for f in data.get("features", []) if isinstance((f.get("aprobador") or {}).get("coincide"), bool)),
                          key=lambda f: str(f["aprobador"].get("at") or ""), reverse=True)[:u["veredictos"]]
    return {"cerradas": len(cerradas), "ventana": len(ventana), "limpias": len(limpias),
            "sucias": [(str(f["id"]), limpia(f)[1]) for f in ventana if not limpia(f)[0]],
            "incidentes_en_ventana": sum(1 for f in ventana if f.get("incidentes")),
            "incidentes_nuevos": [(str(f["id"]), i.get("tipo")) for f, i in nuevos],
            "veredictos": len(contrastadas),
            "coincidencias": sum(1 for f in contrastadas if f["aprobador"]["coincide"]),
            "umbrales": u}


def evaluar(data: dict) -> tuple[str, str, dict]:
    """(nivel que corresponde, por que, metricas). Sube o baja un nivel por vez."""
    if not habilitada(data.get("rules")):
        return "asistido", "la autonomia no esta habilitada en este proyecto (rules.autonomia)", {}
    m = metricas(data)
    u = m["umbrales"]
    actual = nivel(data)
    i = NIVELES.index(actual)
    if m["incidentes_nuevos"] and i > 0:
        fid, tipo = m["incidentes_nuevos"][-1]
        return NIVELES[i - 1], f"incidente en #{fid} ({tipo}) desde el ultimo cambio de nivel", m
    ventana_llena = m["ventana"] >= u["ventana"]
    if i > 0 and ventana_llena and m["limpias"] < u["limpias_minimo"]:
        return NIVELES[i - 1], (f"solo {m['limpias']} de las ultimas {m['ventana']} features cerraron limpias "
                                f"(minimo {u['limpias_minimo']})"), m
    sin_incidentes = m["incidentes_en_ventana"] == 0
    if actual == "asistido" and ventana_llena and sin_incidentes and m["limpias"] >= u["limpias_supervisado"]:
        return "supervisado", (f"{m['limpias']} de las ultimas {m['ventana']} features cerraron limpias y sin incidentes"), m
    if (actual == "supervisado" and ventana_llena and sin_incidentes and m["limpias"] >= u["limpias_autonomo"]
            and m["veredictos"] >= u["veredictos"] and m["coincidencias"] >= u["coincidencias"]):
        return "autonomo", (f"el aprobador coincidio con la persona en {m['coincidencias']} de {m['veredictos']} "
                            f"veredictos y {m['limpias']} de {m['ventana']} features cerraron limpias"), m
    return actual, "sin cambios", m


def aplicar(p: dict, data: dict) -> tuple[str, str] | None:
    """Recalcula y guarda en `data` el cambio de nivel. Devuelve (antes, despues) si cambio."""
    nuevo, motivo, _ = evaluar(data)
    actual = nivel(data)
    if nuevo == actual or not habilitada(data.get("rules")):
        return None
    reg = data.setdefault("autonomia", {})
    reg.setdefault("historial", []).append({"at": now_iso(), "de": actual, "a": nuevo, "motivo": motivo})
    reg["nivel"], reg["desde"] = nuevo, now_iso()
    bitacora(p, f"autonomia: {actual} -> {nuevo} ({motivo})")
    return actual, nuevo


def falta_para_subir(data: dict) -> list[str]:
    m = metricas(data)
    u, actual = m["umbrales"], nivel(data)
    out = []
    if actual == "autonomo":
        return out
    pide = u["limpias_supervisado"] if actual == "asistido" else u["limpias_autonomo"]
    if m["ventana"] < u["ventana"]:
        out.append(f"{u['ventana'] - m['ventana']} feature(s) mas cerradas con playbook (van {m['ventana']} de {u['ventana']})")
    if m["limpias"] < pide:
        out.append(f"{pide} features limpias en la ventana (van {m['limpias']})")
    if m["incidentes_en_ventana"]:
        out.append(f"que salgan de la ventana las {m['incidentes_en_ventana']} feature(s) con incidente")
    if actual == "supervisado":
        if m["veredictos"] < u["veredictos"]:
            out.append(f"{u['veredictos'] - m['veredictos']} veredicto(s) mas del aprobador contrastados con una persona")
        if m["coincidencias"] < u["coincidencias"]:
            out.append(f"{u['coincidencias']} coincidencias entre el aprobador y la persona (van {m['coincidencias']})")
    return out


# --- el aprobador ------------------------------------------------------------

def huella(spec_text: str) -> str:
    """Lo que el aprobador aprobo: los AC y el objetivo. El sello de gate.py no la cambia."""
    acs = spec_huella(spec_text).get("acs") or {}
    m = re.search(r"^##\s+Objetivo y cambio m[ií]nimo\b[^\n]*\n(.*?)(?=^##\s|\Z)", spec_text, re.M | re.S | re.I)
    base = "|".join(f"{k}={v}" for k, v in sorted(acs.items())) + "|" + (m.group(1).strip() if m else "")
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]


def ruta_aprobacion(p: dict, f: dict) -> Path:
    return p["docs"] / f"aprobacion-{f['id']}.md"


def leer_aprobacion(p: dict, f: dict) -> dict | None:
    r = ruta_aprobacion(p, f)
    if not r.is_file():
        return None
    texto = r.read_text(encoding="utf-8")
    ver = re.search(r"^Veredicto\s*:\s*`?(\w+)", texto, re.M | re.I)
    hue = re.search(r"^Huella\s*:\s*`?([0-9a-f]{16})", texto, re.M | re.I)
    filas = {}
    for ln in texto.splitlines():
        celdas = [c.strip() for c in ln.strip().strip("|").split("|")] if ln.strip().startswith("|") else []
        clave = re.sub(r"[`*]", "", celdas[0]).strip().lower() if celdas else ""
        if len(celdas) >= 3 and clave in CRITERIOS:
            filas[clave] = (re.sub(r"[`*]", "", celdas[1]).strip().lower(), " | ".join(celdas[2:]).strip())
    return {"veredicto": ver.group(1).lower() if ver else None, "huella": hue.group(1) if hue else None, "criterios": filas}


def problemas_aprobacion(p: dict, f: dict, spec_text: str) -> list[str]:
    """Por que el documento del aprobador no sirve como veredicto. Vacio: sirve (apruebe o rechace)."""
    a = leer_aprobacion(p, f)
    nombre = ruta_aprobacion(p, f).name
    if a is None:
        return [f"falta {nombre}: lanza un subagente aislado con `autonomia.py briefing --feature {f['id']}`"]
    out = []
    if a["veredicto"] not in ("aprobar", "rechazar"):
        out.append(f"{nombre} no dice `Veredicto: aprobar` o `Veredicto: rechazar`")
    if a["huella"] != huella(spec_text):
        out.append(f"{nombre} es de otra version del spec (huella {a['huella']}; el spec de hoy es {huella(spec_text)}): "
                   "el aprobador tiene que mirar el spec que se va a aprobar")
    for c in CRITERIOS:
        cumple, motivo = a["criterios"].get(c, (None, ""))
        if cumple not in ("si", "no"):
            out.append(f"{nombre}: falta la fila del criterio `{c}` con si o no")
        elif len(motivo) < 10:
            out.append(f"{nombre}: el criterio `{c}` no dice en que se basa")
        elif cumple == "no" and a["veredicto"] == "aprobar":
            out.append(f"{nombre}: dice aprobar con el criterio `{c}` en no")
    return out


def puede_aprobar_solo(p: dict, data: dict, f: dict, spec_text: str) -> list[str]:
    """Por que el aprobador NO puede reemplazar el SI de una persona para este spec. Vacio: puede."""
    import formal
    import interrogar
    out = []
    try:
        if not habilitada(data.get("rules")):
            return ["la autonomia no esta habilitada en este proyecto (rules.autonomia: la habilita una persona)"]
        n = nivel(data)
    except ValueError as exc:
        return [str(exc)]
    if n != "autonomo":
        faltan = falta_para_subir(data)
        out.append(f"el proyecto esta en nivel {n}, no autonomo" + (": falta " + "; ".join(faltan) if faltan else ""))
    critica, por_que = formal.es_critica(data, f, spec_text)
    if critica:
        out.append(f"#{f['id']} es de dominio critico ({por_que}): siempre la aprueba una persona")
    out += problemas_aprobacion(p, f, spec_text)
    a = leer_aprobacion(p, f)
    if a and a["veredicto"] == "rechazar":
        out.append("el aprobador rechazo el spec: se corrige o lo decide una persona")
    out += [f"interrogatorio: {x}" for x in interrogar.problemas(p, f)]
    return out


def anotar_decision_humana(p: dict, f: dict, spec_text: str, aprobo: bool) -> None:
    """La persona aprobo (o rechazo) un spec que el aprobador ya habia mirado: queda la coincidencia."""
    a = leer_aprobacion(p, f)
    if a is None or a["veredicto"] not in ("aprobar", "rechazar") or a["huella"] != huella(spec_text):
        return
    f["aprobador"] = {"veredicto": a["veredicto"], "huella": a["huella"], "at": now_iso(),
                      "coincide": (a["veredicto"] == "aprobar") == bool(aprobo)}


def anotar_revision(f: dict, veredicto: str) -> None:
    f.setdefault("revisiones", []).append({"veredicto": veredicto, "at": now_iso()})


# --- comandos ----------------------------------------------------------------

def lineas_estado(data: dict) -> list[str]:
    try:
        if not habilitada(data.get("rules")):
            return ["autonomia: no habilitada (rules.autonomia). Todo spec y toda ficha necesitan el SI de una persona."]
        m = metricas(data)
    except ValueError as exc:
        return [f"[!!] {exc}"]
    n = nivel(data)
    L = [f"autonomia: nivel {n.upper()}" + (f" desde {str((data.get('autonomia') or {}).get('desde'))[:10]}"
                                            if (data.get("autonomia") or {}).get("desde") else ""),
         f"  ultimas {m['ventana']} features cerradas con playbook: {m['limpias']} limpias, "
         f"{m['incidentes_en_ventana']} con incidente",
         f"  aprobador contra persona: {m['coincidencias']} coincidencias en {m['veredictos']} veredictos"]
    for fid, motivo in m["sucias"][:5]:
        L.append(f"    #{fid} no cuenta como limpia: {motivo}")
    faltan = falta_para_subir(data)
    if faltan:
        L.append(f"  para subir a {NIVELES[NIVELES.index(n) + 1]} falta: " + "; ".join(faltan))
    L.append("  siempre decide una persona: produccion y datos, PRD/SDD y reglas, dominio critico, e integrar (close --yes)")
    return L


def cmd_estado(a) -> None:
    print("\n".join(lineas_estado(load_backlog(paths()))))


def cmd_evaluar(a) -> None:
    p = paths()
    data = load_backlog(p)
    try:
        cambio = aplicar(p, data)
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    if cambio:
        save_backlog(p, data)
        print(f"[ok] autonomia: {cambio[0]} -> {cambio[1]} ({data['autonomia']['historial'][-1]['motivo']})")
    else:
        print(f"[i]  autonomia sin cambios: nivel {nivel(data)}")


def cmd_briefing(a) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    texto = sp.read_text(encoding="utf-8")
    import formal
    critica, por_que = formal.es_critica(data, f, texto)
    print("=" * 72)
    print("CONTEXTO PARA EL APROBADOR AISLADO (no escribio este spec ni lo va a implementar)")
    print("=" * 72)
    try:
        import modelo
        lineas_mod = modelo.lineas_modelo_gemini("aprobador")
        if lineas_mod:
            print("\n".join(lineas_mod))
    except Exception:
        pass
    print(f"""
Decides si el spec de la feature #{f['id']} ({f.get('name')}, tipo {f.get('kind') or 'feature'}) se puede
aprobar. Tu veredicto puede reemplazar el SI de una persona: si dudas, rechaza y di por que. Rechazar un
spec bueno cuesta una vuelta; aprobar uno malo cuesta una feature entera.

Lee el spec, el interrogatorio (docs/interrogatorio-{f['id']}.md) y el codigo que el spec dice tocar.
No lo corrijas ni lo reescribas.
""")
    if critica:
        print(f"[!] DOMINIO CRITICO ({por_que}): esta feature siempre la aprueba una persona. Tu veredicto solo informa.\n")
    print(f"Escribe docs/aprobacion-{f['id']}.md exactamente con esta forma:\n")
    print(f"# Aprobacion - Feature #{f['id']}\n\nHuella: {huella(texto)}\nVeredicto: <aprobar|rechazar>\n")
    print("| Criterio | Cumple | En que te basas |\n| --- | --- | --- |")
    for c, que in CRITERIOS.items():
        print(f"| {c} | <si|no> | <{que}> |")
    print("\n`aprobar` exige los cinco criterios en si. Cada fila dice en que te basas: una linea del spec, un "
          "archivo:linea del codigo o una objecion del interrogatorio.\n")
    print("-" * 72)
    print(f"SPEC ({sp.name})")
    print("-" * 72)
    print(texto)


def cmd_informe(a) -> None:
    data = load_backlog(paths())
    print("\n".join(lineas_estado(data)))
    solas = [f for f in data.get("features", []) if f.get("aprobacion_autonoma")]
    abiertas = [f for f in solas if f.get("status") != "done"]
    print(f"\naprobadas sin una persona: {len(solas)} ({len(abiertas)} sin cerrar todavia)")
    for f in abiertas:
        print(f"  #{f['id']} {f.get('name')} [{f.get('status')}] aprobada {str(f.get('aprobado_at'))[:16]} - "
              f"docs/aprobacion-{f['id']}.md. Integrarla la decide una persona (gate.py close --yes).")
    hist = (data.get("autonomia") or {}).get("historial") or []
    if hist:
        print("\ncambios de nivel:")
        for h in hist[-8:]:
            print(f"  {str(h['at'])[:16]}  {h['de']} -> {h['a']}: {h['motivo']}")


def cmd_incidente(a) -> None:
    if len(a.motivo.strip()) < 10:
        sys.exit("[!!] el motivo tiene que decir que paso")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    f.setdefault("incidentes", []).append({"tipo": a.tipo, "motivo": a.motivo.strip(), "por": getpass.getuser(),
                                           "at": now_iso()})
    bitacora(p, f"incidente en #{f['id']}: {a.tipo} - {a.motivo.strip()[:80]}")
    try:
        cambio = aplicar(p, data)
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    save_backlog(p, data)
    print(f"[ok] incidente anotado en #{f['id']} ({a.tipo})")
    if cambio:
        print(f"[!]  autonomia: {cambio[0]} -> {cambio[1]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nombre, fn in (("estado", cmd_estado), ("evaluar", cmd_evaluar), ("informe", cmd_informe)):
        sub.add_parser(nombre).set_defaults(fn=fn)
    s = sub.add_parser("briefing")
    s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_briefing)
    s = sub.add_parser("incidente")
    s.add_argument("--feature", required=True)
    s.add_argument("--tipo", required=True, choices=TIPOS_INCIDENTE)
    s.add_argument("--motivo", required=True)
    s.set_defaults(fn=cmd_incidente)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
