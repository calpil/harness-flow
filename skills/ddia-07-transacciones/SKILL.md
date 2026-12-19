---
name: ddia-07-transacciones
description: "Usar en harness-flow al escribir un AC con escritura concurrente (rol leader) y al implementar una transaccion (rol implementer): nivel de aislamiento, actualizaciones perdidas, write skew, fantasmas y reintento de transacciones abortadas. Designing Data-Intensive Applications (Kleppmann), capitulo 7."
---

# Transacciones (DDIA, cap. 7)

Esta skill decide cómo se protege una escritura concurrente. Le dice al leader qué escribe en el AC cuando dos actores pueden tocar el mismo dato. Le dice al implementer qué nivel de aislamiento y qué mecanismo elige: operación atómica, restricción, `version`, `SELECT ... FOR UPDATE` o SERIALIZABLE con reintento. La usan el leader al redactar el spec y el implementer al abrir una transacción. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: leader (spec) e implementer.

Disparadores:

- Eres el leader y un AC deja que dos actores escriban el mismo dato a la vez: stock, saldo, cupo, folio, reserva, estado de un pedido.
- Eres el leader y un AC primero comprueba algo y después escribe: "si hay cupo, reserva", "si el nombre está libre, crea la cuenta".
- Eres el implementer y vas a abrir una transacción, fijar su nivel de aislamiento o escribir un bucle de reintento.
- Vas a cargar una entidad con el ORM, cambiarla en memoria y guardarla. O vas a escribir un `UPDATE ... WHERE version = $n`, un `SELECT ... FOR UPDATE` o un upsert.
- La transacción manda un correo, cobra, publica un evento o llama a otra API.
- Un reporte, una exportación o una conciliación lee muchas filas mientras otros escriben.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| La forma canónica de Outbox, Idempotency-Key y OCC con `version` (tabla, SQL, respuesta 409 RFC 7807) | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Retraso de réplicas, last write wins, conflictos entre líderes | `ddia-05-replicacion` |
| Transacciones que cruzan particiones | `ddia-06-particionado` |
| Timeouts, pausas, relojes, locks distribuidos y fencing tokens | `ddia-08-problemas-distribuidos` |
| Commit atómico entre sistemas (2PC), linealizabilidad y consenso | `ddia-09-consistencia-y-consenso` |
| Corrección de extremo a extremo e identificadores de operación | `ddia-12-datos-derivados-y-correccion` |
| WAL, B-tree e índices | `ddia-03-almacenamiento-e-indices` |
| Base por servicio y llamadas entre servicios | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| N+1 y costo de una consulta | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Cómo se propaga y se informa un error | skills `code-complete-*`, norma `construccion` |
| La lista transversal del revisor | `ddia-revision` |

## Reglas del paso

1. Todo AC con escritura concurrente nombra la carrera: qué dos actores, sobre qué dato y qué recibe el que pierde (409, espera o reintento interno). Es lo que la norma `datos` pide al leader (cap. 7).
2. Si el AC protege una regla que cruza filas, escríbela como invariante verificable: "nunca menos de un médico de guardia", "ninguna reserva solapada", "el saldo nunca queda negativo" (cap. 7).
3. Cada AC de escritura concurrente pide un test con dos escritores intercalados contra la base real del stack. Un test secuencial no prueba la carrera (cap. 7; el test forzado es criterio del arnés).
4. Declara el nivel de aislamiento de cada transacción que decide sobre lo que leyó. En PostgreSQL el valor por defecto es *read committed*: no evita actualizaciones perdidas ni *write skew* (cap. 7).
5. Elige el mecanismo por la forma del conflicto, en este orden: operación atómica, restricción de la base, OCC con `version`, `SELECT ... FOR UPDATE`, SERIALIZABLE con reintento. La tabla está en "Evitar actualizaciones perdidas" (cap. 7).
6. No hagas leer-modificar-escribir en memoria sobre un contador, un saldo o un stock. Escribe `SET x = x - $n` con la guarda en el `WHERE` y mira las filas afectadas (cap. 7).
7. Usa `version` cuando lo leído salió de otra petición: el usuario editó lo que vio. Cero filas afectadas es conflicto, no éxito ni "no existe" (cap. 7; forma canónica en `patrones-datos-ddia.md`).
8. Con `FOR UPDATE`, bloquea todas las filas que sostienen la decisión, no solo la que escribes. Si la decisión depende de que algo no exista, `FOR UPDATE` no bloquea nada (cap. 7).
9. Si la premisa es un conjunto, una suma o una ausencia, y ninguna restricción la expresa, usa SERIALIZABLE y reintenta la transacción entera (cap. 7).
10. Reintenta solo errores transitorios: en PostgreSQL, `40001` y `40P01`. Pon tope de intentos y espera exponencial. Una restricción violada es un error de negocio y no se reintenta (cap. 7).
11. El reintento repite la relectura y la decisión, no solo el último `UPDATE`. Escribe la transacción como una función que se puede llamar dos veces (cap. 7).
12. Nada con efecto externo dentro de lo que se reintenta. El correo, el cobro y el evento van por Outbox en la misma transacción (cap. 7; norma `datos`).
13. Mantén la transacción corta y dentro de una sola petición. No esperes al usuario ni llames a la red con la transacción abierta (cap. 7).
14. Lo que debe verse junto se escribe en una sola transacción: el pedido y su contador, la entidad y su fila de outbox (cap. 7).
15. No confíes en el nombre del nivel. La `D-n` dice qué anomalías evita en el motor elegido: "repeatable read" no promete lo mismo en PostgreSQL que en MySQL (cap. 7).
16. Un reporte, una exportación o una conciliación lee de una sola instantánea (`REPEATABLE READ READ ONLY` en PostgreSQL), no consulta por consulta (cap. 7).
17. Materializar el conflicto (una tabla de cupos solo para bloquear) es el último recurso y lleva su `D-n` con `Descartada:` (cap. 7).

## Checklist

Úsala sobre el spec (leader) y sobre la transacción que acabas de escribir (implementer). El revisor usa las mismas preguntas sobre el diff.

### El AC de escritura concurrente (cap. 7)

- [ ] ¿Cada AC donde dos actores pueden escribir el mismo dato nombra la carrera y al que pierde?
- [ ] ¿El que pierde tiene un resultado observable: 409, espera o reintento interno con su tope?
- [ ] ¿La regla que cruza filas está escrita como invariante, y no como "valida que haya stock"?
- [ ] ¿Hay un AC o un test con dos escritores intercalados sobre la costura?
- [ ] ¿El AC que dispara un efecto externo dice qué pasa si la transacción se aborta y se reintenta?
- [ ] ¿El spec cita la `D-n` que fija el mecanismo, o el plan vertical lo nombra?

### Nivel de aislamiento (cap. 7)

- [ ] ¿El código o la `D-n` dice el nivel de cada transacción que decide sobre lo que leyó?
- [ ] ¿Alguien supone que read committed, el valor por defecto de PostgreSQL, evita actualizaciones perdidas o write skew?
- [ ] ¿Se eligió un nivel por su nombre, sin mirar qué hace en el motor del stack?
- [ ] ¿Un reporte, una exportación o una conciliación lee de una sola instantánea?
- [ ] ¿Las escrituras que deben verse juntas están en la misma transacción?

### Actualizaciones perdidas (cap. 7)

- [ ] ¿Hay un leer-modificar-escribir en memoria (cargar, cambiar un campo, `save`) sobre un dato que dos escritores tocan?
- [ ] ¿El contador, el saldo o el stock cambian con una operación atómica y una guarda en el `WHERE`?
- [ ] ¿Cada `UPDATE` con `version` mira las filas afectadas y trata el cero como conflicto?
- [ ] ¿La `version` esperada viene de lo que leyó el cliente, y no de una relectura justo antes del `UPDATE`?
- [ ] ¿Algún upsert (`ON CONFLICT DO UPDATE`) pisa una fila existente sin comparar `version`?
- [ ] ¿El `FOR UPDATE` está en el `SELECT` que lee lo que después se decide, dentro de la misma transacción?
- [ ] ¿Algún camino (un job, un endpoint de administración, una migración) escribe la misma entidad sin el control?

### Write skew y fantasmas (cap. 7)

- [ ] ¿La transacción cuenta o busca filas, decide y después escribe otra fila?
- [ ] ¿La decisión depende de que algo no exista: sin reserva, nombre libre, casilla vacía?
- [ ] ¿Una restricción `UNIQUE`, `CHECK` o `EXCLUDE` puede sostener el invariante en la base?
- [ ] Si no, ¿la transacción corre en SERIALIZABLE con reintento, o bloquea todas las filas de la premisa?
- [ ] ¿Un conflicto materializado tiene su `D-n` y sus filas creadas antes de que se necesiten?

### Reintento de una transacción abortada (cap. 7)

- [ ] ¿Se reintenta la transacción entera, con su relectura y su decisión?
- [ ] ¿Se reintenta solo ante `40001` o `40P01`, o el error equivalente del driver?
- [ ] ¿El reintento tiene tope y espera creciente, y al agotarse devuelve un error claro?
- [ ] ¿Una restricción violada vuelve como error de negocio, sin bucle de reintento?
- [ ] ¿Lo que se reintenta manda un correo, cobra, publica o llama a una API fuera de la base?
- [ ] ¿Un cliente que reintenta tras perder la respuesta del commit puede duplicar la escritura? (Idempotency-Key, norma `datos`)
- [ ] ¿El framework ya reintenta solo y el código suma otro reintento encima?

### Forma de la transacción (cap. 7)

- [ ] ¿La transacción queda abierta mientras espera al usuario, cruza dos peticiones o llama a la red?
- [ ] ¿Toda salida, también la de error, termina en commit o en rollback?
- [ ] ¿Las filas que se bloquean juntas se bloquean siempre en el mismo orden? (criterio del arnés: baja los deadlocks)
- [ ] ¿La transacción SERIALIZABLE de lectura y escritura es corta?

## Capítulo 7 — Transacciones

Una transacción junta varias lecturas y escrituras en una sola unidad. O se confirma entera (*commit*) o se descarta entera (*abort*, *rollback*). Si se descarta, la aplicación puede reintentar sin miedo. Así no tiene que pensar en el fallo parcial: la mitad escrita y la mitad no.

El capítulo insiste en que la transacción no es una ley natural. Se inventó para simplificar el modelo de programación. La base se hace cargo de ciertos fallos y de cierta concurrencia: son sus garantías de seguridad. No toda aplicación las necesita, y a veces conviene debilitarlas para ganar rendimiento o disponibilidad. Para decidir hay que saber qué garantiza cada nivel y qué cuesta. El epígrafe cita al equipo de Spanner (Corbett y otros, 2012): mejor tratar el cuello de botella cuando aparece que programar siempre alrededor de la falta de transacciones.

| Idea del capítulo | En el arnés |
| --- | --- |
| La transacción convierte muchos errores en un aborto que se reintenta. | El reintento es parte del diseño, no un parche. Lo dice el AC y lo hace una función que se puede llamar dos veces. |
| Los niveles débiles evitan unas carreras y no otras. | La `D-n` y el código nombran el nivel y las anomalías que quedan a cargo de la aplicación. |
| Las pruebas casi no encuentran estas carreras. | El AC pide un test con escritores intercalados, y el revisor lee la transacción con la checklist. |

### Un concepto resbaladizo

Casi todas las bases relacionales siguen el estilo de System R (IBM, 1975). Hacia fines de los 2000 muchas bases NoSQL abandonaron las transacciones o llamaron así a algo mucho más débil. El capítulo descarta los dos extremos: ni la transacción impide escalar, ni toda aplicación "seria" la necesita. Es una decisión técnica con ventajas y límites.

En el arnés, esa decisión va en una `D-n` del SDD (norma `datos`): qué base, qué consistencia, qué nivel. Esta skill da el criterio para el nivel y el mecanismo.

### ACID, letra por letra

La sigla es de Theo Härder y Andreas Reuter (1983). En la práctica, el ACID de una base no es el de otra. Que un sistema se declare "ACID" dice poco: el libro lo llama casi un término de marketing. BASE (*Basically Available, Soft state, Eventual consistency*) es aún más vago: lo único claro es que significa "no ACID".

| Letra | Qué promete de verdad | Quién la da | En el arnés |
| --- | --- | --- | --- |
| A, atomicidad | Si algo falla a mitad, la transacción se aborta y sus escrituras se descartan. No habla de concurrencia. El libro sugiere que "abortabilidad" la describe mejor. | La base | Una transacción por caso de uso. Si se abortó, no cambió nada y reintentar es seguro. |
| C, consistencia | Los invariantes de los datos se mantienen: en contabilidad, débitos y créditos cuadran. | La aplicación | El AC escribe el invariante. El código lo cumple. Una restricción (`UNIQUE`, `FOREIGN KEY`, `CHECK`) lo apoya donde alcanza. |
| I, aislamiento | Las transacciones concurrentes no se pisan. La definición de libro es la serializabilidad. | La base, según el nivel | La `D-n` fija el nivel. Esta skill dice qué carrera queda abierta en cada uno. |
| D, durabilidad | Lo confirmado no se pierde, ni con un fallo de hardware ni con una caída. | La base y la operación | Fuera de esta skill: respaldo, réplica y WAL. |

La C es de la aplicación, no de la base. La base guarda lo que le das. Si escribes un dato que rompe tu invariante, no te frena. El libro recoge una observación de Joe Hellerstein: la C se agregó para que la sigla funcionara. Por eso, en el arnés, el invariante lo escribe el leader en el AC y lo prueba el test. Ningún nivel de aislamiento lo inventa.

El aislamiento se ve en la figura del contador: dos clientes leen 42, suman uno y escriben 43. Debía quedar en 44. Serializable evita eso, pero se usa poco por su costo. Oracle 11g llama "serializable" a algo más débil: *snapshot isolation*.

La durabilidad perfecta no existe. El recuadro sobre réplica y durabilidad lo muestra:

* Un disco sano en una máquina caída deja el dato inaccesible. Una réplica sigue disponible.
* Un corte de luz o un defecto que tumba todos los nodos con la misma entrada pierde lo que solo estaba en memoria.
* Con réplica asíncrona, las últimas escrituras se pueden perder si cae el líder.
* Con un corte de energía, algunos SSD rompen sus garantías: ni `fsync` es seguro.
* Un estudio de SSD encontró que entre el 30 % y el 80 % de los discos tiene al menos un bloque malo en sus primeros cuatro años.
* Un SSD sin energía puede empezar a perder datos en pocas semanas, según la temperatura.

Disco, réplica y respaldo reducen el riesgo. Se usan juntos. Ninguno da una garantía absoluta.

### Operaciones de un objeto y de varios

La atomicidad y el aislamiento importan cuando una transacción escribe varios objetos. El ejemplo del capítulo es un buzón con un contador de no leídos guardado aparte. Si otro ve el correo nuevo y el contador viejo, eso es una lectura sucia. Si el incremento falla, la atomicidad deshace también el correo insertado.

En una base relacional, la transacción se agrupa por la conexión TCP: todo entre `BEGIN` y `COMMIT`. Una nota del libro avisa un borde. Si la conexión se corta después de pedir el commit y antes del acuse, el cliente no sabe si se confirmó. El arnés cubre ese borde con Idempotency-Key (norma `datos`); el fondo es de `ddia-12-datos-derivados-y-correccion`.

Un solo objeto también necesita atomicidad y aislamiento. Piensa en un JSON de 20 KB que se corta a los 10 KB, o que se lee a mitad de escritura. Los motores protegen casi siempre una clave o una fila: un log para recuperarse y un lock por objeto. Algunos agregan operaciones atómicas más ricas: el incremento y el *compare-and-set*. Sirven contra actualizaciones perdidas, pero no son transacciones. Llamarlas "transacciones livianas" o "ACID" confunde: una transacción agrupa varias operaciones sobre varios objetos.

Hacen falta transacciones de varios objetos en tres casos que el capítulo nombra:

* Una fila apunta a otra por clave foránea, y las dos se insertan juntas.
* Un dato desnormalizado se actualiza en varios documentos a la vez.
* Un índice secundario se actualiza con el dato. Sin aislamiento, el registro aparece en un índice y no en otro.

En el arnés: la entidad y su fila de outbox, el pedido y su contador, la cabecera y sus líneas, van en una transacción. Un `multi-put` de un almacén clave-valor puede fallar para unas claves y no para otras. No es una transacción.

### Abortar y reintentar

La filosofía ACID es abortar antes que dejar algo a medias. No todos los sistemas la siguen. Las bases con réplica sin líder trabajan a "mejor esfuerzo": no deshacen lo ya hecho, y recuperarse es tarea de la aplicación.

El libro critica que ORMs populares, como ActiveRecord de Rails y Django, no reintentan una transacción abortada. El error sube como excepción y el usuario pierde lo que escribió. Para el libro, el aborto existe justamente para permitir el reintento seguro. Reintentar es simple y efectivo, pero tiene trampas:

| Trampa | Qué pasa | En el arnés |
| --- | --- | --- |
| Commit hecho, acuse perdido | El cliente cree que falló, reintenta y la escritura se hace dos veces. | Idempotency-Key o deduplicación en la aplicación (norma `datos`). |
| Sobrecarga | Reintentar empeora el problema. | Tope de intentos, espera exponencial, y la sobrecarga se trata aparte. |
| Error permanente | Una restricción violada vuelve a fallar igual. | Solo se reintenta lo transitorio: deadlock, violación de aislamiento, corte de red, failover. |
| Efecto fuera de la base | El correo sale aunque la transacción se aborte, y sale otra vez en cada reintento. | Outbox en la misma transacción (norma `datos`). El libro propone 2PC; ver conflictos cerrados. |
| El cliente cae mientras reintenta | Lo que iba a escribir se pierde. | El AC dice qué ve el usuario y si puede reenviar con la misma clave. |

En PostgreSQL (dato de su documentación, no del libro), los errores que piden reintento son `40001` (*serialization_failure*) y `40P01` (*deadlock_detected*). La documentación pide reintentar la transacción completa, con la lógica que decide qué escribir: por eso la base no reintenta sola. Avisa además que `23505` (único) y `23P01` (exclusión) a veces son una carrera disfrazada. Reintentarlos pide más cuidado, porque también pueden ser un error permanente. El arnés los trata como error de negocio salvo que la `D-n` diga otra cosa.

```text
para intento en 1..N (N fijo en la configuración):
    abrir transacción con el nivel de la D-n
    leer la premisa; decidir; escribir; escribir la fila de outbox
    commit ok -> devolver el resultado
    40001 o 40P01 -> rollback; esperar base * 2^intento; seguir
    otro error -> rollback; devolverlo como está
agotado -> error de conflicto que el AC nombra (409 o 503)
```

### Read committed

Es el nivel más básico. Da dos garantías:

* Sin lecturas sucias: solo ves datos confirmados. Lo que escribe otra transacción se ve todo junto cuando hace commit.
* Sin escrituras sucias: solo pisas datos confirmados. La segunda escritura espera a que la primera transacción confirme o aborte.

Sin escrituras sucias se evita la mezcla de la figura del auto usado. Alice y Bob compran el mismo auto. La venta queda a nombre de Bob y la factura sale para Alice. Pero read committed no evita el contador que pierde un incremento: la segunda escritura llega después del commit de la primera, así que no es sucia. Sigue estando mal. Una nota agrega que read uncommitted evita las escrituras sucias pero no las lecturas sucias.

Es el valor por defecto en Oracle 11g, PostgreSQL, SQL Server 2012, MemSQL y otras bases. Las escrituras sucias se evitan con un lock por fila hasta el commit. Las lecturas sucias casi nunca se evitan con locks de lectura: una escritura larga frenaría a todos los lectores. La base guarda el valor confirmado viejo y se lo da a quien lee mientras dura la escritura.

En el arnés: read committed es lo que tienes si nadie fija el nivel. Alcanza para una escritura que no depende de lo leído. No alcanza para leer, decidir y escribir.

### Snapshot isolation y repeatable read

Read committed deja pasar el *read skew* o lectura no repetible. Alice tiene 1.000 dólares en dos cuentas de 500. Una transferencia mueve 100 de una a otra. Si mira sus saldos en ese momento, ve una cuenta antes del ingreso (500) y la otra después del egreso (400). Parece que faltan 100. Si relee la primera, ve 600. Para Alice basta recargar la página. Para otros casos no:

* Un respaldo que tarda horas copia unas partes viejas y otras nuevas. Al restaurarlo, la inconsistencia queda para siempre.
* Una consulta analítica o un chequeo de integridad que recorre mucho da resultados sin sentido.

*Snapshot isolation* resuelve eso. Cada transacción lee una instantánea fija: lo confirmado al empezar. Lo soportan PostgreSQL, MySQL con InnoDB, Oracle, SQL Server y otros. El principio es que quien lee no bloquea a quien escribe, ni al revés. Las escrituras siguen tomando locks para evitar escrituras sucias.

La técnica es *MVCC* (*multi-version concurrency control*): la base guarda varias versiones confirmadas de cada objeto. Lo habitual es que read committed tome una instantánea por consulta y snapshot isolation una por transacción. En la implementación de PostgreSQL que describe el capítulo:

* Cada transacción recibe un id creciente (*txid*). Una nota aclara que son enteros de 32 bits que dan la vuelta cerca de los 4.000 millones, y que el vacuum de PostgreSQL evita que eso afecte los datos.
* Cada fila guarda quién la creó (`created_by`) y quién la borró (`deleted_by`). Un `UPDATE` es un borrado más una creación. Un recolector quita después lo que nadie puede ver.
* Al empezar, la transacción anota cuáles están en curso. Ignora lo que escriben esas, lo de las abortadas y lo de las que empezaron después. Ve todo lo demás.

Una opción para los índices es apuntar a todas las versiones y filtrar por visibilidad. CouchDB, Datomic y LMDB usan otra vía: un B-tree de solo agregar, donde cada raíz nueva es una instantánea.

El nombre confunde. El estándar SQL nació de la definición de System R de 1975, antes de que existiera snapshot isolation. Define "repeatable read", que se le parece por fuera.

| Motor | Lo que llama así | Lo que hace |
| --- | --- | --- |
| PostgreSQL y MySQL | repeatable read | snapshot isolation |
| Oracle | serializable | snapshot isolation |
| IBM DB2 | repeatable read | serializabilidad |

El libro concluye que nadie sabe de verdad qué significa repeatable read.

En el arnés: un reporte, una exportación o una conciliación abre una transacción `REPEATABLE READ READ ONLY` en PostgreSQL. Ve una sola foto, sin bloquear a quien escribe. La `D-n` no dice "repeatable read": dice qué anomalías evita en ese motor.

### Evitar actualizaciones perdidas

Read committed y snapshot isolation hablan de lo que ve quien lee. La carrera más conocida entre dos escritores es la *actualización perdida* (*lost update*). Dos transacciones leen, modifican y escriben el mismo valor. La segunda escritura no incluye el cambio de la primera y lo pisa. Aparece al sumar a un contador o a un saldo, al agregar un elemento a una lista dentro de un JSON, y cuando dos personas guardan la misma página entera.

El capítulo da cinco mecanismos:

| Mecanismo | Qué dice el capítulo | Límite |
| --- | --- | --- |
| Operación atómica | Si el cambio cabe en ella, suele ser la mejor opción. `SET value = value + 1` es seguro en casi todas las bases relacionales. | No todo cabe: editar un texto libre no. Los ORMs facilitan escribir el ciclo inseguro sin darte cuenta. |
| Lock explícito | `SELECT ... FOR UPDATE` bloquea las filas leídas. Sirve cuando la regla no cabe en una consulta: el juego donde dos jugadores mueven la misma pieza. | Es fácil olvidar el lock en algún camino. |
| Detección automática | La base corre los ciclos en paralelo y aborta al que pierde. La repeatable read de PostgreSQL, la serializable de Oracle y la snapshot de SQL Server lo hacen. La repeatable read de MySQL/InnoDB no. | El que pierde recibe un error y tiene que reintentar. |
| Compare-and-set | La escritura solo ocurre si el valor no cambió desde que lo leíste. Si no ocurre, se reintenta. | Puede fallar si el `WHERE` lee de una instantánea vieja. Comprueba que tu base lo hace seguro. |
| Con réplicas | Con varios líderes o sin líder no hay una copia única: locks y compare-and-set no aplican. Sirven las operaciones conmutativas o fusionar versiones. | Last write wins pierde escrituras, y es el valor por defecto de muchas bases replicadas. Ver `ddia-05-replicacion`. |

La columna `version` de la norma `datos` es un compare-and-set sobre un número en vez de sobre el contenido. El libro pide comprobar si el compare-and-set de tu base es seguro. En PostgreSQL lo es (dato de su documentación, no del libro). En read committed, el segundo `UPDATE` espera al primero y vuelve a evaluar el `WHERE` sobre la versión nueva de la fila: no la encuentra y afecta cero filas. En repeatable read, en cambio, aborta con `40001`. El código maneja las dos salidas.

```sql
-- Operación atómica con guarda: no hay ciclo leer-modificar-escribir en la app.
UPDATE productos SET stock = stock - $2
 WHERE id = $1 AND stock >= $2;        -- 0 filas: no alcanza el stock
-- OCC con version: lo leído vino de otra petición.
UPDATE pedidos SET estado = $3, version = version + 1
 WHERE id = $1 AND version = $2;       -- 0 filas: otro escribió antes (409)
```

El criterio del arnés para elegir, de lo más simple a lo más caro:

| Forma del conflicto | Mecanismo | El que pierde |
| --- | --- | --- |
| El cambio cabe en una sentencia sobre una fila: sumar, restar con tope, pasar de estado si está en X. | Operación atómica con guarda en el `WHERE`. Sin `version`. | Cero filas: error de negocio (sin stock, estado inválido). No se reintenta. |
| El invariante cabe en una restricción: único, rango sin solape, `CHECK` sobre una fila. | Restricción de la base. | Violación: error de negocio (409 o 422 según el AC). |
| El usuario u otra petición leyó, decidió, y ahora escribe la entidad. | OCC con `version` (norma `datos`). | Cero filas: 409 RFC 7807. El usuario recarga y decide otra vez. |
| La decisión vive en el código, dentro de una transacción, sobre filas que existen. | `SELECT ... FOR UPDATE` de todas las filas de la premisa. | Espera. Un deadlock (`40P01`) se reintenta. |
| La premisa es un conjunto, una suma o una ausencia, y ninguna restricción la expresa. | SERIALIZABLE con reintento de la transacción entera. | `40001`: reintento interno con tope. Agotado: el error que el AC nombra. |

Dos notas de criterio. Una fila muy disputada (un contador global, el stock de una oferta) no va con `version` ni con SERIALIZABLE: con mucha contención abortan casi todos. Va con una operación atómica. Y si lees y escribes en la misma petición sin pasar por el usuario, un cero en el `UPDATE` con `version` se reintenta dentro, releyendo. No vuelve como 409. La operación atómica rinde en read committed: en repeatable read o en SERIALIZABLE, la misma sentencia puede abortar con `40001` y pide el bucle de reintento.

### Write skew y fantasmas

El ejemplo central es la guardia de un hospital. Tiene que haber al menos un médico de guardia en cada turno. Alice y Bob, los dos de guardia, se sienten mal y piden salir casi al mismo tiempo. Cada transacción cuenta los médicos de guardia, ve dos y saca a su médico. Con snapshot isolation las dos cuentan dos. Las dos confirman. El turno queda sin nadie.

Eso es *write skew*. No es escritura sucia ni actualización perdida: cada transacción escribe una fila distinta. Es una generalización de la actualización perdida: dos transacciones leen lo mismo y actualizan objetos distintos. Las opciones se achican:

* Una operación atómica de un objeto no sirve: hay varios objetos.
* La detección automática tampoco. No detectan write skew la repeatable read de PostgreSQL ni la de MySQL, la serializable de Oracle ni la snapshot de SQL Server. Evitarlo solo es automático con serializabilidad real.
* Una restricción que abarque varias filas casi ninguna base la soporta. A veces se arma con triggers o vistas materializadas.
* Sin serializable, lo segundo mejor es bloquear con `FOR UPDATE` las filas de las que depende la decisión.

El capítulo da más ejemplos:

| Caso | Premisa | Salida en el arnés |
| --- | --- | --- |
| Reserva de sala | No hay otra reserva solapada para esa sala. | En PostgreSQL, una restricción `EXCLUDE` sobre la sala y el rango de tiempo. La nota del libro solo dice que los tipos de rango de PostgreSQL lo resuelven mejor. Si no, SERIALIZABLE. |
| Juego multijugador | Ninguna otra pieza ocupa esa casilla. | Una restricción única si la regla cabe. Si no, SERIALIZABLE. |
| Nombre de usuario | El nombre no está tomado. | `UNIQUE`. El libro lo da como la solución simple. |
| Doble gasto | Lo gastado no supera el saldo. | Saldo en una fila con operación atómica y guarda. O SERIALIZABLE si el saldo es la suma de movimientos. |

Todos siguen el mismo patrón. Un `SELECT` comprueba una condición. El código decide según el resultado. Una escritura cambia justo esa condición. El orden puede variar: escribir primero, consultar después y decidir si confirmar.

Cuando la escritura de una transacción cambia el resultado de una búsqueda de otra, se llama *fantasma*. Snapshot isolation evita los fantasmas en consultas de solo lectura. En transacciones que leen y escriben, causan los write skew más difíciles. En la guardia, la fila que se escribe estaba entre las leídas, y `FOR UPDATE` alcanza. En los otros cuatro casos, la premisa es que algo no existe. Si la consulta no devuelve filas, `FOR UPDATE` no tiene a qué engancharse.

*Materializar el conflicto* crea filas solo para bloquear. Para las salas sería una tabla con cada sala y cada franja de 15 minutos de los próximos seis meses. La reserva bloquea esas filas, comprueba y después inserta. El libro lo da como último recurso: es difícil hacerlo bien y mete el control de concurrencia en el modelo de datos. Prefiere serializable.

En el arnés: el leader escribe el invariante en el AC. El implementer lo pasa por la tabla de arriba. Si queda en "conflicto materializado", la `D-n` lo declara con su `Descartada:`.

### Serializabilidad

El capítulo resume la situación así. Los niveles son difíciles de entender y cada base los implementa distinto. Mirando el código cuesta saber si es seguro en un nivel dado. No hay buenas herramientas para detectar carreras, y probarlas es difícil porque dependen del momento. Desde los años 70 los investigadores responden lo mismo: usa serializable.

Serializable garantiza que el resultado es el de alguna ejecución de a una, aunque corran en paralelo. Si cada transacción es correcta sola, sigue siendo correcta en concurrencia. Hay tres técnicas: ejecución serial real, bloqueo en dos fases y snapshot isolation serializable.

En el arnés: SERIALIZABLE es la respuesta por defecto cuando el invariante cruza filas y ninguna restricción lo expresa. Cuesta reintentos, no corrección.

### Ejecución serial real

Lo más simple es quitar la concurrencia: una transacción por vez, en un solo hilo. Los diseñadores lo vieron viable recién hacia 2007, por dos cambios. La RAM se abarató y el conjunto activo cabe en memoria. Y las transacciones OLTP son cortas, mientras que las lecturas analíticas largas corren sobre una instantánea fuera del hilo. Lo usan VoltDB/H-Store, Redis y Datomic. El techo es un núcleo de CPU.

Eso exige otra forma de transacción. Una transacción que espera al usuario es inviable: en la web, la transacción se confirma dentro de la misma petición HTTP. Pero aun así el estilo interactivo, una sentencia por vez con viajes por la red, dejaría al hilo esperando. Por eso estos sistemas piden enviar la transacción entera como *procedimiento almacenado*.

Los procedimientos tienen mala fama por tres motivos. Cada proveedor tiene su lenguaje, viejo y sin ecosistema. El código en la base es difícil de depurar, versionar, desplegar, probar y monitorear. Y un procedimiento malo daña a todos los que comparten la base. Las implementaciones nuevas usan lenguajes generales: Java o Groovy en VoltDB, Java o Clojure en Datomic, Lua en Redis. VoltDB además replica ejecutando el mismo procedimiento en cada réplica, así que exige que sea determinista.

Para escalar se particiona: cada partición con su hilo. Una transacción entre particiones se coordina y es mucho más lenta. VoltDB informa unas 1.000 escrituras por segundo entre particiones, órdenes de magnitud menos que en una sola, y agregar máquinas no lo sube. Las condiciones del libro: transacciones chicas y rápidas, datos activos en memoria, escritura que cabe en un núcleo, y pocas transacciones entre particiones.

En el arnés: no es el motor por defecto. Quedan dos lecciones. La transacción es corta y no cruza peticiones. Y un script Lua en Redis corre de una vez, sin intercalarse con otros: sirve para un contador o un cupo en Redis.

### Bloqueo en dos fases (2PL)

Durante unos 30 años fue el único algoritmo de serializabilidad muy usado. No es 2PC: el commit en dos fases es otra cosa (`ddia-09-consistencia-y-consenso`).

2PL endurece los locks. Muchos pueden leer a la vez si nadie escribe. Para escribir hace falta exclusividad. Quien escribe bloquea a quien lee, y quien lee bloquea a quien escribe. Cada objeto tiene un lock compartido o exclusivo. Los locks se toman mientras la transacción corre y se sueltan todos al final: esas son las dos fases. Lo usan la serializable de MySQL/InnoDB y de SQL Server, y la repeatable read de DB2.

Con tantos locks aparecen los *deadlocks*. La base los detecta y aborta a uno, que la aplicación reintenta. El costo es rendimiento: menos concurrencia, colas detrás de una transacción lenta y latencias inestables en los percentiles altos. Los deadlocks son mucho más frecuentes que en read committed con locks.

Para evitar fantasmas, 2PL necesita *predicate locks*: un lock sobre todo lo que cumple una condición, aunque todavía no exista. Son caros de comprobar. Las bases usan *index-range locks* (o *next-key locking*): bloquean un rango de un índice, más amplio que la condición pero seguro. Sin un índice adecuado, caen a un lock compartido sobre la tabla entera.

En el arnés: `SELECT ... FOR UPDATE` es el lock explícito, la variante pesimista que el implementer controla. PostgreSQL no usa 2PL para SERIALIZABLE. El índice importa: sin él, el rango bloqueado o vigilado es la tabla.

### Snapshot isolation serializable (SSI)

SSI da serializabilidad completa con una penalización chica frente a snapshot isolation. Se describió en 2008 y es el tema de la tesis doctoral de Michael Cahill. PostgreSQL lo usa para SERIALIZABLE desde la 9.1, y FoundationDB usa algo parecido.

2PL es pesimista: si algo puede salir mal, espera. La ejecución serial es pesimista al extremo. SSI es optimista: deja seguir y, al confirmar, comprueba si se violó el aislamiento. Si se violó, aborta. El control optimista anda mal con mucha contención: abortan muchas, y los reintentos cargan un sistema que ya está al límite. Con capacidad sobrante y poca contención, rinde mejor que el pesimista. Las operaciones atómicas conmutativas bajan la contención: varios incrementos al mismo contador no chocan si nadie lo lee en la misma transacción.

SSI parte de la *premisa desactualizada*. La transacción lee, decide y escribe. Al confirmar, lo que leyó puede haber cambiado. La base no sabe cómo usa el código lo leído, así que supone que cualquier cambio en la premisa invalida la escritura. Lo detecta de dos formas:

* Lectura vieja de MVCC: leíste ignorando una escritura no confirmada que después se confirmó. Se aborta al confirmar, no antes: una transacción de solo lectura no necesita abortar.
* Escritura que afecta lecturas previas: la base anota en el índice (o en la tabla, sin índice) quién leyó qué. Quien escribe avisa a quienes leyeron. Es un cable trampa, no un bloqueo. En la guardia, la primera en confirmar gana y la segunda aborta.

El rendimiento depende de la granularidad. Un seguimiento fino aborta menos pero cuesta más. PostgreSQL a veces demuestra que el resultado igual es serializable, y así evita abortos innecesarios. Nadie espera locks de otro, así que la latencia es más predecible que con 2PL. La tasa de abortos manda: una transacción larga que lee y escribe choca seguido. SSI pide transacciones de lectura y escritura cortas.

En el arnés: SERIALIZABLE en PostgreSQL es SSI. Pide el bucle de reintento sobre `40001` y transacciones cortas. Con la consulta de la premisa por índice, la detección es más fina y aborta menos. La `version` de la norma `datos` es optimismo de la misma familia, hecho por la aplicación sobre una fila. Tiene la misma debilidad con mucha contención.

### Resumen: anomalías y qué escribe cada paso

| Anomalía | Qué pasa | La evita según el capítulo | En el arnés |
| --- | --- | --- | --- |
| Lectura sucia | Ves lo que otro escribió y no confirmó. | Read committed y más. | Viene con el nivel por defecto de PostgreSQL. |
| Escritura sucia | Pisas lo que otro escribió y no confirmó. | Casi todas las implementaciones. | Viene con el nivel por defecto. |
| Read skew | Ves partes de la base en momentos distintos. | Snapshot isolation (MVCC). | `REPEATABLE READ READ ONLY` para reportes y conciliaciones. |
| Actualización perdida | Dos leer-modificar-escribir. Uno pisa al otro. | Algunas snapshot isolation la detectan. Si no, lock manual. | Operación atómica, `version` o `FOR UPDATE`, según la tabla. |
| Write skew | Decides sobre una premisa que ya no es cierta al escribir. | Solo serializable. | Restricción, `FOR UPDATE` de la premisa o SERIALIZABLE con reintento. |
| Fantasma | Una escritura cambia el resultado de la búsqueda de otro. | Snapshot isolation en lecturas simples. En write skew, index-range locks. | Restricción, SERIALIZABLE o, al final, conflicto materializado. |

Un AC de escritura concurrente que cumple la norma `datos` se ve así:

- AC-3 [costura: endpoint] [negativo]: Dos pedidos simultáneos compiten por la última unidad. Uno recibe 201 y el otro 409. El stock queda en 0, nunca en -1. `verificar: <test con dos escritores intercalados>`

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Leader (spec) | Reglas 1 a 3. Cada AC con escritura concurrente nombra la carrera, al que pierde y el invariante que cruza filas. Pide el test con dos escritores. Si el AC dispara un efecto externo, dice qué pasa al reintentar. |
| Implementer | Reglas 4 a 17. Fija el nivel y elige el mecanismo con la tabla de "Evitar actualizaciones perdidas". Escribe el reintento sobre `40001` y `40P01`. Saca los efectos externos al outbox. Deja en la evidencia del AC qué mecanismo usó y por qué. |
| Revisor (con la norma `datos` en sí) | Lee la checklist. La severidad sale del registro: el efecto externo fuera del outbox es bloqueante; la actualización concurrente sin control, la mutación no idempotente con reintentos declarados y el invariante que cruza filas sin restricción, sin `FOR UPDATE` de la premisa y sin SERIALIZABLE son mayores. Lo demás va a `## Observaciones`. |

### Conflictos cerrados

* Norma `datos` ("una entidad mutable que dos escritores pueden tocar se actualiza con `version`") frente al capítulo (la operación atómica suele ser lo mejor; también sirven `FOR UPDATE` y la detección automática). Gana la intención de la norma: ninguna actualización perdida. `version` es obligatoria cuando el ciclo leer-decidir-escribir cruza peticiones. Una operación atómica con guarda no tiene ciclo en la aplicación, así que no es el update sin control que la norma audita. `FOR UPDATE` y SERIALIZABLE con reintento también son control. El implementer nombra el mecanismo en la evidencia del AC.
* El capítulo propone 2PC para que varios sistemas confirmen o aborten juntos. El arnés usa Transactional Outbox (norma `datos`, bloqueante). Gana el arnés. 2PC es tema de `ddia-09-consistencia-y-consenso`.
* El capítulo muestra procedimientos almacenados para la ejecución serial. El arnés deja la lógica en el código del servicio, probada en la costura. Gana el arnés, salvo una `D-n` que lo justifique.
* El capítulo prefiere serializable a materializar el conflicto. PostgreSQL agrega la restricción `EXCLUDE` para rangos. Orden del arnés: restricción, después SERIALIZABLE, y al final conflicto materializado.
* El upsert de los repositorios de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (`ON CONFLICT ... DO UPDATE ... version = version + 1`) pisaba la fila sin comparar la versión leída. Se corrigió con DDIA: el `UPDATE` del upsert lleva `WHERE tabla.version = <la leída>` y mira las filas afectadas. Es la misma regla de su sección de OCC.
* 409 frente a reintento interno. La referencia devuelve 409 ante un conflicto de `version`. El capítulo dice que el compare-and-set fallido se reintenta. Los dos valen: si quien decidió fue el usuario con datos viejos, 409. Si la petición leyó y escribió sin el usuario, reintento interno con tope.
* La plantilla del SDD pide OCC con `version` "sin bloqueos pesados de tabla". El capítulo muestra que `version` no cubre write skew ni fantasmas, y que `FOR UPDATE` bloquea filas, no la tabla. Gana el capítulo en el alcance: la `D-n` de concurrencia dice también el nivel de aislamiento y los invariantes que cruzan filas.
