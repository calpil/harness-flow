#!/usr/bin/env python3
"""Optimizacion medida: un comando fijo, varias repeticiones y cada intento aceptado o revertido por su numero.

  optimizar.py iniciar --feature <id> --comando "<cmd>" [--metrica "<regex con un grupo>"] [--mayor-es-mejor]
                       [--objetivo <numero>] [--repeticiones 5]
  optimizar.py intento --feature <id> --nota "<que cambiaste>"
  optimizar.py estado  --feature <id> [--markdown]

`iniciar` mide la linea de base en el worktree de la feature, antes de tocar nada, y
deja fijos el comando, la metrica y las repeticiones: todos los intentos se miden igual.
Sin --metrica se mide el tiempo de pared del comando, en segundos.

`intento` mide el arbol tal como esta y lo compara con el mejor hasta ahora. Se acepta
si mejora mas que el ruido de las mediciones (la mitad del rango entre repeticiones);
si no, dice que lo reviertas. No revierte nada por su cuenta.

En los proyectos con playbook, `gate.py revision` exige este registro para un AC
`[rendimiento]`: linea de base con 3 repeticiones o mas, un intento aceptado y, si hay
objetivo, cumplido (decision del usuario, 2026-12-19). `estado --markdown` imprime la
seccion `## Medicion` para la evidencia.
"""
from __future__ import annotations

import argparse
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, git, load_backlog, now_iso, paths, save_backlog  # noqa: E402

MIN_REPETICIONES = 3


def medir(cmd: str, cwd: Path, repeticiones: int, metrica: str | None, timeout: int) -> dict:
    """{valores, mediana, ruido, errores}. Una corrida con exit distinto de 0 o sin numero es un error."""
    rx = re.compile(metrica) if metrica else None
    valores, errores = [], []
    for i in range(repeticiones):
        t0 = time.monotonic()
        try:
            r = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            errores.append(f"corrida {i + 1}: TIMEOUT tras {timeout}s")
            continue
        seg = time.monotonic() - t0
        if r.returncode != 0:
            errores.append(f"corrida {i + 1}: exit {r.returncode}")
            continue
        if rx is None:
            valores.append(round(seg, 4))
            continue
        hallados = rx.findall(r.stdout + r.stderr)
        try:
            ultimo = hallados[-1] if isinstance(hallados[-1], str) else hallados[-1][0]
            valores.append(float(str(ultimo).replace(",", ".")))
        except (IndexError, ValueError):
            errores.append(f"corrida {i + 1}: la salida no trae el numero de la metrica")
    return {"valores": valores, "mediana": statistics.median(valores) if valores else None,
            "ruido": round((max(valores) - min(valores)) / 2, 6) if valores else None, "errores": errores}


def _arbol(f: dict, micro: str | None = None) -> Path:
    filas = (f.get("multi_repo") or {}).get("repos") or []
    if filas:
        micro = micro or (f.get("optimizacion") or {}).get("repo") or (str(filas[0]["microservicio"]) if len(filas) == 1 else None)
        fila = next((x for x in filas if str(x.get("microservicio")) == micro), None)
        if fila is None:
            sys.exit(f"[!!] #{f['id']} abarca varios repos: di en cual se mide con --repo "
                     f"({', '.join(str(x.get('microservicio')) for x in filas)})")
        wt = fila.get("worktree")
    else:
        wt = f.get("worktree")
    if not wt or not Path(wt).is_dir():
        sys.exit(f"[!!] #{f['id']} no tiene worktree en esta maquina: la optimizacion se mide en el arbol de la feature")
    return Path(wt)


def _mejora(o: dict, antes: float, ahora: float) -> float:
    """Cuanto mejoro, en positivo, segun el sentido de la metrica."""
    return (ahora - antes) if o.get("mayor_es_mejor") else (antes - ahora)


def cumple_objetivo(o: dict, valor: float | None) -> bool | None:
    if o.get("objetivo") is None or valor is None:
        return None
    return valor >= o["objetivo"] if o.get("mayor_es_mejor") else valor <= o["objetivo"]


def problemas(f: dict) -> list[str]:
    """Por que el registro de optimizacion no alcanza para un AC [rendimiento]. Vacio: alcanza."""
    o = f.get("optimizacion")
    if not o:
        return [f"un AC [rendimiento] exige la optimizacion medida: optimizar.py iniciar --feature {f['id']} "
                "--comando \"...\" antes de tocar el codigo, y un intento por cambio"]
    out = []
    base = o.get("base") or {}
    if len(base.get("valores") or []) < MIN_REPETICIONES:
        out.append(f"la linea de base tiene {len(base.get('valores') or [])} repeticion(es): hacen falta {MIN_REPETICIONES} "
                   "para distinguir una mejora del ruido")
    aceptados = [i for i in o.get("intentos") or [] if i.get("aceptado")]
    if not aceptados:
        out.append("ningun intento mejoro la linea de base mas que el ruido: no hay optimizacion que entregar")
    elif cumple_objetivo(o, aceptados[-1]["mediana"]) is False:
        out.append(f"el mejor intento ({aceptados[-1]['mediana']}) no llega al objetivo ({o['objetivo']})")
    return out


def markdown(o: dict) -> list[str]:
    aceptados = [i for i in o.get("intentos") or [] if i.get("aceptado")]
    final = aceptados[-1] if aceptados else None
    unidad = "s" if not o.get("metrica") else ""
    L = ["## Medicion", "", f"Comando: `{o['comando']}`" + (f" · metrica: `{o['metrica']}`" if o.get("metrica") else
         " · metrica: tiempo de pared") + f" · {o['repeticiones']} repeticiones, mediana.", "",
         f"- Antes: {o['base']['mediana']}{unidad} (ruido ±{o['base']['ruido']})"]
    if final:
        L.append(f"- Despues: {final['mediana']}{unidad} (ruido ±{final['ruido']})")
    if o.get("objetivo") is not None:
        L.append(f"- Objetivo: {'>=' if o.get('mayor_es_mejor') else '<='} {o['objetivo']}")
    L += ["", "| Intento | Cambio | Mediana | Resultado |", "| --- | --- | --- | --- |"]
    for i in o.get("intentos") or []:
        L.append(f"| {i['n']} | {i['nota']} | {i['mediana']} | {'aceptado' if i['aceptado'] else 'revertir: ' + i['motivo']} |")
    return L


def cmd_iniciar(a) -> None:
    if a.repeticiones < MIN_REPETICIONES:
        sys.exit(f"[!!] con menos de {MIN_REPETICIONES} repeticiones no se distingue una mejora del ruido")
    if a.metrica:
        try:
            if re.compile(a.metrica).groups < 1:
                sys.exit("[!!] --metrica necesita un grupo que capture el numero, por ejemplo 'ops/s: ([\\d.]+)'")
        except re.error as exc:
            sys.exit(f"[!!] --metrica no es una expresion regular valida: {exc}")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    if f.get("optimizacion") and not a.reiniciar:
        sys.exit(f"[!!] #{f['id']} ya tiene una optimizacion en curso; cambiar el comando a mitad de camino hace "
                 "incomparables los intentos. Si de verdad empiezas de nuevo: --reiniciar")
    arbol = _arbol(f, a.repo)
    timeout = int((data.get("rules") or {}).get("verify_timeout_segundos", 900))
    base = medir(a.comando, arbol, a.repeticiones, a.metrica, timeout)
    if base["errores"]:
        sys.exit("[!!] la linea de base no se pudo medir limpia:\n" + "".join(f"     - {e}\n" for e in base["errores"])
                 + "     Un comando que falla a veces no sirve de vara: arreglalo antes de optimizar.")
    _, head = git(["rev-parse", "HEAD"], arbol)
    f["optimizacion"] = {"comando": a.comando, "metrica": a.metrica, "mayor_es_mejor": bool(a.mayor_es_mejor),
                         "objetivo": a.objetivo, "repeticiones": a.repeticiones, "repo": a.repo,
                         "base": dict(base, head=head.strip(), at=now_iso()), "intentos": []}
    save_backlog(p, data)
    print(f"[ok] linea de base de #{f['id']}: mediana {base['mediana']} (ruido ±{base['ruido']}, "
          f"{a.repeticiones} repeticiones)")
    print(f"     Un cambio a la vez, y despues de cada uno: optimizar.py intento --feature {f['id']} --nota \"...\"")


def cmd_intento(a) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    o = f.get("optimizacion")
    if not o:
        sys.exit(f"[!!] #{f['id']} no tiene linea de base: optimizar.py iniciar ...")
    arbol = _arbol(f)
    timeout = int((data.get("rules") or {}).get("verify_timeout_segundos", 900))
    m = medir(o["comando"], arbol, o["repeticiones"], o.get("metrica"), timeout)
    aceptados = [i for i in o["intentos"] if i.get("aceptado")]
    mejor = aceptados[-1] if aceptados else o["base"]
    if m["errores"] or m["mediana"] is None:
        aceptado, motivo = False, "el comando fallo: " + "; ".join(m["errores"][:2])
    else:
        ruido = max(m["ruido"] or 0, mejor.get("ruido") or 0)
        mejora = _mejora(o, mejor["mediana"], m["mediana"])
        aceptado = mejora > ruido
        motivo = "" if aceptado else (f"la diferencia ({round(mejora, 6)}) no supera el ruido (±{ruido})"
                                      if mejora > 0 else f"empeoro o quedo igual ({round(mejora, 6)})")
    _, head = git(["rev-parse", "HEAD"], arbol)
    _, sucio = git(["status", "--porcelain"], arbol)
    o["intentos"].append({"n": len(o["intentos"]) + 1, "nota": a.nota.strip(), "valores": m["valores"],
                          "mediana": m["mediana"], "ruido": m["ruido"], "aceptado": aceptado, "motivo": motivo,
                          "head": head.strip(), "sin_commit": bool(sucio.strip()), "at": now_iso()})
    save_backlog(p, data)
    if aceptado:
        print(f"[ok] intento {len(o['intentos'])} ACEPTADO: {mejor['mediana']} -> {m['mediana']}")
        cumple = cumple_objetivo(o, m["mediana"])
        if cumple is not None:
            print(f"     objetivo {o['objetivo']}: {'cumplido' if cumple else 'todavia no'}")
    else:
        print(f"[!!] intento {len(o['intentos'])} NO mejora: {motivo}. Revierte ese cambio antes del siguiente.")
        sys.exit(1)


def cmd_estado(a) -> None:
    f = get_feature(load_backlog(paths()), a.feature)
    o = f.get("optimizacion")
    if not o:
        print(f"[i]  #{f['id']} no tiene optimizacion registrada")
        return
    print("\n".join(markdown(o)))
    if not a.markdown:
        for x in problemas(f):
            print(f"[!]  {x}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("iniciar")
    s.add_argument("--feature", required=True)
    s.add_argument("--comando", required=True)
    s.add_argument("--metrica")
    s.add_argument("--mayor-es-mejor", action="store_true", dest="mayor_es_mejor")
    s.add_argument("--objetivo", type=float)
    s.add_argument("--repeticiones", type=int, default=5)
    s.add_argument("--reiniciar", action="store_true")
    s.add_argument("--repo", help="en una feature multi-repo: el microservicio donde se mide")
    s.set_defaults(fn=cmd_iniciar)
    s = sub.add_parser("intento")
    s.add_argument("--feature", required=True)
    s.add_argument("--nota", required=True)
    s.set_defaults(fn=cmd_intento)
    s = sub.add_parser("estado")
    s.add_argument("--feature", required=True)
    s.add_argument("--markdown", action="store_true")
    s.set_defaults(fn=cmd_estado)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
