---
name: principios-entrega
description: "Usar en harness-flow al cerrar una feature (verify, close, postmerge) y al preparar una entrega: verde medido y no declarado, base al dia antes de integrar, entrega chica y reversible, dejar limpio y escribir lo aprendido."
---

# Principios de entrega: al cerrar

Esta skill dice cómo se termina. Las skills de libro del cierre (`code-complete-integracion-y-cambio`, `pragmatic-programmer-automatizacion-y-entrega`) cubren integración y automatización; la skill `prepare-release` del stack, los pasos de ese repo.

## Cuándo se carga

- Vas a correr `gate.py verify`, `gate.py close` o el chequeo postmerge, o a preparar una entrega.
- La feature tiene playbook: `gate.py revision` exige esta skill leída (`normas.py --ref principios-entrega --completa --feature <id>`).

## Reglas del paso

1. **Verde medido.** El verde es la salida de `gate.py verify` de ahora, sobre el árbol de la feature. Uno de ayer, o de otra rama, no cuenta.
2. **Base al día.** Si la rama base cambió archivos que tu feature también cambia, trae la base a tu rama (`git merge <rama base>` en el worktree) y repite verify antes del review y del cierre. `gate.py revision` no aprueba un review hecho sobre una base vieja en esos archivos; `enjambre.py base --feature <id>` dice cuáles son.
3. **Chico y reversible.** Cierra una feature a la vez y sabe cómo se revierte: qué commit, qué migración, qué flag. Si no se puede revertir, dilo antes de integrar.
4. **Mira el después.** El merge no termina el trabajo: el postmerge busca rojos nuevos. Un rojo nuevo es tuyo hasta que pruebes lo contrario.
5. **Deja limpio.** Quita lo que abriste: worktrees y ramas de arena (`arena.py limpiar`), flags temporales y datos de prueba.
6. **Lo aprendido queda escrito.** Lo que te sorprendió va como lección (`--leccion`) o como hallazgo. Lo que solo quedó en tu cabeza se pierde con la sesión.

## Checklist

- [ ] `gate.py verify` corrió ahora, en el worktree de la feature, y salió verde.
- [ ] La rama trae la base al día en los archivos que comparte (`enjambre.py base`).
- [ ] Sabes cómo se revierte esta entrega, o dijiste que no se puede.
- [ ] El postmerge no dejó rojos nuevos.
- [ ] No quedan worktrees, ramas de arena ni flags temporales de esta feature.
- [ ] La lección o los hallazgos del trabajo quedaron anotados.
