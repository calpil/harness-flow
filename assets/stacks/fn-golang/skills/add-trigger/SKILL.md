---
name: add-trigger
description: Configura o especializa el trigger de Cloud Run Function Gen 2 (HTTP ALB, Eventarc Pub/Sub CloudEvent o HTTP privado OIDC para Cloud Tasks y Cloud Scheduler).
---

# Add Trigger — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al instanciar una nueva función desde el stack `fn-golang` para especializarla a un único trigger Gen 2 o al incorporar un nuevo adaptador primario (`http`, `cloudevent` u `oidc`).

## Inspección obligatoria
Inspecciona antes de modificar entrypoints:
1. `function.go`: registro de `WorkItemsAPI`, `WorkItemsEventWorker` y `WorkItemsTaskWorker`.
2. `internal/adapter/in/cloudevent/handler.go`: decodificación Pub/Sub CloudEvent v2 + W3C `traceparent`.
3. `internal/adapter/in/oidc/router.go`: endpoint privado protegido por `platform.RequireOIDC`.
4. `cloudbuild.yaml`: variables `_ENTRY_POINT` y `_EXPOSE_VIA_ALB`.

## Procedimiento ejecutable
1. **Elegir el patrón de trigger único por función:** definir si la función servirá tráfico HTTP vía ALB, consumirá eventos Pub/Sub vía Eventarc o ejecutará tareas privadas OIDC (Cloud Tasks / Scheduler).
2. **Configurar el adaptador primario correspondiente:** implementar o depurar `internal/adapter/in/{http|cloudevent|oidc}/` removiendo adaptadores no utilizados al instanciar una función productiva.
3. **Asegurar propagación de trazabilidad e idempotencia:** usar `platform.DecodePubSubJSON` + `MarkProcessedIfNew` en CloudEvents, o `X-Idempotency-Key` / transacciones condicionales en HTTP y OIDC.
4. **Alinear `function.go` y `cloudbuild.yaml`:** registrar el `entry_point` exacto en `init()` y establecer `_EXPOSE_VIA_ALB="true"` únicamente en funciones HTTP detrás de ALB (`"false"` en workers privados/Eventarc).
5. **Validar con smoke test y runner local:** actualizar `function_test.go` y verificar arranque local con `FUNCTION_TARGET=<EntryPoint> make run`.

## Patrón de implementación
```go
func init() {
    functions.CloudEvent("MyEventWorker", MyEventWorker)
}
```

## Decisiones y anti-patrones
- **NO** aplicar `--no-invoker-iam-check` a workers privados OIDC ni a funciones Eventarc.
- **NO** asumir entrega exactamente-una-vez en Pub/Sub o Cloud Tasks; todo handler debe ser idempotente.
- **NO** ejecutar tareas largas en goroutines desacopladas tras responder HTTP (Cloud Run aplica `cpu-throttling`).

## Verificación / Definition of Done
- `function_test.go` y tests del adaptador pasan con `go test -race -count=1 ./...`.
- `cloudbuild.yaml` tiene `_ENTRY_POINT` y `_EXPOSE_VIA_ALB` coherentes con `function.go`.
- `make validate` en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Tipo de trigger configurado y `entry_point` registrado en `function.go`.
2. Garantías de idempotencia, trazabilidad y seguridad IAM/OIDC aplicadas.
3. Evidencia de `make validate`.
