---
description: Invariantes Zero-Trust en platform/, adapters/ y firestore.rules del núcleo compartido serverless
globs: ["platform/**", "adapters/**", "firestore.rules"]
trigger: always_on
---

# Reglas de Seguridad del Núcleo Compartido Go Serverless (CALPIL)

- **Identidad y RBAC (`platform/auth.go`):**
  - `RequireRoles`, `RequireAuthenticated` y `RequireOIDC` deben fallar cerrados (`fail-closed`: `503` sin verificador, `401` sin Bearer/OIDC válido, `403` sin rol o SA autorizada) y emitir `Cache-Control: no-store`.
  - Roles administrativos provienen exclusivamente de Custom Claims firmados en el JWT; jamás confiar en documentos Firestore para autorización.
- **Entrada HTTP y Observabilidad (`platform/httpx.go`, `platform/observability.go`):**
  - `DecodeJSONStrict` aplica `MaxBytesReader` + `DisallowUnknownFields()`.
  - Errores en RFC 7807 (`application/problem+json`) sin stack traces; aplicar `SecurityHeaders` (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`) y CORS con allowlist explícita (nunca `*`).
  - Prohibido registrar JWT, `Authorization`, cookies, correos completos, RUT o payloads con PII en logs.
- **Anti-SSRF (`adapters/logging/`):**
  - Todo envío saliente de webhooks exige `https://`, bloquea redirecciones y valida DNS/IP en `DialContext` rechazando loopback, redes privadas, link-local y metadata (`169.254.169.254`).
- **Firestore Server-Authoritative (`firestore.rules`):**
  - Denegar toda escritura directa de cliente (`allow write: if false`). Cualquier modificación a `firestore.rules` debe auditarse y delegarse al especialista `firestore-rules-author`.
