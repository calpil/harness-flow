# Playbook: feature

Comportamiento nuevo, visible para un usuario o para otro sistema. Nace de una candidata `F-n` del PRD.

## Spec (leader)
- `## Objetivo y cambio minimo`: qué cambia y para quién, y el cambio más chico que lo logra.
- Cada AC describe un resultado observable, con su costura y el comando que lo verifica.
- Un endpoint lleva un AC `[negativo]`: qué pasa cuando no debe funcionar.
- Si hay dos diseños posibles y no se sabe cuál conviene, se anota en `## Decisiones abiertas` (`- DA-1: ...`). El spec no se aprueba hasta resolverla con la arena o con una decisión del usuario.
- Si toca más de un servicio: `## Diseno` (interfaces, dependencias, alternativa descartada) y el interrogatorio (`interrogar.py`).
- Una guarda de regresión se marca `[invariante]`; un AC de rendimiento, `[rendimiento]`.
- Lo que no entra va en `## Fuera de alcance`.

## Implementación (implementer)
1. Lee el brief y la lista de AC. Sella la lista de tests antes de escribir código (modo pair).
2. Lee la skill `add-feature` del stack del repo (y `add-api-endpoint` si hay un endpoint): dice dónde va cada pieza.
3. Por cada AC, empezando por el más chico: test en rojo, código mínimo para el verde y refactor con todo en verde. `verify` comprueba el rojo sobre la base.
4. Una decisión que el spec no cubre se anota con `decision.py anotar`.
5. Deja en `docs/impl-<id>.md` la evidencia de cada AC con `archivo:línea`.
6. Corre `relleno.py check --feature <id>` y limpia lo que encuentre antes de pedir el review.

## Review (revisor)
- Cada AC con su `archivo:línea` y un veredicto propio.
- El diseño respeta las decisiones del SDD que el spec dice aplicar.
- Una interfaz, una fábrica o una capa nueva necesita un eje de variación real.
- El código quedó donde dice la skill `architecture-review` del stack.
- Cada decisión que se aparta del spec o del SDD (`DI-n`) tiene respuesta en el review.

## Cierre (cierre)
- Antes de cerrar, la rama trae la base al día en los archivos que comparte (`enjambre.py base --feature <id>`).
- `gate.py verify` corre los AC en el worktree; `close` integra a la rama destino; postmerge busca rojos nuevos.
- Si salió algo que no estaba previsto, va como hallazgo o lección.
