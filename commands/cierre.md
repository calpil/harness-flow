---
description: Cierre de harness-flow — verify, base pre-merge medida, close hacia la rama destino y chequeo postmerge de rojos nuevos.
argument-hint: <id-feature> [rama-destino]
model: claude-opus-5-6
effort: xhigh
---

# harness-flow: cierre

Cierra la feature `$ARGUMENTS[0]` hacia `$ARGUMENTS[1]`. Si no te dieron rama destino, **preguntale al
usuario a que rama integra**: el gate se niega sin `--to` y adivinarla es
exactamente lo que no debe pasar.

> **Shell.** Cada llamada Bash abre un shell nuevo: `$PY` y `$H` no sobreviven,
> asi que el bootstrap va pegado a cada comando, siempre. Los bloques de abajo
> usan bash (macOS, Linux, WSL, y Windows con Git for Windows). En **Windows sin
> Git for Windows la tool Bash es PowerShell**: ahi el interprete se llama
> `python` y el prefijo equivalente es
> `python "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --powershell | Invoke-Expression`,
> invocando despues con `& $PY ...`. Detalle en `references/claude.md`.

## 0. Las skills de libro del cierre

Antes de integrar, lee las dos del cierre. `code-complete-integracion-y-cambio`
(Code Complete, capitulos 27 a 30): integracion incremental, control de cambios,
que hacer con un rojo nuevo. `pragmatic-programmer-automatizacion-y-entrega` (The
Pragmatic Programmer): todo versionado, ningun paso manual, trabajo firmado. Si
la feature cambio un esquema o un contrato, corre un job o un backfill, o deriva
datos a otro sistema, `normas.py --skills --paso cierre --feature <id>` lista
tambien las de DDIA de ese paso (capitulos 4, 10 y 12). Sus
checklists son cortas:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/normas.py" --ref code-complete-integracion-y-cambio --seccion checklist --feature $ARGUMENTS[0] && "$PY" "$H/normas.py" --ref pragmatic-programmer-automatizacion-y-entrega --seccion checklist --feature $ARGUMENTS[0]
```

La lectura queda registrada en la feature. `close` avisa si falta; no bloquea.

### Antes de cerrar: quien decide

Si el proyecto tiene la autonomia habilitada (`autonomia.py estado`), `gate.py close` exige `--yes`: integrar a la
rama base lo decide siempre una persona. Muestrale que cierra y, si el spec se aprobo sin una persona, el veredicto
del aprobador (`docs/aprobacion-<id>.md`); solo con su SI repite con `--yes`.

Una leccion que ya cerro tres features no se acepta otra vez: se convierte en un guardrail o el usuario declara que
no se puede medir (`aprendizaje.py auditar`).

### Antes de verify: la base al dia

Si la rama base cambio archivos que la feature tambien cambia, el review se hizo sobre una base vieja:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/enjambre.py" base --feature $ARGUMENTS[0]
```

Con exit 1, trae la base a la rama (`git merge <rama base>` en el worktree de la feature) antes de seguir.
En un proyecto con `rules.require_playbook`, `verify` mide ademas lo que pide el tipo de tarea: cada AC con
comando falla sobre la base (TDD en rojo), un `[invariante]` pasa en la base y una investigacion trae su
informe (`references/metodo-de-trabajo.md`).

## 1. Verify en el arbol correcto

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/gate.py" verify --feature $ARGUMENTS[0]
```

`verify` corre en el WORKTREE de la feature. Si el worktree declarado no existe,
bloquea — no cae a la raiz. Antes de creerle a un rojo, comprueba en que rama
esta cada repo que el AC toca (`git -C <ruta> branch --show-current`): un rojo
sobre el arbol equivocado no es un veredicto sobre el codigo, y un verde tampoco.

**Un conteo parcial no se reporta como total.** `verify` solo mide los AC que
declaran comando. Si el spec tiene 12 AC y 3 traen `verificar:`, un `3/3 en
verde` no dice nada de los otros 9 — el script los lista como `NO se midieron` y
tienes que repetirlo en la misma linea del verde. Ese hueco lo cubre la revision,
no el verify.

## 2. Foto medida ANTES del merge

Los AC de una feature miden SU worktree, asi que por construccion no ven los
choques ENTRE features: dos migraciones que toman el mismo numero, una que
inserta una fila donde otra fija un conteo exacto, un CHECK que choca con un
vocabulario ampliado. Por eso la base se toma antes:

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/postmerge_medido.py" base --repo <ruta> --guardar /tmp/base-<svc>.json
```

Usa siempre `postmerge_medido.py`. El viejo `postmerge.py` deduce el veredicto de
un regex `--- FAIL:` sobre la salida `-v` y nunca lee el exit code: da VERDE con
un paquete que no compila, con un `panic` en `init()` y con tests borrados.

## 3. Close

Pregunta primero si la raiz es multi-repo sin `.git` (registro estricto, cierre
`--integrated`) o monorepo legacy. La diferencia esta en
`${CLAUDE_PLUGIN_ROOT}/references/multirepo.md` y no se improvisa.

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/gate.py" close --feature $ARGUMENTS[0] --status done --to $ARGUMENTS[1] --leccion <clase>
```

Si la feature BORRO tests a proposito (retiro de una integracion, un spec movido),
el cierre `--integrated` los ve desaparecidos y bloquea. No edites la base:
declaralos con `--retirados <json>` (el mismo archivo sirve en
`postmerge_medido.py check` y en `postmerge_frontend.py check`, con
`--microservicio <svc>`). Un destino Go se declara `<paquete>::<TestX>`, o
`<paquete>::<TestX>/<subtest>` si el padre sigue vivo; uno frontend, el id
medido `[proyecto, archivo, nombre completo]`, y cruzarlos se rechaza. El gate
exige que la base los midiera, que la declaracion la haya
borrado la feature -- un `//go:build`, un `.skip`/`.todo`, renombrar solo el
describe o dejar el titulo escrito tras un wrapper NO son bajas -- y que el
review sellado los DECLARE: en frontend, la ruta del spec y el titulo entre
comillas en una misma linea que no sea la del sello. Contrato en
`references/multirepo.md`.

Sin `--integrated`, `close` **ejecuta el merge de verdad** (`git merge --no-ff`).
Aborta sin tocar el backlog si el arbol esta sucio o el merge conflictua.
`start`, `approve-spec`, `sellar-tests`, `revision`, `verify`, `producto.py aprobar`
y `hallazgo.py` sincronizan `docs/vault/` automaticamente si el proyecto ya tiene
vault (salvo con `HARNESS_SIN_CONTEXTO=1`), ademas de tocar `docs/` y `harness/`.
Muestralos con `git status` y pregunta antes de commitearlos; no los descartes.
Despues del `done`, el close sincroniza PRD/SDD y regenera el vault: vuelven a
quedar cambios en `docs/` y hay que reportarlos, no darlos por publicados. Si
`close` avisa que el PRD o el SDD cambio desde que se aprobo el spec, diselo al
usuario: lo que se cierra cumple el documento anterior. Agrega
`--publicar-atlassian` SOLO si existe `harness/atlassian.json` y el usuario pidio
publicar remoto.

## 4. Postmerge sobre la rama destino

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/postmerge_medido.py" check --repo <ruta> --base /tmp/base-<svc>.json
```

Compara `(paquete, test)` contra la base y falla (exit 2) por rojos NUEVOS, build
roto o tests desaparecidos. Al verificar el exit a mano **no uses un pipe**
(`| tail`): te devuelve el status del tail, no el del gate.

Si aparecen rojos nuevos: anota el choque (`hallazgo.py anotar`) y muestraselo al
usuario, que decide si es una ficha de bug. No bajes la asercion que lo detecto.

Si `close` bloquea por `seguridad (OWASP A07:2025)` (secreto hardcodeado en el diff), retira y rota la credencial antes de reintentar (nunca imprimas su valor). Si bloquea por `seguridad (OWASP A03:2025)` porque el diff toco manifiestos o lockfiles, corre el comando que imprime el bloqueo (`stack.py auditar --repo <ruta> --feature $ARGUMENTS[0]`): `close` exige esa auditoria en verde sobre las dependencias actuales, y deja de valer si un manifiesto cambia despues. Si el escaner reporta una vulnerabilidad heredada o no esta instalado, **no lo aceptes tu**: preguntale al usuario por formulario y, con su SI, repite el comando con `--aceptar "<motivo>" --yes --por <su nombre>`. Agrega `--dast` (OWASP ZAP) si la feature expone endpoints y se solicito escaneo dinamico.

Si `close` bloquea por **`feature-map`** o **`feedback-loop`** (`rules.require_feature_map: true` por defecto): registra/actualiza la entrada con `feature_map.py registrar` (para UI/endpoints) o agrega `## Reproduccion` verificable en `docs/impl-$ARGUMENTS[0].md` (para `--kind bug`). Si bloquea por **`guardrails`**: corrige la violacion (`guardrails.py check --feature $ARGUMENTS[0]`), no la silencies sin motivo auditado. Si `rules.require_skill_eval: true` bloquea por **`evals`**: corre `evals.py init/briefing/registrar <clase>` sobre la leccion del cierre. Si el bloqueo nombra un AC de verificacion manual, compruebalo tu en la app y registralo (`comprobacion.py registrar`); al usuario le pides solo los que no pudiste comprobar.

`close` se niega si la feature tiene hallazgos anotados sin resolver. Resuelve
cada uno (`hallazgo.py resolver --id H-n --como "<AC-n, E-n o commit>"`) o pasalo
a otra feature abierta o al proyecto (`hallazgo.py mover`).

## 5. Comprueba que el merge existe

```bash
git -C <ruta> log --oneline -1 $ARGUMENTS[1]
```

El mensaje de un script no es evidencia de que el merge ocurrio. Y un `15/15 en
verde` de `verify` es un veredicto sobre la rama de la feature, NO sobre la
integracion: no lo reportes como si lo fuera.

## 6. Cierre historico (sin base preintegracion medible)

Si la feature ya esta integrada y su base preintegracion NO se puede medir con
el contrato vigente (contrato de tests que cambio desde entonces, o tests que
otras features renombraron/movieron/borraron y que el cierre normal veria como
"desaparecidos" sin poder declararlos bajas de ESTA feature), pregunta al
usuario si autoriza un cierre historico: muestrale por que no hay base
medible y esperale el SI antes de pasar `--yes`. Diseno completo:
`docs/diseno-arnes-cierre-historico.md` (raiz del proyecto); contrato y
garantias en `references/multirepo.md`, seccion "Cierre historico".

```bash
eval "$(python3 "${CLAUDE_PLUGIN_ROOT}/scripts/entorno.py" --shell)" && "$PY" "$H/gate.py" close --feature $ARGUMENTS[0] --status done --to $ARGUMENTS[1] \
  --integrated --historico --yes --motivo "<por que no hay base medible>" --leccion <clase> [--retirados <json>]
```

`--yes` y `--motivo` son la autorizacion explicita -- igual que `approve-spec`,
SOLO se pasan despues del SI del usuario en el chat, nunca por cuenta propia
del agente -- y quedan escritos en el backlog (`cierre_historico`). Es una
barrera de PROCESO, no una restriccion tecnica de antiguedad: el gate no
verifica que la feature sea vieja ni que se haya intentado medir una base
antes de aceptar `--historico`. NO uses este camino en una feature nueva con
base medible solo porque es mas corto: el camino normal (`--postmerge`) sigue
siendo el que corresponde ahi. `--historico` y `--postmerge` son mutuamente
excluyentes: no se puede pedir las dos cosas.
Sigue exigiendo spec aprobado/fresco, review sellado y verify verde del
contexto vigente, leccion y registro multi-repo validos: NO es un atajo, solo
cambia COMO se mide el destino (exige medicion COMPLETA en cero, sin comparar
contra una base). Si el repo agrego tests que otra feature borro despues,
declaralos en `--retirados` con la MISMA sintaxis que el cierre normal -- el
gate distingue solo por el modo si exige "medido en la base" (normal) o
"declarado en la fuente" (historico).
