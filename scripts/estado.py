#!/usr/bin/env python3
"""Panorama del proyecto: que hay abierto, que gate falta, que tan viejo esta el grafo."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (bloqueos_feature, cubre_acs, detectar_ciclos_dependencias,
                   enmiendas_posteriores, impl_path, load_backlog, paths,
                   requiere_declarados, review_path, sello_revision, sig_fresh,
                   spec_acs, spec_estado, spec_path)
import sync_remoto  # noqa: E402

ABIERTOS = ("todo", "pending", "in_progress", "blocked", "review")
CERRADOS = ("done", "superseded")


def _subir_si_ya_vive_en_firestore() -> None:
    """Al abrir sesion: si esta carpeta tiene el estado en local pero el proyecto ya vive en
    Firestore (mismo nombre y mismo remoto git), lo local se fusiona alla y se borra de aca.

    Es el caso de otra maquina con un clon anterior a la migracion (la VM con Alfa).
    """
    import almacen
    from comun import find_root
    try:
        raiz = find_root()
    except SystemExit:
        return
    try:
        estado = almacen.buscar_por_nombre(raiz)
    except almacen.ErrorAlmacen as exc:
        print(f"[i]  no pude comprobar si este proyecto ya vive en Firestore: {str(exc).splitlines()[0]}",
              file=sys.stderr)
        return
    if estado is None:
        return
    res = almacen.subir_local(raiz, estado)
    if res is not None:
        print("\n".join(almacen.lineas_resumen(res, estado, raiz)), file=sys.stderr)


def _lineas_metodo(p, data, abiertas) -> None:
    """Lo del metodo de trabajo que conviene saber al empezar: autonomia, relevos pendientes y el Feature Map."""
    try:
        import autonomia
        if autonomia.habilitada(data.get("rules")):
            print()
            print("\n".join("   " + x for x in autonomia.lineas_estado(data)))
    except Exception as exc:
        print(f"\n   [!] autonomia: {exc}")
    try:
        import relevo
        con_nota = [f for f in abiertas if f.get("relevo")]
        if con_nota:
            print("\n   Notas de relevo (lo que dejo quien pauso la feature):")
            for f in con_nota:
                print("\n".join("     " + x for x in relevo.lineas(f)))
    except Exception:
        pass
    try:
        import feature_map
        mapa = feature_map.cargar_mapa(p)
        if mapa and (mapa.get("features") or {}):
            aud = mapa.get("auditoria") or {}
            if not aud.get("at"):
                print("\n   [i] el Feature Map nunca se audito contra el codigo: mapa_al_dia.py auditar")
            elif aud.get("con_problemas"):
                print(f"\n   [!] el Feature Map tiene {aud['con_problemas']} entrada(s) que ya no coinciden con el codigo "
                      f"(auditado {str(aud['at'])[:10]}): mapa_al_dia.py auditar")
    except Exception:
        pass

def main(argv: list[str] | None = None) -> None:
    offline = False
    por = None
    if argv is not None:
        ap = argparse.ArgumentParser(description="Panorama del proyecto y validacion remota inicial")
        ap.add_argument("--offline", action="store_true",
                        help="emergencia sin red: consulta solo el estado local sin validar remoto")
        ap.add_argument("--por", help="identidad del desarrollador para distinguir features propias y ajenas")
        a = ap.parse_args(argv)
        offline, por = a.offline, a.por

    _subir_si_ya_vive_en_firestore()
    p = paths()
    data = load_backlog(p)

    # Primero siempre validar contra el remoto y el espejo Memory Hub Postgres.
    try:
        remoto_est = sync_remoto.leer_remoto(p, data, offline=offline, por=por)
    except sync_remoto.ErrorSyncRemoto as exc:
        sys.exit(f"[!!] {exc}")
    yo = remoto_est["yo"]
    data_vista, conflictos = sync_remoto.aplicar_vista_remota(data, remoto_est)

    print(f"== {data.get('project','(sin nombre)')} == {p['root']}")

    reglas = [k for k, v in data["rules"].items() if k.startswith("require_") and v]
    print(f"   reglas activas: {', '.join(reglas) or 'ninguna'}")
    if remoto_est["activo"]:
        hub_tag = (
            f", Hub Postgres {remoto_est['hub_estado']}"
            if remoto_est["hub_estado"] != "no_configurado" else ""
        )
        print(f"   sync remoto: ok ({remoto_est['remoto']}/{remoto_est['base']} @ "
              f"{remoto_est['remote_sha'][:7]}{hub_tag})")
        if remoto_est["hub_aviso"]:
            print(f"   [!] espejo Memory Hub Postgres: {remoto_est['hub_aviso']}")
        if remoto_est["atras_local"]:
            print(f"   [!] tu rama local '{remoto_est['base']}' esta atrasada "
                  f"{remoto_est['atras_local']} commit(s) respecto a "
                  f"{remoto_est['remoto']}/{remoto_est['base']} (corre: worktree.py sync o git pull --ff-only)")
    elif offline:
        print("   sync remoto: omitido (--offline; mostrando solo estado local)")
    elif remoto_est.get("omitido_entorno"):
        print("   sync remoto: omitido (HARNESS_SIN_SYNC_REMOTO)")

    if p["graph"].exists():
        edad = (time.time() - p["graph"].stat().st_mtime) / 3600
        # El mismo tope que usa el refresco (harness/grafos.json -> max_horas, 12 por defecto).
        from comun import grafos_config
        tope = grafos_config(p).get("max_horas", 12)
        marca = "" if edad < tope else "  <- viejo, corre: contexto.py refrescar"
        print(f"   grafo: {p['graph'].name}, {edad:.1f}h de antiguedad{marca}")
    else:
        print(f"   grafo: ausente en {p['graph']} (corre: contexto.py refrescar)")
    vault = "ok" if p["vault"].exists() else "ausente (vault.py build)"
    try:
        import contexto
        est = contexto.estado_contexto(p)
        vault = contexto._estado_vault(est)
        if len(est["raices"]) > 1:
            partes = []
            for r in est["raices"]:
                edad_r = "ausente" if not r["existe"] else f"{r['edad_h']:.1f}h"
                partes.append(f"{r['nombre']}={edad_r}")
            print("   raices del grafo: " + ", ".join(partes))
        if not est["fresco"]:
            print(f"   [!] contexto vencido ({', '.join(est['vencidas'])}): "
                  "corre contexto.py refrescar")
        if est.get("subrepos_sin_grafos"):
            muestra = ", ".join(est["subrepos_sin_grafos"][:6])
            extra = f" (+{len(est['subrepos_sin_grafos']) - 6})" if len(est["subrepos_sin_grafos"]) > 6 else ""
            print(f"   [!] multi-repo sin harness/grafos.json ({muestra}{extra}): "
                  "corre contexto.py init-grafos")
        for aviso in est.get("grafo_avisos") or []:
            print(f"   [!] grafo con problemas: {aviso}")
        for linea in contexto.lineas_graphify_mcp(p, est, p["graph"]):
            print("   " + linea)
        for linea in contexto.lineas_cbm_pendiente(est["cbm_pendientes"],
                                                   est.get("cbm_daemon_sin_socket"),
                                                   est.get("cbm_daemon_sin_identidad")):
            print("  " + linea)
        for linea in contexto.lineas_cbm_sin_indexar(p):
            print("   " + linea)
    except Exception as exc:
        print(f"   [!] no se pudo evaluar el contexto: {exc}")
    print(f"   vault: {vault}")
    print(f"   jira:  {'configurado' if p['atlassian'].exists() else 'sin binding'}")
    try:
        import modelo
        for linea in modelo.lineas_modelo_gemini("estado"):
            print(f"   {linea}")
    except Exception:
        pass
    norm_info = None
    try:
        import stack
        norm_info = stack.auto_normalizar_y_asegurar_cumplimiento(p["root"], data)
        for act in norm_info.get("nivel_1_acciones", []):
            print(f"   {act}")
        # Los worktrees en curso de un repo que no versiona la normativa nacen sin ella.
        from comun import enlazar_normativa, worktrees_abiertos
        con_enlace = [arbol.name for principal, arbol in worktrees_abiertos(data)
                      if enlazar_normativa(principal, arbol)]
        if con_enlace:
            print(f"   normativa del stack enlazada en {len(con_enlace)} worktree(s) que no la traian: "
                  f"{', '.join(con_enlace[:4])}{'...' if len(con_enlace) > 4 else ''}")
        st_detectados = stack.detectar_todos_los_destinos(p["root"])
        st_calpil = [s for s in st_detectados if s["stack"] != "generico"]
        if st_calpil:
            partes_st = [f"{s['name']} en {Path(s['path']).name} (confianza {s['confidence']}%)" for s in st_calpil]
            print("   stacks: " + ", ".join(partes_st))
    except Exception as exc:
        # Un fallo aqui dejaba los repos sin normalizar y sin una linea que lo dijera.
        print(f"   [!] no se pudo normalizar los stacks del proyecto: {exc}")
    try:
        import arquitectura_proyecto
        for linea in arquitectura_proyecto.lineas_estado(p["root"], data):
            print(f"   {linea}")
    except Exception as exc:
        print(f"   perfil arquitectura: [!] no se pudo evaluar: {exc}")
    try:
        import arquitectura
        linea_arq = arquitectura.resumen(p, data)
        if linea_arq:
            print(f"   arquitectura: {linea_arq}")
    except (Exception, SystemExit) as exc:
        print(f"   arquitectura: [!] no se pudo evaluar: {exc}")
    try:
        import feature_map
        print(f"   feature-map: {feature_map.resumen_estado(p, data)}")
    except Exception as exc:
        print(f"   feature-map: [!] no se pudo evaluar: {exc}")
    try:
        import guardrails
        hook = guardrails.resumen_hook(p)
        print(f"   guardrails:  {guardrails.resumen_estado(p)}" + (f" · {hook}" if hook else ""))
    except Exception as exc:
        print(f"   guardrails:  [!] no se pudo evaluar: {exc}")
    try:
        import evals
        linea_ev = evals.resumen_estado(p, data)
        if linea_ev:
            print(f"   evals:       {linea_ev}")
    except Exception as exc:
        print(f"   evals:       [!] no se pudo evaluar: {exc}")
    faltan_docs: list[str] = []
    try:
        import producto
        import gate
        for doc, texto in producto.estado_documentos(p, data).items():
            print(f"   {doc}:   {texto}")
        cob = producto.cobertura(p, data)
        if cob:
            print(f"   candidatas: {cob}")
        faltan_docs = [doc for doc in producto.requeridos(data["rules"])
                       if gate.motivo_doc(p, data, doc)]
    except Exception as exc:
        print(f"   [!] no se pudo evaluar PRD/SDD: {exc}")

    abiertas = [f for f in data_vista["features"] if f.get("status") in ABIERTOS]
    # Un estado nuevo o ausente no prueba un cierre; nunca contar por descarte.
    cerradas = [f for f in data_vista["features"] if f.get("status") in CERRADOS]
    desconocidas = [f for f in data_vista["features"]
                   if f.get("status") not in ABIERTOS + CERRADOS]
    resumen = f"\n   features: {len(abiertas)} abiertas, {len(cerradas)} cerradas"
    desglose = ", ".join(f"{sum(f.get('status') == s for f in cerradas)} {s}"
                         for s in CERRADOS)
    resumen += f" ({desglose})"
    if desconocidas:
        resumen += f", {len(desconocidas)} con estado desconocido"
    print(resumen + "\n")

    if conflictos:
        print("   " + "=" * 68)
        for c in conflictos:
            print(f"   [!!] CONFLICTO DE DESARROLLO: #{c['id']} ({c['name']}) tomada tambien por "
                  f"{sync_remoto.formato_dueno(c['claim'])} [{c['claim'].get('fuente')}]")
        print("        Coordina con tu equipo antes de seguir o libera el duplicado.")
        print("   " + "=" * 68 + "\n")

    import hallazgo
    linea_hallazgos = hallazgo.linea_estado(data)
    if linea_hallazgos:
        print(f"   hallazgos: {linea_hallazgos}\n")

    for f in desconocidas:
        print(f"   [!] #{f['id']} [{f.get('status')}] {f.get('name')}: "
              "estado desconocido; revisa status en feature_list.json")

    f0_obj = next((x for x in data_vista.get("features", []) if str(x.get("id")) == "0"), None)
    if f0_obj and f0_obj.get("status") != "done":
        print("   " + "=" * 68)
        print("   [!] PRIORIDAD ARQUITECTONICA: Feature #0 requerida antes de nuevas features.")
        if norm_info is not None and not norm_info.get("nivel_2_violaciones"):
            # Medido en este arranque: la #0 sigue abierta, pero ya no hay que normalizar.
            print("       El verificador ya no reporta violaciones: cierra la #0 por el flujo")
            print("       (sus AC lo miden con gate.py verify) para liberar las demas.")
        else:
            print("       El codigo base contiene violaciones que deben normalizarse primero.")
        print(f"       -> #{f0_obj['id']}: {f0_obj.get('name')} [{f0_obj.get('status')}]")
        print("       -> Siguiente paso: gate.py approve-spec --feature 0 --yes")
        print("          y resolver violaciones con TDD en worktree.py start --feature 0")
        print("   " + "=" * 68)

    # require_docs_al_dia: sin esos documentos approve-spec se niega, asi que el
    # rol producto va antes que cualquier spec nuevo.
    producto_antes = (f"rol producto antes de cualquier spec: producto.py borrador --doc "
                      f"{faltan_docs[0]} (falta {', '.join(faltan_docs)})") if faltan_docs else ""
    if not abiertas:
        if desconocidas:
            print("   Revisa los estados desconocidos antes de iniciar otra feature.")
        elif producto_antes:
            print(f"   Nada en curso. Primero el {producto_antes}")
        else:
            print("   Nada en curso. Para arrancar: add.py --name '<nombre>' --candidata F-n")
        return

    for f in abiertas:
        _fila(p, f, data_vista, yo=yo)

    _lineas_metodo(p, data_vista, abiertas)
    print("\nSiguiente paso sugerido:")
    en_curso = [f for f in abiertas if f.get("status") == "in_progress"
                and not sync_remoto.es_de_otro_dev(f, yo)]
    en_curso_ajenas = [f for f in abiertas if f.get("status") == "in_progress"
                       and sync_remoto.es_de_otro_dev(f, yo)]
    pendientes = [f for f in abiertas if f.get("status") in ("todo", "pending")]
    listas = [f for f in pendientes if not bloqueos_feature(data_vista, f)]
    if en_curso:
        print(f"   retoma la feature #{en_curso[0]['id']} (ya esta in_progress)")
    elif pendientes and producto_antes:
        print(f"   {producto_antes}")
    elif listas:
        fid = listas[0]["id"]
        print(f"   arranca la #{fid}: worktree.py start --feature {fid}")
    elif pendientes:
        ciclos = detectar_ciclos_dependencias(data_vista)
        if ciclos:
            ciclo_fmt = " -> ".join(f"#{x}" for x in ciclos[0])
            print(f"   [!] CICLO DETECTADO (CLRS): {ciclo_fmt}: rompe la circularidad en feature_list.json")
        else:
            f0 = pendientes[0]
            bloq = ", ".join(bloqueos_feature(data_vista, f0))
            print(f"   la #{f0['id']} esta bloqueada por {bloq}: cierra primero su dependencia")
    elif en_curso_ajenas:
        otros = ", ".join(f"#{f['id']} ({sync_remoto.formato_dueno(sync_remoto.dueno_activo(f))})"
                          for f in en_curso_ajenas[:4])
        print(f"   todas las features en curso pertenecen a otros devs ({otros}); "
              "crea o coordina otra feature.")
    else:
        print("   revisa las features blocked/review antes de iniciar otra.")


def _fila(p, f, data: dict | None = None, yo: dict | None = None) -> None:
    fid = f["id"]
    sp = spec_path(p, f)
    marcas = []
    acs: list[str] = []
    if not sp.exists():
        marcas.append("sin spec")
    else:
        t = sp.read_text(encoding="utf-8")
        acs = spec_acs(t)
        est = spec_estado(t)
        if est != "approved":
            marcas.append(f"spec {est}")
        elif not sig_fresh(sp, f.get("last_spec_sig")):
            marcas.append("spec sello invalido")
        else:
            marcas.append(f"spec ok ({len(acs)} AC)")

    ip = impl_path(p, f)
    if ip.exists():
        _, faltan = cubre_acs(ip.read_text(encoding="utf-8"), acs)
        marcas.append("evidencia ok" if not faltan else f"faltan {len(faltan)} AC")
    else:
        marcas.append("sin evidencia")

    rp = review_path(p, f)
    if rp.exists():
        s = sello_revision(rp.read_text(encoding="utf-8"))
        tarde = enmiendas_posteriores(f, f.get("last_review_enmiendas")) if s else []
        marcas.append(f"review {s or 'sin sello'}"
                      + (f" (anterior a {', '.join(tarde)})" if tarde else ""))
    else:
        marcas.append("sin review")

    try:
        import producto
        marcas += [f"{doc.upper()} cambio desde el spec" for doc in producto.cambiados(p, f)]
    except Exception:
        pass  # el panorama no se cae por esto: la linea prd/sdd ya dijo que fallo

    dueno = sync_remoto.dueno_activo(f)
    ajena = bool(dueno and yo and not sync_remoto.mismo_desarrollador(dueno, yo))
    if dueno:
        if ajena:
            etiq = f"desarrollando por {sync_remoto.formato_dueno(dueno)}"
        else:
            host = f" · {dueno['host']}" if dueno.get("host") else ""
            etiq = f"desarrollando (tu{host})"
        if f.get("_remoto_actualizado") or f.get("_solo_remoto"):
            etiq += f" [{dueno.get('fuente', 'remoto')}]"
        if f.get("_sin_publicar_remoto"):
            etiq += " [SIN publicar en remoto]"
        marcas.append(etiq)
    elif f.get("_sin_publicar_remoto"):
        marcas.append("desarrollando [SIN publicar en remoto]")

    wt = f.get("worktree")
    if ajena:
        marcas.append(f"rama {f.get('branch') or '-'}")
    else:
        marcas.append(f"wt {Path(wt).name}" if wt else "SIN worktree")
    if data is not None and requiere_declarados(f):
        bloq = bloqueos_feature(data, f)
        marcas.append(f"bloqueada por {', '.join(bloq)}" if bloq else "dependencias ok")
    print(f"   #{fid} [{f.get('status')}] {f.get('name')}")
    print(f"        {' · '.join(marcas)}")


if __name__ == "__main__":
    main(sys.argv[1:])
