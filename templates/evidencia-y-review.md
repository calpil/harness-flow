# Plantillas de evidencia y review

## Evidencia — `docs/impl-<id>.md`

La escribe el implementer. Un AC se considera cubierto si su seccion contiene una
cita `archivo:linea`.

```markdown
# Evidencia - Feature #<id>

## AC-1
Qué se hizo y donde: `poc-ui/src/checkout.ts:42`.
Como se comprobo: salida de `pytest -q` en verde.

## AC-2
`ms-orders-service/internal/order.go:77`.

## Reproduccion (obligatorio si la feature es --kind bug)
<!-- Comando, paso de Feature Map o traza con la que el agente reprodujo el fallo en ROJO antes del fix y lo confirmo en VERDE despues. -->
Reproducido antes del fix con `npx playwright test e2e/checkout.spec.ts` (fallo HTTP 500 en `poc-ui/src/checkout.ts:42`); tras el fix pasa en verde.
```

Tambien vale la forma compacta, con la cita en la misma linea:

```markdown
- AC-1: descuento aplicado en `poc-ui/src/checkout.ts:42`
```

Lo que NO cuenta: "lo implemente y funciona" sin `archivo:linea`. El gate lo rechaza.

## Review — `docs/review-<id>.md`

La escribe el reviewer. Necesita una fila por CADA AC del spec, nombrandolo y
citando, y una fila por CADA norma de ingenieria del briefing en `## Normas
auditadas`. Si falta un AC o una norma, `gate.py revision` se niega a sellar.

```markdown
# Review - Feature #<id>

| AC | Veredicto | Cita |
|----|-----------|------|
| AC-1 | ok | poc-ui/src/checkout.ts:42 |
| AC-2 | ok | poc-ui/src/checkout.ts:58 |
| AC-3 | ok | ms-orders-service/internal/order.go:77 |

## Normas auditadas

| Norma | Aplica | Resultado | Cita o motivo |
|-------|--------|-----------|---------------|
| datos | si | ok | ms-orders-service/internal/order.go:60 guarda pedido y evento en la misma TX |
| diseno | si | ok | poc-ui/src/checkout.ts:30 interfaz chica, sin detalles de persistencia |
| refactor | si | ok | commits `feat:` y `refactor:` separados |
| patrones | no | - | el diff no agrega interfaces, jerarquias ni fabricas |
| rendimiento | si | ok | ms-orders-service/internal/order.go:70 una consulta por lote |
| ia | no | - | el diff no llama a un modelo de lenguaje |
| servicios | no | - | el diff no llama a otro servicio ni cambia un contrato |
| construccion | si | menor | poc-ui/src/checkout.ts:51 registra el error sin el identificador del pedido |
| seguridad | si | ok | ms-orders-service/internal/order.go:44 filtra por tenant; test de rechazo en order_test.go:12 |
| documentacion | no | - | el diff no agrega dependencias ni usa una API nueva |
| comunicacion | si | ok | acta en frases cortas con cita |
| revision | si | ok | sin hallazgos de estilo |
| autonomia | si | ok | harness/feature-map.json:14 registra el flujo de checkout |

## Observaciones

Deuda tecnica o riesgos que no bloquean el cierre.
```

Reglas de `## Normas auditadas` (las imprime `normas.py --acta` y el briefing):

- Una fila por norma del registro, con su id. Los ids salen de `normas.py --cuadro`.
- `Aplica`: `si` o `no`. Con `no`, la ultima celda dice que tiene el diff para que no aplique.
- `Resultado`, con `si`: `ok`, `bloqueante`, `mayor` o `menor`. `ok` dice que se miro; un
  hallazgo cita `archivo:linea`.
- Un acta con una fila `bloqueante` o `mayor` no se sella `approved`.

El sello `Revisado: <veredicto> · <quien> · <cuando> · estampado por gate.py revision` lo estampa el script.
Escribirlo a mano no cuenta: el gate valida el sello, no la prosa.
