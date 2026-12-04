"""codebase-memory indexa un repo por proyecto, tambien cuando la raiz es una carpeta de repos.

Tres cosas fallaban:

1. `cbm_indexar` exigia que la raiz declarada fuera un repo git. Una carpeta con
   un repo por servicio (la forma del ejemplo de la documentacion) se omitia
   entera con "no es un repo git": el backend no se reindexaba nunca y `estado`
   no lo decia. En un proyecto real el indice tenia dos meses y cientos de commits
   de atraso.
2. El brief nombraba las tools y no el `project` que piden: el agente lo buscaba
   en `list_projects`.
3. El sello "al dia" no decia contra que daemon se habia indexado: al pasar al
   modo aislado el cache arrancaba vacio y el arnes lo daba por indexado.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import comun  # noqa: E402
import contexto  # noqa: E402


def sh(*args, cwd: Path) -> str:
    r = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, f"{args}: {r.stdout}{r.stderr}"
    return r.stdout.strip()


def repo_git(ruta: Path, rama: str = "develop") -> Path:
    ruta.mkdir(parents=True, exist_ok=True)
    (ruta / "a.go").write_text("package x\n", encoding="utf-8")
    sh("git", "init", "-q", "-b", rama, cwd=ruta)
    sh("git", "config", "user.email", "t@example.com", cwd=ruta)
    sh("git", "config", "user.name", "T", cwd=ruta)
    sh("git", "add", "-A", cwd=ruta)
    sh("git", "commit", "-q", "-m", "base", cwd=ruta)
    return ruta


class Base(unittest.TestCase):
    """Front en un repo; `servicios` es una carpeta con un repo por servicio."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = repo_git(self.tmp / "front")
        (self.root / ".gitignore").write_text("graphify-out/\nharness/\n", encoding="utf-8")
        sh("git", "add", "-A", cwd=self.root)
        sh("git", "commit", "-q", "-m", "ignore", cwd=self.root)
        self.servicios = self.tmp / "servicios"
        self.ms_a = repo_git(self.servicios / "ms-a")
        self.ms_b = repo_git(self.servicios / "ms-b")
        (self.root / "harness").mkdir()
        (self.root / "harness" / "feature_list.json").write_text(
            json.dumps({"project": "demo", "rules": {}, "features": []}), encoding="utf-8")
        (self.root / "harness" / "grafos.json").write_text(json.dumps({"raices": [
            {"nombre": "front", "path": "."}, {"nombre": "servicios", "path": str(self.servicios)}]}),
            encoding="utf-8")
        self.p = comun.paths(self.root)
        self.llamadas: list[str] = []
        self.aislado = False

        def cli(tool, args, cwd, **kw):
            self.llamadas.append(Path(args["repo_path"]).name)
            return 0, json.dumps({"project": f"proyecto-{Path(args['repo_path']).name}", "status": "indexed"})

        for patcher in (mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": ""}),
                        mock.patch.object(contexto.shutil, "which", return_value="/x/codebase-memory-mcp"),
                        mock.patch.object(contexto, "_cbm_cli", side_effect=cli),
                        mock.patch.object(contexto, "_cbm_daemon_sin_socket", return_value=[]),
                        mock.patch.object(contexto, "_cbm_daemon_sin_identidad", return_value=[]),
                        mock.patch.object(contexto, "_cbm_env_proyecto", return_value={}),
                        mock.patch.object(contexto, "_cbm_aislado_activo", side_effect=lambda p=None: self.aislado)):
            patcher.start()
            self.addCleanup(patcher.stop)

    def indexar(self, **kw) -> dict:
        parte = {"fallos": []}
        contexto.cbm_indexar(self.p, parte, verboso=False, **kw)
        return parte["cbm"]


class UnRepoPorProyectoTests(Base):
    def test_una_carpeta_de_repos_se_indexa_repo_por_repo(self):
        cbm = self.indexar()
        self.assertEqual(["front", "ms-a", "ms-b"], sorted(cbm["indexadas"]))
        self.assertEqual({}, cbm["ramas_omitidas"])
        self.assertEqual(["front", "ms-a", "ms-b"], sorted(self.llamadas))
        self.assertNotIn("servicios", self.llamadas, "la carpeta no es un proyecto: no tiene rama que probar")

    def test_cada_repo_lleva_su_sello_y_no_se_vuelve_a_llamar_al_daemon(self):
        self.indexar()
        self.llamadas.clear()
        cbm = self.indexar()
        self.assertEqual(["front", "ms-a", "ms-b"], sorted(cbm["al_dia"]))
        self.assertEqual([], self.llamadas)

    def test_solo_se_reindexa_el_servicio_que_cambio(self):
        self.indexar()
        self.llamadas.clear()
        (self.ms_b / "b.go").write_text("package x\n", encoding="utf-8")
        sh("git", "add", "-A", cwd=self.ms_b)
        sh("git", "commit", "-q", "-m", "feat", cwd=self.ms_b)
        cbm = self.indexar()
        self.assertEqual(["ms-b"], cbm["indexadas"])
        self.assertEqual(["ms-b"], self.llamadas)

    def test_un_servicio_en_rama_de_feature_no_frena_a_los_demas(self):
        sh("git", "checkout", "-q", "-b", "feature/1-cobro", cwd=self.ms_b)
        cbm = self.indexar()
        self.assertEqual(["front", "ms-a"], sorted(cbm["indexadas"]))
        self.assertIn("ms-b", cbm["ramas_omitidas"])
        self.assertIn("feature/1-cobro", cbm["ramas_omitidas"]["ms-b"])

    def test_el_worktree_de_un_servicio_no_es_otro_proyecto(self):
        sh("git", "worktree", "add", "-q", "-b", "feature/2", str(self.servicios / "ms-a-wt"), cwd=self.ms_a)
        nombres = [u["nombre"] for u in contexto._cbm_unidades(self.p)]
        self.assertEqual(["front", "ms-a", "ms-b"], sorted(nombres))

    def test_una_raiz_que_es_un_repo_se_indexa_entera_aunque_tenga_repos_dentro(self):
        repo_git(self.root / "tools")
        nombres = [u["nombre"] for u in contexto._cbm_unidades(self.p)]
        self.assertIn("front", nombres)
        self.assertNotIn("tools", nombres)

    def test_una_carpeta_sin_repos_sigue_omitida_con_su_motivo(self):
        (self.root / "harness" / "grafos.json").write_text(json.dumps({"raices": [
            {"nombre": "front", "path": "."}, {"nombre": "suelta", "path": str(self.tmp / "suelta")}]}),
            encoding="utf-8")
        (self.tmp / "suelta").mkdir()
        cbm = self.indexar()
        self.assertIn("no es un repo git", cbm["ramas_omitidas"]["suelta"])

    def test_el_sello_no_vale_contra_otro_daemon(self):
        """Al activar el modo aislado el cache del proyecto arranca vacio."""
        self.indexar()
        self.llamadas.clear()
        self.aislado = True
        cbm = self.indexar()
        self.assertEqual([], cbm["al_dia"])
        self.assertEqual(["front", "ms-a", "ms-b"], sorted(self.llamadas))
        self.llamadas.clear()
        self.assertEqual(["front", "ms-a", "ms-b"], sorted(self.indexar()["al_dia"]))


class EstadoYBriefTests(Base):
    def test_estado_dice_lo_que_falta_indexar_y_lo_que_no_se_indexa(self):
        sh("git", "checkout", "-q", "-b", "feature/1-cobro", cwd=self.ms_b)
        lineas = "\n".join(contexto.lineas_cbm_sin_indexar(self.p))
        self.assertIn("codebase-memory no indexa ms-b", lineas)
        self.assertIn("feature/1-cobro", lineas)
        self.assertIn("aun no indexo front, ms-a", lineas)
        self.indexar()
        lineas = contexto.lineas_cbm_sin_indexar(self.p)
        self.assertEqual(1, len(lineas), lineas)
        self.assertIn("no indexa ms-b", lineas[0])

    def test_con_cbm_apagado_estado_no_afirma_nada(self):
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1"}):
            self.assertEqual([], contexto.lineas_cbm_sin_indexar(self.p))

    def test_el_sello_guarda_el_nombre_de_proyecto_que_devolvio_cbm(self):
        self.indexar()
        indexado = contexto._cbm_estado(self.p)["indexado"]
        self.assertEqual("proyecto-ms-a", indexado[str(self.ms_a)]["project"])
        self.assertEqual("proyecto-front", indexado[str(self.root)]["project"])

    def test_el_brief_nombra_el_proyecto_de_cada_repo_de_la_feature(self):
        self.indexar()
        linea = "\n".join(contexto.lineas_cbm_proyectos(self.p, ["ms-a"]))
        self.assertIn("parametro `project`", linea)
        self.assertIn("ms-a = proyecto-ms-a", linea)
        self.assertIn("front = proyecto-front", linea, "el arbol de la feature es la raiz")
        self.assertNotIn("ms-b", linea)

    def test_sin_microservicios_declarados_lista_todos(self):
        self.indexar()
        linea = "\n".join(contexto.lineas_cbm_proyectos(self.p, []))
        for nombre in ("front", "ms-a", "ms-b"):
            self.assertIn(f"{nombre} = proyecto-{nombre}", linea)

    def test_sin_nada_indexado_el_brief_no_inventa_un_proyecto(self):
        self.assertEqual([], contexto.lineas_cbm_proyectos(self.p, ["ms-a"]))

    def test_el_nombre_sale_de_la_respuesta_real_de_cbm(self):
        real = ('{"project":"Users-x-ms-a","excluded":{"dirs":[".git"],"count":1,"truncated":false},'
                '"nodes":5,"edges":7,"status":"indexed"}')
        self.assertEqual("Users-x-ms-a", contexto._cbm_proyecto_de(real))
        self.assertEqual("Users-x-ms-a", contexto._cbm_proyecto_de('ruido {"project": "Users-x-ms-a", ...'))
        self.assertIsNone(contexto._cbm_proyecto_de('{"status":"indexed"}'))


class LaSuiteNoIndexaDeVerdadTests(unittest.TestCase):
    def test_el_start_de_test_copias_corre_con_el_contexto_apagado(self):
        """Ese test dejaba un proyecto `tmp.../proyecto` en el daemon compartido por corrida."""
        texto = (RAIZ / "tests" / "test_copias.py").read_text(encoding="utf-8")
        bloque = texto.split("def test_worktree_start_deja_la_normativa_en_el_worktree")[1]
        for variable in ("HARNESS_SIN_CONTEXTO", "HARNESS_SIN_CBM"):
            self.assertIn(variable, bloque)


if __name__ == "__main__":
    unittest.main()
