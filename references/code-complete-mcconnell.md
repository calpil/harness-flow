# Code Complete (Steve McConnell) en Harness Flow

Mapa de *Code Complete, Second Edition* (Microsoft Press, 2004) dentro del arnés. El libro entra como **skills de libro**: una por paso del arnés, en `skills/code-complete-*/SKILL.md`. Cada skill trae las reglas del paso, su checklist y el fondo de cada capítulo, con palabras propias. Ninguna reproduce el libro.

Este archivo no repite ese contenido. Dice qué skill cubre qué capítulo, en qué paso se carga y cómo se lee.

## Skills por paso

| Paso del arnés | Skill | Capítulos | Se carga |
| --- | --- | --- | --- |
| Producto (PRD, SDD) y leader (spec) | [`code-complete-prerrequisitos`](../skills/code-complete-prerrequisitos/SKILL.md) | 1 a 4 | Antes de sellar el PRD, el SDD o el spec: problema, requisitos y arquitectura listos. |
| Implementer | [`code-complete-diseno-y-rutinas`](../skills/code-complete-diseno-y-rutinas/SKILL.md) | 5 a 9 | Antes de escribir una clase, un módulo o una rutina nueva. Incluye la barricada y el manejo de errores. |
| Implementer | [`code-complete-datos-y-control`](../skills/code-complete-datos-y-control/SKILL.md) | 10 a 19 | Mientras escribes el cuerpo de una rutina: variables, nombres, tipos, condicionales y bucles. |
| Implementer | [`code-complete-pruebas-y-depuracion`](../skills/code-complete-pruebas-y-depuracion/SKILL.md) | 20, 22 y 23 | Al escribir la lista de tests y cada test, y cuando un test no pasa o la feature es un bug. |
| Implementer | [`code-complete-refactor-y-rendimiento`](../skills/code-complete-refactor-y-rendimiento/SKILL.md) | 24 a 26 | En el paso Refactor del ciclo y cuando un AC pide rendimiento. |
| Implementer | [`code-complete-codigo-legible`](../skills/code-complete-codigo-legible/SKILL.md) | 31 a 35 | Cuando dudas de un comentario, del formato o de un nombre que no se explica solo. |
| Revisor | [`code-complete-revision`](../skills/code-complete-revision/SKILL.md) | 21 | Al auditar el diff: cómo se inspecciona y qué se mira de construcción, por checklist. |
| Cierre | [`code-complete-integracion-y-cambio`](../skills/code-complete-integracion-y-cambio/SKILL.md) | 27 a 30 | Al cerrar (verify, close, postmerge) y al cambiar un requisito o un spec ya aprobado. |

El registro es `SKILLS_LIBRO` en `scripts/normas.py`. `tests/test_skills_libro.py` comprueba que las ocho cubren los 35 capítulos una sola vez.

## Cómo llega cada skill a su paso

| Paso | Quién la lista | Comando |
| --- | --- | --- |
| Producto | `producto.py borrador` | `normas.py --skills --paso producto` |
| Leader | `contexto.py brief`, mientras el spec no está sellado o tiene una enmienda en curso | Lo imprime el brief. |
| Implementer | `contexto.py brief` | Lo imprime el brief. |
| Revisor | `revision.py --briefing` | Lo imprime el briefing. |
| Cierre | `gate.py close` avisa si falta | `normas.py --skills --paso cierre --feature <id>` |

Una skill se lee igual que una referencia:

```
normas.py --ref <skill>                                  # el índice de sus secciones
normas.py --ref <skill> --seccion checklist --feature <id>   # solo la checklist
normas.py --ref <skill> --seccion "capitulo 8" --feature <id>
normas.py --ref <skill> --completa --feature <id>
```

Con `--feature`, la lectura queda registrada en la feature. Ver solo el índice no cuenta como leer.

En Claude Code (`harness-flow:<skill>`) y en Hermes las ocho cargan además como skills nativas, por su descripción. Ese camino no deja registro. Dentro de una feature se usa el comando.

## Skills que la feature activa

Además de las de su paso, una feature activa skills por señales que no dependen de una opinión (`normas.skills_activadas`):

| Señal | Skill que activa |
| --- | --- |
| El diff crea un archivo de código nuevo que no es un test | `code-complete-diseno-y-rutinas` |
| El diff cambia un archivo de test, o la feature es un bug | `code-complete-pruebas-y-depuracion` |
| Un AC pide rendimiento o refactor, o la feature es una normalización | `code-complete-refactor-y-rendimiento` |
| El spec tiene una enmienda en curso | `code-complete-integracion-y-cambio` |

`code-complete-datos-y-control` y `code-complete-codigo-legible` no tienen señal. Se listan en el paso del implementer y las decide quien escribe.

El brief y el briefing marcan cada skill activada con `TU FEATURE LA ACTIVA`: por esas se empieza. La señal no decide qué se exige (ver abajo).

## Lo que el acta exige

La norma `construccion` del registro se lee en estas skills. Con `construccion | si` en `## Normas auditadas`, `gate.py revision` no sella si en la feature no se leyeron **las ocho** (y las dos de The Pragmatic Programmer que también son de `construccion`). El usuario lo decidió así el 2026-12-09: se lee todo, no solo la skill del revisor y las activadas. El briefing las lista todas con la marca `[exigida, norma construccion]`.

Leer una sección basta para que la lectura cuente (`--seccion checklist`). Como todo diff que cambia código detecta `construccion`, en la práctica se leen en toda feature con código.

Rige para los specs aprobados desde que la regla existe (`skills_libro` en el backlog). Un spec anterior se sella con esta referencia o con cualquiera de las skills leída. `rules.require_consulta_normas: false` apaga la exigencia.

El sellado del spec y el cierre avisan si la skill de su paso no se leyó. No bloquean.

## Otras referencias siguen dueñas de su tema

Las skills no reescriben estas referencias. Donde chocan, la columna de la derecha dice quién manda.

| Tema | Dueño | Qué aporta McConnell aquí |
| --- | --- | --- |
| Módulos, complejidad, design it twice | [`filosofia-diseno-ousterhout.md`](filosofia-diseno-ousterhout.md) | El SDD debe dejar evidencia de alternativas. El formato `D-n` / `Descartada:` no cambia. El largo de la rutina, la clase omnisciente y el tope de McCabe quedan en conflicto: manda el módulo profundo. |
| Design docs, no-objetivos, entrega de 1 a 3 días | [`ingenieria-software-gergely-orosz.md`](ingenieria-software-gergely-orosz.md) | El presupuesto de prerrequisitos y el costo de cambiar un requisito tarde. El diseño de la clase y de la rutina cabe en la feature, sin un segundo documento. |
| Datos, outbox, OCC, expand-contract | [`patrones-datos-ddia.md`](patrones-datos-ddia.md) | Nada sobre outbox, OCC ni expand-contract. El dinero y el folio se guardan en un tipo exacto. El almacén sigue siendo el subsistema que esconde el acceso. |
| Fronteras de servicio | [`microservicios-sam-newman.md`](microservicios-sam-newman.md) | Programar *hacia* el lenguaje cuando el framework empuja a mezclar capas. La barricada del capítulo 8 es el puerto del stack. |
| Patrones y dos sombreros | [`patrones-gof-y-refactoring.md`](patrones-gof-y-refactoring.md) | El patrón es vocabulario compartido. No se fuerza ni se inventa en el sombrero de feature. Una tabla de búsqueda puede ser más simple que una jerarquía. El catálogo de olores del capítulo 24 no se copia: sigue en Fowler. |
| Costuras, `F-n`, TDD, pair | [`vertical-slice.md`](vertical-slice.md) | La acreción incremental. El esqueleto del arnés sigue sin mocks. El pseudocódigo no reemplaza el test de la costura. El test-first del capítulo 22 refuerza el ciclo. La cobertura de cada rama privada no lo sustituye. La integración por feature y la rebanada en T del capítulo 29 son `F-n` y `F-1`. |

La severidad de un hallazgo sale del registro de normas (`scripts/normas.py`), no de una checklist. De construcción son cuatro: error tragado (bloqueante, OWASP A10:2025), barricada rota (mayor), dato de negocio inventado (mayor) y recurso que se abre y no se libera en algún camino (mayor). El formateador del stack manda la sangría y las llaves. El comentario dice el porqué. La estrategia de errores (corrección o robustez) y la barricada quedan fijadas en `templates/sdd.md`.
