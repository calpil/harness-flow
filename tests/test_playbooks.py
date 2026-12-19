"""Metodo de trabajo: playbooks por tipo, modo guia y sus gates (decisiones del usuario, 2026-12-19).

Cada idea del metodo tiene un script que la mide y un gate que se niega:

- Tipo: bug -> AC [reproduccion] que falla sobre la base con los tests de la rama; refactor -> AC
  [invariante] que pasa en la base; investigacion -> ## Pregunta, informe y un diff solo en docs/.
- TDD en rojo: en feature y bug, cada AC con comando falla sobre la base.
- Spec: ## Objetivo y cambio minimo; ## Diseno e interrogatorio si cruza servicios; DA-n resueltas.
- revision no sella un approved con relleno, con la base atrasada, con una decision que se aparta sin
  respuesta, sin la medicion de un AC [rendimiento] ni sin las skills del playbook leidas.
- Se activa con rules.require_playbook (init.py la deja activa); sin ella nada cambia.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import comun  # noqa: E402
import enjambre  # noqa: E402
import interrogar  # noqa: E402
import normas  # noqa: E402
import playbook  # noqa: E402
import relleno  # noqa: E402
from test_metodo_extra import png  # noqa: E402

OBJETIVO = "\n## Objetivo y cambio minimo\n\nEl valor publicado pasa a ser 2; basta cambiar el archivo de valor.\n"
PRINCIPIOS = [s["id"] for s in normas.SKILLS_PRINCIPIO]


def escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def sh(*args: str, cwd: Path) -> str:
    r = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, f"{args}: {r.stdout}\n{r.stderr}"
    return r.stdout.strip()


def correr(script: str, *args: str, cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, HARNESS_SIN_CONTEXTO="1", HARNESS_SIN_HUB="1", HARNESS_SIN_CBM="1", HARNESS_POR="Tester")
    for k in ("CLAUDECODE", "CLAUDE_CONFIG_DIR", "HARNESS_HOST"):
        env.pop(k, None)
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=str(cwd),
                       capture_output=True, text=True, env=env)
    r.todo = r.stdout + r.stderr              # los gates rechazan por stderr y explican por stdout
    return r


def spec(acs: str, extra: str = "", objetivo: bool = True) -> str:
    return ("# Spec - Feature #1: caso\n\nEstado: draft\n" + (OBJETIVO if objetivo else "")
            + f"\n## Criterios de aceptacion\n\n{acs}\n{extra}")


class Proyecto(unittest.TestCase):
    """Un repo con una feature, sin PRD exigido, listo para approve-spec, worktree, verify y revision."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-playbook-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def proyecto(self, kind: str, spec_text: str, archivos: dict[str, str] | None = None,
                 playbook_activo: bool = True, rules_extra: dict | None = None, feature_extra: dict | None = None) -> Path:
        root = self.tmp / "proyecto"
        root.mkdir(parents=True, exist_ok=True)
        if not (root / ".git").exists():
            sh("git", "init", "-q", "-b", "develop", cwd=root)
            sh("git", "config", "user.email", "t@example.invalid", cwd=root)
            sh("git", "config", "user.name", "Tester", cwd=root)
        rules = {"rama_base": "develop", "require_docs_al_dia": False, "require_spec_approved": True,
                 "require_review": False, "require_verify_green": False, "require_leccion": False,
                 "require_feature_map": False, "require_consulta_normas": False}
        if playbook_activo:
            rules["require_playbook"] = True
        rules.update(rules_extra or {})
        f = dict({"id": 1, "name": "caso", "kind": kind, "status": "todo"}, **(feature_extra or {}))
        for rel, txt in (archivos or {"src/valor.txt": "1\n"}).items():
            escribir(root / rel, txt)
        escribir(root / "docs" / f"spec-feature-1-{comun.slugify('caso')}.md", spec_text)
        escribir(root / "harness" / "feature_list.json",
                 json.dumps({"project": "demo", "rules": rules, "features": [f]}, indent=2) + "\n")
        sh("git", "add", "-A", cwd=root)
        sh("git", "commit", "-q", "--allow-empty", "-m", "init", cwd=root)
        self.root = root
        return root

    def backlog(self) -> dict:
        return json.loads((self.root / "harness" / "feature_list.json").read_text(encoding="utf-8"))

    def guardar(self, data: dict) -> None:
        (self.root / "harness" / "feature_list.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    def feature(self) -> dict:
        return self.backlog()["features"][0]

    def spec_path(self) -> Path:
        return self.root / "docs" / f"spec-feature-1-{comun.slugify('caso')}.md"

    def aprobar(self) -> subprocess.CompletedProcess:
        return correr("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T", cwd=self.root)

    def aprobado(self) -> None:
        r = self.aprobar()
        self.assertEqual(0, r.returncode, r.todo)

    def arrancar(self) -> Path:
        r = correr("worktree.py", "start", "--feature", "1", "--delegado", "--yes", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        return Path(self.feature()["worktree"])

    def commitear(self, wt: Path, archivos: dict[str, str], msg: str = "cambio") -> None:
        for rel, txt in archivos.items():
            escribir(wt / rel, txt)
        sh("git", "add", "-A", cwd=wt)
        sh("git", "commit", "-q", "-m", msg, cwd=wt)

    def leer(self, *refs: str) -> None:
        for ref in refs:
            r = correr("normas.py", "--ref", ref, "--completa", "--feature", "1", cwd=self.root)
            self.assertEqual(0, r.returncode, r.todo[-400:])

    def sin_acta_de_normas(self) -> None:
        """El acta de normas y sus skills de libro se prueban en test_normas y test_skills_libro."""
        data = self.backlog()
        for k in ("normas_en_acta", "skills_libro"):
            data["features"][0].pop(k, None)
        self.guardar(data)

    def revisar(self, veredicto: str, extra: str = "") -> subprocess.CompletedProcess:
        escribir(self.root / "docs" / "review-1.md", "# Review #1\n\n| AC | Veredicto | Evidencia |\n"
                 "| --- | --- | --- |\n| AC-1 | cumple | src/valor.txt:1 |\n" + extra)
        return correr("gate.py", "revision", "--feature", "1", "--veredicto", veredicto, "--por", "T", cwd=self.root)


class TextoTests(unittest.TestCase):
    def test_cada_tipo_tiene_su_playbook_con_una_seccion_por_rol(self):
        for tipo in playbook.TIPOS:
            with self.subTest(tipo=tipo):
                for paso in playbook.PASOS:
                    self.assertTrue(playbook.seccion(tipo, paso), f"{tipo} sin seccion ({paso})")
                self.assertTrue(playbook.resumen(tipo))

    def test_cada_actividad_tiene_su_playbook(self):
        for act in playbook.ACTIVIDADES:
            with self.subTest(actividad=act):
                self.assertIn("# Actividad:", playbook.texto_actividad(act))
        r = correr("playbook.py", "--actividad", "incidente", cwd=RAIZ)
        self.assertEqual(0, r.returncode)
        self.assertIn("Mitiga primero", r.todo)

    def test_add_acepta_los_seis_tipos_y_cada_uno_tiene_su_prefijo_de_rama(self):
        r = correr("add.py", "--help", cwd=RAIZ)
        for tipo in playbook.TIPOS:
            self.assertIn(tipo, r.todo)
        self.assertEqual(["bugfix/", "refactor/", "spike/", "feature/", "feature/"],
                         [playbook.prefijo_rama(t) for t in ("bug", "refactor", "investigacion", "task", None)])

    def test_las_skills_de_principios_tienen_la_forma_de_una_skill_del_arnes(self):
        self.assertEqual({"producto", "leader", "implementer", "revisor", "cierre"},
                         {p for s in normas.SKILLS_PRINCIPIO for p in s["pasos"]}, "un principio por paso")
        for sid in PRINCIPIOS:
            with self.subTest(skill=sid):
                texto = normas.ruta_skill(sid).read_text(encoding="utf-8")
                self.assertIn(f"name: {sid}\n", texto)
                self.assertIn('description: "Usar en harness-flow', texto)
                titulos = [normas._sin_tildes(c["titulo"]) for c in normas.secciones(texto)]
                for seccion in ("cuando se carga", "reglas del paso", "checklist"):
                    self.assertIn(seccion, titulos)
                self.assertGreaterEqual(texto.count("\n- [ ] "), 5)

    def test_una_skill_de_stack_se_lee_por_referencia_y_no_sale_de_las_plantillas(self):
        ruta = normas.ruta_referencia("stack:golang-hexagonal/debug-targeted")
        self.assertEqual("stack:golang-hexagonal/debug-targeted", normas.nombre_ref(ruta))
        for malo in ("stack:../x/y", "stack:golang-hexagonal/no-existe", "stack:golang-hexagonal"):
            self.assertIsNone(normas.ruta_referencia(malo))


class ReglaDelProyectoTests(Proyecto):
    def test_sin_la_regla_nada_cambia_y_la_feature_no_queda_marcada(self):
        self.proyecto("bug", spec("- AC-1: devuelve 2. `verificar: true`\n", objetivo=False), playbook_activo=False)
        self.aprobado()
        f = self.feature()
        self.assertFalse(any(f.get(k) for k in ("playbook", "anti_relleno", "tdd_rojo")))

    def test_con_la_regla_la_primera_aprobacion_deja_las_tres_marcas(self):
        self.proyecto("feature", spec("- AC-1: el valor es 2. `verificar: grep -qx 2 src/valor.txt`\n"))
        self.aprobado()
        f = self.feature()
        self.assertEqual((True, True, True), (f.get("playbook"), f.get("anti_relleno"), f.get("tdd_rojo")))

    def test_tdd_rojo_se_apaga_solo_y_un_valor_que_no_es_booleano_falla(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n"), rules_extra={"tdd_rojo": False})
        self.aprobado()
        self.assertEqual((True, None), (self.feature().get("playbook"), self.feature().get("tdd_rojo")))
        self.assertRaises(ValueError, playbook.regla, {"require_playbook": "si"})

    def test_un_proyecto_nuevo_nace_con_la_regla_activa(self):
        nuevo = self.tmp / "nuevo"
        nuevo.mkdir()
        r = correr("init.py", "--project", "demo", "--local", cwd=nuevo)
        self.assertEqual(0, r.returncode, r.todo)
        rules = json.loads((nuevo / "harness" / "feature_list.json").read_text(encoding="utf-8"))["rules"]
        self.assertIs(True, rules["require_playbook"])


class SpecTests(Proyecto):
    def test_sin_objetivo_y_cambio_minimo_no_se_aprueba(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n", objetivo=False))
        r = self.aprobar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("Objetivo y cambio minimo", r.todo)

    def test_el_hueco_de_la_plantilla_no_cuenta_como_objetivo(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n", objetivo=False).replace(
            "\n## Criterios", "\n## Objetivo y cambio minimo\n\n<Que cambia y para quien, en una frase.>\n\n## Criterios"))
        self.assertNotEqual(0, self.aprobar().returncode)

    def test_un_bug_necesita_un_ac_de_reproduccion_con_comando(self):
        self.proyecto("bug", spec("- AC-1 [costura: servicio]: devuelve 2. `verificar: true`\n"))
        r = self.aprobar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("[reproduccion]", r.todo)

    def test_un_refactor_necesita_un_invariante_y_una_investigacion_su_pregunta(self):
        self.proyecto("refactor", spec("- AC-1: el modulo se divide en dos. `verificar: true`\n"))
        self.assertIn("[invariante]", self.aprobar().todo)
        self.proyecto("investigacion", spec("- AC-1: el informe compara A y B. `verificar: true`\n"))
        self.assertIn("## Pregunta", self.aprobar().todo)
        self.proyecto("investigacion", spec("- AC-1: el informe compara A y B. `verificar: true`\n",
                                            "\n## Pregunta\n\nCual libreria de colas aguanta 1.000 msg/s?\n"))
        self.aprobado()

    def test_una_feature_que_cruza_servicios_necesita_diseno_e_interrogatorio(self):
        dos = {"microservicios": ["ms-envios-service", "ms-stock-service"]}
        self.proyecto("feature", spec("- AC-1: el valor es 2. `verificar: true`\n"), feature_extra=dos)
        r = self.aprobar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("`## Diseno`", r.todo)
        self.assertIn("interrogatorio (la feature cruza servicios)", r.todo)
        diseno = ("\n## Diseno\n\n- Interfaces: envios publica `EnvioDespachado`; stock lo consume.\n"
                  "- Dependencias: stock depende del evento; si llega dos veces, descuenta una sola.\n"
                  "- Alternativa descartada: llamada HTTP directa, porque acopla la disponibilidad.\n")
        self.spec_path().write_text(spec("- AC-1: el valor es 2. `verificar: true`\n", diseno), encoding="utf-8")
        r = self.aprobar()
        self.assertNotIn("`## Diseno`", r.todo)
        self.assertIn("falta interrogatorio-1.md", r.todo)
        escribir(self.root / "docs" / "interrogatorio-1.md", "# Interrogatorio - Feature #1\n\n"
                 "| # | Objecion | Severidad | Respuesta |\n| --- | --- | --- | --- |\n"
                 "| 1 | Si el evento llega dos veces, AC-1 descuenta doble | bloqueante | Se agrego la clave de idempotencia al diseno |\n"
                 "| 2 | El spec no dice que pasa si stock esta caido una hora | mayor | |\n"
                 "| 3 | El nombre del evento choca con el del SDD D-4 | menor | No aplica: D-4 habla del evento de reembolso |\n")
        r = self.aprobar()
        self.assertIn("objecion 2 (mayor) sin respuesta", r.todo)
        texto = (self.root / "docs" / "interrogatorio-1.md").read_text(encoding="utf-8")
        (self.root / "docs" / "interrogatorio-1.md").write_text(
            texto.replace("| mayor | |", "| mayor | El evento queda en la cola: se agrego al diseno |"), encoding="utf-8")
        self.aprobado()

    def test_un_interrogatorio_con_menos_de_tres_objeciones_no_cuestiono_nada(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n"))
        escribir(self.root / "docs" / "interrogatorio-1.md",
                 "| # | Objecion | Severidad | Respuesta |\n| --- | --- | --- | --- |\n"
                 "| 1 | El AC-1 pasaria aunque la feature no existiera | grave | Se cambio el comando |\n")
        ps = interrogar.problemas({"docs": self.root / "docs"}, {"id": 1})
        self.assertTrue(any("1 objecion(es)" in x for x in ps))
        self.assertTrue(any("severidad 'grave' no vale" in x for x in ps))


class DecisionesAbiertasTests(Proyecto):
    """Las DA-n rigen con o sin la regla del proyecto: el spec las declara."""
    ABIERTA = "\n## Decisiones abiertas\n\n- DA-1: cache en memoria o en Redis\n"

    def decidir(self, *args: str) -> subprocess.CompletedProcess:
        return correr("arena.py", "decidir", "--feature", "1", "--decision", "DA-1", *args, cwd=self.root)

    def test_una_decision_abierta_impide_aprobar(self):
        self.proyecto("feature", spec("- AC-1: responde. `verificar: true`\n", self.ABIERTA), playbook_activo=False)
        r = self.aprobar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("DA-1 sigue abierta", r.todo)

    def test_la_decide_el_usuario_y_el_spec_tiene_que_decir_lo_mismo_que_el_registro(self):
        self.proyecto("feature", spec("- AC-1: responde. `verificar: true`\n", self.ABIERTA), playbook_activo=False)
        r = self.decidir("--gana", "memoria", "--motivo", "un solo proceso, sin red", "--sin-arena")
        self.assertNotEqual(0, r.returncode, "sin --yes no decide el agente")
        self.assertEqual(0, self.decidir("--gana", "memoria", "--motivo", "un solo proceso, sin red",
                                         "--sin-arena", "--yes").returncode)
        self.assertIn("todavia la muestra abierta", self.aprobar().todo)
        self.spec_path().write_text(self.spec_path().read_text(encoding="utf-8").replace(
            "- DA-1:", "- DA-1 (decidida: redis):"), encoding="utf-8")
        self.assertIn("el registro dice 'memoria'", self.aprobar().todo)
        self.spec_path().write_text(self.spec_path().read_text(encoding="utf-8").replace(
            "(decidida: redis)", "(decidida: memoria)"), encoding="utf-8")
        self.aprobado()

    def test_decidida_en_el_spec_sin_registro_no_se_aprueba(self):
        self.proyecto("feature", spec("- AC-1: responde. `verificar: true`\n",
                                      "\n## Decisiones abiertas\n\n- DA-1 (decidida: redis): cache\n"),
                      playbook_activo=False)
        self.assertIn("no hay registro", self.aprobar().todo)

    def test_con_la_regla_una_decision_abierta_tambien_pide_el_interrogatorio(self):
        self.proyecto("feature", spec("- AC-1: responde. `verificar: true`\n", self.ABIERTA))
        self.assertIn("interrogatorio (la feature trae decisiones abiertas)", self.aprobar().todo)


class ArenaTests(Proyecto):
    def test_la_arena_corre_las_alternativas_y_solo_deja_elegir_una_que_funciona(self):
        self.proyecto("feature", spec("- AC-1: responde. `verificar: true`\n",
                                      "\n## Decisiones abiertas\n\n- DA-1: suma en un paso o en dos\n"),
                      playbook_activo=False)
        r = correr("arena.py", "abrir", "--feature", "1", "--decision", "DA-1", "--alternativa", "uno",
                   "--alternativa", "dos", "--comando", "sh medir.sh", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        wts = {k: Path(v["worktree"]) for k, v in self.feature()["arenas"]["DA-1"]["alternativas"].items()}
        self.assertTrue(all(p.is_dir() for p in wts.values()))
        escribir(wts["uno"] / "medir.sh", "echo 'ops/s: 120'\n")
        escribir(wts["dos"] / "medir.sh", "echo 'ops/s: 300'; exit 3\n")

        def decidir(gana: str, motivo: str) -> subprocess.CompletedProcess:
            return correr("arena.py", "decidir", "--feature", "1", "--decision", "DA-1", "--gana", gana,
                          "--motivo", motivo, cwd=self.root)

        self.assertNotEqual(0, decidir("uno", "todavia no se corrio").returncode)
        r = correr("arena.py", "correr", "--feature", "1", "--decision", "DA-1", "--repeticiones", "2",
                   "--metrica", r"ops/s: (\d+)", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        informe = (self.root / "docs" / "arena-1-da-1.md").read_text(encoding="utf-8")
        self.assertIn("| uno | pasa |", informe)
        self.assertIn("| dos | falla [3, 3] |", informe)
        self.assertEqual(120.0, self.feature()["arenas"]["DA-1"]["resultados"]["por_alternativa"]["uno"]["metrica"])
        r = decidir("dos", "la metrica es mayor")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no paso el comando", r.todo)
        self.assertEqual(0, decidir("uno", "la unica que pasa el comando").returncode)
        d = self.feature()["decisiones"]["DA-1"]
        self.assertEqual(("uno", "arena", "docs/arena-1-da-1.md"), (d["gana"], d["origen"], d["evidencia"]))
        r = correr("arena.py", "limpiar", "--feature", "1", "--decision", "DA-1", "--borrar-ramas", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertFalse(any(p.exists() for p in wts.values()))
        ramas = sh("git", "branch", "--list", "arena/*", cwd=self.root)
        self.assertIn("arena/1-da-1-uno", ramas)
        self.assertNotIn("arena/1-da-1-dos", ramas)
        self.spec_path().write_text(self.spec_path().read_text(encoding="utf-8").replace(
            "- DA-1:", "- DA-1 (decidida: uno):"), encoding="utf-8")
        self.aprobado()

    def test_una_arena_necesita_dos_alternativas_y_una_decision_con_nombre_da(self):
        self.proyecto("feature", spec("- AC-1: responde. `verificar: true`\n"), playbook_activo=False)
        r = correr("arena.py", "abrir", "--feature", "1", "--decision", "DA-1", "--alternativa", "uno", cwd=self.root)
        self.assertNotEqual(0, r.returncode)
        r = correr("arena.py", "abrir", "--feature", "1", "--decision", "D2", "--alternativa", "a",
                   "--alternativa", "b", cwd=self.root)
        self.assertIn("DA-<n>", r.todo)


class VerifyTests(Proyecto):
    BUG = "- AC-1 [costura: servicio] [reproduccion]: el valor es 2. `verificar: sh tests/check.sh`\n"

    def verify(self) -> subprocess.CompletedProcess:
        return correr("gate.py", "verify", "--feature", "1", cwd=self.root)

    def test_el_test_de_un_bug_tiene_que_fallar_sobre_el_codigo_de_la_base(self):
        self.proyecto("bug", spec(self.BUG))
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"tests/check.sh": "grep -qx 2 src/valor.txt\n", "src/valor.txt": "2\n"})
        r = self.verify()
        self.assertEqual(0, r.returncode, r.todo)
        self.assertIn("falla en la base, como debe", r.todo)
        self.assertEqual(0, self.feature()["last_verify"]["playbook_fallos"])
        self.assertEqual(2, len(sh("git", "worktree", "list", cwd=self.root).splitlines()),
                         "raiz y worktree de la feature: el arbol temporal de la base no queda")

    def test_un_test_que_pasa_sin_el_arreglo_no_reproduce_el_bug(self):
        self.proyecto("bug", spec(self.BUG))
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"tests/check.sh": "test -f src/valor.txt\n", "src/valor.txt": "2\n"})
        r = self.verify()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no reproduce el bug", r.todo)
        self.assertEqual(1, self.feature()["last_verify"]["playbook_fallos"])

    def test_el_ac_de_una_feature_tiene_que_fallar_sin_el_cambio(self):
        """TDD en rojo: un comando que pasa sobre la base no depende de la feature."""
        self.proyecto("feature", spec("- AC-1: el valor es 2. `verificar: grep -qx 2 src/valor.txt`\n"
                                      "- AC-2: el archivo existe. `verificar: test -f src/valor.txt`\n"))
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"src/valor.txt": "2\n"})
        r = self.verify()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("[ok] AC-1 falla en la base, como debe", r.todo)
        self.assertIn("[!!] AC-2 PASA sobre el codigo de la base", r.todo)
        self.assertIn("marcalo [invariante]", r.todo)

    def test_una_guarda_de_regresion_marcada_invariante_pasa_en_la_base(self):
        self.proyecto("feature", spec("- AC-1: el valor es 2. `verificar: grep -qx 2 src/valor.txt`\n"
                                      "- AC-2 [invariante]: el archivo existe. `verificar: test -f src/valor.txt`\n"))
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"src/valor.txt": "2\n"})
        r = self.verify()
        self.assertEqual(0, r.returncode, r.todo)
        self.assertIn("AC-2 [invariante] pasa en la base", r.todo)

    def test_con_tdd_rojo_apagado_la_feature_no_se_mide_sobre_la_base(self):
        self.proyecto("feature", spec("- AC-1: el archivo existe. `verificar: test -f src/valor.txt`\n"),
                      rules_extra={"tdd_rojo": False})
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"src/valor.txt": "2\n"})
        r = self.verify()
        self.assertEqual(0, r.returncode, r.todo)
        self.assertNotIn("-- playbook", r.todo)

    def test_el_invariante_de_un_refactor_pasa_en_la_base_y_uno_que_falla_ahi_no_prueba_nada(self):
        self.proyecto("refactor", spec("- AC-1 [invariante]: el valor sigue en 1. `verificar: grep -qx 1 src/valor.txt`\n"
                                       "- AC-2 [invariante]: existe el modulo nuevo. `verificar: test -f src/nuevo.txt`\n"))
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"src/nuevo.txt": "x\n"})
        r = self.verify()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("[ok] AC-1 [invariante] pasa en la base", r.todo)
        self.assertIn("[!!] AC-2 [invariante] FALLA en la base", r.todo)

    def test_una_feature_aprobada_antes_de_la_regla_no_se_mide_por_tipo(self):
        self.proyecto("bug", spec(self.BUG))
        self.aprobado()
        data = self.backlog()
        for k in ("playbook", "tdd_rojo"):
            data["features"][0].pop(k)
        self.guardar(data)
        wt = self.arrancar()
        self.commitear(wt, {"tests/check.sh": "true\n"})
        r = self.verify()
        self.assertEqual(0, r.returncode, r.todo)
        self.assertNotIn("-- playbook", r.todo)


class RevisionTests(Proyecto):
    """Lo que impide sellar un approved. Devolver el trabajo (changes_requested) nunca se bloquea."""

    def preparar(self, kind: str = "feature", acs: str = "- AC-1: el valor es 2. `verificar: true`\n",
                 extra: str = "", archivos: dict[str, str] | None = None, principios: bool = True) -> Path:
        self.proyecto(kind, spec(acs, extra), archivos=archivos)
        self.aprobado()
        self.sin_acta_de_normas()
        wt = self.arrancar()
        if principios:
            self.leer(*PRINCIPIOS)
        return wt

    def test_sin_las_skills_de_principios_leidas_no_se_aprueba(self):
        wt = self.preparar(principios=False)
        self.commitear(wt, {"src/valor.txt": "2\n"})
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        for sid in PRINCIPIOS:
            self.assertIn(f"skill de principios sin leer: {sid}", r.todo)
        self.leer(*PRINCIPIOS)
        r = self.revisar("approved")
        self.assertEqual(0, r.returncode, r.todo)

    def test_el_relleno_impide_aprobar_hasta_limpiarlo_o_declararlo(self):
        wt = self.preparar()
        self.commitear(wt, {"src/app.ts": "export const total = 2;\nconsole.log('aqui', total);\n"
                                          "// TODO revisar el redondeo\n"})
        r = correr("relleno.py", "check", "--feature", "1", cwd=self.root)
        self.assertEqual(1, r.returncode)
        self.assertIn("depuracion", r.todo)
        self.assertIn("todo-sin-ficha", r.todo)
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("relleno", r.todo)
        self.assertEqual(0, self.revisar("changes_requested").returncode, "devolver el trabajo no se bloquea")
        self.commitear(wt, {"src/app.ts": "export const total = 2;\n// TODO revisar el redondeo\n"})
        claves = [h["clave"] for h in json.loads(correr("relleno.py", "check", "--feature", "1", "--json",
                                                        cwd=self.root).stdout)["pendientes"]]
        self.assertEqual(1, len(claves))

        def declarar(motivo: str) -> subprocess.CompletedProcess:
            return correr("relleno.py", "declarar", "--feature", "1", "--clave", claves[0], "--motivo", motivo,
                          cwd=self.root)

        self.assertNotEqual(0, declarar("corto").returncode, "un motivo sin contenido no declara")
        self.assertEqual(0, declarar("lo resuelve la #9, que ya esta en el backlog").returncode)
        r = self.revisar("approved")
        self.assertEqual(0, r.returncode, r.todo)

    def test_una_decision_que_se_aparta_del_spec_exige_respuesta_en_el_review(self):
        wt = self.preparar()
        self.commitear(wt, {"src/valor.txt": "2\n"})

        def anotar(*a: str) -> subprocess.CompletedProcess:
            return correr("decision.py", "anotar", "--feature", "1", *a, cwd=self.root)

        self.assertEqual(0, anotar("--titulo", "el valor se lee una vez al arrancar",
                                   "--porque", "evita abrir el archivo en cada pedido").returncode)
        r = self.revisar("approved")
        self.assertEqual(0, r.returncode, "una decision que no se aparta no exige nada: " + r.todo)
        self.assertNotEqual(0, anotar("--titulo", "se guarda como texto", "--porque", "el AC pedia un numero",
                                      "--se-aparta", "spec").returncode, "--se-aparta va con --de")
        self.assertEqual(0, anotar("--titulo", "se guarda como texto y no como numero",
                                   "--porque", "el archivo ya era de texto", "--se-aparta", "spec", "--de", "AC-1").returncode)
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("la decision DI-2 se aparta del spec (AC-1)", r.todo)
        r = self.revisar("approved", "\nDI-2: se acepta, el consumidor ya lo lee como texto.\n")
        self.assertEqual(0, r.returncode, r.todo)
        tsv = correr("decision.py", "lista", "--feature", "1", "--tsv", cwd=self.root).stdout.splitlines()
        self.assertEqual(3, len(tsv))
        self.assertTrue(tsv[2].startswith("DI-2\t"))
        briefing = correr("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout
        self.assertIn("DI-2: se guarda como texto y no como numero  [se aparta del spec: AC-1]", briefing)

    def test_con_la_base_atrasada_en_un_archivo_compartido_no_se_aprueba(self):
        wt = self.preparar(archivos={"src/valor.txt": "1\nb\nc\nd\ne\nf\ng\n"})
        self.commitear(wt, {"src/valor.txt": "2\nb\nc\nd\ne\nf\ng\n"})
        escribir(self.root / "src/valor.txt", "1\nb\nc\nd\ne\nf\notra\n")       # otra feature cerro sobre el mismo archivo
        sh("git", "commit", "-q", "-m", "otra feature", "src/valor.txt", cwd=self.root)
        r = correr("enjambre.py", "base", "--feature", "1", cwd=self.root)
        self.assertEqual(1, r.returncode)
        self.assertIn("src/valor.txt", r.todo)
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("la base cambio 1 archivo(s) que la feature tambien cambia", r.todo)
        sh("git", "merge", "-q", "--no-edit", "develop", cwd=wt)
        self.assertEqual(0, correr("enjambre.py", "base", "--feature", "1", cwd=self.root).returncode)
        r = self.revisar("approved")
        self.assertEqual(0, r.returncode, r.todo)

    def test_un_ac_de_rendimiento_exige_la_medicion_de_antes_y_despues(self):
        wt = self.preparar(acs="- AC-1 [rendimiento]: responde en menos de 200 ms. `verificar: true`\n")
        self.commitear(wt, {"src/valor.txt": "2\n"})
        escribir(self.root / "docs" / "impl-1.md", "## AC-1\n\nsrc/valor.txt:1\n\n## Medicion\n\nQuedo mas rapido.\n")
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("`## Medicion` con el numero de antes y el de", r.todo)
        escribir(self.root / "docs" / "impl-1.md", "## AC-1\n\nsrc/valor.txt:1\n\n## Medicion\n\n"
                 "Comando: `sh bench.sh`, mediana de 5.\n\n- Antes: 410 ms\n- Despues: 150 ms\n")
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode, "el texto no basta: hace falta la medicion registrada")
        self.assertIn("exige la optimizacion medida", r.todo)
        escribir(wt / "bench.sh", "cat ms.txt\n")
        escribir(wt / "ms.txt", "ms: 410\n")
        opt = lambda *a: correr("optimizar.py", *a, "--feature", "1", cwd=self.root)  # noqa: E731
        self.assertEqual(0, opt("iniciar", "--comando", "sh bench.sh", "--metrica", r"ms: (\d+)", "--objetivo", "200",
                                "--repeticiones", "3").returncode)
        escribir(wt / "ms.txt", "ms: 150\n")
        self.assertEqual(0, opt("intento", "--nota", "indice en la consulta").returncode)
        self.commitear(wt, {"ms.txt": "ms: 150\n"})
        r = self.revisar("approved")
        self.assertEqual(0, r.returncode, r.todo)

    def test_una_investigacion_se_aprueba_solo_con_su_informe_y_sin_codigo(self):
        wt = self.preparar("investigacion", extra="\n## Pregunta\n\nCual cola aguanta la carga?\n")
        self.commitear(wt, {"src/prototipo.ts": "export const cola = 1;\n"})
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("falta el informe", r.todo)
        self.assertIn("src/prototipo.ts", r.todo)
        sh("git", "rm", "-q", "src/prototipo.ts", cwd=wt)
        sh("git", "commit", "-q", "-m", "sin prototipo", cwd=wt)
        escribir(self.root / "docs" / "investigacion-1.md",
                 "# Investigacion #1\n\n## Pregunta\n\nCual cola?\n\n## Respuesta\n\nLa A.\n\n"
                 "## Evidencia\n\n`bench.sh` dio 1.200 msg/s con A y 400 con B.\n")
        r = self.revisar("approved")
        self.assertEqual(0, r.returncode, r.todo)


class TerceraTandaEnLosGatesTests(Proyecto):
    """Radio de impacto, paridad visual, dominio critico, relevo, lecciones y autonomia, conectados a los gates."""
    AC = "- AC-1: el valor es 2. `verificar: grep -qx 2 src/valor.txt`\n"

    def listo_para_revisar(self, acs: str | None = None, **kw) -> Path:
        self.proyecto("feature", spec(acs or self.AC), **kw)
        self.aprobado()
        self.sin_acta_de_normas()
        wt = self.arrancar()
        self.leer(*PRINCIPIOS)
        return wt

    def test_el_review_responde_por_el_codigo_fuera_del_diff_que_usa_lo_cambiado(self):
        wt = self.listo_para_revisar()
        escribir(self.root / "graphify-out" / "graph.json", json.dumps({
            "nodes": [{"id": "v", "source_file": "src/valor.txt"}, {"id": "u", "source_file": "src/uso.ts"},
                      {"id": "t", "source_file": "src/uso.spec.ts"}],
            "links": [{"source": "u", "target": "v", "relation": "imports"}, {"source": "t", "target": "v", "relation": "imports"}]}))
        self.commitear(wt, {"src/valor.txt": "2\n"})
        r = correr("impacto.py", "--feature", "1", cwd=self.root)
        self.assertIn("src/uso.ts", r.stdout)
        self.assertIn("RADIO DE IMPACTO", correr("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout)
        r = self.revisar("approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("`## Radio de impacto`", r.todo)
        self.assertIn("src/uso.ts", r.todo)
        self.assertNotIn("uso.spec.ts", r.todo.split("Radio de impacto")[-1], "los tests no exigen respuesta")
        r = self.revisar("approved", "\n## Radio de impacto\n\n- src/uso.ts: lee el valor como texto; probado con 2.\n")
        self.assertEqual(0, r.returncode, r.todo)
        self.assertEqual(["changes_requested", "approved"][1:], [x["veredicto"] for x in self.feature()["revisiones"]][-1:])

    def test_cada_ronda_de_review_queda_registrada_para_el_nivel_de_autonomia(self):
        wt = self.listo_para_revisar()
        self.commitear(wt, {"src/valor.txt": "2\n"})
        self.assertEqual(0, self.revisar("changes_requested").returncode)
        self.assertEqual(0, self.revisar("approved", "\nSegunda ronda.\n").returncode)
        self.assertEqual(["changes_requested", "approved"], [x["veredicto"] for x in self.feature()["revisiones"]])

    def test_un_ac_visual_se_mide_contra_su_imagen_base_y_no_en_rojo(self):
        self.proyecto("feature", spec("- AC-1 [costura: ui] [visual]: la pantalla de inicio no cambia. "
                                      "`verificar: sh capturar.sh`\n"), rules_extra={"require_feature_map": False})
        self.aprobado()
        wt = self.arrancar()
        destino = self.root / "docs" / "visual" / "1"
        png(destino / "base" / "inicio.png", 20, 20)
        png(wt / "captura.png", 20, 20)
        self.commitear(wt, {"capturar.sh": f"mkdir -p '{destino}/actual' && cp captura.png '{destino}/actual/inicio.png'\n"})
        r = correr("gate.py", "verify", "--feature", "1", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertIn("[ok] paridad visual: inicio.png", r.stdout)
        self.assertNotIn("PASA sobre el codigo de la base", r.stdout, "el comando de un AC [visual] solo captura")
        png(wt / "captura.png", 20, 20, manchas={(x, y): (0, 0, 0, 255) for x in range(20) for y in range(4)})
        r = correr("gate.py", "verify", "--feature", "1", cwd=self.root)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("[!!] paridad visual: inicio.png: 20.00% de los pixeles difiere", r.stdout)

    def test_una_feature_de_pagos_declara_y_comprueba_sus_propiedades(self):
        self.proyecto("feature", spec(self.AC), feature_extra={"name": "caso", "microservicios": ["ms-pagos-service"]})
        r = self.aprobar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("dominio critico", r.todo)
        self.assertIn("`## Propiedades`", r.todo)
        self.spec_path().write_text(spec(
            self.AC + "- AC-2 [costura: servicio] [formal]: P-1 se cumple. `verificar: sh modelo.sh`\n",
            "\n## Propiedades\n\n- P-1: reintentar un cobro con la misma clave no cobra dos veces\n"), encoding="utf-8")
        self.aprobado()
        brief = correr("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout
        self.assertIn("DOMINIO CRITICO", brief)

    def test_un_diff_que_toca_una_ruta_critica_exige_las_propiedades_aunque_el_nombre_no_lo_diga(self):
        wt = self.listo_para_revisar(rules_extra={"rutas_criticas": ["src/folios/**"]})
        self.commitear(wt, {"src/valor.txt": "2\n"})
        self.assertEqual(0, self.revisar("approved").returncode, "sin tocar la ruta critica no pide nada")
        self.commitear(wt, {"src/folios/rango.txt": "1-100\n"})
        r = self.revisar("approved", "\nSegunda ronda.\n")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("su diff toca src/folios/rango.txt, que es ruta critica", r.todo)
        self.assertIn("`## Propiedades`", r.todo)
        self.assertIn("gate.py enmienda", r.todo)

    def test_el_proyecto_puede_nacer_con_su_dominio_critico_declarado(self):
        nuevo = self.tmp / "nuevo"
        nuevo.mkdir()
        r = correr("init.py", "--project", "demo", "--local", "--dominio-critico", "folio, caf ,timbre",
                   "--rutas-criticas", "pkg-x-core/sii/**,**/folio*.go", cwd=nuevo)
        self.assertEqual(0, r.returncode, r.todo)
        rules = json.loads((nuevo / "harness" / "feature_list.json").read_text(encoding="utf-8"))["rules"]
        self.assertEqual((["folio", "caf", "timbre"], ["pkg-x-core/sii/**", "**/folio*.go"]),
                         (rules["dominio_critico"], rules["rutas_criticas"]))

    def test_soltar_una_feature_exige_la_nota_de_relevo_al_dia(self):
        self.proyecto("feature", spec(self.AC), rules_extra={"require_sync_remoto": False})
        self.aprobado()
        wt = self.arrancar()
        self.commitear(wt, {"src/valor.txt": "2\n"})
        r = correr("worktree.py", "liberar", "--feature", "1", cwd=self.root)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no tiene nota de relevo", r.todo)
        self.assertEqual(0, correr("relevo.py", "dejar", "--feature", "1", "--hecho", "AC-1 en verde, valor en 2",
                                   "--sigue", "falta la evidencia en docs/impl-1.md", cwd=self.root).returncode)
        self.assertIn("RETOMAS ESTA FEATURE", correr("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout)
        r = correr("worktree.py", "liberar", "--feature", "1", cwd=self.root)
        self.assertNotIn("nota de relevo", r.todo)

    def test_una_leccion_que_ya_se_repitio_no_se_acepta_otra_vez_al_cerrar(self):
        wt = self.listo_para_revisar(rules_extra={"require_sync_remoto": False})
        self.commitear(wt, {"src/valor.txt": "2\n"})
        data = self.backlog()
        data["features"] += [{"id": i, "name": f"vieja{i}", "status": "done", "leccion": "el-verde-no-es-evidencia"}
                             for i in (11, 12, 13)]
        self.guardar(data)
        r = correr("gate.py", "close", "--feature", "1", "--status", "done", "--to", "develop",
                   "--leccion", "el-verde-no-es-evidencia", cwd=self.root)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("ya cerro 3 features y se sigue repitiendo", r.todo)


class AutonomiaEnLosGatesTests(Proyecto):
    AC = "- AC-1: el valor es 2. `verificar: grep -qx 2 src/valor.txt`\n"

    def con_nivel(self, nivel: str | None, **kw) -> None:
        self.proyecto("feature", spec(self.AC), rules_extra=dict({"autonomia": True, "require_sync_remoto": False},
                                                                 **kw.pop("rules", {})), **kw)
        if nivel:
            data = self.backlog()
            data["autonomia"] = {"nivel": nivel, "desde": "2026-12-01T00:00:00Z"}
            self.guardar(data)

    def veredicto(self, veredicto: str = "aprobar") -> None:
        import autonomia
        texto = self.spec_path().read_text(encoding="utf-8")
        filas = "".join(f"| {c} | si | lo dice el objetivo del spec y su AC-1 |\n" for c in autonomia.CRITERIOS)
        if veredicto == "rechazar":
            filas = filas.replace("| alcance | si |", "| alcance | no |")
        escribir(self.root / "docs" / "aprobacion-1.md", f"# Aprobacion - Feature #1\n\nHuella: {autonomia.huella(texto)}\n"
                 f"Veredicto: {veredicto}\n\n| Criterio | Cumple | En que te basas |\n| --- | --- | --- |\n{filas}")

    def interrogatorio(self) -> None:
        escribir(self.root / "docs" / "interrogatorio-1.md", "| # | Objecion | Severidad | Respuesta |\n| --- | --- | --- | --- |\n"
                 + "".join(f"| {i} | El AC-1 no cubre el caso {i} del archivo de valor | menor | Queda cubierto por el grep exacto |\n"
                           for i in (1, 2, 3)))

    def autonomo(self) -> subprocess.CompletedProcess:
        return correr("gate.py", "approve-spec", "--feature", "1", "--autonomo", cwd=self.root)

    def test_en_nivel_asistido_o_sin_la_regla_nadie_aprueba_sin_una_persona(self):
        self.con_nivel(None)
        self.veredicto()
        self.interrogatorio()
        r = self.autonomo()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("nivel asistido, no autonomo", r.todo)
        self.aprobado()
        self.assertNotIn("aprobacion_autonoma", self.feature())

    def test_en_nivel_supervisado_el_aprobador_va_antes_y_queda_contrastado_con_la_persona(self):
        self.con_nivel("supervisado")
        r = self.aprobar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("antes del SI de la persona va el veredicto del aprobador", r.todo)
        self.veredicto("rechazar")
        self.aprobado()
        f = self.feature()
        self.assertEqual(("rechazar", False), (f["aprobador"]["veredicto"], f["aprobador"]["coincide"]))
        self.assertEqual("T", f["aprobado_por"])

    def test_en_nivel_autonomo_el_veredicto_del_aprobador_reemplaza_el_si(self):
        self.con_nivel("autonomo")
        r = self.autonomo()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("falta aprobacion-1.md", r.todo)
        self.veredicto()
        r = self.autonomo()
        self.assertIn("interrogatorio:", r.todo, "sin una persona, el interrogatorio va siempre")
        self.interrogatorio()
        r = self.autonomo()
        self.assertEqual(0, r.returncode, r.todo)
        f = self.feature()
        self.assertEqual(("aprobador (autonomia)", True), (f["aprobado_por"], f["aprobacion_autonoma"]))
        self.assertIn("approve-spec --autonomo", self.spec_path().read_text(encoding="utf-8"))
        self.assertIn("aprobadas sin una persona: 1", correr("autonomia.py", "informe", cwd=self.root).stdout)

    def test_un_rechazo_del_aprobador_o_el_dominio_critico_vuelven_a_la_persona(self):
        self.con_nivel("autonomo")
        self.interrogatorio()
        self.veredicto("rechazar")
        self.assertIn("rechazo el spec", self.autonomo().todo)
        self.con_nivel("autonomo", feature_extra={"microservicios": ["ms-pagos-service"]})
        self.veredicto()
        r = self.autonomo()
        self.assertNotEqual(0, r.returncode)

    def test_integrar_a_la_rama_base_lo_decide_siempre_una_persona_y_el_cierre_recalcula_el_nivel(self):
        self.con_nivel("autonomo")
        self.veredicto()
        self.interrogatorio()
        self.assertEqual(0, self.autonomo().returncode)
        wt = self.arrancar()
        self.commitear(wt, {"src/valor.txt": "2\n"})
        escribir(self.root / "docs" / "impl-1.md", "## AC-1\n\nsrc/valor.txt:1\n")
        sh("git", "add", "docs/", "harness/", cwd=self.root)          # close no integra sobre un arbol sucio
        sh("git", "commit", "-q", "-m", "docs: evidencia", cwd=self.root)
        cerrar = lambda *a: correr("gate.py", "close", "--feature", "1", "--status", "done", "--to", "develop", *a,  # noqa: E731
                                   cwd=self.root)
        r = cerrar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("integrar a la rama base lo decide siempre una persona", r.todo)
        self.assertIn("se aprobo SIN una persona", r.todo)
        r = cerrar("--yes")
        self.assertEqual(0, r.returncode, r.todo)
        self.assertEqual("done", self.feature()["status"])

    def test_un_incidente_baja_el_nivel_y_una_ficha_sin_persona_solo_entra_en_autonomo(self):
        self.con_nivel("autonomo")
        nueva = lambda nombre: correr("add.py", "--name", nombre, "--kind", "task", "--autonomo", "--peso",  # noqa: E731
                                      "es un comportamiento nuevo, no una enmienda", cwd=self.root)
        r = nueva("ajuste del listado")
        self.assertEqual(0, r.returncode, r.todo)
        r = nueva("reintentos del cobro con tarjeta")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("dominio critico", r.todo)
        r = correr("autonomia.py", "incidente", "--feature", "1", "--tipo", "rojo-postmerge", "--motivo",
                   "la suite de pagos quedo en rojo tras el merge", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertIn("autonomo -> supervisado", r.stdout)
        self.assertEqual("supervisado", self.backlog()["autonomia"]["nivel"])
        r = nueva("otro ajuste del listado")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("nivel supervisado, no autonomo", r.todo)
        self.assertIn("nivel SUPERVISADO", correr("estado.py", cwd=self.root).stdout)


class SkillsDeStackTests(Proyecto):
    """La skill de la plantilla del stack de cada repo, por tipo y paso."""

    def con_stack(self, sid: str = "golang-hexagonal"):
        import stack
        real = stack.detectar_stack_directorio

        def detectado(ruta, *a, **k):
            return dict(real(ruta, *a, **k), stack=sid, name=sid, confidence=100)
        return mock.patch.object(stack, "detectar_stack_directorio", detectado)

    def refs(self, kind: str, acs: str, paso: str) -> list[str]:
        p = {"root": self.root, "docs": self.root / "docs"}
        data = self.backlog()
        f = dict(data["features"][0], kind=kind)
        with self.con_stack():
            return [x["ref"] for x in playbook.skills_stack(p, data, f, spec(acs), con_diff=False) if x["paso"] == paso]

    def test_cada_tipo_pide_la_skill_de_su_stack_para_construir_y_para_revisar(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n"))
        S = "stack:golang-hexagonal/"
        simple = "- AC-1 [costura: servicio]: x. `verificar: true`\n"
        self.assertEqual([S + "add-feature", S + "write-tests"], self.refs("feature", simple, "implementer"))
        self.assertEqual([S + "architecture-review"], self.refs("feature", simple, "revisor"))
        self.assertEqual([S + "debug-targeted", S + "write-tests"], self.refs("bug", simple, "implementer"))
        self.assertEqual([S + "architecture-review"], self.refs("refactor", simple, "implementer"))
        self.assertEqual([], self.refs("investigacion", simple, "implementer"))
        endpoint = "- AC-1 [costura: endpoint] [negativo]: sin token responde 401. `verificar: true`\n"
        self.assertEqual([S + "add-feature", S + "write-tests", S + "add-api-endpoint"],
                         self.refs("feature", endpoint, "implementer"))
        self.assertEqual([S + "architecture-review", S + "security-review"], self.refs("feature", endpoint, "revisor"))

    def test_un_repo_sin_stack_normativo_no_pide_ninguna_y_una_excluida_tampoco(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n"))
        p = {"root": self.root, "docs": self.root / "docs"}
        data = self.backlog()
        self.assertEqual([], playbook.skills_stack(p, data, data["features"][0], spec("- AC-1: x.\n"), con_diff=False))
        data["rules"]["stack_skills_excluidas"] = {"golang-hexagonal": ["write-tests"]}
        with self.con_stack():
            refs = [x["skill"] for x in playbook.skills_stack(p, data, data["features"][0], spec("- AC-1: x.\n"), False)]
        self.assertEqual(["add-feature", "architecture-review"], refs)

    def test_la_lectura_registrada_de_la_skill_de_stack_la_quita_de_las_pendientes(self):
        self.proyecto("bug", spec("- AC-1 [reproduccion]: x. `verificar: true`\n"))
        p = {"root": self.root, "docs": self.root / "docs"}
        data = self.backlog()
        f = data["features"][0]
        with self.con_stack():
            antes = playbook.skills_sin_leer(p, data, f, spec("- AC-1: x.\n"), set(PRINCIPIOS))
        self.assertEqual(2, len(antes))
        self.assertIn("debug-targeted de golang-hexagonal", antes[0])
        self.leer("stack:golang-hexagonal/debug-targeted", "stack:golang-hexagonal/write-tests")
        leidas = normas.consultadas(self.root, 1)
        self.assertIn("stack:golang-hexagonal/debug-targeted", leidas)
        with self.con_stack():
            self.assertEqual([], playbook.skills_sin_leer(p, data, f, spec("- AC-1: x.\n"), leidas | set(PRINCIPIOS)))


class GuiaTests(Proyecto):
    def test_el_brief_el_briefing_y_el_modo_guia_traen_el_playbook_del_tipo(self):
        self.proyecto("refactor", spec("- AC-1 [invariante]: igual. `verificar: true`\n"))
        r = correr("modo.py", "--feature", "1", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("paso leader", r.todo)
        self.assertIn("El valor publicado pasa a ser 2", r.todo)
        self.assertIn("principios-enfoque", r.todo)
        self.aprobado()
        self.arrancar()
        r = correr("contexto.py", "brief", "--feature", "1", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("PLAYBOOK REFACTOR", r.todo)
        self.assertIn("principios-construccion", r.todo)
        self.assertIn("relleno.py check --feature 1", r.todo)
        r = correr("revision.py", "--feature", "1", "--briefing", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("PLAYBOOK REFACTOR", r.todo)
        self.assertIn("no cambió", r.todo)
        self.assertIn("principios-revision", r.todo)
        r = correr("modo.py", "--feature", "1", cwd=self.root)
        self.assertIn("paso implementer", r.todo)
        self.assertIn("LISTA DE TAREAS (playbook refactor, implementer", r.todo)
        self.assertIn("  [ ] Corre los invariantes antes de tocar nada.", r.todo)
        self.assertIn("skill(s) del playbook sin leer", r.todo)

    def test_el_modo_guia_dice_lo_que_approve_spec_va_a_rechazar(self):
        self.proyecto("bug", spec("- AC-1: x. `verificar: true`\n", objetivo=False))
        r = correr("modo.py", "--feature", "1", cwd=self.root)
        self.assertIn("[!] el spec no lo dice todavia", r.todo)
        self.assertIn("[!] falta `## Objetivo y cambio minimo`", r.todo)
        self.assertIn("[!] un bug necesita un AC `[reproduccion]`", r.todo)

    def test_el_interrogatorio_recibe_el_spec_y_la_forma_de_su_entrega(self):
        self.proyecto("feature", spec("- AC-1: x. `verificar: true`\n"))
        r = correr("interrogar.py", "briefing", "--feature", "1", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("| # | Objecion | Severidad | Respuesta |", r.todo)
        self.assertIn("El valor publicado pasa a ser 2", r.todo)
        self.assertEqual(1, correr("interrogar.py", "check", "--feature", "1", cwd=self.root).returncode)


class EnjambreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-enjambre-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_el_plan_separa_en_olas_lo_que_comparte_servicio_y_deja_esperando_lo_que_no_esta_listo(self):
        docs = self.tmp / "docs"
        feats = [
            {"id": 1, "name": "uno", "status": "in_progress", "microservicios": ["ms-pagos-service"]},
            {"id": 2, "name": "dos", "status": "todo", "microservicios": ["ms-stock-service"]},
            {"id": 3, "name": "tres", "status": "todo", "microservicios": ["ms-envios-service"]},
            {"id": 4, "name": "cuatro", "status": "todo", "microservicios": ["ms-stock-service"]},
            {"id": 5, "name": "cinco", "status": "todo", "microservicios": ["ms-pagos-service"]},
            {"id": 6, "name": "seis", "status": "todo", "microservicios": ["ms-avisos-service"], "requiere": ["#2"]},
            {"id": 7, "name": "siete", "status": "todo", "microservicios": ["ms-avisos-service"]},
        ]
        for f in feats:
            estado = "draft" if f["id"] == 7 else "approved"
            escribir(docs / f"spec-feature-{f['id']}-{f['name']}.md", f"# Spec\n\nEstado: {estado}\n\n- AC-1: x\n")
        r = enjambre.plan({"docs": docs}, {"rules": {}, "features": feats})
        self.assertEqual([[2, 3], [4]], [[f["id"] for f in ola] for ola in r["olas"]])
        esperan = {f["id"]: motivo for f, motivo in r["esperan"]}
        self.assertIn("depende de", esperan[6])
        self.assertEqual("spec sin aprobar", esperan[7])
        self.assertIn("comparte servicio con una feature en curso: ms-pagos-service", esperan[5])
        tope = enjambre.plan({"docs": docs}, {"rules": {}, "features": feats}, maximo=1)
        self.assertEqual([[2], [3], [4]], [[f["id"] for f in ola] for ola in tope["olas"]])

    def test_dos_ramas_en_curso_que_cambian_el_mismo_archivo_chocan(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        sh("git", "init", "-q", "-b", "develop", cwd=repo)
        sh("git", "config", "user.email", "t@example.invalid", cwd=repo)
        sh("git", "config", "user.name", "Tester", cwd=repo)
        for n in ("a", "b", "c"):
            escribir(repo / f"src/{n}.txt", "1\n")
        sh("git", "add", "-A", cwd=repo)
        sh("git", "commit", "-q", "-m", "init", cwd=repo)
        feats = []
        for fid, toca in ((1, ("a", "b")), (2, ("b", "c")), (3, ("c",))):
            wt = self.tmp / f"wt{fid}"
            sh("git", "worktree", "add", "-q", "-b", f"feature/{fid}", str(wt), "develop", cwd=repo)
            for n in toca:
                escribir(wt / f"src/{n}.txt", f"cambio de la {fid}\n")
            escribir(wt / "docs/impl.md", f"{fid}\n")                  # docs/ no cuenta como choque
            sh("git", "add", "-A", cwd=wt)
            sh("git", "commit", "-q", "-m", "x", cwd=wt)
            feats.append({"id": fid, "name": f"f{fid}", "status": "in_progress", "worktree": str(wt)})
        feats.append({"id": 4, "name": "sin arbol", "status": "in_progress"})
        pares, sin_medir = enjambre.choques({"root": repo}, {"rules": {"rama_base": "develop"}, "features": feats})
        self.assertEqual([(1, 2, ["src/b.txt"]), (2, 3, ["src/c.txt"])], [(a["id"], b["id"], c) for a, b, c in pares])
        self.assertEqual(["#4"], sin_medir)


class RellenoSobreCodigoRealTests(unittest.TestCase):
    def test_el_codigo_del_arnes_no_da_falsos_positivos_de_codigo_comentado_ni_redundante(self):
        """El codigo del propio arnes (Python con muchos comentarios en prosa) es la muestra de lo legitimo."""
        agregadas = []
        for ruta in sorted(SCRIPTS.glob("*.py")):
            for n, t in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
                agregadas.append((f"scripts/{ruta.name}", n, t))
        hs = [h for h in relleno.en_lineas("", agregadas) if h["regla"] in ("codigo-comentado", "comentario-redundante")]
        self.assertLessEqual(len(hs), 2, "\n".join(relleno.lineas_pendientes(hs)[:15]))

    def test_cada_regla_encuentra_lo_suyo_y_deja_pasar_lo_legitimo(self):
        casos = [("a.ts", "// const total = items.length;", "codigo-comentado"),
                 ("a.ts", "// if the user is admin, skip the check", None),
                 ("a.py", "# for item in items:", "codigo-comentado"),
                 ("a.py", "# noqa: E501", None),
                 ("a.ts", "console.log('aqui', x)", "depuracion"),
                 ("a.py", "print('listo')", None),
                 ("svc/a.go", "fmt.Println(x)", "depuracion"),
                 ("cmd/server/main.go", "fmt.Println(x)", None),
                 ("a.go", "// TODO: manejar el timeout", "todo-sin-ficha"),
                 ("a.go", "// TODO(#142): manejar el timeout", None)]
        for archivo, linea, esperado in casos:
            with self.subTest(linea=linea):
                hs = relleno.en_lineas("", [(archivo, 1, linea)])
                self.assertEqual(esperado, hs[0]["regla"] if hs else None)
        redundante = relleno.en_lineas("", [("a.ts", 1, "// get user by id"), ("a.ts", 2, "const user = getUserById(id);")])
        self.assertEqual(["comentario-redundante"], [h["regla"] for h in redundante])
        self.assertEqual([], relleno.en_lineas("", [("a.ts", 1, "// user id because the API needs it"),
                                                    ("a.ts", 2, "setUserId(id)")]))
        self.assertEqual(["prosa-de-relleno"], [h["regla"] for h in relleno.en_documento("d.md", "Cabe destacar que anda.")])
        self.assertEqual([], relleno.en_documento("d.md", "El endpoint responde 401 sin token."))


if __name__ == "__main__":
    unittest.main()
