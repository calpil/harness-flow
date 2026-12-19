"""El corredor en paralelo de la suite (tests/correr.py) no puede dar verde donde la suite en serie da rojo.

- Cuenta los tests de todos los modulos y sale con 0 solo si todos pasan.
- Un test que falla y un modulo que no se puede importar hacen salir con 1, y se nombran.
- `--solo` filtra por nombre y `--serie` corre de a uno.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CORREDOR = Path(__file__).resolve().parent / "correr.py"

PASA = "import unittest\n\nclass T(unittest.TestCase):\n    def test_uno(self):\n        self.assertTrue(True)\n" \
       "    def test_dos(self):\n        self.assertEqual(2, 1 + 1)\n"
FALLA = "import unittest\n\nclass T(unittest.TestCase):\n    def test_bien(self):\n        pass\n" \
        "    def test_mal(self):\n        self.assertEqual(1, 2)\n"
ROTO = "import modulo_que_no_existe\n"


class CorredorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-corredor-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def correr(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(CORREDOR), "--dir", str(self.tmp), *args], capture_output=True, text=True)

    def test_todos_los_modulos_en_verde_salen_con_cero_y_se_cuentan_todos_los_tests(self):
        for nombre in ("test_a.py", "test_b.py", "test_c.py"):
            (self.tmp / nombre).write_text(PASA, encoding="utf-8")
        (self.tmp / "ayuda.py").write_text("raise SystemExit('no es un modulo de test')\n", encoding="utf-8")
        r = self.correr("-j", "3")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("6 tests en 3 modulos", r.stdout)
        self.assertEqual("OK", r.stdout.strip().splitlines()[-1])

    def test_un_test_que_falla_y_un_modulo_que_no_importa_salen_con_uno_y_se_nombran(self):
        (self.tmp / "test_a.py").write_text(PASA, encoding="utf-8")
        (self.tmp / "test_b.py").write_text(FALLA, encoding="utf-8")
        (self.tmp / "test_c.py").write_text(ROTO, encoding="utf-8")
        r = self.correr("-j", "3")
        self.assertEqual(1, r.returncode, r.stdout + r.stderr)
        self.assertIn("FALLARON 2 modulo(s)", r.stdout)
        self.assertIn("FAIL: test_mal", r.stdout)
        self.assertIn("ERROR: test_c", r.stdout)
        self.assertNotEqual("OK", r.stdout.strip().splitlines()[-1])
        registro = next(ln for ln in r.stdout.splitlines() if "test_b:" in ln).split("-> ")[1]
        self.assertIn("AssertionError: 1 != 2", Path(registro).read_text(encoding="utf-8"), "la salida completa queda guardada")

    def test_solo_filtra_por_nombre_y_en_serie_da_lo_mismo(self):
        (self.tmp / "test_rapido.py").write_text(PASA, encoding="utf-8")
        (self.tmp / "test_lento.py").write_text(FALLA, encoding="utf-8")
        r = self.correr("--solo", "rapido")
        self.assertEqual(0, r.returncode, r.stdout)
        self.assertIn("2 tests en 1 modulos", r.stdout)
        r = self.correr("--serie")
        self.assertEqual(1, r.returncode)
        self.assertIn("2 modulos, 1 a la vez", r.stdout)
        self.assertEqual(1, self.correr("--solo", "ninguno").returncode, "sin modulos no hay verde")


if __name__ == "__main__":
    unittest.main()
