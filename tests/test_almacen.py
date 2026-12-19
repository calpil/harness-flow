"""El estado del arnes en Firestore (almacen.py, estado_remoto.py).

Decisiones del usuario (2026-12-10): todo lo de harness/ vive en Firestore,
agrupado por proyecto; en la carpeta queda solo el marcador harness/proyecto.toml;
sin acceso los gates fallan con un mensaje claro; cada escritura deja historial.

Estos tests usan el Firestore falso en archivo (`HARNESS_FIRESTORE_FALSO`), que
implementa el mismo puerto que el adaptador real. Fijan:

1. El backlog vuelve igual de lo que se guardo (orden, unicode, listas anidadas),
   una ficha por feature, y lo que pasa de 1 MiB va comprimido y en trozos.
2. Solo se escribe lo que cambio, y nunca encima del cambio de otro proceso sobre
   la misma feature (ErrorConflicto). Un cambio en otra feature no choca.
3. Cada escritura deja historial: quien, comando y que campos cambiaron.
4. RutaRemota se comporta como Path para lo que el arnes usa, y lo que no imita
   falla en voz alta (TypeError), en vez de escribir un archivo local.
5. Sin marcador nada cambia; con marcador, find_root y paths van a Firestore, y un
   worktree viejo sigue al marcador de la raiz principal.
6. migrar sube todo, verifica byte a byte, deja el marcador y mueve lo local a un
   respaldo. Si la verificacion falla, no toca nada local.
7. Sin acceso, un gate falla con exit!=0 y dice que comando corre para reconectar.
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
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))

import almacen  # noqa: E402
import comun  # noqa: E402
import estado_remoto  # noqa: E402

BACKLOG = {
    "project": "Demo",
    "rules": {"rama_base": "main", "require_docs_al_dia": False, "lista": [[1, 2], ["a", "b"]]},
    "features": [
        {"id": 1, "name": "cobro idempotente", "status": "todo", "kind": "feature",
         "acceptance": {"AC-1": "dado ñandú, cuando ↯, entonces ✓"}, "z": 1, "a": 2},
        {"id": "7b", "name": "vacia", "status": "done", "mediciones_destino": [[{"x": 1}]]},
    ],
}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.falso = self.tmp / "firestore.json"
        almacen.olvidar_estados()
        self.addCleanup(almacen.olvidar_estados)

    def estado(self, proyecto="Demo") -> almacen.EstadoProyecto:
        """Un proceso nuevo: sin nada en cache."""
        return almacen.EstadoProyecto(proyecto, "calpil", docs=almacen.DocsArchivoFalso(str(self.falso)))

    def crear(self, backlog=None, archivos=None) -> almacen.EstadoProyecto:
        e = self.estado()
        e.crear(json.loads(json.dumps(backlog or BACKLOG)), archivos or {})
        return self.estado()

    def docs(self) -> dict:
        return json.loads(self.falso.read_text(encoding="utf-8"))


class BacklogTests(Base):
    def test_vuelve_igual_de_lo_que_se_guardo_con_su_orden(self):
        e = self.crear()
        data = e.leer_backlog()
        self.assertEqual(BACKLOG, data)
        self.assertEqual(["project", "rules", "features"], list(data))
        self.assertEqual(["id", "name", "status", "kind", "acceptance", "z", "a"], list(data["features"][0]))
        self.assertEqual(["1", "7b"], [str(f["id"]) for f in data["features"]])

    def test_una_ficha_por_feature_agrupada_por_proyecto(self):
        self.crear()
        docs = self.docs()
        self.assertIn("harness-flow/Demo", docs)
        self.assertIn("harness-flow/Demo/features/1", docs)
        self.assertIn("harness-flow/Demo/features/7b", docs)
        ficha = docs["harness-flow/Demo/features/1"]
        self.assertEqual(("1", "cobro idempotente", "todo", 1), (ficha["id"], ficha["nombre"], ficha["estado"], ficha["rev"]))

    def test_lo_que_pasa_del_tope_va_comprimido_y_en_trozos(self):
        grande = {"id": 9, "name": "grande", "mediciones": ["x" * 1000 + str(i) for i in range(3000)]}
        with mock.patch.object(almacen, "TOPE", 50_000):
            e = self.crear({"project": "Demo", "rules": {}, "features": [grande]})
            ficha = self.docs()["harness-flow/Demo/features/9"]
            self.assertTrue(ficha["comprimido"])
            self.assertGreaterEqual(ficha["trozos"], 1)
            self.assertNotIn("datos_json", ficha)
            self.assertEqual(grande, e.leer_backlog()["features"][0])

    def test_solo_escribe_lo_que_cambio(self):
        e = self.crear()
        data = e.leer_backlog()
        data["features"][1]["status"] = "superseded"
        e.guardar_backlog(data)
        docs = self.docs()
        self.assertEqual(1, docs["harness-flow/Demo/features/1"]["rev"], "la feature que no cambio no se reescribe")
        self.assertEqual(2, docs["harness-flow/Demo/features/7b"]["rev"])

    def test_guardar_sin_cambios_no_escribe_nada(self):
        e = self.crear()
        antes = self.falso.read_text(encoding="utf-8")
        e.guardar_backlog(e.leer_backlog())
        self.assertEqual(antes, self.falso.read_text(encoding="utf-8"))

    def test_dos_procesos_que_cambian_la_misma_feature_chocan_y_el_segundo_no_escribe(self):
        self.crear()
        a, b = self.estado(), self.estado()
        da, db = a.leer_backlog(), b.leer_backlog()
        da["features"][0]["status"] = "in_progress"
        a.guardar_backlog(da)
        db["features"][0]["name"] = "otro nombre"
        with self.assertRaises(almacen.ErrorConflicto) as ctx:
            b.guardar_backlog(db)
        self.assertIn("feature #1", str(ctx.exception))
        self.assertIn("otro proceso la cambio", str(ctx.exception))
        f = self.estado().leer_backlog()["features"][0]
        self.assertEqual(("in_progress", "cobro idempotente"), (f["status"], f["name"]))

    def test_cambios_en_features_distintas_no_chocan(self):
        self.crear()
        a, b = self.estado(), self.estado()
        da, db = a.leer_backlog(), b.leer_backlog()
        da["features"][0]["status"] = "in_progress"
        db["features"][1]["name"] = "renombrada"
        a.guardar_backlog(da)
        b.guardar_backlog(db)
        fs = self.estado().leer_backlog()["features"]
        self.assertEqual(("in_progress", "renombrada"), (fs[0]["status"], fs[1]["name"]))

    def test_guardar_dos_veces_el_mismo_objeto_no_choca_consigo_mismo(self):
        e = self.crear()
        data = e.leer_backlog()
        data["features"][0]["status"] = "in_progress"
        e.guardar_backlog(data)
        data["features"][0]["status"] = "done"
        e.guardar_backlog(data)
        self.assertEqual("done", self.estado().leer_backlog()["features"][0]["status"])

    def test_una_copia_vieja_choca_aunque_el_mismo_proceso_haya_releido(self):
        """La base va con el objeto: guardar lo leido antes no pisa lo que se guardo despues."""
        e = self.crear()
        vieja = e.leer_backlog()
        nueva = e.leer_backlog()
        nueva["features"][0]["status"] = "in_progress"
        e.guardar_backlog(nueva)
        vieja["features"][0]["status"] = "blocked"
        with self.assertRaises(almacen.ErrorConflicto):
            e.guardar_backlog(vieja)

    def test_agregar_y_borrar_features(self):
        e = self.crear()
        data = e.leer_backlog()
        data["features"] = [data["features"][0], {"id": 3, "name": "nueva", "status": "todo"}]
        e.guardar_backlog(data)
        self.assertNotIn("harness-flow/Demo/features/7b", self.docs())
        self.assertEqual(["1", "3"], [str(f["id"]) for f in self.estado().leer_backlog()["features"]])

    def test_dos_procesos_que_crean_la_misma_feature_chocan(self):
        self.crear()
        a, b = self.estado(), self.estado()
        da, db = a.leer_backlog(), b.leer_backlog()
        da["features"].append({"id": 3, "name": "de a"})
        db["features"].append({"id": 3, "name": "de b"})
        a.guardar_backlog(da)
        with self.assertRaises(almacen.ErrorConflicto) as ctx:
            b.guardar_backlog(db)
        self.assertIn("otro proceso la creo", str(ctx.exception))

    def test_la_configuracion_del_backlog_tambien_se_protege(self):
        self.crear()
        a, b = self.estado(), self.estado()
        da, db = a.leer_backlog(), b.leer_backlog()
        da["rules"]["rama_base"] = "develop"
        db["rules"]["rama_base"] = "trunk"
        a.guardar_backlog(da)
        with self.assertRaises(almacen.ErrorConflicto):
            b.guardar_backlog(db)

    def test_un_proyecto_que_ya_existe_no_se_pisa(self):
        self.crear()
        with self.assertRaises(almacen.ErrorAlmacen):
            self.estado().crear(BACKLOG, {})


class TandasTests(unittest.TestCase):
    def test_una_tanda_no_pasa_de_500_escrituras_ni_de_10_mib(self):
        trozo = {"datos": b"x" * 900_000}
        tandas = list(almacen.tandas([(f"a/b/trozos/{i}", trozo) for i in range(40)]))
        self.assertTrue(all(sum(almacen._peso(d) for _, d in t) <= almacen.MAX_BYTES_TANDA for t in tandas))
        self.assertEqual(40, sum(len(t) for t in tandas))
        chicas = list(almacen.tandas([(f"a/b/f/{i}", {"x": 1}) for i in range(1000)]))
        self.assertTrue(all(len(t) <= 400 for t in chicas))
        self.assertEqual(1000, sum(len(t) for t in chicas))


class HistorialTests(Base):
    def test_cada_escritura_deja_quien_comando_y_que_campos_cambiaron(self):
        e = self.crear()
        data = e.leer_backlog()
        data["features"][0]["status"] = "in_progress"
        with mock.patch.dict(os.environ, {"HARNESS_POR": "Alan"}), \
                mock.patch.object(sys, "argv", ["gate.py", "approve-spec", "--feature", "1"]):
            e.guardar_backlog(data)
        h = e.historial(1)[0]
        self.assertEqual("Alan", h["por"])
        self.assertEqual("gate.py approve-spec --feature 1", h["comando"])
        cambio = h["cambios"][0]
        self.assertEqual(("feature", "1"), (cambio["tipo"], cambio["clave"]))
        self.assertEqual({"status": {"antes": '"todo"', "despues": '"in_progress"'}}, cambio["campos"])

    def test_un_valor_grande_queda_como_huella(self):
        e = self.crear()
        data = e.leer_backlog()
        data["features"][0]["notas"] = "x" * 50_000
        e.guardar_backlog(data)
        despues = e.historial(1)[0]["cambios"][0]["campos"]["notas"]["despues"]
        self.assertRegex(despues, r"^<50002 bytes, sha256 [0-9a-f]{16}>$")

    def test_la_alta_del_proyecto_queda_en_el_historial(self):
        e = self.crear()
        self.assertTrue(e.historial(5)[-1]["cambios"][0]["creado"])


class RutaRemotaTests(Base):
    def setUp(self):
        super().setUp()
        self.e = self.crear(archivos={"progress/history.md": b"# Bitacora\n", "grafos.json": b"{}\n",
                                      "progress/archive/m-1.json": b"[1]\n", "outbox/0001-x.json": b"{}\n"})
        self.h = almacen.RutaRemota(self.e)

    def test_leer_escribir_y_existir(self):
        self.assertEqual("{}\n", (self.h / "grafos.json").read_text())
        (self.h / "feature-map.json").write_text('{"a": 1}')
        self.assertTrue((self.h / "feature-map.json").is_file())
        self.assertEqual('{"a": 1}', self.estado().leer_archivo("feature-map.json").decode())
        self.assertFalse((self.h / "no.json").exists())
        with self.assertRaises(FileNotFoundError):
            (self.h / "no.json").read_text()

    def test_agregar_con_open_a_y_crear_exclusivo_con_x(self):
        with (self.h / "progress" / "history.md").open("a", encoding="utf-8") as fh:
            fh.write("- linea\n")
        self.assertEqual("# Bitacora\n- linea\n", (self.h / "progress/history.md").read_text())
        with self.assertRaises(FileExistsError):
            with (self.h / "progress" / "history.md").open("x", encoding="utf-8") as fh:
                fh.write("pisa")
        with (self.h / "progress" / "nuevo.md").open("x") as fh:
            fh.write("hola")
        self.assertEqual("hola", (self.h / "progress/nuevo.md").read_text())

    def test_carpetas_glob_e_iterdir(self):
        self.assertTrue((self.h / "progress").is_dir())
        self.assertTrue((self.h / "progress" / "archive").is_dir())
        self.assertFalse((self.h / "evals").is_dir())
        self.assertEqual(["history.md"], [r.name for r in (self.h / "progress").glob("*.md")])
        self.assertEqual(["m-1.json"], [r.name for r in (self.h / "progress").glob("**/*.json")])
        self.assertEqual(["0001-x.json"], [r.name for r in (self.h / "outbox").glob("*.json")])
        self.assertEqual({"archive", "history.md"}, {r.name for r in (self.h / "progress").iterdir()})

    def test_mover_y_borrar(self):
        origen = self.h / "outbox" / "0001-x.json"
        destino = origen.rename(self.h / "outbox" / "hecho" / "0001-x.json")
        self.assertFalse(origen.exists())
        self.assertEqual("{}\n", destino.read_text())
        destino.unlink()
        self.assertFalse(destino.exists())
        with self.assertRaises(FileNotFoundError):
            destino.unlink()
        destino.unlink(missing_ok=True)

    def test_el_backlog_se_lee_y_escribe_como_archivo(self):
        backlog = self.h / "feature_list.json"
        data = json.loads(backlog.read_text())
        data["features"][0]["status"] = "done"
        backlog.write_text(json.dumps(data))
        self.assertEqual("done", self.estado().leer_backlog()["features"][0]["status"])

    def test_lo_que_no_imita_falla_en_voz_alta(self):
        with self.assertRaises(TypeError):
            Path(self.h / "grafos.json")
        with self.assertRaises(TypeError):
            open(self.h / "grafos.json")
        with self.assertRaises(ValueError):
            (self.h / "grafos.json").relative_to("/tmp")
        with self.assertRaises(ValueError):
            almacen.RutaRemota(self.e, "../fuera.json")

    def test_un_archivo_grande_va_en_trozos_y_vuelve_igual(self):
        crudo = os.urandom(300_000)              # 300 KB que no comprimen
        with mock.patch.object(almacen, "TOPE", 64_000):
            (self.h / "progress" / "archive" / "grande.json").write_bytes(crudo)
            self.assertEqual(crudo, self.estado().leer_archivo("progress/archive/grande.json"))
            trozos = [k for k in self.docs() if "/trozos/" in k]
            self.assertGreater(len(trozos), 1)
            (self.h / "progress" / "archive" / "grande.json").write_bytes(b"[]")
            self.assertEqual([], [k for k in self.docs() if "/trozos/" in k], "los trozos viejos se borran")


class RaizYMarcadorTests(Base):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)})
        env.start()
        self.addCleanup(env.stop)

    def proyecto(self, nombre="Demo") -> Path:
        raiz = self.tmp / nombre
        almacen.escribir_marcador(raiz, nombre, "calpil")
        return raiz

    def test_sin_marcador_nada_cambia(self):
        raiz = self.tmp / "local"
        (raiz / "harness").mkdir(parents=True)
        (raiz / "harness" / "feature_list.json").write_text('{"features": []}')
        p = comun.paths(raiz)
        self.assertIsInstance(p["backlog"], Path)
        self.assertIsNone(p["almacen"])

    def test_con_marcador_las_rutas_de_harness_van_a_firestore_y_docs_sigue_local(self):
        raiz = self.proyecto()
        self.assertEqual(raiz, comun.find_root(raiz / "sub" if (raiz / "sub").mkdir() is None else raiz))
        p = comun.paths(raiz)
        for clave in ("harness", "backlog", "progress", "grafos", "feature_map", "guardrails", "evals"):
            with self.subTest(clave=clave):
                self.assertTrue(almacen.es_remota(p[clave]))
        self.assertEqual(raiz / "docs", p["docs"])
        self.assertTrue(comun.es_raiz_arnes(raiz))

    def test_un_marcador_mal_escrito_se_dice(self):
        raiz = self.tmp / "malo"
        (raiz / "harness").mkdir(parents=True)
        (raiz / "harness" / "proyecto.toml").write_text('firebase = "calpil"\n')
        with self.assertRaises(SystemExit) as ctx:
            comun.paths(raiz)
        self.assertIn("falta `proyecto", str(ctx.exception))

    def test_un_worktree_viejo_sigue_al_marcador_de_la_raiz_principal(self):
        raiz = self.tmp / "ADR"
        (raiz / "harness").mkdir(parents=True)
        (raiz / "harness" / "feature_list.json").write_text('{"features": []}')
        g = lambda *a, cwd=raiz: subprocess.run(["git", *a], cwd=str(cwd), check=True, capture_output=True)
        g("init", "-q", "-b", "main")
        g("-c", "user.email=t@e", "-c", "user.name=T", "commit", "-qm", "base", "--allow-empty")
        g("add", "-A")
        g("-c", "user.email=t@e", "-c", "user.name=T", "commit", "-qm", "harness")
        wt = self.tmp / "ADR-wt" / "1-x"
        g("worktree", "add", "-q", "-b", "feature/1", str(wt))
        self.assertEqual(wt, comun.find_root(wt), "sin migrar, el worktree es su propia raiz")
        # La raiz principal migra: el worktree conserva su backlog viejo, pero ya no lo lee.
        (raiz / "harness" / "feature_list.json").unlink()
        almacen.escribir_marcador(raiz, "ADR", "calpil")
        self.assertTrue((wt / "harness" / "feature_list.json").is_file())
        self.assertEqual(raiz, comun.find_root(wt))


class MigrarTests(Base):
    def setUp(self):
        super().setUp()
        self.raiz = self.tmp / "Beta"
        h = self.raiz / "harness"
        (h / "progress" / "archive").mkdir(parents=True)
        (h / "outbox").mkdir()
        (h / "feature_list.json").write_text(json.dumps(dict(BACKLOG, project="Beta"), ensure_ascii=False))
        self.archivos = {"grafos.json": b'{"raices": []}\n', "progress/history.md": "# Bitácora\n".encode(),
                         "progress/harness-flow-consultas.jsonl": b'{"feature": "1"}\n',
                         "progress/archive/mediciones-1.json": os.urandom(5000),
                         "outbox/0001-jira-upsert.json": b'{"tipo": "jira"}\n'}
        for rel, crudo in self.archivos.items():
            (h / rel).write_bytes(crudo)
        (h / ".DS_Store").write_bytes(b"basura")
        self.respaldos = self.tmp / "respaldos"
        self.env = mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def migrar(self, **kw):
        args = dict(raiz=self.raiz, firebase="calpil", proyecto=None, base="(default)", yes=True, por="Alan",
                    respaldos=self.respaldos)
        args.update(kw)
        return estado_remoto.migrar(**args)

    def test_sin_el_si_no_sube_ni_toca_nada(self):
        res = self.migrar(yes=False)
        self.assertTrue(res["pedido"])
        self.assertEqual((2, 5), (res["features"], res["archivos"]))
        self.assertFalse(self.falso.exists())
        self.assertTrue((self.raiz / "harness" / "feature_list.json").is_file())

    def test_sube_todo_verifica_deja_el_marcador_y_respalda_lo_local(self):
        res = self.migrar()
        self.assertEqual("Beta", res["proyecto"])
        self.assertEqual(["proyecto.toml"], sorted(p.name for p in (self.raiz / "harness").iterdir()))
        respaldo = Path(res["respaldo"]) / "harness"
        self.assertTrue((respaldo / "feature_list.json").is_file())
        for rel, crudo in self.archivos.items():
            with self.subTest(rel=rel):
                self.assertEqual(crudo, (respaldo / rel).read_bytes())
        almacen.olvidar_estados()
        backlog, archivos = almacen.estado_de(almacen.leer_marcador(self.raiz)).exportar()
        self.assertEqual(dict(BACKLOG, project="Beta"), backlog)
        self.assertEqual(self.archivos, archivos, "la basura del sistema no sube")
        p = comun.paths(self.raiz)
        self.assertEqual("cobro idempotente", comun.load_backlog(p)["features"][0]["name"])

    def test_si_la_verificacion_falla_no_toca_nada_local(self):
        original = almacen.EstadoProyecto.exportar

        def corrupto(self):
            backlog, archivos = original(self)
            archivos["grafos.json"] = b"otra cosa"
            return backlog, archivos
        with mock.patch.object(almacen.EstadoProyecto, "exportar", corrupto):
            with self.assertRaises(almacen.ErrorAlmacen) as ctx:
                self.migrar()
        self.assertIn("grafos.json", str(ctx.exception))
        self.assertTrue((self.raiz / "harness" / "feature_list.json").is_file())
        self.assertFalse(almacen.ruta_marcador(self.raiz).exists())

    def test_no_se_migra_dos_veces_ni_se_pisa_otro_proyecto(self):
        self.migrar()
        with self.assertRaises(almacen.ErrorAlmacen):
            self.migrar()
        otra = self.tmp / "otra"
        (otra / "harness").mkdir(parents=True)
        (otra / "harness" / "feature_list.json").write_text('{"project": "Beta", "features": []}')
        with self.assertRaises(almacen.ErrorAlmacen) as ctx:
            self.migrar(raiz=otra)
        self.assertIn("ya existe", str(ctx.exception))


class FusionTests(Base):
    """Otra maquina con archivos locales de un proyecto que ya vive en Firestore: nada se pierde."""

    def setUp(self):
        super().setUp()
        self.base = {"project": "Demo", "rules": {"rama_base": "main"}, "features": [
            {"id": 1, "name": "uno", "status": "done", "closed_at": "2026-12-09T10:00:00Z"},
            {"id": 2, "name": "dos", "status": "in_progress", "started_at": "2026-12-09T10:00:00Z"},
            {"id": 3, "name": "tres", "status": "todo"}]}
        self.e = self.crear(self.base, {"progress/history.md": b"# Bitacora\n- a\n", "grafos.json": b"{}\n"})

    def fusionar(self, features, archivos=None, rules=None):
        local = {"project": "Demo", "rules": rules or {"rama_base": "main"}, "features": features}
        res = self.e.fusionar(local, archivos or {}, "VM-Windows")
        self.assertEqual([], self.e.verificar_fusion(local, archivos or {}, res))
        return res, {str(f["id"]): f for f in self.estado().leer_backlog()["features"]}

    def test_lo_que_solo_esta_en_local_se_sube_y_lo_igual_no_se_toca(self):
        res, fs = self.fusionar([dict(self.base["features"][0]), {"id": 4, "name": "cuatro", "status": "todo"}])
        self.assertEqual(["4"], res["features_nuevas"])
        self.assertEqual(1, res["iguales"])
        self.assertEqual(["1", "2", "3", "4"], list(fs))

    def test_si_firestore_contiene_a_lo_local_gana_firestore_sin_guardar_nada(self):
        e = self.estado()
        data = e.leer_backlog()
        data["features"][1]["closed_at"] = "2026-12-10T10:00:00Z"      # Firestore avanzo despues de la copia
        e.guardar_backlog(data)
        vieja = dict(self.base["features"][1])                            # la VM tiene la foto anterior
        res, fs = self.fusionar([vieja])
        self.assertEqual(["2"], res["gana_firestore"])
        self.assertEqual("2026-12-10T10:00:00Z", fs["2"]["closed_at"])
        self.assertEqual([], res["guardadas"], "lo local estaba contenido: no hay nada que guardar")

    def test_sin_base_tener_mas_campos_no_basta_manda_firestore_y_lo_local_queda_guardado(self):
        """Una copia vieja puede tener campos que alguien quito despues (Gamma: `requiere`)."""
        mas = dict(self.base["features"][2], requiere=[0])
        res, fs = self.fusionar([mas])
        self.assertEqual(["3"], res["gana_firestore"])
        self.assertNotIn("requiere", fs["3"])
        self.assertEqual(mas, json.loads(self.estado().leer_archivo(res["guardadas"][0])))

    def fusionar_con_base(self, base_features, local_features):
        local = {"project": "Demo", "rules": {"rama_base": "main"}, "features": local_features}
        base = {"project": "Demo", "rules": {"rama_base": "main"}, "features": base_features}
        res = self.e.fusionar(local, {}, "VM", base)
        self.assertEqual([], self.e.verificar_fusion(local, {}, res))
        return res, {str(f["id"]): f for f in self.estado().leer_backlog()["features"]}

    def fusionar_config(self, base_cfg, local_cfg, fs_cfg=None):
        """Fusiona solo configuracion (las features iguales). fs_cfg reemplaza antes la de Firestore."""
        e = self.estado()
        if fs_cfg is not None:
            data = e.leer_backlog()
            for k in [k for k in data if k != "features"]:
                del data[k]
            data.update(fs_cfg)
            e.guardar_backlog(data)
        feats = self.base["features"]
        local = dict(local_cfg, features=feats)
        base = dict(base_cfg, features=feats) if base_cfg is not None else None
        e2 = self.estado()
        res = e2.fusionar(local, {}, "VM", base)
        self.assertEqual([], e2.verificar_fusion(local, {}, res))
        return res, {k: v for k, v in self.estado().leer_backlog().items() if k != "features"}

    def test_con_base_la_configuracion_nueva_de_la_vm_llega_y_lo_que_quito_firestore_no_vuelve(self):
        """Alfa: la VM re-aprobo el PRD y agrego features a la arquitectura; la regla vieja las perdia."""
        base = {"project": "Demo", "rules": {"rama_base": "main", "viejo": 1},
                "documentos": {"prd": {"aprobado_por": "alan", "aprobado_at": "2026-12-08T00:59:26Z"}},
                "arquitectura": {"negocio": [33, 34]}}
        fs = {"project": "Demo", "rules": {"rama_base": "main"},             # aqui se quito rules.viejo
              "documentos": base["documentos"], "arquitectura": base["arquitectura"]}
        vm = dict(base, documentos={"prd": {"aprobado_por": "dev-vm", "aprobado_at": "2026-12-10T17:04:48Z"}},
                  arquitectura={"negocio": [33, 34, 121]})
        res, cfg = self.fusionar_config(base, vm, fs)
        self.assertEqual("dev-vm", cfg["documentos"]["prd"]["aprobado_por"])
        self.assertEqual([33, 34, 121], cfg["arquitectura"]["negocio"])
        self.assertNotIn("viejo", cfg["rules"], "lo que Firestore quito no vuelve")
        self.assertEqual([], res["guardadas"])

    def test_con_base_si_los_dos_cambiaron_un_valor_manda_firestore_y_lo_local_queda_guardado(self):
        base = {"project": "Demo", "rules": {"rama_base": "main"}}
        res, cfg = self.fusionar_config(base, {"project": "Demo", "rules": {"rama_base": "develop"}},
                                        {"project": "Demo", "rules": {"rama_base": "release"}})
        self.assertEqual("release", cfg["rules"]["rama_base"])
        self.assertIn("config rules.rama_base", res["choques"])
        guardada = [g for g in res["guardadas"] if g.endswith("config-local.json")]
        self.assertEqual("develop", json.loads(self.estado().leer_archivo(guardada[0]))["rules"]["rama_base"])

    def test_con_base_una_clave_que_quitaron_los_dos_no_reaparece(self):
        base = {"project": "Demo", "rules": {"rama_base": "main"}, "temporal": {"x": 1}}
        res, cfg = self.fusionar_config(base, {"project": "Demo", "rules": {"rama_base": "main"}})
        self.assertNotIn("temporal", cfg)
        self.assertEqual({"project": "Demo", "rules": {"rama_base": "main"}}, cfg)

    def test_sin_base_un_registro_con_fecha_va_entero_y_gana_el_mas_reciente(self):
        fs = {"project": "Demo", "rules": {"rama_base": "main"},
              "documentos": {"prd": {"aprobado_por": "alan", "aprobado_at": "2026-12-08T00:59:26Z", "sha": "a"}}}
        vm = {"project": "Demo", "rules": {"rama_base": "main"},
              "documentos": {"prd": {"aprobado_por": "dev-vm", "aprobado_at": "2026-12-10T17:04:48Z"}}}
        res, cfg = self.fusionar_config(None, vm, fs)
        self.assertEqual(vm["documentos"]["prd"], cfg["documentos"]["prd"], "entero: sin mezclar campos")
        anterior = [g for g in res["guardadas"] if g.endswith("config-firestore.json")]
        self.assertEqual("alan", json.loads(self.estado().leer_archivo(anterior[0]))["documentos"]["prd"]["aprobado_por"])

    def test_sin_base_una_lista_distinta_deja_firestore_y_guarda_la_configuracion_local(self):
        fs = {"project": "Demo", "rules": {"rama_base": "main"}, "arquitectura": {"negocio": [33, 34]}}
        vm = {"project": "Demo", "rules": {"rama_base": "main", "nueva": True}, "arquitectura": {"negocio": [33, 34, 121]}}
        res, cfg = self.fusionar_config(None, vm, fs)
        self.assertEqual([33, 34], cfg["arquitectura"]["negocio"])
        self.assertTrue(cfg["rules"]["nueva"], "lo que falta en Firestore se agrega")
        guardada = [g for g in res["guardadas"] if g.endswith("config-local.json")]
        self.assertEqual(vm, json.loads(self.estado().leer_archivo(guardada[0])))

    def test_la_verificacion_no_deja_borrar_si_la_configuracion_local_no_quedo(self):
        local = {"project": "Demo", "rules": {"rama_base": "develop"}, "features": self.base["features"]}
        faltas = self.e.verificar_fusion(local, {}, {"guardadas": [], "base": False})
        self.assertEqual(["la configuracion del backlog"], faltas)

    def test_con_base_lo_que_agrego_solo_lo_local_gana_aunque_no_cambie_ninguna_fecha(self):
        """Alfa: la VM sello la revision de la #121 sin tocar ningun *_at."""
        base = dict(self.base["features"][0])
        local = dict(base, veredicto="approved", last_review_sig={"sha256": "x"})
        res, fs = self.fusionar_con_base([base], [local])
        self.assertEqual(["1"], res["gana_local"])
        self.assertEqual("approved", fs["1"]["veredicto"])

    def test_con_base_un_campo_que_firestore_quito_no_vuelve(self):
        """Gamma: la copia vieja traia `requiere: [0]`, que despues se quito."""
        base = dict(self.base["features"][2], requiere=[0])
        res, fs = self.fusionar_con_base([base], [dict(base)])
        self.assertEqual(["3"], res["gana_firestore"])
        self.assertNotIn("requiere", fs["3"])
        self.assertEqual([], res["guardadas"], "lo local no traia nada nuevo")

    def test_con_base_cada_lado_aporta_lo_suyo(self):
        base = dict(self.base["features"][2], requiere=[0])
        local = dict(base, spec="docs/spec-3.md")                  # la VM agrego el spec; el requiere seguia
        res, fs = self.fusionar_con_base([base], [local])
        self.assertEqual(["3"], res["fusionadas"])
        self.assertEqual("docs/spec-3.md", fs["3"]["spec"])
        self.assertNotIn("requiere", fs["3"])

    def test_con_base_si_los_dos_cambiaron_el_mismo_campo_gana_la_fecha_y_la_otra_queda(self):
        base = dict(self.base["features"][1])
        local = dict(base, status="done", closed_at="2026-12-10T12:00:00Z")
        res, fs = self.fusionar_con_base([dict(base, status="blocked")], [local])
        self.assertEqual("done", fs["2"]["status"])
        self.assertTrue(res["choques"])
        self.assertTrue(any("firestore" in g for g in res["guardadas"]))

    def test_si_divergen_gana_la_mas_reciente_y_la_otra_queda_entera(self):
        local = {"id": 2, "name": "dos", "status": "done", "closed_at": "2026-12-10T12:00:00Z"}
        res, fs = self.fusionar([local])
        self.assertEqual(["2"], res["gana_local"])
        self.assertEqual("done", fs["2"]["status"])
        guardada = self.estado().leer_archivo(res["guardadas"][0])
        self.assertEqual(self.base["features"][1], json.loads(guardada), "la version de Firestore no se perdio")
        self.assertIn("VM-Windows", res["guardadas"][0])

    def test_si_lo_local_es_mas_viejo_gana_firestore_y_lo_local_queda_guardado(self):
        local = {"id": 1, "name": "uno", "status": "in_progress", "started_at": "2026-12-01T10:00:00Z"}
        res, fs = self.fusionar([local])
        self.assertEqual(["1"], res["gana_firestore"])
        self.assertEqual("done", fs["1"]["status"])
        self.assertEqual(local, json.loads(self.estado().leer_archivo(res["guardadas"][0])))

    def test_mismo_id_con_otro_nombre_es_una_colision(self):
        res, fs = self.fusionar([{"id": 3, "name": "otra cosa", "status": "todo"}])
        self.assertEqual(["3"], res["colisiones"])
        self.assertEqual("tres", fs["3"]["name"])
        self.assertTrue(res["guardadas"])

    def test_la_configuracion_manda_firestore_y_se_agrega_lo_que_falta(self):
        res, _ = self.fusionar([], rules={"rama_base": "develop", "require_x": True})
        rules = self.estado().leer_backlog()["rules"]
        self.assertEqual(("main", True), (rules["rama_base"], rules["require_x"]))
        self.assertEqual(["rules.require_x"], res["config_agregada"])

    def test_bitacora_y_registros_se_unen_linea_a_linea(self):
        res, _ = self.fusionar([], {"progress/history.md": b"# Bitacora\n- b\n",
                                    "progress/harness-flow-consultas.jsonl": b'{"f": 1}\n'})
        self.assertEqual("# Bitacora\n- a\n- b\n", self.estado().leer_archivo("progress/history.md").decode())
        self.assertIn("progress/harness-flow-consultas.jsonl", res["archivos_nuevos"])

    def test_un_json_local_que_contiene_al_de_firestore_gana_y_al_reves_no_cambia(self):
        self.estado().escribir_archivo("feature-map.json", b'{"features": [{"ruta": "/a"}]}')
        res, _ = self.fusionar([], {"feature-map.json": b'{"features": [{"ruta": "/a"}, {"ruta": "/b"}]}'})
        self.assertEqual(["feature-map.json"], res["archivos_reemplazados"])
        self.assertIn(b"/b", self.estado().leer_archivo("feature-map.json"))
        res, _ = self.fusionar([], {"feature-map.json": b'{"features": [{"ruta": "/b"}]}'})
        self.assertEqual(["feature-map.json"], res["archivos_contenidos"])
        self.assertEqual([], res["archivos_aparte"])

    def test_un_archivo_que_diverge_de_verdad_se_sube_aparte(self):
        self.estado().escribir_archivo("grafos.json", b'{"max_horas": 12}\n')
        res, _ = self.fusionar([], {"grafos.json": b'{"max_horas": 6}\n', "progress/current-2.md": b"otra nota"})
        self.assertEqual(b'{"max_horas": 12}\n', self.estado().leer_archivo("grafos.json"))
        aparte = [r for r in res["archivos_aparte"] if r.startswith("grafos.json.local-VM-Windows-")][0]
        self.assertEqual(b'{"max_horas": 6}\n', self.estado().leer_archivo(aparte))
        self.assertIn("progress/current-2.md", res["archivos_nuevos"])


class SubirLocalTests(Base):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)})
        env.start()
        self.addCleanup(env.stop)
        self.e = self.crear({"project": "Alfa", "rules": {}, "features": [{"id": 1, "name": "uno", "status": "done"}]},
                            {"progress/history.md": b"# Bitacora\n"})
        self.e = almacen.EstadoProyecto("Demo", "calpil")
        self.raiz = self.tmp / "Alfa"
        (self.raiz / "harness" / "progress").mkdir(parents=True)
        (self.raiz / "harness" / "feature_list.json").write_text(json.dumps(
            {"project": "Demo", "rules": {}, "features": [{"id": 1, "name": "uno", "status": "done"},
                                                         {"id": 2, "name": "de la VM", "status": "todo"}]}))
        (self.raiz / "harness" / "progress" / "history.md").write_text("# Bitacora\n- desde la VM\n")

    def test_sube_verifica_borra_y_deja_el_marcador(self):
        res = almacen.subir_local(self.raiz, self.e, "VM")
        self.assertEqual(["2"], res["features_nuevas"])
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.raiz / "harness").iterdir()])
        self.assertEqual("Demo", almacen.leer_marcador(self.raiz)["proyecto"])
        self.assertIn("- desde la VM", self.estado().leer_archivo("progress/history.md").decode())

    def test_si_la_verificacion_falla_no_borra_nada(self):
        with mock.patch.object(almacen.EstadoProyecto, "verificar_fusion", lambda *a: ["feature #2"]):
            with self.assertRaises(almacen.ErrorAlmacen) as ctx:
                almacen.subir_local(self.raiz, self.e, "VM")
        self.assertIn("No se borro nada", str(ctx.exception))
        self.assertTrue((self.raiz / "harness" / "feature_list.json").is_file())
        self.assertFalse((self.raiz / "harness" / ".subiendo").exists(), "el candado se suelta")

    def test_otro_proceso_subiendo_no_se_pisa(self):
        (self.raiz / "harness" / ".subiendo").write_text("")
        self.assertIsNone(almacen.subir_local(self.raiz, self.e, "VM"))
        self.assertTrue((self.raiz / "harness" / "feature_list.json").is_file())

    def test_el_marcador_que_llega_por_git_con_restos_sube_en_el_primer_comando(self):
        almacen.escribir_marcador(self.raiz, "Demo", "calpil")
        comun._restos_revisados.clear()
        almacen.olvidar_estados()
        with mock.patch("sys.stderr"):
            p = comun.paths(self.raiz)
        self.assertEqual(["proyecto.toml"], [x.name for x in (self.raiz / "harness").iterdir()])
        self.assertEqual(["1", "2"], [str(f["id"]) for f in comun.load_backlog(p)["features"]])


class TresViasConGitTests(Base):
    """Un merge de git real: el caso de Gamma y el de Alfa juntos."""

    def test_el_merge_que_choca_en_harness_se_fusiona_contra_la_base_del_merge(self):
        raiz = self.tmp / "repo"
        h = raiz / "harness"
        h.mkdir(parents=True)
        g = lambda *a: subprocess.run(["git", "-c", "user.email=t@e", "-c", "user.name=T", *a], cwd=str(raiz),
                                      check=True, capture_output=True, text=True).stdout.strip()
        escribir = lambda feats: (h / "feature_list.json").write_text(json.dumps({"project": "Demo", "rules": {},
                                                                                  "features": feats}))
        g("init", "-q", "-b", "main")
        escribir([{"id": 1, "name": "uno", "status": "done", "requiere": [0]},
                  {"id": 2, "name": "dos", "status": "review"}])
        g("add", "-A"); g("commit", "-qm", "base")
        g("checkout", "-qb", "vm")                                    # la otra maquina sella la revision de #2
        escribir([{"id": 1, "name": "uno", "status": "done", "requiere": [0]},
                  {"id": 2, "name": "dos", "status": "review", "veredicto": "approved"}])
        g("commit", "-qam", "vm: review #2")
        g("checkout", "-q", "main")                                   # aqui se quito el requiere de #1 y se migro
        escribir([{"id": 1, "name": "uno", "status": "done"}, {"id": 2, "name": "dos", "status": "review"}])
        g("commit", "-qam", "main: sin requiere")
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            e = almacen.EstadoProyecto("Demo", "calpil")
            e.crear(json.loads((h / "feature_list.json").read_text()), {})
            (h / "feature_list.json").unlink()
            almacen.escribir_marcador(raiz, "Demo", "calpil")
            g("add", "-A"); g("commit", "-qm", "migracion")
            subprocess.run(["git", "merge", "vm"], cwd=str(raiz), capture_output=True)   # modify/delete
            self.assertTrue((h / "feature_list.json").is_file(), "git deja la version de la otra rama")
            res = almacen.subir_local(raiz, e, "VM")
            fs = {str(f["id"]): f for f in self.estado().leer_backlog()["features"]}
        self.assertTrue(res["base_de"])
        self.assertNotIn("requiere", fs["1"], "lo que se quito no vuelve")
        self.assertEqual("approved", fs["2"]["veredicto"], "lo que agrego la otra maquina queda")
        self.assertEqual(["proyecto.toml"], [x.name for x in h.iterdir()])


class BuscarPorNombreTests(Base):
    def setUp(self):
        super().setUp()
        env = mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)})
        env.start()
        self.addCleanup(env.stop)
        e = almacen.EstadoProyecto("Alfa", "calpil")
        e.crear({"project": "Alfa", "rules": {}, "features": []}, {},
                git_remoto="git@gitlab.com:equipo/alfa.git")
        self.raiz = self.tmp / "clon"
        (self.raiz / "harness").mkdir(parents=True)
        (self.raiz / "harness" / "feature_list.json").write_text('{"project": "Alfa", "features": []}')
        subprocess.run(["git", "init", "-q"], cwd=str(self.raiz), check=True)

    def remoto(self, url):
        subprocess.run(["git", "remote", "add", "origin", url], cwd=str(self.raiz), check=True)

    def test_mismo_nombre_y_mismo_remoto_es_el_proyecto(self):
        self.remoto("https://gitlab.com/equipo/alfa")
        self.assertEqual("Alfa", almacen.buscar_por_nombre(self.raiz).proyecto)

    def test_mismo_nombre_con_otro_remoto_no_es(self):
        self.remoto("git@gitlab.com:otra/alfa.git")
        self.assertIsNone(almacen.buscar_por_nombre(self.raiz))

    def test_un_remoto_en_una_carpeta_local_como_los_tests_nunca_se_busca(self):
        self.remoto(str(self.tmp / "bare.git"))
        with mock.patch.object(almacen.EstadoProyecto, "doc_proyecto", side_effect=AssertionError("consulto")):
            self.assertIsNone(almacen.buscar_por_nombre(self.raiz))

    def test_sin_remoto_o_apagado_no_se_busca(self):
        self.assertIsNone(almacen.buscar_por_nombre(self.raiz))
        self.remoto("git@gitlab.com:equipo/alfa.git")
        with mock.patch.dict(os.environ, {"HARNESS_SIN_FIRESTORE": "1"}):
            self.assertIsNone(almacen.buscar_por_nombre(self.raiz))

    def test_las_formas_de_un_remoto_se_comparan_iguales(self):
        formas = ("git@gitlab.com:equipo/alfa.git", "https://gitlab.com/equipo/alfa",
                  "ssh://git@gitlab.com/equipo/alfa.git", "https://user@GitLab.com/equipo/alfa.git/")
        self.assertEqual({"gitlab.com/equipo/alfa"}, {almacen.normalizar_remoto(f) for f in formas})

    def test_la_vm_abre_sesion_y_lo_local_queda_en_firestore(self):
        """El caso del usuario: una VM con un clon de Alfa anterior a la migracion."""
        self.remoto("git@gitlab.com:equipo/alfa.git")
        (self.raiz / "harness" / "feature_list.json").write_text(json.dumps(
            {"project": "Alfa", "features": [{"id": 140, "name": "hecha en la VM", "status": "done"}]}))
        env = dict(os.environ, HARNESS_FIRESTORE_FALSO=str(self.falso), HARNESS_SIN_CONTEXTO="1",
                   HARNESS_SIN_HUB="1", HARNESS_SIN_CBM="1")
        r = correr("estado.py", cwd=self.raiz, env=env)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("features nuevas: 140", r.stderr)
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.raiz / "harness").iterdir()])
        fs = almacen.EstadoProyecto("Alfa", "calpil").leer_backlog()["features"]
        self.assertEqual("hecha en la VM", fs[0]["name"])


def correr(script, *args, cwd, env):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=str(cwd), capture_output=True,
                          text=True, env=env)


class InitTests(Base):
    """Un proyecto nuevo se crea en Firestore por defecto (decision del usuario, 2026-12-10)."""

    def setUp(self):
        super().setUp()
        self.raiz = self.tmp / "nuevo"
        self.raiz.mkdir()
        self.env = dict(os.environ, HARNESS_FIRESTORE_FALSO=str(self.falso), HARNESS_SIN_CONTEXTO="1",
                        HARNESS_SIN_HUB="1", HARNESS_SIN_CBM="1", HARNESS_POR="Alan")
        for k in ("HARNESS_SIN_FIRESTORE", "HARNESS_FIREBASE", "CLAUDECODE", "CLAUDE_CONFIG_DIR", "HARNESS_HOST"):
            self.env.pop(k, None)

    def init(self, *args, env=None):
        return correr("init.py", "--project", "Nuevo", *args, cwd=self.raiz, env=env or self.env)

    def git(self, *args):
        subprocess.run(["git", *args], cwd=str(self.raiz), check=True, capture_output=True)

    def test_sin_opciones_el_proyecto_nuevo_queda_en_firestore_y_en_la_carpeta_solo_el_marcador(self):
        r = self.init()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.raiz / "harness").iterdir()])
        m = almacen.leer_marcador(self.raiz)
        self.assertEqual(("Nuevo", "calpil"), (m["proyecto"], m["firebase"]))
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            e = almacen.EstadoProyecto("Nuevo", "calpil")
            self.assertEqual("Nuevo", e.leer_backlog()["project"])
            self.assertEqual({"feature-map.json", "guardrails.json", "progress/history.md"}, set(e.listado()))

    def test_con_local_o_sin_firestore_el_estado_queda_en_disco(self):
        r = self.init("--local")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertTrue((self.raiz / "harness" / "feature_list.json").is_file())
        self.assertIsNone(almacen.leer_marcador(self.raiz))
        otra = self.tmp / "otra"
        otra.mkdir()
        r = correr("init.py", "--project", "Otra", cwd=otra, env=dict(self.env, HARNESS_SIN_FIRESTORE="1"))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertTrue((otra / "harness" / "feature_list.json").is_file())

    def test_en_la_carpeta_temporal_sin_firestore_falso_se_niega_a_tocar_la_base_real(self):
        """Un test que olvide --local no puede crear un proyecto en el Firestore real."""
        env = dict(self.env)
        env.pop(almacen.ENV_FALSO)
        r = self.init(env=env)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("carpeta temporal", r.stdout + r.stderr)
        self.assertFalse((self.raiz / "harness").exists())

    def test_sin_acceso_falla_con_el_motivo_y_no_deja_marcador(self):
        r = self.init(env=dict(self.env, HARNESS_FIRESTORE_FALSO="sin-acceso"))
        self.assertNotEqual(0, r.returncode)
        self.assertIn("--local", r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr)
        self.assertFalse((self.raiz / "harness").exists())

    def test_un_clon_nuevo_del_mismo_repo_se_une_al_proyecto_que_ya_existe(self):
        self.git("init", "-q")
        self.git("remote", "add", "origin", "git@gitlab.com:equipo/nuevo.git")
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            almacen.EstadoProyecto("Nuevo", "calpil").crear(
                {"project": "Nuevo", "rules": {}, "features": [{"id": 1, "name": "uno"}]}, {},
                git_remoto="https://gitlab.com/equipo/nuevo")
        r = self.init()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("ya existia", r.stdout)
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            self.assertEqual(1, len(almacen.EstadoProyecto("Nuevo", "calpil").leer_backlog()["features"]),
                             "no se piso nada")
        self.assertEqual("Nuevo", almacen.leer_marcador(self.raiz)["proyecto"])

    def test_el_mismo_nombre_de_otro_repo_se_niega(self):
        self.git("init", "-q")
        self.git("remote", "add", "origin", "git@gitlab.com:equipo/otro.git")
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            almacen.EstadoProyecto("Nuevo", "calpil").crear({"project": "Nuevo", "rules": {}, "features": []}, {},
                                                            git_remoto="git@gitlab.com:equipo/nuevo.git")
        r = self.init()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("elige otro --project", r.stdout + r.stderr)
        self.assertIsNone(almacen.leer_marcador(self.raiz))

    def test_el_remoto_y_el_commit_quedan_anotados_para_las_fusiones(self):
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", "git@gitlab.com:equipo/nuevo.git")
        (self.raiz / "README.md").write_text("x\n")
        self.git("add", "-A")
        self.git("-c", "user.email=t@e", "-c", "user.name=T", "commit", "-qm", "inicio")
        r = self.init()
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            d = almacen.EstadoProyecto("Nuevo", "calpil").doc_proyecto()
        self.assertEqual("gitlab.com/equipo/nuevo", d["git_remoto"])
        self.assertEqual(40, len(d["git_commit"]))

    def test_los_archivos_sueltos_de_harness_suben_tal_cual_y_salen_de_la_carpeta(self):
        h = self.raiz / "harness"
        h.mkdir()
        (h / "atlassian.json").write_text('{"site":"original.atlassian.net"}\n', encoding="utf-8")
        r = self.init("--atlassian-site", "nuevo.atlassian.net")
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertEqual(["proyecto.toml"], [p.name for p in h.iterdir()])
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            crudo = almacen.EstadoProyecto("Nuevo", "calpil").leer_archivo("atlassian.json")
        self.assertEqual("original.atlassian.net", json.loads(crudo)["site"], "lo que ya estaba manda")


class CopiaTests(Base):
    def test_la_copia_es_exacta_y_legible_y_cada_archivo_vuelve_igual(self):
        archivos = {"progress/history.md": b"# Bitacora\n", "progress/archive/m.json": os.urandom(4000)}
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            self.crear(archivos=archivos)
            m = estado_remoto.copia("calpil", self.tmp / "copia")
        info = m["proyectos"]["Demo"]
        self.assertEqual((2, 2), (info["features"], info["archivos"]))
        h = self.tmp / "copia" / "Demo" / "harness"
        self.assertEqual(BACKLOG, json.loads((h / "feature_list.json").read_text(encoding="utf-8")))
        for rel, crudo in archivos.items():
            self.assertEqual(crudo, (h / rel).read_bytes())
        lineas = (self.tmp / "copia" / "documentos.jsonl").read_text(encoding="utf-8").splitlines()
        rutas = [json.loads(ln)["ruta"] for ln in lineas]
        self.assertEqual(info["documentos"], len(rutas))
        self.assertIn("harness-flow/Demo/features/1", rutas)
        self.assertTrue(any("/historial/" in r for r in rutas), "el historial tambien se copia")


class CopiaEnFirestoreTests(Base):
    def test_copia_cada_documento_a_otra_coleccion_y_no_pisa_una_existente(self):
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            self.crear(archivos={"progress/history.md": b"# Bitacora\n"})
            res = estado_remoto.copia_en_firestore("calpil", "harness-flow-copia-x")
            docs = self.docs()
            originales = {k[len("harness-flow/"):]: v for k, v in docs.items() if k.startswith("harness-flow/")}
            copias = {k[len("harness-flow-copia-x/"):]: v for k, v in docs.items() if k.startswith("harness-flow-copia-x/")}
            self.assertEqual(originales, copias)
            self.assertEqual(len(originales), res["documentos"])
            with self.assertRaises(almacen.ErrorAlmacen):
                estado_remoto.copia_en_firestore("calpil", "harness-flow-copia-x")
            with self.assertRaises(almacen.ErrorAlmacen):
                estado_remoto.copia_en_firestore("calpil", "harness-flow")


class FlujoTests(Base):
    """Los scripts de verdad, en subprocesos, contra el mismo Firestore falso."""

    def setUp(self):
        super().setUp()
        self.raiz = self.tmp / "proj"
        self.raiz.mkdir()
        self.env = dict(os.environ, HARNESS_FIRESTORE_FALSO=str(self.falso), HARNESS_SIN_CONTEXTO="1",
                        HARNESS_SIN_HUB="1", HARNESS_SIN_CBM="1", HARNESS_POR="Alan")
        for k in ("CLAUDECODE", "CLAUDE_CONFIG_DIR", "HARNESS_HOST"):
            self.env.pop(k, None)
        r = correr("init.py", "--project", "Demo", "--firebase", "calpil", cwd=self.raiz, env=self.env)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def ok(self, script, *args):
        r = correr(script, *args, cwd=self.raiz, env=self.env)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        return r

    def test_init_deja_solo_el_marcador_y_el_estado_en_firestore(self):
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.raiz / "harness").iterdir()])
        e = self.estado()
        self.assertEqual("Demo", e.leer_backlog()["project"])
        self.assertEqual({"feature-map.json", "guardrails.json", "progress/history.md"}, set(e.listado()))

    def test_add_y_approve_spec_escriben_en_firestore_con_historial(self):
        # El nombre no es de dominio critico (pagos, cobros, folios): este test mide el historial en Firestore.
        self.ok("add.py", "--name", "exportar el listado", "--kind", "task", "--yes", "--peso",
                "el listado hoy solo se puede copiar a mano")
        spec = next((self.raiz / "docs").glob("spec-feature-1-*.md"))
        # Un proyecto creado con init.py nace con el playbook activo: el spec dice su objetivo.
        spec.write_text("# Spec\n\nEstado: draft\n\n## Objetivo y cambio minimo\n\n"
                        "El listado se descarga como CSV; basta un boton que use la consulta que ya existe.\n\n"
                        "## Criterios de aceptacion\n\n"
                        "- AC-1 [costura: servicio]: dado X, cuando Y, entonces Z. `verificar: true`\n\n"
                        "## Fuera de alcance\n\nNada.\n", encoding="utf-8")
        self.ok("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "Alan")
        f = self.estado().leer_backlog()["features"][0]
        self.assertEqual("Alan", f["aprobado_por"])
        self.assertTrue(f["last_spec_sig"])
        comandos = [h["comando"] for h in self.estado().historial(20)]
        self.assertTrue(any(c.startswith("gate.py approve-spec") for c in comandos), comandos)
        self.assertIn("spec #1 approved", self.estado().leer_archivo("progress/history.md").decode())
        self.assertEqual(["proyecto.toml"], [p.name for p in (self.raiz / "harness").iterdir()],
                         "nada de harness/ se escribio en la carpeta")

    def test_la_consulta_de_una_norma_queda_en_firestore(self):
        self.ok("add.py", "--name", "x", "--kind", "task", "--yes", "--peso", "una ficha de prueba para la consulta")
        self.ok("normas.py", "--ref", "seguridad", "--seccion", "a01", "--feature", "1", "--raiz", str(self.raiz))
        self.assertIn('"feature": "1"', self.estado().leer_archivo("progress/harness-flow-consultas.jsonl").decode())

    def test_feature_map_registrar_escribe_en_firestore_sin_dejar_temporales(self):
        """Paso en Beta: os.replace con una RutaRemota fallaba y dejaba un .tmp en Firestore."""
        self.ok("feature_map.py", "registrar", "--id", "cobro", "--nombre", "Cobro", "--endpoint", "POST /cobros",
                "--como-verificar", "curl -X POST localhost/cobros")
        mapa = json.loads(self.estado().leer_archivo("feature-map.json"))
        self.assertIn("cobro", json.dumps(mapa))
        self.assertEqual([], [r for r in self.estado().listado(fresco=True) if r.endswith(".tmp")])

    def test_las_escrituras_atomicas_de_guardrails_y_evals_van_a_firestore(self):
        import evals
        import feature_map
        import guardrails
        with mock.patch.dict(os.environ, {almacen.ENV_FALSO: str(self.falso)}):
            almacen.olvidar_estados()
            p = comun.paths(self.raiz)
            cfg = guardrails.cargar_config(p)
            cfg["comandos"] = ["make lint"]
            guardrails.guardar_config(p, cfg)
            evals._escribir_json(p["evals"] / "suite-x.json", {"casos": [1]})
            feature_map.guardar_mapa(p, {"version": 1, "app": {}, "features": []})
            almacen.olvidar_estados()
            e = self.estado()
            self.assertIn("make lint", e.leer_archivo("guardrails.json").decode())
            self.assertEqual({"casos": [1]}, json.loads(e.leer_archivo("evals/suite-x.json")))
            self.assertEqual([], [r for r in e.listado(fresco=True) if r.endswith(".tmp")])
        self.assertEqual(["proyecto.toml"], [x.name for x in (self.raiz / "harness").iterdir()])

    def test_sin_acceso_el_gate_falla_y_dice_como_reconectar(self):
        env = dict(self.env, HARNESS_FIRESTORE_FALSO="sin-acceso")
        r = correr("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "Alan", cwd=self.raiz, env=env)
        self.assertNotEqual(0, r.returncode)
        self.assertIn("sin acceso a Firestore", r.stderr)
        self.assertIn("gcloud auth application-default login", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_estado_remoto_estado_e_historial(self):
        self.ok("add.py", "--name", "x", "--kind", "task", "--yes", "--peso", "una ficha de prueba para el estado")
        r = self.ok("estado_remoto.py", "estado")
        self.assertIn("firestore://calpil/harness-flow/Demo", r.stdout)
        self.assertIn("features: 1 (todo 1)", r.stdout)
        r = self.ok("estado_remoto.py", "historial", "--feature", "1")
        self.assertIn("feature 1 (nueva)", r.stdout)


if __name__ == "__main__":
    unittest.main()
