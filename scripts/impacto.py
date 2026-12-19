#!/usr/bin/env python3
"""Radio de impacto: el codigo que queda fuera del diff de una feature y depende de lo que la feature cambio.

  impacto.py --feature <id> [--max 12] [--json]

Toma los archivos que la feature cambia y busca en el grafo del proyecto
(`contexto.py refrescar`) las aristas de uso (imports, llamadas, referencias,
implementaciones) que llegan a ellos desde archivos que la feature NO toco. Esos
archivos pueden romperse sin aparecer en el review.

En los proyectos con playbook, `gate.py revision` no sella un approved si el review
no responde por ellos en una seccion `## Radio de impacto` que nombre cada archivo
(decision del usuario, 2026-12-19). Sin grafo no se mide, y se dice.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, load_backlog, paths  # noqa: E402

TOPE = 12
_RUIDO = re.compile(r"(?:^|/)(?:docs|harness|node_modules|dist|build|\.claude|\.agents|\.gemini|graphify-out[^/]*)/")


def _norm(ruta: str) -> str:
    r = str(ruta or "").replace("\\", "/")
    while r.startswith("./"):
        r = r[2:]
    return r.lstrip("/")


def _coincide(a: str, b: str) -> bool:
    """La misma ruta escrita con o sin el prefijo del repo."""
    return a == b or a.endswith("/" + b) or b.endswith("/" + a)


def cambiados(p: dict, data: dict, f: dict) -> tuple[list[str], list[str]]:
    """(archivos que la feature cambia, errores de medicion)."""
    import seguridad
    res = seguridad.auditar_diff_feature(p, data, f)
    out = []
    for prefijo, diff in res["diffs"]:
        archivos, _ = seguridad.iterar_diff_unificado(diff)
        out += [_norm(f"{prefijo}/{a}" if prefijo else a) for a in archivos]
    return [a for a in dict.fromkeys(out) if not _RUIDO.search(a + "/") and not a.endswith(".md")], list(res["errores_medicion"])


def dependientes(grafo: dict, cambiados_: list[str]) -> list[dict]:
    """[{archivo, usos, es_test, de}] de los archivos fuera del diff que usan algo del diff, el mas acoplado primero."""
    import contexto
    import playbook
    nodos = {n.get("id"): n for n in grafo.get("nodes", []) if isinstance(n, dict)}

    def archivo(nid) -> str:
        n = nodos.get(nid if not isinstance(nid, dict) else nid.get("id")) or {}
        ruta = _norm(n.get("source_file"))
        repo = str(n.get("repo") or "").strip()
        return f"{repo}/{ruta}" if ruta and repo and not ruta.startswith(repo + "/") else ruta

    def del_diff(ruta: str) -> str | None:
        return next((c for c in cambiados_ if _coincide(ruta, c)), None)

    usos: dict[str, dict] = {}
    for e in grafo.get("edges") or grafo.get("links") or []:
        if not isinstance(e, dict) or str(e.get("relation") or e.get("type") or "") not in contexto.REL_UTILES:
            continue
        origen, destino = archivo(e.get("source")), archivo(e.get("target"))
        if not origen or not destino or origen == destino or _RUIDO.search(origen + "/"):
            continue
        tocado = del_diff(destino)
        if tocado and not del_diff(origen):
            x = usos.setdefault(origen, {"archivo": origen, "usos": 0, "es_test": bool(playbook.TEST_RE.search(origen)), "de": set()})
            x["usos"] += 1
            x["de"].add(tocado)
    out = sorted(usos.values(), key=lambda x: (x["es_test"], -x["usos"], x["archivo"]))
    for x in out:
        x["de"] = sorted(x["de"])
    return out


def medir(p: dict, data: dict, f: dict) -> tuple[list[dict] | None, str]:
    """(dependientes, motivo si no se pudo medir)."""
    import contexto
    grafo = contexto._cargar_grafo(p)
    if grafo is None:
        return None, "no hay grafo del proyecto (contexto.py refrescar)"
    archivos, errores = cambiados(p, data, f)
    if errores:
        return None, "; ".join(errores)
    return dependientes(grafo, archivos), ""


def _seccion(review: str) -> str:
    m = re.search(r"^##\s+Radio de impacto\b[^\n]*\n(.*?)(?=^##\s|\Z)", review or "", re.M | re.S | re.I)
    return m.group(1) if m else ""


def sin_respuesta(deps: list[dict], review: str, tope: int = TOPE) -> list[str]:
    """Los dependientes de codigo (los mas acoplados, hasta `tope`) que `## Radio de impacto` del review no nombra."""
    cuerpo = _seccion(review)
    exigidos = [d for d in deps if not d["es_test"]][:tope]
    return [d["archivo"] for d in exigidos
            if d["archivo"] not in cuerpo and Path(d["archivo"]).name not in cuerpo]


def lineas(deps: list[dict], tope: int = TOPE) -> list[str]:
    codigo = [d for d in deps if not d["es_test"]]
    tests = [d for d in deps if d["es_test"]]
    L = []
    for d in codigo[:tope]:
        L.append(f"  {d['usos']:>3}  {d['archivo']}  <- usa {', '.join(Path(x).name for x in d['de'][:3])}")
    if len(codigo) > tope:
        L.append(f"  ... y {len(codigo) - tope} archivo(s) mas con menos acoplamiento")
    if tests:
        L.append(f"  tests fuera del diff que ejercitan lo cambiado ({len(tests)}): "
                 + ", ".join(d["archivo"] for d in tests[:6]) + (" ..." if len(tests) > 6 else ""))
    return L


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--feature", required=True)
    ap.add_argument("--max", type=int, default=TOPE)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    deps, motivo = medir(p, data, f)
    if a.json:
        print(json.dumps({"dependientes": deps, "sin_medir": motivo or None}, ensure_ascii=False, indent=2))
        return
    if deps is None:
        print(f"[!]  radio de impacto de #{f['id']} sin medir: {motivo}")
        return
    if not deps:
        print(f"[ok] #{f['id']}: el grafo no muestra codigo fuera del diff que dependa de lo cambiado")
        return
    print(f"== radio de impacto de #{f['id']}: {len([d for d in deps if not d['es_test']])} archivo(s) fuera del diff "
          "dependen de lo que cambia ==")
    print("\n".join(lineas(deps, a.max)))
    print("\nEl review responde por cada uno en `## Radio de impacto`: que se comprobo y con que evidencia.")


if __name__ == "__main__":
    main()
