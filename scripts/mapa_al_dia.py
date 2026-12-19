#!/usr/bin/env python3
"""Feature Map al dia: compara lo que dice harness/feature-map.json con el codigo y, si se pide, con la app.

  mapa_al_dia.py auditar [--correr] [--entrada <id>] [--json]

Por cada entrada del mapa comprueba:
- archivos: cada `archivos_clave` existe en alguno de los repos del proyecto.
- rutas: cada `rutas_ui` y cada `endpoints` aparece escrito en el codigo de algun repo.
- vigencia: ningun archivo clave cambio en git despues de la ultima actualizacion de la entrada.
- features: cada id de `feature_ids` existe en el backlog.
- con --correr: el comando `como_verificar` termina con exit 0.

Sale con 1 si alguna entrada tiene problemas y guarda en el mapa cuando fue la ultima
auditoria. Un mapa que apunta a rutas o archivos que ya no existen manda a los agentes
a verificar una aplicacion que no es la de hoy.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import git, load_backlog, now_iso, paths  # noqa: E402


def repos_del_proyecto(p: dict) -> list[Path]:
    from comun import servicios_del_proyecto
    rutas = [Path(p["root"]).resolve()]
    try:
        rutas += [Path(i["path"]).resolve() for i in servicios_del_proyecto(p).values()]
    except Exception:
        pass
    return [r for r in dict.fromkeys(rutas) if r.is_dir()]


def _literal(ruta: str) -> str:
    """Lo que se busca en el codigo: la ruta sin metodo HTTP, sin dominio y sin el valor de sus parametros."""
    r = re.sub(r"^(?:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)\s+", "", ruta.strip(), flags=re.I)
    r = re.sub(r"^https?://[^/]+", "", r).split("?")[0]
    partes = [x for x in r.split("/") if x and not re.fullmatch(r":\w+|\{\w+\}|<\w+>|\[\w+\]|\d+", x)]
    return max(partes, key=len) if partes else ""


def _aparece(literal: str, repos: list[Path]) -> bool:
    for repo in repos:
        code, out = git(["grep", "-l", "-F", "--", literal, "--", ".", ":!docs", ":!harness"], repo)
        if code == 0 and out.strip():
            return True
    return False


def _ubicar(archivo: str, repos: list[Path]) -> tuple[Path, str] | None:
    for repo in repos:
        if (repo / archivo).is_file():
            return repo, archivo
        if archivo.startswith(repo.name + "/") and (repo / archivo[len(repo.name) + 1:]).is_file():
            return repo, archivo[len(repo.name) + 1:]
    return None


def auditar_entrada(eid: str, e: dict, data: dict, repos: list[Path], correr: bool, cwd: Path, timeout: int) -> list[str]:
    out = []
    ids = {str(f["id"]) for f in data.get("features", [])}
    out += [f"nombra la feature #{x}, que no esta en el backlog" for x in e.get("feature_ids") or [] if str(x) not in ids]
    desde = str(e.get("updated_at") or "")
    for archivo in e.get("archivos_clave") or []:
        donde = _ubicar(str(archivo), repos)
        if donde is None:
            out.append(f"el archivo clave {archivo} ya no existe")
            continue
        if desde:
            code, log = git(["log", "-1", "--format=%h %ad", "--date=short", f"--since={desde}", "--", donde[1]], donde[0])
            if code == 0 and log.strip():
                out.append(f"{archivo} cambio despues de la ultima actualizacion de la entrada ({log.strip()}): "
                           "revisa si los pasos siguen valiendo y registrala de nuevo")
    for campo in ("rutas_ui", "endpoints"):
        for ruta in e.get(campo) or []:
            lit = _literal(str(ruta))
            if lit and len(lit) >= 3 and not _aparece(lit, repos):
                out.append(f"{campo[:-1].replace('_', ' ')} {ruta}: '{lit}' no aparece en el codigo de ningun repo")
    if correr:
        cmd = str(e.get("como_verificar") or "").strip()
        if not cmd:
            out.append("no dice como verificarla (como_verificar vacio)")
        else:
            try:
                r = subprocess.run(cmd, shell=True, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
                if r.returncode != 0:
                    out.append(f"`{cmd}` termino con exit {r.returncode}: " + (r.stdout + r.stderr).strip()[-160:])
            except subprocess.TimeoutExpired:
                out.append(f"`{cmd}` no termino en {timeout}s")
    return out


def auditar(p: dict, data: dict, correr: bool = False, solo: str | None = None) -> dict[str, list[str]] | None:
    """{id de entrada: problemas}. None si el proyecto no tiene mapa."""
    import feature_map
    mapa = feature_map.cargar_mapa(p)
    if mapa is None:
        return None
    repos = repos_del_proyecto(p)
    timeout = int((data.get("rules") or {}).get("verify_timeout_segundos", 900))
    out = {}
    for eid, e in sorted((mapa.get("features") or {}).items()):
        if solo and eid != solo:
            continue
        if isinstance(e, dict):
            out[eid] = auditar_entrada(eid, e, data, repos, correr, Path(p["root"]), timeout)
    if not solo:
        mapa["auditoria"] = {"at": now_iso(), "entradas": len(out), "con_problemas": sum(1 for v in out.values() if v),
                             "corrio_la_app": bool(correr)}
        feature_map.guardar_mapa(p, mapa)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("auditar")
    s.add_argument("--correr", action="store_true")
    s.add_argument("--entrada")
    s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = paths()
    data = load_backlog(p)
    res = auditar(p, data, a.correr, a.entrada)
    if res is None:
        sys.exit("[!!] este proyecto no tiene harness/feature-map.json (feature_map.py init)")
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        malas = {k: v for k, v in res.items() if v}
        print(f"{len(res)} entrada(s) auditadas" + (", corriendo la app" if a.correr else "") + f"; {len(malas)} con problemas")
        for eid, ps in malas.items():
            print(f"\n[!!] {eid}:")
            for x in ps:
                print(f"     - {x}")
        if not malas:
            print("[ok] el mapa coincide con el codigo")
    if any(res.values()):
        sys.exit(1)


if __name__ == "__main__":
    main()
