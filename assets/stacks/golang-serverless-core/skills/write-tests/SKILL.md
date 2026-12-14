---
name: write-tests
description: Escribe pruebas unitarias y de concurrencia deterministas con -race para contracts/, platform/ y adapters/inmemory del núcleo compartido Go serverless sin credenciales GCP.
---

# Write Tests — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar al agregar nuevas utilidades, contratos o adaptadores en `pkg-*-core`, corregir bugs (regresiones) o reforzar cobertura de seguridad y concurrencia sin depender de red ni credenciales GCP.

## Inspección obligatoria
Inspecciona antes de redactar pruebas:
1. `contracts/*_test.go`: pruebas puras de validación de eventos, observabilidad y jerarquía RBAC.
2. `platform/*_test.go`: pruebas `httptest` de middlewares (`auth`, `appcheck`, `httpx`, `observability`, `cloudevents`).
3. `adapters/inmemory/` y `adapters/logging/`: pruebas de concurrencia bajo `-race` y bloqueo anti-SSRF.
4. `Makefile` y `scripts/check-architecture.py`: reglas de pruebas deterministas sin `time.Sleep`.

## Procedimiento ejecutable
1. **Clasificar el paquete a cubrir:** identificar si el cambio pertenece a `contracts/`, `platform/` o `adapters/`.
2. **Construir dobles deterministas:** inyectar relojes fijos, verificadores stub y dobles `inmemory` sin sockets externos ni acceso real a GCP.
3. **Cubrir camino feliz y bordes críticos:** incluir pruebas negativas de autorización (`401`/`403`/`503`), payloads JSON malformados o con campos desconocidos (`400`), bloqueo anti-SSRF (IPs privadas/metadata) y propagación W3C `traceparent`.
4. **Probar concurrencia real:** usar `t.Parallel()` y goroutines sincronizadas con `sync.WaitGroup` o canales (nunca `time.Sleep`) sobre estructuras compartidas en `adapters/inmemory/`.
5. **Ejecutar el gate completo:** correr `go vet ./...`, `go test -v -race -count=1 ./...` y `python3 scripts/check-architecture.py`.

## Patrón de implementación
```go
func TestAuthFailClosed(t *testing.T) {
    t.Parallel()
    req := httptest.NewRequest(http.MethodGet, "/api/v1/admin/ping", nil)
    rec := httptest.NewRecorder()
    handler := platform.RequireRoles(nil, "admin")(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
        w.WriteHeader(http.StatusOK)
    }))
    handler.ServeHTTP(rec, req)
    if rec.Code != http.StatusServiceUnavailable {
        t.Fatalf("esperado 503 fail-closed, obtenido %d", rec.Code)
    }
}
```

## Decisiones y anti-patrones
- **NO** usar `time.Sleep()` ni `<-time.After(...)` sueltos en tests (`check-architecture.py` los bloquea).
- **NO** requerir credenciales GCP ni conectividad a internet para pasar la suite unitaria.
- **NO** debilitar aserciones de seguridad ni saltar tests existentes.

## Verificación / Definition of Done
- `go vet ./...` y `go test -race -count=1 ./...` pasan sin advertencias ni carreras.
- `python3 scripts/check-architecture.py` finaliza en `[ARCH-OK]`.
- Todos los bordes negativos y de concurrencia quedan cubiertos.

## Contrato de entrega del agente
El agente debe reportar:
1. Pruebas añadidas por paquete (`contracts`, `platform`, `adapters`) y bordes validados.
2. Evidencia de `go test -race -count=1 ./...` y `check-architecture.py`.
