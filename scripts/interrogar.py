#!/usr/bin/env python3
"""Interrogatorio: un subagente aislado cuestiona el spec y su diseño antes de aprobarlo.

  interrogar.py briefing --feature <id>     # el contexto para el subagente que interroga
  interrogar.py check    --feature <id>     # exit 1 si falta el interrogatorio o una respuesta

El subagente NO escribe el spec ni lo arregla: busca por donde se rompe y deja
docs/interrogatorio-<id>.md con una fila por objecion y la columna Respuesta vacia.
Quien escribe el spec responde cada una: cambia el spec, o dice por que no aplica.

`gate.py approve-spec` lo exige cuando la feature cruza servicios o el spec trae
decisiones abiertas (features con playbook; decision del usuario, 2026-12-19).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, load_backlog, paths, spec_path  # noqa: E402

SEVERIDADES = ("bloqueante", "mayor", "menor")
MINIMO = 3
PENDIENTE = re.compile(r"^\s*(?:pendiente|tbd|todo|-+|\.+|n/?a)?\s*$", re.I)


def ruta(p: dict, f: dict) -> Path:
    return p["docs"] / f"interrogatorio-{f['id']}.md"


def filas(texto: str) -> list[dict]:
    """Las objeciones de la tabla: [{n, objecion, severidad, respuesta}]."""
    out = []
    for ln in texto.splitlines():
        if not ln.strip().startswith("|"):
            continue
        celdas = [c.strip() for c in ln.strip().strip("|").split("|")]
        if len(celdas) < 4 or not re.fullmatch(r"\d+", celdas[0]):
            continue
        out.append({"n": int(celdas[0]), "objecion": celdas[1],
                    "severidad": re.sub(r"[`*]", "", celdas[2]).strip().lower(),
                    "respuesta": " | ".join(celdas[3:]).strip()})
    return out


def problemas(p: dict, f: dict) -> list[str]:
    """Por que el interrogatorio no alcanza para aprobar el spec. Vacio: alcanza."""
    r = ruta(p, f)
    if not r.is_file():
        return [f"falta {r.name}: lanza un subagente aislado con `interrogar.py briefing --feature {f['id']}` "
                "y responde sus objeciones"]
    fs = filas(r.read_text(encoding="utf-8"))
    out = []
    if len(fs) < MINIMO:
        out.append(f"{r.name} trae {len(fs)} objecion(es): un interrogatorio que no encuentra al menos {MINIMO} "
                   "no cuestiono el diseño")
    for x in fs:
        if x["severidad"] not in SEVERIDADES:
            out.append(f"{r.name} objecion {x['n']}: severidad '{x['severidad']}' no vale ({' / '.join(SEVERIDADES)})")
        if len(x["objecion"]) < 15:
            out.append(f"{r.name} objecion {x['n']}: no dice que se rompe ni cuando")
        if PENDIENTE.match(x["respuesta"]) or len(x["respuesta"]) < 10:
            out.append(f"{r.name} objecion {x['n']} ({x['severidad']}) sin respuesta: cambia el spec y di que "
                       "cambiaste, o di por que no aplica")
    return out


def cmd_briefing(a) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    print("=" * 72)
    print("CONTEXTO PARA EL SUBAGENTE QUE INTERROGA (aislado: no escribio este spec)")
    print("=" * 72)
    try:
        import modelo
        lineas_mod = modelo.lineas_modelo_gemini("interrogador")
        if lineas_mod:
            print("\n".join(lineas_mod))
    except Exception:
        pass
    print(f"""
Tu trabajo es encontrar por donde se rompe el spec de la feature #{f['id']} ({f.get('name')},
tipo {f.get('kind') or 'feature'}) ANTES de que alguien lo construya. No lo arregles ni lo reescribas.

Busca, en este orden:
1. Supuestos sin comprobar: lo que el spec da por cierto del codigo o de otro servicio. Abre el codigo y mira.
2. Casos que no cubre: entradas vacias, duplicadas, concurrentes, fuera de orden, sin permiso, a medias.
3. Fallas entre servicios: que pasa si el otro lado no responde, responde tarde o responde dos veces.
4. Diseño: una interfaz que expone de mas, una dependencia en el sentido equivocado, una alternativa mas
   simple que el spec descarto sin medir. Contrastalo con el SDD y con la norma del stack de cada repo.
5. AC que no prueban lo que dicen: un comando que pasaria aunque la feature no existiera.

Escribe {ruta(p, f).name} en docs/ con esta forma, una fila por objecion, al menos {MINIMO}, la
columna Respuesta VACIA (la llena quien escribe el spec):

# Interrogatorio - Feature #{f['id']}

| # | Objecion | Severidad | Respuesta |
| --- | --- | --- | --- |
| 1 | <que se rompe, con que entrada o en que momento, y donde lo viste (archivo:linea si aplica)> | bloqueante | |

Severidad: bloqueante (el diseño no funciona asi), mayor (funciona pero falla en un caso real) o menor.
Una objecion concreta vale mas que diez genericas: "no maneja errores" no sirve; "si el servicio de pagos
responde 409 por reintento, AC-2 crea dos cobros" si.
""")
    import playbook
    try:
        pasos = playbook.seccion(f.get("kind") or "feature", "leader")
        print(f"LO QUE EL PLAYBOOK {str(f.get('kind') or 'feature').upper()} PIDE DEL SPEC:")
        print("\n".join(f"  {x.strip()}" for x in pasos))
        print()
    except ValueError:
        pass
    sdd = p["docs"] / "sdd.md"
    if sdd.is_file():
        print(f"SDD del proyecto: {sdd} (las D-n que el spec dice aplicar se leen ahi)\n")
    print("-" * 72)
    print(f"SPEC ({sp.name})")
    print("-" * 72)
    print(sp.read_text(encoding="utf-8"))


def cmd_check(a) -> None:
    p = paths()
    f = get_feature(load_backlog(p), a.feature)
    ps = problemas(p, f)
    if ps:
        print(f"[!!] interrogatorio de #{f['id']}:")
        for x in ps:
            print(f"     - {x}")
        sys.exit(1)
    fs = filas(ruta(p, f).read_text(encoding="utf-8"))
    print(f"[ok] interrogatorio de #{f['id']}: {len(fs)} objeciones, todas con respuesta")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for nombre, fn in (("briefing", cmd_briefing), ("check", cmd_check)):
        s = sub.add_parser(nombre)
        s.add_argument("--feature", required=True)
        s.set_defaults(fn=fn)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
