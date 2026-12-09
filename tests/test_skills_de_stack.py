"""Las skills de cada stack cumplen un solo contrato, y cada host recibe su copia.

Tres cosas quedaban sin medir:

1. El validador de skills. Cada stack instalaba `scripts/validate-agent-skills.mjs`
   en el repo y nadie lo corria: habia tres versiones distintas, seis manifests
   apuntaban a una ruta que solo existe dentro de harness-flow, y tres stacks
   (NestJS, Python, Spring Boot) no pasaban el suyo.
2. La paridad entre hosts. Una skill presente en `.claude` y ausente en `.agents`
   o `.gemini` contaba como instalada: `verificar` no lo decia y el arranque no la
   reponia.
3. `auto-git-commit` (Next.js) ordenaba un commit al cerrar cada prompt, tambien en
   los roles que no commitean.
4. Los anexos. 30 skills enlazan un playbook o una matriz ("leer al ejecutar") y
   `stack.py skill` imprimia solo el SKILL.md: el agente delegado, que no puede
   abrir archivos fuera del proyecto, recibia la skill sin ellos.
"""
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import contexto  # noqa: E402
import stack  # noqa: E402

STACKS = sorted(d for d in (RAIZ / "assets" / "stacks").iterdir() if (d / "manifest.json").is_file())
VALIDADOR = "validate-agent-skills.mjs"
RUNNER = f"node scripts/{VALIDADOR}"
SECCIONES = ("## Objetivo y activación", "## Inspección obligatoria", "## Procedimiento ejecutable",
             "## Patrón de implementación", "## Decisiones y anti-patrones",
             "## Verificación / Definition of Done", "## Contrato de entrega del agente")
GO = "golang-hexagonal"


def _node() -> str:
    """El toolchain es un prerequisito declarado: si falta, el test falla, no se omite."""
    ruta = shutil.which("node")
    if not ruta:
        raise AssertionError("falta `node` en el PATH: el validador de skills es JavaScript. "
                             "Corre la suite con el toolchain de frontend (ver references/multirepo.md).")
    return ruta


def escribir(ruta: Path, texto: str = "package x\n") -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


class ValidadorUnicoTests(unittest.TestCase):
    def test_las_doce_copias_del_validador_son_identicas(self):
        copias = {(s / "scripts" / VALIDADOR).read_bytes() for s in STACKS}
        self.assertEqual(1, len(copias), "hay mas de una version del validador de skills")

    def test_cada_manifest_declara_el_runner_en_la_ruta_donde_se_instala(self):
        for s in STACKS:
            with self.subTest(stack=s.name):
                runners = json.loads((s / "manifest.json").read_text(encoding="utf-8")).get("runners", {})
                self.assertEqual(RUNNER, runners.get("skills_validator"))
                self.assertTrue((s / "scripts" / VALIDADOR).is_file())

    def test_las_skills_de_cada_stack_pasan_el_validador(self):
        node = _node()
        for s in STACKS:
            with self.subTest(stack=s.name):
                r = subprocess.run([node, str(s / "scripts" / VALIDADOR), str(s / "skills")],
                                   capture_output=True, text=True)
                self.assertEqual(0, r.returncode, (r.stdout + r.stderr)[:1500])

    def test_el_validador_puede_fallar(self):
        """Un verde que no puede ponerse rojo no mide nada."""
        node = _node()
        with tempfile.TemporaryDirectory() as tmp:
            destino = Path(tmp) / "skills"
            shutil.copytree(RAIZ / "assets" / "stacks" / GO / "skills", destino)
            skill = destino / "add-feature" / "SKILL.md"
            skill.write_text(skill.read_text(encoding="utf-8").replace("## Inspección obligatoria", "## Otra cosa"),
                             encoding="utf-8")
            r = subprocess.run([node, str(RAIZ / "assets" / "stacks" / GO / "scripts" / VALIDADOR), str(destino)],
                               capture_output=True, text=True)
            self.assertEqual(1, r.returncode)
            self.assertIn("add-feature: falta sección obligatoria '## Inspección obligatoria'", r.stderr)


class ContratoDeCadaSkillTests(unittest.TestCase):
    """Lo mismo que exige el validador, medido sin node: frontmatter, secciones y pasos."""

    def skills(self):
        for s in STACKS:
            for d in sorted((s / "skills").iterdir()):
                if d.is_dir():
                    yield s.name, d

    def test_el_frontmatter_abre_y_cierra_con_tres_guiones_y_nombra_la_carpeta(self):
        for sid, d in self.skills():
            with self.subTest(skill=f"{sid}/{d.name}"):
                lineas = (d / "SKILL.md").read_text(encoding="utf-8").split("\n")
                self.assertEqual("---", lineas[0])
                cierre = lineas.index("---", 1)
                cabecera = lineas[1:cierre]
                self.assertEqual(f"name: {d.name}", cabecera[0], "name va primero y es el nombre de la carpeta")
                self.assertTrue(any(x.startswith("description: ") for x in cabecera))
                self.assertTrue(all(x.strip() for x in cabecera), "linea en blanco dentro del frontmatter")

    def test_cada_skill_trae_las_siete_secciones_en_orden_y_cinco_pasos(self):
        for sid, d in self.skills():
            with self.subTest(skill=f"{sid}/{d.name}"):
                texto = (d / "SKILL.md").read_text(encoding="utf-8")
                # Como el validador: el encabezado puede llevar una aclaracion detras
                # ("## Inspección obligatoria (lectura selectiva)").
                hallados = [re.search(rf"^{re.escape(sec)}(?: .*)?$", texto, re.M) for sec in SECCIONES]
                self.assertNotIn(None, hallados, [s for s, m in zip(SECCIONES, hallados) if m is None])
                posiciones = [m.start() for m in hallados]
                self.assertEqual(sorted(posiciones), posiciones, "las secciones no estan en el orden del contrato")
                procedimiento = texto[posiciones[2]:posiciones[3]]
                self.assertGreaterEqual(len(re.findall(r"^\d+\.\s+", procedimiento, re.M)), 5)

    def test_auto_git_commit_solo_aplica_al_implementar(self):
        texto = (RAIZ / "assets/stacks/nextjs-product/skills/auto-git-commit/SKILL.md").read_text(encoding="utf-8")
        cabecera = texto.split("---", 2)[1]
        self.assertNotIn("cada prompt", cabecera)
        self.assertNotIn("cada solicitud", cabecera)
        self.assertIn("Aplica solo al implementar", cabecera)
        activacion = texto.split("## Objetivo y activación")[1].split("## Inspección obligatoria")[0]
        for rol in ("specs", "revisar código", "cerrar una feature", "rama de integración"):
            self.assertIn(rol, activacion)


class ParidadEntreHostsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        stack._planes.clear()
        self.repo = self.tmp / "ms-pagos"
        escribir(self.repo / "go.mod", "module example.com/ms-pagos\n\ngo 1.24\n")
        escribir(self.repo / "cmd" / "server" / "main.go", "package main\n\nfunc main() {}\n")
        escribir(self.repo / "internal" / "pagos" / "domain" / "pago.go", "package domain\n")
        stack.normalizar_repositorio(self.repo, GO, rules={})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)
        stack._planes.clear()

    def test_recien_normalizado_no_falta_nada_en_ningun_host(self):
        diag = stack.verificar_cumplimiento(self.repo, GO, rules={})
        self.assertEqual([], diag["copias_faltantes"])
        self.assertTrue(diag["compliant"], diag["findings"])

    def test_una_skill_que_falta_en_un_solo_host_es_hallazgo(self):
        shutil.rmtree(self.repo / ".agents" / "skills" / "add-feature")
        diag = stack.verificar_cumplimiento(self.repo, GO, rules={})
        self.assertTrue(diag["skills_ok"], "en otro host sigue instalada")
        self.assertEqual([".agents/skills/add-feature"], diag["copias_faltantes"])
        self.assertFalse(diag["compliant"])
        self.assertTrue(any("faltan en algun host" in f for f in diag["findings"]), diag["findings"])

    def test_una_regla_que_falta_en_un_solo_host_es_hallazgo(self):
        (self.repo / ".gemini" / "rules" / "testing.md").unlink()
        diag = stack.verificar_cumplimiento(self.repo, GO, rules={})
        self.assertTrue(diag["rules_ok"])
        self.assertEqual([".gemini/rules/testing.md"], diag["copias_faltantes"])

    def test_lo_que_falta_en_todos_los_hosts_se_reporta_una_sola_vez(self):
        for host in (".claude", ".agents", ".gemini"):
            shutil.rmtree(self.repo / host / "skills" / "write-tests")
        diag = stack.verificar_cumplimiento(self.repo, GO, rules={})
        self.assertEqual(["write-tests"], diag["missing_skills"])
        self.assertEqual([], diag["copias_faltantes"])

    def test_una_skill_excluida_por_el_proyecto_no_cuenta_como_faltante(self):
        rules = {"stack_skills_excluidas": {GO: ["prepare-release"]}}
        for host in (".claude", ".agents", ".gemini"):
            shutil.rmtree(self.repo / host / "skills" / "prepare-release")
        diag = stack.verificar_cumplimiento(self.repo, GO, rules=rules)
        self.assertEqual([], diag["copias_faltantes"])
        self.assertEqual([], diag["missing_skills"])

    def test_el_arranque_de_sesion_repone_la_carpeta_de_un_host(self):
        shutil.rmtree(self.repo / ".gemini" / "skills")
        editada = self.repo / ".claude" / "skills" / "add-feature" / "SKILL.md"
        editada.write_text(editada.read_text(encoding="utf-8") + "\nlinea del proyecto\n", encoding="utf-8")
        res = stack.auto_normalizar_y_asegurar_cumplimiento(self.repo, None)
        self.assertTrue(any("elementos instalados" in a for a in res["nivel_1_acciones"]), res["nivel_1_acciones"])
        self.assertTrue((self.repo / ".gemini" / "skills" / "add-feature" / "SKILL.md").is_file())
        self.assertIn("linea del proyecto", editada.read_text(encoding="utf-8"), "la copia editada se conserva")
        self.assertEqual([], stack.verificar_cumplimiento(self.repo, GO, rules={})["copias_faltantes"])
        # El segundo arranque no instala nada: solo recuerda que la edicion no esta declarada.
        segundo = stack.auto_normalizar_y_asegurar_cumplimiento(self.repo, None)["nivel_1_acciones"]
        self.assertEqual(1, len(segundo), segundo)
        self.assertIn("sin declarar", segundo[0])
        res = stack.declarar_ediciones(self.repo, GO, [".claude/skills/add-feature"], False, "propia", "T", True,
                                       rules={})
        self.assertTrue(res["ok"], res)
        self.assertEqual([], stack.auto_normalizar_y_asegurar_cumplimiento(self.repo, None)["nivel_1_acciones"],
                         "declarada, el arranque no tiene nada que hacer")


class AnexosDeUnaSkillTests(unittest.TestCase):
    SB = "springboot-hexagonal"

    def skill(self, *args):
        return subprocess.run([sys.executable, str(RAIZ / "scripts" / "stack.py"), "skill", *args],
                              capture_output=True, text=True, cwd=tempfile.gettempdir())

    def test_la_skill_lista_sus_anexos_con_el_comando_para_leer_cada_uno(self):
        r = self.skill("add-feature", "--stack", self.SB)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("# anexos de la skill add-feature (4)", r.stdout)
        self.assertIn(f"skill add-feature --stack {self.SB} --archivo <ruta>", r.stdout)
        for rel in ("references/PLAYBOOK.md", "references/ACCEPTANCE.md", "examples/WORKSHEET.md"):
            self.assertIn(f"#   {rel}", r.stdout)

    def test_un_anexo_se_imprime_con_la_ruta_que_usa_el_enlace(self):
        esperado = (stack.STACKS_DIR / self.SB / "skills/add-feature/references/PLAYBOOK.md").read_text(encoding="utf-8")
        for ruta in ("references/PLAYBOOK.md", "./references/PLAYBOOK.md"):
            with self.subTest(ruta=ruta):
                r = self.skill("add-feature", "--stack", self.SB, "--archivo", ruta)
                self.assertEqual(0, r.returncode, r.stderr)
                self.assertIn("# anexo references/PLAYBOOK.md de la skill add-feature", r.stdout)
                self.assertIn(esperado.strip(), r.stdout)

    def test_una_ruta_fuera_de_la_skill_o_inexistente_sale_con_exit_2(self):
        for ruta in ("../../rules/architecture.md", "/etc/hosts", "references/NO-EXISTE.md", "SKILL.md"):
            with self.subTest(ruta=ruta):
                r = self.skill("add-feature", "--stack", self.SB, "--archivo", ruta)
                self.assertEqual(2, r.returncode, r.stdout)
                self.assertIn("no tiene el anexo", r.stderr)
                self.assertEqual("", r.stdout)

    def test_una_skill_sin_anexos_no_los_anuncia(self):
        r = self.skill("add-feature", "--stack", GO)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertNotIn("# anexos", r.stdout)
        r = self.skill("add-feature", "--stack", GO, "--archivo", "references/PLAYBOOK.md")
        self.assertEqual(2, r.returncode)
        self.assertIn("no tiene anexos", r.stderr)

    def test_cada_enlace_relativo_de_un_skill_md_se_puede_leer_por_comando(self):
        vistos = 0
        for s in STACKS:
            for d in sorted((s / "skills").iterdir()):
                md = d / "SKILL.md"
                if not md.is_file():
                    continue
                for enlace in re.findall(r"\]\((\.{1,2}/[^\s)#]+)", md.read_text(encoding="utf-8")):
                    with self.subTest(skill=f"{s.name}/{d.name}", enlace=enlace):
                        ruta, motivo = stack.ruta_anexo(md, enlace)
                        self.assertIsNotNone(ruta, motivo)
                        vistos += 1
        self.assertGreater(vistos, 30, "no se midio ningun enlace")

    def test_el_anexo_de_otra_skill_del_stack_se_lista_y_se_lee(self):
        """`api-contract-testing` enlaza la lista de control de `bff-contract`."""
        enlace = "../bff-contract/references/contract-checklist.md"
        r = self.skill("api-contract-testing", "--stack", "angular-product")
        self.assertIn(f"#   {enlace}", r.stdout)
        r = self.skill("api-contract-testing", "--stack", "angular-product", "--archivo", enlace)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn(f"# anexo {enlace} de la skill api-contract-testing", r.stdout)
        esperado = stack.STACKS_DIR / "angular-product/skills/bff-contract/references/contract-checklist.md"
        self.assertIn(esperado.read_text(encoding="utf-8").strip(), r.stdout)

    def test_un_enlace_hacia_fuera_de_la_carpeta_no_es_un_anexo(self):
        with tempfile.TemporaryDirectory() as tmp:
            carpeta = Path(tmp).resolve() / "skills" / "x"
            escribir(carpeta / "SKILL.md", "---\nname: x\n---\n")
            escribir(carpeta / "references" / "a.md", "a\n")
            escribir(Path(tmp).resolve() / "secreto.txt", "s\n")
            (carpeta / "references" / "fuera.md").symlink_to(Path(tmp).resolve() / "secreto.txt")
            self.assertEqual(["references/a.md"], stack.anexos_skill(carpeta / "SKILL.md"))
            self.assertIsNone(stack.ruta_anexo(carpeta / "SKILL.md", "references/fuera.md")[0])

    def test_el_anexo_sale_de_la_copia_del_repo_cuando_el_proyecto_la_edito(self):
        with tempfile.TemporaryDirectory() as tmp:
            stack._planes.clear()
            repo = Path(tmp).resolve() / "ms-java"
            escribir(repo / "pom.xml", "<project><parent><artifactId>spring-boot-starter-parent</artifactId>"
                                       "</parent></project>\n")
            stack.normalizar_repositorio(repo, self.SB, rules={})
            anexo = repo / ".claude/skills/add-feature/references/PLAYBOOK.md"
            anexo.write_text("playbook del proyecto\n", encoding="utf-8")
            stack._planes.clear()
            r = self.skill("add-feature", "--stack", self.SB, "--repo", str(repo),
                           "--archivo", "references/PLAYBOOK.md")
            self.assertEqual(0, r.returncode, r.stderr)
            self.assertIn("playbook del proyecto", r.stdout)
            self.assertIn("copia del repo", r.stdout)

    def test_el_indice_del_brief_dice_como_leer_los_anexos_solo_donde_los_hay(self):
        con = "\n".join(contexto._lineas_skills([], self.SB, ["add-feature", "write-tests"]))
        sin = "\n".join(contexto._lineas_skills([], GO, ["add-feature", "write-tests"]))
        self.assertIn("--archivo <ruta>", con)
        self.assertNotIn("--archivo", sin)


if __name__ == "__main__":
    unittest.main()
