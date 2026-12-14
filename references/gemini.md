# Gemini (Antigravity / AGY y Gemini CLI)

Esta guía separa con claridad **Antigravity (AGY)** y **Gemini CLI**, ambos resueltos como `HARNESS_HOST=gemini` por `entorno.py`.

## 1. AGY vs Gemini CLI: diferencias reales

| Capacidad | Antigravity (AGY) | Gemini CLI (`gemini`) |
| --- | --- | --- |
| **Instalación global de `harness-flow`** | Skill en `~/.gemini/config/skills/harness-flow` (y opcionalmente plugin nativo en `~/.gemini/config/plugins/harness-flow` con `plugin.json` + `hooks.json`) | `~/.gemini/skills/harness-flow` y `~/.agents/skills/harness-flow` |
| **Contrato en la raíz del repo** | `AGENTS.md` y `GEMINI.md` (AGY carga ambos automáticamente) | `GEMINI.md` por defecto (importa `@./AGENTS.md`; o `contextFileName` en `.gemini/settings.json`) |
| **Rules y skills de stack** | `.agents/rules/*.md` (`trigger: always_on`) y `.agents/skills/` | `.gemini/rules/*.md` y `.gemini/skills/` |
| **Presupuesto de personalizaciones** | `defaultRulesBudget`: 20 000 tokens y 24 KB por archivo; presupuesto separado y compartido entre skills + workflows + subagents + MCP tools | Depende de la ventana de contexto y `GEMINI.md` |
| **Formularios en Modo Pair** | Herramienta nativa `ask_question` con recomendación `(Recommended)` | Formulario estructurado Markdown (`[A]`, `[B]`, `[C]`, `(Recomendada)`) |
| **Subagente aislado (Rol 3 / `--delegado`)** | `invoke_subagent(TypeName="self", Model="inherit", Workspace="inherit")` o instancia aislada `agy -p --model <id> --effort <nivel> --add-dir <wt>` | `gemini -m gemini-4-neon -p "<prompt>"` (sesión nueva sin historial) |
| **Evals paralelos (`evals.py`)** | `run_workflow` (fan-out paralelo + juez) o `invoke_subagent` / `agy -p` | `gemini -p` en sesiones limpias |
| **Context7 MCP** | Lazy-loaded en `~/.gemini/config/mcp_config.json` (`"url"`, clave legacy `"serverUrl"`); se invoca vía `call_mcp_tool` | Directo en `~/.gemini/settings.json` (`"httpUrl"`); tools `resolve-library-id` / `query-docs` |
| **Raíz de lecciones (`leccion.py donde`)** | `~/.gemini/config/skills` (con espejo bidireccional a Hermes vía `leccion.py espejar`), luego `~/.gemini/skills` y `~/.agents/skills` | `~/.gemini/skills` y `~/.agents/skills` |

`commands/` y el frontmatter de `agents/*.md` (`model`, `effort`, `tools`) son de Claude Code / Kimi. En AGY y Gemini CLI el flujo se sigue desde `SKILL.md` y los scripts Python; al lanzar un subagente se le indica seguir el **cuerpo** de `<skill>/agents/revisor.md` (o `implementer.md`) ignorando su frontmatter.

## 2. Detección de host y shell

`entorno.py` detecta `HARNESS_HOST=gemini` en este orden (tras `--host` o `HARNESS_HOST` explícito):

1. Variables de entorno `ANTIGRAVITY_AGENT`, `ANTIGRAVITY_CLI_ALIAS`, `GEMINI_CLI` o `GEMINI_AGENT` activas.
2. Ruta del script bajo `.gemini/config/skills/`, `.gemini/config/plugins/` o `.gemini/skills/` (sin `resolve()`).

Cada llamada de terminal en AGY y Gemini CLI abre un subshell nuevo (`$PY`, `$H` y `HARNESS_HOST` no persisten entre llamadas). Pega siempre el `eval` en la misma llamada:

```bash
eval "$(python3 <skill>/scripts/entorno.py --shell)" && "$PY" "$H/estado.py"
```

El intérprete resuelto es el venv neutro `~/.harness-flow/venv` (con `psycopg` para Memory Hub y `google-cloud-firestore` para el almacén remoto).

## 3. Política de modelos Gemini 4 por rol

Asignación obligatoria basada en los modelos reales expuestos por `agy models`:

| Rol | Modelo | ID AGY / Effort | En AGY | En Gemini CLI |
| --- | --- | --- | --- | --- |
| **0 Producto (PRD/SDD)** | **Gemini 4 Carbon (High)** | `gemini-4-carbon-high` · `high` | Sesión principal en `Gemini 4 Carbon (High)` (o `agy -p --model gemini-4-carbon-high --effort high`) | `gemini -m gemini-4-carbon` |
| **1 Leader (Spec y AC)** | **Gemini 4 Carbon (High)** | `gemini-4-carbon-high` · `high` | Sesión principal en `Gemini 4 Carbon (High)` | `gemini -m gemini-4-carbon` |
| **2 Implementer (Pair / Delegado)** | **Gemini 4 Neon (High)** | `gemini-4-neon-high` · `high` | Sesión principal en `Gemini 4 Neon (High)` (pair); delegado: `invoke_subagent` o `agy -p --model gemini-4-neon-high --effort high --add-dir <wt>` | `gemini -m gemini-4-neon` |
| **3 Revisor aislado** | **Gemini 4 Neon (XHigh ronda 1 / High seguimiento)** | `gemini-4-neon-xhigh` / `gemini-4-neon-high` | `invoke_subagent("self", Model="inherit")` desde Neon (`XHigh` ronda 1 / `High` seguimiento), o `agy -p --model gemini-4-neon-xhigh --effort xhigh --add-dir <wt>` | `gemini -m gemini-4-neon -p ...` |
| **4 Cierre** | **Gemini 4 Hydrogen (Medium)** | `gemini-4-hydrogen-medium` · `medium` | Gates Python + sesión en `Gemini 4 Hydrogen (Medium)` | `gemini -m gemini-4-hydrogen` |
| **Estado y rutinas** | **Gemini 4 Hydrogen (Low)** | `gemini-4-hydrogen-low` · `low` | Gates Python + sesión en `Gemini 4 Hydrogen (Low)` | `gemini -m gemini-4-hydrogen` |

Consulta programática desde cualquier sesión:

```bash
eval "$(python3 <skill>/scripts/entorno.py --shell)" && "$PY" "$H/modelo.py" gemini --todos
eval "$(python3 <skill>/scripts/entorno.py --shell)" && "$PY" "$H/modelo.py" gemini --rol revisor
```

Además, cuando `HARNESS_HOST=gemini`, los propios scripts recuerdan el modelo correspondiente en cada transición:
- `estado.py` → `Gemini 4 Hydrogen (Low)` (+ mapa rápido de roles).
- `producto.py borrador --doc prd|sdd` → `Gemini 4 Carbon (High)`.
- `contexto.py brief --feature <id>` → `Gemini 4 Carbon (High)` mientras el spec no esté sellado (Rol 1 Leader), y `Gemini 4 Neon (High)` una vez sellado (Rol 2 Implementer).
- `revision.py --feature <id> --briefing` → `Gemini 4 Neon (XHigh ronda 1 / High seguimiento)`.

### Trampa de `Model: "inherit"` en AGY y regla de `swarm`

En AGY, `invoke_subagent` solo admite `Model: "inherit" | "pro" | "flash" | "flash_lite"` (no acepta el ID exacto ni un parámetro `effort`). Si tu sesión corrió el Rol 0/1 en **`Gemini 4 Carbon (High)`** y lanzas un subagente Implementer o Revisor con `Model: "inherit"` sin cambiar antes de modelo, el subagente heredará **Carbon High** en lugar de **Neon**.

Dos salidas limpias en AGY (respetando la política oficial de AGY: **nunca** invoques `swarm` si el usuario no abrió explícitamente `/swarm`):
1. **Cambiar el modelo de la sesión** a `Gemini 4 Neon (High)` (o `XHigh` para Revisor ronda 1) y usar `invoke_subagent(TypeName="self", Model="inherit", Workspace="inherit")`.
2. **Lanzar una instancia aislada con `agy -p`** si coordinas desde otro modelo:
   ```bash
   agy -p --model gemini-4-neon-xhigh --effort xhigh --add-dir <worktree> --mode accept-edits \
     "Revisa la feature #<id> siguiendo el cuerpo de <skill>/agents/revisor.md (ignora su frontmatter) y el briefing en <scratch>/briefing-<id>.md. Escribe docs/review-<id>.md y no modifiques codigo."
   ```
   (Si el usuario ya inició explícitamente `/swarm`, entonces sí puede fijar `model` por worker con `swarm`.)

## 4. Carga automática de `rules` y `skills` (front + backend) en la sesión

### Por qué hacía falta sincronización de sesión (`scripts/gemini_sesion.py`)

AGY descubre `.agents/rules/*.md` y `.agents/skills/*/SKILL.md` subiendo desde el workspace hasta `.git`; Gemini CLI hace lo mismo con `.gemini/` y `GEMINI.md`. Ninguno camina hacia repos hermanos fuera del workspace: si abres la sesión en el front (`angular-product`, `nextjs-product`) y el backend (`golang-hexagonal`, `fn-golang`, `dotnet-hexagonal`, etc.) vive en un repo hermano declarado en `harness/grafos.json`, el disco de la sesión no tenía las skills ni rules del backend.

### Cómo lo resuelve `harness-flow` en Gemini

1. **En el disco permanente (`stack.py normalizar`)**: instala `.claude/`, `.agents/`, `.gemini/`, `AGENTS.md` y `GEMINI.md` (que importa `@./AGENTS.md` para Gemini CLI) y enlaza la normativa en worktrees abiertos (`estado.py` y `worktree.py`). Nunca reemplaza un `AGENTS.md` o `GEMINI.md` creado por el usuario.
2. **Estándar arquitectónico del proyecto (`stack.py perfil` / `init.py --arquitectura`)**: instala `.claude/rules/arquitectura-estandar.md`, `.agents/rules/arquitectura-estandar.md` y `.gemini/rules/arquitectura-estandar.md` (`trigger: always_on`) para mantener alineados Claude Code, Codex y Gemini/AGY en `microservices`, `serverless` o `hibrida`.
3. **En el brief inicial del Leader (`contexto.py brief`)**: si la feature aún está en spec draft (`todo`/`pending`, sin `last_spec_sig`, sin `worktree` y sin `microservicios` declarados), carga **todos los stacks normativos del proyecto** (front + backend), aunque la raíz sea un stack de frontend. Cuando el spec se aprueba o la feature pasa a `in_progress`, carga exactamente los repos de la feature.
4. **Publicación dinámica de sesión (`scripts/gemini_sesion.py`)**: cuando `HARNESS_HOST=gemini`, `contexto.py brief`, `revision.py --briefing` y `producto.py borrador --doc sdd` (y `contexto.py stacks` sin `--resumen`) publican en `.agents/` y `.gemini/` de la raíz, los repos de la feature y sus worktrees:
   - `rules/harness-flow-sesion.md` (con `trigger: always_on`, rol activo, perfil arquitectónico, stacks y modelo Gemini 4).
   - `rules/<stack>--<regla>.md` (con `trigger: always_on`) y `skills/<stack>--<skill>/SKILL.md`.
   - **Deduplicación para cuidar `defaultRulesBudget` (20k tokens / 24 KB en AGY):** si un destino ya tiene instalada y vigente la copia nativa sin prefijo de su propio stack, no duplica esas reglas ni skills en ese destino; solo agrega las de los stacks hermanos y las que falten o estén viejas.
   - **Git siempre limpio:** las rutas de sesión (`*--*` y `harness-flow-sesion.md` bajo `.agents/` y `.gemini/`) se excluyen en `.git/info/exclude`, así que `git status` y `gate.py close` nunca ven cambios sucios.
   - **Qué no se toca:** nunca borra rules/skills creadas por el usuario ni copias de `stack.py normalizar`; tampoco escribe a través de carpetas symlinkeadas por `enlazar_normativa` en worktrees.
   - El PRD (`producto.py borrador --doc prd`) no publica archivos de sesión (solo imprime el resumen de stacks).

## 5. Modo Pair Automático y formularios

- **Pair es el modo por defecto en cualquier repo** (lo sella `gate.py approve-spec`, lo confirma `worktree.py start`, y `gate.py close` exige `docs/tests-<id>.md` sellada por `gate.py sellar-tests`). No hace falta ningún flag `--pair`.
- En **AGY**: todas las paradas que preguntan (paradas 1, 3 y 4; enmienda; ficha nueva; cierre; primera elección de perfil `microservices`/`serverless`) van en **un** formulario usando `ask_question` con la recomendación `(Recommended)` primera.
- En **Gemini CLI**: usa un formulario estructurado Markdown (`[A]`, `[B]`, `[C]` con `(Recomendada)`).
- El protocolo completo, las 13 normas (`scripts/normas.py`, incluidos Feedback Loop/Feature Map, Agent Evals y Guardrails), el texto de las reglas y el índice de skills llegan por la salida del brief en ambos clientes.

## 6. Revisor aislado (Rol 3) y briefings grandes

En proyectos multi-stack, `revision.py --briefing` y `contexto.py brief` superan fácilmente 50–65 KB (por encima del límite de lectura única de 46 KB de `read_file` y del truncado de stdout en `run_command`). Guarda el briefing en archivo antes de delegar:

### En AGY
1. Genera el briefing en el directorio `scratch/` de la conversación:
   ```bash
   eval "$(python3 <skill>/scripts/entorno.py --shell)" && \
     "$PY" "$H/revision.py" --feature <id> --briefing > "<artifactDir>/scratch/briefing-<id>.md"
   ```
2. Lanza el revisor aislado:
   - **Con la sesión en `Gemini 4 Neon (XHigh)` (ronda 1) o `(High)` (seguimiento):** `invoke_subagent(TypeName="self", Model="inherit", Workspace="inherit")`, pasando la ruta `<artifactDir>/scratch/briefing-<id>.md` (indicándole leerlo entero, con `ByteOffset` si supera 46 KB) + `"sigue el cuerpo de <skill>/agents/revisor.md; ignora su frontmatter"`.
   - **Desde otro modelo de sesión:** usa `agy -p --model gemini-4-neon-xhigh --effort xhigh --add-dir <worktree> --mode accept-edits ...` (o `--model gemini-4-neon-high --effort high` en seguimiento).
   - **Nunca uses `TypeName: "research"`** (solo lectura: no corre comandos ni escribe `docs/review-<id>.md`), **ni un fork**, **ni `swarm`** salvo que el usuario haya invocado `/swarm`.
3. Lee `docs/review-<id>.md`, verifica citas `archivo:linea` y sella con `gate.py revision --feature <id> --veredicto ...`.

### En Gemini CLI
1. Genera el briefing a un archivo temporal:
   ```bash
   eval "$(python3 <skill>/scripts/entorno.py --shell)" && "$PY" "$H/revision.py" --feature <id> --briefing > /tmp/briefing-<id>.md
   ```
2. Ejecuta una instancia nueva sin historial en **`gemini-4-neon`** desde la raíz del proyecto (para que `docs/review-<id>.md` quede donde `gate.py revision` lo lee):
   ```bash
   gemini -m gemini-4-neon -p "Revisa la feature #<id> siguiendo el cuerpo de <skill>/agents/revisor.md (ignora su frontmatter) y el briefing en /tmp/briefing-<id>.md. Escribe docs/review-<id>.md y no modifiques codigo."
   ```
3. Verifica `docs/review-<id>.md` y sella con `gate.py revision`.

## 7. Plugin nativo y Hooks en AGY (`plugin.json` + `hooks.json`)

El repo incluye en su raíz `plugin.json` y `hooks.json` (respaldado por `scripts/agy_hooks.py`) siguiendo el contrato oficial de Antigravity:
- **`SessionStart`**: si el workspace es un proyecto `harness-flow` (`harness/feature_list.json` o `harness/proyecto.toml`), inyecta un recordatorio ligero con el proyecto, su perfil arquitectónico y el arranque con `estado.py`.
- **`PreToolUse`** (`write_file|edit_file|write_to_file|replace_file_content|multi_replace_file_content`): bloquea (`"decision": "deny"`) ediciones directas sobre rutas protegidas (`docs/prd/**`, `docs/sdd.md`, `docs/constitution.md`, `.env`) y secretos hardcodeados (`sin-secretos`, OWASP A07:2025) antes de tocar disco.

## 8. Context7 MCP y presupuesto de herramientas

- **En AGY (`~/.gemini/config/mcp_config.json`)**:
  ```json
  { "mcpServers": { "context7": { "url": "https://mcp.context7.com/mcp" } } }
  ```
  (La clave legacy `"serverUrl"` sigue siendo aceptada, pero `"url"` es la recomendada.)
  Context7 se expone como MCP **lazy-loaded**: lee primero el schema en `<appDataDir>/mcp/context7/<toolName>.json` y llama `call_mcp_tool(ServerName="context7", ToolName="query-docs"|"resolve-library-id", Arguments=...)`.
  - **Cuidado con el presupuesto de personalizaciones:** skills globales, plugins y tools MCP comparten el mismo presupuesto en AGY. Si tienes demasiados plugins activos (>100 skills), AGY puede deshabilitar las tools de Context7 (`tool ... is not enabled for server context7`). Desactiva los plugins que no uses con `agy plugin disable <nombre>` y reinicia la sesión.
- **En Gemini CLI (`~/.gemini/settings.json`)**:
  ```json
  { "mcpServers": { "context7": { "httpUrl": "https://mcp.context7.com/mcp" } } }
  ```
  Invoca directamente `resolve-library-id` y `query-docs`.

## 9. Lecciones, Obsidian, `graphify-mcp` y `codebase-memory-mcp`

- **Lecciones y espejo con Hermes**: `leccion.py donde` apunta a `~/.gemini/config/skills` en AGY (`~/.gemini/skills` o `~/.agents/skills` en Gemini CLI). Si Hermes está instalado, `leccion.py espejar <clase>` (y `gate.py close` automáticamente vía `espejo_al_cerrar`) mueve la copia física a `~/.hermes/skills/<categoria>/<clase>` y deja un symlink en `~/.gemini/config/skills/<clase>`, igual que con Claude Code. Para ver tus lecciones de Hermes nativamente en AGY, decláralas en `~/.gemini/config/skills.json`.
- **Obsidian**: `vault.py build` y los hooks automáticos de `start`/`close` funcionan igual en ambos clientes.
- **`graphify-mcp`**: `estado.py` y `contexto.py estado` detectan si el binario está instalado y sin registrar en `~/.gemini/config/mcp_config.json` o `~/.gemini/settings.json`.
- **`codebase-memory-mcp`**: para evitar choques entre proyectos paralelos en `/tmp`, configura el wrapper aislado con `cbm_proyecto.py --harness-config-mcp` y `cbm_proyecto.py --harness-activar` ([contexto.md](contexto.md)).
