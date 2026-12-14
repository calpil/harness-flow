---
name: security-review
description: "Audita controles de seguridad Zero-Trust en Cloud Run Functions Go: Identity Platform RBAC, Google OIDC, App Check, DecodeJSONStrict, CORS y privacidad de logs."
---

# Security Review — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar antes de liberar una función a DEV/PROD o tras modificar middlewares de autenticación, autorización, entrada HTTP, CORS o configuración de `cloudbuild.yaml`.

## Inspección obligatoria
Inspecciona antes de concluir la revisión:
1. `function.go`: inicialización de `FirebaseVerifier`, `GoogleOIDCVerifier` y `AppCheckEnforced`.
2. `internal/adapter/in/http/router.go`: CORS, `SecurityHeaders`, `DecodeJSONStrict`, `RequireAppCheck` y mapeo RFC 7807.
3. `internal/adapter/in/oidc/router.go`: `RequireOIDC` y `NoStore` en rutas `/internal/*`.
4. `cloudbuild.yaml`: manejo seguro de `.git_read_token` (`chmod 600` y borrado inmediato) y flag `_EXPOSE_VIA_ALB`.

## Procedimiento ejecutable
1. **Verificar fail-closed en autenticación:** confirmar que las rutas protegidas por RBAC u OIDC devuelven `503`/`401`/`403` si falta verificador, token o permisos.
2. **Auditar decodificación de entrada:** verificar uso exclusivo de `platform.DecodeJSONStrict` con límite de bytes y `DisallowUnknownFields()`.
3. **Auditar CORS y cabeceras HTTP:** comprobar lista explícita de orígenes en `CORS_ALLOWED_ORIGINS` (nunca `*`), `SecurityHeaders` y `NoStore` en rutas sensibles/internas.
4. **Auditar privacidad y manejo de errores:** confirmar que no se exponen stack traces ni errores internos de Firestore en respuestas RFC 7807 y que los logs no registran JWT ni PII.
5. **Auditar despliegue CI/CD:** verificar que `cloudbuild.yaml` elimina `/workspace/.git_read_token`, desconfigura credenciales Git tras `go mod vendor` y solo ejecuta `--no-invoker-iam-check` cuando `_EXPOSE_VIA_ALB="true"`.

## Patrón de implementación
```text
Controles obligatorios:
  [x] Fail-closed en RequireRoles / RequireOIDC / RequireAppCheck
  [x] DecodeJSONStrict (1 MiB + DisallowUnknownFields)
  [x] SecurityHeaders + CORS allowlist + RFC 7807 sin stack traces
  [x] Token efímero Developer Connect limpiado en Cloud Build
```

## Decisiones y anti-patrones
- **NO** aceptar tokens sin validar firma criptográfica ni desactivar OIDC en producción.
- **NO** loguear encabezados `Authorization`, cookies ni cuerpos completos de requests.
- **NO** usar `--no-invoker-iam-check` en workers internos OIDC o Eventarc.

## Verificación / Definition of Done
- Tests de seguridad (`401`/`403`/`503`, JSON inválido, RFC 7807) pasan con `make test`.
- Cero hallazgos críticos o altos pendientes.

## Contrato de entrega del agente
El agente debe reportar:
1. Resumen de postura de seguridad por control evaluado.
2. Hallazgos clasificados (Alta/Media/Baja) con archivo y corrección.
3. Evidencia de `make validate`.
