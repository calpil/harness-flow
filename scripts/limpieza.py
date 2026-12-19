#!/usr/bin/env python3
"""Limpieza de worktrees: quita los que ya no hacen falta, sin tocar nada con trabajo sin integrar.

  limpieza.py worktrees [--aplicar] [--repo <ruta>]

Sin --aplicar solo informa. Clasifica cada worktree del repo:
- quitar: es de una feature cerrada, su rama ya esta integrada en la rama base y no tiene
  cambios sin commitear; o es de una arena cuya decision ya se tomo y esta limpio.
- revisar: es de una feature cerrada o de una arena decidida, pero tiene cambios sin
  commitear o commits que la rama base no tiene. No se toca.
- en uso: es de una feature abierta o de una arena sin decidir.
- sin feature: ningun registro del backlog lo nombra. No se toca: puede ser de otra herramienta.

`--aplicar` quita solo los de "quitar", con `git worktree remove` sin --force: si git
ve algo sin guardar, se niega. No borra ramas.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import git, load_backlog, paths  # noqa: E402


def worktrees(repo: Path) -> list[dict]:
    """Los worktrees enlazados del repo (sin el principal): [{ruta, rama, head}]."""
    code, out = git(["worktree", "list", "--porcelain"], repo)
    if code != 0:
        return []
    filas, actual = [], {}
    for ln in out.splitlines() + [""]:
        if not ln.strip():
            if actual:
                filas.append(actual)
            actual = {}
        elif ln.startswith("worktree "):
            actual["ruta"] = Path(ln[9:].strip())
        elif ln.startswith("HEAD "):
            actual["head"] = ln[5:].strip()
        elif ln.startswith("branch "):
            actual["rama"] = ln[7:].strip().replace("refs/heads/", "")
    return filas[1:]            # el primero es el arbol principal


def _duenos(data: dict) -> dict[str, tuple[str, dict, str | None]]:
    """ruta resuelta -> (tipo, feature, decision de arena)."""
    out = {}
    for f in data.get("features", []):
        if f.get("worktree"):
            out[str(Path(f["worktree"]).resolve())] = ("feature", f, None)
        for fila in (f.get("multi_repo") or {}).get("repos", []):
            if fila.get("worktree"):
                out[str(Path(str(fila["worktree"])).resolve())] = ("feature", f, None)
        for da, ar in (f.get("arenas") or {}).items():
            for alt in (ar.get("alternativas") or {}).values():
                out[str(Path(alt["worktree"]).resolve())] = ("arena", f, da)
    return out


def clasificar(data: dict, repo: Path) -> list[dict]:
    base = (data.get("rules") or {}).get("rama_base") or "develop"
    duenos = _duenos(data)
    out = []
    for w in worktrees(repo):
        ruta = w["ruta"]
        fila = {"ruta": str(ruta), "rama": w.get("rama"), "clase": "sin feature", "motivo": "ningun registro del backlog lo nombra"}
        dueno = duenos.get(str(ruta.resolve())) if ruta.exists() else None
        if not ruta.exists():
            fila.update(clase="quitar", motivo="la carpeta ya no existe: solo queda el registro de git")
        elif dueno:
            tipo, f, da = dueno
            if tipo == "feature":
                cerrada, que = f.get("status") == "done", f"feature #{f['id']} ({f.get('status')})"
                base_f = f.get("base_branch") or base
            else:
                cerrada = da in (f.get("decisiones") or {})
                que, base_f = f"arena {da} de #{f['id']} ({'decidida' if cerrada else 'sin decidir'})", None
            _, sucio = git(["status", "--porcelain"], ruta)
            integrada = True
            if base_f:
                integrada = git(["merge-base", "--is-ancestor", "HEAD", base_f], ruta)[0] == 0
            if not cerrada:
                fila.update(clase="en uso", motivo=que)
            elif sucio.strip():
                fila.update(clase="revisar", motivo=f"{que}: tiene cambios sin commitear")
            elif not integrada:
                fila.update(clase="revisar", motivo=f"{que}: su rama tiene commits que {base_f} no tiene")
            else:
                fila.update(clase="quitar", motivo=que)
        out.append(fila)
    return out


def cmd_worktrees(a) -> None:
    p = paths()
    data = load_backlog(p)
    repo = Path(a.repo).expanduser().resolve() if a.repo else Path(p["root"])
    filas = clasificar(data, repo)
    if not filas:
        print(f"[ok] {repo} no tiene worktrees enlazados")
        return
    for clase in ("quitar", "revisar", "en uso", "sin feature"):
        grupo = [x for x in filas if x["clase"] == clase]
        if grupo:
            print(f"\n{clase} ({len(grupo)}):")
            for x in grupo:
                print(f"   {x['ruta']}  [{x.get('rama') or 'sin rama'}]  {x['motivo']}")
    quitar = [x for x in filas if x["clase"] == "quitar"]
    if not a.aplicar:
        if quitar:
            print(f"\n[i]  nada se toco. Para quitar los {len(quitar)} de 'quitar': limpieza.py worktrees --aplicar")
        return
    for x in quitar:
        code, out = git(["worktree", "remove", x["ruta"]], repo)
        if code != 0 and not Path(x["ruta"]).exists():
            code = 0                      # solo quedaba el registro: lo limpia el prune de abajo
        print(f"[{'ok' if code == 0 else '!!'}] {x['ruta']}" + ("" if code == 0 else f": {out.strip()[:160]}"))
    git(["worktree", "prune"], repo)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("worktrees")
    s.add_argument("--aplicar", action="store_true")
    s.add_argument("--repo")
    s.set_defaults(fn=cmd_worktrees)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
