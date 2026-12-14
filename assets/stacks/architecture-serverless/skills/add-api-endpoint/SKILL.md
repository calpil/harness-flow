---
name: add-api-endpoint
description: Diseña e implementa endpoints HTTP REST en funciones fn-*-api usando Chi v5, validación estricta JSON, RFC 7807 ProblemDetail, CORS, RBAC y observabilidad.
---

# Add API Endpoint — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar cuando se requiera agregar o modificar un endpoint HTTP en una Cloud Run Function API (`fn-workitems-api`, `fn-admin-api` o nuevas APIs HTTP) asegurando cumplimiento de contratos RFC 7807, trazabilidad `X-Correlation-ID`, autorización por Custom Claims y ruteo en Global External ALB.

## Inspección obligatoria
Antes de escribir código, inspecciona:
1. `services/pkg-<producto>-core/platform/httpx.go`: helpers `DecodeJSONStrict`, `WriteJSON`, `WriteProblem`, `SecurityHeaders`, `NoStore` y `CORSMiddleware`.
2. `services/fn-workitems-api/internal/adapter/in/http/router.go`: ejemplo de mapeo de errores de dominio a RFC 7807 y `X-Idempotency-Key`.
3. `services/fn-admin-api/internal/adapter/in/http/router.go`: ejemplo de rutas protegidas con `RequireRoles(verifier, "admin")` y `NoStore`.
4. `infra/stacks/shared-edge/loadbalancer.tf`: verificar que el prefijo de ruta esté mapeado en `path_matcher`.

## Procedimiento ejecutable
1. **Validar la frontera de dominio y aplicación:** agregar o extender el caso de uso en `internal/application/` y las reglas puras en `internal/domain/` antes de tocar el adaptador HTTP.
2. **Definir DTOs explícitos:** crear structs de request y response en `internal/adapter/in/http/dto.go`; nunca exponer structs internos de Firestore directamente.
3. **Aplicar seguridad en el grupo de rutas:** elegir middleware acorde al endpoint (`RequireRoles`, `RequireAuthenticated`, `OptionalAuth` + `RequireAppCheck`, y `NoStore` en rutas sensibles/admin).
4. **Decodificar y validar entrada estrictamente:** usar `platform.DecodeJSONStrict` con `platform.DefaultMaxBodyBytes` y mapear errores de dominio a `platform.WriteProblem` (`400`, `401`, `403`, `404`, `409`, `500`).
5. **Sincronizar el borde ALB:** si el endpoint introduce un nuevo prefijo de ruta fuera de los `path_rule` existentes, actualizar `infra/stacks/shared-edge/loadbalancer.tf` y `tests/shared_edge.tftest.hcl`.
6. **Escribir pruebas de integración HTTP:** agregar casos en `router_test.go` cubriendo camino feliz, autorización (`401`/`403`), validación (`400`), conflictos (`409`) y eco de `X-Correlation-ID`.

## Patrón de implementación
```go
r.Post("/api/v1/recurso", func(w http.ResponseWriter, req *http.Request) {
    var body createRequest
    if err := platform.DecodeJSONStrict(w, req, &body, platform.DefaultMaxBodyBytes); err != nil {
        platform.WriteProblem(w, req, http.StatusBadRequest, "invalid-json", "cuerpo JSON invalido", nil)
        return
    }
    res, err := svc.Execute(req.Context(), toCommand(body, req))
    if err != nil {
        writeDomainError(w, req, err)
        return
    }
    platform.WriteJSON(w, http.StatusCreated, toResponse(res))
})
```

## Decisiones y anti-patrones
- **NO** devolver errores en texto plano ni exponer stack traces o detalles internos de Firestore en respuestas HTTP.
- **NO** usar `json.NewDecoder(r.Body).Decode` sin `MaxBytesReader` ni `DisallowUnknownFields`.
- **NO** colocar reglas de negocio dentro de los handlers Chi; delegar siempre a `internal/application/`.
- **NO** habilitar CORS con `*` en APIs autenticadas; usar lista explícita de orígenes.

## Verificación / Definition of Done
- Todos los tests de `router_test.go` pasan con `go test -race -count=1 ./...`.
- Respuestas de error verifican `Content-Type: application/problem+json` y campo `correlation_id`.
- `make test-arch` y `make test-tf` (si cambió el ALB) pasan en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Método, ruta, requisitos RBAC/AppCheck y códigos HTTP del endpoint.
2. Cambios realizados en dominio, aplicación, adaptador HTTP y ALB (si aplicó).
3. Evidencia de ejecución de tests HTTP con `-race`.
