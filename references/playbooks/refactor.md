# Playbook: refactor

Cambiar la estructura sin cambiar lo que el código hace: nombres, módulos que se dividen o se juntan, duplicación que se elimina. Si cambia el comportamiento, es una `feature` o un `bug`.

## Spec (leader)
- `## Objetivo y cambio minimo`: qué cambia y para quién, y el cambio más chico que lo logra.
- Uno o más AC `[invariante]` con los comandos que prueban el comportamiento actual: la suite existente o tests de caracterización. `- AC-1 [invariante]: la API responde igual que antes. \`verificar: go test ./...\``.
- Un AC estructural dice qué queda distinto, por ejemplo qué archivo se divide y en cuáles.
- Lo que no se toca queda en `## Fuera de alcance`.

## Implementación (implementer)
1. Lee la skill `architecture-review` del stack del repo: dice a qué estructura tiene que llegar el código.
2. Corre los invariantes antes de tocar nada. Si una parte no tiene cobertura, escribe tests de caracterización primero, en un commit aparte.
3. Avanza en pasos chicos, cada uno con los invariantes en verde.
4. No mezcles cambios de comportamiento: si aparece uno necesario, va como hallazgo o como otra feature.
5. Corre `relleno.py check --feature <id>` antes de pedir el review.

## Review (revisor)
- El comportamiento observable no cambió: firmas públicas, respuestas y efectos.
- Los tests existentes no se debilitaron ni se borraron para que pasen.

## Cierre (cierre)
- Antes de cerrar, la rama trae la base al día en los archivos que comparte (`enjambre.py base --feature <id>`).
- `verify` corre cada AC `[invariante]` en la base y en la rama, y debe pasar en las dos. Si no pasa en la base, no mide el comportamiento existente.
