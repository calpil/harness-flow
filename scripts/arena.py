#!/usr/bin/env python3
"""Arena: decidir entre diseños corriendo codigo, no discutiendolo.

  arena.py abrir   --feature <id> --decision DA-1 --alternativa a --alternativa b
                   [--comando "<cmd>"] [--desde <ref>] [--repo <ruta>]
  arena.py correr  --feature <id> --decision DA-1 [--comando "<cmd>"] [--repeticiones 3] [--metrica "<regex>"]
  arena.py decidir --feature <id> --decision DA-1 --gana a --motivo "<por que>"
  arena.py decidir --feature <id> --decision DA-1 --gana a --motivo "<por que>" --sin-arena --yes
  arena.py limpiar --feature <id> --decision DA-1 [--borrar-ramas]
  arena.py estado  --feature <id>

`abrir` crea un worktree por alternativa (rama arena/<id>-<da>-<alt>) desde la base.
En cada uno se construye un prototipo de esa alternativa. `correr` ejecuta el MISMO
comando en todos (tests y, si hay, un benchmark), mide exit, tiempo, tamano del
cambio y, con --metrica, un numero de la salida, y escribe docs/arena-<id>-<da>.md.
`decidir` deja la decision con su evidencia en el backlog (`decisiones`).

Un spec que deja una decision en `## Decisiones abiertas` (`- DA-n: ...`) no se
aprueba hasta resolverla aqui, o a mano con --sin-arena --yes cuando la decide el
usuario (decision del usuario, 2026-12-19). Despues el spec la marca
`- DA-n (decidida: <alternativa>): ...`.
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
from comun import (bitacora, enlazar_dependencias, get_feature, git, load_backlog,  # noqa: E402
                   now_iso, paths, save_backlog)

DA_RE = re.compile(r"^\s*[-*]\s*(DA-\d+)\b(.*)$")
DECIDIDA_RE = re.compile(r"\(\s*decidida\s*:\s*([^,)]+)", re.I)
ALT_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,30}$")


# --- el spec -------------------------------------------------------------------

def decisiones_del_spec(spec_text: str) -> dict[str, str | None]:
    """DA-n de `## Decisiones abiertas` -> la alternativa decidida que dice el spec, o None si sigue abierta."""
    m = re.search(r"^##\s+Decisiones abiertas\b[^\n]*\n(.*?)(?=^##\s|\Z)", spec_text, re.M | re.S | re.I)
    if not m:
        return {}
    cuerpo = re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S)
    out = {}
    for ln in cuerpo.splitlines():
        d = DA_RE.match(ln)
        if d:
            dec = DECIDIDA_RE.search(d.group(2))
            out[d.group(1)] = dec.group(1).strip() if dec else None
    return out


def problemas_decisiones(f: dict, spec_text: str) -> list[str]:
    """Lo que impide aprobar el spec por sus decisiones abiertas."""
    out = []
    registradas = f.get("decisiones") or {}
    for da, gana in decisiones_del_spec(spec_text).items():
        reg = registradas.get(da)
        if gana is None and reg is None:
            out.append(f"{da} sigue abierta: resuelvela corriendo las alternativas "
                       f"(arena.py abrir --feature {f['id']} --decision {da} --alternativa <a> --alternativa <b>) "
                       f"o, si la decide el usuario, arena.py decidir --feature {f['id']} --decision {da} "
                       "--gana <alt> --motivo \"...\" --sin-arena --yes")
        elif gana is None:
            out.append(f"{da} ya se decidio por '{reg['gana']}' ({reg.get('origen')}), pero el spec todavia la "
                       f"muestra abierta: escribe `- {da} (decidida: {reg['gana']}): ...`")
        elif reg is None:
            out.append(f"{da} dice (decidida: {gana}) en el spec, pero no hay registro de esa decision: "
                       f"arena.py decidir --feature {f['id']} --decision {da} --gana {gana} --motivo \"...\" "
                       "(--sin-arena --yes si la decidio el usuario sin arena)")
        elif reg.get("gana") != gana:
            out.append(f"{da}: el spec dice (decidida: {gana}) y el registro dice '{reg.get('gana')}'")
    return out


# --- el repo de la arena --------------------------------------------------

def _repo(p: dict, a) -> Path:
    if getattr(a, "repo", None):
        r = Path(a.repo).expanduser().resolve()
    else:
        r = Path(p["root"])
    code, top = git(["rev-parse", "--show-toplevel"], r)
    if code != 0 or not top.strip():
        sys.exit(f"[!!] {r} no es un repo git. En un proyecto con varios repos, indica cual con --repo <ruta>.")
    return Path(top.strip())


def _arena(f: dict, da: str) -> dict:
    arenas = f.get("arenas") or {}
    if da not in arenas:
        sys.exit(f"[!!] #{f['id']} no tiene arena abierta para {da} (arena.py abrir ...)")
    return arenas[da]


def _validar_da(da: str) -> str:
    if not re.fullmatch(r"DA-\d+", da):
        sys.exit(f"[!!] la decision se nombra DA-<n> (como en `## Decisiones abiertas` del spec), no '{da}'")
    return da


# --- comandos ------------------------------------------------------------------

def cmd_abrir(a) -> None:
    da = _validar_da(a.decision)
    alts = list(dict.fromkeys(a.alternativa))
    if len(alts) < 2:
        sys.exit("[!!] una arena necesita al menos dos alternativas (--alternativa a --alternativa b)")
    malas = [x for x in alts if not ALT_RE.match(x)]
    if malas:
        sys.exit(f"[!!] nombres de alternativa invalidos: {', '.join(malas)} (minusculas, digitos y guiones)")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    if (f.get("arenas") or {}).get(da):
        sys.exit(f"[!!] {da} ya tiene arena en #{f['id']}: arena.py estado --feature {f['id']}")
    repo = _repo(p, a)
    base = a.desde or f.get("base_branch") or (data.get("rules") or {}).get("rama_base") or "develop"
    code, sha = git(["rev-parse", "--verify", f"{base}^{{commit}}"], repo)
    if code != 0:
        sys.exit(f"[!!] no existe la base '{base}' en {repo} (usa --desde <ref>)")
    sha = sha.strip()
    contenedor = repo.parent / f"{repo.name}-wt"
    creadas = {}
    for alt in alts:
        rama = f"arena/{f['id']}-{da.lower()}-{alt}"
        destino = contenedor / f"arena-{f['id']}-{da.lower()}-{alt}"
        code, out = git(["worktree", "add", "-b", rama, str(destino), sha], repo)
        if code != 0:
            for r in creadas.values():
                git(["worktree", "remove", "--force", r["worktree"]], repo)
                git(["branch", "-D", r["rama"]], repo)
            sys.exit(f"[!!] no pude crear el worktree de '{alt}': {out.strip()[:300]}")
        enlazar_dependencias(data, p["root"], destino)
        creadas[alt] = {"rama": rama, "worktree": str(destino)}
    f.setdefault("arenas", {})[da] = {"repo": str(repo), "base": sha, "base_ref": base,
                                       "comando": a.comando, "alternativas": creadas,
                                       "abierta_at": now_iso(), "resultados": None}
    save_backlog(p, data)
    bitacora(p, f"arena #{f['id']} {da}: {', '.join(alts)} desde {base}")
    print(f"[ok] arena {da} de #{f['id']} abierta desde {base} ({sha[:8]}):")
    for alt, r in creadas.items():
        print(f"     {alt:12} {r['worktree']}  (rama {r['rama']})")
    print("     Construye en cada worktree un prototipo de su alternativa (lo minimo para medir) y corre:\n"
          f"     arena.py correr --feature {f['id']} --decision {da}"
          + ("" if a.comando else " --comando \"<tests y benchmark>\""))


def _medir(cmd: str, cwd: Path, repeticiones: int, timeout: int, metrica: re.Pattern | None) -> dict:
    tiempos, codigos, salida, valor = [], [], "", None
    for _ in range(repeticiones):
        t0 = time.monotonic()
        try:
            r = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout)
            codigos.append(r.returncode)
            salida = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            codigos.append(124)
            salida = f"TIMEOUT tras {timeout}s"
        tiempos.append(time.monotonic() - t0)
    if metrica:
        hallados = metrica.findall(salida)
        if hallados:
            ultimo = hallados[-1] if isinstance(hallados[-1], str) else hallados[-1][0]
            try:
                valor = float(ultimo.replace(",", "."))
            except ValueError:
                valor = None
    return {"pasa": all(c == 0 for c in codigos), "exits": codigos,
            "segundos": round(statistics.median(tiempos), 3), "metrica": valor,
            "salida": salida.strip()[-1500:]}


def _tamano(worktree: Path, base: str) -> dict:
    code, stat = git(["diff", "--shortstat", base], worktree)
    mas = sum(int(x) for x in re.findall(r"(\d+) insertion", stat))
    menos = sum(int(x) for x in re.findall(r"(\d+) deletion", stat))
    archivos = sum(int(x) for x in re.findall(r"(\d+) files? changed", stat))
    code, nuevos = git(["ls-files", "--others", "--exclude-standard"], worktree)
    sin_seguir = [n for n in nuevos.splitlines() if n.strip()]
    for n in sin_seguir:
        try:
            mas += len((worktree / n).read_text(encoding="utf-8", errors="replace").splitlines())
        except OSError:
            pass
    return {"archivos": archivos + len(sin_seguir), "mas": mas, "menos": menos}


def cmd_correr(a) -> None:
    da = _validar_da(a.decision)
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    ar = _arena(f, da)
    cmd = a.comando or ar.get("comando")
    if not cmd:
        sys.exit("[!!] falta el comando que mide las alternativas (--comando \"<tests y benchmark>\")")
    metrica = re.compile(a.metrica) if a.metrica else None
    timeout = int((data.get("rules") or {}).get("verify_timeout_segundos", 900))
    resultados = {}
    for alt, r in ar["alternativas"].items():
        wt = Path(r["worktree"])
        if not wt.is_dir():
            sys.exit(f"[!!] el worktree de '{alt}' ya no existe: {wt}")
        print(f"-- {alt}: {cmd}")
        res = _medir(cmd, wt, max(1, a.repeticiones), timeout, metrica)
        res.update(_tamano(wt, ar["base"]))
        resultados[alt] = res
        print(f"   {'PASA' if res['pasa'] else 'FALLA'} exits={res['exits']} {res['segundos']}s "
              f"+{res['mas']}/-{res['menos']} en {res['archivos']} archivo(s)"
              + (f" metrica={res['metrica']}" if metrica else ""))
    informe = p["docs"] / f"arena-{f['id']}-{da.lower()}.md"
    filas = [f"# Arena {da} - Feature #{f['id']}: {f.get('name')}", "",
             f"Corrida: {now_iso()} · base `{ar['base_ref']}` ({ar['base'][:8]}) · repeticiones: {max(1, a.repeticiones)}",
             "", f"Comando: `{cmd}`" + (f" · metrica: `{a.metrica}`" if a.metrica else ""), "",
             "| Alternativa | Resultado | Segundos (mediana) | Cambio | " + ("Metrica | " if metrica else "") + "Rama |",
             "| --- | --- | --- | --- | " + ("--- | " if metrica else "") + "--- |"]
    for alt, res in resultados.items():
        filas.append(f"| {alt} | {'pasa' if res['pasa'] else 'falla ' + str(res['exits'])} | {res['segundos']} | "
                     f"+{res['mas']}/-{res['menos']} en {res['archivos']} | "
                     + (f"{res['metrica']} | " if metrica else "") + f"`{ar['alternativas'][alt]['rama']}` |")
    for alt, res in resultados.items():
        filas += ["", f"## {alt}", "", "```", res["salida"] or "(sin salida)", "```"]
    informe.parent.mkdir(parents=True, exist_ok=True)
    informe.write_text("\n".join(filas) + "\n", encoding="utf-8")
    ar["resultados"] = {"at": now_iso(), "comando": cmd, "metrica": a.metrica, "informe": f"docs/{informe.name}",
                        "por_alternativa": {k: {x: v for x, v in r.items() if x != "salida"} for k, r in resultados.items()}}
    save_backlog(p, data)
    print(f"[ok] informe: docs/{informe.name}")
    print(f"     Decide con: arena.py decidir --feature {f['id']} --decision {da} --gana <alt> --motivo \"...\"")


def cmd_decidir(a) -> None:
    da = _validar_da(a.decision)
    if len((a.motivo or "").strip()) < 10:
        sys.exit("[!!] el motivo tiene que decir por que gana (10 caracteres o mas)")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    import getpass
    if a.sin_arena:
        if not a.yes:
            sys.exit("[!!] una decision sin arena la toma el usuario: muestrale las alternativas, "
                     "preguntale, y solo con su SI corre esto con --yes")
        evidencia, origen = None, "usuario"
    else:
        ar = _arena(f, da)
        res = (ar.get("resultados") or {}).get("por_alternativa")
        if not res:
            sys.exit(f"[!!] la arena {da} no se ha corrido: arena.py correr --feature {f['id']} --decision {da}")
        if a.gana not in res:
            sys.exit(f"[!!] '{a.gana}' no es una alternativa de {da} ({', '.join(res)})")
        if not res[a.gana]["pasa"]:
            sys.exit(f"[!!] '{a.gana}' no paso el comando de la arena (exits {res[a.gana]['exits']}): "
                     "no se elige una alternativa que no funciona")
        evidencia, origen = ar["resultados"]["informe"], "arena"
        ar["ganadora"] = a.gana
    f.setdefault("decisiones", {})[da] = {"gana": a.gana, "motivo": a.motivo.strip(), "origen": origen,
                                          "evidencia": evidencia, "por": getpass.getuser(), "at": now_iso()}
    save_backlog(p, data)
    bitacora(p, f"decision #{f['id']} {da}: gana {a.gana} ({origen})")
    print(f"[ok] {da} de #{f['id']}: gana '{a.gana}' ({origen}"
          + (f", evidencia {evidencia}" if evidencia else "") + ")")
    print(f"     Marca el spec: `- {da} (decidida: {a.gana}): ...`"
          + (f" y libera los worktrees: arena.py limpiar --feature {f['id']} --decision {da}" if origen == "arena" else ""))


def cmd_limpiar(a) -> None:
    da = _validar_da(a.decision)
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    ar = _arena(f, da)
    repo = Path(ar["repo"])
    ganadora = ar.get("ganadora")
    for alt, r in ar["alternativas"].items():
        if Path(r["worktree"]).exists():
            code, out = git(["worktree", "remove", "--force", r["worktree"]], repo)
            print(f"[{'ok' if code == 0 else '!'}] worktree de '{alt}' {'quitado' if code == 0 else out.strip()[:120]}")
        if a.borrar_ramas and alt != ganadora:
            code, _ = git(["branch", "-D", r["rama"]], repo)
            if code == 0:
                print(f"[ok] rama {r['rama']} borrada")
        r["limpia"] = True
    git(["worktree", "prune"], repo)
    save_backlog(p, data)
    if ganadora:
        print(f"[i]  la rama de la ganadora queda: {ar['alternativas'][ganadora]['rama']}")


def cmd_estado(a) -> None:
    p = paths()
    f = get_feature(load_backlog(p), a.feature)
    arenas, decis = f.get("arenas") or {}, f.get("decisiones") or {}
    if not arenas and not decis:
        print(f"[i]  #{f['id']} no tiene arenas ni decisiones registradas")
        return
    for da in sorted(set(arenas) | set(decis)):
        ar, d = arenas.get(da), decis.get(da)
        print(f"{da}: " + (f"gana '{d['gana']}' ({d['origen']}) · {d['motivo'][:80]}" if d else "sin decidir"))
        if ar:
            res = (ar.get("resultados") or {}).get("por_alternativa") or {}
            for alt, r in ar["alternativas"].items():
                x = res.get(alt)
                medida = (f"{'pasa' if x['pasa'] else 'falla'} {x['segundos']}s +{x['mas']}/-{x['menos']}"
                          if x else "sin correr")
                print(f"   {alt:12} {medida:32} {r['rama']}{' (limpia)' if r.get('limpia') else ''}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("abrir")
    s.add_argument("--feature", required=True)
    s.add_argument("--decision", required=True)
    s.add_argument("--alternativa", action="append", required=True)
    s.add_argument("--comando")
    s.add_argument("--desde")
    s.add_argument("--repo")
    s.set_defaults(fn=cmd_abrir)
    s = sub.add_parser("correr")
    s.add_argument("--feature", required=True)
    s.add_argument("--decision", required=True)
    s.add_argument("--comando")
    s.add_argument("--repeticiones", type=int, default=1)
    s.add_argument("--metrica", help="regex con un grupo que captura un numero de la salida (ej. 'ops/s: ([\\d.]+)')")
    s.set_defaults(fn=cmd_correr)
    s = sub.add_parser("decidir")
    s.add_argument("--feature", required=True)
    s.add_argument("--decision", required=True)
    s.add_argument("--gana", required=True)
    s.add_argument("--motivo", required=True)
    s.add_argument("--sin-arena", action="store_true")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_decidir)
    s = sub.add_parser("limpiar")
    s.add_argument("--feature", required=True)
    s.add_argument("--decision", required=True)
    s.add_argument("--borrar-ramas", action="store_true")
    s.set_defaults(fn=cmd_limpiar)
    s = sub.add_parser("estado")
    s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_estado)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
