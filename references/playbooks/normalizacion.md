# Playbook: normalizacion

Llevar código heredado a la norma de arquitectura del stack: la Feature #0 o las cuotas de normalización del trinquete.

## Spec (leader)
- `## Objetivo y cambio minimo`: qué cambia y para quién, y el cambio más chico que lo logra.
- Nombra las unidades a normalizar tal como las cuenta `arquitectura.py check`.
- Los comportamientos que no deben cambiar van como AC `[invariante]`, igual que en un refactor.

## Implementación (implementer)
1. `arquitectura.py check --feature <id>` muestra lo heredado y dónde debería vivir. La skill `architecture-review` del stack dice la estructura destino.
2. Mueve por unidad, con los tests en verde después de cada movimiento.
3. La cuenta de heredados tiene que bajar. Un archivo nuevo fuera de la norma la hace subir.
4. Corre `relleno.py check --feature <id>` antes de pedir el review.

## Review (revisor)
- El código quedó donde la norma del stack dice, no en una carpeta nueva inventada.
- No hay cambios de comportamiento mezclados con los movimientos.

## Cierre (cierre)
- Antes de cerrar, la rama trae la base al día en los archivos que comparte (`enjambre.py base --feature <id>`).
- `close` mide el trinquete: lo heredado no crece, y una normalización que no mejora nada no cierra.
