---
name: add-event-worker
description: Implementa o extiende consumidores asíncronos Eventarc Pub/Sub, tareas diferidas Cloud Tasks o jobs periódicos Cloud Scheduler con idempotencia y trazabilidad W3C traceparent.
---

# Add Event Worker — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar cuando se requiera agregar un flujo event-driven (Pub/Sub + Eventarc + DLQ), una tarea diferida (Cloud Tasks con OIDC) o una tarea periódica (Cloud Scheduler con OIDC) asegurando procesamiento idempotente y propagación end-to-end de W3C `traceparent`.

## Inspección obligatoria
Antes de escribir código, inspecciona:
1. `services/pkg-<producto>-core/contracts/events.go`: sobres de eventos versionados (`schema_version: "1.0"`).
2. `services/pkg-<producto>-core/platform/cloudevents.go`: `DecodePubSubJSON` y extracción automática de `traceparent`.
3. `services/fn-event-worker/internal/adapter/in/cloudevent/handler.go`: consumidor idempotente Pub/Sub.
4. `services/fn-task-worker/function.go`: worker HTTP privado protegido por `RequireOIDC`.

## Procedimiento ejecutable
1. **Versionar el contrato de evento:** si es un nuevo evento compartido, declararlo en `services/pkg-<producto>-core/contracts/events.go` con `schema_version`, `event_id` y `occurred_at`.
2. **Garantizar idempotencia en el consumidor:** diseñar la clave de deduplicación (`processed_events/{eventId}` con `Create` atómico en Firestore o transición condicional en transacción ACID) para tolerar entrega *at-least-once*.
3. **Propagar trazabilidad distribuida:** en publicadores usar `adapters/pubsub.Publisher` (inyecta `traceparent` + `correlation_id`); en consumidores usar `platform.DecodePubSubJSON` y `platform.TraceLogFields(tc)`.
4. **Proteger invocaciones HTTP privadas:** para Cloud Tasks / Cloud Scheduler exigir `ingress_settings = "ALLOW_INTERNAL_ONLY"`, `roles/run.invoker` a la SA emisora y middleware `platform.RequireOIDC` validando audiencia y email exacto de SA.
5. **Configurar resiliencia y DLQ en Terraform:** declarar el tópico, suscripción o cola en `infra/stacks/workload/data_events.tf` (o `scheduler.tf`), configurar `dead_letter_policy` hacia `producto-events-dlq` y `retry_policy` en `functions.tf`.
6. **Validar duplicados y fallos en pruebas:** escribir tests que entreguen el mismo CloudEvent dos veces confirmando efecto único y verificar rechazo `401`/`403` sin OIDC válido.

## Patrón de implementación
```go
ctx, payload, env, tc, err := platform.DecodePubSubJSON[contracts.WorkItemEvent](ctx, e)
if err != nil {
    return err
}
log := logger.With(platform.TraceLogFields(tc)...)
res, err := svc.Handle(ctx, payload)
```

## Decisiones y anti-patrones
- **NO** asumir entrega exactamente-una-vez desde Pub/Sub o Cloud Tasks; todo handler debe ser idempotente.
- **NO** activar `RETRY_POLICY_RETRY` en `fn-dlq-alerter` (evita bucles infinitos sobre la propia DLQ; usar `RETRY_POLICY_DO_NOT_RETRY`).
- **NO** lanzar trabajos pesados en goroutines en segundo plano dentro de un request Cloud Run (con `cpu-throttling` se cortan al responder; usar Cloud Tasks o Cloud Run Jobs).
- **NO** omitir timeout <= 20s al invocar `CloudTasks.CreateTask` (la API rechaza deadlines > 30s heredados del contexto HTTP).

## Verificación / Definition of Done
- Tests de entrega duplicada y propagación `traceparent` pasan con `go test -race -count=1 ./...`.
- Tests OIDC confirman `401` sin token y `403` con SA no autorizada.
- `make test-tf` y `make test-arch` pasan en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Tópico/cola/job configurado, estrategia de idempotencia y política DLQ/reintentos.
2. Permisos IAM mínimos añadidos (`roles/pubsub.publisher`, `roles/run.invoker`, `roles/cloudtasks.enqueuer`).
3. Evidencia de tests Go `-race` y Terraform `plan` test.
