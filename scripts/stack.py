#!/usr/bin/env python3
"""Gestor de Stacks Tecnologicos de CALPIL en Harness Flow.

Soporta:
- Deteccion automatica de stack por manifest (assets/stacks/<id>/manifest.json).
- Verificacion de cumplimiento normativo (Rules, Skills, Arquitectura, Testing).
- Normalizacion automatica multi-LLM (Claude Code, Codex, Gemini/AGY, Hermes, Grok, Kimi).
- Refactorizacion guiada de arquitectura (scaffolding y plan expand-contract).
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import copias  # noqa: E402

# Directorio base de stacks en harness-flow
# Bajo assets/ a proposito: Hermes recorre la skill entera y registra como skill
# propia cada SKILL.md que encuentra, salvo en references/, templates/, assets/ y
# scripts/. En la raiz, las plantillas de cada stack entraban a su indice.
STACKS_DIR = Path(__file__).resolve().parent.parent / "assets" / "stacks"
_STACK_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def _dir_stack(stack_id: str | None) -> Path | None:
    """Devuelve el directorio del stack bajo STACKS_DIR si el id es valido y contenido."""
    if not isinstance(stack_id, str) or not _STACK_ID_RE.fullmatch(stack_id):
        return None
    base = STACKS_DIR.resolve()
    cand = (STACKS_DIR / stack_id).resolve()
    if cand == base or not cand.is_relative_to(base):
        return None
    return cand


def cargar_manifest(stack_id: str) -> dict[str, Any]:
    stack_dir = _dir_stack(stack_id)
    if stack_dir is None:
        raise SystemExit(f"[!!] Stack '{stack_id}' invalido o fuera de {STACKS_DIR}")
    manifest_path = stack_dir / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"[!!] Stack '{stack_id}' no encontrado en {STACKS_DIR}")
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise SystemExit(f"[!!] Error leyendo manifest de stack '{stack_id}': {exc}")


def listar_stacks_disponibles() -> list[dict[str, Any]]:
    stacks = []
    if not STACKS_DIR.exists():
        return stacks
    for sub in STACKS_DIR.iterdir():
        if sub.is_dir() and (sub / "manifest.json").exists():
            try:
                data = json.loads((sub / "manifest.json").read_text(encoding="utf-8"))
                stacks.append(data)
            except Exception:
                pass
    return stacks


# ---------------------------------------------------------------------------
# 1. Detección de Stack
# ---------------------------------------------------------------------------

def _modulo_go_que_calza(repo: Path, patrones: list[str]) -> str | None:
    """El ultimo tramo del modulo de go.mod si calza con algun patron (`pkg-*-core`), o None."""
    if not patrones:
        return None
    try:
        texto = (repo / "go.mod").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    m = re.search(r"^module\s+(\S+)", texto, re.M)
    if not m:
        return None
    nombre = m.group(1).rstrip("/").split("/")[-1]
    nombre = nombre[:-4] if nombre.endswith(".git") else nombre
    return nombre if any(fnmatch.fnmatchcase(nombre, pat) for pat in patrones) else None


def evaluar_stack_manifest(manifest: dict[str, Any], repo: Path) -> tuple[int, list[str]]:
    """Evalúa un manifest de stack contra un repositorio devolviendo (confianza, indicadores)."""
    detection = manifest.get("detection", {})
    if not detection:
        return 0, []

    score = 0
    indicators: list[str] = []

    # 1. Anti-indicadores: descalifican inmediatamente
    for anti in detection.get("anti_indicators", []):
        if (repo / anti).exists() or list(repo.glob(anti)):
            return 0, []

    # 1b. Requires any: la senal propia del stack. `build.gradle.kts` lo tiene
    #     cualquier proyecto Gradle; sin un AndroidManifest.xml no es Android.
    requeridos = detection.get("requires_any", [])
    if requeridos and not any((repo / r).exists() or next(repo.glob(r), None) is not None
                              for r in requeridos):
        return 0, []

    # 2. Files any: al menos uno debe existir si se declaran
    files_any = detection.get("files_any", [])
    if files_any:
        matched_any = False
        for f in files_any:
            if (repo / f).exists() or list(repo.glob(f)):
                matched_any = True
                indicators.append(f)
                score += 25
                break
        if not matched_any:
            return 0, []

    # 2b. Identidad por el modulo que declara go.mod (`detection.module_any`). Que stack ES un repo
    #     no depende de que ya cumpla su layout: un core compartido `pkg-<dominio>-core` que todavia
    #     no tiene contracts/ ni platform/ es un core sin normalizar, no un servicio hexagonal. Se lee
    #     del modulo y no del nombre de la carpeta, que en un worktree es otro.
    modulo = _modulo_go_que_calza(repo, detection.get("module_any", []))
    if modulo:
        indicators.append(f"go.mod declara el modulo {modulo}")
        score += 30

    # 3. Files all: todos deben existir si se declaran, salvo que el modulo ya diga que stack es
    files_all = detection.get("files_all", [])
    if files_all:
        for f in files_all:
            if not ((repo / f).exists() or list(repo.glob(f))):
                if modulo:
                    continue                       # falta el layout de la norma: lo mide arquitectura, no la deteccion
                return 0, []
            indicators.append(f)
            score += 20

    # 4. Extensiones: al menos un archivo con la extensión (sin recorrer node_modules/.git/etc.)
    extensions = detection.get("extensions", [])
    if extensions:
        has_ext = False
        for ext in extensions:
            pattern = f"*{ext}" if ext.startswith(".") else f"*.{ext}"
            if _existe_archivo_por_patron(repo, pattern):
                has_ext = True
                indicators.append(f"archivos {ext}")
                score += 15
                break
        if not has_ext and not files_any:
            return 0, []

    # 5. Dependencias de package.json
    package_deps = detection.get("package_deps", [])
    pkg_json = repo / "package.json"
    if package_deps and pkg_json.exists():
        try:
            pkg_data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            all_deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}
            for dep in package_deps:
                if dep in all_deps:
                    score += 15
                    indicators.append(f"dep:{dep}")
        except Exception:
            pass

    # 6. Content matches: búsqueda de palabras clave en archivos de manifiesto
    content_matches = detection.get("content_matches", {})
    for filename, patterns in content_matches.items():
        target_file = repo / filename
        if target_file.exists():
            try:
                content = target_file.read_text(encoding="utf-8", errors="ignore")
                for pat in patterns:
                    if pat in content:
                        score += 15
                        indicators.append(f"{filename} contiene '{pat}'")
            except Exception:
                pass

    # 7. Strong indicators: carpetas o patrones estructurales clave
    strong_indicators = detection.get("strong_indicators", [])
    for strong in strong_indicators:
        if (repo / strong).exists() or list(repo.glob(strong)):
            score += 15
            indicators.append(strong)

    confidence = min(100, score)
    return confidence, indicators


CONTRATO_AGENTS = "# AGENTS.md — Contrato Operativo y Normativo ("
_STACK_DEL_CONTRATO = re.compile(r"^> \*\*Stack Tecnológico:\*\* `([A-Za-z0-9_-]+)`", re.MULTILINE)


def stack_declarado(repo: Path) -> str | None:
    """El stack que declara el AGENTS.md que el arnes genero para el repo, o None.

    Es la norma que el repo ya lleva, versionada con el: manda sobre la heuristica. Sin
    esto, la raiz de un proyecto multi-repo (una solucion local que agrupa los repos, y el
    codigo solo en ellos) se detectaba como `dotnet-hexagonal` en cada arranque, y
    `estado.py` le reinstalaba esa norma aunque el usuario le hubiera puesto otra. El
    stack se cambia con `normalizar --stack <id> --reemplazar`, que reescribe el contrato.
    Un AGENTS.md que no genero el arnes no declara nada.
    """
    try:
        texto = (repo / "AGENTS.md").read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    if not texto.startswith(CONTRATO_AGENTS):
        return None
    hallado = _STACK_DEL_CONTRATO.search(texto)
    return hallado.group(1) if hallado else None


def detectar_stack_directorio(repo: Path) -> dict[str, Any]:
    """Detecta dinámicamente el stack tecnológico predominante usando los manifests de assets/stacks/.

    Un repo cuyo AGENTS.md del arnes declara un stack conocido tiene ese stack (`stack_declarado`).
    """
    repo = repo.resolve()
    manifests = listar_stacks_disponibles()

    declarado = stack_declarado(repo)
    manifest_declarado = next((m for m in manifests if m.get("id") == declarado), None)
    if manifest_declarado is not None:
        elegido = {
            "stack": declarado,
            "name": manifest_declarado.get("name", declarado),
            "confidence": 100,
            "indicators": [f"AGENTS.md declara `{declarado}`"],
            "path": str(repo),
        }
        return {**elegido, "candidates": [dict(elegido)]}

    candidatos = _candidatos_heuristicos(repo, manifests)
    if not candidatos:
        return {
            "stack": "generico",
            "name": "Generico / Sin Stack CALPIL identificado",
            "confidence": 0,
            "indicators": [],
            "path": str(repo),
            "candidates": [],
        }
    # Una copia: el ganador dentro de su propia lista de candidatos hacia caer `detectar --json`.
    return {**candidatos[0], "candidates": candidatos}


def _candidatos_heuristicos(repo: Path, manifests: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Stacks que califican por los archivos del repo, el mejor primero; ignora el AGENTS.md."""
    candidatos = []
    for man in manifests:
        conf, ind = evaluar_stack_manifest(man, repo)
        if conf >= 25:
            candidatos.append({
                "stack": man.get("id"),
                "name": man.get("name", man.get("id")),
                "confidence": conf,
                "indicators": ind,
                "path": str(repo),
            })
    if not candidatos:
        return []

    # Un stack mas especifico de la misma familia declara a cual desplaza
    # (`detection.supersedes`): si ambos califican, gana el especifico. Sin esto
    # decidia el puntaje, y un stack general suma puntos en cualquier repo de su lenguaje.
    califican = {c["stack"] for c in candidatos}
    desplazados = {s for man in manifests if man.get("id") in califican
                   for s in man.get("detection", {}).get("supersedes", [])}
    candidatos = [c for c in candidatos if c["stack"] not in desplazados] or candidatos

    # Confianza descendente; un empate lo decide el id, no el orden del disco.
    candidatos.sort(key=lambda x: (-x["confidence"], str(x["stack"])))
    return candidatos


def stack_desplazado(repo: Path) -> dict[str, Any] | None:
    """{declarado, sugerido, huerfanas} si el contrato declara un stack que otro mas especifico desplaza.

    El AGENTS.md que genero el arnes manda sobre la heuristica (`stack_declarado`). Un
    repo normalizado antes de que existiera el stack especifico (`nestjs-layered`,
    `nestjs-bff`, `fn-golang`...) quedo con el general en su contrato, y seguia para
    siempre con las reglas, las skills y el verificador del general. Solo se sugiere
    el stack que declara `supersedes` del declarado: cualquier otra diferencia puede
    ser una eleccion del usuario. `huerfanas`: skills del declarado que el sugerido no
    trae y que quedarian instaladas tras el cambio.
    """
    repo = repo.resolve()
    declarado = stack_declarado(repo)
    if not declarado:
        return None
    manifests = listar_stacks_disponibles()
    # Solo se evaluan los que desplazan al declarado: la deteccion completa recorre el
    # repo con globs recursivos y esto corre por repo en cada arranque de sesion.
    especificos = [m for m in manifests if declarado in m.get("detection", {}).get("supersedes", [])]
    if not especificos:
        return None
    candidatos = _candidatos_heuristicos(repo, especificos)
    if not candidatos:
        return None
    sugerido = candidatos[0]["stack"]
    man = next(m for m in especificos if m.get("id") == sugerido)
    viejas = next((m for m in manifests if m.get("id") == declarado), {}).get("normative", {}).get("skills", [])
    nuevas = set(man.get("normative", {}).get("skills", []))
    return {"declarado": declarado, "sugerido": sugerido, "huerfanas": sorted(set(viejas) - nuevas)}


def aviso_stack_desplazado(repo: Path, info: dict[str, Any]) -> str:
    """La linea que dice que el repo calza con un stack mas especifico y como adoptarlo."""
    texto = (f"el AGENTS.md declara `{info['declarado']}`, pero el codigo calza con `{info['sugerido']}`, "
             f"mas especifico (lo desplaza). Si el usuario lo adopta: stack.py normalizar --repo "
             f"{shlex.quote(str(repo))} --stack {info['sugerido']} y commit")
    if info.get("huerfanas"):
        texto += (f"; quedan instaladas skills de {info['declarado']} que {info['sugerido']} no trae "
                  f"({', '.join(info['huerfanas'])}): borralas de .claude/, .agents/ y .gemini/skills")
    return texto


def familia_de(stack_id: str) -> set[str]:
    """Stacks que compiten por el mismo tipo de repo: los que une `detection.supersedes`.

    `dotnet-layered` y `dotnet-mvc` desplazan a `dotnet-hexagonal`: los tres son
    una familia. Dentro de un repo de esa familia, la carpeta de un proyecto
    (`Acme.Api/`) mirada sola puede calificar para otro de los tres; es el mismo
    codigo del mismo repo, y lo gobierna la norma del repo.
    """
    enlaces: dict[str, set[str]] = {}
    for man in listar_stacks_disponibles():
        for otro in man.get("detection", {}).get("supersedes", []):
            enlaces.setdefault(str(man.get("id")), set()).add(otro)
            enlaces.setdefault(otro, set()).add(str(man.get("id")))
    familia, pendientes = {stack_id}, [stack_id]
    while pendientes:
        for otro in enlaces.get(pendientes.pop(), ()):
            if otro not in familia:
                familia.add(otro)
                pendientes.append(otro)
    return familia


def detectar_todos_los_destinos(root: Path) -> list[dict[str, Any]]:
    """Todos los repos del proyecto con su stack: es la lista que se normaliza y se mide.

    Entran la raiz del arnes, las raices de harness/grafos.json y lo que cuelga de
    cada una:

    - De una carpeta sin stack (agrupa repos: `ms-*`, `frontend/` + `backend/`),
      sus repos; si ninguno tiene stack, los del nivel siguiente (`apps/web`).
    - De un repo con stack, las carpetas con OTRO stack que son parte del mismo
      repo (`api/` Go dentro de un front). Una carpeta del mismo stack, o de su
      familia (`familia_de`: el proyecto `Acme.Api/` de una solucion .NET), es
      parte del repo, no otro repo. Un clon propio dentro de la raiz (un servicio
      enlazado) es OTRO repo: no entra solo, lo lista `repos_sin_declarar`.

    Antes la raiz se perdia si no estaba declarada o si una subcarpeta cualquiera
    traia un `package.json`, y un repo con stack nunca se miraba por dentro: ese
    codigo quedaba sin reglas, sin skills y sin medir.
    """
    root = root.resolve()
    resultados: list[dict[str, Any]] = []
    vistas: set[Path] = set()

    def agregar(res: dict[str, Any]) -> None:
        ruta = Path(res["path"])
        if ruta not in vistas:
            vistas.add(ruta)
            resultados.append(res)

    def recorrer(carpeta: Path) -> None:
        res = detectar_stack_directorio(carpeta)
        subrepos = [detectar_stack_directorio(s) for s in _subrepos(carpeta)]
        if res["stack"] != "generico":
            agregar(res)
            propios = familia_de(res["stack"])
            for sub in subrepos:
                if (sub["stack"] != "generico" and sub["stack"] not in propios
                        and not _es_clon_propio(Path(sub["path"]))):
                    agregar(sub)
            return
        if not subrepos:
            agregar(res)
        for sub in subrepos:
            agregar(sub)
        if not any(s["stack"] != "generico" for s in subrepos):
            for intermedia in _carpetas(carpeta):
                for sub in _subrepos(intermedia):
                    det = detectar_stack_directorio(sub)
                    if det["stack"] != "generico":
                        agregar(det)

    recorrer(root)
    for declarada in _raices_declaradas(root):
        if declarada != root:
            recorrer(declarada)
    return resultados


def repos_sin_declarar(root: Path) -> list[dict[str, Any]]:
    """Clones con stack normativo dentro de un repo del proyecto que nadie declaro.

    Un servicio enlazado o clonado dentro de la raiz (`auth-zitadel` dentro del
    front) es codigo del proyecto, pero es otro repo: el arnes no escribe en el
    ni lo mide sin que el usuario lo declare en harness/grafos.json. Lo que si
    hace es decirlo, para que no quede sin norma en silencio.

    Un stack de workspace declara en `detection.carpetas_de_repos` donde viven sus
    repos (`services` en `architecture-serverless`): los clones de esa carpeta
    (`services/pkg-*-core`, `services/*fn-*`) estan un nivel mas abajo y antes no
    se listaban. En un monorepo esas carpetas no son clones y no se listan.
    """
    destinos = detectar_todos_los_destinos(root)
    gobernados = {Path(d["path"]) for d in destinos}
    stack_de = {Path(d["path"]): d["stack"] for d in destinos}
    manifests = {m.get("id"): m for m in listar_stacks_disponibles()}
    hallados: list[dict[str, Any]] = []
    for d in sorted(gobernados):
        if not d.is_dir():
            continue
        carpetas = manifests.get(stack_de.get(d), {}).get("detection", {}).get("carpetas_de_repos", [])
        candidatos = list(_subrepos(d))
        for rel in carpetas if isinstance(carpetas, list) else []:
            if isinstance(rel, str) and (d / rel).is_dir():
                candidatos += [s for s in _subrepos(d / rel) if s not in candidatos]
        for sub in candidatos:
            if not _es_clon_propio(sub) or sub.resolve() in gobernados:
                continue
            det = detectar_stack_directorio(sub)
            if det["stack"] != "generico" and all(det["path"] != h["path"] for h in hallados):
                hallados.append(det)
    return hallados


_CARPETAS_AJENAS = frozenset(("node_modules", "vendor", "dist", "build", "target", "bin", "obj",
                              "coverage", "tmp", "venv", ".venv", "__pycache__", ".git", ".next",
                              ".gradle", ".build"))


def _existe_archivo_por_patron(repo: Path, pattern: str) -> bool:
    """True si existe al menos un archivo que cumpla `pattern`, omitiendo dependencias/build."""
    for _, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in _CARPETAS_AJENAS and not d.startswith(".")]
        for fname in files:
            if fnmatch.fnmatch(fname, pattern):
                return True
    return False


def _carpetas(carpeta: Path) -> list[Path]:
    """Subdirectorios inmediatos donde puede vivir codigo del proyecto."""
    try:
        hijos = sorted(carpeta.iterdir())
    except OSError:
        return []
    return [h for h in hijos if h.is_dir() and h.name not in _CARPETAS_AJENAS
            and not h.name.startswith((".", "harness", "docs", "graphify"))]


def _es_clon_propio(carpeta: Path) -> bool:
    """Un repo git propio o un submodulo; no un worktree de otro repo."""
    marca = carpeta / ".git"
    if marca.is_dir():
        return True
    if marca.is_file():
        try:
            return "/worktrees/" not in marca.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return False
    return False


def _marcas_de_repo() -> list[str]:
    """Archivos que delatan un repo: `.git` y los `files_any` de TODOS los stacks.

    Antes era una lista fija (go.mod, angular.json, package.json): un servicio
    Rust, .NET o Python dentro de una carpeta de microservicios no se veia.
    """
    marcas = {".git", "package.json"}
    for manifest in listar_stacks_disponibles():
        marcas.update(x for x in manifest.get("detection", {}).get("files_any", []) if isinstance(x, str))
    return sorted(marcas)


def _subrepos(carpeta: Path) -> list[Path]:
    """Subdirectorios inmediatos que son un repo o traen marcadores de algun stack."""
    marcas = _marcas_de_repo()

    def es_repo(item: Path) -> bool:
        return any(next(item.glob(m), None) is not None if "*" in m else (item / m).exists()
                   for m in marcas)

    return [item for item in _carpetas(carpeta) if es_repo(item)]


def _raices_declaradas(root: Path) -> list[Path]:
    """Raices de harness/grafos.json que existen en disco.

    El formato es el de `comun.grafos_config`: objetos `{"nombre", "path"}`, con
    `path` relativo a la raiz, absoluto o con `~`. Se aceptan tambien strings.
    Leerlas como strings rompia con TypeError, que se tragaba: el diagnostico
    caia a los subdirectorios de la raiz y nunca veia los microservicios.
    """
    from comun import ruta_arnes
    grafos_file = ruta_arnes(root, "grafos.json")
    if not grafos_file.is_file():
        return []
    try:
        data = json.loads(grafos_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    entradas = data.get("raices") if isinstance(data, dict) else None
    raices: list[Path] = []
    for entrada in entradas if isinstance(entradas, list) else []:
        valor = entrada.get("path") if isinstance(entrada, dict) else entrada
        if not isinstance(valor, str) or not valor:
            continue
        ruta = Path(valor).expanduser()
        ruta = (ruta if ruta.is_absolute() else root / ruta).resolve()
        if ruta.is_dir() and ruta not in raices:
            raices.append(ruta)
    return raices


# ---------------------------------------------------------------------------
# 2. Verificación Normativa
# ---------------------------------------------------------------------------

REGLA_SKILLS_EXCLUIDAS = "stack_skills_excluidas"


def skills_excluidas(rules: dict | None, stack_id: str) -> set[str]:
    """Skills del stack que el proyecto retiro a proposito.

    `rules.stack_skills_excluidas` en harness/feature_list.json:
    `{"<stack-id>": ["<skill>", ...]}`. Sin esto, la normalizacion reinstalaba en
    cada arranque de sesion las skills que el usuario habia quitado porque no
    aplican al proyecto. Un valor que no se entiende no apaga la regla: falla.
    """
    valor = (rules or {}).get(REGLA_SKILLS_EXCLUIDAS)
    if valor is None:
        return set()
    forma = f'rules.{REGLA_SKILLS_EXCLUIDAS} debe ser {{"<stack-id>": ["<skill>", ...]}}'
    if not isinstance(valor, dict):
        raise ValueError(f"{forma}; se encontro {type(valor).__name__}")
    for clave, lista in valor.items():
        if not isinstance(lista, list) or not all(isinstance(x, str) and x for x in lista):
            raise ValueError(f"{forma}; la entrada '{clave}' no es una lista de nombres")
    return set(valor.get(stack_id, []))


def rules_del_proyecto(*inicios: Path) -> dict:
    """`rules` del primer harness/feature_list.json que contenga a alguno de los inicios."""
    for inicio in inicios:
        inicio = inicio.resolve()
        for carpeta in (inicio, *inicio.parents):
            from comun import es_raiz_arnes, load_backlog, paths
            if not es_raiz_arnes(carpeta):
                continue
            backlog = carpeta / "harness" / "feature_list.json"
            try:
                if backlog.is_file():
                    data = json.loads(backlog.read_text(encoding="utf-8"))
                else:                                   # proyecto en Firestore
                    data = load_backlog(paths(carpeta))
            except (OSError, ValueError) as exc:
                raise ValueError(f"{backlog} ilegible: {exc}")
            rules = data.get("rules") if isinstance(data, dict) else None
            return rules if isinstance(rules, dict) else {}
    return {}


def verificar_cumplimiento(repo: Path, stack_id: str | None = None,
                          rules: dict | None = None) -> dict[str, Any]:
    """Evalúa cumplimiento con el estándar de rules, skills, arquitectura y testing.

    `rules` son las reglas del proyecto; sin ellas se leen del arnes que contiene al repo.
    """
    repo = repo.resolve()
    if not stack_id:
        det = detectar_stack_directorio(repo)
        stack_id = det["stack"]

    if stack_id == "generico":
        # Misma forma que el diagnostico completo: quien lo imprime o lo serializa no distingue stacks.
        # Sin stack CALPIL no hay norma que exigir; se avisa, no es un hallazgo a corregir.
        return {
            "compliant": True,
            "stack": "generico",
            "repo": str(repo),
            "rules_ok": True,
            "missing_rules": [],
            "skills_ok": True,
            "missing_skills": [],
            "skills_excluidas": [],
            "architecture_ok": True,
            "architecture_errors": [],
            "architecture_warnings": [],
            "heredado": None,
            "copias_viejas": [],
            "copias_modificadas": [],
            "copias_sin_declarar": [],
            "copias_faltantes": [],
            "multi_llm_ready": True,
            "full_multi_llm_parity": False,
            "hosts_active": [],
            "findings": [],
            "warnings": ["No se identifico stack CALPIL especifico para este repositorio: no hay norma que verificar."],
        }

    manifest = cargar_manifest(stack_id)
    findings: list[str] = []
    warnings: list[str] = []
    desplazado = stack_desplazado(repo)
    if desplazado and desplazado["declarado"] != stack_id:
        desplazado = None
    if desplazado:
        warnings.append(aviso_stack_desplazado(repo, desplazado))

    # A. Chequeo de Rules Multi-LLM (.claude/rules/, .agents/rules/, .gemini/rules/ y AGENTS.md)
    rules_claude = repo / ".claude" / "rules"
    rules_agents = repo / ".agents" / "rules"
    rules_gemini = repo / ".gemini" / "rules"
    expected_rules = manifest.get("normative", {}).get("rules", [])
    missing_rules = []
    for r in expected_rules:
        if not ((rules_claude / r).exists() or (rules_agents / r).exists() or (rules_gemini / r).exists()):
            missing_rules.append(r)

    agents_md = repo / "AGENTS.md"
    has_agents_md = agents_md.exists()
    gemini_md = repo / "GEMINI.md"
    has_gemini_md = gemini_md.exists()

    if missing_rules:
        findings.append(f"Reglas modulares faltantes en (.claude/rules/, .agents/rules/ o .gemini/rules/): {', '.join(missing_rules)}")
    if not has_agents_md:
        warnings.append("Falta AGENTS.md en la raiz del microservicio/repo (recomendado para LLMs no-Claude: Codex, Gemini/AGY, Grok, Kimi)")
    if not has_gemini_md:
        warnings.append("Falta GEMINI.md en la raiz del microservicio/repo (recomendado para Gemini CLI; importa @./AGENTS.md)")

    # B. Chequeo de Skills (.claude/skills/, .agents/skills/ o .gemini/skills/)
    skills_claude = repo / ".claude" / "skills"
    skills_agents = repo / ".agents" / "skills"
    skills_gemini = repo / ".gemini" / "skills"
    excluidas = skills_excluidas(rules_del_proyecto(repo) if rules is None else rules, stack_id)
    normativas = manifest.get("normative", {}).get("skills", [])
    expected_skills = [s for s in normativas if s not in excluidas]
    missing_skills = []

    conocidas = set(normativas) | _skills_del_stack(stack_id)
    for nombre in sorted(excluidas - conocidas):
        warnings.append(f"rules.{REGLA_SKILLS_EXCLUIDAS}: '{nombre}' no es una skill del stack {stack_id} (revisa el nombre)")

    for s in expected_skills:
        found = (
            (skills_claude / s / "SKILL.md").exists()
            or (skills_agents / s / "SKILL.md").exists()
            or (skills_gemini / s / "SKILL.md").exists()
        )
        if not found:
            missing_skills.append(s)

    if missing_skills:
        findings.append(f"Skills normativas faltantes ({len(missing_skills)}/{len(expected_skills)}): {', '.join(missing_skills[:5])}{'...' if len(missing_skills) > 5 else ''}")

    # C. Chequeo de Arquitectura
    arch_ok = True
    arch_errors: list[str] = []
    arch_avisos: list[str] = []
    stack_dir = _dir_stack(stack_id)
    arch_script = (stack_dir / "scripts" / "check-architecture.py") if stack_dir else None
    if arch_script and arch_script.is_file():
        code, out = _run_cmd([sys.executable, str(arch_script), "--repo", str(repo)])
        # Separar explicitamente secciones de advertencias vs errores: una advertencia
        # nunca es error bloqueante, y un fallo sin bullets (crash/timeout) nunca pasa en verde.
        seccion: str | None = None
        for line in out.splitlines():
            s = line.strip()
            if s.startswith("[WARN]"):
                arch_avisos.append(s)
                seccion = None
                continue
            if "Advertencias de arquitectura" in s:
                seccion = "warn"
                continue
            if s.startswith(("[X]", "[ARCH-ERROR]")) or "Violaciones de arquitectura" in s:
                seccion = "error"
                continue
            if line.startswith("  - "):
                if seccion == "warn":
                    arch_avisos.append(s)
                elif code != 0:
                    arch_errors.append(s)
                    findings.append(f"Arquitectura {stack_id}: {s}")
                continue
            if "NO medid" in s or "NO se midi" in s or "NO verificad" in s:
                arch_avisos.append(s)
        if code != 0:
            arch_ok = False
            if not arch_errors:
                detalle = next((ln.strip() for ln in reversed(out.splitlines()) if ln.strip()), f"exit {code}")
                err_txt = f"verificador de arquitectura fallo (exit {code}): {detalle[:200]}"
                arch_errors.append(err_txt)
                findings.append(f"Arquitectura {stack_id}: {err_txt}")
    heredado = codigo_fuera_de_la_norma(repo, stack_id)

    # C2. Copias instaladas: viejas (se actualizan) o editadas por el proyecto (se conservan)
    plan = plan_de_copias(repo, stack_id, excluidas)
    copias_viejas = [i["rel"] for i in plan if i["estado"] == copias.VIEJA]
    editadas = [i for i in plan if i["estado"] == copias.MODIFICADA and i["etiqueta"] != "contrato"]
    copias_modificadas = [i["rel"] for i in editadas]
    sin_declarar = [i["rel"] for i in editadas if not i.get("declarada")]
    if copias_viejas:
        findings.append(f"Copias desactualizadas respecto de la plantilla ({len(copias_viejas)}): "
                        f"{', '.join(copias_viejas[:5])}{'...' if len(copias_viejas) > 5 else ''} "
                        "(stack.py normalizar las actualiza)")
    if sin_declarar:
        # El codigo generado no se edita a mano sin decirlo: la copia se conserva, pero
        # no pasa en verde hasta que el usuario la declara o adopta la plantilla.
        q = shlex.quote(str(repo))
        findings.append(f"Copias editadas por el proyecto sin declarar ({len(sin_declarar)}): "
                        f"{', '.join(sin_declarar[:5])}{'...' if len(sin_declarar) > 5 else ''}. "
                        f"Si la edicion es intencional, la declara el usuario: stack.py declarar-edicion "
                        f"--repo {q} --copia <ruta> --motivo '<por que>' --yes --por <su nombre>. Si no: "
                        f"stack.py normalizar --repo {q} --reemplazar")
    declaradas = [i for i in editadas if i.get("declarada")]
    if declaradas:
        warnings.append(f"{len(declaradas)} copias editadas por el proyecto y declaradas "
                        f"({copias.EDICIONES}): "
                        + "; ".join(f"{i['rel']} ({i['declarada'].get('motivo', '')}, {i['declarada'].get('por', '')})"
                                    for i in declaradas[:5]) + ("..." if len(declaradas) > 5 else ""))
    # C3. Paridad entre hosts. `missing_rules` y `missing_skills` solo ven lo que falta en
    # TODOS los hosts: una skill presente en .claude y ausente en .agents o .gemini pasaba
    # por instalada, y el host al que le faltaba trabajaba sin su copia nativa.
    en_todos = set(missing_rules) | set(missing_skills)
    de_norma = set(_ETIQUETA_REGLA.values()) | set(_ETIQUETA_SKILL.values())
    copias_faltantes = [i["rel"] for i in plan
                        if i["estado"] == copias.FALTA and i["etiqueta"] in de_norma
                        and Path(i["rel"]).name not in en_todos]
    if copias_faltantes:
        findings.append(f"Copias que faltan en algun host ({len(copias_faltantes)}): "
                        f"{', '.join(copias_faltantes[:5])}{'...' if len(copias_faltantes) > 5 else ''} "
                        "(stack.py normalizar las instala)")
    if any(i["rel"] == ".graphifyignore" and i["estado"] == copias.FALTA for i in plan):
        copias_faltantes.append(".graphifyignore")
        findings.append("Falta .graphifyignore: graphify indexa la normativa instalada como si fuera "
                        "codigo del producto (stack.py normalizar lo crea)")
    for nombre in sorted({i["regla"] for i in plan if i.get("alcance")}):
        alcance = next(i["alcance"] for i in plan if i.get("regla") == nombre and i.get("alcance"))
        warnings.append(f"{nombre}: el codigo del repo no cabe en los globs de la plantilla "
                        f"({alcance['sin_cubrir']} archivos, p. ej. {alcance['ejemplo']}); "
                        f"alcance de este repo: + {', '.join(alcance['agregados'])}")
    try:
        import arquitectura_proyecto
        reglas_ef = rules_del_proyecto(repo) if rules is None else rules
        perfil_arq = arquitectura_proyecto.perfil_activo(reglas_ef)
        if perfil_arq and arquitectura_proyecto.stack_incompatible_con_perfil(stack_id, perfil_arq):
            warnings.append(
                f"el stack `{stack_id}` esta fuera del perfil de arquitectura `{perfil_arq}` del proyecto "
                "(si es intencional, cambia el perfil a `hibrida` con stack.py perfil --tipo hibrida --yes)"
            )
    except Exception:
        pass

    # D. Multi-LLM Readiness y Paridad
    has_claude_rules = all((rules_claude / r).exists() for r in expected_rules) if expected_rules else True
    has_agents_rules = all((rules_agents / r).exists() for r in expected_rules) if expected_rules else True
    has_gemini_rules = all((rules_gemini / r).exists() for r in expected_rules) if expected_rules else True

    has_claude_skills = all((skills_claude / s / "SKILL.md").exists() for s in expected_skills) if expected_skills else True
    has_agents_skills = all((skills_agents / s / "SKILL.md").exists() for s in expected_skills) if expected_skills else True
    has_gemini_skills = all((skills_gemini / s / "SKILL.md").exists() for s in expected_skills) if expected_skills else True

    full_multi_llm_parity = (
        has_claude_rules and has_agents_rules and has_gemini_rules
        and has_claude_skills and has_agents_skills and has_gemini_skills
        and has_agents_md
    )

    hosts_active: list[str] = []
    if has_claude_rules and has_claude_skills:
        hosts_active.append("claude-code")
    if has_agents_rules and has_agents_skills:
        hosts_active.append("openai-codex/hermes/grok/kimi")
    if has_gemini_rules and (has_gemini_skills or has_agents_skills):
        hosts_active.append("gemini-cli/agy")

    multi_llm_ready = (not missing_rules) and (len(missing_skills) == 0) and has_agents_md

    compliant = (len(findings) == 0) and arch_ok

    return {
        "compliant": compliant,
        "stack": stack_id,
        "repo": str(repo),
        "rules_ok": len(missing_rules) == 0,
        "missing_rules": missing_rules,
        "skills_ok": len(missing_skills) == 0,
        "missing_skills": missing_skills,
        "skills_excluidas": sorted(excluidas),
        "architecture_ok": arch_ok,
        "architecture_errors": arch_errors,
        "architecture_warnings": arch_avisos,
        "heredado": heredado,
        "copias_viejas": copias_viejas,
        "copias_modificadas": copias_modificadas,
        "copias_sin_declarar": sin_declarar,
        "copias_faltantes": copias_faltantes,
        "multi_llm_ready": multi_llm_ready,
        "full_multi_llm_parity": full_multi_llm_parity,
        "has_gemini_md": has_gemini_md,
        "hosts_active": hosts_active,
        "findings": findings,
        "warnings": warnings,
        "stack_desplazado": desplazado,
    }


def codigo_fuera_de_la_norma(repo: Path, stack_id: str) -> dict[str, Any] | None:
    """Cuanto codigo del repo vive fuera del layout del stack; None si el stack no declara layout.

    `archivos` en `unidades` carpetas estan en el alcance del layout y fuera de la
    norma (heredados). `sin_medir` tiene extension de codigo y cae fuera del
    alcance: el layout no lo mira, y se dice en vez de contarlo como conforme.
    """
    import arquitectura  # import tardio: arquitectura importa este modulo
    try:
        layout = arquitectura.layout_de(stack_id)
    except ValueError:
        return None
    if layout is None:
        return None
    rutas = copias.archivos_versionados(repo)
    unidades = arquitectura.heredados_por_unidad(layout, rutas)
    return {"unidades": len(unidades), "archivos": sum(len(v) for v in unidades.values()),
            "sin_medir": len(arquitectura.fuera_de_alcance(layout, rutas, stack_id))}


# ---------------------------------------------------------------------------
# 3. Normalización Multi-LLM
# ---------------------------------------------------------------------------

def ruta_skill(nombre: str, stack_id: str | None = None, repo: Path | None = None) -> tuple[Path | None, str]:
    """(SKILL.md, origen) de una skill de stack: la copia del repo si existe, si no la plantilla.

    Sin resultado devuelve (None, motivo). Es lo que hay detras de `stack.py skill`:
    un agente delegado lee la skill con un comando, sin depender de que el host le
    deje abrir un archivo fuera del proyecto ni de que este instalada en el repo.
    """
    if not re.fullmatch(r"[\w.-]+", nombre or ""):
        return None, f"nombre de skill invalido: {nombre!r}"
    if repo is not None:
        repo = repo.resolve()
        if not stack_id and repo.is_dir():
            stack_id = detectar_stack_directorio(repo)["stack"]
        sdir = _dir_stack(stack_id)
        del_stack = sdir is not None and (sdir / "skills" / nombre / "SKILL.md").is_file()
        for carpeta in (".claude", ".agents", ".gemini"):
            ruta = repo / carpeta / "skills" / nombre / "SKILL.md"
            # Una copia que quedo vieja no le gana a la plantilla vigente.
            if ruta.is_file() and (not del_stack
                                   or copia_vigente(repo, stack_id, f"{carpeta}/skills/{nombre}")):
                return ruta, f"copia del repo, {carpeta}/skills"
    if not stack_id or stack_id == "generico":
        return None, "indica --stack <id> (stack.py stacks los lista) o un --repo con stack detectable"
    sdir = _dir_stack(stack_id)
    if sdir is None or not sdir.is_dir():
        return None, f"el stack {stack_id} no existe (stack.py stacks los lista)"
    ruta = sdir / "skills" / nombre / "SKILL.md"
    if ruta.is_file():
        return ruta, "plantilla de harness-flow"
    disponibles = ", ".join(sorted(_skills_del_stack(stack_id))) or "ninguna"
    return None, f"el stack {stack_id} no tiene la skill {nombre}. Tiene: {disponibles}"


def _skills_del_stack(stack_id: str) -> set[str]:
    sdir = _dir_stack(stack_id)
    if sdir is None:
        return set()
    origen = sdir / "skills"
    if not origen.is_dir():
        return set()
    return {d.name for d in origen.iterdir() if (d / "SKILL.md").is_file()}


def anexos_skill(skill_md: Path) -> list[str]:
    """Archivos que acompanan a un SKILL.md (references/, examples/, scripts/), relativos a su carpeta.

    Un SKILL.md los enlaza con rutas relativas ("leer al ejecutar"). `stack.py skill`
    imprimia solo el SKILL.md: un agente delegado, que no puede abrir archivos fuera
    del proyecto, recibia la skill sin su playbook ni su matriz de aceptacion.
    """
    carpeta = skill_md.parent
    raiz = carpeta.resolve()
    anexos = []
    for rel in copias.archivos_de(carpeta):
        ruta = carpeta / rel
        if rel == "SKILL.md" or any(parte.startswith(".") for parte in Path(rel).parts):
            continue
        if raiz in ruta.resolve().parents:   # un enlace hacia fuera de la skill no es un anexo
            anexos.append(rel)
    return anexos


def ruta_anexo(skill_md: Path, rel: str) -> tuple[Path | None, str]:
    """(archivo, "") del anexo `rel` de la skill, como lo enlaza su SKILL.md; (None, motivo) si no existe.

    Solo se entrega lo que `anexos_skill` lista: una ruta que sale de la carpeta no existe.
    """
    disponibles = anexos_skill(skill_md)
    limpio = (rel or "").strip()
    while limpio.startswith("./"):
        limpio = limpio[2:]
    if limpio in disponibles:
        return skill_md.parent / limpio, ""
    # Una skill puede enlazar el anexo de otra del mismo stack: `../<skill>/references/x.md`.
    partes = limpio.split("/")
    if len(partes) >= 3 and partes[0] == ".." and re.fullmatch(r"[\w.-]+", partes[1]) and partes[1] != "..":
        hermana = skill_md.parent.parent / partes[1] / "SKILL.md"
        if hermana.is_file():
            return ruta_anexo(hermana, "/".join(partes[2:]))
    if not disponibles:
        return None, f"la skill no tiene anexos: no existe {rel!r}"
    return None, f"la skill no tiene el anexo {rel!r}. Tiene: {', '.join(disponibles)}"


def anexos_de_otras_skills(skill_md: Path) -> list[str]:
    """Enlaces del SKILL.md a anexos de otra skill del stack (`../<skill>/...`) que existen."""
    enlaces = re.findall(r"\]\((\.\./[^\s)#]+)", skill_md.read_text(encoding="utf-8"))
    return [e for e in dict.fromkeys(enlaces) if ruta_anexo(skill_md, e)[0] is not None]


_ETIQUETA_REGLA = {".claude": "regla", ".agents": "regla compartida", ".gemini": "regla Gemini/AGY"}
_ETIQUETA_SKILL = {".claude": "skill", ".agents": "skill compartida", ".gemini": "skill Gemini/AGY"}


# graphify indexa lo que encuentra en el repo, tambien las copias de normativa que el
# arnes instala para cada host (cada skill, tres veces) y sus validadores: en un repo
# chico pasan a ser casi todo el grafo y tapan el codigo en `god-nodes` y en las
# consultas. Se excluyen con un bloque propio en `.graphifyignore`; lo que el proyecto
# escribio fuera del bloque no se toca.
GRAFO_INI = "# >>> harness-flow: normativa del stack instalada por el arnes (no es codigo del producto) >>>"
GRAFO_FIN = "# <<< harness-flow <<<"
_CARPETAS_DE_NORMATIVA = tuple(f"{host}/{tipo}/" for host in (".claude", ".agents", ".gemini", ".grok")
                               for tipo in ("rules", "skills"))


def graphifyignore_con_bloque(actual: str | None, validadores: list[str]) -> str:
    """El `.graphifyignore` del repo con el bloque del arnes al dia; el resto, intacto."""
    bloque = "\n".join([GRAFO_INI, *_CARPETAS_DE_NORMATIVA, *validadores, GRAFO_FIN]) + "\n"
    if not (actual or "").strip():
        return bloque
    ini, fin = actual.find(GRAFO_INI), actual.find(GRAFO_FIN)
    if 0 <= ini < fin:
        cola = actual[fin + len(GRAFO_FIN):]
        return actual[:ini] + bloque + cola.lstrip("\n")
    return actual.rstrip("\n") + "\n\n" + bloque


def plan_de_copias(repo: Path, stack_id: str, excluidas=frozenset()) -> list[dict[str, Any]]:
    """Cada copia que el stack pone en el repo, con su estado (copias.FALTA/AL_DIA/VIEJA/MODIFICADA).

    Es la unica lista de lo que se instala: la usan `normalizar` para escribir y
    `verificar` para decir que quedo viejo. El texto de las reglas que cubren el
    codigo sale ya ajustado a donde vive el codigo de ESTE repo.
    """
    manifest = cargar_manifest(stack_id)
    origen = STACKS_DIR / stack_id
    registro = copias.leer_registro(repo)
    ediciones = copias.leer_ediciones(repo)

    def con_declaracion(item: dict[str, Any], huella_actual: str | None) -> dict[str, Any]:
        """Una copia editada lleva su declaracion, si la hay y sigue valiendo para lo que hoy dice."""
        item["huella_actual"] = huella_actual
        if item["estado"] == copias.MODIFICADA:
            item["declarada"] = copias.declaracion_vigente(ediciones, item["rel"], huella_actual)
            if item["declarada"] is None and item["rel"] in ediciones:
                item["motivo"] = "se volvio a editar despues de declararla"
        return item
    validadores = (sorted(f for f in (origen / "scripts").glob("*") if f.is_file())
                   if (origen / "scripts").is_dir() else [])
    codigo = copias.codigo_del_repo(copias.archivos_versionados(repo),
                                    copias.extensiones_de_codigo(manifest),
                                    {f"scripts/{v.name}" for v in validadores})
    cubren = manifest.get("normative", {}).get("rules_cubren_codigo", copias.REGLAS_QUE_CUBREN_CODIGO)
    plan: list[dict[str, Any]] = []

    def archivo(rel: str, datos: bytes, fue_version, etiqueta: str, **extra) -> None:
        destino = repo / rel
        actual = destino.read_bytes() if destino.is_file() else None
        estado, motivo = copias.estado(copias.huella(actual) if actual is not None else None,
                                       copias.huella(datos), registro.get(rel),
                                       lambda: fue_version(actual))
        plan.append(con_declaracion(
            {"rel": rel, "tipo": "archivo", "etiqueta": etiqueta, "estado": estado,
             "motivo": motivo, "datos": datos, "huella": copias.huella(datos), **extra},
            copias.huella(actual) if actual is not None else None))

    for regla in sorted((origen / "rules").glob("*.md")) if (origen / "rules").is_dir() else []:
        texto, alcance = regla.read_text(encoding="utf-8"), None
        if regla.name in cubren:
            texto, alcance = copias.ajustar_alcance(texto, codigo)
        for carpeta, etiqueta in _ETIQUETA_REGLA.items():
            archivo(f"{carpeta}/rules/{regla.name}", texto.encode("utf-8"),
                    lambda actual, regla=regla: copias.fue_version_de_regla(regla, actual),
                    etiqueta, regla=regla.name, alcance=alcance)

    for skill in sorted((origen / "skills").iterdir()) if (origen / "skills").is_dir() else []:
        if skill.name in excluidas or not (skill / "SKILL.md").is_file():
            continue
        esperado = copias.archivos_de(skill)
        for carpeta, etiqueta in _ETIQUETA_SKILL.items():
            rel = f"{carpeta}/skills/{skill.name}"
            destino = repo / rel
            actual = copias.archivos_de(destino) if destino.is_dir() else None
            estado, motivo = copias.estado(
                copias.huella_arbol(actual) if actual is not None else None,
                copias.huella_arbol(esperado), registro.get(rel),
                lambda actual=actual, skill=skill: copias.fue_version_de_carpeta(skill, actual))
            plan.append(con_declaracion(
                {"rel": rel, "tipo": "carpeta", "etiqueta": etiqueta, "estado": estado,
                 "motivo": motivo, "origen": skill, "huella": copias.huella_arbol(esperado)},
                copias.huella_arbol(actual) if actual is not None else None))

    # AGENTS.md y GEMINI.md: se generan si faltan. Uno que ya existe es del usuario
    # salvo que el registro pruebe que es el que el arnes genero y nadie lo toco.
    archivo("AGENTS.md", _generar_agents_md(stack_id, manifest).encode("utf-8"),
            lambda actual: False, "contrato")
    archivo("GEMINI.md", _generar_gemini_md(stack_id, manifest).encode("utf-8"),
            lambda actual: False, "contrato")

    for validador in validadores:
        archivo(f"scripts/{validador.name}", validador.read_bytes(),
                lambda actual, validador=validador: copias.fue_version_de_archivo(validador, actual),
                "validador", ejecutable=validador.suffix in (".py", ".sh", ".mjs"))

    # Un `.graphifyignore` sin el bloque, o con uno anterior, se completa: el bloque es
    # del arnes. Por eso cualquier diferencia cuenta como vieja, nunca como editada.
    ignore = repo / ".graphifyignore"
    actual_txt = ignore.read_text(encoding="utf-8", errors="replace") if ignore.is_file() else None
    archivo(".graphifyignore",
            graphifyignore_con_bloque(actual_txt, [f"scripts/{v.name}" for v in validadores]).encode("utf-8"),
            lambda actual: True, "exclusion del grafo")
    return plan


# Plan por (repo, stack) de esta ejecucion: el brief pregunta por cada regla y cada skill.
_planes: dict[tuple[Path, str], list[dict[str, Any]]] = {}


def copia_vigente(repo: Path, stack_id: str, rel: str) -> dict[str, Any] | None:
    """El item del plan para `rel` si la copia del repo sirve para entregarla; None si no.

    Sirve la que esta al dia y la que el proyecto edito (su edicion manda). No
    sirve la que quedo vieja: ahi quien pregunta debe leer la plantilla vigente,
    aunque nadie haya actualizado todavia la copia del repo.
    """
    clave = (repo.resolve(), stack_id)
    if clave not in _planes:
        try:
            _planes[clave] = plan_de_copias(repo, stack_id, frozenset())
        except (OSError, ValueError):
            _planes[clave] = []
    item = next((i for i in _planes[clave] if i["rel"] == rel), None)
    return item if item and item["estado"] in (copias.AL_DIA, copias.MODIFICADA) else None


def _instalada(item: dict[str, Any]) -> str:
    rel = item["rel"]
    if item["etiqueta"] == "contrato":
        if rel == "GEMINI.md":
            return "Generado contrato Gemini CLI/AGY en GEMINI.md"
        return "Generado contrato multi-LLM en AGENTS.md"
    if item["etiqueta"] == "validador":
        return f"Instalado validador: {rel}"
    return f"Instalada {item['etiqueta']}: {rel}"


def _escribir_copia(repo: Path, item: dict[str, Any]) -> None:
    destino = repo / item["rel"]
    if item["tipo"] == "carpeta":
        if destino.exists():
            shutil.rmtree(destino)
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(item["origen"], destino,
                        ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
        return
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(item["datos"])
    if item.get("ejecutable"):
        destino.chmod(0o755)


def declarar_ediciones(repo: Path, stack_id: str | None, rels: list[str], todas: bool, motivo: str,
                       por: str, yes: bool, rules: dict | None = None) -> dict[str, Any]:
    """El USUARIO declara intencional la edicion de una copia del stack.

    Sin la declaracion, `verificar` cuenta la copia editada como hallazgo. La
    declaracion guarda la huella de la copia tal como esta: si despues se vuelve a
    editar, deja de valer. Devuelve {ok, declaradas, errores, pedido}; `pedido`
    lista lo que se declararia cuando falta el si del usuario.
    """
    from comun import now_iso
    repo = repo.resolve()
    if not stack_id:
        stack_id = detectar_stack_directorio(repo)["stack"]
    if stack_id == "generico":
        return {"ok": False, "errores": ["repo generico: no tiene copias de un stack que declarar"],
                "declaradas": [], "pedido": []}
    excluidas = skills_excluidas(rules_del_proyecto(repo) if rules is None else rules, stack_id)
    _planes.pop((repo, stack_id), None)
    plan = {i["rel"]: i for i in plan_de_copias(repo, stack_id, excluidas) if i["etiqueta"] != "contrato"}
    errores: list[str] = []
    if todas:
        elegidas = [i for i in plan.values() if i["estado"] == copias.MODIFICADA and not i.get("declarada")]
        if not elegidas:
            errores.append("no hay copias editadas sin declarar")
    else:
        elegidas = []
        for rel in rels:
            rel = rel.strip().rstrip("/")
            item = plan.get(rel)
            if item is None:
                errores.append(f"{rel}: no es una copia que el stack {stack_id} instale "
                               f"(las rutas salen de stack.py verificar)")
            elif item["estado"] != copias.MODIFICADA:
                errores.append(f"{rel}: esta {item['estado']}, no editada por el proyecto: no hay nada que declarar")
            else:
                elegidas.append(item)
    sin_control = lambda t: not any(ord(c) < 32 or ord(c) == 127 or c in "\x85\u2028\u2029" for c in t)
    motivo, por = (motivo or "").strip(), (por or "").strip()
    if not motivo or not sin_control(motivo):
        errores.append("--motivo '<por que la edicion es intencional>' es obligatorio y va en una linea")
    if errores:
        return {"ok": False, "errores": errores, "declaradas": [], "pedido": [i["rel"] for i in elegidas]}
    if not (yes and por and sin_control(por)):
        return {"ok": False, "declaradas": [], "pedido": [i["rel"] for i in elegidas],
                "errores": ["declarar una edicion de una copia generada lo decide el USUARIO. PREGUNTALE con un "
                            "formulario (que copia, que cambia frente a la plantilla y por que) y, con su SI, "
                            "repite el comando con --yes --por <su nombre>"]}
    ediciones = copias.leer_ediciones(repo)
    cuando = now_iso()
    for item in elegidas:
        ediciones[item["rel"]] = {"huella": item["huella_actual"], "motivo": motivo, "por": por, "at": cuando,
                                  "plantilla": item["huella"]}
    copias.guardar_ediciones(repo, ediciones)
    _planes.pop((repo, stack_id), None)
    return {"ok": True, "errores": [], "pedido": [], "declaradas": [i["rel"] for i in elegidas],
            "archivo": str(copias.ruta_ediciones(repo))}


def _versionada(repo: Path, rel: str) -> bool:
    """True si git ya sigue esa copia en el repo: reescribirla deja el arbol con cambios."""
    code, out = _run_cmd(["git", "ls-files", "--", rel], cwd=repo)
    return code == 0 and bool(out.strip())


def normalizar_repositorio(repo: Path, stack_id: str | None = None, dry_run: bool = False,
                           rules: dict | None = None, reemplazar: bool = False,
                           conservar_versionadas: bool = False) -> dict[str, Any]:
    """Aplica la normativa de CALPIL (rules, skills, AGENTS.md, validadores) al repo.

    - Instala lo que falta.
    - Actualiza la copia que quedo vieja y nadie edito (ver copias.py).
    - Conserva la copia que el proyecto edito, y lo avisa; `reemplazar` la cambia
      por la plantilla (decision del usuario).
    - Ajusta el alcance de las reglas que cubren el codigo a donde vive el codigo
      de este repo.

    No instala las skills de `rules.stack_skills_excluidas` ni reemplaza un
    AGENTS.md que el arnes no genero: ambos son decisiones del usuario.

    `conservar_versionadas` es el modo del arranque de sesion: una copia vieja que
    el repo versiona NO se reescribe sola, porque el cambio quedaria sin commit en
    el checkout principal y `gate.py close` no integra sobre un arbol con cambios.
    Se devuelve en `pendientes` para que alguien corra `normalizar` y commitee.
    """
    repo = repo.resolve()
    if not stack_id:
        det = detectar_stack_directorio(repo)
        stack_id = det["stack"]

    if stack_id == "generico":
        return {"status": "skipped", "message": "Repo generico; no aplica stack especifico."}

    # Antes de escribir nada: una regla que no se entiende no deja el repo a medio instalar.
    excluidas = skills_excluidas(rules_del_proyecto(repo) if rules is None else rules, stack_id)
    plan = plan_de_copias(repo, stack_id, excluidas)
    actions_taken: list[str] = []
    avisos: list[str] = []
    conservadas: list[dict[str, Any]] = []
    pendientes: list[str] = []
    registro = copias.leer_registro(repo)
    registro_nuevo = dict(registro)
    ediciones = copias.leer_ediciones(repo)
    ediciones_nuevas = dict(ediciones)

    for item in plan:
        rel, estado = item["rel"], item["estado"]
        if estado == copias.AL_DIA:
            registro_nuevo[rel] = item["huella"]
            ediciones_nuevas.pop(rel, None)       # volvio a la plantilla: no queda edicion que declarar
            continue
        if estado == copias.FALTA:
            accion = _instalada(item)
        elif estado == copias.VIEJA:
            if conservar_versionadas and _versionada(repo, rel):
                pendientes.append(rel)
                continue
            accion = f"Actualizada {item['etiqueta']}: {rel} ({item['motivo']})"
        elif item["etiqueta"] == "contrato":
            texto_actual = (repo / rel).read_text(encoding="utf-8", errors="ignore")
            prefijo = (
                "# GEMINI.md — Contrato Operativo y Normativo ("
                if rel == "GEMINI.md"
                else "# AGENTS.md — Contrato Operativo y Normativo ("
            )
            if reemplazar and texto_actual.startswith(prefijo):
                accion = f"Actualizado contrato multi-LLM en {rel} (--reemplazar)"
            else:
                if "CALPIL" not in texto_actual:
                    # Antes se reemplazaba entero por la plantilla del stack: el contrato del
                    # proyecto se perdia. Un archivo que ya existe es del usuario.
                    avisos.append(f"{rel} ya existe y no se reemplaza: el contrato del stack queda en las rules instaladas")
                continue
        elif reemplazar:
            accion = f"Reemplazada {item['etiqueta']}: {rel} (--reemplazar)"
            ediciones_nuevas.pop(rel, None)
        else:
            conservadas.append(item)
            continue
        if not dry_run:
            _escribir_copia(repo, item)
        registro_nuevo[rel] = item["huella"]
        actions_taken.append(accion)

    alcances: list[str] = []
    for nombre in sorted({i["regla"] for i in plan if i.get("alcance")}):
        alcance = next(i["alcance"] for i in plan if i.get("regla") == nombre and i.get("alcance"))
        alcances.append(f"{nombre}: {alcance['sin_cubrir']} archivos de codigo fuera de los globs de la "
                        f"plantilla (p. ej. {alcance['ejemplo']}); la regla de este repo se amplia a "
                        f"{', '.join(alcance['agregados'])}")
    if conservadas:
        muestra = ", ".join(i["rel"] for i in conservadas[:4]) + ("..." if len(conservadas) > 4 else "")
        sin_declarar = [i["rel"] for i in conservadas if not i.get("declarada")]
        avisos.append(f"{len(conservadas)} copias difieren de la plantilla y se conservan "
                      f"({conservadas[0]['motivo']}): {muestra}. Para adoptar la plantilla: "
                      f"stack.py normalizar --repo {shlex.quote(str(repo))} --reemplazar"
                      + (f". {len(sin_declarar)} sin declarar: stack.py verificar las cuenta como hallazgo "
                         "hasta que el usuario las declare (stack.py declarar-edicion)" if sin_declarar else ""))
    if not dry_run and ediciones_nuevas != ediciones and copias.guardar_ediciones(repo, ediciones_nuevas):
        actions_taken.append(f"Actualizado {copias.EDICIONES}: se quitaron las declaraciones de copias "
                             "que volvieron a la plantilla (commitealo)")
    if not dry_run and registro_nuevo != registro:
        copias.guardar_registro(repo, registro_nuevo)
    _planes.pop((repo, stack_id), None)

    return {
        "status": "normalized",
        "stack": stack_id,
        "repo": str(repo),
        "actions": actions_taken,
        "warnings": avisos,
        "alcance": alcances,
        "conservadas": [i["rel"] for i in conservadas],
        "pendientes": pendientes,
        "skills_excluidas": sorted(excluidas),
        "dry_run": dry_run,
    }


def _leer_cuerpo_sin_frontmatter(p: Path) -> str:
    """Lee un archivo markdown descartando el encabezado YAML frontmatter si existe."""
    if not p.exists():
        return ""
    txt = p.read_text(encoding="utf-8")
    if txt.startswith("---"):
        partes = txt.split("---", 2)
        if len(partes) >= 3:
            return partes[2].strip()
    return txt.strip()


def _generar_agents_md(stack_id: str, manifest: dict[str, Any]) -> str:
    """Genera AGENTS.md unificado para interoperabilidad en todos los LLMs."""
    name = manifest.get("name", stack_id)
    desc = manifest.get("description", "")
    rules = manifest.get("normative", {}).get("rules", [])
    skills = manifest.get("normative", {}).get("skills", [])
    constraints = manifest.get("normative", {}).get("architecture_constraints", {})

    lines = [
        f"# AGENTS.md — Contrato Operativo y Normativo ({name})",
        "",
        f"> **Stack Tecnológico:** `{stack_id}`  ",
        f"> **Descripción:** {desc}  ",
        "> **Modo de Operación:** Pair Interactivo activado por defecto para implementación y refactorización.",
        "",
        "## 1. Normas de Arquitectura Obligatorias",
        "",
    ]

    for k, v in constraints.items():
        if isinstance(v, dict):
            lines.append(f"### {k.replace('_', ' ').capitalize()}")
            for sub_k, sub_v in v.items():
                lines.append(f"- **{sub_k}:** `{sub_v}`")
            lines.append("")
        else:
            lines.append(f"- **{k.replace('_', ' ').capitalize()}:** {v}")
    lines.append("")

    arch_file = STACKS_DIR / stack_id / "rules" / "architecture.md"
    arch_body = _leer_cuerpo_sin_frontmatter(arch_file)
    if arch_body:
        lines.append("### Límites de Arquitectura Detallados")
        lines.append("")
        lines.append(arch_body)
        lines.append("")

    lines.extend([
        "## 2. Reglas Modulares Activas (Multi-LLM)",
        "",
        "Todo agente de IA (Claude Code, OpenAI/Codex, Gemini/AGY, Grok, Kimi, Hermes) debe respetar las reglas modulares sincronizadas en `.agents/rules/`, `.claude/rules/` y `.gemini/rules/`:",
    ])
    for r in rules:
        lines.append(f"- `{r}` (rutas: `.agents/rules/{r}`, `.claude/rules/{r}`, `.gemini/rules/{r}`)")
    lines.append("")

    lines.extend([
        "## 3. Skills y Runbooks Disponibles",
        "",
        "Disponibles en `.agents/skills/`, `.claude/skills/` y `.gemini/skills/`:",
    ])
    for s in skills:
        lines.append(f"- `{s}`")
    lines.append("")

    doc_cfg = manifest.get("documentation", {})
    sec_cfg = manifest.get("security_audit", {})
    context7_cfg = doc_cfg.get("context7", {})

    lines.extend([
        "## 4. Modo Pair Interactivo y Preguntas de Formulario",
        "",
        "- **Modo Pair Interactivo:** Al aplicar skills o implementar features, la IA actúa como Driver y el humano como Navigator.",
        "- **Con harness-flow:** pair es el modo por defecto de toda feature: la IA avanza ciclo tras ciclo sin pausar y su rastro es la lista de tests sellada (un test por AC). El brief de la feature (`contexto.py brief --feature <id>`) trae el texto de estas reglas, el índice de las skills del stack y las `NORMAS DE INGENIERIA` que el revisor audita: cúmplelas con cualquier agente.",
        "- **Preguntas de Formulario:** La IA debe consultar al humano mediante formulario/pregunta interactiva **SOLO** ante decisiones de arquitectura no previstas, breaking changes o tras 2 intentos fallidos en TDD.",
        "",
        "## 5. Actualización Continua: Context7 y Documentación Oficial",
        "",
        ("- **Context7 MCP:** Al implementar APIs o agregar librerías, utiliza Context7 (`https://mcp.context7.com/mcp` o prompt `'use context7'`)"
         + (f" con library `{context7_cfg['library_id']}`." if context7_cfg.get("library_id")
            else ": resuelve antes el id de la librería con `resolve-library-id` (este stack no declara uno).")),
        f"- **Documentación Oficial:** Consulta siempre fuentes oficiales actualizadas en {doc_cfg.get('official_docs', 'sitio oficial del stack')}.",
        f"- **Auditoría de Seguridad:** Prohibido introducir paquetes con vulnerabilidades conocidas (CVEs críticas/altas). Ejecutar `{sec_cfg.get('command', 'auditoría de paquetes')}`.",
        "",
    ])

    return "\n".join(lines)


def _generar_gemini_md(stack_id: str, manifest: dict[str, Any]) -> str:
    """Genera GEMINI.md compacto para Gemini CLI y AGY, importando AGENTS.md y reglas del stack."""
    name = manifest.get("name", stack_id)
    desc = manifest.get("description", "")
    doc_cfg = manifest.get("documentation", {})
    context7_cfg = doc_cfg.get("context7", {})
    c7_id = context7_cfg.get("library_id")
    normativa = manifest.get("normative", {})
    # `AGENTS.md` ya incrusta `architecture.md`; importamos el resto de reglas con `@./...`
    # para que Gemini CLI las cargue automaticamente (AGY ignora `@./...` y carga `.agents/rules/`).
    reglas_extra = [r for r in normativa.get("rules", []) if r != "architecture.md"]

    lines = [
        f"# GEMINI.md — Contrato Operativo y Normativo ({name})",
        "",
        f"> **Stack Tecnológico (CALPIL):** `{stack_id}`  ",
        f"> **Descripción:** {desc}  ",
        "> **Modo de Operación:** Pair Automático activado por defecto (`gate.py approve-spec` / `gate.py sellar-tests`).",
        "",
        "@./AGENTS.md",
    ]
    for regla in reglas_extra:
        lines.append(f"@./.gemini/rules/{regla}")
    lines.extend([
        "",
        "## Convenciones Específicas para Gemini (AGY y Gemini CLI)",
        "",
        "- **Rules y Skills del stack:** AGY carga automáticamente `.agents/rules/` (`trigger: always_on`) y `.agents/skills/`. Gemini CLI carga `GEMINI.md` (con los imports `@./...` de arriba) y descubre `.gemini/skills/` y `.agents/skills/`. En proyectos multi-repo con repos hermanos, `contexto.py brief`, `revision.py --briefing` y `producto.py borrador --doc sdd` publican además las reglas y skills de los otros stacks en la sesión (`<stack>--<nombre>`, excluidas de git).",
        "- **Política de modelos Gemini 4 por rol:** Producto (PRD/SDD) y Leader (Spec) → `Gemini 4 Carbon (High)` (`gemini-4-carbon-high`); Implementer → `Gemini 4 Neon (High)` (`gemini-4-neon-high`); Revisor aislado, Interrogador (`interrogar.py`) y Aprobador aislado (`autonomia.py`) → `Gemini 4 Neon (XHigh)` (`gemini-4-neon-xhigh`, y `gemini-4-neon-high` en seguimiento de review); Cierre → `Gemini 4 Hydrogen (Medium)` (`gemini-4-hydrogen-medium`); Estado/rutinas → `Gemini 4 Hydrogen (Low)` (`gemini-4-hydrogen-low`).",
        ("- **Context7 MCP:** "
         + (f"library `{c7_id}` " if c7_id else "resuelve el id con `resolve-library-id` ")
         + "— en AGY es lazy-loaded (`call_mcp_tool` con `ServerName=\"context7\"`); en Gemini CLI se configura en `~/.gemini/settings.json` (`httpUrl`)."),
        "- **Formularios en Modo Pair:** en AGY usa la herramienta nativa `ask_question`; en Gemini CLI usa formulario estructurado Markdown con la opción recomendada primero.",
        "",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 4. Auditoría de Versiones y Seguridad (Context7 & Oficial)
# ---------------------------------------------------------------------------

AUDITORIA_LIMPIA, AUDITORIA_CON_HALLAZGOS, AUDITORIA_SIN_MEDIR = "limpio", "hallazgos", "sin_medir"
# Un gate que no puede medir no devuelve verdadero: sin escáner, exit 2.
EXIT_AUDITORIA = {AUDITORIA_LIMPIA: 0, AUDITORIA_CON_HALLAZGOS: 1, AUDITORIA_SIN_MEDIR: 2}


def _herramienta_disponible(herramienta: str, repo: Path) -> bool:
    """Un wrapper del repo (`./mvnw`, `./gradlew`) se busca en el repo, no en el PATH."""
    if herramienta.startswith("./"):
        return (repo / herramienta).is_file()
    return shutil.which(herramienta) is not None


def _registrar_auditoria_en_feature(args, repo_path: Path, res: dict[str, Any], hablar: bool) -> None:
    """Deja en la feature que dijo el escaner y sobre que dependencias (seguridad.registrar_auditoria).

    El backlog se lee DESPUES de correr el escaner: puede tardar minutos, y escribir
    el que se cargo antes pisaria lo que otro gate sello mientras tanto.
    """
    import seguridad
    from comun import bitacora, get_feature, load_backlog, now_iso, paths, save_backlog
    estado = res.get("estado") or AUDITORIA_SIN_MEDIR
    aceptada = None
    if args.aceptar is not None:
        motivo, quien = args.aceptar.strip(), (args.por or "").strip()
        sin_control = lambda t: not any(ord(c) < 32 or ord(c) == 127 or c in "\x85\u2028\u2029" for c in t)
        if estado == AUDITORIA_LIMPIA:
            sys.exit("[!!] la auditoria salio limpia: no hay nada que aceptar. Repite el comando sin --aceptar.")
        if not (args.yes and quien and motivo and sin_control(motivo) and sin_control(quien)):
            sys.exit("[!!] cerrar con una auditoria de dependencias que no salio limpia lo decide el USUARIO.\n"
                     "     PREGUNTALE con un formulario (que reporto el escaner y por que no se corrige ahora) y,\n"
                     "     con su SI, repite el comando con --aceptar '<motivo>' --yes --por <su nombre>.")
        aceptada = {"por": quien, "motivo": motivo, "at": now_iso()}
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, args.feature)
    reg = seguridad.registrar_auditoria(f, repo_path, estado, res.get("audit_command"), now_iso(), aceptada)
    save_backlog(p, data)
    bitacora(p, f"auditoria de dependencias #{f['id']} en {repo_path.name}: {estado}"
                + (f" (aceptada por {aceptada['por']})" if aceptada else ""))
    if hablar:
        if reg["firma"] is None:
            print(f"\n[i] {repo_path.name} no tiene manifiestos de dependencias: quedo registrado igual.")
        print(f"\n[{'ok' if estado == AUDITORIA_LIMPIA or aceptada else '!!'}] auditoria registrada en la feature "
              f"#{f['id']}: {estado}" + (f", aceptada por {aceptada['por']}" if aceptada else "")
              + ". Vale mientras los manifiestos no cambien.")


def auditar_seguridad_y_versiones(
    repo: Path,
    stack_id: str | None = None,
    dast: bool = False,
    openapi_path: str | None = None,
    target_url: str | None = None
) -> dict[str, Any]:
    """Audita versiones del stack, dependencias y ejecuta escáner de seguridad si está disponible."""
    repo = repo.resolve()
    if not stack_id:
        det = detectar_stack_directorio(repo)
        stack_id = det["stack"]

    if stack_id == "generico":
        return {"status": "skipped", "estado": AUDITORIA_SIN_MEDIR,
                "message": "Repo genérico sin stack CALPIL identificado"}

    manifest = cargar_manifest(stack_id)
    doc_cfg = manifest.get("documentation", {})
    sec_cfg = manifest.get("security_audit", {})
    context7_cfg = doc_cfg.get("context7", {})

    audit_cmd = sec_cfg.get("command")
    min_version = sec_cfg.get("minimum_version")
    findings = []
    warnings = []
    audit_output = ""

    # 1. Escáner de dependencias. Tres resultados, no dos: limpio, con hallazgos o
    #    sin medir. Antes los tres salían con exit 0 y un aviso: un escáner ausente
    #    o con vulnerabilidades se leía igual que uno limpio.
    estado = AUDITORIA_SIN_MEDIR
    candidatos = [c for c in [audit_cmd, *sec_cfg.get("alternative_commands", [])] if c]
    if not candidatos:
        findings.append(f"El stack {stack_id} no declara escáner de dependencias (security_audit.command): "
                        "la auditoría no se pudo medir")
    else:
        elegido = next((c for c in candidatos if _herramienta_disponible(c.split()[0], repo)), None)
        if elegido is None:
            faltan = ", ".join(sorted({c.split()[0] for c in candidatos}))
            findings.append(f"Escáner de dependencias no disponible ({faltan}): la auditoría no se pudo medir")
        else:
            audit_cmd = elegido
            patron = sec_cfg.get("findings_pattern")
            mod_globs = sec_cfg.get("module_globs") or []
            if mod_globs and not (repo / "go.mod").exists():
                mod_dirs = sorted({p.parent for g in mod_globs for p in repo.glob(g) if p.is_file()})
                if not mod_dirs:
                    findings.append(
                        f"El stack {stack_id} no encontró módulos para auditar ({', '.join(mod_globs)}): "
                        "la auditoría no se pudo medir"
                    )
                else:
                    salidas = []
                    fallidos = []
                    for mdir in mod_dirs:
                        code_m, out_m = _run_cmd(elegido.split(), cwd=mdir)
                        rel_m = mdir.relative_to(repo).as_posix()
                        salidas.append(f"=== {rel_m} (exit {code_m}) ===\n{out_m}")
                        delatado_m = bool(patron and re.search(patron, out_m or "", re.IGNORECASE))
                        if code_m != 0 or delatado_m:
                            fallidos.append(f"{rel_m} (exit {code_m})")
                    audit_output = "\n".join(salidas)
                    if not fallidos:
                        estado = AUDITORIA_LIMPIA
                    else:
                        estado = AUDITORIA_CON_HALLAZGOS
                        findings.append(
                            f"El escáner de dependencias reportó hallazgos en {', '.join(fallidos)} ({elegido}): "
                            "revisa su salida; vulnerabilidades altas o críticas bloquean"
                        )
            else:
                code, out = _run_cmd(elegido.split(), cwd=repo)
                audit_output = out
                # Hay escáneres que listan vulnerabilidades y salen con 0 (`dotnet list package
                # --vulnerable`): el manifest declara entonces el texto que delata el hallazgo.
                delatado = bool(patron and re.search(patron, out or "", re.IGNORECASE))
                if code == 0 and not delatado:
                    estado = AUDITORIA_LIMPIA
                else:
                    estado = AUDITORIA_CON_HALLAZGOS
                    motivo = f"salió con código {code}" if code != 0 else "reportó paquetes vulnerables"
                    findings.append(f"El escáner de dependencias {motivo} ({elegido}): "
                                    "revisa su salida; vulnerabilidades altas o críticas bloquean")

    # 2. Comprobar versión mínima declarada (comparación semántica por tuplas, nunca lexicográfica)
    import seguridad
    if min_version:
        if manifest.get("language") == "golang":
            mod_globs = sec_cfg.get("module_globs") or []
            go_mods = [repo / "go.mod"] if (repo / "go.mod").exists() else sorted(
                p for g in mod_globs for p in repo.glob(g) if p.is_file()
            )
            for gomod in go_mods:
                mod_text = gomod.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r"^go\s+([0-9.]+)", mod_text, re.MULTILINE)
                if m:
                    detected_ver = m.group(1)
                    if seguridad.version_menor(detected_ver, min_version):
                        rel_mod = gomod.relative_to(repo).as_posix()
                        warnings.append(
                            f"Versión de Go en {rel_mod} ({detected_ver}) es inferior a la mínima recomendada ({min_version})"
                        )
        elif manifest.get("framework") == "dotnet":
            # El TargetFramework vive en cada .csproj o, centralizado, en Directory.Build.props.
            for csproj in [*repo.glob("**/*.csproj"), *repo.glob("**/Directory.Build.props")]:
                text = csproj.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r"<TargetFramework>net([0-9.]+)</TargetFramework>", text)
                if m:
                    detected_ver = m.group(1)
                    if seguridad.version_menor(detected_ver, min_version):
                        warnings.append(f"Versión de .NET en {csproj.name} (net{detected_ver}) es inferior a la mínima recomendada (net{min_version})")
                    break
        elif stack_id == "rust-hexagonal":
            cargo_files = [p for p in repo.glob("**/Cargo.toml") if "target" not in p.parts]
            for cargo_toml in cargo_files:
                text = cargo_toml.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r'edition\s*=\s*["\']([0-9]+)["\']', text)
                if m:
                    detected_edition = m.group(1)
                    if seguridad.version_menor(detected_edition, min_version):
                        warnings.append(f"Edición de Rust en {cargo_toml.relative_to(repo)} ({detected_edition}) es inferior a la mínima recomendada ({min_version})")
                    break
        elif stack_id == "ios-swiftui-clean":
            pkg_file = repo / "Package.swift"
            if pkg_file.exists():
                txt = pkg_file.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r"swift-tools-version:\s*([0-9.]+)", txt)
                if m:
                    det_ver = m.group(1)
                    if seguridad.version_menor(det_ver, min_version):
                        warnings.append(f"Versión de Swift en Package.swift ({det_ver}) es inferior a la mínima recomendada ({min_version})")
        elif stack_id == "android-compose-clean":
            versions_file = repo / "gradle" / "libs.versions.toml"
            if versions_file.exists():
                txt = versions_file.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r'kotlin\s*=\s*["\']([0-9.]+)["\']', txt)
                if m:
                    det_ver = m.group(1)
                    if seguridad.version_menor(det_ver, min_version):
                        warnings.append(f"Versión de Kotlin en libs.versions.toml ({det_ver}) es inferior a la mínima recomendada ({min_version})")
        elif stack_id in ("angular-product", "nextjs-product") or manifest.get("framework") == "nestjs":
            pkg_json = repo / "package.json"
            if pkg_json.exists():
                dep_key = "@nestjs/core" if manifest.get("framework") == "nestjs" else {
                    "angular-product": "@angular/core", "nextjs-product": "next",
                }[stack_id]
                etiqueta = "NestJS" if manifest.get("framework") == "nestjs" else {
                    "angular-product": "Angular", "nextjs-product": "Next.js",
                }[stack_id]
                try:
                    pkg_data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
                    all_deps = {**pkg_data.get("dependencies", {}), **pkg_data.get("devDependencies", {})}
                    raw_ver = all_deps.get(dep_key)
                    if isinstance(raw_ver, str) and seguridad.version_menor(raw_ver, min_version):
                        warnings.append(f"Versión de {etiqueta} en package.json ({raw_ver}) es inferior a la mínima recomendada ({min_version})")
                except Exception:
                    pass
        elif stack_id == "python-dataproduct":
            pyproject = repo / "pyproject.toml"
            if pyproject.exists():
                txt = pyproject.read_text(encoding="utf-8", errors="ignore")
                m = re.search(r'requires-python\s*=\s*["\']([^"\']+)["\']', txt)
                if m and seguridad.version_menor(m.group(1), min_version):
                    warnings.append(f"Versión de Python en pyproject.toml ({m.group(1)}) es inferior a la mínima recomendada ({min_version})")
        elif stack_id == "springboot-hexagonal":
            pom = repo / "pom.xml"
            if pom.exists():
                txt = pom.read_text(encoding="utf-8", errors="ignore")
                m_parent = re.search(r"<parent\b[^>]*>(.*?)</parent>", txt, re.DOTALL)
                bloque_parent = m_parent.group(1) if m_parent else ""
                m = (
                    re.search(r"<version>\s*([0-9.]+)", bloque_parent)
                    if re.search(r"<artifactId>\s*spring-boot-starter-parent\s*</artifactId>", bloque_parent)
                    else None
                )
                if m and seguridad.version_menor(m.group(1), min_version):
                    warnings.append(f"Versión de Spring Boot en pom.xml ({m.group(1)}) es inferior a la mínima recomendada ({min_version})")
            else:
                for gradle_name in ("build.gradle.kts", "build.gradle"):
                    gf = repo / gradle_name
                    if gf.exists():
                        txt = gf.read_text(encoding="utf-8", errors="ignore")
                        m = re.search(r"org\.springframework\.boot['\"]\s*\)?\s*version\s*['\"]([0-9.]+)", txt)
                        if m and seguridad.version_menor(m.group(1), min_version):
                            warnings.append(f"Versión de Spring Boot en {gradle_name} ({m.group(1)}) es inferior a la mínima recomendada ({min_version})")
                        break

    # 3. Escaneo dinámico DAST (OWASP ZAP) si fue solicitado
    dast_info = None
    if dast:
        import tempfile
        dast_tool = "OWASP ZAP (zaproxy/zap-stable)"
        has_docker = False
        if shutil.which("docker"):
            code_d, _ = _run_cmd(["docker", "info"], timeout=2)
            has_docker = (code_d == 0)

        # Determinar contrato OpenAPI o target
        found_openapi = None
        if openapi_path:
            p_api = (repo / openapi_path).resolve() if not Path(openapi_path).is_absolute() else Path(openapi_path)
            if p_api.exists():
                found_openapi = p_api
        else:
            candidates = [
                "openapi.json", "openapi.yaml", "openapi.yml",
                "swagger.json", "swagger.yaml", "swagger.yml",
                "docs/openapi.json", "docs/openapi.yaml",
                "api/openapi.json", "api/openapi.yaml"
            ]
            for c in candidates:
                cand_path = repo / c
                if cand_path.exists():
                    found_openapi = cand_path
                    break

        rel_api = (
            found_openapi.relative_to(repo).as_posix()
            if (found_openapi and found_openapi.is_relative_to(repo))
            else (found_openapi.name if found_openapi else None)
        )
        target = target_url or "http://localhost:8080"
        docker_target = seguridad.reescribir_url_docker(target)
        host_gateway_args = (
            ["--add-host=host.docker.internal:host-gateway"]
            if sys.platform.startswith("linux") and seguridad.es_url_localhost(target)
            else []
        )
        dast_output = ""
        dast_status = "pending"
        dast_mode = "openapi" if found_openapi else "baseline"
        dast_cmd_str = ""
        dast_alerts: dict[str, int] = {"High": 0, "Medium": 0, "Low": 0, "Informational": 0}
        dast_high_alerts: list[dict[str, Any]] = []

        if has_docker:
            # Montar un directorio temporal para el reporte JSON (-J) evita ensuciar el repo del usuario.
            with tempfile.TemporaryDirectory(prefix="harness-zap-") as zap_wrk_str:
                zap_wrk = Path(zap_wrk_str)
                report_name = "zap-report.json"
                if found_openapi:
                    api_copy = zap_wrk / found_openapi.name
                    shutil.copy2(found_openapi, api_copy)
                    docker_cmd = [
                        "docker", "run", "--rm",
                        *host_gateway_args,
                        "-v", f"{zap_wrk}:/zap/wrk/:rw",
                        "-t", "zaproxy/zap-stable",
                        "zap-api-scan.py",
                        "-t", f"/zap/wrk/{found_openapi.name}",
                        "-f", "openapi",
                        "-J", report_name,
                    ]
                    if target_url:
                        docker_cmd += ["-O", docker_target]
                else:
                    docker_cmd = [
                        "docker", "run", "--rm",
                        *host_gateway_args,
                        "-v", f"{zap_wrk}:/zap/wrk/:rw",
                        "-t", "zaproxy/zap-stable",
                        "zap-baseline.py",
                        "-t", docker_target,
                        "-J", report_name,
                    ]
                dast_cmd_str = " ".join(docker_cmd)
                code, out = _run_cmd(docker_cmd, cwd=repo, timeout=300)
                dast_output = out
                report_json = None
                report_file = zap_wrk / report_name
                if report_file.is_file():
                    try:
                        report_json = json.loads(report_file.read_text(encoding="utf-8", errors="ignore"))
                    except Exception:
                        report_json = None
                ev = seguridad.evaluar_dast_zap(code, out, report_json)
                dast_status = ev["status"]
                dast_alerts = ev["alerts"]
                dast_high_alerts = ev["high_alerts"]
                objetivo_txt = f"contrato {rel_api}" if found_openapi else target
                if dast_status == "failed":
                    nombres = ", ".join(a["name"] for a in dast_high_alerts[:5]) or f"{dast_alerts['High']} alerta(s)"
                    findings.append(
                        f"OWASP ZAP DAST reportó {dast_alerts['High']} alerta(s) High en {objetivo_txt}: {nombres}"
                    )
                    estado = AUDITORIA_CON_HALLAZGOS
                elif dast_status == "error":
                    msg_dast = (
                        f"OWASP ZAP DAST falló al ejecutarse sobre {objetivo_txt} (exit {code}); revisa salida y conectividad"
                    )
                    warnings.append(msg_dast)
                    findings.append(msg_dast)
                    if estado == AUDITORIA_LIMPIA:
                        estado = AUDITORIA_SIN_MEDIR
                elif dast_status == "warnings":
                    warnings.append(
                        f"OWASP ZAP DAST detectó alertas en {objetivo_txt} "
                        f"(Medium={dast_alerts['Medium']}, Low={dast_alerts['Low']})"
                    )
        else:
            dast_status = "skipped"
            override_flag = f" -O {docker_target}" if (found_openapi and target_url) else ""
            suggested_cmd = (
                f"docker run --rm -v {repo}:/zap/wrk/:rw -t zaproxy/zap-stable zap-api-scan.py "
                f"-t /zap/wrk/{rel_api} -f openapi -J zap-report.json{override_flag}"
                if found_openapi else
                f"docker run --rm -t zaproxy/zap-stable zap-baseline.py -t {docker_target} -J zap-report.json"
            )
            dast_cmd_str = suggested_cmd
            msg_skip = "Docker no disponible para ejecutar OWASP ZAP DAST en local. Se sugiere ejecutar en pipeline."
            warnings.append(msg_skip)
            findings.append(msg_skip)
            if estado == AUDITORIA_LIMPIA:
                estado = AUDITORIA_SIN_MEDIR

        dast_info = {
            "enabled": True,
            "tool": dast_tool,
            "mode": dast_mode,
            "status": dast_status,
            "target": target if not found_openapi else str(found_openapi),
            "target_docker": docker_target,
            "alerts": dast_alerts,
            "high_alerts": dast_high_alerts,
            "command": dast_cmd_str,
            "output": dast_output,
        }

    return {
        "stack": stack_id,
        "repo": str(repo),
        "estado": estado,
        "official_docs": doc_cfg.get("official_docs"),
        "security_advisories": doc_cfg.get("security_advisories"),
        "context7_library": context7_cfg.get("library_id"),
        "context7_queries": context7_cfg.get("suggested_queries", []),
        "audit_command": audit_cmd,
        "minimum_version": min_version,
        "findings": findings,
        "warnings": warnings,
        "audit_output": audit_output,
        "dast": dast_info,
    }


# ---------------------------------------------------------------------------
# 4. Refactorización y Scaffolding
# ---------------------------------------------------------------------------

def generar_plan_refactor(repo: Path, stack_id: str | None = None) -> dict[str, Any]:
    """Genera un plan de refactorizacion paso a paso si el repo no cumple la normativa."""
    repo = repo.resolve()
    diag = verificar_cumplimiento(repo, stack_id)
    stack_id = diag["stack"]

    if diag["compliant"]:
        return {
            "needed": False,
            "message": "El repositorio ya cumple con la normativa arquitectonica.",
            "steps": [],
        }

    steps = []
    if stack_id == "golang-hexagonal":
        # Revisar composition root
        if not (repo / "cmd" / "server" / "main.go").exists():
            steps.append({
                "step": 1,
                "title": "Crear Composition Root canónico",
                "action": "scaffold",
                "target": "cmd/server/main.go",
                "description": "Centralizar el arranque del servidor HTTP, cableado de adaptadores e inyección de dependencias en cmd/server/main.go."
            })

        # Revisar capas hexagonales
        has_internal = (repo / "internal").exists()
        if not has_internal:
            steps.append({
                "step": 2,
                "title": "Migrar lógica de negocio a internal/ con separación hexagonal",
                "action": "reorganize",
                "target": "internal/<modulo>/(domain|application|adapter)",
                "description": "Aislar entidades de negocio en domain (Go puro), casos de uso y puertos en application, y transporte/persistencia en adapter."
            })

        for err in diag.get("architecture_errors", []):
            if "domain no permite dependencia" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": f"Desacoplar dependencias impuras en capa domain",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"Extraer transporte/SQL a adaptadores e interfaces de puertos: {err}"
                })
            elif "application no debe importar adapters" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Invertir dependencia en application mediante puertos (DIP)",
                    "action": "invert_dependency",
                    "target": err.split(":")[0],
                    "description": f"Application debe definir interfaces (ports/out.go) en lugar de importar implementaciones concretas: {err}"
                })
            elif "time.Sleep" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Eliminar time.Sleep arbitrario en tests",
                    "action": "fix_test_determinism",
                    "target": err.split(":")[0],
                    "description": "Reemplazar sleeps con channels, sincronización o Fake Clock determinista."
                })

    elif stack_id == "angular-product":
        if not (repo / "src" / "app" / "app.routes.ts").exists():
            steps.append({
                "step": 1,
                "title": "Configurar Composition Root de rutas",
                "action": "scaffold",
                "target": "src/app/app.routes.ts",
                "description": "Crear app.routes.ts con carga perezosa (loadChildren / loadComponent)."
            })

        for err in diag.get("architecture_errors", []):
            if "domain no permite dependencia" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Aislar modelo de dominio de frameworks",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"Dominio debe ser TypeScript puro; desacoplar de Angular/RxJS/UI: {err}"
                })
            elif "application ->" in err or "ui -> data-access" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Restablecer límites de capas (Layer Boundaries)",
                    "action": "enforce_boundaries",
                    "target": err.split(":")[0],
                    "description": f"Corregir import prohibido entre capas: {err}"
                })

    elif stack_id == "dotnet-hexagonal":
        program_files = [p for p in repo.glob("**/Program.cs") if "obj" not in p.parts and "bin" not in p.parts]
        if not program_files:
            steps.append({
                "step": 1,
                "title": "Crear Composition Root canónico (Program.cs)",
                "action": "scaffold",
                "target": "src/WebApi/Program.cs",
                "description": "Centralizar arranque de ASP.NET Core, middlewares RFC 7807, CORS e inyección de dependencias en Program.cs."
            })
        has_domain = any("domain" in p.name.lower() for p in repo.glob("src/*")) or any("domain" in p.name.lower() for p in repo.glob("*"))
        if not has_domain:
            steps.append({
                "step": 2,
                "title": "Separar solución en proyectos hexagonales (.Domain, .Application, .Infrastructure, .WebApi)",
                "action": "reorganize",
                "target": "src/(Domain|Application|Infrastructure|WebApi)",
                "description": "Aislar entidades en Domain (C# puro), use cases en Application, Dapper en Infrastructure y controllers en WebApi."
            })
        for err in diag.get("architecture_errors", []):
            if "Domain no permite dependencia" in err or "no debe referenciar" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Desacoplar dependencias impuras en proyecto Domain",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"Extraer transporte/SQL a adaptadores e interfaces de puertos: {err}"
                })
            elif "Application no debe importar" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Invertir dependencia en Application mediante puertos (DIP)",
                    "action": "invert_dependency",
                    "target": err.split(":")[0],
                    "description": f"Application debe depender de interfaces (Ports/I...Repository.cs) en lugar de implementaciones concretas: {err}"
                })
            elif "Thread.Sleep" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Eliminar Thread.Sleep arbitrario en pruebas",
                    "action": "fix_test_determinism",
                    "target": err.split(":")[0],
                    "description": "Reemplazar Thread.Sleep con FakeClock o sincronización asíncrona determinista."
                })

    elif stack_id == "rust-hexagonal":
        main_files = [p for p in repo.glob("**/main.rs") if "target" not in p.parts and ".git" not in p.parts]
        if not main_files:
            steps.append({
                "step": 1,
                "title": "Crear Composition Root canónico (src/main.rs o crates/api/src/main.rs)",
                "action": "scaffold",
                "target": "src/main.rs",
                "description": "Centralizar arranque del runtime Tokio, router Axum, middlewares RFC 7807 e inyección de adaptadores."
            })
        has_domain = any("domain" in p.name.lower() for p in repo.glob("crates/*")) or any("domain" in p.name.lower() for p in repo.glob("src/*")) or any("domain" in p.name.lower() for p in repo.glob("*"))
        if not has_domain:
            steps.append({
                "step": 2,
                "title": "Separar capas hexagonales (domain, application, infrastructure, api)",
                "action": "reorganize",
                "target": "src/(domain|application|infrastructure) o crates/*",
                "description": "Aislar entidades en Domain (Rust puro), use cases y puertos en Application, SQLx en Infrastructure y handlers en API."
            })
        for err in diag.get("architecture_errors", []):
            if "Domain no permite dependencia" in err or "Domain no debe" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Desacoplar dependencias impuras en capa Domain",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"Extraer transporte HTTP (Axum) o base de datos (SQLx) a adaptadores de infraestructura: {err}"
                })
            elif "Application no debe" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Invertir dependencia en Application mediante traits (DIP)",
                    "action": "invert_dependency",
                    "target": err.split(":")[0],
                    "description": f"Application debe depender de traits (out_ports) y no de adaptadores concretos de infraestructura: {err}"
                })
            elif "Infrastructure no debe acoplarse a transporte" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Desacoplar transporte HTTP de Infrastructure",
                    "action": "isolate_transport",
                    "target": err.split(":")[0],
                    "description": f"Mover handlers y tipos de transporte HTTP a la capa API: {err}"
                })
            elif "sleep" in err.lower():
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Eliminar llamadas a sleep arbitrario en pruebas",
                    "action": "fix_test_determinism",
                    "target": err.split(":")[0],
                    "description": "Reemplazar thread::sleep o tokio::time::sleep en tests con mock clock o sincronización determinista."
                })

    elif stack_id == "ios-swiftui-clean":
        has_app = any("app.swift" in p.name.lower() for p in repo.glob("**/*.swift"))
        if not has_app:
            steps.append({
                "step": 1,
                "title": "Crear Composition Root canónico (CalpilApp.swift)",
                "action": "scaffold",
                "target": "Sources/CalpilApp/CalpilApp.swift",
                "description": "Centralizar el punto de entrada de la aplicación, cableado de adaptadores e inyección de dependencias en CalpilApp.swift."
            })
        has_domain = any("calpildomain" in p.name.lower() or "domain" in p.name.lower() for p in repo.glob("Sources/*")) or any("domain" in p.name.lower() for p in repo.glob("*"))
        if not has_domain:
            steps.append({
                "step": 2,
                "title": "Separar targets modulares (CalpilDomain, CalpilData, CalpilUI, CalpilApp)",
                "action": "reorganize",
                "target": "Sources/(CalpilDomain|CalpilData|CalpilUI|CalpilApp)",
                "description": "Aislar entidades en CalpilDomain (Swift puro), adaptadores en CalpilData y vistas en CalpilUI."
            })
        for err in diag.get("architecture_errors", []):
            if "Domain no debe" in err or "dependencia externa" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Desacoplar dependencias impuras en capa Domain",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"Extraer frameworks visuales (SwiftUI/UIKit) o persistencia a adaptadores externos: {err}"
                })
            elif "UI no debe importar" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Invertir dependencia en UI consumiendo protocolos de Domain",
                    "action": "invert_dependency",
                    "target": err.split(":")[0],
                    "description": f"CalpilUI debe depender de protocolos de CalpilDomain y no directamente de adaptadores de CalpilData: {err}"
                })

    elif stack_id == "android-compose-clean":
        has_app = any("application.kt" in p.name.lower() for p in repo.glob("**/*.kt")) or any("mainactivity.kt" in p.name.lower() for p in repo.glob("**/*.kt"))
        if not has_app:
            steps.append({
                "step": 1,
                "title": "Crear Composition Root canónico (CalpilApplication.kt)",
                "action": "scaffold",
                "target": "app/src/main/java/com/calpil/template/CalpilApplication.kt",
                "description": "Centralizar la inicialización de la aplicación e inyección de dependencias en CalpilApplication.kt."
            })
        has_domain = any("domain" in p.parts for p in repo.glob("app/src/main/**"))
        if not has_domain:
            steps.append({
                "step": 2,
                "title": "Organizar paquetes según Clean Architecture (domain, data, presentation, core)",
                "action": "reorganize",
                "target": "app/src/main/java/.../(domain|data|presentation)",
                "description": "Aislar entidades en domain (Kotlin puro), DTOs y repositorios en data, y pantallas en presentation."
            })
        for err in diag.get("architecture_errors", []):
            if "Domain no debe" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Desacoplar dependencias de Android framework en Domain",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"El módulo domain debe ser Kotlin puro sin dependencias de Android SDK: {err}"
                })
            elif "Presentation no debe importar" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Invertir dependencia consumiendo casos de uso de Domain",
                    "action": "invert_dependency",
                    "target": err.split(":")[0],
                    "description": f"Presentation debe consumir casos de uso y modelos de Domain, sin acceder a DTOs ni DAOs directamente: {err}"
                })

    elif stack_id == "fn-golang":
        if not (repo / "function.go").exists():
            steps.append({
                "step": 1,
                "title": "Crear Composition Root Gen 2 (function.go)",
                "action": "scaffold",
                "target": "function.go",
                "description": "Registrar functions.HTTP o functions.CloudEvent e inicializar adaptadores en sync.Once dentro de function.go."
            })
        if not (repo / "internal" / "domain").exists() or not (repo / "internal" / "application").exists():
            steps.append({
                "step": len(steps) + 1,
                "title": "Separar capas Hexagonal Ligero (internal/domain, application, adapter)",
                "action": "reorganize",
                "target": "internal/(domain|application|adapter)",
                "description": "Aislar entidades en internal/domain (Go puro + contracts), puertos/servicios en internal/application y transporte/Firestore en internal/adapter."
            })
        for err in diag.get("architecture_errors", []):
            if "driver SQL/ORM" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Retirar drivers SQL/ORM y usar Firestore + paridad inmemory",
                    "action": "remove_sql",
                    "target": err.split(":")[0],
                    "description": f"La arquitectura serverless es 100% Firestore Native: {err}"
                })
            elif "import prohibido" in err or "dependencia transitiva prohibida" in err or "platform/adapters del core" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Desacoplar dependencias impuras en domain/application",
                    "action": "refactor_domain",
                    "target": err.split(":")[0],
                    "description": f"Extraer transporte HTTP/CloudEvent y SDKs GCP a internal/adapter: {err}"
                })
            elif "no puede importar adapter" in err or "depende transitivamente de adapter" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Invertir dependencia mediante puertos en internal/application/ports.go",
                    "action": "invert_dependency",
                    "target": err.split(":")[0],
                    "description": f"Inyectar adaptadores desde function.go contra interfaces de application: {err}"
                })
            elif "time.Sleep" in err or "time.After" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Eliminar esperas fijas en tests Go",
                    "action": "fix_test_determinism",
                    "target": err.split(":")[0],
                    "description": "Reemplazar time.Sleep/<-time.After por reloj inyectable o sincronización determinista."
                })

    elif stack_id == "golang-serverless-core":
        if not (repo / "contracts").exists():
            steps.append({
                "step": 1,
                "title": "Crear capa contracts/ en Go puro",
                "action": "scaffold",
                "target": "contracts/",
                "description": "Alojar sobres de eventos versionados, modelos de observabilidad y reglas RBAC sin SDKs GCP ni HTTP."
            })
        for err in diag.get("architecture_errors", []):
            if "núcleo compartido" in err or "no monolítico" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Extraer lógica de función fuera del núcleo compartido",
                    "action": "split_monolith",
                    "target": err.split(":")[0],
                    "description": f"Mover lógica de negocio y function.go a una Cloud Run Function dedicada (fn-*): {err}"
                })
            elif "escritura cliente abierta" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Endurecer firestore.rules a modo server-authoritative",
                    "action": "harden_firestore_rules",
                    "target": "firestore.rules",
                    "description": "Bloquear escrituras directas de cliente (allow write: if false) con el especialista firestore-rules-author."
                })
            elif "contracts" in err or "driver SQL/ORM" in err:
                steps.append({
                    "step": len(steps) + 1,
                    "title": "Restaurar pureza de contracts/ y política cero SQL",
                    "action": "refactor_contracts",
                    "target": err.split(":")[0],
                    "description": err
                })

    elif stack_id == "architecture-serverless":
        if not list((repo / "services").glob("pkg-*-core")) if (repo / "services").is_dir() else True:
            steps.append({
                "step": 1,
                "title": "Crear núcleo compartido services/pkg-<producto>-core",
                "action": "scaffold",
                "target": "services/pkg-<producto>-core",
                "description": "Centralizar contracts/, platform/, adapters/ reutilizables y firestore.rules."
            })
        if not (repo / "infra" / "stacks" / "workload").exists():
            steps.append({
                "step": len(steps) + 1,
                "title": "Crear stacks Terraform (infra/stacks/workload y shared-edge)",
                "action": "scaffold",
                "target": "infra/stacks/",
                "description": "Declarar Cloud Run Functions, IAM mínimo privilegio, observabilidad y tests .tftest.hcl."
            })
        for err in diag.get("architecture_errors", []):
            steps.append({
                "step": len(steps) + 1,
                "title": "Corregir frontera en workspace serverless",
                "action": "fix_violation",
                "target": err.split(":")[0],
                "description": err
            })

    elif stack_id == "nestjs-bff":
        if not ((repo / "src" / "main.ts").exists() or (repo / "src" / "app.module.ts").exists()):
            steps.append({
                "step": 1,
                "title": "Crear Composition Root NestJS BFF (src/main.ts y src/app.module.ts)",
                "action": "scaffold",
                "target": "src/main.ts",
                "description": "Centralizar bootstrap HTTP, CORS allowlist, Problem Details y cableado de módulos."
            })
        for err in diag.get("architecture_errors", []):
            steps.append({
                "step": len(steps) + 1,
                "title": "Restaurar frontera hexagonal del BFF",
                "action": "fix_violation",
                "target": err.split(":")[0],
                "description": err
            })

    elif stack_id == "nestjs-layered":
        if not ((repo / "src" / "main.ts").exists() or (repo / "src" / "app.module.ts").exists()):
            steps.append({
                "step": 1,
                "title": "Crear Composition Root NestJS Layered (src/main.ts y src/app.module.ts)",
                "action": "scaffold",
                "target": "src/main.ts",
                "description": "Centralizar ValidationPipe global, filtro RFC 7807 y configuración TypeORM con synchronize: false."
            })
        for err in diag.get("architecture_errors", []):
            steps.append({
                "step": len(steps) + 1,
                "title": "Corregir límite de capas o política TypeORM",
                "action": "fix_violation",
                "target": err.split(":")[0],
                "description": err
            })

    if not steps:
        # Un stack sin plan propio (o un incumplimiento que su plan no cubre) devolvia
        # "hace falta refactorizar" con cero pasos. El plan generico sale de lo que el
        # verificador midio: un paso por hallazgo, contra las reglas de ese stack.
        reglas = ", ".join(cargar_manifest(stack_id).get("normative", {}).get("rules", [])) or "reglas del stack"
        for i, hallazgo in enumerate(diag.get("findings") or
                                     ["El verificador reporta incumplimiento: corre stack.py verificar --repo <ruta>"], 1):
            steps.append({
                "step": i,
                "title": "Corregir incumplimiento de la normativa del stack",
                "action": "fix_violation",
                "target": f"assets/stacks/{stack_id}/rules ({reglas})",
                "description": str(hallazgo),
            })

    return {
        "needed": True,
        "stack": stack_id,
        "repo": str(repo),
        "steps": steps,
        "recommendation": "Ejecutar refactorizacion mediante Vertical Slices usando el Modo Pair interactivo."
    }


def ejecutar_scaffolding(repo: Path, stack_id: str | None = None) -> list[str]:
    """Crea la estructura de carpetas y archivos base requeridos si faltan."""
    repo = repo.resolve()
    if not stack_id:
        det = detectar_stack_directorio(repo)
        stack_id = det["stack"]

    creados = []
    if stack_id == "golang-hexagonal":
        carpetas = [
            repo / "cmd" / "server",
            repo / "internal" / "platform" / "config",
            repo / "internal" / "platform" / "middleware",
            repo / "internal" / "platform" / "health",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        main_go = repo / "cmd" / "server" / "main.go"
        if not main_go.exists():
            main_go.write_text("""package main

import (
\t"context"
\t"log/slog"
\t"net/http"
\t"os"
\t"os/signal"
\t"syscall"
\t"time"
)

func main() {
\tlogger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
\tslog.SetDefault(logger)

\tslog.Info("iniciando servidor", "stack", "calpil-golang-hexagonal")

\tmux := http.NewServeMux()
\tmux.HandleFunc("GET /health", func(w http.ResponseWriter, r *http.Request) {
\t\tw.WriteHeader(http.StatusOK)
\t\t_, _ = w.Write([]byte(`{"status":"ok"}`))
\t})

\tsrv := &http.Server{
\t\tAddr:         ":8080",
\t\tHandler:      mux,
\t\tReadTimeout:  5 * time.Second,
\t\tWriteTimeout: 10 * time.Second,
\t}

\tctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
\tdefer stop()

\tgo func() {
\t\tif err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
\t\t\tslog.Error("error en servidor", "error", err)
\t\t\tos.Exit(1)
\t\t}
\t}()

\t<-ctx.Done()
\tslog.Info("deteniendo servidor...")
}
""", encoding="utf-8")
            creados.append(str(main_go.relative_to(repo)))

    elif stack_id == "angular-product":
        carpetas = [
            repo / "src" / "app" / "core",
            repo / "src" / "app" / "shared",
            repo / "src" / "app" / "features",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))
        # Composition root standalone: sin `app.routes.ts` el verificador fallaba.
        _escribir_si_falta(repo, {
            "src/app/app.routes.ts": "import { Routes } from '@angular/router';\n\nexport const routes: Routes = [];\n",
            "src/app/app.config.ts": ("import { ApplicationConfig } from '@angular/core';\n"
                                      "import { provideRouter } from '@angular/router';\n\n"
                                      "import { routes } from './app.routes';\n\n"
                                      "export const appConfig: ApplicationConfig = {\n"
                                      "  providers: [provideRouter(routes)],\n"
                                      "};\n"),
        }, creados)

    elif stack_id == "nextjs-product":
        # App Router: el layout raiz y la pagina de inicio son Server Components.
        for c in (repo / "src" / "features", repo / "src" / "shared"):
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))
        _escribir_si_falta(repo, {
            "src/app/layout.tsx": ("export default function RootLayout({\n"
                                   "  children,\n"
                                   "}: {\n"
                                   "  children: React.ReactNode;\n"
                                   "}) {\n"
                                   "  return (\n"
                                   "    <html lang=\"es\">\n"
                                   "      <body>{children}</body>\n"
                                   "    </html>\n"
                                   "  );\n"
                                   "}\n"),
            "src/app/page.tsx": "export default function Page() {\n  return <main />;\n}\n",
        }, creados)

    elif stack_id in ("dotnet-layered", "dotnet-mvc"):
        _scaffold_dotnet_proyecto_unico(repo, stack_id, creados)

    elif stack_id == "dotnet-hexagonal":
        carpetas = [
            repo / "src" / "Domain",
            repo / "src" / "Application",
            repo / "src" / "Infrastructure",
            repo / "src" / "WebApi",
            repo / "tests" / "Domain.Tests",
            repo / "tests" / "Application.Tests",
            repo / "tests" / "WebApi.Tests",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        program_cs = repo / "src" / "WebApi" / "Program.cs"
        existing_program = [p for p in repo.glob("**/Program.cs") if "obj" not in p.parts and "bin" not in p.parts]
        if not program_cs.exists() and not existing_program:
            program_cs.write_text("""var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();

var app = builder.Build();

app.Use(async (context, next) =>
{
    context.Response.Headers.Append("X-Content-Type-Options", "nosniff");
    context.Response.Headers.Append("X-Frame-Options", "DENY");
    context.Response.Headers.Append("Referrer-Policy", "no-referrer");
    context.Response.Headers.Append("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'");
    await next();
});

app.MapGet("/health", () => Results.Ok(new { status = "ok" }));
app.MapControllers();

app.Run();
""", encoding="utf-8")
            creados.append(str(program_cs.relative_to(repo)))

    elif stack_id == "rust-hexagonal":
        carpetas = [
            repo / "src" / "domain",
            repo / "src" / "application",
            repo / "src" / "infrastructure",
            repo / "tests",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        cargo_toml = repo / "Cargo.toml"
        if not cargo_toml.exists():
            cargo_toml.write_text("""[package]
name = "calpil_rust_service"
version = "0.1.0"
edition = "2021"

[dependencies]
axum = "0.8"
tokio = { version = "1.40", features = ["full"] }
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
tower-http = { version = "0.6", features = ["cors", "trace"] }
tracing = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter"] }

[dev-dependencies]
tower = { version = "0.5", features = ["util"] }
http-body-util = "0.1"
""", encoding="utf-8")
            creados.append(str(cargo_toml.relative_to(repo)))

        main_rs = repo / "src" / "main.rs"
        existing_main = [p for p in repo.glob("**/main.rs") if "target" not in p.parts and ".git" not in p.parts]
        if not main_rs.exists() and not existing_main:
            main_rs.write_text("""use axum::{routing::get, Json, Router};
use serde_json::{json, Value};
use std::net::SocketAddr;

#[tokio::main]
async fn main() {
    tracing_subscriber::fmt::init();

    let app = Router::new()
        .route("/health", get(health_handler));

    let addr = SocketAddr::from(([0, 0, 0, 0], 8080));
    let listener = tokio::net::TcpListener::bind(addr).await.unwrap();
    axum::serve(listener, app).await.unwrap();
}

async fn health_handler() -> Json<Value> {
    Json(json!({ "status": "ok" }))
}
""", encoding="utf-8")
            creados.append(str(main_rs.relative_to(repo)))

    elif stack_id == "ios-swiftui-clean":
        carpetas = [
            repo / "Sources" / "CalpilDomain" / "Models",
            repo / "Sources" / "CalpilDomain" / "Repositories",
            repo / "Sources" / "CalpilDomain" / "UseCases",
            repo / "Sources" / "CalpilDomain" / "Errors",
            repo / "Sources" / "CalpilData" / "Repositories",
            repo / "Sources" / "CalpilData" / "Network",
            repo / "Sources" / "CalpilData" / "DTOs",
            repo / "Sources" / "CalpilUI" / "Features",
            repo / "Sources" / "CalpilUI" / "Core",
            repo / "Sources" / "CalpilApp",
            repo / "Tests" / "CalpilDomainTests",
            repo / "Tests" / "CalpilDataTests",
            repo / "Tests" / "CalpilPresentationTests",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        package_swift = repo / "Package.swift"
        if not package_swift.exists():
            package_swift.write_text("""// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "CalpilApp",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [
        .library(name: "CalpilDomain", targets: ["CalpilDomain"]),
        .library(name: "CalpilData", targets: ["CalpilData"]),
        .library(name: "CalpilUI", targets: ["CalpilUI"]),
    ],
    targets: [
        .target(name: "CalpilDomain"),
        .target(name: "CalpilData", dependencies: ["CalpilDomain"]),
        .target(name: "CalpilUI", dependencies: ["CalpilDomain"]),
        .target(name: "CalpilApp", dependencies: ["CalpilDomain", "CalpilData", "CalpilUI"]),
        .testTarget(name: "CalpilDomainTests", dependencies: ["CalpilDomain"]),
    ]
)
""", encoding="utf-8")
            creados.append(str(package_swift.relative_to(repo)))

        app_swift = repo / "Sources" / "CalpilApp" / "CalpilApp.swift"
        if not app_swift.exists():
            app_swift.write_text("""import SwiftUI
import CalpilDomain
import CalpilData
import CalpilUI

@main
struct CalpilApp: App {
    var body: some Scene {
        WindowGroup {
            Text("CALPIL iOS SwiftUI Clean Architecture")
        }
    }
}
""", encoding="utf-8")
            creados.append(str(app_swift.relative_to(repo)))

    elif stack_id == "android-compose-clean":
        carpetas = [
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "core" / "ui" / "theme",
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "core" / "network",
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "features" / "workitems" / "domain" / "model",
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "features" / "workitems" / "domain" / "repository",
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "features" / "workitems" / "domain" / "usecases",
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "features" / "workitems" / "data" / "repository",
            repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "features" / "workitems" / "presentation",
            repo / "app" / "src" / "test" / "java" / "com" / "calpil" / "template",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        app_kt = repo / "app" / "src" / "main" / "java" / "com" / "calpil" / "template" / "CalpilApplication.kt"
        if not app_kt.exists():
            app_kt.write_text("""package com.calpil.template

class CalpilApplication {
    fun onCreate() {
        // Composition Root: inicialización de dependencias
    }
}
""", encoding="utf-8")
            creados.append(str(app_kt.relative_to(repo)))

    elif stack_id == "fn-golang":
        carpetas = [
            repo / "cmd" / "local",
            repo / "internal" / "domain",
            repo / "internal" / "application",
            repo / "internal" / "adapter" / "in" / "http",
            repo / "internal" / "adapter" / "out" / "persistence",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        fn_go = repo / "function.go"
        if not fn_go.exists():
            fn_go.write_text("""package function

import (
\t"net/http"
\t"sync"

\t"github.com/GoogleCloudPlatform/functions-framework-go/functions"
)

var (
\tinitOnce sync.Once
\thandler  http.Handler
)

func init() {
\tfunctions.HTTP("ServiceAPI", ServiceAPI)
}

func ServiceAPI(w http.ResponseWriter, r *http.Request) {
\tinitOnce.Do(func() {
\t\tmux := http.NewServeMux()
\t\tmux.HandleFunc("GET /health", func(w http.ResponseWriter, _ *http.Request) {
\t\t\tw.Header().Set("Content-Type", "application/json")
\t\t\tw.WriteHeader(http.StatusOK)
\t\t\t_, _ = w.Write([]byte(`{"status":"ok"}`))
\t\t})
\t\thandler = mux
\t})
\thandler.ServeHTTP(w, r)
}
""", encoding="utf-8")
            creados.append(str(fn_go.relative_to(repo)))
        _go_mod_minimo(repo, stack_id, creados)

    elif stack_id == "golang-serverless-core":
        carpetas = [
            repo / "contracts",
            repo / "platform",
            repo / "adapters" / "firestore",
            repo / "adapters" / "inmemory",
            repo / "adapters" / "pubsub",
            repo / "adapters" / "cloudtasks",
            repo / "adapters" / "logging",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

        fs_rules = repo / "firestore.rules"
        if not fs_rules.exists():
            fs_rules.write_text("""rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /{document=**} {
      allow read, write: if false;
    }
  }
}
""", encoding="utf-8")
            creados.append(str(fs_rules.relative_to(repo)))
        _go_mod_minimo(repo, stack_id, creados)

    elif stack_id == "architecture-serverless":
        # El nucleo y una funcion con el scaffold de su propio stack: con solo carpetas
        # vacias el verificador del workspace fallaba ("No se encontraron funciones") y el
        # arranque siguiente creaba la #0 por un servicio recien nacido.
        for sub, sub_stack in (("services/pkg-app-core", "golang-serverless-core"),
                               ("services/fn-app-api", "fn-golang")):
            creados += [f"{sub}/{c}" for c in ejecutar_scaffolding(repo / sub, sub_stack)]
        carpetas = [
            repo / "infra" / "modules" / "cloud-run-function",
            repo / "infra" / "modules" / "observability",
            repo / "infra" / "stacks" / "workload" / "tests",
            repo / "infra" / "stacks" / "shared-edge" / "tests",
            repo / "frontend" / "scripts",
            repo / "frontend" / "src",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))

    elif stack_id == "nestjs-bff":
        carpetas = [
            repo / "src" / "bff-proxy" / "domain",
            repo / "src" / "bff-proxy" / "application" / "ports" / "in",
            repo / "src" / "bff-proxy" / "application" / "ports" / "out",
            repo / "src" / "bff-proxy" / "application" / "services",
            repo / "src" / "bff-proxy" / "adapter" / "in" / "http",
            repo / "src" / "bff-proxy" / "adapter" / "out" / "http",
            repo / "src" / "bff-proxy" / "adapter" / "out" / "service-registry",
            repo / "src" / "bootstrap",
            repo / "src" / "platform",
            repo / "test",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))
        _nest_composition_root(repo, creados)

    elif stack_id == "nestjs-layered":
        carpetas = [
            repo / "src" / "platform" / "database" / "migrations",
            repo / "test",
        ]
        for c in carpetas:
            if not c.exists():
                c.mkdir(parents=True, exist_ok=True)
                creados.append(str(c.relative_to(repo)))
        _nest_composition_root(repo, creados)

    return creados


def _go_mod_minimo(repo: Path, stack_id: str, creados: list[str]) -> None:
    """`go.mod` con el nombre de la carpeta y la version minima del stack, si falta.

    Sin el, la carpeta no se reconoce como repo Go y el verificador no mide las
    dependencias transitivas. Las dependencias las resuelve `go mod tidy`.
    """
    gomod = repo / "go.mod"
    if gomod.exists():
        return
    minima = str(cargar_manifest(stack_id).get("security_audit", {}).get("minimum_version") or "")
    version = ".".join(minima.split(".")[:2])
    gomod.write_text(f"module {repo.name}\n" + (f"\ngo {version}\n" if version else ""), encoding="utf-8")
    creados.append(str(gomod.relative_to(repo)))


def _nest_composition_root(repo: Path, creados: list[str]) -> None:
    """`nest-cli.json`, `src/main.ts` y `src/app.module.ts`, si faltan.

    Los verificadores NestJS exigen el composition root: sin el, el scaffold de
    `crear-servicio` fallaba su propio verificador y el arranque siguiente creaba la #0.
    """
    archivos = {
        "nest-cli.json": ('{\n  "$schema": "https://json.schemastore.org/nest-cli",\n'
                          '  "collection": "@nestjs/schematics",\n  "sourceRoot": "src"\n}\n'),
        "src/app.module.ts": "import { Module } from '@nestjs/common';\n\n@Module({})\nexport class AppModule {}\n",
        "src/main.ts": ("import { NestFactory } from '@nestjs/core';\n"
                        "import { AppModule } from './app.module';\n\n"
                        "async function bootstrap(): Promise<void> {\n"
                        "  const app = await NestFactory.create(AppModule);\n"
                        "  app.setGlobalPrefix('api/v1');\n"
                        "  await app.listen(process.env.PORT ?? 3000);\n"
                        "}\n\n"
                        "void bootstrap();\n"),
    }
    _escribir_si_falta(repo, archivos, creados)


def _escribir_si_falta(repo: Path, archivos: dict[str, str], creados: list[str]) -> None:
    """Escribe cada archivo `rel -> contenido` que no exista; lo que ya esta no se toca."""
    for rel, contenido in archivos.items():
        destino = repo / rel
        if not destino.exists():
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(contenido, encoding="utf-8")
            creados.append(rel)


def _proyecto_dotnet(repo: Path, sufijo: str) -> str:
    """Nombre de proyecto .NET desde la carpeta: `ms-pagos` + `Api` -> `MsPagosApi`."""
    base = "".join(p[:1].upper() + p[1:] for p in re.split(r"[^A-Za-z0-9]+", repo.name) if p) or "App"
    if base[0].isdigit():
        base = "App" + base
    return base if base.lower().endswith(sufijo.lower()) else base + sufijo


def _scaffold_dotnet_proyecto_unico(repo: Path, stack_id: str, creados: list[str]) -> None:
    """Un proyecto ASP.NET Core en `src/<Proyecto>/` con su `Program.cs`, para layered y MVC.

    Sin `Program.cs` los dos verificadores fallaban ("Composition root ausente") y el
    arranque siguiente creaba la #0 por un servicio recien creado. `Directory.Build.props`
    en la raiz fija el TargetFramework (la minima del stack) y es la marca que la
    deteccion busca en la raiz. layered nombra el proyecto `*Api` (su senal propia);
    MVC no puede terminar en `Api`, porque eso lo descarta, y trae sus vistas.
    """
    existentes = [p for p in repo.glob("**/Program.cs") if not {"bin", "obj"} & set(p.parts)]
    if existentes:
        return
    minima = str(cargar_manifest(stack_id).get("security_audit", {}).get("minimum_version") or "10.0.0")
    tfm = "net" + ".".join(minima.split(".")[:2])
    mvc = stack_id == "dotnet-mvc"
    proyecto = _proyecto_dotnet(repo, "Web" if mvc else "Api")
    src = f"src/{proyecto}"
    carpetas = ([f"{src}/Controllers", f"{src}/Models", f"{src}/Services", f"{src}/Platform", f"{src}/wwwroot"]
                if mvc else [f"{src}/Platform", "db/migrations"]) + [f"tests/{proyecto}.Tests"]
    for rel in carpetas:
        if not (repo / rel).exists():
            (repo / rel).mkdir(parents=True, exist_ok=True)
            creados.append(rel)
    if mvc:
        program = """var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllersWithViews();

var app = builder.Build();

if (!app.Environment.IsDevelopment())
{
    app.UseHsts();
}

app.Use(async (context, next) =>
{
    context.Response.Headers.Append("Content-Security-Policy", "default-src 'self'; frame-ancestors 'none'");
    context.Response.Headers.Append("X-Content-Type-Options", "nosniff");
    await next();
});

app.UseHttpsRedirection();
app.UseRouting();
app.UseAuthorization();

app.MapStaticAssets();
app.MapControllerRoute(
    name: "default",
    pattern: "{controller=Home}/{action=Index}/{id?}");

app.Run();
"""
    else:
        program = """var builder = WebApplication.CreateBuilder(args);

builder.Services.AddControllers();
builder.Services.AddProblemDetails();

var app = builder.Build();

app.UseExceptionHandler();
app.UseStatusCodePages();
app.MapControllers();

app.Run();
"""
    archivos = {
        "Directory.Build.props": ("<Project>\n  <PropertyGroup>\n"
                                  f"    <TargetFramework>{tfm}</TargetFramework>\n"
                                  "    <Nullable>enable</Nullable>\n"
                                  "    <ImplicitUsings>enable</ImplicitUsings>\n"
                                  "  </PropertyGroup>\n</Project>\n"),
        f"{src}/{proyecto}.csproj": '<Project Sdk="Microsoft.NET.Sdk.Web">\n</Project>\n',
        f"{src}/Program.cs": program,
    }
    if mvc:
        archivos[f"{src}/Views/_ViewImports.cshtml"] = (
            f"@using {proyecto}\n@addTagHelper *, Microsoft.AspNetCore.Mvc.TagHelpers\n")
    _escribir_si_falta(repo, archivos, creados)


# ---------------------------------------------------------------------------
# 6. Auto-Normalización Nivel 1 y Creación de Feature #0 para Nivel 2
# ---------------------------------------------------------------------------

def auto_normalizar_y_asegurar_cumplimiento(
    repo_root: Path,
    data: dict | None = None,
    auto_normalizar_nivel_1: bool = True
) -> dict[str, Any]:
    """Auto-normaliza Nivel 1 (reglas/skills) y crea Feature #0 prioritaria para Nivel 2 (arquitectura)."""
    repo_root = repo_root.resolve()
    destinos = detectar_todos_los_destinos(repo_root)
    st_calpil = [d for d in destinos if d["stack"] != "generico"]

    resultado: dict[str, Any] = {
        "destinos": len(st_calpil),
        "nivel_1_acciones": [],
        "nivel_2_violaciones": [],
        "f0_creada": False,
        "f0_id": None,
        "bloqueos_activados": False,
    }

    if not st_calpil:
        return resultado

    p_paths = None
    try:
        from comun import paths as get_paths, load_backlog, save_backlog, now_iso, bitacora
        p_paths = get_paths(repo_root)
        if data is None and p_paths["backlog"].exists():
            data = load_backlog(p_paths)
    except Exception:
        p_paths = None

    # Las reglas del proyecto valen para todos sus repos, tambien los que viven fuera de la raiz.
    rules_proj = (data.get("rules") or {}) if isinstance(data, dict) else None
    try:
        import arquitectura_proyecto
        perfil_arq = arquitectura_proyecto.perfil_activo(rules_proj)
        if perfil_arq:
            proyecto_nom = str(data.get("project") or repo_root.name) if isinstance(data, dict) else repo_root.name
            reglas_perf = arquitectura_proyecto.sincronizar_regla_multi_llm(repo_root, perfil_arq, proyecto_nom)
            if reglas_perf:
                resultado["nivel_1_acciones"].append(
                    f"Regla de arquitectura `{perfil_arq}` sincronizada en {repo_root.name}: {', '.join(reglas_perf)}."
                )
    except Exception:
        pass

    violadores: list[dict[str, Any]] = []
    pendientes_por_repo: list[tuple[Path, int]] = []
    for d in st_calpil:
        target_path = Path(d["path"])
        stack_id = d["stack"]
        try:
            diag = verificar_cumplimiento(target_path, stack_id, rules=rules_proj)
        except ValueError as exc:
            # No se instala nada con una regla que no se entiende, y se dice.
            resultado["nivel_1_acciones"].append(f"[!] {target_path.name}: {exc}. No se normaliza.")
            continue

        # -------------------------------------------------------------
        # Nivel 1: Entorno y Metadatos (.claude/rules, .agents/rules, .gemini/rules, skills, AGENTS.md)
        # -------------------------------------------------------------
        if (not diag["rules_ok"] or not diag["skills_ok"] or not diag["multi_llm_ready"]
                or diag["copias_viejas"] or diag["copias_faltantes"]):
            if auto_normalizar_nivel_1:
                norm_res = normalizar_repositorio(target_path, stack_id, dry_run=False, rules=rules_proj,
                                                  conservar_versionadas=True)
                acciones = norm_res.get("actions", norm_res.get("actions_taken", []))
                if acciones:
                    actualizadas = sum(a.startswith("Actualizada") for a in acciones)
                    instaladas = len(acciones) - actualizadas
                    partes = ([f"{instaladas} elementos instalados"] if instaladas else []) + \
                             ([f"{actualizadas} copias viejas actualizadas"] if actualizadas else [])
                    msg = f"Auto-normalizado Nivel 1 en {target_path.name} ({d['name']}): {', '.join(partes)}."
                    resultado["nivel_1_acciones"].append(msg)
                for aviso in norm_res.get("warnings", []):
                    if not norm_res.get("conservadas") or "se conservan" not in aviso:
                        resultado["nivel_1_acciones"].append(f"[i] {target_path.name}: {aviso}")
                if norm_res.get("pendientes"):
                    pendientes_por_repo.append((target_path, len(norm_res["pendientes"])))
                # Re-verificar tras normalizar
                diag = verificar_cumplimiento(target_path, stack_id, rules=rules_proj)
        if diag.get("copias_sin_declarar"):
            n = len(diag["copias_sin_declarar"])
            resultado["nivel_1_acciones"].append(
                f"[!] {target_path.name}: {n} copia(s) del stack editada(s) por el proyecto sin declarar "
                f"({', '.join(diag['copias_sin_declarar'][:3])}{'...' if n > 3 else ''}). Se conservan, pero "
                "stack.py verificar no pasa: el usuario las declara (stack.py declarar-edicion --yes --por) "
                "o se adopta la plantilla (stack.py normalizar --reemplazar).")

        desplazado = diag.get("stack_desplazado")
        if desplazado:
            resultado["nivel_1_acciones"].append(
                f"[!] {target_path.name}: {aviso_stack_desplazado(target_path, desplazado)}.")

        # -------------------------------------------------------------
        # Nivel 2: Código Fuente / Arquitectura (check-architecture.py)
        # -------------------------------------------------------------
        if not diag["architecture_ok"]:
            errores_arq = list(diag["architecture_errors"]) or [
                f"verificador de arquitectura {stack_id} fallo sin detalle"
            ]
            resultado["nivel_2_violaciones"].extend([
                f"{target_path.name} [{stack_id}]: {err}" for err in errores_arq
            ])
            violadores.append({"repo": target_path, "stack": stack_id, "nombre": d["name"],
                               "errores": errores_arq})

    if pendientes_por_repo:
        # Una copia vieja que el repo versiona no se reescribe sola: quedaria como cambio
        # sin commit en el checkout principal, y close no integra sobre un arbol con cambios.
        nombres = ", ".join(f"{r.name} ({n})" for r, n in pendientes_por_repo[:6])
        resultado["nivel_1_acciones"].append(
            f"[!] {len(pendientes_por_repo)} repo(s) con copias viejas de rules, skills o validadores "
            f"que versionan: {nombres}{'...' if len(pendientes_por_repo) > 6 else ''}. No se "
            "actualizan solas (quedarian sin commit). En cada uno: stack.py normalizar --repo <ruta> "
            "y commit. Mientras tanto el brief entrega la plantilla vigente.")
    resultado["copias_pendientes"] = [str(r) for r, _ in pendientes_por_repo]
    for det in repos_sin_declarar(repo_root):
        resultado["nivel_1_acciones"].append(
            f"[!] {Path(det['path']).name} ({det['stack']}) es un repo dentro del proyecto que no esta "
            "declarado en harness/grafos.json: no se normaliza ni se mide. Declaralo como raiz, o "
            f"instala su norma: stack.py normalizar --repo {shlex.quote(det['path'])}")

    # Con el trinquete adoptado (arquitectura.py) lo heredado se mide y solo baja:
    # no se crea la #0 ni se bloquea el backlog entero.
    if (violadores and data is not None and p_paths is not None
            and not (p_paths["harness"] / "arquitectura-base.json").is_file()):
        _asegurar_feature_cero(p_paths, data, violadores, resultado)

    return resultado


def _bloquear_por_feature_cero(feats: list[dict]) -> None:
    for other in feats:
        if str(other.get("id")) != "0" and other.get("status") not in ("done", "superseded"):
            reqs = other.get("requiere") or []
            if isinstance(reqs, (str, int)):
                reqs = [reqs]
            if 0 not in reqs and "#0" not in reqs:
                reqs.append(0)
                other["requiere"] = reqs


def _ruta_para_comando(root: Path, repo: Path) -> str:
    """Como nombrar el repo en un comando de AC: `.` si es la raiz, relativa si
    cuelga de ella, absoluta si vive fuera."""
    root, repo = root.resolve(), repo.resolve()
    if repo == root:
        return "."
    try:
        return shlex.quote(repo.relative_to(root).as_posix())
    except ValueError:
        return shlex.quote(str(repo))


def _spec_feature_cero(nombre: str, root: Path, violadores: list[dict]) -> str:
    """Spec de la #0: un AC de arquitectura y uno de tests POR REPO con violaciones.

    Los comandos tienen que correr tal cual desde el proyecto. Antes el del
    verificador iba por una ruta relativa a la skill (`assets/stacks/...`), que
    desde el proyecto no existe, y el de tests era `go test ./...` para cualquier
    stack. `$PY` y `$H` los exporta el arnes en cada llamada (entorno.py).
    """
    contexto, acs, n = [], [], 0
    for v in violadores:
        repo, sid = v["repo"], v["stack"]
        manifest = cargar_manifest(sid)
        ruta = _ruta_para_comando(root, repo)
        contexto.append(f"### `{repo.name}` ({manifest.get('name', sid)}): {len(v['errores'])} violaciones")
        contexto += [f"- {err}" for err in v["errores"][:15]]
        if len(v["errores"]) > 15:
            contexto.append(f"- ... y {len(v['errores']) - 15} mas (`stack.py arquitectura --repo {ruta}`)")
        contexto.append("")
        n += 1
        acs.append(f"- AC-{n} [costura: integracion]: en `{repo.name}`, el verificador de arquitectura de "
                   f"{sid} termina con exit 0 y cero violaciones.")
        acs.append(f'  Comando: `"$PY" "$H/stack.py" arquitectura --repo {ruta} --stack {sid}`')
        tests = manifest.get("runners", {}).get("test_command")
        n += 1
        acs.append(f"- AC-{n} [costura: integracion]: en `{repo.name}`, la suite de pruebas pasa sin "
                   "regresiones respecto a la base.")
        if tests:
            acs.append(f"  Comando: `{tests}`" if ruta == "." else f"  Comando: `(cd {ruta} && {tests})`")
        # Sin comando de tests declarado en el stack, el AC queda sin comando: lo
        # verifica el reviewer. Un comando de otro stack daria rojo o verde falsos.
    fuera = [v["repo"].name for v in violadores if _ruta_para_comando(root, v["repo"]) != "."]
    aviso = ("\n> **Antes de aprobar este spec.** Estos comandos miden el checkout de cada repo. Si\n"
             "> el trabajo se hace en worktrees, cambia cada ruta por la del worktree de ese repo\n"
             f"> ({', '.join(fuera)}) y registralos con `worktree.py register`: un AC medido sobre\n"
             "> otro arbol no dice nada del codigo de la feature.\n") if fuera else ""
    return f"""# Spec - Feature #0: {nombre}

Estado: draft

## Contexto

Normalización arquitectónica obligatoria. El verificador de arquitectura detectó
violaciones en {len(violadores)} repo(s) del proyecto. Esta feature es un prerrequisito
antes de implementar cualquier feature de negocio.
{aviso}
{chr(10).join(contexto).rstrip()}

## Criterios de aceptacion

{chr(10).join(acs)}

## Plan vertical

- Paso 1: Por repo, identificar los módulos y archivos con las violaciones listadas arriba.
- Paso 2: Escribir tests de caracterización en la costura pública antes de mover código.
- Paso 3: Extraer las capas que exige el stack de cada repo, desacoplando dependencias indebidas.
- Paso 4: Re-ejecutar el verificador y la suite de cada repo hasta el verde, sin regresiones.

## Fuera de alcance

Nuevas funcionalidades de negocio. Esta feature es estrictamente refactorización y alineación arquitectónica.
"""


def _asegurar_feature_cero(p_paths: dict, data: dict, violadores: list[dict],
                           resultado: dict[str, Any]) -> None:
    """Crea la #0 para TODOS los repos con violaciones, o suma los nuevos a la que ya esta abierta.

    Antes la #0 salia del primer repo con violaciones: cubria un solo stack, y no
    declaraba a que repos aplica, asi que su brief no traia las reglas del stack
    que habia que normalizar.
    """
    from comun import bitacora, now_iso, save_backlog, spec_path
    feats = data.get("features", [])
    f0 = next((x for x in feats if str(x.get("id")) == "0"), None)
    nombres = [v["repo"].name for v in violadores]

    if f0 is not None:
        if f0.get("status") == "done":
            return
        declarados = list(f0.get("microservicios") or [])
        nuevos = [n for n in nombres if n not in declarados]
        if nuevos and f0.get("is_architecture_norm"):
            # El spec ya escrito no se reescribe: el leader decide si es una enmienda.
            f0["microservicios"] = declarados + nuevos
            f0["stacks"] = sorted(set(f0.get("stacks") or ([f0["stack"]] if f0.get("stack") else []))
                                  | {v["stack"] for v in violadores})
            bitacora(p_paths, f"Feature #0: se suman repos con violaciones: {', '.join(nuevos)}")
        _bloquear_por_feature_cero(feats)
        resultado["bloqueos_activados"] = True
        resultado["f0_id"] = 0
        save_backlog(p_paths, data)
        return

    stacks = sorted({v["stack"] for v in violadores})
    nombre = (f"normalizacion-arquitectura-{stacks[0]}" if len(stacks) == 1
              else "normalizacion-arquitectura")
    total = sum(len(v["errores"]) for v in violadores)
    f0 = {
        "id": 0,
        "name": nombre,
        "description": (f"Normalización y alineación arquitectónica de {', '.join(nombres)} "
                        f"({total} violaciones detectadas por check-architecture.py)"),
        "status": "todo",
        "kind": "refactor",
        "created_at": now_iso(),
        "stack": stacks[0],
        "stacks": stacks,
        # Los repos a normalizar: de aqui saca el brief el stack y las reglas de cada uno.
        "microservicios": nombres,
        "is_architecture_norm": True,
    }
    feats.insert(0, f0)
    resultado["f0_creada"] = True
    resultado["f0_id"] = 0
    _bloquear_por_feature_cero(feats)
    resultado["bloqueos_activados"] = True
    save_backlog(p_paths, data)
    bitacora(p_paths, "creada Feature #0 de normalización arquitectónica obligatoria para "
             + ", ".join(nombres))

    spec_file = spec_path(p_paths, f0)
    if not spec_file.exists():
        spec_file.parent.mkdir(parents=True, exist_ok=True)
        spec_file.write_text(_spec_feature_cero(nombre, p_paths["root"], violadores), encoding="utf-8")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _run_cmd(cmd: list[str], cwd: Path | None = None, timeout: int | None = None) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
            cwd=str(cwd) if cwd else None,
            timeout=timeout
        )
        return proc.returncode, proc.stdout
    except subprocess.TimeoutExpired:
        return 124, f"Comando excedió el timeout de {timeout}s: {' '.join(cmd)}"
    except Exception as exc:
        return 1, str(exc)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description="Gestor de Stacks Tecnologicos CALPIL (Harness Flow)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    # detectar
    p_det = sub.add_parser("detectar", help="Detecta el stack de un repositorio o proyecto multi-repo")
    p_det.add_argument("--repo", default=".", help="Ruta del repositorio o proyecto")
    p_det.add_argument("--json", action="store_true", help="Salida en formato JSON")

    # verificar
    p_ver = sub.add_parser("verificar", help="Verifica cumplimiento de rules, skills, arquitectura y testing")
    p_ver.add_argument("--repo", default=".", help="Ruta del repositorio")
    p_ver.add_argument("--stack", default=None, help="Forzar stack especifico")
    p_ver.add_argument("--json", action="store_true", help="Salida en formato JSON")

    # normalizar
    p_norm = sub.add_parser("normalizar", help="Instala/sincroniza rules, skills y AGENTS.md multi-LLM")
    p_norm.add_argument("--repo", default=".", help="Ruta del repositorio")
    p_norm.add_argument("--stack", default=None, help="Forzar stack especifico")
    p_norm.add_argument("--dry-run", action="store_true", help="Solo simular cambios")
    p_norm.add_argument("--reemplazar", action="store_true",
                        help="Cambia por la plantilla tambien las copias que el proyecto edito (decision del usuario)")

    # declarar-edicion
    p_dec = sub.add_parser("declarar-edicion",
                           help="El usuario declara intencional la edicion de una copia del stack (verificar "
                                "deja de contarla como hallazgo)")
    p_dec.add_argument("--repo", default=".", help="Ruta del repositorio")
    p_dec.add_argument("--stack", default=None, help="Forzar stack especifico")
    p_dec.add_argument("--copia", action="append", default=[],
                       help="ruta de la copia, como la lista stack.py verificar (se repite)")
    p_dec.add_argument("--todas", action="store_true", help="todas las copias editadas sin declarar")
    p_dec.add_argument("--motivo", help="por que la edicion es intencional")
    p_dec.add_argument("--yes", action="store_true", help="el SI del usuario")
    p_dec.add_argument("--por", help="nombre del usuario que lo decidio")

    # auditar
    p_aud = sub.add_parser("auditar", help="Audita versiones del stack, vulnerabilidades (CVEs) y fuentes Context7/Oficiales")
    p_aud.add_argument("--repo", default=".", help="Ruta del repositorio")
    p_aud.add_argument("--stack", default=None, help="Forzar stack especifico")
    p_aud.add_argument("--dast", action="store_true", help="Ejecuta escaneo dinámico DAST con OWASP ZAP (zaproxy/zap-stable)")
    p_aud.add_argument("--openapi", default=None, help="Ruta al archivo openapi.json/yaml para escaneo DAST de API")
    p_aud.add_argument("--target-url", default=None, help="URL objetivo para escaneo DAST (default: http://localhost:8080)")
    p_aud.add_argument("--json", action="store_true", help="Salida en formato JSON")
    p_aud.add_argument("--feature", help="Registra el resultado en la feature: gate.py close lo exige si su diff "
                                         "toco manifiestos o lockfiles. Correlo desde la raiz del proyecto")
    p_aud.add_argument("--aceptar", metavar="MOTIVO",
                       help="con --feature: el USUARIO acepta cerrar con una auditoria que no salio limpia "
                            "(vulnerabilidad heredada, sin escaner en esta maquina). Exige --yes --por")
    p_aud.add_argument("--yes", action="store_true", help="el SI del usuario para --aceptar")
    p_aud.add_argument("--por", help="nombre del usuario que acepto")

    # refactorizar
    p_ref = sub.add_parser("refactorizar", help="Planifica o ejecuta scaffolding para alinear con la arquitectura")
    p_ref.add_argument("--repo", default=".", help="Ruta del repositorio")
    p_ref.add_argument("--stack", default=None, help="Forzar stack especifico")
    p_ref.add_argument("--scaffold", action="store_true", help="Crear carpetas y esqueleto canónico faltante")
    p_ref.add_argument("--json", action="store_true", help="Salida en formato JSON")

    # stacks
    sub.add_parser("stacks", help="Lista los stacks soportados en harness-flow")
    p_arq = sub.add_parser("arquitectura",
                           help="Corre solo el verificador de arquitectura del stack; sale con su exit code")
    p_arq.add_argument("--repo", default=".")
    p_arq.add_argument("--stack", help="stack del repo (por defecto, el detectado)")

    p_sk = sub.add_parser("skill", help="Imprime el SKILL.md de una skill de un stack (para leerla sin "
                                        "depender de permisos de archivo ni de que este instalada)")
    p_sk.add_argument("nombre", help="nombre de la skill (add-feature, write-tests...)")
    p_sk.add_argument("--stack", help="stack al que pertenece (por defecto, el detectado en --repo)")
    p_sk.add_argument("--repo", default=None, help="repo cuya copia instalada se prefiere a la plantilla")
    p_sk.add_argument("--archivo", default=None,
                      help="imprime un anexo de la skill en vez del SKILL.md, con la ruta que usa su enlace "
                           "(references/PLAYBOOK.md)")

    # perfil (microservices | serverless | hibrida)
    p_perf = sub.add_parser("perfil",
                            help="Consulta o fija el perfil arquitectonico del proyecto (microservices | serverless | hibrida)")
    p_perf.add_argument("--tipo", choices=("microservices", "serverless", "hibrida"), default=None,
                        help="perfil a fijar (exige --yes tras confirmar con el usuario)")
    p_perf.add_argument("--yes", action="store_true", help="confirma la decision explicita del usuario")
    p_perf.add_argument("--por", default="", help="persona usuaria que aprueba el perfil")
    p_perf.add_argument("--dry-run", action="store_true", help="simula sin escribir cambios")
    p_perf.add_argument("--json", action="store_true", help="salida en formato JSON")

    # crear-servicio
    p_cs = sub.add_parser("crear-servicio",
                          help="Crea un servicio/repo nuevo alineado al perfil arquitectonico del proyecto")
    p_cs.add_argument("--nombre", required=True, help="nombre del directorio/servicio nuevo (ej. fn-facturacion)")
    p_cs.add_argument("--lenguaje", default=None,
                      help="lenguaje/rol para resolver el stack segun el perfil (go, fn, go-core, infra, ts, bff, dotnet, java, rust, python, angular, nextjs, ios, android)")
    p_cs.add_argument("--stack", default=None, help="stack explicito (si se omite, se deduce del perfil y --lenguaje)")
    p_cs.add_argument("--destino", default=None, help="carpeta padre donde crear el servicio (por defecto la raiz)")
    p_cs.add_argument("--registrar-grafo", action="store_true", help="agrega el nuevo servicio a harness/grafos.json")
    p_cs.add_argument("--forzar-perfil", action="store_true",
                      help="permite crear un stack fuera del perfil activo (exige --yes)")
    p_cs.add_argument("--yes", action="store_true", help="confirma excepcion al perfil")
    p_cs.add_argument("--dry-run", action="store_true", help="simula sin crear archivos")
    p_cs.add_argument("--json", action="store_true", help="salida en formato JSON")

    args = ap.parse_args()

    if args.cmd == "perfil":
        import arquitectura_proyecto
        from comun import load_backlog, paths as get_paths
        p_proj = get_paths()
        data_proj = load_backlog(p_proj)
        if not args.tipo:
            actual = arquitectura_proyecto.perfil_activo(data_proj.get("rules"))
            sug, encontrados = arquitectura_proyecto.sugerir_perfil(p_proj["root"])
            incompat = arquitectura_proyecto.validar_stacks_contra_perfil(p_proj["root"], actual)
            res = {
                "perfil": actual,
                "sugerido": sug,
                "stacks_detectados": encontrados,
                "incompatibles": incompat,
            }
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                for ln in arquitectura_proyecto.lineas_estado(p_proj["root"], data_proj):
                    print(ln)
            sys.exit(0)
        try:
            res = arquitectura_proyecto.fijar_perfil(
                p_proj, data_proj, args.tipo, por=args.por, yes=args.yes, dry_run=args.dry_run
            )
        except (ValueError, PermissionError) as exc:
            sys.exit(f"[!!] {exc}")
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            print(f"[ok] perfil arquitectonico del proyecto fijado: {res['perfil']}")
            if res["reglas_escritas"]:
                print("     reglas multi-LLM sincronizadas: " + ", ".join(res["reglas_escritas"]))
            for h in res["incompatibles"]:
                print(f"  [!] {h['motivo']}")
        sys.exit(0)

    if args.cmd == "crear-servicio":
        import arquitectura_proyecto
        from comun import load_backlog, paths as get_paths
        p_proj = get_paths()
        data_proj = load_backlog(p_proj)
        try:
            res = arquitectura_proyecto.crear_servicio(
                p_proj, data_proj, args.nombre,
                stack_id=args.stack,
                lenguaje=args.lenguaje,
                destino_base=Path(args.destino) if args.destino else None,
                forzar_perfil=args.forzar_perfil,
                yes=args.yes,
                registrar_grafo=args.registrar_grafo,
                dry_run=args.dry_run,
            )
        except (ValueError, PermissionError, FileExistsError) as exc:
            sys.exit(f"[!!] {exc}")
        if args.json:
            print(json.dumps(res, ensure_ascii=False, indent=2))
        else:
            modo = " (dry-run)" if res["dry_run"] else ""
            print(f"[ok] servicio '{res['nombre']}' listo{modo}: {res['destino']}")
            print(f"     stack:  {res['stack']} (perfil: {res['perfil'] or 'sin definir'})")
            print(f"     origen: {res['origen']}"
                  + (f" ({res['archivos_copiados']} archivos)" if res["origen"] == "plantilla_local" else ""))
            if res["acciones_normalizacion"]:
                print(f"     normalizacion multi-LLM: {len(res['acciones_normalizacion'])} elementos instalados")
            if res["reglas_perfil"]:
                print(f"     regla de perfil: {', '.join(res['reglas_perfil'])}")
            if res["grafo_registrado"]:
                print("     registrado en harness/grafos.json")
        sys.exit(0)

    if args.cmd == "skill":
        ruta, origen = ruta_skill(args.nombre, args.stack, Path(args.repo) if args.repo else None)
        if ruta is None:
            print(f"[!!] skill: {origen}", file=sys.stderr)
            sys.exit(2)
        import normas
        propio = ["stack.py", "skill", args.nombre]
        propio += ["--stack", args.stack] if args.stack else []
        propio += ["--repo", str(Path(args.repo).resolve())] if args.repo else []
        if args.archivo:
            anexo, motivo = ruta_anexo(ruta, args.archivo)
            if anexo is None:
                print(f"[!!] skill {args.nombre}: {motivo}", file=sys.stderr)
                sys.exit(2)
            try:
                texto = anexo.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                print(f"[!!] skill {args.nombre}: {args.archivo} no es un archivo de texto: {anexo}", file=sys.stderr)
                sys.exit(2)
            rel = Path(os.path.relpath(anexo, ruta.parent)).as_posix()   # `../<skill>/...` si es de otra skill
            print(f"# anexo {rel} de la skill {args.nombre} ({origen}: {anexo})\n")
            print(texto)
            sys.exit(0)
        print(f"# skill {args.nombre} ({origen}: {ruta})\n")
        print(ruta.read_text(encoding="utf-8"))
        anexos = anexos_skill(ruta) + anexos_de_otras_skills(ruta)
        if anexos:
            # Los enlaces relativos del SKILL.md apuntan a estos archivos: con el comando
            # se leen sin abrir la carpeta de la skill.
            print(f"\n# anexos de la skill {args.nombre} ({len(anexos)}): sus enlaces relativos apuntan aqui")
            print("# para leer uno: " + normas.comando(*propio, "--archivo", "<ruta>"))
            for rel in anexos:
                print(f"#   {rel}")
        sys.exit(0)

    if args.cmd == "arquitectura":
        # Para los AC de una feature de normalizacion: mide solo la arquitectura (no si
        # las rules y skills estan instaladas, que en un worktree pueden no estar).
        # Sin repo, sin stack o sin verificador no hay medicion: exit 2, nunca verde.
        destino = Path(args.repo).resolve()
        sid = args.stack or (detectar_stack_directorio(destino)["stack"] if destino.is_dir() else "generico")
        sdir = _dir_stack(sid)
        script = (sdir / "scripts" / "check-architecture.py") if sdir else None
        if not destino.is_dir() or sid == "generico" or script is None or not script.is_file():
            motivo = ("el repo no existe" if not destino.is_dir()
                      else "no se detecto un stack normativo" if sid == "generico"
                      else f"el stack {sid} es invalido" if sdir is None
                      else f"el stack {sid} no trae verificador")
            print(f"[!!] arquitectura: no se pudo medir {destino}: {motivo}", file=sys.stderr)
            sys.exit(2)
        code, out = _run_cmd([sys.executable, str(script), "--repo", str(destino)])
        print(out)
        sys.exit(1 if code not in (0, 1) else code)

    if args.cmd == "stacks":
        stacks = listar_stacks_disponibles()
        print(f"Stacks soportados en harness-flow ({len(stacks)}):")
        for st in stacks:
            print(f"  - [{st.get('id')}] {st.get('name')}: {st.get('description')}")
        sys.exit(0)

    repo_path = Path(args.repo).resolve()

    if args.cmd == "detectar":
        todos = detectar_todos_los_destinos(repo_path)
        if args.json:
            print(json.dumps(todos, indent=2))
        else:
            print(f"Detección de Stacks en {repo_path.name}:")
            for t in todos:
                print(f"  - Ruta: {t['path']}")
                print(f"    Stack: {t['stack']} ({t['name']}) [Confianza: {t['confidence']}%]")
                if t["indicators"]:
                    print(f"    Indicadores: {', '.join(t['indicators'])}")
                desplazado = stack_desplazado(Path(t["path"]))
                if desplazado:
                    print(f"    [!] {aviso_stack_desplazado(Path(t['path']), desplazado)}")
            for t in repos_sin_declarar(repo_path):
                print(f"  [!] sin declarar en harness/grafos.json: {t['path']} ({t['stack']}); "
                      "no se normaliza ni se mide")
        sys.exit(0)

    if args.cmd in ("verificar", "normalizar"):
        # Los microservicios pueden vivir fuera de la raiz del arnes: cuenta tambien el cwd.
        try:
            rules_cli = rules_del_proyecto(repo_path, Path.cwd())
            skills_excluidas(rules_cli, args.stack or "")
        except ValueError as exc:
            print(f"[!!] {exc}", file=sys.stderr)
            sys.exit(1)

    if args.cmd == "verificar":
        diag = verificar_cumplimiento(repo_path, args.stack, rules=rules_cli)
        if args.json:
            print(json.dumps(diag, indent=2))
        else:
            print("=" * 68)
            print(f"DIAGNÓSTICO NORMATIVO CALPIL: {diag['stack']} en {repo_path.name}")
            print("=" * 68)
            her = diag.get("heredado") or {}
            pendiente = bool(her.get("archivos") or diag.get("architecture_warnings"))
            print("Estado global: " + ("❌ NON-COMPLIANT" if not diag["compliant"]
                                       else "⚠️  INSTALACION CONFORME; ARQUITECTURA CON PENDIENTES" if pendiente
                                       else "✅ COMPLIANT"))
            print(f"Rules modulares:     {'OK (multi-LLM)' if diag['rules_ok'] else 'FALTAN (' + ', '.join(diag['missing_rules']) + ')'}")
            missing_skills_cnt = len(diag['missing_skills'])
            skills_status = 'OK' if diag['skills_ok'] else f"FALTAN {missing_skills_cnt} skills"
            print(f"Skills operativas:   {skills_status}")
            if diag.get("skills_excluidas"):
                print(f"Skills excluidas:    {', '.join(diag['skills_excluidas'])} (rules.{REGLA_SKILLS_EXCLUIDAS})")
            print(f"Arquitectura:        {'VIOLACIONES DETECTADAS' if not diag['architecture_ok'] else 'sin violaciones del verificador' if pendiente else 'OK'}")
            if her.get("archivos"):
                print(f"  [!] {her['archivos']} archivos en {her['unidades']} carpetas viven fuera de la norma del stack "
                      "(codigo heredado: arquitectura.py inventario --detalle)")
            if her.get("sin_medir"):
                print(f"  [i] {her['sin_medir']} archivos de codigo quedan fuera del alcance del layout y no se miden "
                      "(arquitectura.py inventario --detalle)")
            for aviso in diag.get("architecture_warnings", []):
                print(f"  [!] verificador: {aviso}")
            print(f"Multi-LLM Ready:     {'SI' if diag['multi_llm_ready'] else 'NO'}")
            parity_label = 'TOTAL (todos los hosts)' if diag.get('full_multi_llm_parity') else f"PARCIAL (hosts sincronizados: {', '.join(diag.get('hosts_active', [])) if diag.get('hosts_active') else 'ninguno'})"
            print(f"Paridad Multi-LLM:   {parity_label}")
            if diag["findings"]:
                print("\nHallazgos a corregir:")
                for f in diag["findings"]:
                    print(f"  [!] {f}")
            if diag["warnings"]:
                print("\nAdvertencias:")
                for w in diag["warnings"]:
                    print(f"  [i] {w}")
        sys.exit(0 if diag["compliant"] else 1)

    if args.cmd == "declarar-edicion":
        if bool(args.copia) == bool(args.todas):
            sys.exit("[!!] declarar-edicion: indica --copia <ruta> (una o varias) o --todas, no las dos.")
        res = declarar_ediciones(repo_path, args.stack, args.copia, args.todas, args.motivo, args.por,
                                 args.yes, rules=rules_del_proyecto(repo_path, Path.cwd()))
        if not res["ok"]:
            if res["pedido"]:
                print("Se declararia: " + ", ".join(res["pedido"]), file=sys.stderr)
            sys.exit("[!!] " + "\n     ".join(res["errores"]))
        print(f"[ok] {len(res['declaradas'])} edicion(es) declarada(s) en {res['archivo']}: "
              + ", ".join(res["declaradas"]))
        print("[i]  Commitea ese archivo con la copia: la declaracion vale para la copia tal como esta. "
              "Si se vuelve a editar, stack.py verificar la cuenta otra vez como hallazgo.")
        sys.exit(0)

    if args.cmd == "auditar":
        if args.aceptar is not None and not args.feature:
            sys.exit("[!!] --aceptar va con --feature <id>: se acepta el resultado para una feature.")
        res = auditar_seguridad_y_versiones(
            repo_path,
            args.stack,
            dast=getattr(args, "dast", False),
            openapi_path=getattr(args, "openapi", None),
            target_url=getattr(args, "target_url", None),
        )
        salida = EXIT_AUDITORIA.get(res.get("estado"), 2)
        if args.json:
            print(json.dumps(res, indent=2))
        elif res.get("status") == "skipped":
            print(f"[!!] auditoría no se pudo medir: {res.get('message')}")
        else:
            print("=" * 68)
            print(f"AUDITORÍA DE VERSIONES Y SEGURIDAD: {res.get('stack')} en {repo_path.name}")
            print("=" * 68)
            print({AUDITORIA_LIMPIA: "[ok] escáner de dependencias limpio (exit 0)",
                   AUDITORIA_CON_HALLAZGOS: "[!!] el escáner de dependencias reportó hallazgos (exit 1)",
                   AUDITORIA_SIN_MEDIR: "[!!] la auditoría de dependencias NO se pudo medir (exit 2): "
                                        "no es un verde"}[res["estado"]])
            print(f"Documentación Oficial: {res.get('official_docs') or 'No declarada'}")
            print(f"Avisos de Seguridad:   {res.get('security_advisories') or 'No declarada'}")
            print(f"Context7 Library ID:   {res.get('context7_library') or 'No declarada'}")
            if res.get("context7_queries"):
                print("Context7 Queries sugeridas:")
                for q in res["context7_queries"]:
                    print(f"  - {q}")
            print(f"Versión Mínima:        {res.get('minimum_version') or 'N/A'}")
            print(f"Comando de Seguridad:  {res.get('audit_command') or 'No configurado'}")
            if res.get("warnings"):
                print("\nAdvertencias de versión / entorno:")
                for w in res["warnings"]:
                    print(f"  [i] {w}")
            if res.get("findings"):
                print("\nHallazgos:")
                for f in res["findings"]:
                    print(f"  [!] {f}")
            if res.get("audit_output"):
                print("\nSalida del escáner de seguridad:")
                for line in res["audit_output"].splitlines()[:15]:
                    print(f"  | {line}")
            if res.get("dast"):
                dast_info = res["dast"]
                etiqueta_dast = "FAIL" if dast_info.get("status") == "failed" else str(dast_info.get("status")).upper()
                print("\n" + "-" * 68)
                print(f"ANÁLISIS DINÁMICO DAST (OWASP ZAP): {etiqueta_dast}")
                print(f"Herramienta: {dast_info.get('tool')}")
                print(f"Modo:        {dast_info.get('mode')}")
                print(f"Objetivo:    {dast_info.get('target')}")
                alertas = dast_info.get("alerts") or {}
                if alertas:
                    print(
                        f"Alertas:     High={alertas.get('High', 0)} · Medium={alertas.get('Medium', 0)} · "
                        f"Low={alertas.get('Low', 0)} · Info={alertas.get('Informational', 0)}"
                    )
                if dast_info.get("command"):
                    print(f"Comando:     {dast_info.get('command')}")
                if dast_info.get("output"):
                    print("Salida DAST:")
                    for line in dast_info["output"].splitlines()[:15]:
                        print(f"  | {line}")
        if args.feature:
            _registrar_auditoria_en_feature(args, repo_path, res, hablar=not args.json)
        sys.exit(salida)

    if args.cmd == "normalizar":
        res = normalizar_repositorio(repo_path, args.stack, args.dry_run, rules=rules_cli,
                                     reemplazar=args.reemplazar)
        print(f"Normalización de stack '{res.get('stack')}' en {repo_path.name}:")
        if res.get("skills_excluidas"):
            print(f"  = Skills excluidas por el proyecto: {', '.join(res['skills_excluidas'])}")
        for aviso in res.get("alcance", []) + res.get("warnings", []):
            print(f"  [i] {aviso}")
        actions = res.get("actions", [])
        if actions:
            for act in actions:
                print(f"  + {act}")
            if args.dry_run:
                print(f"\nTotal: {len(actions)} acciones pendientes (--dry-run: no se escribio nada).")
            else:
                print(f"\nTotal: {len(actions)} acciones aplicadas. Las rules, skills y validadores "
                      "quedan al dia con la plantilla.")
        elif res.get("status") == "skipped":
            print(f"  - {res.get('message')}")
        else:
            print("  - Todas las rules, skills y contratos ya se encontraban normalizados.")
        sys.exit(0)

    if args.cmd == "refactorizar":
        if args.scaffold:
            creados = ejecutar_scaffolding(repo_path, args.stack)
            if creados:
                print(f"Scaffolding aplicado en {repo_path.name}:")
                for c in creados:
                    print(f"  + Creado: {c}")
            else:
                print("La estructura canónica básica ya existe.")
        plan = generar_plan_refactor(repo_path, args.stack)
        if args.json:
            print(json.dumps(plan, indent=2))
        else:
            if not plan["needed"]:
                print(f"✅ {plan['message']}")
            else:
                print(f"\nPLAN DE REFACTORIZACIÓN ARQUITECTÓNICA ({plan['stack']}):")
                for s in plan["steps"]:
                    print(f"  Paso {s['step']}: {s['title']}")
                    print(f"    Acción: {s['action']} -> {s['target']}")
                    print(f"    Detalle: {s['description']}")
                print(f"\nRecomendación: {plan['recommendation']}")
        sys.exit(0)


if __name__ == "__main__":
    main()
