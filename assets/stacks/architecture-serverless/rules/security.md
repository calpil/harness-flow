---
description: Invariantes de seguridad Zero-Trust para Cloud Run Functions, Firestore, Identity Platform, OIDC, Anti-SSRF y Firebase Hosting
globs: ["services/**", "infra/**", "frontend/**"]
trigger: always_on
---

# Reglas de Seguridad Serverless (CALPIL)

- **Identidad y RBAC:**
  - Autenticación exclusiva vía **Google Cloud Identity Platform / Firebase Auth** (`platform.TokenVerifier`).
  - Roles administrativos (`admin`, `staff`, `viewer`) provienen ÚNICAMENTE de Custom Claims firmados en el JWT; jamás confiar en documentos Firestore para autorización.
  - Operaciones administrativas fallan cerradas (`fail-closed`: `503` sin verificador, `401` sin Bearer, `403` sin rol) y devuelven `Cache-Control: no-store`.
- **Protección de Endpoints Internos y Públicos:**
  - APIs públicas detrás de ALB (`ALLOW_INTERNAL_AND_GCLB`) aplican `CORSMiddleware` con lista explícita de orígenes (nunca `*`), `SecurityHeaders`, `DecodeJSONStrict` con límite de cuerpo y `RequireAppCheck` en producción.
  - Workers HTTP privados (`fn-task-worker`) usan `ALLOW_INTERNAL_ONLY` + IAM `roles/run.invoker` + validación de token Google OIDC (`platform.RequireOIDC`).
- **Firestore Server-Authoritative:**
  - Toda escritura de cliente se deniega (`allow write: if false`) en `services/pkg-<producto>-core/firestore.rules`.
  - Cualquier cambio a `firestore.rules` DEBE delegarse al subagente especialista `firestore-rules-author`.
- **Anti-SSRF y Privacidad (PII):**
  - Todo webhook saliente debe validar esquema `https://`, bloquear redirecciones y rechazar IPs loopback/privadas/link-local/metadata (`169.254.169.254`) en `DialContext`.
  - Prohibido registrar JWT, `Authorization`, correos completos, RUT o payloads con PII en logs de backend o telemetría del navegador.
- **IAM y Secretos:**
  - Cero claves JSON estáticas de Service Account. Usar Workload Identity / Developer Connect read tokens efímeros y Secret Manager por secreto específico.
