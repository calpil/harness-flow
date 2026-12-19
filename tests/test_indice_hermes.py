"""Regresion del indice de skills de Hermes.

Hermes recorre `~/.hermes/skills` entero y registra como skill propia cada
`SKILL.md` que encuentra. Dentro de una skill solo poda `references/`,
`templates/`, `assets/` y `scripts/` (`agent/skill_utils.py`,
`iter_skill_index_files`). Con `stacks/` en la raiz, las 153 plantillas de los
stacks entraban al indice: `hermes skills list` mostraba `auto-git-commit`,
`springboot` o `adr` como skills del usuario, y 132 mas con la ruta por nombre.

No hay exit!=0 que avise: la skill sigue cargando y el indice solo crece.

Las skills de libro (`skills/<libro>-*/SKILL.md`) si entran al indice, por
decision del usuario (2026-12-09): son skills nativas tambien en Hermes. Lo que
este test sigue impidiendo es que entre cualquier otra cosa: el indice es la
skill raiz mas las skills del registro (`normas.SKILLS_LIBRO` y las de principios
de trabajo, `normas.SKILLS_PRINCIPIO`, que entraron el 2026-12-19), ni una mas.
"""
import os
from pathlib import Path
import sys
import unittest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import normas  # noqa: E402
import stack  # noqa: E402

# Copia de las constantes de Hermes. Si Hermes las cambia, este test deja de
# medir lo que dice: contrastalo con `hermes skills list`.
EXCLUIDOS = frozenset((
    ".git", ".github", ".hub", ".archive", ".curator_backups", ".locks",
    ".venv", "venv", "node_modules", "site-packages", "__pycache__",
    ".tox", ".nox", ".pytest_cache", ".mypy_cache", ".ruff_cache",
))
SOPORTE = frozenset(("references", "templates", "assets", "scripts"))


def skills_que_ve_hermes(raiz: Path) -> list[Path]:
    """El recorrido de `iter_skill_index_files`, con la misma poda."""
    vistas = []
    for actual, dirs, archivos in os.walk(str(raiz), followlinks=True):
        es_skill = "SKILL.md" in archivos
        dirs[:] = [d for d in dirs if d not in EXCLUIDOS and not (es_skill and d in SOPORTE)]
        if es_skill:
            vistas.append(Path(actual, "SKILL.md").relative_to(raiz))
    return sorted(vistas)


class IndiceHermesTests(unittest.TestCase):
    def test_hermes_solo_indexa_la_skill_raiz_y_las_skills_de_libro_del_registro(self):
        de_libro = [Path("skills", s["id"], "SKILL.md") for s in normas.SKILLS_LIBRO + normas.SKILLS_PRINCIPIO]
        self.assertEqual(sorted([Path("SKILL.md"), *de_libro]), skills_que_ve_hermes(RAIZ))

    def test_ninguna_plantilla_de_stack_entra_al_indice(self):
        self.assertFalse([p for p in skills_que_ve_hermes(RAIZ) if "stacks" in p.parts or "assets" in p.parts])

    def test_las_plantillas_de_stack_siguen_en_el_repo(self):
        """Que no las vea Hermes no puede ser porque se perdieron al moverlas."""
        plantillas = list(stack.STACKS_DIR.glob("*/skills/*/SKILL.md"))
        self.assertGreater(len(plantillas), 100)
        self.assertTrue(stack.STACKS_DIR.is_relative_to(RAIZ / "assets"))


if __name__ == "__main__":
    unittest.main()
