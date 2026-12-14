---
description: Estándar de pruebas deterministas con race detector en Cloud Run Functions Go
globs: ["**/*_test.go", "Makefile"]
trigger: always_on
---

# Reglas de Testing Determinista en Cloud Run Functions Go

- Ejecutar siempre `go vet ./...` y `go test -race -count=1 ./...` sin requerir credenciales GCP.
- Prohibido `time.Sleep()` o pausas `<-time.After(...)` sueltas; inyectar `application.Clock` e `application.IDGenerator`.
- Mantener cobertura en los 4 niveles:
  1. `internal/domain/*_test.go` (invariantes y FSM).
  2. `internal/application/*_test.go` (casos de uso, idempotencia y deduplicación).
  3. `internal/adapter/in/*/*_test.go` (HTTP `httptest`, CloudEvent Pub/Sub y OIDC).
  4. `function_test.go` (smoke de los entrypoints Gen 2).
