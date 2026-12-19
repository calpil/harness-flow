# Designing Data-Intensive Applications (Martin Kleppmann) en Harness Flow

Mapa de *Designing Data-Intensive Applications* (O'Reilly, 1.ª edición, 2017) dentro del arnés. El libro entra como **skills de libro**, una por capítulo, en `skills/ddia-*/SKILL.md`, más una del revisor que junta la checklist de los doce. El usuario eligió partirlo por capítulo el 2026-12-19, a diferencia de Code Complete, que va por paso. Cada skill trae las reglas de su capítulo para los pasos donde se usa, su checklist y el fondo de cada sección, con palabras propias. Ninguna reproduce el libro.

Este archivo no repite ese contenido. Dice qué skill cubre qué capítulo, en qué paso se carga y cómo se lee.

## Skills por capítulo

| Cap. | Skill | Pasos | Se carga |
| --- | --- | --- | --- |
| 1 | [`ddia-01-confiable-escalable-mantenible`](../skills/ddia-01-confiable-escalable-mantenible/SKILL.md) | producto, leader | Antes de sellar el PRD, el SDD o el spec: qué confiabilidad, carga y latencia (percentiles) se promete, y cómo se opera y evoluciona. |
| 2 | [`ddia-02-modelos-de-datos`](../skills/ddia-02-modelos-de-datos/SKILL.md) | producto, implementer | Al decidir el modelo de datos en el SDD o al crear tablas y documentos. |
| 3 | [`ddia-03-almacenamiento-e-indices`](../skills/ddia-03-almacenamiento-e-indices/SKILL.md) | producto, implementer | Al elegir el motor o agregar un índice, y al separar la carga transaccional de la analítica. |
| 4 | [`ddia-04-codificacion-y-evolucion`](../skills/ddia-04-codificacion-y-evolucion/SKILL.md) | implementer, cierre | Al cambiar un esquema, un contrato de API o el formato de un evento, y al cerrar. |
| 5 | [`ddia-05-replicacion`](../skills/ddia-05-replicacion/SKILL.md) | producto, implementer | Al leer de una réplica o diseñar replicación. |
| 6 | [`ddia-06-particionado`](../skills/ddia-06-particionado/SKILL.md) | producto | Al diseñar particionado o sharding en el SDD. |
| 7 | [`ddia-07-transacciones`](../skills/ddia-07-transacciones/SKILL.md) | leader, implementer | Al escribir un AC con escritura concurrente y al implementar una transacción. |
| 8 | [`ddia-08-problemas-distribuidos`](../skills/ddia-08-problemas-distribuidos/SKILL.md) | producto, implementer | Al llamar por red, poner un timeout o un reintento, usar un reloj o tomar un lock o un lease. |
| 9 | [`ddia-09-consistencia-y-consenso`](../skills/ddia-09-consistencia-y-consenso/SKILL.md) | producto, implementer | Cuando algo necesita una sola verdad: unicidad, un líder, un orden total, un commit atómico entre sistemas. |
| 10 | [`ddia-10-procesamiento-por-lotes`](../skills/ddia-10-procesamiento-por-lotes/SKILL.md) | implementer, cierre | Al escribir un job batch, un backfill o una migración de datos, y al correrlos en el cierre. |
| 11 | [`ddia-11-procesamiento-de-streams`](../skills/ddia-11-procesamiento-de-streams/SKILL.md) | producto, implementer | Al publicar o consumir eventos: broker o log, CDC y outbox, event sourcing, consumidores idempotentes. |
| 12 | [`ddia-12-datos-derivados-y-correccion`](../skills/ddia-12-datos-derivados-y-correccion/SKILL.md) | producto, cierre | En el SDD al derivar datos entre sistemas, y al cerrar: corrección de punta a punta, auditoría y datos personales. |
| — | [`ddia-revision`](../skills/ddia-revision/SKILL.md) | revisor | Al auditar un diff que toca datos: la checklist de los doce capítulos en un solo lugar. |

La introducción de la Parte I va en la skill del capítulo 1, la de la Parte II en la del 5 y la de la Parte III en la del 10.

El registro es `LIBROS` y `SKILLS_LIBRO` en `scripts/normas.py`. `tests/test_skills_libro.py` comprueba que las doce skills de capítulo cubren los 12 capítulos una sola vez y que `ddia-revision` es la del paso revisor.

## Cómo se lee y cómo llega a cada paso

Igual que las skills de Code Complete. El detalle está en [`code-complete-mcconnell.md`](code-complete-mcconnell.md) y en [`normas-de-ingenieria.md`](normas-de-ingenieria.md).

```
normas.py --skills --paso implementer --feature <id>                  # las del paso, de todos los libros
normas.py --ref ddia-07-transacciones                                 # el índice de sus secciones
normas.py --ref ddia-07-transacciones --seccion checklist --feature <id>
normas.py --ref ddia-07-transacciones --seccion "capitulo 7" --feature <id>
normas.py --ref ddia-revision --completa --feature <id>
```

`producto.py borrador`, `contexto.py brief` y `revision.py --briefing` las listan en el bloque `SKILLS DE LIBRO PARA ESTE PASO`, agrupadas por libro. En Claude Code (`harness-flow:<skill>`) y en Hermes cargan además como skills nativas; ese camino no deja registro.

Para el leader, [`templates/spec.md`](../templates/spec.md) trae en un comentario un modelo de AC por cada regla `spec` de la norma `datos`, con el capítulo que lo explica. Cubre escritura concurrente, unicidad, reintento, leer lo propio, evento repetido o fuera de orden, copia derivada, cambio de esquema, job o backfill, integración sin respuesta y rendimiento. El comentario no cuenta como AC ni activa skills.

DDIA no es un libro general: su norma (`datos`) aplica cuando el cambio escribe en una base, publica eventos o expone una mutación por red. Por eso el sellado del spec y el cierre no avisan por sus skills, igual que con Design Patterns.

## Skills que la feature activa

Además de las de su paso, una feature activa skills por señales que no dependen de una opinión (`normas.skills_activadas`). Una línea agregada cuenta si está en código o SQL que no es test.

| Señal | Skill que activa |
| --- | --- |
| Un AC declara un percentil, una latencia o una tasa (`p99`, `latencia`, `req/s`) | `ddia-01-confiable-escalable-mantenible` |
| Una línea crea una tabla, una columna JSONB o una consulta recursiva (`CREATE TABLE`, `jsonb`, `WITH RECURSIVE`) | `ddia-02-modelos-de-datos` |
| Una línea agrega un índice o una vista materializada (`CREATE INDEX`, `@Index(`, `.HasIndex(`, `MATERIALIZED VIEW`) | `ddia-03-almacenamiento-e-indices` |
| Una línea cambia un esquema o lee campos en modo estricto (`ALTER TABLE`, `DROP COLUMN`, `DisallowUnknownFields`); el diff cambia un contrato (`.proto`, `.avsc`, `.graphql`, `openapi*.yaml`, `*.schema.json`) o un archivo de migración | `ddia-04-codificacion-y-evolucion` |
| Una línea configura o lee una réplica (`read_replica`, `REPLICA_URL`, `target_session_attrs`, `pg_last_wal_replay_lsn`); un AC lee justo después de escribir | `ddia-05-replicacion` |
| Una línea abre una transacción, bloquea filas o fija el aislamiento (`BEGIN`, `.Begin(`, `@Transactional`, `FOR UPDATE`, `SERIALIZABLE`, `version = version + 1`, `ON CONFLICT ... DO UPDATE`, `40001`); un AC declara escritura concurrente | `ddia-07-transacciones` |
| Una línea pone un timeout, un reintento, un backoff, un heartbeat, un lease, un fencing token o un circuit breaker (no `setTimeout`) | `ddia-08-problemas-distribuidos` |
| Una línea toma un lock distribuido, declara unicidad o usa XA (`pg_advisory_lock`, `ShedLock`, `SET ... NX`, `UNIQUE (`, `unique: true`, `JtaTransactionManager`, `PREPARE TRANSACTION`); un AC declara unicidad o un correlativo | `ddia-09-consistencia-y-consenso` |
| El diff cambia código en `jobs/`, `batch/`, `cron/` o `backfills/`; una línea programa un job (`@Scheduled(`, `@Cron(`, `BackgroundService`); una migración cambia datos (`UPDATE ... SET`, `INSERT ... SELECT`, `DELETE`); un AC declara un job o un recálculo | `ddia-10-procesamiento-por-lotes` |
| Una línea publica, consume o acusa eventos (Kafka, Pub/Sub, RabbitMQ, NATS, SQS, outbox, `@KafkaListener`, `.publish(`, `.ack()`); el diff cambia un consumidor, un relay o una proyección; un AC declara eventos | `ddia-11-procesamiento-de-streams` |
| Una línea maneja idempotencia, una copia derivada o un cambio relativo de saldo (`idempoten`, Redis, Elasticsearch, `cache.set(`, `read_model`, `SET saldo = saldo - x`); una migración guarda un dato personal; un AC declara reintento | `ddia-12-datos-derivados-y-correccion` |

El capítulo 6 no tiene señal: se lista en el paso del rol producto y lo decide quien escribe el SDD.

El brief y el briefing marcan cada skill activada con `TU FEATURE LA ACTIVA`: por esas se empieza. La señal no decide qué se exige (ver abajo).

## Lo que el acta exige

Las trece skills son de la norma `datos`. Con `datos | si` en `## Normas auditadas`, `gate.py revision` no sella si en la feature no se leyeron **las trece**: es la regla del 2026-12-09 (con una norma en `si`, se leen todas sus skills de libro). El briefing las lista con la marca `[exigida, norma datos]`. Leer una sección basta para que la lectura cuente (`--seccion checklist`).

Rige para los specs aprobados desde que DDIA entró (`skills_ddia` en el backlog, que `approve-spec` pone en la primera aprobación). A una feature aprobada antes no se le cambia la regla: su fila `datos` se sella con [`patrones-datos-ddia.md`](patrones-datos-ddia.md) leída o con cualquiera de las skills `ddia-*`. `rules.require_consulta_normas: false` apaga la exigencia.

## Otras referencias siguen dueñas de su tema

Las skills no reescriben estas referencias. Donde chocan, la columna de la derecha dice qué aporta el libro.

| Tema | Dueño | Qué aporta Kleppmann aquí |
| --- | --- | --- |
| Outbox, Idempotency-Key, OCC con `version`, CQRS, Expand-Contract, Kafka solo con volumen real | [`patrones-datos-ddia.md`](patrones-datos-ddia.md), norma `datos` | El porqué de cada patrón: la carrera de la escritura doble y CDC (cap. 11), las actualizaciones perdidas y el *write skew* (cap. 7), la compatibilidad hacia atrás y hacia adelante (cap. 4), los identificadores de operación de punta a punta (cap. 12). |
| Fronteras de servicio, base por servicio, síncrono o asíncrono, timeouts y circuit breaker entre servicios | [`microservicios-sam-newman.md`](microservicios-sam-newman.md), norma `servicios` | Por qué un timeout no dice si la operación se hizo, por qué el reloj de pared no ordena eventos (cap. 8) y por qué no se usa 2PC entre servicios (cap. 9). |
| N+1, orden de magnitud, estructuras de datos | [`algoritmos-y-estructuras-clrs.md`](algoritmos-y-estructuras-clrs.md), norma `rendimiento` | Percentiles y latencia de cola (cap. 1), costo de escritura de cada índice (cap. 3). |
| Datos personales, cifrado, control de acceso | [`seguridad-owasp-y-zap.md`](seguridad-owasp-y-zap.md), norma `seguridad` | Minimizar lo que se guarda y responder por lo que se deriva (cap. 12). |

La severidad de un hallazgo sale del registro de normas (`scripts/normas.py`), no de una checklist. De `datos` son siete: doble escritura sin outbox (bloqueante); update concurrente sin control de concurrencia, mutación de red no idempotente cuando el spec declara reintentos, migración que rompe la versión desplegada, invariante que cruza filas sin protección, repetir duplica (consumidor o job) y transacción distribuida entre servicios (mayores). Las cuatro últimas entraron con DDIA, con el sí del usuario (2026-12-19), y cada una tiene su línea para quien escribe. Lo demás que la checklist de `ddia-revision` encuentre va a `## Observaciones` como menor, salvo que caiga en otra norma.
