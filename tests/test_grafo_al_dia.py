"""El grafo de graphify corresponde al codigo, no trae la normativa y se consulta por CLI.

Tres cosas fallaban:

1. La frescura se media solo por edad. Un cierre integraba una feature y el
   grafo, con menos de 12 h, seguia "fresco": el refresco omitia las raices, decia
   "contexto refrescado" y el brief de la feature siguiente no avisaba.
2. `graphify update` indexa las copias de normativa que el arnes instala (cada
   skill, tres veces) y sus validadores: entre el 2 % y el 29 % de los nodos en
   proyectos reales, y casi todo el grafo en un repo chico.
3. Los comandos mandaban a `graphify-mcp`, que no estaba registrado y que, sin
   argumentos, abre `graphify-out/graph.json` de la carpeta actual y no el grafo
   combinado del proyecto.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import comun  # noqa: E402
import contexto  # noqa: E402
import stack  # noqa: E402

GO = "golang-hexagonal"
GRAFO = json.dumps({"nodes": [{"id": "a", "label": "a", "source_file": "src/a.go"}], "links": []})


def sh(*args, cwd: Path) -> str:
    r = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, f"{args}: {r.stdout}{r.stderr}"
    return r.stdout.strip()


def escribir(ruta: Path, texto: str = "package x\n") -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def repo_git(ruta: Path) -> Path:
    escribir(ruta / "a.go")
    sh("git", "init", "-q", "-b", "main", cwd=ruta)
    sh("git", "config", "user.email", "t@example.com", cwd=ruta)
    sh("git", "config", "user.name", "T", cwd=ruta)
    commit(ruta, "base")
    return ruta


def commit(repo: Path, mensaje: str) -> None:
    sh("git", "add", "-A", cwd=repo)
    sh("git", "commit", "-q", "-m", mensaje, cwd=repo)


class FrescuraPorCambioTests(unittest.TestCase):
    """Front en un repo y una carpeta `servicios` con un repo por servicio."""

    def setUp(self):
        entorno = mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1", "HARNESS_SIN_HUB": "1"})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "front"
        self.servicios = self.tmp / "servicios"
        escribir(self.root / ".gitignore", "graphify-out/\n")
        escribir(self.root / "harness" / "feature_list.json", json.dumps({"project": "demo", "rules": {},
                                                                          "features": []}))
        escribir(self.root / "harness" / "grafos.json", json.dumps({"raices": [
            {"nombre": "front", "path": "."}, {"nombre": "servicios", "path": str(self.servicios)}]}))
        repo_git(self.root)
        self.ms = repo_git(self.servicios / "ms-pagos")
        for raiz in (self.root, self.servicios):
            escribir(raiz / "graphify-out" / "graph.json", GRAFO)
        self.corridas: list[str] = []

    def p(self) -> dict:
        return comun.paths(self.root)

    def _run(self, codigo=0):
        def fake(cmd, cwd, **kw):
            self.assertEqual("graphify", cmd[0], "medir el HEAD no pasa por la via del refresco")
            if cmd[1] == "merge-graphs":
                Path(cmd[cmd.index("--out") + 1]).write_text(GRAFO, encoding="utf-8")
                return 0, ""
            self.corridas.append(Path(cmd[2]).name)
            return codigo, "" if codigo == 0 else "fallo"
        return fake

    def refrescar(self, codigo=0) -> dict:
        with mock.patch.object(contexto.shutil, "which", return_value="/bin/graphify"), \
                mock.patch.object(contexto, "_run", side_effect=self._run(codigo)):
            return contexto.refrescar(self.p(), con_hub=False, con_vault=False, verboso=False)

    def vencidas(self) -> list[str]:
        return contexto.estado_contexto(self.p())["vencidas"]

    def test_un_grafo_reciente_sin_huella_no_prueba_a_que_codigo_corresponde(self):
        e = contexto.estado_contexto(self.p())
        self.assertTrue(all(r["edad_h"] < 1 and r["cambio"] for r in e["raices"]))
        self.assertIn("front", e["vencidas"])
        self.assertIn("servicios", e["vencidas"])

    def test_el_refresco_sella_el_head_de_cada_repo_que_el_grafo_cubre(self):
        parte = self.refrescar()
        self.assertEqual(["front", "servicios"], sorted(parte["actualizadas"]))
        self.assertEqual([], self.vencidas())
        sello = (self.servicios / "graphify-out" / contexto.SELLO_VERIFICADO).read_text(encoding="utf-8")
        self.assertIn(f"head ms-pagos={sh('git', 'rev-parse', 'HEAD', cwd=self.ms)}", sello)
        sello = (self.root / "graphify-out" / contexto.SELLO_VERIFICADO).read_text(encoding="utf-8")
        self.assertIn(f"head .={sh('git', 'rev-parse', 'HEAD', cwd=self.root)}", sello)

    def test_integrar_codigo_vence_esa_raiz_aunque_el_grafo_tenga_minutos(self):
        """Lo que hace `gate.py close`: commit en la rama base y `contexto.refrescar` sin forzar."""
        self.refrescar()
        self.corridas.clear()
        escribir(self.ms / "nuevo.go")
        commit(self.ms, "feat: integra la feature")
        self.assertEqual(["servicios"], self.vencidas())
        parte = self.refrescar()
        self.assertEqual(["servicios"], parte["actualizadas"])
        self.assertEqual(["front"], parte["omitidas"])
        self.assertEqual(["servicios"], self.corridas, "graphify corre solo sobre la raiz que cambio")
        self.assertEqual([], self.vencidas())

    def test_sin_cambios_no_se_vuelve_a_correr_graphify(self):
        self.refrescar()
        self.corridas.clear()
        parte = self.refrescar()
        self.assertEqual([], parte["actualizadas"])
        self.assertEqual([], self.corridas)

    def test_un_update_que_falla_no_sella_el_head(self):
        self.refrescar()
        escribir(self.ms / "nuevo.go")
        commit(self.ms, "feat")
        parte = self.refrescar(codigo=1)
        self.assertTrue(parte["fallos"])
        self.assertEqual(["servicios"], self.vencidas())

    def test_un_worktree_dentro_de_la_raiz_no_cambia_la_huella(self):
        self.refrescar()
        sh("git", "worktree", "add", "-q", "-b", "feature/1", str(self.servicios / "ms-pagos-wt"), cwd=self.ms)
        escribir(self.servicios / "ms-pagos-wt" / "wip.go")
        commit(self.servicios / "ms-pagos-wt", "wip")
        self.assertEqual([], self.vencidas(), "el trabajo en curso de un worktree no vence el grafo")

    def test_sin_git_manda_la_edad(self):
        suelta = self.tmp / "suelta"
        escribir(suelta / "graphify-out" / "graph.json", GRAFO)
        self.assertIsNone(contexto._huella_raiz(suelta))
        self.assertFalse(contexto._codigo_cambio(suelta / "graphify-out" / "graph.json", suelta))

    def test_la_edad_sigue_venciendo_un_grafo_con_el_head_al_dia(self):
        self.refrescar()
        viejo = time.time() - 20 * 3600
        for f in (self.root / "graphify-out").iterdir():
            os.utime(f, (viejo, viejo))
        self.assertIn("front", self.vencidas())

    def test_estado_dice_por_que_esta_vencido(self):
        self.refrescar()
        escribir(self.ms / "nuevo.go")
        commit(self.ms, "feat")
        r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "contexto.py"), "estado"], cwd=str(self.root),
                           capture_output=True, text=True)
        self.assertIn("grafo[servicios]", r.stdout)
        self.assertIn("el codigo cambio desde el ultimo refresco", r.stdout)
        self.assertIn("vencido: servicios", r.stdout)


class NormativaFueraDelGrafoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        stack._planes.clear()
        self.addCleanup(stack._planes.clear)
        self.repo = self.tmp / "ms-pagos"
        escribir(self.repo / "go.mod", "module example.com/ms-pagos\n\ngo 1.24\n")
        escribir(self.repo / "cmd" / "server" / "main.go", "package main\n\nfunc main() {}\n")
        escribir(self.repo / "internal" / "pagos" / "domain" / "pago.go", "package domain\n")

    def ignore(self) -> str:
        return (self.repo / ".graphifyignore").read_text(encoding="utf-8")

    def test_normalizar_deja_el_bloque_con_las_carpetas_y_los_validadores(self):
        stack.normalizar_repositorio(self.repo, GO, rules={})
        texto = self.ignore()
        for linea in (".claude/skills/", ".agents/rules/", ".gemini/skills/", ".grok/rules/",
                      "scripts/check-architecture.py", "scripts/validate-agent-skills.mjs"):
            self.assertIn(f"\n{linea}\n", texto)
        self.assertTrue(texto.startswith(stack.GRAFO_INI))
        self.assertTrue(texto.rstrip("\n").endswith(stack.GRAFO_FIN))

    def test_sin_el_archivo_verificar_lo_dice_y_el_arranque_lo_crea(self):
        stack.normalizar_repositorio(self.repo, GO, rules={})
        (self.repo / ".graphifyignore").unlink()
        diag = stack.verificar_cumplimiento(self.repo, GO, rules={})
        self.assertIn(".graphifyignore", diag["copias_faltantes"])
        self.assertTrue(any(f.startswith("Falta .graphifyignore") for f in diag["findings"]))
        stack.auto_normalizar_y_asegurar_cumplimiento(self.repo, None)
        self.assertIn(stack.GRAFO_INI, self.ignore())
        self.assertEqual([], stack.verificar_cumplimiento(self.repo, GO, rules={})["copias_faltantes"])

    def test_lo_que_el_proyecto_escribio_se_conserva(self):
        escribir(self.repo / ".graphifyignore", "# del proyecto\ndemo/\n")
        stack.normalizar_repositorio(self.repo, GO, rules={})
        texto = self.ignore()
        self.assertTrue(texto.startswith("# del proyecto\ndemo/\n"))
        self.assertIn(stack.GRAFO_INI, texto)
        stack._planes.clear()
        res = stack.normalizar_repositorio(self.repo, GO, rules={})
        self.assertEqual([], res["actions"], "la segunda normalizacion no cambia nada")
        self.assertEqual(texto, self.ignore())

    def test_un_bloque_anterior_se_reemplaza_sin_duplicarse(self):
        viejo = f"demo/\n\n{stack.GRAFO_INI}\n.claude/skills/\n{stack.GRAFO_FIN}\n\n# cola del proyecto\ntmp/\n"
        nuevo = stack.graphifyignore_con_bloque(viejo, ["scripts/check-architecture.py"])
        self.assertEqual(1, nuevo.count(stack.GRAFO_INI))
        self.assertTrue(nuevo.startswith("demo/\n"))
        self.assertIn("# cola del proyecto\ntmp/\n", nuevo)
        self.assertIn(".gemini/rules/\n", nuevo)
        self.assertEqual(nuevo, stack.graphifyignore_con_bloque(nuevo, ["scripts/check-architecture.py"]))

    def test_el_arranque_no_reescribe_un_graphifyignore_que_el_repo_versiona(self):
        """`gate.py close` no integra sobre un checkout con cambios sin commit."""
        escribir(self.repo / ".graphifyignore", "demo/\n")
        sh("git", "init", "-q", "-b", "main", cwd=self.repo)
        sh("git", "config", "user.email", "t@example.com", cwd=self.repo)
        sh("git", "config", "user.name", "T", cwd=self.repo)
        commit(self.repo, "base")
        res = stack.normalizar_repositorio(self.repo, GO, rules={}, conservar_versionadas=True)
        self.assertIn(".graphifyignore", res["pendientes"])
        self.assertEqual("demo/\n", self.ignore())
        stack._planes.clear()
        stack.normalizar_repositorio(self.repo, GO, rules={})
        self.assertIn(stack.GRAFO_INI, self.ignore())

    def test_la_superficie_del_brief_descarta_la_normativa_de_un_subrepo(self):
        """En una raiz con un repo por servicio la ruta es `ms-x/.claude/...`, no `.claude/...`."""
        nodos, aristas = [], []
        for i, ruta in enumerate(("ms-pagos/.claude/skills/adr/SKILL.md", "ms-pagos/.agents/rules/security.md",
                                  "ms-pagos/scripts/check-architecture.py", "ms-pagos/scripts/validate-agent-skills.mjs",
                                  "ms-pagos/docs/vault/Indice.md", "ms-pagos/internal/pagos/cobrar.go")):
            nodos += [{"id": f"n{i}", "source_file": ruta}, {"id": f"m{i}", "source_file": f"ms-pagos/otro{i}.go"}]
            aristas.append({"source": f"n{i}", "target": f"m{i}", "relation": "calls"})
        s = contexto.superficie({"nodes": nodos, "links": aristas}, ["ms-pagos"], tope=20)
        archivos = [a for a, _ in s["archivos"]]
        self.assertIn("ms-pagos/internal/pagos/cobrar.go", archivos)
        for ruido in (".claude/", ".agents/", "check-architecture", "validate-agent-skills", "docs/vault/"):
            self.assertFalse([a for a in archivos if ruido in a], ruido)


class ConsultaPorCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.casa = self.tmp / "casa"
        self.casa.mkdir()
        self.root = self.tmp / "proyecto"
        escribir(self.root / "harness" / "feature_list.json", json.dumps({"project": "demo", "rules": {},
                                                                          "features": []}))
        self.p = comun.paths(self.root)
        self.grafo = self.root / "graphify-out" / "merged-graph.json"

    def lineas(self, host="claude", instalado=True) -> list[str]:
        with mock.patch.object(contexto, "_host", return_value=host), \
                mock.patch.object(contexto.Path, "home", return_value=self.casa):
            return contexto.lineas_graphify_mcp(self.p, {"graphify_mcp": instalado}, self.grafo)

    def test_avisa_si_el_binario_esta_y_el_host_no_lo_registro(self):
        escribir(self.casa / ".claude.json", json.dumps({"mcpServers": {"codebase-memory-mcp": {"command": "cbm"}}}))
        lineas = self.lineas()
        self.assertEqual(1, len(lineas))
        self.assertIn("no registrado", lineas[0])
        self.assertIn(f"--graph {self.grafo}", lineas[0])

    def test_no_avisa_si_esta_registrado_en_el_host_o_en_el_proyecto(self):
        escribir(self.casa / ".claude.json", json.dumps({"mcpServers": {"graphify": {"command": "graphify-mcp"}}}))
        self.assertEqual([], self.lineas())
        escribir(self.casa / ".claude.json", json.dumps({"mcpServers": {}}))
        escribir(self.root / ".mcp.json", json.dumps({"mcpServers": {"grafo": {
            "command": "/x/graphify-mcp", "args": [str(self.grafo)]}}}))
        self.assertEqual([], self.lineas())

    def test_un_prompt_guardado_que_nombra_graphify_no_cuenta_como_registro(self):
        escribir(self.casa / ".claude.json", json.dumps({"mcpServers": {}, "projects": {
            "/otro": {"history": ["registra graphify-mcp"], "mcpServers": {"graphify": {"command": "graphify-mcp"}}}}}))
        self.assertEqual(1, len(self.lineas()))

    def test_no_afirma_nada_sin_binario_ni_en_un_host_cuya_configuracion_no_conoce(self):
        self.assertEqual([], self.lineas(instalado=False))
        self.assertEqual([], self.lineas(host="kimi"))

    def test_otros_hosts_se_leen_de_su_archivo(self):
        escribir(self.casa / ".codex" / "config.toml", "[mcp_servers.otro]\ncommand = 'x'\n")
        self.assertEqual(1, len(self.lineas(host="codex")))
        escribir(self.casa / ".codex" / "config.toml", "[mcp_servers.graphify]\ncommand = 'graphify-mcp'\n")
        self.assertEqual([], self.lineas(host="codex"))

    def test_los_roles_mandan_a_la_cli_con_la_ruta_del_brief(self):
        for rel in ("commands/spec.md", "commands/implementar.md", "commands/producto.md",
                    "agents/implementer.md", "agents/revisor.md", "SKILL.md"):
            with self.subTest(archivo=rel):
                texto = (RAIZ / rel).read_text(encoding="utf-8")
                self.assertIn("--graph <ruta>", texto)
                self.assertNotIn("usa `graphify-mcp`", texto)
                self.assertNotIn("consulta `graphify-mcp`", texto)

    def test_el_registro_documentado_pasa_el_grafo_del_proyecto(self):
        for rel in ("references/contexto.md", "references/claude.md"):
            with self.subTest(archivo=rel):
                texto = (RAIZ / rel).read_text(encoding="utf-8")
                self.assertIn("merged-graph.json", texto)
                self.assertNotIn('"args": []', texto)


if __name__ == "__main__":
    unittest.main()
