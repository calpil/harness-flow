#!/usr/bin/env python3
"""Lecciones que se repiten: una regla que ya fallo varias veces deja de ser un texto y pasa a ser un chequeo.

  aprendizaje.py auditar [--umbral 3]
  aprendizaje.py declarar --leccion <clase> --motivo "<por que no se puede medir>" --yes

Cada feature cierra con una leccion (`gate.py close --leccion <clase>`). Cuando la misma
clase se repite `umbral` veces (por defecto 3, o `rules.lecciones_umbral`), escribirla
otra vez no esta sirviendo. `auditar` lista esas clases y sale con 1 si alguna no tiene
un guardrail que la mida.

Una leccion queda cubierta cuando:
- hay un guardrail promovido desde ella (`guardrails.py promover --desde-skill <clase>`), o
- el usuario declaro que no se puede medir con un chequeo (`declarar --yes`, con el motivo).

En los proyectos con playbook, `gate.py close` no acepta otra vez una leccion repetida y
sin cubrir (decision del usuario, 2026-12-19).
"""
from __future__ import annotations

import argparse
import getpass
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import bitacora, load_backlog, now_iso, paths, save_backlog  # noqa: E402

UMBRAL = 3
SIN_LECCION = ("", "ninguna", None)


def umbral_de(rules: dict | None, pedido: int | None = None) -> int:
    v = pedido if pedido is not None else (rules or {}).get("lecciones_umbral", UMBRAL)
    if isinstance(v, bool) or not isinstance(v, int) or v < 2:
        raise ValueError(f"umbral de lecciones invalido ({v!r}): un entero de 2 o mas")
    return v


def conteo(data: dict) -> dict[str, list[str]]:
    """clase de leccion -> ids de las features que cerraron con ella."""
    out: dict[str, list[str]] = defaultdict(list)
    for f in data.get("features", []):
        if f.get("leccion") not in SIN_LECCION:
            out[str(f["leccion"])].append(str(f["id"]))
    return out


def cubiertas(p: dict, data: dict) -> dict[str, str]:
    """clase -> como esta cubierta (guardrail o declaracion)."""
    out = {}
    try:
        import guardrails
        for r in guardrails.cargar_config(p).get("reglas") or []:
            if isinstance(r, dict) and r.get("origen_skill") and r.get("activa", True) is not False:
                out[str(r["origen_skill"])] = f"guardrail {r.get('id')}"
    except Exception:
        pass
    for clase, d in (data.get("lecciones_sin_guardrail") or {}).items():
        out.setdefault(str(clase), f"declarada sin guardrail por {d.get('por')}: {d.get('motivo')}")
    return out


def repetidas(p: dict, data: dict, umbral: int | None = None) -> list[dict]:
    """[{clase, veces, features, cubierta}] de las lecciones que llegaron al umbral, la mas repetida primero."""
    u = umbral_de(data.get("rules"), umbral)
    cub = cubiertas(p, data)
    out = [{"clase": c, "veces": len(ids), "features": ids, "cubierta": cub.get(c)}
           for c, ids in conteo(data).items() if len(ids) >= u]
    return sorted(out, key=lambda x: (-x["veces"], x["clase"]))


def problema_al_cerrar(p: dict, data: dict, clase: str | None) -> str | None:
    """Por que `close` no acepta esta leccion otra vez. None: la acepta."""
    if clase in SIN_LECCION:
        return None
    u = umbral_de(data.get("rules"))
    veces = len(conteo(data).get(str(clase), []))
    if veces < u or cubiertas(p, data).get(str(clase)):
        return None
    return (f"la leccion '{clase}' ya cerro {veces} features y se sigue repitiendo: escribirla otra vez no la evita. "
            f"Conviertela en un chequeo (guardrails.py promover --desde-skill {clase} --id <id> --patron <regex> "
            "--mensaje \"...\" --yes) o, si no se puede medir, que el usuario lo declare "
            f"(aprendizaje.py declarar --leccion {clase} --motivo \"...\" --yes)")


def cmd_auditar(a) -> None:
    p = paths()
    data = load_backlog(p)
    try:
        filas = repetidas(p, data, a.umbral)
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    if not filas:
        print(f"[ok] ninguna leccion se repitio {umbral_de(data.get('rules'), a.umbral)} veces o mas")
        return
    sin = [x for x in filas if not x["cubierta"]]
    for x in filas:
        marca = "[ok]" if x["cubierta"] else "[!!]"
        print(f"{marca} {x['clase']}: {x['veces']} veces (#{', #'.join(x['features'][-6:])})"
              + (f" -> {x['cubierta']}" if x["cubierta"] else " -> sin chequeo que la mida"))
    if sin:
        print(f"\n     {len(sin)} leccion(es) repetidas sin guardrail: promuevelas (guardrails.py promover) o declaralas.")
        sys.exit(1)


def cmd_declarar(a) -> None:
    if not a.yes:
        sys.exit("[!!] declarar que una leccion no se puede medir es decision del usuario: muestrale cuantas veces "
                 "se repitio, preguntale, y solo con su SI corre esto con --yes")
    if len(a.motivo.strip()) < 15:
        sys.exit("[!!] el motivo tiene que explicar por que un chequeo no puede medirla")
    p = paths()
    data = load_backlog(p)
    if a.leccion not in conteo(data):
        sys.exit(f"[!!] ninguna feature cerro con la leccion '{a.leccion}'")
    data.setdefault("lecciones_sin_guardrail", {})[a.leccion] = {"motivo": a.motivo.strip(), "por": getpass.getuser(),
                                                                "at": now_iso()}
    save_backlog(p, data)
    bitacora(p, f"leccion '{a.leccion}' declarada sin guardrail: {a.motivo.strip()[:80]}")
    print(f"[ok] '{a.leccion}' queda declarada: no se exige un guardrail para ella")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("auditar")
    s.add_argument("--umbral", type=int)
    s.set_defaults(fn=cmd_auditar)
    s = sub.add_parser("declarar")
    s.add_argument("--leccion", required=True)
    s.add_argument("--motivo", required=True)
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_declarar)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
