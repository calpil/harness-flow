"""archivo_mediciones: las mediciones postmerge de las features cerradas salen del backlog (Epsilon, 2026-11-29: 102 MiB)."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import archivo_mediciones  # noqa: E402


def _medicion(n):
    return {"repo": {"tests": [f"pkg::Test{i}" for i in range(n)]}}


class ArchivoMediciones(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        h = self.raiz / "harness"
        (h / "progress").mkdir(parents=True)
        self.p = {"backlog": h / "feature_list.json", "progress": h / "progress"}

    def tearDown(self):
        self._tmp.cleanup()

    def test_archiva_las_cerradas_y_deja_un_puntero_verificable(self):
        data = {"features": [
            {"id": 1, "status": "done", "mediciones_destino": _medicion(3)},
            {"id": 2, "status": "superseded", "mediciones_destino": _medicion(2)},
        ]}
        self.assertEqual(archivo_mediciones.archivar(self.p, data), [1, 2])
        puntero = data["features"][0]["mediciones_destino"]
        self.assertEqual(puntero["archivo"], "harness/progress/archive/mediciones-1.json")
        contenido = (self.raiz / puntero["archivo"]).read_bytes()
        self.assertEqual(hashlib.sha256(contenido).hexdigest(), puntero["sha256"])
        self.assertEqual(puntero["bytes"], len(contenido))
        self.assertEqual(archivo_mediciones.leer(self.p, data["features"][0]), _medicion(3))

    def test_no_toca_la_que_se_cierra_ni_las_abiertas_ni_las_ya_archivadas(self):
        data = {"features": [
            {"id": 7, "status": "done", "mediciones_destino": _medicion(1)},
            {"id": 8, "status": "in_progress", "mediciones_destino": _medicion(1)},
            {"id": 9, "status": "done"},
        ]}
        self.assertEqual(archivo_mediciones.archivar(self.p, data, excepto=7), [])
        self.assertEqual(data["features"][0]["mediciones_destino"], _medicion(1))
        self.assertEqual(data["features"][1]["mediciones_destino"], _medicion(1))
        self.assertNotIn("mediciones_destino", data["features"][2])
        # La que se cerro antes se archiva en el cierre siguiente; un puntero ya archivado se queda igual.
        self.assertEqual(archivo_mediciones.archivar(self.p, data, excepto=10), [7])
        puntero = dict(data["features"][0]["mediciones_destino"])
        self.assertEqual(archivo_mediciones.archivar(self.p, data, excepto=11), [])
        self.assertEqual(data["features"][0]["mediciones_destino"], puntero)

    def test_leer_falla_si_el_archivo_cambio(self):
        data = {"features": [{"id": 3, "status": "done", "mediciones_destino": _medicion(2)}]}
        archivo_mediciones.archivar(self.p, data)
        ruta = self.raiz / data["features"][0]["mediciones_destino"]["archivo"]
        ruta.write_text(json.dumps(_medicion(5)), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "sha256"):
            archivo_mediciones.leer(self.p, data["features"][0])


if __name__ == "__main__":
    unittest.main()
