"""El cierre completo con el estado del proyecto en Firestore.

Reutiliza los tests del cierre historico de Go (`test_cierre_historico`), que
recorren `approve-spec`, `worktree.py register`, `verify`, `revision` y `close`
con git y Go reales. La unica diferencia: despues del setUp el proyecto se
migra a Firestore (el falso en archivo) con `estado_remoto.py migrar`, y todo lo
que esos tests leen o escriben del backlog pasa por Firestore. Cada cierre
rechazado tiene que dejar igual tambien lo que hay en Firestore.
"""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import almacen  # noqa: E402
import test_cierre_historico as historico  # noqa: E402


class BacklogRemoto:
    """Lo que los tests usan de `self.backlog` (read_text, write_text), contra Firestore."""

    def __init__(self, falso: Path, proyecto: str):
        self.falso, self.proyecto = falso, proyecto

    def _estado(self) -> almacen.EstadoProyecto:
        return almacen.EstadoProyecto(self.proyecto, "calpil", docs=almacen.DocsArchivoFalso(str(self.falso)))

    def read_text(self, *a, **k) -> str:
        return json.dumps(self._estado().leer_backlog(), ensure_ascii=False)

    def write_text(self, texto: str, *a, **k) -> int:
        e = self._estado()
        e.leer_backlog()
        e.guardar_backlog(json.loads(texto))
        return len(texto)

    def is_file(self) -> bool:
        return self._estado().existe()

    exists = is_file


class CierreHistoricoGoFirestoreTests(historico.CierreHistoricoGoTests):
    def setUp(self):
        super().setUp()
        self.falso = self.home / "firestore.json"
        self.env["HARNESS_FIRESTORE_FALSO"] = str(self.falso)
        r = self.cli("estado_remoto.py", "migrar", "--raiz", str(self.root), "--firebase", "calpil",
                     "--yes", "--por", "Fixture")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.root / "harness").iterdir()])
        env = mock.patch.dict(os.environ, {"HARNESS_FIRESTORE_FALSO": str(self.falso)})
        env.start()
        self.addCleanup(env.stop)
        almacen.olvidar_estados()
        self.addCleanup(almacen.olvidar_estados)
        self.backlog = BacklogRemoto(self.falso, "fixture")

    def estado(self) -> almacen.EstadoProyecto:
        return self.backlog._estado()

    def snapshot(self):
        """Lo local y lo que hay en Firestore: un cierre rechazado no cambia ninguno."""
        foto = super().snapshot()
        backlog, archivos = self.estado().exportar()
        foto["firestore:feature_list.json"] = json.dumps(backlog, sort_keys=True).encode()
        foto.update({f"firestore:{rel}": crudo for rel, crudo in archivos.items()})
        return foto

    def test_el_cierre_deja_todo_en_firestore_y_nada_en_harness_local(self):
        source = self.feature_agrega_test()
        self.ok("worktree.py", "register", "--feature", "15", "--manifest", str(self.manifest(source)))
        self.seal()
        r = self.close()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.root / "harness").iterdir()],
                         "el cierre no escribio nada de harness/ en la carpeta")
        e = self.estado()
        f = e.leer_backlog()["features"][0]
        self.assertEqual("done", f["status"])
        # La nota de progreso se archiva dentro de Firestore, y el backlog la apunta.
        self.assertEqual("harness/progress/archive/current-15.md", f["progress_archive"])
        self.assertEqual(b"Fixture progress\n", e.leer_archivo("progress/archive/current-15.md"))
        self.assertIsNone(e.leer_archivo("progress/current-15.md"))
        self.assertTrue(any(h["comando"].startswith("gate.py close") for h in e.historial(50)))


# El test de la clase base corre una sola vez, en su propio archivo.
del historico


if __name__ == "__main__":
    unittest.main()
