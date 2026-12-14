---
description: Política de módulos Go, núcleo compartido pkg-<producto>-core y empaquetado vendor para Cloud Run Functions Gen 2
globs: ["go.mod", "cloudbuild.yaml", ".gitlab-ci.yml"]
trigger: always_on
---

# Reglas de Dependencias Polyrepo en Cloud Run Functions Go

- **Runtime:** `go 1.27` y `functions-framework-go`. Prohibido importar drivers SQL (`database/sql`, `pgx`, `gorm`).
- **Núcleo compartido (`pkg-<producto>-core`):**
  - En producción/GitLab se consume exclusivamente mediante tags SemVer (`@vX.Y.Z`) sin directiva `replace` local.
  - Nunca mover lógica de negocio de la función al núcleo compartido.
- **Empaquetado Gen 2 (`vendor/`):**
  - `cloudbuild.yaml` y `.gitlab-ci.yml` generan `vendor/` al empaquetar el zip excluyendo `.git/*`, `*_test.go` y `cmd/*`.
  - Prohibido commitear `vendor/` o archivos `*.zip` al repositorio Git.
