#!/usr/bin/env python3
"""Tests de regresion para los 24 hallazgos de docs/auditoria-harness-flow.md (C-1..C-5, A-1..A-9, M-1..M-7, B-1..B-3)."""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import atlassian  # noqa: E402
import cbm_procesos  # noqa: E402
import cbm_proyecto  # noqa: E402
import cierre_local  # noqa: E402
import comprobacion  # noqa: E402
import comun  # noqa: E402
import contexto  # noqa: E402
import entorno  # noqa: E402
import evals  # noqa: E402
import feature_map  # noqa: E402
import gate  # noqa: E402
import gemini_sesion  # noqa: E402
import grok_sesion  # noqa: E402
import guardrails  # noqa: E402
import hallazgo  # noqa: E402
import hub  # noqa: E402
import producto  # noqa: E402
import retiros  # noqa: E402
import seguridad  # noqa: E402
import stack  # noqa: E402
import sync_remoto  # noqa: E402
import vault  # noqa: E402
import worktree  # noqa: E402


def _sh(cmd: list[str], cwd: Path, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, check=check)


def _init_git_repo(root: Path, branch: str = "develop") -> None:
    _sh(["git", "init", "-q", "-b", branch], root)
    _sh(["git", "config", "user.name", "Test"], root)
    _sh(["git", "config", "user.email", "test@example.com"], root)
    (root / "README.md").write_text("# demo\n", encoding="utf-8")
    _sh(["git", "add", "."], root)
    _sh(["git", "commit", "-qm", "init"], root)


class Ola1CriticosTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="audit-c-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_c1_diff_no_ascii_y_lineas_doble_mas_y_no_newline_y_latin1(self):
        # 1. C-quoted octal path (git quotepath=true)
        diff_octal = (
            'diff --git "a/src/dise\\303\\261o.ts" "b/src/dise\\303\\261o.ts"\n'
            '--- /dev/null\n'
            '+++ "b/src/dise\\303\\261o.ts"\n'
            '@@ -0,0 +1,4 @@\n'
            '+++i; eval("pwn");\n'
            '+++ b/docs/fake.md\n'
            '+const pem = "-----BEGIN RSA PRIVATE KEY-----";\n'
            '\\ No newline at end of file\n'
            '+const ok = eval("x");\n'
        )
        cfg = guardrails.config_default("estandar")
        gr = guardrails.escanear_diff_guardrails(diff_octal, cfg)
        eval_hits = [b for b in gr["bloqueos"] if b["id"] == "no-eval-dinamico"]
        self.assertEqual(len(eval_hits), 2, gr)
        self.assertEqual(eval_hits[0]["file"], "src/diseño.ts")
        self.assertEqual(eval_hits[0]["line"], 1)
        self.assertEqual(eval_hits[1]["file"], "src/diseño.ts")
        self.assertEqual(eval_hits[1]["line"], 4)

        sec = seguridad.escanear_diff_seguridad(diff_octal)
        self.assertEqual(len(sec["secrets"]), 1, sec)
        self.assertEqual(sec["secrets"][0]["file"], "src/diseño.ts")
        self.assertEqual(sec["secrets"][0]["line"], 3)

        # 2. Real git repo with non-ASCII file + non-UTF-8 bytes (latin-1)
        _init_git_repo(self.tmp)
        _sh(["git", "checkout", "-qb", "feature/1-utf8"], self.tmp)
        (self.tmp / "src").mkdir()
        (self.tmp / "src" / "diseño.ts").write_text('eval("1+1");\n', encoding="utf-8")
        (self.tmp / "datos.csv").write_bytes(b"col\ncaf\xe9\n")
        _sh(["git", "add", "."], self.tmp)
        _sh(["git", "commit", "-qm", "feat"], self.tmp)

        (self.tmp / "harness").mkdir()
        p = comun.paths(self.tmp)
        data = {"rules": {"rama_base": "develop"}, "features": [{"id": 1, "name": "utf8"}]}
        res_gr = guardrails.auditar_feature(p, data, data["features"][0])
        self.assertTrue(any(b["id"] == "no-eval-dinamico" and b["file"] == "src/diseño.ts"
                            for b in res_gr["bloqueos"]), res_gr)

    def test_c2_stack_verificar_fallo_sin_bullets_y_separacion_advertencias(self):
        repo = self.tmp / "go-repo"
        repo.mkdir()
        (repo / "go.mod").write_text("module example.com/a\n", encoding="utf-8")
        stack.normalizar_repositorio(repo, "golang-hexagonal")

        # 1. Crash sin bullets -> compliant DEBE ser False y findings no vacio
        with mock.patch.object(stack, "_run_cmd", return_value=(1, "Traceback...\nSyntaxError: invalid")):
            diag = stack.verificar_cumplimiento(repo, "golang-hexagonal")
        self.assertFalse(diag["architecture_ok"])
        self.assertFalse(diag["compliant"])
        self.assertTrue(diag["architecture_errors"])
        self.assertTrue(diag["findings"])

        # 2. Advertencias bajo [!] Advertencias no se mezclan con errores bajo [X] Fallo
        salida_mixta = (
            "[!] Advertencias de arquitectura:\n"
            "  - aviso de prueba\n"
            "[X] Fallo normativo: 1 infraccion:\n"
            "  - error real de dominio\n"
        )
        with mock.patch.object(stack, "_run_cmd", return_value=(1, salida_mixta)):
            diag2 = stack.verificar_cumplimiento(repo, "golang-hexagonal")
        self.assertFalse(diag2["architecture_ok"])
        self.assertEqual(diag2["architecture_errors"], ["- error real de dominio"])
        self.assertEqual(diag2["architecture_warnings"], ["- aviso de prueba"])

    def test_c2_validadores_directorio_inexistente_vacio_y_reglas(self):
        inexistente = self.tmp / "no-existe-jamas"
        for script in sorted((RAIZ / "assets" / "stacks").glob("*/scripts/check-architecture.py")):
            with self.subTest(stack=script.parents[1].name):
                r = subprocess.run([sys.executable, str(script), "--repo", str(inexistente)],
                                   capture_output=True, text=True)
                self.assertEqual(r.returncode, 2, f"{script}: {r.stdout} {r.stderr}")

        # Directorio vacio en los 3 validadores -> [WARN] y NO [OK]
        vacio = self.tmp / "vacio"
        vacio.mkdir()
        for sid in ("nestjs-hexagonal", "python-dataproduct", "springboot-hexagonal"):
            script = RAIZ / "assets" / "stacks" / sid / "scripts" / "check-architecture.py"
            r = subprocess.run([sys.executable, str(script), "--repo", str(vacio)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("NO se midieron", r.stdout)
            self.assertNotIn("[OK]", r.stdout)

        # NestJS: check #4 setTimeout en spec.ts
        nest = self.tmp / "nest-app"
        (nest / "src" / "orders").mkdir(parents=True)
        (nest / "src" / "main.ts").write_text("export {};\n", encoding="utf-8")
        (nest / "src" / "orders" / "orders.spec.ts").write_text("setTimeout(() => {}, 100);\n", encoding="utf-8")
        rn = subprocess.run([sys.executable, str(RAIZ / "assets/stacks/nestjs-hexagonal/scripts/check-architecture.py"),
                             "--repo", str(nest)], capture_output=True, text=True)
        self.assertEqual(rn.returncode, 1, rn.stdout)
        self.assertIn("setTimeout", rn.stdout)

        # Python: SyntaxError en domain/ no pasa en silencio
        pyrepo = self.tmp / "py-app"
        (pyrepo / "src" / "domain").mkdir(parents=True)
        (pyrepo / "src" / "main.py").write_text("x = 1\n", encoding="utf-8")
        (pyrepo / "src" / "domain" / "broken.py").write_text("def broken(:\n", encoding="utf-8")
        rp = subprocess.run([sys.executable, str(RAIZ / "assets/stacks/python-dataproduct/scripts/check-architecture.py"),
                             "--repo", str(pyrepo)], capture_output=True, text=True)
        self.assertEqual(rp.returncode, 1, rp.stdout)
        self.assertIn("sintaxis", rp.stdout.lower())

        # Spring Boot: .ports. permitido, .adapter. bloqueado
        sb = self.tmp / "sb-app"
        (sb / "src/main/java/com/acme/application").mkdir(parents=True)
        (sb / "src/main/java/com/acme/App.java").write_text("@SpringBootApplication class App {}\n", encoding="utf-8")
        (sb / "src/main/java/com/acme/application/Svc.java").write_text(
            "import com.acme.adapter.ports.OutPort;\nclass Svc {}\n", encoding="utf-8"
        )
        rsb = subprocess.run([sys.executable, str(RAIZ / "assets/stacks/springboot-hexagonal/scripts/check-architecture.py"),
                              "--repo", str(sb)], capture_output=True, text=True)
        self.assertEqual(rsb.returncode, 0, rsb.stdout)

        # Next.js: glob {tsx,ts,jsx,js} ahora si detecta hooks en Server Components
        nx = self.tmp / "nx-app"
        (nx / "src/app").mkdir(parents=True)
        (nx / "src/app/page.tsx").write_text("export default function P() { useState(0); return null; }\n", encoding="utf-8")
        rnx = subprocess.run([sys.executable, str(RAIZ / "assets/stacks/nextjs-product/scripts/check-architecture.py"),
                              "--repo", str(nx)], capture_output=True, text=True)
        self.assertEqual(rnx.returncode, 1, rnx.stdout)
        self.assertIn("use client", rnx.stdout)

    def test_c3_entorno_no_instala_en_python_global_cuando_venv_es_symlink(self):
        home = self.tmp / "home"
        venv = home / ".harness-flow" / "venv"
        py_neutro = entorno._bin_python(venv)
        py_neutro.parent.mkdir(parents=True)
        py_neutro.symlink_to(sys.executable)

        invocados = []
        def fake_run(cmd, **kw):
            invocados.append(list(cmd))
            return subprocess.CompletedProcess(cmd, 0)

        with mock.patch.dict(os.environ, {"HARNESS_PYTHON": sys.executable, "HARNESS_VENV": str(venv)}, clear=True), \
                mock.patch.object(Path, "home", return_value=home), \
                mock.patch.object(entorno, "ES_WINDOWS", False), \
                mock.patch.object(entorno, "tiene_psycopg", side_effect=lambda p: Path(p) == py_neutro), \
                mock.patch.object(entorno.subprocess, "run", side_effect=fake_run), \
                mock.patch.object(sys, "argv", ["entorno.py", "--instalar-deps"]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            rc = entorno.main()

        self.assertEqual(rc, 0)
        pips = [c for c in invocados if "pip" in c]
        self.assertEqual(pips, [[str(py_neutro), "-m", "pip", "install", "psycopg[binary]"]])

    def test_c4_guardrails_working_tree_untracked_y_fail_closed_multirepo_y_base(self):
        _init_git_repo(self.tmp, branch="main")
        (self.tmp / "harness").mkdir()
        p = comun.paths(self.tmp)
        data = {"rules": {"rama_base": "develop"}, "features": [{"id": 1, "name": "f1"}]}

        # Archivo untracked con eval() se atrapa antes de commitear (aunque repo use main)
        (self.tmp / "app.js").write_text("eval('danger');\n", encoding="utf-8")
        res = guardrails.auditar_feature(p, data, data["features"][0])
        self.assertTrue(any(b["id"] == "no-eval-dinamico" for b in res["bloqueos"]), res)
        self.assertEqual(res["errores_medicion"], [])

        # multi_repo corrupto falla cerrado en ambos escaneres
        f_bad_mr = {"id": 2, "name": "mr", "multi_repo": {"corrupt": True}}
        res_mr = guardrails.auditar_feature(p, data, f_bad_mr)
        self.assertTrue(res_mr["errores_medicion"], res_mr)
        sec_mr = seguridad.auditar_diff_feature(p, data, f_bad_mr)
        self.assertTrue(sec_mr["errores_medicion"], sec_mr)

        # base_sha explicita inexistente falla cerrado
        f_bad_base = {"id": 3, "name": "b", "base_sha": "deadbeefdeadbeef"}
        res_base = guardrails.auditar_feature(p, data, f_bad_base)
        self.assertTrue(res_base["errores_medicion"], res_base)

    def test_c5_test_autonomia_decisiones_importa_aislado(self):
        r = subprocess.run(
            [sys.executable, "-c", "import importlib.util, pathlib; "
             "p = pathlib.Path('tests/test_autonomia_decisiones.py').resolve(); "
             "spec = importlib.util.spec_from_file_location('t_dec', p); "
             "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)"],
            cwd=str(RAIZ), capture_output=True, text=True,
        )
        self.assertEqual(r.returncode, 0, r.stderr)


class Ola2AltosTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="audit-a-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_a1_atlassian_code_0_outbox_y_spec_ac_lineas(self):
        (self.tmp / "harness" / "progress").mkdir(parents=True)
        (self.tmp / "docs").mkdir()
        p = comun.paths(self.tmp)

        # 1. Outbox no sobreescribe tras borrar 0001
        f1 = atlassian._intent(p, "jira-upsert", {"feature": 1})
        f2 = atlassian._intent(p, "jira-upsert", {"feature": 2})
        f1.unlink()
        f3 = atlassian._intent(p, "jira-upsert", {"feature": 3})
        self.assertEqual(f3.name, "0003-jira-upsert.json")
        self.assertEqual(json.loads(f2.read_text(encoding="utf-8"))["feature"], 2)

        # 2. Subtask con code == 0 falla y NO marca AC como creado; AC-1 no toma texto de AC-10
        (self.tmp / "harness" / "atlassian.json").write_text(
            json.dumps({"site": "x.atlassian.net", "jira_project": "PRJ"}), encoding="utf-8"
        )
        backlog = {
            "project": "demo",
            "features": [{"id": 1, "name": "pago", "status": "todo", "jira_key": "PRJ-1"}],
        }
        (self.tmp / "harness" / "feature_list.json").write_text(json.dumps(backlog), encoding="utf-8")
        (self.tmp / "docs" / "spec-feature-1-pago.md").write_text(
            "# Spec\n- AC-10: texto del diez\n- AC-1: texto del uno\n", encoding="utf-8"
        )
        llamadas = []
        def fake_api(site, email, token, metodo, ruta, cuerpo=None):
            llamadas.append((metodo, ruta, cuerpo))
            if metodo == "PUT":
                return 204, {}
            # Primera subtask (AC-10) ok, segunda (AC-1) fallo de red code=0
            summary = (cuerpo or {}).get("fields", {}).get("summary", "")
            if summary.startswith("AC-10"):
                return 201, {"key": "PRJ-10"}
            return 0, {"error": "timeout"}

        prev = Path.cwd()
        os.chdir(self.tmp)
        try:
            with mock.patch.object(atlassian, "credenciales", return_value=("a@b.c", "tok")), \
                    mock.patch.object(atlassian, "api", side_effect=fake_api), \
                    contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(SystemExit):
                    atlassian.cmd_push(argparse.Namespace(feature="1"))
        finally:
            os.chdir(prev)

        post_ac1 = [c for m, _, c in llamadas if m == "POST" and c["fields"]["summary"].startswith("AC-1 ·")]
        self.assertEqual(len(post_ac1), 1)
        self.assertIn("texto del uno", post_ac1[0]["fields"]["summary"])
        self.assertNotIn("texto del diez", post_ac1[0]["fields"]["summary"])

        guardado = json.loads((self.tmp / "harness" / "feature_list.json").read_text(encoding="utf-8"))
        self.assertEqual(guardado["features"][0]["jira_ac_keys"], {"AC-10": "PRJ-10"})

    def test_a2_cierre_local_revierte_arquitectura_base(self):
        (self.tmp / "harness" / "progress").mkdir(parents=True)
        (self.tmp / "docs").mkdir()
        p = comun.paths(self.tmp)
        arq = p["harness"] / "arquitectura-base.json"
        arq.write_text('{"antes": 1}\n', encoding="utf-8")
        p["backlog"].write_text('{"features": []}\n', encoding="utf-8")

        self.assertIn(arq, cierre_local.outputs(p, 1))
        with self.assertRaises(RuntimeError):
            with cierre_local.transaction(p, 1):
                arq.write_text('{"despues": 2}\n', encoding="utf-8")
                raise RuntimeError("boom")
        self.assertEqual(arq.read_text(encoding="utf-8"), '{"antes": 1}\n')

    def test_a3_contexto_superficie_filtra_carpetas_ocultas_de_agentes(self):
        graph = {
            "nodes": [
                {"id": "1", "source_file": ".claude/rules/arch.md"},
                {"id": "2", "source_file": "./.agents/skills/s/SKILL.md"},
                {"id": "3", "source_file": "./src/order.go"},
                {"id": "4", "source_file": "src/service.go"},
            ],
            "edges": [
                {"source": "1", "target": "2", "relation": "references"},
                {"source": "3", "target": "4", "relation": "calls"},
            ],
        }
        res = contexto.superficie(graph, [], unica_raiz="demo")
        archivos = [a for a, _ in res["archivos"]]
        self.assertEqual(archivos, ["src/order.go"])
        self.assertFalse(any("claude" in a or "agents" in a for a in archivos), archivos)

    def test_a4_parchear_skill_yaml_valido_y_todos_los_skill_md_limpios(self):
        citado = '---\nname: add-api\ndescription: "Design API: REST and DTOs"\n---\n# Body\n'
        for mod in (gemini_sesion, grok_sesion):
            out = mod._parchear_skill(citado, "springboot-hexagonal", "add-api")
            desc_line = next(l for l in out.splitlines() if l.startswith("description:"))
            raw_val = desc_line.split(":", 1)[1].strip()
            self.assertTrue(raw_val.startswith('"') and raw_val.endswith('"'), desc_line)
            self.assertEqual(json.loads(raw_val), "Stack springboot-hexagonal. Design API: REST and DTOs")

        # Ningun SKILL.md en assets/stacks debe tener ": " sin comillas en description
        for sm in sorted((RAIZ / "assets" / "stacks").glob("*/skills/*/SKILL.md")):
            txt = sm.read_text(encoding="utf-8")
            fm = txt.split("---", 2)[1]
            for ln in fm.splitlines():
                if ln.startswith("description:"):
                    val = ln.split(":", 1)[1].strip()
                    if val and val not in (">", "|", ">-", "|-") and not (
                        (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'"))
                    ):
                        self.assertNotIn(": ", val, f"YAML sin comillas en {sm}")

    def test_a5_stack_rechaza_path_traversal(self):
        with self.assertRaises(SystemExit):
            stack.cargar_manifest("../../etc")
        ruta, msg = stack.ruta_skill("add-feature", "../../../tmp")
        self.assertIsNone(ruta)
        self.assertIn("no existe", msg)

        r = subprocess.run([sys.executable, str(SCRIPTS / "stack.py"), "arquitectura",
                            "--repo", str(self.tmp), "--stack", "../../tmp"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_a6_retiros_sin_cita_ignora_sello_para_test_go_primer_nivel(self):
        review = (
            "# Review\n\nTodo ok sin nombrar bajas.\n\n"
            "Revisado: approved · 2026-11-22T00:00:00Z · TestLegacy · estampado por gate.py revision\n"
        )
        self.assertEqual(retiros.sin_cita(review, [("mod/pkg", "TestLegacy")]), ["mod/pkg::TestLegacy"])

    def test_a7_evals_control_por_caso_bool_inf_duplicados_y_motivo(self):
        suite = {
            "version": 1, "skill": "s", "umbral": 0.4, "corridas_por_caso": 1, "corridas_control": 1,
            "casos": [
                {"id": "E-1", "tarea": "Ejecuta flujo A", "criterios": [{"id": "C-1", "descripcion": "Cumple A", "peso": 1.0}]},
                {"id": "E-2", "tarea": "Ejecuta flujo B", "criterios": [{"id": "C-1", "descripcion": "Cumple B", "peso": 1.0}]},
            ],
        }
        payload = {
            "juez": "j",
            "corridas": [
                {"caso_id": "E-1", "corrida": 1, "criterios": [{"id": "C-1", "cumplido": True, "evidencia": "ok caso 1"}]},
                {"caso_id": "E-1", "corrida": 2, "criterios": [{"id": "C-1", "cumplido": True, "evidencia": "ok ctrl 1"}]},
                {"caso_id": "E-2", "corrida": 1, "criterios": [{"id": "C-1", "cumplido": False, "evidencia": "fail caso 2"}]},
                {"caso_id": "E-2", "corrida": 2, "criterios": [{"id": "C-1", "cumplido": False, "evidencia": "fail ctrl 2a"}]},
                {"caso_id": "E-2", "corrida": 3, "criterios": [{"id": "C-1", "cumplido": False, "evidencia": "fail ctrl 2b"}]},
                {"caso_id": "E-2", "corrida": 4, "criterios": [{"id": "C-1", "cumplido": False, "evidencia": "fail ctrl 2c"}]},
            ],
        }
        ev = evals.evaluar_ronda(suite, payload, control={("E-1", 2), ("E-2", 2), ("E-2", 3), ("E-2", 4)})
        self.assertEqual(ev["score"], 0.5)
        self.assertEqual(ev["control"]["score"], 0.5)
        self.assertEqual(ev["control"]["margen"], 0.0)
        self.assertFalse(ev["aprobado"])

        # Rechaza bool, Infinity y max_rondas_mejora invalido
        bad_suite = json.loads(json.dumps(suite))
        bad_suite["umbral"] = True
        bad_suite["corridas_por_caso"] = True
        bad_suite["max_rondas_mejora"] = "3"
        bad_suite["casos"][0]["criterios"][0]["peso"] = float("inf")
        errs = evals.validar_suite(bad_suite)
        self.assertGreaterEqual(len(errs), 4, errs)

        # Rechaza criterios duplicados y no-dict
        dup_payload = {
            "juez": "j",
            "corridas": [{
                "caso_id": "E-1", "corrida": 1,
                "criterios": [
                    {"id": "C-1", "cumplido": False, "evidencia": "primero fallo"},
                    {"id": "C-1", "cumplido": True, "evidencia": "segundo sobreescribe"},
                    "basura",
                ],
            }],
        }
        with self.assertRaises(ValueError) as ctx:
            evals.evaluar_ronda(suite, dup_payload)
        self.assertIn("duplicado", str(ctx.exception))

        # estado_eval: motivo real cuando reprueba por control, y no crashea con ronda no-dict
        sk = self.tmp / "sk" / "SKILL.md"
        sk.parent.mkdir(parents=True)
        sk.write_text("# skill\n", encoding="utf-8")
        (sk.parent / "evals.json").write_text(json.dumps(suite), encoding="utf-8")
        (sk.parent / "eval-resultados.json").write_text(json.dumps({
            "version": 1, "skill": "sk", "rondas": [{
                "ronda": 1, "score": 1.0, "umbral": 0.85, "aprobado": False,
                "skill_sha256": evals.sha256_archivo(sk),
                "suite_sha256": evals.sha256_archivo(sk.parent / "evals.json"),
                "control": {"score": 1.0, "corridas": 1, "margen": 0.0, "distingue": False},
                "fallos_obligatorios": [],
            }],
        }), encoding="utf-8")
        est = evals.estado_eval("sk", None, skill_md=sk)
        self.assertEqual(est["estado"], "fail")
        self.assertIn("control", est["motivo"].lower())

        (sk.parent / "eval-resultados.json").write_text(json.dumps({"rondas": ["roto"]}), encoding="utf-8")
        est_bad = evals.estado_eval("sk", None, skill_md=sk)
        self.assertEqual(est_bad["estado"], "invalido")

    def test_a8_verify_corre_guardrails_sin_comandos_y_close_distingue_fallos(self):
        _init_git_repo(self.tmp)
        (self.tmp / "harness" / "progress").mkdir(parents=True)
        (self.tmp / "docs").mkdir()
        backlog = {
            "project": "demo",
            "rules": {"rama_base": "develop", "require_verify_green": True, "require_spec_approved": False,
                      "require_review": False, "require_leccion": False, "require_docs_al_dia": False},
            "features": [{"id": 1, "name": "sin-cmd", "status": "in_progress", "branch": "feature/1"}],
        }
        (self.tmp / "harness" / "feature_list.json").write_text(json.dumps(backlog), encoding="utf-8")
        (self.tmp / "docs" / "spec-feature-1-sin-cmd.md").write_text(
            "# Spec\nEstado: approved\n- AC-1: sin comando de verify\n", encoding="utf-8"
        )
        (self.tmp / "bad.js").write_text("eval('x');\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "gate.py"), "verify", "--feature", "1"],
                           cwd=str(self.tmp), capture_output=True, text=True,
                           env={**os.environ, "HARNESS_SIN_CONTEXTO": "1"})
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("no-eval-dinamico", r.stdout)

    def test_a9_guardrails_base_main_hook_desde_comandos_y_glob(self):
        # _match_glob con /**/ y cero niveles intermedios
        self.assertTrue(guardrails._match_glob("src/tests/a.py", ["src/**/tests/*.py"]))
        self.assertTrue(guardrails._match_glob("src/x/y/tests/a.py", ["src/**/tests/*.py"]))

        # _base_de_subida en repo con rama main
        _init_git_repo(self.tmp, branch="main")
        _sh(["git", "checkout", "-qb", "feature/x"], self.tmp)
        (self.tmp / "a.txt").write_text("hola\n", encoding="utf-8")
        _sh(["git", "add", "."], self.tmp)
        _sh(["git", "commit", "-qm", "c2"], self.tmp)
        local_sha = _sh(["git", "rev-parse", "HEAD"], self.tmp).stdout.strip()
        base = guardrails._base_de_subida(self.tmp, local_sha, guardrails._CEROS, "origin", "develop")
        self.assertIsNotNone(base)

        # Comandos filtrados por stack/repo
        cfg = {"comandos": [{"id": "solo-go", "comando": "false", "stacks": ["golang-hexagonal"]}]}
        b, a, e = guardrails._ejecutar_comandos_guardrail(cfg, self.tmp, stack_id="angular-product", repo_name="front")
        self.assertEqual((b, a, e), ([], [], []))

        # Reinstalar hook preserva --desde y actualizar regla preserva added_at
        (self.tmp / "harness").mkdir()
        (self.tmp / "harness" / "feature_list.json").write_text(json.dumps({"project": "d", "features": []}), encoding="utf-8")
        p = comun.paths(self.tmp)
        hook_path = guardrails._ruta_hook(self.tmp)
        hook_path.parent.mkdir(parents=True, exist_ok=True)
        hook_path.write_text(guardrails._texto_hook(p, desde="2025-01-01T00:00:00Z"), encoding="utf-8")
        prev = Path.cwd()
        os.chdir(self.tmp)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                guardrails.cmd_instalar_hook(argparse.Namespace(repo=str(self.tmp), yes=True))
        finally:
            os.chdir(prev)
        self.assertIn("--desde 2025-01-01T00:00:00Z", hook_path.read_text(encoding="utf-8"))

        guardrails._agregar_regla(p, rid="mi-regla", patron="foo", mensaje="sin foo", globs=[], excluir=[], severidad="block", stacks=[])
        c1 = guardrails.cargar_config(p)
        c1["reglas"][0]["added_at"] = "2024-06-01T00:00:00Z"
        c1["reglas_desactivadas"] = {"MI-REGLA": "temporal"}
        guardrails.guardar_config(p, c1)
        guardrails._agregar_regla(p, rid="mi-regla", patron="bar", mensaje="sin bar", globs=[], excluir=[], severidad="block", stacks=[])
        c2 = guardrails.cargar_config(p)
        self.assertEqual(c2["reglas"][0]["added_at"], "2024-06-01T00:00:00Z")
        self.assertEqual(c2["reglas_desactivadas"], {})


class Ola3MediosYBajosTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="audit-m-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_m1_feature_map_reproduccion_y_placeholders(self):
        # Plana 'Reproduccion:' aceptada con evidencia real
        ok, _ = feature_map.tiene_evidencia_reproduccion(
            "Reproduccion: ejecutado `curl -i http://localhost:3000/api` devolvio HTTP 500\n"
        )
        self.assertTrue(ok)
        # No absorbe AC-1 siguiente como falso verde
        ok_leak, _ = feature_map.tiene_evidencia_reproduccion(
            "- **Reproduccion**: pendiente\n- AC-1: arreglado en src/a.ts:10\n"
        )
        self.assertFalse(ok_leak)
        # Rechaza backtick vacio/palabra suelta como `TBD` o `bug`
        ok_tbd, _ = feature_map.tiene_evidencia_reproduccion("## Reproduccion\nSe vio un `TBD` en pantalla\n")
        self.assertFalse(ok_tbd)
        # Placeholders no rechazan comparadores, genericos ni HTML
        self.assertFalse(feature_map._tiene_placeholder("assert 1 < 2 and 3 > 1"))
        self.assertFalse(feature_map._tiene_placeholder("Result<User> en <div>"))
        self.assertTrue(feature_map._tiene_placeholder("<comando-o-flujo>"))

    def test_m2_y_b3_comun_sig_fresh_comentarios_fences_bitacora_y_requiere_cero(self):
        self.assertFalse(comun.sig_fresh(self.tmp, {"size": 0, "hash": "x"}))
        spec = "<!--\n- AC-99: comentado\n-->\n- AC-1: real\n```sh\n# no cierra AC\n```\n  Comando: `pytest -q`\n"
        self.assertEqual(comun.spec_acs(spec), ["AC-1"])
        self.assertEqual(comun.ac_comandos(spec), {"AC-1": "pytest -q"})
        self.assertNotIn("AC-99", comun.spec_huella(spec)["acs"])

        impl = "## AC-1\n```bash\n# comentario dentro del bloque\necho ok\n```\nEvidencia en src/app.py:42\n"
        cub, falt = comun.cubre_acs(impl, ["AC-1"])
        self.assertEqual((cub, falt), (["AC-1"], []))

        self.assertEqual(comun.requiere_declarados({"requiere": 0}), ["#0"])

        p = comun.paths(self.tmp)
        comun.bitacora(p, "uno")
        comun.bitacora(p, "dos")
        txt = (p["progress"] / "history.md").read_text(encoding="utf-8")
        self.assertIn("uno", txt)
        self.assertIn("dos", txt)

    def test_m3_comprobacion_delegado_ruta_relativa_y_por(self):
        (self.tmp / "harness" / "progress").mkdir(parents=True)
        (self.tmp / "docs").mkdir()
        p = comun.paths(self.tmp)
        f = {"id": 1, "name": "recibo", "status": "in_progress", "modo": "delegado", "autocomprobacion": True}
        (self.tmp / "harness" / "feature_list.json").write_text(json.dumps({"project": "d", "features": [f]}), encoding="utf-8")
        (self.tmp / "docs" / "spec-feature-1-recibo.md").write_text(
            "# Spec\nEstado: approved\n- AC-1 [costura: manual]: revisar recibo\n", encoding="utf-8"
        )
        # Modo delegado sin docs/tests-1.md sigue exigiendo AC-1 manual
        fallos = comprobacion.fallos_de_cierre(p, f)
        self.assertEqual(len(fallos), 1)
        self.assertIn("AC-1", fallos[0])

        ev = self.tmp / "docs" / "captura.txt"
        ev.write_text("ok visual\n", encoding="utf-8")
        prev = Path.cwd()
        os.chdir(self.tmp)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                comprobacion.cmd_registrar(argparse.Namespace(
                    feature="1", ac="AC-1", resultado="ok", como="abri /recibo",
                    observado="se ve total", evidencia=[str(ev)], usuario=False, yes=False, por=None,
                ))
            data_guardada = comun.load_backlog(p)
            ev_path = data_guardada["features"][0]["comprobaciones"]["AC-1"]["evidencia"][0]["path"]
            self.assertEqual(ev_path, "docs/captura.txt")
            self.assertFalse(Path(ev_path).is_absolute())

            with self.assertRaises(SystemExit):
                comprobacion.cmd_registrar(argparse.Namespace(
                    feature="1", ac="AC-1", resultado="ok", como="", observado="",
                    evidencia=None, usuario=True, yes=True, por="Ana\nInyectado",
                ))
        finally:
            os.chdir(prev)

    def test_m4_hallazgo_monorepo_y_prefijo_numeral(self):
        data = {
            "features": [{"id": 1, "name": "f1", "status": "todo"}],
            "hallazgos": [
                {"id": "H-1", "feature": None, "microservicios": [], "texto": "global", "estado": "abierto"},
                {"id": "H-2", "feature": 1, "microservicios": [], "texto": "de la 1", "estado": "abierto"},
            ],
        }
        lineas = hallazgo.lineas_brief(data, data["features"][0], [])
        self.assertTrue(any("H-1" in l for l in lineas), lineas)

        (self.tmp / "harness").mkdir()
        (self.tmp / "harness" / "feature_list.json").write_text(json.dumps(data), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "hallazgo.py"), "list", "--feature", "#1"],
                           cwd=str(self.tmp), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("H-2", r.stdout)

    def test_m5_stack_dast_sin_docker_y_pom_parent_y_node_modules(self):
        sb = self.tmp / "sb"
        sb.mkdir()
        (sb / "pom.xml").write_text(
            "<project><parent><artifactId>spring-boot-starter-parent</artifactId></parent>"
            "<artifactId>mi-app</artifactId><version>0.0.1</version></project>\n",
            encoding="utf-8",
        )
        with mock.patch.object(stack, "_herramienta_disponible", return_value=True), \
                mock.patch.object(stack, "_run_cmd", return_value=(0, "ok")), \
                mock.patch.object(stack.shutil, "which", return_value=None):
            res = stack.auditar_seguridad_y_versiones(sb, "springboot-hexagonal", dast=True)
        self.assertEqual(res["estado"], stack.AUDITORIA_SIN_MEDIR)
        self.assertFalse(any("0.0.1" in w for w in res["warnings"]), res["warnings"])

        # node_modules ignorado en busqueda de extensiones
        nm = self.tmp / "solo-nm"
        (nm / "node_modules" / "pkg").mkdir(parents=True)
        (nm / "node_modules" / "pkg" / "x.rs").write_text("fn main() {}\n", encoding="utf-8")
        self.assertFalse(stack._existe_archivo_por_patron(nm, "*.rs"))

    def test_m6_worktree_drop_gate_merge_y_sync_remoto(self):
        # worktree.cmd_drop no borra el campo si falla el borrado en disco
        (self.tmp / "harness").mkdir()
        wt_dir = self.tmp / "wt-falso"
        wt_dir.mkdir()
        (self.tmp / "harness" / "feature_list.json").write_text(
            json.dumps({"project": "d", "features": [{"id": 1, "name": "f", "worktree": str(wt_dir)}]}),
            encoding="utf-8",
        )
        prev = Path.cwd()
        os.chdir(self.tmp)
        try:
            with mock.patch.object(worktree, "_eliminar_worktree_local", return_value=False):
                with self.assertRaises(SystemExit):
                    worktree.cmd_drop(argparse.Namespace(feature="1"))
        finally:
            os.chdir(prev)
        self.assertEqual(comun.load_backlog(comun.paths(self.tmp))["features"][0]["worktree"], str(wt_dir))

        # gate.git_merge restaura rama previa si el merge falla
        repo = self.tmp / "repo-merge"
        repo.mkdir()
        _init_git_repo(repo, branch="develop")
        _sh(["git", "checkout", "-qb", "feature/1"], repo)
        (repo / "README.md").write_text("cambio feature\n", encoding="utf-8")
        _sh(["git", "add", "."], repo)
        _sh(["git", "commit", "-qm", "feat"], repo)
        _sh(["git", "checkout", "-q", "develop"], repo)
        (repo / "README.md").write_text("cambio develop\n", encoding="utf-8")
        _sh(["git", "add", "."], repo)
        _sh(["git", "commit", "-qm", "dev"], repo)
        _sh(["git", "checkout", "-qb", "otra-rama"], repo)
        with self.assertRaises(SystemExit):
            gate.git_merge(comun.paths(repo), {"id": 1, "branch": "feature/1"}, "develop")
        self.assertEqual(_sh(["git", "rev-parse", "--abbrev-ref", "HEAD"], repo).stdout.strip(), "otra-rama")

        # sync_remoto._avanzar_base_local retorna True si ya esta en new_sha limpio
        sha = _sh(["git", "rev-parse", "develop"], repo).stdout.strip()
        _sh(["git", "checkout", "-q", "develop"], repo)
        self.assertTrue(sync_remoto._avanzar_base_local(repo, "develop", sha, sha, "README.md"))

    def test_m7_env_false_no_apaga_y_symlink_roto_en_docs(self):
        for val in ("False", "no", "NO", "off", "0", ""):
            with mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": val, "HARNESS_SIN_CBM": val, "HARNESS_SIN_HUB": val}):
                self.assertFalse(contexto._desactivado())
                self.assertFalse(contexto._cbm_desactivado())
                self.assertFalse(hub.hub_desactivado())

        (self.tmp / "docs").mkdir()
        (self.tmp / "docs" / "roto.md").symlink_to(self.tmp / "no-existe.md")
        p = comun.paths(self.tmp)
        rels = contexto._relacionados(p, {"features": []}, {"id": 1, "name": "x"}, [], 5)
        self.assertEqual(rels, [])

    def test_b1_b2_b3_hub_windows_init_producto_y_hook_symlink(self):
        # B-1: escape LIKE y cierre de conexion en error SQL
        self.assertEqual(hub._escape_like(r"a%b_c\d"), r"a\%b\_c\\d")
        cerrada = {"ok": False}
        class _CurErr:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def execute(self, *a): raise RuntimeError("sql boom")
        class _ConnErr:
            def cursor(self): return _CurErr()
            def close(self): cerrada["ok"] = True
        with mock.patch.object(hub, "conectar", return_value=_ConnErr()):
            with self.assertRaises(RuntimeError):
                hub.cmd_consultar(argparse.Namespace(artefacto="x%y"))
        self.assertTrue(cerrada["ok"])

        # B-2: snippets_mcp valido con backslashes Windows
        with mock.patch.object(cbm_proyecto.sys, "executable", r"C:\Program Files\Python312\python.exe"):
            txt = cbm_proyecto.snippets_mcp(Path(r"C:\Users\dev\scripts\cbm_proyecto.py"))
        self.assertIn(r'"C:\\Program Files\\Python312\\python.exe"', txt)

        # B-2: _desde_launcher con espacios entre comillas
        sp_dir = self.tmp / "Program Files" / "Py"
        sp_dir.mkdir(parents=True)
        py_sp = sp_dir / "python3"
        py_sp.write_text("", encoding="utf-8")
        launcher = self.tmp / "hermes"
        launcher.write_text(f'#!/bin/sh\nexec "{py_sp}" "$@"\n', encoding="utf-8")
        with mock.patch.object(entorno.shutil, "which", return_value=str(launcher)):
            self.assertEqual(entorno._desde_launcher(), py_sp)

        # B-2: cbm_procesos con ruta con espacios
        self.assertEqual(cbm_procesos._args_si_es_cbm("/Users/my user/bin/codebase-memory-mcp daemon"), ["daemon"])
        self.assertIsNone(cbm_procesos._args_si_es_cbm(f"{sys.executable} /tmp/codebase-memory-mcp"))

        # B-3: init.py no sobreescribe atlassian.json
        proj = self.tmp / "proj-init"
        proj.mkdir()
        (proj / "harness").mkdir()
        (proj / "harness" / "atlassian.json").write_text('{"site":"original.atlassian.net"}\n', encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "init.py"), "--project", "p", "--local",
                            "--atlassian-site", "nuevo.atlassian.net"],
                           cwd=str(proj), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads((proj / "harness" / "atlassian.json").read_text(encoding="utf-8"))["site"],
                         "original.atlassian.net")

        # B-3: producto.validar ignora comentario inicial y producto.componer no suma lineas vacias
        doc_con_com = "<!-- guia -->\n# PRD - demo\n\nEstado: draft\nAlcance: todo\n"
        probs = producto.validar(doc_con_com, "prd")
        self.assertFalse(any("titulo" in x for x in probs), probs)
        self.assertFalse(any("Estado:" in x for x in probs), probs)

        from bloques import END, START
        dest = self.tmp / "PRD.md"
        dest.write_bytes(b"# PRD\n\n" + START + b"\nauto\n" + END + b"\n")
        c1 = producto.componer(dest, "# PRD\n\n")
        dest.write_bytes(c1)
        c2 = producto.componer(dest, "# PRD\n\n\n")
        self.assertEqual(c1, c2)

        # B-3: instalar-hook no sobreescribe symlink roto ajeno
        repo_sym = self.tmp / "repo-sym"
        repo_sym.mkdir()
        _init_git_repo(repo_sym)
        (repo_sym / "harness").mkdir()
        (repo_sym / "harness" / "feature_list.json").write_text(json.dumps({"project": "d", "features": []}), encoding="utf-8")
        hp = guardrails._ruta_hook(repo_sym)
        hp.parent.mkdir(parents=True, exist_ok=True)
        hp.symlink_to(self.tmp / "no-existe-hook")
        prev = Path.cwd()
        os.chdir(repo_sym)
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                guardrails.cmd_instalar_hook(argparse.Namespace(repo=str(repo_sym), yes=True))
        finally:
            os.chdir(prev)
        self.assertTrue(hp.is_symlink())
        self.assertIn("pre-push propio", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
