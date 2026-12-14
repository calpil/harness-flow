---
description: Protección de límites del núcleo compartido transversal Go Serverless (pkg-*-core no monolítico)
globs: ["contracts/**", "platform/**", "adapters/**", "firestore.rules"]
trigger: always_on
---

# Reglas de Arquitectura del Núcleo Compartido Go Serverless (CALPIL)

- **Núcleo Transversal No Monolítico (`pkg-*-core`):**
  - Solo aloja `contracts/` (eventos versionados, modelos/validadores puros), `platform/` (auth, OIDC, App Check, observabilidad, RFC 7807, CloudEvents), `adapters/` reutilizables y `firestore.rules` / `firestore.indexes.json`.
  - Prohibido agregar `function.go`, `internal/domain/` o `internal/application/` dentro del núcleo compartido: la lógica de negocio pertenece a cada Cloud Run Function (`fn-*`).
- **Pureza de `contracts/**`:**
  - Go puro estándar. Prohibido importar `net/http`, `chi`, `cloudevents`, SDKs GCP/Firebase, drivers SQL o los paquetes internos `platform/` y `adapters/` (directo ni transitivo).
- **Adaptadores con Paridad `inmemory` (`adapters/**`):**
  - Cada adaptador GCP (`firestore`, `pubsub`, `cloudtasks`, `logging`) debe mantener paridad contractual con `adapters/inmemory` para pruebas rápidas deterministas sin credenciales.
  - Prohibido importar drivers SQL/ORM (`database/sql`, `pgx`, `sqlx`, `gorm`).
- **Verificación:** correr siempre `python3 scripts/check-architecture.py` y `go test -race -count=1 ./...`.
