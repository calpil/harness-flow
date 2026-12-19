#!/usr/bin/env python3
"""Jira / Confluence. Solo actua si existe harness/atlassian.json.

El binding (sitio, proyecto, space) es versionable; el TOKEN nunca:
va en ~/.harness-hub/.env o en el entorno como ATLASSIAN_EMAIL /
ATLASSIAN_API_TOKEN.

  atlassian.py status
  atlassian.py bind --site x.atlassian.net --jira-project K --confluence-space S
  atlassian.py push --feature <id>          # crea/actualiza Jira + Confluence
  atlassian.py outbox                       # lo pendiente, para drenar con MCP
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (get_feature, hub_env, load_backlog, now_iso, paths,  # noqa: E402
                   save_backlog, spec_ac_lineas, spec_acs, spec_path)


def binding(p):
    if not p["atlassian"].exists():
        sys.exit("[i]  este proyecto no tiene harness/atlassian.json: la integracion\n"
                 "     esta apagada y el flujo funciona igual.\n"
                 "     Si el usuario quiere integrarla, PREGUNTALE a que proyecto Jira\n"
                 "     y space de Confluence pertenece el repo, y corre:\n"
                 "       atlassian.py bind --site <x> --jira-project <K> --confluence-space <S>")
    return json.loads(p["atlassian"].read_text(encoding="utf-8"))


def credenciales():
    e = hub_env()
    email = os.environ.get("ATLASSIAN_EMAIL") or e.get("ATLASSIAN_EMAIL")
    token = os.environ.get("ATLASSIAN_API_TOKEN") or e.get("ATLASSIAN_API_TOKEN")
    return email, token


def api(site, email, token, metodo, ruta, cuerpo=None):
    url = f"https://{site}{ruta}"
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    auth = base64.b64encode(f"{email}:{token}".encode()).decode()
    req = urllib.request.Request(url, data=datos, method=metodo, headers={
        "Authorization": f"Basic {auth}", "Content-Type": "application/json",
        "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            txt = r.read().decode()
            return r.status, (json.loads(txt) if txt else {})
    except urllib.error.HTTPError as ex:
        return ex.code, {"error": ex.read().decode()[:500]}
    except Exception as ex:
        return 0, {"error": str(ex)}


def cmd_status(args) -> None:
    p = paths(); b = binding(p)
    email, token = credenciales()
    print(f"sitio:      {b.get('site')}")
    print(f"proyecto:   {b.get('jira_project')}")
    print(f"space:      {b.get('confluence_space')}")
    print(f"issue type: {b.get('issue_type','Story')}")
    if not (email and token):
        print("\n[i]  sin token: el push queda en la OUTBOX para drenarlo con tu MCP de\n"
              "     Atlassian. Para push directo define ATLASSIAN_EMAIL y\n"
              "     ATLASSIAN_API_TOKEN en ~/.harness-hub/.env")
        return
    code, data = api(b["site"], email, token, "GET",
                     f"/rest/api/3/project/{b['jira_project']}")
    print(f"\n[{'ok' if code == 200 else '!!'}] Jira responde {code}"
          + (f" — {data.get('name')}" if code == 200 else f" — {data.get('error','')[:200]}"))


def cmd_bind(args) -> None:
    p = paths()
    p["harness"].mkdir(parents=True, exist_ok=True)
    p["atlassian"].write_text(json.dumps({
        "site": args.site, "jira_project": args.jira_project,
        "confluence_space": args.confluence_space,
        "issue_type": args.issue_type}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")
    print(f"[ok] {p['atlassian']} (versionable: no contiene credenciales)")


def _intent(p, tipo, payload):
    d = p["harness"] / "outbox"; d.mkdir(parents=True, exist_ok=True)
    existentes = [int(m.group(1)) for f in d.glob("*.json")
                  if (m := re.match(r"^(\d+)-", f.name))]
    n = max(existentes, default=0) + 1
    contenido = json.dumps({"tipo": tipo, "at": now_iso(), **payload},
                           ensure_ascii=False, indent=2) + "\n"
    while True:
        f = d / f"{n:04d}-{tipo}.json"
        try:
            with f.open("x", encoding="utf-8") as fh:
                fh.write(contenido)
            return f
        except FileExistsError:
            n += 1


def titulo_confluence(f: dict) -> str:
    return f"Feature #{f['id']} - {f.get('name','')}"


def _doc_md(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else "_(no existe)_"


def cuerpo_confluence(p: dict, f: dict, acs: list[str]) -> str:
    """HTML storage simple: documentacion del harness embebida en una pagina."""
    sp, ip, rp = spec_path(p, f), p["docs"] / f"impl-{f['id']}.md", p["docs"] / f"review-{f['id']}.md"
    prd, sdd = p["docs"] / "prd" / "PRD-master.md", p["docs"] / "sdd.md"
    filas = "".join(f"<li>{html.escape(ac)}</li>" for ac in acs) or "<li>Sin AC declarados</li>"
    secciones = []
    for titulo, path in (("PRD", prd), ("SDD", sdd)):
        if path.exists():
            secciones.append((titulo, path))
    secciones.extend([
        ("Spec", sp),
        ("Evidencia", ip),
        ("Review", rp),
    ])
    docs = "".join(
        f"<h2>{html.escape(titulo)}</h2><p><code>{html.escape(str(path.relative_to(p['root'])) if path.exists() else str(path))}</code></p>"
        f"<pre>{html.escape(_doc_md(path))}</pre>"
        for titulo, path in secciones
    )
    jira = f.get("jira_key") or "sin Jira"
    return (
        f"<h1>{html.escape(titulo_confluence(f))}</h1>"
        f"<p><strong>Estado:</strong> {html.escape(str(f.get('status','')))}<br />"
        f"<strong>Jira:</strong> {html.escape(str(jira))}</p>"
        f"<h2>Criterios de aceptacion</h2><ul>{filas}</ul>"
        f"{docs}"
    )


def sync_confluence(p: dict, b: dict, email: str, token: str, data: dict, f: dict, acs: list[str]) -> None:
    space = b.get("confluence_space")
    if not space:
        return
    code, r = api(b["site"], email, token, "GET", f"/wiki/rest/api/space/{space}")
    if code >= 300 or code == 0:
        sys.exit(f"[!!] Confluence rechazo el space {space} ({code}): {r.get('error','')[:300]}")
    title = titulo_confluence(f)
    body = {"storage": {"value": cuerpo_confluence(p, f, acs), "representation": "storage"}}
    results = []
    if f.get("confluence_page_id"):
        page_id = f["confluence_page_id"]
        code, r = api(b["site"], email, token, "GET",
                      f"/wiki/rest/api/content/{page_id}?expand=version")
        if code == 200:
            results = [r]
        elif code not in (404,):
            sys.exit(f"[!!] Confluence rechazo la pagina guardada {page_id} ({code}): {r.get('error','')[:300]}")
    if not results:
        q = urllib.parse.urlencode({"spaceKey": space, "title": title, "expand": "version"})
        code, r = api(b["site"], email, token, "GET", f"/wiki/rest/api/content?{q}")
        if code >= 300 or code == 0:
            sys.exit(f"[!!] Confluence rechazo la busqueda de pagina ({code}): {r.get('error','')[:300]}")
        results = r.get("results") or []
    if results:
        page = results[0]
        page_id = page["id"]
        version = int((page.get("version") or {}).get("number", 1)) + 1
        code, r = api(b["site"], email, token, "PUT", f"/wiki/rest/api/content/{page_id}", {
            "id": page_id, "type": "page", "title": title, "space": {"key": space},
            "version": {"number": version}, "body": body})
        accion = "actualizada"
    else:
        code, r = api(b["site"], email, token, "POST", "/wiki/rest/api/content", {
            "type": "page", "title": title, "space": {"key": space}, "body": body})
        accion = "creada"
    if code >= 300 or code == 0:
        sys.exit(f"[!!] Confluence rechazo la pagina ({code}): {r.get('error','')[:300]}")
    f["confluence_page_id"] = r.get("id") or (results[0]["id"] if results else None)
    f["confluence_page_title"] = title
    f["confluence_synced_at"] = now_iso()
    save_backlog(p, data)
    print(f"[ok] Confluence {accion}: {title} -> {f.get('confluence_page_id')}")


def cmd_push(args) -> None:
    p = paths(); b = binding(p)
    data = load_backlog(p); f = get_feature(data, args.feature)
    sp = spec_path(p, f)
    acs = spec_acs(sp.read_text(encoding="utf-8")) if sp.exists() else []
    tipo = {"bug": "Bug", "task": "Task", "refactor": "Task", "investigacion": "Task",
            "normalizacion": "Task"}.get(f.get("kind"), b.get("issue_type", "Story"))
    resumen = f"#{f['id']} {f.get('name')}"
    email, token = credenciales()

    if not (email and token):
        confluence = None
        if b.get("confluence_space"):
            confluence = _intent(p, "confluence-upsert", {
                "feature": f["id"], "space": b["confluence_space"],
                "title": titulo_confluence(f), "body": cuerpo_confluence(p, f, acs)})
        ruta = _intent(p, "jira-upsert", {"feature": f["id"], "issue_type": tipo,
                                          "resumen": resumen, "acs": acs,
                                          "project": b["jira_project"]})
        print(f"[ok] intent Jira en la outbox: {ruta}")
        if confluence:
            print(f"[ok] intent Confluence en la outbox: {confluence}")
        print("[i]  drenalo con tu MCP de Atlassian y registra la clave con:")
        print(f"     atlassian.py ack --feature {f['id']} --key <KEY-123>")
        return

    if f.get("jira_key"):
        code, r = api(b["site"], email, token, "PUT",
                      f"/rest/api/3/issue/{f['jira_key']}",
                      {"fields": {"summary": resumen}})
        if code >= 300 or code == 0:
            sys.exit(f"[!!] Jira rechazo la actualizacion de {f['jira_key']} ({code}): {r.get('error','')[:300]}")
        print(f"[ok] actualizado {f['jira_key']} ({code})")
    else:
        code, r = api(b["site"], email, token, "POST", "/rest/api/3/issue", {
            "fields": {"project": {"key": b["jira_project"]},
                       "summary": resumen, "issuetype": {"name": tipo}}})
        # code == 0 es el fallo de red de api() (timeout/DNS/TLS): sin esto, una
        # issue quizas creada quedaba con jira_key null y el reintento duplicaba.
        if code >= 300 or code == 0:
            sys.exit(f"[!!] Jira rechazo la creacion ({code}): {r.get('error','')[:300]}")
        if not r.get("key"):
            sys.exit("[!!] Jira respondio sin 'key': no persisto un enlace vacio.")
        f["jira_key"] = r.get("key"); save_backlog(p, data)
        print(f"[ok] creado {f['jira_key']}")

    padre = f.get("jira_key")
    creadas = f.setdefault("jira_ac_keys", {})
    stext = sp.read_text(encoding="utf-8") if sp.exists() else ""
    lineas_ac = spec_ac_lineas(stext)
    errores_subtasks: list[str] = []
    for ac in acs:
        if creadas.get(ac):
            continue
        texto = lineas_ac.get(ac, ac)[:200]
        code, r = api(b["site"], email, token, "POST", "/rest/api/3/issue", {
            "fields": {"project": {"key": b["jira_project"]},
                       "parent": {"key": padre}, "summary": f"{ac} · {texto}",
                       "issuetype": {"name": "Subtask"}}})
        if 200 <= code < 300 and r.get("key"):
            creadas[ac] = r.get("key")
            print(f"   [ok] subtask {ac} -> {r.get('key')}")
        else:
            err_msg = r.get("error", "")[:200] or ("respuesta sin 'key'" if 200 <= code < 300 else "fallo de red/HTTP")
            errores_subtasks.append(f"{ac} fallo ({code}): {err_msg}")
            print(f"   [!] subtask {ac} fallo ({code})")
    save_backlog(p, data)
    if errores_subtasks:
        sys.exit("[!!] Jira rechazo subtask(s): " + "; ".join(errores_subtasks))
    sync_confluence(p, b, email, token, data, f, acs)


def cmd_ack(args) -> None:
    p = paths(); data = load_backlog(p); f = get_feature(data, args.feature)
    f["jira_key"] = args.key; save_backlog(p, data)
    print(f"[ok] feature #{f['id']} ligada a {args.key}")


def cmd_outbox(args) -> None:
    p = paths()
    d = p["harness"] / "outbox"
    files = sorted(d.glob("*.json")) if d.exists() else []
    if not files:
        print("[i]  outbox vacia")
        return
    print(f"{len(files)} intent(s) pendientes:")
    for f in files:
        j = json.loads(f.read_text(encoding="utf-8"))
        print(f"   {f.name}: {j.get('tipo')} feature #{j.get('feature')}")
    print("\n[i]  ejecutalos con tu MCP de Atlassian, y borra el archivo al confirmarlo.")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    s = sub.add_parser("bind"); s.add_argument("--site", required=True)
    s.add_argument("--jira-project", required=True, dest="jira_project")
    s.add_argument("--confluence-space", dest="confluence_space")
    s.add_argument("--issue-type", default="Story", dest="issue_type")
    s.set_defaults(fn=cmd_bind)
    s = sub.add_parser("push"); s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_push)
    s = sub.add_parser("ack"); s.add_argument("--feature", required=True)
    s.add_argument("--key", required=True); s.set_defaults(fn=cmd_ack)
    sub.add_parser("outbox").set_defaults(fn=cmd_outbox)
    a = ap.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
