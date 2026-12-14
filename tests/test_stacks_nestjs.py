"""Los stacks NestJS especializados: `nestjs-bff` (BFF hexagonal) y `nestjs-layered` (API en capas).

Cubre:
1. Detección y familia NestJS (`supersedes`): `nestjs-bff` y `nestjs-layered`
   desplazan a `nestjs-hexagonal`; un repo hexagonal clásico o mixto queda en
   `nestjs-hexagonal`.
2. Verificadores `check-architecture.py` (positivos y negativos) para `nestjs-bff`
   y `nestjs-layered`.
3. Auditoría de versión mínima NestJS, scaffolding y guardrail `synchronize: true`.
4. Verificación contra las plantillas locales reales si están configuradas en
   `~/.harness-flow/plantillas.json`.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import arquitectura  # noqa: E402
import guardrails  # noqa: E402
import stack  # noqa: E402
from plantillas_locales import plantilla  # noqa: E402

BFF = "nestjs-bff"
LAYERED = "nestjs-layered"
HEX = "nestjs-hexagonal"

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


def repo_bff_valido(repo: Path) -> Path:
    escribir(repo / "nest-cli.json", "{}\n")
    escribir(
        repo / "package.json",
        json.dumps({"dependencies": {"@nestjs/core": "^12.2.0", "@nestjs/common": "^12.2.0", "redis": "^6.3.0"}}),
    )
    escribir(repo / "src" / "main.ts", "export function bootstrap() {}\n")
    escribir(repo / "src" / "app.module.ts", "export class AppModule {}\n")
    escribir(repo / "src" / "bootstrap" / "cors.ts", "export const cors = {};\n")
    escribir(repo / "src" / "bff-proxy" / "domain" / "service.ts", "export interface DownstreamService { key: string; }\n")
    escribir(
        repo / "src" / "bff-proxy" / "application" / "ports" / "in" / "proxy.use-case.ts",
        'import type { DownstreamService } from "../../../domain/service";\nexport interface ProxyUseCase { run(s: DownstreamService): void; }\n',
    )
    escribir(
        repo / "src" / "bff-proxy" / "application" / "ports" / "out" / "http.port.ts",
        "export interface DownstreamHttpPort { send(): Promise<void>; }\n",
    )
    escribir(
        repo / "src" / "bff-proxy" / "application" / "services" / "proxy.service.ts",
        'import type { DownstreamHttpPort } from "../ports/out/http.port";\nexport class ProxyService { constructor(public p: DownstreamHttpPort) {} }\n',
    )
    escribir(
        repo / "src" / "bff-proxy" / "adapter" / "in" / "http" / "bff.controller.ts",
        'import type { ProxyUseCase } from "../../../application/ports/in/proxy.use-case";\nexport class BffController { constructor(public uc: ProxyUseCase) {} }\n',
    )
    escribir(
        repo / "src" / "bff-proxy" / "adapter" / "out" / "service-registry" / "memory.store.ts",
        "export class InMemoryRegistryStore {}\n",
    )
    return repo


def repo_layered_valido(repo: Path) -> Path:
    escribir(repo / "nest-cli.json", "{}\n")
    escribir(
        repo / "package.json",
        json.dumps({
            "dependencies": {
                "@nestjs/core": "^11.0.0",
                "@nestjs/common": "^11.0.0",
                "@nestjs/typeorm": "^11.0.0",
                "typeorm": "^0.3.20",
            }
        }),
    )
    escribir(repo / "src" / "main.ts", "export function bootstrap() {}\n")
    escribir(repo / "src" / "app.module.ts", "export class AppModule {}\n")
    escribir(
        repo / "src" / "platform" / "database" / "database.config.ts",
        "export const dbConfig = { synchronize: false };\n",
    )
    escribir(
        repo / "src" / "platform" / "database" / "data-source.ts",
        'import { WorkItemEntity } from "../../work-items/work-item.entity";\nexport const entities = [WorkItemEntity];\n',
    )
    escribir(repo / "src" / "platform" / "database" / "migrations" / "index.ts", "export const migrations = [];\n")
    escribir(repo / "src" / "work-items" / "work-item.entity.ts", 'import { Entity } from "typeorm";\n@Entity()\nexport class WorkItemEntity {}\n')
    escribir(
        repo / "src" / "work-items" / "work-item.service.ts",
        'import { InjectRepository } from "@nestjs/typeorm";\nimport { WorkItemEntity } from "./work-item.entity";\nexport class WorkItemService {}\n',
    )
    escribir(
        repo / "src" / "work-items" / "work-item.controller.ts",
        'import { Controller } from "@nestjs/common";\nimport { WorkItemService } from "./work-item.service";\n@Controller()\nexport class WorkItemController {}\n',
    )
    return repo


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def detectado(self, repo: Path) -> str:
        return stack.detectar_stack_directorio(repo)["stack"]


class DeteccionFamiliaNestTests(Base):
    def test_un_bff_desplaza_a_nestjs_hexagonal(self):
        res = stack.detectar_stack_directorio(repo_bff_valido(self.tmp / "bff"))
        self.assertEqual(BFF, res["stack"])
        self.assertGreaterEqual(res["confidence"], 80)
        self.assertNotIn(HEX, [c["stack"] for c in res["candidates"]])

    def test_una_api_en_capas_desplaza_a_nestjs_hexagonal(self):
        res = stack.detectar_stack_directorio(repo_layered_valido(self.tmp / "layered"))
        self.assertEqual(LAYERED, res["stack"])
        self.assertGreaterEqual(res["confidence"], 80)
        self.assertNotIn(HEX, [c["stack"] for c in res["candidates"]])

    def test_un_servicio_hexagonal_sigue_siendo_nestjs_hexagonal(self):
        repo = self.tmp / "hex"
        escribir(repo / "nest-cli.json", "{}\n")
        escribir(repo / "package.json", json.dumps({"dependencies": {"@nestjs/core": "^12.0.0", "@prisma/client": "^6.0.0"}}))
        escribir(repo / "prisma" / "schema.prisma", "datasource db {}\n")
        escribir(repo / "src" / "work-items" / "domain" / "work-item.ts", "export class WorkItem {}\n")
        self.assertEqual(HEX, self.detectado(repo))

    def test_un_servicio_mixto_hexagonal_y_plano_queda_en_hexagonal(self):
        repo = repo_layered_valido(self.tmp / "mixto")
        escribir(repo / "src" / "work-items" / "domain" / "x.ts", "export class X {}\n")
        self.assertEqual(HEX, self.detectado(repo))

    def test_familia_nestjs_agrupa_los_tres_stacks(self):
        self.assertEqual({HEX, BFF, LAYERED}, stack.familia_de(BFF))
        self.assertEqual({HEX, BFF, LAYERED}, stack.familia_de(LAYERED))


class VerificadorNestBffTests(Base):
    def setUp(self):
        super().setUp()
        self.mod = verificador(BFF)

    def test_bff_conforme_pasa_sin_infracciones(self):
        repo = repo_bff_valido(self.tmp / "bff-ok")
        errors, warnings = self.mod.check_nestjs_bff_architecture(repo)
        self.assertEqual([], errors)
        self.assertEqual([], warnings)

    def test_domain_y_application_impuros_y_bypass_adapter_in_fallan(self):
        repo = repo_bff_valido(self.tmp / "bff-bad")
        escribir(repo / "src" / "bff-proxy" / "domain" / "bad.ts", 'import { Injectable } from "@nestjs/common";\n')
        escribir(
            repo / "src" / "bff-proxy" / "application" / "services" / "bad.service.ts",
            'import { InMemoryRegistryStore } from "../../adapter/out/service-registry/memory.store";\n',
        )
        escribir(
            repo / "src" / "bff-proxy" / "adapter" / "in" / "http" / "bad.controller.ts",
            'import { InMemoryRegistryStore } from "../../out/service-registry/memory.store";\n'
            'import type { DownstreamHttpPort } from "../../../application/ports/out/http.port";\n',
        )
        escribir(
            repo / "src" / "bff-proxy" / "adapter" / "out" / "http" / "bad.adapter.ts",
            'import { ApiProperty } from "@nestjs/swagger";\n',
        )
        escribir(
            repo / "src" / "feature-flags" / "feature-flags.module.ts",
            'import { InMemoryRegistryStore } from "../bff-proxy/adapter/out/service-registry/memory.store";\n',
        )
        errors, _ = self.mod.check_nestjs_bff_architecture(repo)
        self.assertTrue(any("domain no debe importar" in e for e in errors), errors)
        self.assertTrue(any("application no debe importar adaptadores" in e for e in errors), errors)
        self.assertTrue(any("adapter/in no debe llamar directamente a adapter/out" in e for e in errors), errors)
        self.assertTrue(any("adapter/in no debe depender de puertos de salida" in e for e in errors), errors)
        self.assertTrue(any("adapter/out no debe importar '@nestjs/swagger'" in e for e in errors), errors)
        self.assertTrue(any("adapter interno de 'bff-proxy'" in e for e in errors), errors)

    def test_sleep_en_unit_test_falla_pero_mock_http_timeout_se_permite(self):
        repo = repo_bff_valido(self.tmp / "bff-tests")
        escribir(repo / "test" / "unit.spec.ts", "test('x', async () => { await new Promise(r => setTimeout(r, 50)); });\n")
        errors, _ = self.mod.check_nestjs_bff_architecture(repo)
        self.assertTrue(any("sleep/setTimeout" in e for e in errors), errors)

        (repo / "test" / "unit.spec.ts").unlink()
        escribir(
            repo / "test" / "proxy-timeout.spec.ts",
            "const s = createServer((req, res) => { if (req.url === '/slow') setTimeout(() => res.end(), 100); });\n"
            "// timeout integration test\n",
        )
        errors2, _ = self.mod.check_nestjs_bff_architecture(repo)
        self.assertEqual([], errors2)


class VerificadorNestLayeredTests(Base):
    def setUp(self):
        super().setUp()
        self.mod = verificador(LAYERED)

    def test_api_layered_conforme_pasa_sin_infracciones(self):
        repo = repo_layered_valido(self.tmp / "lay-ok")
        errors, warnings = self.mod.check_nestjs_layered_architecture(repo)
        self.assertEqual([], errors)
        self.assertEqual([], warnings)

    def test_capas_rotas_carpetas_tecnicas_y_synchronize_true_fallan(self):
        repo = repo_layered_valido(self.tmp / "lay-bad")
        escribir(repo / "src" / "controllers" / "extra.controller.ts", "export class ExtraController {}\n")
        escribir(
            repo / "src" / "work-items" / "work-item.controller.ts",
            'import { InjectRepository } from "@nestjs/typeorm";\nimport { WorkItemEntity } from "./work-item.entity";\n'
            "export class WorkItemController { constructor(@InjectRepository(WorkItemEntity) r: any) {} }\n",
        )
        escribir(
            repo / "src" / "work-items" / "work-item.entity.ts",
            'import { WorkItemService } from "./work-item.service";\nexport class WorkItemEntity {}\n',
        )
        escribir(
            repo / "src" / "platform" / "database" / "database.config.ts",
            "export const cfg = { synchronize: true };\n",
        )
        escribir(
            repo / "src" / "platform" / "helper.ts",
            'import { WorkItemService } from "../work-items/work-item.service";\n',
        )
        errors, _ = self.mod.check_nestjs_layered_architecture(repo)
        self.assertTrue(any("src/controllers/" in e for e in errors), errors)
        self.assertTrue(any("@InjectRepository" in e for e in errors), errors)
        self.assertTrue(any("controller no debe importar TypeORM" in e for e in errors), errors)
        self.assertTrue(any("controller no debe importar entidades" in e for e in errors), errors)
        self.assertTrue(any("entity no debe importar controllers ni services" in e for e in errors), errors)
        self.assertTrue(any("synchronize: true" in e for e in errors), errors)
        self.assertTrue(any("platform no debe depender" in e for e in errors), errors)

    def test_guardrail_bloquea_synchronize_true_y_scaffolding_crea_base(self):
        cfg = guardrails.config_default("estandar")
        diff_sync = (
            "diff --git a/src/platform/database/database.config.ts b/src/platform/database/database.config.ts\n"
            "+++ b/src/platform/database/database.config.ts\n"
            "@@ -1,0 +1,1 @@\n"
            "+export const cfg = { synchronize: true };\n"
        )
        res = guardrails.escanear_diff_guardrails(diff_sync, cfg, stack_id=LAYERED, con_secretos=False)
        self.assertTrue(any(v["id"] == "nestjs-layered-no-synchronize-true" for v in res["bloqueos"]), res)

        vacio = self.tmp / "bff-vacio"
        vacio.mkdir()
        creados = stack.ejecutar_scaffolding(vacio, BFF)
        self.assertTrue(any("src/bff-proxy/domain" in c for c in creados), creados)


class PlantillasRealesNestTests(unittest.TestCase):
    def test_plantillas_reales_detectan_cumplen_y_tienen_cero_heredados(self):
        for sid in (BFF, LAYERED):
            repo = plantilla(sid)
            if not repo.is_dir():
                continue
            with self.subTest(stack=sid):
                det = stack.detectar_stack_directorio(repo)
                self.assertEqual(sid, det["stack"])
                self.assertGreaterEqual(det["confidence"], 80)

                diag = stack.verificar_cumplimiento(repo, sid)
                self.assertTrue(diag["architecture_ok"], diag["architecture_errors"])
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


if __name__ == "__main__":
    unittest.main()
