# Modelo y esfuerzo por rol

## OpenAI en Codex y Hermes

Esta politica se aplica cuando la tarea usa modelos OpenAI, incluido el provider
`openai-codex` de Hermes. El coordinador selecciona el effort de Producto y
Leader segun la tarea; no necesita confirmacion para elegir entre `medium` y
`high`. Una eleccion explicita del usuario tiene prioridad.

| Rol | Modelo | Effort |
| --- | --- | --- |
| Coordinador | `gpt-6.1-sol` | `xhigh` |
| 0 Producto: PRD/SDD | `gpt-6-astra` | Automatico: `medium` o `high` |
| 1 Leader: spec y AC | `gpt-6-astra` | Automatico: `medium` o `high` |
| 2 Implementer | `gpt-6-astra` o `gpt-6.1-sol` | Automatico: `medium` o `high` (`xhigh` ante riesgo critico) |
| 3 Revisor independiente | `gpt-6.1-sol` | `xhigh` (ronda 1) / `high` (seguimiento) |
| 4 Cierre rutinario | Gates Python y `gpt-6-luna` | `medium` o `low` |
| Estado, contexto y documentacion rutinaria | `gpt-6-luna` | `low` o `medium` |

### Seleccion automatica para Producto, Leader, Implementer y Revisor

Elige por el trabajo real de **cada rol**, a partir de la peticion, el brief,
el impacto y las lecciones ya disponibles. No hace falta una auditoria nueva
para seleccionar el nivel.

- **`medium`, por defecto:** para Producto, Leader e Implementer cuando los
  requisitos y patrones son conocidos, sin riesgos de arquitectura entre repos,
  concurrencia ni migraciones irreversibles. En Implementer, `medium` mantiene
  la agilidad del ciclo TDD sin quemar presupuesto excesivo de razonamiento.
- **`high` cuando haya un riesgo concreto que ese rol deba resolver:**
  - Arquitectura entre varios repos con cambios coordinados de contratos,
    compatibilidad o secuencia de despliegue.
  - Migraciones de datos con riesgo de perdida, irreversibilidad, backfill o
    restricciones de disponibilidad y rollback.
  - Concurrencia que exige decidir sobre consistencia, transacciones, locks,
    idempotencia, carreras o reintentos.
  - Requisitos contradictorios que exigen comparar alternativas y sus efectos.
  - En Revisor: para la **segunda ronda (seguimiento)** donde sólo se
    verifican los AC y los hallazgos bloqueantes o mayores ya subsanados.
- **`xhigh` reservado para:**
  - **Revisor en primera ronda:** auditoría inicial profunda y exhaustiva de
    todos los AC y de la integridad de los tests.
  - **Implementer ante riesgos críticos:** problemas complejos de consistencia
    distribuida, transacciones críticas o riesgo directo de pérdida de datos.
- **`low` o `medium` para tareas rutinarias:** Cierre rutinario, `estado.py`,
  contexto y sincronización de documentación. Los cálculos, conteos y validaciones
  los resuelven determinísticamente los scripts Python; no requieren reasoning
  extendido.

Mencionar varios repos, una migracion o concurrencia no basta: identifica la
decision y su riesgo. Un PRD conocido puede usar `medium` aunque el SDD necesite
`high`; vuelve a evaluar al iniciar Leader. La longitud del documento o un
error transitorio del entorno no justifican subir el effort.

Antes de ejecutar el rol, informa en una frase: `Producto: gpt-6-astra / medium
— alcance conocido` o `Leader: gpt-6-astra / high — contratos entre tres
servicios`. Si el alcance cambia y aparece un riesgo nuevo, reevalua y aplica el
nivel en la siguiente invocacion; evita alternarlo en cada mensaje. Al volver a
una tarea habitual, usa de nuevo `medium`. La seleccion automatica se limita a
`medium` y `high`; otro nivel requiere una eleccion explicita del usuario.

El effort no resuelve decisiones de producto: si falta saber que comportamiento
quiere el usuario, pregunta antes de fijar el acuerdo. Las aprobaciones de
PRD/SDD, spec y enmiendas siguen el ritual del flujo.

### Aplicar el nivel elegido

Un texto en el prompt no configura el esfuerzo de razonamiento. Fija modelo y
effort en la invocacion o configuracion efectiva del rol:

- **Codex:** en subagentes, pasa el modelo y effort elegidos mediante las opciones
  nativas del host. Un agente personalizado que fija `model_reasoning_effort`
  en su TOML puede prevalecer sobre el valor del spawn: usa una configuracion
  compatible con el nivel elegido. Con `codex exec`, un override por invocacion:

  ```bash
  codex exec -m gpt-6-astra -c 'model_reasoning_effort="medium"' \
    --sandbox workspace-write -C /ruta/proyecto - < /ruta/contexto-rol.md
  ```

  Para una tarea que requiere `high`, cambia ese valor a `high`. El contexto
  debe nombrar el rol, la skill, las rutas y el entregable.
- **Hermes:** usa el perfil del rol y `--reasoning medium` o `--reasoning high`
  para esa invocacion. Por ejemplo, con un perfil Producto ya configurado:

  ```bash
  hermes -p hf-producto chat --provider openai-codex -m gpt-6-astra \
    --reasoning medium --oneshot --query-file /ruta/contexto-rol.md
  ```

  En perfiles, la clave es `agent.reasoning_effort`. `delegate_task` utiliza la
  configuracion comun de delegacion y no permite elegir modelo/effort por tarea:
  para niveles distintos usa invocaciones o perfiles del rol, o tareas Kanban
  asignadas a perfiles con la configuracion adecuada.

El proceso del rol devuelve su borrador; la sesion coordinadora presenta el
documento y recoge la aprobacion. Conserva el briefing completo del revisor.
Si el host no puede aplicar el nivel seleccionado, informa el nivel solicitado
y el efectivo conocido; no declares un cambio de effort solo por escribirlo en
el prompt ni cambies los defaults globales de otras sesiones.

Fuentes: [esfuerzo de razonamiento](https://developers.openai.com/api/docs/guides/reasoning),
[agentes Codex](https://learn.chatgpt.com/docs/agent-configuration/subagents),
[delegacion Hermes](https://hermes-agent.nousresearch.com/docs/user-guide/features/delegation/).

## Claude 5

Con modelos Claude, cada rol corre en la familia 5: Opus 5.6, Sonnet 5.6,
Haiku 5.5 y, solo si el usuario lo elige, Fable 5.2. Producto, Leader, Cierre
y Estado van fijos en `xhigh`; el implementer y el revisor reciben el nivel que
elige la sesion coordinadora para cada tarea (ver "Seleccion automatica" mas
abajo). En Producto y Leader el usuario elige entre Opus 5.6 y Fable 5.2 (ver
"Fable 5.2 u Opus 5.6"); los demas roles no usan Fable. Los IDs van completos
(`claude-opus-5-6`), nunca como alias: `opus` cambia de version cuando sale la
siguiente, `best` y `default` pueden resolver a Fable, y fuera de la API de
Anthropic `haiku` es Haiku 4.5, que no acepta esfuerzo.

| Rol | Modelo | Donde se fija en Claude Code | Por que |
| --- | --- | --- | --- |
| 0 Producto | `claude-opus-5-6` o `claude-fable-5-2`, a eleccion del usuario | la sesion (`commands/producto.md` va en `inherit`) | Decide la arquitectura; pocos tokens, mucho peso aguas abajo |
| 1 Leader | `claude-opus-5-6` o `claude-fable-5-2`, a eleccion del usuario | la sesion (`commands/spec.md` va en `inherit`) | Un AC mal planteado cuesta dos rondas de review o una enmienda |
| 2 Implementer, pair (por defecto) | el de la sesion: `claude-opus-5-6` | la sesion | Decision del usuario: el pair corre en Opus, que es la sesion que implementa |
| 2 Implementer, delegado (`--delegado --yes`) | `claude-sonnet-5-6` | `agents/implementer.md` | Concentra el volumen de tokens a la mitad de precio, y no es el modelo que lo revisa |
| 3 Revisor | `claude-opus-5-6` | `agents/revisor.md` | Al menos tan capaz como quien implemento |
| 4 Cierre | `claude-opus-5-6` | `commands/cierre.md` | Merge irreversible y lectura de rojos; pocos tokens, no se ahorra ahi |
| Estado | `claude-haiku-5-5` | `commands/estado.md` | Lee y cuenta al arrancar, con el contexto aun corto |

Todos aceptan `low` a `max`. En Revisor y Cierre va `xhigh` como red de
seguridad en sus frontmatters; en `estado.md` se fija `medium` sobre Haiku 5.5
para dar un arranque instantáneo sin esperas de reasoning innecesarias. Producto
y Leader no fijan esfuerzo: depende del modelo elegido.

### Fable 5.2 u Opus 5.6 (Producto y Leader)

El usuario elige el modelo de estos dos roles en un formulario, una vez por
feature (por documento, `prd` o `sdd`, en el rol producto, que corre antes de
que existan features). La eleccion queda en el backlog y los turnos siguientes
del rol la reutilizan. El usuario ya dio su regla permanente: Producto y Leader
en `claude-fable-5-2`. Registrala con `elegir --modelo fable` y anuncialo; el
formulario de modelo solo vuelve si el pide otro para esa feature:

```bash
$PY "$H/modelo.py" ver    --feature <id>        # exit 3 si aun no se eligio
$PY "$H/modelo.py" elegir --feature <id> --modelo fable|opus
$PY "$H/modelo.py" ver    --doc prd|sdd
```

| Modelo | ID | Esfuerzo | Precio por millon de tokens (entrada / salida) |
| --- | --- | --- | --- |
| Fable 5.2 | `claude-fable-5-2` | `high`; `xhigh` solo ante un riesgo concreto | $8 / $40 |
| Opus 5.6 | `claude-opus-5-6` | `xhigh` | $4 / $20 |

Fable se empieza en `high` porque por encima la mejora es desigual y cuesta
mas; Opus 5.6 trae `medium` por defecto, y estos roles deciden mucho con pocos
tokens. Los precios son los de la API al 2026-12-22.

Opus 5.6 y Sonnet 5.6 (publicados el 2026-12-21) reemplazaron a Opus 5.5 y
Sonnet 5.5 por decision del usuario el 2026-12-22. Cuestan lo mismo. Dos
diferencias que importan aqui: Sonnet 5.6 tambien trae `medium` por defecto
(Sonnet 5.5 traia `high`), asi que el `xhigh` del frontmatter y el `effort` de la
invocacion pesan mas que antes; y Opus 5.6 exige retencion de datos de 30 dias:
con una API key de una organizacion en cero retencion responde 400.

Por que hay que preguntar y no basta el frontmatter:

- El `model` de un comando es fijo. Con un Opus escrito ahi, invocar
  `/harness-flow:spec` pasaba el turno a Opus aunque la sesion estuviera en
  Fable. Por eso `producto.md` y `spec.md` van en `model: inherit`, sin `effort`.
- Si lo elegido no coincide con la sesion, el rol lo aplica solo: invoca
  `/harness-flow:usar-opus` o `/harness-flow:usar-fable`, dos comandos que
  solo fijan modelo y esfuerzo en su frontmatter. Eso vale para el resto del
  turno; el usuario no escribe `/model` ni `/effort`. Al siguiente mensaje del
  usuario la sesion vuelve a su modelo: si el rol sigue redactando, vuelve a
  invocarlo; para sellar con el gate no hace falta. Es lo mismo que hacia el
  `model` fijo de antes, que tambien valia solo para el turno de la invocacion.
- Cambiar de modelo a mitad de sesion relee el contexto sin cache (la cache es
  por modelo). Con la sesion ya en el modelo elegido no se invoca nada.
- Si el comando no se aplica, el rol se DETIENE y pide `/model`. No sigue en
  otro modelo sin decirlo.
- El modelo de la sesion lo sabe el propio agente por su system prompt; el
  esfuerzo lo lee `modelo.py` de `CLAUDE_EFFORT`. Si esa variable no esta, el
  script lo dice en vez de afirmar que coincide.
- Sin usuario a quien preguntar (`claude -p`): ahi invocar el comando NO
  cambia el modelo. Quien lanza la sesion lo fija con `--model` y `--effort`;
  el rol sigue con el de la sesion y avisa si no es el elegido.

Comprobado el 2026-11-10 con Claude Code 2.1.321. En una sesion interactiva en
Fable 5.2, invocar con la tool `Skill` un comando con `model: claude-opus-5-5`
paso el resto del turno a Opus 5.5 y el turno siguiente volvio a Fable. En
`claude -p`, la misma invocacion dejo todos los mensajes en `claude-fable-5-2`
(`modelUsage` y el `model` de cada mensaje del stream).

Los dos comandos se probaron en la misma fecha en una sesion interactiva en
Fable 5.2 con esfuerzo `high`: `/harness-flow:usar-opus` paso el resto del turno
a `claude-opus-5-5` con el esfuerzo subido, y `/harness-flow:usar-fable`,
invocado a continuacion, lo devolvio a `claude-fable-5-2` con `high`. Un comando
agregado al plugin no existe en una sesion ya abierta hasta `/reload-plugins`.

Cierre y Revisor siguen en Opus 5.6, y el Implementer delegado en Sonnet 5.6: fue la
decision del usuario al agregar Fable, y Revisor y Cierre conservan `xhigh`. En pair
(el modo por defecto) implementa la sesion, en Opus 5.6: lo decidio el usuario el
2026-11-15. Sonnet entra solo cuando el usuario delega (`--delegado --yes`).

### Seleccion automatica: implementer y revisor

La sesion coordinadora elige el effort antes de cada invocacion, sin pedir
confirmacion, dentro de esta banda. Una eleccion explicita del usuario tiene
prioridad.

| Rol | Nivel | Cuando |
| --- | --- | --- |
| Implementer | `high` | Por defecto: spec claro, patrones conocidos, sin los riesgos de abajo |
| Implementer | `xhigh` | Hay un riesgo concreto que el codigo tiene que resolver |
| Revisor | `xhigh` | Primera ronda: review completo de todos los AC |
| Revisor | `high` | Ronda de seguimiento: el briefing ya trae un sello `changes_requested` o `blocked`, y solo se verifica lo bloqueante o mayor y los AC |

Riesgos que suben al implementer a `xhigh`:

- contratos coordinados entre varios repos, con compatibilidad o secuencia de
  despliegue;
- migracion de datos con riesgo de perdida, irreversibilidad, backfill o
  rollback;
- concurrencia: consistencia, transacciones, locks, idempotencia, carreras o
  reintentos;
- una leccion aplicable del brief que documenta una falla previa en esa misma
  clase de trabajo.

Que el spec mencione varios repos, una migracion o concurrencia no basta:
identifica la decision y su riesgo. El numero de AC, la longitud del spec o un
error transitorio del entorno no justifican subir. `low`, `medium` y `max`
quedan fuera de la seleccion automatica: solo con una eleccion explicita del
usuario. El revisor nunca baja de `high`: es el gate.

Antes de lanzar, informa en una frase: `Implementer: claude-sonnet-5-6 / high —
un repo, AC con comando` o `Revisor: claude-opus-5-6 / high — ronda de
seguimiento`.

**Como se aplica.** Un texto en el prompt no cambia el esfuerzo; el nivel va en
la invocacion:

- **Claude Code:** tool `Agent` con `effort: "<nivel>"`, sin `model`.
- **Hermes:** `claude -p --agent harness-flow:<rol> --effort <nivel>`.

En los dos casos el nivel de la invocacion le gana al `effort` del frontmatter.
El frontmatter queda en `xhigh`, el tope de la banda, como red: una invocacion
que olvida pasar el nivel gasta de mas, pero no revisa ni implementa por debajo
de lo debido.

Producto, Leader y Cierre no entran en la seleccion automatica: corren en la
sesion principal, cuyo esfuerzo el modelo no puede cambiar, y gastan pocos
tokens para lo mucho que deciden. En Producto y Leader el esfuerzo lo fija el
modelo que eligio el usuario (seccion anterior).

Comprobado el 2026-10-07 con Claude Code 2.1.293, leyendo el `effort` que
registra la transcripcion: el revisor (frontmatter `xhigh`) lanzado con la tool
`Agent` y `effort: "low"` corrio en `low` sobre `claude-opus-5-5`, y
`claude -p --agent harness-flow:revisor --effort low` y `--effort max`
corrieron en `low` y `max`.

## Claude Code

- **Subagentes** (`agents/*.md`): `model` y `effort` valen para toda la vida
  del subagente. Precedencia: el `model` y el `effort` que se pasan a la tool
  `Agent` le ganan al frontmatter. Los comandos pasan `effort` (seleccion
  automatica) y nunca `model`. No definas `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1`:
  invierte esa precedencia para el modelo.
- **Comandos** (`commands/*.md`): su `model` vale **solo para ese turno**; el
  siguiente vuelve al modelo de la sesion. Por eso el implementer es un
  subagente y no un comando: implementar dura muchos turnos. El `effort` de un
  comando de plugin no esta en la tabla del manifiesto; el del subagente si.
- **Sesion**: fijala en el modelo con el que trabajas Producto y Leader, para
  que esos roles no tengan que detenerse a pedir `/model`: Fable 5.2 con `high`
  u Opus 5.6 con `xhigh`. Ejemplo con Opus, en `~/.claude/settings.json`:

  ```json
  { "model": "claude-opus-5-6", "effortLevel": "xhigh" }
  ```

  Cada cambio de modelo en la sesion principal relee el contexto sin cache
  (la cache es por modelo). Con la sesion ya en Opus, los comandos de Opus no
  cambian nada; el de estado corre al arrancar, con poco contexto.

Comprobado el 2026-10-07 con Claude Code 2.1.293: `claude -p --agent
harness-flow:implementer` corre en `claude-sonnet-5-5`, `--agent
harness-flow:revisor` en `claude-opus-5-5`, y `claude -p "/harness-flow:estado"`
reporta solo `claude-haiku-5-5` en `modelUsage`. El esfuerzo no aparece en la
salida JSON.

## Hermes con Claude 5

Hermes no lee `model` ni `effort` de una skill, y `delegate_task` no acepta
modelo por llamada: los hijos heredan el de la sesion, o el `delegation.model`
global. Por eso los roles se reparten asi:

| Rol | Como corre en Hermes | Credencial |
| --- | --- | --- |
| Producto, Leader | Sesion de Hermes en `claude-opus-5-6` o `claude-fable-5-2`, a eleccion del usuario (`modelo.py`) | API key de Console |
| Cierre, Estado | Sesion de Hermes en `claude-opus-5-6` | API key de Console |
| Implementer en pair (por defecto) | La sesion de Hermes en `claude-opus-5-6`: implementa la sesion, no Sonnet | API key de Console |
| Implementer delegado (`--delegado --yes`) | `claude -p --agent harness-flow:implementer --effort <nivel>` (Sonnet 5.6) | Login propio de Claude Code |
| Revisor | `claude -p --agent harness-flow:revisor --effort <nivel>` | Login propio de Claude Code |

### Sesion

Lanza Hermes con el modelo solo para esta invocacion; el default global no
cambia:

```bash
hermes -m claude-opus-5-6 --provider anthropic --reasoning xhigh
hermes -m claude-fable-5-2 --provider anthropic --reasoning high    # si el usuario eligio Fable
```

En Hermes la pregunta de Fable u Opus se hace con el formulario del host, se
guarda igual con `modelo.py elegir`, y cambiar de modelo es relanzar la sesion
con el `-m` que corresponde.

Hermes manda `thinking: adaptive` y `output_config.effort: xhigh`
(`agent/anthropic_adapter.py`, `_thinking_kwargs`). Leido el 2026-12-22 con
`claude-opus-5-6`: con `--reasoning xhigh` arma bien el pedido, pero no lo tiene
en su lista de modelos con thinking obligatorio, asi que apagar el razonamiento
mandaria `disabled` y la API responde 400. No lo apagues.

**Haiku no sirve en Hermes**: `_thinking_kwargs` devuelve `{}` para todo modelo
cuyo nombre contiene `haiku`, asi que Haiku 5.5 corre en `medium` sin aviso.
Estado va en la sesion de Opus. Verificado en el codigo el 2026-10-07.

### Credencial: API key, nunca el OAuth prestado

El provider `anthropic` busca, en orden: `ANTHROPIC_TOKEN` o
`CLAUDE_CODE_OAUTH_TOKEN`, `ANTHROPIC_API_KEY`, sus propios OAuth, y por ultimo
**el login de Claude Code del Keychain** (`agent/anthropic_credentials.py`).
Ese ultimo paso es usar credenciales de una suscripcion Free/Pro/Max desde un
producto de terceros, y los terminos de Anthropic lo prohiben
(https://code.claude.com/docs/en/legal-and-compliance, "Authentication and
credential use").

1. Pon tu API key de Console como `ANTHROPIC_API_KEY` en `~/.hermes/.env`.
   No definas `ANTHROPIC_TOKEN` ni `CLAUDE_CODE_OAUTH_TOKEN`: le ganan a la key.
2. En `~/.hermes/config.yaml`, `auth.adopt_external_logins: false`. Eso tambien
   deja de tomar el login de Codex CLI: antes, comprueba que tu login de
   `openai-codex` sea propio de Hermes y no prestado.

### Implementer y revisor con `claude -p`

Hermes ejecuta el binario oficial de Claude Code, que entra con tu propio login.
Eso lo permiten los mismos terminos, y la terminal de Hermes no le pasa sus
credenciales de proveedor (`tools/env_passthrough.py`). Los topes de Pro y Max
suponen "ordinary, individual usage": no lo lances en cron ni en lotes
paralelos.

Corre los dos desde la RAIZ del proyecto y da acceso al worktree con
`--add-dir`. En `-p` no hay quien apruebe permisos: lo que no permitas se
deniega. `--allowedTools "Bash"` deja correr cualquier comando; acotalo si
prefieres. El `--effort` sale de la seleccion automatica de arriba; anuncialo antes
de lanzar.

```bash
# Implementer: el brief entra por stdin.
"$PY" "$H/contexto.py" brief --feature <id> | claude -p \
  --agent harness-flow:implementer --effort <high|xhigh> --add-dir <worktree> \
  --permission-mode acceptEdits --allowedTools "Bash" \
  "Implementa la feature #<id>. Spec: docs/spec-feature-<id>-<slug>.md. Worktree: <worktree>."

# Revisor: el briefing entero entra por stdin.
"$PY" "$H/revision.py" --feature <id> --briefing | claude -p \
  --agent harness-flow:revisor --effort <xhigh|high> --add-dir <worktree> \
  --permission-mode acceptEdits --allowedTools "Bash" \
  "Revisa la feature #<id> y escribe docs/review-<id>.md."
```

Implementar puede durar mucho mas que el timeout de la terminal: correlo en
segundo plano como indica la skill `claude-code` de Hermes. Al volver, la sesion
de Hermes hace lo mismo que en Claude Code: contrasta `docs/impl-<id>.md` contra
el worktree, lee `docs/review-<id>.md` y sella con `gate.py revision`.

### Sin Claude Code o sin cupo: implementer y revisor por `delegate_task`

El hijo de `delegate_task` corre en `delegation.model` si esta fijado y, si no,
en el modelo de la sesion. No hay seleccion por tarea ni de effort.

1. **Antes de ofrecer un modelo en el formulario, mira cual saldria de verdad**:
   `hermes config get delegation.model` (vacio = hereda) y el modelo de la
   sesion. Una opcion que nombra un modelo que el hijo no va a usar obliga a
   preguntar dos veces.
2. **El modelo del hijo sale del rol, no de una pregunta por lanzamiento.**
   Regla permanente del usuario: implementer delegado `claude-sonnet-5-6`,
   revisor `claude-opus-5-6`. No ofrezcas en un formulario el modelo del
   implementer para el revisor ni "heredar el de la sesion": ya esta decidido.
   Lo que sigue siendo decision suya es poner el pin la primera vez (es global:
   cambia los subagentes de todas sus sesiones de Hermes y su costo). Con su SI:
   `hermes config set delegation.model <modelo-del-rol>` antes de CADA despacho.
   Vale desde la siguiente llamada, sin reiniciar la sesion.
3. **Comprueba el modelo efectivo** con `delegate_task(action='list')` justo
   despues de lanzar: trae el `model` de cada hijo. Anuncialo con ese dato, no
   con el que pediste.
4. **El pin queda puesto y se cambia por rol**: el hijo siguiente lo hereda tal
   cual. Antes del revisor pasalo a `claude-opus-5-6`; antes de otra tanda del
   implementer devuelvelo a `claude-sonnet-5-6`; repite el paso 3 cada vez.
   Pregunta una sola vez cuando se quita (`hermes config unset
   delegation.model`) y dilo en cada informe mientras siga fijado.

**Que lleva el `context` del implementer delegado.** Guarda el brief en un
archivo (`contexto.py brief --feature <id> > <scratch>/brief-<id>.md`) y pasa su
ruta: el hijo lee archivos, y pegar decenas de KB no aporta. Ademas:

- spec sellado, worktree y rama exactos, y lo ya creado (enlaces de
  dependencias: que no instale nada);
- donde escribe la evidencia (`docs/impl-<id>.md` de la RAIZ) y que NO hace:
  `gate.py`, `worktree.py`, commits en `docs/` o en la raiz, push, merge;
- que corra los `Comando:` del spec extraidos con un script, no reescritos, y
  que todo este commiteado antes (comparan contra la base con `merge-base`);
- las restricciones de la maquina que apliquen (una sola suite pesada a la
  vez, salida de comandos largos a archivos);
- la regla de pruebas existentes, escrita como orden: cuales deja cambiar el
  spec y en que (solo la ruta, solo el campo nuevo del cuerpo), y que cualquier
  OTRA que quede en rojo o pida un cambio no se toca ni se commitea. El hijo
  termina lo demas, guarda ese cambio como parche en el scratch
  (`git diff -- <archivos> > <scratch>/vecinas-<id>-<repo>.patch`), revierte el
  arbol, mide el AC con y sin el parche y lo devuelve como pregunta con el log
  del rojo. La parada llega asi con el arreglo listo y sin un commit que el
  spec no autoriza; sin esta orden el hijo adapta las pruebas por su cuenta y
  te enteras leyendo el diff;
- `output_schema` con `estado` (`terminado | parada | bloqueado`), commits,
  exit por AC, preguntas, hallazgos fuera de alcance, pruebas existentes
  tocadas y las decisiones de diseno que tomo y el spec no fijaba. El hijo no
  siempre reconoce esas decisiones como parada: pedirlas por nombre las saca a
  la luz. Van al usuario en el informe y al revisor en su `context`, como
  decisiones a auditar y no como hechos. Lee tambien sus hallazgos buscando
  una promesa del spec que ningun AC mide ("el contrato lo admite, pero ningun
  caso lo pide"): es un hueco del spec y va al usuario en el formulario, con
  la enmienda como primera opcion.

**Feature con backend y front: una tanda por stack, en serie.** Un solo hijo
con los dos stacks agota su presupuesto de turnos, y dos hijos a la vez corren
suites de integracion y de navegador juntas, que en una maquina con poca
memoria dan rojos de infraestructura. Lanza primero el backend, con la orden de
NO tocar el front y de dejar en la evidencia una seccion "Contrato que deja el
backend" (rutas, campos, codigos de rechazo, lo que el spec no fijaba). La
tanda del front recibe la ruta de esa seccion como su contrato y la orden de no
tocar el backend. Los worktrees de todos los repos se crean ANTES de la primera
tanda, desde la base ya actualizada. Pide en las dos que, si no alcanzan a
terminar, lleguen al ultimo verde, commiteen y devuelvan `estado: parcial` con
el siguiente paso exacto. Una enmienda escrita ENTRE tandas no afirma nada
sobre la tanda que falta: "de las pruebas existentes cambian solo estas" se
acota al stack ya implementado ("en el backend cambian solo estas"). Dicho para
toda la feature, la tanda siguiente lo vuelve falso y obliga a otra enmienda.
Mejor que acotar: antes de pedir el SI, busca en el worktree del stack que
falta las pruebas que nombran lo que esa tanda va a mover (rutas, entradas de
menu, el cuerpo de un pedido que gana un campo) y sumalas a la MISMA enmienda,
diciendo que esa parte es una prevision medida por busqueda y no un diff. Una
enmienda que cubre los dos stacks se sella una vez.

**Una parada vuelve como resultado, no como pregunta.** El hijo no puede usar
el formulario: devuelve `estado: parada` y termina. La sesion la responde
(midiendo, desde el spec, o llevandola al usuario en un formulario) y lanza
OTRA tarea que retoma. Esa tarea dice: que commits ya existen y no se rehacen,
que quedo sin commitear en el worktree, la respuesta a la parada con sus logs y
lineas, y lo que falta. Antes de relanzar, mira `git log <base>..HEAD` y
`git status` del worktree: el informe del hijo es un autoinforme. Mira ademas
que pruebas EXISTENTES cambio (`git diff --stat <base>..HEAD` y el diff de cada
archivo de prueba que ya existia): un hijo que para por dos pruebas vecinas
puede haber adaptado otras sin nombrarlas, porque las vio como consecuencia de
una decision del spec. Si el spec decia que no cambiaban, la enmienda las
nombra todas, no solo las dos de la parada. Pide en el `output_schema` un campo
con las pruebas existentes tocadas y por que.

Si `gate.py verify` va a correr enseguida las suites pesadas de un AC, pidele al
hijo solo las partes baratas de ese AC y que lo diga en la evidencia ("suites:
las mide verify"). Correrlas dos veces seguidas no agrega evidencia y en una
maquina cargada produce rojos de infraestructura.

## Gemini 4 (Carbon / Neon / Hydrogen) en AGY, Gemini CLI y Hermes

Cuando la tarea corre sobre Gemini 4 en AGY / Antigravity, Gemini CLI o Hermes, el modelo y el effort se asignan por rol segun los modelos reales de `agy models` (consulta programática: `$PY "$H/modelo.py" gemini --rol <rol>` o `--todos`; guía completa del host en [`references/gemini.md`](gemini.md)):
- **Producto (Rol 0) y Leader (Rol 1):** `Gemini 4 Carbon (High)` (`gemini-4-carbon-high`), effort `high`.
- **Interrogador (`interrogar.py`) y Aprobador aislado (`autonomia.py`):** `Gemini 4 Neon (XHigh)` (`gemini-4-neon-xhigh`), effort `xhigh` (auditoría adversarial con modelo distinto al autor del spec).
- **Implementer (Rol 2):** `Gemini 4 Neon (High)` (`gemini-4-neon-high`), effort `high`.
- **Revisor independiente (Rol 3):** `Gemini 4 Neon (XHigh)` en ronda 1 (`gemini-4-neon-xhigh`) y `Gemini 4 Neon (High)` en seguimiento (`gemini-4-neon-high`).
- **Cierre (Rol 4):** `Gemini 4 Hydrogen (Medium)` (`gemini-4-hydrogen-medium`).
- **Estado y rutinas:** `Gemini 4 Hydrogen (Low)` (`gemini-4-hydrogen-low`).

| Rol | Modelo | Effort | Como corre en AGY | Como corre en Gemini CLI | Como corre en Hermes |
| --- | --- | --- | --- | --- | --- |
| 0 Producto: PRD/SDD | `Gemini 4 Carbon (High)` (`gemini-4-carbon-high`) | `high` | Sesion principal (`Gemini 4 Carbon (High)`) o `agy -p --model gemini-4-carbon-high --effort high` | `gemini -m gemini-4-carbon` | Sesion o `--provider gemini -m gemini-4-carbon --reasoning high` |
| 1 Leader: spec y AC | `Gemini 4 Carbon (High)` (`gemini-4-carbon-high`) | `high` | Sesion principal (`Gemini 4 Carbon (High)`) | `gemini -m gemini-4-carbon` | Sesion o `--provider gemini -m gemini-4-carbon --reasoning high` |
| Interrogador / Aprobador aislado | `Gemini 4 Neon (XHigh)` (`gemini-4-neon-xhigh`) | `xhigh` | `invoke_subagent` (`TypeName: "self"`, `Model: "inherit"`, `Workspace: "inherit"`) desde Neon XHigh, o `agy -p --model gemini-4-neon-xhigh --effort xhigh --mode accept-edits` | `gemini -m gemini-4-neon -p ...` (instancia nueva sin historial) | `delegate_task` (`gemini-4-neon`) con el briefing en `context` |
| 2 Implementer | `Gemini 4 Neon (High)` (`gemini-4-neon-high`) | `high` | Sesion principal (pair, `Gemini 4 Neon (High)`) o delegado con `invoke_subagent` (`self`, `inherit`) / `agy -p --model gemini-4-neon-high --effort high --add-dir <wt>` | `gemini -m gemini-4-neon` | Sesion (`gemini-4-neon`) o `delegate_task` |
| 3 Revisor independiente | `Gemini 4 Neon` (`gemini-4-neon-xhigh` / `high`) | `xhigh` (r1) / `high` (r2) | `invoke_subagent` (`TypeName: "self"`, `Model: "inherit"`, `Workspace: "inherit"`) desde Neon, o `agy -p --model gemini-4-neon-xhigh --effort xhigh --add-dir <wt>` | `gemini -m gemini-4-neon -p ...` (instancia nueva sin historial) | `delegate_task` (`gemini-4-neon`) con el briefing en `context` |
| 4 Cierre | `Gemini 4 Hydrogen (Medium)` (`gemini-4-hydrogen-medium`) | `medium` | Gates Python + sesion principal (`Gemini 4 Hydrogen (Medium)`) | Gates Python + `gemini -m gemini-4-hydrogen` | Gates Python + sesion (`gemini-4-hydrogen`) |
| Estado y rutinas | `Gemini 4 Hydrogen (Low)` (`gemini-4-hydrogen-low`) | `low` | Gates Python + sesion principal (`Gemini 4 Hydrogen (Low)`) | Gates Python + `gemini -m gemini-4-hydrogen` | Gates Python + sesion (`gemini-4-hydrogen`) |

### En AGY / Antigravity (`agy`)

- **Instalacion global**: AGY descubre `.agents/skills/` solo dentro del arbol
  del proyecto (subiendo hasta `.git`). Para que `harness-flow` este disponible
  en cualquier workspace de la maquina, enlazala en `~/.gemini/config/skills/harness-flow`
  (y opcionalmente como plugin nativo en `~/.gemini/config/plugins/harness-flow` para activar `hooks.json`).
- **Modelo y effort por rol**: se seleccionan en la sesion, en `~/.gemini/antigravity-cli/settings.json` o por invocacion con `agy -p --model <id> --effort <nivel>`:
  - **Producto y Leader:** `"model": "Gemini 4 Carbon (High)"` (`gemini-4-carbon-high`).
  - **Implementer:** `"model": "Gemini 4 Neon (High)"` (`gemini-4-neon-high`).
  - **Revisor:** `"model": "Gemini 4 Neon (XHigh)"` en ronda 1 (`gemini-4-neon-xhigh`) y `"Gemini 4 Neon (High)"` en seguimiento (`gemini-4-neon-high`).
  - **Cierre:** `"model": "Gemini 4 Hydrogen (Medium)"` (`gemini-4-hydrogen-medium`); **Estado:** `"Gemini 4 Hydrogen (Low)"` (`gemini-4-hydrogen-low`).
  `invoke_subagent` solo admite `Model: "inherit" | "pro" | "flash" | "flash_lite"` y **no** tiene parametro `effort` por llamada:
  la regla de AGY exige pasar `Model: "inherit"` salvo pedido explicito del
  usuario, por lo que implementer (`--delegado`) y revisor heredan el modelo y effort de la sesion. Si necesitas otro modelo sin cambiar tu sesion, usa `agy -p --model <id> --effort <nivel>` (NO inicies `swarm` sin `/swarm` explicito del usuario).
- **Revisor aislado**: guarda briefings grandes (>40 KB) en `<artifactDir>/scratch/briefing-<id>.md` y lanza `invoke_subagent` con `TypeName: "self"`, `Model: "inherit"` y `Workspace: "inherit"` (o `agy -p --model gemini-4-neon-xhigh --effort xhigh --add-dir <worktree>`). Indica leer el briefing completo y seguir el cuerpo de `<skill>/agents/revisor.md` ignorando su frontmatter.
  **No uses `TypeName: "research"`** (es solo lectura: no puede correr comandos de AC ni escribir `docs/review-<id>.md`).
  Alternativa: registrar un subagente para la conversacion con
  `define_subagent(Name="revisor", EnableWriteTools=True, EnableMCPTools=True, ...)`
  usando el cuerpo de `agents/revisor.md` y lanzarlo con `invoke_subagent` (sin
  `EnableMCPTools=True` pierde `codebase-memory-mcp`, `graphify-mcp` y `context7`).
- **MCP de grafos en AGY (`codebase-memory-mcp` + `graphify-mcp`)**: registra ambos
  servidores en `~/.gemini/config/mcp_config.json` (`codebase-memory-mcp` para simbolos,
  `trace_path`, `get_code_snippet` y `check_index_coverage`; `graphify-mcp` para
  `query_graph`, `get_neighbors`, `god_nodes` y `shortest_path`). Cuando un subagente
  no herede herramientas MCP (o si el daemon cbm tiene el enlace cortado), ejecuta las
  consultas y `check_index_coverage` en la sesion padre y pasa ese paquete de evidencia
  en el `Prompt` del subagente, o usa la CLI con `< /dev/null` y `graphify --graph <ruta>`.
- **Implementer (pair por defecto vs `--delegado`)**: el modo por defecto es `pair`
  en la sesion principal (ciclo tras ciclo sin pausar; `ask_question` solo ante
  decisiones reales). Si se pide `--delegado`, confirma que la sesion esta en
  `Gemini 4 Neon (High)` y lanza `invoke_subagent` (`TypeName: "self"`,
  `Model: "inherit"`, `Workspace: "inherit"`) o `agy -p --model gemini-4-neon-high --effort high --add-dir <worktree>`,
  pasando el brief completo de `contexto.py brief --feature <id>` (en `scratch/` si supera 40 KB) y seguir el cuerpo de
  `<skill>/agents/implementer.md` ignorando su frontmatter.
- **Shell**: cada `run_command` (salvo terminal persistente) abre un subproceso
  nuevo; pega siempre el `eval` de `entorno.py --shell` en la misma llamada.

### En Gemini CLI (`gemini`)

- Pasa el modelo por rol con `-m`: `gemini -m gemini-4-carbon` (Producto/Leader),
  `gemini -m gemini-4-neon` (Implementer/Revisor) y `gemini -m gemini-4-hydrogen`
  (Cierre/Estado).
- Gemini CLI no tiene `invoke_subagent` ni `ask_question`: para el Rol 3 (Revisor)
  lanza una sesion nueva sin historial (`gemini -m gemini-4-neon -p ...`) desde la
  raiz del proyecto, y en Modo Pair usa formularios estructurados en Markdown.
- Detalle de `GEMINI.md`, `gemini_sesion.py`, hooks y Context7: [`references/gemini.md`](gemini.md).

### En Hermes con Gemini 4 (Carbon / Neon / Hydrogen)

- Lanza Hermes con `--provider gemini -m <gemini-4-carbon|gemini-4-neon|gemini-4-hydrogen> --reasoning high`
  segun el rol (requiere `GEMINI_API_KEY` o `GOOGLE_API_KEY` en `~/.hermes/.env`).
- **Limite actual de effort en Hermes**: en `agent/transports/chat_completions.py`
  (`_build_gemini_thinking_config`), Hermes solo traduce `reasoning.effort` a
  `thinkingLevel` cuando el ID empieza por `gemini-3` (y `thinkingBudget` para
  `gemini-2.5-`). Con `gemini-4-*` devuelve solo `{"includeThoughts": True}` sin
  `thinkingLevel` explicito. Informa el nivel solicitado y este comportamiento
  efectivo si corres `gemini-4-*` desde Hermes. Verificado en el codigo el
  2026-10-16.

## Modo Pair automático (`--pair`: la sesión implementa y avanza sola)

El Rol 2 (Implementer) corre en **modo Pair automático por defecto, en toda feature**
(ver `references/vertical-slice.md`): no depende de que se detecte un stack ni del host.
`gate.py approve-spec` lo registra al sellar el spec por primera vez y `gate.py close`
exige la lista de tests sellada. Solo se delega si el usuario lo pide (`--delegado`) o si
la sesión no tiene usuario. La implementación corre en la **sesión principal**
en vez de un subagente batch sin visibilidad: el usuario ve cada ciclo
(`1 test -> Red -> codigo minimo -> Green`) y la sesión le pregunta solo en las
paradas que lo piden. Para mantener baja latencia entre ciclos sin perder rigor:

| Proveedor / Host | Modelo en `--pair` | Effort recomendado en `--pair` | Mecanismo de Preguntas de Formulario |
| --- | --- | --- | --- |
| **OpenAI (Codex / Hermes)** | `gpt-6-astra` o `gpt-6.1-sol` en la sesion | `medium` por defecto; `high` si el paso resuelve concurrencia o migracion | Formulario estructurado Markdown (`[A]`, `[B]`, `[C]`) con opción recomendada |
| **Claude 5 (Claude Code / Hermes)** | Sesion en `claude-opus-5-6` (decision del usuario; Sonnet solo al delegar) | `high` (o `medium` si se prioriza velocidad; `xhigh` ante riesgo concreto) | Preguntas interactivas estructuradas con opciones claras |
| **Gemini 4 (AGY / Gemini CLI / Hermes)** | `Gemini 4 Neon (High)` en AGY (`gemini-4-neon-high`; `gemini-4-neon` en CLI y Hermes) | `high` (`Gemini 4 Neon (High)`) | `ask_question` en AGY; formulario Markdown en Gemini CLI; `clarify` en Hermes |
| **Grok** | Modelo activo de la sesion | El de la sesion: `spawn_subagent` no acepta effort. Espera del revisor en [grok.md](grok.md) | Opciones estructuradas en Markdown |
| **Kimi Code** | Modelo activo de la sesion en Kimi | Sesion principal; el Rol 3 sigue corriendo en el subagente `revisor` | Formulario Markdown con opciones |

### Protocolo de Intervención por Formulario
El agente Driver NO interrumpe al usuario por detalles menores de código o sintaxis.
Solo despliega el formulario interactivo cuando:
1. Se requiere una decisión de arquitectura o diseño no definida en el SDD/Spec (ej. tipo de persistencia, contrato de error, nombres de endpoints).
2. Se detecta una discrepancia normativa con `stack.py verificar` que requiera plan de refactorización o normalización.
3. Se activa la Parada 4 de Pair (2 intentos fallidos consecutivos sin alcanzar verde).
4. Confirmación de gates formales del usuario (`approve-spec`, `enmienda`, `cierre`). La lista de tests no se pregunta: la sella quien implementa (`gate.py sellar-tests`), salvo que quite un test sellado.

No pregunta si sigue con el test siguiente, ni el mensaje de un commit, ni un refactor en verde. Detalle en `references/vertical-slice.md`, sección 6.

