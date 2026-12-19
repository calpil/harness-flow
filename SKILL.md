---
name: harness-flow
description: >-
  Gestiona features en repos con harness/feature_list.json: spec y AC aprobados,
  implementacion con evidencia, review, verify y cierre mediante gates Python.
  Tambien genera el vault Obsidian en docs/, PRD/SDD, Jira/Confluence y
  contexto de grafo y Memory Hub.
---

# Harness Flow

Proceso spec-driven para proyectos multi-repo con gates Python deterministas (`exit != 0`). **Host-neutral**: funciona en Hermes, Claude Code, GPT/Codex, AGY/Gemini, Grok y Kimi Code. **Idioma: responde SIEMPRE en español** (documentos en español, sin tildes en nombres de archivo).

## Layout y bootstrap de entorno

Una instalación por **PROYECTO** (raíz multi-repo), no por microservicio (`harness/feature_list.json` local o `harness/proyecto.toml` si el estado vive en Firestore; `harness/grafos.json`, `feature-map.json`, `guardrails.json`, `evals/`, `progress/`, `docs/`, `docs/vault/`, `graphify-out/`). Credenciales del hub: `~/.harness-hub/.env`.

No hardcodees rutas de Python ni de la skill: `entorno.py` resuelve `H` (scripts), `PY` (venv con `psycopg` y `google-cloud-firestore`) y `HARNESS_HOST`:

```bash
# bash / zsh (macOS, Linux) — en Codex/Claude/AGY/Gemini/Grok pega el eval en cada llamada
eval "$(python3 <skill>/scripts/entorno.py --shell)" && "$PY" "$H/estado.py"

# PowerShell (Windows)
python <skill>\scripts\entorno.py --powershell | Invoke-Expression; & $PY "$H\estado.py"
```

Sin flags, `entorno.py` diagnostica el entorno; `--instalar-deps` instala dependencias; `--host <h>` fuerza host. Detalle: [`references/entorno.md`](references/entorno.md).

## Arranque de sesión

En cualquier proyecto con `harness/feature_list.json` o `harness/proyecto.toml`, ANTES de responder nada sustantivo corre `$PY "$H/estado.py"`:
- Valida `origin/<rama_base>` + Memory Hub Postgres (`require_sync_remoto: "auto"`) para detectar colisiones entre devs ([`references/sync-remoto.md`](references/sync-remoto.md)); `--offline` solo en emergencias.
- Muestra features abiertas, gates pendientes, edad del grafo, PRD/SDD (`prd:`/`sdd:`/`candidatas:`), **perfil arquitectónico** (`microservices`/`serverless`/`hibrida`), stacks detectados y Feature #0 si hay violaciones.
- Si `perfil arquitectura: sin definir`, pregunta al usuario **una sola vez** en formulario (`microservices`, `serverless` o `hibrida`) y registra con `$PY "$H/stack.py" perfil --tipo <elegido> --yes` ([`references/arquitectura-proyecto.md`](references/arquitectura-proyecto.md)).
- Si hay una feature `in_progress` propia, retómala; no tomes una ajena ni arranques otra. Si falta PRD/SDD exigido por `require_docs_al_dia`, corre primero el Rol 0.
- Si `vault: ausente|desactualizado` con grafo fresco, regenera con `$PY "$H/vault.py" build`; si el grafo venció, `$PY "$H/contexto.py" refrescar`.
- Al listar pendientes, contrasta conteos por `status` (`todo/pending/in_progress/blocked/review` = abiertas; `done/superseded` = cerradas; desconocidos aparte). Para retomar una sesión cortada de Claude Code desde otro host: [`references/claude.md`](references/claude.md).

## El flujo (4 roles en orden)

**Tipo de tarea y playbook** ([`references/metodo-de-trabajo.md`](references/metodo-de-trabajo.md)): cada feature tiene un tipo (`add.py --kind feature|bug|refactor|task|normalizacion|investigacion`) con su playbook por rol. Antes de cada paso corre `$PY "$H/modo.py" --feature <id>`: imprime objetivo y cambio mínimo, la lista de tareas del playbook, las skills del paso (stack de cada repo, principios y libros) y lo que el gate rechazaría hoy. Con `rules.require_playbook` (activa en proyectos nuevos) los gates lo exigen.

No saltes roles. El Rol 0 corre cuando faltan PRD/SDD aprobados (`require_docs_al_dia`, por defecto `["prd", "sdd"]`; `--kind bug|task` no los exige; apagarla es decisión del USUARIO).

**Política de modelos por proveedor** ([`references/modelos.md`](references/modelos.md)):
- **OpenAI (Codex/Hermes):** Producto/Leader en `gpt-6-astra` (`medium` base, `high` ante riesgo concreto); Revisor en `gpt-6.1-sol` (`xhigh` r1 / `high` r2); Cierre/Estado en `gpt-6-luna`.
- **Claude 5.5:** Producto/Leader en `claude-fable-5-2` (`high`) o `claude-opus-5-5` (`xhigh`) a elección del usuario (`modelo.py ver|elegir`); Implementer pair en `opus-5-5`, delegado en `sonnet-5-5` (`high`/`xhigh`); Revisor y Cierre en `opus-5-5` (`xhigh`/`high`); Estado en `haiku-5-5`.
- **Gemini 4 (AGY / Gemini CLI / Hermes):** Producto y Leader en **`Gemini 4 Carbon (High)`** (`gemini-4-carbon-high`); Implementer en **`Gemini 4 Neon (High)`** (`gemini-4-neon-high`); Revisor aislado, Interrogador (`interrogar.py`) y Aprobador aislado (`autonomia.py`) en **`Gemini 4 Neon (XHigh)`** (`gemini-4-neon-xhigh`, y `gemini-4-neon-high` en seguimiento de review); Cierre en **`Gemini 4 Hydrogen (Medium)`** (`gemini-4-hydrogen-medium`); Estado/rutinas en **`Gemini 4 Hydrogen (Low)`** (`gemini-4-hydrogen-low`). Consulta: `modelo.py gemini --rol <rol>`. Detalle AGY/CLI (`invoke_subagent`, `agy -p`, sandbox, no usar `swarm` sin `/swarm`): [`references/gemini.md`](references/gemini.md).

### 0. Producto — PRD inicial y SDD de arquitectura

El agente NUNCA edita `docs/prd/**` ni `docs/sdd.md`: redacta en `docs/borrador-prd.md` / `docs/borrador-sdd.md`.
1. `$PY "$H/producto.py" borrador --doc prd|sdd` crea el borrador e imprime el perfil arquitectónico, los stacks del proyecto (reglas completas + índice de skills + Context7 para SDD; resumen para PRD) y **`NORMAS DE INGENIERIA`**. No inventes requisitos: pregunta una cosa a la vez con opción recomendada. El PRD no lleva código final; el SDD cruza `contexto.py estado`, `hub.py impacto`, `leccion.py list`, las 4 decisiones caras (multi-tenant, permisos, offline, multi-idioma/moneda) y nombra cada `D-n` con su alternativa descartada. Reemplaza todas las guías `<!-- -->`.
2. **Ritual de aprobación:** MUESTRA el borrador, PREGUNTA en formulario y solo con el SÍ explícito corre `$PY "$H/producto.py" aprobar --doc prd|sdd --yes`.
3. **Candidatas (`Vertical Slice`):** `F-1` es walking skeleton punta a punta sin mocks; 10–15 líneas `- F-n: nombre: resultado (cumple O1; requiere: F-m)` cortadas por comportamiento observable (`UI/API -> logica -> datos -> tests`). Entran al backlog con `add.py --name "<n>" --prd docs/prd/PRD-master.md --candidata F-n`. Detalle: [`references/vertical-slice.md`](references/vertical-slice.md) y [`references/documentacion.md`](references/documentacion.md).

### 1. Leader — spec antes que código

1. Prioriza la frontera en `estado.py`. Corre `$PY "$H/contexto.py" brief --feature <id>` (trae AC, costuras, perfil arquitectónico, PRD/SDD, lecciones, impacto, grafo, reglas completas e índice de skills de CADA repo de la feature, Context7 y **`NORMAS DE INGENIERIA`**), `$PY "$H/hub.py" impacto --microservicio <proyecto>/<svc>` y `$PY "$H/leccion.py" list`. Si el grafo venció, refresca con `contexto.py refrescar` (`init-grafos` si falta `harness/grafos.json`). Para símbolos usa `codebase-memory-mcp` (`search_graph`, `trace_path`, `get_code_snippet`, `check_index_coverage`) y CLI `graphify query|affected|path --graph <ruta>`.
2. Redacta `docs/spec-feature-<id>-<slug>.md` (`Estado: draft`, 2–3 AC Given/When/Then, tope `max_acs_por_slice = 5`, `[costura: endpoint|servicio|ui|integracion|manual]`, `## Plan vertical` ≤5 bullets, `cumple: O-n`, `decisiones que aplica: D-n`). Todo endpoint o acción con permisos exige al menos un AC **`[negativo]`** (o justificación en `## Fuera de alcance`). Cada promesa del spec tiene caso medido en un AC; antes de afirmar qué tests existentes cambian, búscalos en cada repo. Nunca numeres futuras enmiendas `E-n`.
3. Si los comandos usan worktree, créalo con `worktree.py start --feature <id>` antes de sellar.
4. **Ritual de aprobación:** MUESTRA el spec, PREGUNTA en formulario y solo con su SÍ corre `$PY "$H/gate.py" approve-spec --feature <id> --yes`. Deja la feature en **modo pair** por defecto; delegar exige `--delegado --yes`.

### Enmienda y Hallazgos

- **Enmienda** (spec con evidencia, review o verify encima): redacta `docs/propuesta-<id>-enmienda-<slug>.md`, actualiza el spec, pre-verifica en rojo casos nuevos, MUESTRA ambos y con el SÍ corre `$PY "$H/gate.py" enmienda --feature <id> --propuesta docs/<prop>.md --yes`. Invalida review y verify previos.
- **Hallazgos** (enmienda antes que ficha): (1) arréglalo en la feature en curso (enmienda si cambia un AC); (2) anótalo en otra feature abierta o en el proyecto con `$PY "$H/hallazgo.py" anotar [--feature <id>] --texto "<1 linea>"` (`close` exige resolverlos con `hallazgo.py resolver`). Una ficha nueva (`add.py --yes --peso "<por que>"`) solo con el SÍ del usuario y peso propio. Detalle: [`references/hallazgos.md`](references/hallazgos.md).

### 2. Implementer — TDD vertical y Modo Pair (por defecto)

1. Verifica `$PY "$H/gate.py" check-spec --feature <id>`. Trabaja dentro del worktree (`worktree.py start --feature <id>`). Lee el **brief entero** (`contexto.py brief --feature <id>`): es tu paquete completo (modo, perfil arquitectónico, reglas de cada stack, índice de skills con `stack.py skill`, Context7 y **`NORMAS DE INGENIERIA`** con `normas.py --ref`). Al delegar, pasa el brief entero sin anexar nada a mano.
2. Oriéntate con `codebase-memory-mcp` y `graphify --graph <ruta>` (confirma leyendo el archivo en el worktree).
3. **Bucle TDD vertical (prohibido TDD horizontal):** `1 test en costura publica -> Red -> codigo minimo -> Green -> Refactor en verde`, commits funcionales y de refactor separados, micro-reportes concisos ASD-STE100 ([`references/comunicacion-ste100-y-prompts.md`](references/comunicacion-ste100-y-prompts.md)).
   - **5 paradas:** (1) decisión de diseño fuera del spec → pregunta; (2) alcance no pedido (YAGNI) → no lo agregues, anota hallazgo y sigue; (3) cambiar/saltar/borrar un test → pregunta; (4) dos intentos sin verde → vuelve al último verde y pregunta; (5) paso > ~50 líneas o 3 archivos → pártelo tú y sigue.
4. **Modo Pair (por defecto):** implementa la sesión principal ciclo tras ciclo sin preguntar si sigue. Escribe la lista de tests en `docs/tests-<id>.md`, séllala tú mismo con `$PY "$H/gate.py" sellar-tests --feature <id>` (exige `--yes` solo si quita un test sellado o deja un AC solo manual) y empieza sin esperar formulario. **Delegado** solo con `worktree.py modo --feature <id> --delegado --yes` o sesiones sin usuario ([`references/vertical-slice.md`](references/vertical-slice.md)).
5. **Evidencia y controles:** escribe `docs/impl-<id>.md` (una sección `## AC-n` por AC citando `archivo:linea`; bugs incluyen `## Reproduccion` en rojo previo al fix). Comprueba la app real con `harness/feature-map.json` (`feature_map.py registrar`; AC manuales vía `comprobacion.py`). Antes de commitear corre `$PY "$H/guardrails.py" check --feature <id>`. Commitea en la rama de la feature.

### 3. Reviewer — subagente aislado, veredicto sellado

Nunca revisas tu propio código.
1. Genera el briefing: `$PY "$H/revision.py" --feature <id> --briefing` (en AGY/CLI/Hermes guárdalo en archivo si supera 40 KB, p. ej. `<artifactDir>/scratch/briefing-<id>.md`). Incluye normas (`MATERIAS DETECTADAS`), reglas/skills del stack, perfil arquitectónico, Context7 y formato de `## Normas auditadas`.
2. Lanza el revisor aislado sin historial (nunca fork; nunca `research` en AGY; nunca `swarm` sin `/swarm`):
   - **AGY:** `invoke_subagent(TypeName="self", Model="inherit", Workspace="inherit")` desde Neon (`XHigh` r1 / `High` r2) o instancia limpia `agy -p --model gemini-4-neon-xhigh --effort xhigh --add-dir <worktree>` indicando leer el briefing y seguir el cuerpo de `<skill>/agents/revisor.md` ignorando su frontmatter.
   - **Gemini CLI:** `gemini -m gemini-4-neon -p ...` desde la raíz.
   - **Claude Code:** `Agent` con `subagent_type: harness-flow:revisor` + `effort` (`xhigh` r1 / `high` r2).
   - **Hermes:** `claude -p --agent harness-flow:revisor` o `delegate_task` ([`references/modelos.md`](references/modelos.md)).
   - **Codex / Grok / Kimi:** `codex exec` / `spawn_subagent` (`isolation: none`) / `Agent` (`revisor`).
3. Lee `docs/review-<id>.md`, contrasta cada `archivo:linea` y sella: `$PY "$H/gate.py" revision --feature <id> --veredicto approved|changes_requested|blocked`.
4. **Tope de rondas:** `approved` = todos los AC cumplidos sin bloqueantes ni mayores (menores/info van a Observaciones y no abren ronda ni ficha). Ronda 2 solo verifica bloqueantes/mayores previos y AC; tope 2 rondas por feature.

### 4. Cierre

- **Multi-repo sin `.git` en raíz** ([`references/multirepo.md`](references/multirepo.md)): `worktree.py register --manifest <json>` → tras integración externa autorizada, `gate.py verify`, `revision.py --briefing` + review sellado, y `gate.py close --feature <id> --status done --to <rama> --integrated --postmerge <bases.json> --leccion <clase>`.
- **Monorepo Git:** captura base medida ANTES del merge (`postmerge_medido.py base` en Go, `postmerge_frontend.py` en Angular, `postmerge_terraform.py` en Terraform), cierra con `$PY "$H/gate.py" close --feature <id> --status done --to <rama> --leccion <clase>` (`--publicar-atlassian` solo con `harness/atlassian.json` y pedido del usuario) y valida DESPUÉS con `postmerge_medido.py check` (nunca `postmerge.py` viejo; nunca `| tail` al medir exit). Si `docs/` es repo anidado, commitea `docs` antes de `close`. En raíz con `.git` y repos hermanos sin registrar, integra primero los hermanos (cierre en dos tiempos).

## Gates principales (todos salen con `exit != 0`)

| Comando | Verifica |
| --- | --- |
| `gate.py check` / `check-spec --feature <id>` | Gate maestro / spec `approved` con firma fresca |
| `gate.py approve-spec --feature <id> --yes` | Solo con SÍ del usuario; sella spec, PRD/SDD y modo pair |
| `gate.py sellar-tests --feature <id>` | Modo pair: lista `docs/tests-<id>.md` (1 test/AC; `--yes` solo al quitar test o volver manual) |
| `gate.py enmienda --feature <id> --propuesta <md> --yes` | Solo con SÍ; numera `E-n` e invalida review/verify previos |
| `producto.py aprobar --doc prd\|sdd --yes` | Solo con SÍ; copia cuerpo a `docs/prd/PRD-master.md` o `docs/sdd.md` y sella |
| `gate.py revision --feature <id> --veredicto <v>` | Exige `archivo:linea` por AC, `## Normas auditadas`, consultas registradas y skills de libro |
| `gate.py close --feature <id> --status done --to <rama>` | Todas las reglas activas, cero hallazgos abiertos, lección existente y espejo a Hermes |
| `add.py --name "<n>" --yes --peso "<por que>"` | Alta de ficha con SÍ del usuario (sin `--yes` solo 1ra ficha de `F-n` o normalización con trinquete) |
| `hallazgo.py anotar\|list\|mover\|resolver` | Gestiona hallazgos fuera de AC sin inflar fichas |
| `worktree.py start\|register\|modo\|liberar\|sync` | Worktrees, enlaces de dependencias/normativa y sync multi-dev |
| `arquitectura.py inventario\|adoptar\|check` | Trinquete de arquitectura heredada (`close` lo corre solo) |
| `feature_map.py init\|registrar\|buscar\|verificar` | **Mecanismo 1:** Feedback Loop + Feature Map + `comprobacion.py` (`require_feature_map: true`) |
| `evals.py init\|briefing\|registrar\|estado` | **Mecanismo 2:** Agent Evals con `--control` + SHA-256 (`require_skill_eval` opt-in; en AGY usa `run_workflow`) |
| `guardrails.py init\|check\|agregar\|promover\|instalar-hook` | **Mecanismo 3:** Barreras deterministas + `sin-secretos` + hook `pre-push` |
| `playbook.py --feature <id>` / `modo.py --feature <id>` | Playbook del tipo por rol; `verify` mide `[reproduccion]`, `[invariante]` y TDD en rojo sobre la base |
| `relleno.py check\|declarar --feature <id>` | Pasada anti-relleno: `revision` no sella un `approved` con hallazgos sin resolver |
| `arena.py abrir\|correr\|decidir\|limpiar` | Decisión `DA-n` del spec resuelta corriendo las alternativas (o `--sin-arena --yes` con SÍ del usuario) |
| `interrogar.py briefing\|check --feature <id>` | Subagente aislado cuestiona el spec; `approve-spec` exige las objeciones respondidas si cruza servicios |
| `decision.py anotar\|lista --feature <id>` | Bitácora `DI-n`; el review responde por las que se apartan del spec o del SDD |
| `enjambre.py plan\|choques\|base` | Features en paralelo sin servicio en común; `revision` exige la base al día en archivos compartidos |
| `impacto.py --feature <id>` / `relevo.py dejar\|ver` | Radio de impacto (el review responde en `## Radio de impacto`); nota de relevo que `worktree.py liberar` exige |
| `optimizar.py iniciar\|intento` / `paridad.py feature` | AC `[rendimiento]` medido con comando fijo e intentos; AC `[visual]` contra imagen base |
| `formal.py estado\|marcar\|guia` / `aprendizaje.py auditar` | Dominio crítico por nombre, spec o diff (`rules.dominio_critico`, `rules.rutas_criticas`): `## Propiedades` + AC `[formal]`; lección repetida exige guardrail |
| `autonomia.py estado\|briefing\|informe\|incidente` | Nivel por proyecto (`rules.autonomia`); `approve-spec --autonomo` solo en nivel autónomo; `close --yes` siempre humano |
| `postmerge_medido.py` / `postmerge_frontend.py` / `postmerge_terraform.py` | Regresiones nuevas post-merge por `(paquete, test)` o Terraform fmt/validate/test |

**Rutas protegidas** (`docs/prd/**`, `docs/sdd.md`, `docs/constitution.md`, `.env`): son del USUARIO; ningún agente las edita directo (solo `documentacion.py sync` en el bloque `harness-flow:features` o `producto.py aprobar --yes`).

## Stacks Tecnológicos, Perfil Arquitectónico, Context7 y Normas

**17 stacks declarativos** en `assets/stacks/<id>/manifest.json` (`golang-hexagonal`, `fn-golang`, `golang-serverless-core`, `architecture-serverless`, `angular-product`, `dotnet-hexagonal`, `dotnet-layered`, `dotnet-mvc`, `rust-hexagonal`, `nextjs-product`, `springboot-hexagonal`, `nestjs-hexagonal`, `nestjs-bff`, `nestjs-layered`, `python-dataproduct`, `ios-swiftui-clean`, `android-compose-clean`).

| Comando | Función |
| --- | --- |
| `stack.py perfil [--tipo microservices\|serverless\|hibrida --yes]` | Consulta o fija el estándar arquitectónico del proyecto (instala `arquitectura-estandar.md` en `.claude/`, `.agents/` y `.gemini/`, activa guardrails del perfil y avisa incompatibilidades) |
| `stack.py crear-servicio --nombre <n> [--lenguaje <l> \| --stack <id>]` | Crea un nuevo servicio alineado al perfil (copia plantilla local de `~/.harness-flow/plantillas.json` si existe, o aplica scaffolding + `normalizar` multi-LLM) |
| `stack.py detectar\|verificar\|normalizar\|refactorizar\|arquitectura\|stacks` | Detecta, audita paridad multi-LLM, instala rules/skills/`AGENTS.md`/`GEMINI.md`/validadores, planifica refactor (`--scaffold`) o corre solo `check-architecture.py` |
| `stack.py auditar [--repo <r>] [--feature <id>] [--dast]` | Escáner de vulnerabilidades del stack (exit 0 limpio / 1 hallazgos / 2 sin medir; `--feature` registra para `close`) |
| `stack.py skill <nombre> [--stack <id>] [--archivo <anexo>]` | Imprime el `SKILL.md` de una skill de stack y sus anexos |
| `contexto.py stacks [--resumen]` | Stacks, reglas, skills y Context7 de todos los repos del proyecto |
| `normas.py --cuadro \| --rol <r> \| --ref <id\|skill> [--seccion <s> \| --completa] [--feature <id>]` | Consulta y registra lectura de normas (`scripts/normas.py`) y de las 32 skills de libro (`skills/code-complete-*`, `skills/pragmatic-programmer-*`, `skills/design-patterns-*`, `skills/ddia-*`) |

- **Auto-Normalización (Nivel 1 y Feature #0):** `estado.py` instala normativa faltante sin sobrescribir copias viejas versionadas y crea Feature #0 si hay violaciones arquitectónicas sin trinquete adoptado (`arquitectura.py adoptar --yes`). En Gemini/AGY y Grok, el brief/SDD/review publican dinámicamente los stacks hermanos (`<stack>--<nombre>`) excluidos en `.git/info/exclude`. Detalle: [`references/normalizacion-de-stacks.md`](references/normalizacion-de-stacks.md) y [`references/arquitectura-heredada.md`](references/arquitectura-heredada.md).
- **Context7 y Seguridad:** cada stack declara `documentation` (Context7 `library_id` + doc oficial) y `security_audit` en su `manifest.json`; el agente consulta el MCP de su host (`call_mcp_tool` en AGY) antes de usar APIs nuevas y corre `stack.py auditar --feature <id>` si tocó manifiestos/lockfiles ([`references/context7-documentacion-oficial.md`](references/context7-documentacion-oficial.md)).
- **Normas de ingeniería y 32 Skills de libro + 4 de principios (`scripts/normas.py`):** una sola fuente para Producto, Leader, Implementer y Revisor. El brief y el briefing marcan las materias detectadas (`TU FEATURE LA TOCA` / `MATERIAS DETECTADAS`) y las skills de libro del paso (`normas.py --skills --paso cierre --feature <id>` para el cierre). Con una norma en `si`, `gate.py revision` exige sus referencias y skills de libro consultadas vía `normas.py --ref` (en AGY/Claude/Hermes leer el `SKILL.md` nativo con `read_file` NO registra la lectura para el gate; [`references/normas-de-ingenieria.md`](references/normas-de-ingenieria.md)).

## Contexto, Lecciones, Obsidian y Atlassian

- **Contexto/CBM:** `$PY "$H/contexto.py" estado|brief|refrescar|cbm|limpiar-cbm|init-grafos`. Nunca mates procesos `codebase-memory-mcp` a mano (`kill`/`pkill`); usa `contexto.py limpiar-cbm` y para aislar un daemon por proyecto usa `cbm_proyecto.py --harness-config-mcp` y `--harness-activar` ([`references/contexto.md`](references/contexto.md), [`references/hub.md`](references/hub.md)).
- **Lecciones:** `$PY "$H/leccion.py" list|ver|existe|donde|plantilla|espejar`. Patchea una existente antes de crear otra; `close` espeja automáticamente lecciones de Claude y Gemini/AGY hacia Hermes ([`references/hosts.md`](references/hosts.md)).
- **Obsidian y Jira:** `docs/` es el vault (`vault.py build`, [`references/obsidian.md`](references/obsidian.md)). Jira/Confluence solo con `harness/atlassian.json` y pedido explícito ([`references/atlassian.md`](references/atlassian.md)).

## Reglas duras

- **Formularios:** toda decisión al usuario (parada, enmienda, ficha, cierre, modo, modelo, perfil arquitectónico) va en formulario del host (`clarify` en Hermes, `AskUserQuestion` en Claude Code, `ask_question` en AGY, Markdown en Gemini CLI/Codex). Si vence, reenvía como formulario; nunca lo bajes a prosa ni ofrezcas opciones que el host no puede ejecutar. Documento y formulario van en el mismo turno.
- **Cifras y evidencia:** toda cifra citada sale del árbol base de ESA feature; todo hallazgo relevante se persiste en `harness/progress/`; no afirmes lo que no mediste.
- **Worktrees y ramas:** toda feature sale de `rules.rama_base` (defecto `develop`), no del HEAD; `worktree.py start` enlaza `rules.worktree_enlaces` (`node_modules`) y normativa no versionada; `verify` corre en el worktree (bloquea si falta) y solo mide AC con comando (`verificar:` o `Comando:`). Una feature sin worktree bloquea a las demás sin worktree.
- **Auditoría del arnés:** antes de modificar gates, lee [`references/lecciones-del-arnes.md`](references/lecciones-del-arnes.md).

## Equivalencias por host

| Necesitas | Hermes | Claude Code | GPT/Codex | AGY / Gemini | Grok | Kimi Code |
| --- | --- | --- | --- | --- | --- | --- |
| Implementer (`pair` defecto; `--delegado`) | sesión o `claude -p --agent` | sesión o `Agent` (`implementer`) | sesión o `codex exec` | sesión o `invoke_subagent` / `agy -p` (AGY) / `gemini -m` (CLI) | sesión o autónomo | sesión o `Agent` |
| Revisor aislado | `claude -p --agent` o `delegate_task` | `Agent` (`revisor`) | `codex exec` | `invoke_subagent` (`self`) o `agy -p` (AGY) / `gemini -m gemini-4-neon -p` (CLI) | `spawn_subagent` (`isolation: none`) | `Agent` o `kimi -p` |
| Crear lección | `skill_manage` | `leccion.py donde` + `espejar` | `leccion.py donde` | `leccion.py donde` + `espejar` | `leccion.py donde` | `leccion.py donde` |
| Guía del host | [`modelos.md`](references/modelos.md) | [`claude.md`](references/claude.md) | [`openai.md`](references/openai.md) | [`gemini.md`](references/gemini.md) | [`grok.md`](references/grok.md) | [`kimi.md`](references/kimi.md) |

## Referencias (cárgalas bajo demanda)

| Archivo | Cuándo leerlo |
| --- | --- |
| [`references/arquitectura-proyecto.md`](references/arquitectura-proyecto.md) | Perfil `microservices` / `serverless` / `hibrida`, regla multi-LLM `arquitectura-estandar.md` y `stack.py crear-servicio` |
| [`references/vertical-slice.md`](references/vertical-slice.md) | Vertical Slice, frontera `requiere`, costuras, TDD vertical, 5 paradas y Modo Pair automático |
| [`references/entorno.md`](references/entorno.md) | `entorno.py`, detección de host, venv `~/.harness-flow/venv` y `psycopg` |
| [`references/multirepo.md`](references/multirepo.md) | Raíz multi-repo sin `.git`, `--integrated`, postmerge medido, Terraform y cierre en dos tiempos |
| [`references/contexto.md`](references/contexto.md) | `grafos.json`, `refrescar`, `graphify-mcp`, `codebase-memory-mcp` y `cbm_proyecto.py` |
| [`references/lecciones-del-arnes.md`](references/lecciones-del-arnes.md) | **Antes de tocar o escribir un gate**; suite de tests y regresiones |
| [`references/hallazgos.md`](references/hallazgos.md) | Enmienda antes que ficha, `hallazgo.py` y criterio para dar de alta fichas |
| [`references/arquitectura-heredada.md`](references/arquitectura-heredada.md) | Trinquete de arquitectura heredada, base, cuota de normalización y `arquitectura.py` |
| [`references/normalizacion-de-stacks.md`](references/normalizacion-de-stacks.md) | Catálogo de los 17 stacks, reglas, `globs`, copias editadas y `stack.py verificar/normalizar` |
| [`references/normas-de-ingenieria.md`](references/normas-de-ingenieria.md) | Registro `scripts/normas.py`, `## Normas auditadas`, consultas registradas, AC negativos y `stack.py auditar` |
| [`references/hosts.md`](references/hosts.md) | Raíces de skills y espejo de lecciones por host |
| [`references/hub.md`](references/hub.md) y [`references/sync-remoto.md`](references/sync-remoto.md) | Memory Hub Postgres, `derivar-graphify` y sincronización multi-dev |
| [`references/estado-en-firestore.md`](references/estado-en-firestore.md) | Estado en Firestore (`harness/proyecto.toml`) y `estado_remoto.py migrar` |
| [`references/metodo-de-trabajo.md`](references/metodo-de-trabajo.md) | Playbooks por tipo y actividad (`references/playbooks/`), modo guía, arena, interrogatorio, decisiones, anti-relleno, enjambre, TDD en rojo y skills de stack y de principios |
| [`references/obsidian.md`](references/obsidian.md) y [`references/atlassian.md`](references/atlassian.md) | Vault Obsidian en `docs/` y publicación opt-in a Jira/Confluence |
| [`references/claude.md`](references/claude.md), [`references/gemini.md`](references/gemini.md), [`references/modelos.md`](references/modelos.md), [`references/openai.md`](references/openai.md), [`references/grok.md`](references/grok.md), [`references/grok-sesion-stacks.md`](references/grok-sesion-stacks.md), [`references/kimi.md`](references/kimi.md) | Guías por host, política de modelos/effort, plugins/hooks AGY y sincronización de stacks en sesión |
| [`references/context7-documentacion-oficial.md`](references/context7-documentacion-oficial.md) | Context7 MCP por host, fuentes oficiales y escáneres CVE de los 17 stacks |
| [`references/comunicacion-ste100-y-prompts.md`](references/comunicacion-ste100-y-prompts.md) | Principios de Karpathy, ASD-STE100 y micro-reportes |
| [`references/patrones-datos-ddia.md`](references/patrones-datos-ddia.md) y [`references/ddia-kleppmann.md`](references/ddia-kleppmann.md) | Patrones de datos DDIA (Outbox, Idempotency-Key, OCC, Expand-Contract) y mapa de `skills/ddia-*`, una por capítulo |
| [`references/filosofia-diseno-ousterhout.md`](references/filosofia-diseno-ousterhout.md) | Diseño de software (Ousterhout): Deep Modules, anti-classitis, Design It Twice |
| [`references/patrones-gof-y-refactoring.md`](references/patrones-gof-y-refactoring.md) y [`references/design-patterns-gof.md`](references/design-patterns-gof.md) | Regla de los dos sombreros (Beck/Fowler), code smells y catálogo GoF (`skills/design-patterns-*`) |
| [`references/algoritmos-y-estructuras-clrs.md`](references/algoritmos-y-estructuras-clrs.md) | Algoritmos CLRS, complejidad asintótica y prevención N+1 / O(N²) |
| [`references/ai-engineering-chip-huyen.md`](references/ai-engineering-chip-huyen.md) | Ingeniería de IA (Chip Huyen): 5 capas, structured outputs, guardrails y juez |
| [`references/microservicios-sam-newman.md`](references/microservicios-sam-newman.md) | Microservicios (Sam Newman): Database per Service, resiliencia y contratos |
| [`references/ingenieria-software-gergely-orosz.md`](references/ingenieria-software-gergely-orosz.md) | Ingeniería pragmática (Gergely Orosz): Design Docs/RFCs y code reviews |
| [`references/code-complete-mcconnell.md`](references/code-complete-mcconnell.md) y [`references/pragmatic-programmer-hunt-thomas.md`](references/pragmatic-programmer-hunt-thomas.md) | Mapas de `skills/code-complete-*` y `skills/pragmatic-programmer-*` |
| [`references/seguridad-owasp-y-zap.md`](references/seguridad-owasp-y-zap.md) | Seguridad OWASP Top 10:2025, ASVS, SAMM, API/LLM/MASVS, secretos y ZAP DAST |
| [`references/autonomia-agentes-spacex.md`](references/autonomia-agentes-spacex.md) | Feedback Loop + Feature Map, Agent Evals y Guardrails deterministas |
| [`references/documentacion.md`](references/documentacion.md) | Rol producto (PRD/SDD), sellos y sincronización `documentacion.py sync` |
