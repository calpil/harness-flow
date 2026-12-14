---
name: write-tests
description: Escribe pruebas unitarias, HTTP (httptest), CloudEvent Pub/Sub y OIDC deterministas con detector de carreras (-race) sin dependencias externas de GCP.
---

# Write Tests — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al agregar nueva lógica, cubrir casos borde o construir pruebas de regresión en cualquier capa de la Cloud Run Function Go.

## Inspección obligatoria
Inspecciona antes de escribir tests:
1. `internal/domain/work_item_test.go`: pruebas puras de invariantes y transiciones FSM.
2. `internal/application/service_test.go`: pruebas de casos de uso con reloj fijo e idempotencia.
3. `internal/adapter/in/http/router_test.go`, `internal/adapter/in/cloudevent/handler_test.go` y `internal/adapter/in/oidc/router_test.go`.

## Procedimiento ejecutable
1. **Identificar nivel de prueba necesario:** `domain` (invariantes), `application` (orquestación/idempotencia), `adapter/in` (transporte/status/headers) y `function_test.go` (smoke Gen 2).
2. **Inyectar dobles deterministas:** usar `fixedClock`, `seqIDs`, `persistence.NewMemoryRepository()` y `inmemory.NewEventPublisher()`/`NewTaskScheduler()`.
3. **Cubrir camino feliz y errores clave:** probar validación `400`, autorización `401`/`403`, conflicto `409`, reintento idempotente `200`, entrega duplicada de CloudEvent y propagación de `X-Correlation-ID` / `traceparent`.
4. **Habilitar paralelismo seguro:** marcar tests puros con `t.Parallel()` para maximizar detección bajo `-race`.
5. **Ejecutar suite y cobertura:** correr `go test -v -race -count=1 ./...` y `make validate`.

## Patrón de implementación
```go
func TestCaseDeterministic(t *testing.T) {
    t.Parallel()
    now := time.Date(2026, 12, 14, 16, 0, 0, 0, time.UTC)
    // Ejecutar caso de uso o router con httptest sin sockets ni time.Sleep
}
```

## Decisiones y anti-patrones
- **NO** usar `time.Sleep()` ni `<-time.After(...)` sueltos en tests (`check-architecture.py` falla).
- **NO** requerir red, Docker ni credenciales reales de GCP para correr `make test`.
- **NO** eliminar o comentar tests existentes para pasar CI.

## Verificación / Definition of Done
- `go vet ./...` y `go test -race -count=1 ./...` pasan sin advertencias ni races.
- `make validate` finaliza en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Lista de tests añadidos y qué invariantes/bordes validan.
2. Evidencia de ejecución de `make test` y `make validate`.
