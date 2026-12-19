#!/usr/bin/env python3
"""Dominio critico: las features de pagos, cobros y folios declaran sus propiedades y las comprueban.

  formal.py estado --feature <id>
  formal.py marcar --feature <id> (--critica | --no-critica) --motivo "<por que>" --yes
  formal.py guia

Una feature es de dominio critico si su nombre o sus microservicios nombran una de
las palabras de `rules.dominio_critico` (por defecto: pago, pagos, cobro, cobros,
folio, folios; una lista vacia apaga la deteccion), o si el usuario la marco a mano.

En esas features, y solo en esas (decision del usuario, 2026-12-19):
- el spec trae `## Propiedades` con lo que nunca puede pasar (`- P-1: un folio no se asigna dos veces`);
- al menos un AC `[formal]` las comprueba con un comando: un verificador de modelos
  (TLC sobre TLA+), una prueba (Lean) o un test de propiedades que genere los casos;
- nunca se aprueban sin una persona, sea cual sea el nivel de autonomia.

Rige en los proyectos con playbook. `formal.py guia` dice que cuenta como comprobacion.
"""
from __future__ import annotations

import argparse
import getpass
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (ac_comandos, get_feature, load_backlog, micros_declarados, now_iso, paths,  # noqa: E402
                   save_backlog, spec_ac_lineas, spec_path)

PALABRAS = ("pago", "pagos", "cobro", "cobros", "folio", "folios")
FORMAL_RE = re.compile(r"\[formal\]", re.I)
PROPIEDAD_RE = re.compile(r"^\s*[-*]\s*(P-\d+)\s*:\s*(.+)$", re.M)

GUIA = """Que cuenta como comprobacion de una propiedad, de mas a menos fuerte:

1. Verificador de modelos: un modelo TLA+ del protocolo (estados, acciones y la propiedad como
   invariante) que TLC recorre entero. Sirve para concurrencia, reintentos y orden de mensajes.
   Comando del AC: el que corre TLC sobre el modelo y sale con 0 si no hay contraejemplo.
2. Prueba: la propiedad demostrada en Lean u otro asistente. Comando del AC: el que compila la prueba.
3. Test de propiedades: un test que GENERA casos (entradas, intercalados, reintentos) y afirma la
   propiedad en todos, con la semilla fija para poder repetir un fallo. Es lo minimo aceptable.

Que NO cuenta: un test con tres ejemplos escritos a mano, o un comentario que dice que es idempotente.

Propiedades tipicas del dominio:
- Unicidad: un folio no se asigna dos veces, ni con dos pedidos simultaneos.
- Idempotencia: reintentar un cobro con la misma clave no cobra dos veces.
- Conservacion: lo cobrado, lo reembolsado y el saldo siempre cuadran.
- Sin huecos, o con huecos declarados: que pasa con un folio tomado si la operacion falla despues.
- Orden: un reembolso nunca se procesa antes que su cobro.

El modelo o el test vive en el repo, junto al codigo que modela, y el AC [formal] lo nombra."""


def _plano(texto: str) -> str:
    sin = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode("ascii")
    return sin.lower()


def palabras_de(rules: dict | None) -> tuple[str, ...]:
    v = (rules or {}).get("dominio_critico", list(PALABRAS))
    if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
        raise ValueError(f"rules.dominio_critico invalido ({v!r}): una lista de palabras, o [] para apagarlo")
    return tuple(_plano(x) for x in v if x.strip())


def es_critica(data: dict, f: dict) -> tuple[bool, str]:
    """(es de dominio critico, por que)."""
    marca = f.get("critica")
    if isinstance(marca, dict) and isinstance(marca.get("valor"), bool):
        return marca["valor"], f"marcada por {marca.get('por')}: {marca.get('motivo')}"
    texto = _plano(" ".join([str(f.get("name") or ""), *micros_declarados(f)]))
    for w in palabras_de(data.get("rules")):
        if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", texto):
            return True, f"su nombre o sus servicios nombran '{w}'"
    return False, ""


def propiedades(spec_text: str) -> dict[str, str]:
    m = re.search(r"^##\s+Propiedades\b[^\n]*\n(.*?)(?=^##\s|\Z)", spec_text or "", re.M | re.S | re.I)
    if not m:
        return {}
    cuerpo = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S)
    return {pid: re.sub(r"<[^>\n]*>", "", txt).strip() for pid, txt in PROPIEDAD_RE.findall(cuerpo)}


def acs_formales(spec_text: str) -> dict[str, str | None]:
    cmds = ac_comandos(spec_text)
    return {ac: cmds.get(ac) for ac, linea in spec_ac_lineas(spec_text).items() if FORMAL_RE.search(linea)}


def problemas_spec(data: dict, f: dict, spec_text: str) -> list[str]:
    """Lo que el dominio critico exige del spec. Vacio si la feature no es critica o cumple."""
    critica, por_que = es_critica(data, f)
    if not critica:
        return []
    out = []
    props = propiedades(spec_text)
    if not props:
        out.append(f"dominio critico ({por_que}): el spec necesita `## Propiedades` con lo que nunca puede pasar "
                   "(- P-1: un folio no se asigna dos veces)")
    out += [f"{pid} no dice una propiedad comprobable" for pid, txt in props.items() if len(txt) < 15]
    formales = acs_formales(spec_text)
    if not formales:
        out.append(f"dominio critico ({por_que}): hace falta un AC `[formal]` cuyo comando compruebe las propiedades "
                   "(formal.py guia dice que cuenta)")
    out += [f"{ac} [formal] no declara comando: no hay nada que verify pueda correr" for ac, c in formales.items() if not c]
    return out


def cmd_estado(a) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    critica, por_que = es_critica(data, f)
    if not critica:
        print(f"[i]  #{f['id']} no es de dominio critico (palabras: {', '.join(palabras_de(data.get('rules'))) or 'ninguna'})")
        return
    print(f"[!]  #{f['id']} es de DOMINIO CRITICO: {por_que}")
    print("     Siempre la aprueba una persona, y su spec declara y comprueba sus propiedades.")
    sp = spec_path(p, f)
    if sp.exists():
        texto = sp.read_text(encoding="utf-8")
        for pid, txt in propiedades(texto).items():
            print(f"     {pid}: {txt}")
        faltas = problemas_spec(data, f, texto)
        for x in faltas:
            print(f"[!!] {x}")
        if faltas:
            sys.exit(1)


def cmd_marcar(a) -> None:
    if not a.yes:
        sys.exit("[!!] decir si una feature es o no de dominio critico es decision del usuario: preguntale y, "
                 "solo con su SI, corre esto con --yes")
    if len(a.motivo.strip()) < 15:
        sys.exit("[!!] el motivo tiene que explicar por que")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    f["critica"] = {"valor": bool(a.critica), "motivo": a.motivo.strip(), "por": getpass.getuser(), "at": now_iso()}
    save_backlog(p, data)
    print(f"[ok] #{f['id']} queda {'como' if a.critica else 'fuera del'} dominio critico")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("estado")
    s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_estado)
    s = sub.add_parser("marcar")
    s.add_argument("--feature", required=True)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--critica", action="store_true")
    g.add_argument("--no-critica", action="store_true", dest="no_critica")
    s.add_argument("--motivo", required=True)
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_marcar)
    s = sub.add_parser("guia")
    s.set_defaults(fn=lambda a: print(GUIA))
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
