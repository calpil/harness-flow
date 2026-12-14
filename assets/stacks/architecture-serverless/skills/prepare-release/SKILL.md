---
name: prepare-release
description: Ejecuta la lista de verificación completa de liberación polyrepo (pkg-<producto>-core, fn-* vendor zip, Terraform GCP y publicación sellada Firebase Hosting).
---

# Prepare Release — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar al preparar un release a DEV o PROD de cualquiera de los componentes de el workspace serverless, asegurando orden seguro de despliegue, validación previa completa y rollback limpio.

## Inspección obligatoria
Inspeccionar antes de iniciar el release:
1. `docs/OPERACION-Y-DESPLIEGUE.md`: runbook completo de Terraform, Cloud Functions Gen 2 y Firebase Hosting sellado.
2. `CHANGELOG.md` y `TEMPLATE_VERSION`: trazabilidad SemVer del release.
3. `Makefile`: targets de validación local y bootstrapping polyrepo.

## Procedimiento ejecutable
1. **Ejecutar el gate global:** correr `make validate` y confirmar 100% en verde (Go `-race`, `check-architecture.py`, Terraform `fmt`/`validate`/`test`, Frontend `node --test` y Skills Tier 1).
2. **Versionar `pkg-<producto>-core` (si hubo cambios):** crear tag SemVer (`vX.Y.Z`) en el repo `pkg-<producto>-core` antes de actualizar las funciones consumidoras.
3. **Sincronizar `fn-*` y empaquetar `vendor/`:** actualizar la versión de `pkg-<producto>-core`, correr `go mod tidy && go test -race -count=1 ./...` y validar que el paquete zip excluye `.git/*` y `*_test.go`.
4. **Aplicar Terraform en orden seguro:** primero `infra/stacks/workload` (APIs, Firestore, Pub/Sub, IAM, Observabilidad y funciones) y luego `infra/stacks/shared-edge` (ALB URL maps y certificados), archivando el `terraform show` del mismo `-out` aplicado.
5. **Reaplicar `--no-invoker-iam-check` solo en HTTP detrás de ALB:** tras desplegar `fn-workitems-api` o `fn-admin-api`, verificar estado `ACTIVE` y conectividad vía ALB; nunca aplicarlo a `fn-task-worker`.
6. **Publicar Frontend sellado:** construir, verificar, generar `sello.json` con `publicar-sitio.mjs sellar <app|admin>` y ejecutar `firebase deploy` validado por `guardia-deploy.mjs`.
7. **Ejecutar smoke E2E post-deploy:** comprobar `GET /health`, `OPTIONS` CORS, `401`/`403` con eco `X-Correlation-ID`, logs JSON estructurados con `logging.googleapis.com/trace` y métricas en Cloud Monitoring.

## Patrón de implementación
```bash
# Orden canonico de verificacion previa al release
make validate
# (En despliegue real GCP, seguir docs/OPERACION-Y-DESPLIEGUE.md paso a paso)
```

## Decisiones y anti-patrones
- **NO** ejecutar `git push` ni despliegues destructivos sin autorización explícita del responsable.
- **NO** desplegar cambios de esquema Firestore en solo una función cuando varias funciones comparten la misma colección.
- **NO** saltarse `guardia-deploy.mjs` ni publicar frontends desde un árbol Git sucio o desincronizado.

## Verificación / Definition of Done
- `make validate` 100% en verde.
- `CHANGELOG.md` actualizado si corresponde cambio de versión.
- Checklist E2E documentado y verificado.

## Contrato de entrega del agente
El agente debe reportar:
1. Resultado de cada gate de `make validate`.
2. Orden exacto de artefactos a liberar (`pkg-<producto>-core`, `fn-*`, `infra`, `frontend`).
3. Riesgos conocidos, pasos manuales pendientes o confirmaciones requeridas antes de `apply`/`deploy`.
