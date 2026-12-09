"""Que las normas de los libros y de OWASP se consulten, y que quede escrito.

Lo que se midio antes de este cambio (2026-12-08):

1. Consultar una referencia era opcional y no dejaba rastro. Ni la evidencia ni
   el acta decian que normas aplicaban ni cuales se auditaron, y `gate.py` no leia
   nada de normas: "audito OWASP y esta limpio" era igual a "no lo miro".
2. El briefing del revisor traia la RUTA de cada referencia y no el comando que la
   imprime. El brief del implementer si lo traia. Un subagente en segundo plano no
   puede abrir un archivo fuera del proyecto.
3. Los secretos se escaneaban solo en `close` (y como alerta en el briefing): ya
   estaban commiteados. No corrian en `guardrails.py check`, `verify` ni el hook.
4. Un diff que tocaba dependencias solo recibia un aviso "confirma que corriste
   stack.py auditar". Nada registraba que hubiera corrido.
5. Las etiquetas OWASP eran de la edicion 2021 y no decian el ano. En 2025 `A03`
   dejo de ser inyeccion.
6. En una enmienda el leader no recibia las lineas `en el spec:` de las normas.
7. Una referencia solo se podia leer entera (Code Complete: 118 KB).
8. `approve-spec` sellaba un spec con un endpoint y sin AC negativo: solo avisaba.

Y lo que la primera version de este arreglo todavia dejaba a criterio:

9. Que norma toca un diff lo decidia solo el revisor: podia marcar "no aplica"
   la seguridad de un endpoint. Ahora el spec y el diff lo dicen.
10. Nada probaba que una referencia se hubiera leido. Ahora la consulta queda
    registrada en la feature y una norma marcada "si" la exige.
11. Las reglas nuevas le caian a las features en curso. Ahora rigen para los
    specs aprobados desde que existen.
12. `--ref <id>` imprimia la referencia entera: ahora lista sus secciones.
"""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import acta_normas  # noqa: E402
import comun  # noqa: E402
import guardrails  # noqa: E402
import normas  # noqa: E402
import seguridad  # noqa: E402

SPEC = ("# Spec - Feature #1: cobro\n\nEstado: draft\n\n"
        "## Criterios de aceptacion\n\n"
        "- AC-1 [costura: servicio]: dado un carro, cuando pago, entonces cobra. `verificar: true`\n\n"
        "## Fuera de alcance\n\nFacturas.\n")
REVIEW = "# Review - Feature #1\n\n| AC | Veredicto | Cita |\n|----|-----------|------|\n| AC-1 | ok | main.go:2 |\n"
REGLAS = {"rama_base": "main", "require_docs_al_dia": False}
# Se arma en dos trozos para que este archivo no dispare el escaner que prueba.
SECRETO = "AKIA" + "9K8L7M6N5P4Q3R2S"


def escribir(ruta: Path, texto: str = "") -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def harness(script, *args, cwd):
    env = dict(os.environ, HARNESS_SIN_CONTEXTO="1", HARNESS_SIN_HUB="1", HARNESS_SIN_CBM="1")
    for k in ("CLAUDECODE", "CLAUDE_CONFIG_DIR", "GROK_AGENT", "ANTIGRAVITY_AGENT", "GEMINI_CLI", "HARNESS_HOST"):
        env.pop(k, None)
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                          cwd=str(cwd), capture_output=True, text=True, env=env)


class ActaTests(unittest.TestCase):
    """`normas.problemas_acta`: lo que el acta tiene que decir de cada norma."""

    def test_un_acta_sin_la_seccion_no_responde_por_ninguna_norma(self):
        problemas = normas.problemas_acta(REVIEW)
        self.assertEqual(1, len(problemas))
        self.assertIn("## Normas auditadas", problemas[0])

    def test_con_una_fila_por_norma_responde(self):
        self.assertEqual([], normas.problemas_acta(REVIEW + acta_normas.SECCION, "approved"))

    def test_la_norma_que_falta_se_nombra(self):
        texto = REVIEW + acta_normas.SECCION.replace(
            "| seguridad | no | - | la fixture no toca esta materia |\n", "")
        problemas = normas.problemas_acta(texto)
        self.assertEqual(1, len(problemas), problemas)
        self.assertIn("seguridad", problemas[0])
        self.assertNotIn("datos", problemas[0])

    def test_nombrar_la_norma_fuera_de_la_seccion_no_es_una_fila(self):
        """Una mencion no es una declaracion: ni en la prosa, ni en un bloque de codigo, ni en un comentario."""
        fila = "| seguridad | si | ok | a.go:1 |\n"
        base = REVIEW + acta_normas.SECCION.replace("| seguridad | no | - | la fixture no toca esta materia |\n", "")
        for donde, texto in (
            ("otra seccion", base + "\n## Observaciones\n\n" + fila),
            ("bloque de codigo", base.replace("## Normas auditadas", "```\n" + fila + "```\n\n## Normas auditadas")),
            ("comentario html", base + "<!-- " + fila + " -->\n"),
        ):
            with self.subTest(donde=donde):
                self.assertTrue(any("seguridad" in x for x in normas.problemas_acta(texto)))

    def test_la_seccion_dentro_de_un_bloque_de_codigo_no_cuenta(self):
        self.assertIn("falta la seccion", normas.problemas_acta(REVIEW + "```\n" + acta_normas.SECCION + "```\n")[0])

    def test_un_no_aplica_sin_motivo_no_vale(self):
        problemas = normas.problemas_acta(REVIEW + acta_normas.seccion(ia="no | - | -"))
        self.assertEqual(["'ia': 'no aplica' sin motivo (di que tiene el diff para que no aplique)"], problemas)

    def test_un_hallazgo_necesita_cita_y_un_ok_decir_que_miro(self):
        self.assertIn("sin cita", normas.problemas_acta(
            REVIEW + acta_normas.seccion(seguridad="si | mayor | concatena el parametro en el SQL"))[0])
        self.assertIn("sin decir que se miro", normas.problemas_acta(
            REVIEW + acta_normas.seccion(seguridad="si | ok | -"))[0])
        self.assertEqual([], normas.problemas_acta(
            REVIEW + acta_normas.seccion(seguridad="si | mayor | internal/cobro.go:40 concatena el parametro")))

    def test_un_resultado_o_un_aplica_inventado_no_vale(self):
        self.assertIn("no vale", normas.problemas_acta(
            REVIEW + acta_normas.seccion(seguridad="si | aprobado | a.go:1"))[0])
        self.assertIn("'si' o 'no'", normas.problemas_acta(
            REVIEW + acta_normas.seccion(seguridad="quizas | ok | a.go:1"))[0])

    def test_dos_filas_de_la_misma_norma_no_valen(self):
        texto = REVIEW + acta_normas.SECCION + "| datos | si | ok | a.go:1 |\n"
        self.assertIn("dos filas", normas.problemas_acta(texto)[0])

    def test_un_hallazgo_grave_no_se_aprueba_pero_si_se_devuelve(self):
        for grave in ("bloqueante", "mayor"):
            texto = REVIEW + acta_normas.seccion(construccion=f"si | {grave} | internal/cobro.go:88 traga el error")
            with self.subTest(grave=grave):
                self.assertIn("approved", normas.problemas_acta(texto, "approved")[0])
                self.assertEqual([], normas.problemas_acta(texto, "changes_requested"))
        menor = REVIEW + acta_normas.seccion(diseno="si | menor | internal/cobro.go:12 comentario que parafrasea")
        self.assertEqual([], normas.problemas_acta(menor, "approved"), "un menor no baja el veredicto")

    def test_la_plantilla_del_review_pasa_su_propio_gate(self):
        import re
        plantilla = (RAIZ / "templates" / "evidencia-y-review.md").read_text(encoding="utf-8")
        ejemplo = re.search(r"```markdown\n(# Review.*?)```", plantilla, re.S).group(1)
        self.assertEqual([], normas.problemas_acta(ejemplo, "approved"))

    def test_el_formato_que_se_le_pide_al_revisor_nombra_cada_norma(self):
        pedido = "\n".join(normas.lineas_acta())
        for n in normas.NORMAS:
            with self.subTest(norma=n["id"]):
                self.assertIn(n["id"], pedido)
        ejemplo = "## Normas auditadas\n" + "\n".join(x for x in normas.lineas_acta() if x.startswith("|"))
        self.assertTrue(all("sin fila" in x for x in normas.problemas_acta(ejemplo)),
                        "las filas de ejemplo del briefing tienen que ser validas")


class Proyecto(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.root = self.tmp / "ms-pagos"
        escribir(self.root / "go.mod", "module example.com/ms-pagos\n")
        self.spec = self.root / "docs" / "spec-feature-1-cobro.md"
        escribir(self.spec, SPEC)
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "normas_en_acta": True})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def backlog(self, feature: dict, reglas: dict | None = None) -> None:
        escribir(self.root / "harness" / "feature_list.json",
                 json.dumps({"project": "demo", "rules": reglas or REGLAS, "features": [feature]}))

    def feature(self) -> dict:
        return json.loads((self.root / "harness" / "feature_list.json").read_text(encoding="utf-8"))["features"][0]


class GateRevisionTests(Proyecto):
    """`gate.py revision` no sella un acta que no responde por las normas."""

    def sellar(self, texto: str, veredicto: str = "approved") -> subprocess.CompletedProcess:
        escribir(self.root / "docs" / "review-1.md", texto)
        return harness("gate.py", "revision", "--feature", "1", "--veredicto", veredicto, "--por", "T", cwd=self.root)

    def test_sin_la_seccion_no_sella(self):
        r = self.sellar(REVIEW)
        self.assertNotEqual(0, r.returncode, "sello un acta que no dice que normas audito")
        self.assertIn("Normas auditadas", r.stdout + r.stderr)
        self.assertNotIn("estampado por gate.py revision", (self.root / "docs" / "review-1.md").read_text())
        self.assertIsNone(self.feature().get("last_review_sig"))

    def test_con_una_fila_por_norma_sella(self):
        r = self.sellar(REVIEW + acta_normas.SECCION)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual("approved", self.feature()["veredicto"])

    def test_no_aprueba_un_acta_con_un_hallazgo_mayor_y_si_la_devuelve(self):
        texto = REVIEW + acta_normas.seccion(seguridad="si | mayor | internal/cobro.go:40 sin test de rechazo")
        normas.registrar_consulta(self.root, 1, "seguridad-owasp-y-zap.md", "seccion", "A01")
        r = self.sellar(texto, "approved")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("seguridad (mayor)", r.stdout + r.stderr)
        r = self.sellar(texto, "changes_requested")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_el_ac_sin_cita_sigue_mandando_primero(self):
        r = self.sellar("# Review\n\n| AC-1 | ok | sin cita |\n" + acta_normas.SECCION)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("AC-1", r.stdout + r.stderr)


class ReferenciaPorSeccionTests(unittest.TestCase):
    def ref(self, *args) -> subprocess.CompletedProcess:
        return harness("normas.py", "--ref", *args, cwd=RAIZ)

    def test_el_indice_lista_las_secciones_sin_imprimir_el_cuerpo(self):
        r = self.ref("seguridad", "--indice")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("A05:2025", r.stdout)
        self.assertIn("lineas)", r.stdout)
        self.assertNotIn("Prepared Statements", r.stdout, "el indice no trae el cuerpo")
        self.assertLess(len(r.stdout), len(self.ref("seguridad", "--completa").stdout) / 3)

    def test_sin_opciones_ref_lista_el_indice_y_no_la_referencia_entera(self):
        """Nadie carga 118 KB de Code Complete para una duda puntual."""
        r = self.ref("construccion")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertEqual(self.ref("construccion", "--indice").stdout, r.stdout)
        self.assertIn("para leer una seccion:", r.stdout)
        self.assertIn("--completa", r.stdout)
        self.assertLess(len(r.stdout), 20_000)

    def test_completa_trae_la_referencia_entera(self):
        entera = normas.ruta_referencia("seguridad").read_text(encoding="utf-8")
        self.assertIn(entera, self.ref("seguridad", "--completa").stdout)

    def test_seccion_y_completa_no_van_juntas(self):
        self.assertNotEqual(0, self.ref("seguridad", "--seccion", "a05", "--completa").returncode)

    def test_la_seccion_trae_su_cuerpo_y_no_el_de_las_vecinas(self):
        r = self.ref("seguridad", "--seccion", "a05:2025")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("Prepared Statements", r.stdout)
        self.assertNotIn("Argon2id", r.stdout, "trajo la seccion de criptografia")

    def test_una_seccion_madre_trae_a_sus_hijas_una_sola_vez(self):
        r = self.ref("seguridad", "--seccion", "Matriz de Amenazas")
        self.assertEqual(1, r.stdout.count("### A01:2025"))
        self.assertEqual(1, r.stdout.count("### A10:2025"))

    def test_se_busca_sin_tildes_ni_mayusculas(self):
        self.assertEqual(0, self.ref("seguridad", "--seccion", "FILOSOFIA de seguridad").returncode)

    def test_una_seccion_que_no_existe_no_devuelve_verde_y_muestra_el_indice(self):
        r = self.ref("seguridad", "--seccion", "no-existe-esta-seccion")
        self.assertEqual(2, r.returncode)
        self.assertEqual("", r.stdout)
        self.assertIn("A05:2025", r.stderr)

    def test_indice_y_seccion_piden_una_referencia(self):
        self.assertNotEqual(0, harness("normas.py", "--indice", cwd=RAIZ).returncode)

    def test_un_encabezado_dentro_de_un_bloque_de_codigo_no_es_una_seccion(self):
        texto = "# Uno\n\n```bash\n# comentario de shell\n```\n\n## Dos\ncuerpo\n"
        self.assertEqual(["Uno", "Dos"], [c["titulo"] for c in normas.secciones(texto)])

    def test_cada_referencia_de_norma_tiene_indice(self):
        for n in normas.NORMAS:
            with self.subTest(norma=n["id"]):
                self.assertGreater(len(normas.lineas_indice(normas.ruta_referencia(n["id"]))), 3)


class EntregaTests(Proyecto):
    def brief(self) -> str:
        r = harness("contexto.py", "brief", "--feature", "1", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        return r.stdout

    def briefing(self) -> str:
        r = harness("revision.py", "--feature", "1", "--briefing", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        return r.stdout

    def comando(self, texto: str, marca: str) -> str:
        return next(ln for ln in texto.splitlines() if marca in ln).split(marca, 1)[1].strip()

    def test_el_revisor_recibe_el_comando_que_imprime_la_referencia_y_funciona(self):
        out = self.briefing()
        linea = next(ln for ln in out.splitlines() if "LEE su referencia:" in ln)
        cmd = linea.split("LEE su referencia:", 1)[1].split(" lista sus secciones", 1)[0].strip()
        self.assertIn(str(SCRIPTS / "normas.py"), cmd, "ruta absoluta: el subagente no tiene $H")
        r = subprocess.run(cmd.replace("<id>", "seguridad"), shell=True, cwd=str(self.root),
                           capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("A01:2025", r.stdout)

    def test_el_briefing_pide_el_acta_por_norma(self):
        out = self.briefing()
        self.assertIn("'## Normas auditadas'", out)
        self.assertIn("| Norma | Aplica | Resultado | Cita o motivo |", out)
        self.assertLess(out.index("'## Normas auditadas'"), out.index("'## Observaciones'"))

    def test_el_brief_manda_a_leer_la_referencia_y_da_indice_y_seccion(self):
        out = self.brief()
        self.assertIn("LEE su referencia", out)
        for marca in ("indice de una referencia: ", "una seccion: "):
            cmd = self.comando(out, marca)
            r = subprocess.run(cmd.replace("<id>", "datos").replace("<texto>", "outbox"), shell=True,
                               cwd=str(self.root), capture_output=True, text=True)
            with self.subTest(marca=marca):
                self.assertEqual(0, r.returncode, r.stdout + r.stderr)
                self.assertIn("Outbox", r.stdout)

    def test_con_el_spec_sellado_y_sin_tocar_el_leader_no_recibe_lo_del_spec(self):
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "last_spec_sig": comun.sign(self.spec)})
        self.assertNotIn("  en el spec: ", self.brief())

    def test_en_una_enmienda_el_leader_vuelve_a_recibir_lo_del_spec(self):
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "last_spec_sig": comun.sign(self.spec)})
        escribir(self.spec, SPEC.replace("entonces cobra.", "entonces cobra una sola vez."))
        out = self.brief()
        for n in normas.NORMAS:
            with self.subTest(norma=n["id"]):
                self.assertIn(f"  en el spec: {n['spec'][0]}", out)


class EtiquetasOwaspTests(unittest.TestCase):
    """Top 10:2025 con el ano en cada etiqueta: `A03` sin ano dejo de ser inyeccion."""

    def test_ninguna_etiqueta_del_registro_va_sin_ano(self):
        import re
        for n in normas.NORMAS:
            for texto in [t for _, t in n["audita"]] + n["construye"] + n["spec"]:
                with self.subTest(norma=n["id"], texto=texto[:40]):
                    self.assertIsNone(re.search(r"\bA(?:0[1-9]|10)\b(?!:2025)", texto))

    def test_cada_riesgo_esta_en_su_categoria_de_2025(self):
        seg = " ".join(t for _, t in next(n for n in normas.NORMAS if n["id"] == "seguridad")["audita"])
        for frase in ("inyeccion (A05:2025)", "control de acceso roto (A01:2025)", "SSRF (A01:2025)",
                      "autenticacion rota (A07:2025)", "deserializacion insegura (A08:2025)",
                      "fuga en logs (A09:2025)", "secretos o credenciales en el diff o en los commits (A07:2025",
                      "configuracion insegura (A02:2025)"):
            with self.subTest(frase=frase):
                self.assertIn(frase, seg)
        todo = " ".join(t for n in normas.NORMAS for _, t in n["audita"])
        self.assertIn("errores tragados (OWASP A10:2025)", todo)
        self.assertIn("OWASP A03:2025", todo)

    def test_la_referencia_trae_las_diez_de_2025_y_la_equivalencia_con_2021(self):
        ref = normas.ruta_referencia("seguridad").read_text(encoding="utf-8")
        for titulo in ("A01:2025 — Broken Access Control", "A02:2025 — Security Misconfiguration",
                       "A03:2025 — Software Supply Chain Failures", "A04:2025 — Cryptographic Failures",
                       "A05:2025 — Injection", "A06:2025 — Insecure Design", "A07:2025 — Authentication Failures",
                       "A08:2025 — Software or Data Integrity Failures",
                       "A09:2025 — Security Logging and Alerting Failures",
                       "A10:2025 — Mishandling of Exceptional Conditions"):
            with self.subTest(titulo=titulo):
                self.assertIn("### " + titulo, ref)
        self.assertNotIn(":2021 —", ref)
        self.assertIn("| A03 Injection | **A05:2025** Injection |", ref)
        for estandar in ("ASVS", "SAMM", "API Security Top 10", "LLM Applications", "MASVS"):
            with self.subTest(estandar=estandar):
                self.assertIn(estandar, ref)

    def test_nada_en_scripts_ni_plantillas_etiqueta_sin_ano(self):
        import re
        sin_ano = re.compile(r"OWASP A(?:0[1-9]|10)(?!:2025)|\(A(?:0[1-9]|10)\)")
        rutas = (list(SCRIPTS.glob("*.py")) + list((RAIZ / "templates").glob("*.md"))
                 + list((RAIZ / "commands").glob("*.md")) + list((RAIZ / "agents").glob("*.md"))
                 + list((RAIZ / "assets" / "stacks").glob("*/rules/security.md"))
                 + list((RAIZ / "assets" / "stacks").glob("*/skills/security-review/SKILL.md")))
        for ruta in rutas:
            with self.subTest(archivo=str(ruta.relative_to(RAIZ))):
                self.assertIsNone(sin_ano.search(ruta.read_text(encoding="utf-8")))

    def test_los_stacks_moviles_nombran_su_grupo_de_masvs(self):
        for sid in ("android-compose-clean", "ios-swiftui-clean"):
            with self.subTest(stack=sid):
                self.assertIn("MASVS-STORAGE",
                              (RAIZ / "assets" / "stacks" / sid / "rules" / "security.md").read_text(encoding="utf-8"))


class AgentesSinListaPropiaTests(unittest.TestCase):
    """`agents/*.md` manda al brief y al briefing: una lista copiada se desvia del registro."""

    def test_no_repiten_el_detalle_de_las_normas(self):
        for nombre in ("implementer.md", "revisor.md"):
            texto = (RAIZ / "agents" / nombre).read_text(encoding="utf-8")
            for frase in ("Primitive Obsession", "pickle.loads", "Transactional Outbox", "Circuit Breakers",
                          "< 3s", "30 a 80 líneas"):
                with self.subTest(archivo=nombre, frase=frase):
                    self.assertNotIn(frase, texto)

    def test_mandan_a_leer_la_referencia_y_al_acta(self):
        impl = (RAIZ / "agents" / "implementer.md").read_text(encoding="utf-8")
        rev = (RAIZ / "agents" / "revisor.md").read_text(encoding="utf-8")
        for texto in (impl, rev):
            self.assertIn("`normas.py --ref <id>` lista las secciones", texto)
            self.assertIn("`--seccion <texto>`", texto)
            self.assertIn("`--completa`", texto)
            self.assertIn("## Normas auditadas", texto)
        self.assertIn("NORMAS DE INGENIERIA", impl)
        self.assertIn("gate.py revision", rev)


class SecretosAntesDelCierreTests(unittest.TestCase):
    """El escaneo de secretos corre donde corren los guardrails, no solo en `close`."""

    DIFF = ("diff --git a/main.go b/main.go\n--- a/main.go\n+++ b/main.go\n@@ -1,0 +2,1 @@\n"
            f'+const key = "{SECRETO}"\n')

    def test_el_escaneo_de_guardrails_bloquea_un_secreto_sin_mostrar_su_valor(self):
        res = guardrails.escanear_diff_guardrails(self.DIFF, guardrails.config_default())
        propios = [b for b in res["bloqueos"] if b["id"] == seguridad.SECRETOS_ID]
        self.assertEqual(1, len(propios), res["bloqueos"])
        self.assertEqual(("main.go", 2), (propios[0]["file"], propios[0]["line"]))
        self.assertIn("A07:2025", propios[0]["mensaje"])
        self.assertNotIn(SECRETO, json.dumps(res))

    def test_quien_ya_reporta_los_secretos_puede_no_repetirlos(self):
        res = guardrails.escanear_diff_guardrails(self.DIFF, guardrails.config_default(), con_secretos=False)
        self.assertEqual([], [b for b in res["bloqueos"] if b["id"] == seguridad.SECRETOS_ID])

    def test_la_marca_de_valor_sintetico_lo_exime(self):
        diff = self.DIFF.replace('"\n', '" // harness-ignore-secret\n')
        res = guardrails.escanear_diff_guardrails(diff, guardrails.config_default())
        self.assertEqual([], [b for b in res["bloqueos"] if b["id"] == seguridad.SECRETOS_ID])

    def test_guardrails_check_lo_frena_antes_del_commit(self):
        tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, tmp, True)
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"],
                     ["config", "user.name", "T"]):
            subprocess.run(["git", *args], cwd=str(tmp), check=True, capture_output=True)
        escribir(tmp / "harness" / "feature_list.json",
                 json.dumps({"project": "demo", "rules": REGLAS, "features": []}))
        escribir(tmp / "main.go", "package main\n")
        subprocess.run(["git", "add", "-A"], cwd=str(tmp), check=True, capture_output=True)
        subprocess.run(["git", "commit", "-qm", "init"], cwd=str(tmp), check=True, capture_output=True)
        limpio = harness("guardrails.py", "check", cwd=tmp)
        self.assertEqual(0, limpio.returncode, limpio.stdout + limpio.stderr)

        escribir(tmp / "main.go", f'package main\nconst key = "{SECRETO}"\n')     # sin commitear
        r = harness("guardrails.py", "check", cwd=tmp)
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("sin-secretos", r.stdout)
        self.assertIn("main.go:2", r.stdout)
        self.assertNotIn(SECRETO, r.stdout + r.stderr)

    def test_el_brief_anuncia_el_guardrail_fijo(self):
        tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, tmp, True)
        escribir(tmp / "docs" / "spec-feature-1-cobro.md", SPEC)
        escribir(tmp / "harness" / "feature_list.json", json.dumps(
            {"project": "demo", "rules": REGLAS, "features": [{"id": 1, "name": "cobro", "status": "in_progress"}]}))
        self.assertIn("siempre activo: sin-secretos", harness("contexto.py", "brief", "--feature", "1", cwd=tmp).stdout)


class AuditoriaDeDependenciasTests(unittest.TestCase):
    """`seguridad.estado_auditoria`: que auditoria vale para cerrar una feature que toco dependencias."""

    def setUp(self):
        self.repo = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.repo, True)
        escribir(self.repo / "go.mod", "module demo\n\ngo 1.23.0\n")
        self.f = {"id": 1}
        self.dep = {"repo_name": "demo", "repo_path": str(self.repo), "files": ["go.mod"]}

    def test_sin_auditoria_no_vale_y_da_el_comando_con_la_feature(self):
        vale, texto = seguridad.estado_auditoria(self.f, self.dep)
        self.assertFalse(vale)
        self.assertIn("stack.py", texto)
        self.assertIn(f"--repo {self.repo} --feature 1", texto)

    def test_limpia_vale_mientras_los_manifiestos_no_cambien(self):
        seguridad.registrar_auditoria(self.f, self.repo, "limpio", "govulncheck ./...", "2026-12-08T00:00:00Z")
        self.assertEqual((True, ""), seguridad.estado_auditoria(self.f, self.dep))
        escribir(self.repo / "go.mod", "module demo\n\ngo 1.23.0\nrequire example.com/x v1.0.0\n")
        vale, texto = seguridad.estado_auditoria(self.f, self.dep)
        self.assertFalse(vale, "una auditoria vale para las dependencias con las que se corrio")
        self.assertIn("cambiaron despues", texto)

    def test_un_lockfile_nuevo_tambien_la_vence(self):
        seguridad.registrar_auditoria(self.f, self.repo, "limpio", "x", "2026-12-08T00:00:00Z")
        escribir(self.repo / "go.sum", "example.com/x v1.0.0 h1:abc\n")
        self.assertFalse(seguridad.estado_auditoria(self.f, self.dep)[0])

    def test_hallazgos_y_sin_medir_no_son_un_verde(self):
        for estado, frase in (("hallazgos", "reporto vulnerabilidades"), ("sin_medir", "no se pudo medir")):
            seguridad.registrar_auditoria(self.f, self.repo, estado, "x", "2026-12-08T00:00:00Z")
            vale, texto = seguridad.estado_auditoria(self.f, self.dep)
            with self.subTest(estado=estado):
                self.assertFalse(vale)
                self.assertIn(frase, texto)
                self.assertIn("--aceptar", texto)

    def test_la_aceptacion_del_usuario_vale_y_queda_a_la_vista(self):
        seguridad.registrar_auditoria(self.f, self.repo, "hallazgos", "x", "2026-12-08T00:00:00Z",
                                      aceptada={"por": "Alan", "motivo": "CVE heredado, parche en #40", "at": "x"})
        vale, texto = seguridad.estado_auditoria(self.f, self.dep)
        self.assertTrue(vale)
        self.assertIn("aceptada por Alan", texto)
        self.assertIn("CVE heredado", texto)

    def test_la_aceptacion_tampoco_sobrevive_a_un_cambio_de_dependencias(self):
        seguridad.registrar_auditoria(self.f, self.repo, "hallazgos", "x", "2026-12-08T00:00:00Z",
                                      aceptada={"por": "Alan", "motivo": "heredado", "at": "x"})
        escribir(self.repo / "go.mod", "module demo\n\ngo 1.24.0\n")
        self.assertFalse(seguridad.estado_auditoria(self.f, self.dep)[0])

    def test_la_auditoria_de_otro_arbol_no_sirve(self):
        otro = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, otro, True)
        escribir(otro / "go.mod", "module demo\n\ngo 1.23.0\n")
        seguridad.registrar_auditoria(self.f, otro, "limpio", "x", "2026-12-08T00:00:00Z")
        self.assertFalse(seguridad.estado_auditoria(self.f, self.dep)[0])


class CierreConDependenciasTests(unittest.TestCase):
    """De punta a punta: `close` no cierra un diff que toco dependencias sin la auditoria vigente."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.git("init", "-b", "develop")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Tester")
        escribir(self.tmp / "pom.xml", "<project><parent><artifactId>spring-boot-starter-parent"
                                       "</artifactId></parent></project>\n")
        escribir(self.tmp / "docs" / "spec-feature-1-demo.md",
                 "# Spec - Feature #1: demo\n\nEstado: draft\n\n## Criterios de aceptacion\n\n"
                 "- AC-1 [costura: servicio]: compila. `verificar: true`\n")
        self.reglas = {"rama_base": "develop", "require_spec_approved": True, "require_review": False,
                       "require_verify_green": False, "require_leccion": False, "require_docs_al_dia": False}
        escribir(self.tmp / "harness" / "feature_list.json", json.dumps(
            {"project": "demo", "rules": self.reglas, "features": [{"id": 1, "name": "demo", "status": "todo"}]}))
        self.git("add", ".")
        self.git("commit", "-m", "init")
        self.ok("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T")
        self.ok("worktree.py", "start", "--feature", "1", "--delegado", "--yes")
        self.wt = Path(self.feature()["worktree"])
        self.escaner(1)
        escribir(self.wt / "pom.xml", "<project><parent><artifactId>spring-boot-starter-parent"
                                      "</artifactId></parent><!-- dependencia nueva --></project>\n")
        self.git("add", "-A", cwd=self.wt)
        self.git("commit", "-m", "feat: dependencia nueva", cwd=self.wt)
        escribir(self.tmp / "docs" / "impl-1.md", "## AC-1\n\npom.xml:1\n")
        self.git("add", "docs/", "harness/")
        self.git("commit", "-m", "docs: evidencia")

    def git(self, *args: str, cwd: Path | None = None) -> None:
        r = subprocess.run(["git", *args], cwd=str(cwd or self.tmp), capture_output=True, text=True)
        self.assertEqual(0, r.returncode, f"git {args}: {r.stderr}")

    def ok(self, script, *args) -> subprocess.CompletedProcess:
        r = harness(script, *args, cwd=self.tmp)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        return r

    def feature(self) -> dict:
        return json.loads((self.tmp / "harness" / "feature_list.json").read_text(encoding="utf-8"))["features"][0]

    def escaner(self, codigo: int) -> None:
        """El `./mvnw` del stack, de mentira: lo unico que decide es su exit code."""
        ruta = self.wt / "mvnw"
        ruta.write_text(f"#!/bin/sh\necho escaner de prueba\nexit {codigo}\n", encoding="utf-8")
        ruta.chmod(ruta.stat().st_mode | stat.S_IXUSR)

    def auditar(self, *extra) -> subprocess.CompletedProcess:
        return harness("stack.py", "auditar", "--repo", str(self.wt), "--stack", "springboot-hexagonal",
                       "--feature", "1", *extra, cwd=self.tmp)

    def close(self) -> subprocess.CompletedProcess:
        # El registro de la auditoria vive en el backlog: se commitea antes de cerrar, como todo sello.
        subprocess.run(["git", "commit", "-qam", "chore: estado del arnes"], cwd=str(self.tmp), capture_output=True)
        return harness("gate.py", "close", "--feature", "1", "--status", "done", "--to", "develop", cwd=self.tmp)

    def test_sin_auditoria_el_cierre_se_niega_y_da_el_comando(self):
        r = self.close()
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("seguridad (OWASP A03:2025): dependencias tocadas (pom.xml)", r.stdout)
        self.assertIn(f"--repo {self.wt} --feature 1", r.stdout)

    def test_el_briefing_del_revisor_da_el_mismo_comando(self):
        r = self.ok("revision.py", "--feature", "1", "--briefing")
        self.assertIn("DEPENDENCIAS TOCADAS (A03:2025)", r.stdout)
        self.assertIn(f"--repo {self.wt} --feature 1", r.stdout)

    def test_con_vulnerabilidades_no_cierra_y_aceptar_es_del_usuario(self):
        r = self.auditar()
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertEqual("hallazgos", next(iter(self.feature()["auditoria_deps"].values()))["estado"])
        cierre = self.close()
        self.assertEqual(1, cierre.returncode, cierre.stdout)
        self.assertIn("reporto vulnerabilidades", cierre.stdout)

        sin_si = self.auditar("--aceptar", "CVE heredado")
        self.assertNotEqual(0, sin_si.returncode)
        self.assertIn("lo decide el USUARIO", sin_si.stdout + sin_si.stderr)
        self.assertNotIn("aceptada", next(iter(self.feature()["auditoria_deps"].values())),
                         "sin --yes --por no queda aceptada")
        self.assertEqual(1, self.close().returncode)

        self.auditar("--aceptar", "CVE heredado, parche en la #40", "--yes", "--por", "Alan")
        cierre = self.close()
        self.assertEqual(0, cierre.returncode, cierre.stdout + cierre.stderr)
        self.assertIn("aceptada por Alan: CVE heredado, parche en la #40", cierre.stdout)

    def test_la_auditoria_limpia_cierra_y_un_manifiesto_que_cambia_despues_la_vence(self):
        self.escaner(0)
        r = self.auditar()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("auditoria registrada en la feature #1: limpio", r.stdout)

        escribir(self.wt / "pom.xml", "<project><parent><artifactId>spring-boot-starter-parent"
                                      "</artifactId></parent><!-- otra mas --></project>\n")
        self.git("commit", "-am", "feat: otra dependencia", cwd=self.wt)
        vencida = self.close()
        self.assertEqual(1, vencida.returncode, vencida.stdout)
        self.assertIn("cambiaron despues de la auditoria", vencida.stdout)

        self.assertEqual(0, self.auditar().returncode)
        cierre = self.close()
        self.assertEqual(0, cierre.returncode, cierre.stdout + cierre.stderr)
        self.assertNotIn("OWASP A03:2025", cierre.stdout)

    def test_una_auditoria_limpia_no_se_puede_aceptar(self):
        self.escaner(0)
        r = self.auditar("--aceptar", "por si acaso", "--yes", "--por", "Alan")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no hay nada que aceptar", r.stdout + r.stderr)

    def test_la_regla_apagada_lo_baja_a_aviso(self):
        data = json.loads((self.tmp / "harness" / "feature_list.json").read_text(encoding="utf-8"))
        data["rules"]["require_auditoria_deps"] = False
        escribir(self.tmp / "harness" / "feature_list.json", json.dumps(data))
        self.git("commit", "-am", "chore: regla")
        r = self.close()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("require_auditoria_deps=false", r.stdout)


class AcNegativoAlSellarTests(Proyecto):
    """`approve-spec` no sella un spec nuevo con un endpoint y sin decir que pasa cuando NO debe funcionar."""

    ENDPOINT = SPEC.replace("[costura: servicio]", "[costura: endpoint]")

    def aprobar(self, texto: str) -> subprocess.CompletedProcess:
        self.backlog({"id": 1, "name": "cobro", "status": "todo"})
        escribir(self.spec, texto)
        return harness("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T", cwd=self.root)

    def test_un_endpoint_sin_ac_negativo_no_se_sella(self):
        r = self.aprobar(self.ENDPOINT)
        self.assertNotEqual(0, r.returncode, "sello un spec con un endpoint y sin AC negativo")
        self.assertIn("ningun AC es negativo", r.stdout + r.stderr)
        self.assertIn("Estado: draft", self.spec.read_text(encoding="utf-8"))
        self.assertIsNone(self.feature().get("last_spec_sig"))

    def test_con_el_ac_negativo_se_sella(self):
        r = self.aprobar(self.ENDPOINT.replace(
            "\n\n## Fuera", "\n- AC-2 [costura: endpoint] [negativo]: sin token responde 401. `verificar: true`\n\n## Fuera"))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_decir_en_fuera_de_alcance_por_que_no_aplica_tambien_vale(self):
        r = self.aprobar(self.ENDPOINT.replace("Facturas.", "Endpoint publico sin auth: no aplica AC negativo."))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_un_spec_que_no_expone_nada_se_sella_igual(self):
        self.assertEqual(0, self.aprobar(SPEC).returncode)

    def test_en_un_spec_ya_sellado_check_spec_solo_avisa(self):
        escribir(self.spec, self.ENDPOINT.replace("Estado: draft", "Estado: approved"))
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "last_spec_sig": comun.sign(self.spec)})
        r = harness("gate.py", "check-spec", "--feature", "1", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("ningun AC es negativo", r.stdout)


class Repo(unittest.TestCase):
    """Un repo git con una feature en su rama: lo minimo para que haya un diff que mirar."""

    SPEC = SPEC

    def setUp(self):
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.email", "t@example.com")
        self.git("config", "user.name", "T")
        escribir(self.root / "go.mod", "module example.com/ms-pagos\n")
        self.spec = self.root / "docs" / "spec-feature-1-cobro.md"
        escribir(self.spec, self.SPEC)
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "normas_en_acta": True,
                      "base_branch": "main"})
        self.git("add", "-A")
        self.git("commit", "-qm", "init")
        self.git("checkout", "-q", "-b", "feature/1")

    def git(self, *args) -> None:
        r = subprocess.run(["git", *args], cwd=str(self.root), capture_output=True, text=True)
        self.assertEqual(0, r.returncode, f"git {args}: {r.stderr}")

    def backlog(self, feature: dict, reglas: dict | None = None) -> None:
        escribir(self.root / "harness" / "feature_list.json",
                 json.dumps({"project": "demo", "rules": reglas or REGLAS, "features": [feature]}))

    def cambio(self, ruta: str, texto: str) -> None:
        escribir(self.root / ruta, texto)
        self.git("add", "-A")
        self.git("commit", "-qm", f"feat: {ruta}")

    def detectadas(self) -> dict:
        p = comun.paths(self.root)
        data = comun.load_backlog(p)
        det, sin_medir = normas.materias_detectadas(p, data, data["features"][0], self.spec.read_text(encoding="utf-8"))
        self.assertEqual([], sin_medir)
        return det

    def sellar(self, texto: str, veredicto: str = "approved") -> subprocess.CompletedProcess:
        escribir(self.root / "docs" / "review-1.md", texto)
        return harness("gate.py", "revision", "--feature", "1", "--veredicto", veredicto, "--por", "T", cwd=self.root)

    def leer(self, norma: str, *modo: str) -> subprocess.CompletedProcess:
        return harness("normas.py", "--ref", norma, *(modo or ("--completa",)), "--feature", "1",
                       "--raiz", str(self.root), cwd=RAIZ)


class MateriasDetectadasTests(Repo):
    """Que norma toca la feature lo dicen el spec y el diff, no solo quien revisa."""

    def test_un_cambio_de_documentacion_no_detecta_nada(self):
        self.cambio("docs/nota.md", "una nota\n")
        self.assertEqual({}, self.detectadas())

    def test_cambiar_codigo_toca_diseno_refactor_y_construccion(self):
        self.cambio("internal/cobro.go", "package cobro\n\nfunc Cobrar() {}\n")
        det = self.detectadas()
        self.assertEqual(["diseno", "refactor", "construccion"], list(det))
        self.assertIn("internal/cobro.go", det["construccion"])

    def test_un_manifiesto_tocado_es_la_norma_de_documentacion_vigente(self):
        self.cambio("go.mod", "module example.com/ms-pagos\n\nrequire example.com/x v1.0.0\n")
        self.assertIn("go.mod", self.detectadas()["documentacion"])

    def test_sql_en_una_linea_agregada_o_un_archivo_sql_es_la_norma_de_datos(self):
        self.cambio("internal/repo.go", 'package repo\n\nconst q = "SELECT id, total FROM cobros WHERE id = $1"\n')
        self.assertIn("internal/repo.go:3", self.detectadas()["datos"])

    def test_una_migracion_tambien(self):
        self.cambio("migrations/001_cobros.sql", "CREATE TABLE cobros (id bigint);\n")
        self.assertIn("001_cobros.sql", self.detectadas()["datos"])

    def test_un_sdk_de_modelo_de_lenguaje_es_la_norma_de_ia(self):
        self.cambio("src/resumen.py", "import anthropic\n\ncliente = anthropic.Anthropic()\n")
        self.assertIn("src/resumen.py:1", self.detectadas()["ia"])

    def test_la_palabra_en_un_documento_no_cuenta(self):
        self.cambio("docs/idea.md", "Podriamos usar openai. SELECT id FROM cobros\n")
        self.assertEqual({}, self.detectadas())

    def test_una_costura_de_endpoint_en_el_spec_toca_seguridad_y_autonomia(self):
        escribir(self.spec, SPEC.replace("[costura: servicio]", "[costura: endpoint]"))
        det = self.detectadas()
        self.assertIn("AC-1", det["seguridad"])
        self.assertIn("autonomia", det)

    def test_un_secreto_en_el_diff_toca_seguridad_sin_mostrar_su_valor(self):
        self.cambio("internal/cfg.go", f'package cfg\n\nconst key = "{SECRETO}"\n')
        det = self.detectadas()
        self.assertIn("internal/cfg.go:3", det["seguridad"])
        self.assertNotIn(SECRETO, json.dumps(det))

    def test_el_briefing_y_el_brief_dicen_que_normas_toca(self):
        self.cambio("internal/repo.go", 'package repo\n\nconst q = "SELECT id FROM cobros"\n')
        briefing = harness("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout
        bloque = briefing.split("MATERIAS DETECTADAS EN EL SPEC Y EL DIFF", 1)[1].split("DIFF DE LA FEATURE", 1)[0]
        for nid in ("datos", "diseno", "refactor", "construccion"):
            with self.subTest(norma=nid):
                self.assertIn(f"[{nid}]", bloque)
        self.assertNotIn("[ia]", bloque)
        brief = harness("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout
        self.assertIn("TU FEATURE YA TOCA (detectado en el spec y el diff): datos, diseno, refactor, construccion", brief)
        self.assertIn("TU FEATURE LA TOCA: internal/repo.go:3 ejecuta SQL", brief)

    def test_el_acta_no_puede_decir_no_aplica_de_una_norma_detectada(self):
        self.cambio("internal/repo.go", 'package repo\n\nconst q = "SELECT id FROM cobros"\n')
        r = self.sellar(REVIEW + acta_normas.SECCION)
        self.assertNotEqual(0, r.returncode, "sello un 'no aplica' sobre un diff que ejecuta SQL")
        salida = r.stdout + r.stderr
        self.assertIn("'datos': dice 'no aplica' y la feature la toca: internal/repo.go:3 ejecuta SQL", salida)
        self.assertNotIn("'ia':", salida, "una norma sin senal la sigue decidiendo el revisor")

    def test_con_las_detectadas_auditadas_y_leidas_sella(self):
        self.cambio("internal/repo.go", 'package repo\n\nconst q = "SELECT id FROM cobros"\n')
        si = {nid: "si | ok | internal/repo.go:3 consulta parametrizada" for nid in self.detectadas()}
        for nid in si:
            self.assertEqual(0, self.leer(nid).returncode)
        r = self.sellar(REVIEW + acta_normas.seccion(**si))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)


class ConsultaRegistradaTests(Repo):
    """Leer una referencia para una feature queda escrito, y una norma marcada 'si' lo exige."""

    ACTA = REVIEW + acta_normas.seccion(seguridad="si | ok | internal/cobro.go:40 filtra por tenant")

    def test_una_norma_auditada_sin_leer_su_referencia_no_se_sella(self):
        r = self.sellar(self.ACTA)
        self.assertNotEqual(0, r.returncode, "sello una auditoria de seguridad sin que nadie abriera la referencia")
        salida = r.stdout + r.stderr
        self.assertIn("'seguridad': aplica y su referencia no se consulto", salida)
        self.assertIn(f"--ref seguridad --seccion <texto> --feature 1 --raiz {self.root}", salida)

    def test_leer_una_seccion_la_registra_y_entonces_sella(self):
        self.assertEqual(0, self.leer("seguridad", "--seccion", "a01:2025").returncode)
        self.assertEqual({"seguridad-owasp-y-zap.md"}, normas.consultadas(self.root, 1))
        r = self.sellar(self.ACTA)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_ver_solo_el_indice_no_es_leer(self):
        self.assertEqual(0, self.leer("seguridad", "--indice").returncode)
        self.assertEqual(set(), normas.consultadas(self.root, 1))
        self.assertNotEqual(0, self.sellar(self.ACTA).returncode)

    def test_una_seccion_que_no_existe_no_cuenta_como_leida(self):
        self.assertEqual(2, self.leer("seguridad", "--seccion", "no-existe").returncode)
        self.assertEqual(set(), normas.consultadas(self.root, 1))

    def test_la_consulta_de_otra_feature_o_de_otra_referencia_no_sirve(self):
        harness("normas.py", "--ref", "seguridad", "--completa", "--feature", "2", "--raiz", str(self.root), cwd=RAIZ)
        self.leer("datos")
        self.assertEqual({"patrones-datos-ddia.md"}, normas.consultadas(self.root, 1))
        self.assertNotEqual(0, self.sellar(self.ACTA).returncode)

    def test_el_registro_no_ensucia_el_repo(self):
        self.leer("seguridad")
        r = subprocess.run(["git", "status", "--porcelain"], cwd=str(self.root), capture_output=True, text=True)
        self.assertEqual("", r.stdout, "una consulta no puede bloquear un cierre por arbol sucio")

    def test_en_una_raiz_sin_git_va_con_el_estado_del_arnes(self):
        raiz = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, raiz, True)
        escribir(raiz / "harness" / "feature_list.json", json.dumps({"project": "d", "rules": REGLAS, "features": []}))
        self.assertTrue(normas.registrar_consulta(raiz, 7, "seguridad-owasp-y-zap.md", "seccion", "A01"))
        self.assertTrue((raiz / "harness" / "progress" / "harness-flow-consultas.jsonl").is_file())
        self.assertEqual({"seguridad-owasp-y-zap.md"}, normas.consultadas(raiz, "7"))

    def test_una_raiz_que_despues_se_vuelve_repo_no_pierde_sus_consultas(self):
        raiz = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, raiz, True)
        escribir(raiz / "harness" / "feature_list.json", json.dumps({"project": "d", "rules": REGLAS, "features": []}))
        normas.registrar_consulta(raiz, 7, "seguridad-owasp-y-zap.md", "completa")
        subprocess.run(["git", "init", "-q"], cwd=str(raiz), check=True, capture_output=True)
        self.assertEqual({"seguridad-owasp-y-zap.md"}, normas.consultadas(raiz, 7))
        normas.registrar_consulta(raiz, 7, "patrones-datos-ddia.md", "completa")
        self.assertTrue((raiz / ".git" / "harness-flow-consultas.jsonl").is_file())
        self.assertEqual({"seguridad-owasp-y-zap.md", "patrones-datos-ddia.md"}, normas.consultadas(raiz, 7))

    def test_sin_proyecto_la_referencia_se_lee_igual_y_se_avisa(self):
        fuera = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, fuera, True)
        r = harness("normas.py", "--ref", "seguridad", "--completa", "--feature", "1", cwd=fuera)
        self.assertEqual(0, r.returncode)
        self.assertIn("A01:2025", r.stdout)
        self.assertIn("no encuentro el proyecto", r.stderr)

    def test_los_comandos_del_brief_y_del_briefing_registran_en_la_feature(self):
        brief = harness("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout
        cmd = next(ln for ln in brief.splitlines() if "una seccion: " in ln).split("una seccion: ", 1)[1].strip()
        self.assertIn(f"--feature 1 --raiz {self.root}", cmd)
        r = subprocess.run(cmd.replace("<id>", "datos").replace("<texto>", "outbox"), shell=True,
                           cwd=str(RAIZ), capture_output=True, text=True)       # desde fuera del proyecto
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertEqual({"patrones-datos-ddia.md"}, normas.consultadas(self.root, 1))
        briefing = harness("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout
        self.assertIn(f"--seccion <texto> --feature 1 --raiz {self.root}", briefing)
        self.assertIn("queda registrado en la feature", briefing)

    def test_la_regla_apagada_no_exige_la_consulta_pero_si_el_acta(self):
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "normas_en_acta": True,
                      "base_branch": "main"}, dict(REGLAS, require_consulta_normas=False))
        self.assertEqual(0, self.sellar(self.ACTA).returncode)
        self.assertNotEqual(0, self.sellar(REVIEW).returncode)


class VigenciaTests(Repo):
    """A una feature en curso no se le cambia la regla: rige para los specs aprobados desde que existe."""

    def test_approve_spec_deja_la_marca_en_la_primera_aprobacion(self):
        self.backlog({"id": 1, "name": "cobro", "status": "todo"})
        r = harness("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertTrue(json.loads((self.root / "harness" / "feature_list.json").read_text())["features"][0]["normas_en_acta"])

    def test_un_spec_anterior_a_la_regla_se_sella_con_aviso(self):
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "base_branch": "main"})
        r = self.sellar(REVIEW)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("anterior a la regla", r.stdout)
        self.assertIn("Normas auditadas", r.stdout)

    def test_uno_aprobado_con_la_regla_no(self):
        self.assertNotEqual(0, self.sellar(REVIEW).returncode)


if __name__ == "__main__":
    unittest.main()
