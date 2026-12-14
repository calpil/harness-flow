---
name: add-persistence
description: Agrega o modifica persistencia en Cloud Firestore Native con transacciones ACID, mapeo explícito record-domain y paridad 100% en MemoryRepository.
---

# Add Persistence — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al agregar nuevas consultas, transacciones ACID o colecciones en `internal/adapter/out/persistence/`, manteniendo la pureza de `internal/domain/` y la paridad exacta con `memory.go`.

## Inspección obligatoria
Inspecciona antes de editar código:
1. `internal/application/ports.go`: interfaces de repositorio en términos exclusivos del dominio.
2. `internal/adapter/out/persistence/firestore.go`: mapeo explícito `workItemRecord <-> domain.WorkItem` y transacciones ACID.
3. `internal/adapter/out/persistence/memory.go`: implementación concurrente segura `sync.RWMutex`.

## Procedimiento ejecutable
1. **Declarar el contrato en `internal/application/ports.go`:** usar exclusivamente tipos de `internal/domain` y `context.Context`.
2. **Definir structs privados de persistencia en `firestore.go`:** aislar las etiquetas `firestore:"..."` en la capa de adaptador de salida y mapear con `toRecord` / `fromRecord`.
3. **Implementar atomicidad Firestore:** usar `client.RunTransaction` para escrituras con invariantes o claves de idempotencia y `ref.Create` para deduplicación de eventos.
4. **Implementar paridad exacta en `memory.go`:** reproducir los mismos resultados, ordenamientos y errores centinela (`domain.ErrNotFound`, `domain.ErrInvalidTransition`) bajo `sync.RWMutex`.
5. **Revisar índices y reglas compartidas:** si la consulta combina filtros y ordenamiento nuevos, coordinar actualización de `firestore.indexes.json` y delegar cambios de `firestore.rules` al especialista `firestore-rules-author` en `pkg-<producto>-core`.

## Patrón de implementación
```go
err := r.client.RunTransaction(ctx, func(_ context.Context, tx *fs.Transaction) error {
    // Lectura -> validacion de invariante de dominio -> escritura atomica
    return nil
})
```

## Decisiones y anti-patrones
- **NO** importar `cloud.google.com/go/firestore` ni colocar tags `firestore:"..."` en `internal/domain/`.
- **NO** agregar `database/sql`, `pgx` ni ORMs; la arquitectura es 100% Firestore Native.
- **NO** devolver errores crudos de gRPC (`codes.NotFound`) hacia `application`; traducir siempre a `domain.ErrNotFound`.

## Verificación / Definition of Done
- `make test` ejecuta pruebas concurrentes con `-race` sobre `memory.go`.
- `make test-arch` confirma cero fugas del SDK Firestore hacia `domain` y `application`.
- `make validate` en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Operaciones de repositorio implementadas y uso de transacciones ACID.
2. Colecciones Firestore e índices compuestos impactados.
3. Evidencia de `make validate`.
