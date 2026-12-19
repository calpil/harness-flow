# Actividad: entrega

Llevar a un ambiente lo que ya está integrado: cortar una versión y desplegarla. No es una feature: no tiene spec ni AC propios.

## Antes

1. Lista qué entra: las features cerradas desde la última entrega, con su `merge_commit`. Lo que no cerró por `gate.py close` no entra.
2. Comprueba que la rama de entrega está en verde ahora, no ayer: la suite completa y el postmerge de la última feature.
3. Lee la skill `prepare-release` del stack de cada repo que se entrega (`normas.py --ref stack:<stack>/prepare-release --completa`). Dice los pasos de ese stack: versión, changelog, imagen y migraciones.
4. Escribe cómo se revierte: qué versión vuelve, qué migración se deshace y cuáles no se pueden deshacer.

## Durante

5. Las migraciones van primero y en forma compatible con la versión que está corriendo (Expand-Contract).
6. Un ambiente a la vez. Producción la despliega una persona, o el agente con el OK explícito del usuario para esa entrega.
7. No mezcles una entrega con un arreglo: si aparece un bug, la entrega se detiene y el arreglo sigue su playbook de bug.

## Después

8. Mira lo que la entrega debía cambiar, sobre el ambiente real: la ruta, el endpoint o el job.
9. Deja anotado qué versión quedó, en qué ambiente y cuándo.
10. Si algo salió distinto de lo esperado, va como hallazgo o como incidente.
