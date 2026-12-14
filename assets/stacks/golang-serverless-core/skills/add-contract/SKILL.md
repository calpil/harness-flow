---
name: add-contract
description: Crea o evoluciona contratos puros en contracts/ del núcleo compartido Go serverless (eventos versionados, modelos de observabilidad y reglas RBAC) sin dependencias externas.
---

# Add Contract — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar al agregar o evolucionar contratos compartidos entre múltiples Cloud Run Functions (`contracts/events.go`, `contracts/observability.go`, `contracts/rbac.go`) garantizando Go puro, compatibilidad SemVer y cero acoplamiento a transporte o SDKs GCP.

## Inspección obligatoria
Inspecciona antes de modificar contratos:
1. `contracts/events.go`: sobres versionados de eventos (`schema_version`, `event_id`, `occurred_at`, `traceparent`).
2. `contracts/observability.go` y `contracts/rbac.go`: modelos y validadores puros vigentes.
3. `scripts/check-architecture.py`: reglas de pureza directa y transitiva para `contracts/`.
4. `go.mod`: verificar que el cambio no requiera dependencias externas nuevas.

## Procedimiento ejecutable
1. **Confirmar carácter transversal del contrato:** verificar que el tipo, evento o validador realmente se comparte entre dos o más funciones; si pertenece a un solo dominio, debe vivir en `internal/domain/` de su función.
2. **Diseñar tipos puros y versionados:** incluir `schema_version` en sobres de eventos y validadores explícitos en Go estándar, sin etiquetas ni imports de Firestore, HTTP o Pub/Sub.
3. **Preservar compatibilidad hacia atrás:** agregar campos opcionales con `omitempty` o incrementar `schema_version` cuando exista un cambio incompatible para consumidores asíncronos.
4. **Escribir pruebas unitarias puras:** añadir casos en `contracts/*_test.go` cubriendo validación exitosa, inputs inválidos, serialización JSON determinista y compatibilidad con versiones previas.
5. **Validar pureza y suite completa:** ejecutar `go vet ./...`, `go test -race -count=1 ./...` y `python3 scripts/check-architecture.py`.

## Patrón de implementación
```go
package contracts

import "time"

type DomainEventEnvelope[T any] struct {
    SchemaVersion string    `json:"schema_version"`
    EventID       string    `json:"event_id"`
    EventType     string    `json:"event_type"`
    OccurredAt    time.Time `json:"occurred_at"`
    Payload       T         `json:"payload"`
}
```

## Decisiones y anti-patrones
- **NO** importar `net/http`, `cloud.google.com/go/*`, `firebase.google.com/go/*`, `platform/` ni `adapters/` desde `contracts/`.
- **NO** mover entidades o máquinas de estado específicas de una sola función dentro del núcleo compartido.
- **NO** cambiar el nombre JSON de campos persistidos o publicados sin plan de migración coordinado.

## Verificación / Definition of Done
- `go test -race -count=1 ./contracts/...` pasa al 100%.
- `python3 scripts/check-architecture.py` confirma pureza directa y transitiva de `contracts/`.
- Versionado de contrato y pruebas de regresión documentadas.

## Contrato de entrega del agente
El agente debe reportar:
1. Contratos o eventos agregados/modificados y su `schema_version`.
2. Impacto SemVer (patch, minor o major) sobre funciones consumidoras.
3. Evidencia de `go test -race` y `check-architecture.py`.
