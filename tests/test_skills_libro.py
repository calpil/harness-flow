"""Los libros entran al arnes como skills de libro, una por paso.

Hoy son cuatro: Code Complete (McConnell), The Pragmatic Programmer (Hunt y Thomas),
Design Patterns (Gamma, Helm, Johnson y Vlissides) y Designing Data-Intensive
Applications (Kleppmann), este ultimo con una skill por capitulo mas la del revisor
(decision del usuario, 2026-12-19).
El primero ya estaba resumido en `references/code-complete-mcconnell.md`, pero como
un solo archivo de 118 KB atado a una norma de cuatro lineas: nada decia que parte
le toca al leader, cual al implementer, cual al revisor y cual al cierre, y el acta
se conformaba con cualquier seccion leida. Lo que estos tests fijan:

1. Hay un registro (`normas.LIBROS`, `normas.SKILLS_LIBRO`) y una skill por paso
   en `skills/`, cada una con su frontmatter, sus reglas, su checklist y sus
   capitulos o secciones. Las de cada libro cubren sus partes una sola vez (35
   capitulos, 46 secciones, 6 capitulos, 12 capitulos).
2. Cada skill se lee con `normas.py --ref <skill>` (indice, seccion o entera) y la
   lectura queda registrada con el nombre de la skill.
3. Cada paso recibe las suyas: el borrador del rol producto, el brief (leader e
   implementer), el briefing del revisor y `normas.py --skills --paso cierre`.
4. El spec y el diff activan skills con senales que no dependen de una opinion.
   Una interfaz o un tipo con nombre de patron declarados en el diff detectan la
   norma `patrones`.
5. Cada skill pertenece a una norma. Con esa norma en `si`, `gate.py revision`
   exige leidas TODAS sus skills de libro (decision del usuario). Las activadas
   van marcadas: por esas se empieza. Rige para los specs aprobados desde que
   existe (`skills_libro`); las de DDIA, desde que entraron (`skills_ddia`): a una
   feature en curso no se le cambia la regla cuando entra un libro.
6. El sellado del spec y el cierre avisan de la skill de su paso sin leer. No bloquean.
7. Las skills quedan donde Claude Code y Hermes las cargan como skills nativas.
8. Los redactores encontraron inconsistencias que el arnes ya tenia. Quedaron
   cerradas: tres hallazgos sin severidad entraron al registro como mayores, las
   plantillas ya no invitan a un patron sin eje, el catalogo dice quien manda
   entre Hide Delegate y Middle Man, y las cuatro decisiones caras son una lista.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest

RAIZ = Path(__file__).resolve().parents[1]
SCRIPTS = RAIZ / "scripts"
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import acta_normas  # noqa: E402
import comun  # noqa: E402
import normas  # noqa: E402
from test_normas_consulta import REGLAS, REVIEW, SPEC, Repo, escribir, harness  # noqa: E402

IDS = [s["id"] for s in normas.SKILLS_LIBRO]
MARCADA = {"id": 1, "name": "cobro", "status": "in_progress", "normas_en_acta": True, "skills_libro": True,
           "skills_ddia": True, "base_branch": "main"}
DDIA = [s["id"] for s in normas.SKILLS_LIBRO if s["libro"] == "ddia"]


def frontmatter(texto: str) -> dict[str, str]:
    assert texto.startswith("---\n"), "la skill no empieza con frontmatter"
    campos = {}
    for ln in texto.split("---", 2)[1].splitlines():
        if ":" in ln and not ln.startswith((" ", "\t")):
            k, v = ln.split(":", 1)
            campos[k.strip()] = v.strip().strip("\"'")
    return campos


class RegistroTests(unittest.TestCase):
    def test_las_partes_de_cada_libro_estan_cubiertas_una_sola_vez(self):
        self.assertEqual({"code-complete": 35, "pragmatic-programmer": 46, "design-patterns": 6, "ddia": 12},
                         {k: v["partes"] for k, v in normas.LIBROS.items()})
        for clave, libro in normas.LIBROS.items():
            with self.subTest(libro=clave):
                partes = [c for s in normas.SKILLS_LIBRO if s["libro"] == clave for c in s["capitulos"]]
                self.assertEqual(list(range(1, libro["partes"] + 1)), sorted(partes))

    def test_un_libro_general_tiene_skill_en_cada_paso_y_todos_tienen_la_del_revisor(self):
        """Un catalogo (Design Patterns) no tiene nada que decir del cierre: no se le inventa una skill."""
        self.assertEqual({"code-complete": True, "pragmatic-programmer": True, "design-patterns": False,
                          "ddia": False},
                         {k: v["general"] for k, v in normas.LIBROS.items()})
        for clave, libro in normas.LIBROS.items():
            for paso in (normas.PASOS if libro["general"] else ("leader", "implementer", "revisor")):
                with self.subTest(libro=clave, paso=paso):
                    self.assertTrue([s for s in normas.SKILLS_LIBRO if s["libro"] == clave and paso in s["pasos"]])

    def test_ddia_va_por_capitulo_y_su_revisor_junta_la_checklist_de_todo_el_libro(self):
        """Decision del usuario (2026-12-19): una skill por capitulo, con su numero en el nombre, mas la del revisor."""
        por_capitulo = [s for s in normas.SKILLS_LIBRO if s["libro"] == "ddia" and s["capitulos"]]
        self.assertEqual(12, len(por_capitulo))
        for s in por_capitulo:
            with self.subTest(skill=s["id"]):
                self.assertEqual(1, len(s["capitulos"]))
                self.assertTrue(s["id"].startswith(f"ddia-{s['capitulos'][0]:02d}-"))
                self.assertNotIn("revisor", s["pasos"], "la del revisor es una sola")
        revisor = next(s for s in normas.SKILLS_LIBRO if s["id"] == "ddia-revision")
        self.assertEqual(((), ("revisor",)), (revisor["capitulos"], revisor["pasos"]))
        self.assertEqual("checklist de todo el libro", normas._partes(revisor))
        texto = normas.ruta_skill("ddia-revision").read_text(encoding="utf-8")
        for s in por_capitulo:
            with self.subTest(nombra=s["id"]):
                self.assertIn(f"`{s['id']}`", texto, "cada bloque de la checklist nombra la skill que tiene el fondo")

    def test_cada_libro_pone_su_marca_al_aprobar_el_spec(self):
        """La marca dice desde cuando se exigen las skills de un libro: approve-spec la pone en la primera aprobacion."""
        self.assertEqual({"skills_libro", "skills_ddia"}, {lib["marca"] for lib in normas.LIBROS.values()})
        gate = (SCRIPTS / "gate.py").read_text(encoding="utf-8")
        for marca in {lib["marca"] for lib in normas.LIBROS.values()}:
            with self.subTest(marca=marca):
                self.assertIn(f'f["{marca}"] = True', gate)

    def test_el_nombre_de_cada_skill_empieza_por_su_libro(self):
        for s in normas.SKILLS_LIBRO:
            with self.subTest(skill=s["id"]):
                self.assertIn(s["libro"], normas.LIBROS)
                self.assertTrue(s["id"].startswith(s["libro"] + "-"))

    def test_cada_paso_del_arnes_tiene_su_skill(self):
        for paso in normas.PASOS:
            with self.subTest(paso=paso):
                self.assertTrue(normas.skills_exigidas(paso), f"el paso {paso} no carga ninguna skill de libro")

    def test_cada_skill_pertenece_a_una_norma_del_registro(self):
        ids = {n["id"] for n in normas.NORMAS}
        for s in normas.SKILLS_LIBRO:
            with self.subTest(skill=s["id"]):
                self.assertIn(s["norma"], ids)
                self.assertTrue(set(s["pasos"]) <= set(normas.PASOS))

    def test_en_skills_no_hay_carpetas_fuera_del_registro_ni_faltan(self):
        """El registro son las skills de libro y las de principios (`normas.SKILLS_PRINCIPIO`), ni una mas."""
        en_disco = sorted(d.name for d in normas.SKILLS.iterdir() if d.is_dir())
        self.assertEqual(sorted(IDS + [s["id"] for s in normas.SKILLS_PRINCIPIO]), en_disco)

    def test_cada_skill_tiene_frontmatter_con_su_nombre_y_cuando_usarla(self):
        for sid in IDS:
            with self.subTest(skill=sid):
                ruta = normas.ruta_skill(sid)
                self.assertIsNotNone(ruta, f"falta skills/{sid}/SKILL.md")
                campos = frontmatter(ruta.read_text(encoding="utf-8"))
                self.assertEqual(sid, campos.get("name"), "el nombre de la skill no es el de su carpeta")
                self.assertTrue(campos.get("description", "").startswith("Usar en harness-flow"),
                                "la descripcion dice cuando se carga: es lo que la activa como skill nativa")
                self.assertLessEqual(len(campos["description"]), 1024)

    def test_cada_skill_trae_reglas_checklist_y_sus_capitulos(self):
        for s in normas.SKILLS_LIBRO:
            with self.subTest(skill=s["id"]):
                texto = normas.ruta_skill(s["id"]).read_text(encoding="utf-8")
                titulos = [normas._sin_tildes(c["titulo"]) for c in normas.secciones(texto)]
                for seccion in ("cuando se carga", "reglas del paso", "checklist"):
                    self.assertIn(seccion, titulos)
                palabra = normas.LIBROS[s["libro"]]["encabezado"]
                for cap in s["capitulos"]:
                    self.assertTrue(any(re.match(rf"{palabra} {cap}\b", t) for t in titulos),
                                    f"falta el encabezado '{palabra} {cap}'")
                self.assertGreaterEqual(len(re.findall(r"(?m)^- \[ \] ", texto)), 5, "la checklist esta vacia")

    def test_los_enlaces_relativos_de_cada_skill_existen(self):
        for sid in IDS:
            ruta = normas.ruta_skill(sid)
            for destino in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", ruta.read_text(encoding="utf-8")):
                if re.match(r"[a-z]+://", destino):
                    continue
                with self.subTest(skill=sid, enlace=destino):
                    self.assertTrue((ruta.parent / destino).resolve().exists())

    def test_cada_libro_tiene_su_mapa_hacia_las_skills(self):
        for clave, libro in normas.LIBROS.items():
            mapa = (normas.REFERENCIAS / libro["mapa"]).read_text(encoding="utf-8")
            for s in normas.SKILLS_LIBRO:
                if s["libro"] == clave:
                    with self.subTest(skill=s["id"]):
                        self.assertIn(s["id"], mapa)
            self.assertLess(len(mapa), 20_000, "el fondo de cada parte vive en las skills, no duplicado aqui")

    def test_el_mapa_dice_la_norma_de_cada_skill_como_el_registro(self):
        """Las skills de Code Complete son todas de `construccion`; las del otro libro se reparten."""
        self.assertEqual({"construccion"}, {s["norma"] for s in normas.SKILLS_LIBRO if s["libro"] == "code-complete"})
        self.assertEqual({"patrones"}, {s["norma"] for s in normas.SKILLS_LIBRO if s["libro"] == "design-patterns"})
        self.assertEqual({"datos"}, {s["norma"] for s in normas.SKILLS_LIBRO if s["libro"] == "ddia"})
        mapa = (normas.REFERENCIAS / "ddia-kleppmann.md").read_text(encoding="utf-8")
        self.assertIn("Las trece skills son de la norma `datos`", mapa)
        mapa = (normas.REFERENCIAS / "pragmatic-programmer-hunt-thomas.md").read_text(encoding="utf-8")
        for s in normas.SKILLS_LIBRO:
            if s["libro"] == "pragmatic-programmer":
                corto = s["id"].removeprefix("pragmatic-programmer-")
                fila = next(ln for ln in mapa.splitlines() if ln.startswith(f"| `{s['norma']}` |"))
                with self.subTest(skill=s["id"]):
                    self.assertIn(f"`{corto}`", fila)

    def test_quedan_donde_los_hosts_las_cargan_como_skills_nativas(self):
        """Claude Code escanea `skills/` del plugin. Hermes no entra a references/, templates/, assets/ ni scripts/.

        Que Hermes las indexe lo decidio el usuario; `tests/test_indice_hermes.py` fija que no entra nada mas."""
        self.assertEqual(RAIZ / "skills", normas.SKILLS)
        self.assertTrue((RAIZ / ".claude-plugin" / "plugin.json").is_file())
        self.assertNotIn(normas.SKILLS.name, ("references", "templates", "assets", "scripts"))


class LecturaTests(unittest.TestCase):
    def ref(self, *args) -> subprocess.CompletedProcess:
        return harness("normas.py", "--ref", *args, cwd=RAIZ)

    def test_ref_con_el_nombre_de_la_skill_lista_su_indice(self):
        r = self.ref("code-complete-revision")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("indice de code-complete-revision", r.stdout)
        self.assertIn("Checklist", r.stdout)
        self.assertIn("--ref code-complete-revision --seccion", r.stdout)

    def test_la_seccion_checklist_trae_las_preguntas_y_no_el_fondo(self):
        r = self.ref("code-complete-revision", "--seccion", "checklist")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("- [ ] ", r.stdout)
        self.assertNotIn("Humphrey", r.stdout, "trajo el fondo del capitulo 21")

    def test_completa_trae_la_skill_entera(self):
        entera = normas.ruta_skill("code-complete-revision").read_text(encoding="utf-8")
        self.assertIn(entera, self.ref("code-complete-revision", "--completa").stdout)

    def test_un_nombre_fuera_del_registro_no_sale_de_la_carpeta(self):
        for nombre in ("code-complete-no-existe", "../scripts/normas", "code-complete-revision/../../SKILL"):
            with self.subTest(nombre=nombre):
                self.assertIsNone(normas.ruta_skill(nombre))
                self.assertEqual(2, self.ref(nombre, "--completa").returncode)

    def test_skills_por_paso_lista_las_del_paso_con_su_comando(self):
        r = harness("normas.py", "--skills", "--paso", "cierre", "--feature", "7", "--raiz", "/tmp/x", cwd=RAIZ)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("  - code-complete-integracion-y-cambio (caps. 27-30)", r.stdout)
        self.assertIn("  - pragmatic-programmer-automatizacion-y-entrega (secs. 14-17, 19-20, 42, 44, 46)", r.stdout)
        self.assertLess(r.stdout.index("  Code Complete (McConnell):"),
                        r.stdout.index("  The Pragmatic Programmer (Hunt y Thomas):"), "van agrupadas por libro")
        self.assertIn("--ref <skill> --completa --feature 7 --raiz /tmp/x", r.stdout)
        self.assertIn("las demas, para profundizar:", r.stdout)
        self.assertNotIn("  - code-complete-revision", r.stdout)
        for sid in ("ddia-04-codificacion-y-evolucion (cap. 4)", "ddia-10-procesamiento-por-lotes (cap. 10)",
                    "ddia-12-datos-derivados-y-correccion (cap. 12)"):
            with self.subTest(skill=sid):
                self.assertIn(f"  - {sid}", r.stdout)
        self.assertIn("  Designing Data-Intensive Applications (Kleppmann):", r.stdout)

    def test_el_revisor_recibe_la_de_ddia_como_checklist_de_todo_el_libro(self):
        r = harness("normas.py", "--skills", "--paso", "revisor", cwd=RAIZ)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("  - ddia-revision (checklist de todo el libro): ", r.stdout)
        self.assertIn("ddia-07-transacciones (cap. 7)", r.stdout.split("las demas, para profundizar:")[1])

    def test_una_skill_de_ddia_se_lee_por_capitulo(self):
        r = self.ref("ddia-07-transacciones", "--seccion", "capitulo 7")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("## Capítulo 7", r.stdout)
        self.assertNotIn("- [ ] ", r.stdout, "trajo la checklist con el fondo")

    def test_el_rol_producto_recibe_las_de_antes_de_construir(self):
        for doc in ("prd", "sdd"):
            with self.subTest(doc=doc):
                bloque = "\n".join(normas.lineas_para_producto(doc))
                self.assertIn("  - code-complete-prerrequisitos (caps. 1-4)", bloque)
                self.assertIn("  - pragmatic-programmer-requisitos-y-enfoque (secs. 3-4, 9-13, 36-40, 45)", bloque)
                self.assertIn("  - ddia-01-confiable-escalable-mantenible (cap. 1)", bloque)
                self.assertIn("  - ddia-06-particionado (cap. 6)", bloque)

    def test_una_skill_del_segundo_libro_se_lee_por_seccion(self):
        r = self.ref("pragmatic-programmer-paranoia", "--seccion", "seccion 25")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("## Sección 25", r.stdout)
        self.assertNotIn("## Sección 21", r.stdout)

    def test_una_skill_de_catalogo_se_lee_por_patron(self):
        r = self.ref("design-patterns-estructurales", "--seccion", "adapter")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("Adapter", r.stdout)
        r = harness("normas.py", "--skills", "--paso", "implementer", cwd=RAIZ)
        self.assertIn("  Design Patterns (GoF):", r.stdout)
        self.assertIn("  - design-patterns-comportamiento (cap. 5)", r.stdout)

    def test_los_capitulos_se_leen_como_tramos(self):
        self.assertEqual("caps. 5-9", normas._caps((5, 6, 7, 8, 9)))
        self.assertEqual("caps. 20, 22-23", normas._caps((20, 22, 23)))
        self.assertEqual("cap. 21", normas._caps((21,)))
        self.assertEqual("secs. 21-25", normas._caps((21, 22, 23, 24, 25), ("sec.", "secs.")))


class ActivadasTests(Repo):
    """Que skills activa la feature lo dicen el spec y el diff."""

    def activadas(self, **kw) -> dict:
        p = comun.paths(self.root)
        data = comun.load_backlog(p)
        _, act, sin_medir = normas.detectar(p, data, data["features"][0], self.spec.read_text(encoding="utf-8"), **kw)
        self.assertEqual([], sin_medir)
        return act

    def test_un_cambio_de_documentacion_no_activa_ninguna(self):
        self.cambio("docs/notas.md", "hola\n")
        self.assertEqual({}, self.activadas())

    def test_un_archivo_de_codigo_nuevo_activa_diseno_y_rutinas(self):
        self.cambio("internal/cobro/servicio.go", "package cobro\n\nfunc Cobrar() error { return nil }\n")
        act = self.activadas()
        self.assertEqual(["code-complete-diseno-y-rutinas"], list(act))
        self.assertIn("internal/cobro/servicio.go", act["code-complete-diseno-y-rutinas"])

    def test_tocar_un_archivo_que_ya_existia_no_es_codigo_nuevo(self):
        self.git("checkout", "-q", "main")
        self.cambio("main.go", "package main\n\nfunc main() {}\n")
        self.git("checkout", "-q", "feature/1")
        self.git("merge", "-q", "main")
        self.cambio("main.go", "package main\n\nfunc main() { println(1) }\n")
        self.assertEqual({}, self.activadas())

    def test_un_test_en_el_diff_activa_pruebas_y_no_cuenta_como_codigo_nuevo(self):
        self.cambio("internal/cobro/servicio_test.go", "package cobro\n\nfunc TestCobrar(t *testing.T) {}\n")
        act = self.activadas()
        self.assertEqual(["code-complete-pruebas-y-depuracion"], list(act))
        self.assertIn("servicio_test.go", act["code-complete-pruebas-y-depuracion"])

    def test_un_bug_activa_pruebas_y_depuracion_aunque_el_diff_este_vacio(self):
        self.backlog({"id": 1, "name": "cobro", "status": "in_progress", "kind": "bug", "base_branch": "main"})
        act = self.activadas()
        self.assertEqual(["code-complete-pruebas-y-depuracion", "pragmatic-programmer-codigo-y-pruebas"], list(act))
        self.assertIn("bug", act["code-complete-pruebas-y-depuracion"])

    def test_una_linea_que_maneja_un_error_o_un_recurso_activa_paranoia(self):
        for nombre, linea in (("defer", "\tdefer f.Close()"), ("catch", "  } catch (e) {"),
                              ("except", "    except ValueError:"), ("using", "    using (var c = Abrir())"),
                              ("panic", "\tpanic(\"saldo negativo\")")):
            with self.subTest(senal=nombre):
                self.git("checkout", "-q", "-B", "feature/1", "main")
                self.cambio(f"internal/cobro/{nombre}.go", "package cobro\n\nfunc F() {\n" + linea + "\n}\n")
                act = self.activadas()
                self.assertIn(f"internal/cobro/{nombre}.go:4", act["pragmatic-programmer-paranoia"])

    def test_la_misma_palabra_en_un_test_o_en_un_documento_no_activa_paranoia(self):
        self.cambio("internal/cobro/servicio_test.go", "package cobro\n\nfunc T() {\n\tdefer f.Close()\n}\n")
        self.cambio("docs/notas.md", "usar try y catch\n")
        self.assertNotIn("pragmatic-programmer-paranoia", self.activadas())

    def test_declarar_un_tipo_con_nombre_de_patron_activa_su_familia_y_detecta_la_norma(self):
        casos = (("go", "type CobroFactory struct{}", "design-patterns-creacionales", "CobroFactory"),
                 ("ts", "export class PostgresCobroAdapter implements CobroPort {}", "design-patterns-estructurales",
                  "PostgresCobroAdapter"),
                 ("kt", "class DescuentoStrategy(val tasa: Int)", "design-patterns-comportamiento", "DescuentoStrategy"))
        for ext, linea, skill, nombre in casos:
            with self.subTest(skill=skill):
                self.git("checkout", "-q", "-B", "feature/1", "main")
                self.cambio(f"src/cobro.{ext}", "// cobro\n" + linea + "\n")
                self.assertEqual(f"src/cobro.{ext}:2 declara {nombre}", self.activadas()[skill])
                self.assertIn(f"declara un tipo con nombre de patron ({nombre})", self.detectadas()["patrones"])

    def test_declarar_una_interfaz_detecta_patrones_sin_activar_un_catalogo(self):
        casos = (("go", "type Cobrador interface {"), ("ts", "export interface CobroPort {"),
                 ("rs", "pub trait Cobrador {"), ("py", "class Repo(ABC):"), ("java", "public abstract class Base {"))
        for ext, linea in casos:
            with self.subTest(lenguaje=ext):
                self.git("checkout", "-q", "-B", "feature/1", "main")
                self.cambio(f"src/cobro.{ext}", linea + "\n")
                self.assertIn("declara una interfaz", self.detectadas()["patrones"])
                self.assertFalse([s for s in self.activadas() if s.startswith("design-patterns-")])

    def test_usar_un_patron_que_ya_existia_o_nombrarlo_en_un_test_no_cuenta(self):
        """Una mencion no es una declaracion."""
        self.cambio("src/cobro.go", "package cobro\n\nfunc F() { x := NewCobroFactory(); _ = x }\n")
        self.cambio("src/cobro_test.go", "package cobro\n\ntype FakeAdapter struct{}\n")
        self.cambio("docs/notas.md", "class CobroFactory\n")
        self.assertNotIn("patrones", self.detectadas())
        self.assertFalse([s for s in self.activadas() if s.startswith("design-patterns-")])

    def test_un_enumerado_de_estado_no_es_el_patron_state(self):
        self.cambio("src/pedido.go", "package pedido\n\ntype PedidoState string\n")
        self.assertNotIn("patrones", self.detectadas())

    def test_un_archivo_nuevo_o_un_test_marcan_la_skill_de_un_solo_libro(self):
        """La senal general no marca dos skills del mismo tema: la marca dice por cual empezar."""
        self.cambio("internal/cobro/servicio.go", "package cobro\n\nfunc Cobrar() error { return nil }\n")
        self.cambio("internal/cobro/servicio_test.go", "package cobro\n")
        self.assertEqual(["code-complete-diseno-y-rutinas", "code-complete-pruebas-y-depuracion"],
                         list(self.activadas()))

    def test_un_ac_que_pide_rendimiento_activa_refactor_y_rendimiento(self):
        escribir(self.spec, SPEC.replace("entonces cobra.", "entonces cobra con p95 bajo 200 ms."))
        self.assertIn("AC-1", self.activadas()["code-complete-refactor-y-rendimiento"])

    def test_la_palabra_fuera_de_un_ac_no_activa_nada(self):
        """Una mencion no es una declaracion: el plan del spec dice Refactor en cada ciclo."""
        escribir(self.spec, SPEC + "\n## Plan vertical\n\nRed, Green, Refactor. Cuidar el rendimiento.\n")
        self.assertEqual({}, self.activadas())

    def test_una_enmienda_en_curso_activa_integracion_y_cambio(self):
        self.assertEqual(["code-complete-integracion-y-cambio"], list(self.activadas(en_enmienda=True)))

    def test_lo_que_una_linea_hace_con_los_datos_activa_su_capitulo_de_ddia(self):
        casos = (("db/001.sql", "CREATE UNIQUE INDEX pedido_folio ON pedido (folio);", "ddia-03-almacenamiento-e-indices",
                  "agrega un indice"),
                 ("db/002.sql", "ALTER TABLE pedido ADD COLUMN total_neto bigint;", "ddia-04-codificacion-y-evolucion",
                  "cambia un esquema"),
                 ("internal/cobro/repo.go", "\ttx, err := pool.Begin(ctx)", "ddia-07-transacciones",
                  "abre una transaccion"),
                 ("src/cobro.ts", "  await this.db.$transaction(async (tx) => {", "ddia-07-transacciones",
                  "abre una transaccion"),
                 ("db/003.sql", "SELECT saldo FROM cuenta WHERE id = $1 FOR UPDATE;", "ddia-07-transacciones",
                  "bloquea filas"),
                 ("internal/cobro/cliente.go", "\tctx, cancel := context.WithTimeout(ctx, 2*time.Second)",
                  "ddia-08-problemas-distribuidos", "pone un timeout"),
                 ("src/cobro.py", "    lock = pg_advisory_lock(conn, CLAVE)", "ddia-09-consistencia-y-consenso",
                  "toma un lock distribuido"),
                 ("internal/cobro/eventos.go", "\treturn p.topic.Publish(ctx, msg)", "ddia-11-procesamiento-de-streams",
                  "publica o consume eventos"),
                 ("src/Cobro.cs", "    var clave = req.Headers[\"Idempotency-Key\"];",
                  "ddia-12-datos-derivados-y-correccion", "idempotencia"))
        for ruta, linea, skill, que in casos:
            with self.subTest(skill=skill, linea=linea):
                self.git("checkout", "-q", "-B", "feature/1", "main")
                self.cambio(ruta, "// x\n" + linea + "\n")
                act = self.activadas()
                self.assertIn(skill, act)
                self.assertIn(f"{ruta}:2", act[skill])
                self.assertIn(que, act[skill])

    def test_un_contrato_o_un_job_activan_ddia_por_su_ruta(self):
        self.cambio("api/cobro.proto", "syntax = \"proto3\";\n")
        self.cambio("jobs/backfill_folios.py", "def correr():\n    pass\n")
        act = self.activadas()
        self.assertEqual("api/cobro.proto cambia un contrato", act["ddia-04-codificacion-y-evolucion"])
        self.assertEqual("jobs/backfill_folios.py es un job batch o un backfill", act["ddia-10-procesamiento-por-lotes"])

    def test_la_misma_senal_en_un_test_o_en_un_documento_no_activa_ddia(self):
        self.cambio("internal/cobro/repo_test.go", "package cobro\n\nfunc T() { pool.Begin(ctx); WithTimeout() }\n")
        self.cambio("docs/notas.md", "usar FOR UPDATE y kafka\n")
        self.cambio("tests/jobs/test_backfill.py", "def test(): pass\n")
        self.assertFalse([s for s in self.activadas() if s.startswith("ddia-")])

    def test_un_retiro_de_dinero_no_es_un_reintento_ni_un_release_un_lease(self):
        """Las senales se escriben para no confundirse con palabras parecidas."""
        self.cambio("src/cobro.go", "package cobro\n\nfunc F() { retrieve(); release(); readonly := 1 }\n")
        self.assertFalse([s for s in self.activadas() if s.startswith("ddia-")])

    def test_las_senales_que_propusieron_los_redactores(self):
        """Una por capitulo con su falso positivo cerca: lo que la dispara y lo que no."""
        casos = (("db/002.sql", "CREATE TABLE linea_pedido (id bigint PRIMARY KEY);", "ddia-02-modelos-de-datos"),
                 ("src/pedido.ts", "  @Index(['usuarioId', 'estado'])", "ddia-03-almacenamiento-e-indices"),
                 ("src/db.py", "DATABASE_REPLICA_URL = os.environ['REPLICA']", "ddia-05-replicacion"),
                 ("db/003.sql", "UPDATE t SET x = 1, version = version + 1 WHERE id = $1 AND version = $2;",
                  "ddia-07-transacciones"),
                 ("db/004.sql", "ALTER TABLE usuario ADD CONSTRAINT usuario_correo_uk UNIQUE (correo);",
                  "ddia-09-consistencia-y-consenso"),
                 ("src/Recalculo.cs", "class RecalculoSaldos : BackgroundService", "ddia-10-procesamiento-por-lotes"),
                 ("src/Facturacion.java", '    @KafkaListener(topics = "pedidos")', "ddia-11-procesamiento-de-streams"),
                 ("db/005.sql", "UPDATE cuentas SET saldo = saldo - $1 WHERE id = $2;",
                  "ddia-12-datos-derivados-y-correccion"))
        for ruta, linea, skill in casos:
            with self.subTest(skill=skill):
                self.git("checkout", "-q", "-B", "feature/1", "main")
                self.cambio(ruta, "-- x\n" + linea + "\n")
                self.assertIn(f"{ruta}:2", self.activadas().get(skill, ""))
        no = (("src/ui.ts", "setTimeout(() => this.cerrar(), 300);", "ddia-08-problemas-distribuidos"),
              ("k8s/deploy.go", "  replicas := 3", "ddia-05-replicacion"),
              ("db/006.sql", "UPDATE cuentas SET saldo = $1, version = version + 1 WHERE id = $2;",
               "ddia-12-datos-derivados-y-correccion"))
        for ruta, linea, skill in no:
            with self.subTest(no=skill):
                self.git("checkout", "-q", "-B", "feature/1", "main")
                self.cambio(ruta, "-- x\n" + linea + "\n")
                self.assertNotIn(skill, self.activadas())

    def test_una_migracion_por_su_ruta_y_lo_que_cambia_adentro(self):
        self.cambio("db/migrations/0042_estado.sql", "ALTER TABLE p ADD COLUMN e text;\n"
                    "UPDATE p SET e = estado WHERE e IS NULL;\nALTER TABLE c ADD COLUMN correo text;\n")
        self.cambio("internal/outbox/relay.go", "package outbox\n")
        act = self.activadas()
        self.assertEqual("db/migrations/0042_estado.sql es una migracion", act["ddia-04-codificacion-y-evolucion"])
        self.assertEqual("db/migrations/0042_estado.sql:2 cambia datos en una migracion",
                         act["ddia-10-procesamiento-por-lotes"])
        self.assertEqual("db/migrations/0042_estado.sql:3 guarda un dato personal",
                         act["ddia-12-datos-derivados-y-correccion"])
        self.assertEqual("internal/outbox/relay.go publica o consume eventos", act["ddia-11-procesamiento-de-streams"])

    def test_lo_que_un_ac_declara_activa_su_capitulo(self):
        casos = (("con p99 bajo 800 ms", "ddia-01-confiable-escalable-mantenible"),
                 ("y tras crear el pedido el usuario lo ve en la lista", "ddia-05-replicacion"),
                 ("y el folio es correlativo", "ddia-09-consistencia-y-consenso"),
                 ("y el job nocturno recalcula el saldo", "ddia-10-procesamiento-por-lotes"),
                 ("y publica el evento PedidoPagado", "ddia-11-procesamiento-de-streams"))
        for texto, skill in casos:
            with self.subTest(skill=skill):
                escribir(self.spec, SPEC.replace("entonces cobra.", f"entonces cobra {texto}."))
                self.assertIn("AC-1 declara", self.activadas().get(skill, ""))

    def test_un_ac_que_declara_concurrencia_o_reintento_activa_su_capitulo(self):
        escribir(self.spec, SPEC.replace("entonces cobra.", "entonces cobra una vez aunque llegue un reintento "
                                                           "y dos pagos concurrentes."))
        act = self.activadas()
        self.assertIn("AC-1 declara 'concurrentes'", act["ddia-07-transacciones"])
        self.assertIn("AC-1 declara 'reintento'", act["ddia-12-datos-derivados-y-correccion"])

    def test_materias_detectadas_sigue_devolviendo_solo_las_normas(self):
        self.cambio("internal/cobro/servicio.go", "package cobro\n")
        self.assertIn("construccion", self.detectadas())


class EntregaPorPasoTests(Repo):
    def test_el_brief_con_el_spec_sin_sellar_trae_las_del_leader_y_las_del_implementer(self):
        brief = harness("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout
        self.assertIn("SKILLS DE LIBRO PARA ESTE PASO (leader, implementer)", brief)
        for sid in ("code-complete-prerrequisitos", "code-complete-diseno-y-rutinas", "code-complete-datos-y-control",
                    "code-complete-pruebas-y-depuracion", "code-complete-refactor-y-rendimiento",
                    "code-complete-codigo-legible"):
            with self.subTest(skill=sid):
                self.assertIn(f"  - {sid} (", brief)
        for sid in ("pragmatic-programmer-requisitos-y-enfoque", "pragmatic-programmer-diseno-flexible",
                    "pragmatic-programmer-paranoia", "pragmatic-programmer-codigo-y-pruebas",
                    "design-patterns-cuando-entra-un-patron", "design-patterns-creacionales",
                    "design-patterns-estructurales", "design-patterns-comportamiento"):
            with self.subTest(skill=sid):
                self.assertIn(f"  - {sid} (", brief)
        self.assertNotIn("  - code-complete-revision (", brief, "la del revisor no es del paso de quien escribe")
        self.assertNotIn("  - pragmatic-programmer-revision (", brief)
        self.assertIn(f"--ref <skill> --completa --feature 1 --raiz {self.root}", brief)

    def test_el_comando_del_brief_lee_la_skill_y_la_registra(self):
        brief = harness("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout
        cmd = next(ln for ln in brief.splitlines() if "solo checklist: " in ln).split("solo checklist: ", 1)[1].strip()
        r = subprocess.run(cmd.replace("<skill>", "code-complete-diseno-y-rutinas"), shell=True,
                           cwd=str(RAIZ), capture_output=True, text=True)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("- [ ] ", r.stdout)
        self.assertEqual({"code-complete-diseno-y-rutinas"}, normas.consultadas(self.root, 1))

    def test_el_brief_marca_la_skill_que_la_feature_activa(self):
        self.cambio("internal/cobro/servicio_test.go", "package cobro\n")
        brief = harness("contexto.py", "brief", "--feature", "1", cwd=self.root).stdout
        linea = next(ln for ln in brief.splitlines() if ln.startswith("  - code-complete-pruebas-y-depuracion"))
        self.assertIn("TU FEATURE LA ACTIVA: el diff cambia tests", linea)

    def test_el_briefing_de_un_spec_con_la_regla_lista_todas_y_las_marca_exigidas(self):
        self.backlog(MARCADA)
        self.cambio("internal/cobro/servicio_test.go", "package cobro\n")
        briefing = harness("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout
        self.assertIn("SKILLS DE LIBRO PARA ESTE PASO (revisor)", briefing)
        for sk in normas.SKILLS_LIBRO:
            with self.subTest(skill=sk["id"]):
                linea = next(ln for ln in briefing.splitlines() if ln.startswith(f"  - {sk['id']} ("))
                self.assertTrue(linea.endswith(f"[exigida, norma {sk['norma']}]"))
        activada = next(ln for ln in briefing.splitlines() if ln.startswith("  - code-complete-pruebas-y-depuracion"))
        self.assertIn("TU FEATURE LA ACTIVA", activada)
        self.assertNotIn("las demas, para profundizar", briefing.split("SKILLS DE LIBRO PARA ESTE PASO (revisor)")[1])
        self.assertIn("no sella sin TODAS sus skills leidas", briefing)

    def test_el_briefing_de_un_spec_aprobado_antes_de_ddia_no_exige_sus_skills(self):
        """A una feature en curso no se le cambia la regla cuando entra un libro."""
        self.backlog({k: v for k, v in MARCADA.items() if k != "skills_ddia"})
        briefing = harness("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout
        lineas = [ln for ln in briefing.splitlines() if ln.startswith("  - ")]
        for sk in normas.SKILLS_LIBRO:
            with self.subTest(skill=sk["id"]):
                linea = next(ln for ln in lineas if ln.startswith(f"  - {sk['id']} ("))
                self.assertEqual(sk["libro"] != "ddia", linea.endswith(f"[exigida, norma {sk['norma']}]"))

    def test_el_briefing_de_un_spec_anterior_a_la_regla_no_dice_exigida(self):
        briefing = harness("revision.py", "--feature", "1", "--briefing", cwd=self.root).stdout
        self.assertIn("  - code-complete-revision (cap. 21)", briefing)
        self.assertFalse([ln for ln in briefing.splitlines() if ln.startswith("  - ") and "[exigida, norma " in ln])


class ActaExigeLasSkillsTests(Repo):
    """Con una norma en `si`, la norma se lee en TODAS sus skills de libro."""

    CON_CODIGO = ("construccion", "diseno")        # las que todo diff de codigo detecta

    def setUp(self):
        super().setUp()
        self.backlog(MARCADA)
        self.cambio("internal/cobro/servicio.go", "package cobro\n\nfunc Cobrar() error { return nil }\n")
        self.cambio("internal/cobro/servicio_test.go", "package cobro\n")

    def de(self, *normas_: str) -> list[str]:
        return [s["id"] for s in normas.SKILLS_LIBRO if s["norma"] in normas_]

    def acta(self, **cambia: str) -> str:
        """Todo auditado, y la referencia de cada norma leida: lo que faltan son las skills."""
        for n in normas.NORMAS:
            normas.registrar_consulta(self.root, 1, n["ref"], "completa")
        filas = {n["id"]: "si | ok | internal/cobro/servicio.go:3 mirado" for n in normas.NORMAS}
        filas.update(cambia)
        return REVIEW + acta_normas.seccion(**filas)

    def leer_todas(self, *normas_: str) -> None:
        for sid in self.de(*normas_):
            self.assertEqual(0, self.leer(sid, "--seccion", "checklist").returncode, sid)

    def test_el_registro_reparte_las_32_entre_cuatro_normas(self):
        self.assertEqual({"construccion": 10, "diseno": 4, "patrones": 5, "datos": 13},
                         {n: len(self.de(n)) for n in ("construccion", "diseno", "patrones", "datos")})
        self.assertEqual(32, len(normas.skills_del_acta()))
        self.assertEqual(19, len(normas.skills_del_acta({}, {"skills_libro": True})), "sin la marca de DDIA")

    def test_la_referencia_leida_ya_no_basta_faltan_todas_las_skills(self):
        r = self.sellar(self.acta())
        self.assertNotEqual(0, r.returncode, "sello tres normas sin que nadie abriera una skill de libro")
        salida = r.stdout + r.stderr
        for sk in normas.SKILLS_LIBRO:
            with self.subTest(skill=sk["id"]):
                self.assertIn(f"'{sk['norma']}': aplica y la skill {sk['id']} no se leyo", salida)
        self.assertIn(f"--ref code-complete-revision --completa --feature 1 --raiz {self.root}", salida)

    def test_el_motivo_dice_si_es_la_del_revisor_si_la_feature_la_activa_o_si_es_de_la_norma(self):
        salida = self.sellar(self.acta()).stderr
        self.assertIn("la skill code-complete-revision no se leyo en esta feature (es la skill del paso revisor)", salida)
        self.assertIn("la skill code-complete-pruebas-y-depuracion no se leyo en esta feature (el diff cambia tests",
                      salida)
        self.assertIn("la skill code-complete-datos-y-control no se leyo en esta feature (el acta exige todas las "
                      "skills de libro de la norma construccion)", salida)

    def test_leer_las_del_revisor_y_las_activadas_ya_no_alcanza(self):
        acta = self.acta()
        for sid in ("code-complete-revision", "pragmatic-programmer-revision", "design-patterns-revision",
                    "code-complete-diseno-y-rutinas", "code-complete-pruebas-y-depuracion"):
            self.leer(sid)
        salida = self.sellar(acta).stderr
        self.assertNotIn("la skill code-complete-revision no se leyo", salida)
        for sid in ("code-complete-datos-y-control", "code-complete-codigo-legible",
                    "pragmatic-programmer-diseno-flexible", "design-patterns-creacionales", "ddia-07-transacciones"):
            with self.subTest(skill=sid):
                self.assertIn(f"la skill {sid} no se leyo", salida)

    def test_con_las_32_leidas_sella(self):
        acta = self.acta()
        self.leer_todas("construccion", "diseno")
        self.assertIn("design-patterns-revision no se leyo", self.sellar(acta).stderr,
                      "el acta marco `patrones | si`: se leen tambien las cinco de ese libro")
        self.leer_todas("patrones")
        salida = self.sellar(acta).stderr
        for sid in DDIA:
            with self.subTest(skill=sid):
                self.assertIn(f"'datos': aplica y la skill {sid} no se leyo", salida,
                              "el acta marco `datos | si`: se leen las trece de DDIA")
        self.leer_todas("datos")
        r = self.sellar(acta)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_una_sola_que_falte_no_sella_y_se_nombra(self):
        acta = self.acta()
        self.leer_todas("construccion", "diseno", "patrones", "datos")
        consultas = normas.ruta_consultas(self.root)
        lineas = [ln for ln in consultas.read_text(encoding="utf-8").splitlines()
                  if '"pragmatic-programmer-paranoia"' not in ln]
        consultas.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        salida = self.sellar(acta).stderr
        self.assertEqual(1, salida.count("no se leyo en esta feature"), salida)
        self.assertIn("la skill pragmatic-programmer-paranoia no se leyo", salida)

    def test_ver_el_indice_de_la_skill_no_es_leerla(self):
        acta = self.acta()
        for sid in IDS:
            self.leer(sid, "--indice")
        self.assertNotEqual(0, self.sellar(acta).returncode)

    def test_la_fixture_sellable_registra_todas(self):
        r = self.sellar(REVIEW + acta_normas.sellable(self.root, 1))
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_con_la_consulta_apagada_no_se_exigen(self):
        self.backlog(MARCADA, dict(REGLAS, require_consulta_normas=False))
        self.assertEqual(0, self.sellar(self.acta()).returncode)

    def test_patrones_en_no_no_exige_las_de_ese_libro_si_el_diff_no_declara_ninguno(self):
        """El catalogo se lee cuando su norma aplica. Las de un libro general, en toda feature con codigo."""
        acta = self.acta(patrones="no | - | el diff no declara interfaces, fabricas ni jerarquias",
                         datos="no | - | el diff no escribe en base de datos ni publica eventos")
        self.leer_todas(*self.CON_CODIGO)
        r = self.sellar(acta)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)

    def test_un_adapter_declarado_no_deja_marcar_patrones_en_no_y_pide_el_catalogo_entero(self):
        self.cambio("internal/cobro/pg.go", "package cobro\n\ntype PgCobroAdapter struct{}\n")
        self.leer_todas(*self.CON_CODIGO, "datos")
        en_no = self.acta(patrones="no | - | no hay patrones")
        self.assertIn("'patrones': dice 'no aplica' y la feature la toca", self.sellar(en_no).stderr)
        salida = self.sellar(self.acta()).stderr
        for sid in self.de("patrones"):
            with self.subTest(skill=sid):
                self.assertIn(f"'patrones': aplica y la skill {sid} no se leyo", salida)
        self.assertIn("internal/cobro/pg.go:3 declara PgCobroAdapter", salida, "el motivo de la activada")
        self.leer_todas("patrones")
        self.assertEqual(0, self.sellar(self.acta()).returncode)

    def test_datos_en_si_con_sql_en_el_diff_pide_las_trece_de_ddia_y_marca_las_activadas(self):
        self.cambio("db/001.sql", "ALTER TABLE pedido ADD COLUMN version int NOT NULL DEFAULT 1;\n")
        self.leer_todas(*self.CON_CODIGO, "patrones")
        salida = self.sellar(self.acta(datos="no | - | no toca datos")).stderr
        self.assertIn("'datos': dice 'no aplica' y la feature la toca", salida)
        salida = self.sellar(self.acta()).stderr
        self.assertEqual(13, salida.count("'datos': aplica y la skill ddia-"), salida)
        self.assertIn("la skill ddia-04-codificacion-y-evolucion no se leyo en esta feature (db/001.sql:1 cambia un "
                      "esquema", salida)
        self.assertIn("la skill ddia-revision no se leyo en esta feature (es la skill del paso revisor)", salida)
        self.leer_todas("datos")
        self.assertEqual(0, self.sellar(self.acta()).returncode)

    def test_un_spec_aprobado_antes_de_ddia_sella_datos_con_la_referencia(self):
        """La regla nueva no alcanza a la feature en curso: su fila `datos` cae a la referencia de la norma."""
        self.backlog({k: v for k, v in MARCADA.items() if k != "skills_ddia"})
        self.leer_todas(*self.CON_CODIGO, "patrones")
        r = self.sellar(self.acta())
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertNotIn("ddia-", r.stdout + r.stderr)

    def test_una_norma_con_skills_y_ninguna_pedida_sigue_pidiendo_su_referencia(self):
        """Sin skills en el pedido, la fila no queda libre: cae a la referencia de la norma."""
        acta = REVIEW + acta_normas.seccion(diseno="si | ok | internal/cobro/servicio.go:3 mirado")
        self.assertIn("'diseno': aplica y su referencia no se consulto",
                      normas.problemas_acta(acta, "approved", {}, set(), 1, self.root, skills={})[0])
        self.assertEqual([], normas.problemas_acta(acta, "approved", {}, {"filosofia-diseno-ousterhout.md"}, 1,
                                                   self.root, skills={}))

    def test_un_spec_anterior_a_la_regla_vale_con_la_referencia_o_con_una_skill(self):
        self.backlog({k: v for k, v in MARCADA.items() if k != "skills_libro"})
        self.assertEqual(0, self.sellar(self.acta()).returncode, "a una feature en curso no se le cambia la regla")

    def test_en_un_spec_anterior_una_skill_leida_vale_por_la_referencia(self):
        self.backlog({k: v for k, v in MARCADA.items() if k != "skills_libro"})
        for n in normas.NORMAS:
            if n["id"] != "construccion":
                normas.registrar_consulta(self.root, 1, n["ref"], "completa")
        acta = REVIEW + acta_normas.seccion(**{n["id"]: "si | ok | internal/cobro/servicio.go:3 mirado"
                                               for n in normas.NORMAS})
        self.assertIn("'construccion': aplica y su referencia no se consulto", self.sellar(acta).stderr)
        self.leer("code-complete-datos-y-control")
        self.assertEqual(0, self.sellar(acta).returncode)


class AvisosDelPasoTests(Repo):
    def test_approve_spec_no_avisa_por_la_skill_de_un_catalogo(self):
        """Design Patterns se carga cuando alguien propone un patron, no en cada spec."""
        self.backlog({"id": 1, "name": "cobro", "status": "todo"})
        r = harness("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertNotIn("design-patterns-", r.stdout)

    def test_approve_spec_deja_la_marca_y_avisa_de_la_skill_del_leader_sin_leer(self):
        self.backlog({"id": 1, "name": "cobro", "status": "todo"})
        r = harness("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertIn("skill de libro del paso leader sin leer en esta feature: code-complete-prerrequisitos", r.stdout)
        self.assertIn("skill de libro del paso leader sin leer en esta feature: "
                      "pragmatic-programmer-requisitos-y-enfoque", r.stdout)
        f = json.loads((self.root / "harness" / "feature_list.json").read_text())["features"][0]
        self.assertIs(True, f["skills_libro"])
        self.assertIs(True, f["skills_ddia"])
        self.assertNotIn("ddia-", r.stdout, "DDIA no es un libro general: el sellado del spec no avisa por el")

    def test_con_la_skill_leida_approve_spec_no_avisa(self):
        self.backlog({"id": 1, "name": "cobro", "status": "todo"})
        self.assertEqual(0, self.leer("code-complete-prerrequisitos").returncode)
        self.assertEqual(0, self.leer("pragmatic-programmer-requisitos-y-enfoque").returncode)
        r = harness("gate.py", "approve-spec", "--feature", "1", "--yes", "--por", "T", cwd=self.root)
        self.assertEqual(0, r.returncode, r.stdout + r.stderr)
        self.assertNotIn("skill de libro", r.stdout)

    def test_el_cierre_avisa_de_la_suya_solo_a_los_specs_con_la_regla(self):
        import gate
        p = comun.paths(self.root)
        marcada = dict(MARCADA, last_spec_sig={"sha256": "x"})
        avisos = gate._avisos_skills_del_paso(p, marcada, "cierre")
        self.assertEqual(2, len(avisos), "una por libro")
        self.assertIn("code-complete-integracion-y-cambio", avisos[0])
        self.assertIn("pragmatic-programmer-automatizacion-y-entrega", avisos[1])
        anterior = {k: v for k, v in marcada.items() if k != "skills_libro"}
        self.assertEqual([], gate._avisos_skills_del_paso(p, anterior, "cierre"))
        normas.registrar_consulta(self.root, 1, "code-complete-integracion-y-cambio", "seccion", "checklist")
        normas.registrar_consulta(self.root, 1, "pragmatic-programmer-automatizacion-y-entrega", "completa")
        self.assertEqual([], gate._avisos_skills_del_paso(p, marcada, "cierre"))


class InconsistenciasCerradasTests(unittest.TestCase):
    def norma(self, nid: str) -> dict:
        return next(n for n in normas.NORMAS if n["id"] == nid)

    def test_los_tres_hallazgos_sin_severidad_entraron_como_mayores_y_quien_escribe_lo_sabe(self):
        """El revisor no bloquea por algo que a quien escribio no se le dijo: cada linea tiene su par."""
        casos = (("construccion", "recurso que se abre y no se libera", "lo libera en todos los caminos"),
                 ("diseno", "acoplamiento temporal", "no exige un orden de llamadas que el tipo no muestra"),
                 ("autonomia", "chequeo apagado sin motivo escrito", "No apagues un chequeo"))
        for nid, audita, construye in casos:
            with self.subTest(norma=nid):
                n = self.norma(nid)
                self.assertTrue([t for sev, t in n["audita"] if sev == normas.MAYOR and audita in t])
                self.assertTrue([t for t in n["construye"] if construye in t])
                self.assertIn(audita, "\n".join(normas.lineas_para_revisar()))
                self.assertIn(construye, "\n".join(normas.lineas_para_construir(con_spec=False)))

    def test_los_cuatro_mayores_de_ddia_tienen_su_linea_para_quien_escribe(self):
        """Decision del usuario (2026-12-19): entran como mayores, y quien escribe lo sabe antes."""
        n = self.norma("datos")
        casos = (("migracion que rompe la version desplegada", "rompa la version desplegada"),
                 ("invariante que cruza filas sin proteccion", "Un invariante que cruza filas"),
                 ("repetir duplica", "Repetir no duplica"),
                 ("transaccion distribuida (XA, JTA, 2PC) entre servicios", "no hay transaccion distribuida"))
        for audita, construye in casos:
            with self.subTest(hallazgo=audita):
                self.assertTrue([x for sev, x in n["audita"] if sev == normas.MAYOR and audita in x])
                self.assertTrue([x for x in n["construye"] if construye in x])
                self.assertIn(audita, "\n".join(normas.lineas_para_revisar()))
                self.assertIn(construye, "\n".join(normas.lineas_para_construir(con_spec=False)))
        self.assertEqual(7, len(n["audita"]))
        revision = normas.ruta_skill("ddia-revision").read_text(encoding="utf-8")
        self.assertIn("De `datos` son siete", revision)
        self.assertIn("una operación atómica con la guarda en el `WHERE` sí es control", revision.replace("Una", "una"))

    def test_las_skills_del_revisor_mandan_esos_hallazgos_a_su_norma(self):
        cc = normas.ruta_skill("code-complete-revision").read_text(encoding="utf-8")
        self.assertIn("De construcción son cuatro", cc)
        pp = normas.ruta_skill("pragmatic-programmer-revision").read_text(encoding="utf-8")
        for fila in ("| Norma `construccion` |", "| Norma `diseno` (acoplamiento temporal) |", "| Norma `autonomia` |"):
            with self.subTest(fila=fila):
                self.assertIn(fila, pp)
        self.assertNotIn("recurso sin cerrar", pp, "ya no es una observacion menor")

    def test_la_plantilla_del_sdd_no_invita_a_un_patron_sin_eje(self):
        sdd = (RAIZ / "templates" / "sdd.md").read_text(encoding="utf-8")
        self.assertNotIn("usa Strategy / State", sdd)
        self.assertNotIn("usa Decorator / Proxy", sdd)
        self.assertIn("solo si su eje de", sdd)

    def test_la_plantilla_del_spec_no_pide_una_interfaz_por_clase(self):
        spec = (RAIZ / "templates" / "spec.md").read_text(encoding="utf-8")
        self.assertNotIn("Program to an interface", spec)
        self.assertIn("interfaz con un solo implementador", spec)

    def test_la_plantilla_del_spec_trae_un_modelo_de_ac_por_regla_de_datos_sin_activar_nada(self):
        """Cada linea `spec` de la norma datos tiene su modelo, que cita su capitulo de DDIA.

        Va en un comentario: un spec recien creado desde la plantilla no gana AC ni activa skills por el.
        """
        plantilla = (RAIZ / "templates" / "spec.md").read_text(encoding="utf-8")
        cuerpo = plantilla.split("```markdown", 1)[1].rsplit("```", 1)[0]
        bloque = next(c for c in re.findall(r"<!--.*?-->", cuerpo, re.S) if "norma `datos`" in c)
        citadas = re.findall(r"\((ddia-\d\d)\)", bloque)
        for corta in citadas:
            with self.subTest(skill=corta):
                self.assertEqual(1, len([s for s in DDIA if s.startswith(corta + "-")]), "cita una skill que no existe")
        # las cinco lineas `spec` de datos (la primera pide reintento y concurrencia): 07 y 12, 05, 11, 04, 10
        self.assertLessEqual({"ddia-04", "ddia-05", "ddia-07", "ddia-10", "ddia-11", "ddia-12"}, set(citadas))
        sin_bloque = cuerpo.replace(bloque, "")
        self.assertEqual(comun.spec_ac_lineas(sin_bloque), comun.spec_ac_lineas(cuerpo))
        f = {"id": 1, "name": "cobro", "kind": "feature"}
        self.assertEqual(normas.skills_activadas(f, sin_bloque, None), normas.skills_activadas(f, cuerpo, None))
        self.assertEqual(comun.ac_negativos(sin_bloque), comun.ac_negativos(cuerpo))

    def test_el_catalogo_dice_quien_manda_entre_hide_delegate_y_middle_man(self):
        cat = (normas.REFERENCIAS / "patrones-gof-y-refactoring.md").read_text(encoding="utf-8")
        self.assertIn("Límite con Middle Man", cat)
        self.assertNotIn("`Hide Delegate` respetando la Ley de Deméter", cat)
        self.assertNotIn("TaxStrategy", cat, "la clase lleva el nombre del negocio, no el del patron")
        self.assertIn("DomesticTax : ITaxRule", cat)

    def test_las_cuatro_decisiones_caras_son_una_sola_lista(self):
        producto = (RAIZ / "commands" / "producto.md").read_text(encoding="utf-8")
        self.assertNotIn("4 decisiones costosas de cambiar** (persistencia", producto)
        for termino in ("multi-tenant", "offline"):
            with self.subTest(termino=termino):
                self.assertGreaterEqual(producto.count(termino), 2, "las dos menciones nombran la misma lista")


if __name__ == "__main__":
    unittest.main()
