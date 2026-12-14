---
description: Controles Zero-Trust para Cloud Run Functions Go (Identity Platform RBAC, OIDC, App Check, CORS, RFC 7807 y privacidad)
globs: ["internal/**", "function.go", "cloudbuild.yaml"]
trigger: always_on
---

# Reglas de Seguridad en Cloud Run Functions Go (CALPIL)

- **Identidad y RBAC:** usar siempre `platform.RequireRoles`, `platform.RequireAuthenticated` u `platform.OptionalAuth` de `pkg-<producto>-core`; fallar cerrado (`503`/`401`/`403`) y confiar solo en Custom Claims firmados.
- **Endpoints Privados OIDC:** toda ruta `/internal/*` (Cloud Tasks / Cloud Scheduler) exige `platform.RequireOIDC` + `NoStore` y despliegue sin `--no-invoker-iam-check`.
- **Entrada y Salida HTTP:** decodificar JSON únicamente con `platform.DecodeJSONStrict` (límite 1 MiB + `DisallowUnknownFields`), devolver errores en RFC 7807 sin filtrar stack traces, aplicar `SecurityHeaders` y CORS allowlist explícita.
- **Privacidad en Logs:** jamás registrar JWT, `Authorization`, correos completos, RUT ni cuerpos de request con PII.
