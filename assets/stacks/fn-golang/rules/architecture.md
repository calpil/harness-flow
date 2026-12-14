---
description: Protección de fronteras Hexagonal Ligero en Cloud Run Functions Go 1.27 (polyrepo con núcleo compartido)
globs: ["internal/**", "function.go", "cmd/**"]
trigger: always_on
---

# Reglas de Arquitectura Hexagonal Ligero en Cloud Run Functions Go

- **Capa Domain (`internal/domain/**`):**
  - Go puro estándar + `pkg-<producto>-core/contracts`.
  - Prohibido importar transporte (`net/http`, `chi`, `cloudevents`), persistencia (`firestore`, `sql`, `pgx`) o `functions-framework-go`.
- **Capa Application (`internal/application/**`):**
  - Define puertos ligeros (`ports.go`) y servicios (`service.go`).
  - Solo depende de `internal/domain` y `pkg-<producto>-core/contracts`. Prohibido importar `internal/adapter`, `net/http` o SDKs GCP/Firebase (directo ni transitivo).
- **Capa Adapters (`internal/adapter/{in,out}/**`):**
  - `adapter/in/{http,cloudevent,oidc}`: traduce transporte a comandos de aplicación y mapea errores a RFC 7807 `ProblemDetail`.
  - `adapter/out/persistence`: mapeo explícito `record <-> domain` en `firestore.go` con paridad obligatoria en `memory.go` (`sync.RWMutex`).
- **Composition Root (`function.go`):**
  - Único lugar autorizado para leer env vars, inicializar clientes GCP en `sync.Once` y registrar `functions.HTTP` / `functions.CloudEvent`.
- **Verificación:** correr siempre `python3 scripts/check-architecture.py`.
