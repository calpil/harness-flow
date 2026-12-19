#!/usr/bin/env python3
"""Por que esta asi: dado un archivo, que features lo tocaron y que se decidio en cada una.

  porque.py <ruta-del-archivo> [--max 8]

Cruza el historial de git del archivo con el backlog. Por cada feature que lo cambio
muestra su objetivo, sus decisiones (DA-n de diseño y DI-n de implementacion), sus
enmiendas, el veredicto del review y la leccion del cierre, con la ruta de sus
documentos. Tambien lista las features en curso que lo estan cambiando ahora.

Solo lee. Sirve antes de cambiar codigo que no escribiste y en una investigacion.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import git, load_backlog, paths, spec_path  # noqa: E402


def _objetivo(p: dict, f: dict) -> str:
    sp = spec_path(p, f)
    if not sp.exists():
        return ""
    texto = sp.read_text(encoding="utf-8")
    for titulo in (r"Objetivo y cambio m[ií]nimo", "Contexto"):
        m = re.search(rf"^##\s+{titulo}\b[^\n]*\n(.*?)(?=^##\s|\Z)", texto, re.M | re.S | re.I)
        if m:
            cuerpo = re.sub(r"<!--.*?-->|<[^>\n]*>", "", m.group(1), flags=re.S).strip()
            lineas = [ln.strip() for ln in cuerpo.splitlines() if ln.strip() and not ln.startswith(("PRD:", "SDD:"))]
            if lineas:
                return " ".join(lineas)[:300]
    return ""


def features_que_lo_tocaron(p: dict, data: dict, repo: Path, rel: str) -> list[tuple[dict, str]]:
    """[(feature, como se supo)] de las features cerradas que cambiaron `rel`, la mas reciente primero."""
    out, vistos = [], set()
    for f in data.get("features", []):
        mc = f.get("merge_commit")
        if not mc:
            continue
        code, nombres = git(["diff", "--name-only", f"{mc}^1", mc, "--", rel], repo)
        if code == 0 and nombres.strip():
            out.append((f, f"merge {str(mc)[:8]}"))
            vistos.add(str(f["id"]))
    code, log = git(["log", "--follow", "--format=%h%x09%s", "-n", "300", "--", rel], repo)
    por_id = {str(f["id"]): f for f in data.get("features", [])}
    for ln in log.splitlines() if code == 0 else []:
        sha, _, asunto = ln.partition("\t")
        for fid in re.findall(r"#(\d+)\b", asunto):
            if fid in por_id and fid not in vistos:
                out.append((por_id[fid], f"commit {sha}: {asunto[:60]}"))
                vistos.add(fid)
    out.sort(key=lambda x: str(x[0].get("closed_at") or x[0].get("started_at") or ""), reverse=True)
    return out


def en_curso_que_lo_cambian(data: dict, rel: str) -> list[dict]:
    import enjambre
    base = (data.get("rules") or {}).get("rama_base") or "develop"
    out = []
    for f in data.get("features", []):
        if f.get("status") not in enjambre.EN_CURSO:
            continue
        arbol = enjambre._arbol(f)
        cambios = enjambre._cambios(arbol, f.get("base_branch") or base)[0] if arbol else None
        if cambios and rel in cambios:
            out.append(f)
    return out


def lineas_feature(p: dict, f: dict, como: str) -> list[str]:
    L = [f"#{f['id']} {f.get('name')}  [{f.get('kind') or 'feature'}, {f.get('status')}"
         + (f", cerrada {str(f['closed_at'])[:10]}" if f.get("closed_at") else "") + f"]  ({como})"]
    obj = _objetivo(p, f)
    if obj:
        L.append(f"    objetivo: {obj}")
    for da, d in (f.get("decisiones") or {}).items():
        L.append(f"    {da}: gano '{d.get('gana')}' ({d.get('origen')}) - {str(d.get('motivo'))[:160]}")
    for d in f.get("decisiones_impl") or []:
        ap = d.get("se_aparta")
        L.append(f"    {d['id']}: {d['titulo']} - {d['porque'][:160]}"
                 + (f" [se aparta del {ap['de']}: {ap['ref']}]" if ap else ""))
    if f.get("enmiendas"):
        L.append(f"    enmiendas: {len(f['enmiendas'])} (el spec cambio despues de aprobarse)")
    if f.get("leccion") and f["leccion"] != "ninguna":
        L.append(f"    leccion: {f['leccion']}" + (f" - {str(f.get('leccion_motivo'))[:140]}" if f.get("leccion_motivo") else ""))
    docs = [d.name for d in (spec_path(p, f), p["docs"] / f"impl-{f['id']}.md", p["docs"] / f"review-{f['id']}.md")
            if d.exists()]
    if docs:
        L.append("    documentos: docs/" + ", docs/".join(docs))
    return L


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("archivo")
    ap.add_argument("--max", type=int, default=8)
    a = ap.parse_args()
    ruta = Path(a.archivo).expanduser().resolve()
    code, top = git(["rev-parse", "--show-toplevel"], ruta.parent if ruta.parent.is_dir() else Path.cwd())
    if code != 0 or not top.strip():
        sys.exit(f"[!!] {a.archivo} no esta dentro de un repo git")
    repo = Path(top.strip())
    rel = ruta.relative_to(repo.resolve()).as_posix()
    p = paths()
    data = load_backlog(p)
    tocaron = features_que_lo_tocaron(p, data, repo, rel)
    ahora = en_curso_que_lo_cambian(data, rel)
    print(f"== por que esta asi: {rel} ({repo.name}) ==")
    if ahora:
        print("\nEN CURSO, lo estan cambiando ahora: " + ", ".join(f"#{f['id']} {f.get('name')}" for f in ahora))
    if not tocaron:
        print("\n[i]  ninguna feature del backlog aparece en el historial de este archivo "
              "(es anterior al arnes, o sus commits no nombran la feature)")
        return
    print(f"\n{len(tocaron)} feature(s) lo cambiaron" + (f"; las {a.max} mas recientes:" if len(tocaron) > a.max else ":"))
    for f, como in tocaron[:a.max]:
        print()
        print("\n".join(lineas_feature(p, f, como)))


if __name__ == "__main__":
    main()
