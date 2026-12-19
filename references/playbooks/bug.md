# Playbook: bug

Algo que funcionaba, o debía funcionar, falla. No nace del PRD.

## Spec (leader)
- `## Objetivo y cambio minimo`: qué cambia y para quién, y el cambio más chico que lo logra.
- Describe el síntoma, la entrada que lo dispara y el resultado correcto.
- Un AC `[reproduccion]` con un comando que hoy falla por el bug, por ejemplo el test que lo captura: `- AC-1 [costura: servicio] [reproduccion]: un email con espacios inicia sesion. \`verificar: pytest tests/test_login.py -k espacios\``.
- Los demás AC fijan el comportamiento correcto alrededor del arreglo.

## Implementación (implementer)
1. Lee la skill `debug-targeted` del stack del repo: dice cómo aislar una falla en ese stack.
2. Escribe primero el test de reproducción y míralo fallar. Pega el comando y la salida en `## Reproduccion` de `docs/impl-<id>.md`.
3. Busca la causa por hipótesis: una hipótesis, un experimento que la confirme o la descarte. No parchees el síntoma.
4. Haz el arreglo mínimo que ataca la causa. El test de reproducción pasa.
5. Busca el mismo error en lugares parecidos. Si aparece fuera del alcance, anótalo como hallazgo.
6. Corre `relleno.py check --feature <id>` antes de pedir el review.

## Review (revisor)
- El arreglo ataca la causa, no el síntoma.
- Si se revierte el arreglo, el test de reproducción vuelve a fallar.
- El diff no trae cambios ajenos al bug.

## Cierre (cierre)
- Antes de cerrar, la rama trae la base al día en los archivos que comparte (`enjambre.py base --feature <id>`).
- `verify` corre el AC `[reproduccion]` dos veces: con los tests de la rama sobre el código de la base, donde debe fallar, y en la rama, donde debe pasar. Si en la base no falla, el test no reproduce el bug.
- `close` exige la sección `## Reproduccion` con evidencia verificable.
- La lección del bug queda escrita (`--leccion`).
