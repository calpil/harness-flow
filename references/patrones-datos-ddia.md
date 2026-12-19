# Patrones de Confiabilidad y Sistemas de Datos (DDIA) en Harness Flow

Referencia técnica y guía de implementación de patrones de arquitectura de datos que aplican principios de **Martin Kleppmann** (*Designing Data-Intensive Applications - DDIA*) para backends en **Golang**, **.NET**, **Spring Boot**, **NestJS** y frontends en **Angular**. Los nombres *Transactional Outbox* e *Idempotency-Key* vienen de la industria: el libro trata el problema (la escritura doble y el CDC del capítulo 11, los identificadores de operación de punta a punta del capítulo 12), no esos nombres.

Este archivo es el dueño de **cómo** se implementan esos patrones en el arnés. El libro entero entra además como trece skills, una por capítulo más la del revisor (`skills/ddia-*`), que dan el **porqué** y los casos límite. Mapa: [`ddia-kleppmann.md`](ddia-kleppmann.md).

---

## 1. El Problema del Dual-Write y la Falacia de la Red Confiable

En sistemas distribuidos y APIs web, uno de los errores arquitectónicos más frecuentes y destructivos es la **doble escritura no atómica (*Dual-Write*)**:

```text
❌ ANTI-PATRÓN DUAL-WRITE:
1. db.Save(order)           -> Éxito en PostgreSQL.
2. messageBroker.Publish()   -> Fallo de red / Timeout / Caída de broker.
RESULTADO: La base de datos tiene la orden, pero ningún consumidor fue notificado. Inconsistencia permanente.
```

Incluso si se invierte el orden (primero publicar y luego guardar en BD), si la base de datos falla por una violación de restricción única, el evento ya viajó por la red y no se puede cancelar.

La falla parcial no es el único problema. Hay también una **carrera** (cap. 11): dos clientes escriben el mismo dato casi a la vez. La base recibe A y después B; el broker, el índice o la caché reciben B y después A. Las cuatro escrituras salen bien, nadie ve un error y los dos almacenes quedan distintos para siempre. Lo único que la evita es una sola fuente con orden (la base) de la que se derivan las demás copias. Por eso una caché o un índice propio actualizados a mano después de la base tienen el mismo defecto, aunque el registro de normas solo marque como bloqueante el caso del broker o la API externa.

**Coordinar los dos almacenes con una transacción distribuida (2PC/XA) logra la atomicidad, pero a un costo que el arnés no paga entre servicios** (cap. 9): si cae el coordinador, los participantes quedan en duda y retienen locks; el coordinador es un punto único de falla; los servidores de aplicación pasan a tener estado y las fallas se amplifican. El libro reporta además transacciones distribuidas de MySQL más de 10 veces más lentas que las de un nodo. XA o 2PC entre servicios es hallazgo mayor de la norma `datos`.

---

## 2. Patrón 1: Transactional Outbox (Persistencia y Eventos Atómicos)

### Concepto
En lugar de escribir en dos sistemas distintos, el servicio escribe **la entidad de negocio y el evento en la misma base de datos relacional y dentro de la misma transacción local ACID**.

```mermaid
sequenceDiagram
    autonumber
    actor Cliente as Cliente / Frontend
    participant UseCase as Caso de Uso (Application)
    participant Repo as Repositorio (Dapper / pgx)
    participant DB as PostgreSQL (Misma TX ACID)
    participant Relay as Outbox Relay (Worker / CDC)
    participant Broker as Broker / Webhook / Email

    Cliente->>UseCase: Crear Entidad (Command)
    UseCase->>Repo: Guardar entidad y evento
    Note over Repo,DB: Inicia Transacción Local BEGIN
    Repo->>DB: INSERT INTO work_items (...)
    Repo->>DB: INSERT INTO outbox_events (id, event_type, payload, status)
    Note over Repo,DB: COMMIT Atómico (Éxito o Rollback total)
    Repo-->>UseCase: Confirmado
    UseCase-->>Cliente: HTTP 201 Created

    rect rgb(240, 245, 255)
    Note over Relay,Broker: Procesamiento Asíncrono Desacoplado
    Relay->>DB: SELECT ... WHERE status = 'pending' ORDER BY seq (un relay por partición de aggregate_id)
    Relay->>Broker: Publicar evento / Enviar HTTP
    Broker-->>Relay: Confirmación
    Relay->>DB: UPDATE outbox_events SET status = 'published' WHERE id = @Id
    end
```

### Lo que el relay garantiza y lo que no
- **Publica al menos una vez.** Si el relay cae entre publicar y marcar, otro lo publica de nuevo. El consumidor descarta el repetido: guarda el id del evento con restricción única en la misma transacción que su efecto (`ddia-11-procesamiento-de-streams`). Un consumidor que no descarta repetidos es el hallazgo mayor "repetir duplica" de la norma `datos`.
- **No conserva el orden por agregado si varios workers toman filas con `FOR UPDATE SKIP LOCKED`.** Tampoco `created_at DEFAULT NOW()`: en PostgreSQL es la hora de inicio de la transacción, no la de commit. Si el consumidor necesita el orden de un agregado, usa un solo relay por partición de `aggregate_id` (bajo un lock o un lease) y manda la `version` de la entidad en el payload, para que el consumidor descarte una versión menor que la que ya aplicó. Un relay que avanza "desde el último id visto" sobre una secuencia se salta ids que confirman tarde: elige filas por estado (`ddia-09-consistencia-y-consenso`).
- **No sobrevive a todo failover.** Con réplica asíncrona, el nuevo primario puede no tener una fila cuyo evento ya salió. El SDD dice si el consumidor tolera un evento cuya entidad no existe (`ddia-05-replicacion`).
- **No se purga solo.** Las filas publicadas se borran después de N días con un job; el `payload` con datos personales no queda para siempre (`ddia-03-almacenamiento-e-indices`, `ddia-12-datos-derivados-y-correccion`).

### Esquema SQL Canónico de la Tabla Outbox
```sql
CREATE TABLE IF NOT EXISTS outbox_events (
    id UUID PRIMARY KEY,
    aggregate_type VARCHAR(64) NOT NULL,
    aggregate_id VARCHAR(64) NOT NULL,
    event_type VARCHAR(128) NOT NULL,
    event_version INT NOT NULL DEFAULT 1, -- esquema con que se escribió el payload (cap. 4)
    seq BIGSERIAL NOT NULL,               -- orden de inserción dentro de la partición del relay
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ NULL,
    status VARCHAR(16) NOT NULL DEFAULT 'pending', -- pending, published, failed
    retry_count INT NOT NULL DEFAULT 0,
    last_error TEXT NULL
);

CREATE INDEX IF NOT EXISTS idx_outbox_events_pending 
ON outbox_events (created_at) 
WHERE status = 'pending';
```

---

### Implementación en Golang (`pgx`)

```go
package adapter

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/google/uuid"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// ErrConflictoDeVersion: otro escritor cambió la fila después de que el cliente la leyó (HTTP 409).
var ErrConflictoDeVersion = errors.New("conflicto de version")

type PostgresWorkItemRepository struct {
	pool *pgxpool.Pool
}

func (r *PostgresWorkItemRepository) SaveWithOutbox(ctx context.Context, item WorkItemEntity, event DomainEvent) error {
	tx, err := r.pool.Begin(ctx)
	if err != nil {
		return fmt.Errorf("iniciar transaccion: %w", err)
	}
	defer tx.Rollback(ctx)

	// 1. Guardar entidad de negocio. El UPDATE compara la version que leyo el cliente:
	//    sin ese WHERE, el upsert pisa la fila de otro escritor (actualizacion perdida).
	const qEntity = `
		INSERT INTO work_items (id, title, status, version, updated_at)
		VALUES ($1, $2, $3, 1, NOW())
		ON CONFLICT (id) DO UPDATE
		SET title = EXCLUDED.title, status = EXCLUDED.status,
		    version = work_items.version + 1, updated_at = NOW()
		WHERE work_items.version = $4;
	`
	tag, err := tx.Exec(ctx, qEntity, item.ID, item.Title, item.Status, item.Version)
	if err != nil {
		return fmt.Errorf("insertar entidad: %w", err)
	}
	if tag.RowsAffected() == 0 {
		return ErrConflictoDeVersion
	}

	// 2. Guardar evento en Outbox (Misma Transacción)
	payloadBytes, err := json.Marshal(event)
	if err != nil {
		return fmt.Errorf("serializar evento outbox: %w", err)
	}

	const qOutbox = `
		INSERT INTO outbox_events (id, aggregate_type, aggregate_id, event_type, event_version, payload, status)
		VALUES ($1, $2, $3, $4, $5, $6, 'pending');
	`
	if _, err := tx.Exec(ctx, qOutbox, uuid.New(), "WorkItem", item.ID.String(), event.EventType(), event.EventVersion(), payloadBytes); err != nil {
		return fmt.Errorf("insertar outbox: %w", err)
	}

	return tx.Commit(ctx)
}
```

---

### Implementación en C# / .NET 10 (`Dapper` + `Npgsql`)

```csharp
namespace MiProyecto.Infrastructure.Persistence.Dapper;

using System.Data;
using System.Text.Json;
using Dapper;
using Npgsql;

public class DapperWorkItemRepository : IWorkItemRepository
{
    private readonly NpgsqlDataSource _dataSource;

    public DapperWorkItemRepository(NpgsqlDataSource dataSource)
    {
        _dataSource = dataSource;
    }

    public async Task SaveWithOutboxAsync(WorkItem item, IDomainEvent @event, CancellationToken ct)
    {
        await using var connection = await _dataSource.OpenConnectionAsync(ct);
        await using var transaction = await connection.BeginTransactionAsync(IsolationLevel.ReadCommitted, ct);

        try
        {
            // 1. Persistir Entidad de Negocio. El UPDATE compara la version que leyo el cliente:
            //    sin ese WHERE, el upsert pisa la fila de otro escritor (actualizacion perdida).
            const string sqlEntity = @"
                INSERT INTO work_items (id, title, status, version, updated_at)
                VALUES (@Id, @Title, @Status, 1, NOW())
                ON CONFLICT (id) DO UPDATE
                SET title = EXCLUDED.title, status = EXCLUDED.status,
                    version = work_items.version + 1, updated_at = NOW()
                WHERE work_items.version = @ExpectedVersion;";

            var filas = await connection.ExecuteAsync(sqlEntity, new {
                Id = item.Id.Value,
                Title = item.Title,
                Status = item.Status.ToString(),
                ExpectedVersion = item.Version
            }, transaction);
            if (filas == 0)
            {
                throw new ConflictoDeVersionException(item.Id.Value, item.Version); // HTTP 409
            }

            // 2. Persistir Evento en Outbox (Misma Transacción Local)
            const string sqlOutbox = @"
                INSERT INTO outbox_events (id, aggregate_type, aggregate_id, event_type, event_version, payload, status)
                VALUES (@Id, @AggregateType, @AggregateId, @EventType, @EventVersion, @Payload::jsonb, 'pending');";

            var outboxRecord = new {
                Id = Guid.NewGuid(),
                AggregateType = "WorkItem",
                AggregateId = item.Id.Value.ToString(),
                EventType = @event.GetType().Name,
                EventVersion = @event.Version,
                Payload = JsonSerializer.Serialize(@event, @event.GetType())
            };

            await connection.ExecuteAsync(sqlOutbox, outboxRecord, transaction);

            await transaction.CommitAsync(ct);
        }
        catch
        {
            await transaction.RollbackAsync(ct);
            throw;
        }
    }
}
```

---

## 3. Patrón 2: Idempotency-Key (Tolerancia a Reintentos de Red)

### El Problema de la Red No Confiable (Capítulos 8 y 12 DDIA)
En internet, un *timeout* significa únicamente que el cliente no recibió respuesta; no significa que el servidor no procesó la solicitud. Si el cliente reintenta la mutación sin clave de idempotencia, se crean entidades duplicadas o se efectúan múltiples cobros.

El capítulo 12 agrega el argumento de punta a punta: el reenvío manual del usuario tras un error también es un reintento, y ninguna capa intermedia lo ve. Por eso **la clave nace una vez por intención del usuario, en el cliente** (al abrir el formulario o al pulsar "Pagar"), viaja igual en cada reintento y en cada reenvío, y se guarda con restricción única **en la misma transacción que el efecto**.

### Flujo del Middleware de Idempotencia
```mermaid
flowchart TD
    Req["Petición HTTP con Cabecera 'Idempotency-Key: <uuid>'"] --> Ins{"INSERT de la clave ON CONFLICT DO NOTHING<br/>¿filas afectadas = 1?"}
    Ins -- "1: clave nueva" --> Exec["Ejecutar el caso de uso y guardar status y respuesta<br/>en la MISMA transacción que el efecto"]
    Exec --> Resp["Devolver Respuesta al Cliente"]
    Ins -- "0: la clave ya existía" --> Estado{"¿Estado de la clave?"}
    Estado -- "completed, mismo request_hash" --> Cache["Devolver Respuesta Almacenada (Mismo Status & Body)"]
    Estado -- "completed, otro request_hash" --> Otro["HTTP 422: la clave se reusó con otra intención"]
    Estado -- "in_progress vigente" --> Conflict["HTTP 409 Conflict (Petición en curso)"]
    Estado -- "in_progress vencida" --> Retomar["Retomar con escritura condicional:<br/>el dueño que vuelve tarde no pisa la respuesta"]
```

Nunca "preguntar si existe y después registrar": entre las dos sentencias entra otra petición con la misma clave. Decide la restricción única (`ddia-09-consistencia-y-consenso`). La clave vive en PostgreSQL con su índice único, no en un caché: un caché con réplica asíncrona puede perder la clave en un failover.

Si el efecto vive en la misma base, la clave entra en la misma transacción y no hace falta `in_progress`: la segunda petición espera el commit de la primera y ve la clave. Si el efecto es externo (un cobro en una pasarela), la clave se registra `in_progress` en su propia transacción con un vencimiento (`locked_until`), como un *lease*: un dueño que se pausó o murió no bloquea la clave para siempre, y su escritura final es condicional para no pisar a quien la retomó (`ddia-08-problemas-distribuidos`).

### Esquema SQL de Idempotencia
```sql
CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_key VARCHAR(128) PRIMARY KEY,
    user_id VARCHAR(64) NULL,
    request_path VARCHAR(256) NOT NULL,
    request_hash VARCHAR(64) NOT NULL, -- SHA256 del cuerpo para validar que no cambió la intención
    response_status INT NULL,
    response_body JSONB NULL,
    locked_until TIMESTAMPTZ NULL,  -- vencimiento del 'in_progress' cuando el efecto es externo
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Cubre la ventana más larga en que el cliente puede reintentar o reenviar (criterio del arnés);
    -- 24 h es un punto de partida, no una regla. Si vence antes, el AC dice qué pasa.
    expires_at TIMESTAMPTZ NOT NULL DEFAULT NOW() + INTERVAL '24 hours'
);
```

### Interceptor en Angular (`HttpClient`)
Un interceptor que genera la clave en cada petición **no sirve**: un `retry` vuelve a pasar la petición original por toda la cadena de interceptores, y cada intento saldría con otra clave. La clave la crea quien llama, una vez por intención, y la pasa en el contexto de la petición; el interceptor solo la copia a la cabecera:

```typescript
import { HttpContext, HttpContextToken, HttpInterceptorFn } from '@angular/common/http';

/** La clave de la intención del usuario. La crea quien llama, antes del primer intento. */
export const IDEMPOTENCY_KEY = new HttpContextToken<string | null>(() => null);

export const idempotencyInterceptor: HttpInterceptorFn = (req, next) => {
  const clave = req.context.get(IDEMPOTENCY_KEY);
  if (!clave || req.headers.has('Idempotency-Key')) {
    return next(req);
  }
  return next(req.clone({ headers: req.headers.set('Idempotency-Key', clave) }));
};

// En el servicio: la clave nace con la intención (el formulario la guarda hasta el éxito,
// así el reenvío manual del usuario lleva la misma) y se reusa en cada reintento automático.
pagar(pedidoId: string, clave: string) {
  return this.http.post(`/api/v1/pedidos/${pedidoId}/pagos`, {}, {
    context: new HttpContext().set(IDEMPOTENCY_KEY, clave),
  }).pipe(retry({ count: 3, delay: 500 }));
}
```

---

## 4. Patrón 3: Control de Concurrencia (operación atómica u OCC)

### El Problema de las Actualizaciones Perdidas (*Lost Updates*)
Cuando dos usuarios o workers leen el mismo registro simultáneamente, lo modifican en memoria y lo guardan, la última escritura sobrescribe ciegamente a la primera sin que nadie se entere (*Lost Update*).

```text
Usuario A: Lee WorkItem #1 (Status: Todo, Versión: 1)
Usuario B: Lee WorkItem #1 (Status: Todo, Versión: 1)
Usuario A: Cambia a "InProgress", guarda -> BD tiene versión 2.
Usuario B: Cambia a "Done", guarda -> Sobrescribe versión 2 sin ver el cambio de A.
```

Read committed, el nivel por defecto de PostgreSQL, no lo evita. El capítulo 7 da cuatro salidas; el arnés las ordena así (fondo en `ddia-07-transacciones`):

1. **Operación atómica**, cuando el cambio cabe en una sentencia. El libro la da como la mejor opción cuando sirve. No hay ciclo leer-modificar-escribir, así que no hace falta `version`:
   ```sql
   UPDATE stock SET cantidad = cantidad - 1 WHERE producto_id = @Id AND cantidad >= 1;
   -- 0 filas afectadas: no había stock. Es un resultado de negocio, no un error técnico.
   ```
2. **OCC con `version`** (*compare-and-set*), cuando el ciclo leer-modificar-escribir cruza peticiones: el usuario abre un formulario y guarda minutos después.
3. **`SELECT ... FOR UPDATE`**, cuando la decisión necesita leer y escribir dentro de la misma transacción corta.
4. **SERIALIZABLE con reintento**, o una restricción (`UNIQUE`, `CHECK`, `EXCLUDE`), cuando el invariante cruza filas: dos médicos que dejan la guardia a la vez, la última unidad, la sala libre. La `version` de cada fila no ve ese conflicto (*write skew*). Un `SELECT` previo que decide y después inserta, sin ninguna de esas protecciones, es hallazgo mayor de la norma `datos`.

### OCC: versionado de la entidad en la base
Cada tabla de entidad cuenta con una columna entera `version INT NOT NULL DEFAULT 1`. Al actualizar, el comando SQL exige que la versión en base de datos coincida con la versión que el usuario leyó:

```sql
UPDATE work_items
SET title = @Title,
    status = @Status,
    version = version + 1,
    updated_at = NOW()
WHERE id = @Id AND version = @ExpectedVersion;
```

La `@ExpectedVersion` es la que leyó el cliente, no una relectura justo antes del `UPDATE`. En read committed, si otra transacción cambió la fila, PostgreSQL reevalúa el `WHERE` sobre la versión nueva y el que pierde recibe 0 filas. En repeatable read o serializable recibe en cambio un error de serialización (`40001`): los dos casos son el mismo conflicto. Lo mismo vale para un upsert (`ON CONFLICT ... DO UPDATE ... WHERE tabla.version = ...`, ver los repositorios de la sección 2).

Si filas afectadas = 0: **Conflicto de concurrencia detectado**. Si quien decidió con datos viejos es el usuario, el servidor devuelve **HTTP 409 Conflict** bajo RFC 7807. Si la petición leyó y escribió sin intervención del usuario, se reintenta adentro, con tope, y solo al agotarse sale el 409:

```json
{
  "type": "https://httpstatuses.com/409",
  "title": "Conflicto de concurrencia",
  "status": 409,
  "detail": "El registro fue modificado por otro proceso mientras editabas. Por favor recarga los datos más recientes.",
  "instance": "/api/v1/work-items/123",
  "extensions": {
    "currentVersion": 2,
    "attemptedVersion": 1
  }
}
```

---

## 5. Patrón 4: CQRS y Desacoplamiento de Lectura/Escritura

El libro justifica separar la escritura de la lectura por flexibilidad: se escribe en una forma y se derivan varias vistas de lectura del mismo log de cambios (cap. 11). El modelo de lectura es un **dato derivado** (cap. 12): tiene una fuente, un camino ordenado que lo alimenta y un atraso. No es una defensa contra locks ni contra el pool de conexiones; el libro no lo plantea así.

### La Separación de Responsabilidades:
1. **Modelo de Comandos (Escritura):**
   - Altamente normalizado en PostgreSQL.
   - Enfoque transaccional ACID estricto.
   - Invariantes de negocio protegidos en el Dominio.
2. **Modelo de Consultas (Lectura):**
   - Denormalizado y optimizado para la pantalla o consumidor final.
   - Se alimenta por el Outbox o por los cambios de la base, nunca por una segunda escritura desde el caso de uso.
   - Se puede reconstruir desde cero con un job desde la fuente (`ddia-10-procesamiento-por-lotes`).

### Lo que cuesta
- **Va atrasado.** El usuario escribe y la vista todavía no lo muestra. El AC dice qué ve el usuario justo después de escribir y cuánto atraso se tolera.
- **No es linealizable.** Ninguna decisión (unicidad, saldo, stock) lee del modelo de lectura ni de una réplica: lee del primario, dentro de la transacción que escribe (`ddia-09-consistencia-y-consenso`).
- **Una réplica de lectura tiene retraso sin tope** y tres anomalías: leer lo propio, lecturas monótonas y prefijo consistente. Una `D-n` dice qué lecturas toleran datos viejos (`ddia-05-replicacion`).
- **Una vista materializada encarece la escritura** y en PostgreSQL se refresca a mano (`REFRESH MATERIALIZED VIEW`). Quien la propone dice quién la refresca, cada cuánto y qué atraso tolera quien la lee (`ddia-03-almacenamiento-e-indices`).

---

## 6. Evolución de Esquemas sin Downtime (*Expand-Contract*)

Nunca modifiques una base de datos de producción eliminando, renombrando, cambiando de tipo o volviendo obligatoria una columna en un solo commit o migración. Durante el despliegue gradual conviven la versión vieja y la nueva del código, y las dos leen y escriben la misma base (cap. 4). Una migración que rompe la versión desplegada es hallazgo mayor de la norma `datos`.

```mermaid
flowchart LR
    E["1. Expandir (Expand)\nAgregar columna nueva nullable o con default.\nEl código nuevo escribe en ambas columnas\ny tolera el null en la nueva."]
    M["2. Migrar (Migrate)\nBackfill de la columna vieja a la nueva:\ncorte fijo, lotes acotados, se re-corre sin duplicar."]
    C["3. Contraer (Contract)\nCuando nada lee la vieja: desplegar código\nque solo lee la nueva; dropear en otra entrega."]

    E --> M --> C
```

Las condiciones de cada paso:

- **Expandir.** Agregar una columna sin valor por defecto, o con uno no volátil, no reescribe la tabla en PostgreSQL: es barato. Lo lento es el `UPDATE` que reescribe todas las filas; va en el paso Migrar, por lotes, o se completa al leer (`ddia-02-modelos-de-datos`).
- **Migrar.** Mientras queden instancias viejas, siguen escribiendo solo la columna vieja. El backfill corre cuando ya no queda ninguna, o se repite después. Lee de un corte fijo, escribe por lotes acotados, se re-corre sin duplicar y tiene un chequeo antes de contraer (`ddia-10-procesamiento-por-lotes`).
- **Contraer.** Solo cuando ningún código desplegado, cliente (pestañas con el bundle viejo, apps móviles) ni versión de rollback lee lo viejo. Va en una entrega posterior.
- **Nunca cambies un tipo en el lugar.** Una columna nueva con el tipo nuevo, y Expand-Contract.
- **El código viejo que lee, modifica y reescribe un registro conserva los campos que no conoce.** Un `UPDATE` que reescribe la fila entera desde el modelo borra la columna nueva.
- **También dentro de un JSONB**: el código lee la clave vieja y la nueva mientras convivan.
- Para APIs y eventos entre servicios, el mismo patrón lo fija [`microservicios-sam-newman.md`](microservicios-sam-newman.md) (sección 7), norma `servicios`.

---

## 7. Criterio de Decisión Tecnológica: ¿Con o Sin Kafka? (Regla YAGNI)

| Necesidad Arquitectónica | Solución Recomendada (Sin Kafka) | Solución a Gran Escala (Con Kafka) |
| :--- | :--- | :--- |
| **Outbox Relay** | Worker local en Go/.NET que toma las filas `pending` por partición de agregado cada 1s (sección 2). | Conector Debezium leyendo el WAL de PostgreSQL y emitiendo a topics de Kafka. |
| **Idempotencia** | Tabla relacional `idempotency_keys` con índice único, en la misma transacción que el efecto. El consumidor deduplica con su tabla de eventos procesados. | Mensajes particionados por clave de negocio + el mismo descarte de duplicados en el consumidor. |
| **Escalabilidad** | Escalar verticalmente PostgreSQL o usar réplicas de lectura (`Read Replicas`), con una `D-n` que diga qué lecturas toleran su retraso. | Event Streaming distribuido con clúster Kafka y particiones por entidad. |
| **Particionado de la base** | No se particiona sin la cifra que lo obliga. Con la cifra: un producto que particiona y enruta, con clave por hash de `tenant_id` o de la entidad dueña (`ddia-06-particionado`). | Kafka no es esa vía: particiona un log, no la base. |
| **Procesamiento por lotes** | Un job en una máquina, si el dato cabe en una máquina. | Un motor batch distribuido solo con una `D-n` que muestre que no cabe. |

> **Regla en Harness Flow:** Nunca propongas Apache Kafka sin una `D-n` que lo justifique con parámetros de carga medidos (tasa de pico, *fan-out*, consumidores reales) o con lo que solo un log particionado da: orden por clave, relectura desde un *offset*, un consumidor lento que no frena a los demás y vistas nuevas construidas desde la historia. El libro no fija un umbral de volumen; la cifra de millones de mensajes por segundo que cita es capacidad, no criterio. La misma regla vale para una segunda base (PostgreSQL con JSONB es el punto de partida; otra base entra con la consulta que PostgreSQL no resuelve, y le llega el dato por Outbox) y para un motor batch distribuido.
