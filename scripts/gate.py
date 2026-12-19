#!/usr/bin/env python3
"""Gates del harness-flow. TODOS devuelven exit != 0 cuando algo falta.

Este archivo es lo que hace que el proceso sea un gate y no una intencion:
un agente puede olvidarse de una regla, pero no puede hacer que un exit 1
sea un exit 0.

  gate.py check
  gate.py check-spec   --feature <id>
  gate.py approve-spec --feature <id> --yes
  gate.py sellar-tests --feature <id>               (modo pair: la lista de tests; --yes si quita uno)
  gate.py enmienda     --feature <id> --propuesta docs/<propuesta>.md --yes
  gate.py revision     --feature <id> --veredicto approved|changes_requested|blocked
  gate.py verify       --feature <id>
  gate.py close        --feature <id> --status done|blocked --to <rama> [--leccion <clase>]
"""
from __future__ import annotations

import argparse
import fnmatch
import getpass
import hashlib
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (  # noqa: E402
    ENMIENDAS_RE, Reporte, ac_comandos, ac_costuras, acs_faltantes, acs_no_reconocidos,
    avisos_vertical_spec, bitacora, bloqueos_feature, comparar_huellas, cubre_acs,
    detectar_ciclos_dependencias, enlazar_dependencias, enmiendas_posteriores, falta_ac_negativo,
    get_feature, git, impl_path,
    load_backlog, n_enmiendas, now_iso, paths, review_path, save_backlog, sello_revision,
    sig_fresh, sign, spec_acs, spec_estado, spec_huella, spec_path, tests_path,
)
import sync_remoto  # noqa: E402

ABIERTOS = ("in_progress", "blocked", "review")


# --- check maestro ---------------------------------------------------------

def cmd_check(args) -> None:
    p = paths()
    data = load_backlog(p)
    rules = data["rules"]
    r = Reporte()
    print(f"== Harness check: {data.get('project','(sin nombre)')} ==")
    print(f"   raiz: {p['root']}\n")

    offline = getattr(args, "offline", False)
    por = getattr(args, "por", None)
    remoto_est = None
    yo = None
    try:
        remoto_est = sync_remoto.leer_remoto(p, data, offline=offline, por=por)
        yo = remoto_est["yo"]
    except sync_remoto.ErrorSyncRemoto as exc:
        r.fallo(f"sync remoto: {exc}", "comprueba conexion/remoto o corre gate.py check --offline")
        yo = sync_remoto.identidad_actual(sync_remoto.repo_harness(p)[0], por=por)

    if remoto_est and remoto_est["activo"]:
        hub_tag = (
            f" · Hub {remoto_est['hub_estado']}"
            if remoto_est["hub_estado"] != "no_configurado" else ""
        )
        r.ok(f"sync remoto: {remoto_est['remoto']}/{remoto_est['base']} @ "
             f"{remoto_est['remote_sha'][:7]}{hub_tag}")
        if remoto_est["hub_aviso"]:
            r.aviso(f"espejo Memory Hub Postgres: {remoto_est['hub_aviso']}")
        _, conflictos = sync_remoto.aplicar_vista_remota(data, remoto_est)
        for c in conflictos:
            r.fallo(
                f"#{c['id']} conflicto de desarrollo: tomada tambien por "
                f"{sync_remoto.formato_dueno(c['claim'])} ({c['claim'].get('fuente')})",
                f"coordina con ese dev o libera con worktree.py liberar --feature {c['id']}",
            )
        en_des_rem = remoto_est.get("en_desarrollo") or {}
        for f in data["features"]:
            if f.get("status") != "in_progress" or sync_remoto.es_de_otro_dev(f, yo):
                continue
            fid = str(f["id"])
            if fid not in en_des_rem:
                r.fallo(
                    f"#{fid} en desarrollo local sin publicar en "
                    f"{remoto_est['remoto']}/{remoto_est['base']}",
                    f"publica el estado: worktree.py sync --feature {fid}",
                )
    elif offline:
        r.aviso("sync remoto omitido por --offline: no se valido contra origin ni Memory Hub")

    abiertas = [f for f in data["features"] if f.get("status") in ABIERTOS]
    if not abiertas:
        r.info("no hay features abiertas")
    for f in abiertas:
        _check_feature(p, f, rules, r, yo=yo)

    ciclos = detectar_ciclos_dependencias(data)
    if ciclos:
        for c in ciclos:
            r.fallo(f"ciclo de dependencias detectado en backlog: {' -> '.join(f'#{x}' for x in c)}",
                    "rompe la dependencia circular en feature_list.json")

    import producto
    try:
        producto.requeridos(rules)
    except ValueError as exc:
        r.fallo(str(exc), "corrigelo en harness/feature_list.json")
    _check_rutas_protegidas(p, rules, r, data)
    _check_aislamiento(abiertas, r, p, rules, yo=yo)
    _check_arquitectura(p, r)
    r.salir()


def _check_arquitectura(p, r) -> None:
    """El trinquete, visto desde los checkouts del proyecto.

    Aqui es un aviso y no un bloqueo: un checkout parado en una rama anterior a
    la ultima normalizacion trae mas codigo heredado que la base y no es una
    violacion. El bloqueo exacto es el de `close`, que mide cada feature contra
    su propio commit base.
    """
    import arquitectura
    if not arquitectura.modo_trinquete(p):
        return
    res = arquitectura.evaluar_global(p, arquitectura.cargar_base(p))
    for x in res["fallos"]:
        r.aviso(f"arquitectura: {x}",
                "si el checkout esta al dia, alguien agrego codigo heredado fuera del proceso: "
                "arquitectura.py check")
    for x in res["avisos"]:
        r.aviso(f"arquitectura: {x}")
    if not res["fallos"]:
        u, a = arquitectura.restantes(arquitectura.cargar_base(p))
        r.ok(f"arquitectura: lo heredado no crecio ({u} unidades, {a} archivos en la base)")


def _check_feature(p, f, rules, r, yo: dict | None = None) -> None:
    fid = f["id"]
    if yo is not None and sync_remoto.es_de_otro_dev(f, yo):
        dueno = sync_remoto.dueno_activo(f)
        print(f"-- feature #{fid}: {f.get('name')} [{f.get('status')} · desarrollando por {dueno['por']}]")
        r.info(f"#{fid} en desarrollo por {sync_remoto.formato_dueno(dueno)}: "
               "validacion local delegada a su dueno")
        return
    print(f"-- feature #{fid}: {f.get('name')} [{f.get('status')}]")
    sp = spec_path(p, f)
    if not sp.exists():
        r.fallo(f"#{fid} sin spec ({sp.name})", "escribe el spec y hazlo aprobar")
        return
    text = sp.read_text(encoding="utf-8")
    acs = spec_acs(text)
    if not acs:
        r.fallo(f"#{fid} el spec no declara ningun AC-n",
                "agrega AC-1: Given/When/Then")
    ignorados = acs_no_reconocidos(text, acs)
    if ignorados:
        r.fallo(f"#{fid} hay lineas que declaran {', '.join(ignorados)} y el parser "
                "NO los reconoce como AC",
                "nadie los va a verificar y este check saldria en verde: escribelos "
                "como '- AC-n: Given/When/Then' (el titulo entre parentesis vale)")
    huecos = [x for x in acs_faltantes(acs) if x not in ignorados]
    if huecos:
        r.aviso(f"#{fid} la numeracion de AC salta: falta(n) {', '.join(huecos)}",
                "si lo borraste a proposito, renumera")
    estado = spec_estado(text)

    if rules.get("require_spec_approved"):
        if estado != "approved":
            r.fallo(f"#{fid} spec en '{estado}', se requiere approved",
                    f"gate.py approve-spec --feature {fid} --yes (tras el SI del usuario)")
        elif not sig_fresh(sp, f.get("last_spec_sig")):
            r.fallo(f"#{fid} el spec cambio despues de aprobarse (sello invalido)",
                    "vuelve a mostrarlo al usuario y re-aprueba")
        else:
            r.ok(f"#{fid} spec approved y fresco ({len(acs)} AC)")

    import producto
    for doc in producto.cambiados(p, f):
        r.aviso(f"#{fid} el {producto.DOCS[doc]['titulo']} cambio desde que se aprobo el spec",
                "el leader lo revisa: enmienda si un AC deja de valer; si sigue valiendo, re-aprueba")
    for av in avisos_vertical_spec(text, rules):
        r.aviso(f"#{fid} {av}")
    bloq = bloqueos_feature(load_backlog(p), f)
    if bloq:
        r.aviso(f"#{fid} tiene dependencia(s) sin cerrar: {', '.join(bloq)}",
                "cierra primero los slices de los que depende")
    for motivo in fallos_lista_tests(p, f, acs):
        r.aviso(f"#{fid} {motivo}", "close se negara mientras falte")

    ip = impl_path(p, f)
    if ip.exists():
        _, faltan = cubre_acs(ip.read_text(encoding="utf-8"), acs)
        if faltan:
            r.fallo(f"#{fid} evidencia sin cubrir: {', '.join(faltan)}",
                    f"agrega en {ip.name} una fila por AC citando archivo:linea")
        else:
            r.ok(f"#{fid} evidencia cubre los {len(acs)} AC")
    elif f.get("status") != "in_progress":
        r.fallo(f"#{fid} sin evidencia ({ip.name})", "escribe la evidencia por AC")

    import feature_map
    fm_fallos, fm_avisos = feature_map.validar_feature(p, load_backlog(p), f, text, modo_check=True)
    for x in fm_fallos:
        r.fallo(f"#{fid} {x}")
    for x in fm_avisos:
        r.aviso(f"#{fid} {x}")

    if rules.get("require_review"):
        rp = review_path(p, f)
        if not rp.exists():
            r.aviso(f"#{fid} sin review todavia ({rp.name})")
        else:
            rtext = rp.read_text(encoding="utf-8")
            sello = sello_revision(rtext)
            _, faltan = cubre_acs(rtext, acs)
            if faltan:
                r.fallo(f"#{fid} el review no responde por: {', '.join(faltan)}",
                        "una fila por AC-n citando archivo:linea")
            tarde = enmiendas_posteriores(f, f.get("last_review_enmiendas"))
            if sello is None:
                r.aviso(f"#{fid} review sin sello (un 'Veredicto:' a mano no cuenta)",
                        f"gate.py revision --feature {fid} --veredicto approved")
            elif tarde:
                r.aviso(f"#{fid} el review ({sello}) se sello antes de la enmienda "
                        f"{', '.join(tarde)}",
                        "close no lo acepta: lanza un review nuevo sobre el spec enmendado")
            elif sello != "approved":
                r.aviso(f"#{fid} review sellado como '{sello}'")
            else:
                r.ok(f"#{fid} review approved y sellado")

    for e in f.get("enmiendas") or []:
        if not isinstance(e, dict):
            continue
        pp = p["root"] / str(e.get("propuesta") or "")
        if not e.get("propuesta") or not pp.is_file() or not sig_fresh(pp, e.get("propuesta_sig")):
            r.aviso(f"#{fid} la propuesta de la {e.get('id')} falta o cambio despues de "
                    f"sellarse ({e.get('propuesta')})",
                    "es el registro de lo que aprobo el usuario: restaurala")


def _porcelain_path(line: str) -> str:
    """Extrae path de una linea porcelain aun si git() recorto espacios."""
    if len(line) >= 4 and line[2] == " ":
        return line[3:].strip().strip('"')
    if len(line) >= 3 and line[1] == " ":
        return line[2:].strip().strip('"')
    if len(line) >= 3:
        return line[3:].strip().strip('"')
    return ""


# Documento con cuerpo sellado por `producto.py aprobar` -> clave de su sello.
SELLOS = {"docs/prd/PRD-master.md": "prd", "docs/sdd.md": "sdd"}


def _generado_seguro(p: dict, rel: str, data: dict | None = None) -> bool:
    """Misma excepcion en snapshot y Git: solo bloque, bytes manuales exactos.

    Segunda via, la unica en que el cuerpo manual puede diferir de HEAD: el
    sello de `producto.py aprobar --yes` (`documentos.prd|sdd` en el backlog). El
    usuario aprobo ESE cuerpo en el chat; vale para bytes identicos a los
    sellados (o su primera insercion del bloque generado) y hasta que lo
    commitea. No autoriza otros archivos bajo docs/prd/ ni ediciones posteriores.
    """
    from bloques import GENERADOS, allowed, compatible, fingerprint
    if rel not in GENERADOS:
        return False
    actual = p["root"] / rel
    if not actual.is_file() or actual.is_symlink():
        return False
    contenido = actual.read_bytes()
    base = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=p["root"], capture_output=True)
    if allowed(base.stdout if base.returncode == 0 else None, contenido, GENERADOS[rel]):
        return True
    sello = ((data or {}).get("documentos") or {}).get(SELLOS[rel]) or {}
    if not isinstance(sello.get("fingerprint"), dict):
        return False
    try:
        return compatible(sello["fingerprint"], fingerprint(contenido))
    except ValueError:
        return False


def _rutas_prd_tocadas(p: dict, rel: str) -> list[str]:
    if rel.rstrip("/") == "docs/prd":
        raiz = p["root"] / "docs" / "prd"
        return [x.relative_to(p["root"]).as_posix() for x in raiz.rglob("*") if x.is_file()]
    return [rel]


def _ruta_protegida_permitida(p: dict, rel: str, data: dict | None = None) -> bool:
    tocadas = (_rutas_prd_tocadas(p, rel) if rel.startswith("docs/prd")
               else [rel] if rel in SELLOS else [])
    if not tocadas:
        return False
    return all(_generado_seguro(p, x, data) for x in tocadas)


def _matchea_protegida(rel: str, pats: list) -> bool:
    return any(fnmatch.fnmatch(rel, pat) or (pat.endswith("/**") and rel.startswith(pat[:-2]))
               for pat in pats)


def _registrado_ok(p, rel: str, data) -> bool:
    """Bytes que un registro multi-repo ya fijo. Sin git, ese registro es el commit."""
    from bloques import GENERADOS, compatible, fingerprint
    if not isinstance(data, dict):
        return False
    if rel not in GENERADOS:
        return _anexo_fijado(p, rel, data)
    actual = p["root"] / rel
    if not actual.is_file() or actual.is_symlink():
        return False
    try:
        ahora = fingerprint(actual.read_bytes(), GENERADOS[rel])
    except ValueError:
        return False
    for f in data.get("features") or []:
        prot = f.get("multi_repo_protected")
        if not isinstance(prot, dict):
            continue
        for repo_map in prot.values():
            if isinstance(repo_map, dict) and rel in repo_map and compatible(repo_map[rel], ahora):
                return True
    return False


def _anexo_fijado(p, rel: str, data: dict) -> bool:
    """Anexo del usuario (no generado) cuyos bytes un registro multi-repo ya fijo.

    `protected_paths` guarda el sha256 de cada archivo protegido no generado al
    registrar la feature, y al cerrarla lo vuelve a fijar. Sin git, ese registro es
    el commit. La referencia son las fotos de las features abiertas que lo nombran
    (todas deben coincidir: un anexo cambiado a mitad de una feature no se bendice
    porque otra feature se registro despues); sin features abiertas, la foto de la
    ultima cerrada. Las demas cerradas son historia: el usuario pudo editar el anexo
    entre una y otra. Solo cuenta la foto de ESTA raiz, y solo un sha256 (string):
    un archivo ausente de la foto, o un anexo nuevo, sigue sin autorizar.
    """
    actual = p["root"] / rel
    if not actual.is_file() or actual.is_symlink():
        return False
    abiertas, cerradas = [], []
    for f in data.get("features") or []:
        prot = f.get("multi_repo_protected")
        mapa = prot.get(str(p["root"])) if isinstance(prot, dict) else None
        if not isinstance(mapa, dict) or rel not in mapa:
            continue
        if f.get("status") in ABIERTOS:
            abiertas.append(mapa[rel])
        else:
            cerradas.append((str(f.get("closed_at") or ""), mapa[rel]))
    fotos = abiertas or ([max(cerradas, key=lambda c: c[0])[1]] if cerradas else [])
    if not fotos:
        return False
    ahora = hashlib.sha256(actual.read_bytes()).hexdigest()
    return all(isinstance(x, str) and x == ahora for x in fotos)


def _check_rutas_protegidas_sin_git(p, pats, r, data) -> None:
    """Sin HEAD no hay diff. El sello si se puede medir, y un archivo de mas tambien."""
    candidatos = []
    prd = p["root"] / "docs" / "prd"
    if prd.is_dir():
        candidatos += [x.relative_to(p["root"]).as_posix() for x in prd.rglob("*") if x.is_file()]
    sdd = p["root"] / "docs" / "sdd.md"
    if sdd.is_file():
        candidatos.append("docs/sdd.md")
    tocadas = [rel for rel in candidatos
               if _matchea_protegida(rel, pats) and not _generado_seguro(p, rel, data)
               and not _registrado_ok(p, rel, data)]
    if tocadas:
        r.fallo("rutas protegidas sin sello vigente: " + ", ".join(sorted(set(tocadas))),
                "sin repo git no hay commit que medir; producto.py aprobar --yes sella el cuerpo. "
                "Otro archivo bajo docs/prd/ no lo autoriza el sello: un anexo del usuario "
                "solo pasa si el registro multi-repo de la feature (worktree.py register) lo fijo "
                "con esos mismos bytes")
    else:
        r.ok(f"{len(pats)} ruta(s) protegida(s) intactas")
        r.info("sin repo git: constitution y .env no se auditan; PRD y SDD se auditan por el sello")


def _check_rutas_protegidas(p, rules, r, data: dict | None = None) -> None:
    pats = rules.get("rutas_protegidas") or []
    if data is None:
        data = load_backlog(p)
    # -uall: sin el, un docs/ entero sin trackear sale como `?? docs/`, que no
    # matchea docs/prd/** y escondia un PRD-master.md nuevo bajo ese directorio.
    code, out = git(["status", "--porcelain", "-uall"], p["root"])
    if code != 0:
        _check_rutas_protegidas_sin_git(p, pats, r, data)
    else:
        tocadas = []
        for line in out.splitlines():
            f = _porcelain_path(line)
            if _matchea_protegida(f, pats) and not _ruta_protegida_permitida(p, f, data):
                tocadas.append(f)
        if tocadas:
            r.fallo("rutas protegidas modificadas: " + ", ".join(sorted(set(tocadas))),
                    "son del USUARIO; revierte esos cambios")
        else:
            r.ok(f"{len(pats)} ruta(s) protegida(s) intactas")
    if not any(fnmatch.fnmatch("docs/sdd.md", pat) for pat in pats):
        # Un backlog creado antes de proteger el SDD conserva su lista: no se
        # migra sola porque un registro multi-repo abierto fijo esas rutas.
        r.info("docs/sdd.md no esta en rules.rutas_protegidas: agregalo para que "
               "solo cambie por producto.py aprobar y el bloque generado")


def _check_aislamiento(abiertas, r, p, rules, yo: dict | None = None) -> None:
    from multirepo import Invalid, check_registered, _path, git as repo_git
    sin_wt, usados = [], {}
    for f in abiertas:
        if yo is not None and sync_remoto.es_de_otro_dev(f, yo):
            continue
        worktrees = []
        try:
            if "multi_repo" in f:
                manifest = check_registered(p, f, rules)
                worktrees = [x["worktree"] for x in manifest["repos"]]
                aislada = all(x["worktree"] != x["repo"] for x in manifest["repos"])
            elif f.get("worktree"):
                wt = _path(f["worktree"])
                common = Path(repo_git(wt, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
                aislada = (wt / ".git").is_file() and common != wt / ".git"
                worktrees = [str(wt)]
            else:
                aislada = False
        except Invalid as exc:
            aislada = False
            r.fallo(f"aislamiento #{f['id']} no verificable: {exc}")
        if not aislada:
            sin_wt.append(f)
        for wt in worktrees:
            if wt in usados:
                r.fallo(f"worktree compartido entre #{usados[wt]} y #{f['id']}: {wt}")
            usados[wt] = f["id"]
    if len(sin_wt) > 1:
        ids = ", ".join(f"#{f['id']}" for f in sin_wt)
        r.fallo(f"aislamiento: {len(sin_wt)} features abiertas sin worktree ({ids})",
                "solo una feature puede trabajar sin aislamiento")


# --- check-spec ------------------------------------------------------------

def cmd_check_spec(args) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    # Valida primero en remoto + Hub que otro dev no la tenga tomada.
    try:
        sync_remoto.validar_feature_libre(
            p, data, f, accion="verificar el spec",
            offline=getattr(args, "offline", False),
        )
    except (sync_remoto.ErrorSyncRemoto, sync_remoto.ErrorConflictoDesarrollo) as exc:
        sys.exit(f"[!!] {exc}")
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    text = sp.read_text(encoding="utf-8")
    estado, acs = spec_estado(text), spec_acs(text)
    if not acs:
        sys.exit("[!!] el spec no declara ningun AC-n")
    if data["rules"].get("require_spec_approved"):
        if estado != "approved":
            sys.exit(f"[!!] spec en '{estado}'. No implementes hasta que el usuario lo apruebe.")
        if not sig_fresh(sp, f.get("last_spec_sig")):
            sys.exit("[!!] el spec cambio despues de aprobarse: el sello ya no vale.")
    print(f"[ok] spec #{f['id']} approved y fresco. AC: {', '.join(acs)}")
    cmds = ac_comandos(text)
    if cmds:
        print(f"[i]  {len(cmds)} AC con comando declarado (gate.py verify los corre)")
    costuras = ac_costuras(text)
    if costuras:
        print(f"[i]  costuras declaradas ({len(costuras)}/{len(acs)}): "
              + ", ".join(f"{k}={v}" for k, v in costuras.items()))
    for av in avisos_vertical_spec(text, data["rules"]):
        print(f"[!]  {av}")
    bloq = bloqueos_feature(data, f)
    if bloq:
        print(f"[!]  dependencias sin cerrar: {', '.join(bloq)}")


# --- approve-spec ----------------------------------------------------------

def cmd_approve_spec(args) -> None:
    autonomo = bool(getattr(args, "autonomo", False))
    if args.yes and autonomo:
        sys.exit("[!!] --yes es el SI de una persona y --autonomo el veredicto del aprobador: va uno de los dos")
    if not args.yes and not autonomo:
        sys.exit("[!!] approve-spec requiere --yes.\n"
                 "     Ningun agente aprueba por su cuenta: MUESTRALE el spec al\n"
                 "     usuario, PREGUNTALE si lo aprueba, y solo con su SI corre\n"
                 "     este comando con --yes.\n"
                 "     (En un proyecto en nivel autonomo: approve-spec --autonomo, con el veredicto del\n"
                 "     aprobador aislado. autonomia.py estado dice el nivel.)")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    # Primero validar contra el remoto + Hub que otro dev no la tenga tomada.
    try:
        sync_remoto.validar_feature_libre(
            p, data, f, accion="aprobar el spec",
            offline=getattr(args, "offline", False), por=args.por,
        )
    except (sync_remoto.ErrorSyncRemoto, sync_remoto.ErrorConflictoDesarrollo) as exc:
        sys.exit(f"[!!] {exc}")
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    trabajo = _trabajo_hecho(p, f)
    if f.get("last_spec_sig") and not sig_fresh(sp, f["last_spec_sig"]) and trabajo:
        # Re-aprobar aqui borraba el rastro: el backlog solo guardaba la firma
        # nueva, y el review y el verify del spec anterior seguian valiendo
        # para close mientras el numero de AC no cambiara.
        sys.exit(f"[!!] el spec de #{f['id']} ya estaba aprobado y hay trabajo hecho sobre el "
                 f"({', '.join(trabajo)}):\n"
                 "     cambiarlo ahora es una ENMIENDA, no una re-aprobacion. Escribe la\n"
                 "     propuesta (templates/enmienda.md), muestrasela al usuario junto al\n"
                 "     spec cambiado y, solo con su SI:\n"
                 f"     gate.py enmienda --feature {f['id']} --propuesta docs/<propuesta>.md --yes")
    text = sp.read_text(encoding="utf-8")
    acs = _acs_sellables(text)

    # require_stack_normativo: la Feature #0 de normalización arquitectónica debe cerrarse antes de features de negocio
    # Con el trinquete adoptado (arquitectura.py) la #0 deja de ser un muro: lo heredado se
    # mide y solo puede bajar, y lo que frena es la cuota de normalizacion.
    import arquitectura
    f0 = next((x for x in data.get("features", []) if str(x.get("id")) == "0"), None)
    if (f0 and f0.get("status") != "done" and str(f.get("id")) != "0"
            and not arquitectura.modo_trinquete(p)):
        sys.exit(f"[!!] require_stack_normativo: la Feature #0 ({f0.get('name')}) esta en estado '{f0.get('status')}'.\n"
                 f"     El codigo existente contiene violaciones arquitectonicas que deben normalizarse primero.\n"
                 f"     1. gate.py approve-spec --feature 0 --yes\n"
                 f"     2. worktree.py start --feature 0 (resuelve las violaciones con TDD)\n"
                 f"     3. gate.py close --feature 0")

    cuota = arquitectura.cuota_bloquea(p, data, f)
    if cuota:
        sys.exit(f"[!!] {cuota}")

    pendientes = _docs_pendientes(p, data, f)
    if pendientes:
        sys.exit(f"[!!] require_docs_al_dia: el spec de #{f['id']} no se sella sin el PRD/SDD del proyecto:\n"
                 + "".join(f"     - {x}\n" for x in pendientes) +
                 "     Corre antes el rol producto (producto.py borrador --doc prd|sdd; en Claude Code\n"
                 "     /harness-flow:producto), MUESTRASELO al usuario y apruebalo con su SI. Si el USUARIO decide\n"
                 "     que este proyecto no lleva PRD/SDD, es el quien cambia rules.require_docs_al_dia\n"
                 "     (false, o la lista de documentos que si exige). Un --kind bug|task no lo exige.")

    # Un endpoint sin AC negativo llega al review como hallazgo mayor, con el codigo ya
    # escrito sin el rechazo. El momento de pedirlo es este, antes del primer test.
    sin_negativo = falta_ac_negativo(text)
    if sin_negativo:
        sys.exit(f"[!!] el spec de #{f['id']} no se sella sin decir que pasa cuando NO debe funcionar:\n"
                 f"     {sin_negativo}.\n"
                 "     Ejemplo: - AC-2 [costura: endpoint] [negativo]: sin token responde 401. `verificar: ...`")

    # El tipo de tarea decide lo que el spec trae (references/playbooks/), y una decision de
    # diseno abierta se resuelve antes de aprobar (arena.py). El playbook se activa por proyecto
    # (rules.require_playbook) y rige desde la primera aprobacion: a un spec ya aprobado no se
    # le cambia la regla.
    import arena
    import playbook
    try:
        con_playbook = bool(f.get("playbook")) or (not f.get("last_spec_sig") and playbook.regla(data["rules"]))
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    faltas = arena.problemas_decisiones(f, text)
    if con_playbook:
        import formal
        try:
            faltas = playbook.problemas_spec(p, f, text) + formal.problemas_spec(data, f, text) + faltas
        except ValueError as exc:
            sys.exit(f"[!!] {exc}")
    if faltas:
        sys.exit(f"[!!] el spec de #{f['id']} ({f.get('kind') or 'feature'}) no se sella todavia:\n"
                 + "".join(f"     - {x}\n" for x in faltas)
                 + f"     Playbook del tipo: playbook.py --feature {f['id']} --paso leader")

    import producto
    avisos = (producto.avisos_citas(p, f, text)
              + avisos_vertical_spec(text, data["rules"]))
    bloq = bloqueos_feature(data, f)
    if bloq:
        avisos.append(f"dependencias pendientes antes de implementar: {', '.join(bloq)}")
    import hallazgo
    anotados = hallazgo.de_la_feature(data, f["id"])
    if anotados:
        avisos.append(f"hallazgos anotados en esta feature sin resolver ({', '.join(h['id'] for h in anotados)}): "
                      "cada uno entra como AC o en el plan, o se resuelve en la rama; close se niega "
                      "mientras sigan abiertos (hallazgo.py list --feature " + str(f["id"]) + ")")
    avisos += _avisos_skills_del_paso(p, f, "leader")
    # Autonomia (autonomia.py): en nivel autonomo el veredicto del aprobador aislado reemplaza el SI;
    # en supervisado va antes que la persona, para contrastar los dos.
    import autonomia
    try:
        nivel_aut = autonomia.nivel(data)
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    if autonomo:
        impide = autonomia.puede_aprobar_solo(p, data, f, text)
        if impide:
            sys.exit(f"[!!] approve-spec --autonomo: el aprobador no puede reemplazar a una persona en #{f['id']}:\n"
                     + "".join(f"     - {x}\n" for x in impide)
                     + "     Muestrale el spec al usuario y, con su SI, aprueba con --yes.")
    elif nivel_aut != "asistido":
        falta_veredicto = autonomia.problemas_aprobacion(p, f, text)
        if falta_veredicto:
            sys.exit(f"[!!] el proyecto esta en nivel {nivel_aut}: antes del SI de la persona va el veredicto del "
                     "aprobador aislado, para contrastarlos:\n"
                     + "".join(f"     - {x}\n" for x in falta_veredicto))
    quien = "aprobador (autonomia)" if autonomo else _firmante(args.por)
    cuando = now_iso()
    text = _sellar_spec(text, f"Aprobado: {quien} · {cuando} · sellado por gate.py approve-spec "
                              + ("--autonomo" if autonomo else "--yes"))
    sp.write_text(text, encoding="utf-8")

    primera_aprobacion = not f.get("last_spec_sig")
    _registrar_sello(p, f, sp, text, quien, cuando)
    modo_fijado = _fijar_modo_al_aprobar(f, primera_aprobacion)
    if primera_aprobacion:
        # Feedback loop (feature_map.py, comprobacion.py): la exigencia entra con la primera
        # aprobacion del spec. A una feature en curso no se le cambia la regla a mitad de camino.
        f["autocomprobacion"] = True
        # Normas consultadas y escritas (acta por norma, referencia leida, auditoria de
        # dependencias): rige para los specs aprobados desde que existe. Igual que arriba.
        f["normas_en_acta"] = True
        # Las skills de DDIA (una por capitulo, norma `datos`) entraron el 2026-12-19: se
        # exigen a los specs aprobados desde entonces (`normas.LIBROS[...]["marca"]`).
        f["skills_ddia"] = True
        # Skills de libro (un libro por paso): con una norma en `si`, el acta exige todas
        # sus skills leidas. Tambien solo para los specs aprobados desde que existe.
        f["skills_libro"] = True
        # Playbook del tipo, pasada anti-relleno y TDD en rojo (rules.require_playbook): rigen
        # desde aqui, igual que arriba.
        playbook.marcar(f, data["rules"])
    if autonomo:
        f["aprobacion_autonoma"] = True
        f["aprobador"] = {"veredicto": "aprobar", "huella": autonomia.huella(text), "at": cuando}
    else:
        f.pop("aprobacion_autonoma", None)
        autonomia.anotar_decision_humana(p, f, text, aprobo=True)
    arquitectura.registrar_aprobacion(p, data, f)
    save_backlog(p, data)
    bitacora(p, f"spec #{f['id']} approved por {quien} ({len(acs)} AC)"
                + (" modo=pair" if modo_fijado else ""))
    import vault
    vault.sincronizar_rapido(p)
    print(f"[ok] spec #{f['id']} aprobado y sellado. AC: {', '.join(acs)}")
    if modo_fijado:
        print(f"[i]  modo pair (por defecto): close exigira la lista de tests sellada\n"
              f"     (docs/tests-{f['id']}.md, gate.py sellar-tests --feature {f['id']}; la sella quien implementa).\n"
              f"     Si el usuario decide delegar: worktree.py modo --feature {f['id']} --delegado --yes")
    for x in avisos:
        print(f"[!]  {x}")


def _fijar_modo_al_aprobar(f: dict, primera_aprobacion: bool) -> bool:
    """Deja la feature en modo pair al sellar su spec por PRIMERA vez. True si lo fijo.

    El modo lo registraba solo `worktree.py start`. Una feature que llega al
    codigo por otro camino (`worktree.py register` en una raiz multi-repo, o un
    arbol armado a mano) cerraba sin modo, y sin modo `close` no exige la lista
    de tests. El sello del spec es el unico paso por el que pasa toda feature
    antes de implementarse: ahi queda el modo.

    Solo en la primera aprobacion: una feature cuyo spec ya estaba sellado puede
    tener el trabajo hecho, y exigirle una lista "aprobada antes de implementar"
    seria cambiarle la regla a mitad de camino.
    """
    if not primera_aprobacion or f.get("modo"):
        return False
    f["modo"] = "pair"
    return True


def motivo_doc(p: dict, data: dict, doc: str) -> str | None:
    """Por que `doc` no cuenta para require_docs_al_dia. None si cuenta.

    La misma prueba para approve-spec, estado y add: cuerpo, y sello o commit.
    Sin repo git el sello es la unica prueba; un cuerpo a mano no cuenta.
    """
    import producto
    motivo = producto.falta(p, data, doc)
    rel = producto.destino_path(p, doc).relative_to(p["root"]).as_posix()
    if motivo is None and not _limpio_o_sellado(p, rel, data):
        if _hay_git(p):
            motivo = f"{rel} tiene cambios sin sello de producto.py aprobar ni commit del usuario"
        else:
            motivo = (f"{rel} tiene cuerpo sin sello vigente y no hay repo git "
                      "para probar un commit del usuario")
    return motivo


def _docs_pendientes(p: dict, data: dict, f: dict) -> list[str]:
    """Lo que require_docs_al_dia exige del PRD/SDD y falta para sellar `f`."""
    import producto
    if f.get("kind", "feature") not in producto.TIPOS_EXIGIDOS:
        return []
    try:
        docs = producto.requeridos(data["rules"])
    except ValueError as exc:
        return [str(exc)]
    return [f"{doc}: {m}" for doc in docs if (m := motivo_doc(p, data, doc))]


def _hay_git(p: dict) -> bool:
    code, _ = git(["rev-parse", "--is-inside-work-tree"], p["root"])
    return code == 0


def _limpio_o_sellado(p: dict, rel: str, data: dict) -> bool:
    code, out = git(["status", "--porcelain", "-uall", "--", rel], p["root"])
    if code != 0:
        # Sin repo no hay HEAD. Devolver True aqui aceptaba un PRD escrito a
        # mano: el sello (o el bloque generado solo) es la unica prueba.
        return _generado_seguro(p, rel, data)
    return not out.strip() or _generado_seguro(p, rel, data)


def _trabajo_hecho(p, f) -> list[str]:
    """Lo que ya se construyo sobre el spec aprobado."""
    hechos = [x.name for x in (impl_path(p, f), review_path(p, f)) if x.exists()]
    if f.get("last_verify"):
        hechos.append("verify")
    return hechos


def _acs_sellables(text: str) -> list[str]:
    """Los AC del spec, o exit si sellarlo dejaria criterios sin verificar."""
    acs = spec_acs(text)
    if not acs:
        sys.exit("[!!] el spec no declara ningun AC-n: no se puede aprobar.")
    ignorados = acs_no_reconocidos(text, acs)
    if ignorados:
        # Aprobar aqui sella un spec al que le falta un criterio: nadie lo
        # verifica y todo el flujo sale en verde. El arreglo es reescribir una
        # linea, y el usuario esta justo aqui.
        sys.exit(f"[!!] estas lineas declaran {', '.join(ignorados)} y el parser NO\n"
                 "     los reconoce como AC: se sellaria un spec sin esos criterios\n"
                 "     y NADIE los verificaria (el check saldria en verde igual).\n"
                 "     Escribelos como '- AC-n: Given/When/Then' -- el titulo entre\n"
                 "     parentesis o corchetes vale -- y vuelve a aprobar.")
    huecos = [x for x in acs_faltantes(acs) if x not in ignorados]
    if huecos:
        print(f"[!] OJO: la numeracion salta, falta(n) {', '.join(huecos)}.")
    return acs


def _sellar_spec(text: str, sello: str) -> str:
    # Reemplazo con lambda: un '\' en --por no se lee como escape de re.sub.
    if "Estado:" in text:
        text = re.sub(r"^Estado:.*$", "Estado: approved", text, count=1, flags=re.M)
    else:
        text = text.replace("\n", "\n\nEstado: approved\n", 1)
    if "Aprobado:" in text:
        return re.sub(r"^Aprobado:.*$", lambda _: sello, text, count=1, flags=re.M)
    return re.sub(r"^(Estado: approved)$", lambda m: m.group(1) + "\n" + sello,
                  text, count=1, flags=re.M)


def _registrar_sello(p: dict, f: dict, sp: Path, text: str, quien: str, cuando: str) -> None:
    import producto
    from comun import spec_micros
    if not f.get("microservicios"):
        declarados = spec_micros(text)
        if declarados:
            f["microservicios"] = declarados
    f["last_spec_sig"] = sign(sp)   # se firma DESPUES de escribir el sello
    f["aprobado_por"] = quien
    f["aprobado_at"] = cuando
    # La huella por AC es la linea base de la proxima enmienda: sin ella no hay
    # forma de saber que AC toco.
    f["spec_huella"] = spec_huella(text)
    # Contra que PRD/SDD se aprobo: si despues cambian, el spec habla de otro
    # documento y estado/check/brief lo avisan.
    f["docs_base"] = producto.huellas(p)


# --- lista de tests (modo pair) --------------------------------------------
#
# El modo pair no dejaba rastro: la lista de tests vivia en el chat, y ningun
# gate podia comprobar que hubo pair. La lista es un archivo que se sella, y
# close la exige en las features cuyo modo registrado es pair.
#
# La sella quien implementa, sin formulario. Medido en un proyecto real: el
# usuario aprobo 17 listas de 17 sin cambiar una linea, y cada lista que crecia
# volvia a preguntarle. El gate comprueba lo que se puede comprobar (un test por
# AC) y deja al usuario lo que es suyo: quitar un test ya sellado, y aceptar que
# un AC quede solo con verificacion manual cuando el spec no lo dice.

ITEM_TEST_RE = re.compile(r"^\s*[-*]\s*(AC-\d+)\s*:\s*\S", re.M)
ITEM_LINEA_RE = re.compile(r"^[^\S\n]*[-*][^\S\n]*(AC-\d+)[^\S\n]*:[^\S\n]*(\S[^\n]*)$", re.M)
_COSTURA_RE = re.compile(r"\[\s*costura\s*:[^\]]*\]", re.I)


def _acs_sin_test(lista: str, acs: list[str]) -> list[str]:
    """AC del spec que la lista no DECLARA (`- AC-n: <test>`). Una mencion no cuenta."""
    declarados = set(ITEM_TEST_RE.findall(lista))
    return [ac for ac in acs if ac not in declarados]


def _items_lista(lista: str) -> list[list[str]]:
    """[AC, nombre] de cada linea de la lista, sin su `[costura: ...]` ni espacios de mas."""
    limpio = COMENTARIO_RE.sub("", lista)
    return [[ac, " ".join(_COSTURA_RE.sub("", nombre).split())]
            for ac, nombre in ITEM_LINEA_RE.findall(limpio)]


def _es_manual(nombre: str) -> bool:
    return _normal(nombre).startswith("verificacion manual")


def _solo_manuales(items: list[list[str]], spec: str) -> list[str]:
    """AC que la lista cubre SOLO con verificacion manual sin que el spec lo declare manual."""
    costuras = ac_costuras(COMENTARIO_RE.sub("", spec))
    por_ac: dict[str, list[str]] = {}
    for ac, nombre in items:
        por_ac.setdefault(ac, []).append(nombre)
    return [ac for ac, nombres in por_ac.items()
            if all(_es_manual(n) for n in nombres)
            and "manual" not in _normal(costuras.get(ac, ""))]


def _quitados(previos: list | None, items: list[list[str]], acs: list[str]) -> list[str]:
    """Tests del sello anterior que ya no estan. Los de un AC que el spec ya no trae no cuentan:
    ese AC lo quito el usuario con una enmienda."""
    ahora = {(ac, _normal(n)) for ac, n in items}
    return [f"{ac}: {n}" for ac, n in (previos or [])
            if ac in acs and (ac, _normal(n)) not in ahora]


def fallos_lista_tests(p: dict, f: dict, acs: list[str]) -> list[str]:
    """Por que close no acepta la lista de tests de una feature en modo pair."""
    if f.get("modo") != "pair":
        return []   # delegado, o feature anterior al registro de modo: no se le cambia la regla
    tp = tests_path(p, f)
    orden = f"gate.py sellar-tests --feature {f['id']}"
    if not f.get("tests_sig") or not tp.is_file():
        return [f"modo pair: falta la lista de tests sellada ({tp.name}; {orden}). "
                "Si el usuario decidio delegar: worktree.py modo --feature <id> --delegado --yes"]
    if not sig_fresh(tp, f["tests_sig"]):
        return [f"modo pair: la lista de tests ({tp.name}) cambio despues de sellarla: "
                f"vuelve a sellarla ({orden}); no hace falta preguntar al usuario salvo que quite un test"]
    faltan = _acs_sin_test(tp.read_text(encoding="utf-8"), acs)
    if faltan:
        return [f"modo pair: la lista de tests sellada no cubre {', '.join(faltan)} "
                f"(el spec cambio): completala y vuelve a sellarla ({orden})"]
    return []


def cmd_sellar_tests(args) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    tp = tests_path(p, f)
    if not tp.is_file():
        sys.exit(f"[!!] no existe {tp}\n"
                 "     Escribela desde templates/tests.md: un `- AC-n: <nombre del test> [costura: ...]`\n"
                 "     por test, o `- AC-n: verificacion manual: <que se mira>`.")
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}: la lista de tests sale de los AC del spec")
    texto = tp.read_text(encoding="utf-8")
    spec = sp.read_text(encoding="utf-8")
    acs = spec_acs(spec)
    faltan = _acs_sin_test(texto, acs)
    if faltan:
        sys.exit(f"[!!] la lista de tests no declara ningun test para: {', '.join(faltan)}\n"
                 "     Cada AC del spec necesita al menos una linea `- AC-n: <test>`\n"
                 "     (o `- AC-n: verificacion manual: ...`). Una mencion en prosa no cuenta.")
    items = _items_lista(texto)
    quitados = _quitados(f.get("tests_sellados"), items, acs)
    manuales = _solo_manuales(items, spec)
    if (quitados or manuales) and not args.yes:
        L = ["[!!] esta lista la decide el USUARIO: sellarla requiere --yes."]
        if quitados:
            L.append("     Quita tests que ya estaban sellados:")
            L += [f"       - {q}" for q in quitados]
        if manuales:
            L.append(f"     Deja solo con verificacion manual a {', '.join(manuales)}, y el spec no "
                     "declara ese AC `[costura: manual]`.")
        L += ["     PREGUNTALE con un formulario (que se quita o que queda manual, y por que) y, con",
              "     su SI, repite el comando con --yes. Agregar tests no necesita su SI."]
        sys.exit("\n".join(L))
    quien, cuando = _firmante(args.por), now_iso()
    con_si = bool(quitados or manuales)
    sello = (f"Sellada: {quien} · {cuando} · gate.py sellar-tests"
             + (" --yes (con el si del usuario)" if con_si else ""))
    if re.search(r"^Estado:.*$", texto, flags=re.M):
        texto = re.sub(r"^Estado:.*$", "Estado: sellada", texto, count=1, flags=re.M)
    else:
        texto = texto.replace("\n", "\n\nEstado: sellada\n", 1)
    if re.search(r"^(?:Sellada|Aprobada):.*$", texto, flags=re.M):
        texto = re.sub(r"^(?:Sellada|Aprobada):.*$", lambda _: sello, texto, count=1, flags=re.M)
    else:
        texto = re.sub(r"^(Estado: sellada)$", lambda m: m.group(1) + "\n" + sello,
                       texto, count=1, flags=re.M)
    tp.write_text(texto, encoding="utf-8")
    f["tests_sig"] = sign(tp)   # se firma DESPUES de escribir el sello
    f["tests_sellados"] = items  # contra esto se mide, en el sello siguiente, que nada se quito
    f["tests_aprobados"] = {"por": quien, "at": cuando, "con_si_del_usuario": con_si}
    f.setdefault("tests_primera_aprobacion", cuando)
    save_backlog(p, data)
    n = len(items)
    bitacora(p, f"lista de tests #{f['id']} sellada por {quien} ({n} tests)"
                + (f"; con el si del usuario: quita {len(quitados)}, solo manual {', '.join(manuales) or '-'}"
                   if con_si else ""))
    import vault
    vault.sincronizar_rapido(p)
    print(f"[ok] lista de tests de #{f['id']} sellada ({n} tests) -> {tp.name}")
    print("[i]  Muestrale la lista al usuario en el chat y empieza: no esperes su aprobacion.")


# --- enmienda --------------------------------------------------------------
#
# Cambiar un spec que ya tiene evidencia, review o verify encima. Antes se
# hacia a mano con approve-spec: el backlog quedaba solo con la firma nueva,
# probar que AC habia cambiado exigia reconstruir el spec anterior, y el review
# y el verify viejos seguian valiendo para close.

COMENTARIO_RE = re.compile(r"<!--.*?-->", re.S)
# (nombre en el mensaje, prefijo del encabezado ya normalizado)
SECCIONES_PROPUESTA = (("Por que", "por que"), ("Cambios al spec", "cambio"),
                       ("Lo que NO cambia", "lo que no cambia"))


def _normal(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sin_tildes.strip().lower()


def _propuesta(p: dict, f: dict, valor: str) -> tuple[Path, str]:
    """La propuesta aprobada: un archivo real dentro de docs/. Devuelve (ruta, rel)."""
    crudo = Path(valor).expanduser()
    if not crudo.is_absolute():
        crudo = crudo if (Path.cwd() / crudo).exists() else p["root"] / crudo
    if crudo.is_symlink():
        sys.exit(f"[!!] la propuesta es un enlace: {valor}. Sella el archivo real.")
    real, docs = crudo.resolve(), p["docs"].resolve()
    if docs not in real.parents:
        sys.exit(f"[!!] la propuesta tiene que vivir en docs/ del proyecto: {valor}")
    if not real.is_file():
        sys.exit(f"[!!] no existe la propuesta {valor}")
    propios = {x.resolve() for x in (spec_path(p, f), impl_path(p, f), review_path(p, f))}
    if real in propios:
        sys.exit(f"[!!] {real.name} es un documento de la feature, no una propuesta.")
    return real, (Path("docs") / real.relative_to(docs)).as_posix()


def _problemas_propuesta(texto: str) -> list[str]:
    """Que le falta a la propuesta para sellarse. Mide estructura, no calidad."""
    problemas = []
    if not texto.lstrip().startswith("# "):
        problemas.append("falta el titulo '# ...' en la primera linea")
    secs: dict[str, str] = {}
    actual = None
    for linea in COMENTARIO_RE.sub("", texto).splitlines():
        m = re.match(r"^##[^\S\n]+(.+?)[^\S\n]*$", linea)
        if m:
            actual = _normal(m.group(1))
            secs.setdefault(actual, "")
        elif actual is not None:
            secs[actual] += linea + "\n"
    for nombre, prefijo in SECCIONES_PROPUESTA:
        cuerpos = [c for k, c in secs.items() if k.startswith(prefijo)]
        if not cuerpos:
            problemas.append(f"falta la seccion '## {nombre}'")
        elif not any(c.strip() for c in cuerpos):
            problemas.append(f"la seccion '## {nombre}' esta vacia (solo guia)")
    return problemas


def _nombra(texto: str, ac: str) -> bool:
    return bool(re.search(rf"\b{re.escape(ac)}(?!\d)", texto))


def _titulo_propuesta(texto: str) -> str:
    titulo = texto.lstrip().splitlines()[0][2:].strip()
    # 'Propuesta E-3 (#13): los smokes...' -> 'los smokes...': el numero lo pone el gate.
    corto = re.sub(r"^(?:Propuesta|Enmienda)\b[^:]*:[^\S\n]*", "", titulo, flags=re.I)
    return corto or titulo


def _siguiente_enmienda(text: str, f: dict) -> int:
    """El proximo E-n libre, contando tambien las enmiendas escritas a mano."""
    usados = [int(n) for n in re.findall(r"^#{2,4}[^\S\n]+E-(\d+)\b", text, re.M)]
    for e in f.get("enmiendas") or []:
        m = re.fullmatch(r"E-(\d+)", str(e.get("id", ""))) if isinstance(e, dict) else None
        if m:
            usados.append(int(m.group(1)))
    return max(usados, default=0) + 1


def _describir_alcance(alcance: dict | None) -> str:
    if alcance is None:
        return "no medidos (el sello anterior no guardo huella por AC)"
    partes = ([f"{a} cambiado" for a in alcance["cambiados"]]
              + [f"{a} nuevo" for a in alcance["nuevos"]]
              + [f"{a} retirado" for a in alcance["retirados"]])
    texto = ", ".join(partes) or "ninguno"
    return texto + ("; cambio texto fuera de los AC" if alcance["resto"] else "")


def _anotar_enmienda(text: str, eid: str, titulo: str, firma: str,
                     propuesta: str, detalle: str) -> str:
    """Agrega la entrada al final de 'Enmiendas posteriores a la aprobacion'."""
    entrada = (f"### {eid}: {titulo}\n\n"
               f"Enmienda: {eid} · {firma} · sellada por gate.py enmienda --yes\n"
               f"Propuesta: `{propuesta}`\n"
               f"AC tocados: {detalle}\n")
    m = ENMIENDAS_RE.search(text)
    if m is None:
        return (text.rstrip("\n") + "\n\n## Enmiendas posteriores a la aprobacion\n\n"
                + entrada)
    fin = re.compile(r"^#{1,2}[^\S\n#]", re.M).search(text, m.end())
    if fin is None:
        return text.rstrip("\n") + "\n\n" + entrada
    return text[:fin.start()].rstrip("\n") + "\n\n" + entrada + "\n" + text[fin.start():]


def _sellar_propuesta(texto: str, sello: str) -> str:
    if re.search(r"^Estado:", texto, re.M):
        texto = re.sub(r"^Estado:.*$", "Estado: aprobada", texto, count=1, flags=re.M)
    else:
        texto = texto.replace("\n", "\n\nEstado: aprobada\n", 1)
    if re.search(r"^Aprobada:", texto, re.M):
        return re.sub(r"^Aprobada:.*$", lambda _: sello, texto, count=1, flags=re.M)
    return re.sub(r"^(Estado: aprobada)$", lambda m: m.group(1) + "\n" + sello,
                  texto, count=1, flags=re.M)


def cmd_enmienda(args) -> None:
    if not args.yes:
        sys.exit("[!!] enmienda requiere --yes.\n"
                 "     Ningun agente enmienda por su cuenta: MUESTRALE al usuario la\n"
                 "     propuesta y el spec cambiado, PREGUNTALE si los aprueba, y solo\n"
                 "     con su SI corre este comando con --yes.")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    fid = f["id"]
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    anterior = f.get("last_spec_sig")
    if not anterior:
        sys.exit(f"[!!] el spec de #{fid} nunca se aprobo: no hay nada que enmendar.\n"
                 f"     Apruebalo con gate.py approve-spec --feature {fid} --yes (tras el SI del usuario).")
    if sig_fresh(sp, anterior):
        sys.exit("[!!] el spec no cambio desde su ultimo sello: aplica en el los cambios de\n"
                 "     la propuesta y vuelve a correr la enmienda.")
    prop, rel = _propuesta(p, f, args.propuesta)
    for otra in data["features"]:
        for e in otra.get("enmiendas") or []:
            if isinstance(e, dict) and e.get("propuesta") == rel:
                sys.exit(f"[!!] {rel} ya sello la {e.get('id')} de la #{otra.get('id')}: "
                         "cada enmienda lleva su propia propuesta.")
    ptext = prop.read_text(encoding="utf-8")
    problemas = _problemas_propuesta(ptext)
    if problemas:
        sys.exit("[!!] la propuesta no esta lista para sellarse:\n"
                 + "\n".join(f"     - {x}" for x in problemas)
                 + "\n     Plantilla: templates/enmienda.md")

    text = sp.read_text(encoding="utf-8")
    acs = _acs_sellables(text)
    base = f.get("spec_huella")
    alcance = None
    if isinstance(base, dict) and isinstance(base.get("acs"), dict):
        alcance = comparar_huellas(base, spec_huella(text))
        tocados = alcance["cambiados"] + alcance["nuevos"] + alcance["retirados"]
        if not tocados and not alcance["resto"]:
            sys.exit("[!!] fuera de Estado/Aprobado y de la seccion de enmiendas, el spec es\n"
                     "     el mismo que se sello: no hay cambio que enmendar.")
        limpio = COMENTARIO_RE.sub("", ptext)
        sin_nombrar = [a for a in tocados if not _nombra(limpio, a)]
        if sin_nombrar:
            # El usuario aprueba la propuesta, no el diff: un AC que cambio sin
            # que la propuesta lo nombre se sellaria sin que nadie lo aprobara.
            sys.exit(f"[!!] el spec cambio {', '.join(sin_nombrar)} y la propuesta no lo nombra.\n"
                     "     O ese cambio se colo sin aprobacion (reviertelo en el spec), o\n"
                     "     falta en la propuesta (agregalo y vuelve a mostrarsela al usuario).")
    else:
        print("[!] el sello anterior no guardo huella por AC: no puedo acotar que AC toca\n"
              "    esta enmienda. Queda registrada como 'no medidos'; revisa el diff a mano.")

    quien = _firmante(args.por)
    cuando = now_iso()
    eid = f"E-{_siguiente_enmienda(text, f)}"
    detalle = _describir_alcance(alcance)
    text = _anotar_enmienda(text, eid, _titulo_propuesta(ptext), f"{quien} · {cuando}",
                            rel, detalle)
    text = _sellar_spec(text, f"Aprobado: {quien} · {cuando} · sellado por gate.py enmienda --yes ({eid})")
    prop.write_text(_sellar_propuesta(
        ptext, f"Aprobada: {quien} · {cuando} · {eid} de la #{fid} · sellada por gate.py enmienda --yes"),
        encoding="utf-8")
    sp.write_text(text, encoding="utf-8")

    f.setdefault("enmiendas", []).append({
        "id": eid, "at": cuando, "por": quien, "propuesta": rel,
        "propuesta_sig": sign(prop), "acs": alcance,
        "spec_sig_anterior": {k: anterior.get(k) for k in ("size", "hash")},
    })
    _registrar_sello(p, f, sp, text, quien, cuando)
    save_backlog(p, data)
    bitacora(p, f"spec #{fid} enmienda {eid} aprobada por {quien} ({rel}; AC tocados: {detalle})")
    import vault
    vault.sincronizar_rapido(p)
    print(f"[ok] enmienda {eid} de #{fid} sellada. AC tocados: {detalle}")
    print(f"     spec re-sellado ({len(acs)} AC) y propuesta sellada: {rel}")
    rp = review_path(p, f)
    if rp.exists():
        print(f"[!] {rp.name} se sello sobre el spec anterior: close ya no lo acepta.\n"
              "    Lanza un review nuevo sobre el spec enmendado.")
    if f.get("last_verify"):
        print(f"[!] el verify anterior no midio el spec enmendado: vuelve a correr "
              f"gate.py verify --feature {fid}.")


# --- revision --------------------------------------------------------------

# U+0085 (NEXT LINE), U+2028 (LINE SEPARATOR) y U+2029 (PARAGRAPH SEPARATOR) no
# son "c < ' '" (su valor de codigo es mayor a 0x20): un chequeo solo de control
# ASCII los deja pasar aunque casi todo visor que no sea una terminal cruda los
# rendericen como salto de linea. Mismo hueco en _firmante y en --motivo de
# --historico; un solo helper evita que se corrija uno y no el otro.
_SEPARADORES_UNICODE = "\u0085\u2028\u2029"


def _sin_saltos(valor: str) -> bool:
    """True si `valor` no tiene saltos de linea/control ASCII NI separadores
    Unicode de linea/parrafo (ver _SEPARADORES_UNICODE)."""
    return not any(c < " " or c == "\x7f" or c in _SEPARADORES_UNICODE for c in valor)


def _avisos_skills_del_paso(p: dict, f: dict, paso: str) -> list[str]:
    """Las skills de libro de `paso` que no se leyeron para la feature.

    Avisa, no bloquea: lo que se exige leido lo exige el acta del revisor
    (`cmd_revision`). Un spec aprobado antes de la regla no recibe el aviso. Solo
    por los libros generales: un catalogo (Design Patterns) se carga cuando su
    tema aparece, no en cada feature.
    """
    if not (f.get("skills_libro") or not f.get("last_spec_sig")):
        return []
    import normas
    try:
        leidas = normas.consultadas(p["root"], f["id"])
    except Exception:
        return []
    generales = {s["id"] for s in normas.SKILLS_LIBRO if normas.LIBROS[s["libro"]]["general"]}
    return [f"skill de libro del paso {paso} sin leer en esta feature: {sid}. Leela: "
            + normas.comando("normas.py", "--ref", sid, "--completa", "--feature", str(f["id"]),
                             "--raiz", str(p["root"]))
            for sid in normas.skills_exigidas(paso) if sid in generales and sid not in leidas]


def _firmante(valor: str | None) -> str:
    """Quien firma va DENTRO del sello que estampa el gate.

    Un salto de linea ahi inyecta en el documento texto que nadie escribio, y
    cualquier lector del sellado (la cita de --retirados, entre otros) lo leeria
    como del revisor. No cambia el formato del sello: solo saca la inyeccion.
    """
    if valor is None:
        return getpass.getuser()
    if not valor.strip() or not _sin_saltos(valor):
        sys.exit("[!!] --por no admite saltos de linea ni caracteres de control "
                 "(incluidos U+0085/U+2028/U+2029):\n"
                 "     ese texto va DENTRO del sello que estampa el gate.")
    return valor.strip()


def cmd_revision(args) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    sp, rp = spec_path(p, f), review_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] no existe {sp}")
    if not rp.exists():
        sys.exit(f"[!!] no existe {rp}: escribe el review antes de sellarlo.")
    acs = spec_acs(sp.read_text(encoding="utf-8"))
    if not acs:
        # Sin AC, cubre_acs no tiene nada que exigir y el sello diria
        # "cubre 0 AC": un veredicto sobre nada, con forma de veredicto.
        sys.exit(f"[!!] el spec de #{f['id']} no declara ningun AC-n: no hay nada "
                 "que revisar.\n     Arregla el spec (revisa la forma de cada "
                 "linea AC-n) antes de sellar.")
    tarde = enmiendas_posteriores(f, f.get("last_review_enmiendas"))
    if tarde and sig_fresh(rp, f.get("last_review_sig")):
        # Re-sellar el mismo archivo le pondria fecha nueva a un veredicto
        # sobre el spec anterior.
        sys.exit(f"[!!] {rp.name} no cambio desde que se sello, y despues llego la enmienda "
                 f"{', '.join(tarde)}.\n"
                 "     Ese veredicto habla del spec anterior: lanza un review nuevo sobre\n"
                 "     el spec enmendado.")
    contexto = _multi_context(p, f, data["rules"]) if "multi_repo" in f else None
    rtext = rp.read_text(encoding="utf-8")
    _, faltan = cubre_acs(rtext, acs)
    if faltan:
        sys.exit(f"[!!] el review no responde por: {', '.join(faltan)}\n"
                 "     Cada AC-n necesita una fila que lo nombre y cite archivo:linea.")
    # Las normas de ingenieria (libros, OWASP, Context7) se auditan o no se sabe: sin
    # una fila por norma, "audito seguridad y esta limpio" no se distingue de "no lo miro".
    import normas
    try:
        detectadas, activadas, sin_medir = normas.detectar(p, data, f, sp.read_text(encoding="utf-8"))
    except Exception as exc:      # no poder medir el diff no afloja el acta: solo se pierde este cruce
        detectadas, activadas, sin_medir = {}, {}, [str(exc)]
    # Las skills de libro que el acta exige leidas: todas las de cada norma que va como
    # `si` (decision del usuario). Un spec anterior a la regla acepta la referencia o
    # cualquier skill.
    skills = normas.skills_del_acta(activadas, f) if f.get("skills_libro") else None
    exige_consulta = data["rules"].get("require_consulta_normas", True)
    if not isinstance(exige_consulta, bool):
        sys.exit(f"[!!] rules.require_consulta_normas invalido ({exige_consulta!r}): debe ser true o false")
    leidas = normas.consultadas(p["root"], f["id"]) if exige_consulta else None
    sin_norma = normas.problemas_acta(rtext, args.veredicto, detectadas, leidas, f["id"], p["root"], skills)
    avisos_normas = [f"no pude medir que normas toca el diff ({x}): el acta se acepta sin ese cruce"
                     for x in sin_medir]
    if sin_norma and f.get("normas_en_acta"):
        sys.exit(f"[!!] el review de #{f['id']} no responde por las normas de ingenieria:\n"
                 + "".join(f"     - {x}\n" for x in sin_norma)
                 + "     El formato lo imprime el briefing (revision.py --briefing) y\n"
                 "     normas.py --acta. Lo completa el revisor, no quien sella: una referencia\n"
                 "     que el revisor no leyo no se da por leida corriendo el comando al sellar.")
    if sin_norma:
        # El spec se aprobo antes de que esta regla existiera: a una feature en curso
        # no se le cambia la regla a mitad de camino. Se avisa y se sella.
        avisos_normas += [f"normas de ingenieria (aviso: el spec de #{f['id']} es anterior a la regla): {x}"
                          for x in sin_norma]

    if args.veredicto == "approved":
        faltas = []
        if f.get("anti_relleno"):
            import relleno
            pend, errores = relleno.pendientes(p, data, f)
            faltas += [f"relleno {x}" for x in relleno.lineas_pendientes(pend)]
            avisos_normas += [f"anti-relleno sin medir: {e}" for e in errores]
        if f.get("playbook"):
            # Lo que el playbook exige antes de un approved (references/metodo-de-trabajo.md).
            import decision
            import enjambre
            import playbook
            stext = sp.read_text(encoding="utf-8")
            if f.get("kind") == "investigacion":
                faltas += playbook.problemas_investigacion(p, data, f)
            faltas += playbook.problemas_rendimiento(p, f, stext)
            if playbook.etiquetadas(stext, "rendimiento"):
                import optimizar
                faltas += optimizar.problemas(f)
            import impacto
            import formal
            try:
                tocados, _ = impacto.cambiados(p, data, f)
                criticas = formal.problemas_spec(data, f, stext, tocados)
            except ValueError as exc:
                criticas = [str(exc)]
            if criticas:
                # El spec se aprobo sin saber que el codigo iba a tocar dominio critico: se enmienda.
                faltas += [f"{x} (gate.py enmienda: el spec se aprobo sin esto)" for x in criticas]
            dependientes, sin_medir_impacto = impacto.medir(p, data, f)
            if dependientes is None:
                avisos_normas.append(f"radio de impacto sin medir: {sin_medir_impacto}")
            else:
                callados = impacto.sin_respuesta(dependientes, rtext)
                if callados:
                    faltas.append("estos archivos quedan fuera del diff y dependen de lo que la feature cambio; el "
                                  "review responde por cada uno en `## Radio de impacto` (que se comprobo y como): "
                                  + ", ".join(callados))
            faltas += [f"la decision {d['id']} se aparta del {d['se_aparta']['de']} ({d['se_aparta']['ref']}) y el "
                       f"review no responde por ella: nombra {d['id']} y di si se acepta y por que"
                       for d in decision.sin_respuesta(f, rtext)]
            atras = enjambre.base_atrasada(p, data, f)
            if atras:
                faltas.append(f"la base cambio {len(atras)} archivo(s) que la feature tambien cambia ("
                              + ", ".join(atras[:5]) + "): trae la base a la rama (git merge en su worktree), "
                              "repite verify y revisa de nuevo esos archivos")
            try:
                faltas += playbook.skills_sin_leer(p, data, f, stext, normas.consultadas(p["root"], f["id"]))
            except Exception as exc:
                avisos_normas.append(f"no pude resolver las skills de stack de la feature: {exc}")
        if faltas:
            sys.exit(f"[!!] #{f['id']} no se sella como approved todavia:\n"
                     + "".join(f"     - {x}\n" for x in faltas)
                     + f"     Relleno: limpia (relleno.py check --feature {f['id']}) o declara el que sea legitimo\n"
                     f"     (relleno.py declarar --feature {f['id']} --clave <clave> --motivo \"...\").\n"
                     "     Un changes_requested se puede sellar igual para devolver el trabajo.")

    quien = _firmante(args.por)
    sello = (f"Revisado: {args.veredicto} · {now_iso()} · {quien} · "
             "estampado por gate.py revision")
    import re as _re
    if _re.search(r"^Revisado:.*$", rtext, _re.M):
        rtext = _re.sub(r"^Revisado:.*$", sello, rtext, count=1, flags=_re.M)
    else:
        rtext = rtext.rstrip() + "\n\n" + sello + "\n"
    rp.write_text(rtext, encoding="utf-8")

    f["last_review_sig"] = sign(rp)
    f["last_review_enmiendas"] = n_enmiendas(f)
    if contexto:
        f["last_review_context"] = contexto
    f["veredicto"] = args.veredicto
    if f.get("playbook"):
        import autonomia
        autonomia.anotar_revision(f, args.veredicto)      # cada ronda cuenta para el nivel de autonomia
    save_backlog(p, data)
    bitacora(p, f"review #{f['id']} sellado: {args.veredicto} por {quien}")
    import vault
    vault.sincronizar_rapido(p)
    print(f"[ok] review #{f['id']} sellado como {args.veredicto} "
          f"(cubre {len(acs)} AC)")
    for x in avisos_normas:
        print(f"[!]  {x}")


# --- verify ----------------------------------------------------------------

def _multi_context(p, f, rules):
    from multirepo import Invalid, context
    try:
        return context(p, f, rules)
    except Invalid as exc:
        sys.exit(f"[!!] multi-repo: {exc}")

def _verificar_tipo(p, data, f, text) -> tuple[int, list[str]]:
    """Lo que el tipo de tarea exige medir en verify (references/playbooks/). (fallos, lineas del informe)."""
    if not f.get("playbook"):
        return 0, []
    import playbook
    timeout = int(data["rules"].get("verify_timeout_segundos", 900))
    fallos, lineas, _ = playbook.verificar(p, data, f, text, timeout)
    if not lineas:
        return 0, []
    estado = "PASS" if not fallos else "FAIL"
    print(f"-- playbook {f.get('kind')}: {estado}")
    for ln in lineas:
        print(f"   {ln}")
    return fallos, [f"## Playbook {f.get('kind')} — {estado}", "", "```", "\n".join(lineas) or "(nada que medir)",
                    "```", ""]


def cmd_verify(args) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    sp = spec_path(p, f)
    if not sp.exists():
        sys.exit(f"[!!] la feature #{f['id']} todavia no tiene spec: {sp.name}\n"
                 "     Escribe el spec y hazlo aprobar antes de verificar.")
    text = sp.read_text(encoding="utf-8")
    if spec_estado(text) != "approved":
        sys.exit(f"[!!] el spec de #{f['id']} esta '{spec_estado(text)}', no 'approved'.\n"
                 "     Verify corre sobre un spec aprobado por el usuario.")
    cmds = ac_comandos(text)
    acs = spec_acs(text)
    sin_comando = [a for a in acs if a not in cmds]
    contexto = _multi_context(p, f, data["rules"]) if "multi_repo" in f else None
    if contexto and not sig_fresh(sp, f.get("last_spec_sig")):
        sys.exit("[!!] spec stale: no verificar multi-repo sin aprobacion fresca")
    if not cmds:
        print("[i]  ningun AC declara comando: los verifica el reviewer a mano.")
        # Mecanismo 3 (Guardrails deterministas): corre igualmente aunque no haya comandos en AC.
        import guardrails
        try:
            gr = guardrails.auditar_feature(p, data, f)
            bloqueos_gr = gr["bloqueos"]
            errores_gr = gr["errores_medicion"]
            avisos_gr = gr["avisos"]
            fallos_gr = len(bloqueos_gr) + len(errores_gr)
            estado_gr = "PASS" if fallos_gr == 0 else "FAIL"
            print(f"-- guardrails deterministas: {estado_gr} ({len(bloqueos_gr)} bloqueo(s), {len(avisos_gr)} aviso(s))")
            for bl in bloqueos_gr:
                loc = f"{bl['file']}:{bl['line']}" if bl["line"] else bl["file"]
                print(f"   [!!] [{bl['id']}] {loc}: {bl['mensaje']}")
            for em in errores_gr:
                print(f"   [!!] SIN MEDIR: {em}")
            if fallos_gr:
                sys.exit(1)
        except ValueError as exc:
            print(f"-- guardrails deterministas: FAIL ({exc})")
            sys.exit(1)
        fallos_tipo, _ = _verificar_tipo(p, data, f, text)
        if fallos_tipo:
            sys.exit(1)
        return
    timeout = int(data["rules"].get("verify_timeout_segundos", 900))
    # Los AC miden el arbol de la FEATURE. Correrlos desde la raiz mide develop:
    # verde falso si el comando no engancha nada, rojo falso si la rama vecina
    # tiene otro codigo. Se corre en el worktree cuando existe.
    cwd = p["root"]
    wt = f.get("worktree")
    if "multi_repo" not in f:
        if wt and Path(wt).is_dir():
            cwd = Path(wt)
            print(f"[i]  verify corre en el worktree de #{f['id']}: {cwd}")
            # Sin node_modules un AC del front cae sin medir nada y el verify
            # entero se repite: se repara antes de correr el primer AC.
            enlazados = enlazar_dependencias(data, p["root"], cwd)
            if enlazados:
                print(f"[i]  enlazado desde la raiz: {', '.join(enlazados)}")
        elif wt:
            sys.exit(f"[!!] el worktree declarado de #{f['id']} no existe: {wt}\n"
                     "     No corro los AC contra la raiz: mediria otra rama.")
        else:
            print(f"[!] #{f['id']} sin worktree: los AC se miden sobre la raiz "
                  f"({p['root']}), que esta en la rama de integracion.")
    out = [f"# Verify - Feature #{f['id']}", "", f"Corrido: {now_iso()}",
           f"Arbol: {cwd}", ""]
    fallos_ac = 0
    for ac, cmd in cmds.items():
        print(f"-- {ac}: {cmd}")
        try:
            r = subprocess.run(cmd, shell=True, cwd=str(cwd),
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout)
            code, salida = r.returncode, (r.stdout + r.stderr)[-4000:]
        except subprocess.TimeoutExpired:
            code, salida = 124, f"TIMEOUT tras {timeout}s"
        estado = "PASS" if code == 0 else "FAIL"
        if code != 0:
            fallos_ac += 1
        print(f"   {estado} (exit {code})")
        out += [f"## {ac} — {estado} (exit {code})", "", f"Comando: `{cmd}`", "",
                "```", salida.strip() or "(sin salida)", "```", ""]

    # Mecanismo 3 (Guardrails deterministas): corre sobre el diff y comandos del proyecto.
    fallos_gr = 0
    try:
        import guardrails
        gr = guardrails.auditar_feature(p, data, f)
        bloqueos_gr = gr["bloqueos"]
        errores_gr = gr["errores_medicion"]
        avisos_gr = gr["avisos"]
        fallos_gr = len(bloqueos_gr) + len(errores_gr)
        estado_gr = "PASS" if fallos_gr == 0 else "FAIL"
        print(f"-- guardrails deterministas: {estado_gr} ({len(bloqueos_gr)} bloqueo(s), {len(avisos_gr)} aviso(s))")
        lineas_gr = []
        for bl in bloqueos_gr:
            loc = f"{bl['file']}:{bl['line']}" if bl["line"] else bl["file"]
            lineas_gr.append(f"[!!] [{bl['id']}] {loc}: {bl['mensaje']}")
        for em in errores_gr:
            lineas_gr.append(f"[!!] SIN MEDIR: {em}")
        for av in avisos_gr:
            loc = f"{av['file']}:{av['line']}" if av["line"] else av["file"]
            lineas_gr.append(f"[!]  [{av['id']}] {loc}: {av['mensaje']}")
        out += [f"## Guardrails deterministas — {estado_gr}", "",
                "```", "\n".join(lineas_gr) or "Limpio", "```", ""]
    except ValueError as exc:
        fallos_gr = 1
        print(f"-- guardrails deterministas: FAIL ({exc})")
        out += ["## Guardrails deterministas — FAIL", "", "```", str(exc), "```", ""]

    fallos_tipo, lineas_tipo = _verificar_tipo(p, data, f, text)
    out += lineas_tipo
    fallos = fallos_ac + fallos_gr + fallos_tipo
    vp = p["docs"] / f"verify-{f['id']}.md"
    vp.parent.mkdir(parents=True, exist_ok=True)
    vp.write_text("\n".join(out), encoding="utf-8")
    f["last_verify"] = {"at": now_iso(), "fallos": fallos, "total": len(cmds),
                        "acs_declarados": len(acs),
                        "sin_comando": sin_comando,
                        "guardrails_fallos": fallos_gr,
                        "playbook_fallos": fallos_tipo,
                        "enmiendas": n_enmiendas(f)}
    if contexto:
        from multirepo import Invalid, context
        try:
            vigente = context(p, f, data["rules"]) == contexto
        except Invalid:
            vigente = False
        if not vigente:
            fallos += 1
            f["last_verify"]["fallos"] = fallos
            print("[!!] contexto multi-repo cambio durante verify")
        f["last_verify"].update(context=contexto, report_sig=sign(vp))
    # Un verify dura lo que sus suites (horas en una cadena). Reescribir el
    # backlog cargado al empezar borraba lo que otros gates sellaron mientras
    # tanto (enmiendas, reviews, cierres): se relee y se toca solo esta medicion.
    # `enmiendas` queda con las del comienzo: lo sellado despues no esta medido.
    fresco = load_backlog(p)
    get_feature(fresco, f["id"])["last_verify"] = f["last_verify"]
    save_backlog(p, fresco)
    import vault
    vault.sincronizar_rapido(p)
    print(f"\n[{'ok' if not fallos_ac else '!!'}] {len(cmds)-fallos_ac}/{len(cmds)} AC en verde -> {vp.name}")
    if fallos_gr:
        print(f"[!!] guardrails deterministas: {fallos_gr} bloqueo(s) registrados en {vp.name}")
    if sin_comando:
        print(f"[!] {len(sin_comando)}/{len(acs)} AC NO se midieron (sin comando "
              f"declarado): {', '.join(sin_comando)}\n"
              "    Ese verde NO cubre esos AC: los verifica el reviewer a mano.")
    if fallos:
        sys.exit(1)


# --- close -----------------------------------------------------------------

def git_merge(p: dict, f: dict, destino: str) -> str:
    """Integra la rama de la feature en <destino>. Devuelve el sha del merge.

    Existe porque close SOLO escribia 'integrado_en' en el backlog e imprimia
    'integra en <rama>': afirmaba una integracion que nunca ocurria, y la
    feature quedaba 'done' con su rama sin mergear. Un arnes que combate los
    falsos verdes no puede permitirse uno propio.

    Cualquier problema aborta con exit 1 ANTES de que el backlog se toque: es
    preferible una feature que no cierra a un 'done' que miente.
    """
    repo = p["root"]
    rama = f.get("branch")
    if not rama:
        sys.exit(f"[!!] la feature #{f['id']} no tiene rama registrada: "
                 "no se puede integrar sola.\n"
                 f"     Mergeala a mano y volve a cerrar, o arranca con worktree.py start.")

    code, _ = git(["rev-parse", "--verify", rama], repo)
    if code != 0:
        sys.exit(f"[!!] la rama '{rama}' de la feature #{f['id']} no existe en {repo}.")

    code, out = git(["status", "--porcelain"], repo)
    if code != 0 or out.strip():
        sys.exit(f"[!!] el repo tiene cambios sin commitear: no mergeo sobre un arbol sucio.\n"
                 f"     Commitealos o guardalos antes de cerrar.\n{out}")

    code, actual = git(["rev-parse", "--abbrev-ref", "HEAD"], repo)
    if code != 0:
        sys.exit(f"[!!] no pude leer la rama actual de {repo}:\n{actual}")
    rama_previa = actual.strip()
    cambio_rama = rama_previa != destino
    if cambio_rama:
        code, out = git(["checkout", destino], repo)
        if code != 0:
            sys.exit(f"[!!] no pude pararme en '{destino}':\n{out}")

    code, out = git(["merge", "--no-ff", rama,
                     "-m", f"merge: {rama} -> {destino} (cierre de feature del arnes)"], repo)
    if code != 0:
        git(["merge", "--abort"], repo)
        if cambio_rama and rama_previa and rama_previa != "HEAD":
            git(["checkout", rama_previa], repo)
        sys.exit(f"[!!] el merge de '{rama}' en '{destino}' fallo (abortado, nada quedo a medias):\n{out}\n"
                 "     Resolvelo a mano y volve a cerrar.")

    code, sha = git(["rev-parse", "--short", "HEAD"], repo)
    return sha.strip() if code == 0 else "?"


def _rel(root: Path, path) -> str:
    import almacen
    if almacen.es_remota(path):                 # vive en Firestore: harness/progress/archive/...
        return path.as_posix()
    return path.relative_to(root).as_posix()


def archivar_progress_actual(p: dict, f: dict) -> Path | None:
    """Mueve progress/current-<id>.md a progress/archive/ al cerrar."""
    origen = p["progress"] / f"current-{f['id']}.md"
    if not origen.exists():
        return None
    destino = p["progress"] / "archive" / origen.name
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        destino = destino.with_name(f"current-{f['id']}-{now_iso().replace(':', '').replace('-', '')}.md")
    origen.rename(destino)
    f["progress_archive"] = _rel(p["root"], destino)
    return destino


def cmd_close(args) -> None:
    p = paths()
    data = load_backlog(p)
    rules = data["rules"]
    f = get_feature(data, args.feature)
    fid = f["id"]
    import autonomia
    try:
        if autonomia.cierre_exige_persona(data) and args.status == "done" and not args.yes:
            sys.exit(f"[!!] este proyecto tiene la autonomia habilitada (nivel {autonomia.nivel(data)}): integrar a la "
                     "rama base lo decide siempre una persona.\n"
                     f"     Muestrale al usuario que cierra la #{fid}"
                     + (" (su spec se aprobo SIN una persona: docs/aprobacion-" + str(fid) + ".md)"
                        if f.get("aprobacion_autonoma") else "")
                     + " y, solo con su SI, repite con --yes.")
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    offline = getattr(args, "offline", False)
    try:
        remoto_cierre = sync_remoto.validar_feature_libre(
            p, data, f, accion="cerrar la feature", offline=offline,
        )
    except (sync_remoto.ErrorSyncRemoto, sync_remoto.ErrorConflictoDesarrollo) as exc:
        sys.exit(f"[!!] {exc}")
    multi = "multi_repo" in f or args.integrated
    if multi and args.status == "done":
        rules = dict(rules, require_spec_approved=True, require_review=True,
                     require_verify_green=True, require_leccion=True)
        if not args.integrated:
            sys.exit("[!!] multi-repo requiere close --status done --integrated --to <rama>")
    if args.integrated and args.status != "done":
        sys.exit("[!!] --integrated solo aplica a --status done")
    if args.historico and args.postmerge:
        sys.exit("[!!] --historico y --postmerge son mutuamente excluyentes: todo el mapa se "
                 "cierra en un solo modo (docs/diseno-arnes-cierre-historico.md)")
    if args.historico and not (args.integrated and args.status == "done"):
        sys.exit("[!!] --historico solo aplica a close --status done --integrated")
    if args.integrated and args.status == "done" and not args.postmerge and not args.historico:
        sys.exit("[!!] postmerge obligatorio: declara bases por repo con --postmerge <mapa.json>, "
                 "o usa --historico si la base preintegracion no se puede medir con el contrato vigente")
    motivo_historico = None
    if args.historico:
        if not args.yes:
            sys.exit("[!!] --historico requiere --yes.\n"
                     "     Es un cierre SIN base medible: MUESTRALE al usuario por que (contrato\n"
                     "     roto, tests renombrados por otra feature, etc.) y PREGUNTALE si lo\n"
                     "     autoriza. Solo con su SI corre este comando con --yes y --motivo.\n"
                     "     Aviso: --yes/--motivo son una barrera de PROCESO (igual que --yes de\n"
                     "     approve-spec), no una restriccion TECNICA de antiguedad ni de intento\n"
                     "     previo de medir una base: nada en este gate impide invocar --historico\n"
                     "     sobre una feature nueva con base perfectamente medible. Quien autoriza\n"
                     "     responde por esa decision; el camino normal (--postmerge) sigue siendo\n"
                     "     el UNICO recomendado para features nuevas por compromiso de proceso,\n"
                     "     no porque este gate lo bloquee automaticamente.")
        motivo_historico = args.motivo
        if not motivo_historico or not motivo_historico.strip() or not _sin_saltos(motivo_historico):
            sys.exit("[!!] --historico requiere --motivo '<texto>' no vacio, sin saltos de linea\n"
                     "     ni caracteres de control (incluidos U+0085/U+2028/U+2029): queda\n"
                     "     escrito dentro del backlog.")
        motivo_historico = motivo_historico.strip()
    if args.retirados and not args.integrated:
        sys.exit("[!!] --retirados solo aplica a close --integrated: lo verifica la medicion postmerge")

    if args.status == "done" and not args.to:
        sys.exit("[!!] close --status done requiere --to <rama>.\n"
                 "     PREGUNTALE AL USUARIO a que rama se integra: no lo adivines.")
    if args.publicar_atlassian and not p["atlassian"].exists():
        sys.exit("[!!] --publicar-atlassian exige harness/atlassian.json")

    fallos: list[str] = []
    avisos_cierre: list[str] = []
    stext = ""
    sp = spec_path(p, f)
    if not sp.exists():
        fallos.append(f"no existe {sp.name}")
        acs: list[str] = []
    else:
        stext = sp.read_text(encoding="utf-8")
        acs = spec_acs(stext)
        if not acs:
            fallos.append("spec sin AC-n")
        if rules.get("require_spec_approved"):
            if spec_estado(stext) != "approved":
                fallos.append(f"spec en '{spec_estado(stext)}', se requiere approved")
            elif not sig_fresh(sp, f.get("last_spec_sig")):
                fallos.append("el spec cambio despues de aprobarse (sello invalido)")

    if args.status == "done":
        import hallazgo
        sin_resolver = hallazgo.de_la_feature(data, fid)
        if sin_resolver:
            # Un hallazgo anotado aqui se prometio resolver aqui: cerrar sin mirarlo lo pierde.
            fallos.append(f"hallazgos anotados sin resolver ({', '.join(h['id'] for h in sin_resolver)}): "
                          "resuelvelos (hallazgo.py resolver --id H-n --como ...) o pasalos a otra "
                          "feature abierta o al proyecto (hallazgo.py mover)")
        ip = impl_path(p, f)
        if not ip.exists():
            fallos.append(f"sin evidencia ({ip.name})")
        else:
            _, faltan = cubre_acs(ip.read_text(encoding="utf-8"), acs)
            if faltan:
                fallos.append(f"evidencia sin cubrir: {', '.join(faltan)}")

        if rules.get("require_review"):
            rp = review_path(p, f)
            if not rp.exists():
                fallos.append(f"sin review ({rp.name})")
            else:
                rtext = rp.read_text(encoding="utf-8")
                sello = sello_revision(rtext)
                if sello != "approved":
                    fallos.append(f"review sin sello approved (actual: {sello or 'ninguno'})")
                if not sig_fresh(rp, f.get("last_review_sig")):
                    fallos.append("el review cambio despues de sellarse")
                tarde = enmiendas_posteriores(f, f.get("last_review_enmiendas"))
                if tarde:
                    fallos.append(f"el review se sello antes de la enmienda {', '.join(tarde)}: "
                                  "re-revisa sobre el spec enmendado")
                _, faltan = cubre_acs(rtext, acs)
                if faltan:
                    fallos.append(f"el review no responde por: {', '.join(faltan)}")

        if rules.get("require_verify_green"):
            lv = f.get("last_verify")
            if (not isinstance(lv, dict) or type(lv.get("total")) is not int or lv["total"] <= 0
                    or type(lv.get("fallos")) is not int or not lv.get("at")):
                fallos.append("verify ausente, vacio o no registrado")
            elif lv["fallos"] != 0:
                gr_f = lv.get("guardrails_fallos") if type(lv.get("guardrails_fallos")) is int else 0
                ac_f = max(0, lv["fallos"] - gr_f)
                if ac_f > 0 and gr_f > 0:
                    fallos.append(f"verify con {ac_f} AC en rojo y {gr_f} bloqueo(s) de guardrails")
                elif gr_f > 0:
                    fallos.append(f"verify fallo por guardrails ({gr_f} bloqueo(s); AC en verde)")
                else:
                    fallos.append(f"verify con {lv['fallos']} AC en rojo")
            else:
                # Un verify viejo, corrido cuando el spec tenia otros AC, no es
                # un veredicto sobre el spec actual: 'N/N verde' puede venir de
                # medir un subconjunto que ya no existe.
                declarados = lv.get("acs_declarados")
                if type(declarados) is int and declarados != len(acs):
                    fallos.append(
                        f"verify obsoleto: midio un spec de {declarados} AC y "
                        f"el actual tiene {len(acs)}; vuelve a correr verify")
                tarde = enmiendas_posteriores(f, lv.get("enmiendas"))
                if tarde:
                    fallos.append(f"verify anterior a la enmienda {', '.join(tarde)}: "
                                  "vuelve a correr verify")
                sin_cmd = lv.get("sin_comando") or []
                if sin_cmd:
                    avisos_cierre.append(
                        f"{len(sin_cmd)}/{len(acs)} AC no los midio ninguna suite "
                        f"(sin comando declarado): {', '.join(sin_cmd)}. "
                        "El verde de verify NO habla de ellos; responde el review.")

        import producto
        for doc in producto.cambiados(p, f):
            avisos_cierre.append(
                f"el {producto.DOCS[doc]['titulo']} cambio desde que se aprobo el spec: "
                "lo que se cierra cumple el documento anterior")

        if multi:
            from multirepo import Invalid, context
            try:
                contexto = context(p, f, data["rules"])
                if f.get("last_review_context") != contexto:
                    fallos.append("review no corresponde al contexto multi-repo actual")
                lv = f.get("last_verify") or {}
                vp = p["docs"] / f"verify-{fid}.md"
                if (not isinstance(lv, dict) or lv.get("context") != contexto
                        or not sig_fresh(vp, lv.get("report_sig"))
                        or lv.get("total") != len(ac_comandos(stext))):
                    fallos.append("verify no corresponde al contexto/reporte actual")
            except Invalid as exc:
                fallos.append(f"multi-repo: {exc}")
            check = Reporte()
            abiertas = [x for x in data["features"] if x.get("status") in ABIERTOS]
            for other in abiertas:
                _check_feature(p, other, rules, check)
            _check_rutas_protegidas(p, rules, check, data)
            _check_aislamiento(abiertas, check, p, data["rules"])
            fallos.extend(check.fallos)

        if rules.get("require_leccion") and not args.leccion:
            fallos.append("falta --leccion <clase> (o --leccion ninguna --leccion-motivo '<por que>')")
        if f.get("playbook") and args.status == "done":
            # Una leccion que ya se repitio y no tiene un chequeo que la mida no se escribe otra vez.
            import aprendizaje
            try:
                repetida = aprendizaje.problema_al_cerrar(p, data, args.leccion)
            except ValueError as exc:
                repetida = str(exc)
            if repetida:
                fallos.append(repetida)
        if args.leccion == "ninguna" and not args.leccion_motivo:
            fallos.append("--leccion ninguna exige --leccion-motivo")
        if multi and args.leccion == "ninguna":
            fallos.append("multi-repo exige leccion real, no 'ninguna'")
        # la leccion vive como SKILL del agente: exigimos que exista de verdad
        if args.leccion and args.leccion != "ninguna":
            sys.path.insert(0, str(Path(__file__).parent))
            from leccion import buscar as buscar_leccion
            if not buscar_leccion(args.leccion):
                fallos.append(
                    f"la leccion '{args.leccion}' no existe como skill "
                    "(creala antes de cerrar: skill_manage en Hermes; SKILL.md en Claude Code, GPT, Gemini/AGY, Grok o Kimi Code)")

    if args.status == "done":
        # Modo pair: su rastro es la lista de tests sellada (un test por AC).
        fallos.extend(fallos_lista_tests(p, f, acs))

    if args.status == "done":
        # Trinquete de arquitectura: lo heredado no crece y lo muy tocado se normaliza.
        import arquitectura
        fallos_arq, avisos_arq = arquitectura.fallos_de_cierre(p, data, f)
        fallos.extend(f"arquitectura: {x}" for x in fallos_arq)
        avisos_cierre.extend(f"arquitectura: {x}" for x in avisos_arq)

        # Guardia OWASP sobre el diff: secretos hardcodeados bloquean (A07:2025). Un diff que
        # toco manifiestos o lockfiles (cadena de suministro, A03:2025) exige la auditoria del
        # escaner registrada sobre esas mismas dependencias: un aviso "confirma que corriste"
        # no distinguia al que la corrio del que no.
        import seguridad
        sec = seguridad.auditar_diff_feature(p, data, f)
        for em in sec.get("errores_medicion") or []:
            fallos.append(f"seguridad (no se pudo medir): {em}")
        for s in sec["secrets"]:
            fallos.append(
                f"seguridad ({seguridad.ETIQUETA_SECRETOS}): posible {s['rule']} en {s['file']}:{s['line']} "
                "(retira el secreto y rotalo; usa '# harness-ignore-secret' solo si es un valor sintetico de prueba)"
            )
        exige_auditoria = rules.get("require_auditoria_deps", True)
        if not isinstance(exige_auditoria, bool):
            fallos.append(f"rules.require_auditoria_deps invalido ({exige_auditoria!r}): debe ser true o false")
            exige_auditoria = True
        for dep in sec["deps_por_repo"]:
            archivos = ", ".join(dep["files"][:5]) + ("..." if len(dep["files"]) > 5 else "")
            vale, texto = seguridad.estado_auditoria(f, dep)
            etiqueta = f"seguridad ({seguridad.ETIQUETA_DEPENDENCIAS}): dependencias tocadas ({archivos}); "
            if vale:
                if texto:
                    avisos_cierre.append(etiqueta + texto)
            elif not exige_auditoria:
                avisos_cierre.append(etiqueta + texto + " (rules.require_auditoria_deps=false: no bloquea)")
            elif not f.get("normas_en_acta"):
                # Spec aprobado antes de que la regla existiera: avisa, no bloquea.
                avisos_cierre.append(etiqueta + texto + " (aviso: el spec es anterior a la regla)")
            else:
                fallos.append(etiqueta + texto)

        # Integrar tambien se hace con el libro en la mano (Code Complete, caps. 27-30).
        avisos_cierre.extend(_avisos_skills_del_paso(p, f, "cierre"))

        # Mecanismo 1 (Feedback Loop + Feature Map): obligatorio por defecto (rules.require_feature_map).
        import feature_map
        fm_fallos, fm_avisos = feature_map.validar_feature(p, data, f, stext, modo_check=False)
        fallos.extend(fm_fallos)
        avisos_cierre.extend(fm_avisos)
        # Los AC de verificacion manual los comprueba primero el agente, con evidencia;
        # al usuario le llega solo lo que el agente no pudo comprobar.
        import comprobacion
        fallos.extend(comprobacion.fallos_de_cierre(p, f))

        # Mecanismo 2 (Agent Evals de lecciones): opt-in por rules.require_skill_eval.
        if args.leccion and args.leccion != "ninguna":
            import evals
            ev_fallos, ev_avisos = evals.validar_leccion_para_cierre(p, data, args.leccion)
            fallos.extend(ev_fallos)
            avisos_cierre.extend(ev_avisos)

        # Mecanismo 3 (Guardrails deterministas): bloquea violaciones de patrones, ruido de IA y fronteras.
        import guardrails
        try:
            gr = guardrails.auditar_feature(p, data, f, con_secretos=False)   # los secretos ya salieron arriba
            for bl in gr["bloqueos"]:
                loc = f"{bl['file']}:{bl['line']}" if bl["line"] else bl["file"]
                fallos.append(f"guardrails [{bl['id']}] en {loc}: {bl['mensaje']}")
            for em in gr["errores_medicion"]:
                fallos.append(f"guardrails (no se pudo medir): {em}")
            for av in gr["avisos"]:
                loc = f"{av['file']}:{av['line']}" if av["line"] else av["file"]
                avisos_cierre.append(f"guardrails [{av['id']}] en {loc}: {av['mensaje']}")
        except ValueError as exc:
            fallos.append(f"guardrails: {exc}")

    if fallos:
        print(f"[!!] close #{fid} BLOQUEADO por {len(fallos)} regla(s):")
        for x in fallos:
            print(f"     - {x}")
        sys.exit(1)

    for x in avisos_cierre:
        print(f"[!] {x}")

    from cierre_local import preflight, transaction
    try:
        preflight(p, fid)
    except (OSError, ValueError) as exc:
        sys.exit(f"[!!] cierre local bloqueado: {exc}")

    merged = None
    manifest = None
    if args.status == "done" and args.integrated:
        from multirepo import Invalid, check_registered
        try:
            manifest = check_registered(p, f, rules, integrated=True, target=args.to)
            if args.historico:
                from medicion_destino import measure_historico
                f["mediciones_destino"] = measure_historico(p, f, data["rules"], manifest, args.retirados)
            else:
                from medicion_destino import measure
                f["mediciones_destino"] = measure(p, f, data["rules"], manifest, args.postmerge, args.retirados)
            # Las suites pueden tener efectos laterales: revalidar todos los tips.
            check_registered(p, f, rules, integrated=True, target=args.to)
        except Invalid as exc:
            sys.exit(f"[!!] multi-repo: {exc}")
        f["integraciones"] = manifest["repos"]
        f.pop("merge_commit", None)
        if args.historico:
            f["cierre_historico"] = {"motivo": motivo_historico, "autorizado_por": getpass.getuser(),
                                     "at": now_iso()}
    elif args.status == "done" and args.to:
        merged = git_merge(p, f, args.to)

    try:
        with transaction(p, fid):
            f["status"] = args.status
            f["closed_at"] = now_iso()
            if isinstance(f.get("desarrollo"), dict) and f["desarrollo"].get("por"):
                f["desarrollado_por"] = f["desarrollo"]["por"]
            f.pop("desarrollo", None)
            if args.to:
                f["integrado_en"] = args.to
            if merged:
                f["merge_commit"] = merged
            if args.leccion:
                f["leccion"] = args.leccion
            if args.leccion_motivo:
                f["leccion_motivo"] = args.leccion_motivo
            if args.nota:
                f["note"] = args.nota
            progress_archivado = archivar_progress_actual(p, f) if args.status == "done" else None
            if args.status == "done":
                import arquitectura
                arquitectura.al_cerrar(p, data, f)
            # Las mediciones postmerge de las OTRAS features cerradas salen del backlog a harness/progress/archive/:
            # ~1,5 MB cada una, y con cientos el backlog pasa los 100 MiB que acepta GitLab (Epsilon, 2026-11-29).
            import archivo_mediciones
            archivo_mediciones.archivar(p, data, excepto=f.get("id"))
            if args.status == "done":
                try:
                    cambio_nivel = autonomia.aplicar(p, data)     # el nivel sube o baja solo, con cada cierre
                except ValueError:
                    cambio_nivel = None
                if cambio_nivel:
                    print(f"[i]  autonomia del proyecto: {cambio_nivel[0]} -> {cambio_nivel[1]} "
                          "(autonomia.py estado)")
            save_backlog(p, data)
            docs_sincronizados = []
            if args.status == "done":
                import documentacion
                docs_sincronizados = documentacion.sync(p, data)
                if args.integrated:
                    assert manifest is not None  # Validado antes de medir destinos.
                    from multirepo import protected_snapshot, snapshot_matches
                    current_protected = protected_snapshot(p, manifest, rules)
                    if not snapshot_matches(f['multi_repo_protected'], current_protected):
                        raise ValueError('generacion modifico bytes protegidos fuera del contrato')
                    f['multi_repo_protected'] = current_protected
                    save_backlog(p, data)
            atlassian_sync = False
            if args.publicar_atlassian:
                import atlassian
                atlassian.cmd_push(argparse.Namespace(feature=str(fid)))
                atlassian_sync = True
            if progress_archivado:
                bitacora(p, f"progress #{fid} archivado en {f['progress_archive']}")
            if docs_sincronizados:
                bitacora(p, f"documentacion PRD/SDD sincronizada para #{fid}")
            bitacora(p, f"close #{fid} status={args.status}" +
                     (f" -> {args.to}" if args.to else "") +
                     (f" merge={merged}" if merged else "") +
                     (f" leccion={args.leccion}" if args.leccion else ""))
    except (Exception, SystemExit, KeyboardInterrupt) as exc:
        if merged:
            print(f"[!] merge local conservado: {merged}; no resetear ni repetir a ciegas.")
        if args.publicar_atlassian:
            print("[!] publicacion remota puede ser parcial; reconciliar antes de reintentar.")
        sys.exit(f"[!!] cierre local fallo; rollback intentado: {exc}")
    print(f"[ok] feature #{fid} cerrada como {args.status}")
    if merged:
        print(f"[ok] rama integrada en {args.to} (merge {merged})")
    if progress_archivado:
        print(f"[ok] progreso archivado en {f['progress_archive']}")
    if docs_sincronizados:
        print("[ok] documentacion PRD/SDD sincronizada")
    if args.leccion:
        # La leccion escrita desde Claude Code se mueve a Hermes con un enlace de
        # vuelta: ambos hosts la cargan. Fuera de la transaccion: nunca bloquea.
        try:
            from leccion import espejo_al_cerrar
            aviso = espejo_al_cerrar(args.leccion)
        except Exception as exc:
            aviso = f"[!] no se pudo espejar la leccion en Hermes: {exc}"
        if aviso:
            print(aviso)
    print("[i]  la integracion es LOCAL: publicar es una decision aparte.")
    if remoto_cierre.get("activo") and not offline:
        hub_ok, hub_err = sync_remoto.hub_liberar_desarrollo(
            str(data.get("project") or p["root"].name), f, nuevo_estado=args.status,
        )
        if hub_ok:
            print("[ok] reclamo de desarrollo liberado en Memory Hub Postgres")
        elif hub_err:
            print(f"[!]  espejo Memory Hub Postgres no actualizado al cerrar: {hub_err}")
    if args.status == "done" and not getattr(args, "sin_contexto", False):
        # El cierre cambio el arbol: el grafo, el hub y el vault que quedaron
        # describen el codigo de antes. Se refresca DESPUES del cierre para no
        # mezclarlo con la transaccion de rollback.
        try:
            import contexto
            if contexto._desactivado():
                print("[i]  HARNESS_SIN_CONTEXTO: no se refresca el contexto.")
                parte = None
            else:
                print("[i]  refrescando contexto (grafo/hub/vault) tras el cierre...")
                parte = contexto.refrescar(p, con_vault=True, con_hub=True)
            if parte and parte["fallos"]:
                print("[!] contexto NO quedo refrescado; corre contexto.py refrescar:")
                for x in parte["fallos"]:
                    print(f"     - {x}")
            else:
                if parte and (parte.get("actualizadas") or not parte.get("omitidas")):
                    print("[ok] contexto refrescado")
                elif parte:
                    # Ninguna raiz cambio de HEAD ni vencio por edad: decir "refrescado"
                    # seria afirmar un update que no corrio.
                    print(f"[ok] contexto al dia: ninguna raiz cambio ({', '.join(parte['omitidas'])})")
            # cbm pendiente no es un fallo del cierre ni del grafo: el arnes lo
            # reintenta solo. Se dice aparte para que nadie improvise con el daemon.
            for linea in contexto.lineas_cbm_pendiente(
                    ((parte or {}).get("cbm") or {}).get("pendientes")):
                print(linea)
        except Exception as exc:
            print(f"[!] no se pudo refrescar el contexto: {exc}")
    if atlassian_sync:
        print(f"[ok] Atlassian sincronizado para feature #{fid}")
    elif (p["atlassian"]).exists():
        print("[i]  hay atlassian.json: corre atlassian.py push --feature "
              f"{fid} para reflejarlo en Jira y Confluence, o usa close --publicar-atlassian.")


def main() -> None:
    ap = argparse.ArgumentParser(description="Gates del harness-flow (exit!=0 si falta algo)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("check")
    s.add_argument("--offline", action="store_true",
                   help="emergencia sin red: omite la validacion contra remoto y Hub")
    s.add_argument("--por", help="identidad del desarrollador para distinguir features propias y ajenas")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("check-spec"); s.add_argument("--feature", required=True)
    s.add_argument("--offline", action="store_true",
                   help="emergencia sin red: omite la validacion remota")
    s.set_defaults(fn=cmd_check_spec)

    s = sub.add_parser("approve-spec"); s.add_argument("--feature", required=True)
    s.add_argument("--yes", action="store_true"); s.add_argument("--por")
    s.add_argument("--autonomo", action="store_true",
                   help="sin una persona: solo en un proyecto en nivel autonomo, con el veredicto del aprobador "
                        "aislado (autonomia.py)")
    s.add_argument("--offline", action="store_true",
                   help="emergencia sin red: omite la validacion remota antes de aprobar")
    s.set_defaults(fn=cmd_approve_spec)

    s = sub.add_parser("enmienda"); s.add_argument("--feature", required=True)
    s.add_argument("--propuesta", required=True,
                   help="docs/<propuesta>.md que el usuario aprobo (templates/enmienda.md)")
    s.add_argument("--yes", action="store_true"); s.add_argument("--por")
    s.set_defaults(fn=cmd_enmienda)

    s = sub.add_parser("revision"); s.add_argument("--feature", required=True)
    s.add_argument("--veredicto", required=True,
                   choices=["approved", "changes_requested", "blocked"])
    s.add_argument("--por"); s.set_defaults(fn=cmd_revision)

    # `aprobar-tests` es el nombre anterior: sigue valiendo para no romper a quien lo tenga escrito.
    for nombre in ("sellar-tests", "aprobar-tests"):
        s = sub.add_parser(nombre); s.add_argument("--feature", required=True)
        s.add_argument("--yes", action="store_true",
                       help="solo con el SI del usuario: la lista quita un test sellado o deja un AC solo manual")
        s.add_argument("--por"); s.set_defaults(fn=cmd_sellar_tests)

    s = sub.add_parser("verify"); s.add_argument("--feature", required=True)
    s.set_defaults(fn=cmd_verify)

    s = sub.add_parser("close"); s.add_argument("--feature", required=True)
    s.add_argument("--status", required=True, choices=["done", "blocked"])
    s.add_argument("--to"); s.add_argument("--leccion")
    s.add_argument("--integrated", action="store_true",
                   help="verifica integracion manual multi-repo registrada, sin merge")
    s.add_argument("--postmerge", help="mapa de bases preintegracion; close ejecuta suites reales en TODOS los destinos")
    s.add_argument("--historico", action="store_true",
                   help="cierre YA integrado cuya base preintegracion no se puede medir con el contrato "
                        "vigente; mide el destino sin base (exige --yes y --motivo)")
    s.add_argument("--yes", action="store_true",
                   help="autorizacion explicita del usuario: para --historico y, con la autonomia habilitada "
                        "en el proyecto, para integrar a la rama base (nunca la pasa el agente solo)")
    s.add_argument("--motivo", help="por que no hay base medible; se persiste en cierre_historico")
    s.add_argument("--retirados", help="tests de la base que la feature BORRO (verificados en su delta y citados en el review)")
    s.add_argument("--leccion-motivo", dest="leccion_motivo"); s.add_argument("--nota")
    s.add_argument("--sin-contexto", action="store_true", dest="sin_contexto",
                   help="no refrescar grafo/hub/vault despues del cierre")
    s.add_argument("--publicar-atlassian", action="store_true", dest="publicar_atlassian",
                   help="despues del cierre, sincroniza Jira y Confluence con atlassian.py push")
    s.add_argument("--offline", action="store_true",
                   help="emergencia sin red: omite la validacion y espejo remoto al cerrar")
    s.set_defaults(fn=cmd_close)

    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
