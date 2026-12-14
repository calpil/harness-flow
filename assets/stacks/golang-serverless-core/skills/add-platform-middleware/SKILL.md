---
name: add-platform-middleware
description: Implementa o extiende middlewares y helpers transversales en platform/ del núcleo compartido Go serverless (Identity Platform RBAC, OIDC, App Check, RFC 7807, CORS y observabilidad).
---

# Add Platform Middleware — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar al agregar o ajustar utilidades transversales en `platform/` (autenticación, autorización RBAC, verificación OIDC, App Check, decodificación HTTP estricta, Problem Details RFC 7807, CORS o correlación W3C `traceparent`).

## Inspección obligatoria
Inspecciona antes de editar `platform/`:
1. `platform/auth.go` y `platform/appcheck.go`: políticas fail-closed, Custom Claims y validación OIDC.
2. `platform/httpx.go`: `DecodeJSONStrict`, `WriteJSON`, `WriteProblem`, `SecurityHeaders`, `NoStore` y `CORSMiddleware`.
3. `platform/observability.go` y `platform/cloudevents.go`: Cloud Logging JSON, W3C `traceparent` y `X-Correlation-ID`.
4. `platform/*_test.go`: pruebas deterministas de encabezados, códigos de estado y redacción de PII.

## Procedimiento ejecutable
1. **Validar alcance transversal:** confirmar que el middleware resuelve un requisito de plataforma común a múltiples Cloud Run Functions y no lógica de un caso de uso concreto.
2. **Garantizar diseño fail-closed:** ante verificador nulo, token ausente/inválido, audiencia incorrecta o permiso faltante, responder `503`, `401` o `403` en formato RFC 7807 (`application/problem+json`) con `Cache-Control: no-store`.
3. **Proteger límites de entrada y cabeceras:** mantener límites de tamaño (`MaxBytesReader`), rechazo de campos desconocidos, CORS por allowlist explícita y cabeceras seguras (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`).
4. **Propagar trazabilidad sin fugar PII:** preservar `X-Correlation-ID` y `traceparent` en el contexto y redactar cualquier token, `Authorization`, correo completo o dato sensible antes de loguear.
5. **Cubrir caminos negativos y concurrencia:** escribir pruebas `httptest` en `platform/*_test.go` probando éxito, fallo cerrado, headers y concurrencia bajo `go test -race -count=1 ./platform/...`.

## Patrón de implementación
```go
func RequireGuard(verifier Verifier) func(http.Handler) http.Handler {
    return func(next http.Handler) http.Handler {
        return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
            if verifier == nil {
                WriteProblem(w, r, http.StatusServiceUnavailable, "auth-unavailable", "verificador no configurado", nil)
                return
            }
            next.ServeHTTP(w, r)
        })
    }
}
```

## Decisiones y anti-patrones
- **NO** hacer fail-open cuando falte una dependencia de seguridad o variable de entorno crítica.
- **NO** habilitar CORS `*` ni emitir cabeceras obsoletas o inseguras.
- **NO** registrar tokens JWT, encabezados `Authorization` ni cuerpos completos de request en logs.

## Verificación / Definition of Done
- `go test -race -count=1 ./platform/...` pasa con pruebas positivas y negativas (`400`/`401`/`403`/`503`).
- `python3 scripts/check-architecture.py` finaliza sin infracciones.
- Documentación de configuración y variables de entorno actualizada.

## Contrato de entrega del agente
El agente debe reportar:
1. Middleware o helper añadido/modificado y su comportamiento fail-closed.
2. Cabeceras HTTP, códigos de error RFC 7807 y variables de entorno requeridas.
3. Evidencia de `go test -race` y `check-architecture.py`.
