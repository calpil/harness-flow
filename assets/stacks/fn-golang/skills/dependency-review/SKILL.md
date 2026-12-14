---
name: dependency-review
description: Revisa go.mod, alineación SemVer con pkg-<producto>-core, remoción de replace local previo a GitLab y empaquetado vendor para Cloud Run Functions Gen 2.
---

# Dependency Review — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al agregar o actualizar dependencias en `go.mod`, al actualizar la versión de `pkg-<producto>-core` o al preparar el repositorio para su publicación en GitLab + Cloud Build.

## Inspección obligatoria
Inspecciona antes de aprobar cambios:
1. `go.mod` y `go.sum`: módulos directos, versión de Go (`1.27`) y directiva `replace`.
2. `cloudbuild.yaml` y `.gitlab-ci.yml`: paso `go mod vendor` y exclusiones del zip.
3. `scripts/check-architecture.py`: lista de imports prohibidos en `domain` y `application`.

## Procedimiento ejecutable
1. **Evaluar necesidad e impacto en cold-start:** confirmar que la dependencia nueva es imprescindible, mantenida y no introduce drivers SQL (`pgx`, `database/sql`, `gorm`) ni frameworks pesados.
2. **Verificar política de `pkg-<producto>-core`:** comprobar que en el template local el `replace` apunta a `../services/pkg-<producto>-core`, y que en repos productivos GitLab se retira el `replace` y se fija un tag `@vX.Y.Z`.
3. **Sincronizar módulos y sumas:** ejecutar `go mod tidy` verificando que `go.mod` y `go.sum` queden limpios sin dependencias huérfanas.
4. **Validar empaquetado `vendor/` limpio:** confirmar que `.gitignore` excluye `vendor/` y `*.zip` y que `cloudbuild.yaml` excluye `.git/*`, `*_test.go` y `cmd/*` del artefacto final.
5. **Ejecutar validación integral:** correr `make validate` confirmando cero errores con `-race` y `[ARCH-OK]`.

## Patrón de implementación
```bash
export GOPRIVATE="git.example.com/<org>/*" GONOSUMDB="git.example.com/<org>/*"
go mod edit -dropreplace=git.example.com/<org>/<producto>/pkg-<producto>-core.git
go get git.example.com/<org>/<producto>/pkg-<producto>-core.git@v0.1.0
go mod tidy && make validate
```

## Decisiones y anti-patrones
- **NO** commitear `vendor/` ni archivos `.zip` al repositorio Git.
- **NO** dejar `replace => ../...` al desplegar en Cloud Build contra GitLab.
- **NO** mezclar versiones distintas de `pkg-<producto>-core` entre funciones que comparten esquemas Firestore.

## Verificación / Definition of Done
- `go mod tidy` sin diffs inesperados y `make validate` en verde.
- Cero dependencias prohibidas detectadas por `check-architecture.py`.

## Contrato de entrega del agente
El agente debe reportar:
1. Dependencias agregadas, actualizadas o eliminadas y su justificación.
2. Estado de la directiva `replace` y versión objetivo de `pkg-<producto>-core`.
3. Evidencia de `make validate`.
