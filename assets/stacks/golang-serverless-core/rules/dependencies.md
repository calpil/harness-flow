---
description: Política de módulos Go 1.27, versionado SemVer y dependencias GCP del núcleo compartido serverless
globs: ["go.mod", "go.sum", ".gitlab-ci.yml"]
trigger: always_on
---

# Reglas de Dependencias del Núcleo Compartido Go Serverless

- **Runtime:** `go 1.27`. Prohibido introducir drivers SQL/ORM (`database/sql`, `pgx`, `sqlx`, `gorm`).
- **Contratos SemVer (`vX.Y.Z`):**
  - Toda modificación al núcleo compartido se publica mediante tag SemVer; las funciones consumidoras (`fn-*`) fijan tags explícitos en producción sin directiva `replace`.
  - Cambios incompatibles en structs serializados en Firestore o eventos versionados (`contracts/events.go`) requieren incremento de versión y coordinación con todas las funciones consumidoras.
- **Dependencias mínimas:** mantener `contracts/` con cero dependencias externas y auditar periódicamente con `govulncheck ./...`.
