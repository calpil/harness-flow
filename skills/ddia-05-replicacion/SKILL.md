---
name: ddia-05-replicacion
description: "Usar en harness-flow al redactar el SDD (rol producto) o al implementar (rol implementer) cuando el cambio lee de una replica o disena replicacion: replica de lectura, retraso de replica, leer lo propio, lecturas monotonas, failover y RPO, varios lideres, conflictos de escritura y quorums. Designing Data-Intensive Applications (Kleppmann), capitulo 5."
---

# Replicación (DDIA, cap. 5)

Esta skill decide qué pasa cuando los datos tienen más de una copia: qué lectura puede ir a una réplica, qué promete un AC cuando el usuario debe ver lo que acaba de guardar, qué deja el SDD sobre failover y pérdida aceptada, y cuándo entra una configuración con varios líderes o sin líder. La usa el rol producto al escribir el SDD y el implementer al enrutar lecturas y escrituras. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD: `## Datos e integraciones`, `## Decisiones`, `## Riesgos`) e implementer.

Disparadores:

- El SDD agrega una réplica de lectura, un standby de alta disponibilidad o una segunda región para la base.
- El SDD tiene que fijar cuántos datos confirmados se pueden perder si cae el primario (RPO) y cuánto dura el corte (RTO).
- Vas a mandar una consulta a una conexión de solo lectura, a un pool de lectura o a una réplica.
- Un AC dice que el usuario ve lo que acaba de guardar, y esa lectura puede salir de una copia que se llena después.
- La lectura sale de una proyección, un caché o un índice que se actualiza de forma asíncrona. El problema del retraso es el mismo (extensión del arnés, no del libro).
- El PRD pide operación offline, sincronización entre dispositivos, edición colaborativa o escritura en más de una región.
- Vas a resolver dos escrituras concurrentes: "gana la última", fusión, o mostrarle el conflicto al usuario.
- Un id autoincremental de la base sale hacia otro almacén: un caché, un índice de búsqueda, otro servicio, una URL.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Outbox, Idempotency-Key, OCC con `version`, CQRS, Expand-Contract, "sin Kafka salvo volumen real" | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Repartir datos que no caben en una máquina, enrutar la petición a su partición | `ddia-06-particionado` |
| Aislamiento, lost update, write skew (dos reservas de la misma sala) | `ddia-07-transacciones` |
| Relojes, timeouts, nodo que se cree líder, fencing | `ddia-08-problemas-distribuidos` |
| Linealizabilidad, consenso, elección segura de líder, orden causal | `ddia-09-consistencia-y-consenso` |
| Change data capture y logs de eventos | `ddia-11-procesamiento-de-streams` |
| WAL, B-tree, LSM-tree | `ddia-03-almacenamiento-e-indices` |
| Formato del log entre versiones, compatibilidad hacia atrás y hacia adelante | `ddia-04-codificacion-y-evolucion` |
| Base por servicio, síncrono frente a asíncrono entre servicios, timeouts y circuit breaker | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Un dato que llega a otro usuario, control de acceso | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Orden de magnitud de la carga de lectura | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| No-objetivos y documentos de diseño | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) |

## Reglas del paso

1. Una réplica de lectura entra con una `D-n`: qué consultas van a ella, por qué el primario no basta y qué se descartó (primario más grande, caché). (cap. 5)
2. Trata la réplica de lectura como asíncrona y con retraso sin tope, salvo que la documentación del proveedor diga otra cosa. No escribas código que cuente con "menos de un segundo". (cap. 5)
3. El SDD dice qué lecturas toleran datos viejos y cuáles no. La pantalla que muestra lo que el usuario acaba de escribir no los tolera. (cap. 5)
4. Una lectura que sigue a una escritura del mismo usuario va al primario, o a una réplica que ya aplicó esa escritura. Compara posiciones del log, no relojes. (cap. 5)
5. Si el usuario debe ver su propia escritura, el AC lo dice: lectura inmediata, sin espera ni reintento. Si vale también desde otro dispositivo, el AC lo dice. (cap. 5)
6. Las lecturas de una misma sesión van siempre a la misma réplica o al primario. No repartas al azar petición por petición. (cap. 5)
7. Lo que tiene orden causal (una pregunta y su respuesta, un pedido y su pago) se lee de una sola fuente ordenada. (cap. 5)
8. El SDD fija el RPO, el RTO, si el failover es automático o manual y quién lo dispara. Con réplica asíncrona, una escritura confirmada al cliente se puede perder. (cap. 5)
9. La app no promueve réplicas ni decide quién es líder. Usa el failover del servicio gestionado y se conecta por el nombre del servicio, no por la IP de un nodo. (cap. 5)
10. Un id que sale de la base hacia otro almacén tiene que sobrevivir a un failover. Genéralo en la aplicación (UUID), o declara en el SDD qué pasa si la fila se pierde y el id se vuelve a asignar. (cap. 5)
11. Hacia otro sistema copia filas o eventos con los valores ya calculados. No reenvíes sentencias que se vuelven a ejecutar con `now()`, `random()` o en otro orden. (cap. 5)
12. Replicación por trigger o escrita a mano entre dos bases: solo con una `D-n` que descarte la réplica nativa y el Outbox. (cap. 5)
13. Varios líderes (dos regiones que escriben, clientes offline, edición colaborativa) entran solo con un `O-n` del PRD que lo pida y una `D-n` con la estrategia de conflictos. (cap. 5)
14. Evita el conflicto antes de resolverlo: todas las escrituras de un registro pasan por el mismo líder. (cap. 5)
15. No uses "gana la última" (*last write wins*, LWW) para un saldo, un pedido, un stock o una reserva. Sirve para un caché o para una clave que se escribe una sola vez. (cap. 5)
16. Una fusión de valores concurrentes converge (todas las copias llegan al mismo valor) y conserva los borrados con una marca (*tombstone*). Lleva un test de ese caso. (cap. 5)
17. Con un almacén sin líder, el SDD fija `n`, `w` y `r`, y no toma `w + r > n` como garantía de leer lo último. (cap. 5)
18. El SDD nombra la métrica de retraso de réplica, su umbral y su alerta. El código que enruta lecturas deja fuera la réplica que pasa el umbral. (cap. 5)

## Checklist

Úsala sobre el SDD, el spec y el diff. Un hallazgo cae en la norma `datos` solo si es uno de los del registro (`scripts/normas.py`). Aquí los que más aparecen son el update concurrente sin control y la mutación no idempotente con reintentos declarados. Lo demás va a `## Observaciones` como menor, salvo que sea de otra norma.

### Dónde se lee (cap. 5)

- [ ] ¿El SDD tiene una `D-n` que dice qué consultas van a la réplica y cuáles al primario, con su `Descartada:`?
- [ ] ¿La `D-n` dice cuánto retraso tolera cada lectura que va a la réplica?
- [ ] ¿El diff manda a la réplica alguna lectura que el SDD no listó?
- [ ] ¿Alguna lectura que decide una escritura (el saldo antes de cobrar, el stock antes de reservar) sale de la réplica? Debe salir del primario, dentro de la transacción.
- [ ] ¿Las escrituras van solo por la conexión del primario?

### Leer lo propio, lecturas monótonas y prefijo (cap. 5)

- [ ] ¿Cada AC de "el usuario ve lo que guardó" nombra la costura y pide la lectura inmediata, sin espera ni reintento?
- [ ] ¿Esa lectura va al primario, o a una réplica que ya aplicó la escritura según la posición del log?
- [ ] Si la regla es "leer del primario un rato después de escribir", ¿el rato tiene número y va junto con un tope de retraso?
- [ ] Si el usuario usa varios dispositivos, ¿la marca de su última escritura vive en el servidor y no en un solo cliente?
- [ ] ¿Las lecturas sucesivas de una pantalla (refrescar, paginar) van a la misma copia, o un dato puede aparecer y desaparecer?
- [ ] ¿Lo que tiene orden causal se lee de una sola fuente, o la respuesta puede verse antes que la pregunta?
- [ ] ¿Hay un test que demuestre la ruta de la lectura y no solo el dato? Con una sola base en el entorno de test, el AC pasa aunque la ruta esté mal.

### Síncrona, asíncrona y durabilidad (cap. 5)

- [ ] ¿El SDD dice si la réplica y el standby son síncronos o asíncronos, con la fuente (documentación del proveedor, configuración)?
- [ ] ¿El SDD declara el RPO: cuántas escrituras confirmadas se pueden perder si cae el primario?
- [ ] ¿El negocio acepta ese RPO para lo que se guarda (un cobro, un folio emitido)? ¿Lo dicen el PRD o el SDD?
- [ ] Si el Outbox ya publicó el evento de una fila que el failover pierde, ¿qué hace quien lo consumió? ¿El SDD lo dice?
- [ ] ¿Alguna configuración vuelve síncronas todas las réplicas, de modo que una sola caída frena todas las escrituras?

### Failover (cap. 5)

- [ ] ¿El SDD dice si el failover es automático o manual, quién lo dispara y cuánto dura (RTO)?
- [ ] ¿La app se conecta por un nombre de servicio que sigue al nuevo primario, y no por la IP de un nodo?
- [ ] ¿Qué recibe el cliente durante el failover? ¿Es un error que puede reintentar, y la mutación es idempotente? (norma `datos` si el spec declara reintentos)
- [ ] ¿Algún proceso de la app decide por su cuenta que el líder murió y promueve otro? Eso abre la puerta a dos líderes.
- [ ] ¿Un id autoincremental sale hacia un caché, un índice, otro servicio o una URL? Si un failover lo reusa, ¿un usuario puede ver datos de otro? (norma `seguridad` si pasa)

### Log de replicación y copias hacia otros sistemas (cap. 5)

- [ ] ¿Se copian filas o eventos con los valores ya calculados, y no sentencias que otro sistema vuelve a ejecutar?
- [ ] ¿Hay `now()`, `random()` o un `UPDATE ... WHERE` que depende del orden en algo que otro sistema reejecuta?
- [ ] ¿Hay triggers que copian datos a otra tabla o a otra base? ¿Una `D-n` descarta la réplica nativa y el Outbox?
- [ ] ¿Toda tabla nueva tiene clave primaria? El log por filas la necesita para identificar la fila que cambió.
- [ ] Si el SDD planea subir de versión mayor la base, ¿dice si hay corte o si migra con replicación lógica?

### Varios líderes y conflictos (cap. 5)

- [ ] ¿Un `O-n` del PRD pide offline, sincronización entre dispositivos, edición colaborativa o escritura en dos regiones? Si no, ¿por qué hay más de un líder?
- [ ] ¿La `D-n` dice cómo se evita el conflicto (un líder por registro, la región de origen del usuario) y qué pasa cuando ese líder cambia?
- [ ] ¿La resolución converge: todas las copias terminan con el mismo valor?
- [ ] ¿Se usa "gana la última" para un dato que no se puede perder?
- [ ] ¿La fusión conserva los borrados? ¿Hay un test donde un elemento borrado en una copia no reaparece?
- [ ] ¿El conflicto que no es de un campo (dos reservas de la misma sala hechas en dos líderes) tiene dueño? (`ddia-07-transacciones`)
- [ ] ¿Hay un `UPDATE` sin `version` sobre una entidad con dos escritores? Es "gana la última" por orden de llegada. (norma `datos`, OCC)

### Sin líder y quórums (cap. 5)

- [ ] ¿El SDD fija `n`, `w` y `r`, y dice cuántos nodos caídos tolera?
- [ ] ¿El código trata "quórum no alcanzado" como fallo y no como éxito parcial?
- [ ] ¿Alguna lógica supone que `w + r > n` garantiza leer lo último? ¿El quórum laxo está activo?
- [ ] ¿Una escritura reportada como fallida puede aparecer después en las lecturas? ¿El código lo soporta?
- [ ] ¿Las escrituras concurrentes sobre una misma clave se detectan con versiones, y no se pisan por reloj?

### Vigilar el retraso (cap. 5)

- [ ] ¿El SDD nombra la métrica de retraso de réplica, su umbral y quién recibe la alerta?
- [ ] ¿El enrutador de lecturas deja fuera la réplica que pasa el umbral, también la recién creada que aún no se pone al día?
- [ ] Si el retraso sube a minutos u horas, ¿qué ve el usuario? ¿El SDD contestó esa pregunta?

## Capítulo 5 — Replicación

### Parte II: datos en varias máquinas

La Parte II del libro pasa de una máquina a varias. Da tres motivos para repartir una base: la carga crece más de lo que una máquina aguanta, el sistema debe seguir si una máquina cae, y los usuarios están lejos unos de otros.

Hay tres arquitecturas. Con memoria compartida se compra una máquina más grande (escalar en vertical). Su costo crece más rápido que su capacidad, y una máquina del doble no aguanta el doble de carga por sus cuellos de botella. Además vive en un solo lugar. Con disco compartido, varias máquinas usan los mismos discos por una red rápida. La contención y los bloqueos limitan cuánto escala. En *shared-nothing* (escalar en horizontal), cada nodo tiene su CPU, su memoria y su disco, y la coordinación va por software sobre una red común. No pide hardware especial. Permite repartir datos entre regiones, algo que la nube pone al alcance de empresas chicas.

El libro elige *shared-nothing* no por ser siempre la mejor, sino porque es la que más cuidado le pide a quien escribe la aplicación: la base no puede esconderle sus límites. Tiene costo: más complejidad y, a veces, modelos de datos menos expresivos. Un programa simple de un solo hilo puede rendir más que un clúster de más de 100 núcleos (McSherry, Isard y Murray, 2015).

Los datos se reparten de dos formas. La replicación guarda la misma copia en varios nodos: da redundancia y puede dar rendimiento. El particionado (*sharding*) parte una base grande en pedazos y asigna cada uno a un nodo (`ddia-06-particionado`). Son mecanismos distintos y suelen ir juntos.

En el arnés: PostgreSQL con un primario es el punto de partida. La sección 7 de `patrones-datos-ddia.md` ya pone "escalar en vertical o réplicas de lectura" antes de distribuir. Esta parte del libro dice el precio de cada paso hacia afuera: cada copia agrega un modo de fallo que la app tiene que tratar, y la `D-n` lo nombra.

### Para qué se replica

El capítulo supone que los datos caben enteros en cada máquina. Si nunca cambiaran, replicar sería copiar una vez. Toda la dificultad está en propagar los cambios. Hay tres algoritmos: un líder, varios líderes y sin líder. Casi toda base distribuida usa uno de ellos. Los principios vienen de los años setenta, porque los límites de la red no cambiaron.

| Motivo | Lo que compra | En el arnés |
| --- | --- | --- |
| Disponibilidad | Otra copia sigue si cae una | Standby de alta disponibilidad del servicio gestionado. `D-n` con RPO y RTO. |
| Escala de lectura | Más nodos sirven consultas | Réplica de lectura. `D-n` con las lecturas que admiten datos viejos. |
| Latencia | Una copia cerca del usuario | Segunda región. Casi siempre un `NO-n`. |
| Operación desconectada | El cliente sigue sin red | Pregunta 3 del `## Contexto` del SDD (offline o sincronización). |

En el arnés: la `D-n` de replicación dice cuál de estos motivos la justifica. Una réplica sin motivo nombrado es un modo de fallo gratis.

### Líder y seguidores

Cada nodo con una copia es una réplica. En la replicación con *leader* (líder), una réplica recibe todas las escrituras, las aplica y manda el cambio a las demás, los *followers* (seguidores), por un log de replicación. Cada seguidor aplica los cambios en el mismo orden que el líder. Se lee de cualquiera. Se escribe solo en el líder. PostgreSQL lo trae desde la versión 9.0, y también lo usan brokers de mensajes. En la jerga de PostgreSQL, un *hot standby* acepta lecturas y un *warm standby* solo aplica cambios.

En el arnés: la réplica de lectura de PostgreSQL gestionado es un seguidor que acepta lecturas. Toda escritura va al primario. El repositorio tiene dos conexiones, y el caso de uso elige cuál usa: no lo decide una capa genérica que no sabe qué lectura tolera datos viejos.

### Síncrona frente a asíncrona

Con replicación síncrona, el líder espera que el seguidor confirme antes de responder al cliente. Con asíncrona, manda el cambio y no espera. Lo normal es que un seguidor aplique el cambio en menos de un segundo, pero nada lo garantiza. Puede atrasarse minutos si se recupera de una caída, si el sistema está cerca de su capacidad o si la red falla.

| Modo | Gana | Pierde |
| --- | --- | --- |
| Síncrono | El seguidor tiene la copia al día. Si el líder cae, el dato está. | Si el seguidor no responde, se bloquean todas las escrituras. |
| Semisíncrono | Un seguidor síncrono y el resto asíncrono. Si el síncrono falla, otro toma su lugar. El dato está al menos en dos nodos. | Algo de latencia en cada escritura. |
| Asíncrono | El líder sigue escribiendo aunque todos los seguidores se atrasen. | Si el líder cae sin recuperarse, se pierde lo no replicado. Una escritura confirmada no es durable. |

Hacer síncronos a todos los seguidores no sirve: la caída de cualquiera frena el sistema. La replicación asíncrona se usa mucho pese a debilitar la durabilidad, sobre todo con muchos seguidores o lejos entre sí. El libro menciona la replicación en cadena como variante síncrona que no pierde datos y rinde bien, y deja para el capítulo 9 el vínculo con el consenso.

En el arnés: en PostgreSQL (ejemplo nuestro, no del libro), `synchronous_standby_names = 'FIRST 1 (s1, s2)'` es el semisíncrono del libro, y `synchronous_commit = remote_apply` hace que el commit espere hasta que el standby síncrono aplique la transacción. En un servicio gestionado, el modo lo fija el proveedor: el SDD lo copia de su documentación, no lo supone. La `D-n` escribe el modo y el RPO que resulta.

### Agregar seguidores

Copiar los archivos de la base no basta: mientras se copian, la base cambia y la copia mezcla momentos distintos. Bloquear las escrituras va contra la disponibilidad. El método sin corte tiene cuatro pasos: una instantánea consistente sin bloquear toda la base, la copia al nodo nuevo, el pedido de todos los cambios desde la posición exacta de la instantánea en el log (en PostgreSQL, el *log sequence number*, LSN), y la aplicación de lo atrasado hasta ponerse al día.

En el arnés: el servicio gestionado lo hace. Lo que importa al SDD y al código: una réplica nueva tiene un retraso grande hasta ponerse al día. El enrutador no le manda lecturas mientras pasa el umbral de retraso.

### Caída de un nodo y failover

Un nodo cae por un fallo o por mantenimiento, como reiniciar para un parche del kernel. Si un seguidor cae, se recupera solo: su log dice cuál fue el último cambio aplicado y le pide al líder lo que falta.

Si cae el líder, hay *failover*: se promueve un seguidor, los clientes escriben al nuevo líder y los demás seguidores lo siguen. Puede ser manual o automático. El automático tiene tres pasos. Detecta la caída, casi siempre por timeout (el libro da 30 segundos como ejemplo). Elige al nuevo líder, por mayoría o por un nodo controlador; el mejor candidato es el seguidor más al día. Reconfigura el sistema, y si el líder viejo vuelve, tiene que aceptar que ya no lo es.

El failover falla de varias formas:

* Con replicación asíncrona, el nuevo líder puede no tener las últimas escrituras del viejo. Lo común es descartarlas, y eso rompe lo que el cliente creía confirmado.
* Descartar es peor si otro almacén se coordina con la base. En un incidente de GitHub que el libro cita, se promovió un seguidor atrasado de MySQL. Su contador autoincremental iba por detrás del líder viejo y reasignó claves primarias ya usadas. Esas claves también vivían en Redis: los dos almacenes quedaron inconsistentes y datos privados llegaron a usuarios equivocados.
* Dos nodos pueden creerse líderes a la vez (*split brain*). Si ambos aceptan escrituras sin resolver conflictos, se pierden o corrompen datos. Algunos sistemas apagan un nodo cuando detectan dos líderes (*fencing*, o STONITH), pero mal diseñado puede apagar los dos.
* El timeout tiene dos costos. Largo, la recuperación tarda. Corto, un pico de carga o un retraso de red dispara un failover innecesario, que empeora un sistema que ya sufría.

Por eso algunos equipos prefieren el failover manual aunque el software lo haga solo.

| Problema | Qué deja el SDD | Qué hace el código |
| --- | --- | --- |
| Escrituras perdidas | El RPO y qué hace el negocio con lo confirmado y perdido | Reintenta con idempotencia (`patrones-datos-ddia.md`, sección 3) |
| Id reasignado | Ids generados por la aplicación, o la declaración del riesgo | UUID en las filas cuyo id sale de la base |
| Dos líderes | Failover del servicio gestionado, nunca de la app | Ningún proceso de la app promueve un nodo |
| Timeout | El RTO y quién decide | Reconecta por nombre de servicio. Los timeouts entre servicios son de Newman. |

En el arnés, una inferencia que el libro no hace pero que sale de su aviso: el Outbox (`patrones-datos-ddia.md`, sección 2) hace atómicas la fila y el evento dentro de una base, no durables frente a un failover asíncrono. El relay puede publicar el evento de una fila que el nuevo primario no tiene. Lo mismo vale para una `Idempotency-Key` perdida: un reintento vuelve a ejecutar el efecto. El SDD elige: standby síncrono para esa base, o consumidores que toleran un evento cuya entidad no existe, y lo escribe en `## Riesgos`.

### Cómo viaja el log de replicación

| Método | Cómo funciona | Dónde se rompe | En el arnés |
| --- | --- | --- | --- |
| Por sentencia | El líder reenvía cada `INSERT`, `UPDATE` y `DELETE`, y el seguidor la ejecuta. | `NOW()` y `RAND()` dan otro valor en cada réplica. Un autoincremental o un `UPDATE ... WHERE` dependen del orden. Un trigger puede tener otro efecto. Hay demasiados bordes. | No reenvíes sentencias a otro sistema. El payload del Outbox lleva valores ya calculados. |
| WAL | El líder manda su *write-ahead log*: qué bytes cambiaron en qué bloque. | Atado al motor. Líder y seguidor suelen necesitar la misma versión, y subir de versión pide corte. | Es la réplica física de PostgreSQL. Para subir de versión mayor, el SDD dice si hay corte. |
| Lógico, por fila | Registros por fila: el insert con todas sus columnas, el delete con la clave primaria, el update con la clave y lo nuevo, y una marca de commit. | Pocas cosas. Una tabla sin clave primaria obliga a registrar todos los valores viejos. | Toda tabla lleva clave primaria. El CDC de la sección 7 de `patrones-datos-ddia.md` lee este tipo de log. |
| Por trigger | Un trigger anota el cambio en otra tabla y un proceso externo lo lee y lo aplica. | Más carga y más errores que la replicación nativa. | Solo con `D-n`. El Outbox se le parece, pero lo escribe el caso de uso a la vista y no un trigger oculto (comparación nuestra). |

El log por sentencia se usó en MySQL antes de la versión 5.1. Cuando salió el libro, MySQL ya pasaba por defecto al log por fila si la sentencia no era determinista. El log lógico, al separarse del motor, permite que líder y seguidor corran versiones distintas, y que una actualización sin corte suba primero los seguidores y luego haga failover. También es fácil de leer para un sistema externo: es el *change data capture* (`ddia-11-procesamiento-de-streams`).

En el arnés: lo que copia la app hacia otro sistema son hechos con valores fijos, no órdenes que el otro vuelve a calcular.

### El retraso de réplica

Con un solo líder, todas las escrituras pasan por un nodo, pero las lecturas pueden ir a cualquiera. Si la carga es casi toda de lectura, sirve agregar seguidores y repartir. Eso solo funciona con replicación asíncrona: con todos síncronos, cualquier caída frena las escrituras, y con más nodos es más probable que alguno esté caído.

Leer de un seguidor asíncrono puede dar datos viejos. Si se deja de escribir y se espera, los seguidores alcanzan al líder: es la *eventual consistency* (consistencia eventual). El término lo acuñaron Terry y otros y lo popularizó Werner Vogels. No es solo de NoSQL: una base relacional con seguidores asíncronos se comporta igual. "Eventual" no tiene tope. El retraso suele ser una fracción de segundo, pero cerca de la capacidad o con la red mal sube a segundos o minutos. Ahí aparecen tres anomalías.

En el arnés: cualquier copia que se llena de forma asíncrona tiene el mismo retraso: la réplica, la proyección de CQRS, el caché que se invalida por evento, el índice de búsqueda (extensión nuestra). Las tres anomalías que siguen aplican a todas.

### Leer lo propio

El usuario guarda algo y lo vuelve a mirar. La escritura fue al líder. La lectura fue a un seguidor que aún no la tiene. Para el usuario, su dato se perdió. La garantía que lo evita es *read-after-write consistency* o *read-your-writes*: el usuario siempre ve lo que él mismo guardó. No promete nada sobre lo que guardan otros.

| Técnica del libro | Cuándo sirve | En el arnés |
| --- | --- | --- |
| Leer del líder lo que el usuario puede haber modificado | Cuando se sabe sin consultar. El perfil propio se lee del líder y el ajeno de un seguidor. | El caso de uso elige la conexión. Es la opción por defecto. |
| Leer del líder durante un rato tras la última escritura (el libro da un minuto) | Cuando casi todo es editable por el usuario | Solo junto con un tope de retraso. Sin tope es una apuesta. |
| No consultar seguidores con más de un minuto de retraso | Cuando se mide el retraso de cada seguidor | El enrutador mira la métrica de retraso. |
| El cliente recuerda la marca de su última escritura y la réplica debe estar al menos ahí | Lectura desde réplica sin perder la garantía | La marca es el LSN, no la hora. Con reloj, la sincronización de relojes pasa a ser crítica (`ddia-08-problemas-distribuidos`). |
| Con varios centros de datos, la lectura que va al líder se enruta a su centro | Réplicas en varias regiones | Casi siempre un `NO-n`. |

Con varios dispositivos se complica: el código de un dispositivo no sabe qué escribió el otro, así que la marca tiene que vivir en el servidor. Y si hay varios centros de datos, los dos dispositivos pueden llegar a centros distintos.

En PostgreSQL, la marca por LSN se ve así (ejemplo nuestro):

```sql
-- en el primario, tras el COMMIT de la escritura: guardar en la sesión del usuario
SELECT pg_current_wal_lsn();
-- en la réplica, antes de servir la lectura: si da falso, leer del primario
SELECT pg_last_wal_replay_lsn() >= $1::pg_lsn;
```

En el arnés, el AC dice la garantía sin nombrar el mecanismo: `AC-2 [costura: endpoint]: Tras crear el pedido (201), el mismo usuario hace GET /pedidos/{id} y recibe el pedido, sin espera ni reintento.` Lo que ven los demás usuarios, y cuándo, va a `## Fuera de alcance` o a un `NO-n`. El test tiene un problema: el entorno de test suele tener una sola base, así que el AC pasa aunque la lectura vaya a la réplica. El implementer prueba también la ruta: con la conexión de réplica apuntando a una base atrasada (o a un doble que no tiene el dato), la lectura tras la escritura igual devuelve el pedido.

### Lecturas monótonas

El usuario 2345 consulta dos veces y cada consulta cae en un seguidor distinto. El primero ya tiene el comentario nuevo del usuario 1234. El segundo, más atrasado, no. El comentario aparece y luego desaparece: el tiempo parece ir hacia atrás. La garantía *monotonic reads* (lecturas monótonas) lo evita. Es más débil que la consistencia fuerte y más fuerte que la eventual: se puede leer un valor viejo, pero no uno más viejo que el ya leído. Una forma es que cada usuario lea siempre de la misma réplica, elegida por un hash de su id y no al azar. Si esa réplica cae, se reenruta.

En el arnés: el enrutador de lecturas es pegajoso por sesión o por usuario, o la pantalla que se refresca lee del primario. Una paginación que salta de réplica en réplica puede repetir o saltarse filas (idea nuestra).

### Prefijo consistente

El libro usa un diálogo: el señor Poons pregunta y la señora Cake responde. Si la respuesta llega a quien escucha por un seguidor rápido y la pregunta por uno lento, la respuesta aparece antes que la pregunta. La garantía *consistent prefix reads* (prefijo consistente) dice que, si las escrituras ocurren en un orden, quien las lee las ve en ese orden. Es sobre todo un problema de bases particionadas, donde cada partición avanza por su cuenta. Una solución es escribir lo causalmente relacionado en la misma partición. Otra es seguir las dependencias causales de forma explícita (`ddia-09-consistencia-y-consenso`).

En el arnés: un primario de PostgreSQL y su réplica aplican todo en orden, así que una sola réplica da prefijo consistente. El riesgo aparece cuando una pantalla junta dos fuentes con retrasos distintos: dos réplicas, una réplica y un caché, o dos servicios. Lo que tiene orden causal se lee de una sola fuente.

### Qué hacer con el retraso

La pregunta del libro: si el retraso sube a minutos u horas, ¿cómo se comporta la aplicación? Si la respuesta es "sin problema", bien. Si no, hace falta una garantía más fuerte, como leer lo propio. Fingir que la replicación es síncrona cuando es asíncrona trae problemas después. Resolverlo en el código de la aplicación es complejo y fácil de hacer mal. Para eso existen las transacciones (`ddia-07-transacciones`). Muchos sistemas distribuidos abandonaron las transacciones con el argumento de que la consistencia eventual es inevitable al escalar. El libro le concede algo de verdad, pero la llama demasiado simple.

En el arnés: esa pregunta va al SDD, en `## Riesgos`, con su respuesta escrita.

### Varios líderes: cuándo

Con un solo líder, quien no llega al líder no puede escribir. Con varios líderes (*multi-leader*), más de un nodo acepta escrituras, y cada uno es seguidor de los demás. Dentro de un solo centro de datos casi nunca compensa.

| Caso | Por qué varios líderes | Qué cuesta |
| --- | --- | --- |
| Varios centros de datos | Cada escritura se procesa en el centro local. Cada centro sigue si otro cae. Un corte de la red entre centros no frena las escrituras. | Conflictos. Es una función agregada tarde a muchas bases: el autoincremental, los triggers y las restricciones de integridad dan problemas. El libro recoge la postura de que es terreno peligroso que conviene evitar si se puede. |
| Clientes offline | Cada dispositivo tiene su base local, que acepta escrituras y sincroniza al volver la red. El retraso puede ser de horas o días. | Es el caso de varios centros llevado al extremo. La historia de sincronizaciones de calendario rotas muestra lo difícil que es. |
| Edición colaborativa | Cada editor aplica su cambio en su copia y lo propaga. | Con un bloqueo por documento equivale a un solo líder. Sin bloqueo y con cambios chicos, hay que resolver conflictos. |

En el arnés: una app Angular que guarda cambios offline y los sincroniza después es un líder más. Esa es la pregunta 3 del `## Contexto` del SDD, una de las cuatro decisiones caras de cambiar después. Sin un `O-n` que la pida, se queda con un solo líder.

### Conflictos de escritura

Dos usuarios cambian el título de la misma página wiki a la vez, cada uno en su líder. Con un solo líder, el segundo espera o aborta. Con varios, las dos escrituras tienen éxito y el conflicto se detecta después, cuando ya no se le puede preguntar al usuario. Detectarlo de forma síncrona quita la ventaja de tener varios líderes: para eso, mejor uno solo.

Lo más simple es evitar el conflicto: todas las escrituras de un registro pasan por el mismo líder, por ejemplo el centro de datos de origen de cada usuario. Se rompe cuando ese líder cambia, porque un centro cae o el usuario se muda.

Si el conflicto ocurre, la resolución tiene que converger: todas las réplicas llegan al mismo valor.

| Forma de converger | ¿Pierde datos? | En el arnés |
| --- | --- | --- |
| Gana el id más alto; con timestamp es LWW | Sí. El libro la llama propensa a perder datos. | Solo caché o claves inmutables |
| Gana la réplica de número más alto | Sí | No se usa |
| Fusionar los valores (el título queda "B/C") | No, pero el resultado puede no tener sentido | Solo si el dominio define la fusión |
| Guardar el conflicto y resolverlo después, quizá preguntando al usuario | No | La opción para datos de negocio |

La lógica propia de resolución corre al escribir (en segundo plano, rápida, sin preguntar a nadie) o al leer (se guardan todas las versiones y la aplicación resuelve en la próxima lectura). Se resuelve por fila o por documento, no por transacción entera.

La resolución automática tiene trampas. El ejemplo que el libro cita es el carrito de Amazon: su resolución conservaba lo agregado pero no lo quitado, y los productos borrados reaparecían. Hay líneas de investigación: los *CRDTs*, estructuras (conjuntos, mapas, listas, contadores) que se fusionan solas; las estructuras persistentes fusionables, que guardan historia como Git y fusionan a tres vías; y la *operational transformation*, el algoritmo de los editores colaborativos.

No todo conflicto es un campo pisado. En un sistema de reservas de salas, dos reservas de la misma sala en dos líderes chocan aunque cada una haya comprobado la disponibilidad. El libro lo retoma en los capítulos 7 y 12.

En el arnés: la `D-n` de varios líderes dice cómo se evita el conflicto, cómo converge cuando ocurre y qué test lo demuestra, con el caso del borrado incluido.

### Topologías entre líderes

Con más de dos líderes hay que elegir por dónde viajan las escrituras: todos con todos, en círculo, o en estrella (un nodo raíz reenvía a los demás; se generaliza a árbol). En círculo y en estrella, cada escritura lleva los ids de los nodos que ya la procesaron, para no girar en bucle. Pero un solo nodo caído corta el flujo hasta que alguien reconfigura a mano. Todos con todos tolera mejor las caídas, pero un mensaje puede adelantar a otro: un nodo recibe el update de una fila antes que el insert que la crea. Un timestamp no alcanza para ordenarlos, porque los relojes no están lo bastante sincronizados. Hacen falta vectores de versión. El libro avisa que muchos sistemas lo implementan mal y pide leer la documentación y probar la base antes de confiar en sus garantías.

En el arnés: una sincronización offline que pasa por el servidor es una estrella con el servidor de raíz. El test de la sincronización incluye el caso del update que llega antes que su insert.

### Sin líder

Algunos almacenes no tienen líder: cualquier réplica acepta escrituras. Amazon volvió a ponerlo de moda con su sistema interno Dynamo, y se lo llama estilo Dynamo. El cliente, o un coordinador, manda cada escritura a varias réplicas, sin imponer un orden.

Si una de tres réplicas está caída, no hay failover. El cliente escribe en las tres, dos confirman, y la escritura vale. Al leer, el cliente consulta varias réplicas a la vez y usa números de versión para quedarse con el valor más nuevo. La réplica que volvió se pone al día de dos formas. Con *read repair*, el cliente que lee y ve un valor viejo en una réplica le escribe el nuevo; sirve para lo que se lee seguido. Con *anti-entropy*, un proceso de fondo compara réplicas y copia lo que falta, sin orden y con demora. Sin este proceso, lo que casi no se lee puede faltar en algunas réplicas y queda menos protegido.

En el arnés: PostgreSQL no funciona así. Esta sección aplica si el SDD elige un almacén de estilo Dynamo, y entonces la `D-n` fija los parámetros que siguen.

### Quórums y sus límites

Con `n` réplicas, cada escritura necesita `w` confirmaciones y cada lectura consulta `r` nodos. Si `w + r > n`, al menos uno de los nodos leídos tiene la última escritura. Las lecturas y escrituras van a las `n` réplicas. `w` y `r` dicen a cuántas se espera.

| Configuración | Qué tolera |
| --- | --- |
| `n = 3, w = 2, r = 2` | Un nodo caído |
| `n = 5, w = 3, r = 3` | Dos nodos caídos |
| `w = n, r = 1` | Lecturas rápidas, pero un nodo caído frena todas las escrituras |
| `w + r <= n` | Menos latencia y más disponibilidad, con más lecturas viejas |

Lo habitual es `n` impar (3 o 5) y `w = r = (n + 1) / 2` redondeado hacia arriba. El quórum no tiene que ser mayoría: basta que los conjuntos de lectura y escritura se crucen. Si quedan menos de `w` o `r` nodos disponibles, la operación da error.

Aun con `w + r > n` hay bordes donde se lee un valor viejo: con quórum laxo, las escrituras pueden caer fuera de los nodos que se leen; dos escrituras concurrentes resueltas por timestamp pierden una por desfase de reloj; una escritura concurrente con una lectura puede verse o no; una escritura que falló en el conjunto, pero tuvo éxito en algunas réplicas, no se deshace, y puede aparecer en lecturas posteriores; si se restaura un nodo desde una réplica vieja, el valor nuevo puede quedar en menos de `w` nodos; y hay casos de timing que el capítulo 9 trata. Por eso `w` y `r` ajustan la probabilidad de leer datos viejos, no la eliminan. Sin líder, por lo general no se obtienen leer lo propio, lecturas monótonas ni prefijo consistente. Para garantías más fuertes hacen falta transacciones o consenso.

En el arnés: no confundir con el `ANY 2 (s1, s2, s3)` de `synchronous_standby_names` en PostgreSQL (ejemplo nuestro). Ese quórum decide cuántas copias confirman el commit, y las lecturas siguen yendo a un solo nodo. El código trata "quórum no alcanzado" como fallo, y una escritura fallida como algo que puede reaparecer.

### Medir el retraso

Aunque la aplicación tolere datos viejos, hay que saber si la replicación está sana. Con líder, cada nodo tiene una posición en el log, y la resta entre la del líder y la del seguidor mide el retraso. Sin líder no hay orden fijo y medir cuesta más. Si solo hay read repair, un valor poco leído puede ser muy viejo. El libro pide medir cuán eventual es lo eventual, aunque admite que todavía no es práctica común.

En el arnés: el SDD nombra la métrica (en PostgreSQL, `pg_wal_lsn_diff` entre posiciones, o la métrica de retraso que publica el proveedor), el umbral y quién recibe la alerta, en `## Riesgos`. El enrutador usa el mismo umbral.

### Quórum laxo y hinted handoff

Un corte de red puede dejar a un cliente sin acceso a los nodos de su quórum, aunque estén vivos. Con muchos más nodos que `n`, el cliente quizá llega a otros. Hay dos opciones: devolver error, o escribir en nodos que no son los de ese valor. La segunda es el *sloppy quorum* (quórum laxo). Cuando la red vuelve, esos nodos devuelven las escrituras a los nodos que les corresponden: es el *hinted handoff*. Sube la disponibilidad de escritura, pero ya no es un quórum: solo asegura que el dato está en `w` nodos en algún lugar, y una lectura de `r` nodos puede no verlo. Riak lo trae activo por defecto. Cassandra y Voldemort, apagado.

Sin líder también se puede operar en varios centros de datos. En unos almacenes, `n` cuenta réplicas de todos los centros y el cliente espera solo al quórum de su centro. En otros, cada centro es un clúster y entre centros se replica en segundo plano, parecido a varios líderes.

En el arnés: si el almacén elegido tiene quórum laxo, la `D-n` lo dice y no promete leer lo último.

### Detectar escrituras concurrentes

Dos clientes escriben la misma clave a la vez. Por demoras y fallos parciales, cada nodo recibe las escrituras en otro orden. Si cada nodo se queda con la última que recibió, los nodos no convergen nunca. El libro avisa que muchas bases lo resuelven mal: quien no quiere perder datos tiene que conocer cómo su base trata los conflictos.

LWW fuerza un orden: cada escritura lleva un timestamp y gana la mayor. Converge, pero pierde escrituras que el cliente recibió como exitosas, y hasta escrituras que no eran concurrentes (`ddia-08-problemas-distribuidos`). Cuando salió el libro, era el único método de Cassandra. Sirve para un caché. La única forma segura de usarlo es escribir cada clave una sola vez y tratarla como inmutable: por ejemplo, un UUID como clave.

Una operación A ocurre antes que B (*happens-before*) si B sabe de A, depende de A o se construye sobre A. Son concurrentes si ninguna sabe de la otra, sin importar la hora real: con la red lenta, dos operaciones separadas en el tiempo siguen siendo concurrentes. Si una ocurrió antes, la posterior sobrescribe. Si son concurrentes, hay un conflicto que resolver.

El libro muestra un algoritmo con una sola réplica y un carrito que dos clientes llenan a la vez:

* El servidor guarda un número de versión por clave y lo sube en cada escritura.
* Al leer, el servidor devuelve todos los valores que nadie sobrescribió, más la versión actual. Hay que leer antes de escribir.
* Al escribir, el cliente manda la versión que leyó y fusiona todos los valores que recibió.
* El servidor sobrescribe los valores de esa versión o anteriores, y conserva los de versión mayor, porque son concurrentes. Una escritura sin versión es concurrente con todas y no sobrescribe nada.

No se pierde nada, pero el cliente tiene que fusionar los valores concurrentes (*siblings*, hermanos). Para el carrito, la unión sirve hasta que se quita algo: lo quitado en un hermano reaparece en la unión. Por eso el borrado deja una marca con su versión, el *tombstone*. Los CRDTs hacen esta fusión solos, borrados incluidos.

Con varias réplicas sin líder, una versión por clave no alcanza: hace falta una versión por réplica y por clave. Ese conjunto es el *version vector* (vector de versión). Viaja al cliente en cada lectura y vuelve en cada escritura. Permite leer de una réplica y escribir en otra sin perder datos, siempre que los hermanos se fusionen bien. A veces se lo llama *vector clock*, pero no es lo mismo: para comparar el estado de réplicas, el libro dice que la estructura correcta es el vector de versión.

| Idea del capítulo | En el arnés |
| --- | --- |
| La escritura lleva la versión que leyó | OCC con `version` (`patrones-datos-ddia.md`, sección 4). Misma detección, otra salida: el arnés rechaza con 409 en vez de guardar hermanos. |
| Una escritura sin versión es concurrente con todas | Un `UPDATE` sin `AND version = ...` pisa a ciegas: es LWW por orden de llegada. |
| Los hermanos los fusiona el cliente | Con 409, el usuario recarga y decide. La fusión automática solo con una `D-n` que la defina. |
| El borrado deja *tombstone* | Con sincronización offline, el borrado lógico viaja como un cambio más. |
| LWW solo con claves inmutables | Ids UUID generados por la aplicación. Eventos del Outbox que no se editan. |

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | `D-n` de réplica de lectura con qué lecturas van a ella y qué retraso toleran. Modo síncrono o asíncrono copiado del proveedor. RPO, RTO y failover automático o manual. Métrica de retraso con umbral en `## Riesgos`. Varios líderes solo con `O-n` y estrategia de conflictos. |
| Leader (no la lista, pero su AC sale de aquí) | El AC de leer lo propio: lectura inmediata por la costura, sin espera. Lo que ven otros usuarios va a `## Fuera de alcance`. |
| Implementer | El caso de uso elige la conexión. Leer lo propio por primario o por LSN. Enrutador pegajoso y con tope de retraso. Ids UUID si salen de la base. Test de la ruta, no solo del dato. Fusión con *tombstone* si hay sincronización. |
| Revisor | Lee la checklist (exigida con `datos | si`). Un `UPDATE` sin `version` o un reintento no idempotente tras failover son de la norma `datos`. Un id reasignado que llega a otro usuario es de `seguridad`. El resto va a `## Observaciones`. |

### Conflictos cerrados

* Réplica de lectura como salida simple para escalar frente al capítulo, que muestra sus tres anomalías. Cerrado en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (secciones 5 y 7) con DDIA: la réplica entra con una `D-n` que dice qué lecturas admiten datos viejos, y leer lo propio va al primario. La referencia sigue mandando en cuándo escalar.
* Outbox atómico frente a failover asíncrono. El Outbox no cubre la pérdida de una fila ya publicada. Gana la declaración en el SDD: standby síncrono o consumidores que toleran el evento huérfano, escrito en `## Riesgos`.
* Failover automático con sus riesgos (el libro cuenta equipos que lo prefieren manual) frente a la app que decide sola. Gana el failover del servicio gestionado. La app nunca promueve un nodo, y el SDD dice si el failover es automático o manual.
* Varios líderes como terreno peligroso frente a un PRD que pide offline. Gana el PRD si tiene un `O-n`, pero el SDD paga con una `D-n` de conflictos y un test del borrado. Sin `O-n`, un solo líder.
* Marca de la última escritura por reloj frente a posición del log. El libro admite las dos. Gana el LSN: con reloj, la garantía depende de la sincronización de relojes.
* Ventana de "un minuto leyendo del líder" frente a un tope de retraso medido. El libro da las dos. El arnés no acepta la ventana sola: va junto con el tope.
* LWW como resolución por defecto en algunos almacenes frente al OCC de la norma `datos`. Gana el OCC para toda entidad con dos escritores. LWW queda para caché y claves inmutables.
* Severidad que esta checklist sugiere frente al registro de normas. Gana el registro (`scripts/normas.py`): `datos` tiene sus hallazgos con severidad y lo demás es observación, salvo que caiga en otra norma.
