# Actividad: seguimiento de un PR

Acompañar un pull request o merge request abierto hasta que se integre o se cierre.

## Cada vuelta

1. Mira el estado: CI, conflictos con la base y comentarios nuevos. Empieza por lo que bloquea el merge.
2. **CI en rojo:** lee el log del job que falló antes de tocar nada. Reprodúcelo en local. Si el rojo no es de este cambio (un test inestable, la base rota), dilo con la evidencia y no lo tapes con un reintento.
3. **Conflictos:** trae la base a la rama y resuelve entendiendo los dos lados. Después de resolver, corre de nuevo los AC: un conflicto resuelto es código nuevo.
4. **Comentarios:** responde cada uno. Si pide un cambio dentro del alcance, hazlo en un commit aparte y di cuál. Si lo pedido cambia el spec, es una enmienda (`gate.py enmienda`), no un commit más.
5. Después de cada cambio, `gate.py verify` de nuevo. Un review sellado antes del cambio ya no habla de este código.

## Límites

- No hagas force-push a una rama que otra persona está revisando sin avisar.
- No integres el PR: integrar es del usuario, o de `gate.py close` cuando la feature es del arnés.
- Si el PR lleva dos rondas sin acercarse, para y cuéntale al usuario qué está trabado.
