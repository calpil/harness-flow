---
description: Rol producto de harness-flow — redacta el PRD inicial o el SDD de arquitectura en un borrador sin proteger y lo lleva al ritual de aprobacion del usuario, que lo sella en docs/prd o docs/sdd.md.
argument-hint: prd|sdd
model: inherit
---

# harness-flow: producto (rol producto)

Redacta el documento `$ARGUMENTS[0]` (`prd` o `sdd`) ANTES de que existan features en el
backlog, o cuando el usuario pide cambiarlo. Si no te dijeron cual, pregunta.
Si `/harness-flow:estado` ya muestra `prd:`/`sdd:` aprobados y nadie pidio
cambiarlos, este rol no corre: pasa a `/harness-flow:spec`.

> **Shell.** Cada llamada Bash abre un shell nuevo: `$PY` y `$H` no sobreviven,
> asi que el bootstrap va pegado a cada comando, siempre. Los bloques de abajo
> usan bash (macOS, Linux, WSL, y Windows con Git for Windows). En **Windows sin
> Git for Windows la tool Bash es PowerShell**: ahi el interprete se llama
> `python` y el prefijo equivalente es
> `python "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --powershell | Invoke-Expression`,
> invocando despues con `& $PY ...`. Detalle en `references/claude.md`.

## 0. Modelo del rol (lo elige el usuario)

Este rol corre en Claude Fable 5.2 o en Claude Opus 5.6. Lo decide el USUARIO,
una vez por documento (`prd` o `sdd`); no lo elijas tu ni lo des por supuesto.

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/modelo.py" ver --doc $ARGUMENTS[0]
```

- **Sale con exit 3 (`sin elegir`)**: PREGUNTA en un formulario (tool
  `AskUserQuestion`), una sola pregunta con dos opciones: `Fable 5.2` (el mas
  capaz; cuesta el doble por token; esfuerzo `high`) y `Opus 5.6` (el de
  siempre; esfuerzo `xhigh`). Guarda lo que responda:

  ```bash
  eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/modelo.py" elegir --doc $ARGUMENTS[0] --modelo fable|opus
  ```

- **Ya hay una eleccion**: anunciala en una linea y no vuelvas a preguntar. Si
  el usuario pide cambiarla, corre `modelo.py elegir` de nuevo.

Despues compara lo elegido con TU sesion. Tu modelo es el que dice tu system
prompt; el esfuerzo de la sesion lo imprime el script.

- **Coinciden modelo y esfuerzo**: sigue con el paso 1.
- **No coincide alguno**: aplica la eleccion tu mismo, sin pedirle nada al
  usuario. Invoca con la tool `Skill` el comando `harness-flow:usar-opus` o
  `harness-flow:usar-fable`: fija ese modelo y su esfuerzo para el resto de
  este turno. Dilo en una linea (`Leader: Opus 5.6 / xhigh, elegido por el
  usuario`) y sigue con el paso 1. NO le pidas `/model` ni `/effort`.
- **El comando no se aplico** (tras invocarlo tu system prompt sigue en otro
  modelo, o tu host no tiene la tool `Skill`): entonces si DETENTE y pide al
  usuario `/model fable` u `/model opus` y que vuelva a invocar este comando.
  No sigas el rol en otro modelo sin decirlo.
- **Sin usuario a quien preguntar** (`claude -p`): ahi el comando de fijar
  modelo no se aplica. Usa lo ya elegido solo para decirlo: sigue con el modelo
  de la sesion y avisa en una linea si no es el elegido. Quien lanza la sesion
  fija el modelo con `--model` y `--effort`.

Por que no va fijo en el frontmatter y que hacen los demas roles:
`${CLAUDE_PLUGIN_ROOT}/references/modelos.md` ("Fable 5.2 u Opus 5.6").

## Lo que no es negociable

- **Nunca escribes `docs/prd/**` ni `docs/sdd.md` a mano.** Son del usuario y
  `gate.py check` marca en rojo cualquier edicion de agente fuera de contrato.
  Tu archivo es `docs/borrador-$ARGUMENTS[0].md`, que no esta protegido.
- El bloque `<!-- harness-flow:features -->` no va en el borrador: lo mantiene
  `documentacion.py sync` al cerrar cada feature. Con ese bloque, `aprobar` se niega.
- Cada seccion lleva contenido real. Las guias `<!-- -->` de la plantilla se
  reemplazan o se borran; una seccion que solo tiene guia cuenta como vacia y
  `aprobar` se niega nombrandola.
- **Concisión técnica ASD-STE100 y diagramas Mermaid (Karpathy):** En el SDD,
  modela componentes e interacciones con diagramas Mermaid; prohíbete párrafos
  largos (> 3 líneas). En el PRD, redacta historias y criterios en frases de máximo 20
  palabras, en voz activa y sin rodeos (ver `references/comunicacion-ste100-y-prompts.md`).

## 1. Contexto antes de escribir

Para el PRD, la fuente es lo que cuente el usuario (estilo `/backlog` de `hola-ai`):
- **No inventes requisitos**: si algo no esta claro o ves un hueco, pregunta
  **una pregunta a la vez, con tu respuesta sugerida**.
- Si es un proyecto o modulo nuevo, pregunta **solo si aplica** alguna de las
  **4 decisiones caras de cambiar** (solo pregunta, no las disenes si no aplican):
  (1) multi-tenant o multi-organizacion, (2) modelo de permisos o roles,
  (3) operacion offline o sincronizacion, (4) multi-idioma o multi-moneda.

Para el SDD, cruza el arbol real en vez de suponerlo:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/contexto.py" estado
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/hub.py" impacto --microservicio <proyecto>/<servicio>
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/leccion.py" list
```

Para explorar la arquitectura existente del codigo antes de fijar decisiones `D-n`:
- **Simbolos y call-graph exacto**: usa `codebase-memory-mcp` (`get_architecture`, `search_graph`, `trace_path`, `check_index_coverage`).
- **Comunidades, hubs e impacto**: usa la CLI de graphify sobre el grafo del proyecto (`graphify god-nodes`, `graphify query "<pregunta>"`, `graphify affected "<nodo>"`, siempre con `--graph <ruta>`; la ruta la imprime `contexto.py estado` y, con varias raices, es el combinado). `graphify-mcp` es opcional: sirve solo si tu host lo tiene registrado apuntando a ese mismo grafo (sin argumentos abre `graphify-out/graph.json` de la carpeta actual, que en un multi-repo es solo la raiz) (`god_nodes`, `query_graph`, `get_community`, recurso `graphify://report`). Si `contexto.py estado` avisa que falta `harness/grafos.json` en un multi-repo, corre antes `contexto.py init-grafos` y `contexto.py refrescar`.

**La norma de los stacks del proyecto.** El comando del borrador (paso 2)
imprime los stacks de TODOS los repos del proyecto: para el SDD, con sus
restricciones de arquitectura, el texto completo de sus reglas y el indice de
sus skills; para el PRD, solo que stack hay en cada repo. El SDD no contradice
esas reglas: una decision que se aparte de ellas va como `D-n`, con su
alternativa descartada, y la aprueba el usuario. Para volver a verla:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/contexto.py" stacks
```

Si dice que ningun repo tiene stack normativo (proyecto nuevo), nombra los
stacks que harness-flow norma: si el SDD elige uno, su norma es la de ese stack.

El mismo comando imprime el bloque **`NORMAS DE INGENIERIA`** del documento: lo
que cada norma pide dejar escrito en el PRD (casos de abuso, volumen, objetivos
y no-objetivos) o en el SDD (persistencia y consistencia, fronteras de
confianza, estrategia de errores, versiones del stack contrastadas con Context7
o la documentacion oficial, patrones solo con eje real). El spec, el codigo y
el review heredan esas mismas normas. Para verlas sueltas:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/normas.py" --rol producto --doc $ARGUMENTS[0]
```

Ese bloque cierra con **`SKILLS DE LIBRO PARA ESTE PASO`**. Antes de redactar,
lee las dos del rol producto. `code-complete-prerrequisitos` (Code Complete,
capitulos 1 a 4) trae la checklist de lo que el PRD y el SDD deben dejar decidido
antes de construir. `pragmatic-programmer-requisitos-y-enfoque` (The Pragmatic
Programmer) trae como se descubren los requisitos con el usuario, las decisiones
reversibles y la bala trazadora. Si una decision `D-n` del SDD nombra un patron,
lee antes `design-patterns-cuando-entra-un-patron`. Si el SDD decide persistencia,
eventos o datos derivados (`## Datos e integraciones`), el bloque lista ademas las
skills de DDIA del rol producto, una por capitulo: empieza por
`ddia-01-confiable-escalable-mantenible` y lee la del capitulo de cada `D-n` de
datos (modelo, motor e indices, replicacion, particionado, red y relojes,
consenso, streams, datos derivados).

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/normas.py" --ref code-complete-prerrequisitos --completa && "$PY" "$H/normas.py" --ref pragmatic-programmer-requisitos-y-enfoque --completa
```

## 2. Borrador

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/producto.py" borrador --doc $ARGUMENTS[0]
```

Crea `docs/borrador-$ARGUMENTS[0].md` desde `${CLAUDE_PLUGIN_ROOT}/templates/$ARGUMENTS[0].md`, o
desde el cuerpo manual que ya tenga el destino (para cambiar un documento
existente sin perder lo que el usuario escribio). Si el borrador ya existe, no
lo toca. Rellenalo con las tools de archivo.

- PRD: sigue la anatomia de la plantilla, en orden. **Todo empieza con una
  historia** contada en palabras, con nombre y momento ("Marta cerro su compra
  un viernes a las 6 de la tarde. Nadie la llamo."), no con tecnicismos
  ("escuchar el cambio de estado"). Despues el resumen `Hoy:`/`Despues:`, los
  objetivos y no-objetivos con nombre (`- O1:`, `- NO1:`) para citarlos, el
  flujo dibujado dos veces, los datos (disparador, entidades, interruptor,
  candado) y el pseudo-codigo como acuerdo. **Nunca codigo final**: un bloque
  ` ```go ` o ` ```sql ` hace que `aprobar` se niegue; el codigo se escribe en
  el spec y en el repo. El tamano lo decide el cambio: un ajuste, una pagina;
  una funcionalidad, 3-8; un producto grande sigue siendo un solo PRD maestro.
  Cada candidata es una linea, no otro archivo.
- PRD: `## Features candidatas` lleva una linea por candidata con el formato
  exacto `- F-1: <nombre>: <resultado observable> (cumple O1; requiere: F-m)`.
  Es lo que despues entra al backlog. `--prd` solo acepta
  `docs/prd/PRD-master.md`. Corta cada `F-n` como **rebanada vertical** de
  comportamiento observable por el usuario (`F-1` = *walking skeleton* punta a
  punta sin mocks; usa *expand–contract* para refactors amplios), NUNCA por capa
  horizontal ni como historia del sistema/desarrollador. Declara dependencias
  con `requiere: F-m` para fijar la frontera ejecutable (`aprobar` valida que
  existan y no formen ciclos).
- SDD: pregunta las **4 decisiones caras de cambiar** de arriba (multi-tenant,
  permisos o roles, offline, multi-idioma o multi-moneda) solo si aplican.
  Ademas documenta en `## Decisiones` la persistencia/esquema, los contratos
  entre servicios/API y la concurrencia/idempotencia, y aplica YAGNI al resto
  (misma lista que `references/vertical-slice.md`). Cada decision con nombre (`- D1: ...`) y la alternativa
  descartada (`Descartada: cache, porque ...`). Sin una `D-n`, o con una `D-n`
  que no descarte nada, `aprobar` se niega, porque el spec de cada feature cita
  las que aplica. Si hay migraciones numeradas, di contra que rama se reserva el
  numero.

## 3. Ritual de aprobacion

Este paso es del USUARIO, no tuyo.

1. MUESTRA el borrador completo en el chat.
2. PREGUNTA explicitamente si lo aprueba.
3. Solo con un SI explicito:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/producto.py" aprobar --doc $ARGUMENTS[0] --yes
```

Copia el cuerpo a `docs/prd/PRD-master.md` o `docs/sdd.md` conservando el bloque
generado si ya existia, y sella `documentos.$ARGUMENTS[0]` en `harness/feature_list.json`.
Nunca lo corras por tu cuenta ni "para agilizar": el script se niega sin
`--yes`, y `--yes` significa que el usuario dijo que si, no que tu lo asumiste.

Si `aprobar` se niega porque hay features multi-repo registradas abiertas, no
las toques: su registro fijo los bytes de ese documento y nada lo reautoriza.
Diselo al usuario; se aprueba cuando cierren.

## 4. Despues de aprobar

- El PRD sellado lo acepta `gate.py check` aunque no este commiteado. Recuerdale
  al usuario que commitee `docs/prd/PRD-master.md`; tu no lo commiteas.
- Cada `F-n` del PRD entra al backlog con el comando que imprime `aprobar`:

  ```bash
  eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/add.py" --name "<nombre>" --prd docs/prd/PRD-master.md --candidata F-<n>
  ```

  `--candidata` valida que la `F-n` exista en el PRD, la guarda en la feature
  (el brief, `estado.py` y el bloque generado la muestran) y la deja en el spec.
  Su spec se escribe con `/harness-flow:spec <id>`.
- Cambiar el borrador despues de aprobarlo no cambia el destino: hay que volver
  a mostrarlo y re-aprobar. `estado.py` lo marca como "borrador cambiado despues".
- Si al re-aprobar `aprobar` lista "specs aprobados contra la version anterior",
  diselo al usuario: esos specs se revisan con `/harness-flow:spec <id>`
  (enmienda si un AC deja de valer; re-aprobacion si sigue valiendo).
