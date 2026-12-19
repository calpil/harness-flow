---
name: principios-enfoque
description: "Usar en harness-flow al redactar el PRD o el SDD (rol producto) y al escribir o enmendar un spec (rol leader): decir el objetivo y el cambio minimo, elegir el tipo de tarea y su playbook, decidir con evidencia y cuestionar el diseno antes de construir."
---

# Principios de enfoque: antes de construir

Esta skill dice cómo se piensa una tarea antes de escribir su spec. No reemplaza las skills de libro del paso (`code-complete-prerrequisitos`, `pragmatic-programmer-requisitos-y-enfoque`): ellas dicen qué debe traer un requisito; esta dice cómo se llega a él.

## Cuándo se carga

- Vas a redactar el PRD, el SDD o un spec, o a enmendar uno aprobado.
- La feature tiene playbook (`rules.require_playbook`): `gate.py revision` exige esta skill leída. Léela con `normas.py --ref principios-enfoque --completa --feature <id>`, que registra la lectura.

## Reglas del paso

1. **A fondo antes que rápido.** Antes de proponer nada, lee el brief (`contexto.py brief`), el código que vas a tocar y lo que el grafo dice que depende de él. Un spec escrito sin leer el código describe un sistema que no existe.
2. **Objetivo y cambio mínimo.** Escribe en `## Objetivo y cambio minimo` qué cambia y para quién, en una frase, y cuál es el cambio más chico que lo logra. Si no cabe en dos o tres líneas, son dos features.
3. **El tipo manda el método.** Elige el tipo (`feature`, `bug`, `refactor`, `task`, `normalizacion`, `investigacion`) y sigue su playbook (`playbook.py --tipo <tipo> --paso leader`). Un bug no se especifica como una feature, y una pregunta no se responde con código integrado.
4. **Lo que se puede correr, se corre.** Si hay dos diseños y la diferencia se puede medir, anótala en `## Decisiones abiertas` y resuélvela con la arena (`arena.py`). Lo que no se puede medir se le pregunta al usuario, con las alternativas a la vista.
5. **Reversible primero.** Prefiere la decisión que se puede deshacer. Una irreversible (esquema de datos, contrato público, proveedor) va al SDD como `D-n`, con la alternativa descartada.
6. **Diseña antes de cruzar.** Si la feature toca más de un servicio, escribe `## Diseno` con las interfaces, las dependencias y la alternativa descartada, usando la norma del stack de cada repo y las skills `design-patterns-cuando-entra-un-patron` y `code-complete-prerrequisitos`.
7. **Deja que lo cuestionen.** Un diseño que cruza servicios o trae decisiones abiertas pasa por el interrogatorio (`interrogar.py`) antes de aprobarse. Una objeción se responde cambiando el spec o diciendo por qué no aplica.

## Checklist

- [ ] El objetivo dice qué cambia y para quién, sin nombrar la solución.
- [ ] El cambio mínimo es de verdad el más chico: nada "ya que estamos".
- [ ] El tipo de la feature es el que corresponde, y el spec trae lo que su playbook pide.
- [ ] Cada decisión abierta está resuelta con una corrida o con una respuesta del usuario.
- [ ] Lo irreversible está en el SDD con su alternativa descartada.
- [ ] Si cruza servicios: `## Diseno` nombra interfaces, dependencias y la alternativa descartada.
- [ ] El interrogatorio no deja objeciones bloqueantes sin respuesta.
