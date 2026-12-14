---
description: Estándar de pruebas deterministas en Go (-race), Terraform (.tftest.hcl), Firestore Rules y Node (--test)
globs: ["**/*_test.go", "**/*.tftest.hcl", "**/*.test.mjs", "Makefile"]
trigger: always_on
---

# Reglas de Testing Determinista (CALPIL Serverless)

- **Go (`services/`):**
  - Ejecutar siempre `go vet ./...` y `go test -race -count=1 ./...` en `pkg-<producto>-core` y en cada `fn-*`.
  - Prohibido usar `time.Sleep()` o pausas `<-time.After(...)` sueltas en pruebas; inyectar el puerto `Clock` para control determinista del tiempo.
  - Toda lógica nueva requiere:
    1. Pruebas unitarias puras en `internal/domain/`.
    2. Pruebas de casos de uso en `internal/application/` o pruebas HTTP/CloudEvent de integración en `internal/adapter/in/` usando adaptadores `inmemory`.
    3. Smoke test del entrypoint Gen 2 en `function_test.go`.
- **Terraform (`infra/`):**
  - Toda infraestructura nueva debe cubrirse con aserciones en `tests/*.tftest.hcl` usando `mock_provider "google"` y `command = plan`.
  - Validar siempre con `TF_DATA_DIR` desechable para garantizar reproducibilidad sin credenciales ni estado local.
- **Frontend Kit (`frontend/`):**
  - Toda regla de sellado o guarda de deploy debe probarse con `node --test` en `scripts/*.test.mjs`.
- **Gate Único:** ningún cambio se da por terminado sin `make validate` en verde.
