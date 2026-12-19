# Playbook: investigacion

Responder una pregunta antes de decidir: qué librería usar, por qué algo es lento, si una integración es posible. Entrega conocimiento, no código integrado.

## Spec (leader)
- `## Objetivo y cambio minimo`: qué cambia y para quién, y el cambio más chico que lo logra.
- `## Pregunta`: una sola pregunta, concreta.
- Qué evidencia basta para darla por respondida y cuánto tiempo se le dedica.
- Los AC hablan del informe, por ejemplo: "el informe compara A y B con mediciones del mismo escenario".

## Implementación (implementer)
1. Los experimentos van en la arena (`arena.py`) o en ramas aparte. La rama `spike/` solo lleva el informe.
2. Escribe `docs/investigacion-<id>.md` con `## Pregunta`, `## Respuesta` y `## Evidencia`: comandos, mediciones y enlaces que alguien pueda repetir. Si hay recomendación, va en `## Recomendacion`.
3. Lo que no se pudo verificar se dice como no verificado.
4. Corre `relleno.py check --feature <id>` antes de pedir el review.

## Review (revisor)
- La respuesta contesta la pregunta del spec, no otra.
- Cada afirmación tiene su evidencia o está marcada como no verificada.

## Cierre (cierre)
- `revision` y `verify` exigen el informe con sus tres secciones y un diff que solo toque `docs/` (y `harness/`).
- `close` integra solo el informe. Si la respuesta pide construir algo, eso es una feature nueva.
