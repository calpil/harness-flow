#!/usr/bin/env python3
"""Perfil de arquitectura del proyecto (microservices | serverless | hibrida) Multi-LLM.

Fija una sola vez el estandar arquitectonico del proyecto (preguntando al usuario en
formulario la primera vez) y automatiza su cumplimiento en Claude Code, OpenAI Codex,
Gemini/AGY, Hermes, Grok y Kimi:
  - Persiste `rules.arquitectura_proyecto` en el backlog (local o Firestore).
  - Instala y mantiene sincronizada la regla `arquitectura-estandar.md` (`trigger: always_on`)
    en `.claude/rules/`, `.agents/rules/` y `.gemini/rules/`.
  - Inyecta el estandar en PRD/SDD (`producto.py`), brief (`contexto.py`), briefing del
    revisor (`revision.py`) y sesion Gemini (`gemini_sesion.py`).
  - Activa guardrails del perfil (p. ej. no drivers SQL ni escritura abierta Firestore en
    `serverless`) y alerta ante repos con stacks incompatibles.
  - Permite crear nuevos servicios (`stack.py crear-servicio`) alineados al perfil usando
    plantillas locales de `~/.harness-flow/plantillas.json` (si existen) o scaffolding
    canonico portable, dejando `.claude/`, `.agents/`, `.gemini/`, `AGENTS.md` y `GEMINI.md`
    listos desde el primer minuto.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path
from typing import Any

CLAVE_REGLA = "arquitectura_proyecto"
PERFILES_VALIDOS = ("microservices", "serverless", "hibrida")
REGLA_ARCHIVO = "arquitectura-estandar.md"
MARCA = "harness-flow-arquitectura-proyecto"
CARPETAS_REGLAS = (".claude", ".agents", ".gemini")

_NOMBRE_SERVICIO_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,79}$")

_SERVERLESS_CORE = ("architecture-serverless", "fn-golang", "golang-serverless-core")
_MICROSERVICES_CORE = (
    "golang-hexagonal",
    "dotnet-hexagonal",
    "dotnet-layered",
    "dotnet-mvc",
    "springboot-hexagonal",
    "nestjs-hexagonal",
    "nestjs-layered",
    "rust-hexagonal",
)
_TRANSVERSALES = (
    "angular-product",
    "nextjs-product",
    "nestjs-bff",
    "python-dataproduct",
    "ios-swiftui-clean",
    "android-compose-clean",
)

PERFILES: dict[str, dict[str, Any]] = {
    "serverless": {
        "titulo": "Arquitectura 100% Serverless (Event-Driven / Cloud Run Functions + Firestore)",
        "resumen": (
            "Servicios stateless en Cloud Run Functions (Go) y nucleo serverless compartido, "
            "persistencia Firestore Native server-authoritative, IaC Terraform y eventos."
        ),
        "stacks_principales": _SERVERLESS_CORE,
        "stacks_compatibles": _TRANSVERSALES,
        "stacks_incompatibles": _MICROSERVICES_CORE,
        "guardrails_default": (
            "serverless-no-sql-drivers",
            "firestore-no-client-write-open",
            "go-no-sleep-en-tests",
        ),
        "por_lenguaje": {
            "go": "fn-golang",
            "fn": "fn-golang",
            "go-fn": "fn-golang",
            "go-core": "golang-serverless-core",
            "core": "golang-serverless-core",
            "infra": "architecture-serverless",
            "terraform": "architecture-serverless",
            "serverless": "architecture-serverless",
            "ts": "nestjs-bff",
            "bff": "nestjs-bff",
            "nestjs": "nestjs-bff",
            "angular": "angular-product",
            "nextjs": "nextjs-product",
            "python": "python-dataproduct",
            "ios": "ios-swiftui-clean",
            "android": "android-compose-clean",
        },
        "directrices": (
            "Todo nuevo servicio backend nace como Cloud Run Function Go (`fn-golang`) o modulo compartido (`golang-serverless-core`) bajo IaC (`architecture-serverless`).",
            "Prohibido introducir servidores HTTP tradicionales, drivers SQL/ORM (`database/sql`, `pgx`, `sqlx`, `gorm`) o stacks de microservicios serverful sin aprobacion explicita del usuario.",
            "Persistencia en Firestore Native con `firestore.rules` server-authoritative (nunca `allow write: if true`).",
            "Frontends y BFF (`angular-product`, `nextjs-product`, `nestjs-bff`) y apps moviles son compatibles consumiendo los endpoints/eventos serverless.",
        ),
    },
    "microservices": {
        "titulo": "Arquitectura de Microservicios (Hexagonal / Clean / Layered)",
        "resumen": (
            "Microservicios independientes con limites de capas estrictos (Hexagonal/Clean), "
            "Database per Service, contratos versionados y CI/CD por servicio."
        ),
        "stacks_principales": (*_MICROSERVICES_CORE, "nestjs-bff", "python-dataproduct"),
        "stacks_compatibles": ("angular-product", "nextjs-product", "ios-swiftui-clean", "android-compose-clean"),
        "stacks_incompatibles": _SERVERLESS_CORE,
        "guardrails_default": ("go-no-sleep-en-tests",),
        "por_lenguaje": {
            "go": "golang-hexagonal",
            "dotnet": "dotnet-hexagonal",
            "csharp": "dotnet-hexagonal",
            "dotnet-layered": "dotnet-layered",
            "dotnet-mvc": "dotnet-mvc",
            "java": "springboot-hexagonal",
            "spring": "springboot-hexagonal",
            "ts": "nestjs-hexagonal",
            "nestjs": "nestjs-hexagonal",
            "bff": "nestjs-bff",
            "nestjs-layered": "nestjs-layered",
            "rust": "rust-hexagonal",
            "python": "python-dataproduct",
            "angular": "angular-product",
            "nextjs": "nextjs-product",
            "ios": "ios-swiftui-clean",
            "android": "android-compose-clean",
        },
        "directrices": (
            "Todo nuevo microservicio backend sigue su stack estandar (`golang-hexagonal`, `dotnet-hexagonal`, `springboot-hexagonal`, `nestjs-hexagonal`, `rust-hexagonal`, `python-dataproduct`).",
            "Aislamiento estricto por servicio (Database per Service, puertos y adaptadores, sin imports cruzados entre capas internas).",
            "No mezclar Cloud Run Functions ni repos serverless (`fn-golang`, `architecture-serverless`) sin una decision explicita del usuario (o cambiar el perfil a `hibrida`).",
            "Frontends, BFF (`nestjs-bff`) y apps moviles consumen los microservicios por sus contratos publicos.",
        ),
    },
    "hibrida": {
        "titulo": "Arquitectura Hibrida (Microservicios + Serverless con frontera explicita)",
        "resumen": (
            "Combina microservicios de larga duracion con Cloud Run Functions serverless; "
            "cada servicio debe respetar estrictamente el estandar de su propio stack."
        ),
        "stacks_principales": (*_MICROSERVICES_CORE, *_SERVERLESS_CORE, "nestjs-bff", "python-dataproduct"),
        "stacks_compatibles": ("angular-product", "nextjs-product", "ios-swiftui-clean", "android-compose-clean"),
        "stacks_incompatibles": (),
        "guardrails_default": ("go-no-sleep-en-tests",),
        "por_lenguaje": {
            "go": "golang-hexagonal",
            "fn": "fn-golang",
            "go-fn": "fn-golang",
            "go-core": "golang-serverless-core",
            "infra": "architecture-serverless",
            "serverless": "architecture-serverless",
            "dotnet": "dotnet-hexagonal",
            "dotnet-layered": "dotnet-layered",
            "dotnet-mvc": "dotnet-mvc",
            "java": "springboot-hexagonal",
            "spring": "springboot-hexagonal",
            "ts": "nestjs-hexagonal",
            "nestjs": "nestjs-hexagonal",
            "bff": "nestjs-bff",
            "nestjs-layered": "nestjs-layered",
            "rust": "rust-hexagonal",
            "python": "python-dataproduct",
            "angular": "angular-product",
            "nextjs": "nextjs-product",
            "ios": "ios-swiftui-clean",
            "android": "android-compose-clean",
        },
        "directrices": (
            "Cada servicio declara explicitamente en el SDD (`D-n`) si pertenece al plano de microservicios o al plano serverless y por que.",
            "Los servicios serverless respetan prohibicion de SQL y Firestore server-authoritative; los microservicios respetan arquitectura hexagonal/capas y Database per Service.",
            "Al crear un servicio nuevo, especifica `--stack <id>` o `--lenguaje <go|fn|dotnet|ts|bff|...>` para aplicar la plantilla exacta.",
        ),
    },
}

_IGNORAR_PLANTILLA = frozenset({
    ".git",
    "node_modules",
    "dist",
    "build",
    "bin",
    "obj",
    "target",
    ".angular",
    ".next",
    ".nuxt",
    ".turbo",
    ".terraform",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "graphify-out",
    ".DS_Store",
    ".env",
})


def perfil_activo(rules: dict[str, Any] | None) -> str | None:
    """Devuelve `microservices`, `serverless` o `hibrida` si esta fijado en rules; si no, None."""
    if not isinstance(rules, dict):
        return None
    val = rules.get(CLAVE_REGLA)
    if not val:
        return None
    limpio = str(val).strip().lower()
    if limpio not in PERFILES_VALIDOS:
        raise ValueError(
            f"rules.{CLAVE_REGLA} invalido ({val!r}); usa {', '.join(PERFILES_VALIDOS)}"
        )
    return limpio


def guardrails_del_perfil(rules: dict[str, Any] | None) -> tuple[str, ...]:
    """IDs de guardrails por defecto que el perfil activa a nivel de proyecto."""
    try:
        perfil = perfil_activo(rules)
    except ValueError:
        return ()
    if not perfil:
        return ()
    return tuple(PERFILES[perfil].get("guardrails_default") or ())


def sugerir_perfil(root: Path) -> tuple[str | None, list[str]]:
    """Sugiere perfil segun los stacks ya detectados en el proyecto."""
    import stack
    detectados = stack.detectar_todos_los_destinos(root)
    stacks_encontrados = [d["stack"] for d in detectados if d.get("stack") != "generico"]
    tiene_srv = any(s in _SERVERLESS_CORE for s in stacks_encontrados)
    tiene_ms = any(s in _MICROSERVICES_CORE for s in stacks_encontrados)
    if tiene_srv and tiene_ms:
        return "hibrida", stacks_encontrados
    if tiene_srv:
        return "serverless", stacks_encontrados
    if tiene_ms:
        return "microservices", stacks_encontrados
    return None, stacks_encontrados


def validar_stacks_contra_perfil(root: Path, perfil: str | None) -> list[dict[str, str]]:
    """Lista los repos del proyecto cuyo stack choca con `perfil`."""
    if not perfil or perfil not in PERFILES:
        return []
    incompatibles = set(PERFILES[perfil]["stacks_incompatibles"])
    if not incompatibles:
        return []
    import stack
    hallazgos: list[dict[str, str]] = []
    for d in stack.detectar_todos_los_destinos(root):
        sid = d.get("stack")
        if sid in incompatibles:
            ruta = Path(d["path"])
            hallazgos.append({
                "path": str(ruta),
                "name": ruta.name,
                "stack": str(sid),
                "motivo": (
                    f"{ruta.name} usa `{sid}`, fuera del perfil `{perfil}` "
                    "(si es intencional, cambia el perfil a `hibrida` con confirmacion del usuario)"
                ),
            })
    return hallazgos


def stack_incompatible_con_perfil(stack_id: str, perfil: str | None) -> bool:
    if not perfil or perfil not in PERFILES:
        return False
    return stack_id in PERFILES[perfil]["stacks_incompatibles"]


def contenido_regla(perfil: str, proyecto: str = "") -> str:
    cfg = PERFILES[perfil]
    permitidos = ", ".join(f"`{s}`" for s in (*cfg["stacks_principales"], *cfg["stacks_compatibles"]))
    incompatibles = (
        ", ".join(f"`{s}`" for s in cfg["stacks_incompatibles"])
        if cfg["stacks_incompatibles"]
        else "ninguno (declarar frontera en el SDD)"
    )
    nombre_proj = f" ({proyecto})" if proyecto else ""
    lineas = [
        "---",
        f'description: "Estandar arquitectonico del proyecto{nombre_proj}: {perfil}"',
        "trigger: always_on",
        "---",
        f"<!-- {MARCA} -->",
        "",
        f"# Estandar Arquitectonico del Proyecto{nombre_proj}: `{perfil}`",
        "",
        f"> **Perfil activo:** `{perfil}` — {cfg['titulo']}  ",
        f"> **Resumen:** {cfg['resumen']}",
        "",
        "## Reglas Obligatorias (Multi-LLM: Claude Code, Codex, Gemini/AGY, Hermes, Grok, Kimi)",
        "",
    ]
    for d in cfg["directrices"]:
        lineas.append(f"- {d}")
    lineas += [
        "",
        "## Catalogo de Stacks del Proyecto",
        "",
        f"- **Stacks permitidos:** {permitidos}",
        f"- **Stacks fuera del estandar:** {incompatibles}",
        "",
        "## Como crear un nuevo servicio siguiendo el estandar",
        "",
        "```bash",
        'eval "$(python3 <skill>/scripts/entorno.py --shell)"',
        '"$PY" "$H/stack.py" crear-servicio --nombre <nombre-servicio> --lenguaje <go|fn|ts|bff|dotnet|java|rust|python|angular|nextjs|infra>',
        "```",
        "",
        "Nunca cambies `rules.arquitectura_proyecto` sin el SI explicito del usuario (`stack.py perfil --tipo <perfil> --yes`).",
        "",
    ]
    return "\n".join(lineas)


def sincronizar_regla_multi_llm(
    destino: Path,
    perfil: str,
    proyecto: str = "",
    *,
    dry_run: bool = False,
) -> list[str]:
    """Escribe `arquitectura-estandar.md` en `.claude/rules/`, `.agents/rules/` y `.gemini/rules/`."""
    if perfil not in PERFILES:
        raise ValueError(f"perfil invalido: {perfil!r}")
    destino = Path(destino).resolve()
    datos = contenido_regla(perfil, proyecto).encode("utf-8")
    escritos: list[str] = []
    for carpeta in CARPETAS_REGLAS:
        ruta = destino / carpeta / "rules" / REGLA_ARCHIVO
        if ruta.is_symlink():
            continue
        if ruta.is_file():
            actual = ruta.read_bytes()
            if actual == datos:
                continue
            if MARCA.encode("utf-8") not in actual[:400]:
                # Respeta una regla homonima escrita manualmente por el usuario.
                continue
        if not dry_run:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_bytes(datos)
        escritos.append(f"{carpeta}/rules/{REGLA_ARCHIVO}")
    return escritos


def fijar_perfil(
    p: dict[str, Any],
    data: dict[str, Any],
    perfil: str,
    *,
    por: str = "",
    yes: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Guarda `rules.arquitectura_proyecto` en el backlog y sincroniza reglas multi-LLM."""
    from comun import bitacora, save_backlog
    limpio = (perfil or "").strip().lower()
    if limpio not in PERFILES_VALIDOS:
        raise ValueError(f"perfil invalido ({perfil!r}); usa {', '.join(PERFILES_VALIDOS)}")
    if not yes:
        raise PermissionError(
            "elegir o cambiar la arquitectura del proyecto es decision del USUARIO. "
            "Preguntale en un formulario (microservices, serverless o hibrida) y, con su SI, "
            f"repite con: stack.py perfil --tipo {limpio} --yes"
        )
    previo = data.get("rules", {}).get(CLAVE_REGLA)
    proyecto = str(data.get("project") or p["root"].name)
    if not dry_run:
        data.setdefault("rules", {})[CLAVE_REGLA] = limpio
        save_backlog(p, data)
        quien = f" por {por}" if por else ""
        cambio = f" (antes {previo})" if previo and previo != limpio else ""
        bitacora(p, f"perfil de arquitectura fijado: {limpio}{cambio}{quien}")
    escritos = sincronizar_regla_multi_llm(p["root"], limpio, proyecto, dry_run=dry_run)
    incompatibles = validar_stacks_contra_perfil(p["root"], limpio)
    return {
        "ok": True,
        "perfil": limpio,
        "previo": previo,
        "reglas_escritas": escritos,
        "incompatibles": incompatibles,
        "dry_run": dry_run,
    }


def _herramienta_formulario() -> str:
    try:
        import entorno
        host = entorno.host_agente()
    except Exception:
        host = ""
    return {
        "gemini": "ask_question (AGY) o formulario Markdown (Gemini CLI)",
        "claude": "AskUserQuestion",
        "hermes": "clarify",
    }.get(host, "formulario estructurado con opciones")


def lineas_estado(root: Path, data: dict[str, Any]) -> list[str]:
    """Resumen compacto para `estado.py`."""
    try:
        perfil = perfil_activo(data.get("rules"))
    except ValueError as exc:
        return [f"perfil arquitectura: [!!] {exc}"]
    if not perfil:
        sug, encontrados = sugerir_perfil(root)
        pista = (
            f" (detectado: {', '.join(dict.fromkeys(encontrados))} -> sugiere `{sug}`)"
            if sug else ""
        )
        return [
            f"perfil arquitectura: sin definir{pista}. "
            f"Pregunta al usuario la primera vez en {_herramienta_formulario()} "
            "(microservices | serverless | hibrida) y registra con: "
            "stack.py perfil --tipo <elegido> --yes"
        ]
    L = [f"perfil arquitectura: {perfil} ({PERFILES[perfil]['titulo']})"]
    for h in validar_stacks_contra_perfil(root, perfil):
        L.append(f"[!] perfil {perfil}: {h['motivo']}")
    return L


def lineas_contexto(root: Path, data: dict[str, Any], *, rol: str = "brief") -> list[str]:
    """Bloque normativo del perfil para PRD/SDD, brief del Leader/Implementer y Revisor."""
    try:
        perfil = perfil_activo(data.get("rules"))
    except ValueError as exc:
        return [f"[!!] {exc}"]
    if not perfil:
        sug, _ = sugerir_perfil(root)
        sug_txt = f" (sugerencia por repos actuales: `{sug}`)" if sug else ""
        return [
            "",
            "--- PERFIL DE ARQUITECTURA DEL PROYECTO: SIN DEFINIR ---",
            f"  [i] Antes de disenar nuevos servicios o cerrar el SDD{sug_txt}, pregunta al usuario UNA VEZ",
            f"      en {_herramienta_formulario()} si el proyecto sigue estandar `microservices`, `serverless` o `hibrida`",
            "      y registralo con: stack.py perfil --tipo <microservices|serverless|hibrida> --yes",
        ]
    cfg = PERFILES[perfil]
    L = [
        "",
        f"--- ESTANDAR ARQUITECTONICO DEL PROYECTO: {perfil.upper()} ---",
        f"  tipo: {cfg['titulo']}",
        f"  stacks principales: {', '.join(cfg['stacks_principales'])}",
    ]
    if cfg["stacks_incompatibles"]:
        L.append(f"  stacks fuera del estandar: {', '.join(cfg['stacks_incompatibles'])}")
    for d in cfg["directrices"]:
        L.append(f"  - {d}")
    if rol in ("prd", "sdd", "brief"):
        L.append("  nuevo servicio segun estandar: stack.py crear-servicio --nombre <n> --lenguaje <go|fn|ts|bff|...>")
    for h in validar_stacks_contra_perfil(root, perfil):
        L.append(f"  [!] INCOMPATIBLE CON PERFIL `{perfil}`: {h['motivo']}")
    return L


def _plantillas_locales() -> dict[str, Path]:
    """Mapa opcional `<stack-id> -> Path` desde `HARNESS_PLANTILLAS` o `~/.harness-flow/plantillas.json`."""
    ruta = Path(os.environ.get("HARNESS_PLANTILLAS") or (Path.home() / ".harness-flow" / "plantillas.json"))
    if not ruta.is_file():
        return {}
    try:
        crudo = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(crudo, dict):
        return {}
    out: dict[str, Path] = {}
    for k, v in crudo.items():
        if isinstance(k, str) and isinstance(v, str):
            p = Path(v).expanduser()
            if p.is_dir():
                out[k] = p.resolve()
    return out


def _copiar_plantilla_limpia(origen: Path, destino: Path) -> int:
    """Copia un repo plantilla excluyendo .git, artefactos de build y archivos de entorno."""
    copiados = 0

    def ignorar(_dir: str, nombres: list[str]) -> set[str]:
        omitir = set()
        for n in nombres:
            if n in _IGNORAR_PLANTILLA or n.endswith(".tfstate") or n.endswith(".tfstate.backup"):
                omitir.add(n)
        return omitir

    shutil.copytree(origen, destino, ignore=ignorar, symlinks=False)
    for f in destino.rglob("*"):
        if f.is_file():
            copiados += 1
    return copiados


def _registrar_en_grafos(p: dict[str, Any], nombre: str, destino: Path) -> bool:
    """Agrega `destino` a `harness/grafos.json` si no estaba ya cubierto."""
    from comun import escribir_atomico
    grafos_p = p["grafos"]
    if grafos_p.exists():
        try:
            cfg = json.loads(grafos_p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
    else:
        cfg = {"max_horas": 12, "raices": [{"nombre": p["root"].name, "path": "."}],
               "combinado": "graphify-out/merged-graph.json"}
    raices = cfg.setdefault("raices", [])
    destino_res = destino.resolve()
    for r in raices:
        ruta_r = Path(str(r.get("path") or ""))
        if not ruta_r.is_absolute():
            ruta_r = (p["root"] / ruta_r).resolve()
        else:
            ruta_r = ruta_r.resolve()
        if ruta_r == destino_res:
            return False
    try:
        rel = destino_res.relative_to(p["root"].resolve()).as_posix()
    except ValueError:
        rel = str(destino_res)
    raices.append({"nombre": nombre, "path": rel})
    escribir_atomico(grafos_p, json.dumps(cfg, ensure_ascii=False, indent=2) + "\n")
    return True


def crear_servicio(
    p: dict[str, Any],
    data: dict[str, Any],
    nombre: str,
    *,
    stack_id: str | None = None,
    lenguaje: str | None = None,
    destino_base: Path | None = None,
    forzar_perfil: bool = False,
    yes: bool = False,
    registrar_grafo: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Crea un servicio/repo nuevo alineado al perfil arquitectonico del proyecto.

    Si existe plantilla local en `~/.harness-flow/plantillas.json` (o `HARNESS_PLANTILLAS`),
    copia su arbol limpio; si no, aplica el scaffolding canonico de `stack.py`. En ambos
    casos ejecuta `normalizar_repositorio` y sincroniza `arquitectura-estandar.md` para
    Claude Code, Codex y Gemini/AGY.
    """
    import stack
    limpio = (nombre or "").strip()
    if not _NOMBRE_SERVICIO_RE.fullmatch(limpio):
        raise ValueError(
            f"nombre de servicio invalido ({nombre!r}): usa solo letras, digitos, '.', '_' o '-' sin rutas"
        )
    perfil = perfil_activo(data.get("rules"))

    elegido = stack_id
    if not elegido:
        if not perfil:
            raise ValueError(
                "el proyecto aun no tiene perfil de arquitectura definido. Eligelo primero con "
                "`stack.py perfil --tipo microservices|serverless|hibrida --yes` o indica `--stack <id>`."
            )
        lang_key = (lenguaje or "").strip().lower()
        mapa = PERFILES[perfil]["por_lenguaje"]
        if not lang_key:
            if perfil == "serverless":
                elegido = "fn-golang"
            else:
                opciones = ", ".join(sorted(mapa))
                raise ValueError(
                    f"en perfil `{perfil}`, indica `--lenguaje <{opciones}>` o `--stack <id>`."
                )
        else:
            if lang_key not in mapa:
                raise ValueError(
                    f"lenguaje {lenguaje!r} no mapeado en perfil `{perfil}`. "
                    f"Opciones: {', '.join(sorted(mapa))} (o pasa `--stack <id>`)."
                )
            elegido = mapa[lang_key]

    # Valida que el stack exista en el catalogo
    stack.cargar_manifest(elegido)

    if perfil and stack_incompatible_con_perfil(elegido, perfil):
        if not (forzar_perfil and yes):
            raise PermissionError(
                f"el stack `{elegido}` es incompatible con el perfil `{perfil}` del proyecto. "
                f"Stacks recomendados: {', '.join(PERFILES[perfil]['stacks_principales'])}. "
                "Si el usuario autoriza la excepcion, repite con `--forzar-perfil --yes` "
                "(o cambia el perfil a `hibrida`)."
            )

    base = Path(destino_base).expanduser().resolve() if destino_base else p["root"].resolve()
    destino = (base / limpio).resolve()
    if destino.exists() and any(destino.iterdir()):
        raise FileExistsError(f"el directorio destino ya existe y no esta vacio: {destino}")

    plantillas = _plantillas_locales()
    plantilla_dir = plantillas.get(elegido)
    origen_tipo = "plantilla_local" if plantilla_dir else "scaffold"

    archivos_copiados = 0
    creados_scaffold: list[str] = []
    norm_actions: list[str] = []
    reglas_perfil: list[str] = []
    grafo_registrado = False

    if not dry_run:
        if plantilla_dir:
            archivos_copiados = _copiar_plantilla_limpia(plantilla_dir, destino)
        else:
            destino.mkdir(parents=True, exist_ok=True)
            creados_scaffold = stack.ejecutar_scaffolding(destino, elegido)
        norm = stack.normalizar_repositorio(destino, elegido, dry_run=False, rules=data.get("rules"))
        norm_actions = list(norm.get("actions", []))
        if perfil:
            proyecto = str(data.get("project") or p["root"].name)
            reglas_perfil = sincronizar_regla_multi_llm(destino, perfil, proyecto, dry_run=False)
        if registrar_grafo:
            grafo_registrado = _registrar_en_grafos(p, limpio, destino)
        from comun import bitacora
        bitacora(p, f"servicio creado: {limpio} ({elegido}, origen={origen_tipo}, perfil={perfil or 'sin-perfil'})")

    return {
        "ok": True,
        "nombre": limpio,
        "stack": elegido,
        "perfil": perfil,
        "destino": str(destino),
        "origen": origen_tipo,
        "archivos_copiados": archivos_copiados,
        "creados_scaffold": creados_scaffold,
        "acciones_normalizacion": norm_actions,
        "reglas_perfil": reglas_perfil,
        "grafo_registrado": grafo_registrado,
        "dry_run": dry_run,
    }
