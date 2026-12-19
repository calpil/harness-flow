#!/usr/bin/env python3
"""Enjambre: que features pueden avanzar en paralelo sin pisarse, y cuales ya se pisan.

  enjambre.py plan [--max N]        # features listas para arrancar, en olas que no comparten servicio
  enjambre.py choques [--estricto]  # features en curso que cambian los mismos archivos (exit 1 con --estricto)
  enjambre.py base --feature <id>   # archivos que la base cambio y esta feature tambien cambia

`plan` no adivina archivos antes de que exista el codigo: usa lo que cada feature
declara (sus microservicios). Dos features sobre el mismo servicio van en olas
distintas. `choques` si mide: compara los archivos que cada rama en curso cambio.

Cada feature de una ola se implementa en su worktree, con un subagente por feature
(`contexto.py brief --feature <id>` es su contexto). El flujo de cada una no cambia:
spec aprobado, evidencia, review aislado, verify y close.

`gate.py revision` no sella un approved si la base cambio archivos que la feature
tambien cambia (features con playbook; decision del usuario, 2026-12-19): el review
se hace sobre la base al dia. Se trae con `git merge <rama base>` en el worktree de
la feature, y despues se repite verify.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (bloqueos_feature, get_feature, git, load_backlog, micros_declarados,  # noqa: E402
                   paths, spec_estado, spec_path)

EN_CURSO = ("in_progress", "review", "blocked")
NO_CUENTAN = ("harness/", "docs/")


def superficie(f: dict) -> set[str]:
    """Donde dice la feature que va a trabajar: sus microservicios, o la raiz si no declara."""
    return {m.split("/")[-1] for m in micros_declarados(f)} or {"(raiz)"}


def _lista(p: dict, f: dict) -> str | None:
    """Por que una feature en `todo` todavia no puede arrancar, o None si puede."""
    sp = spec_path(p, f)
    if not sp.exists():
        return "sin spec"
    if spec_estado(sp.read_text(encoding="utf-8")) != "approved":
        return "spec sin aprobar"
    return None


def plan(p: dict, data: dict, maximo: int | None = None) -> dict:
    """{olas: [[feature]], esperan: [(feature, motivo)], en_curso: [feature]}."""
    en_curso = [f for f in data.get("features", []) if f.get("status") in EN_CURSO]
    ocupado: set[str] = set()
    for f in en_curso:
        ocupado |= superficie(f)
    listas, esperan = [], []
    for f in data.get("features", []):
        if f.get("status") != "todo":
            continue
        motivo = _lista(p, f)
        bloq = bloqueos_feature(data, f)
        if bloq:
            motivo = "depende de " + ", ".join(bloq)
        if motivo:
            esperan.append((f, motivo))
        else:
            listas.append(f)
    olas: list[list[dict]] = []
    pendientes = listas
    while pendientes:
        ola, usados, resto = [], set(ocupado), []
        for f in pendientes:
            s = superficie(f)
            if s & usados or (maximo and len(ola) >= maximo):
                resto.append(f)
            else:
                ola.append(f)
                usados |= s
        if not ola:                       # todo lo que queda choca con lo que esta en curso
            esperan += [(f, "comparte servicio con una feature en curso: " + ", ".join(sorted(superficie(f) & ocupado)))
                        for f in resto]
            break
        olas.append(ola)
        pendientes = resto
    return {"olas": olas, "esperan": esperan, "en_curso": en_curso}


def _cambios(arbol: Path, base: str) -> tuple[set[str] | None, str | None]:
    """(archivos que la rama cambio desde su base comun, la base comun)."""
    code, mb = git(["merge-base", base, "HEAD"], arbol)
    if code != 0 or not mb.strip():
        return None, None
    code, out = git(["diff", "--name-only", mb.strip(), "HEAD"], arbol)
    if code != 0:
        return None, None
    return {x for x in out.splitlines() if x.strip()}, mb.strip()


def _arbol(f: dict) -> Path | None:
    wt = f.get("worktree")
    return Path(wt) if wt and Path(wt).is_dir() and "multi_repo" not in f else None


def _repo_de(arbol: Path) -> str:
    """El repo al que pertenece un arbol (su directorio git comun): dos worktrees del mismo repo dan lo mismo."""
    code, top = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], arbol)
    return str(Path(top.strip()).resolve()) if code == 0 and top.strip() else str(arbol.resolve())


def cambios_por_repo(data: dict, f: dict) -> dict[str, tuple[str, set[str]]] | None:
    """repo -> (nombre para mostrar, archivos que la feature cambio ahi). None si no se puede medir.

    Una feature de un repo se mide en su worktree; una multi-repo, fila por fila de su registro
    (`base_sha`..`source_sha`).
    """
    out: dict[str, tuple[str, set[str]]] = {}
    if "multi_repo" in f:
        for fila in (f.get("multi_repo") or {}).get("repos") or []:
            repo = Path(str(fila.get("repo") or ""))
            if not repo.is_dir():
                return None
            code, nombres = git(["diff", "--name-only", str(fila.get("base_sha")), str(fila.get("source_sha"))], repo)
            if code != 0:
                return None
            out[_repo_de(repo)] = (str(fila.get("microservicio")), {x for x in nombres.splitlines() if x.strip()})
        return out or None
    arbol = _arbol(f)
    if arbol is None:
        return None
    base = f.get("base_branch") or (data.get("rules") or {}).get("rama_base") or "develop"
    archivos = _cambios(arbol, base)[0]
    if archivos is None:
        return None
    return {_repo_de(arbol): ("", archivos)}


def choques(p: dict, data: dict) -> tuple[list[tuple[dict, dict, list[str]]], list[str]]:
    """([(feature a, feature b, archivos en comun)], features en curso que no se pudieron medir)."""
    medidas, sin_medir = [], []
    for f in data.get("features", []):
        if f.get("status") not in EN_CURSO:
            continue
        por_repo = cambios_por_repo(data, f)
        if por_repo is None:
            sin_medir.append(f"#{f['id']}")
            continue
        medidas.append((f, por_repo))
    out = []
    for i, (fa, xa) in enumerate(medidas):
        for fb, xb in medidas[i + 1:]:
            comunes = []
            for repo in xa.keys() & xb.keys():
                nombre = xa[repo][0] or xb[repo][0]
                comunes += [f"{nombre}/{a}" if nombre else a
                            for a in xa[repo][1] & xb[repo][1] if not a.startswith(NO_CUENTAN)]
            if comunes:
                out.append((fa, fb, sorted(comunes)))
    return out, sin_medir


def base_atrasada(p: dict, data: dict, f: dict) -> list[str]:
    """Archivos que la rama base cambio desde que salio la feature y que la feature tambien cambia."""
    if "multi_repo" in f:
        out = []
        for fila in (f.get("multi_repo") or {}).get("repos") or []:
            repo = Path(str(fila.get("repo") or ""))
            fuente, destino = str(fila.get("source_sha")), str(fila.get("target_branch"))
            if not repo.is_dir():
                continue
            code, mb = git(["merge-base", fuente, destino], repo)
            if code != 0 or not mb.strip():
                continue
            _, mios = git(["diff", "--name-only", mb.strip(), fuente], repo)       # vacio si la fuente ya esta integrada
            _, suyos = git(["diff", "--name-only", mb.strip(), destino], repo)
            comunes = {x for x in mios.splitlines() if x.strip()} & {x for x in suyos.splitlines() if x.strip()}
            out += [f"{fila.get('microservicio')}/{a}" for a in sorted(comunes) if not a.startswith(NO_CUENTAN)]
        return out
    arbol = _arbol(f)
    if arbol is None:
        return []
    base = f.get("base_branch") or (data.get("rules") or {}).get("rama_base") or "develop"
    mios, mb = _cambios(arbol, base)
    if not mios or not mb:
        return []
    code, out = git(["diff", "--name-only", mb, base], arbol)
    if code != 0:
        return []
    suyos = {x for x in out.splitlines() if x.strip()}
    return sorted(a for a in mios & suyos if not a.startswith(NO_CUENTAN))


def cmd_plan(a) -> None:
    p = paths()
    data = load_backlog(p)
    r = plan(p, data, a.max)
    if r["en_curso"]:
        print("en curso: " + ", ".join(f"#{f['id']} ({', '.join(sorted(superficie(f)))})" for f in r["en_curso"]))
    if not r["olas"]:
        print("[i]  ninguna feature lista para arrancar en paralelo")
    for i, ola in enumerate(r["olas"], 1):
        print(f"\nola {i}: {len(ola)} feature(s) sin servicio en comun" + (" con lo que esta en curso" if i == 1 else ""))
        for f in ola:
            print(f"   #{f['id']} {f.get('name')}  [{f.get('kind') or 'feature'}] · {', '.join(sorted(superficie(f)))}")
    if r["esperan"]:
        print("\nesperan:")
        for f, motivo in r["esperan"]:
            print(f"   #{f['id']} {f.get('name')}: {motivo}")
    if r["olas"]:
        print("\nPara la ola 1: un worktree y un subagente por feature (worktree.py start --feature <id>, "
              "contexto.py brief --feature <id>). Cada una sigue su flujo completo.")
        try:
            import entorno
            if entorno.host_agente() == "gemini":
                print("  AGY: lanza un subagente por feature con invoke_subagent(TypeName='self', Model='inherit') "
                      "(en sesion Gemini 4 Neon High), run_workflow o agy -p --model gemini-4-neon-high --effort high "
                      "--add-dir <worktree>. NO invoques la tool `swarm` salvo que el usuario abriera /swarm.")
                print("  Gemini CLI: lanza una instancia limpia por feature con `gemini -m gemini-4-neon -p ...` "
                      "en worktrees separados.")
        except Exception:
            pass


def cmd_choques(a) -> None:
    p = paths()
    data = load_backlog(p)
    pares, sin_medir = choques(p, data)
    if sin_medir:
        print(f"[i]  sin medir (sin worktree o sin registro de repos): {', '.join(sin_medir)}")
    if not pares:
        print("[ok] las features en curso no cambian archivos en comun")
        return
    for fa, fb, comunes in pares:
        print(f"[!]  #{fa['id']} y #{fb['id']} cambian {len(comunes)} archivo(s) en comun: "
              + ", ".join(comunes[:6]) + (f" y {len(comunes) - 6} mas" if len(comunes) > 6 else ""))
    print("     La que cierre segunda trae la base a su rama (git merge <rama base> en su worktree) y repite\n"
          "     verify y review sobre esos archivos.")
    if a.estricto:
        sys.exit(1)


def cmd_base(a) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    atras = base_atrasada(p, data, f)
    if not atras:
        print(f"[ok] #{f['id']}: la base no cambio ningun archivo que la feature cambie")
        return
    print(f"[!!] #{f['id']}: la base cambio {len(atras)} archivo(s) que la feature tambien cambia: "
          + ", ".join(atras[:8]))
    print(f"     Trae la base a la rama: en {f.get('worktree')}, git merge "
          f"{f.get('base_branch') or (data.get('rules') or {}).get('rama_base') or 'develop'}; despues repite verify.")
    sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan")
    s.add_argument("--max", type=int)
    s.set_defaults(fn=cmd_plan)
    s = sub.add_parser("choques")
    s.add_argument("--estricto", action="store_true")
    s.set_defaults(fn=cmd_choques)
    s = sub.add_parser("base")
    s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_base)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
