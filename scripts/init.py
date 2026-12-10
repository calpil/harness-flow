#!/usr/bin/env python3
"""Inicializa harness-flow en una raiz multi-repo. Idempotente.

  init.py --project ADR [--root .] [--atlassian-site x --jira-project K --confluence-space S]
  init.py --project ADR --firebase calpil      # el estado vive en Firestore (almacen.py)

Con `--firebase`, nada de harness/ queda en la carpeta: el backlog, la
configuracion y la bitacora se crean en Firestore (`harness-flow/<proyecto>`) y
en la carpeta queda solo el marcador `harness/proyecto.toml`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import DEFAULT_RULES, now_iso  # noqa: E402

GITIGNORE = """# harness-flow
/graphify-out*
.harness.env
.env
"""

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, help="nombre del proyecto (raiz multi-repo)")
    ap.add_argument("--root", default=".")
    ap.add_argument("--atlassian-site"); ap.add_argument("--jira-project")
    ap.add_argument("--confluence-space")
    ap.add_argument("--jira-issue-type", default="Story")
    ap.add_argument("--firebase", help="proyecto de Firebase donde vive el estado (p. ej. calpil); "
                                       "sin esto, el estado queda en harness/ de la carpeta")
    ap.add_argument("--base", default="(default)", help="con --firebase: la base de Firestore")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    if a.firebase:
        _init_firestore(a, root)
        return
    h = root / "harness"
    for d in (h / "progress", h / "evals", root / "docs" / "prd",
              root / "docs" / "vault"):
        d.mkdir(parents=True, exist_ok=True)

    backlog = h / "feature_list.json"
    if backlog.exists():
        print(f"[i]  {backlog} ya existe, no se toca")
    else:
        backlog.write_text(json.dumps(
            {"project": a.project, "rules": DEFAULT_RULES, "features": []},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[ok] {backlog}")

    fmap = h / "feature-map.json"
    if not fmap.exists():
        import feature_map
        fmap.write_text(json.dumps(feature_map.crear_esqueleto(), ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")
        print(f"[ok] {fmap}")

    gr = h / "guardrails.json"
    if not gr.exists():
        import guardrails
        gr.write_text(json.dumps(guardrails.config_default("estandar"), ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
        print(f"[ok] {gr}")

    hist = h / "progress" / "history.md"
    if not hist.exists():
        hist.write_text(f"# Bitacora - {a.project}\n\n- {now_iso()} · proyecto inicializado\n",
                        encoding="utf-8")
        print(f"[ok] {hist}")

    if a.atlassian_site or a.jira_project or a.confluence_space:
        atl = h / "atlassian.json"
        if not atl.exists():
            atl.write_text(json.dumps({
                "site": a.atlassian_site, "jira_project": a.jira_project,
                "confluence_space": a.confluence_space, "issue_type": a.jira_issue_type,
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"[ok] {atl} (sin credenciales, versionable)")
        else:
            print(f"[i]  {atl} ya existe, no se sobreescribe (usa atlassian.py bind para cambiarlo)")

    gi = root / ".gitignore"
    prev = gi.read_text(encoding="utf-8") if gi.exists() else ""
    if "graphify-out" not in prev:
        gi.write_text(prev + ("\n" if prev and not prev.endswith("\n") else "") + GITIGNORE,
                      encoding="utf-8")
        print(f"[ok] .gitignore actualizado")

    print(f"\n[ok] harness-flow listo en {root}")
    print("     Siguiente: rol producto, PRD inicial y SDD de arquitectura:")
    print("       producto.py borrador --doc prd   (y despues --doc sdd)")
    print("     Cada F-n aprobada entra al backlog con  add.py --name '<nombre>' --candidata F-n")


def _init_firestore(a, root: Path) -> None:
    """Crea el proyecto en Firestore y deja en la carpeta solo el marcador."""
    import almacen
    import feature_map
    import guardrails
    if (root / "harness" / "feature_list.json").exists():
        sys.exit(f"[!!] {root} ya tiene harness/feature_list.json local. Para llevarlo a Firestore usa "
                 "estado_remoto.py migrar: sube lo que hay y lo verifica antes de quitarlo.")
    existente = almacen.leer_marcador(root)
    if existente:
        print(f"[i]  {existente['ruta']} ya existe (proyecto {existente['proyecto']} en {existente['firebase']}), "
              "no se toca")
        return
    estado = almacen.EstadoProyecto(a.project, a.firebase, a.base)
    archivos = {
        "feature-map.json": (json.dumps(feature_map.crear_esqueleto(), ensure_ascii=False, indent=2)
                             + "\n").encode("utf-8"),
        "guardrails.json": (json.dumps(guardrails.config_default("estandar"), ensure_ascii=False, indent=2)
                            + "\n").encode("utf-8"),
        "progress/history.md": f"# Bitacora - {a.project}\n\n- {now_iso()} · proyecto inicializado\n"
                               .encode("utf-8"),
    }
    if a.atlassian_site or a.jira_project or a.confluence_space:
        archivos["atlassian.json"] = (json.dumps({
            "site": a.atlassian_site, "jira_project": a.jira_project,
            "confluence_space": a.confluence_space, "issue_type": a.jira_issue_type,
        }, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    try:
        estado.crear({"project": a.project, "rules": DEFAULT_RULES, "features": []}, archivos)
    except almacen.ErrorAlmacen as exc:
        sys.exit(f"[!!] {exc}")
    marcador = almacen.escribir_marcador(root, a.project, a.firebase, a.base)
    for d in (root / "docs" / "prd", root / "docs" / "vault"):
        d.mkdir(parents=True, exist_ok=True)
    gi = root / ".gitignore"
    prev = gi.read_text(encoding="utf-8") if gi.exists() else ""
    if "graphify-out" not in prev:
        gi.write_text(prev + ("\n" if prev and not prev.endswith("\n") else "") + GITIGNORE, encoding="utf-8")
    print(f"[ok] proyecto {a.project} creado en {estado}")
    print(f"[ok] {marcador} (commitealo: asi los worktrees y los clones encuentran el proyecto)")
    print("     Siguiente: producto.py borrador --doc prd   (y despues --doc sdd)")


if __name__ == "__main__":
    main()
