---
name: write-tests
description: Implementa pruebas deterministas con race detector en Go, pruebas Terraform con mock_provider google y pruebas Node nativas para guardas de despliegue Firebase Hosting.
---

# Write Tests — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar al desarrollar nuevas funcionalidades, corregir bugs (pruebas de regresión) o ampliar cobertura en cualquier capa del ecosistema serverless (Go, Terraform o scripts Node de Firebase Hosting).

## Inspección obligatoria
Inspecciona antes de redactar pruebas:
1. `services/fn-workitems-api/internal/adapter/in/http/router_test.go`: prueba HTTP completa sin sockets con `httptest.NewRecorder` y adaptadores `inmemory`.
2. `services/fn-event-worker/internal/adapter/in/cloudevent/handler_test.go`: prueba CloudEvents Pub/Sub + idempotencia + W3C `traceparent`.
3. `infra/stacks/workload/tests/serverless_workload.tftest.hcl`: pruebas declarativas Terraform `command = plan` con `mock_provider "google"`.
4. `frontend/scripts/guardia-deploy.test.mjs`: pruebas nativas `node --test` con directorios temporales limpios.

## Procedimiento ejecutable
1. **Clasificar las capas afectadas:** identificar si el cambio toca `domain`, `application`, `adapter/in`, `infra/` o `frontend/scripts/`.
2. **Inyectar dobles deterministas:** usar `Clock` fijo, `IDGenerator` secuencial y repositorios `inmemory` en Go; `mock_provider "google"` en Terraform; y fixtures temporales (`mkdtempSync` + `finally { rmSync }`) en Node.
3. **Cubrir camino feliz y bordes críticos:** incluir validación `400`, autorización `401`/`403`, conflicto/idempotencia `409`/`200`, bloqueo SSRF, entrega duplicada Pub/Sub y manejo de `panic`.
4. **Verificar concurrencia y determinismo:** activar `t.Parallel()` donde proceda, prohibir `time.Sleep()` y validar siempre con `go test -race -count=1 ./...`.
5. **Añadir aserciones Terraform reales:** por cada nuevo recurso o regla de seguridad IaC, agregar un bloque `assert` en `*.tftest.hcl` que falle si el recurso o atributo crítico se omite.
6. **Ejecutar el gate completo:** correr `make validate` confirmando cero fallos, cero races y cero archivos temporales residuales.

## Patrón de implementación
```go
func TestUseCaseDeterministic(t *testing.T) {
    t.Parallel()
    now := time.Date(2026, 12, 14, 15, 0, 0, 0, time.UTC)
    svc := application.NewWorkItemService(repo, pub, sched, fixedClock{now: now}, &seqIDs{}, "topic")
    // Assert state, events and side-effects without time.Sleep
}
```

## Decisiones y anti-patrones
- **NO** usar `time.Sleep()` ni `<-time.After(...)` sueltos en tests Go (`check-architecture.py` los rechaza).
- **NO** requerir credenciales reales de GCP ni conexión a internet para ejecutar `make validate`.
- **NO** debilitar aserciones existentes ni omitir pruebas de error para forzar un verde.

## Verificación / Definition of Done
- `make test-go` pasa con `-race -count=1` en los 6 módulos Go.
- `make test-tf` pasa `fmt-check`, `validate` y `terraform test` en ambos stacks.
- `make test-frontend` pasa todos los tests de `node --test`.

## Contrato de entrega del agente
El agente debe reportar:
1. Casos de prueba agregados por capa (Go, Terraform, Frontend).
2. Qué invariantes y bordes de seguridad/idempotencia cubren.
3. Salida exacta resumida de `make validate`.
