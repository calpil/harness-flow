---
name: principios-revision
description: "Usar en harness-flow al revisar el diff de una feature (rol revisor): evidencia y no confianza, el test falla sin el cambio, el cambio es el minimo, las decisiones que se apartan tienen respuesta y el relleno no pasa."
---

# Principios de revisión: al auditar el diff

Esta skill dice con qué actitud se revisa. El briefing (`revision.py --briefing`) manda sobre el formato del acta y el veredicto por AC; las skills de revisión de los libros dicen qué mirar en el código.

## Cuándo se carga

- Eres el revisor aislado y vas a auditar el diff contra el spec.
- La feature tiene playbook: `gate.py revision` exige esta skill leída (`normas.py --ref principios-revision --completa --feature <id>`).

## Reglas del paso

1. **Evidencia, no confianza.** No des por cumplido un AC porque la evidencia lo dice: abre el `archivo:línea` y, si hay comando, córrelo. Lo que no pudiste comprobar se escribe como no comprobado.
2. **El test falla sin el cambio.** Para cada test nuevo, pregúntate qué línea del arreglo lo hace pasar. Si no la encuentras, el test no prueba nada. `gate.py verify` lo mide sobre la base; tú miras que el test afirme lo que el AC pide.
3. **El cambio es el mínimo.** Lo que el spec no pide, sobra: una abstracción sin segundo uso, una opción que nadie configura, un archivo tocado de paso. Pídelo fuera.
4. **El tipo se respeta.** Un bug ataca la causa y no trae cambios ajenos. Un refactor no cambia comportamiento. Una investigación no integra código. El briefing trae la parte del playbook que te toca.
5. **Cada repo, su norma.** El código quedó donde la norma del stack dice, no en una carpeta inventada. Lee la skill del stack que el briefing nombra (`architecture-review`, `security-review`, `dependency-review`).
6. **Las decisiones se responden.** El briefing lista las decisiones de implementación. Por cada una que se aparta del spec o del SDD, el review dice si se acepta y por qué, nombrándola (`DI-n`).
7. **El relleno no pasa.** Si el briefing trae relleno pendiente, va como hallazgo: un `approved` no se sella con eso.

## Checklist

- [ ] Abriste cada `archivo:línea` citado y corriste los comandos que pudiste.
- [ ] Cada test nuevo afirma lo que su AC pide, y depende del cambio.
- [ ] No hay abstracción, opción ni archivo tocado que el spec no pida.
- [ ] El diff respeta lo que el playbook del tipo dice para el revisor.
- [ ] El código está donde la norma del stack de ese repo dice.
- [ ] Cada decisión que se aparta (`DI-n`) tiene tu respuesta en el review.
- [ ] No queda relleno sin limpiar o declarar.
