# Actividad: incidente en producción

Algo está fallando para usuarios reales ahora. El orden cambia: primero se detiene el daño, después se entiende, después se arregla.

## Mientras dura

1. **Mitiga primero.** Vuelve a la versión anterior, apaga el flag o desvía el tráfico. La mitigación la decide y la ejecuta el usuario, o el agente con su OK explícito.
2. **No arregles en caliente sin rastro.** Un cambio directo en producción se anota en el momento: qué, quién y cuándo.
3. **Guarda la evidencia antes de que se pierda:** logs, métricas, el request que falla y la versión desplegada.
4. Avisa a quien corresponda con lo que se sabe y lo que no. No des una causa hasta tenerla.

## Después

5. Da de alta el bug (`add.py --kind bug`) con el síntoma y la entrada que lo dispara. Sigue su playbook: un test que lo reproduce, la causa y el arreglo mínimo.
6. Escribe qué pasó en orden, con horas: qué se vio, qué se hizo y qué lo resolvió. Sin culpables: se busca qué permitió la falla.
7. Lo que habría evitado o acortado el incidente va como hallazgo (`hallazgo.py anotar`) o como lección del bug: una alerta que faltó, un test, un guardrail.
