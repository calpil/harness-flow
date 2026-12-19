"""Tercera tanda del metodo de trabajo (decisiones del usuario, 2026-12-19).

Radio de impacto, relevo, lecciones repetidas, limpieza de worktrees, optimizacion medida,
Feature Map al dia, "por que esta asi", paridad visual, dominio critico y autonomia.
Cada pieza se prueba aqui por lo que mide; su conexion con los gates va en test_playbooks.
"""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))

import aprendizaje  # noqa: E402
import autonomia  # noqa: E402
import formal  # noqa: E402
import impacto  # noqa: E402
import limpieza  # noqa: E402
import optimizar  # noqa: E402
import enjambre  # noqa: E402
import paridad  # noqa: E402
import playbook  # noqa: E402
import relevo  # noqa: E402


def escribir(ruta: Path, texto: str) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")


def sh(*args: str, cwd: Path) -> str:
    r = subprocess.run(args, cwd=str(cwd), capture_output=True, text=True)
    assert r.returncode == 0, f"{args}: {r.stdout}\n{r.stderr}"
    return r.stdout.strip()


def correr(script: str, *args: str, cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, HARNESS_SIN_CONTEXTO="1", HARNESS_SIN_HUB="1", HARNESS_SIN_CBM="1")
    for k in ("CLAUDECODE", "CLAUDE_CONFIG_DIR", "HARNESS_HOST"):
        env.pop(k, None)
    r = subprocess.run([sys.executable, str(SCRIPTS / script), *args], cwd=str(cwd), capture_output=True,
                       text=True, env=env)
    r.todo = r.stdout + r.stderr
    return r


class Repo(unittest.TestCase):
    """Un repo con backlog local y, si se pide, features con worktree."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-extra-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "proyecto"
        self.root.mkdir()
        sh("git", "init", "-q", "-b", "develop", cwd=self.root)
        sh("git", "config", "user.email", "t@example.invalid", cwd=self.root)
        sh("git", "config", "user.name", "Tester", cwd=self.root)
        escribir(self.root / "src/a.txt", "1\n")
        self.guardar({"project": "demo", "rules": {"rama_base": "develop"}, "features": []})
        sh("git", "add", "-A", cwd=self.root)
        sh("git", "commit", "-q", "-m", "init", cwd=self.root)

    def guardar(self, data: dict) -> None:
        escribir(self.root / "harness" / "feature_list.json", json.dumps(data, indent=2) + "\n")

    def backlog(self) -> dict:
        return json.loads((self.root / "harness" / "feature_list.json").read_text(encoding="utf-8"))

    def con_feature(self, fid: int = 1, status: str = "in_progress", **extra) -> Path:
        wt = self.tmp / f"wt{fid}"
        sh("git", "worktree", "add", "-q", "-b", f"feature/{fid}-x", str(wt), "develop", cwd=self.root)
        data = self.backlog()
        data["features"].append(dict({"id": fid, "name": f"f{fid}", "kind": "feature", "status": status,
                                      "worktree": str(wt), "branch": f"feature/{fid}-x", "base_branch": "develop"}, **extra))
        self.guardar(data)
        return wt


# --- relevo -------------------------------------------------------------------

class RelevoTests(Repo):
    def dejar(self, *extra: str) -> subprocess.CompletedProcess:
        return correr("relevo.py", "dejar", "--feature", "1", "--hecho", "AC-1 implementado y en verde",
                      "--sigue", "escribir el test del AC-2 en src/b.txt", *extra, cwd=self.root)

    def test_la_nota_guarda_el_commit_y_se_niega_con_cambios_sin_commitear(self):
        wt = self.con_feature()
        escribir(wt / "src/a.txt", "2\n")
        r = self.dejar()
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no viaja a otra maquina", r.todo)
        sh("git", "commit", "-qam", "wip", cwd=wt)
        self.assertEqual(0, self.dejar().returncode)
        f = self.backlog()["features"][0]
        self.assertEqual(sh("git", "rev-parse", "HEAD", cwd=wt), f["relevo"]["head"])
        self.assertIsNone(relevo.problema(f))
        self.assertIn("sigue: escribir el test del AC-2", correr("relevo.py", "ver", "--feature", "1", cwd=self.root).stdout)

    def test_una_nota_de_otro_commit_o_que_calla_cambios_ya_no_sirve(self):
        wt = self.con_feature()
        self.assertIn("no tiene nota de relevo", relevo.problema(self.backlog()["features"][0]))
        self.assertEqual(0, self.dejar().returncode)
        escribir(wt / "src/a.txt", "3\n")
        self.assertIn("sin commitear que la nota de relevo no menciona", relevo.problema(self.backlog()["features"][0]))
        sh("git", "commit", "-qam", "mas", cwd=wt)
        self.assertIn("es de otro commit", relevo.problema(self.backlog()["features"][0]))
        escribir(wt / "src/a.txt", "4\n")
        self.assertEqual(0, self.dejar("--con-cambios-sin-commit").returncode)
        f = self.backlog()["features"][0]
        self.assertEqual(["src/a.txt"], f["relevo"]["sin_commit"])
        self.assertIsNone(relevo.problema(f))
        self.assertTrue(any("SIN commitear" in ln for ln in relevo.lineas(f)))


# --- limpieza -----------------------------------------------------------------

class LimpiezaTests(Repo):
    def clases(self) -> dict[str, str]:
        return {Path(x["ruta"]).name: x["clase"] for x in limpieza.clasificar(self.backlog(), self.root)}

    def test_solo_se_quita_lo_cerrado_integrado_y_limpio(self):
        integrada = self.con_feature(1, "done")
        escribir(integrada / "src/a.txt", "2\n")
        sh("git", "commit", "-qam", "f1", cwd=integrada)
        sh("git", "merge", "-q", "--no-edit", "feature/1-x", cwd=self.root)
        sin_integrar = self.con_feature(2, "done")
        escribir(sin_integrar / "src/b.txt", "x\n")
        sh("git", "add", "-A", cwd=sin_integrar)
        sh("git", "commit", "-qm", "f2", cwd=sin_integrar)
        sucia = self.con_feature(3, "done")
        escribir(sucia / "src/c.txt", "x\n")
        self.con_feature(4, "in_progress")
        sh("git", "worktree", "add", "-q", "-b", "otra", str(self.tmp / "ajeno"), "develop", cwd=self.root)
        self.assertEqual({"wt1": "quitar", "wt2": "revisar", "wt3": "revisar", "wt4": "en uso", "ajeno": "sin feature"},
                         self.clases())
        r = correr("limpieza.py", "worktrees", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertTrue(integrada.exists(), "sin --aplicar no se toca nada")
        r = correr("limpieza.py", "worktrees", "--aplicar", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertFalse(integrada.exists())
        for queda in (sin_integrar, sucia, self.tmp / "wt4", self.tmp / "ajeno"):
            self.assertTrue(queda.exists(), f"{queda.name} no se debia tocar")
        self.assertIn("feature/1-x", sh("git", "branch", "--list", cwd=self.root), "no borra ramas")


# --- impacto ------------------------------------------------------------------

class ImpactoTests(unittest.TestCase):
    GRAFO = {"nodes": [{"id": n, "source_file": f} for n, f in (
        ("pago", "src/pagos/pago.ts"), ("orden", "src/ordenes/orden.ts"), ("panel", "src/ui/panel.ts"),
        ("test", "src/ordenes/orden.spec.ts"), ("util", "src/util/fecha.ts"), ("doc", "docs/vault/pago.md"))],
        "links": [{"source": "orden", "target": "pago", "relation": "imports"},
                  {"source": "orden", "target": "pago", "relation": "calls"},
                  {"source": "panel", "target": "pago", "relation": "calls"},
                  {"source": "test", "target": "pago", "relation": "imports"},
                  {"source": "doc", "target": "pago", "relation": "references"},
                  {"source": "pago", "target": "util", "relation": "imports"},
                  {"source": "panel", "target": "orden", "relation": "contains"}]}

    def test_lista_lo_que_usa_lo_cambiado_y_queda_fuera_del_diff(self):
        deps = impacto.dependientes(self.GRAFO, ["src/pagos/pago.ts"])
        self.assertEqual([("src/ordenes/orden.ts", 2, False), ("src/ui/panel.ts", 1, False),
                          ("src/ordenes/orden.spec.ts", 1, True)],
                         [(d["archivo"], d["usos"], d["es_test"]) for d in deps])
        dentro = impacto.dependientes(self.GRAFO, ["src/pagos/pago.ts", "src/ordenes/orden.ts"])
        self.assertEqual(["src/ui/panel.ts", "src/ordenes/orden.spec.ts"], [d["archivo"] for d in dentro],
                         "lo que la feature tambien cambia no es radio de impacto")
        self.assertEqual([], impacto.dependientes(self.GRAFO, ["src/util/otro.ts"]))

    def test_el_review_responde_por_cada_archivo_de_codigo_no_por_los_tests(self):
        deps = impacto.dependientes(self.GRAFO, ["src/pagos/pago.ts"])
        self.assertEqual(["src/ordenes/orden.ts", "src/ui/panel.ts"], impacto.sin_respuesta(deps, "# Review\n"))
        review = "## Radio de impacto\n\n- orden.ts: usa `total()`, que no cambio de firma.\n\n## Otra\n\npanel.ts\n"
        self.assertEqual(["src/ui/panel.ts"], impacto.sin_respuesta(deps, review), "nombrarlo fuera de la seccion no cuenta")
        self.assertEqual([], impacto.sin_respuesta(deps, review.replace("\n\n## Otra", "\n- src/ui/panel.ts: probado a mano")))

    def test_una_ruta_con_el_prefijo_del_repo_es_el_mismo_archivo(self):
        grafo = {"nodes": [{"id": "a", "source_file": "internal/pago.go", "repo": "ms-pagos-service"},
                           {"id": "b", "source_file": "internal/orden.go", "repo": "ms-ordenes-service"}],
                 "edges": [{"source": "b", "target": "a", "relation": "calls"}]}
        deps = impacto.dependientes(grafo, ["ms-pagos-service/internal/pago.go"])
        self.assertEqual(["ms-ordenes-service/internal/orden.go"], [d["archivo"] for d in deps])


# --- por que esta asi -----------------------------------------------------------

class PorQueTests(Repo):
    def test_un_archivo_lleva_a_las_features_que_lo_cambiaron_y_a_sus_decisiones(self):
        wt = self.con_feature(1, "done")
        escribir(wt / "src/a.txt", "2\n")
        sh("git", "commit", "-qam", "valor nuevo", cwd=wt)
        sh("git", "merge", "-q", "--no-ff", "--no-edit", "feature/1-x", cwd=self.root)
        merge = sh("git", "rev-parse", "HEAD", cwd=self.root)
        en_curso = self.con_feature(2, "in_progress")
        escribir(en_curso / "src/a.txt", "3\n")
        sh("git", "commit", "-qam", "otro valor", cwd=en_curso)
        data = self.backlog()
        data["features"][0].update(merge_commit=merge, closed_at="2026-12-10T10:00:00Z", leccion="el-verde-no-es-evidencia",
                                   decisiones={"DA-1": {"gana": "memoria", "origen": "arena", "motivo": "triplica el throughput"}},
                                   decisiones_impl=[{"id": "DI-1", "titulo": "se lee una vez", "porque": "evita abrir el archivo",
                                                     "se_aparta": {"de": "spec", "ref": "AC-1"}}])
        self.guardar(data)
        escribir(self.root / "docs/spec-feature-1-f1.md", "# Spec\n\n## Objetivo y cambio minimo\n\nEl valor publicado pasa a ser 2.\n")
        r = correr("porque.py", "src/a.txt", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        for esperado in ("EN CURSO, lo estan cambiando ahora: #2 f2", "#1 f1  [feature, done, cerrada 2026-12-10]",
                         "objetivo: El valor publicado pasa a ser 2.", "DA-1: gano 'memoria' (arena)",
                         "DI-1: se lee una vez - evita abrir el archivo [se aparta del spec: AC-1]",
                         "leccion: el-verde-no-es-evidencia", "documentos: docs/spec-feature-1-f1.md"):
            self.assertIn(esperado, r.stdout)

    def test_un_archivo_que_ninguna_feature_toco_lo_dice(self):
        r = correr("porque.py", "src/a.txt", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertIn("ninguna feature del backlog aparece en el historial", r.stdout)


# --- feature map al dia ---------------------------------------------------------

class MapaAlDiaTests(Repo):
    def mapa(self, **entrada) -> None:
        base = {"id": "pagos", "nombre": "Pagos", "feature_ids": [], "repos": [], "rutas_ui": [], "endpoints": [],
                "pasos_acceso": ["abrir /pagos"], "como_verificar": "true", "archivos_clave": [], "updated_at": "2020-01-01T00:00:00Z"}
        escribir(self.root / "harness" / "feature-map.json", json.dumps(
            {"version": 1, "app": {}, "features": {"pagos": dict(base, **entrada)}}))

    def auditar(self, *args: str) -> subprocess.CompletedProcess:
        return correr("mapa_al_dia.py", "auditar", *args, cwd=self.root)

    def test_un_mapa_que_coincide_con_el_codigo_pasa_y_anota_cuando_se_audito(self):
        escribir(self.root / "src/rutas.ts", "export const rutas = ['/pagos/historial', '/api/v1/cobros'];\n")
        sh("git", "add", "-A", cwd=self.root)
        sh("git", "commit", "-qm", "rutas", cwd=self.root)
        self.mapa(rutas_ui=["/pagos/historial"], endpoints=["POST /api/v1/cobros/:id"], archivos_clave=["src/rutas.ts"],
                  updated_at="2099-01-01T00:00:00Z")
        r = self.auditar()
        self.assertEqual(0, r.returncode, r.todo)
        mapa = json.loads((self.root / "harness" / "feature-map.json").read_text(encoding="utf-8"))
        self.assertEqual((1, 0), (mapa["auditoria"]["entradas"], mapa["auditoria"]["con_problemas"]))

    def test_dice_lo_que_ya_no_existe_lo_que_cambio_despues_y_lo_que_no_corre(self):
        self.mapa(rutas_ui=["/reembolsos/nuevo"], archivos_clave=["src/a.txt", "src/borrado.ts"], feature_ids=["99"],
                  como_verificar="exit 4")
        r = self.auditar("--correr")
        self.assertEqual(1, r.returncode)
        for esperado in ("nombra la feature #99, que no esta en el backlog", "el archivo clave src/borrado.ts ya no existe",
                         "src/a.txt cambio despues de la ultima actualizacion", "'reembolsos' no aparece en el codigo",
                         "`exit 4` termino con exit 4"):
            self.assertIn(esperado, r.todo)

    def test_sin_mapa_no_hay_nada_que_auditar(self):
        self.assertNotEqual(0, self.auditar().returncode)


# --- lecciones ----------------------------------------------------------------

class AprendizajeTests(Repo):
    def con_lecciones(self, *clases: str) -> None:
        data = self.backlog()
        data["features"] = [{"id": i, "name": f"f{i}", "status": "done", "leccion": c} for i, c in enumerate(clases, 1)]
        self.guardar(data)

    def test_una_leccion_repetida_sin_chequeo_falla_la_auditoria_y_el_cierre(self):
        self.con_lecciones("el-verde-no-es-evidencia", "el-verde-no-es-evidencia", "otra", "ninguna", "el-verde-no-es-evidencia")
        p = {"root": self.root, "harness": self.root / "harness"}
        data = self.backlog()
        self.assertEqual(3, aprendizaje.repetidas(p, data)[0]["veces"])
        self.assertIn("ya cerro 3 features", aprendizaje.problema_al_cerrar(p, data, "el-verde-no-es-evidencia"))
        self.assertIsNone(aprendizaje.problema_al_cerrar(p, data, "otra"))
        self.assertIsNone(aprendizaje.problema_al_cerrar(p, data, "ninguna"))
        r = correr("aprendizaje.py", "auditar", cwd=self.root)
        self.assertEqual(1, r.returncode)
        self.assertIn("sin chequeo que la mida", r.todo)

    def test_queda_cubierta_con_un_guardrail_promovido_o_con_la_declaracion_del_usuario(self):
        self.con_lecciones("x", "x", "x")
        r = correr("aprendizaje.py", "declarar", "--leccion", "x", "--motivo", "depende del criterio del revisor", cwd=self.root)
        self.assertNotEqual(0, r.returncode, "sin --yes no declara el agente")
        r = correr("aprendizaje.py", "declarar", "--leccion", "x", "--motivo", "depende del criterio del revisor", "--yes",
                   cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertEqual(0, correr("aprendizaje.py", "auditar", cwd=self.root).returncode)
        data = self.backlog()
        data.pop("lecciones_sin_guardrail")
        self.guardar(data)
        escribir(self.root / "harness" / "guardrails.json", json.dumps(
            {"version": 1, "perfil": "estandar", "reglas": [{"id": "g1", "patron": "x", "mensaje": "m", "origen_skill": "x"}]}))
        self.assertEqual(0, correr("aprendizaje.py", "auditar", cwd=self.root).returncode)

    def test_el_umbral_es_del_proyecto(self):
        self.con_lecciones("x", "x")
        p = {"root": self.root, "harness": self.root / "harness"}
        data = self.backlog()
        self.assertEqual([], aprendizaje.repetidas(p, data))
        data["rules"]["lecciones_umbral"] = 2
        self.assertEqual(1, len(aprendizaje.repetidas(p, data)))
        data["rules"]["lecciones_umbral"] = 1
        self.assertRaises(ValueError, aprendizaje.repetidas, p, data)


# --- optimizacion ---------------------------------------------------------------

class OptimizarTests(Repo):
    def test_un_intento_se_acepta_solo_si_mejora_mas_que_el_ruido(self):
        wt = self.con_feature()
        escribir(wt / "bench.sh", "cat valor.txt\n")
        escribir(wt / "valor.txt", "ms: 400\n")
        r = correr("optimizar.py", "iniciar", "--feature", "1", "--comando", "sh bench.sh", "--metrica", r"ms: (\d+)",
                   "--objetivo", "200", "--repeticiones", "3", cwd=self.root)
        self.assertEqual(0, r.returncode, r.todo)
        self.assertEqual(400.0, self.backlog()["features"][0]["optimizacion"]["base"]["mediana"])
        intento = lambda nota: correr("optimizar.py", "intento", "--feature", "1", "--nota", nota, cwd=self.root)  # noqa: E731
        r = intento("sin cambio real")
        self.assertEqual(1, r.returncode)
        self.assertIn("Revierte ese cambio", r.todo)
        self.assertEqual(1, len(optimizar.problemas(self.backlog()["features"][0])), "sin intento aceptado no hay entrega")
        escribir(wt / "valor.txt", "ms: 250\n")
        r = intento("cache del listado")
        self.assertEqual(0, r.returncode, r.todo)
        self.assertIn("todavia no", r.stdout)
        self.assertIn("no llega al objetivo", optimizar.problemas(self.backlog()["features"][0])[0])
        escribir(wt / "valor.txt", "ms: 150\n")
        self.assertEqual(0, intento("indice en la consulta").returncode)
        f = self.backlog()["features"][0]
        self.assertEqual([], optimizar.problemas(f))
        md = "\n".join(optimizar.markdown(f["optimizacion"]))
        self.assertIn("- Antes: 400.0", md)
        self.assertIn("- Despues: 150.0", md)
        self.assertIn("| 1 | sin cambio real | 400.0 | revertir", md)

    def test_no_se_cambia_la_vara_a_mitad_de_camino_ni_se_mide_con_un_comando_que_falla(self):
        wt = self.con_feature()
        escribir(wt / "bench.sh", "exit 3\n")
        ini = lambda *a: correr("optimizar.py", "iniciar", "--feature", "1", "--repeticiones", "3", *a, cwd=self.root)  # noqa: E731
        r = ini("--comando", "sh bench.sh")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("no se pudo medir limpia", r.todo)
        self.assertNotEqual(0, correr("optimizar.py", "iniciar", "--feature", "1", "--comando", "true", "--repeticiones", "2",
                                      cwd=self.root).returncode, "dos repeticiones no distinguen el ruido")
        self.assertEqual(0, ini("--comando", "true").returncode)
        r = ini("--comando", "sleep 0")
        self.assertNotEqual(0, r.returncode)
        self.assertIn("--reiniciar", r.todo)
        self.assertIn("AC [rendimiento] exige", optimizar.problemas({"id": 9})[0])


# --- paridad visual -------------------------------------------------------------

def png(ruta: Path, ancho: int, alto: int, color=(255, 255, 255, 255), manchas: dict | None = None, rgb: bool = False) -> None:
    """Un PNG de 8 bits sin entrelazar, RGBA o RGB, con algunos pixeles de otro color."""
    n = 3 if rgb else 4
    crudo = bytearray()
    for y in range(alto):
        crudo.append(0)
        for x in range(ancho):
            crudo += bytes((manchas or {}).get((x, y), color)[:n])

    def trozo(tipo: bytes, cuerpo: bytes) -> bytes:
        return struct.pack(">I", len(cuerpo)) + tipo + cuerpo + struct.pack(">I", zlib.crc32(tipo + cuerpo) & 0xFFFFFFFF)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", ancho, alto, 8, 2 if rgb else 6, 0, 0, 0))
                     + trozo(b"IDAT", zlib.compress(bytes(crudo))) + trozo(b"IEND", b""))


class ParidadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-paridad-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_cuenta_los_pixeles_que_difieren_mas_que_la_tolerancia(self):
        negro = (0, 0, 0, 255)
        png(self.tmp / "base.png", 10, 10)
        png(self.tmp / "igual.png", 10, 10, rgb=True)                       # el mismo dibujo en otro formato
        png(self.tmp / "casi.png", 10, 10, manchas={(0, 0): (250, 250, 250, 255)})
        png(self.tmp / "distinta.png", 10, 10, manchas={(x, 0): negro for x in range(5)})
        png(self.tmp / "grande.png", 12, 10)
        cmp = lambda otro: paridad.comparar(self.tmp / "base.png", self.tmp / otro)  # noqa: E731
        self.assertEqual(0, cmp("igual.png")["distintos"])
        self.assertEqual(0, cmp("casi.png")["distintos"], "una diferencia menor que la tolerancia es ruido de render")
        self.assertEqual((5, 0.05), (cmp("distinta.png")["distintos"], cmp("distinta.png")["fraccion"]))
        self.assertFalse(cmp("grande.png")["ok_tamano"])
        r = correr("paridad.py", "comparar", str(self.tmp / "base.png"), str(self.tmp / "distinta.png"), cwd=self.tmp)
        self.assertEqual(1, r.returncode)
        r = correr("paridad.py", "comparar", str(self.tmp / "base.png"), str(self.tmp / "distinta.png"), "--umbral", "0.1",
                   cwd=self.tmp)
        self.assertEqual(0, r.returncode, r.todo)

    def test_una_feature_visual_necesita_su_base_y_cada_captura_dentro_del_umbral(self):
        p, f = {"docs": self.tmp / "docs"}, {"id": 7}
        data = {"rules": {}}
        self.assertIn("al menos una imagen base", paridad.problemas(p, data, f)[0][0])
        base, actual = self.tmp / "docs/visual/7/base", self.tmp / "docs/visual/7/actual"
        png(base / "inicio.png", 20, 20)
        png(base / "pago.png", 20, 20)
        self.assertEqual(2, len(paridad.problemas(p, data, f)[0]), "faltan las dos capturas")
        png(actual / "inicio.png", 20, 20)
        png(actual / "pago.png", 20, 20, manchas={(x, y): (0, 0, 0, 255) for x in range(20) for y in range(2)})
        faltas, detalle = paridad.problemas(p, data, f)
        self.assertEqual(1, len(faltas))
        self.assertIn("pago.png: 10.00% de los pixeles difiere", faltas[0])
        self.assertEqual(1, len(detalle))
        self.assertEqual([], paridad.problemas(p, {"rules": {"paridad_umbral": 0.2}}, f)[0])
        self.assertRaises(ValueError, paridad.problemas, p, {"rules": {"paridad_umbral": 5}}, f)

    def test_un_archivo_que_no_es_un_png_legible_se_dice(self):
        escribir(self.tmp / "no.png", "hola")
        self.assertRaises(paridad.NoSoportado, paridad.leer_png, self.tmp / "no.png")


# --- features que cruzan repos ----------------------------------------------------

class MultiRepoTests(unittest.TestCase):
    """Una raiz que no es un repo, con dos repos adentro y una feature que cambia los dos."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-multi-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.root = self.tmp / "proyecto"
        escribir(self.root / "docs" / "nota.md", "nota\n")
        self.filas = []
        for nombre in ("alpha", "beta"):
            repo = self.root / nombre
            repo.mkdir()
            sh("git", "init", "-q", "-b", "develop", cwd=repo)
            sh("git", "config", "user.email", "t@example.invalid", cwd=repo)
            sh("git", "config", "user.name", "Tester", cwd=repo)
            escribir(repo / "valor.txt", "1\n")
            escribir(repo / "otro.txt", "a\nb\nc\nd\ne\nf\n")
            sh("git", "add", "-A", cwd=repo)
            sh("git", "commit", "-q", "-m", "base", cwd=repo)
            base = sh("git", "rev-parse", "HEAD", cwd=repo)
            wt = self.tmp / "wt" / nombre
            sh("git", "worktree", "add", "-q", "-b", "feature/1-x", str(wt), "develop", cwd=repo)
            escribir(wt / "valor.txt", "2\n")
            escribir(wt / "tests" / "check.sh", "grep -qx 2 valor.txt\n")
            sh("git", "add", "-A", cwd=wt)
            sh("git", "commit", "-q", "-m", "feature", cwd=wt)
            self.filas.append({"microservicio": nombre, "repo": str(repo), "worktree": str(wt), "base_sha": base,
                               "source_sha": sh("git", "rev-parse", "HEAD", cwd=wt), "target_branch": "develop",
                               "target_sha": base})
        self.p = {"root": self.root, "docs": self.root / "docs"}
        self.data = {"rules": {"rama_base": "develop"}, "features": []}
        self.f = {"id": 1, "name": "cruza", "kind": "bug", "status": "in_progress", "tdd_rojo": True,
                  "microservicios": ["alpha", "beta"], "multi_repo": {"version": 1, "feature": "1", "repos": self.filas}}

    def test_el_comando_corre_sobre_una_copia_de_la_raiz_con_cada_repo_en_su_base(self):
        bases = playbook.Bases(self.p, self.data, self.f)
        try:
            correr = lambda cmd, con_tests=False: bases.correr(cmd, 60, con_tests)[0]  # noqa: E731
            self.assertEqual(0, correr("grep -qx 1 alpha/valor.txt && grep -qx 1 beta/valor.txt"), "los dos repos en su base")
            self.assertNotEqual(0, correr("grep -qx 2 alpha/valor.txt"))
            wt_alpha = self.filas[0]["worktree"]
            self.assertNotEqual(0, correr(f"grep -qx 2 {wt_alpha}/valor.txt"),
                                "la ruta al worktree de la feature se cambia por la de la copia")
            self.assertEqual(0, correr("test -f docs/nota.md"), "lo que la feature no toca se ve tal como esta")
            self.assertNotEqual(0, correr("test -f alpha/tests/check.sh"), "sin los tests de la rama, el test nuevo no existe")
            self.assertEqual(0, correr("test -f alpha/tests/check.sh", con_tests=True))
            self.assertNotEqual(0, correr("cd alpha && sh tests/check.sh", con_tests=True), "el test nuevo falla sobre el codigo viejo")
        finally:
            bases.cerrar()
        for fila in self.filas:
            self.assertEqual(2, len(sh("git", "worktree", "list", cwd=Path(fila["repo"])).splitlines()),
                             "no quedan arboles temporales registrados en el repo")
            self.assertEqual("", sh("git", "status", "--porcelain", cwd=Path(fila["repo"])))

    def test_verify_mide_la_reproduccion_de_un_bug_que_cruza_repos(self):
        spec = ("# Spec\n\n## Criterios de aceptacion\n\n"
                "- AC-1 [reproduccion]: alpha publica 2. `verificar: cd alpha && sh tests/check.sh`\n"
                "- AC-2 [invariante]: beta conserva su otro archivo. `verificar: test -f beta/otro.txt`\n"
                "- AC-3: el archivo existe. `verificar: test -f beta/valor.txt`\n")
        fallos, lineas, avisos = playbook.verificar(self.p, self.data, self.f, spec, 60)
        self.assertEqual([], avisos, "ya no queda 'sin medir' por ser multi-repo")
        texto = "\n".join(lineas)
        self.assertIn("[ok] AC-1 [reproduccion] falla en la base, como debe", texto)
        self.assertIn("[ok] AC-2 [invariante] pasa en la base", texto)
        self.assertIn("[!!] AC-3 PASA sobre el codigo de la base", texto)
        self.assertEqual(1, fallos)

    def test_la_base_atrasada_y_los_choques_se_miden_repo_por_repo(self):
        self.assertEqual([], enjambre.base_atrasada(self.p, self.data, self.f))
        alpha = Path(self.filas[0]["repo"])
        escribir(alpha / "valor.txt", "9\n")                                  # otra feature cerro sobre el mismo archivo
        sh("git", "commit", "-qam", "otra", cwd=alpha)
        self.assertEqual(["alpha/valor.txt"], enjambre.base_atrasada(self.p, self.data, self.f))
        otra_wt = self.tmp / "wt" / "alpha-2"
        sh("git", "worktree", "add", "-q", "-b", "feature/2-y", str(otra_wt), self.filas[0]["base_sha"], cwd=alpha)
        escribir(otra_wt / "valor.txt", "3\n")
        sh("git", "commit", "-qam", "dos", cwd=otra_wt)
        g = {"id": 2, "name": "sola", "status": "in_progress", "worktree": str(otra_wt), "base_branch": self.filas[0]["base_sha"]}
        pares, sin_medir = enjambre.choques(self.p, dict(self.data, features=[self.f, g]))
        self.assertEqual([(1, 2, ["alpha/valor.txt"])], [(a["id"], b["id"], c) for a, b, c in pares])
        self.assertEqual([], sin_medir)

    def test_la_nota_de_relevo_guarda_el_commit_de_cada_repo(self):
        head, sucio = relevo.estado_del_arbol(self.f)
        self.assertRegex(head, r"^alpha=[0-9a-f]{12} beta=[0-9a-f]{12}$")
        self.assertEqual([], sucio)
        escribir(Path(self.filas[1]["worktree"]) / "nuevo.txt", "x\n")
        self.assertEqual(["beta/nuevo.txt"], relevo.estado_del_arbol(self.f)[1])
        f = dict(self.f, relevo={"hecho": "x", "sigue": "y", "head": head, "sin_commit": []})
        self.assertIn("sin commitear que la nota de relevo no menciona", relevo.problema(f))


# --- dominio critico ------------------------------------------------------------

class FormalTests(unittest.TestCase):
    SPEC = ("# Spec\n\n## Propiedades\n\n- P-1: un folio no se asigna dos veces, ni con dos pedidos simultaneos\n\n"
            "## Criterios de aceptacion\n\n- AC-1 [costura: servicio] [formal]: P-1 se cumple. `verificar: make tlc`\n")

    def test_se_detecta_por_el_nombre_o_el_servicio_y_el_proyecto_elige_las_palabras(self):
        data = {"rules": {}}
        self.assertTrue(formal.es_critica(data, {"id": 1, "name": "Asignación de folios por sucursal"})[0])
        self.assertTrue(formal.es_critica(data, {"id": 1, "name": "reintentos", "microservicios": ["ms-pagos-service"]})[0])
        self.assertFalse(formal.es_critica(data, {"id": 1, "name": "Folleto de bienvenida y apagado de luces"})[0])
        self.assertFalse(formal.es_critica({"rules": {"dominio_critico": []}}, {"id": 1, "name": "cobro"})[0])
        self.assertTrue(formal.es_critica({"rules": {"dominio_critico": ["nomina"]}}, {"id": 1, "name": "Cierre de nómina"})[0])
        self.assertRaises(ValueError, formal.es_critica, {"rules": {"dominio_critico": "pagos"}}, {"id": 1, "name": "x"})

    def test_la_marca_del_usuario_manda_sobre_las_palabras(self):
        data = {"rules": {}}
        f = {"id": 1, "name": "pagos", "critica": {"valor": False, "motivo": "es solo el texto de ayuda", "por": "u"}}
        self.assertFalse(formal.es_critica(data, f)[0])
        self.assertEqual([], formal.problemas_spec(data, f, "# Spec\n"))

    def test_el_spec_y_el_diff_tambien_dicen_si_una_feature_es_critica(self):
        """El nombre puede callar lo que la feature toca: 'Reintento de envio' no dice folio."""
        f = {"id": 1, "name": "Reintento de envio", "microservicios": ["fn-envios-api"]}
        data = {"rules": {"dominio_critico": ["folio", "caf", "timbre"], "rutas_criticas": ["pkg-x-core/sii/**", "**/folio*.go"]}}
        self.assertFalse(formal.es_critica(data, f)[0])
        spec = ("# Spec\n\n## Objetivo y cambio minimo\n\nReintentar el envio sin pedir un CAF nuevo.\n\n"
                "## Criterios de aceptacion\n\n- AC-1: reintenta. `verificar: true`\n")
        self.assertEqual((True, "el objetivo o un AC de su spec nombran 'caf'"), formal.es_critica(data, f, spec))
        limpio = spec.replace("sin pedir un CAF nuevo", "tres veces") + "\n## Riesgos\n\nNo toca el timbre.\n"
        self.assertFalse(formal.es_critica(data, f, limpio)[0], "solo cuentan el objetivo y los AC, no las notas")
        critica, por_que = formal.es_critica(data, f, limpio, ["pkg-x-core/sii/envio.go"])
        self.assertTrue(critica)
        self.assertIn("su diff toca pkg-x-core/sii/envio.go", por_que)
        self.assertTrue(formal.es_critica(data, f, limpio, ["fn-envios-api/internal/folio_caf.go"])[0])
        self.assertTrue(formal.es_critica({"rules": {"rutas_criticas": ["sii/**"]}}, f, limpio, ["pkg-x-core/sii/envio.go"])[0],
                        "el glob vale con o sin el nombre del repo delante")
        self.assertFalse(formal.es_critica(data, f, limpio, ["pkg-x-core/pdf/plantilla.go"])[0])
        marcada = dict(f, critica={"valor": False, "motivo": "solo cambia el texto del log", "por": "u"})
        self.assertFalse(formal.es_critica(data, marcada, spec, ["pkg-x-core/sii/envio.go"])[0], "la marca del usuario manda")
        self.assertRaises(ValueError, formal.es_critica, {"rules": {"rutas_criticas": "sii/**"}}, f, limpio, ["a.go"])
        self.assertEqual(2, len(formal.problemas_spec(data, f, limpio, ["pkg-x-core/sii/envio.go"])))

    def test_una_feature_critica_declara_propiedades_y_las_comprueba_con_un_comando(self):
        data, f = {"rules": {}}, {"id": 1, "name": "cobro idempotente"}
        faltas = formal.problemas_spec(data, f, "# Spec\n\n## Criterios de aceptacion\n\n- AC-1: cobra. `verificar: true`\n")
        self.assertEqual(2, len(faltas))
        self.assertIn("`## Propiedades`", faltas[0])
        self.assertIn("AC `[formal]`", faltas[1])
        self.assertEqual([], formal.problemas_spec(data, f, self.SPEC))
        sin_comando = self.SPEC.replace(" `verificar: make tlc`", "")
        self.assertIn("AC-1 [formal] no declara comando", formal.problemas_spec(data, f, sin_comando)[0])
        self.assertEqual([], formal.problemas_spec(data, {"id": 2, "name": "menu lateral"}, "# Spec\n"))


# --- autonomia ------------------------------------------------------------------

def cerrada(i: int, limpia: bool = True, **extra) -> dict:
    f = {"id": i, "name": f"f{i}", "status": "done", "playbook": True, "closed_at": f"2026-12-{i:02d}T10:00:00Z",
         "revisiones": [{"veredicto": "approved" if limpia else "changes_requested"}], "last_verify": {"fallos": 0}}
    f.update(extra)
    return f


class AutonomiaNivelTests(unittest.TestCase):
    def data(self, feats: list[dict], nivel: str | None = None, habilitada: bool = True, desde: str = "2026-12-01T00:00:00Z") -> dict:
        d = {"rules": {"autonomia": habilitada}, "features": feats}
        if nivel:
            d["autonomia"] = {"nivel": nivel, "desde": desde}
        return d

    def test_sin_la_regla_del_proyecto_el_nivel_es_asistido_diga_lo_que_diga_el_registro(self):
        d = self.data([cerrada(i) for i in range(1, 11)], nivel="autonomo", habilitada=False)
        self.assertEqual("asistido", autonomia.nivel(d))
        self.assertEqual("asistido", autonomia.evaluar(d)[0])
        self.assertFalse(autonomia.cierre_exige_persona(d))
        self.assertRaises(ValueError, autonomia.nivel, {"rules": {"autonomia": "si"}})

    def test_sube_a_supervisado_con_la_ventana_llena_y_limpia(self):
        self.assertEqual("asistido", autonomia.evaluar(self.data([cerrada(i) for i in range(1, 10)]))[0], "9 no llenan la ventana")
        self.assertEqual("supervisado", autonomia.evaluar(self.data([cerrada(i) for i in range(1, 11)]))[0])
        tres_sucias = [cerrada(i, limpia=i > 3) for i in range(1, 11)]
        self.assertEqual("asistido", autonomia.evaluar(self.data(tres_sucias))[0])
        con_incidente = [cerrada(i, incidentes=[{"tipo": "revert", "at": "2026-11-01"}] if i == 5 else None) for i in range(1, 11)]
        self.assertEqual("asistido", autonomia.evaluar(self.data(con_incidente))[0])

    def test_sube_a_autonomo_solo_si_el_aprobador_coincidio_con_la_persona(self):
        def feats(coinciden: int) -> list[dict]:
            return [cerrada(i, aprobador={"veredicto": "aprobar", "coincide": i <= coinciden, "at": f"2026-12-{i:02d}"})
                    for i in range(1, 11)]
        self.assertEqual("autonomo", autonomia.evaluar(self.data(feats(9), "supervisado"))[0])
        self.assertEqual("supervisado", autonomia.evaluar(self.data(feats(8), "supervisado"))[0])
        sin_veredictos = [cerrada(i) for i in range(1, 11)]
        self.assertEqual("supervisado", autonomia.evaluar(self.data(sin_veredictos, "supervisado"))[0])
        self.assertEqual("supervisado", autonomia.evaluar(self.data(feats(10)))[0], "sube de a un nivel")

    def test_un_incidente_nuevo_baja_un_nivel_de_inmediato_y_uno_viejo_no_vuelve_a_bajar(self):
        feats = [cerrada(i) for i in range(1, 11)]
        feats[0]["incidentes"] = [{"tipo": "rojo-postmerge", "at": "2026-12-15T00:00:00Z"}]
        nuevo, motivo, _ = autonomia.evaluar(self.data(feats, "autonomo", desde="2026-12-10T00:00:00Z"))
        self.assertEqual("supervisado", nuevo)
        self.assertIn("rojo-postmerge", motivo)
        self.assertEqual("supervisado", autonomia.evaluar(self.data(feats, "supervisado", desde="2026-12-16T00:00:00Z"))[0])

    def test_baja_si_las_features_dejan_de_cerrar_limpias_y_los_umbrales_son_del_proyecto(self):
        cinco_limpias = [cerrada(i, limpia=i <= 5) for i in range(1, 11)]
        self.assertEqual("supervisado", autonomia.evaluar(self.data(cinco_limpias, "autonomo"))[0])
        d = self.data([cerrada(i) for i in range(1, 4)])
        d["rules"]["autonomia_umbrales"] = {"ventana": 3, "limpias_supervisado": 3}
        self.assertEqual("supervisado", autonomia.evaluar(d)[0])
        d["rules"]["autonomia_umbrales"] = {"inventado": 3}
        self.assertRaises(ValueError, autonomia.evaluar, d)

    def test_una_feature_no_es_limpia_con_enmiendas_verify_en_rojo_o_sin_registro_de_review(self):
        self.assertTrue(autonomia.limpia(cerrada(1))[0])
        self.assertIn("enmendo", autonomia.limpia(cerrada(1, enmiendas=[{"id": "E-1"}]))[1])
        self.assertIn("verify", autonomia.limpia(cerrada(1, last_verify={"fallos": 2}))[1])
        self.assertIn("no hay registro", autonomia.limpia(cerrada(1, revisiones=[]))[1])
        self.assertIn("changes_requested", autonomia.limpia(cerrada(1, limpia=False))[1])

    def test_aplicar_deja_el_cambio_con_su_motivo_en_el_historial(self):
        tmp = Path(tempfile.mkdtemp(prefix="harness-aut-")).resolve()
        self.addCleanup(shutil.rmtree, tmp, True)
        d = self.data([cerrada(i) for i in range(1, 11)])
        self.assertEqual(("asistido", "supervisado"), autonomia.aplicar({"progress": tmp / "progress"}, d))
        self.assertEqual("supervisado", d["autonomia"]["nivel"])
        self.assertEqual("asistido", d["autonomia"]["historial"][0]["de"])
        self.assertIn("autonomia: asistido -> supervisado", (tmp / "progress/history.md").read_text(encoding="utf-8"))
        self.assertIsNone(autonomia.aplicar({"progress": tmp / "progress"}, d), "sin veredictos contrastados no sigue subiendo")


class AprobadorTests(unittest.TestCase):
    SPEC = ("# Spec - Feature #1: caso\n\nEstado: draft\n\n## Objetivo y cambio minimo\n\nEl valor pasa a ser 2.\n\n"
            "## Criterios de aceptacion\n\n- AC-1: el valor es 2. `verificar: true`\n")

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="harness-aprob-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.p = {"docs": self.tmp / "docs", "root": self.tmp}
        self.f = {"id": 1, "name": "caso"}

    def aprobacion(self, veredicto: str = "aprobar", huella: str | None = None, no: str | None = None, sin: str | None = None) -> None:
        filas = "".join(f"| {c} | {'no' if c == no else 'si'} | el spec lo dice en su seccion de objetivo |\n"
                        for c in autonomia.CRITERIOS if c != sin)
        escribir(self.p["docs"] / "aprobacion-1.md", f"# Aprobacion - Feature #1\n\nHuella: {huella or autonomia.huella(self.SPEC)}\n"
                 f"Veredicto: {veredicto}\n\n| Criterio | Cumple | En que te basas |\n| --- | --- | --- |\n{filas}")

    def interrogatorio(self) -> None:
        escribir(self.p["docs"] / "interrogatorio-1.md", "| # | Objecion | Severidad | Respuesta |\n| --- | --- | --- | --- |\n"
                 + "".join(f"| {i} | El AC-1 no cubre el caso numero {i} del valor | menor | Se agrego al spec como parte del AC-1 |\n"
                           for i in (1, 2, 3)))

    def test_el_sello_del_spec_no_cambia_la_huella_y_cambiar_un_ac_si(self):
        sellado = self.SPEC.replace("Estado: draft", "Estado: approved\nAprobado: T · 2026-12-19")
        self.assertEqual(autonomia.huella(self.SPEC), autonomia.huella(sellado))
        self.assertNotEqual(autonomia.huella(self.SPEC), autonomia.huella(self.SPEC.replace("el valor es 2", "el valor es 3")))
        self.assertNotEqual(autonomia.huella(self.SPEC), autonomia.huella(self.SPEC.replace("pasa a ser 2", "pasa a ser 3")))

    def test_el_documento_del_aprobador_vale_con_veredicto_huella_del_spec_y_los_cinco_criterios(self):
        self.assertIn("falta aprobacion-1.md", autonomia.problemas_aprobacion(self.p, self.f, self.SPEC)[0])
        self.aprobacion()
        self.assertEqual([], autonomia.problemas_aprobacion(self.p, self.f, self.SPEC))
        self.aprobacion(huella="0" * 16)
        self.assertIn("otra version del spec", autonomia.problemas_aprobacion(self.p, self.f, self.SPEC)[0])
        self.aprobacion(no="alcance")
        self.assertIn("dice aprobar con el criterio `alcance` en no", autonomia.problemas_aprobacion(self.p, self.f, self.SPEC)[0])
        self.aprobacion("rechazar", no="alcance")
        self.assertEqual([], autonomia.problemas_aprobacion(self.p, self.f, self.SPEC), "un rechazo bien fundado es un veredicto valido")
        self.aprobacion(sin="riesgo")
        self.assertIn("falta la fila del criterio `riesgo`", autonomia.problemas_aprobacion(self.p, self.f, self.SPEC)[0])

    def test_el_aprobador_reemplaza_a_la_persona_solo_en_nivel_autonomo_fuera_del_dominio_critico(self):
        self.aprobacion()
        self.interrogatorio()
        autonomo = {"rules": {"autonomia": True}, "autonomia": {"nivel": "autonomo"}, "features": []}
        self.assertEqual([], autonomia.puede_aprobar_solo(self.p, autonomo, self.f, self.SPEC))
        sin_regla = {"rules": {}, "autonomia": {"nivel": "autonomo"}, "features": []}
        self.assertIn("no esta habilitada", autonomia.puede_aprobar_solo(self.p, sin_regla, self.f, self.SPEC)[0])
        supervisado = {"rules": {"autonomia": True}, "autonomia": {"nivel": "supervisado"}, "features": []}
        self.assertIn("nivel supervisado, no autonomo", autonomia.puede_aprobar_solo(self.p, supervisado, self.f, self.SPEC)[0])
        critica = dict(self.f, name="cobro con tarjeta")
        self.assertTrue(any("dominio critico" in x for x in autonomia.puede_aprobar_solo(self.p, autonomo, critica, self.SPEC)))
        self.aprobacion("rechazar", no="criterios")
        self.assertTrue(any("rechazo el spec" in x for x in autonomia.puede_aprobar_solo(self.p, autonomo, self.f, self.SPEC)))
        self.aprobacion()
        (self.p["docs"] / "interrogatorio-1.md").unlink()
        self.assertTrue(any(x.startswith("interrogatorio:") for x in autonomia.puede_aprobar_solo(self.p, autonomo, self.f, self.SPEC)))

    def test_la_decision_de_la_persona_queda_contrastada_con_el_veredicto_del_aprobador(self):
        self.aprobacion("rechazar", no="alcance")
        f = dict(self.f)
        autonomia.anotar_decision_humana(self.p, f, self.SPEC, aprobo=True)
        self.assertEqual(("rechazar", False), (f["aprobador"]["veredicto"], f["aprobador"]["coincide"]))
        self.aprobacion()
        autonomia.anotar_decision_humana(self.p, f, self.SPEC, aprobo=True)
        self.assertTrue(f["aprobador"]["coincide"])
        g = dict(self.f)
        self.aprobacion(huella="0" * 16)
        autonomia.anotar_decision_humana(self.p, g, self.SPEC, aprobo=True)
        self.assertNotIn("aprobador", g, "un veredicto sobre otro spec no se contrasta")


if __name__ == "__main__":
    unittest.main()
