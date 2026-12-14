---
name: add-adapter
description: Implementa o extiende adaptadores reutilizables de infraestructura GCP en adapters/ del núcleo compartido Go serverless manteniendo paridad 100% con adapters/inmemory.
---

# Add Adapter — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar al agregar o modificar clientes reutilizables en `adapters/` (`firestore`, `pubsub`, `cloudtasks`, `logging`, `inmemory`) garantizando timeouts acotados, seguridad anti-SSRF, cero drivers SQL y paridad completa en memoria para pruebas locales sin credenciales GCP.

## Inspección obligatoria
Inspecciona antes de implementar el adaptador:
1. `adapters/inmemory/`: implementaciones deterministas concurrentes con `sync.RWMutex`.
2. `adapters/firestore/`, `adapters/pubsub/`, `adapters/cloudtasks/` y `adapters/logging/`: convenciones de inicialización, timeouts y propagación de contexto.
3. `contracts/`: interfaces y modelos compartidos consumidos por los adaptadores.
4. `firestore.rules` y `firestore.indexes.json`: verificar impacto sobre reglas o índices si el adaptador toca Firestore.

## Procedimiento ejecutable
1. **Definir o verificar la interfaz del adaptador:** exponer contratos acotados con `context.Context` sin filtrar detalles internos del SDK GCP hacia las capas superiores.
2. **Implementar el adaptador GCP con resiliencia:** propagar contexto, W3C `traceparent` y `X-Correlation-ID`, aplicar deadlines acotados (<= 20s en Cloud Tasks) y traducir errores técnicos a errores explícitos.
3. **Aplicar controles de seguridad saliente:** para llamadas HTTP o webhooks externos, exigir `https://`, bloquear redirecciones y validar DNS/IP en `DialContext` contra loopback, redes privadas, link-local y metadata (`169.254.169.254`).
4. **Implementar paridad exacta en `adapters/inmemory/`:** replicar semántica, atomicidad bajo `sync.RWMutex` y errores del adaptador real para ejecutar pruebas 100% offline.
5. **Validar concurrencia y arquitectura:** añadir pruebas unitarias concurrentes (`t.Parallel()`) en `adapters/*/*_test.go` y ejecutar `go vet ./...`, `go test -race -count=1 ./...` y `python3 scripts/check-architecture.py`.

## Patrón de implementación
```go
type InMemoryPublisher struct {
    mu     sync.RWMutex
    events []PublishedEvent
}

func (p *InMemoryPublisher) Publish(_ context.Context, topic string, payload []byte) error {
    p.mu.Lock()
    defer p.mu.Unlock()
    p.events = append(p.events, PublishedEvent{Topic: topic, Payload: append([]byte(nil), payload...)})
    return nil
}
```

## Decisiones y anti-patrones
- **NO** importar `database/sql`, `pgx`, `sqlx` ni ORMs SQL dentro del núcleo serverless.
- **NO** omitir la contraparte `adapters/inmemory/` al introducir un nuevo adaptador GCP.
- **NO** crear webhooks o clientes HTTP sin validación anti-SSRF ni timeouts explícitos.

## Verificación / Definition of Done
- `go test -race -count=1 ./adapters/...` pasa al 100% sin credenciales GCP.
- `python3 scripts/check-architecture.py` confirma cero drivers SQL y pureza intacta.
- Paridad contractual entre adaptador GCP e `inmemory` verificada.

## Contrato de entrega del agente
El agente debe reportar:
1. Adaptador GCP y contraparte `inmemory` implementados o modificados.
2. Timeouts, propagación de trazas y controles de seguridad aplicados.
3. Evidencia de `go test -race` y `check-architecture.py`.
