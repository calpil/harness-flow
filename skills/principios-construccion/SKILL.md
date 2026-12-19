---
name: principios-construccion
description: "Usar en harness-flow al implementar una feature (rol implementer), en cualquier tipo de tarea: rojo antes que verde, un cambio a la vez, reusar lo que el stack ya trae, probar sobre lo real, no dejar relleno y anotar las decisiones."
---

# Principios de construcción: mientras implementas

Esta skill dice cómo se avanza mientras se escribe el código. Las skills de libro del paso dicen cómo se escribe cada pieza; las del stack, dónde va cada cosa en ese repo.

## Cuándo se carga

- Vas a implementar una feature con spec aprobado, en modo pair o delegado.
- La feature tiene playbook: `gate.py revision` exige esta skill leída (`normas.py --ref principios-construccion --completa --feature <id>`).

## Reglas del paso

1. **Rojo antes que verde.** Cada AC con comando empieza con su test fallando. `gate.py verify` lo comprueba: corre el comando con tus tests sobre el código de la base, y ahí tiene que fallar. Un test que pasa sin tu cambio no prueba tu cambio. Una guarda de regresión se marca `[invariante]`.
2. **Un cambio a la vez.** Un paso, los tests en verde, un commit. Si aparecen dos cambios mezclados, sepáralos antes de seguir.
3. **Primero lo que ya existe.** Antes de crear un módulo, busca en el grafo y en el repo. Usa la skill del stack para el tipo de tarea (`add-feature`, `debug-targeted`, `architecture-review`…): el brief dice cuál y cómo leerla.
4. **Borra antes que agregar.** Si el cambio se puede lograr quitando código o usando lo que hay, eso gana. Una capa, una interfaz o una opción nueva necesita un motivo de hoy.
5. **Funciona cuando lo viste funcionar.** Corre el comando del AC y mira la salida. Para un endpoint o una pantalla, ejercítalo de verdad. "Debería andar" no es evidencia.
6. **Sin relleno.** Nada de código comentado, rastros de depuración, TODO sin ficha ni comentarios que repiten el código. `relleno.py check` lo mide y `gate.py revision` no aprueba con hallazgos pendientes.
7. **Anota lo que decides.** Una decisión que el spec no cubre se anota con `decision.py anotar`. Si se aparta del spec o del SDD, dilo con `--se-aparta`: el revisor tiene que responder por ella.
8. **Fuera del alcance, fuera del diff.** Lo que encuentres roto y no sea de esta feature va como hallazgo (`hallazgo.py anotar`), no como un arreglo de paso.

## Checklist

- [ ] Cada AC con comando falló antes de escribir el código que lo pone en verde.
- [ ] Cada commit deja los tests en verde y hace una sola cosa.
- [ ] Leíste la skill del stack que el brief nombra para este tipo de tarea.
- [ ] No hay módulo, capa ni opción nueva sin un uso de hoy.
- [ ] Corriste cada comando de AC y pegaste la evidencia con `archivo:línea`.
- [ ] `relleno.py check --feature <id>` sale limpio, o lo que queda está declarado con motivo.
- [ ] Las decisiones que se apartan del spec o del SDD están anotadas.
- [ ] El diff no trae cambios ajenos a la feature.
