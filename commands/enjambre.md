---
description: Enjambre de harness-flow — lista las features que pueden avanzar en paralelo sin compartir servicio, las implementa con un subagente por feature en worktrees separados y avisa si dos ramas en curso cambian los mismos archivos.
argument-hint: [max-features]
model: claude-opus-5-5
effort: high
---

# harness-flow: enjambre

Varias features a la vez, cada una en su worktree y con su flujo completo. El paralelismo no
salta ningún gate: cada feature necesita su spec aprobado, su evidencia, su review aislado, su
verify y su close.

Argumentos recibidos: `$ARGUMENTS`. El máximo de features por ola es `$ARGUMENTS[0]` (sin él,
todas las que no chocan).

> **Shell.** Cada llamada Bash abre un shell nuevo: `$PY` y `$H` no sobreviven,
> asi que el bootstrap va pegado a cada comando, siempre. Los bloques de abajo
> usan bash (macOS, Linux, WSL, y Windows con Git for Windows). En **Windows sin
> Git for Windows la tool Bash es PowerShell**: ahi el interprete se llama
> `python` y el prefijo equivalente es
> `python "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --powershell | Invoke-Expression`,
> invocando despues con `& $PY ...`. Detalle en `references/claude.md`.

## 1. El plan

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/enjambre.py" plan
```

Con un máximo, agrega `--max <n>`. La salida trae:

- **en curso:** lo que ya está tomado y qué servicios ocupa;
- **ola 1:** las features con spec aprobado y sin dependencias pendientes que no comparten
  servicio entre sí ni con lo que está en curso;
- **olas siguientes** y **esperan**, con el motivo de cada una.

Muéstrale el plan al usuario y pregúntale qué features de la ola 1 arranca. Lanzar varios
subagentes gasta tokens en proporción: es su decisión.

## 2. Una feature, un worktree, un subagente

Por cada feature que el usuario aprobó, arranca su worktree (modo delegado: lo decide el usuario)
y lanza un subagente implementer con su contexto completo, como hace `/harness-flow:implementar
<id> --delegado`. Lanza los de una misma ola en un solo mensaje para que corran a la vez.

Usa la tool `Agent` con `subagent_type: "harness-flow:implementer"` y `effort` con el nivel que
corresponda a la feature, nunca `model`. El prompt de cada uno lleva la ruta del spec, la del
worktree y la salida completa de:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/contexto.py" brief --feature <id>
```

No le pases a un subagente el trabajo de otro, ni les pidas que se coordinen entre sí: cada uno
ve solo su feature.

## 3. Mientras corren y al volver

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/enjambre.py" choques
```

Si dos ramas cambian los mismos archivos, la que cierre segunda trae la base a su rama
(`git merge <rama base>` en su worktree), repite verify y su review mira de nuevo esos archivos.
`gate.py revision` lo exige en los proyectos con `rules.require_playbook`.

Cuando un subagente termina, contrasta su evidencia como en `/harness-flow:implementar` y sigue
con `/harness-flow:review <id>` y `/harness-flow:cierre <id>`, una feature a la vez: el cierre no
se paraleliza.
