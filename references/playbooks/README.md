# Playbooks por tipo de tarea

Cada feature tiene un tipo (`add.py --kind`). El tipo decide qué pasos sigue cada rol y qué exige el gate, además del flujo general (spec aprobado, evidencia, review aislado, verify y close).

| Tipo | Cuándo | Rama | Lo que el gate exige por el tipo |
| --- | --- | --- | --- |
| [`feature`](feature.md) | Comportamiento nuevo para un usuario o un sistema | `feature/` | Cada AC con comando falla sobre la base con los tests de la rama (TDD en rojo) |
| [`bug`](bug.md) | Algo que funcionaba, o debía funcionar, falla | `bugfix/` | Un AC `[reproduccion]` que falla sobre la base y pasa en la rama; TDD en rojo en los demás AC |
| [`refactor`](refactor.md) | Cambiar la estructura sin cambiar lo que el código hace | `refactor/` | Un AC `[invariante]` que pasa en la base y en la rama |
| [`task`](task.md) | Trabajo técnico sin comportamiento nuevo: configuración, dependencias, CI | `feature/` | Solo lo común a todos los tipos |
| [`normalizacion`](normalizacion.md) | Llevar código heredado a la norma del stack | `feature/` | El trinquete de arquitectura: lo heredado no crece y la normalización baja algo |
| [`investigacion`](investigacion.md) | Responder una pregunta antes de decidir | `spike/` | `## Pregunta` en el spec; informe con pregunta, respuesta y evidencia; el diff solo toca `docs/` |

Común a todos los tipos, en un proyecto con `rules.require_playbook`:
- el spec dice `## Objetivo y cambio minimo`;
- si la feature cruza servicios, trae `## Diseno` y el interrogatorio respondido;
- una decisión abierta (`DA-n`) se resuelve con la arena o con el usuario antes de aprobar;
- un AC `[invariante]` pasa en la base; uno `[rendimiento]` trae su medición de antes y después y el registro de `optimizar.py`; uno `[visual]` deja sus capturas dentro del umbral;
- una feature de dominio crítico (pagos, cobros, folios) declara `## Propiedades` y las comprueba con un AC `[formal]`;
- el review responde por el código fuera del diff que depende de lo cambiado (`## Radio de impacto`);
- un `approved` no se sella con relleno pendiente, con la base atrasada en archivos compartidos, con una decisión que se aparta sin respuesta, ni sin las skills del playbook leídas (la del stack de cada repo y las de principios).

El detalle de cada mecanismo está en [`../metodo-de-trabajo.md`](../metodo-de-trabajo.md).

## Actividades

No son tipos de feature: no tienen spec propio. Se leen con `playbook.py --actividad <nombre>`.

| Actividad | Cuándo |
| --- | --- |
| [`entrega`](actividades/entrega.md) | Cortar una versión y desplegarla |
| [`seguimiento-pr`](actividades/seguimiento-pr.md) | Acompañar un PR abierto hasta que se integre |
| [`optimizacion`](actividades/optimizacion.md) | Mejorar un número de rendimiento, midiendo antes y después |
| [`incidente`](actividades/incidente.md) | Algo falla en producción ahora |
| [`diagnostico-proceso-vivo`](actividades/diagnostico-proceso-vivo.md) | Un proceso que corre se comporta mal: se diagnostica mirándolo, sin arreglar |
| [`diagnostico-traza`](actividades/diagnostico-traza.md) | Hay un perfil o una traza de un problema que ya pasó |
| [`prototipo`](actividades/prototipo.md) | Construir algo desechable para responder una pregunta de diseño |

`modo.py --feature <id>` arma la guía de un paso: objetivo, lista de tareas del playbook, skills y lo que el gate va a rechazar.
