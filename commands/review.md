---
description: Rol reviewer de harness-flow — lanza el subagente revisor aislado sobre una feature y sella su veredicto con el gate.
argument-hint: <id-feature>
model: claude-opus-5-6
effort: xhigh
---

> **Grok.** Este archivo no se registra como comando. El revisor se lanza con
> `spawn_subagent` segun `references/grok.md`. `${CLAUDE_PLUGIN_ROOT}` ahi no existe.

# harness-flow: review (rol reviewer)

Review de la feature `$ARGUMENTS[0]`. **El review no lo haces tu.** Un revisor que recuerda
haber escrito el codigo se aprueba solo; uno que solo ve spec + diff, no.

> **Shell.** Cada llamada Bash abre un shell nuevo: `$PY` y `$H` no sobreviven,
> asi que el bootstrap va pegado a cada comando, siempre. Los bloques de abajo
> usan bash (macOS, Linux, WSL, y Windows con Git for Windows). En **Windows sin
> Git for Windows la tool Bash es PowerShell**: ahi el interprete se llama
> `python` y el prefijo equivalente es
> `python "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --powershell | Invoke-Expression`,
> invocando despues con `& $PY ...`. Detalle en `references/claude.md`.

## 1. Arma el briefing

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/revision.py" --feature $ARGUMENTS[0] --briefing
```

Esa salida es el paquete completo: rol, arbol a revisar, AC, formato del acta,
reglas de veredicto y diff. No la resumas ni la parafrasees.

## 2. Lanza el revisor aislado

Elige el effort sin pedir confirmacion, salvo que el usuario haya pedido otro
nivel: `xhigh` en la primera ronda; `high` si el briefing ya trae un sello
`changes_requested` o `blocked` (ronda de seguimiento: solo se verifica lo
bloqueante o mayor y los AC). Nunca menos de `high`: el revisor es el gate.
Anuncialo en una frase: `Revisor: claude-opus-5-6 / xhigh — primera ronda`.

Usa la tool `Agent` con `subagent_type: "harness-flow:revisor"` y `effort` con
ese nivel, pegando la salida ENTERA del paso 1 en el prompt, y arriba una linea
de goal:

> Revisa la feature #$ARGUMENTS[0] y escribe `docs/review-$ARGUMENTS[0].md`.

Reglas de esta delegacion:

- **No uses un fork de la sesion.** Un fork hereda tu historial, y con el, el
  sesgo que el aislamiento existe para evitar. `subagent_type: "fork"` aqui
  anula el punto del paso.
- No le cuentes al revisor lo que implementaste ni le adelantes que esperas que
  apruebe. Lee el codigo solo.
- **Evidencia de grafo si el hijo no hereda MCP.** Si el host no pasa `codebase-memory-mcp` ni `graphify-mcp` al subagente revisor, ejecuta en el padre la consulta de grafo y `check_index_coverage` sobre los archivos del diff y adjunta ese paquete (proyecto, cobertura, rangos omitidos) junto al briefing, sin revelar tus conclusiones ni sugerir el veredicto.
- **Pasa `effort`, nunca `model`.** El `effort` de la invocacion le gana al del
  frontmatter, que queda en `xhigh` como red; un `model` pisaria el Opus 5.6
  del frontmatter. Criterios en `references/modelos.md` ("Seleccion automatica").
- Si no puedes lanzar un subagente, revisa tu mismo con el paquete de solo
  lectura y **dilo explicitamente en el chat**: el rigor baja y el usuario
  tiene que saberlo.

  ```bash
  eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/revision.py" --feature $ARGUMENTS[0]
  ```

### Lo que el playbook agrega al briefing

El briefing trae la parte del playbook del tipo que le toca al revisor, las skills del playbook para revisar,
las decisiones de implementacion (`DI-n`) y el relleno pendiente. En un proyecto con `rules.require_playbook`,
`gate.py revision` no sella un `approved` con relleno sin resolver, con la base atrasada en archivos que la
feature comparte, con una `DI-n` que se aparta del spec o del SDD sin respuesta en el review, ni sin esas
skills leidas. Un `changes_requested` se sella igual.

## 3. Lee el acta tu mismo

Cuando vuelva, abre `docs/review-$ARGUMENTS[0].md`. El veredicto del subagente es un
autoinforme, igual que la evidencia del implementer. Antes de sellar:

- cada fila cita un `archivo:linea` que **existe** y dice lo que la fila afirma;
- las citas salen del arbol de la feature, no de la raiz parada en integracion;
- hay una fila por CADA AC del spec, sin AC mudos;
- la seccion `## Normas auditadas` tiene una fila por norma del briefing (`si`/`no`, resultado y cita o motivo): `gate.py revision` no sella sin ella, ni sella `approved` con una fila bloqueante o mayor, ni un `no` en una norma de `MATERIAS DETECTADAS`, ni un `si` cuya referencia el revisor no leyo con el comando del briefing, ni una norma con skills de libro (`construccion`, `diseno`, `patrones`) en `si` sin TODAS las skills de libro de esa norma leidas (las marcadas `[exigida, norma <id>]` en el briefing: 10 de `construccion`, 4 de `diseno`, 5 de `patrones`). Si falta algo, devuelvelo al revisor: no completes la fila ni corras tu la consulta para destrabar el sello;
- si el briefing mostro `ALERTAS AUTOMATICAS DE SEGURIDAD (OWASP)` (secretos A07:2025 o dependencias tocadas A03:2025), el acta verifica que no queden secretos y que el comando `stack.py auditar --repo <repo> --feature $ARGUMENTS[0]` de la alerta salio en verde (exit 0): `close` exige esa auditoria registrada;
- si el briefing mostro `ALERTAS AUTOMATICAS DE GUARDRAILS DETERMINISTAS` o `ALERTAS DE FEATURE MAP Y FEEDBACK LOOP`, el acta los clasifica (bloqueante/mayor) y exige resolverlos antes de aprobar.

Si una fila no aguanta, no selles: devuelve el hallazgo.

Las `## Observaciones` (menores e info) no abren ronda ni ficha. Antes de cerrar:
las de esta feature que no cambian un AC se arreglan en la rama; las de otra
feature abierta se anotan ahi (`hallazgo.py anotar --feature <id>`); el resto, en
el proyecto (`hallazgo.py anotar`). Una ficha nueva la decide el usuario
(`references/hallazgos.md`).

## 4. Sella

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/gate.py" revision --feature $ARGUMENTS[0] --veredicto approved|changes_requested|blocked
```

El script estampa la firma completa (veredicto · fecha ISO · autor · `estampado
por gate.py revision`). Un `Revisado: approved - ok` tipeado a mano NO cuenta, y
el gate de cierre lo rechaza.
