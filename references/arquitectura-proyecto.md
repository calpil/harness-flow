# Perfil de Arquitectura del Proyecto (`microservices` | `serverless` | `hibrida`)

Permite decidir **una sola vez** al comenzar un proyecto qué estándar arquitectónico sigue y automatizar su cumplimiento en todos los hosts (**Claude Code**, **OpenAI Codex**, **Gemini / AGY**, **Hermes**, **Grok** y **Kimi**).

## 1. Perfiles soportados

| Perfil | Stacks principales | Stacks fuera del estándar | Guardrails automáticos extra |
| --- | --- | --- | --- |
| **`serverless`** | `architecture-serverless`, `fn-golang`, `golang-serverless-core` (+ `angular-product`, `nextjs-product`, `nestjs-bff`, `python-dataproduct`, `ios-swiftui-clean`, `android-compose-clean`) | Stacks de microservicios serverful/SQL (`golang-hexagonal`, `dotnet-*`, `springboot-hexagonal`, `nestjs-hexagonal`, `nestjs-layered`, `rust-hexagonal`) | `serverless-no-sql-drivers`, `firestore-no-client-write-open`, `go-no-sleep-en-tests` |
| **`microservices`** | `golang-hexagonal`, `dotnet-hexagonal`, `dotnet-layered`, `dotnet-mvc`, `springboot-hexagonal`, `nestjs-hexagonal`, `nestjs-bff`, `nestjs-layered`, `rust-hexagonal`, `python-dataproduct` (+ frontends/mobile) | Stacks serverless (`architecture-serverless`, `fn-golang`, `golang-serverless-core`) | `go-no-sleep-en-tests` |
| **`hibrida`** | Combina microservicios y serverless (requiere declarar la frontera en una `D-n` del SDD) | Ninguno (cada servicio respeta estrictamente su stack) | Según stack de cada repo |

## 2. Cómo se elige la primera vez

- **Proyecto nuevo:** pasa el perfil al inicializar:
  ```bash
  eval "$(python3 <skill>/scripts/entorno.py --shell)"
  "$PY" "$H/init.py" --project MiProyecto --arquitectura serverless   # o microservices | hibrida
  ```
- **Proyecto existente (o si se omitió en `init.py`):** `estado.py`, `producto.py borrador` y `contexto.py brief` avisan una sola vez para que el agente pregunte al usuario en formulario (`ask_question` en AGY, `AskUserQuestion` en Claude, `clarify` en Hermes, Markdown en Codex/CLI) y registre la decisión:
  ```bash
  "$PY" "$H/stack.py" perfil --tipo microservices --yes
  ```
  Los proyectos ya existentes sin perfil siguen funcionando sin romperse hasta que el usuario lo elija.

El valor queda guardado en `rules.arquitectura_proyecto` (tanto en `harness/feature_list.json` local como en Firestore).

## 3. Automatización Multi-LLM al fijar el perfil

1. **Regla en disco para todos los hosts:** escribe y mantiene sincronizado `arquitectura-estandar.md` (`trigger: always_on`) en `.claude/rules/`, `.agents/rules/` y `.gemini/rules/`.
2. **Inyección en cada rol:** `producto.py borrador --doc prd|sdd`, `contexto.py brief`, `revision.py --briefing` y `gemini_sesion.py` incluyen el bloque `ESTANDAR ARQUITECTONICO DEL PROYECTO` y alertan si algún repo usa un stack fuera del perfil.
3. **Guardrails a nivel proyecto:** en perfil `serverless`, `guardrails.py` activa `serverless-no-sql-drivers` y `firestore-no-client-write-open` automáticamente sobre todo el proyecto, incluso en repos recién creados.
4. **Creación de nuevos servicios alineados al estándar (`stack.py crear-servicio`):**
   ```bash
   "$PY" "$H/stack.py" crear-servicio --nombre fn-facturacion --lenguaje go --registrar-grafo
   ```
   - Resuelve automáticamente el stack según el perfil (`--lenguaje go` → `fn-golang` en `serverless`, `golang-hexagonal` en `microservices`).
   - Rechaza stacks incompatibles con el perfil salvo autorización explícita (`--forzar-perfil --yes`).
   - Si tu máquina tiene plantillas locales configuradas en `~/.harness-flow/plantillas.json` (o `HARNESS_PLANTILLAS`), copia el árbol limpio de esa plantilla (sin `.git`, `node_modules`, `.terraform`, `.env`, etc.); en cualquier otra máquina hace fallback automático al scaffolding canónico de `stack.py`.
   - Ejecuta `stack.py normalizar` y sincroniza `arquitectura-estandar.md` para dejar `.claude/`, `.agents/`, `.gemini/`, `AGENTS.md`, `GEMINI.md`, `scripts/check-architecture.py` y `.graphifyignore` listos de inmediato.
