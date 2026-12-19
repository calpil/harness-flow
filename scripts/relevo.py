#!/usr/bin/env python3
"""Relevo: la nota que deja quien pausa una feature para quien la retoma, en otra sesion u otra maquina.

  relevo.py dejar --feature <id> --hecho "<que quedo terminado>" --sigue "<el proximo paso concreto>"
                  [--bloqueo "<que impide avanzar>"] [--con-cambios-sin-commit]
  relevo.py ver   --feature <id>
  relevo.py lista

La nota queda en el backlog de la feature (`relevo`), es decir, en Firestore: la ve
cualquier maquina. Guarda tambien el commit del worktree y los archivos sin commitear,
para que quien retoma sepa si el arbol que encuentra es el que se dejo.

Con cambios sin commitear, `dejar` se niega salvo `--con-cambios-sin-commit`: lo que
no esta en un commit no viaja a otra maquina. `worktree.py liberar` exige la nota al
dia en los proyectos con playbook (decision del usuario, 2026-12-19).
"""
from __future__ import annotations

import argparse
import getpass
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, git, load_backlog, now_iso, paths, save_backlog  # noqa: E402


def _arbol(f: dict) -> Path | None:
    wt = f.get("worktree")
    return Path(wt) if wt and Path(wt).is_dir() else None


def estado_del_arbol(f: dict) -> tuple[str | None, list[str]]:
    """(HEAD del worktree, archivos sin commitear). (None, []) si no hay worktree en esta maquina.

    En una feature multi-repo, el HEAD es el de cada repo registrado (`nombre=sha`, unidos) y cada
    archivo sin commitear lleva el nombre de su repo.
    """
    filas = (f.get("multi_repo") or {}).get("repos") or []
    if filas:
        heads, sucio = [], []
        for fila in sorted(filas, key=lambda x: str(x.get("microservicio"))):
            wt = Path(str(fila.get("worktree") or ""))
            if not wt.is_dir():
                continue
            code, head = git(["rev-parse", "HEAD"], wt)
            _, cambios = git(["status", "--porcelain"], wt)
            if code == 0:
                heads.append(f"{fila.get('microservicio')}={head.strip()[:12]}")
            sucio += [f"{fila.get('microservicio')}/{ln[3:]}" for ln in cambios.splitlines() if ln.strip()]
        return (" ".join(heads) or None), sucio
    arbol = _arbol(f)
    if arbol is None:
        return None, []
    code, head = git(["rev-parse", "HEAD"], arbol)
    code2, sucio = git(["status", "--porcelain"], arbol)
    return (head.strip() if code == 0 else None), [ln[3:] for ln in sucio.splitlines() if ln.strip()] if code2 == 0 else []


def problema(f: dict) -> str | None:
    """Por que la nota de relevo no sirve para soltar la feature. None: sirve."""
    r = f.get("relevo")
    if not r:
        return (f"#{f['id']} no tiene nota de relevo: relevo.py dejar --feature {f['id']} --hecho \"...\" --sigue \"...\"")
    head, sucio = estado_del_arbol(f)
    if head and r.get("head") and head != r["head"]:
        return (f"la nota de relevo de #{f['id']} es de otro commit ({str(r['head'])[:40]}; el worktree esta en "
                f"{head[:40]}): dejala de nuevo")
    if sucio and not r.get("sin_commit"):
        return (f"#{f['id']} tiene {len(sucio)} archivo(s) sin commitear que la nota de relevo no menciona: "
                "commitealos o deja la nota de nuevo con --con-cambios-sin-commit")
    return None


def lineas(f: dict) -> list[str]:
    r = f.get("relevo")
    if not r:
        return []
    L = [f"relevo de #{f['id']} ({r.get('por')}@{r.get('host')}, {r.get('at')}):",
         f"  hecho: {r.get('hecho')}", f"  sigue: {r.get('sigue')}"]
    if r.get("bloqueo"):
        L.append(f"  bloqueo: {r['bloqueo']}")
    if r.get("head"):
        L.append(f"  commit del worktree: {str(r['head']) if '=' in str(r['head']) else str(r['head'])[:10]} "
                 f"(rama {f.get('branch') or '-'})")
    if r.get("sin_commit"):
        L.append(f"  [!] quedaron {len(r['sin_commit'])} archivo(s) SIN commitear en {r.get('host')}: "
                 + ", ".join(r["sin_commit"][:6]) + " (no viajan a otra maquina)")
    return L


def cmd_dejar(a) -> None:
    if len(a.hecho.strip()) < 10 or len(a.sigue.strip()) < 10:
        sys.exit("[!!] --hecho y --sigue tienen que entenderse sin haber estado en la sesion")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    head, sucio = estado_del_arbol(f)
    if sucio and not a.con_cambios_sin_commit:
        sys.exit(f"[!!] el worktree de #{f['id']} tiene {len(sucio)} archivo(s) sin commitear: " + ", ".join(sucio[:6])
                 + "\n     Lo que no esta en un commit no viaja a otra maquina. Commitealo (aunque sea WIP) o, si "
                   "se queda asi a proposito, pasa --con-cambios-sin-commit.")
    f["relevo"] = {"hecho": a.hecho.strip(), "sigue": a.sigue.strip(), "bloqueo": (a.bloqueo or "").strip() or None,
                   "head": head, "sin_commit": sucio, "estado": f.get("status"),
                   "por": getpass.getuser(), "host": socket.gethostname(), "at": now_iso()}
    save_backlog(p, data)
    print(f"[ok] relevo de #{f['id']} guardado" + (f" (commit {head if '=' in head else head[:8]})" if head else ""))
    if sucio:
        print(f"[!]  quedan {len(sucio)} archivo(s) sin commitear en esta maquina")


def cmd_ver(a) -> None:
    f = get_feature(load_backlog(paths()), a.feature)
    L = lineas(f)
    if not L:
        print(f"[i]  #{f['id']} no tiene nota de relevo")
        return
    print("\n".join(L))
    falla = problema(f)
    if falla and "no tiene nota" not in falla:
        print(f"[!]  {falla}")


def cmd_lista(a) -> None:
    data = load_backlog(paths())
    con = [f for f in data.get("features", []) if f.get("relevo") and f.get("status") != "done"]
    if not con:
        print("[i]  ninguna feature abierta tiene nota de relevo")
        return
    for f in con:
        print("\n".join(lineas(f)))
        print()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("dejar")
    s.add_argument("--feature", required=True)
    s.add_argument("--hecho", required=True)
    s.add_argument("--sigue", required=True)
    s.add_argument("--bloqueo")
    s.add_argument("--con-cambios-sin-commit", action="store_true", dest="con_cambios_sin_commit")
    s.set_defaults(fn=cmd_dejar)
    s = sub.add_parser("ver")
    s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_ver)
    s = sub.add_parser("lista")
    s.set_defaults(fn=cmd_lista)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
