#!/usr/bin/env python3
"""Inicializa harness-flow en una raiz multi-repo. Idempotente.

  init.py --project MiProyecto [--root .] [--atlassian-site x --jira-project K --confluence-space S]
  init.py --project MiProyecto --firebase otro        # otro proyecto de Firebase
  init.py --project MiProyecto --local                # el estado queda en harness/ de la carpeta

Por defecto el proyecto se crea en Firestore (decision del usuario, 2026-12-10: nada
de harness/ en la carpeta): el backlog, la configuracion y la bitacora quedan en
`harness-flow/<proyecto>` del Firebase por defecto (HARNESS_FIREBASE, o `[firestore]
firebase` de ~/.harness-flow/config.toml, o calpil) y en la carpeta queda solo el
marcador `harness/proyecto.toml`. Sin acceso a Firestore falla con el motivo.

Si ya hay en Firestore un proyecto con ese nombre:
- con el mismo remoto git (un clon nuevo del mismo repo): solo se escribe el marcador;
- si no: se niega, para no mezclar dos proyectos; elige otro --project.

`--local` (o HARNESS_SIN_FIRESTORE=1) deja el estado en disco, como antes.
"""
from __future__ import annotations

import argparse
import json
import os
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
    ap.add_argument("--arquitectura", choices=("microservices", "serverless", "hibrida"),
                    help="perfil arquitectonico del proyecto (microservices | serverless | hibrida); "
                         "si se omite, el arnes pide preguntarlo al usuario la primera vez")
    ap.add_argument("--dominio-critico", dest="dominio_critico",
                    help="palabras, separadas por coma, que hacen critica a una feature (por defecto pago, cobro, folio). "
                         "Ej.: folio,caf,timbre,firma,sii")
    ap.add_argument("--rutas-criticas", dest="rutas_criticas",
                    help="globs, separados por coma, de codigo de dominio critico: una feature que los toca lo es. "
                         "Ej.: 'pkg-ventas-core/sii/**,pkg-ventas-core/domain/**'")
    donde = ap.add_mutually_exclusive_group()
    donde.add_argument("--firebase", help="proyecto de Firebase donde vive el estado; por defecto el de "
                                          "HARNESS_FIREBASE, ~/.harness-flow/config.toml o calpil")
    donde.add_argument("--local", action="store_true", help="el estado queda en harness/ de la carpeta, no en Firestore")
    ap.add_argument("--base", default="(default)", help="la base de Firestore")
    a = ap.parse_args()

    root = Path(a.root).resolve()
    if not a.local and not (os.environ.get("HARNESS_SIN_FIRESTORE") and not a.firebase):
        import almacen
        if not a.firebase and not os.environ.get(almacen.ENV_FALSO) and _en_carpeta_temporal(root):
            # Los tests corren en la carpeta temporal: sin esta guarda, un test que olvide --local
            # crearia un proyecto de prueba en el Firestore real.
            sys.exit(f"[!!] {root} esta en la carpeta temporal del sistema: no se crea un proyecto en Firestore "
                     "por defecto ahi. Pasa --local (estado en disco) o --firebase <proyecto> explicito.")
        a.firebase = a.firebase or almacen.firebase_por_defecto()
        _init_firestore(a, root)
        return
    h = root / "harness"
    for d in (h / "progress", h / "evals", root / "docs" / "prd",
              root / "docs" / "vault"):
        d.mkdir(parents=True, exist_ok=True)

    backlog = h / "feature_list.json"
    rules_init = dict(DEFAULT_RULES, require_playbook=True, **_dominio_critico(a))   # proyecto nuevo: gates activos
    if a.arquitectura:
        rules_init["arquitectura_proyecto"] = a.arquitectura
    if backlog.exists():
        print(f"[i]  {backlog} ya existe, no se toca")
    else:
        backlog.write_text(json.dumps(
            {"project": a.project, "rules": rules_init, "features": []},
            ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[ok] {backlog}")
    if a.arquitectura:
        import arquitectura_proyecto
        reglas_arq = arquitectura_proyecto.sincronizar_regla_multi_llm(root, a.arquitectura, a.project)
        print(f"[ok] perfil de arquitectura '{a.arquitectura}' fijado ({', '.join(reglas_arq) or 'reglas al dia'})")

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
    if not a.arquitectura:
        print("     Perfil de arquitectura sin definir: pregunta al usuario en formulario")
        print("     (microservices | serverless | hibrida) y corre: stack.py perfil --tipo <elegido> --yes")
    print("     Siguiente: rol producto, PRD inicial y SDD de arquitectura:")
    print("       producto.py borrador --doc prd   (y despues --doc sdd)")
    print("     Cada F-n aprobada entra al backlog con  add.py --name '<nombre>' --candidata F-n")


def _dominio_critico(a) -> dict:
    """Las reglas de dominio critico que se pidieron al crear el proyecto (formal.py)."""
    out = {}
    if a.dominio_critico is not None:
        out["dominio_critico"] = [x.strip() for x in a.dominio_critico.split(",") if x.strip()]
    if a.rutas_criticas:
        out["rutas_criticas"] = [x.strip() for x in a.rutas_criticas.split(",") if x.strip()]
    return out


def _en_carpeta_temporal(root: Path) -> bool:
    import tempfile
    for t in {tempfile.gettempdir(), "/tmp", "/private/tmp", "/var/folders", "/private/var/folders"}:
        try:
            root.relative_to(Path(t).resolve())
            return True
        except (ValueError, OSError):
            continue
    return False


def _remoto_de_red(root: Path) -> str | None:
    import almacen
    code, url = almacen._git(root, "remote", "get-url", "origin", timeout=10)
    return url if code == 0 and almacen.es_remoto_de_red(url) else None


def _init_firestore(a, root: Path) -> None:
    """Crea el proyecto en Firestore y deja en la carpeta solo el marcador."""
    import almacen
    import feature_map
    import guardrails
    existente = almacen.leer_marcador(root)
    if existente:
        print(f"[i]  {existente['ruta']} ya existe (proyecto {existente['proyecto']} en {existente['firebase']}), "
              "no se toca")
        return
    if (root / "harness" / "feature_list.json").exists():
        sys.exit(f"[!!] {root} ya tiene harness/feature_list.json local. Para llevarlo a Firestore usa "
                 "estado_remoto.py migrar: sube lo que hay y lo verifica antes de quitarlo. "
                 "Para seguir en disco: init.py --local.")
    remoto = _remoto_de_red(root)
    try:
        estado = almacen.EstadoProyecto(a.project, a.firebase, a.base)
        ya = estado.doc_proyecto()
    except almacen.ErrorAlmacen as exc:
        sys.exit(f"{exc}\n     El proyecto se crea en Firestore por defecto. Para crearlo en disco: init.py --local.")
    if ya is not None:
        if remoto and almacen.normalizar_remoto(ya.get("git_remoto") or "") == almacen.normalizar_remoto(remoto):
            marcador = almacen.escribir_marcador(root, a.project, a.firebase, a.base)
            print(f"[ok] el proyecto {a.project} ya existia en {estado} con este mismo remoto git: "
                  f"solo se escribio {marcador}")
            return
        sys.exit(f"[!!] ya hay un proyecto '{a.project}' en {estado}"
                 + (f" (remoto git {ya.get('git_remoto')})" if ya.get("git_remoto") else " (sin remoto git anotado)")
                 + ". No se mezclan dos proyectos: elige otro --project. Si es este mismo repo, "
                   "commitea harness/proyecto.toml desde la maquina donde ya esta.")
    _, locales = almacen.leer_local(root)       # archivos sueltos en harness/ (p. ej. atlassian.json): mandan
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
    archivos.update(locales)
    rules_init = dict(DEFAULT_RULES, require_playbook=True, **_dominio_critico(a))   # proyecto nuevo: gates activos
    if a.arquitectura:
        rules_init["arquitectura_proyecto"] = a.arquitectura
    try:
        estado.crear({"project": a.project, "rules": rules_init, "features": []}, archivos, git_remoto=remoto)
        code, head = almacen._git(root, "rev-parse", "HEAD")
        if code == 0 and head:
            estado.anotar_git_commit(head)
    except almacen.ErrorAlmacen as exc:
        sys.exit(f"{exc}")
    if a.arquitectura:
        import arquitectura_proyecto
        arquitectura_proyecto.sincronizar_regla_multi_llm(root, a.arquitectura, a.project)
    if locales:
        fresco = almacen.EstadoProyecto(a.project, a.firebase, a.base)
        distintos = [r for r, c in locales.items() if fresco.leer_archivo(r) != c]
        if distintos:
            sys.exit(f"[!!] no quedaron iguales en Firestore: {', '.join(distintos)}; harness/ local no se toca")
        almacen._borrar_local(root)
        print(f"[ok] {len(locales)} archivos que ya estaban en harness/ quedaron en Firestore y se quitaron de la carpeta")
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
