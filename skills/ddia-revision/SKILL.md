---
name: ddia-revision
description: "Usar en harness-flow al revisar el diff de una feature que toca datos (rol revisor): escribe en una base, publica o consume eventos, cambia un esquema o un contrato, corre un job o expone una mutacion por red. Junta en una lista la checklist de los 12 capitulos de Designing Data-Intensive Applications (Kleppmann) y dice que skill de capitulo tiene el fondo de cada pregunta."
---

# Revisión de un diff que toca datos (DDIA, checklist de todo el libro)

Esta skill decide cómo lee el revisor un diff que toca datos y qué mira. Es la skill del paso revisor del libro: junta en una sola lista lo que las doce skills `ddia-*` de capítulo le piden a quien escribe, para que quien revisa audite lo mismo. Cada bloque nombra la skill que tiene el fondo. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

- Eres el revisor aislado y el diff escribe en una base, publica o consume eventos, cambia un esquema o un contrato, corre un job o expone una mutación por red. Cárgala antes de abrir el primer archivo.
- Vas a llenar la fila `datos` de `## Normas auditadas`. Con `datos | si`, `gate.py revision` exige leídas las trece skills `ddia-*` en la feature; basta la checklist de cada una (`--seccion checklist`). Empieza por esta y por las que el briefing marca `TU FEATURE LA ACTIVA`.
- Eres el implementer y vas a entregar al review una feature con datos. Pasa la lista por tu propio diff antes.

Lo que esta skill no cubre:

| Tema | Dueño |
| --- | --- |
| El veredicto por AC, el formato del acta y las severidades | El briefing (`revision.py --briefing`). Manda sobre esta skill. |
| Cómo se implementan Outbox, Idempotency-Key, OCC, CQRS y Expand-Contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Timeout y circuit breaker entre servicios, contratos compartidos | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| N+1 y orden de magnitud | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Filtro por tenant, datos personales, inyección | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Error tragado, barricada, valor por defecto inventado | skills `code-complete-*`, norma `construccion` |
| El porqué de cada pregunta | La skill `ddia-*` que nombra cada bloque de la checklist |

## Reglas del paso

1. Lee el spec, `## Datos e integraciones` y las `D-n` de datos del SDD antes que el diff. Un diff que cumple su AC pero contradice una `D-n` es un hallazgo (caps. 1 a 12).
2. La severidad sale del registro de normas. De `datos` son siete: doble escritura sin Outbox (bloqueante); update concurrente sin control de concurrencia, mutación de red no idempotente cuando el spec declara reintentos, migración que rompe la versión desplegada, invariante que cruza filas sin protección, repetir duplica y transacción distribuida entre servicios (mayores).
3. Cuenta como doble escritura también publicar primero y guardar después, y escribir en dos bases. Con un broker, una API externa u otra base como segundo destino, es el bloqueante de `datos` (caps. 9 y 11).
4. Cuenta como update concurrente sin control el leer-modificar-escribir en memoria, el upsert que pisa sin comparar `version` y el update protegido solo por un lock sin fencing token ni condición de versión. Una operación atómica con la guarda en el `WHERE` sí es control: no es hallazgo (caps. 7 y 8).
5. Cuenta como mutación no idempotente también la clave de idempotencia que cambia en cada reintento (caps. 8 y 12).
6. Cuenta como repetir duplica el consumidor que no descarta el evento repetido, lo declare o no el spec, y el job o el backfill que duplica al correrlo de nuevo (caps. 10 y 11).
7. Cuenta como invariante sin protección el `SELECT` o el `exists` que decide y después inserta o escribe otra fila, sin restricción, sin `FOR UPDATE` de la premisa y sin SERIALIZABLE (caps. 7 y 9).
8. Lo demás que encuentres con esta lista va a `## Observaciones` como menor, salvo que caiga en otra norma (`servicios`, `rendimiento`, `seguridad`, `construccion`, `diseno`): entonces lleva la severidad de esa norma. Una llamada por red sin timeout es el bloqueante de `servicios`.
9. Busca la carrera que el test de un solo hilo no ve. Pide el test con dos escritores intercalados, o con el mismo evento dos veces, cuando el AC habla de concurrencia o de reintentos (caps. 7 y 11).
10. Busca la ruta que el entorno de test no ve. Con una sola base, una lectura que va a la réplica pasa igual: lee la configuración de la conexión, no solo el resultado (cap. 5).
11. Lee cada migración junto con el código que la lee durante el despliegue: la versión vieja y la nueva conviven (cap. 4).
12. Lee cada job como algo que se corre dos veces y se corta a la mitad (cap. 10).
13. Cada hallazgo cita `archivo:linea`. Un hallazgo sin cita no existe.
14. Con `datos | si | ok`, la última celda dice qué miraste: el control de concurrencia, el Outbox o su ausencia justificada, la idempotencia y la compatibilidad de la migración, con una cita.
15. El hallazgo dice qué está mal y dónde. Cómo se arregla lo decide quien escribe: una sugerencia va a `## Observaciones`.
16. Si una pregunta te deja en duda, lee la sección de la skill de capítulo que nombra su bloque antes de marcar un hallazgo.

## Checklist

Cada bloque nombra la skill que tiene el fondo. El primero es el que más pesa: ahí están los siete hallazgos con severidad de `datos`.

### Los hallazgos con severidad (caps. 4, 7, 8, 9, 10, 11 y 12)

- [ ] ¿El diff guarda en la base y después publica, llama a una API externa o escribe en otra base, fuera de un Outbox en la misma transacción? (bloqueante de `datos`)
- [ ] ¿Publica primero y guarda después, o escribe en dos bases con un "si falla, deshago" a mano? (bloqueante de `datos`)
- [ ] ¿Hay un leer-modificar-escribir sobre una entidad que dos escritores tocan, sin `version`, sin operación atómica con guarda, sin `FOR UPDATE` y sin SERIALIZABLE? (mayor de `datos`)
- [ ] ¿Algún `ON CONFLICT ... DO UPDATE` sube la `version` sin comparar la que leyó el cliente? (mayor de `datos`)
- [ ] ¿Un `UPDATE` con `version` ignora las filas afectadas, y el cero pasa como éxito? (mayor de `datos`)
- [ ] Si el spec declara reintentos, ¿la mutación acepta `Idempotency-Key` y la clave nace una vez por intención del usuario, igual en cada reintento? (mayor de `datos`)
- [ ] ¿Una migración borra, renombra, cambia de tipo o vuelve obligatoria una columna en un solo paso? (mayor de `datos`)
- [ ] ¿Un `SELECT` o un `exists` decide y después inserta o escribe otra fila, sin restricción `UNIQUE`/`CHECK`/`EXCLUDE`, sin `FOR UPDATE` de la premisa y sin SERIALIZABLE? (mayor de `datos`)
- [ ] ¿El consumidor descarta el evento repetido en la misma transacción que su efecto? ¿El job o el backfill corren de nuevo sin duplicar? (mayor de `datos`)
- [ ] ¿El diff usa XA, JTA, `PREPARE TRANSACTION` o un `TransactionScope` que enlista dos conexiones entre servicios? (mayor de `datos`)

### Transacciones y concurrencia (cap. 7, `ddia-07-transacciones`)

- [ ] ¿La transacción cuenta o busca filas, decide y escribe otra fila? ¿Una restricción, un `FOR UPDATE` de la premisa o SERIALIZABLE sostienen el invariante?
- [ ] ¿Alguien supone que read committed, el nivel por defecto de PostgreSQL, evita actualizaciones perdidas o *write skew*?
- [ ] ¿El reintento repite la transacción entera, solo ante `40001` o `40P01`, con tope y espera?
- [ ] ¿Lo que se reintenta manda un correo, cobra, publica o llama a una API?
- [ ] ¿La transacción queda abierta mientras espera al usuario o llama a la red?
- [ ] ¿Un job, un endpoint de administración o una migración escriben la misma entidad sin el control que usa el caso de uso?

### Red, timeouts, relojes y locks (cap. 8, `ddia-08-problemas-distribuidos`)

- [ ] ¿Cada llamada nueva por red tiene timeout explícito? Si falta, es el bloqueante de `servicios`.
- [ ] Ante el timeout de una mutación, ¿el código sabe que pudo hacerse, y reintenta con la misma clave o consulta el estado?
- [ ] ¿El reintento tiene tope y espera creciente?
- [ ] ¿Cada duración se mide con el reloj monotónico, y ningún orden entre máquinas sale de un timestamp de pared?
- [ ] ¿La hora que decide algo de negocio sale del servidor y no del dispositivo?
- [ ] ¿Un lock o un lease protege una escritura sin fencing token ni condición de `version` en el recurso?
- [ ] ¿Un estado "en curso" (clave `in_progress`, job tomado) vence si su dueño se pausa o muere?
- [ ] ¿Hay un test con un fake que no responde, que responde tarde o que procesa y pierde la respuesta?

### Unicidad, orden y transacciones entre sistemas (cap. 9, `ddia-09-consistencia-y-consenso`)

- [ ] ¿Cada regla "no puede haber dos" tiene su restricción `UNIQUE` en la migración, y no un `SELECT` o un `exists` previo?
- [ ] ¿La violación de unicidad (`23505`) sale como error de negocio y no como 500?
- [ ] ¿Alguna decisión (unicidad, saldo, stock) lee de una réplica, de una caché o del modelo de lectura de CQRS?
- [ ] ¿Cada efecto que hay que deshacer en otro servicio tiene su compensación y su AC?
- [ ] ¿Un relay o un consumidor avanza "desde el último ID visto" sobre una secuencia que confirma en desorden?
- [ ] ¿Hay código propio de elección de líder, latidos o votación?

### Esquemas, contratos y versiones que conviven (cap. 4, `ddia-04-codificacion-y-evolucion`)

- [ ] ¿Se renombró, se borró, se cambió de tipo o se volvió obligatorio un campo o una columna en un solo paso?
- [ ] ¿El código que queda en la rama destino lee lo que escribe el código nuevo? ¿Y el nuevo lee lo que escribió el viejo?
- [ ] ¿Hay un AC `[invariante]` o un test con un dato o un payload de la versión anterior?
- [ ] ¿Algún lector rechaza campos desconocidos, o un camino lee, mapea a un objeto y reescribe entero, perdiendo lo que no conoce?
- [ ] ¿Cada contrato tocado tiene su esquema actualizado en el mismo diff (migración, OpenAPI, `.proto`, esquema del evento)?
- [ ] ¿El evento lleva su tipo y su versión?
- [ ] ¿El Contract (borrar la columna vieja) quedó para una entrega posterior?

### Modelo de datos (cap. 2, `ddia-02-modelos-de-datos`)

- [ ] ¿Cada referencia a otra entidad es un ID con clave foránea, y no un nombre o un texto repetido?
- [ ] ¿Lo que va en JSONB es un árbol que pertenece a una fila? ¿Alguna consulta frecuente filtra o une por una clave de adentro?
- [ ] ¿Las columnas que siempre tienen valor son `NOT NULL`?
- [ ] ¿Una copia deliberada (precio al momento del pedido) está declarada como instantánea en el spec?
- [ ] ¿Hay un bucle en la aplicación que une o agrega lo que haría una consulta? ¿El ORM lanza una consulta por elemento? (N+1, norma `rendimiento`)

### Índices y carga analítica (cap. 3, `ddia-03-almacenamiento-e-indices`)

- [ ] ¿Cada índice nuevo tiene la consulta que lo usa, y cada consulta nueva sobre una tabla que crece tiene su índice?
- [ ] En una tabla con datos de producción, ¿el índice se crea sin bloquear escrituras?
- [ ] ¿Un endpoint, job o reporte nuevo barre historial contra la base OLTP de producción?
- [ ] ¿La vista materializada o la tabla resumen dice quién la refresca y qué atraso tolera quien la lee?
- [ ] ¿La tabla de solo agregar que crece (outbox, eventos, bitácora) tiene plan de purga?

### Réplicas y retraso (cap. 5, `ddia-05-replicacion`)

- [ ] ¿El diff manda a la réplica una lectura que el SDD no listó?
- [ ] ¿Una lectura que decide una escritura sale de la réplica?
- [ ] ¿El AC de "el usuario ve lo que guardó" lee del primario o de una réplica al día?
- [ ] ¿Un id autoincremental sale hacia una caché, un índice u otro servicio, donde un failover podría reusarlo?

### Particionado (cap. 6, `ddia-06-particionado`)

- [ ] ¿Aparece `hash(clave) % N` con N igual al número de nodos o bases, o el hash nativo del lenguaje elige la partición?
- [ ] ¿Cada consulta sigue filtrando por tenant aunque la clave de partición ya lo enrute?
- [ ] ¿Un caso de uso escribe en dos particiones como si fuera atómico?

### Eventos y consumidores (cap. 11, `ddia-11-procesamiento-de-streams`)

- [ ] ¿El relay marca el evento publicado solo después de la confirmación del broker, y respeta el orden de cada agregado?
- [ ] ¿El consumidor guarda el id del evento o el *offset* en la misma transacción que su efecto?
- [ ] ¿El acuse va después del commit del efecto?
- [ ] ¿Un mensaje que siempre falla tiene salida sin bloquear su partición?
- [ ] ¿El código supone orden entre claves, entre topics o entre consumidores de una misma cola?
- [ ] ¿La ventana agrupa por la hora del evento y el spec dice qué hace con el rezagado?
- [ ] ¿Una caché o un índice se actualizan a mano después de la base, en vez de derivarlos del Outbox o de los cambios?

### Jobs, backfills y migraciones de datos (cap. 10, `ddia-10-procesamiento-por-lotes`)

- [ ] ¿El job lee de un corte fijo que entra como parámetro?
- [ ] ¿Una segunda corrida con el mismo corte deja la misma salida, y un test lo prueba?
- [ ] ¿La salida va a un destino nuevo y el cambio de lectura ocurre en un solo paso?
- [ ] ¿Está escrito el comando que revierte el dato? `git revert` no deshace lo que escribió un job.
- [ ] ¿El job escribe por lotes acotados, sin bloqueos largos sobre tablas de la aplicación?
- [ ] ¿Hay `now()` o azar dentro del cálculo, en vez del corte?

### Datos derivados, corrección y datos personales (cap. 12, `ddia-12-datos-derivados-y-correccion`)

- [ ] ¿Cada copia (caché, índice, modelo de lectura) sale de una sola fuente, por un camino con orden (outbox, CDC, lote), y se puede reconstruir desde ella?
- [ ] ¿El id de la operación nace en el cliente una vez por intención, y el reenvío manual del usuario trae el mismo id?
- [ ] ¿El id se guarda con restricción única en la misma transacción que el efecto?
- [ ] ¿Un cambio relativo de saldo o stock (`saldo = saldo - x`) está protegido por el id de la operación?
- [ ] ¿El AC separa el retraso que tolera la copia (oportunidad) del invariante que nunca se rompe (integridad)?
- [ ] ¿Lo irreversible (pago saliente, folio emitido, correo) espera a la validación? Si se valida después, ¿la compensación tiene su AC?
- [ ] ¿Hay un AC `[invariante]` con comando que reconcilia la copia con su fuente (conteo, suma o diferencia por clave)?
- [ ] ¿El diff guarda un dato personal que el AC no usa, o lo copia a un log, un evento o un derivado sin plan de borrado? (norma `seguridad`)

### Promesas de carga y fallas (cap. 1, `ddia-01-confiable-escalable-mantenible`)

- [ ] ¿El AC de rendimiento dice percentil, umbral, carga y dónde se mide, y la evidencia mide ese mismo percentil?
- [ ] ¿La métrica de duración nueva es un histograma, y ningún código promedia percentiles?
- [ ] ¿Hay un test que provoca la falla que el SDD dice tolerar?

### Tu propia revisión

- [ ] ¿Leíste el spec, las `D-n` de datos y cada archivo del diff, no un resumen?
- [ ] ¿Abriste la skill de capítulo de cada bloque donde marcaste un hallazgo?
- [ ] ¿Cada hallazgo de `datos` es uno de los siete del registro? Lo demás, ¿lo bajaste a observación o lo llevaste a su norma?
- [ ] ¿Cada hallazgo cita `archivo:linea` y dice qué está mal, sin decidir cómo se arregla?
- [ ] ¿La fila `datos` dice qué miraste, con una cita?

## Qué skill abrir según lo que trae el diff

El briefing marca las skills que el diff activa. Esta tabla dice lo mismo para quien lee el diff a mano.

| El diff trae | Abre |
| --- | --- |
| `BEGIN`, `FOR UPDATE`, `@Transactional`, `SERIALIZABLE`, un `UPDATE` con `version` | `ddia-07-transacciones` |
| Un timeout, un reintento, un reloj, un lock o un lease | `ddia-08-problemas-distribuidos` |
| Una restricción `UNIQUE`, un folio correlativo, un lock distribuido, XA | `ddia-09-consistencia-y-consenso` |
| `ALTER TABLE`, `DROP COLUMN`, un `.proto`, un OpenAPI, un evento nuevo | `ddia-04-codificacion-y-evolucion` |
| `CREATE TABLE`, JSONB, una relación nueva | `ddia-02-modelos-de-datos` |
| `CREATE INDEX`, una vista materializada, un reporte | `ddia-03-almacenamiento-e-indices` |
| Una conexión a réplica, una lectura justo después de escribir | `ddia-05-replicacion` |
| Una clave de partición, un shard | `ddia-06-particionado` |
| Un publish, un consumer, un outbox, un relay | `ddia-11-procesamiento-de-streams` |
| Un job, un cron, un backfill, un `UPDATE` masivo en una migración | `ddia-10-procesamiento-por-lotes` |
| Una caché, un índice de búsqueda, un modelo de lectura, una clave de idempotencia, un dato personal | `ddia-12-datos-derivados-y-correccion` |
| Un AC de rendimiento, una métrica de duración | `ddia-01-confiable-escalable-mantenible` |

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Revisor | La lista entera sobre el diff. El primer bloque decide la severidad de la fila `datos`. |
| Implementer | La misma lista sobre su diff antes de entregar. El fondo está en la skill de cada bloque. |

### Conflictos cerrados

* Severidad propuesta por una skill de capítulo frente al registro de normas. Gana el registro (`scripts/normas.py`): el revisor no bloquea por algo que a quien escribió no se le dijo. Esta skill solo dice qué casos caen dentro de los siete hallazgos de `datos`.
* Operación atómica con guarda frente a "OCC con `version`" de la norma. Una operación atómica (`UPDATE ... SET stock = stock - 1 WHERE stock >= 1`) no tiene ciclo leer-modificar-escribir: es control de concurrencia y no es hallazgo. La `version` es obligatoria cuando el ciclo cruza peticiones (cap. 7).
* Un lock distribuido frente al control optimista. Un lock sin fencing token ni condición de versión no protege la escritura cuando su dueño se pausa: el update cuenta como sin control (cap. 8).
* Checklist larga frente a revisión de dos rondas. Gana el arnés: la lista enfoca la lectura, no abre rondas. Un menor no abre otra ronda.
