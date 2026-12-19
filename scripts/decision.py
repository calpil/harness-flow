#!/usr/bin/env python3
"""Bitacora de decisiones de implementacion: lo que se decidio mientras se construia y por que.

  decision.py anotar --feature <id> --titulo "<que se decidio>" --porque "<motivo>"
                     [--alternativa "<lo que se descarto>"] [--se-aparta spec|sdd --de "AC-2"|"D-3"]
  decision.py lista  --feature <id> [--tsv]

Cada decision queda en el backlog de la feature (`decisiones_impl`, con id DI-n,
quien y cuando), es decir, en Firestore con su historial. El briefing del revisor
las lista. Una que se aparta del spec o del SDD (`--se-aparta`) exige respuesta:
`gate.py revision` no sella un approved si el review no la nombra (decision del
usuario, 2026-12-19).

No confundir con las decisiones de diseño abiertas del spec (DA-n, arena.py) ni
con las decisiones de arquitectura del SDD (D-n).
"""
from __future__ import annotations

import argparse
import getpass
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, load_backlog, now_iso, paths, save_backlog  # noqa: E402

APARTA = ("spec", "sdd")


def de_la_feature(f: dict) -> list[dict]:
    return list(f.get("decisiones_impl") or [])


def sin_respuesta(f: dict, review_text: str) -> list[dict]:
    """Las decisiones que se apartan del spec o del SDD y que el review no nombra."""
    return [d for d in de_la_feature(f)
            if d.get("se_aparta") and not re.search(rf"\b{re.escape(d['id'])}\b", review_text or "")]


def lineas(f: dict) -> list[str]:
    out = []
    for d in de_la_feature(f):
        ap = d.get("se_aparta")
        marca = f"  [se aparta del {ap['de']}: {ap['ref']}]" if ap else ""
        out.append(f"{d['id']}: {d['titulo']}{marca}")
        out.append(f"      por que: {d['porque']}")
        if d.get("alternativa"):
            out.append(f"      descartado: {d['alternativa']}")
    return out


def cmd_anotar(a) -> None:
    if len(a.titulo.strip()) < 8 or len(a.porque.strip()) < 10:
        sys.exit("[!!] la decision necesita un titulo y un motivo que se entiendan solos")
    if bool(a.se_aparta) != bool(a.de):
        sys.exit("[!!] --se-aparta spec|sdd va con --de \"<AC-n o D-n del que se aparta>\"")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    lista = f.setdefault("decisiones_impl", [])
    n = 1 + max((int(d["id"].split("-")[1]) for d in lista), default=0)
    d = {"id": f"DI-{n}", "titulo": a.titulo.strip(), "porque": a.porque.strip(),
         "alternativa": (a.alternativa or "").strip() or None,
         "se_aparta": {"de": a.se_aparta, "ref": a.de.strip()} if a.se_aparta else None,
         "por": getpass.getuser(), "at": now_iso()}
    lista.append(d)
    save_backlog(p, data)
    print(f"[ok] {d['id']} anotada en #{f['id']}: {d['titulo']}")
    if d["se_aparta"]:
        print(f"     Se aparta del {a.se_aparta} ({a.de}): el review tiene que responder por {d['id']}.")


def cmd_lista(a) -> None:
    f = get_feature(load_backlog(paths()), a.feature)
    ds = de_la_feature(f)
    if a.tsv:
        print("id\tat\tpor\ttitulo\tporque\talternativa\tse_aparta_de\tref")
        for d in ds:
            ap = d.get("se_aparta") or {}
            print("\t".join(str(x or "").replace("\t", " ").replace("\n", " ") for x in (
                d["id"], d["at"], d["por"], d["titulo"], d["porque"], d.get("alternativa"), ap.get("de"), ap.get("ref"))))
        return
    if not ds:
        print(f"[i]  #{f['id']} no tiene decisiones de implementacion anotadas")
        return
    print("\n".join(lineas(f)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("anotar")
    s.add_argument("--feature", required=True)
    s.add_argument("--titulo", required=True)
    s.add_argument("--porque", required=True)
    s.add_argument("--alternativa")
    s.add_argument("--se-aparta", choices=APARTA, dest="se_aparta")
    s.add_argument("--de")
    s.set_defaults(fn=cmd_anotar)
    s = sub.add_parser("lista")
    s.add_argument("--feature", required=True)
    s.add_argument("--tsv", action="store_true")
    s.set_defaults(fn=cmd_lista)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
