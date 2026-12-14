"""Pruebas del perfil arquitectonico del proyecto (microservices | serverless | hibrida)
y de la creacion automatica de servicios multi-LLM (`stack.py perfil` y `crear-servicio`).
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))

import arquitectura_proyecto  # noqa: E402
import guardrails  # noqa: E402
import stack  # noqa: E402


def escribir(ruta: Path, texto: str = "") -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


class ArquitecturaProyectoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="hf-arq-proj-")).resolve()
        self.root = self.tmp / "proyecto-demo"
        self.root.mkdir(parents=True)
        subprocess.run(["git", "-C", str(self.root), "init", "-b", "develop"], check=True, capture_output=True)
        escribir(self.root / "README.md", "# Demo\n")
        subprocess.run(["git", "-C", str(self.root), "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.root), "-c", "user.email=t@t", "-c", "user.name=t",
                        "commit", "-m", "init"], check=True, capture_output=True)

    def tearDown(self):
        stack._planes.clear()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_script(self, script: str, *args: str, cwd: Path | None = None, extra_env: dict | None = None):
        env = dict(
            os.environ,
            HARNESS_HOST="gemini",
            HARNESS_SIN_CONTEXTO="1",
            HARNESS_SIN_HUB="1",
            HARNESS_SIN_CBM="1",
            HARNESS_SIN_SYNC_REMOTO="1",
        )
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(SCRIPTS / script), *args],
            cwd=str(cwd or self.root), capture_output=True, text=True, env=env,
        )

    def test_init_con_arquitectura_instala_regla_multi_llm(self):
        r = self.run_script("init.py", "--project", "demo-srv", "--local", "--arquitectura", "serverless")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        bk = json.loads((self.root / "harness" / "feature_list.json").read_text(encoding="utf-8"))
        self.assertEqual("serverless", bk["rules"]["arquitectura_proyecto"])
        for carpeta in (".claude", ".agents", ".gemini"):
            regla = self.root / carpeta / "rules" / "arquitectura-estandar.md"
            self.assertTrue(regla.is_file(), carpeta)
            txt = regla.read_text(encoding="utf-8")
            self.assertIn("trigger: always_on", txt)
            self.assertIn("`serverless`", txt)
            self.assertIn("fn-golang", txt)

    def test_proyecto_existente_sin_perfil_avisa_sin_romper_y_fija_con_yes(self):
        r_init = self.run_script("init.py", "--project", "demo-legacy", "--local")
        self.assertEqual(0, r_init.returncode, r_init.stdout + r_init.stderr)

        # Estado y producto avisan pedirlo una vez en formulario
        r_est = self.run_script("estado.py")
        self.assertEqual(0, r_est.returncode, r_est.stdout + r_est.stderr)
        self.assertIn("perfil arquitectura: sin definir", r_est.stdout)
        self.assertIn("ask_question", r_est.stdout)

        r_prd = self.run_script("producto.py", "borrador", "--doc", "prd")
        self.assertEqual(0, r_prd.returncode, r_prd.stdout + r_prd.stderr)
        self.assertIn("PERFIL DE ARQUITECTURA DEL PROYECTO: SIN DEFINIR", r_prd.stdout)

        # Sin --yes se niega
        r_no = self.run_script("stack.py", "perfil", "--tipo", "microservices")
        self.assertNotEqual(0, r_no.returncode)
        self.assertIn("--yes", r_no.stderr)

        # Con --yes persiste y genera reglas en los 3 hosts
        r_ok = self.run_script("stack.py", "perfil", "--tipo", "microservices", "--yes", "--por", "dev")
        self.assertEqual(0, r_ok.returncode, r_ok.stdout + r_ok.stderr)
        self.assertIn("microservices", r_ok.stdout)
        for carpeta in (".claude", ".agents", ".gemini"):
            self.assertTrue((self.root / carpeta / "rules" / "arquitectura-estandar.md").is_file())

    def test_detecta_incompatibilidad_y_guardrails_serverless_a_nivel_proyecto(self):
        self.run_script("init.py", "--project", "demo-srv", "--local", "--arquitectura", "serverless")
        # Repo microservicio incompatible dentro de proyecto serverless
        ms = self.root / "ms-legacy"
        escribir(ms / "go.mod", "module example.com/ms-legacy\n\ngo 1.24\n")
        escribir(ms / "cmd" / "server" / "main.go", "package main\nfunc main() {}\n")
        escribir(self.root / "harness" / "grafos.json", json.dumps({
            "raices": [{"nombre": "ms-legacy", "path": "ms-legacy"}]
        }))

        r_est = self.run_script("estado.py")
        self.assertEqual(0, r_est.returncode, r_est.stdout + r_est.stderr)
        self.assertIn("fuera del perfil `serverless`", r_est.stdout)

        # Guardrails serverless activos incluso si el stack detectado es generico/None
        diff_sql = (
            "diff --git a/handler.go b/handler.go\n"
            "--- /dev/null\n"
            "+++ b/handler.go\n"
            "@@ -0,0 +1,2 @@\n"
            '+package main\n'
            '+import _ "github.com/jackc/pgx/v5"\n'
        )
        cfg = guardrails.config_default("estandar")
        ids_srv = arquitectura_proyecto.guardrails_del_perfil({"arquitectura_proyecto": "serverless"})
        res = guardrails.escanear_diff_guardrails(diff_sql, cfg, stack_id=None, reglas_perfil_ids=ids_srv)
        self.assertTrue(any(b["id"] == "serverless-no-sql-drivers" for b in res["bloqueos"]), res)

        # Cambiar a hibrida elimina la alerta de incompatibilidad
        r_hib = self.run_script("stack.py", "perfil", "--tipo", "hibrida", "--yes")
        self.assertEqual(0, r_hib.returncode, r_hib.stdout + r_hib.stderr)
        self.assertNotIn("fuera del perfil", r_hib.stdout)

    def test_crear_servicio_sigue_perfil_con_plantilla_local_y_fallback_scaffold(self):
        self.run_script("init.py", "--project", "demo-srv", "--local", "--arquitectura", "serverless")

        # 1. Bloquea stack incompatible sin --forzar-perfil --yes
        r_bad = self.run_script("stack.py", "crear-servicio", "--nombre", "ms-prohibido", "--stack", "golang-hexagonal")
        self.assertNotEqual(0, r_bad.returncode)
        self.assertIn("incompatible", r_bad.stderr)

        # 2. Crea servicio Go en serverless usando plantilla local sintetica (excluyendo .git/.env)
        tpl = self.tmp / "tpl-fn-golang"
        escribir(tpl / "go.mod", "module example.com/tpl\n\ngo 1.27\nrequire github.com/GoogleCloudPlatform/functions-framework-go v1.9.0\n")
        escribir(tpl / "function.go", "package fn\n")
        escribir(tpl / ".git" / "HEAD", "ref: refs/heads/main\n")
        escribir(tpl / ".env", "SECRET=no-copiar\n")
        plantillas_json = self.tmp / "plantillas.json"
        escribir(plantillas_json, json.dumps({"fn-golang": str(tpl)}))

        r_tpl = self.run_script(
            "stack.py", "crear-servicio", "--nombre", "fn-eventos", "--lenguaje", "go", "--registrar-grafo",
            extra_env={"HARNESS_PLANTILLAS": str(plantillas_json)},
        )
        self.assertEqual(0, r_tpl.returncode, r_tpl.stdout + r_tpl.stderr)
        self.assertIn("fn-golang", r_tpl.stdout)
        self.assertIn("plantilla_local", r_tpl.stdout)
        srv_dir = self.root / "fn-eventos"
        self.assertTrue((srv_dir / "function.go").is_file())
        self.assertFalse((srv_dir / ".git").exists(), ".git de plantilla no debe copiarse")
        self.assertFalse((srv_dir / ".env").exists(), ".env de plantilla no debe copiarse")
        for carpeta in (".claude", ".agents", ".gemini"):
            self.assertTrue((srv_dir / carpeta / "rules" / "architecture.md").is_file())
            self.assertTrue((srv_dir / carpeta / "rules" / "arquitectura-estandar.md").is_file())
        self.assertTrue((srv_dir / "AGENTS.md").is_file())
        self.assertTrue((srv_dir / "GEMINI.md").is_file())
        grafos = json.loads((self.root / "harness" / "grafos.json").read_text(encoding="utf-8"))
        self.assertTrue(any(r["nombre"] == "fn-eventos" for r in grafos["raices"]))

        # 3. Fallback portable (sin plantilla local) crea estructura con scaffold + normalizacion
        r_scaf = self.run_script(
            "stack.py", "crear-servicio", "--nombre", "fn-portable", "--lenguaje", "go",
            extra_env={"HARNESS_PLANTILLAS": str(self.tmp / "no-existe.json")},
        )
        self.assertEqual(0, r_scaf.returncode, r_scaf.stdout + r_scaf.stderr)
        self.assertIn("scaffold", r_scaf.stdout)
        self.assertTrue((self.root / "fn-portable" / "AGENTS.md").is_file())
        self.assertTrue((self.root / "fn-portable" / "GEMINI.md").is_file())


if __name__ == "__main__":
    unittest.main()
