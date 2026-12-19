# Claude Code

## Formato

La skill usa el formato comun de Agent Skills, asi que Claude Code la carga por
su `SKILL.md` sin fork. Encima, el directorio trae un
`.claude-plugin/plugin.json`: eso lo convierte ademas en un **plugin skills-dir**,
que es la unica forma de que una skill empaquete su propio subagente y sus
comandos sin instalar nada suelto en `~/.claude/agents/` ni `~/.claude/commands/`.

```
harness-flow/
  SKILL.md                  <- la skill (host-neutral, igual en los tres hosts)
  .claude-plugin/plugin.json <- solo lo lee Claude Code; Hermes y Codex lo ignoran
  agents/revisor.md         <- subagente revisor aislado (Opus 5.5)
  agents/implementer.md     <- subagente implementer (Sonnet 5.5)
  commands/*.md             <- estado, producto, spec, implementar, review, cierre
```

Hermes, GPT/Codex y Grok no miran `.claude-plugin/` ni `commands/`, asi que la capa
nativa de Claude no rompe la neutralidad de host: son archivos inertes para ellos.

## Instalacion

Personal, disponible en cualquier proyecto:

```bash
git clone https://github.com/calpil/harness-flow.git ~/.claude/skills/harness-flow
```

Por repo, versionado con el proyecto:

```bash
git clone https://github.com/calpil/harness-flow.git .claude/skills/harness-flow
```

**Symlink**: si ya tienes el clone para Hermes, enlazalo en vez de duplicarlo.
Claude Code lee `SKILL.md` a traves del symlink y carga el plugin igual:

```bash
ln -s ~/.hermes/skills/software-development/harness-flow ~/.claude/skills/harness-flow
```

Carga en la **proxima** sesion, o ya mismo con `/reload-plugins`. Verifica:

```bash
claude plugin list          # debe listar harness-flow@skills-dir  Status: loaded
```

`claude plugin details harness-flow@skills-dir` **no** es una verificacion util:
su inventario no cuenta comandos y reporta `Agents (0)` incluso para plugins que
si los cargan. Para comprobar de verdad que el subagente y los comandos entraron,
abre una sesion nueva y mira `/agents` y la lista de skills.

## Que aporta la capa nativa

| Pieza | Nombre en la sesion | Reemplaza a |
| --- | --- | --- |
| Subagente revisor | `harness-flow:revisor` | pegar el briefing en un `general-purpose` a mano |
| Subagente implementer | `harness-flow:implementer` | implementar en la sesion principal, con su modelo |
| `/harness-flow:estado` | arranque de sesion | recordar correr `estado.py` |
| `/harness-flow:producto` | rol producto: PRD inicial / SDD de arquitectura | leer el flujo entero del SKILL.md |
| `/harness-flow:spec` | rol leader | leer el flujo entero del SKILL.md |
| `/harness-flow:implementar` | rol implementer: gate, worktree, delega y contrasta | idem |
| `/harness-flow:review` | rol reviewer | idem |
| `/harness-flow:cierre` | verify + base + close + postmerge | idem |
| Skills de libro | `harness-flow:code-complete-*` (ocho), `harness-flow:pragmatic-programmer-*` (seis), `harness-flow:design-patterns-*` (cinco) y `harness-flow:ddia-*` (trece, una por capítulo), en `skills/` | abrir a mano la referencia de cada libro |

Las skills de libro viven en `skills/<nombre>/SKILL.md`, la carpeta que Claude Code
escanea por defecto en un plugin (la clave `skills: ["./"]` del manifest suma el
`SKILL.md` de la raiz; no reemplaza ese escaneo). Cargan por su descripcion. Ese
camino no registra la lectura: dentro de una feature se leen con el comando que
imprimen el brief y el briefing (`normas.py --ref <skill> --feature <id>`), que es
lo que `gate.py revision` exige. Detalle en
[`code-complete-mcconnell.md`](code-complete-mcconnell.md),
[`pragmatic-programmer-hunt-thomas.md`](pragmatic-programmer-hunt-thomas.md),
[`design-patterns-gof.md`](design-patterns-gof.md) y
[`ddia-kleppmann.md`](ddia-kleppmann.md).

El subagente `revisor` no duplica el prompt de revision: el briefing que emite
`revision.py --feature <id> --briefing` sigue mandando. `agents/revisor.md` solo
agrega los invariantes que no dependen del spec (aislamiento, arbol correcto, no
sellar, no tocar codigo). Si los dos se contradicen, gana el script — la leccion
de "cuando existan dos versiones de un gate, la doc tiene que mandar a la buena"
aplica igual a los prompts.

Cada subagente y cada comando fija su `model` y su `effort` en el frontmatter
(familia Claude 5.5, `xhigh`), salvo `producto.md` y `spec.md`: van en
`model: inherit` porque ahi el usuario elige entre Fable 5.2 y Opus 5.5. Al lanzar el implementer o el revisor, la sesion
pasa ademas el `effort` que eligio para esa tarea, y ese le gana al del
frontmatter. La tabla por rol, la banda de seleccion y lo que quedo comprobado
estan en [`modelos.md`](modelos.md).

**Modo Pair automático (por defecto)**: `/harness-flow:implementar <id>`
no lanza al subagente `implementer` salvo que los argumentos traigan
`--delegado`, la sesión no tenga usuario o el usuario pida varias features en
paralelo. La sesión principal de Claude implementa en el worktree: escribe y
sella la lista de tests, avanza un test a la vez (`Red -> Green -> Refactor`)
ciclo tras ciclo sin pausar, y usa `AskUserQuestion` solo en las paradas que
preguntan, según [`vertical-slice.md`](vertical-slice.md) (sección 6).

**Al delegar** (`--delegado`), el prompt del subagente lleva la salida entera de
`contexto.py brief` y nada más. El brief trae el protocolo, las reglas de cada
stack, el índice de sus skills y las normas, cada uno con el comando que imprime
su contenido (`stack.py skill`, `normas.py --ref`) en ruta absoluta. Un
subagente en segundo plano no puede pedir permiso para abrir un archivo fuera
del proyecto: por eso el brief da comandos y no solo rutas. La ruta que muestra
(`~/.hermes/...`) es la real de la instalación; `~/.claude/skills/harness-flow`
es un enlace a esos mismos archivos.

## MCP de grafos: `codebase-memory-mcp` y `graphify-mcp`

En Claude Code ambos servidores MCP se registran en `~/.claude.json` bajo `mcpServers`:

- **`codebase-memory-mcp`** (`search_graph`, `trace_path`, `get_code_snippet`,
  `check_index_coverage`, `get_architecture`): consulta exacta de simbolos, llamadas
  y cobertura. Usa nivel `Verify` por defecto (`Auditor` para afirmaciones exhaustivas)
  y valida los archivos candidatos con `check_index_coverage`.
- **`graphify-mcp`** (`query_graph`, `get_node`, `get_neighbors`, `get_community`,
  `god_nodes`, `shortest_path`, recursos `graphify://report`, `graphify://god-nodes`):
  arquitectura, comunidades e impacto sobre el grafo generado/combinado por `contexto.py`.
  Es opcional: el camino principal es la CLI con la ruta `--graph` del brief. Para
  registrarlo, pasale el grafo del proyecto: `"graphify": {"command": "<ruta-a>/graphify-mcp",
  "args": ["<raiz>/graphify-out/merged-graph.json"]}` (en `.mcp.json` del proyecto). Sin
  argumentos abre `graphify-out/graph.json` de la carpeta actual: en un multi-repo, solo la raiz.

`agents/revisor.md` habilita `mcp__codebase-memory-mcp__*` y `mcp__graphify__*` en su
frontmatter `tools:`. `agents/implementer.md` omite `tools:` a proposito para heredar
los de la sesion. En entornos donde un subagente no herede MCP (p. ej. `claude -p`
sin servidor conectado), el padre pasa la evidencia de grafo/cobertura en el prompt y
el subagente puede caer a la CLI con stdin cerrado (`codebase-memory-mcp cli --quiet ... < /dev/null`
o `graphify query|affected|path --graph <ruta>`).

## `$PY` y `$H` no sobreviven entre llamadas Bash

Esta es la diferencia operativa real con Hermes. En Claude Code **cada llamada a
la tool `Bash` abre un shell nuevo**: el directorio de trabajo persiste, las
variables de entorno no. Un `eval` en una llamada y `"$PY" "$H/gate.py"` en la
siguiente falla con `$PY` vacio, que suele leerse como "el script no existe".

Pega el `eval` al comando, en la misma llamada, siempre:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/estado.py"
```

`${CLAUDE_PLUGIN_ROOT}` se expande en los archivos de `commands/` y `agents/` de
este plugin, y se expande al path **sin resolver** (`~/.claude/skills/harness-flow`,
no el destino del symlink). Eso es justo lo que `entorno.py` necesita.

## Windows

### Instalacion

`%USERPROFILE%\.claude\skills\harness-flow` (personal) o
`<repo>\.claude\skills\harness-flow` (por repo). El plugin skills-dir carga
igual: `.claude-plugin\plugin.json` no depende del SO.

Para compartir un solo clone con Hermes, `ln -s` no existe. Un **junction** es
la opcion practica: no pide administrador ni Modo Desarrollador, aunque solo
funciona dentro del mismo volumen.

```cmd
mklink /J "%USERPROFILE%\.claude\skills\harness-flow" ^
  "%LOCALAPPDATA%\hermes\skills\software-development\harness-flow"
```

Con Modo Desarrollador activo, un symlink real tambien sirve y cruza volumenes:

```powershell
New-Item -ItemType SymbolicLink -Force `
  -Path  "$env:USERPROFILE\.claude\skills\harness-flow" `
  -Target "$env:LOCALAPPDATA\hermes\skills\software-development\harness-flow"
```

### La tool Bash puede no ser bash

Esto es lo que mas muerde. En Windows nativo, Claude Code usa Bash **solo si
Git for Windows esta instalado**; si no lo esta, **cae a PowerShell** como shell.
Entonces el bootstrap de los comandos deja de funcionar por dos motivos a la
vez: `eval "$(...)"` no es sintaxis de PowerShell, y el interprete se llama
`python` (o `py -3`), no `python3`.

Las dos formas, equivalentes:

```bash
# bash/zsh: macOS, Linux, WSL, y Windows CON Git for Windows
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/estado.py"
```

```powershell
# PowerShell: Windows SIN Git for Windows
python "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --powershell | Invoke-Expression
& $PY "$H/estado.py"
```

`--shell` emite `export H=...`; `--powershell` emite `$H = '...'` y
`$env:HARNESS_HOST = '...'`. Por eso en PowerShell se invoca con el operador
`&`, y la asignacion no sobrevive a la llamada siguiente igual que en bash.

Las barras normales funcionan en las dos: Python acepta `/` como separador en
Windows, asi que `${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py` no necesita
traducirse a backslashes.

La recomendacion sigue siendo instalar Git for Windows: deja un solo camino en
vez de dos.

### Interprete y venv

El venv neutro vive en `%USERPROFILE%\.harness-flow\venv`, y el binario esta en
`Scripts\python.exe`, no en `bin/python`. `entorno.py` ya lo resuelve por
`os.name == "nt"`; no lo armes a mano.

```powershell
python $env:USERPROFILE\.claude\skills\harness-flow\scripts\entorno.py
python $env:USERPROFILE\.claude\skills\harness-flow\scripts\entorno.py --instalar-deps
```

### Que esta verificado y que no

Las rutas, el nombre del venv y el orden de raices salen de ejercitar las ramas
Windows de `entorno.py` y `leccion.py` (`ES_WINDOWS = True`), no de suponerlas.
El comportamiento del shell sale de la documentacion oficial de Claude Code.

**Nada de esto se probo en una maquina Windows.** Si algo falla ahi, el primer
diagnostico es `entorno.py` sin flags: imprime SO, host, H, PY y si `psycopg`
esta, y sale con exit!=0 cuando no puede resolver un interprete.

## Deteccion de host

`entorno.py` devuelve `claude` por dos caminos independientes, en este orden:

1. `CLAUDECODE=1` o `CLAUDE_CONFIG_DIR` en el entorno — Claude Code los exporta
   siempre, asi que funciona aunque la skill viva fuera de `~/.claude/skills`.
2. La ruta del script bajo `<algo>/.claude/skills/<skill>/scripts`. La deteccion
   **no** hace `resolve()` a proposito: por el symlink, el archivo real esta en
   `~/.hermes/...` y resolverlo daria host `hermes`.

Forzar a mano, si hace falta:

```bash
python3 ~/.claude/skills/harness-flow/scripts/entorno.py --host claude --shell
```

## Interprete con `psycopg`

Claude Code no trae venv propio, asi que `entorno.py` usa el venv neutro
`~/.harness-flow/venv` y **no toca el python del sistema**:

```bash
python3 ~/.claude/skills/harness-flow/scripts/entorno.py                  # diagnostico
python3 ~/.claude/skills/harness-flow/scripts/entorno.py --instalar-deps  # crea el venv e instala
```

`psycopg` solo hace falta para el Memory Hub. Los gates locales corren sin el.

## Raices de lecciones

`leccion.py` busca skills en `~/.claude/skills` y despues en `.claude/skills` del
proyecto. Crear o parchear una leccion en este host es escribir
`<raiz>/<clase>/SKILL.md` con las tools de archivo — no hay equivalente de
`skill_manage`.

Si `harness-flow` entro por symlink desde `~/.claude/skills` al clone de Hermes,
las lecciones que escribas caen en `~/.claude/skills/<clase>/`, fuera del clone:
no ensucian el repo.

Eso es donde se **crean**. Al **buscar** (el gate de `close --leccion`),
`leccion.py` mira ademas las raices de los otros agentes -- Hermes, GPT/Codex,
`~/.codex/skills`, `~/.grok/skills`, `~/.kimi-code/skills` -- porque una leccion
es memoria procedural del usuario y no del CLI donde se tipeo. `leccion.py donde`
imprime primero la raiz de creacion y marca las demas como solo consulta.

### Espejo en Hermes

Buscar en Hermes no basta para que Hermes *cargue* la leccion: su agente solo
lee `~/.hermes/skills`. Con Hermes instalado, `leccion.py espejar <clase>` mueve
`~/.claude/skills/<clase>` a `~/.hermes/skills/<cat>/<clase>` (`--categoria`,
por defecto `software-development`) y deja en su lugar un symlink absoluto. La
copia fisica vive en Hermes y Claude Code la lee por el enlace: un patch desde
cualquiera de los dos llega al otro. `leccion.py donde` marca esa raiz como
espejo en vez de solo consulta.

`gate.py close --leccion <clase>` espeja solo al terminar el cierre, sin
bloquearlo nunca. No toca nada cuando:

- Hermes no esta instalado, o `HARNESS_SKILLS_DIR` fuerza una raiz unica;
- la leccion ya es un enlace (a Hermes: ya esta; a otro agente: no es suya);
- Hermes ya tiene una skill con ese nombre: avisa `[!]` y hay que fusionar a mano.

Si el symlink no se puede crear (Windows sin Modo Desarrollador), la leccion
vuelve a `~/.claude/skills` y el aviso lo dice.

## Retomar una sesion de Claude Code desde otro host

Cuando Claude Code se queda sin cupo (limite semanal o de subagentes) y el
usuario pide seguir desde Hermes u otro host, `harness/` no basta: la sesion
tenia autorizaciones, subagentes y corridas en segundo plano a medio camino.
Reconstruye antes de actuar, en este orden:

1. **Transcripcion**: `~/.claude/projects/<cwd con cada / cambiado por ->/<session-id>.jsonl`.
   Pesa cientos de MB: lee la cola con `seek`, nunca entera. Saca (a) los
   ultimos textos del asistente, que traen el plan vigente, y (b) cada
   `AskUserQuestion` con su `tool_result`: ahi estan los SI del usuario
   (cierres, enmiendas, modo delegado). Un cierre o una enmienda se ejecuta
   solo si su SI esta ahi; si no, preguntalo de nuevo.
2. **Subagentes**: `<session-id>/subagents/agent-<id>.jsonl`. El primer mensaje
   `user` es el prompt: reutilizalo al relanzar, actualizando lo que cambio (un
   verify que ya corrio, por ejemplo). La cola dice donde se corto. Un
   implementer cortado puede haber commiteado y medido sin entregar informe:
   mira `git log develop..HEAD` y `git status` de cada worktree y contrasta
   `docs/impl-<id>.md` contra el codigo.
3. **Corridas en segundo plano**:
   `/private/tmp/claude-<uid>/<cwd-slug>/<session-id>/tasks/*.output` (una por
   Bash en background) y `.../scratchpad/` (scripts de cierre, bases y checks de
   postmerge por repo). El `.output` del script de cierre recorta el detalle: lee
   el log por repo (`check-<id>-<repo>.log`) para saber que rojos son nuevos.
4. **Procesos**: `ps -axo pid,lstart,command | grep claude`. Si el usuario
   reabrio la sesion (`claude --resume <id>`), sigue viva: avisale que no la use
   mientras trabajas, para no pisar el estado del arnes.
5. **Estado**: `estado.py` en el host nuevo. Con `~/.claude/skills/harness-flow`
   como symlink al clone de Hermes, `$H` resuelve a los mismos scripts.

Despues sigue el flujo desde el paso donde quedo cada feature. Sin cupo de
Claude Code, el revisor va por `delegate_task` (paso 2 del Reviewer en el
SKILL.md). Un implementer delegado en Sonnet necesita `delegation.model` en la
config de Hermes: el hijo de `delegate_task` hereda el modelo de la sesion.
Como fijarlo con el SI del usuario, comprobarlo, que lleva el `context` y como
se retoma una parada del hijo: [`modelos.md`](modelos.md), "Sin Claude Code o
sin cupo".

## codebase-memory-mcp

`codebase-memory-mcp` (consulta estructural + reindexado tras cerrar) se instala
una vez con su `install.sh` y se auto-registra en este host si lo detecta. Detalle,
comandos y `HARNESS_SIN_CBM` en `references/contexto.md`.
