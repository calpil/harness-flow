# Playbook: task

Trabajo técnico que no agrega comportamiento para el usuario ni arregla un bug: configuración, dependencias, CI, scripts, documentación técnica.

## Spec (leader)
- `## Objetivo y cambio minimo`: qué cambia y para quién, y el cambio más chico que lo logra.
- Un AC por resultado verificable: el pipeline pasa, la dependencia queda en la versión X, el script hace Y.
- Si sube una dependencia, un AC dice cómo se comprueba que nada se rompió.

## Implementación (implementer)
1. Haz el cambio acotado a lo que dice el spec.
2. Si toca dependencias, lee la skill `dependency-review` del stack y corre la auditoría de dependencias del cierre antes de pedir el review.
3. Corre `relleno.py check --feature <id>` antes de pedir el review.

## Review (revisor)
- El cambio no se sale de lo que pide el spec.
- Una configuración nueva no trae secretos ni valores de un ambiente en otro.

## Cierre (cierre)
- Antes de cerrar, la rama trae la base al día en los archivos que comparte (`enjambre.py base --feature <id>`).
- El flujo general: verify, close y postmerge.
