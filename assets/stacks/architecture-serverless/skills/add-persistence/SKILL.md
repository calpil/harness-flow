---
name: add-persistence
description: Agrega o extiende colecciones en Cloud Firestore Native con adaptadores duales (Firestore ACID e In-Memory), índices compuestos y reglas de seguridad server-authoritative.
---

# Add Persistence — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar cuando se requiera persistir una nueva entidad o colección en Cloud Firestore Native, modificar índices compuestos o actualizar reglas de seguridad manteniendo paridad total con `inmemory` y escritura estrictamente server-authoritative.

## Inspección obligatoria
Antes de editar código o reglas, inspecciona:
1. `services/fn-workitems-api/internal/adapter/out/persistence/firestore.go`: patrón de mapeo explícito `record <-> domain` y transacciones ACID.
2. `services/fn-workitems-api/internal/adapter/out/persistence/memory.go`: paridad concurrente segura con `sync.RWMutex`.
3. `services/pkg-<producto>-core/firestore.rules` y `services/pkg-<producto>-core/firestore.indexes.json`: contrato de seguridad e índices compuestos.

## Procedimiento ejecutable
1. **Definir puerto de salida en `internal/application/`:** expresar operaciones en términos de tipos de dominio y errores centinela del dominio, sin tipos del SDK de Firestore.
2. **Definir registros DTO internos de persistencia:** en `internal/adapter/out/persistence/firestore.go`, mapear explícitamente `domain.Entity <-> record` con tags `firestore:"..."` sin contaminar `internal/domain/`.
3. **Implementar atomicidad e idempotencia:** usar `client.RunTransaction` para operaciones compuestas (idempotencia + creación, transiciones de estado, reservas) y `Create` para deduplicación atómica.
4. **Implementar paridad exacta en `memory.go`:** replicar los mismos invariantes y errores centinela usando `sync.RWMutex` para pruebas deterministas y desarrollo sin GCP.
5. **Actualizar índices compuestos:** si la consulta combina `Where` + `OrderBy` en campos distintos, declarar el índice en `services/pkg-<producto>-core/firestore.indexes.json`.
6. **Actualizar `firestore.rules` vía especialista:** delegar obligatoriamente cualquier edición de `services/pkg-<producto>-core/firestore.rules` al subagente `firestore-rules-author`, manteniendo `allow write: if false` para clientes y lecturas mínimas por Custom Claims / owner.

## Patrón de implementación
```go
type entityRecord struct {
    ID        string    `firestore:"id"`
    Status    string    `firestore:"status"`
    CreatedAt time.Time `firestore:"created_at"`
    UpdatedAt time.Time `firestore:"updated_at"`
}
```

## Decisiones y anti-patrones
- **NO** importar `cloud.google.com/go/firestore` ni etiquetas `firestore:"..."` dentro de `internal/domain/` de una función.
- **NO** permitir escrituras directas desde clientes web/móvil en colecciones críticas; todo pasa por Cloud Run Functions con Admin SDK.
- **NO** mezclar SQL/PostgreSQL ni ORMs dentro de el workspace serverless.
- **NO** editar `firestore.rules` manualmente saltándose al subagente `firestore-rules-author` y la verificación en emulador.

## Verificación / Definition of Done
- Repositorio `memory.go` y pruebas de casos de uso pasan con `go test -race -count=1 ./...`.
- `python3 scripts/check-architecture.py` confirma cero fugas del SDK Firestore hacia `domain` o `application`.
- `firestore.indexes.json` es JSON válido y `firestore.rules` compila y pasa pruebas de seguridad.

## Contrato de entrega del agente
El agente debe reportar:
1. Colección Firestore, esquema de campos e índices compuestos añadidos.
2. Garantía de paridad `firestore.go` vs `memory.go` y uso de transacciones ACID.
3. Resultado de verificación de `firestore.rules` y `make validate`.
