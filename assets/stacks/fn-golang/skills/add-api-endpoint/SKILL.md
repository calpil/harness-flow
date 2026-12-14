---
name: add-api-endpoint
description: Crea o modifica endpoints HTTP REST en Cloud Run Functions Go con Chi v5, DecodeJSONStrict, RFC 7807 ProblemDetail, RBAC Custom Claims y X-Idempotency-Key.
---

# Add API Endpoint — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al agregar o modificar endpoints HTTP en `internal/adapter/in/http/` asegurando cumplimiento de RFC 7807, trazabilidad `X-Correlation-ID`, seguridad y contrato OpenAPI 3.0.

## Inspección obligatoria
Inspecciona antes de editar código:
1. `internal/adapter/in/http/router.go` y `internal/adapter/in/http/dto.go`: estructura Chi, middlewares de `pkg-<producto>-core/platform` y DTOs explícitos.
2. `api/openapi.yaml`: contrato HTTP vigente de la función.
3. `internal/adapter/in/http/router_test.go`: pruebas HTTP sin sockets con `httptest`.

## Procedimiento ejecutable
1. **Confirmar caso de uso en `internal/application/`:** delegar toda lógica y validación de negocio al servicio de aplicación.
2. **Definir DTOs en `dto.go`:** separar modelos de transporte de entidades de dominio y registros Firestore.
3. **Configurar middlewares de seguridad:** aplicar `ObservabilityMiddleware`, `SecurityHeaders`, `CORSMiddleware`, `OptionalAuth`/`RequireRoles`, `RequireAppCheck` y `NoStore` según sensibilidad de la ruta.
4. **Decodificar y mapear errores:** leer cuerpos con `platform.DecodeJSONStrict` y traducir errores de dominio con `platform.WriteProblem` (`400`, `401`, `403`, `404`, `409`, `500`).
5. **Actualizar OpenAPI y pruebas HTTP:** documentar la ruta en `api/openapi.yaml` y añadir tests en `router_test.go` cubriendo éxito, validación, idempotencia y `X-Correlation-ID`.

## Patrón de implementación
```go
if err := platform.DecodeJSONStrict(w, req, &body, platform.DefaultMaxBodyBytes); err != nil {
    platform.WriteProblem(w, req, http.StatusBadRequest, "invalid-json", "cuerpo JSON invalido", nil)
    return
}
```

## Decisiones y anti-patrones
- **NO** colocar lógica de negocio ni consultas directas a Firestore dentro de handlers Chi.
- **NO** emitir errores en texto plano ni filtrar errores internos de GCP al cliente.
- **NO** habilitar CORS con comodín `*` en endpoints con autenticación Bearer.

## Verificación / Definition of Done
- `go test -race -count=1 ./internal/adapter/in/http/...` pasa al 100%.
- Respuestas de error verifican `application/problem+json` y `correlation_id`.
- `make validate` en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Rutas, métodos, códigos HTTP y requisitos de autorización/AppCheck.
2. Actualizaciones en `dto.go`, `router.go` y `api/openapi.yaml`.
3. Evidencia de `make validate`.
