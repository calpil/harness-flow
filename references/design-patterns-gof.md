# Design Patterns (Gamma, Helm, Johnson, Vlissides) en Harness Flow

Mapa de *Design Patterns: Elements of Reusable Object-Oriented Software* (Addison-Wesley, 1994) dentro del arnés. El libro entra como **skills de libro**: una por paso del arnés, en `skills/design-patterns-*/SKILL.md`. Cada skill trae las reglas del paso, su checklist y el fondo de cada capítulo, con palabras propias. Ninguna reproduce el libro, sus muestras de código ni sus diagramas.

Este archivo no repite ese contenido. Dice qué skill cubre qué capítulo, en qué paso se carga y cómo se lee.

El catálogo de los 23 patrones, la capa hexagonal de cada uno, los dos sombreros y los olores de Fowler siguen en [`patrones-gof-y-refactoring.md`](patrones-gof-y-refactoring.md). Las skills no lo reescriben: dicen cuándo un patrón entra y cuándo no.

## Skills por paso

| Paso del arnés | Skill | Capítulos | Se carga |
| --- | --- | --- | --- |
| Producto (SDD) y leader (spec) | [`design-patterns-cuando-entra-un-patron`](../skills/design-patterns-cuando-entra-un-patron/SKILL.md) | 1 y 2 | Cuando alguien propone un patrón, una interfaz o una jerarquía en un `D-n` del SDD o en el plan del spec. |
| Implementer | [`design-patterns-creacionales`](../skills/design-patterns-creacionales/SKILL.md) | 3 | En el paso Refactor, antes de introducir una fábrica, un builder o un singleton. |
| Implementer | [`design-patterns-estructurales`](../skills/design-patterns-estructurales/SKILL.md) | 4 | En el paso Refactor, antes de envolver, adaptar o componer objetos. |
| Implementer | [`design-patterns-comportamiento`](../skills/design-patterns-comportamiento/SKILL.md) | 5 | En el paso Refactor, cuando un condicional crece por tipo o por estado. |
| Revisor | [`design-patterns-revision`](../skills/design-patterns-revision/SKILL.md) | 6 | Al auditar un diff que introduce una interfaz, una jerarquía, una fábrica o una indirección. Trae la lista de revisión de las demás. |

El libro no tiene nada para el cierre: no hay skill de ese paso. El registro es `LIBROS` y `SKILLS_LIBRO` en `scripts/normas.py`. `tests/test_skills_libro.py` comprueba que las cinco cubren los 6 capítulos una sola vez. Los apéndices del libro (glosario, notación y clases de fundación) no se mapean: el idioma del stack ya los cubre.

## Cómo se lee y cómo llega a cada paso

Igual que las skills de los otros libros. El detalle está en [`normas-de-ingenieria.md`](normas-de-ingenieria.md).

```
normas.py --skills --paso implementer --feature <id>                      # las del paso, de todos los libros
normas.py --ref design-patterns-estructurales                             # el índice de sus secciones
normas.py --ref design-patterns-estructurales --seccion adapter --feature <id>
normas.py --ref design-patterns-revision --seccion checklist --feature <id>
```

`producto.py borrador`, `contexto.py brief` y `revision.py --briefing` las listan en el bloque `SKILLS DE LIBRO PARA ESTE PASO`, agrupadas por libro. En Claude Code (`harness-flow:<skill>`) y en Hermes cargan además como skills nativas; ese camino no deja registro.

## Qué detecta el diff

La norma `patrones` aplica cuando el cambio introduce una interfaz, una jerarquía, una fábrica o una indirección. Dos señales lo detectan sin depender de una opinión (`normas._patron_declarado`), sobre las líneas agregadas en código que no es test:

| Señal | Efecto |
| --- | --- |
| La línea declara una interfaz (`interface`, `trait`, `protocol`, `abstract class`, `type X interface`, una clase que hereda de `ABC` o `Protocol`) | La norma `patrones` queda detectada: no puede ir como `no` en el acta. |
| La línea declara un tipo cuyo nombre lleva `Factory`, `Builder`, `Singleton` o `Prototype` | Lo mismo, y activa `design-patterns-creacionales`. |
| El nombre lleva `Adapter`, `Bridge`, `Composite`, `Decorator`, `Facade`, `Flyweight` o `Proxy` | Lo mismo, y activa `design-patterns-estructurales`. |
| El nombre lleva `Strategy`, `Observer`, `Visitor`, `Mediator`, `Memento`, `Interpreter`, `Command` o `ChainOfResponsibility` | Lo mismo, y activa `design-patterns-comportamiento`. |

Solo cuentan las declaraciones: usar una fábrica que ya existía no introduce nada. `State` e `Iterator` no están en la lista: como nombres de tipo son casi siempre un enumerado o el iterador del lenguaje. Un patrón que no lleva su nombre no se detecta: lo ve quien revisa.

## Lo que el acta exige

Las cinco skills pertenecen a la norma `patrones`. Con `patrones | si` en `## Normas auditadas`, `gate.py revision` no sella si en la feature no se leyeron **las cinco** (decisión del usuario, 2026-12-09: se lee todo, no solo la del revisor y las activadas). La que la feature activa va marcada: por esa se empieza. Con `patrones | no`, que solo vale si el diff no declara una interfaz ni un tipo con nombre de patrón, no se pide ninguna.

Rige para los specs aprobados desde que la regla existe (`skills_libro` en el backlog). Un spec anterior se sella con esta referencia o con cualquiera de las skills leída. `rules.require_consulta_normas: false` apaga la exigencia. Si el diff no declara una interfaz ni un tipo con nombre de patrón, el revisor decide la fila `patrones` contra su alcance, como antes.

`approve-spec` no avisa por `design-patterns-cuando-entra-un-patron`: es la skill de un catálogo y se carga solo cuando alguien propone un patrón, no en cada spec (`general: False` en `LIBROS`).

## Otras referencias siguen dueñas de su tema

| Tema | Dueño | Qué aporta el libro aquí |
| --- | --- | --- |
| Catálogo, capa y olores | [`patrones-gof-y-refactoring.md`](patrones-gof-y-refactoring.md) | El nombre del patrón es vocabulario. La matriz de capa no cambia. Los capítulos 3 a 5 solo separan formas que la matriz junta. |
| Módulos y YAGNI | [`filosofia-diseno-ousterhout.md`](filosofia-diseno-ousterhout.md) | Componer gana a heredar. Una delegación que solo reenvía sigue siendo un middle man. |
| Costura y TDD | [`vertical-slice.md`](vertical-slice.md) | El patrón no entra en el primer verde. Entra en el sombrero de refactor, si el olor ya está. |
| Datos y fronteras | [`patrones-datos-ddia.md`](patrones-datos-ddia.md), [`microservicios-sam-newman.md`](microservicios-sam-newman.md) | El libro de 1994 no cubre concurrencia, sistemas distribuidos ni tiempo real. Esos temas no se buscan aquí. |

La severidad de un hallazgo sale del registro de normas (`scripts/normas.py`), no de una checklist. De patrones son dos, las dos mayores: una abstracción o un patrón sin eje de variación real que ningún AC pide, y un patrón aplicado fuera de su capa.
