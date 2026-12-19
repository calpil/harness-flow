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
| Optimización medida | AC `[rendimiento]`; `optimizar.py` fija el comando y mide cada intento | `revision` exige la línea de base con repeticiones, un intento aceptado y el objetivo cumplido |
| Radio de impacto | `impacto.py`: el código fuera del diff que usa lo que la feature cambió | `revision` exige que el review responda por cada archivo en `## Radio de impacto` |
| Pausar y retomar | `relevo.py dejar`: qué quedó hecho y qué sigue, con el commit del worktree | `worktree.py liberar` exige la nota al día |
| Lecciones convertidas en chequeos | `aprendizaje.py auditar` | `close` no acepta otra vez una lección repetida y sin guardrail |
| Paridad visual | AC `[visual]`; `paridad.py` compara las capturas con la imagen base | `verify` falla si la diferencia pasa el umbral |
| Dominio crítico | `formal.py`: `## Propiedades` y un AC `[formal]` | `approve-spec` los exige en pagos, cobros y folios |
| Autonomía | `autonomia.py`: nivel por proyecto, que sube y baja con la evidencia | `approve-spec --autonomo` y `close --yes` |
| Feature Map al día | `mapa_al_dia.py auditar` | Ninguno: `estado.py` avisa |
| Por qué está así | `porque.py <archivo>` | Ninguno: solo lee |
| Limpieza de worktrees | `limpieza.py worktrees [--aplicar]` | Ninguno: nunca quita algo con trabajo sin integrar |
| Entrega, seguimiento de PR, incidente, diagnóstico y prototipo | `playbook.py --actividad <nombre>` | Solo guía: no hay nada que un gate pueda medir sin conocer el ambiente |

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

En una **feature multi-repo** se arma una copia de la raíz del proyecto donde cada repo registrado está en su `base_sha` y lo demás es un enlace a lo real. El comando del AC corre desde esa raíz, igual que en `verify`, y las rutas a los worktrees de la feature que el comando nombre se cambian por las de la copia. La base al día, los choques entre ramas y la nota de relevo también se miden repo por repo.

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

## Radio de impacto

`impacto.py --feature <id>` toma los archivos que la feature cambia y busca en el grafo del proyecto las aristas de uso (imports, llamadas, referencias, implementaciones) que llegan a ellos desde archivos que la feature no tocó.

- El briefing del revisor trae la lista, con los más acoplados primero.
- El review responde en una sección `## Radio de impacto` que nombre cada archivo de código (hasta 12) y diga qué se comprobó. Los tests que ejercitan lo cambiado se listan aparte y no exigen respuesta.
- Sin grafo no se mide: `revision` lo avisa y sella igual. El grafo se refresca con `contexto.py refrescar`.

## Pausar y retomar

`relevo.py dejar --feature <id> --hecho "..." --sigue "..." [--bloqueo "..."]` guarda la nota en el backlog de la feature, o sea en Firestore: la ve cualquier máquina.

- Guarda el commit del worktree. Con cambios sin commitear se niega, porque lo que no está en un commit no viaja; `--con-cambios-sin-commit` los deja anotados.
- Una nota de otro commit, o que calla cambios sin commitear, deja de valer.
- `estado.py` muestra las notas de las features abiertas, y el brief la pone arriba de todo para quien retoma.
- `worktree.py liberar` exige la nota al día.

## Lecciones convertidas en chequeos

Cada feature cierra con una lección. Cuando la misma clase cierra 3 features (`rules.lecciones_umbral`), `close` deja de aceptarla hasta que quede cubierta:

- con un guardrail promovido desde ella (`guardrails.py promover --desde-skill <clase> ... --yes`), o
- con la declaración del usuario de que un chequeo no puede medirla (`aprendizaje.py declarar --leccion <clase> --motivo "..." --yes`).

`aprendizaje.py auditar` lista las repetidas y sale con 1 si alguna no está cubierta.

## Optimización medida

```bash
"$PY" "$H/optimizar.py" iniciar --feature 12 --comando "make bench" --metrica "p95: ([\d.]+)" --objetivo 200 --repeticiones 5
# un cambio a la vez, y después de cada uno:
"$PY" "$H/optimizar.py" intento --feature 12 --nota "indice en la consulta del listado"
"$PY" "$H/optimizar.py" estado  --feature 12 --markdown      # la seccion ## Medicion para la evidencia
```

- `iniciar` mide la línea de base antes de tocar el código y deja fijos el comando, la métrica y las repeticiones. Un comando que falla a veces no sirve de vara.
- Un intento se acepta solo si mejora más que el ruido (la mitad del rango entre repeticiones). Si no, hay que revertirlo antes del siguiente.
- Sin `--metrica` se mide el tiempo de pared del comando.

## Paridad visual

Un AC `[visual]` guarda sus imágenes base en `docs/visual/<id>/base/` y su comando deja las capturas nuevas, con el mismo nombre, en `docs/visual/<id>/actual/`. `verify` compara cada par con `paridad.py`:

- cuenta la fracción de píxeles donde algún canal difiere en más de 8 de 255;
- falla si pasa el umbral (1 %, o `rules.paridad_umbral`), si el tamaño cambió o si falta una captura;
- lee PNG de 8 bits sin entrelazar, que es lo que generan Playwright y los navegadores.

Las capturas se toman con el viewport, las fuentes y los datos fijos. Cambiar una imagen base es cambiar el criterio: lo aprueba quien aprueba el spec.

## Dominio crítico

Una feature es de dominio crítico si:

- su nombre, sus servicios, el objetivo de su spec o un AC nombran una palabra de `rules.dominio_critico` (por defecto pago, pagos, cobro, cobros, folio, folios; `[]` apaga la detección por palabras);
- su diff toca una ruta de `rules.rutas_criticas`, una lista de globs como `pkg-ventas-core/sii/**`. El nombre de una feature puede callar lo que su código toca: `revision` lo mide sobre el diff y, si el spec se aprobó sin propiedades, pide una enmienda;
- o el usuario la marcó (`formal.py marcar --feature <id> --critica|--no-critica --motivo "..." --yes`), que manda sobre lo anterior.

Las dos listas son del proyecto. Se pueden declarar al crearlo: `init.py --project X --dominio-critico folio,caf,timbre --rutas-criticas 'pkg-x-core/sii/**'`.

En esas features, y solo en esas:

```markdown
## Propiedades

- P-1: un folio no se asigna dos veces, ni con dos pedidos simultaneos
- P-2: reintentar un cobro con la misma clave no cobra dos veces

- AC-3 [costura: servicio] [formal]: P-1 y P-2 se cumplen. `verificar: make verificar-modelo`
```

El comando del AC `[formal]` es un verificador de modelos (TLC sobre TLA+), una prueba (Lean) o, como mínimo, un test de propiedades que genere los casos. `formal.py guia` dice qué cuenta y qué no. Una feature crítica siempre la aprueba y la integra una persona.

## Autonomía

La meta es que el arnés trabaje sin intervención humana donde la evidencia lo sostiene, y que pierda esa libertad igual de rápido.

| Nivel | Quién aprueba un spec o da de alta una ficha |
| --- | --- |
| asistido | Una persona, siempre |
| supervisado | Una persona, después del veredicto de un aprobador aislado. Cada coincidencia o diferencia queda anotada |
| autónomo | El aprobador aislado, con todos los gates en verde (`approve-spec --autonomo`, `add.py --autonomo`). La persona lo ve después |

- **Lo habilita una persona** por proyecto: `rules.autonomia: true`. Sin eso el nivel es siempre asistido.
- **El nivel se mueve solo**, con cada cierre:

| Cambio | Condición (umbrales en `rules.autonomia_umbrales`) |
| --- | --- |
| asistido → supervisado | 8 de las últimas 10 features con playbook cerraron limpias, sin incidentes |
| supervisado → autónomo | 9 de 10 limpias, sin incidentes, y el aprobador coincidió con la persona en 9 de 10 veredictos |
| baja un nivel | Un incidente nuevo (rojo postmerge, revert o rechazo), o menos de 6 limpias en la ventana |

- **Limpia** significa: aprobada en el primer review, sin enmiendas, con `verify` en verde y sin incidentes.
- **El aprobador** es un subagente que no escribió el spec. Recibe `autonomia.py briefing --feature <id>` y deja `docs/aprobacion-<id>.md` con su veredicto, la huella del spec y cinco criterios (objetivo, alcance, criterios, riesgo, reversible). Aprobar exige los cinco en sí. Si el spec cambia, el veredicto deja de valer.
- **Un incidente** se anota con `autonomia.py incidente --feature <id> --tipo rojo-postmerge|rechazo|revert --motivo "..."`.
- **`autonomia.py informe`** lista lo aprobado sin una persona y los cambios de nivel.

Siempre decide una persona, en cualquier nivel:
- producción y datos: desplegar, borrar datos, migraciones destructivas, mensajes a clientes;
- el PRD, el SDD y las reglas del proyecto, incluida la que habilita la autonomía;
- el dominio crítico;
- integrar a la rama base: con la autonomía habilitada, `gate.py close` exige `--yes`.

## Herramientas de solo lectura y limpieza

- `porque.py <archivo>`: qué features cambiaron el archivo, con su objetivo, sus decisiones (`DA-n`, `DI-n`), sus enmiendas y su lección, y cuáles lo están cambiando ahora.
- `mapa_al_dia.py auditar [--correr]`: compara cada entrada del Feature Map con el código (archivos clave, rutas, cambios posteriores a su última actualización) y, con `--correr`, ejecuta su `como_verificar`.
- `limpieza.py worktrees [--aplicar]`: clasifica cada worktree en quitar, revisar, en uso o sin feature. Quita solo los de features cerradas, integradas y limpias, y los de arenas ya decididas. No borra ramas.

## Activarlo en un proyecto que ya existe

Agrega `"require_playbook": true` a `rules` del backlog. Las features con spec ya aprobado siguen con sus reglas; las que se aprueben después entran con el playbook. Para apagar solo el TDD en rojo: `"tdd_rojo": false`.

La autonomía es otra regla, aparte: `"autonomia": true`. Mientras falte, nada se aprueba sin una persona y `close` no pide `--yes`.
