---
description: Política de módulos Go, providers Terraform, dependencias Node y versionado polyrepo
globs: ["**/go.mod", "**/versions.tf", "**/cloudbuild.yaml", "**/package.json"]
trigger: always_on
---

# Reglas de Dependencias y Versionado Polyrepo (CALPIL Serverless)

- **Go Modules (`services/*/go.mod`):**
  - Runtime estándar: `go 1.27`. Sin ORMs ni drivers SQL (`database/sql`, `pgx`, `gorm` prohibidos en arquitectura 100% Firestore Native).
  - Toda librería compartida interna se publica con tags SemVer (`vX.Y.Z`) en `pkg-<producto>-core`.
  - Al cambiar un struct persistido en Firestore compartido por múltiples funciones, sincronizar y liberar todas las funciones consumidoras en la misma versión para evitar fallos de deserialización `DataTo`.
  - Empaquetar siempre `vendor/` en el paso de build/release sin commitear `vendor/` al repositorio Git.
- **Terraform (`infra/`):**
  - `required_version = ">= 1.9"` y provider `hashicorp/google ~> 8.0`.
  - Mantener `backend "gcs"` versionado en entornos reales; nunca commitear `.terraform/`, `*.tfstate` ni `.tfvars` con secretos.
- **CI/CD e Imágenes:**
  - En producción, fijar tags explícitos o digests SHA-256 en pipelines de Cloud Build (`frontend/cloudbuild/`, `cloudbuild.yaml`).
  - No introducir librerías npm innecesarias en `frontend/scripts/` (usar APIs nativas de Node.js `node:crypto`, `node:fs`, `node:test`).
