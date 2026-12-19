"""Un core compartido serverless se reconoce por lo que es, no por si ya cumple su layout.

Caso real (2026-12-19): un repo `pkg-<dominio>-core`, la libreria Go que comparten las funciones
de un proyecto serverless, sin `contracts/` ni `platform/`. La deteccion exigia esas carpetas, asi
que el repo caia en `golang-hexagonal` con 40 % (solo por go.mod) y el brief habria cargado las
reglas de un servicio hexagonal. La identidad sale del modulo que declara go.mod; el layout lo
mide arquitectura.py, que lo muestra como heredado.
"""
from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import arquitectura  # noqa: E402
import stack  # noqa: E402

GO_MOD = "module {modulo}\n\ngo 1.27\n\nrequire (\n\tcloud.google.com/go/firestore v1.18.0\n{extra})\n"


def escribir(ruta: Path, texto: str = "package x\n") -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


class CoreCompartidoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-core-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def repo(self, carpeta: str, modulo: str, archivos: list[str], extra: str = "") -> Path:
        r = self.tmp / carpeta
        escribir(r / "go.mod", GO_MOD.format(modulo=modulo, extra=extra))
        for a in archivos:
            escribir(r / a, "{}\n" if a.endswith(".json") else "package x\n")
        return r

    def stack_de(self, r: Path) -> str:
        return stack.detectar_stack_directorio(r)["stack"]

    def test_un_core_sin_normalizar_se_detecta_por_su_modulo_aunque_la_carpeta_se_llame_distinto(self):
        core = self.repo("123-una-feature", "gitlab.com/equipo/arquitectura/ventas/pkg-ventas-core",
                         ["domain/venta.go", "store/ventas.go", "handlers/http.go", "firestore.rules", "firestore.indexes.json"])
        d = stack.detectar_stack_directorio(core)
        self.assertEqual("golang-serverless-core", d["stack"])
        self.assertGreaterEqual(d["confidence"], 80)
        self.assertIn("go.mod declara el modulo pkg-ventas-core", d["indicators"])
        con_git = self.repo("otra", "gitlab.com/equipo/pkg-ventas-core.git", ["domain/venta.go", "firestore.rules"])
        self.assertEqual("golang-serverless-core", self.stack_de(con_git), "el sufijo .git del modulo no cambia quien es")

    def test_su_codigo_fuera_de_la_norma_sale_como_heredado_y_no_como_bueno(self):
        core = self.repo("pkg-ventas-core", "gitlab.com/equipo/pkg-ventas-core",
                         ["domain/venta.go", "store/ventas.go", "firestore.rules"])
        heredado = arquitectura.heredados_por_unidad(arquitectura.layout_de("golang-serverless-core"),
                                                    arquitectura.rutas_en_disco(core))
        self.assertEqual(["domain", "store"], sorted(heredado))

    def test_el_nombre_del_modulo_no_alcanza_sin_una_senal_serverless(self):
        """`requires_any` sigue mandando: sin adapters/, firestore.rules ni firestore.indexes.json no es un core serverless."""
        lib = self.repo("pkg-ventas-core", "gitlab.com/equipo/pkg-ventas-core", ["domain/venta.go"])
        self.assertNotEqual("golang-serverless-core", self.stack_de(lib))

    def test_una_funcion_y_un_servicio_hexagonal_siguen_siendo_lo_que_eran(self):
        fn = self.repo("fn-ventas-api", "gitlab.com/equipo/fn-ventas-api", ["cloudbuild.yaml"],
                       extra="\tgithub.com/GoogleCloudPlatform/functions-framework-go v1.9.3\n")
        escribir(fn / "function.go", 'package fn\n\nimport "github.com/GoogleCloudPlatform/functions-framework-go/functions"\n\n'
                                     'func init() { functions.HTTP("Api", nil) }\n')
        self.assertEqual("fn-golang", self.stack_de(fn))
        hexa = self.repo("ms-ventas-service", "gitlab.com/equipo/ms-ventas-service",
                         ["cmd/server/main.go", "internal/ventas/domain/venta.go", "internal/ventas/application/crear.go"])
        self.assertEqual("golang-hexagonal", self.stack_de(hexa))
        con_funcion = self.repo("raro", "gitlab.com/equipo/pkg-raro-core", ["function.go", "firestore.rules"])
        self.assertNotEqual("golang-serverless-core", self.stack_de(con_funcion), "function.go sigue descartando el core")

    def test_un_core_que_ya_cumple_el_layout_se_detecta_con_cualquier_nombre_de_modulo(self):
        core = self.repo("nucleo", "gitlab.com/equipo/nucleo-comun",
                         ["contracts/venta.go", "platform/log.go", "adapters/firestore/ventas.go"])
        self.assertEqual("golang-serverless-core", self.stack_de(core))


if __name__ == "__main__":
    unittest.main()
