---
name: prepare-release
description: "Ejecuta la lista de verificación de release para una Cloud Run Function Gen 2 Go: gate validate, packaging vendor zip sin tests ni cmd y despliegue seguro en GCP."
---

# Prepare Release — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar antes de liberar una nueva versión de la plantilla o de una Cloud Run Function derivada (`fn-*`) hacia DEV o PROD.

## Inspección obligatoria
Inspecciona antes del release:
1. `Makefile`: comandos `validate`, `lint`, `test`, `test-arch` y `test-skills`.
2. `cloudbuild.yaml` y `.gitlab-ci.yml`: sustituciones `_FUNCTION_NAME`, `_ENTRY_POINT`, `_EXPOSE_VIA_ALB`, `_SOURCE_BUCKET` y `_CORE_REPO_LINK`.
3. `CHANGELOG.md` y `TEMPLATE_VERSION`: historial SemVer.

## Procedimiento ejecutable
1. **Ejecutar el gate completo:** correr `make validate` confirmando `go vet`, `go test -race -count=1 ./...`, `[ARCH-OK]` y 9/9 skills en los 3 directorios.
2. **Verificar compatibilidad con `pkg-<producto>-core`:** confirmar que el tag de `pkg-<producto>-core` ya está publicado y que todas las funciones hermanas que lean la misma colección Firestore están alineadas.
3. **Verificar artefacto de empaquetado:** confirmar que el zip excluye `.git/*`, `*_test.go`, `*.zip` y `cmd/*`, e incluye `vendor/` generado limpiamente en staging.
4. **Verificar exposición de red e IAM:** confirmar `_EXPOSE_VIA_ALB="true"` (reaplicando `--no-invoker-iam-check`) solo para HTTP detrás de ALB, y `"false"` para workers Eventarc u OIDC privados.
5. **Actualizar changelog y verificación post-deploy:** registrar cambios en `CHANGELOG.md` y validar `/health`, `X-Correlation-ID`, logs JSON estructurados y trazas en Cloud Trace tras desplegar.

## Patrón de implementación
```bash
make validate
# En staging temporal de release manual:
# cp -R . /tmp/stage && rm -rf /tmp/stage/.git /tmp/stage/vendor /tmp/stage/cmd && find /tmp/stage -name '*_test.go' -delete
# (cd /tmp/stage && go mod vendor && zip -qr /tmp/release.zip .)
```

## Decisiones y anti-patrones
- **NO** ejecutar `git push` ni despliegues productivos sin autorización explícita.
- **NO** incluir `cmd/local` ni `*_test.go` dentro del zip enviado a Cloud Run Functions Gen 2.
- **NO** dejar el árbol Git sucio o sin `go.sum` sincronizado antes de etiquetar.

## Verificación / Definition of Done
- `make validate` 100% en verde.
- `CHANGELOG.md` actualizado si corresponde cambio de versión.
- Parámetros de `cloudbuild.yaml` verificados.

## Contrato de entrega del agente
El agente debe reportar:
1. Resultado de cada gate de `make validate`.
2. Configuración de despliegue (`_FUNCTION_NAME`, `_ENTRY_POINT`, `_EXPOSE_VIA_ALB`).
3. Confirmaciones o pasos pendientes antes del despliegue en GCP.
