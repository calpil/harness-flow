#!/usr/bin/env python3
"""Playbooks por tipo de tarea: los pasos de cada rol y lo que el gate exige por el tipo.

  playbook.py --feature <id> [--paso leader|implementer|revisor|cierre]
  playbook.py --tipo bug [--paso implementer]
  playbook.py --actividad entrega|seguimiento-pr|optimizacion|incidente|diagnostico-proceso-vivo|diagnostico-traza|prototipo
  playbook.py lista

El texto vive en references/playbooks/<tipo>.md (y actividades/<nombre>.md). Lo que
se puede medir lo exigen los gates (decision del usuario, 2026-12-19):

- todos: `## Objetivo y cambio minimo` en el spec. Si la feature cruza servicios,
  `## Diseno` con interfaces, dependencias y la alternativa descartada, y el
  interrogatorio respondido (tambien si el spec trae decisiones abiertas).
- feature y bug: cada AC con comando falla sobre el codigo de la base con los tests
  de la rama (TDD en rojo), salvo los `[invariante]`, que pasan en la base.
- bug: ademas un AC `[reproduccion]`. refactor: un AC `[invariante]`.
- investigacion: `## Pregunta` en el spec; el informe docs/investigacion-<id>.md con
  pregunta, respuesta y evidencia; el diff solo toca docs/ y harness/.
- un AC `[rendimiento]` exige `## Medicion` (antes y despues) y el registro de optimizar.py.
- un AC `[visual]` exige las capturas dentro del umbral contra su imagen base (paridad.py).
- dominio critico (pagos, cobros, folios): `## Propiedades` y un AC `[formal]` (formal.py).
- la skill del stack de cada repo para el tipo y el paso, y las de principios, leidas.

Se activa por proyecto con `rules.require_playbook: true` (init.py lo deja activo en
los proyectos nuevos) y rige para los specs aprobados desde entonces (marca
`playbook` de la feature). `rules.tdd_rojo: false` apaga solo el TDD en rojo.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import (ac_comandos, enlazar_dependencias, get_feature, git,  # noqa: E402
                   load_backlog, paths, spec_ac_lineas, spec_path)

TIPOS = ("feature", "bug", "refactor", "task", "normalizacion", "investigacion")
PASOS = ("leader", "implementer", "revisor", "cierre")
ACTIVIDADES = ("entrega", "seguimiento-pr", "optimizacion", "incidente", "diagnostico-proceso-vivo",
               "diagnostico-traza", "prototipo")
RAMA = {"bug": "bugfix/", "refactor": "refactor/", "investigacion": "spike/"}
DIR = Path(__file__).resolve().parents[1] / "references" / "playbooks"
CON_ROJO = ("feature", "bug")              # tipos donde cada AC con comando empieza en rojo

ETIQUETA_RE = re.compile(r"\[(reproduccion|invariante|rendimiento|visual|formal)\]", re.I)
# La skill de la plantilla del stack que toca a cada tipo y paso. Se exige la que el stack
# del repo trae; un stack sin esa skill no la pide.
SKILLS_STACK = {
    "feature": {"implementer": ("add-feature", "write-tests"), "revisor": ("architecture-review",)},
    "bug": {"implementer": ("debug-targeted", "write-tests"), "revisor": ()},
    "refactor": {"implementer": ("architecture-review",), "revisor": ("architecture-review",)},
    "normalizacion": {"implementer": ("architecture-review",), "revisor": ("architecture-review",)},
    "task": {"implementer": (), "revisor": ()},
    "investigacion": {"implementer": (), "revisor": ()},
}
CON_ENDPOINT = {"implementer": ("add-api-endpoint",), "revisor": ("security-review",)}
CON_DEPENDENCIAS = {"implementer": (), "revisor": ("dependency-review",)}
DISENO = ("Interfaces", "Dependencias", "Alternativa descartada")


def regla(rules: dict | None) -> bool:
    """rules.require_playbook: apagada si falta (un proyecto anterior no cambia de reglas solo)."""
    v = (rules or {}).get("require_playbook", False)
    if not isinstance(v, bool):
        raise ValueError(f"rules.require_playbook invalido ({v!r}): debe ser true o false")
    return v


def regla_rojo(rules: dict | None) -> bool:
    v = (rules or {}).get("tdd_rojo", True)
    if not isinstance(v, bool):
        raise ValueError(f"rules.tdd_rojo invalido ({v!r}): debe ser true o false")
    return v


def marcar(f: dict, rules: dict | None) -> None:
    """Las marcas de la primera aprobacion: desde aqui rigen el playbook, el anti-relleno y el rojo."""
    if regla(rules):
        f["playbook"] = True
        f["anti_relleno"] = True
        if regla_rojo(rules):
            f["tdd_rojo"] = True
# Los mismos archivos de test que reconoce normas.py: se montan sobre la base para el bug.
TEST_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|spec|e2e)/"
                     r"|(?:_test\.(?:go|py|rs)|\.test\.[jt]sx?|\.spec\.[jt]sx?|Tests?\.cs|Tests?\.java|Test\.kt|Tests?\.swift)$"
                     r"|(?:^|/)test_[^/]+\.py$", re.I)
SECCIONES_INFORME = ("Pregunta", "Respuesta", "Evidencia")
INFORME_PERMITIDO = ("docs/", "harness/")


def prefijo_rama(tipo: str | None) -> str:
    return RAMA.get(tipo or "feature", "feature/")


# --- el texto -------------------------------------------------------------

def texto(tipo: str) -> str:
    ruta = DIR / f"{tipo}.md"
    if tipo not in TIPOS or not ruta.is_file():
        raise ValueError(f"no hay playbook para el tipo '{tipo}' (tipos: {', '.join(TIPOS)})")
    return ruta.read_text(encoding="utf-8")


def texto_actividad(nombre: str) -> str:
    ruta = DIR / "actividades" / f"{nombre}.md"
    if nombre not in ACTIVIDADES or not ruta.is_file():
        raise ValueError(f"no hay playbook para la actividad '{nombre}' (actividades: {', '.join(ACTIVIDADES)})")
    return ruta.read_text(encoding="utf-8")


def seccion(tipo: str, paso: str) -> list[str]:
    """Las lineas de la seccion `## ... (<paso>)` del playbook del tipo."""
    lineas, dentro = [], False
    for ln in texto(tipo).splitlines():
        m = re.match(r"^##\s+.*\((\w+)\)\s*$", ln)
        if m:
            dentro = m.group(1) == paso
            continue
        if ln.startswith("## "):
            dentro = False
        elif dentro and ln.strip():
            lineas.append(ln)
    return lineas


def resumen(tipo: str) -> str:
    """La primera linea despues del titulo: cuando corresponde el tipo."""
    for ln in texto(tipo).splitlines()[1:]:
        if ln.strip():
            return ln.strip()
    return ""


# --- el spec --------------------------------------------------------------

def etiquetadas(spec_text: str, etiqueta: str) -> dict[str, str | None]:
    """AC con la etiqueta -> su comando (None si no declara)."""
    cmds = ac_comandos(spec_text)
    return {ac: cmds.get(ac) for ac, linea in spec_ac_lineas(spec_text).items()
            if any(m.group(1).lower() == etiqueta for m in ETIQUETA_RE.finditer(linea))}


def _cuerpo_seccion(md: str, titulo: str) -> str:
    m = re.search(rf"^##\s+{titulo}\b[^\n]*\n(.*?)(?=^##\s|\Z)", md, re.M | re.S | re.I)
    if not m:
        return ""
    return re.sub(r"<!--.*?-->", "", m.group(1), flags=re.S).strip()


def _lleno(cuerpo: str) -> bool:
    """Una seccion con contenido propio: los huecos `<...>` de la plantilla no cuentan."""
    return len(re.sub(r"<[^>\n]*>", "", cuerpo).strip()) >= 15


def cruza_servicios(f: dict) -> bool:
    from comun import micros_declarados
    return "multi_repo" in f or len({m.split("/")[-1] for m in micros_declarados(f)}) >= 2


def problemas_diseno(spec_text: str) -> list[str]:
    cuerpo = _cuerpo_seccion(spec_text, "Dise[nñ]o")
    if not cuerpo:
        return ["la feature cruza servicios y el spec no trae `## Diseno` (- Interfaces: ..., - Dependencias: ..., "
                "- Alternativa descartada: ...)"]
    out = []
    for item in DISENO:
        m = re.search(rf"^\s*[-*]\s*\**{item}\**\s*:\s*(.*)$", cuerpo, re.M | re.I)
        if not m or not _lleno(m.group(1) + " " * 0 + _continuacion(cuerpo, m.end())):
            out.append(f"`## Diseno` no dice `- {item}: ...`")
    return out


def _continuacion(cuerpo: str, desde: int) -> str:
    """Las lineas indentadas que siguen a un item de lista (su detalle)."""
    extra = []
    for ln in cuerpo[desde:].splitlines()[1:]:
        if re.match(r"^\s*[-*]\s*\**[A-Za-zÁ-ú ]+\**\s*:", ln) and not ln.startswith(("  ", "\t")):
            break
        extra.append(ln)
    return " ".join(extra)


def problemas_spec(p: dict, f: dict, spec_text: str) -> list[str]:
    """Lo que el playbook exige del spec para aprobarlo."""
    tipo = f.get("kind") or "feature"
    out = []
    if not _lleno(_cuerpo_seccion(spec_text, "Objetivo y cambio m[ií]nimo")):
        out.append("falta `## Objetivo y cambio minimo`: que cambia y para quien, y el cambio mas chico que lo logra")
    if tipo == "bug":
        acs = etiquetadas(spec_text, "reproduccion")
        if not acs:
            out.append("un bug necesita un AC `[reproduccion]` con el comando que hoy falla por el bug "
                       "(ej.: - AC-1 [costura: servicio] [reproduccion]: ... `verificar: <test que lo captura>`)")
        out += [f"{ac} [reproduccion] no declara comando: verify no puede probar que reproduce el bug"
                for ac, cmd in acs.items() if not cmd]
    elif tipo == "refactor":
        acs = etiquetadas(spec_text, "invariante")
        if not acs:
            out.append("un refactor necesita un AC `[invariante]` con el comando que prueba el comportamiento "
                       "actual (ej.: - AC-1 [invariante]: la API responde igual. `verificar: <suite>`)")
        out += [f"{ac} [invariante] no declara comando: verify no puede comparar la base con la rama"
                for ac, cmd in acs.items() if not cmd]
    elif tipo == "investigacion":
        if not _lleno(_cuerpo_seccion(spec_text, "Pregunta")):
            out.append("una investigacion necesita `## Pregunta` con la pregunta que responde")
    cruza = cruza_servicios(f)
    if cruza:
        out += problemas_diseno(spec_text)
    import arena
    if cruza or arena.decisiones_del_spec(spec_text):
        import interrogar
        motivo = "cruza servicios" if cruza else "trae decisiones abiertas"
        out += [f"interrogatorio (la feature {motivo}): {x}" for x in interrogar.problemas(p, f)]
    return out


# --- skills de stack y de principios ---------------------------------------

def skills_stack(p: dict, data: dict, f: dict, spec_text: str, con_diff: bool = True) -> list[dict]:
    """Las skills de plantilla de stack que tocan a la feature: [{ref, stack, skill, paso, repo, motivo}].

    Por cada repo de la feature con stack normativo: las del tipo y, segun el spec y
    el diff, las de endpoint y dependencias. Solo las que ese stack trae y el proyecto
    no excluyo (`rules.stack_skills_excluidas`).
    """
    import contexto
    import normas
    import stack
    from comun import ac_costuras, micros_de_contexto
    tipo = f.get("kind") or "feature"
    pedidas = {paso: [(s, f"playbook {tipo}") for s in SKILLS_STACK.get(tipo, {}).get(paso, ())]
               for paso in ("implementer", "revisor")}
    if any("endpoint" in str(c).lower() for c in ac_costuras(spec_text).values()):
        for paso, ss in CON_ENDPOINT.items():
            pedidas[paso] += [(s, "un AC tiene costura endpoint") for s in ss]
    repos_con_deps: set[str] = set()
    if con_diff:
        import seguridad
        res = seguridad.auditar_diff_feature(p, data, f)
        repos_con_deps = {str(Path(d["repo_path"]).resolve()) for d in res["deps_por_repo"]}
    repos, _ = contexto._repos_de_la_feature(p, f, micros_de_contexto(f, spec_text))
    out, vistos = [], set()
    for nombre, ruta in repos:
        sid = stack.detectar_stack_directorio(ruta)["stack"]
        if sid == "generico":
            continue
        disponibles = set(stack.cargar_manifest(sid).get("normative", {}).get("skills", [])) \
            - stack.skills_excluidas(data.get("rules"), sid)
        for paso in ("implementer", "revisor"):
            lista = list(pedidas[paso])
            if repos_con_deps and (str(ruta) in repos_con_deps or len(repos) == 1):
                lista += [(s, "el diff cambia dependencias") for s in CON_DEPENDENCIAS[paso]]
            for skill, motivo in lista:
                ref = f"stack:{sid}/{skill}"
                if skill in disponibles and (ref, paso) not in vistos and normas.ruta_skill_stack(ref):
                    vistos.add((ref, paso))
                    out.append({"ref": ref, "stack": sid, "skill": skill, "paso": paso, "repo": nombre,
                                "motivo": motivo})
    return out


def lineas_skills(p: dict, data: dict, f: dict, spec_text: str, paso: str, con_diff: bool = False) -> list[str]:
    """Las skills de stack y de principios del paso, con el comando que las lee y lo registra."""
    import normas
    L = []
    mapa = {"leader": "implementer", "cierre": "revisor"}        # el stack reparte en dos: construir y revisar
    try:
        de_stack = [x for x in skills_stack(p, data, f, spec_text, con_diff) if x["paso"] == mapa.get(paso, paso)]
    except Exception as exc:                                     # no poder detectar el stack no tumba el brief
        de_stack, L = [], [f"  [!] no pude resolver las skills del stack: {exc}"]
    if paso in ("implementer", "revisor"):
        for x in de_stack:
            L.append(f"  stack {x['stack']} ({x['repo']}): {x['skill']} — {x['motivo']}")
            L.append("      " + normas.comando("normas.py", "--ref", x["ref"], "--completa", "--feature", str(f["id"])))
    for sk in normas.SKILLS_PRINCIPIO:
        if paso in sk["pasos"]:
            L.append(f"  principios: {sk['id']} — {sk['para']}")
            L.append("      " + normas.comando("normas.py", "--ref", sk["id"], "--completa", "--feature", str(f["id"])))
    return L


def skills_sin_leer(p: dict, data: dict, f: dict, spec_text: str, leidas: set[str]) -> list[str]:
    """Lo que `gate.py revision` exige leido por el playbook: skills de stack y de principios."""
    import normas
    out = []
    for x in skills_stack(p, data, f, spec_text):
        if x["ref"] not in leidas:
            out.append(f"skill de stack sin leer: {x['skill']} de {x['stack']} ({x['motivo']}, paso {x['paso']}). Leela: "
                       + normas.comando("normas.py", "--ref", x["ref"], "--completa", "--feature", str(f["id"])))
    for sk in normas.SKILLS_PRINCIPIO:
        if sk["id"] not in leidas:
            out.append(f"skill de principios sin leer: {sk['id']}. Leela: "
                       + normas.comando("normas.py", "--ref", sk["id"], "--completa", "--feature", str(f["id"])))
    return out


def problemas_rendimiento(p: dict, f: dict, spec_text: str) -> list[str]:
    """Un AC `[rendimiento]` exige `## Medicion` con el numero de antes y el de despues."""
    acs = etiquetadas(spec_text, "rendimiento")
    if not acs:
        return []
    from comun import impl_path
    ip = impl_path(p, f)
    cuerpo = _cuerpo_seccion(ip.read_text(encoding="utf-8"), "Medici[oó]n") if ip.is_file() else ""
    antes = re.search(r"antes\b[^\n]*\d", cuerpo, re.I)
    despues = re.search(r"despu[eé]s\b[^\n]*\d", cuerpo, re.I)
    if antes and despues:
        return []
    return [f"{', '.join(acs)} pide rendimiento y {ip.name} no trae `## Medicion` con el numero de antes y el de "
            "despues, medidos con el mismo comando (references/playbooks/actividades/optimizacion.md)"]


# --- la base de la feature ------------------------------------------------

def _arbol_y_base(p: dict, data: dict, f: dict) -> tuple[Path | None, str | None, str]:
    wt = f.get("worktree")
    if not wt or not Path(wt).is_dir():
        return None, None, "sin worktree no hay rama separada de la base: no se puede medir"
    arbol = Path(wt)
    base = f.get("base_sha") or f.get("base_branch") or (data.get("rules") or {}).get("rama_base") or "develop"
    code, mb = git(["merge-base", base, "HEAD"], arbol)
    if code != 0 or not mb.strip():
        return None, None, f"no pude resolver la base '{base}' en {arbol}"
    return arbol, mb.strip(), ""


def _filas_multi(f: dict) -> tuple[list[dict], str]:
    """Las filas del registro multi-repo con lo que hace falta para medir su base, o el motivo por el que no."""
    filas = (f.get("multi_repo") or {}).get("repos") or []
    out = []
    for fila in filas:
        repo, wt = Path(str(fila.get("repo") or "")), Path(str(fila.get("worktree") or ""))
        if not (repo.is_dir() and wt.is_dir() and fila.get("base_sha") and fila.get("source_sha")):
            return [], f"el registro multi-repo de {fila.get('microservicio')} no tiene repo, worktree y SHAs utilizables"
        out.append({"nombre": str(fila["microservicio"]), "repo": repo, "worktree": wt,
                    "base": str(fila["base_sha"]), "fuente": str(fila["source_sha"])})
    return out, "" if out else "la feature no tiene repos registrados (worktree.py register)"


class Bases:
    """Arboles con el codigo de la base de la feature, creados una vez por verify.

    `con_tests`: los archivos de test que la rama cambio se copian sobre la base. Es la
    forma de saber si un test nuevo falla con el codigo viejo: en la base ese test no
    existe, y "no existe" no es estar en rojo. Si la rama no cambio tests, es la base sola.

    Feature de un repo: el arbol es ese repo en su commit base, y el comando corre ahi.
    Feature multi-repo: se arma una copia de la raiz del proyecto donde cada repo
    registrado esta en SU `base_sha` y lo demas es un enlace a lo real. El comando corre
    desde esa raiz, como en verify, y las rutas a los worktrees de la feature que el
    comando nombre se cambian por las de la copia.
    """

    def __init__(self, p: dict, data: dict, f: dict):
        self.p, self.data, self.f = p, data, f
        self.tmp: Path | None = None
        self._dirs: dict[bool, Path | None] = {}
        self._tests: list[str] | None = None
        self._creados: list[tuple[Path, Path]] = []            # (repo, arbol temporal) para quitarlos al cerrar
        self.filas: list[dict] = []
        if "multi_repo" in f:
            self.filas, self.motivo = _filas_multi(f)
            self.arbol, self.mb = (Path(p["root"]) if self.filas else None), None
        else:
            self.arbol, self.mb, self.motivo = _arbol_y_base(p, data, f)

    # --- feature de un repo ---

    def _tests_de_la_rama(self) -> list[str]:
        if self._tests is None:
            _, nombres = git(["diff", "--name-only", "--diff-filter=AMR", self.mb, "HEAD"], self.arbol)
            _, nuevos = git(["ls-files", "--others", "--exclude-standard"], self.arbol)
            self._tests = [n for n in dict.fromkeys(nombres.splitlines() + nuevos.splitlines())
                           if n.strip() and TEST_RE.search(n)]
        return self._tests

    def _dir_un_repo(self, con_tests: bool) -> tuple[Path | None, str]:
        con_tests = con_tests and bool(self._tests_de_la_rama())
        if con_tests in self._dirs:
            d = self._dirs[con_tests]
            return d, "" if d else "no pude crear el arbol de la base"
        destino = self.tmp / ("base-con-tests" if con_tests else "base")
        code, out = git(["worktree", "add", "--detach", str(destino), self.mb], self.arbol)
        if code != 0:
            self._dirs[con_tests] = None
            return None, f"no pude crear el arbol de la base: {out.strip()[:200]}"
        self._creados.append((self.arbol, destino))
        if con_tests:
            for rel in self._tests_de_la_rama():
                code, contenido = _mostrar(self.arbol, rel)
                if code == 0:
                    (destino / rel).parent.mkdir(parents=True, exist_ok=True)
                    (destino / rel).write_bytes(contenido)
        enlazar_dependencias(self.data, self.p["root"], destino)
        self._dirs[con_tests] = destino
        return destino, ""

    # --- feature multi-repo ---

    def _tests_de_fila(self, fila: dict) -> list[str]:
        _, nombres = git(["diff", "--name-only", "--diff-filter=AMR", fila["base"], fila["fuente"]], fila["repo"])
        return [n for n in nombres.splitlines() if n.strip() and TEST_RE.search(n)]

    def _dir_multi(self, con_tests: bool) -> tuple[Path | None, str]:
        con_tests = con_tests and any(self._tests_de_fila(x) for x in self.filas)
        if con_tests in self._dirs:
            d = self._dirs[con_tests]
            return d, "" if d else "no pude armar la raiz con los repos en su base"
        raiz = Path(self.p["root"])
        destino = self.tmp / ("raiz-con-tests" if con_tests else "raiz")
        destino.mkdir(parents=True)
        nombres = {x["nombre"] for x in self.filas}
        for entrada in raiz.iterdir():                       # lo que la feature no toca se ve tal como esta
            if entrada.name not in nombres:
                (destino / entrada.name).symlink_to(entrada.resolve(), target_is_directory=entrada.is_dir())
        for fila in self.filas:
            arbol = destino / fila["nombre"]
            code, out = git(["worktree", "add", "--detach", str(arbol), fila["base"]], fila["repo"])
            if code != 0:
                self._dirs[con_tests] = None
                return None, f"no pude crear la base de {fila['nombre']}: {out.strip()[:200]}"
            self._creados.append((fila["repo"], arbol))
            if con_tests:
                for rel in self._tests_de_fila(fila):
                    r = subprocess.run(["git", "show", f"{fila['fuente']}:{rel}"], cwd=str(fila["repo"]), capture_output=True)
                    if r.returncode == 0:
                        (arbol / rel).parent.mkdir(parents=True, exist_ok=True)
                        (arbol / rel).write_bytes(r.stdout)
            enlazar_dependencias(self.data, fila["repo"], arbol)
        self._dirs[con_tests] = destino
        return destino, ""

    def _comando_en_la_copia(self, cmd: str, copia: Path) -> str:
        """El comando con las rutas de los worktrees y de la raiz real cambiadas por las de la copia."""
        raiz = Path(self.p["root"])
        cambios = []
        for fila in self.filas:
            for ruta in {str(fila["worktree"]), str(fila["worktree"].resolve()), str(fila["repo"]), str(fila["repo"].resolve())}:
                cambios.append((ruta, str(copia / fila["nombre"])))
        for ruta in {str(raiz), str(raiz.resolve())}:
            cambios.append((ruta + "/", str(copia) + "/"))
        for vieja, nueva in sorted(cambios, key=lambda x: -len(x[0])):      # la ruta mas larga primero
            cmd = cmd.replace(vieja, nueva)
        return cmd

    # --- comun ---

    def _dir(self, con_tests: bool) -> tuple[Path | None, str]:
        if self.arbol is None:
            return None, self.motivo
        if self.tmp is None:
            self.tmp = Path(tempfile.mkdtemp(prefix=f"harness-base-{self.f['id']}-"))
        return self._dir_multi(con_tests) if self.filas else self._dir_un_repo(con_tests)

    def correr(self, cmd: str, timeout: int, con_tests: bool) -> tuple[int | None, str]:
        """(exit, salida) del comando sobre la base, o (None, motivo) si no se puede medir."""
        destino, motivo = self._dir(con_tests)
        if destino is None:
            return None, motivo
        if self.filas:
            cmd = self._comando_en_la_copia(cmd, destino)
        try:
            r = subprocess.run(cmd, shell=True, cwd=str(destino), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=timeout)
            return r.returncode, (r.stdout + r.stderr)[-3000:]
        except subprocess.TimeoutExpired:
            return 124, f"TIMEOUT tras {timeout}s"

    def cerrar(self) -> None:
        for repo, arbol in self._creados:
            git(["worktree", "remove", "--force", str(arbol)], repo)
        if self.tmp is not None:
            shutil.rmtree(self.tmp, ignore_errors=True)
        for repo in {r for r, _ in self._creados}:
            git(["worktree", "prune"], repo)


def _mostrar(arbol: Path, rel: str) -> tuple[int, bytes]:
    """El contenido de `rel` tal como esta en el arbol de la rama (incluye lo no commiteado)."""
    ruta = arbol / rel
    if ruta.is_file():
        return 0, ruta.read_bytes()
    r = subprocess.run(["git", "show", f"HEAD:{rel}"], cwd=str(arbol), capture_output=True)
    return r.returncode, r.stdout


# --- investigacion ------------------------------------------------------------

def informe_path(p: dict, f: dict) -> Path:
    return p["docs"] / f"investigacion-{f['id']}.md"


def problemas_investigacion(p: dict, data: dict, f: dict) -> list[str]:
    out = []
    ip = informe_path(p, f)
    if not ip.is_file():
        out.append(f"falta el informe {ip.name} (## Pregunta, ## Respuesta, ## Evidencia)")
    else:
        md = ip.read_text(encoding="utf-8")
        out += [f"{ip.name}: la seccion `## {s}` falta o esta vacia" for s in SECCIONES_INFORME
                if not _cuerpo_seccion(md, s)]
    import seguridad
    res = seguridad.auditar_diff_feature(p, data, f)
    out += [f"no pude medir el diff: {e}" for e in res["errores_medicion"]]
    fuera = []
    for prefijo, diff in res["diffs"]:
        archivos, _ = seguridad.iterar_diff_unificado(diff)
        fuera += [f"{prefijo}/{a}" if prefijo else a for a in archivos if not a.startswith(INFORME_PERMITIDO)]
    if fuera:
        muestra = ", ".join(sorted(fuera)[:5]) + (f" y {len(fuera) - 5} mas" if len(fuera) > 5 else "")
        out.append(f"una investigacion solo integra su informe, y el diff toca codigo: {muestra}. "
                   "Los experimentos van en la arena o en otra rama")
    return out


# --- verify ---------------------------------------------------------------

def _etiquetas(linea: str) -> set[str]:
    return {m.group(1).lower() for m in ETIQUETA_RE.finditer(linea)}


def verificar(p: dict, data: dict, f: dict, spec_text: str, timeout: int) -> tuple[int, list[str], list[str]]:
    """(fallos, lineas para la consola y el informe de verify, avisos) de lo que exige el playbook.

    Por cada AC con comando:
    - `[invariante]`: pasa sobre la base sola. Si no, no mide el comportamiento que ya existia.
    - `[reproduccion]` (bug), y todo AC de una feature o un bug con TDD en rojo: falla sobre la
      base con los tests de la rama. Si pasa, el test no depende del cambio.
    """
    tipo = f.get("kind") or "feature"
    fallos, lineas, avisos = 0, [], []
    if tipo == "investigacion":
        for x in problemas_investigacion(p, data, f):
            fallos += 1
            lineas.append(f"[!!] {x}")
        if not fallos:
            lineas.append("[ok] informe completo y el diff solo toca docs/ y harness/")
        return fallos, lineas, avisos
    cmds = ac_comandos(spec_text)
    rojo = bool(f.get("tdd_rojo")) and tipo in CON_ROJO
    plan = []
    for ac, linea in spec_ac_lineas(spec_text).items():
        tags = _etiquetas(linea)
        if "invariante" in tags:
            plan.append((ac, "invariante", cmds.get(ac)))
        elif tipo == "bug" and "reproduccion" in tags:
            plan.append((ac, "reproduccion", cmds.get(ac)))
        elif rojo and ac in cmds and "visual" not in tags:
            plan.append((ac, "rojo", cmds[ac]))        # el comando de un AC [visual] solo captura: lo mide paridad
    visuales = etiquetadas(spec_text, "visual")
    if visuales:
        import paridad
        try:
            faltas_v, detalle_v = paridad.problemas(p, data, f)
        except ValueError as exc:
            faltas_v, detalle_v = [str(exc)], []
        fallos += len(faltas_v)
        lineas += [f"[ok] paridad visual: {x}" for x in detalle_v] + [f"[!!] paridad visual: {x}" for x in faltas_v]
    if not plan:
        return fallos, lineas, avisos
    bases = Bases(p, data, f)
    try:
        for ac, modo, cmd in plan:
            if not cmd:
                fallos += 1
                lineas.append(f"[!!] {ac} [{modo}] sin comando")
                continue
            code, salida = bases.correr(cmd, timeout, con_tests=(modo != "invariante"))
            if code is None:
                avisos.append(f"{ac} sin medir en la base: {salida}")
                lineas.append(f"[!]  {ac} sin medir en la base: {salida}")
                continue
            if modo == "invariante" and code != 0:
                fallos += 1
                lineas.append(f"[!!] {ac} [invariante] FALLA en la base (exit {code}): no mide el comportamiento "
                              "que ya existia, asi que no prueba que el cambio lo conserve.")
            elif modo == "reproduccion" and code == 0:
                fallos += 1
                lineas.append(f"[!!] {ac} [reproduccion] PASA sobre el codigo de la base (exit 0): el test no "
                              "reproduce el bug. Un test que no falla sin el arreglo no prueba el arreglo.")
            elif modo == "rojo" and code == 0:
                fallos += 1
                lineas.append(f"[!!] {ac} PASA sobre el codigo de la base (exit 0): su comando no depende del "
                              "cambio, asi que no lo prueba. Si es una guarda de regresion, marcalo [invariante].")
            else:
                que = "pasa en la base" if modo == "invariante" else "falla en la base, como debe"
                lineas.append(f"[ok] {ac}{' [' + modo + ']' if modo != 'rojo' else ''} {que} (exit {code})")
            if salida.strip():
                lineas.append("      " + salida.strip().splitlines()[-1][:200])
    finally:
        bases.cerrar()
    return fallos, lineas, avisos


# --- CLI ------------------------------------------------------------------

def imprimir(tipo: str, paso: str | None) -> None:
    print(f"== playbook {tipo} ==  ({resumen(tipo)})")
    for ps in ([paso] if paso else PASOS):
        lineas = seccion(tipo, ps)
        if lineas:
            print(f"\n-- {ps} --")
            print("\n".join(lineas))
    print(f"\nDetalle: references/playbooks/{tipo}.md")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("accion", nargs="?", choices=["lista"])
    ap.add_argument("--feature")
    ap.add_argument("--tipo", choices=TIPOS)
    ap.add_argument("--paso", choices=PASOS)
    ap.add_argument("--actividad", choices=ACTIVIDADES)
    a = ap.parse_args()
    if a.accion == "lista":
        print("tipos de feature (add.py --kind):")
        for t in TIPOS:
            print(f"  {t:14} {resumen(t)}")
        print("actividades (playbook.py --actividad):")
        for t in ACTIVIDADES:
            print(f"  {t:14} {texto_actividad(t).splitlines()[2].strip()}")
        return
    if a.actividad:
        print(texto_actividad(a.actividad))
        return
    if a.feature:
        p = paths()
        f = get_feature(load_backlog(p), a.feature)
        tipo = f.get("kind") or "feature"
        imprimir(tipo, a.paso)
        sp = spec_path(p, f)
        if sp.exists():
            faltas = problemas_spec(p, f, sp.read_text(encoding="utf-8"))
            for x in faltas:
                print(f"[!]  spec: {x}")
        return
    if a.tipo:
        imprimir(a.tipo, a.paso)
        return
    ap.error("indica --feature, --tipo o lista")


if __name__ == "__main__":
    main()
