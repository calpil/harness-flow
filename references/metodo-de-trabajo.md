# Método de trabajo: playbooks, modo guía y sus gates

Un método de trabajo para agentes que solo se escribe como instrucciones depende de que el modelo las siga. Aquí cada idea del método tiene un script que la mide y un gate que se niega cuando no se cumple. Lo que no se puede medir queda como guía, y se dice cuál es.

Se activa por proyecto con `rules.require_playbook: true`. `init.py` lo deja activo en los proyectos nuevos. En un proyecto anterior no cambia nada hasta que el usuario agrega la regla, y entonces rige para los specs que se aprueban desde ese momento (marcas `playbook`, `anti_relleno` y `tdd_rojo` de la feature). `rules.tdd_rojo: false` apaga solo el TDD en rojo.

## El mapa

| Idea | Cómo se trabaja | Qué lo obliga |
| --- | --- | --- |
| Modo guía | `modo.py --feature <id>`: objetivo, lista de tareas del playbook, skills del paso y lo que el gate va a rechazar | `approve-spec` exige `## Objetivo y cambio minimo` |
| Playbook por tipo | `add.py --kind`; `playbook.py --feature <id> --paso <rol>`; el brief y el briefing lo traen | `approve-spec`, `verify` y `revision`, según el tipo ([`playbooks/README.md`](playbooks/README.md)) |
| Diseñar antes de cruzar | `## Diseno` en el spec: interfaces, dependencias y alternativa descartada | `approve-spec`, si la feature declara dos o más servicios o es multi-repo |
| Interrogar el diseño | Un subagente aislado deja `docs/interrogatorio-<id>.md`; quien escribe el spec responde cada objeción | `approve-spec`, si cruza servicios o trae decisiones abiertas |
| Arena | `arena.py`: un worktree por alternativa, el mismo comando en todas, informe y decisión | `approve-spec` no aprueba con una `DA-n` abierta |
| TDD en rojo | Cada AC con comando empieza fallando | `verify` corre el comando sobre el código de la base con los tests de la rama: tiene que fallar |
| Bitácora de decisiones | `decision.py anotar`; queda en el backlog con historial | `revision` exige que el review responda por las que se apartan del spec o del SDD |
| Pasada anti-relleno | `relleno.py check` sobre el diff | `revision` no sella un `approved` con hallazgos sin resolver |
| Enjambre | `enjambre.py plan` y `choques`; un worktree y un subagente por feature | `revision` no aprueba con la base atrasada en archivos compartidos |
| Skills de stack por tipo | El brief nombra la skill del stack de cada repo para el tipo y el paso | `revision` las exige leídas |
| Principios de trabajo | Cuatro skills, una por paso | `revision` las exige leídas |
| Optimización medida | AC `[rendimiento]` y `## Medicion` en la evidencia | `revision` exige el número de antes y el de después |
| Entrega, seguimiento de PR, incidente | `playbook.py --actividad <nombre>` | Solo guía: no hay nada que un gate pueda medir sin conocer el ambiente |

## Modo guía

`modo.py --feature <id> [--paso leader|implementer|revisor|cierre]` imprime, para ese paso:
- el objetivo y el cambio mínimo que dice el spec;
- los pasos del playbook del tipo como lista de tareas;
- las skills que tocan: la del stack de cada repo de la feature, las de principios y las de libro, cada una con el comando que la lee y registra la lectura;
- lo que el gate del paso rechazaría hoy.

Sin `--paso` lo deduce del estado de la feature. No decide nada: ordena lo que los gates van a pedir.

## Tipos y etiquetas de AC

Los seis tipos y lo que exige cada uno están en [`playbooks/README.md`](playbooks/README.md). Las etiquetas que el playbook lee en la línea de un AC:

| Etiqueta | Significa | Lo que mide `verify` o `revision` |
| --- | --- | --- |
| `[reproduccion]` | El comando falla hoy por el bug | Falla sobre la base con los tests de la rama; pasa en la rama |
| `[invariante]` | El comportamiento no debe cambiar | Pasa sobre la base y en la rama |
| `[rendimiento]` | El AC pide un número | `## Medicion` con antes y después en la evidencia |
| (sin etiqueta, en `feature` y `bug`) | Comportamiento nuevo | Falla sobre la base con los tests de la rama (TDD en rojo) |

"Sobre la base con los tests de la rama" significa: un árbol temporal con el código del commit del que salió la feature, al que se copian los archivos de test que la rama cambió. Un test nuevo que pasa ahí no depende del cambio. Duplica el tiempo de `verify` en los AC que mide; `rules.tdd_rojo: false` lo apaga.

## Diseño e interrogatorio

Una feature cruza servicios si declara dos o más microservicios o es multi-repo. Entonces el spec trae:

```markdown
## Diseno

- Interfaces: <lo que cada servicio expone o consume por este cambio>
- Dependencias: <quien llama a quien, y que pasa si el otro lado falla>
- Alternativa descartada: <la otra forma y por que no>
```

El diseño se apoya en el SDD (`decisiones que aplica: D-n`), en la norma del stack de cada repo y en las skills `design-patterns-cuando-entra-un-patron` y `code-complete-prerrequisitos`.

El interrogatorio: `interrogar.py briefing --feature <id>` imprime el contexto para un subagente aislado, que busca por dónde se rompe el spec y escribe `docs/interrogatorio-<id>.md` con al menos tres objeciones y la columna `Respuesta` vacía. Quien escribe el spec responde cada una: cambia el spec, o dice por qué no aplica. `interrogar.py check` dice qué falta.

## Arena

Una decisión que el spec no puede cerrar se anota en `## Decisiones abiertas` como `- DA-1: ...`.

```bash
"$PY" "$H/arena.py" abrir   --feature 12 --decision DA-1 --alternativa memoria --alternativa redis --comando "make bench"
# en cada worktree se construye el prototipo de su alternativa
"$PY" "$H/arena.py" correr  --feature 12 --decision DA-1 --repeticiones 3 --metrica "ops/s: ([\d.]+)"
"$PY" "$H/arena.py" decidir --feature 12 --decision DA-1 --gana memoria --motivo "triplica el throughput con la mitad del codigo"
"$PY" "$H/arena.py" limpiar --feature 12 --decision DA-1 --borrar-ramas
```

- `correr` mide en cada alternativa el exit, el tiempo (mediana), el tamaño del cambio y, con `--metrica`, un número de la salida. Deja `docs/arena-<id>-da-<n>.md`.
- `decidir` no deja elegir una alternativa que no pasó el comando.
- Una decisión que toma el usuario sin arena: `decidir ... --sin-arena --yes`, solo con su sí.
- Después el spec la marca `- DA-1 (decidida: memoria): ...`. `approve-spec` compara el spec con el registro.

## Bitácora de decisiones

`decision.py anotar --feature <id> --titulo "..." --porque "..." [--alternativa "..."] [--se-aparta spec|sdd --de AC-2]` guarda la decisión en el backlog de la feature (`DI-n`), con quién y cuándo. `decision.py lista --feature <id> --tsv` la exporta. El briefing del revisor las lista. Tres cosas distintas:

| Sigla | Qué es | Dónde vive |
| --- | --- | --- |
| `D-n` | Decisión de arquitectura del proyecto | SDD |
| `DA-n` | Decisión de diseño abierta de una feature, que se resuelve antes de aprobar | Spec y arena |
| `DI-n` | Decisión tomada mientras se implementaba | Backlog de la feature |

## Pasada anti-relleno

`relleno.py check --feature <id>` busca en las líneas que agrega la feature:

| Regla | Qué encuentra |
| --- | --- |
| `codigo-comentado` | Un comentario que es una línea de código |
| `depuracion` | `console.log`, `debugger`, `pdb`, `dbg!`, `printStackTrace` y similares |
| `todo-sin-ficha` | `TODO`, `FIXME`, `XXX` o `HACK` sin un `#n`, una clave de ticket o un enlace |
| `comentario-redundante` | Un comentario corto que solo repite los nombres de la línea siguiente |
| `prosa-de-relleno` | Frases de relleno en `docs/impl-<id>.md` y `docs/investigacion-<id>.md` |

Uno legítimo se declara: `relleno.py declarar --feature <id> --clave <clave> --motivo "..."`. Queda en el backlog, a la vista del revisor. Un `changes_requested` se sella igual: lo que se bloquea es aprobar.

## Enjambre

- `enjambre.py plan [--max N]` arma olas con las features listas (spec aprobado, sin dependencias pendientes) que no declaran un servicio en común entre sí ni con lo que está en curso. No adivina archivos antes de que exista el código.
- Cada feature de una ola va en su worktree con un subagente (`contexto.py brief --feature <id>` es su contexto) y sigue su flujo completo.
- `enjambre.py choques [--estricto]` compara los archivos que cambió cada rama en curso.
- `enjambre.py base --feature <id>` lista los archivos que la base cambió y la feature también. Con alguno, `revision` no aprueba: se trae la base a la rama (`git merge <rama base>` en su worktree), se repite `verify` y se revisan de nuevo esos archivos.

## Skills del playbook

| Tipo | Al implementar | Al revisar |
| --- | --- | --- |
| `feature` | `add-feature`, `write-tests` | `architecture-review` |
| `bug` | `debug-targeted`, `write-tests` | |
| `refactor`, `normalizacion` | `architecture-review` | `architecture-review` |
| Un AC con costura `endpoint` | `add-api-endpoint` | `security-review` |
| El diff cambia dependencias | | `dependency-review` |

- Se piden las que el stack de cada repo trae y el proyecto no excluyó (`rules.stack_skills_excluidas`). Un repo sin stack normativo no pide ninguna.
- Se leen con `normas.py --ref stack:<stack>/<skill> --completa --feature <id>`, que registra la lectura.
- Las cuatro skills de principios (`principios-enfoque`, `principios-construccion`, `principios-revision`, `principios-entrega`) se leen igual, por su nombre.
- No reemplazan a las skills de libro ni a las normas del acta: el acta de normas y sus skills siguen como estaban.

## Activarlo en un proyecto que ya existe

Agrega `"require_playbook": true` a `rules` del backlog. Las features con spec ya aprobado siguen con sus reglas; las que se aprueben después entran con el playbook. Para apagar solo el TDD en rojo: `"tdd_rojo": false`.
