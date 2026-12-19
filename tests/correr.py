#!/usr/bin/env python3
"""Corre la suite del arnes con un proceso por modulo de test, varios a la vez.

  python tests/correr.py [-j N] [--solo <texto>] [--serie] [--lentos N] [--dir <carpeta>]

La suite en serie (`python -m unittest discover -s tests`) tarda mas de media hora:
casi todos los tests arman un repo git temporal y corren los scripts del arnes como
procesos. Cada modulo usa sus propias carpetas temporales, asi que pueden correr a la
vez. Este corredor:

- lanza `python -m unittest <modulo>` por cada tests/test_*.py, con `-j` procesos a la vez
  (por defecto, los nucleos de rendimiento de la maquina, hasta 8);
- empieza por los modulos mas lentos, segun la corrida anterior (~/.harness-flow/suite-tiempos.json);
- corre al final y de a uno los modulos de `SOLOS`, que miran procesos de la maquina;
- deja la salida completa de cada modulo en una carpeta temporal y muestra los FAIL y ERROR;
- activa el toolchain de frontend si esta instalado en ~/.harness-flow/frontend-toolchain.

Sale con 1 si algun modulo falla. El total de tests tiene que coincidir con el de la
suite en serie: si un modulo no se pudo importar, cuenta como fallo y se dice.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TIEMPOS = Path.home() / ".harness-flow" / "suite-tiempos.json"
TOOLCHAIN = Path.home() / ".harness-flow" / "frontend-toolchain"
# Modulos que no comparten la maquina con otros: listan o terminan procesos por nombre.
SOLOS = ("test_cbm_procesos",)


def procesos_por_defecto() -> int:
    try:
        r = subprocess.run(["sysctl", "-n", "hw.perflevel0.physicalcpu"], capture_output=True, text=True, timeout=5)
        n = int(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else 0
    except (OSError, ValueError, subprocess.SubprocessError):
        n = 0
    return max(1, min(8, n or (os.cpu_count() or 2) // 2))


def entorno() -> dict:
    env = dict(os.environ)
    modulos = TOOLCHAIN / "node_modules"
    if modulos.is_dir() and not env.get("HARNESS_TEST_FRONTEND_MODULES"):
        env["HARNESS_TEST_FRONTEND_MODULES"] = str(modulos)
        node = modulos / "node" / "bin"
        if node.is_dir():
            env["PATH"] = f"{node}{os.pathsep}{env.get('PATH', '')}"
    return env


def tiempos_previos() -> dict[str, float]:
    try:
        d = json.loads(TIEMPOS.read_text(encoding="utf-8"))
        return {k: float(v) for k, v in d.items()} if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def correr_modulo(modulo: str, carpeta: Path, registros: Path, env: dict) -> dict:
    t0 = time.monotonic()
    r = subprocess.run([sys.executable, "-m", "unittest", modulo], cwd=str(carpeta), capture_output=True, text=True,
                       env=env, encoding="utf-8", errors="replace")
    seg = time.monotonic() - t0
    salida = r.stdout + r.stderr
    (registros / f"{modulo}.log").write_text(salida, encoding="utf-8")
    m = re.search(r"^Ran (\d+) tests? in", salida, re.M)
    sk = re.search(r"skipped=(\d+)", salida)
    return {"modulo": modulo, "exit": r.returncode, "tests": int(m.group(1)) if m else 0, "segundos": seg,
            "saltados": int(sk.group(1)) if sk else 0, "sin_resultado": m is None,
            "rotos": [ln for ln in salida.splitlines() if ln.startswith(("FAIL:", "ERROR:"))]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-j", "--procesos", type=int, default=procesos_por_defecto())
    ap.add_argument("--solo", help="solo los modulos cuyo nombre contiene este texto")
    ap.add_argument("--serie", action="store_true", help="un modulo a la vez (para descartar que un fallo sea por correr juntos)")
    ap.add_argument("--lentos", type=int, default=8, help="cuantos modulos lentos listar al final")
    ap.add_argument("--dir", default=str(AQUI), help="carpeta con los test_*.py (por defecto, la de este archivo)")
    a = ap.parse_args()

    carpeta = Path(a.dir).resolve()
    modulos = sorted(p.stem for p in carpeta.glob("test_*.py") if not a.solo or a.solo in p.stem)
    if not modulos:
        print(f"[!!] ningun modulo de test en {carpeta}" + (f" con '{a.solo}'" if a.solo else ""))
        return 1
    previos = tiempos_previos()
    modulos.sort(key=lambda m: -previos.get(m, 1e9))          # los lentos y los nunca medidos, primero
    aparte = [m for m in modulos if m in SOLOS]
    juntos = [m for m in modulos if m not in SOLOS]
    n = 1 if a.serie else max(1, a.procesos)
    registros = Path(tempfile.mkdtemp(prefix="harness-suite-"))
    env = entorno()
    print(f"{len(modulos)} modulos, {n} a la vez" + (f"; {len(aparte)} al final, de a uno" if aparte and n > 1 else "")
          + f". Salidas en {registros}")
    t0 = time.monotonic()
    resultados = []

    def anotar(res: dict) -> None:
        resultados.append(res)
        marca = "ok  " if res["exit"] == 0 and not res["sin_resultado"] else "FALLA"
        print(f"  {marca} {res['modulo']:44} {res['tests']:4} tests  {res['segundos']:6.1f}s  "
              f"[{len(resultados)}/{len(modulos)}]", flush=True)

    with ThreadPoolExecutor(max_workers=n) as pool:
        for fut in as_completed([pool.submit(correr_modulo, m, carpeta, registros, env) for m in juntos]):
            anotar(fut.result())
    for m in aparte:
        anotar(correr_modulo(m, carpeta, registros, env))
    pared = time.monotonic() - t0

    malos = [r for r in resultados if r["exit"] != 0 or r["sin_resultado"]]
    total = sum(r["tests"] for r in resultados)
    suma = sum(r["segundos"] for r in resultados)
    if not a.solo and carpeta == AQUI:
        try:
            TIEMPOS.parent.mkdir(parents=True, exist_ok=True)
            TIEMPOS.write_text(json.dumps({r["modulo"]: round(r["segundos"], 1) for r in resultados}, indent=1), encoding="utf-8")
        except OSError:
            pass
    print(f"\n{total} tests en {len(resultados)} modulos: {pared / 60:.1f} min de reloj "
          f"({suma / 60:.1f} min sumando los modulos; {sum(r['saltados'] for r in resultados)} saltados)")
    if a.lentos:
        print("mas lentos: " + ", ".join(f"{r['modulo']} {r['segundos']:.0f}s"
                                         for r in sorted(resultados, key=lambda r: -r["segundos"])[:a.lentos]))
    if not malos:
        print("OK")
        return 0
    print(f"\nFALLARON {len(malos)} modulo(s):")
    for r in sorted(malos, key=lambda r: r["modulo"]):
        motivo = "no llego a correr (error al importar o proceso cortado)" if r["sin_resultado"] else f"exit {r['exit']}"
        print(f"  {r['modulo']}: {motivo} -> {registros / (r['modulo'] + '.log')}")
        for ln in r["rotos"][:12]:
            print(f"      {ln[:180]}")
    print("\nPara descartar que sea por correr juntos: python tests/correr.py --serie --solo <modulo>")
    return 1


if __name__ == "__main__":
    sys.exit(main())
