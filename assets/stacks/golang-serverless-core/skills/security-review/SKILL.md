---
name: security-review
description: "Audita postura Zero-Trust del núcleo compartido Go serverless: Identity Platform RBAC fail-closed, OIDC, App Check, DecodeJSONStrict, anti-SSRF en webhooks, privacidad de logs y firestore.rules."
---

# Security Review — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar antes de liberar cambios en `platform/`, `adapters/logging/` o `firestore.rules`, o durante revisiones de seguridad del núcleo compartido `pkg-*-core`.

## Inspección obligatoria
Inspecciona antes de concluir la auditoría:
1. `platform/auth.go` y `platform/appcheck.go`: fail-closed (`503`/`401`/`403`), validación criptográfica de Custom Claims y verificación Google OIDC.
2. `platform/httpx.go` y `platform/observability.go`: `DecodeJSONStrict`, `SecurityHeaders`, CORS allowlist, RFC 7807 sin stack traces y redacción de PII.
3. `adapters/logging/`: validación anti-SSRF en webhooks salientes (esquema HTTPS, sin redirecciones y validación DNS/IP en `DialContext`).
4. `firestore.rules`: bloqueo global de escrituras cliente (`allow write: if false`) y consultas acotadas.

## Procedimiento ejecutable
1. **Auditar autenticación y RBAC fail-closed:** confirmar que `RequireRoles`, `RequireAuthenticated` y `RequireOIDC` nunca hacen fail-open, validan firma/audiencia/SA y añaden `Cache-Control: no-store`.
2. **Auditar decodificación HTTP y cabeceras:** verificar límite de cuerpo (`MaxBytesReader`) + `DisallowUnknownFields()`, CORS por lista explícita (nunca `*`), RFC 7807 sin detalles internos y cabeceras seguras modernas.
3. **Auditar defensa anti-SSRF en webhooks:** comprobar rechazo de HTTP plano, bloqueo de redirecciones 3xx y denegación de IPs loopback, RFC1918, link-local y metadata (`169.254.169.254`) en `DialContext`.
4. **Auditar privacidad y logs:** verificar que ningún helper registra JWT, encabezados `Authorization`, cookies, correos completos, RUT ni payloads con PII.
5. **Auditar `firestore.rules` y vulnerabilidades:** confirmar `allow write: if false` en escrituras cliente, ausencia de RBAC basado en documentos Firestore y correr `govulncheck ./...` más `go test -race -count=1 ./...`.

## Patrón de implementación
```text
Controles Zero-Trust del núcleo compartido:
  [x] Fail-closed en RequireRoles / RequireOIDC / RequireAppCheck
  [x] DecodeJSONStrict (MaxBytesReader + DisallowUnknownFields)
  [x] Anti-SSRF DNS DialContext + CheckRedirect bloqueado
  [x] firestore.rules server-authoritative (allow write: if false)
  [x] Logs estructurados sin JWT ni PII
```

## Decisiones y anti-patrones
- **NO** editar `firestore.rules` sin delegar la autoría/auditoría al subagente especialista `firestore-rules-author`.
- **NO** aceptar tokens sin verificación criptográfica ni degradar controles de seguridad por variables vacías.
- **NO** permitir redirecciones automáticas ni resolución DNS sin filtro de IPs privadas en clientes webhook.

## Verificación / Definition of Done
- Tests de seguridad (`401`/`403`/`503`, JSON inválido, anti-SSRF) pasan con `go test -race -count=1 ./...`.
- `python3 scripts/check-architecture.py` confirma `firestore.rules` sin escrituras abiertas y cero drivers SQL.
- Cero hallazgos críticos o altos pendientes.

## Contrato de entrega del agente
El agente debe reportar:
1. Postura Zero-Trust evaluada por componente (`platform`, `adapters`, `firestore.rules`).
2. Hallazgos clasificados (Alta/Media/Baja) con archivo y corrección aplicada o propuesta.
3. Evidencia de `go test -race`, `check-architecture.py` y `govulncheck`.
