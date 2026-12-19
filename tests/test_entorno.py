"""Regresiones de portabilidad sin configuracion ni red de la maquina."""
import contextlib
import io
import json
import os
import shlex
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import entorno


class EntornoTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.env = mock.patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        patch = mock.patch.object(Path, "home", return_value=self.home)
        patch.start()
        self.addCleanup(patch.stop)

    def _script_heredado_hermes(self) -> Path:
        """__file__ neutro: clone de Hermes. La suite corre desde cualquier
        instalacion (clone, plugin managed de Kimi, .claude/skills) y sin mock
        la ruta real del checkout decidiria el host antes que la marca a probar.
        """
        script = self.home / ".hermes/skills/software-development/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        script.touch()
        return script

    def test_claude_en_ejecucion_gana_a_hermes_heredado(self):
        os.environ.update(CLAUDECODE="1", HERMES_HOME=str(self.home / ".hermes"))
        with mock.patch.object(entorno, "__file__", str(self._script_heredado_hermes())):
            self.assertEqual(entorno.host_agente(), "claude")

    def test_claude_config_dir_tambien_identifica_el_host(self):
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.home / ".claude")
        with mock.patch.object(entorno, "__file__", str(self._script_heredado_hermes())):
            self.assertEqual(entorno.host_agente(), "claude")

    def test_host_explicito_gana_y_no_normaliza_invalidos(self):
        os.environ.update(HARNESS_HOST="hermes", CLAUDECODE="1")
        self.assertEqual(entorno.host_agente(), "hermes")
        os.environ["HARNESS_HOST"] = "gpt"
        self.assertEqual(entorno.host_agente(), "gpt")
        os.environ["HARNESS_HOST"] = "codex"
        self.assertEqual(entorno.host_agente(), "gpt")
        os.environ["HARNESS_HOST"] = "Claude"
        with self.assertRaises(ValueError):
            entorno.host_agente()

    def test_copia_openai_agents_skills_detecta_host_gpt(self):
        script = self.home / ".agents/skills/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        script.touch()
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "gpt")

    def test_sesion_codex_identifica_el_clone_hermes(self):
        script = self.home / ".hermes/skills/software-development/harness-flow/scripts/entorno.py"
        for marca in ("CODEX_THREAD_ID", "CODEX_SESSION_ID"):
            with self.subTest(marca=marca), mock.patch.dict(os.environ, {marca: "sesion-prueba"}), \
                    mock.patch.object(entorno, "__file__", str(script)):
                self.assertEqual(entorno.host_agente(), "gpt")

    def test_marca_codex_apagada_no_pisa_el_host(self):
        script = self.home / ".hermes/skills/software-development/harness-flow/scripts/entorno.py"
        for valor in ("", "0", "false", "off", "no"):
            with self.subTest(valor=valor), \
                    mock.patch.dict(os.environ, {"CODEX_THREAD_ID": valor, "CODEX_SESSION_ID": valor}), \
                    mock.patch.object(entorno, "__file__", str(script)):
                self.assertEqual(entorno.host_agente(), "hermes")

    def test_host_explicito_gana_a_sesion_codex(self):
        os.environ.update(CODEX_THREAD_ID="sesion-prueba", HARNESS_HOST="hermes")
        self.assertEqual(entorno.host_agente(), "hermes")
        os.environ["HARNESS_HOST"] = "codex"
        self.assertEqual(entorno.host_agente(), "gpt")

    def test_instalacion_nativa_codex_y_home_personalizado(self):
        with mock.patch.object(entorno, "__file__", str(self.home / ".codex/skills/harness-flow/scripts/entorno.py")):
            self.assertEqual(entorno.host_agente(), "gpt")
        for raiz in (self.home / ".codex", self.home / "codex-personalizado"):
            with self.subTest(raiz=raiz), \
                    mock.patch.dict(os.environ, {"CODEX_HOME": str(raiz)}), \
                    mock.patch.object(entorno, "__file__", str(raiz / "skills/harness-flow/scripts/entorno.py")):
                self.assertEqual(entorno.host_agente(), "gpt")
        # La configuracion de Codex instalada no significa una sesion activa.
        with mock.patch.dict(os.environ, {"CODEX_HOME": str(self.home / ".codex")}), \
                mock.patch.object(entorno, "__file__", str(self.home / "scripts/entorno.py")):
            self.assertEqual(entorno.host_agente(), "generic")

    def test_bootstrap_codex_funciona_en_dos_shells_independientes(self):
        script = Path(entorno.__file__).resolve()
        os.environ["HARNESS_PYTHON"] = sys.executable
        # El venv del interprete puede tener espacios: todo ejecutable se cita.
        comando = (f'eval "$({shlex.quote(sys.executable)} {shlex.quote(str(script))} --host codex --shell)"\n'
                   '"$PY" -c \'import os; print(os.environ["HARNESS_HOST"])\'')
        for _ in range(2):
            r = subprocess.run(["/bin/sh", "-c", comando], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout.strip(), "gpt")
        self.assertNotIn("HARNESS_HOST", os.environ)

    def test_symlink_claude_no_hereda_host_de_destino(self):
        target = self.home / ".hermes/skills/software-development/harness-flow/scripts"
        target.mkdir(parents=True)
        (target / "entorno.py").touch()
        link = self.home / ".claude/skills/harness-flow"
        link.parent.mkdir(parents=True)
        link.symlink_to(target.parent, target_is_directory=True)
        os.environ["HERMES_HOME"] = str(self.home / ".hermes")
        with mock.patch.object(entorno, "__file__", str(link / "scripts/entorno.py")):
            self.assertEqual(entorno.host_agente(), "claude")

    def test_hermes_perfil_nuevo_no_cae_al_default(self):
        (self.home / ".hermes").mkdir()
        perfil = self.home / ".hermes/profiles/nuevo"
        os.environ["HERMES_HOME"] = str(perfil)
        # Este escenario usa HERMES_HOME, no la ruta de otra instalacion.
        with mock.patch.object(entorno, "__file__", str(self.home / "scripts/entorno.py")):
            self.assertEqual(entorno.host_agente(), "hermes")
            self.assertEqual(entorno.hermes_home(), perfil)

    def test_copia_claude_no_se_confunde_con_hermes_home(self):
        script = self.home / ".claude/skills/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "claude")
            self.assertIsNone(entorno.hermes_home())

    def test_plugin_kimi_managed_detecta_host_kimi(self):
        """Kimi copia el plugin a plugins/managed/<id>/ y corre desde esa copia."""
        script = self.home / ".kimi-code/plugins/managed/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "kimi")

    def test_skill_kimi_en_kimi_code_home_detecta_host_kimi(self):
        script = self.home / ".kimi-code/skills/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "kimi")

    def test_kimi_code_home_movido_detecta_por_entorno(self):
        """KIMI_CODE_HOME mueve la raiz de datos: la marca .kimi-code no aplica."""
        home_kimi = self.home / "datos-kimi"
        script = home_kimi / "plugins/managed/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        os.environ["KIMI_CODE_HOME"] = str(home_kimi)
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "kimi")

    def test_host_explicito_kimi_es_valido(self):
        os.environ["HARNESS_HOST"] = "kimi"
        self.assertEqual(entorno.host_agente(), "kimi")

    def test_python_neutro_override_gana_y_invalido_no_cae(self):
        os.environ.update(HARNESS_PYTHON=sys.executable, HERMES_PYTHON="/no/existe")
        self.assertEqual(entorno.python_harness(), Path(sys.executable))
        os.environ["HARNESS_PYTHON"] = str(self.home / "no-existe")
        with self.assertRaises(ValueError):
            entorno.python_harness()

    def test_claude_sin_hermes_usa_python_actual_para_gates(self):
        os.environ.update(HARNESS_HOST="claude", HERMES_PYTHON="/heredado/python")
        with mock.patch.object(entorno, "tiene_psycopg", return_value=False), \
             mock.patch.object(entorno, "_desde_launcher") as launcher:
            self.assertEqual(entorno.python_harness(), Path(sys.executable))
            launcher.assert_not_called()

    def test_venv_neutro_existente_es_reutilizado(self):
        os.environ["HARNESS_HOST"] = "generic"
        py = self.home / ".harness-flow/venv/bin/python"
        py.parent.mkdir(parents=True)
        py.symlink_to(sys.executable)
        # El symlink no hereda los paquetes del venv del interprete actual.
        # Este caso representa dos interpretes con psycopg disponible.
        with mock.patch.object(entorno, "ES_WINDOWS", False), \
             mock.patch.object(entorno, "tiene_psycopg", return_value=True):
            self.assertEqual(entorno.python_harness(), py)

    def test_alias_hermes_y_launcher_siguen_disponibles(self):
        os.environ.update(HARNESS_HOST="hermes", HERMES_PYTHON=sys.executable)
        self.assertEqual(entorno.python_harness(), Path(sys.executable))
        del os.environ["HERMES_PYTHON"]
        with mock.patch.object(entorno, "tiene_psycopg", return_value=False), \
             mock.patch.object(entorno, "_desde_launcher", return_value=Path(sys.executable)):
            self.assertEqual(entorno.python_harness(), Path(sys.executable))

    def cli(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["entorno.py", *args]), \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                rc = entorno.main()
            except SystemExit as exc:
                rc = exc.code
        return rc, stdout.getvalue(), stderr.getvalue()

    def test_shell_exporta_host_y_rutas_literales_para_subprocesos(self):
        ruta = self.home / "scripts con '$HOME` y \"comillas"
        os.environ["HARNESS_PYTHON"] = sys.executable
        with mock.patch.object(entorno, "scripts_dir", return_value=ruta):
            rc, out, err = self.cli("--host", "claude", "--shell")
        self.assertEqual(rc, 0, err)
        self.assertEqual(err, "")
        # Un shell real consume las asignaciones; no se evalua contenido de rutas.
        result = subprocess.run(["/bin/sh", "-c", out + '\n"$PY" -c \'import os,json; print(json.dumps([os.environ[k] for k in ("H","PY","HARNESS_HOST","HARNESS_PYTHON")]))\''],
                                capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), [str(ruta), sys.executable, "claude", sys.executable])

    def test_powershell_exporta_literales_y_host_en_environment(self):
        ruta = Path("C:/O'Brien/$datos/scripts")
        os.environ["HARNESS_PYTHON"] = sys.executable
        with mock.patch.object(entorno, "scripts_dir", return_value=ruta):
            rc, out, err = self.cli("--host", "claude", "--powershell")
        self.assertEqual(rc, 0, err)
        self.assertIn("$H = 'C:/O''Brien/$datos/scripts'", out)
        self.assertIn("$env:HARNESS_HOST = 'claude'", out)

    def test_venv_neutro_incompleto_no_gana_a_un_interprete_con_psycopg(self):
        # venv a medio instalar: si el interprete actual si tiene psycopg, usalo
        venv = self.home / ".harness-flow/venv"
        py = entorno._bin_python(venv)
        py.parent.mkdir(parents=True, exist_ok=True)
        py.touch()
        os.environ["HARNESS_HOST"] = "claude"
        with mock.patch.object(entorno, "tiene_psycopg",
                               side_effect=lambda p: Path(p) != py):
            self.assertEqual(entorno.python_harness(), Path(sys.executable))

    def test_diagnostico_sin_psycopg_no_es_error_si_solo_usas_gates(self):
        # exit!=0 permanente para quien no usa el hub convierte el diagnostico en ruido
        os.environ["HARNESS_PYTHON"] = sys.executable
        with mock.patch.object(entorno, "tiene_psycopg", return_value=False):
            rc, out, err = self.cli()
        self.assertEqual(rc, 0, "sin --hub el diagnostico informa, no falla")
        self.assertIn("psycopg", out + err)

    def test_diagnostico_con_hub_si_falla_sin_psycopg(self):
        os.environ["HARNESS_PYTHON"] = sys.executable
        with mock.patch.object(entorno, "tiene_psycopg", return_value=False):
            rc, out, err = self.cli("--hub")
        self.assertEqual(rc, 1, "si declaras que usas el hub, la falta es un error")

    def test_error_python_no_emite_codigo_shell_parcial(self):
        os.environ["HARNESS_PYTHON"] = str(self.home / "missing")
        rc, out, err = self.cli("--shell")
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("HARNESS_PYTHON", err)

    def test_instalacion_sin_venv_no_toca_python_del_sistema(self):
        # El invariante es del comando, no del host: en NINGUN host se instala
        # psycopg en un interprete que no sea un venv.
        for host in ("claude", "hermes", "gpt", "generic"):
            with self.subTest(host=host):
                os.environ["HARNESS_HOST"] = host
                invocados = []
                def comando(args, **kwargs):
                    invocados.append(list(args))
                    return subprocess.CompletedProcess(args, 0)
                venv = self.home / ".harness-flow/venv"
                py = entorno._bin_python(venv)
                with mock.patch.object(entorno, "tiene_psycopg",
                                       side_effect=lambda p: Path(p) == py), \
                     mock.patch.object(entorno.subprocess, "run", side_effect=comando):
                    rc, out, err = self.cli("--instalar-deps", "--shell")
                self.assertEqual(rc, 0, err)
                # se crea el venv neutro (con el interprete que resuelva el host,
                # que en hermes puede ser el del propio agente y no sys.executable)
                self.assertIn(["-m", "venv", str(venv)],
                              [c[1:] for c in invocados if "venv" in c])
                # y psycopg se instala AHI, en ningun otro interprete
                pips = [c for c in invocados if "pip" in c]
                self.assertEqual(pips, [[str(py), "-m", "pip", "install", "psycopg[binary]"]],
                                 "nunca pip en un interprete que no sea el venv neutro")
                self.assertTrue(all(line.startswith("export ") for line in out.splitlines()))

    def test_dentro_de_un_venv_de_proyecto_no_instala_ahi(self):
        # correr el comando con el venv del proyecto activo no debe contaminarlo
        proyecto = self.home / "proyecto/.venv"
        py_proyecto = entorno._bin_python(proyecto)
        py_proyecto.parent.mkdir(parents=True, exist_ok=True)
        py_proyecto.touch()
        (proyecto / "pyvenv.cfg").write_text("home = /usr\n", encoding="utf-8")
        os.environ["HARNESS_PYTHON"] = str(py_proyecto)
        invocados = []
        def comando(args, **kwargs):
            invocados.append(list(args))
            return subprocess.CompletedProcess(args, 0)
        neutro = entorno._bin_python(self.home / ".harness-flow/venv")
        with mock.patch.object(entorno, "tiene_psycopg",
                               side_effect=lambda p: Path(p) == neutro), \
             mock.patch.object(entorno.subprocess, "run", side_effect=comando):
            rc, out, err = self.cli("--instalar-deps")
        self.assertEqual(rc, 0, err)
        self.assertNotIn([str(py_proyecto), "-m", "pip", "install", "psycopg[binary]"],
                         invocados, "no se contamina el venv del proyecto del usuario")
        self.assertIn([str(neutro), "-m", "pip", "install", "psycopg[binary]"], invocados)

    def test_hermes_python_no_le_gana_al_venv_neutro(self):
        # el orden documentado es HARNESS_PYTHON -> venv neutro -> extras de Hermes
        neutro = entorno._bin_python(self.home / ".harness-flow/venv")
        neutro.parent.mkdir(parents=True, exist_ok=True)
        neutro.touch()
        otro = self.home / "otro-python"
        otro.touch()
        os.environ["HARNESS_HOST"] = "hermes"
        os.environ["HERMES_PYTHON"] = str(otro)
        with mock.patch.object(entorno, "tiene_psycopg", return_value=True):
            self.assertEqual(entorno.python_harness(), neutro,
                             "HERMES_PYTHON es un extra de host, no gana al venv neutro")

    def test_harness_python_explicito_gana_a_todo(self):
        neutro = entorno._bin_python(self.home / ".harness-flow/venv")
        neutro.parent.mkdir(parents=True, exist_ok=True)
        neutro.touch()
        elegido = self.home / "mi-python"
        elegido.touch()
        os.environ["HARNESS_PYTHON"] = str(elegido)
        with mock.patch.object(entorno, "tiene_psycopg", return_value=True):
            self.assertEqual(entorno.python_harness(), elegido)

    def test_instalacion_fallida_no_emite_exports_ni_falso_ok(self):
        os.environ["HARNESS_PYTHON"] = sys.executable
        with mock.patch.object(entorno, "tiene_psycopg", return_value=False), \
             mock.patch.object(entorno.subprocess, "run", return_value=subprocess.CompletedProcess([], 7)):
            rc, out, err = self.cli("--instalar-deps", "--shell")
        self.assertNotEqual(rc, 0)
        self.assertEqual(out, "")
        self.assertNotIn("[ok]", err)

    def test_pip_exit_cero_sin_import_no_es_instalacion_correcta(self):
        os.environ["HARNESS_PYTHON"] = sys.executable
        with mock.patch.object(entorno, "tiene_psycopg", return_value=False), \
             mock.patch.object(entorno.subprocess, "run", return_value=subprocess.CompletedProcess([], 0)):
            rc, out, err = self.cli("--instalar-deps", "--shell")
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("psycopg", err)

    def test_override_archivo_no_ejecutable_rechazado_antes_de_exportar(self):
        falso = self.home / "python"
        falso.touch()
        os.environ["HARNESS_PYTHON"] = str(falso)
        rc, out, err = self.cli("--shell")
        self.assertEqual(rc, 1)
        self.assertEqual(out, "")
        self.assertIn("Python", err)

    def test_venv_neutro_bloqueado_por_sandbox_cae_a_sys_executable(self):
        # En el sandbox de AGY/Codex, ~/.harness-flow/venv/bin/python existe pero
        # no puede ejecutarse (returncode != 0); sin HARNESS_PYTHON explicito,
        # main() cae a sys.executable para que los gates locales sigan corriendo.
        falso_neutro = self.home / ".harness-flow/venv/bin/python"
        falso_neutro.parent.mkdir(parents=True)
        falso_neutro.touch()
        with mock.patch.object(entorno, "ES_WINDOWS", False):
            rc, out, err = self.cli("--shell")
        self.assertEqual(rc, 0, err)
        self.assertIn(shlex.quote(sys.executable), out)

    def test_venv_neutro_con_permission_error_en_stat_cae_a_sys_executable(self):
        # En macOS Seatbelt (sandbox AGY), stat()/is_file() sobre ~/.harness-flow/venv
        # lanza PermissionError(1, 'Operation not permitted'): entorno.py no debe caer.
        neutro = entorno._bin_python(self.home / ".harness-flow/venv")
        orig_is_file = Path.is_file

        def fake_is_file(p: Path) -> bool:
            if p == neutro:
                raise PermissionError(1, "Operation not permitted", str(p))
            return orig_is_file(p)

        with mock.patch.object(Path, "is_file", fake_is_file):
            rc, out, err = self.cli("--shell")
        self.assertEqual(rc, 0, err)
        self.assertIn(shlex.quote(sys.executable), out)

    def test_ruta_python_windows_y_override_venv(self):
        os.environ["HARNESS_VENV"] = str(self.home / "mi venv")
        with mock.patch.object(entorno, "ES_WINDOWS", True):
            self.assertEqual(entorno._bin_python(entorno.venv_neutro()), self.home / "mi venv/Scripts/python.exe")

    def test_gemini_antigravity_detecta_host_gemini(self):
        agents = self.home / ".agents/skills/harness-flow/scripts/entorno.py"
        agents.parent.mkdir(parents=True)
        agents.touch()
        hermes = self._script_heredado_hermes()
        for marca in ("ANTIGRAVITY_AGENT", "GEMINI_CLI"):
            with self.subTest(marca=marca), mock.patch.dict(os.environ, {marca: "1"}, clear=True):
                with mock.patch.object(entorno, "__file__", str(hermes)):
                    self.assertEqual(entorno.host_agente(), "gemini")
                with mock.patch.object(entorno, "__file__", str(agents)):
                    self.assertEqual(entorno.host_agente(), "gemini")
            for apagado in ("", "0", "false", "off", "no"):
                with self.subTest(marca=marca, apagado=apagado), \
                        mock.patch.dict(os.environ, {marca: apagado}, clear=True), \
                        mock.patch.object(entorno, "__file__", str(agents)):
                    self.assertEqual(entorno.host_agente(), "gpt")

    def test_gemini_skills_dir_detecta_host_gemini(self):
        for rel in (".gemini/config/skills/harness-flow/scripts/entorno.py",
                    ".gemini/skills/harness-flow/scripts/entorno.py"):
            script = self.home / rel
            script.parent.mkdir(parents=True, exist_ok=True)
            script.touch()
            with self.subTest(rel=rel), mock.patch.object(entorno, "__file__", str(script)):
                self.assertEqual(entorno.host_agente(), "gemini")

    def test_host_explicito_gemini_y_agy(self):
        os.environ["HARNESS_HOST"] = "gemini"
        self.assertEqual(entorno.host_agente(), "gemini")
        os.environ["HARNESS_HOST"] = "agy"
        self.assertEqual(entorno.host_agente(), "gemini")

    def test_grok_en_ejecucion_gana_a_la_ruta_agents_y_al_clone_hermes(self):
        # Grok carga la skill por symlink ~/.agents -> clone en ~/.hermes.
        # La ruta sola diria gpt o hermes; el proceso es grok.
        os.environ["GROK_AGENT"] = "1"
        agents = self.home / ".agents/skills/harness-flow/scripts/entorno.py"
        agents.parent.mkdir(parents=True)
        agents.touch()
        with mock.patch.object(entorno, "__file__", str(agents)):
            self.assertEqual(entorno.host_agente(), "grok")
        os.environ["HERMES_HOME"] = str(self.home / ".hermes")
        hermes = self.home / ".hermes/skills/software-development/harness-flow/scripts/entorno.py"
        hermes.parent.mkdir(parents=True)
        hermes.touch()
        with mock.patch.object(entorno, "__file__", str(hermes)):
            self.assertEqual(entorno.host_agente(), "grok")

    def test_marca_grok_apagada_no_pisa_la_ruta(self):
        os.environ["GROK_AGENT"] = "0"
        script = self.home / ".agents/skills/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        script.touch()
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "gpt")
        os.environ["GROK_AGENT"] = "false"
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "gpt")

    def test_ruta_grok_skills_detecta_host_sin_env(self):
        script = self.home / ".grok/skills/harness-flow/scripts/entorno.py"
        script.parent.mkdir(parents=True)
        script.touch()
        with mock.patch.object(entorno, "__file__", str(script)):
            self.assertEqual(entorno.host_agente(), "grok")

    def test_host_explicito_gana_a_grok_agent(self):
        os.environ.update(HARNESS_HOST="hermes", GROK_AGENT="1")
        self.assertEqual(entorno.host_agente(), "hermes")
        os.environ["HARNESS_HOST"] = "grok"
        self.assertEqual(entorno.host_agente(), "grok")

    def test_shell_acepta_host_grok(self):
        os.environ["HARNESS_PYTHON"] = sys.executable
        rc, out, err = self.cli("--host", "grok", "--shell")
        self.assertEqual(rc, 0, err)
        self.assertIn("HARNESS_HOST=grok", out.replace("'", ""))


if __name__ == "__main__":
    unittest.main()
