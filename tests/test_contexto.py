"""Contexto: grafo multi-raiz, frescura y brief compacto.

Lo que se prueba es lo que fallo de verdad: con los micros en OTRA raiz del
disco, el arnes consultaba solo el grafo del front y las consultas volvian
vacias. Y nada refrescaba el grafo, asi que envejecia indefinidamente.
"""
from __future__ import annotations

import io
import json
import contextlib
import os
import sys
import tempfile
import time
import unittest
from argparse import Namespace
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import comun  # noqa: E402
import contexto  # noqa: E402


def _grafo(nodes, links, directed=True):
    return {"directed": directed, "multigraph": False, "graph": {},
            "nodes": nodes, "links": links}


class ContextoTests(unittest.TestCase):
    def setUp(self):
        # cbm tiene sus propios tests (CbmIndexarTests): aqui no debe indexar.
        p = mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1"})
        p.start()
        self.addCleanup(p.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "front"
        (self.root / "harness" / "progress").mkdir(parents=True)
        (self.root / "docs").mkdir()
        self.otra = Path(self.tmp.name) / "micros"
        (self.otra / "graphify-out").mkdir(parents=True)
        self.prev = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(lambda: os.chdir(self.prev))
        (self.root / "harness" / "feature_list.json").write_text(json.dumps({
            "project": "demo",
            "rules": {"require_spec_approved": False, "require_review": False,
                      "require_leccion": False, "require_verify_green": False,
                      "require_docs_al_dia": False},
            "features": [{"id": 1, "name": "Deuda tenant", "status": "in_progress",
                          "microservicios": ["ms-tenant-service"]}],
        }), encoding="utf-8")
        (self.root / "docs" / "spec-feature-1-deuda-tenant.md").write_text(
            "Estado: approved\n\n- AC-1: cobra la deuda `verificar: go test ./...`\n",
            encoding="utf-8")

    def _declarar(self, max_horas=12):
        (self.root / "harness" / "grafos.json").write_text(json.dumps({
            "max_horas": max_horas,
            "raices": [{"nombre": "front", "path": "."},
                       {"nombre": "micros", "path": str(self.otra)}],
        }), encoding="utf-8")

    # --- multi-raiz --------------------------------------------------------

    def test_sin_config_usa_la_raiz_del_arnes(self):
        p = comun.paths(self.root)
        self.assertEqual(p["graph"], self.root / "graphify-out" / "graph.json")
        self.assertEqual([r["nombre"] for r in comun.raices_grafo(p)],
                         [self.root.name])

    def test_varias_raices_apuntan_al_combinado(self):
        self._declarar()
        p = comun.paths(self.root)
        self.assertEqual(p["graph"],
                         self.root / "graphify-out" / "merged-graph.json")
        nombres = [r["nombre"] for r in comun.raices_grafo(p)]
        self.assertEqual(nombres, ["front", "micros"])

    def test_raiz_inexistente_es_error_y_no_se_ignora(self):
        (self.root / "harness" / "grafos.json").write_text(json.dumps({
            "raices": [{"nombre": "fantasma", "path": "/no/existe/jamas"}],
        }), encoding="utf-8")
        with self.assertRaises(SystemExit):
            comun.raices_grafo(comun.paths(self.root))

    # --- frescura ----------------------------------------------------------

    def test_grafo_ausente_marca_contexto_vencido(self):
        self._declarar()
        e = contexto.estado_contexto(comun.paths(self.root))
        self.assertFalse(e["fresco"])
        self.assertIn("micros", e["vencidas"])

    def test_combinado_mas_viejo_que_una_raiz_esta_vencido(self):
        self._declarar()
        (self.root / "graphify-out").mkdir(parents=True, exist_ok=True)
        comb = self.root / "graphify-out" / "merged-graph.json"
        for f in (self.root / "graphify-out" / "graph.json",
                  self.otra / "graphify-out" / "graph.json", comb):
            f.write_text("{}", encoding="utf-8")
        viejo = time.time() - 3600
        os.utime(comb, (viejo, viejo))
        e = contexto.estado_contexto(comun.paths(self.root))
        self.assertIn("(combinado)", e["vencidas"])
        self.assertFalse(e["fresco"])

    def test_todo_reciente_es_fresco(self):
        self._declarar()
        (self.root / "graphify-out").mkdir(parents=True, exist_ok=True)
        for f in (self.root / "graphify-out" / "graph.json",
                  self.otra / "graphify-out" / "graph.json",
                  self.root / "graphify-out" / "merged-graph.json"):
            f.write_text("{}", encoding="utf-8")
        with mock.patch.object(contexto.shutil, "which", return_value="/bin/graphify"):
            e = contexto.estado_contexto(comun.paths(self.root))
        self.assertTrue(e["fresco"], e["vencidas"])

    def test_refrescar_sin_graphify_reporta_fallo_no_exito(self):
        self._declarar()
        with mock.patch.object(contexto.shutil, "which", return_value=None):
            parte = contexto.refrescar(comun.paths(self.root), verboso=False)
        self.assertTrue(parte["fallos"])
        self.assertEqual(parte["actualizadas"], [])

    def test_refrescar_combina_las_raices_con_rutas_absolutas(self):
        self._declarar()
        # grafo con nodos: '{}' lo rechaza _grafo_utilizable, y con razon.
        # Aca lo que se prueba son las rutas absolutas del merge, no el
        # contenido, pero el stub igual debe parecerse a un grafo real.
        grafo = json.dumps({"nodes": [{"id": "a"}], "edges": []})
        (self.root / "graphify-out").mkdir(parents=True, exist_ok=True)
        (self.root / "graphify-out" / "graph.json").write_text(grafo, encoding="utf-8")
        (self.otra / "graphify-out" / "graph.json").write_text(grafo, encoding="utf-8")
        llamadas = []

        def fake_run(cmd, cwd):
            llamadas.append(cmd)
            return 0, "ok"

        with mock.patch.object(contexto.shutil, "which", return_value="/bin/graphify"), \
                mock.patch.object(contexto, "_run", side_effect=fake_run):
            parte = contexto.refrescar(comun.paths(self.root), forzar=True,
                                       verboso=False)
        merge = [c for c in llamadas if "merge-graphs" in c]
        self.assertEqual(len(merge), 1, llamadas)
        idx = merge[0].index("--out")
        grafos = merge[0][1:idx]  # tras 'merge-graphs', antes de --out
        grafos = [x for x in grafos if x != "merge-graphs"]
        self.assertEqual(len(grafos), 2, grafos)
        self.assertTrue(Path(merge[0][idx + 1]).is_absolute())
        for g in grafos:
            self.assertTrue(Path(g).is_absolute(), g)
        self.assertEqual(parte["fallos"], [])

    # --- update sin cambios ------------------------------------------------
    # `graphify update` sin cambios sale 0 y NO reescribe graph.json. Medir la
    # frescura solo por su mtime dejaba la raiz "vencida" para siempre aunque
    # el contenido estuviera al dia (micros de Gamma, 2026-10-02: ningun
    # .go cambiado y el arnes seguia pidiendo refrescar).

    def _grafos_viejos(self, horas=20):
        grafo = json.dumps({"nodes": [{"id": "a"}], "edges": []})
        (self.root / "graphify-out").mkdir(parents=True, exist_ok=True)
        viejo = time.time() - horas * 3600
        for g in (self.root / "graphify-out" / "graph.json",
                  self.otra / "graphify-out" / "graph.json"):
            g.write_text(grafo, encoding="utf-8")
            os.utime(g, (viejo, viejo))

    def _fake_run(self, codigo_update=0):
        def fake(cmd, cwd):
            if "merge-graphs" in cmd:
                destino = Path(cmd[cmd.index("--out") + 1])
                destino.write_text(json.dumps({"nodes": [{"id": "a"}], "edges": []}),
                                   encoding="utf-8")
                return 0, "ok"
            if "update" in cmd:  # no toca graph.json, como graphify sin cambios
                return codigo_update, "sin cambios" if codigo_update == 0 else "boom"
            return 0, "ok"
        return fake

    def _refrescar(self, codigo_update=0):
        with mock.patch.object(contexto.shutil, "which", return_value="/bin/graphify"), \
                mock.patch.object(contexto, "_run",
                                  side_effect=self._fake_run(codigo_update)):
            parte = contexto.refrescar(comun.paths(self.root), con_hub=False,
                                       con_vault=False, verboso=False)
            return parte, contexto.estado_contexto(comun.paths(self.root))

    def test_update_sin_cambios_deja_la_raiz_fresca(self):
        self._declarar()
        self._grafos_viejos()
        parte, e = self._refrescar()
        self.assertEqual(sorted(parte["actualizadas"]), ["front", "micros"])
        self.assertTrue(e["fresco"], e["vencidas"])
        micros = next(r for r in e["raices"] if r["nombre"] == "micros")
        self.assertLess(micros["edad_h"], 1)

    def test_update_que_falla_no_cuenta_como_verificado(self):
        self._declarar()
        self._grafos_viejos()
        parte, e = self._refrescar(codigo_update=1)
        self.assertTrue(parte["fallos"])
        self.assertIn("micros", e["vencidas"])
        micros = next(r for r in e["raices"] if r["nombre"] == "micros")
        self.assertGreater(micros["edad_h"], 12)

    def test_un_sello_viejo_no_rejuvenece_la_raiz(self):
        # la edad es la del MAS NUEVO entre el grafo y su ultima verificacion:
        # un sello de hace 20 h no puede volver fresca una raiz de hace 20 h.
        self._declarar()
        self._grafos_viejos()
        sello = self.otra / "graphify-out" / ".harness_verificado"
        sello.write_text("2026-01-01T00:00:00Z\n", encoding="utf-8")
        viejo = time.time() - 20 * 3600
        os.utime(sello, (viejo, viejo))
        e = contexto.estado_contexto(comun.paths(self.root))
        self.assertIn("micros", e["vencidas"])

    # --- brief -------------------------------------------------------------

    def test_superficie_ordena_por_acoplamiento_y_excluye_estructura(self):
        nodes = [
            {"id": "a", "source_file": "ms-tenant-service/handlers/deuda.go"},
            {"id": "b", "source_file": "ms-tenant-service/repo/deuda.go"},
            {"id": "c", "source_file": "ms-client-service/api/client.go"},
            {"id": "d", "source_file": "ms-tenant-service/handlers/deuda.go"},
        ]
        links = [
            {"source": "a", "target": "b", "relation": "calls"},
            {"source": "a", "target": "b", "relation": "calls"},
            {"source": "a", "target": "c", "relation": "imports"},
            # 'contains' es estructura interna: no debe contar
            {"source": "a", "target": "d", "relation": "contains"},
        ]
        s = contexto.superficie(_grafo(nodes, links), ["ms-tenant-service"])
        top = dict(s["archivos"])
        self.assertEqual(top["ms-tenant-service/handlers/deuda.go"], 3)
        cruces = {(fs, ft, rel): n for (fs, ft, rel), n in s["cruces"]}
        self.assertIn(("ms-tenant-service/handlers/deuda.go",
                       "ms-client-service/api/client.go", "imports"), cruces)
        self.assertNotIn("contains", [r for (_f, _t, r) in cruces])

    def test_brief_incluye_ac_comando_y_avisa_grafo_vencido(self):
        self._declarar()
        buf = io.StringIO()
        with mock.patch.object(contexto, "_lecciones", return_value=[]), \
                mock.patch.object(contexto, "_impacto_hub", return_value=["x"]), \
                contextlib.redirect_stdout(buf):
            contexto.cmd_brief(Namespace(feature="1", max_lineas=200,
                                         max_archivos=5, max_lecciones=5))
        out = buf.getvalue()
        self.assertIn("AC-1", out)
        self.assertIn("go test ./...", out)
        self.assertIn("contexto VENCIDO", out)
        self.assertIn("sin grafo", out)

    def test_brief_recorta_por_el_medio_y_conserva_las_rutas(self):
        """El pie (spec/evidencia) es lo unico accionable: no puede recortarse.

        Antes se truncaba por el final, asi que un brief largo perdia justo las
        rutas que el agente tiene que abrir y quedaba en puro indice.
        """
        self._declarar()
        buf = io.StringIO()
        with mock.patch.object(contexto, "_lecciones", return_value=[]), \
                mock.patch.object(contexto, "_impacto_hub", return_value=["x"] * 40), \
                contextlib.redirect_stdout(buf):
            # --max-lineas acota el INDICE. Las reglas del stack y las normas de
            # ingenieria van aparte y no se recortan (tests/test_normas.py): aqui se
            # piden sin ellas, que es como revision.py incrusta el brief.
            contexto.cmd_brief(Namespace(feature="1", max_lineas=12,
                                         max_archivos=5, max_lecciones=5, con_reglas=False))
        lineas = buf.getvalue().rstrip("\n").splitlines()
        self.assertLessEqual(len(lineas), 12)
        self.assertTrue(any("recortadas" in l for l in lineas), lineas)
        self.assertTrue(any(l.startswith("spec:") for l in lineas), lineas)
        self.assertTrue(any(l.startswith("evidencia:") for l in lineas), lineas)

    # --- ruido que hacia caro el brief -------------------------------------

    def test_micros_declarados_parte_una_cadena_con_comas(self):
        """El backlog real trae 'a, b (comentario)' en un solo elemento."""
        f = {"microservicios": ["ms-tenant-service, landing (solo el alta)"]}
        self.assertEqual(contexto._micros_declarados(f),
                         ["ms-tenant-service", "landing"])

    def test_micros_sin_nodos_se_reportan_en_vez_de_callarse(self):
        nodes = [{"id": "a", "source_file": "ms-otro/api.go"}]
        s = contexto.superficie(_grafo(nodes, []), ["ms-fantasma"])
        self.assertEqual(s["sin_match"], ["ms-fantasma"])

    def test_cruces_ignoran_nodos_sin_archivo(self):
        """Un nodo sin source_file generaba filas 'a --calls--> ' inutiles."""
        nodes = [{"id": "a", "source_file": "ms-tenant-service/h.go"},
                 {"id": "b"}]
        links = [{"source": "a", "target": "b", "relation": "calls"}]
        s = contexto.superficie(_grafo(nodes, links), ["ms-tenant-service"])
        self.assertEqual(s["cruces"], [])

    def test_lecciones_solo_las_usadas_por_el_proyecto(self):
        """leccion.py list enumera >100 skills del perfil: pegarlas es ruido."""
        data = {"features": [{"id": 1, "leccion": "gates-que-no-mienten"},
                             {"id": 2, "leccion": "ninguna"},
                             {"id": 3}]}
        salida = ("   software-development/gates-que-no-mienten  306 lineas\n"
                  "   otra-cosa/no-usada  10 lineas\n")
        with mock.patch.object(contexto, "_run", return_value=(0, salida)):
            filas = contexto._lecciones(data)
        self.assertEqual(len(filas), 1)
        self.assertIn("gates-que-no-mienten", filas[0])

    def test_leccion_declarada_sin_skill_instalada_se_marca(self):
        data = {"features": [{"id": 1, "leccion": "nunca-se-escribio"}]}
        with mock.patch.object(contexto, "_run", return_value=(0, "")):
            filas = contexto._lecciones(data)
        self.assertIn("FALTA", filas[0])

    def test_impacto_compacto_resume_en_una_linea(self):
        reporte = ["== Impacto de demo/ms-tenant-service ==",
                   "Si tocas esto, se puede romper (2):",
                   "   <- demo/ms-auth-service  [DEPENDE_DE]",
                   "   <- demo/ms-media-service  [DEPENDE_DE]",
                   "Depende de (1):",
                   "   -> demo/ms-client-service  [DEPENDE_DE]"]
        with mock.patch.object(contexto, "_impacto_hub", return_value=reporte):
            filas = contexto._impacto_compacto("demo", "ms-tenant-service")
        self.assertEqual(len(filas), 1)
        self.assertIn("ms-auth-service, ms-media-service", filas[0])
        self.assertIn("usa: ms-client-service", filas[0])

    # --- escape para CI y para los tests del propio arnes -------------------

    # --- vault: contrato de los nodos del grafo ----------------------------

    def _vault_build(self, *flags):
        """Corre vault.py como lo corre el flujo, sobre este proyecto."""
        import subprocess
        (self.root / "graphify-out").mkdir(exist_ok=True)
        (self.root / "graphify-out" / "graph.json").write_text(json.dumps(_grafo(
            [{"id": "a", "label": "cobrar", "type": "function", "source_file": "app.py"},
             {"id": "b", "label": "validar", "type": "function", "source_file": "app.py"}],
            [{"source": "a", "target": "b", "relation": "calls"}])), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "vault.py"), "build", *flags],
                           cwd=str(self.root), capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr[-400:])
        return self.root / "docs" / "vault" / "grafo"

    def test_el_vault_por_defecto_no_trae_nodos_del_grafo(self):
        """SKILL.md prometia 'wikilinks a nodos de graphify' sobre `vault.py build`.

        Nunca los trajo: son opt-in con --con-grafo, y ni el comando documentado
        ni contexto.py refrescar la pasan. Quien abria el vault buscando navegar
        del spec al nodo de codigo no encontraba la carpeta.
        """
        self.assertFalse(self._vault_build().exists())

    def test_con_grafo_si_escribe_una_nota_por_nodo(self):
        gd = self._vault_build("--con-grafo")
        self.assertTrue(gd.is_dir())
        self.assertEqual(2, len(list(gd.glob("*.md"))))
        self.assertIn("[[vault/grafo/validar|validar]]",
                      (gd / "cobrar.md").read_text(encoding="utf-8"))

    def test_nodos_del_grafo_con_igual_nombre_no_se_pisan(self):
        import subprocess
        grafo = self.root / "graphify-out" / "graph.json"
        grafo.parent.mkdir()
        grafo.write_text(json.dumps(_grafo(
            [{"id": "a", "label": "validar", "type": "function"},
             {"id": "b", "label": "validar", "type": "function"}],
            [{"source": "a", "target": "b", "relation": "calls"}])), encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "vault.py"), "build",
                            "--con-grafo"], cwd=str(self.root), capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        gd = self.root / "docs" / "vault" / "grafo"
        notas = list(gd.glob("*.md"))
        self.assertEqual(2, len(notas))
        for nota in notas:
            texto = nota.read_text(encoding="utf-8")
            otra = next(q for q in notas if q != nota)
            self.assertIn(f"[[vault/grafo/{otra.stem}|{otra.stem}]]", texto)

    def test_nota_manual_en_ruta_generada_no_se_sobrescribe(self):
        import subprocess
        destino = self.root / "docs" / "vault" / "features" / "Feature-1.md"
        destino.parent.mkdir(parents=True)
        destino.write_text("# Nota propia\n", encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPTS / "vault.py"), "build"],
                           cwd=str(self.root), capture_output=True, text=True)
        self.assertNotEqual(0, r.returncode)
        self.assertEqual("# Nota propia\n", destino.read_text(encoding="utf-8"))
        self.assertIn("nota manual", r.stderr + r.stdout)

    def test_config_inicial_no_habilita_dataview_sin_instalarlo(self):
        self._vault_build()
        plugins = self.root / "docs" / ".obsidian" / "community-plugins.json"
        self.assertEqual([], json.loads(plugins.read_text(encoding="utf-8")))

    def test_indice_separa_estados_desconocidos_de_features_abiertas(self):
        backlog = self.root / "harness" / "feature_list.json"
        data = json.loads(backlog.read_text(encoding="utf-8"))
        data["features"].append({"id": 2, "name": "Estado nuevo", "status": "migrating"})
        backlog.write_text(json.dumps(data), encoding="utf-8")
        self._vault_build()
        indice = (self.root / "docs" / "vault" / "Indice.md").read_text(encoding="utf-8")
        self.assertIn("2 (1 abiertas, 1 con estado desconocido)", indice)
        self.assertIn("## Estados desconocidos", indice)
        self.assertIn("[[vault/features/Feature-2|Feature-2]]", indice)

    # --- vault: enlaces que Obsidian puede seguir ---------------------------

    def _backlog_como_el_real(self):
        """Lo que trae un backlog de verdad y rompia los enlaces del vault."""
        self._declarar()
        (self.otra / "ms-baz-service" / ".git").mkdir(parents=True)
        (self.root / "docs" / ".git").mkdir()  # docs como submodulo
        data = json.loads((self.root / "harness" / "feature_list.json").read_text())
        data["features"] += [
            {"id": 2, "name": "Prefijo del hub", "status": "done",
             "microservicios": ["demo/ms-foo-service"], "leccion": "ninguna"},
            {"id": 3, "name": "Texto libre", "status": "todo",
             "microservicios": ["ms-bar-service (solo lectura, evidencia), admin"],
             "leccion": "gates-que-no-mienten"},
        ]
        (self.root / "harness" / "feature_list.json").write_text(json.dumps(data))
        (self.root / "docs" / "impl-1.md").write_text("| AC-1 | a.go:1 |\n")
        (self.root / "docs" / "review-1.md").write_text("Veredicto: approved\n")
        # un .md fuera del vault con el mismo nombre que una nota generada:
        # un wikilink por nombre pelado seria ambiguo
        (self.root / "docs" / "copias").mkdir()
        (self.root / "docs" / "copias" / "gates-que-no-mienten.md").write_text("x\n")

    def test_el_vault_no_deja_enlaces_sin_nota(self):
        """En Gamma, 281 de 506 wikilinks no llevaban a ninguna nota.

        Microservicios con prefijo del hub o texto libre, `[[ninguna]]`, micros
        de otra raiz sin nota, y spec/evidencia/review enlazados FUERA del
        vault, donde Obsidian no llega. La raiz del vault es docs/.
        """
        import re
        self._backlog_como_el_real()
        self._vault_build()
        docs = self.root / "docs"
        todas = [q for q in docs.rglob("*.md") if ".obsidian" not in q.parts]
        rutas = {q.relative_to(docs).with_suffix("").as_posix() for q in todas}
        nombres = [q.stem for q in todas]
        rotos, fuera = [], []
        for q in (docs / "vault").rglob("*.md"):
            texto = q.read_text(encoding="utf-8")
            for m in re.findall(r"\[\[([^\]]+)\]\]", texto):
                destino = m.split("|")[0].split("#")[0]
                if destino not in rutas and nombres.count(destino) != 1:
                    rotos.append(f"{q.name}: [[{m}]]")
            for m in re.findall(r"\]\(([^)]+\.md)\)", texto):
                if not (q.parent / m).resolve().is_relative_to(docs.resolve()):
                    fuera.append(f"{q.name}: {m}")
        self.assertEqual([], rotos)
        self.assertEqual([], fuera)
        servicios = {q.stem for q in (docs / "vault" / "servicios").glob("*.md")}
        self.assertIn("ms-baz-service", servicios)  # vive en la otra raiz
        self.assertNotIn("docs", servicios)         # es del proceso
        self.assertTrue((docs / ".obsidian" / "app.json").exists())
        self.assertFalse((docs / "vault" / ".obsidian").exists())

    def test_la_nota_de_leccion_cita_la_skill_real(self):
        """Decia 'Skill de Hermes' aunque el archivo viviera en otro host.

        En Grok la leccion esta en ~/.grok/skills. La nota tiene que citar ese
        SKILL.md, no un host fijo.
        """
        import subprocess
        skills = Path(self.tmp.name) / "skills"
        clase = "gates-que-no-mienten"
        (skills / clase).mkdir(parents=True)
        (skills / clase / "SKILL.md").write_text(
            "---\nname: gates-que-no-mienten\ndescription: x\n---\n",
            encoding="utf-8")
        self._backlog_como_el_real()
        env = dict(os.environ, HARNESS_SKILLS_DIR=str(skills), HARNESS_HOST="grok")
        r = subprocess.run([sys.executable, str(SCRIPTS / "vault.py"), "build"],
                           cwd=str(self.root), capture_output=True, text=True, env=env)
        self.assertEqual(0, r.returncode, r.stderr[-400:] + r.stdout[-400:])
        nota = (self.root / "docs" / "vault" / "lecciones" / f"{clase}.md"
                ).read_text(encoding="utf-8")
        resuelto = str((skills / clase / "SKILL.md").resolve())
        casa = str(Path.home())
        citado = "~" + resuelto[len(casa):] if resuelto.startswith(casa + os.sep) else resuelto
        self.assertIn(f"Archivo: `{citado}`", nota)
        self.assertNotIn("Skill de Hermes", nota)
        self.assertNotIn("skills de Hermes", nota)

    def test_micros_declarados_sin_comas_de_comentario_ni_prefijo(self):
        f = {"microservicios": ["docs (SUBMODULO, mode 160000: es OTRO repo), "
                                "demo/ms-foo-service", "ninguno"]}
        self.assertEqual(contexto._micros_declarados(f), ["docs", "ms-foo-service"])

    def test_el_vault_borra_solo_lo_generado_que_ya_no_corresponde(self):
        """Un servicio renombrado dejaba su nota vieja para siempre."""
        import vault
        sv = self.root / "docs" / "vault" / "servicios"
        sv.mkdir(parents=True)
        (sv / "viejo.md").write_text(vault.AVISO + "\n")
        (sv / "a-mano.md").write_text("mia\n")
        self._vault_build()
        self.assertFalse((sv / "viejo.md").exists())
        self.assertTrue((sv / "a-mano.md").exists())

    def test_refrescar_sin_graphify_igual_regenera_el_vault(self):
        """El vault no usa graphify: cortar antes lo dejaba sin regenerar nunca."""
        with mock.patch.object(contexto.shutil, "which", return_value=None):
            parte = contexto.refrescar(comun.paths(self.root), verboso=False)
        self.assertIn("graphify no esta en el PATH", parte["fallos"])
        self.assertEqual("ok", parte["vault"])
        self.assertTrue((self.root / "docs" / "vault" / "Indice.md").exists())

    def test_backlog_mas_nuevo_que_el_vault_lo_regenera_sin_tocar_el_grafo(self):
        """Con el grafo fresco, `start` no regeneraba el vault: mostraba estados
        viejos toda la feature."""
        self._vault_build()
        viejo = time.time() - 3600
        os.utime(self.root / "docs" / "vault" / "Indice.md", (viejo, viejo))
        p = comun.paths(self.root)
        e = contexto.estado_contexto(p)
        self.assertTrue(e["fresco"], e["vencidas"])
        self.assertTrue(e["vault"]["vencido"])
        vistos = []

        def fake_run(cmd, cwd):
            vistos.append(cmd)
            return 0, ""

        with mock.patch.object(contexto, "_run", fake_run), \
                mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": "0"}), \
                contextlib.redirect_stdout(io.StringIO()):
            parte = contexto.refrescar_si_vencido(p, etiqueta="arrancar #1")
        self.assertEqual("ok", parte["vault"])
        self.assertEqual(1, len(vistos), vistos)
        self.assertTrue(any("vault.py" in str(x) for x in vistos[0]))

    def test_el_refresco_automatico_no_pasa_con_grafo(self):
        """Deliberado: una nota por nodo (tope 2000) en cada refresco ahoga el vault.

        Si alguien lo cambia, este rojo obliga a corregir SKILL.md en el mismo
        commit, en vez de dejar la doc contando otra cosa.
        """
        vistos = []

        def fake_run(cmd, cwd):
            vistos.append(cmd)
            return 0, ""

        with mock.patch.object(contexto, "_run", fake_run), \
             mock.patch.object(contexto.shutil, "which", lambda _: "/usr/bin/graphify"):
            contexto.refrescar(comun.paths(), con_vault=True, con_hub=False, verboso=False)

        vault = [c for c in vistos if any("vault.py" in str(x) for x in c)]
        self.assertEqual(1, len(vault), f"vault.py no se invoco: {vistos}")
        self.assertNotIn("--con-grafo", vault[0])

    def test_variable_de_entorno_apaga_el_refresco(self):
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": "1"}):
            self.assertTrue(contexto._desactivado())
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": "0"}):
            self.assertFalse(contexto._desactivado())

    def test_la_variable_apaga_el_automatico_pero_no_el_explicito(self):
        """Si apagara `refrescar()`, el comando explicito mentiria en CI.

        HARNESS_SIN_CONTEXTO existe para que start/close no lancen graphify,
        no para que `contexto.py refrescar` devuelva un parte vacio y en verde.
        """
        self._declarar()
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": "1"}):
            p = comun.paths(self.root)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertIsNone(
                    contexto.refrescar_si_vencido(p, etiqueta="arrancar #1"))
            with mock.patch.object(contexto.shutil, "which", return_value=None):
                parte = contexto.refrescar(p, verboso=False)
        self.assertTrue(parte["fallos"])


if __name__ == "__main__":
    unittest.main()


def setUpModule():
    """Ninguna prueba de este modulo mira los procesos reales: la maquina puede tener
    un daemon cbm huerfano o modo aislado global (~/.cbm/modo-aislado) activo."""
    p = mock.patch.object(contexto, "_cbm_daemon_sin_socket", return_value=[])
    p.start()
    unittest.addModuleCleanup(p.stop)
    env = mock.patch.dict(os.environ, {"HARNESS_CBM_GLOBAL": "1"})
    env.start()
    unittest.addModuleCleanup(env.stop)


class CbmIndexarTests(unittest.TestCase):
    """codebase-memory-mcp complementa a graphify: indexa cada raiz declarada."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "front"
        (self.root / "harness" / "progress").mkdir(parents=True)
        self.p = comun.paths(self.root)

    def _parte(self):
        return {"fallos": []}

    def test_sin_binario_se_omite_y_lo_dice(self):
        parte = self._parte()
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": ""}), \
                mock.patch.object(contexto.shutil, "which", return_value=None):
            contexto.cbm_indexar(self.p, parte, verboso=False)
        self.assertIn("PATH", parte["cbm"]["omitido"])
        self.assertEqual(parte["cbm"]["indexadas"], [])

    def test_primera_vez_es_nueva_y_despues_incremental(self):
        ok = '{"status":"indexed"}'
        llamadas = []

        def fake(tool, args, cwd, **_kw):
            llamadas.append(tool)
            return (0, ok)

        for esperada in (["front"], []):
            parte = self._parte()
            with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": ""}), \
                    mock.patch.object(contexto.shutil, "which", return_value="/x"), \
                    mock.patch.object(contexto, "_rama_indexable",
                                      return_value=(True, "develop")), \
                    mock.patch.object(contexto, "_cbm_cli", side_effect=fake):
                contexto.cbm_indexar(self.p, parte, verboso=False)
            self.assertEqual(parte["cbm"]["indexadas"], ["front"])
            self.assertEqual(parte["cbm"]["nuevas"], esperada)
        # una sola tool por corrida: `list_projects` abrevia rutas y no servia
        self.assertEqual(llamadas, ["index_repository", "index_repository"])

    def test_exit_cero_sin_status_indexed_es_fallo(self):
        parte = self._parte()
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": ""}), \
                mock.patch.object(contexto.shutil, "which", return_value="/x"), \
                mock.patch.object(contexto, "_rama_indexable", return_value=(True, "develop")), \
                mock.patch.object(contexto, "_cbm_cli",
                                  return_value=(0, '{"status":"error"}')):
            contexto.cbm_indexar(self.p, parte, verboso=False)
        self.assertTrue(parte["fallos"])
        self.assertEqual(parte["cbm"]["indexadas"], [])

    def _repo(self, rama):
        import subprocess
        r = Path(self.tmp.name) / f"repo-{rama.replace('/', '_')}"
        r.mkdir()
        g = lambda *a: subprocess.run(["git", "-C", str(r), *a], check=True,
                                      capture_output=True)
        g("init", "-q", "-b", rama)
        (r / "a.py").write_text("x=1\n")
        g("add", ".")
        g("-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "i")
        return r, g

    def test_solo_ramas_estables_se_indexan(self):
        for rama, esperado in (("develop", True), ("main", True), ("master", True),
                               ("release/1.2", True), ("feature/x", False)):
            r, _ = self._repo(rama)
            ok, motivo = contexto._rama_indexable(r, contexto.RAMAS_CBM)
            self.assertEqual(ok, esperado, f"{rama}: {motivo}")

    def test_un_worktree_nunca_se_indexa_aunque_sea_develop(self):
        r, g = self._repo("main")
        wt = Path(self.tmp.name) / "wt-develop"
        g("worktree", "add", "-q", "-b", "develop", str(wt))
        ok, motivo = contexto._rama_indexable(wt, contexto.RAMAS_CBM)
        self.assertFalse(ok)
        self.assertIn("worktree", motivo)
        self.assertTrue(contexto._rama_indexable(r, contexto.RAMAS_CBM)[0])

    def test_head_desacoplado_y_no_git_se_omiten(self):
        r, g = self._repo("main")
        g("checkout", "-q", "--detach")
        self.assertFalse(contexto._rama_indexable(r, contexto.RAMAS_CBM)[0])
        vacio = Path(self.tmp.name) / "sin-git"
        vacio.mkdir()
        self.assertFalse(contexto._rama_indexable(vacio, contexto.RAMAS_CBM)[0])

    def test_rama_no_permitida_no_llama_a_index_repository(self):
        parte = self._parte()
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": ""}), \
                mock.patch.object(contexto.shutil, "which", return_value="/x"), \
                mock.patch.object(contexto, "_rama_indexable",
                                  return_value=(False, "es un worktree")), \
                mock.patch.object(contexto, "_cbm_cli",
                                  return_value=(0, "projects: 0")) as m:
            contexto.cbm_indexar(self.p, parte, verboso=False)
        # sin nada que indexar no se molesta al daemon, ni siquiera para listar
        m.assert_not_called()
        self.assertEqual(parte["cbm"]["ramas_omitidas"], {"front": "es un worktree"})
        self.assertEqual(parte["cbm"]["indexadas"], [])

    def test_variable_lo_apaga(self):
        parte = self._parte()
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1"}), \
                mock.patch.object(contexto, "_cbm_cli") as m:
            contexto.cbm_indexar(self.p, parte, verboso=False)
        m.assert_not_called()
        self.assertEqual(parte["cbm"]["omitido"], "HARNESS_SIN_CBM")


class _CbmBase(unittest.TestCase):
    """El daemon de cbm es compartido por todas las sesiones: que no atienda un
    momento no puede tumbar el cierre ni dejar a un agente improvisando."""

    TRANSITORIO = ("CBM daemon is active or starting but could not accept this "
                   "client within 30000 ms")
    OK = '{"status":"indexed"}'

    def setUp(self):
        env = mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "",
                                           "HARNESS_CBM_ESPERA_S": "0",
                                           "HARNESS_CBM_GLOBAL": "1"})
        env.start()
        self.addCleanup(env.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        for patcher in (mock.patch.object(contexto.shutil, "which", return_value="/x"),
                        mock.patch.object(contexto.time, "sleep")):
            m = patcher.start()
            self.addCleanup(patcher.stop)
        self.sleep = m
        self.foto = {"at": "2026-10-22T20:00:00Z", "procesos": {"sesion": 9},
                     "sesiones_cortadas": 9, "carga": [2.5, 2.0, 1.8], "swap_usado_mb": 4443}
        # como la real: lo que ya midio el llamador (sin_socket) viaja en la foto
        diag = mock.patch.object(
            contexto, "_cbm_diagnostico",
            side_effect=lambda sin_socket=None: {
                **self.foto, **({contexto.CAUSA_SIN_SOCKET: list(sin_socket)} if sin_socket else {})})
        diag.start()
        self.addCleanup(diag.stop)
        self.root = Path(self.tmp.name) / "front"
        (self.root / "harness" / "progress").mkdir(parents=True)
        self.p = comun.paths(self.root)

    def _repo(self, nombre):
        import subprocess
        r = Path(self.tmp.name) / nombre
        r.mkdir()
        self.g = lambda *a, r=r: subprocess.run(["git", "-C", str(r), *a], check=True,
                                                capture_output=True)
        self.g("init", "-q", "-b", "develop")
        (r / "a.py").write_text("x=1\n")
        self.g("add", ".")
        self._commit(r, "i")
        return r

    def _commit(self, r, msg):
        import subprocess
        subprocess.run(["git", "-C", str(r), "-c", "user.email=a@b", "-c",
                        "user.name=t", "commit", "-qm", msg, "--allow-empty"],
                       check=True, capture_output=True)

    def _declarar(self, *repos):
        (self.root / "harness" / "grafos.json").write_text(json.dumps(
            {"raices": [{"nombre": r.name, "path": str(r)} for r in repos]}))
        self.p = comun.paths(self.root)

    def _correr(self, respuestas, **kw):
        """Ejecuta cbm_indexar con un cli falso; devuelve (parte, llamadas)."""
        llamadas = []

        def fake(tool, args, cwd, **_kw):
            llamadas.append((tool, args.get("repo_path")))
            return respuestas(tool, len(llamadas))

        parte = {"fallos": []}
        with mock.patch.object(contexto, "_cbm_cli", side_effect=fake):
            contexto.cbm_indexar(self.p, parte, verboso=False, **kw)
        self.assertNotIn("list_projects", [t for t, _ in llamadas])
        return parte, llamadas

    def _indexa(self, tool, n):
        return (0, self.OK)

    def _cae(self, tool, n):
        return (1, self.TRANSITORIO)



class CbmResilienciaTests(_CbmBase):
    def test_transitorio_se_reintenta_y_termina_indexado(self):
        a = self._repo("a")
        self._declarar(a)
        intentos = iter([(1, self.TRANSITORIO), (1, self.TRANSITORIO), (0, self.OK)])
        parte, llamadas = self._correr(
            lambda tool, n: next(intentos))
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])
        self.assertEqual(parte["cbm"]["pendientes"], {})
        self.assertEqual(parte["fallos"], [])
        self.assertEqual([t for t, _ in llamadas].count("index_repository"), 3)
        self.assertEqual(self.sleep.call_count, 2)

    def test_agotado_queda_pendiente_sin_ser_fallo_y_no_golpea_las_demas(self):
        a, b = self._repo("a"), self._repo("b")
        self._declarar(a, b)
        parte, llamadas = self._correr(self._cae)
        self.assertEqual(parte["fallos"], [])
        self.assertEqual(set(parte["cbm"]["pendientes"]), {"a", "b"})
        # circuito abierto: 3 intentos sobre la primera, ninguno sobre la segunda
        self.assertEqual(
            [r for t, r in llamadas if t == "index_repository"], [str(a)] * 3)
        self.assertIn("daemon stop", parte["cbm"]["accion"])
        guardado = contexto._cbm_estado(self.p)["pendientes"]
        self.assertEqual({v["nombre"] for v in guardado.values()}, {"a", "b"})

    def test_permanente_no_se_reintenta_y_si_es_fallo(self):
        a = self._repo("a")
        self._declarar(a)
        parte, llamadas = self._correr(
            lambda tool, n: (1, "CBM daemon rejected this client: fingerprint_mismatch"))
        self.assertEqual([t for t, _ in llamadas].count("index_repository"), 1)
        self.assertEqual(len(parte["fallos"]), 1)
        self.assertEqual(parte["cbm"]["pendientes"], {})
        self.sleep.assert_not_called()

    def test_error_desconocido_no_se_difiere_en_silencio(self):
        a = self._repo("a")
        self._declarar(a)
        parte, llamadas = self._correr(
            lambda tool, n: (0, '{"status":"error"}'))
        self.assertEqual([t for t, _ in llamadas].count("index_repository"), 1)
        self.assertTrue(parte["fallos"])
        self.assertEqual(parte["cbm"]["pendientes"], {})

    def test_sin_cambios_no_se_llama_al_daemon(self):
        a = self._repo("a")
        self._declarar(a)
        parte, _ = self._correr(self._indexa)
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])

        parte, llamadas = self._correr(self._indexa)          # mismo HEAD, limpio
        self.assertEqual(llamadas, [])
        self.assertEqual(parte["cbm"]["al_dia"], ["a"])

        parte, llamadas = self._correr(self._indexa, forzar=True)
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])

        self._commit(a, "otro")                                # HEAD nuevo
        parte, llamadas = self._correr(self._indexa)
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])

    def test_indexar_con_cambios_sin_commit_no_sella_al_dia(self):
        a = self._repo("a")
        self._declarar(a)
        (a / "b.py").write_text("y=2\n")                       # arbol sucio
        self._correr(self._indexa)
        (a / "b.py").unlink()                                  # vuelve a estar limpio
        parte, llamadas = self._correr(self._indexa)
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])     # no asumio que estaba al dia

    def test_pendiente_se_reintenta_solo_y_respeta_el_enfriamiento(self):
        a = self._repo("a")
        self._declarar(a)
        self._correr(self._cae)
        salida = io.StringIO()
        with mock.patch.object(contexto, "_cbm_cli") as m, \
                contextlib.redirect_stdout(salida):
            contexto._drenar_cbm(self.p)
        m.assert_not_called()                                  # recien fallo: espera
        self.assertIn("cbm pendiente", salida.getvalue())

        est = contexto._cbm_estado(self.p)
        for v in est["pendientes"].values():
            v["ts"] = 0                                        # ya paso el enfriamiento
        contexto._cbm_guardar(self.p, est)
        llamadas = []

        def fake(tool, args, cwd):
            llamadas.append(tool)
            return self._indexa(tool, len(llamadas))

        with mock.patch.object(contexto, "_cbm_cli", side_effect=fake), \
                contextlib.redirect_stdout(io.StringIO()):
            contexto._drenar_cbm(self.p)
        self.assertEqual(llamadas, ["index_repository"])
        self.assertEqual(contexto._cbm_estado(self.p)["pendientes"], {})

    def test_estado_expone_el_pendiente_sin_llamar_al_daemon(self):
        a = self._repo("a")
        self._declarar(a)
        self._correr(self._cae)
        with mock.patch.object(contexto, "_cbm_cli") as m:
            e = contexto.estado_contexto(self.p)
        m.assert_not_called()
        self.assertEqual(set(e["cbm_pendientes"]), {"a"})
        # cbm no vence el brief ni el vault: la frescura es la misma sin pendiente
        contexto._cbm_estado_path(self.p).unlink()
        sin = contexto.estado_contexto(self.p)
        self.assertEqual((e["fresco"], e["vencidas"]), (sin["fresco"], sin["vencidas"]))
        self.assertEqual(sin["cbm_pendientes"], {})
        texto = "\n".join(contexto.lineas_cbm_pendiente(e["cbm_pendientes"]))
        self.assertIn("No lo reintentes a mano", texto)
        self.assertIn("daemon stop", texto)

    def test_pendiente_viejo_no_se_anuncia_si_cbm_ya_no_esta(self):
        a = self._repo("a")
        self._declarar(a)
        self._correr(self._cae)
        with mock.patch.object(contexto.shutil, "which", return_value=None):
            self.assertEqual(contexto.estado_contexto(self.p)["cbm_pendientes"], {})
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1"}):
            self.assertEqual(contexto.estado_contexto(self.p)["cbm_pendientes"], {})

    def test_sello_ilegible_no_tumba_el_refresco(self):
        a = self._repo("a")
        self._declarar(a)
        f = contexto._cbm_estado_path(self.p)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("{no es json")
        parte, _ = self._correr(self._indexa)
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])


    def test_al_quedar_pendiente_deja_la_foto_de_la_maquina(self):
        a, b = self._repo("a"), self._repo("b")
        self._declarar(a, b)
        self._correr(self._cae)
        est = contexto._cbm_estado(self.p)
        self.assertEqual(len(est["diagnosticos"]), 1)            # una por corrida, no por raiz
        self.assertEqual(est["diagnosticos"][0]["raiz"], "a")
        for v in est["pendientes"].values():
            self.assertEqual(v["diagnostico"]["sesiones_cortadas"], 9)
        texto = "\n".join(contexto.lineas_cbm_pendiente(contexto.estado_contexto(self.p)["cbm_pendientes"]))
        self.assertIn("Al fallar: 9 sesiones cbm (9 cortadas), carga 2.5, swap 4443 MB", texto)

    def test_el_historial_de_fotos_esta_acotado(self):
        a = self._repo("a")
        self._declarar(a)
        for _ in range(25):
            self._correr(self._cae)
        self.assertEqual(len(contexto._cbm_estado(self.p)["diagnosticos"]), 20)

    def test_un_indexado_exitoso_no_toma_fotos(self):
        a = self._repo("a")
        self._declarar(a)
        self._correr(self._indexa)
        self.assertEqual(contexto._cbm_estado(self.p).get("diagnosticos", []), [])


class CbmDaemonSinSocketTests(_CbmBase):
    """El daemon vive pero su socket desaparecio: ningun cliente conecta y reintentar
    solo gasta 30 s por intento. Se detecta antes de llamarlo y se dice el remedio."""

    def _sin_socket(self, pids=(4242,)):
        m = mock.patch.object(contexto, "_cbm_daemon_sin_socket", return_value=list(pids))
        m.start()
        self.addCleanup(m.stop)

    def test_no_llama_al_daemon_ni_espera_y_queda_pendiente_con_la_causa(self):
        a, b = self._repo("a"), self._repo("b")
        self._declarar(a, b)
        self._sin_socket()
        parte, llamadas = self._correr(self._indexa)
        self.assertEqual(llamadas, [])                       # ni un intento de 30 s
        self.sleep.assert_not_called()
        self.assertEqual(parte["fallos"], [])
        self.assertEqual(set(parte["cbm"]["pendientes"]), {"a", "b"})
        for v in parte["cbm"]["pendientes"].values():
            self.assertEqual(v["causa"], contexto.CAUSA_SIN_SOCKET)
            self.assertIn("4242", v["motivo"])
            self.assertEqual(v["diagnostico"][contexto.CAUSA_SIN_SOCKET], [4242])
        self.assertIn("--reiniciar-daemon", parte["cbm"]["accion"])
        self.assertNotIn("se reintenta solo", parte["cbm"]["accion"])

    def test_el_aviso_dice_que_no_se_arregla_solo_y_que_no_lo_reinicie_el_agente(self):
        a = self._repo("a")
        self._declarar(a)
        self._sin_socket()
        parte, _ = self._correr(self._indexa)
        texto = "\n".join(contexto.lineas_cbm_pendiente(parte["cbm"]["pendientes"]))
        self.assertIn("pid 4242", texto)
        self.assertIn("NO se arregla solo", texto)
        self.assertIn("persona usuaria", texto)
        self.assertIn("limpiar-cbm --reiniciar-daemon", texto)
        self.assertNotIn("El arnes lo reintenta solo", texto)

    def test_sin_el_problema_el_aviso_y_el_flujo_no_cambian(self):
        a = self._repo("a")
        self._declarar(a)
        parte, llamadas = self._correr(self._cae)            # ocupado, no sin socket
        self.assertEqual([t for t, _ in llamadas].count("index_repository"), 3)
        for v in parte["cbm"]["pendientes"].values():
            self.assertNotIn("causa", v)
        texto = "\n".join(contexto.lineas_cbm_pendiente(parte["cbm"]["pendientes"]))
        self.assertIn("El arnes lo reintenta solo", texto)
        self.assertNotIn("reiniciar-daemon", texto)

    def test_si_falla_tras_reintentar_y_el_daemon_resulta_sin_socket_se_dice_igual(self):
        a = self._repo("a")
        self._declarar(a)
        # el chequeo previo no lo vio (el socket se perdio durante los intentos)...
        with mock.patch.object(contexto, "_cbm_diagnostico",
                               return_value={**self.foto, contexto.CAUSA_SIN_SOCKET: [77]}):
            parte, llamadas = self._correr(self._cae)
        self.assertEqual([t for t, _ in llamadas].count("index_repository"), 3)
        v = next(iter(parte["cbm"]["pendientes"].values()))
        self.assertEqual(v["causa"], contexto.CAUSA_SIN_SOCKET)
        self.assertIn("--reiniciar-daemon", parte["cbm"]["accion"])

    def test_el_enfriamiento_no_frena_este_caso_y_en_cuanto_lo_reinician_indexa(self):
        a = self._repo("a")
        self._declarar(a)
        self._sin_socket()
        self._correr(self._indexa)
        salida = io.StringIO()
        with mock.patch.object(contexto, "_cbm_cli") as m, contextlib.redirect_stdout(salida):
            contexto._drenar_cbm(self.p)                      # recien fallo, pero re-mira
        m.assert_not_called()                                 # sigue sin socket: no lo llama
        self.assertNotIn("en espera", salida.getvalue())

        contexto._cbm_daemon_sin_socket.return_value = []     # lo reiniciaron
        with mock.patch.object(contexto, "_cbm_cli", return_value=(0, self.OK)) as m:
            with contextlib.redirect_stdout(io.StringIO()):
                contexto._drenar_cbm(self.p)
        self.assertEqual(m.call_count, 1)                     # sin esperar los 10 min
        self.assertEqual(contexto._cbm_estado(self.p)["pendientes"], {})

    def test_sin_nada_que_indexar_no_mira_los_procesos(self):
        a = self._repo("a")
        self._declarar(a)
        self._correr(self._indexa)                            # indexa y sella HEAD
        with mock.patch.object(contexto, "_cbm_daemon_sin_socket") as m:
            parte, llamadas = self._correr(self._indexa)      # al dia: no hay plan
        m.assert_not_called()
        self.assertEqual(parte["cbm"]["al_dia"], ["a"])


class CbmDaemonSinSocketEstadoTests(_CbmBase):
    """Al arrancar la sesion (estado) se ve el daemon sin socket aunque ningun cierre
    haya quedado pendiente; y lo medido AHORA manda sobre un pendiente viejo."""

    def _sin_socket(self, pids):
        m = mock.patch.object(contexto, "_cbm_daemon_sin_socket", return_value=list(pids))
        m.start()
        self.addCleanup(m.stop)

    def test_estado_lo_expone_sin_necesidad_de_un_pendiente(self):
        self._sin_socket([4242])
        e = contexto.estado_contexto(self.p)
        self.assertEqual(e["cbm_daemon_sin_socket"], [4242])
        self.assertEqual(e["cbm_pendientes"], {})
        self.assertFalse(e["vencidas"] and "cbm" in e["vencidas"])   # no vence el contexto

    def test_apagado_o_sin_binario_no_mira_los_procesos(self):
        with mock.patch.object(contexto, "_cbm_daemon_sin_socket") as m:
            with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1"}):
                self.assertEqual(contexto.estado_contexto(self.p)["cbm_daemon_sin_socket"], [])
            with mock.patch.object(contexto.shutil, "which", return_value=None):
                self.assertEqual(contexto.estado_contexto(self.p)["cbm_daemon_sin_socket"], [])
        m.assert_not_called()

    def test_aviso_sin_pendientes_usa_el_formato_de_alerta(self):
        lineas = contexto.lineas_cbm_pendiente({}, [4242])
        self.assertTrue(lineas[0].startswith("[!]  El daemon cbm (pid 4242)"))
        self.assertIn("limpiar-cbm --reiniciar-daemon", "\n".join(lineas))
        self.assertNotIn("cbm pendiente", "\n".join(lineas))

    def test_lo_medido_ahora_manda_sobre_un_pendiente_viejo(self):
        a = self._repo("a")
        self._declarar(a)
        self._sin_socket([4242])
        parte, _ = self._correr(self._indexa)                 # deja un pendiente con la causa
        pend = parte["cbm"]["pendientes"]
        self.assertIn("pid 4242", "\n".join(contexto.lineas_cbm_pendiente(pend)))   # cierre: la foto
        # ya lo reiniciaron: el estado en vivo dice que no hay daemon sin socket
        texto = "\n".join(contexto.lineas_cbm_pendiente(pend, []))
        self.assertNotIn("NO se arregla solo", texto)         # la historia (motivo) queda, la orden no
        self.assertNotIn("reiniciar-daemon", texto)
        self.assertIn("El arnes lo reintenta solo", texto)
        # y si el daemon NUEVO se quedo sin socket, manda el pid nuevo
        self.assertIn("pid 9", "\n".join(contexto.lineas_cbm_pendiente(pend, [9])))

    def test_sin_nada_no_dice_nada(self):
        self.assertEqual(contexto.lineas_cbm_pendiente({}, []), [])
        self.assertEqual(contexto.lineas_cbm_pendiente({}), [])

    def test_cmd_estado_imprime_el_aviso(self):
        self._sin_socket([4242])
        salida = io.StringIO()
        with mock.patch.object(contexto, "paths", return_value=self.p), \
                contextlib.redirect_stdout(salida):
            contexto.cmd_estado(mock.Mock(json=False))
        self.assertIn("El daemon cbm (pid 4242) esta vivo pero su socket ya no existe",
                      salida.getvalue())


class CbmDiagnosticoTests(unittest.TestCase):
    """La foto es telemetria: barata, sin tocar el daemon y sin tumbar el refresco."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = mock.patch.dict(os.environ, {"CBM_CACHE_DIR": self.tmp.name})
        env.start()
        self.addCleanup(env.stop)
        import cbm_procesos
        self.cp = cbm_procesos
        logs = Path(self.tmp.name) / "logs"
        logs.mkdir()
        (logs / "cbm-daemon.log").write_text(
            "x\n" * 50 + "level=info msg=watcher.changed p=1\n" * 3
            + "level=info msg=daemon.start v=1\n" + "level=warn msg=ui.unavailable\n" * 2)

    def _procs(self):
        return [{"pid": 1, "rol": "sesion", "rss_mb": 1.5}, {"pid": 2, "rol": "sesion", "rss_mb": 1.5},
                {"pid": 3, "rol": "worker", "rss_mb": 430.0}]

    def test_reune_procesos_enlaces_log_carga_y_swap(self):
        sysctl = mock.Mock(stdout="total = 6144.00M  used = 4443.81M  free = 1700.19M  (encrypted)")
        with mock.patch.object(self.cp, "leer_procesos", return_value=(self._procs(), {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value={1}) as enl, \
                mock.patch.object(contexto.os, "getloadavg", return_value=(2.54, 2.0, 1.8)), \
                mock.patch.object(contexto.sys, "platform", "darwin"), \
                mock.patch.object(contexto.subprocess, "run", return_value=sysctl):
            d = contexto._cbm_diagnostico()
        self.assertEqual(d["procesos"], {"sesion": 2, "worker": 1})
        self.assertEqual(d["rss_cbm_mb"], 433)
        self.assertEqual(d["sesiones_cortadas"], 1)
        enl.assert_called_once_with([1, 2])                       # solo las sesiones
        self.assertEqual(d["log_64KB"], {"watcher.changed": 3, "daemon.start": 1, "ui.unavailable": 2})
        self.assertEqual(d["carga"], [2.5, 2.0, 1.8])
        self.assertEqual(d["swap_usado_mb"], 4444)

    def test_sobrevive_a_cualquier_fallo_de_medicion(self):
        with mock.patch.object(self.cp, "leer_procesos", side_effect=OSError("sin ps")), \
                mock.patch.object(contexto.os, "getloadavg", side_effect=OSError), \
                mock.patch.object(contexto.sys, "platform", "darwin"), \
                mock.patch.object(contexto.subprocess, "run", side_effect=OSError("sin sysctl")):
            d = contexto._cbm_diagnostico()
        self.assertEqual(list(d), ["at"])                         # solo la marca de tiempo

    def test_sin_log_no_falla(self):
        (Path(self.tmp.name) / "logs" / "cbm-daemon.log").unlink()
        with mock.patch.object(self.cp, "leer_procesos", return_value=(self._procs(), {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value=set()), \
                mock.patch.object(contexto.sys, "platform", "linux"):
            d = contexto._cbm_diagnostico()
        self.assertNotIn("log_64KB", d)
        self.assertEqual(d["sesiones_cortadas"], 0)

    def test_marca_el_daemon_sin_socket_y_no_lo_inventa(self):
        procs = self._procs() + [{"pid": 4, "rol": "daemon", "rss_mb": 2.0, "ppid": 1}]
        with mock.patch.object(self.cp, "leer_procesos", return_value=(procs, {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value=set()), \
                mock.patch.object(self.cp, "daemon_sin_socket", return_value=[4]) as det, \
                mock.patch.object(contexto.sys, "platform", "linux"):
            d = contexto._cbm_diagnostico()
        self.assertEqual(d[contexto.CAUSA_SIN_SOCKET], [4])
        det.assert_called_once()
        with mock.patch.object(self.cp, "leer_procesos", return_value=(procs, {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value=set()), \
                mock.patch.object(self.cp, "daemon_sin_socket", return_value=[]), \
                mock.patch.object(contexto.sys, "platform", "linux"):
            self.assertNotIn(contexto.CAUSA_SIN_SOCKET, contexto._cbm_diagnostico())

    def test_con_daemon_sin_socket_guarda_la_huella_del_directorio(self):
        procs = self._procs() + [{"pid": 4, "rol": "daemon", "rss_mb": 2.0, "ppid": 1,
                                  "etime": "06-11:23:50"}]
        huella = {"dir": "/private/tmp/cbm-daemon-501", "dir_mtime": "2026-10-28T00:49:24-0300",
                  "entradas": [{"n": "x.lifetime.lock", "ino": 71637393, "mtime": "2026-10-28T00:49:24-0300"}]}
        with mock.patch.object(self.cp, "leer_procesos", return_value=(procs, {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value=set()), \
                mock.patch.object(self.cp, "huella_runtime", return_value=huella) as h, \
                mock.patch.object(contexto.sys, "platform", "linux"):
            d = contexto._cbm_diagnostico([4])
        h.assert_called_once_with(4)
        self.assertEqual(d["runtime_dir"], huella)
        self.assertEqual(d["daemon_desde"], "06-11:23:50")
        resumen = contexto._resumen_diagnostico(d)
        self.assertIn("carpeta del daemon cambio por ultima vez 2026-10-28T00:49:24", resumen)
        self.assertIn("vivo desde hace 06-11:23:50", resumen)

    def test_sin_el_problema_no_se_guarda_huella(self):
        with mock.patch.object(self.cp, "leer_procesos", return_value=(self._procs(), {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value=set()), \
                mock.patch.object(self.cp, "daemon_sin_socket", return_value=[]), \
                mock.patch.object(self.cp, "huella_runtime") as h, \
                mock.patch.object(contexto.sys, "platform", "linux"):
            d = contexto._cbm_diagnostico()
        h.assert_not_called()
        self.assertNotIn("runtime_dir", d)

    def test_si_ya_se_midio_no_vuelve_a_mirar_los_sockets(self):
        with mock.patch.object(self.cp, "leer_procesos", return_value=(self._procs(), {})), \
                mock.patch.object(self.cp, "enlaces_cortados", return_value=set()), \
                mock.patch.object(self.cp, "daemon_sin_socket") as det, \
                mock.patch.object(contexto.sys, "platform", "linux"):
            d = contexto._cbm_diagnostico([9])
        det.assert_not_called()
        self.assertEqual(d[contexto.CAUSA_SIN_SOCKET], [9])


def _salida(dirs, truncado=False):
    """Lo que devuelve `index_repository`: el status y lo que excluyo por diseno."""
    return json.dumps({"status": "indexed", "nodes": 5, "edges": 4,
                       "excluded": {"dirs": dirs, "count": len(dirs), "truncated": truncado}})


class CbmNodeModulesTests(_CbmBase):
    """node_modules no se indexa ni en cbm ni en graphify: el arnes lo vigila.

    Ambas herramientas lo excluyen por diseno (comprobado: raiz y anidado, con y sin
    .gitignore, y cbm ni siquiera deja re-incluirlo con `!node_modules/`). El vigilante
    existe para que una version nueva que lo rompa no pase en silencio.
    """

    def _con(self, salida, node_modules=("node_modules",)):
        a = self._repo("a")
        for nm in node_modules:
            (a / nm).mkdir(parents=True)
            (a / nm / "x.js").write_text("function x(){}\n")
        self._declarar(a)
        return self._correr(lambda tool, n: (0, salida))[0]

    def test_cbm_excluyo_node_modules_no_hay_fallo(self):
        parte = self._con(_salida(["node_modules", ".git"]))
        self.assertEqual(parte["fallos"], [])
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])

    def test_si_cbm_lo_indexara_se_ve_como_fallo_y_dice_que_hacer(self):
        parte = self._con(_salida([".git"]))
        self.assertEqual(len(parte["fallos"]), 1)
        self.assertIn("cbm no excluyo node_modules", parte["fallos"][0])
        self.assertIn(".cbmignore", parte["fallos"][0])
        self.assertEqual(parte["cbm"]["indexadas"], ["a"])       # se indexo; el aviso es aparte

    def test_node_modules_anidado_de_un_monorepo(self):
        nm = ("packages/web/node_modules",)
        self.assertEqual(self._con(_salida(["packages/web/node_modules", ".git"]), nm)["fallos"], [])

    def test_node_modules_anidado_no_excluido_es_fallo(self):
        parte = self._con(_salida([".git"]), ("packages/web/node_modules",))
        self.assertEqual(len(parte["fallos"]), 1)

    def test_lista_truncada_sin_node_modules_no_afirma_nada(self):
        # excluded.dirs viene recortada (count 9, 5 mostradas): ausencia no es prueba
        self.assertEqual(self._con(_salida(["dist", ".angular"], truncado=True))["fallos"], [])

    def test_sin_dato_de_exclusion_no_afirma_nada(self):
        self.assertEqual(self._con('{"status":"indexed"}')["fallos"], [])

    def test_dato_de_exclusion_con_otra_forma_no_afirma_nada(self):
        self.assertEqual(self._con('{"status":"indexed","excluded":"node_modules"}')["fallos"], [])

    def test_raiz_sin_node_modules_no_se_vigila(self):
        a = self._repo("a")
        self._declarar(a)
        parte = self._correr(lambda tool, n: (0, _salida([".git"])))[0]
        self.assertEqual(parte["fallos"], [])

    def test_busqueda_de_node_modules_es_acotada_y_no_entra_en_git(self):
        r = Path(self.tmp.name) / "r"
        (r / "a" / "b" / "c" / "d" / "e" / "node_modules").mkdir(parents=True)   # nivel 6
        (r / ".git" / "node_modules").mkdir(parents=True)
        (r / "graphify-out" / "node_modules").mkdir(parents=True)
        self.assertFalse(contexto._tiene_node_modules(r))
        (r / "a" / "node_modules").mkdir()                                       # nivel 2
        self.assertTrue(contexto._tiene_node_modules(r))


class GrafoNodeModulesTests(unittest.TestCase):
    """graphify: un grafo con nodos de node_modules no cuenta como actualizado."""

    def _grafo(self, *archivos):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        g = Path(tmp.name) / "graph.json"
        g.write_text(json.dumps({"nodes": [{"id": i, "source_file": a} if a else {"id": i}
                                           for i, a in enumerate(archivos)] + ["no-es-un-nodo"],
                                 "links": []}))
        return g

    def test_grafo_limpio_es_utilizable(self):
        ok, motivo = contexto._grafo_utilizable(self._grafo("src/app.ts", "projects/web/src/a.ts", None))
        self.assertTrue(ok, motivo)

    def test_nodos_en_node_modules_a_cualquier_profundidad_no_son_utilizables(self):
        for ruta in ("node_modules/lodash/index.js", "projects/web/node_modules/dep/a.js",
                     "projects\\web\\node_modules\\dep\\a.js"):
            ok, motivo = contexto._grafo_utilizable(self._grafo("src/app.ts", ruta))
            self.assertFalse(ok, ruta)
            self.assertIn("node_modules", motivo)
            self.assertIn(".graphifyignore", motivo)

    def test_no_confunde_nombres_parecidos(self):
        ok, motivo = contexto._grafo_utilizable(self._grafo(
            "src/node_modules_helper.ts", "src/my_node_modules/a.ts", "docs/node_modules.md"))
        self.assertTrue(ok, motivo)

    def test_refrescar_lo_reporta_como_fallo_y_no_sella_la_raiz(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name) / "front"
        (root / "harness" / "progress").mkdir(parents=True)
        g = root / "graphify-out" / "graph.json"
        g.parent.mkdir(parents=True)
        g.write_text(json.dumps({"nodes": [{"id": 1, "source_file": "node_modules/x/a.js"}]}))
        p = comun.paths(root)
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1"}), \
                mock.patch.object(contexto.shutil, "which", return_value="/x"), \
                mock.patch.object(contexto, "_run", return_value=(0, "")), \
                contextlib.redirect_stdout(io.StringIO()):
            parte = contexto.refrescar(p, forzar=True, con_vault=False, con_hub=False)
        self.assertEqual(parte["actualizadas"], [])
        self.assertTrue(any("node_modules" in x for x in parte["fallos"]), parte["fallos"])
        self.assertFalse((g.parent / contexto.SELLO_VERIFICADO).exists())


class GraphifyMultiRepoYCbmPermanenteTests(unittest.TestCase):
    """Multi-repo sin grafos.json, contaminacion *-wt/, error pre-coordination y brief."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "proyecto"
        (self.root / "harness" / "progress").mkdir(parents=True)
        (self.root / "docs").mkdir()
        (self.root / "harness" / "feature_list.json").write_text(json.dumps({
            "project": "demo", "rules": {"require_docs_al_dia": False},
            "features": [{"id": 1, "name": "Cobro", "status": "todo", "microservicios": ["ms-a"]}],
        }), encoding="utf-8")
        (self.root / "docs" / "spec-feature-1-cobro.md").write_text(
            "# Spec - Feature #1: Cobro\n\nEstado: draft\n\n- AC-1: cobra `verificar: true`\n",
            encoding="utf-8")

    def _clon(self, nombre: str) -> Path:
        r = self.root / nombre
        (r / ".git").mkdir(parents=True)
        return r

    def test_init_grafos_detecta_subrepos_reales_y_excluye_wt_y_enlaces(self):
        self._clon("ms-a")
        self._clon("ms-b")
        wt = self.root / "ms-a-wt"
        (wt / ".git").mkdir(parents=True)
        externo = Path(self.tmp.name) / "infra-ext"
        (externo / ".git").mkdir(parents=True)
        (self.root / "gcp-infra").symlink_to(externo, target_is_directory=True)

        p = comun.paths(self.root)
        cfg = contexto.construir_grafos_config(p)
        self.assertEqual([r["nombre"] for r in cfg["raices"]], ["ms-a", "ms-b"])
        self.assertEqual(cfg["combinado"], "graphify-out/merged-graph.json")

        cfg_con_enlaces = contexto.construir_grafos_config(p, incluir_enlaces=True)
        self.assertIn("gcp-infra", [r["nombre"] for r in cfg_con_enlaces["raices"]])

        with mock.patch.object(contexto, "paths", return_value=p), \
                contextlib.redirect_stdout(io.StringIO()):
            contexto.cmd_init_grafos(Namespace(
                dry_run=False, forzar=False, incluir_raiz=False,
                incluir_enlaces=False, raices=[], max_horas=12))
        self.assertTrue(p["grafos"].is_file())
        leido = json.loads(p["grafos"].read_text(encoding="utf-8"))
        self.assertEqual([r["nombre"] for r in leido["raices"]], ["ms-a", "ms-b"])

    def test_grafo_con_worktrees_o_sin_subrepos_falla_utilizable(self):
        g = self.root / "graphify-out" / "graph.json"
        g.parent.mkdir(parents=True)
        g.write_text(json.dumps({
            "nodes": [{"id": 1, "source_file": "front-wt/1-feat/src/app.ts"}],
            "links": [],
        }), encoding="utf-8")
        ok, motivo = contexto._grafo_utilizable(g)
        self.assertFalse(ok)
        self.assertIn("worktrees (*-wt)", motivo)
        self.assertIn("init-grafos", motivo)

        g.write_text(json.dumps({
            "nodes": [{"id": 1, "source_file": "docs/prd/PRD-master.md"}],
            "links": [],
        }), encoding="utf-8")
        ok2, motivo2 = contexto._grafo_utilizable(g, subrepos=["ms-a", "ms-b"])
        self.assertFalse(ok2)
        self.assertIn("sub-repos", motivo2)
        self.assertIn("ms-a", motivo2)

    def test_pre_coordination_daemon_es_permanente_con_remedio(self):
        msg = ("codebase-memory-mcp: CBM CLI could not start because an active "
               "pre-coordination or unverified CBM daemon is running. Close all CBM sessions and commands, then retry.")
        self.assertEqual(contexto._cbm_clasificar(1, msg), "permanente")
        p = comun.paths(self.root)
        parte = {"fallos": []}
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "", "HARNESS_CBM_ESPERA_S": "0"}), \
                mock.patch.object(contexto.shutil, "which", return_value="/x"), \
                mock.patch.object(contexto, "_rama_indexable", return_value=(True, "develop")), \
                mock.patch.object(contexto, "_cbm_cli", return_value=(1, msg)) as m_cli, \
                mock.patch.object(contexto.time, "sleep") as m_sleep:
            contexto.cbm_indexar(p, parte, verboso=False)
        self.assertEqual(m_cli.call_count, 1)
        m_sleep.assert_not_called()
        self.assertEqual(parte["cbm"]["pendientes"], {})
        self.assertTrue(any("daemon stop" in f for f in parte["fallos"]), parte["fallos"])

    def test_brief_expone_ruta_grafo_y_tools_mcp(self):
        self._clon("ms-a")
        p = comun.paths(self.root)
        buf = io.StringIO()
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CBM": "1", "HARNESS_SIN_HUB": "1"}), \
                mock.patch.object(contexto, "paths", return_value=p), \
                mock.patch.object(contexto, "_lecciones", return_value=[]), \
                contextlib.redirect_stdout(buf):
            contexto.cmd_brief(Namespace(feature="1", max_lineas=200, max_archivos=5,
                                         max_lecciones=5, con_reglas=False))
        out = buf.getvalue()
        self.assertIn("check_index_coverage", out)
        self.assertIn("graphify-mcp", out)
        self.assertIn("contexto.py init-grafos", out)

    def test_superficie_resuelve_repo_en_grafos_combinados_alias_y_filtra_vault(self):
        """Caso real Epsilon/Alfa: merge-graphs guarda rutas relativas a cada servicio
        (`internal/...`) y el nombre en `node['repo']`. Antes superficie() devolvia
        solo docs/vault/servicios/*.md y 0 archivos de codigo."""
        nodes = [
            {"id": "a", "repo": "ms-order-service", "source_file": "internal/order/domain/order.go"},
            {"id": "b", "repo": "ms-order-service", "source_file": "internal/order/app/service.go"},
            {"id": "c", "repo": "Epsilon", "source_file": "projects/admin/src/app/orders.ts"},
            {"id": "v1", "repo": "Epsilon", "source_file": "docs/vault/servicios/ms-order-service.md"},
            {"id": "v2", "repo": "Epsilon", "source_file": "docs/vault/features/Feature-1.md"},
        ]
        links = [
            {"source": "b", "target": "a", "relation": "calls"},
            {"source": "c", "target": "b", "relation": "calls"},
            {"source": "v1", "target": "v2", "relation": "references"},
        ]
        s = contexto.superficie(_grafo(nodes, links), ["ms-order-service"],
                                alias_repos={"Epsilon": "front-portal"})
        archivos = dict(s["archivos"])
        self.assertEqual(archivos.get("ms-order-service/internal/order/app/service.go"), 2)
        self.assertNotIn("ADR/docs/vault/servicios/ms-order-service.md", archivos)
        self.assertNotIn("front-portal/docs/vault/servicios/ms-order-service.md", archivos)
        self.assertEqual(s["sin_match"], [])

        s_front = contexto.superficie(_grafo(nodes, links), ["front-portal"],
                                      alias_repos={"Epsilon": "front-portal"})
        self.assertIn("front-portal/projects/admin/src/app/orders.ts", dict(s_front["archivos"]))
        cruces = {(fs, ft, rel): n for (fs, ft, rel), n in s_front["cruces"]}
        self.assertIn(("front-portal/projects/admin/src/app/orders.ts",
                       "ms-order-service/internal/order/app/service.go", "calls"), cruces)

    def test_init_grafos_excluye_meta_repo_rider_con_slnx_sin_codigo_propio(self):
        """Caso real Rider/Alfa: la raiz tiene Alfa.local.slnx y sub-repos api/sync/web,
        sin codigo propio fuera de ellos."""
        (self.root / ".git").mkdir()
        (self.root / "Alfa.local.slnx").write_text("<Solution/>\n", encoding="utf-8")
        for sub in ("api", "sync", "web"):
            self._clon(sub)
        p = comun.paths(self.root)
        cfg = contexto.construir_grafos_config(p)
        self.assertEqual([r["nombre"] for r in cfg["raices"]], ["api", "sync", "web"])

    def test_init_grafos_incluye_raiz_si_tiene_codigo_propio(self):
        """Caso real WebStorm/ADR: la raiz es un repo Angular con projects/ propio."""
        (self.root / ".git").mkdir()
        (self.root / "angular.json").write_text("{}", encoding="utf-8")
        (self.root / "package.json").write_text(json.dumps({"dependencies": {"@angular/core": "22"}}), encoding="utf-8")
        (self.root / "projects" / "admin").mkdir(parents=True)
        self._clon("ms-a")
        p = comun.paths(self.root)
        cfg = contexto.construir_grafos_config(p)
        self.assertEqual([r["nombre"] for r in cfg["raices"]], [self.root.name, "ms-a"])

    def test_revisor_habilita_graphify_mcp_y_cbm(self):
        revisor = (SCRIPTS.parent / "agents" / "revisor.md").read_text(encoding="utf-8")
        self.assertIn("mcp__codebase-memory-mcp__*", revisor)
        self.assertIn("mcp__graphify__*", revisor)
        self.assertIn("check_index_coverage", revisor)


class ObsidianVaultMejorasTests(unittest.TestCase):
    """Tests de enlaces nuevos, hallazgos, --con-grafo-obsidian y sync en gates rapidos."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "proj"
        (self.root / "harness" / "progress").mkdir(parents=True)
        (self.root / "docs" / "prd").mkdir(parents=True)
        (self.root / "docs" / "vault").mkdir(parents=True)
        (self.root / "harness" / "feature_list.json").write_text(json.dumps({
            "project": "proj",
            "rules": {"require_docs_al_dia": False},
            "features": [{
                "id": 1, "name": "Pagos", "status": "in_progress", "modo": "pair",
                "microservicios": ["ms-pagos"], "prd": "docs/prd/PRD-master.md",
            }],
            "hallazgos": [
                {"id": "H-1", "feature": 1, "texto": "Falta timeout", "estado": "abierto"},
                {"id": "H-2", "feature": 1, "texto": "Log duplicado", "estado": "resuelto", "como": "AC-1"},
                {"id": "H-3", "feature": None, "texto": "Bajar deuda CSS", "estado": "abierto"},
            ],
        }), encoding="utf-8")
        (self.root / "docs" / "prd" / "PRD-master.md").write_text("# PRD\n", encoding="utf-8")
        (self.root / "docs" / "sdd.md").write_text("# SDD\n", encoding="utf-8")
        (self.root / "docs" / "spec-feature-1-pagos.md").write_text(
            "# Spec - Feature #1: Pagos\n\nEstado: approved\n\n- AC-1: paga `verificar: true`\n",
            encoding="utf-8")
        (self.root / "docs" / "tests-1.md").write_text("- AC-1: test_pago\n", encoding="utf-8")
        (self.root / "docs" / "verify-1.md").write_text("# Verify\n", encoding="utf-8")
        self.p = comun.paths(self.root)

    def test_vault_enlaza_tests_verify_prd_sdd_y_hallazgos(self):
        import vault
        vault.construir(self.p, silencioso=True)
        nota_f = (self.root / "docs" / "vault" / "features" / "Feature-1.md").read_text(encoding="utf-8")
        self.assertIn("modo: pair", nota_f)
        self.assertIn("Tests (pair): [[tests-1]]", nota_f)
        self.assertIn("Verify: [[verify-1]]", nota_f)
        self.assertIn("PRD: [[prd/PRD-master|PRD-master]]", nota_f)
        self.assertIn("SDD: [[sdd]]", nota_f)
        self.assertIn("- [ ] **H-1**: Falta timeout", nota_f)
        self.assertIn("- [x] **H-2**: Log duplicado — _AC-1_", nota_f)

        indice = (self.root / "docs" / "vault" / "Indice.md").read_text(encoding="utf-8")
        self.assertIn("Hallazgos abiertos: 2", indice)
        self.assertIn("## Hallazgos abiertos", indice)
        self.assertIn("**H-1**", indice)
        self.assertIn("**H-3** (proyecto)", indice)
        self.assertIn("[[prd/PRD-master|PRD-master]]", indice)
        self.assertIn("[[sdd]]", indice)

    def test_vault_con_grafo_obsidian_delega_a_graphify(self):
        import vault
        g = self.root / "graphify-out" / "graph.json"
        g.parent.mkdir(parents=True)
        g.write_text(json.dumps({"nodes": [{"id": "a"}], "links": []}), encoding="utf-8")
        ok = mock.Mock(returncode=0, stdout="ok", stderr="")
        with mock.patch.object(vault.shutil, "which", return_value="/usr/local/bin/graphify"), \
                mock.patch.object(vault.subprocess, "run", return_value=ok) as m_run:
            res = vault.construir(self.p, con_grafo_obsidian=True, silencioso=True)
        self.assertIsNotNone(res["grafo_obsidian"])
        cmd = m_run.call_args.args[0]
        self.assertEqual(cmd[:3], ["graphify", "export", "obsidian"])
        self.assertEqual(m_run.call_args.kwargs.get("stdin"), vault.subprocess.DEVNULL)

    def test_sincronizar_rapido_respeta_env_y_actualiza_vault(self):
        import vault
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": "1"}):
            self.assertFalse(vault.sincronizar_rapido(self.p))
            self.assertFalse((self.root / "docs" / "vault" / "Indice.md").exists())
        with mock.patch.dict(os.environ, {"HARNESS_SIN_CONTEXTO": ""}):
            self.assertTrue(vault.sincronizar_rapido(self.p))
            self.assertTrue((self.root / "docs" / "vault" / "Indice.md").exists())

    def test_vault_vencido_detecta_tests_verify_y_sdd(self):
        import vault
        vault.construir(self.p, silencioso=True)
        indice = self.root / "docs" / "vault" / "Indice.md"
        viejo = time.time() - 600
        os.utime(indice, (viejo, viejo))
        for f in (self.root / "harness" / "feature_list.json",
                  self.root / "docs" / "prd" / "PRD-master.md",
                  self.root / "docs" / "sdd.md",
                  self.root / "docs" / "spec-feature-1-pagos.md",
                  self.root / "docs" / "tests-1.md",
                  self.root / "docs" / "verify-1.md"):
            os.utime(f, (viejo - 60, viejo - 60))
        self.assertFalse(contexto._vault_vencido(self.p))
        ahora = time.time()
        os.utime(self.root / "docs" / "tests-1.md", (ahora, ahora))
        self.assertTrue(contexto._vault_vencido(self.p))
