---
name: ddia-11-procesamiento-de-streams
description: "Usar en harness-flow al redactar el SDD (rol producto) o al implementar (implementer) cuando la feature publica o consume eventos: broker clasico o log particionado, CDC y outbox, event sourcing, consumidores idempotentes, orden por clave y tiempo del evento. Designing Data-Intensive Applications (Kleppmann), capitulo 11."
---

# Procesamiento de streams (DDIA, cap. 11)

Esta skill decide cómo viaja un cambio cuando una feature publica o consume eventos. Cubre qué transporte se elige, cómo un consumidor sobrevive a la reentrega y al desorden, cómo una base alimenta a sus sistemas derivados sin escritura doble, y cómo se cuenta por tiempo. La usa el rol producto al escribir `## Datos e integraciones` y `## Decisiones` del SDD. La usa el implementer al escribir el relay, el consumidor o la proyección. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD) e implementer.

Disparadores:

- El SDD va a decidir cómo llega un cambio a otro servicio, a una caché, a un índice de búsqueda o a un almacén analítico.
- Vas a elegir entre llamada directa, *webhook*, *broker* con acuse o log particionado.
- Vas a escribir el relay del outbox o a leer los cambios de la base (*change data capture*, CDC).
- Vas a escribir un consumidor: acuse, reentrega, *offset* (la posición del consumidor en el log), cola de errores.
- Vas a construir una vista de lectura o una proyección a partir de eventos.
- La feature cuenta, suma o promedia eventos por ventana de tiempo, o une dos flujos de eventos.
- Alguien propone *event sourcing*: guardar los eventos como la verdad y derivar el estado de ellos.
- Un dato personal va a quedar en un log, en el outbox o en un topic con retención.

Con `datos | si` en el acta, `gate.py revision` exige esta skill leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Outbox, Idempotency-Key, OCC con `version`, CQRS, Expand-Contract y la regla "sin Kafka salvo volumen real" | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos`. Esta skill da el fondo. La implementación es de ahí. |
| Síncrono o asíncrono entre servicios, base por servicio, contratos, timeouts y circuit breaker | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Formato del evento y compatibilidad del esquema hacia atrás y hacia adelante | `ddia-04-codificacion-y-evolucion` |
| Retraso de réplica y leer lo que uno acaba de escribir | `ddia-05-replicacion` |
| Elegir la clave de partición y repartir la carga | `ddia-06-particionado` |
| La transacción que valida el comando y su aislamiento | `ddia-07-transacciones` |
| Relojes, red que pierde mensajes, nodo que se cree vivo, *fencing* | `ddia-08-problemas-distribuidos` |
| Orden total, 2PC, consenso, unicidad | `ddia-09-consistencia-y-consenso` |
| Reprocesar en lote y salidas derivadas de un lote | `ddia-10-procesamiento-por-lotes` |
| Corrección de punta a punta, datos derivados entre servicios, borrado y ley | `ddia-12-datos-derivados-y-correccion` |
| Una consulta remota por evento al enriquecer (N+1), orden de magnitud | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Cifrado y control de acceso del dato que viaja por el broker | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |

## Reglas del paso

1. Escribe en el SDD quién es el sistema de registro de cada dato y qué sistemas solo derivan de él. Un dato tiene un solo dueño que escribe. Los demás lo copian desde su flujo de cambios (cap. 11).
2. Deja una `D-n` por cada flujo de eventos, con su transporte y su `Descartada:`. Llamada directa o *webhook* si el receptor está siempre en línea. *Broker* con acuse si cada mensaje es trabajo caro y el orden no importa. Log particionado si importan el orden por clave y volver a leer. Kafka entra solo como dice `patrones-datos-ddia.md` (cap. 11).
3. Responde en esa `D-n` las dos preguntas de todo sistema de mensajes: qué pasa si el productor va más rápido que el consumidor (descartar, encolar o frenar al productor), y qué se pierde si un nodo cae (cap. 11).
4. No guardes en la base para después escribir a mano en un segundo sistema: broker, otro servicio, índice de búsqueda o caché remota. Falla de dos formas: una escritura cae y la otra no, o dos clientes se intercalan y los sistemas quedan distintos sin ningún error. El cambio sale de una sola fuente ordenada: outbox en la misma transacción, o CDC (cap. 11).
5. Trata toda entrega como "al menos una vez". El relay del outbox, el broker con acuse y el log con *offset* reentregan después de una caída. El AC de cada consumidor declara qué pasa si el mismo evento llega dos veces (cap. 11).
6. Haz idempotente al consumidor con un dato extra: guarda el id del evento, o su *offset*, en la misma transacción que el efecto, y descarta el repetido. Fijar un valor es idempotente. Sumar a un contador no lo es (cap. 11).
7. Acusa el mensaje o avanza el *offset* después del commit del efecto, nunca antes. Si acusas antes, una caída pierde el evento (cap. 11).
8. Un efecto que sale del sistema (correo, cobro, push, llamada a otro servicio) se repite si el consumidor cae entre el efecto y el acuse. Lleva una clave de idempotencia hasta el destino, o pasa el efecto por un outbox propio (cap. 11).
9. Cuenta con el orden solo dentro de una partición o de una clave. Elige la clave por la entidad cuyo orden importa (el pedido, la cuenta). No supongas orden entre claves, entre topics ni entre consumidores que se reparten una cola con acuse (cap. 11).
10. Valida el comando antes de que sea evento, en forma síncrona y dentro de una transacción. Un consumidor no puede rechazar un evento ya publicado. Si la validación tiene que ser asíncrona, parte el pedido en dos eventos: reserva tentativa y confirmación (cap. 11).
11. Nombra el evento como un hecho del dominio, en pasado (`PedidoCancelado`), con lo que el consumidor necesita. No conviertas "cambió la fila X" en contrato entre servicios: eso es CDC y sirve para derivar datos propios (cap. 11).
12. Haz reconstruible toda vista derivada de eventos: transformación determinista y un comando que la rehace desde el inicio del log, o desde un *snapshot* atado a una posición del log (cap. 11).
13. Una vista derivada va atrasada respecto de la escritura. Si el usuario lee justo después de escribir, el AC dice qué ve: su escritura, un estado "pendiente" o la vista con retraso (cap. 11).
14. Agrupa por la hora del evento, no por el reloj de quien procesa. El spec dice el tipo y el largo de la ventana, y qué pasa con el rezagado: se descarta y se cuenta, o se corrige lo ya publicado. Si la hora viene de un dispositivo, guarda tres marcas: cuándo ocurrió, cuándo se envió y cuándo llegó (cap. 11).
15. Une contra la versión vigente al momento del evento. La tarifa, el precio o el impuesto que se aplicó viaja en el evento con el id de su versión (cap. 11).
16. Haz recuperable el estado del procesador (contador de ventana, copia local para un join): se guarda junto con su *offset*, se replica o se rehace releyendo la entrada (cap. 11).
17. Mide el atraso de cada consumidor y alerta antes de que la retención borre lo que todavía no leyó. Un consumidor dado de baja no deja una cola creciendo en el broker (cap. 11).
18. Antes de guardar un dato personal en un log, en el outbox o en un topic retenido, escribe en el SDD cómo se borra. Agregar un evento "borrado" no lo borra (cap. 11).

## Checklist

El rol producto contesta los dos primeros bloques sobre el SDD. El implementer contesta todos sobre su diff antes de entregar. La severidad sale del registro de normas, no de esta lista. Del registro salen dos hallazgos que esta lista encuentra: la escritura doble hacia un broker o una API externa fuera del outbox (bloqueante) la mutación no idempotente cuando el spec declara reintentos (mayor) y el consumidor que no descarta el evento repetido (mayor, "repetir duplica"). Lo demás va a `## Observaciones` como menor, salvo que caiga en otra norma (`servicios`, `rendimiento`, `seguridad`), que entonces pone la severidad.

### Transporte y contrato en el SDD (cap. 11)

- [ ] ¿El SDD dice quién es el sistema de registro de cada dato y qué sistemas solo derivan de él?
- [ ] ¿Cada flujo de eventos tiene su `D-n` con el transporte elegido y su `Descartada:`?
- [ ] ¿La `D-n` dice qué pasa cuando el consumidor no da abasto: se descarta, se encola o se frena al productor? ¿Dice dónde se ve que la cola crece?
- [ ] ¿La `D-n` dice qué se pierde si cae el broker o el productor, y si el negocio lo tolera? Un contador no tolera pérdidas; una métrica que se vuelve a enviar quizá sí.
- [ ] Si hay *webhook* o llamada directa: ¿qué pasa con los eventos mientras el receptor está caído? ¿El reintento vive en un outbox o en la memoria del productor?
- [ ] Si el SDD propone un log particionado: ¿lo justifica según la regla de `patrones-datos-ddia.md`, con el orden por clave o la relectura que necesita?
- [ ] ¿Un consumidor nuevo puede arrancar sin el historial completo: *snapshot* atado a una posición, log compactado o reproceso?

### Escritura doble y fuente única (cap. 11)

- [ ] ¿El diff guarda en la base y después publica, llama o escribe en otro sistema fuera de un outbox en la misma transacción? Con un broker o una API externa como destino, es el hallazgo bloqueante de la norma `datos`.
- [ ] ¿El diff publica primero y guarda después?
- [ ] ¿El caso de uso actualiza a mano una caché o un índice después de la base, en vez de derivarlos del outbox o de los cambios de la base?
- [ ] ¿El relay lee el outbox en un orden que respeta el orden de cada agregado? ¿Pueden dos relays tomar eventos del mismo agregado a la vez?
- [ ] ¿El relay marca el evento como publicado solo después de que el broker confirmó? ¿Quien consume sabe que puede recibirlo dos veces?

### Consumidor (cap. 11)

- [ ] ¿El AC del consumidor declara qué pasa si el mismo evento llega dos veces?
- [ ] ¿El consumidor guarda el id del evento, o el *offset*, en la misma transacción que su efecto, y descarta el repetido?
- [ ] ¿El efecto fija un valor o incrementa uno? Un incremento sin descarte de repetidos cuenta dos veces.
- [ ] ¿El acuse, o el commit del *offset*, va después del commit del efecto?
- [ ] ¿Un efecto externo (correo, cobro, push, otro servicio) se repite si el consumidor cae después de hacerlo y antes del acuse?
- [ ] ¿Un mensaje que siempre falla tiene salida (reintento con tope, cola de errores) sin bloquear para siempre su partición?
- [ ] ¿Un mensaje lento detiene a los siguientes de su partición, y el SDD lo aceptó?
- [ ] Si dos nodos pueden creerse dueños de la misma partición, ¿hay *fencing* o una versión que impida que el viejo pise al nuevo?

### Orden (cap. 11)

- [ ] ¿La clave de partición o de agrupación es la entidad cuyo orden importa?
- [ ] ¿El código supone orden entre claves, entre topics o entre consumidores que se reparten una cola?
- [ ] ¿Con varios consumidores sobre una cola con acuse, una reentrega puede adelantar un mensaje a otro que depende de él?
- [ ] ¿El consumidor procesa cada partición en un solo hilo? Si usa un pool, ¿cómo lleva el *offset* sin saltarse mensajes?

### Eventos, estado y vistas (cap. 11)

- [ ] ¿El evento nombra un hecho del dominio en pasado, y no una orden ni un cambio de fila?
- [ ] ¿El comando se valida antes de volverse evento, dentro de una transacción? ¿Algún consumidor intenta "rechazar" un evento ya publicado?
- [ ] ¿La vista de lectura se rehace desde cero con una transformación determinista? ¿Existe el comando que la rehace?
- [ ] ¿El AC dice qué ve el usuario que lee justo después de escribir, si la vista va atrasada?
- [ ] ¿Un error se corrige con un evento que compensa, y no editando el evento viejo?
- [ ] Si se compacta el log: ¿cada evento lleva su clave y el valor completo, con un marcador de borrado? Un log de *event sourcing* no se compacta así.
- [ ] ¿Hay datos personales en un log, en el outbox o en un topic retenido? ¿El SDD dice cómo se borran de verdad y cuándo se purgan las filas publicadas?

### Tiempo, ventanas y joins (cap. 11)

- [ ] ¿Cada evento lleva la hora en que ocurrió, aparte de la hora en que se procesa?
- [ ] ¿La ventana agrupa por la hora del evento y no por el reloj de la máquina que procesa?
- [ ] ¿El spec nombra el tipo de ventana (fija, con salto, deslizante, de sesión) y su largo?
- [ ] ¿El spec dice qué se hace con un rezagado: se descarta y se cuenta, o se corrige la ventana ya publicada?
- [ ] Si la hora viene de un dispositivo, ¿se guardan las tres marcas para corregir su reloj?
- [ ] ¿Un join con una tabla que cambia (tarifa, precio, impuesto) usa la versión vigente al momento del evento, con su id?
- [ ] ¿El enriquecimiento consulta una base remota por cada evento? (norma `rendimiento` si el volumen lo hace caro)

### Fallas y estado del procesador (cap. 11)

- [ ] ¿El estado del procesador (contador, ventana, copia local para joins) se recupera tras una caída?
- [ ] ¿Reprocesar desde un *offset* viejo da el mismo resultado, o produce efectos dobles?
- [ ] ¿Hay métrica y alerta del atraso del consumidor antes de que la retención borre lo que no leyó?
- [ ] ¿Un consumidor dado de baja deja una cola que sigue creciendo en el broker?

## Capítulo 11 — Procesamiento de streams

El capítulo 10 supone una entrada acotada: el lote sabe cuándo terminó de leer. Los datos reales no terminan nunca. El lote los corta en tramos fijos (un día, una hora), y el resultado llega con ese retraso. El *stream* (flujo continuo) procesa cada evento cuando ocurre. Un evento es un registro chico, autocontenido e inmutable de algo que pasó, con la hora en que pasó. Un productor lo escribe una vez y varios consumidores pueden procesarlo. Los eventos relacionados se agrupan en un *topic*.

Una tabla en la base basta para unir productor y consumidor: el productor inserta y el consumidor consulta cada tanto. El libro advierte el costo: cuanto más seguido se consulta, menos consultas traen algo nuevo, y el gasto sube. Los *triggers* de la base reaccionan a un cambio, pero hacen poco. Por eso existen herramientas que avisan al consumidor.

En el arnés, el relay del outbox es esa consulta periódica: un worker que lee filas pendientes cada segundo ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 7). Al volumen normal de un servicio alcanza. El costo que describe el libro aparece al bajar mucho el intervalo con pocas filas nuevas.

### Sistemas de mensajería

Un sistema de mensajería permite varios productores y varios consumidores por *topic*. Para comparar sistemas, el libro hace dos preguntas:

1. ¿Qué pasa si el productor envía más rápido de lo que el consumidor procesa? Hay tres salidas: descartar mensajes, encolarlos o frenar al productor (*backpressure*). Si se encolan, hay que saber qué pasa cuando la cola no cabe en memoria.
2. ¿Qué pasa si un nodo cae? La durabilidad pide escribir a disco o replicar, y eso cuesta. Perder una lectura de sensor puede no importar. Perder un evento que se cuenta deja el contador mal.

| Transporte | Qué garantiza | Cuándo sirve | En el arnés |
| --- | --- | --- | --- |
| Directo: UDP, librería sin broker, *webhook* | Supone productor y consumidor en línea. Si el productor cae, pierde lo que iba a reintentar. | Latencia baja y pérdida tolerable. El libro cita contadores de métricas sobre UDP: solo son exactos si llegan todos los mensajes. | Un *webhook* saliente guarda su reintento en un outbox, no en memoria. |
| *Broker* con acuse (estilo JMS o AMQP) | La durabilidad pasa al broker. Borra el mensaje al acusarlo. Reparte los mensajes uno por uno. | Cola de tareas: cada mensaje es trabajo caro, el orden no importa y no hace falta releer. | Consumidor idempotente. No se promete orden. |
| Log particionado | Guarda en disco. Orden total dentro de cada partición. Cada consumidor lleva su *offset*. | Mucho volumen, mensajes baratos, orden por clave y relectura. | Entra por la regla de Kafka de `patrones-datos-ddia.md`. |

El libro describe el broker como una base optimizada para mensajes, con diferencias prácticas. Borra lo entregado, así que no sirve para guardar a largo plazo. Supone colas cortas: si tiene que guardar mucho, cada mensaje tarda más y el rendimiento total puede caer. No admite consultas libres, pero avisa cuando llega algo nuevo. El productor solo espera la confirmación del broker, no el proceso del consumidor. Por eso el consumidor es asíncrono.

Con varios consumidores en un *topic* hay dos patrones. En el balanceo de carga, cada mensaje va a uno solo de ellos y el trabajo se reparte. En el *fan-out*, cada mensaje va a todos y cada uno lo procesa sin afectar a los demás. Se combinan: cada grupo recibe todo, y dentro del grupo un solo nodo procesa cada mensaje.

**Acuse y reentrega.** El consumidor avisa al broker cuando terminó con un mensaje. Si la conexión se cierra o vence sin acuse, el broker se lo da a otro consumidor. Puede que el primero sí lo haya procesado y el acuse se perdiera en la red: el mensaje se procesa dos veces. El balanceo con reentrega además desordena. En el ejemplo del libro, el consumidor 2 cae con m3 mientras el consumidor 1 procesa m4. El broker entrega m3 al consumidor 1, que termina procesando m4, m3, m5. Pasa aunque el broker intente conservar el orden, como piden JMS y AMQP. Una cola por consumidor lo evita. El desorden solo importa si un mensaje depende de otro.

En el arnés: el consumidor de una cola con acuse recibe repetidos por construcción, así que su AC declara la reentrega (regla 5). Un consumidor que no descarta el repetido es el mayor "repetir duplica" de la norma `datos` (`scripts/normas.py`), lo declare o no el spec.

### Logs particionados

El broker con acuse piensa el mensaje como algo pasajero. Recibirlo es destructivo: no se puede correr el mismo consumidor otra vez y obtener lo mismo. Un consumidor nuevo solo ve lo que llega después de suscribirse. La base y el archivo piensan lo contrario: lo escrito queda hasta que alguien lo borra. El broker basado en log junta las dos cosas: guarda como una base y avisa como un broker.

El log es una secuencia en disco donde solo se agrega al final. El productor agrega. El consumidor lee en orden y, al llegar al final, espera aviso de lo nuevo. Para pasar el límite de un disco, el log se parte en particiones en máquinas distintas. Un *topic* es un grupo de particiones con mensajes del mismo tipo. Dentro de cada partición, cada mensaje recibe un número que solo crece: el *offset*. Hay orden total dentro de la partición y ninguna garantía entre particiones. Según el libro, estos brokers llegan a millones de mensajes por segundo al particionar, y toleran fallas al replicar.

| Necesidad | Broker con acuse | Log particionado |
| --- | --- | --- |
| *Fan-out* | Con una suscripción por consumidor | Natural: leer no borra |
| Balanceo | Por mensaje | Por partición entera. Como mucho, un consumidor activo por partición del grupo. |
| Mensaje lento | No frena a los demás | Frena a los que vienen detrás en su partición (*head-of-line blocking*) |
| Orden | Se pierde con balanceo y reentrega | Total dentro de la partición |
| Releer | No: el acuse borró | Sí: el consumidor mueve su *offset* |

El libro recomienda el estilo JMS o AMQP cuando cada mensaje es caro, se quiere paralelizar mensaje a mensaje y el orden importa poco. Recomienda el log con mucho volumen, mensajes rápidos de procesar y orden importante. Dentro de una partición conviene un solo hilo. Repartir la partición en un pool complica llevar el *offset*. Para más paralelismo, más particiones.

**El offset.** Todo lo que está antes del *offset* del consumidor ya se procesó. Lo que está después, no. El broker no lleva un acuse por mensaje: registra el *offset* cada tanto. Funciona como la posición del log de replicación en una base con un solo líder. El broker hace de líder y el consumidor de seguidor. Si un consumidor cae, otro toma sus particiones desde el último *offset* registrado. Lo procesado después de ese registro se procesa otra vez.

**Disco y consumidor lento.** El log se guarda en segmentos, y los viejos se borran o se archivan. Funciona como un búfer circular en disco. El cálculo del libro, con discos de su época: 6 TB a 150 MB/s de escritura secuencial se llenan en unas 11 horas a máxima velocidad. En la práctica no se usa todo ese ancho, y la retención llega a días o semanas. El rendimiento del log no depende de cuánto retiene, porque todo va a disco igual. Un broker que guarda en memoria y baja a disco cuando la cola crece se vuelve lento justo entonces. Si un consumidor se atrasa tanto que su *offset* apunta a un segmento borrado, pierde mensajes. El remedio es medir el atraso y alertar con tiempo. El atraso afecta solo a ese consumidor. Por eso se puede leer el log de producción para pruebas sin molestar a nadie. Un consumidor apagado solo deja su *offset*. En un broker clásico, su cola sigue creciendo hasta que alguien la borra.

**Releer.** Consumir no cambia el log. Se puede arrancar una copia del consumidor con los *offsets* de ayer, escribir en otro destino y repetir con código distinto. Eso acerca el log al lote del capítulo 10: entrada que no se toca, salida derivada que se rehace.

En el arnés: elegir log o broker es una `D-n` del SDD, y Kafka entra por la regla de `patrones-datos-ddia.md`. Una idea del arnés, no del libro: una tabla outbox que conserva lo publicado, con una secuencia creciente, ya es un log chico en PostgreSQL. Un consumidor nuevo puede leerla desde el inicio con su propia posición guardada. Esa retención choca con la regla 18 si el *payload* lleva datos personales.

### Mantener sistemas en sincronía

Una escritura en la base también es un evento. El log de replicación es un *stream* de escrituras que el líder produce y los seguidores aplican. Si cada réplica procesa los mismos eventos en el mismo orden, y el proceso es determinista, todas terminan en el mismo estado.

Una aplicación real combina varios sistemas: la base transaccional, una caché, un índice de búsqueda, un almacén analítico. Cada uno guarda su copia. La salida tentadora es la escritura doble (*dual write*): el código escribe en la base, después en el índice y después invalida la caché. El libro muestra dos fallas:

| Falla | Cómo se ve | Qué la evita |
| --- | --- | --- |
| Carrera | Dos clientes cambian el mismo ítem, uno a A y otro a B. La base recibe A y después B. El índice recibe B y después A. La base queda en B, el índice en A, y nadie vio un error. | Un solo líder que fija el orden: el índice sigue a la base. |
| Falla parcial | Una escritura sale bien y la otra no. | Commit atómico entre los dos, que cuesta caro (2PC, `ddia-09-consistencia-y-consenso`). |

Sin un mecanismo de detección de concurrencia, como los vectores de versión, nadie se entera de la carrera. La salida del libro es convertir la base en líder y a los demás sistemas en seguidores de su flujo de cambios.

En el arnés: el outbox en la misma transacción es la forma por defecto de tener una sola fuente ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 2). La escritura doble hacia un broker o una API externa es el hallazgo bloqueante de la norma `datos`. La carrera exige además leer el outbox en el orden de cada agregado. Observación del arnés, no del libro: en PostgreSQL, `NOW()` es la hora de inicio de la transacción. Dos transacciones sobre el mismo pedido pueden quedar con `created_at` al revés del orden de commit. Una secuencia asignada al insertar en el outbox, y un solo relay por clave, conservan ese orden.

### Change data capture

Por décadas, el log de replicación fue un detalle interno de la base, no una interfaz pública. CDC es observar todos los cambios escritos en una base y sacarlos en una forma que otro sistema pueda replicar, idealmente como *stream* en el momento del commit. Los sistemas derivados (índice, caché, almacén) son consumidores de ese flujo. Si aplican los cambios en el mismo orden, quedan iguales a la base. CDC convierte a la base de origen en líder y a los demás en seguidores. Un broker basado en log transporta bien esos cambios, porque conserva el orden.

Se implementa con *triggers* que copian cada cambio a una tabla de cambios, frágiles y caros según el libro, o leyendo el log de replicación, más robusto pero difícil ante cambios de esquema. El libro cita casos a gran escala (Databus de LinkedIn, Wormhole de Facebook, Sherpa de Yahoo!) y herramientas que leen el WAL de PostgreSQL o el binlog de MySQL. CDC suele ser asíncrono: la base no espera a los consumidores para hacer commit. Un consumidor lento no la frena, pero aparecen todos los problemas del retraso de réplica (`ddia-05-replicacion`).

**Snapshot inicial.** Si no se guarda el historial entero, un consumidor nuevo (un índice nuevo, por ejemplo) necesita una copia completa. Esa copia tiene que corresponder a una posición conocida del log de cambios, para saber desde dónde aplicar.

**Compactación de log.** El motor busca registros con la misma clave y conserva solo el último. Un valor nulo (*tombstone*) marca un borrado y elimina la clave en la próxima compactación. El espacio depende del contenido actual, no de cuántas escrituras hubo. Si cada cambio lleva su clave primaria y el valor completo, un consumidor nuevo puede leer el topic compactado desde el *offset* 0 y obtener una copia entera sin otro *snapshot*.

El libro también cita bases que ofrecen flujos de cambios como interfaz de primera clase. En VoltDB, una transacción inserta en una tabla especial que no se consulta. Los consumidores leen esas filas en orden de commit. Observación del arnés: es la misma idea que el outbox.

| | Outbox | CDC |
| --- | --- | --- |
| Qué publica | Un evento de dominio que el código elige | Cada cambio de fila, tal como quedó |
| Quién se entera | El código escribe la fila del outbox | La aplicación no sabe que la capturan |
| Contrato | El servicio lo define y lo versiona (`ddia-04-codificacion-y-evolucion`) | El esquema interno de la tabla se vuelve público |
| Uso en el arnés | Eventos entre servicios, por defecto | Derivar datos propios (índice, caché, analítica) con una `D-n`. `patrones-datos-ddia.md` pone el CDC sobre el WAL en la columna "con Kafka". |

### Event sourcing

*Event sourcing* viene de la comunidad de diseño guiado por el dominio. Como CDC, guarda todos los cambios como un log de eventos. La diferencia es el nivel. En CDC, la aplicación usa la base mutable y el log se extrae abajo, sin que ella lo sepa. En *event sourcing*, la aplicación se construye sobre eventos inmutables. El almacén solo agrega al final, y cada evento dice qué pasó en el dominio, no qué fila cambió.

El ejemplo del libro: guardar "el estudiante canceló su inscripción" expresa la intención. Guardar "se borró una fila de inscripciones y se agregó un motivo en otra tabla" mete supuestos sobre cómo se leerán los datos. Si después aparece una función nueva (ofrecer el cupo al siguiente en la lista de espera), se cuelga del evento que ya existe.

**Estado actual.** El usuario quiere ver el carrito, no la historia del carrito. La aplicación transforma el log en estado para leer. La transformación puede ser cualquier lógica, pero determinista, para que releer dé lo mismo. La compactación cambia. Un evento de CDC trae la versión completa de la fila, así que basta el último por clave. Un evento de dominio expresa una intención, y los posteriores no reemplazan a los anteriores: hace falta toda la historia. Los *snapshots* del estado son solo una optimización de lectura y de recuperación.

**Comandos y eventos.** Lo que llega del usuario es primero un comando, y puede fallar: el nombre de usuario ya está tomado, el asiento ya está reservado. La aplicación lo valida. Si pasa, se vuelve evento: durable, inmutable, un hecho. Si después se cancela la reserva, la cancelación es otro evento. Un consumidor no puede rechazar un evento, porque ya es parte del log y otros pueden haberlo visto. La validación ocurre antes, en forma síncrona: por ejemplo, una transacción serializable que valida y publica de forma atómica. La otra salida es partir en reserva tentativa y confirmación, y validar en un proceso asíncrono.

En el arnés: *event sourcing* no es el modelo por defecto. Entra como `D-n` con su `Descartada:` (tabla mutable más outbox), por el principio de diseño simple del SDD. El paso de comando a evento sí aplica siempre: el AC que crea un evento dice qué validación corre antes y en qué transacción (`ddia-07-transacciones`).

### Estado, streams e inmutabilidad

Todo estado que cambia es el resultado de los eventos que lo cambiaron. Los asientos libres salen de las reservas procesadas. El saldo sale de los créditos y débitos. El libro usa una analogía matemática: el estado es la integral del *stream* en el tiempo, y el *stream* es la derivada del estado. Sus límites: la segunda derivada no parece tener sentido. Si el log de cambios se guarda durable, el estado se puede reproducir. El libro cita a Pat Helland: la verdad es el log, y la base es una caché del último valor de cada registro. La compactación del log tiende el puente entre las dos vistas.

**Por qué eventos inmutables.** Los contadores llevan siglos con libros donde solo se agrega. Un error no se borra: se agrega un asiento que lo compensa, y el erróneo queda para la auditoría. Fuera de las finanzas también sirve. Si un despliegue con errores sobrescribe datos, recuperar es difícil. Con un log inmutable, diagnosticar y recuperar es más fácil. Además se guarda más información: un cliente que agrega un ítem al carrito y lo quita no cambia el pedido, pero ese dato le sirve al análisis.

**Varias vistas desde el mismo log.** Separar el estado mutable del log inmutable permite derivar varias vistas de lectura, como varios consumidores de un mismo *stream*. Una función nueva construye su propia vista desde el log y corre al lado de las existentes, sin tocarlas. El libro dice que correr lo viejo y lo nuevo en paralelo suele ser más fácil que una migración de esquema complicada; cuando lo viejo sobra, se apaga. Separar la forma de escribir de la forma de leer se conoce como *command query responsibility segregation* (CQRS). El debate entre normalizar y desnormalizar pierde fuerza: la vista de lectura puede desnormalizar, porque la traducción desde el log la mantiene consistente. El libro retoma las líneas de tiempo de Twitter como ejemplo de estado de lectura muy desnormalizado.

**Concurrencia.** La mayor desventaja de *event sourcing* y de CDC: los consumidores son asíncronos. El usuario escribe, lee la vista y no ve su escritura. Una salida es actualizar la vista en la misma transacción que agrega el evento. Eso pide guardar log y vista en el mismo almacenamiento, o una transacción distribuida. A la vez, el log simplifica la concurrencia. Si un evento describe completa una acción del usuario, basta una sola escritura atómica. Si el log y el estado se particionan igual, un consumidor de un solo hilo por partición no necesita control de concurrencia: el log fija un orden en serie. Un evento que toca varias particiones queda para el capítulo 12 (`ddia-12-datos-derivados-y-correccion`).

**Límites de la inmutabilidad.** Guardar todo para siempre depende de cuánto cambian los datos. Con muchas actualizaciones y borrados sobre pocos datos, la historia crece demasiado, se fragmenta, y la compactación se vuelve crítica. También hay razones administrativas: leyes de privacidad que exigen borrar los datos de quien cierra su cuenta, información errónea que hay que quitar, una fuga que contener. Agregar un evento "borrado" no basta: hay que reescribir la historia como si el dato nunca hubiera estado. El libro cita la *excision* de Datomic y el *shunning* de Fossil. Borrar de verdad es difícil: el disco escribe en lugares nuevos y los respaldos son inmutables a propósito. Borrar se parece más a dificultar la recuperación que a impedirla.

En el arnés: CQRS y su implementación son de `patrones-datos-ddia.md`. Esta skill agrega el retraso de la vista (regla 13) y la vista que se reconstruye (regla 12). El borrado de datos personales se decide en el SDD antes de guardarlos en un log (regla 18).

### Usos del procesamiento de streams

Con un *stream* se hacen tres cosas: escribirlo en una base, caché o índice; empujarlo a personas (correo, push, tablero en vivo); o procesarlo para producir otros *streams*. El código que procesa se llama operador o *job*. Lee la entrada sin modificarla y escribe la salida en otro lugar, solo agregando. La diferencia con el lote es que el *stream* no termina. No se puede ordenar una entrada infinita, así que no hay join por ordenamiento y mezcla. Y un *job* que corre hace años no puede reiniciarse desde el principio tras una caída.

| Uso | Qué hace | Nota del libro |
| --- | --- | --- |
| Monitoreo | Fraude con tarjetas, trading, máquinas de una fábrica | Patrones y correlaciones sofisticados |
| *Complex event processing* (CEP) | Busca patrones de eventos, como una expresión regular sobre el *stream* | Invierte la base: la consulta se guarda y los eventos pasan por ella |
| Analítica sobre *streams* | Tasas, promedios móviles, comparación con periodos anteriores | Algoritmos probabilísticos (filtro de Bloom, HyperLogLog) ahorran memoria. Son una optimización: procesar *streams* no es inexacto por naturaleza. |
| Vistas materializadas | Mantener caché, índice o estado de *event sourcing* | La ventana llega hasta el inicio del tiempo, salvo lo que la compactación descarta |
| Búsqueda sobre *streams* | Alertas de una búsqueda guardada (un aviso de propiedad nueva que cumple el criterio) | Se guardan las consultas; se pueden indexar las consultas también |
| Paso de mensajes y RPC | Actores entre módulos | No son procesadores de *streams*: manejan concurrencia, hablan uno a uno y de forma efímera, y aceptan ciclos. Muchos no garantizan la entrega tras una caída. |

En el arnés, la mayoría de las features usa los dos primeros destinos: una proyección en la base o una notificación. Un *framework* de procesamiento de *streams* es una `D-n` grande del SDD, no una decisión del implementer.

### Razonar sobre el tiempo

El lote mira la hora guardada en cada evento, no el reloj de la máquina: un año de historia se procesa en minutos, y el resultado es determinista. Muchos *frameworks* de *streams* usan el reloj de la máquina que procesa. Es simple y sirve si el retraso entre que el evento ocurre y que se procesa es despreciable. Se rompe cuando hay atraso.

**Hora del evento frente a hora de proceso.** El atraso viene de colas, fallas de red, contención en el broker, reinicios del consumidor o reproceso después de corregir un error. El retraso también desordena. Un usuario hace dos pedidos web, atendidos por los servidores A y B, y el evento de B llega antes al broker. El libro usa una analogía con las películas de Star Wars, atribuida a Kostas Kloudas, de la comunidad Flink: el número de episodio es la hora del evento y la fecha en que viste la película es la hora de proceso. Mezclar las dos da datos malos. Si un medidor de pedidos por segundo se redespliega y procesa un minuto atrasado de golpe, medido por hora de proceso parece un pico que no existió.

**Cuándo está lista una ventana.** Con ventanas por hora del evento nunca se sabe si llegó todo. Al contar por minuto, ¿cuándo se cierra el minuto 37? Siempre puede llegar un rezagado que quedó retenido en otra máquina. El libro da dos opciones: ignorarlo, contar los descartados como métrica y alertar si crecen; o publicar una corrección de la ventana, quizá retirando el valor anterior. A veces un mensaje especial dice que ya no vendrán eventos anteriores a cierta hora. Con varios productores, el consumidor tiene que seguir a cada uno.

**De quién es el reloj.** Una app móvil sin conexión guarda eventos y los envía horas o días después. La hora del dispositivo dice cuándo actuó el usuario, pero ese reloj no es confiable. La hora del servidor es confiable, pero dice cuándo llegó. El libro propone guardar tres marcas: ocurrió (reloj del dispositivo), se envió (reloj del dispositivo) y llegó (reloj del servidor). La diferencia entre la tercera y la segunda estima el desfase del reloj del dispositivo. Supone que la red tarda poco frente a la precisión pedida y que el desfase no cambió entre el evento y el envío. El lote tiene el mismo problema: el *stream* solo lo hace más visible.

| Ventana | Cómo agrupa | Ejemplo del libro |
| --- | --- | --- |
| Fija (*tumbling*) | Largo fijo; cada evento cae en una sola | De 10:03:00 a 10:03:59, luego de 10:04:00 a 10:04:59. Se redondea la hora hacia abajo al minuto. |
| Con salto (*hopping*) | Largo fijo, con solape para suavizar | 5 minutos con salto de 1: de 10:03:00 a 10:07:59, luego de 10:04:00 a 10:08:59. Se arma juntando ventanas fijas de 1 minuto. |
| Deslizante (*sliding*) | Eventos a menos de cierto intervalo entre sí | Con 5 minutos, 10:03:39 y 10:08:12 caen juntos. Las ventanas fijas o con salto los separarían. |
| De sesión | Sin largo fijo; termina tras un tiempo sin actividad del usuario | Cierra después de 30 minutos sin eventos |

En el arnés: un AC que agrega por tiempo nombra la ventana, su largo, la hora que usa y el trato del rezagado. Su test manda eventos fuera de orden y uno atrasado.

### Joins de streams

Un *stream* puede traer eventos nuevos en cualquier momento, y eso complica el join. El libro distingue tres tipos.

| Tipo | Entradas | Estado que guarda el procesador | Ejemplo del libro |
| --- | --- | --- | --- |
| *Stream-stream* (con ventana) | Dos flujos de actividad | Los eventos de la última ventana, indexados por la clave común | Búsqueda y clic de la misma sesión, a menos de una hora |
| *Stream*-tabla (enriquecer) | Actividad y el log de cambios de una tabla | Una copia local de la tabla, al día por CDC | Eventos de actividad con el perfil del usuario |
| Tabla-tabla (vista materializada) | Dos logs de cambios | El estado actual de cada lado | Línea de tiempo por usuario: mensajes nuevos y seguidores |

En el join *stream-stream*, el clic puede no llegar nunca, llegar días después o llegar antes que la búsqueda. Meter los datos de la búsqueda dentro del clic no equivale al join: solo cuenta las búsquedas con clic. Si la búsqueda vence sin clic, se emite que no hubo clic.

En el enriquecimiento, consultar una base remota por cada evento es lento y puede sobrecargarla. La alternativa es una copia local (tabla hash en memoria o índice en disco), mantenida al día por el log de cambios. El lado de la tabla usa una ventana que llega hasta el inicio del tiempo, y la versión nueva reemplaza a la vieja.

En el join tabla-tabla, el procesador mantiene la vista de una consulta que une dos tablas. Una nota al pie del libro lo lee con la regla del producto: un cambio en los mensajes se une con los seguidores actuales, y un cambio en los seguidores con los mensajes actuales.

**Dependencia del tiempo.** Los tres guardan estado de una entrada y lo consultan con la otra. El orden de los eventos que mantienen el estado importa: no es lo mismo seguir y dejar de seguir que al revés. Entre *streams* o particiones distintas no hay orden garantizado. Si el usuario cambia su perfil, ¿qué eventos se unen con el perfil viejo? El ejemplo del libro: una factura lleva la tasa de impuesto vigente el día de la venta, que puede no ser la actual si se reprocesa historia. Sin orden entre *streams*, el join no es determinista: correrlo otra vez puede dar otro resultado. En los almacenes de datos esto se llama *slowly changing dimension*. Se resuelve dando un id a cada versión del registro unido, y la factura guarda el id de la tasa que usó. El join se vuelve determinista, pero la compactación ya no sirve: hay que guardar todas las versiones.

En el arnés: el cobro, el folio y el precio aplicados guardan el id de la versión de la regla que usaron (regla 15). La consulta remota por evento es N+1 y es de la norma `rendimiento`.

### Tolerancia a fallas

En el lote, una tarea que falla se reinicia y su salida parcial se descarta. El resultado es como si cada registro se procesara una vez: *exactly-once*, que el libro prefiere llamar *effectively-once*. En un *stream* no se puede esperar a que la tarea termine para mostrar la salida, porque no termina nunca.

**Microlotes y puntos de control.** Una salida es partir el *stream* en lotes chicos. Spark Streaming usa lotes de alrededor de un segundo, un compromiso entre el costo de coordinar lotes chicos y el retraso de los grandes. El microlote impone una ventana fija del tamaño del lote, por hora de proceso. La variante de Flink guarda puntos de control del estado cada tanto, disparados por barreras dentro del *stream*. Tras una caída, retoma desde el último y descarta la salida posterior. Las dos dan *exactly-once* dentro del *framework*. En cuanto la salida sale de él (una escritura en una base, un mensaje a otro broker, un correo), no se puede descartar: reiniciar repite el efecto.

**Commit atómico.** Para parecer *exactly-once*, todos los efectos de procesar un evento ocurren si y solo si el proceso tuvo éxito: los mensajes de salida, las escrituras, el cambio de estado y el acuse de la entrada, incluido mover el *offset*. El libro cita implementaciones que lo hacen dentro del *framework* (Google Cloud Dataflow, VoltDB, y planes para Kafka). No cruzan tecnologías distintas como XA, y reparten el costo entre varios mensajes por transacción.

**Idempotencia.** La otra salida es que repetir no cambie nada. Fijar una clave a un valor es idempotente. Incrementar un contador no lo es. Una operación que no lo es se vuelve idempotente con un dato extra: guardar con el valor el *offset* del mensaje que lo escribió, y no aplicar lo que ya se aplicó. El libro pone tres condiciones: la reentrega trae los mismos mensajes en el mismo orden (un log lo cumple), el proceso es determinista y ningún otro nodo actualiza el mismo valor a la vez. Al pasar el trabajo de un nodo a otro puede hacer falta *fencing* (`ddia-08-problemas-distribuidos`), por si el nodo que se creía muerto sigue vivo.

La forma que toma en el arnés, con PostgreSQL y un consumidor de cualquier broker (aplicación del arnés, no código del libro):

```sql
BEGIN;
INSERT INTO eventos_procesados (consumidor, evento_id)
VALUES ('stock', $1) ON CONFLICT DO NOTHING;
-- 0 filas insertadas: ya se aplico. ROLLBACK y acusa.
UPDATE stock SET reservado = reservado + $2 WHERE sku = $3;
COMMIT;
-- recien ahora: acuse al broker o commit del offset
```

El incremento queda protegido porque el id del evento y el efecto entran en la misma transacción. El `evento_id` es el `id` de la fila del outbox que lo originó.

**Reconstruir el estado.** Todo procesador con estado (contadores de ventana, tablas para joins) tiene que recuperarlo tras una caída. Puede vivir en una base remota replicada, lenta si se consulta por cada mensaje. Puede vivir en el procesador y replicarse cada tanto: Flink guarda *snapshots* en almacenamiento durable; Samza y Kafka Streams mandan los cambios a un topic compactado, como un CDC del estado. O puede rehacerse desde la entrada: una ventana corta se relee, y una copia local mantenida por CDC se rehace desde el log compactado. El libro no da un ganador: depende de la red y del disco disponibles.

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | Sistema de registro y sistemas derivados. Una `D-n` por flujo de eventos: transporte, política ante consumidor lento, qué se pierde si un nodo cae, clave de partición, retención y relectura. Borrado de datos personales en logs. *Event sourcing* solo con `D-n`. |
| Implementer | Outbox en la misma transacción, leído en orden por agregado. Consumidor idempotente con el id del evento en la misma transacción que el efecto. Acuse después del commit. Efecto externo con clave de idempotencia. Hora del evento en ventanas y versión vigente en joins. Vista reconstruible. Métrica de atraso. |
| Revisor | No la lista como paso propio. Con la norma `datos` en `si`, lee esta checklist. La severidad sale del registro de normas. |

### Conflictos cerrados

* Log particionado por orden y relectura (libro) frente a "sin Kafka salvo volumen real" (`patrones-datos-ddia.md`, sección 7). Gana el arnés: por defecto, outbox más worker. El libro aporta los motivos que una `D-n` puede citar para pedir un log, como releer o tener varios consumidores. No reabre la regla.
* *Exactly-once* del *framework* frente al efecto externo. Gana la idempotencia en el destino. El punto de control no deshace un correo ni un cobro.
* *Event sourcing* como modelo frente a tabla mutable más outbox. Gana la tabla más outbox por defecto, por el principio de diseño simple del SDD. *Event sourcing* entra con `D-n` y `Descartada:`.
* Vista nueva en paralelo a la vieja (libro) frente a Expand-Contract (`patrones-datos-ddia.md`, sección 6). No chocan. Expand-Contract rige el esquema del sistema de registro. Una vista derivada se rehace al lado y la vieja se apaga.
* CDC sobre el log de la base frente a outbox. Gana el outbox para eventos entre servicios: el contrato es un hecho del dominio y no expone el esquema interno. CDC queda para derivar datos propios, con `D-n`.
* Inmutabilidad del log frente al borrado que pide la ley o el usuario. Gana el borrado. El SDD lo resuelve antes de guardar datos personales en un log o en el outbox.
* Síncrono o asíncrono. Este capítulo no elige: describe cómo funciona lo asíncrono una vez elegido. La elección es de [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) y del punto 9 de `## Datos e integraciones` del SDD: síncrono por defecto.
* Carrera de la escritura doble hacia una caché o un índice propio. El registro nombra como bloqueante la escritura doble hacia un broker o una API externa. Si el segundo destino no es ninguno de los dos, el revisor la anota en `## Observaciones` con la carrera explicada. No inventa severidad.
