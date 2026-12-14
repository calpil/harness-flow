---
description: Protección de límites de arquitectura Serverless Hexagonal Ligera en modalidad polyrepo con núcleo compartido
globs: ["services/**", "infra/**", "frontend/**"]
trigger: always_on
---

# Reglas de Arquitectura Serverless Hexagonal Ligero (CALPIL)

- **Núcleo Compartido No Monolítico (`services/pkg-<producto>-core/`):**
  - Solo aloja `contracts/` (eventos versionados, tipos/validadores puros), `platform/` (auth, OIDC, App Check, observabilidad, RFC 7807, CloudEvents), `adapters/` reutilizables y `firestore.rules` / `firestore.indexes.json`.
  - Prohibido agregar lógica de negocio propia de un caso de uso de producto dentro de `pkg-<producto>-core`.
  - `contracts/` debe ser Go puro (sin `net/http`, `chi` ni SDKs GCP/Firebase directos ni transitivos).
- **Cada Cloud Run Function (`services/fn-*/`):**
  - `internal/domain/**`: Go puro + `pkg-<producto>-core/contracts`. Prohibido importar transporte, SDKs GCP/Firebase o `internal/application` / `internal/adapter`.
  - `internal/application/**`: define puertos ligeros y casos de uso. Prohibido importar `internal/adapter`, `net/http`, `chi`, `cloudevents` o SDKs GCP/Firebase (directo ni transitivo).
  - `internal/adapter/in/**`: traduce HTTP (Chi + DTOs + RFC 7807) o CloudEvents a comandos de aplicación sin alojar lógica de negocio.
  - `internal/adapter/out/**`: implementa puertos contra Firestore/PubSub/CloudTasks manteniendo **paridad 100% con adaptadores `inmemory`**.
  - `function.go`: único Composition Root autorizado para leer variables de entorno, cablear dependencias con `sync.Once` y registrar `functions.HTTP` o `functions.CloudEvent`.
- **Infraestructura Terraform (`infra/`):**
  - Toda nueva función debe declararse mediante `modules/cloud-run-function` con SA dedicada de mínimo privilegio.
  - Ejecutar `python3 scripts/check-architecture.py` y `make validate` antes de cerrar cualquier cambio.
