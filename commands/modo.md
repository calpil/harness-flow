---
description: Modo guia de harness-flow — para una feature y un paso arma el objetivo y el cambio minimo, la lista de tareas del playbook del tipo, las skills que tocan (stack, principios y libros) y lo que el gate va a rechazar.
argument-hint: <id-feature> [paso]
model: claude-opus-5-6
effort: high
---

# harness-flow: modo guía

Ordena el trabajo de una feature antes de empezar un paso. No reemplaza a `/harness-flow:spec`,
`/harness-flow:implementar`, `/harness-flow:review` ni `/harness-flow:cierre`: te dice qué toca
dentro de cada uno según el tipo de tarea.

Argumentos recibidos: `$ARGUMENTS`. La feature es `$ARGUMENTS[0]`; el paso (`leader`,
`implementer`, `revisor` o `cierre`) es `$ARGUMENTS[1]` y, si falta, se deduce del estado.

> **Shell.** Cada llamada Bash abre un shell nuevo: `$PY` y `$H` no sobreviven,
> asi que el bootstrap va pegado a cada comando, siempre. Los bloques de abajo
> usan bash (macOS, Linux, WSL, y Windows con Git for Windows). En **Windows sin
> Git for Windows la tool Bash es PowerShell**: ahi el interprete se llama
> `python` y el prefijo equivalente es
> `python "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --powershell | Invoke-Expression`,
> invocando despues con `& $PY ...`. Detalle en `references/claude.md`.

## 1. Si todavía no hay feature

Di en una frase qué cambia y para quién, y cuál es el cambio más chico que lo logra. Con eso
elige el tipo:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/playbook.py" lista
```

Una ficha nueva es decisión del usuario: muéstrale el objetivo, el cambio mínimo y el tipo que
propones, y solo con su sí dala de alta con `add.py --kind <tipo>`. Para una actividad que no es
una feature (entrega, seguimiento de un PR, optimización, incidente), lee su playbook con
`playbook.py --actividad <nombre>` y síguelo.

## 2. La guía del paso

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/modo.py" --feature $ARGUMENTS[0]
```

Con el paso explícito, agrega `--paso <paso>` al mismo comando.

De la salida:

1. **Objetivo y cambio mínimo.** Repíteselo al usuario antes de empezar. Si el spec no lo dice,
   es lo primero que se escribe.
2. **Lista de tareas.** Copia los pasos del playbook a tu lista de tareas y síguelos en orden.
3. **Skills del paso.** Lee cada una con el comando que trae: la del stack de cada repo de la
   feature, la de principios y las de libro. El comando registra la lectura, y `gate.py revision`
   la exige en los proyectos con `rules.require_playbook`.
4. **Lo que el gate va a rechazar hoy.** Resuélvelo antes de llegar al gate.

## 3. Lo que el paso puede pedir

- **Dos diseños y no se sabe cuál conviene** (paso leader): anótalo en `## Decisiones abiertas`
  y resuélvelo corriendo las alternativas con `arena.py` (`references/metodo-de-trabajo.md`).
- **La feature cruza servicios o trae decisiones abiertas** (paso leader): escribe `## Diseno` y
  lanza el interrogatorio. Usa la tool `Agent` con un subagente aislado y pásale completa la
  salida de:

  ```bash
  eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/interrogar.py" briefing --feature $ARGUMENTS[0]
  ```

  El subagente escribe `docs/interrogatorio-<id>.md`. Tú respondes cada objeción: cambias el
  spec, o dices por qué no aplica. No respondas por él ni borres objeciones.
- **Una decisión que el spec no cubre** (paso implementer): anótala con `decision.py anotar`. Si
  se aparta del spec o del SDD, dilo con `--se-aparta`.
- **Antes de pedir el review:** `relleno.py check --feature <id>`, y `impacto.py --feature <id>` para saber por qué
  archivos fuera del diff va a tener que responder el review.
- **Si pausas la feature o cambias de máquina:** deja la nota de relevo (`relevo.py dejar --feature <id> --hecho "..."
  --sigue "..."`). `worktree.py liberar` la exige.
- **Antes de cambiar código que no escribiste:** `porque.py <archivo>` dice qué features lo tocaron y qué se decidió.
- **Un AC de rendimiento** se trabaja con `optimizar.py`; **uno visual**, con imágenes base y `paridad.py`.
- **Pagos, cobros o folios:** es dominio crítico. El spec declara `## Propiedades` y un AC `[formal]` las comprueba
  (`formal.py guia`).

## 4. Autonomía del proyecto

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/autonomia.py" estado
```

Dice el nivel del proyecto (asistido, supervisado o autónomo) y qué falta para el siguiente. El nivel sube y baja
solo con los cierres. En **supervisado** y en **autónomo**, antes de aprobar un spec lanza un subagente aislado con la
salida completa de `autonomia.py briefing --feature <id>`; él escribe `docs/aprobacion-<id>.md`. Solo en nivel
**autónomo**, fuera del dominio crítico y con ese veredicto en `aprobar`, el spec se aprueba con
`gate.py approve-spec --feature <id> --autonomo`. En cualquier otro caso, aprueba el usuario con `--yes`.

Nunca pases tú `--yes` a `gate.py close`: integrar a la rama base lo decide siempre una persona.

## Límites

- Aprobar un spec, decidir una `DA-n` sin arena y dar de alta una ficha son del usuario.
- La guía no sella nada: los gates siguen siendo `gate.py`.
