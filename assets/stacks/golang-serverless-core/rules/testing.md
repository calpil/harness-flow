---
description: Estándar de pruebas deterministas con race detector en contracts/, platform/, adapters/ y firestore.rules
globs: ["**/*_test.go", "Makefile", "firestore.rules"]
trigger: always_on
---

# Reglas de Testing Determinista del Núcleo Compartido Go Serverless

- Ejecutar siempre `go vet ./...` y `go test -race -count=1 ./...` sin credenciales GCP ni red externa.
- Prohibido `time.Sleep()` o pausas `<-time.After(...)` sueltas; usar relojes inyectables, canales o `httptest`.
- Cubrir invariantes en los 4 frentes del núcleo:
  1. `contracts/*_test.go`: validadores puros, versionado de eventos y jerarquía RBAC.
  2. `platform/*_test.go`: autenticación fail-closed (`401`/`403`/`503`), OIDC, App Check, RFC 7807, CORS, CloudEvents y propagación W3C `traceparent`.
  3. `adapters/inmemory/*_test.go` y `adapters/logging/*_test.go`: concurrencia bajo `-race` y bloqueo anti-SSRF (IPs privadas/metadata/redirecciones).
  4. `firestore.rules`: pruebas en emulador Firestore verificando denegación de escritura cliente y aislamiento de lectura.
