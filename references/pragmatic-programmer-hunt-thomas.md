# The Pragmatic Programmer (Hunt y Thomas) en Harness Flow

Mapa de *The Pragmatic Programmer* (Andrew Hunt y David Thomas, Addison-Wesley, 2000) dentro del arnés. El libro entra como **skills de libro**: una por paso del arnés, en `skills/pragmatic-programmer-*/SKILL.md`. Cada skill trae las reglas del paso, su checklist y el fondo de cada sección, con palabras propias. Ninguna reproduce el libro ni copia sus tips.

Este archivo no repite ese contenido. Dice qué skill cubre qué sección, en qué paso se carga y cómo se lee.

El libro numera 46 secciones en 8 capítulos. Las skills citan el número de sección.

## Skills por paso

| Paso del arnés | Skill | Secciones | Se carga |
| --- | --- | --- | --- |
| Producto (PRD, SDD) y leader (spec) | [`pragmatic-programmer-requisitos-y-enfoque`](../skills/pragmatic-programmer-requisitos-y-enfoque/SKILL.md) | 3, 4, 9 a 13, 36 a 40 y 45 | Antes de sellar el PRD, el SDD o el spec: requisitos que se descubren, decisiones reversibles, bala trazadora, prototipo, estimación y expectativas. |
| Implementer | [`pragmatic-programmer-diseno-flexible`](../skills/pragmatic-programmer-diseno-flexible/SKILL.md) | 7, 8 y 26 a 30 | Cuando creas un módulo o decides de qué depende: DRY, ortogonalidad y desacoplamiento. |
| Implementer | [`pragmatic-programmer-paranoia`](../skills/pragmatic-programmer-paranoia/SKILL.md) | 21 a 25 | Cuando escribes un contrato, un manejo de error o un recurso que se abre y se cierra. |
| Implementer | [`pragmatic-programmer-codigo-y-pruebas`](../skills/pragmatic-programmer-codigo-y-pruebas/SKILL.md) | 18, 31 a 35 y 43 | Mientras escribes el código y sus tests, y cuando un test no pasa. |
| Revisor | [`pragmatic-programmer-revision`](../skills/pragmatic-programmer-revision/SKILL.md) | 1, 2, 5, 6 y 41 | Al auditar el diff: ventanas rotas, duplicación, acoplamiento y código por coincidencia. Trae la lista de revisión de las demás. |
| Cierre | [`pragmatic-programmer-automatizacion-y-entrega`](../skills/pragmatic-programmer-automatizacion-y-entrega/SKILL.md) | 14 a 17, 19, 20, 42, 44 y 46 | Al cerrar y preparar la entrega: todo versionado, ningún paso manual, trabajo firmado. |

El registro es `LIBROS` y `SKILLS_LIBRO` en `scripts/normas.py`. `tests/test_skills_libro.py` comprueba que las seis cubren las 46 secciones una sola vez.

## Cómo se lee y cómo llega a cada paso

Igual que las skills de Code Complete. El detalle está en [`code-complete-mcconnell.md`](code-complete-mcconnell.md) y en [`normas-de-ingenieria.md`](normas-de-ingenieria.md).

```
normas.py --skills --paso implementer --feature <id>                          # las del paso, de los dos libros
normas.py --ref pragmatic-programmer-paranoia                                 # el índice de sus secciones
normas.py --ref pragmatic-programmer-paranoia --seccion checklist --feature <id>
normas.py --ref pragmatic-programmer-paranoia --seccion "seccion 25" --feature <id>
```

`producto.py borrador`, `contexto.py brief` y `revision.py --briefing` las listan en el bloque `SKILLS DE LIBRO PARA ESTE PASO`, agrupadas por libro. En Claude Code (`harness-flow:<skill>`) y en Hermes cargan además como skills nativas; ese camino no deja registro.

## Skills que la feature activa

| Señal | Skill que activa |
| --- | --- |
| Una línea agregada en código que no es test maneja un error o un recurso (`try`, `catch`, `except`, `finally`, `defer`, `throw`, `raise`, `panic(`, `recover(`, una aserción, `.unwrap(`, `using (`, `with open(`, `.close(`) | `pragmatic-programmer-paranoia` |
| La feature es un bug | `pragmatic-programmer-codigo-y-pruebas` |

`pragmatic-programmer-diseno-flexible` no tiene señal: duplicar conocimiento o acoplar dos módulos no se detecta con una expresión regular. Se lista en el paso del implementer y la decide quien escribe. El revisor la cubre con la lista de `pragmatic-programmer-revision`.

Un archivo de código nuevo o un test en el diff marcan las skills de Code Complete, no las de este libro: la misma señal no marca dos skills del mismo tema. La marca dice por cuál empezar; qué se exige lo dice la sección siguiente.

## Lo que el acta exige

Cada skill pertenece a una norma del registro:

| Norma | Skills de este libro |
| --- | --- |
| `diseno` | `requisitos-y-enfoque`, `diseno-flexible`, `revision`, `automatizacion-y-entrega` |
| `construccion` | `paranoia`, `codigo-y-pruebas` |

Con una norma en `si` en `## Normas auditadas`, `gate.py revision` no sella si en la feature no se leyeron **todas** sus skills de libro (decisión del usuario, 2026-12-09). Con `diseno | si` son las cuatro de la fila de arriba. Con `construccion | si` son `paranoia`, `codigo-y-pruebas` y las ocho de Code Complete. Todo diff que cambia código detecta las dos normas. Rige para los specs aprobados desde que la regla existe (`skills_libro` en el backlog). `rules.require_consulta_normas: false` apaga la exigencia.

`approve-spec` avisa si no se leyó `pragmatic-programmer-requisitos-y-enfoque`. `close` avisa si falta `pragmatic-programmer-automatizacion-y-entrega`. No bloquean.

## Otras referencias siguen dueñas de su tema

Este libro es de principios. Donde otro documento del arnés ya tiene el detalle, manda ese documento y la skill apunta a él.

| Tema | Dueño | Qué aporta este libro |
| --- | --- | --- |
| Construcción en detalle: rutinas, datos, control, barricada, casos de prueba | Las skills `code-complete-*` ([mapa](code-complete-mcconnell.md)) | El contrato entre quien llama y quien es llamado, fallar pronto, quién libera cada recurso, no programar por coincidencia. |
| Módulo profundo, fuga de información, classitis | [`filosofia-diseno-ousterhout.md`](filosofia-diseno-ousterhout.md) | DRY como conocimiento con una sola fuente, y ortogonalidad. La ley de Deméter no justifica métodos que solo reenvían. |
| Olores y refactorings | [`patrones-gof-y-refactoring.md`](patrones-gof-y-refactoring.md) | Refactorizar pronto y seguido, con los tests en verde. No trae catálogo. |
| Orden de magnitud y estructuras | [`algoritmos-y-estructuras-clrs.md`](algoritmos-y-estructuras-clrs.md) | Estimar el orden antes de escribir el bucle y medirlo después. |
| Eventos y fronteras entre servicios | [`microservicios-sam-newman.md`](microservicios-sam-newman.md), [`patrones-datos-ddia.md`](patrones-datos-ddia.md) | Publicar y suscribir para desacoplar dentro de un servicio. Entre servicios mandan esas referencias. |
| Costuras, `F-n`, TDD vertical | [`vertical-slice.md`](vertical-slice.md) | La bala trazadora es `F-1`. El prototipo responde una pregunta y no se mergea. |
| Design docs, no-objetivos, entrega | [`ingenieria-software-gergely-orosz.md`](ingenieria-software-gergely-orosz.md) | Los requisitos se descubren con el usuario. El alcance lo decide él. |
| Redacción | [`comunicacion-ste100-y-prompts.md`](comunicacion-ste100-y-prompts.md) | Escribir para quien lee: el hallazgo, la evidencia y el spec. |

La severidad de un hallazgo sale del registro de normas (`scripts/normas.py`), no de una checklist.
