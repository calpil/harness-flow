#!/usr/bin/env python3
"""Paquete de revision. NO sella nada: el sello lo pone
gate.py revision --veredicto.

  revision.py --feature <id>              resumen legible
  revision.py --feature <id> --briefing   contexto para delegar a un subagente

El review lo hace un SUBAGENTE en contexto aislado (delegate_task en Hermes;
en Claude Code la tool Agent con subagent_type harness-flow:revisor; en AGY / Gemini
`invoke_subagent` con TypeName "self", Model "inherit", Workspace "inherit"), que no vio
como se implemento. Un revisor que recuerda haber escrito el codigo se aprueba
solo; uno que solo ve spec + diff, no.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

TOPE_DIFF = 60000
from comun import (cubre_acs, get_feature, git, impl_path, load_backlog,  # noqa: E402
                   paths, review_path, sello_revision, sig_fresh, spec_ac_lineas,
                   spec_acs, spec_estado, spec_path)


def arbol_feature(p, f) -> tuple[Path, str | None]:
    """Devuelve (arbol a revisar, aviso). NUNCA cae en silencio a la raiz.

    La raiz esta parada en la rama de integracion (develop): revisar ahi es
    revisar el trabajo de todos menos el de la feature.
    """
    wt = f.get("worktree")
    if wt and Path(wt).is_dir():
        return Path(wt), None
    if wt:
        return Path(p["root"]), (f"worktree declarado INEXISTENTE ({wt}); "
                                 "lo de abajo NO es el arbol de la feature")
    return Path(p["root"]), ("la feature no tiene worktree: lo de abajo es la raiz "
                             f"({p['root']}), parada en la rama de integracion")


def diff_feature(p, f, stat=False) -> tuple[str, str | None]:
    """Diff base..HEAD del worktree. Sin HEAD~1: una feature son N commits."""
    arbol, aviso = arbol_feature(p, f)
    # 'develop' hardcodeado mentia en proyectos cuya rama_base es otra: el
    # merge-base fallaba y el revisor se quedaba sin diff sin saber por que.
    base = (f.get("base_sha") or f.get("base_branch")
            or load_backlog(p)["rules"].get("rama_base") or "develop")
    code, out = git(["merge-base", base, "HEAD"], arbol)
    if code == 0 and out.strip():
        code, diff = git(["diff", *(["--stat"] if stat else []), out.strip(), "HEAD"], arbol)
        if code == 0:
            return diff, aviso
        return "", (aviso or "") + f" | no se pudo diffear contra {base}"
    nuevo = (f"no pude resolver la base '{base}' en {arbol}: sin diff de feature "
             "confiable, el revisor debe leer los archivos")
    return "", (f"{aviso} | {nuevo}" if aviso else nuevo)


def datos(a):
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    return p, f, sp, sp.read_text(encoding="utf-8")


def cmd_resumen(a) -> None:
    p, f, sp, stext = datos(a)
    acs = spec_acs(stext)

    print(f"== Paquete de revision - Feature #{f['id']}: {f.get('name')} ==\n")
    print(f"Spec:  {sp.name}  [Estado: {spec_estado(stext)}]"
          f"{'' if sig_fresh(sp, f.get('last_spec_sig')) else '  <- SELLO INVALIDO'}")
    print(f"AC declarados ({len(acs)}): {', '.join(acs) or 'NINGUNO'}\n")

    lineas_ac = spec_ac_lineas(stext)
    for ac in acs:
        print(f"   {lineas_ac.get(ac, ac)[:160]}")

    ip = impl_path(p, f)
    print(f"\nEvidencia: {ip.name if ip.exists() else 'AUSENTE'}")
    if ip.exists():
        cub, faltan = cubre_acs(ip.read_text(encoding="utf-8"), acs)
        print(f"   cubre: {', '.join(cub) or 'ninguno'}")
        if faltan:
            print(f"   FALTAN: {', '.join(faltan)}")

    rp = review_path(p, f)
    print(f"\nReview: {rp.name if rp.exists() else 'AUSENTE'}")
    if rp.exists():
        print(f"   sello actual: {sello_revision(rp.read_text(encoding='utf-8')) or 'sin sellar'}")

    arbol, aviso = arbol_feature(p, f)
    diff, aviso_diff = diff_feature(p, f, stat=True)
    print(f"\nArchivos tocados (en {arbol}):")
    if aviso or aviso_diff:
        print(f"   [!!] {aviso or aviso_diff}")
    print("   " + ("\n   ".join(
        [l for l in diff.splitlines() if l.strip()][:25]) if diff
        else "(sin diff disponible)"))

    print("\n[i]  Esto es SOLO LECTURA. Delega el review a un subagente:")
    print(f"     revision.py --feature {f['id']} --briefing")
    print("     y sella su veredicto con:")
    print(f"     gate.py revision --feature {f['id']} --veredicto approved")


def cmd_briefing(a) -> None:
    """Contexto autocontenido para el subagente: no sabe nada de esta sesion."""
    p, f, sp, stext = datos(a)
    data = load_backlog(p)
    acs = spec_acs(stext)
    wt, aviso_arbol = arbol_feature(p, f)
    aviso_diff = None
    ip = impl_path(p, f)
    rp = review_path(p, f)

    if "multi_repo" in f:
        from multirepo import Invalid, check_registered, git as repo_git
        import json
        try:
            manifest = check_registered(p, f, load_backlog(p)["rules"])
            parts = ["MAPA MULTI-REPO VALIDADO (fuente y tip destino):", json.dumps(manifest, indent=2),
                     "Revisa TODOS los repos y ambos SHAs; el recibo no prueba los AC."]
            for row in manifest["repos"]:
                parts.append(f"\n{row['microservicio']} — inventario base..fuente:")
                parts.append(repo_git(row["repo"], "diff", "--stat", "--no-ext-diff", "--no-textconv",
                                      row["base_sha"], row["source_sha"], "--"))
            diff = "\n".join(parts)
        except Invalid as exc:
            sys.exit(f"[!!] multi-repo: {exc}")
    else:
        diff, aviso_diff = diff_feature(p, f)
        if len(diff) > TOPE_DIFF:
            # Un diff cortado en silencio es un revisor que cree haberlo visto
            # entero: la cola, que es donde suele estar lo ultimo escrito,
            # desaparecia sin una sola marca.
            omitidas = len(diff[TOPE_DIFF:].splitlines())
            diff = (diff[:TOPE_DIFF] +
                    f"\n\n[!!] DIFF TRUNCADO por el briefing: faltan ~{omitidas} lineas "
                    f"({len(diff) - TOPE_DIFF} caracteres). NO concluyas sobre lo que no "
                    "ves: lee esos archivos en el arbol antes de dictaminar.")

    print("=" * 72)
    print("CONTEXTO PARA EL SUBAGENTE REVISOR "
          "(delegate_task en Hermes | Agent en Claude Code | invoke_subagent 'self' / agy -p en AGY | "
          "gemini -m gemini-4-neon -p en Gemini CLI | spawn_subagent en Grok)")
    print("=" * 72)
    try:
        import modelo
        lineas_mod = modelo.lineas_modelo_gemini("revisor")
        if lineas_mod:
            print("\n".join(lineas_mod) + "\n")
    except Exception:
        pass
    try:
        import arquitectura_proyecto
        lineas_perf = arquitectura_proyecto.lineas_contexto(p["root"], data, rol="revisor")
        if lineas_perf:
            print("\n".join(lineas_perf) + "\n")
    except Exception:
        pass
    for x in (aviso_arbol, aviso_diff):
        if x:
            print(f"[!!] {x}\n"
                  "     NO selles un veredicto sobre este paquete: arregla el arbol\n"
                  "     de la feature primero (worktree.py start / --base).\n")
    try:
        import contexto
        est = contexto.estado_contexto(p)
        if not est["fresco"]:
            print(f"[!] CONTEXTO VENCIDO ({', '.join(est['vencidas'])}): el brief de "
                  "abajo puede no reflejar el arbol actual. Refresca con "
                  "contexto.py refrescar antes de delegar.\n")
        contexto.cmd_brief(argparse.Namespace(
            feature=str(f["id"]), max_lineas=a.max_lineas_brief,
            max_archivos=10, max_lecciones=10, max_relacionados=0, con_producto=False, con_hallazgos=False,
            con_modo=False,      # las ordenes del implementer no son del revisor
            con_reglas=False))   # las reglas van una vez, en el bloque de normativa de abajo
        print()
    except Exception as exc:
        print(f"[!] sin brief de contexto ({exc}); el revisor arranca solo con spec + diff.\n")
    print(f"""
Eres el REVISOR de la feature #{f['id']} '{f.get('name')}' del proyecto
{load_backlog(p).get('project')}. No implementaste esto y no debes asumir que
esta bien. Responde SIEMPRE en espanol.

Tu trabajo: decidir si CADA criterio de aceptacion esta realmente cumplido en el
codigo, citando `archivo:linea`. No aceptes la palabra del implementer.

Raiz del proyecto: {p['root']}
Arbol QUE DEBES REVISAR: {'ver mapa multi-repo completo abajo' if 'multi_repo' in f else wt}
Lee el codigo DENTRO de ese arbol. La raiz del proyecto esta parada en la rama
de integracion y NO contiene el trabajo de esta feature: citar `archivo:linea`
leido ahi es citar codigo de otra rama.

Si tienes el MCP `codebase-memory-mcp`, usalo para ORIENTARTE (quien llama a un
simbolo, que toca un cambio: `search_graph`, `trace_path`) en vez de leer el repo
a ciegas. Su indice es de la raiz (rama de integracion), NO del arbol de la
feature: sirve para saber donde mirar, nunca como cita. Toda cita
`archivo:linea` sale de leer el archivo en el arbol de arriba.

Criterios de aceptacion a verificar ({len(acs)}):""")
    lineas_ac = spec_ac_lineas(stext)
    for ac in acs:
        print(f"  {lineas_ac.get(ac, ac)}")

    # Las normas que se auditan salen del mismo registro que recibio quien escribio
    # el codigo (contexto.py brief): no se bloquea por algo que no se le dijo, y la
    # lista es la misma en cualquier host, tenga o no agents/revisor.md.
    import normas
    normas_revisor = "\n".join(normas.lineas_para_revisar(f["id"], p["root"]))
    acta_normas = "\n".join(normas.lineas_acta())
    try:
        det, activadas, sin_medir = normas.detectar(p, load_backlog(p), f, stext)
    except Exception as exc:
        det, activadas, sin_medir = {}, {}, [str(exc)]
    materias = "\n".join(normas.lineas_detectadas(det, sin_medir))
    # Code Complete por paso: la skill del revisor y las que la feature activa. Con un
    # spec aprobado desde que la regla existe, el acta las exige leidas.
    exigidas = set(normas.skills_del_acta(activadas, f)) if f.get("skills_libro") else False
    skills_libro = "\n".join(normas.lineas_skills(("revisor",), f["id"], p["root"], activadas,
                                                  exige=exigidas))
    print(f"""
Archivos que debes leer tu mismo (no confies en este resumen):
  spec:      {sp}
  evidencia: {ip if ip.exists() else '(no existe: es un hallazgo)'}

Entregable: escribe {rp} con este formato exacto, una fila por CADA AC:

| AC | Veredicto | Cita |
|----|-----------|------|
| AC-1 | ok | ruta/archivo.ts:42 |

Veredictos validos por fila: ok / falla / no verificable.

{acta_normas}

Al final, una seccion '## Observaciones' con deuda o riesgos.

NO selles el archivo ni escribas una linea 'Revisado:'. El sello lo pone el
gate. Termina informando: veredicto global (approved / changes_requested /
blocked) y el motivo en una frase.

Criterio del veredicto global:
- approved: cada AC cumplido y medido por ti, y ningun hallazgo bloqueante ni
  mayor.
- changes_requested / blocked: solo por un AC que falla o que no pudiste medir,
  o por un hallazgo bloqueante o mayor.
- Clasifica cada hallazgo (bloqueante / mayor / menor / info) y di por que. Los
  menores e informativos van a '## Observaciones': NO bajan el veredicto ni abren otra ronda.

Reglas:
- Un AC sin cita `archivo:linea` NO es 'ok'.
- Si la evidencia cita una linea que no existe o no hace lo que dice, es 'falla'.
- Audita la integridad de los tests en el diff: si se borro, salto (skip) o debilito un test existente para forzar el verde, o si el test es tautologico (recalcula el valor esperado con la misma logica del codigo en vez de contrastar contra el AC en la costura publica), reportalo como hallazgo mayor/bloqueante.
{normas_revisor}
- No modifiques codigo. Solo lees y escribes {rp.name}.

{materias}
{skills_libro}
""")
    # Normativa de CADA stack que la feature toca: un repo por linea, y las reglas
    # una vez por stack. Antes se anunciaba solo el del arbol de la feature.
    try:
        import contexto
        import stack
        from comun import micros_de_contexto
        micros = micros_de_contexto(f, stext)
        repos, _ = contexto._repos_de_la_feature(p, f, micros)
        if wt and all(Path(wt).resolve() != r for _, r in repos):
            repos.insert(0, (Path(wt).name, Path(wt).resolve()))
        por_stack: dict[str, list[str]] = {}
        confianza: dict[str, int] = {}
        for nombre, ruta in repos:
            det_st = stack.detectar_stack_directorio(ruta)
            if det_st["stack"] != "generico":
                por_stack.setdefault(det_st["stack"], []).append(nombre)
                confianza.setdefault(det_st["stack"], det_st["confidence"])
        for sid, nombres in por_stack.items():
            manifest = stack.cargar_manifest(sid)
            normativa = manifest.get("normative", {})
            print(f"Normativa de Arquitectura del Stack ({manifest['name']}):\n"
                  f"- Stack detectado: {sid} (confianza: {confianza[sid]}%) en: {', '.join(nombres)}\n"
                  "- Reglas arquitectonicas obligatorias que DEBES auditar en el diff:")
            for ck, cv in normativa.get("architecture_constraints", {}).items():
                print(f"  * {ck}: {contexto.texto_restriccion(cv)}")
            reglas = normativa.get("rules", [])
            if reglas:
                print(f"- Reglas completas del stack ({', '.join(reglas)}): su TEXTO va abajo, junto al indice\n"
                      "  de skills del stack. Mandan sobre cualquier ejemplo.")
            print("- AUDITORIA OBLIGATORIA: Cualquier violacion a los limites de capas de ESTE stack\n"
                  "  (dominio que importa frameworks, transporte o persistencia; aplicacion que importa\n"
                  "  adaptadores; bypass de puertos) DEBE clasificarse como hallazgo BLOQUEANTE o MAYOR.")
            print("- AUDITORIA DE VERSIONES Y SEGURIDAD: Verifica que no se introduzcan librerias\n"
                  "  con CVEs conocidos o APIs deprecadas. La documentacion oficial, el id de\n"
                  "  Context7 y el escaner de este stack van abajo, en su bloque DOCUMENTACION VIGENTE.\n")
        # El texto completo de las reglas y el indice de skills: el revisor no depende
        # de que su host los cargue ni de que esten instalados en el repo.
        extras_wt = [(Path(wt).name, Path(wt).resolve())] if wt and Path(wt).is_dir() else None
        reglas = contexto.lineas_reglas(
            p, load_backlog(p), f, micros, rol="revisor", repos_extra=extras_wt
        )
        if reglas:
            print("\n".join(reglas) + "\n")
    except Exception as exc:
        print(f"[!] no se pudo cargar la normativa del stack ({exc}): revisa las reglas en el repo.\n")
    # Solo un sello del gate cuenta como ronda cerrada: un 'Veredicto propuesto'
    # tipeado por un revisor anterior no lo es.
    anterior = sello_revision(rp.read_text(encoding="utf-8")) if rp.exists() else None
    if anterior in ("changes_requested", "blocked"):
        print(f"""RONDA DE SEGUIMIENTO: {rp.name} ya tiene un review sellado '{anterior}'.
Leelo antes de empezar. Verifica SOLO que sus hallazgos bloqueantes y mayores
esten resueltos y que cada AC siga cumplido: no salgas a buscar hallazgos nuevos.
Lo nuevo que veas sin buscarlo va a Observaciones, salvo que sea bloqueante o
mayor. Tope: dos rondas por feature. Si aparece algo mayor NUEVO, no pidas otra
ronda: escalalo al usuario en el veredicto, con su evidencia.
""")
    # Chequeo automatizado OWASP sobre el diff (secretos A07:2025 y manifiestos de dependencias A03:2025).
    try:
        import seguridad
        sec = seguridad.auditar_diff_feature(p, load_backlog(p), f)
        if sec["secrets"] or sec["deps_por_repo"]:
            print("ALERTAS AUTOMATICAS DE SEGURIDAD (OWASP):")
            for s in sec["secrets"]:
                print(f"  [!!] BLOQUEANTE (A07:2025): posible {s['rule']} en {s['file']}:{s['line']} — "
                      "verifica en el arbol de la feature sin imprimir el valor del secreto.")
            for dep in sec["deps_por_repo"]:
                archivos = ", ".join(dep["files"][:5]) + ("..." if len(dep["files"]) > 5 else "")
                print(f"  [!] DEPENDENCIAS TOCADAS (A03:2025) en {dep['repo_name']} ({archivos}): "
                      f"exige la auditoria en verde: " + seguridad.linea_auditoria(f, dep))
            print()
    except Exception:
        pass
    # Chequeo automatizado de Guardrails deterministas y Feature Map / Feedback Loop.
    try:
        import guardrails
        # Los secretos ya salieron arriba, en ALERTAS AUTOMATICAS DE SEGURIDAD.
        gr = guardrails.auditar_feature(p, load_backlog(p), f, con_secretos=False)
        if gr["bloqueos"] or gr["avisos"] or gr["errores_medicion"]:
            print("ALERTAS AUTOMATICAS DE GUARDRAILS DETERMINISTAS:")
            for bl in gr["bloqueos"]:
                loc = f"{bl['file']}:{bl['line']}" if bl["line"] else bl["file"]
                print(f"  [!!] BLOQUEANTE [{bl['id']}] en {loc}: {bl['mensaje']}")
            for em in gr["errores_medicion"]:
                print(f"  [!!] BLOQUEANTE (sin medir): {em}")
            for av in gr["avisos"]:
                loc = f"{av['file']}:{av['line']}" if av["line"] else av["file"]
                print(f"  [!]  AVISO [{av['id']}] en {loc}: {av['mensaje']}")
            print()
    except Exception as exc:
        print(f"ALERTAS AUTOMATICAS DE GUARDRAILS DETERMINISTAS:\n  [!!] error al evaluar guardrails: {exc}\n")
    try:
        import feature_map
        fm_fallos, fm_avisos = feature_map.validar_feature(p, load_backlog(p), f, stext, modo_check=False)
        if fm_fallos or fm_avisos:
            print("ALERTAS DE FEATURE MAP Y FEEDBACK LOOP:")
            for x in fm_fallos:
                print(f"  [!!] MAYOR: {x}")
            for x in fm_avisos:
                print(f"  [!]  AVISO: {x}")
            print()
    except Exception:
        pass
    try:
        import playbook
        tipo = f.get("kind") or "feature"
        print(f"PLAYBOOK {tipo.upper()} - lo que el revisor mira por el tipo:")
        for x in playbook.seccion(tipo, "revisor"):
            print(f"  {x.strip()}")
        skills = playbook.lineas_skills(p, load_backlog(p), f, stext, "revisor", con_diff=True)
        if skills:
            print("SKILLS DEL PLAYBOOK para revisar" + (" (EXIGIDAS: un approved no se sella sin leerlas)"
                                                         if f.get("playbook") else "") + ":")
            print("\n".join(skills))
        print()
    except ValueError:
        pass
    if f.get("playbook"):
        try:
            import impacto
            dependientes, sin_medir = impacto.medir(p, load_backlog(p), f)
            if dependientes is None:
                print(f"RADIO DE IMPACTO: sin medir ({sin_medir}). Revisa a mano quien usa lo que el diff cambia.\n")
            elif dependientes:
                print("RADIO DE IMPACTO - codigo FUERA del diff que usa lo que la feature cambio. El review responde por "
                      "cada archivo en una seccion `## Radio de impacto` (que comprobaste y como); sin eso no se sella "
                      "un approved:")
                print("\n".join(impacto.lineas(dependientes)))
                print()
        except Exception as exc:
            print(f"RADIO DE IMPACTO: no se pudo medir ({exc})\n")
    import decision
    if decision.de_la_feature(f):
        print("DECISIONES DE IMPLEMENTACION (decision.py). Por cada una que se aparta del spec o del SDD, el "
              "review la nombra (DI-n) y dice si se acepta y por que:")
        for x in decision.lineas(f):
            print(f"  {x}")
        print()
    if f.get("anti_relleno"):
        try:
            import relleno
            pend, _ = relleno.pendientes(p, load_backlog(p), f)
            if pend:
                print(f"RELLENO PENDIENTE ({len(pend)}): un approved no se sella con esto; anotalo en el review:")
                for x in relleno.lineas_pendientes(pend)[:20]:
                    print(f"  [!]  {x}")
                print()
        except Exception as exc:
            print(f"RELLENO: no se pudo medir ({exc})\n")
    print("-" * 72)
    print("DIFF DE LA FEATURE")
    print("-" * 72)
    print(diff if diff else "(sin diff disponible; el revisor debe leer los archivos)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--feature", required=True)
    ap.add_argument("--briefing", action="store_true",
                    help="imprime el contexto para el subagente revisor")
    ap.add_argument("--max-lineas-brief", type=int, default=70,
                    dest="max_lineas_brief",
                    help="tope de lineas del brief de contexto dentro del briefing")
    a = ap.parse_args()
    (cmd_briefing if a.briefing else cmd_resumen)(a)


if __name__ == "__main__":
    main()
