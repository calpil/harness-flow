"""Los stacks Go Serverless: `fn-golang`, `golang-serverless-core` y `architecture-serverless`.

Cubre:
1. Detección y familia Go (`supersedes`): `fn-golang` y `golang-serverless-core`
   desplazan a `golang-hexagonal`; un servicio Go con `cmd/server/main.go` queda
   en `golang-hexagonal`; un workspace polyrepo con `services/pkg-*-core` y
   `services/*fn-*` es `architecture-serverless`; un repo solo Terraform queda
   en `generico`.
2. Descubrimiento polyrepo (`detectar_todos_los_destinos`) con `harness/grafos.json`.
3. Verificadores `check-architecture.py` (positivos, negativos, adopción progresiva,
   errores de pureza/aislamiento/SQL/firestore.rules/`time.Sleep`).
4. Auditoría multi-módulo (`module_globs`) y versiones mínimas Go en `stack.py`.
5. Planes de refactorización, scaffolding y guardrails deterministas serverless.
6. Verificación contra las plantillas locales reales si están configuradas en
   `~/.harness-flow/plantillas.json` (se saltan si no existen en la máquina).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import arquitectura  # noqa: E402
import guardrails  # noqa: E402
import stack  # noqa: E402
from plantillas_locales import plantilla  # noqa: E402

FN = "fn-golang"
CORE = "golang-serverless-core"
SERVERLESS = "architecture-serverless"
GO_HEX = "golang-hexagonal"

DE_INSTALACION = (
    "Copias desactualizadas",
    "Copias que faltan en algun host",
    "Falta .graphifyignore",
    "Copias editadas por el proyecto sin declarar",
)


def escribir(ruta: Path, texto: str = "") -> Path:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def verificador(stack_id: str):
    ruta = stack.STACKS_DIR / stack_id / "scripts" / "check-architecture.py"
    spec = importlib.util.spec_from_file_location("check_" + stack_id.replace("-", "_"), str(ruta))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def repo_fn_valido(repo: Path) -> Path:
    escribir(
        repo / "go.mod",
        "module example.com/fn-pagos\n\ngo 1.27\n\n"
        "require github.com/GoogleCloudPlatform/functions-framework-go v1.9.3\n",
    )
    escribir(
        repo / "function.go",
        'package function\n\nimport "net/http"\n\n'
        'func init() { functions.HTTP("PagosAPI", PagosAPI) }\n'
        "func PagosAPI(w http.ResponseWriter, r *http.Request) {}\n",
    )
    escribir(repo / "internal" / "domain" / "pago.go", "package domain\n\ntype Pago struct{ ID string }\n")
    escribir(
        repo / "internal" / "application" / "service.go",
        'package application\n\nimport "example.com/fn-pagos/internal/domain"\n\ntype Service struct{}\n'
        "func (Service) Ok() domain.Pago { return domain.Pago{} }\n",
    )
    escribir(repo / "internal" / "adapter" / "in" / "http" / "router.go", "package httpadapter\n")
    escribir(repo / "internal" / "adapter" / "out" / "persistence" / "memory.go", "package persistence\n")
    escribir(repo / "cloudbuild.yaml", "steps: []\n")
    return repo


def repo_core_valido(repo: Path) -> Path:
    escribir(
        repo / "go.mod",
        "module example.com/pkg-app-core\n\ngo 1.27\n\n"
        "require (\n\tcloud.google.com/go/firestore v1.18.0\n\tfirebase.google.com/go/v4 v4.15.2\n)\n",
    )
    escribir(repo / "contracts" / "events.go", "package contracts\n\ntype Event struct{ ID string }\n")
    escribir(repo / "platform" / "auth.go", "package platform\n")
    escribir(repo / "adapters" / "inmemory" / "store.go", "package inmemory\n")
    escribir(
        repo / "firestore.rules",
        "rules_version = '2';\nservice cloud.firestore {\n  match /databases/{database}/documents {\n"
        "    match /{document=**} { allow read, write: if false; }\n  }\n}\n",
    )
    escribir(repo / "firestore.indexes.json", '{"indexes":[]}\n')
    return repo


def repo_workspace_serverless(repo: Path) -> Path:
    repo_core_valido(repo / "services" / "pkg-app-core")
    repo_fn_valido(repo / "services" / "fn-pagos-api")
    escribir(repo / "infra" / "modules" / "cloud-run-function" / "main.tf", "terraform {}\n")
    escribir(repo / "infra" / "stacks" / "workload" / "functions.tf", 'module "fn" {}\n')
    escribir(repo / "infra" / "stacks" / "shared-edge" / "loadbalancer.tf", "resource \"null\" \"x\" {}\n")
    escribir(repo / "frontend" / "firebase.json", '{"hosting":[]}\n')
    escribir(repo / "frontend" / "scripts" / "guardia-deploy.mjs", "export const ok = true;\n")
    return repo


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def detectado(self, repo: Path) -> str:
        return stack.detectar_stack_directorio(repo)["stack"]


class DeteccionFamiliaGoServerlessTests(Base):
    def test_una_cloud_run_function_go_desplaza_a_golang_hexagonal(self):
        res = stack.detectar_stack_directorio(repo_fn_valido(self.tmp / "fn-pagos"))
        self.assertEqual(FN, res["stack"])
        self.assertGreaterEqual(res["confidence"], 80)
        self.assertNotIn(GO_HEX, [c["stack"] for c in res["candidates"]])

    def test_el_nucleo_compartido_core_desplaza_a_golang_hexagonal(self):
        res = stack.detectar_stack_directorio(repo_core_valido(self.tmp / "pkg-app-core"))
        self.assertEqual(CORE, res["stack"])
        self.assertGreaterEqual(res["confidence"], 80)
        self.assertNotIn(GO_HEX, [c["stack"] for c in res["candidates"]])

    def test_un_workspace_serverless_es_architecture_serverless(self):
        res = stack.detectar_stack_directorio(repo_workspace_serverless(self.tmp / "app-serverless"))
        self.assertEqual(SERVERLESS, res["stack"])
        self.assertGreaterEqual(res["confidence"], 80)

    def test_un_servicio_go_hexagonal_clasico_sigue_siendo_golang_hexagonal(self):
        repo = self.tmp / "ms-ordenes"
        escribir(repo / "go.mod", "module example.com/ms-ordenes\n\ngo 1.24\n")
        escribir(repo / "cmd" / "server" / "main.go", "package main\nfunc main() {}\n")
        escribir(repo / "internal" / "ordenes" / "domain" / "orden.go", "package domain\n")
        self.assertEqual(GO_HEX, self.detectado(repo))

    def test_un_repo_solo_terraform_sigue_siendo_generico(self):
        repo = self.tmp / "infra"
        escribir(repo / "modules" / "cloud-run-function" / "main.tf", "terraform {}\n")
        escribir(repo / "stacks" / "workload" / "functions.tf", "terraform {}\n")
        self.assertEqual("generico", self.detectado(repo))

    def test_familia_go_agrupa_hexagonal_fn_y_core(self):
        self.assertEqual({GO_HEX, FN, CORE}, stack.familia_de(FN))
        self.assertEqual({GO_HEX, FN, CORE}, stack.familia_de(CORE))

    def test_polyrepo_con_grafos_detecta_workspace_core_y_funcion(self):
        ws = repo_workspace_serverless(self.tmp / "mi-producto-serverless")
        core = ws / "services" / "pkg-app-core"
        fn = ws / "services" / "fn-pagos-api"
        escribir(
            ws / "harness" / "grafos.json",
            json.dumps({
                "raices": [
                    {"nombre": "core", "path": str(core)},
                    {"nombre": "fn-pagos", "path": str(fn)},
                ]
            }),
        )
        destinos = {Path(d["path"]).resolve(): d["stack"] for d in stack.detectar_todos_los_destinos(ws)}
        self.assertEqual(SERVERLESS, destinos[ws.resolve()])
        self.assertEqual(CORE, destinos[core.resolve()])
        self.assertEqual(FN, destinos[fn.resolve()])


class VerificadorFnGolangTests(Base):
    def setUp(self):
        super().setUp()
        self.mod = verificador(FN)

    def test_funcion_conforme_pasa_sin_infracciones(self):
        repo = repo_fn_valido(self.tmp / "fn-ok")
        errors, _ = self.mod.check_fn_golang_architecture(repo)
        self.assertEqual([], errors)

    def test_sin_function_go_es_infraccion(self):
        repo = repo_fn_valido(self.tmp / "fn-sin-root")
        (repo / "function.go").unlink()
        errors, _ = self.mod.check_fn_golang_architecture(repo)
        self.assertTrue(any("function.go" in e for e in errors), errors)

    def test_function_go_sin_registro_gen2_es_infraccion(self):
        repo = repo_fn_valido(self.tmp / "fn-sin-reg")
        escribir(repo / "function.go", "package function\nfunc Hola() {}\n")
        errors, _ = self.mod.check_fn_golang_architecture(repo)
        self.assertTrue(any("functions.HTTP" in e for e in errors), errors)

    def test_domain_impuro_o_acoplado_al_core_platform_es_infraccion(self):
        repo = repo_fn_valido(self.tmp / "fn-dom")
        escribir(
            repo / "internal" / "domain" / "pago.go",
            'package domain\nimport (\n\t"net/http"\n\t"example.com/pkg-app-core.git/platform"\n'
            '\t"example.com/fn-pagos/internal/application"\n)\n',
        )
        errors, _ = self.mod.check_fn_golang_architecture(repo)
        self.assertTrue(any("net/http" in e for e in errors), errors)
        self.assertTrue(any("platform/adapters" in e for e in errors), errors)
        self.assertTrue(any("domain no puede importar application" in e for e in errors), errors)

    def test_application_con_adapter_o_firestore_es_infraccion(self):
        repo = repo_fn_valido(self.tmp / "fn-app")
        escribir(
            repo / "internal" / "application" / "service.go",
            'package application\nimport (\n\t"cloud.google.com/go/firestore"\n'
            '\t"example.com/fn-pagos/internal/adapter/out/persistence"\n)\n',
        )
        errors, _ = self.mod.check_fn_golang_architecture(repo)
        self.assertTrue(any("firestore" in e for e in errors), errors)
        self.assertTrue(any("application no puede importar adapter" in e for e in errors), errors)

    def test_driver_sql_en_produccion_y_sleep_en_tests_son_infraccion(self):
        repo = repo_fn_valido(self.tmp / "fn-sql")
        escribir(
            repo / "internal" / "adapter" / "out" / "persistence" / "sql.go",
            'package persistence\nimport _ "github.com/jackc/pgx/v5"\n',
        )
        escribir(
            repo / "function_test.go",
            'package function\nimport ("testing"; "time")\nfunc TestX(t *testing.T) { time.Sleep(time.Millisecond) }\n',
        )
        errors, _ = self.mod.check_fn_golang_architecture(repo)
        self.assertTrue(any("driver SQL/ORM" in e for e in errors), errors)
        self.assertTrue(any("time.Sleep" in e for e in errors), errors)

    def test_adopcion_progresiva_sin_internal_avisa_que_no_midio(self):
        repo = self.tmp / "fn-progresivo"
        escribir(repo / "go.mod", "module example.com/fn\n\ngo 1.27\n")
        escribir(repo / "function.go", 'package function\nfunc init() { functions.HTTP("X", X) }\n')
        errors, warnings = self.mod.check_fn_golang_architecture(repo)
        self.assertEqual([], errors)
        self.assertTrue(any("NO se midieron" in w for w in warnings), warnings)


class VerificadorCoreYWorkspaceTests(Base):
    def test_core_conforme_pasa_y_detecta_monolito_sql_y_firestore_abierto(self):
        mod = verificador(CORE)
        repo = repo_core_valido(self.tmp / "pkg-ok")
        errors, _ = mod.check_serverless_core_architecture(repo)
        self.assertEqual([], errors)

        bad = repo_core_valido(self.tmp / "pkg-bad")
        escribir(bad / "function.go", "package core\n")
        escribir(bad / "internal" / "domain" / "negocio.go", "package domain\n")
        escribir(bad / "contracts" / "bad.go", 'package contracts\nimport "example.com/pkg-app-core/platform"\n')
        escribir(bad / "adapters" / "db.go", 'package adapters\nimport "database/sql"\n')
        escribir(bad / "firestore.rules", "rules_version = '2';\nallow write: if true;\n")
        errors, _ = mod.check_serverless_core_architecture(bad)
        self.assertTrue(any("function.go prohibido" in e for e in errors), errors)
        self.assertTrue(any("internal/domain/ prohibido" in e for e in errors), errors)
        self.assertTrue(any("contracts no puede importar platform" in e for e in errors), errors)
        self.assertTrue(any("driver SQL/ORM" in e for e in errors), errors)
        self.assertTrue(any("escritura cliente abierta" in e for e in errors), errors)

    def test_workspace_serverless_conforme_pasa_y_detecta_violaciones(self):
        mod = verificador(SERVERLESS)
        ws = repo_workspace_serverless(self.tmp / "ws-ok")
        errors, _, core_name, fn_count = mod.check_serverless_architecture(ws)
        self.assertEqual([], errors)
        self.assertEqual("pkg-app-core", core_name)
        self.assertEqual(1, fn_count)

        escribir(
            ws / "services" / "fn-pagos-api" / "internal" / "domain" / "bad.go",
            'package domain\nimport "net/http"\n',
        )
        escribir(ws / "services" / "pkg-app-core" / "firestore.rules", "allow read, write: if true;\n")
        errors, _, _, _ = mod.check_serverless_architecture(ws)
        self.assertTrue(any("net/http" in e for e in errors), errors)
        self.assertTrue(any("escritura cliente abierta" in e for e in errors), errors)


class AuditoriaScaffoldingYGuardrailsServerlessTests(Base):
    def test_auditar_workspace_serverless_ejecuta_escaner_por_modulo(self):
        ws = repo_workspace_serverless(self.tmp / "ws-audit")
        with mock.patch.object(stack, "_herramienta_disponible", return_value=True), \
                mock.patch.object(stack, "_run_cmd", return_value=(0, "No vulnerabilities found.\n")) as run_mock:
            res = stack.auditar_seguridad_y_versiones(ws, SERVERLESS)
        self.assertEqual(stack.AUDITORIA_LIMPIA, res["estado"])
        self.assertEqual([], res["findings"])
        self.assertEqual(2, run_mock.call_count)

    def test_scaffolding_y_plan_refactor_en_stacks_serverless(self):
        fn_repo = self.tmp / "fn-vacio"
        escribir(fn_repo / "go.mod", "module example.com/fn-vacio\n\ngo 1.27\n")
        creados_fn = stack.ejecutar_scaffolding(fn_repo, FN)
        self.assertIn("function.go", creados_fn)
        self.assertTrue((fn_repo / "internal" / "domain").is_dir())
        self.assertTrue((fn_repo / "internal" / "application").is_dir())

        core_repo = self.tmp / "core-vacio"
        escribir(core_repo / "go.mod", "module example.com/pkg-vacio-core\n\ngo 1.27\n")
        creados_core = stack.ejecutar_scaffolding(core_repo, CORE)
        self.assertIn("firestore.rules", creados_core)
        self.assertTrue((core_repo / "contracts").is_dir())

        ws_repo = self.tmp / "ws-vacio"
        ws_repo.mkdir()
        creados_ws = stack.ejecutar_scaffolding(ws_repo, SERVERLESS)
        self.assertTrue(any("infra/stacks/workload" in c for c in creados_ws), creados_ws)

    def test_guardrails_bloquean_sql_sleep_y_firestore_abierto(self):
        cfg = guardrails.config_default("estandar")
        diff_fn = (
            "diff --git a/internal/adapter/out/persistence/db.go b/internal/adapter/out/persistence/db.go\n"
            "+++ b/internal/adapter/out/persistence/db.go\n"
            "@@ -1,0 +1,2 @@\n"
            "+package persistence\n"
            '+import "database/sql"\n'
            "diff --git a/function_test.go b/function_test.go\n"
            "+++ b/function_test.go\n"
            "@@ -1,0 +1,2 @@\n"
            "+package function\n"
            "+func f() { time.Sleep(1) }\n"
        )
        res_fn = guardrails.escanear_diff_guardrails(diff_fn, cfg, stack_id=FN, con_secretos=False)
        ids_fn = {v["id"] for v in res_fn["bloqueos"]}
        self.assertIn("serverless-no-sql-drivers", ids_fn)
        self.assertIn("go-no-sleep-en-tests", ids_fn)

        diff_fs = (
            "diff --git a/firestore.rules b/firestore.rules\n"
            "+++ b/firestore.rules\n"
            "@@ -1,0 +1,1 @@\n"
            "+    allow write: if true;\n"
        )
        res_fs = guardrails.escanear_diff_guardrails(diff_fs, cfg, stack_id=CORE, con_secretos=False)
        self.assertTrue(any(v["id"] == "firestore-no-client-write-open" for v in res_fs["bloqueos"]), res_fs)


class PlantillasRealesServerlessTests(unittest.TestCase):
    def test_plantillas_reales_detectan_cumplen_y_tienen_cero_heredados(self):
        for sid in (FN, CORE, SERVERLESS):
            repo = plantilla(sid)
            if not repo.is_dir():
                continue
            with self.subTest(stack=sid):
                det = stack.detectar_stack_directorio(repo)
                self.assertEqual(sid, det["stack"])
                self.assertGreaterEqual(det["confidence"], 80)

                diag = stack.verificar_cumplimiento(repo, sid)
                self.assertTrue(diag["architecture_ok"], diag["architecture_errors"])
                self.assertEqual([], diag["architecture_errors"])
                if sid != CORE:
                    self.assertTrue(diag["rules_ok"], diag["missing_rules"])
                    self.assertTrue(diag["skills_ok"], diag["missing_skills"])
                    self.assertEqual(
                        [],
                        [f for f in diag["findings"] if not f.startswith(DE_INSTALACION)],
                        diag["findings"],
                    )

                lay = arquitectura.layout_de(sid)
                rutas = arquitectura.rutas_en_disco(repo)
                self.assertEqual({}, arquitectura.heredados_por_unidad(lay, rutas))


class RevisionStacksServerlessTests(Base):
    """Hallazgos de la revision del 2026-12-19: verdes sin medir y clones polyrepo en silencio."""

    def test_workspace_mide_todos_los_nucleos(self):
        mod = verificador(SERVERLESS)
        ws = repo_workspace_serverless(self.tmp / "ws-dos-cores")
        segundo = repo_core_valido(ws / "services" / "pkg-zeta-core")
        escribir(segundo / "contracts" / "bad.go", 'package contracts\nimport "net/http"\n')
        escribir(segundo / "firestore.rules", "allow read, write: if true;\n")
        errors, _, core_name, _ = mod.check_serverless_architecture(ws)
        self.assertIn("pkg-zeta-core", core_name)
        self.assertTrue(any("pkg-zeta-core/contracts/bad.go" in e for e in errors), errors)
        self.assertTrue(any("pkg-zeta-core/firestore.rules" in e for e in errors), errors)

    def test_workspace_mide_funciones_con_prefijo_de_varios_segmentos(self):
        mod = verificador(SERVERLESS)
        ws = repo_workspace_serverless(self.tmp / "ws-prefijo")
        fn = repo_fn_valido(ws / "services" / "acme-billing-fn-facturas")
        escribir(fn / "internal" / "domain" / "bad.go", 'package domain\nimport "net/http"\n')
        errors, _, _, fn_count = mod.check_serverless_architecture(ws)
        self.assertEqual(2, fn_count)
        self.assertTrue(any("acme-billing-fn-facturas/internal/domain/bad.go" in e for e in errors), errors)

    def test_clones_de_services_se_listan_sin_declarar_y_el_monorepo_no(self):
        ws = repo_workspace_serverless(self.tmp / "ws-polyrepo")
        mono = repo_workspace_serverless(self.tmp / "ws-monorepo")
        for repo in (ws / "services" / "pkg-app-core", ws / "services" / "fn-pagos-api", ws, mono):
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
        hallados = {Path(d["path"]).name: d["stack"] for d in stack.repos_sin_declarar(ws)}
        self.assertEqual(CORE, hallados.get("pkg-app-core"), hallados)
        self.assertEqual(FN, hallados.get("fn-pagos-api"), hallados)
        nombres_mono = {Path(d["path"]).name for d in stack.repos_sin_declarar(mono)}
        self.assertFalse({"pkg-app-core", "fn-pagos-api"} & nombres_mono, nombres_mono)

    def test_scaffold_de_cada_stack_serverless_pasa_su_propio_verificador(self):
        for sid in (FN, CORE, SERVERLESS):
            with self.subTest(stack=sid):
                repo = self.tmp / f"scaffold-{sid}"
                repo.mkdir()
                stack.ejecutar_scaffolding(repo, sid)
                r = subprocess.run([sys.executable, str(stack.STACKS_DIR / sid / "scripts" / "check-architecture.py"),
                                    "--repo", str(repo)], capture_output=True, text=True)
                self.assertEqual(0, r.returncode, r.stdout + r.stderr)
                self.assertEqual(sid, self.detectado(repo))
        self.assertTrue((self.tmp / f"scaffold-{FN}" / "go.mod").is_file())


if __name__ == "__main__":
    unittest.main()
