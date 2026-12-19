# Actividad: prototipo desechable

Construir algo rápido para responder una pregunta de diseño o de factibilidad. El prototipo se tira: lo que queda es la respuesta.

## Antes

1. Escribe la pregunta que el prototipo responde y qué resultado la contesta. Sin pregunta, es una feature sin spec.
2. Ponle un límite de tiempo. Si se acaba sin respuesta, esa es la respuesta: es más difícil de lo que se creía.
3. Si la pregunta es cuál de dos diseños conviene, usa la arena (`arena.py`): un worktree por alternativa y el mismo comando en todas.

## Durante

4. Trabaja en una rama aparte o en un worktree de arena, nunca en la rama de una feature.
5. Salta todo lo que no responde la pregunta: manejo de errores, tests, estilo. Lo que sí importa es que la medición sea honesta.
6. Anota lo que descubras que el diseño real tendrá que resolver.

## Después

7. Escribe la respuesta con su evidencia. Si viene de una arena, `arena.py decidir` la deja registrada.
8. Borra el prototipo, o déjalo en su rama sin integrar. El código de un prototipo no entra por la puerta de atrás: lo que se construye de verdad es una feature, con su spec y sus tests.
