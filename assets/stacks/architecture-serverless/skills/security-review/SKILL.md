---
name: security-review
description: Audita postura de seguridad Zero-Trust en APIs serverless, Identity Platform RBAC, OIDC, App Check, Firestore Rules, defensa anti-SSRF, Terraform IAM y Firebase Hosting.
---

# Security Review — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar antes de liberar a producción, tras modificar endpoints administrativos/internos, reglas Firestore, políticas WAF/IAM o cualquier cliente HTTP saliente (webhooks/gateways).

## Inspección obligatoria
Inspeccionar antes de concluir la auditoría:
1. `services/pkg-<producto>-core/platform/auth.go` y `services/pkg-<producto>-core/platform/appcheck.go`: fail-closed, Custom Claims y verificación OIDC.
2. `services/pkg-<producto>-core/firestore.rules`: escrituras cliente bloqueadas (`false`) y cero uso de documentos para RBAC.
3. `services/pkg-<producto>-core/adapters/logging/webhook.go`: defensa anti-SSRF en `DialContext` y bloqueo de redirecciones.
4. `infra/stacks/workload/iam.tf` y `infra/stacks/shared-edge/waf.tf`: mínimo privilegio IAM y reglas OWASP CRS.
5. `frontend/firebase.json` y `frontend/scripts/guardia-deploy.mjs`: headers de seguridad y sellado SHA-256.

## Procedimiento ejecutable
1. **Verificar autenticación y RBAC:** confirmar que toda ruta `/api/v1/admin/*` exige `RequireRoles(verifier, "admin")` + `NoStore` y que nunca lee roles desde Firestore.
2. **Verificar protección de endpoints internos:** confirmar que `fn-task-worker` usa `ALLOW_INTERNAL_ONLY`, IAM `roles/run.invoker` acotado y `RequireOIDC` con audiencia y SA exactos.
3. **Auditar defensas SSRF y fuga de secretos/PII:** comprobar que `SendSafeWebhook` rechaza HTTP plano, redirecciones 3xx e IPs privadas/link-local/metadata (`169.254.169.254`), y que los logs y `TelemetryService` redactan JWT, Bearer, emails y RUT.
4. **Auditar Firestore Security Rules:** verificar que ningún cliente pueda escribir directamente (`allow write: if false`) y que las consultas `list` de usuarios no privilegiados estén acotadas por owner y límite.
5. **Auditar Terraform IAM y Storage:** confirmar ausencia de `roles/owner`, `roles/editor`, claves JSON de SA o `allUsers`; verificar UBLA + `public_access_prevention = "enforced"` en todos los buckets GCS y TLS >= 1.2 `MODERN` en el ALB.
6. **Auditar integridad de despliegue Frontend:** verificar `predeploy` obligatorio en `firebase.json` y ausencia de `version.json` / `COMMIT_SHA` expuesto en `browser/`.

## Patrón de implementación
```text
Checklist Zero-Trust Serverless:
  [x] Identity Platform Custom Claims (fail-closed)
  [x] OIDC + ALLOW_INTERNAL_ONLY en Cloud Tasks / Scheduler
  [x] Firestore server-authoritative (allow write: if false)
  [x] Anti-SSRF DNS DialContext + CheckRedirect bloqueado
  [x] CORS allowlist explícita + App Check en PROD + Cloud Armor WAF
  [x] Firebase Hosting sellado SHA-256 + headers X-Frame-Options/nosniff
```

## Decisiones y anti-patrones
- **NO** desactivar verificación OIDC ni RBAC mediante variables por defecto inseguras en producción.
- **NO** otorgar `roles/firebaseauth.admin`, `roles/logging.viewer` o `roles/secretmanager.secretAccessor` globalmente a todas las funciones; asignar solo a la SA específica que lo requiere.
- **NO** modificar `firestore.rules` sin el subagente especialista `firestore-rules-author`.

## Verificación / Definition of Done
- Cero vulnerabilidades críticas o altas abiertas.
- Tests de autorización (`401`/`403`/`503`), anti-SSRF y sellado SHA-256 pasan en `make validate`.
- `make test-tf` confirma postura segura en ambos stacks Terraform.

## Contrato de entrega del agente
El agente debe reportar:
1. Resumen ejecutivo de postura Zero-Trust por capa (Backend, Firestore, Infra, Frontend).
2. Hallazgos con severidad (Alta/Media/Baja), evidencia de archivo y fix recomendado.
3. Evidencia de ejecución de `make validate`.
