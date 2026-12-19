---
name: ddia-09-consistencia-y-consenso
description: "Usar en harness-flow al redactar el SDD (rol producto) y al implementar (rol implementer) cuando algo necesita una sola verdad: unicidad, saldo o stock que no baja de cero, un solo lider o lock, un orden total, un commit atomico entre sistemas o consenso. Designing Data-Intensive Applications (Kleppmann), capitulo 9."
---

# Consistencia y consenso (DDIA, cap. 9)

Esta skill decide qué garantía de consistencia pide cada operación y quién decide cuando el sistema necesita una sola verdad: un alta única, un saldo que no baja de cero, un solo líder, un orden total o un commit que abarca dos sistemas. La usa el rol producto al escribir `## Datos e integraciones` y las `D-n` del SDD. La usa el implementer cuando el código toca uno de esos casos. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD) e implementer.

Disparadores:

- Vas a escribir una regla "no puede haber dos": correo, folio, asiento reservado, un solo pedido abierto por usuario.
- Un AC pide que el saldo, el stock o el cupo no bajen de cero con compras simultáneas.
- Un trabajo programado, un relay de outbox o un consumidor debe correr en una sola réplica a la vez.
- Vas a numerar en orden (folio correlativo, turno, versión) o a decidir "cuál llegó primero".
- Una operación toca dos bases, o una base y un broker, y alguien propone una transacción distribuida.
- Un mensaje apunta a un archivo o a una fila que el consumidor va a leer de otro almacén.
- Una `D-n` menciona CAP, linealizabilidad, consenso, ZooKeeper, etcd o un lock distribuido.
- Eres el revisor y el diff trae un "¿ya existe?" antes de un alta, un lock hecho a mano o un coordinador XA.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Líder y seguidores, atraso de réplicas, leer lo propio, failover | `ddia-05-replicacion` |
| Particiones, rebalanceo, enrutamiento de peticiones | `ddia-06-particionado` |
| Niveles de aislamiento, *lost update*, *write skew*, materializar conflictos | `ddia-07-transacciones` |
| Relojes, pausas del proceso, timeouts, *fencing tokens*, la mayoría decide | `ddia-08-problemas-distribuidos` |
| Logs, CDC, consumidores idempotentes, orden por clave, exactamente una vez en streams | `ddia-11-procesamiento-de-streams` |
| Restricciones laxas que se corrigen después, integridad frente a oportunidad | `ddia-12-datos-derivados-y-correccion` |
| La lista del revisor para toda la familia DDIA | `ddia-revision` |
| Outbox, Idempotency-Key, OCC con `version`, CQRS, Expand-Contract, sin Kafka salvo volumen real | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Fronteras de servicio, base por servicio, síncrono o asíncrono, timeouts y circuit breaker | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Severidad de cada hallazgo | El registro `NORMAS` de `scripts/normas.py`. Manda sobre esta skill. |

## Reglas del paso

1. Nombra en `## Datos e integraciones` cada invariante que necesita una sola verdad. Una `D-n` dice quién lo decide: la restricción de la base, un lock, un secuenciador o un servicio de coordinación (cap. 9).
2. Deja la unicidad a la base: restricción `UNIQUE` o índice único. El código traduce la violación a un error de negocio. Un "¿ya existe?" previo no decide el alta (cap. 9).
3. Descuenta saldo, stock o cupo con una sola sentencia condicional sobre la fila, o con un `CHECK`. No leas, compares en memoria y escribas después (cap. 9).
4. Haz cada lectura que decide en la base primaria, dentro de la transacción que escribe. Una réplica, una caché o el modelo de lectura de CQRS no deciden (cap. 9).
5. Pide linealizabilidad solo donde un invariante la exige. Lo que tolera atraso (pantallas, contadores, reportes) lo dice el AC, con el atraso aceptado (cap. 9).
6. Si un mensaje apunta a un dato de otro almacén, guarda el dato antes de emitir el mensaje y manda la versión esperada. El consumidor que lee algo más viejo reintenta (cap. 9).
7. No decidas "cuál fue primero" con la hora de procesos distintos ni con un UUID. El orden sale de un solo secuenciador: la base primaria o la partición del log por agregado (cap. 9).
8. Saca el correlativo sin huecos (folio) de una fila contador que se bloquea en la misma transacción que lo usa. Una secuencia de la base deja huecos (cap. 9).
9. No uses 2PC ni XA entre servicios, ni entre la base y el broker. Usa Outbox en la transacción local y consistencia eventual, según `patrones-datos-ddia.md` (cap. 9).
10. Deshaz un efecto ya confirmado en otro servicio con una operación compensatoria explícita, con su AC. Ninguna base la coordina por ti (cap. 9).
11. Trata el timeout contra otro servicio como resultado en duda, no como falla. El AC dice cómo se resuelve: consulta por la clave de idempotencia o reintento idempotente (cap. 9).
12. Toma el lock o el liderazgo de algo que ya implementa consenso: la base primaria o un servicio de coordinación gestionado. No escribas elección de líder, latidos ni votaciones (cap. 9).
13. Usa un lock que se libera solo si su dueño muere: lock de transacción, *lease* o sesión. El recurso protegido rechaza al dueño viejo por su número de turno (cap. 9).
14. Haz idempotente el trabajo que corre bajo un lock. Si el lock se pierde a mitad, otro lo repite sin duplicar efectos (cap. 9).
15. Guarda en el servicio de coordinación solo datos chicos y lentos: quién es líder, qué nodo atiende qué partición. El estado del negocio vive en la base (cap. 9).
16. Escribe en la `D-n` qué garantía da cada operación (linealizable, causal, eventual) y qué hace ante una partición de red. "Elegimos AP" no es una decisión (cap. 9).
17. Declara qué hace la operación que necesita una sola verdad cuando no alcanza a quien decide: falla o espera. No responde con un dato viejo (cap. 9).

## Checklist

Úsala sobre el SDD al redactarlo y sobre tu diff antes del review. El revisor usa las mismas preguntas cuando el acta lleva `datos | si`.

### La sola verdad en el SDD (cap. 9)

- [ ] ¿`## Datos e integraciones` lista cada invariante de una sola verdad: unicidad, saldo, stock, cupo, un solo dueño de un trabajo, un orden?
- [ ] ¿Cada uno tiene una `D-n` que dice quién decide, con su `Descartada:`?
- [ ] ¿La `D-n` nombra la garantía de cada operación (linealizable, causal, eventual) sin apoyarse en CAP?
- [ ] ¿Dice qué pasa si la base primaria o el servicio de coordinación no responde, y qué ve el usuario?
- [ ] ¿Alguna regla se acepta laxa (sobreventa que se compensa)? Entonces el PRD lo dice por escrito. Si no lo dice, la regla es estricta.
- [ ] ¿Algún invariante cruza dos servicios? Entonces la frontera está mal puesta, o el SDD declara consistencia eventual y la compensación.

### Unicidad y límites (cap. 9)

- [ ] ¿Cada regla "no puede haber dos" tiene su restricción `UNIQUE` o su índice único en la migración?
- [ ] ¿La clave se normaliza antes de llegar a la restricción (mayúsculas, espacios), o el índice la normaliza?
- [ ] ¿Un `SELECT`, un `exists` o un `findBy` previo decide si el alta procede? Es una carrera: decide la restricción.
- [ ] ¿La violación de unicidad (SQLSTATE `23505` en PostgreSQL) sale como error de negocio, por ejemplo 409, y no como 500?
- [ ] ¿El saldo o el stock se descuentan con una sentencia condicional o un `CHECK`, y el código mira las filas afectadas?
- [ ] ¿La unicidad depende de una caché, de un mapa en memoria o de un almacén que pierde escrituras al cambiar de líder?
- [ ] ¿Hay un test con dos altas concurrentes de la misma clave, donde una gana y la otra recibe el error?

### Lecturas que deciden (cap. 9)

- [ ] ¿Cada lectura que decide va a la primaria, dentro de la transacción que escribe?
- [ ] ¿Alguna decisión lee de una réplica, de una caché o del modelo de lectura de CQRS?
- [ ] Si el usuario escribe y luego lee, ¿el AC dice si debe ver lo suyo? (fondo en `ddia-05-replicacion`)
- [ ] ¿Cada pantalla que tolera atraso lo declara en el AC, con cuánto?

### Dos canales (cap. 9)

- [ ] ¿Algún mensaje apunta a un dato que vive en otro almacén: archivo, objeto, fila de otra base?
- [ ] ¿Ese dato queda escrito y legible antes de que salga el mensaje?
- [ ] ¿El mensaje lleva la versión o el identificador exacto que el consumidor debe encontrar?
- [ ] ¿El consumidor que encuentra una versión más vieja reintenta, en vez de procesarla?

### Orden y números (cap. 9)

- [ ] ¿Algo decide "cuál fue primero" con `created_at`, `NOW()` o `Date.now()` de procesos distintos?
- [ ] ¿Algo ordena por un UUID aleatorio como si fuera tiempo?
- [ ] ¿La clave de partición del log o de la cola es el agregado cuyo orden importa?
- [ ] ¿Un relay o un consumidor avanza "desde el último ID visto" sobre una secuencia? Un ID menor puede confirmarse después y quedar saltado.
- [ ] ¿Un folio o un correlativo sin huecos sale de una secuencia de la base?

### Transacciones entre sistemas (cap. 9)

- [ ] ¿El diff usa XA, JTA, un `TransactionScope` que enlista dos conexiones, `PREPARE TRANSACTION` o un coordinador de transacciones?
- [ ] ¿Una operación escribe en dos bases, o en la base y el broker, fuera de un Outbox? Es el bloqueante de la norma `datos`.
- [ ] ¿Cada efecto que hay que deshacer en otro servicio tiene su compensación y su AC?
- [ ] ¿El consumidor tolera recibir dos veces el mismo evento, con deduplicación por su ID y una restricción única?
- [ ] ¿Un timeout contra otro servicio se trata como resultado en duda y se resuelve por consulta o por reintento idempotente?

### Locks y líderes (cap. 9)

- [ ] ¿Hay un trabajo que debe correr en una sola réplica? ¿Quién elige cuál, y está escrito en el SDD?
- [ ] ¿El lock sale de la base primaria o de un servicio con consenso, y no de una fila bandera sin vencimiento, un archivo o una caché?
- [ ] ¿El lock se libera solo si su dueño muere: fin de transacción, fin de sesión, vencimiento del lease?
- [ ] ¿El recurso protegido rechaza al dueño viejo que vuelve de una pausa, por número de turno o por `version`?
- [ ] ¿El trabajo bajo lock es idempotente si otro lo repite a mitad?
- [ ] ¿Hay código propio de elección de líder, latidos o votación? Se cambia por el servicio gestionado.

### Servicio de coordinación (cap. 9)

- [ ] ¿Guarda solo datos chicos que cambian en minutos u horas, y no el estado del negocio?
- [ ] ¿La lectura que debe ser actual pide lectura linealizable (lectura de quórum en etcd, `sync()` antes de leer en ZooKeeper)?
- [ ] ¿El SDD dice que es un servicio gestionado, o cuántos nodos tiene y cuántas caídas tolera?

## Capítulo 9 — Consistencia y consenso

El capítulo busca abstracciones que dejen a la aplicación ignorar parte de los fallos del capítulo 8. Es la misma jugada de la transacción del capítulo 7, que esconde caídas y carreras. La abstracción central es el consenso: que varios nodos acuerden algo. Su caso típico es elegir un líder nuevo sin terminar con dos (*split brain*), situación que suele perder datos. El libro recorre tres temas ligados: la linealizabilidad, el orden de los eventos y el commit atómico, que lleva al consenso. Lo hace con intuiciones, sin pruebas formales.

En el arnés casi nada de esto se implementa: se elige. Una PostgreSQL con un primario ya es un líder que decide unicidad, orden y commit. El trabajo del SDD es nombrar qué operación necesita esa verdad y no perderla al repartir el sistema.

### Garantías de consistencia

Casi toda base replicada da al menos *eventual consistency*: si nadie escribe y se espera un tiempo sin cota, las réplicas devuelven lo mismo. El libro sugiere llamarla convergencia. Es una garantía débil: no dice cuándo converge, y mientras tanto una lectura puede devolver cualquier cosa o nada. Escribir y leer enseguida puede no mostrar lo recién escrito.

Cuesta programar así porque la base parece una variable y no se comporta como una. Los defectos son sutiles: la aplicación anda bien casi siempre y el borde aparece con una falla de red o con mucha concurrencia. Por eso los tests rara vez los encuentran. Los modelos más fuertes cuestan rendimiento o tolerancia a fallas, pero son más fáciles de usar bien.

El capítulo separa dos ejes. El aislamiento de transacciones evita carreras entre transacciones concurrentes. La consistencia distribuida coordina el estado de las réplicas ante demoras y fallas. Se parecen y se solapan, pero son independientes.

En el arnés: un AC que lee justo después de escribir y pasa en local no prueba nada si en producción la lectura va a una réplica. El SDD dice qué operación tolera leer viejo y cuál no.

### Linealizabilidad: una sola copia

La *linearizability* (también llamada consistencia atómica, fuerte, inmediata o externa) hace que el sistema parezca tener una sola copia del dato, con operaciones atómicas. Es una garantía de recencia: en cuanto una escritura termina, todo lector ve ese valor y no uno de una réplica o caché vieja.

El ejemplo del libro: Alice y Bob miran la final del Mundial de 2014 en la misma sala. Alice recarga y ve el resultado. Bob recarga después de oírla, pero su petición cae en una réplica atrasada y ve el partido en curso. Si hubieran recargado a la vez, nadie se sorprendería. La violación existe porque la consulta de Bob empezó después de que terminó la de Alice.

La definición se precisa sobre un *register*, que en la práctica es una clave, una fila o un documento:

* Una lectura que termina antes de que empiece la escritura devuelve el valor viejo. Una que empieza después de que la escritura terminó devuelve el nuevo.
* Una lectura concurrente con la escritura puede devolver cualquiera de los dos.
* Pero en cuanto una lectura devolvió el valor nuevo, toda lectura posterior, de cualquier cliente, también lo devuelve. Aunque la escritura no haya respondido aún. Sin esta regla el valor podría ir y volver durante la escritura.
* Cada operación surte efecto en un instante entre su envío y su respuesta. Unidos en orden, esos instantes siempre avanzan en el tiempo, nunca retroceden.

La operación *compare-and-set* (CAS) entra en el mismo modelo: cambia el valor solo si sigue siendo el esperado. Comprobar si un sistema real es linealizable es posible: se registran los tiempos de cada petición y respuesta y se busca un orden secuencial válido. Es caro de computar.

En el arnés: el registro es una fila y el CAS es `UPDATE ... WHERE id = $1 AND version = $2`. Sobre la primaria y en `READ COMMITTED`, cada sentencia ve lo último confirmado antes de empezar. Esa es una lectura del arnés, no una afirmación del libro sobre PostgreSQL.

### Linealizable no es serializable

| | Serializabilidad | Linealizabilidad |
| --- | --- | --- |
| Qué es | Propiedad de aislamiento de transacciones que tocan varios objetos | Garantía de recencia sobre un solo objeto |
| Qué promete | Un resultado igual a algún orden serial, que puede no ser el orden real | Cada lectura ve lo último escrito |
| Qué no evita | | El *write skew*, salvo que se materialicen los conflictos (`ddia-07-transacciones`) |

Una base puede dar las dos: eso es *strict serializability* (o *strong one-copy serializability*). El bloqueo en dos fases (2PL) y la ejecución serial real suelen ser linealizables. El aislamiento serializable por *snapshot* (SSI) no lo es: lee de una foto que, a propósito, no incluye lo escrito después.

En el arnés: subir el aislamiento a `SERIALIZABLE` no compra linealizabilidad. En PostgreSQL ese nivel es SSI (documentación de PostgreSQL). Para el invariante de una fila alcanzan la sentencia condicional o la restricción. El aislamiento lo trata `ddia-07-transacciones`.

### Para qué se necesita

| Caso del capítulo | En el arnés |
| --- | --- |
| Locks y elección de líder. Todos deben acordar quién tiene el lock; si no, no sirve. ZooKeeper y etcd lo resuelven con consenso, y librerías como Apache Curator dan recetas encima. Oracle RAC lleva un lock por página de disco, en el camino crítico, con red dedicada. | Un solo ejecutor de un trabajo programado o de un relay: lock de la primaria o lease de un servicio gestionado. |
| Restricciones de unicidad y límites. Nombre de usuario, ruta de archivo, saldo que no baja de cero, stock que no se sobrevende, asiento que no se vende dos veces. Todos piden un valor actual que todos los nodos acuerden. Es como tomar un lock sobre el nombre, o un CAS que solo escribe si está libre. | Restricción `UNIQUE`, sentencia condicional o `CHECK`, siempre en la primaria. |
| Dependencias entre canales. Un servidor guarda una foto en un almacén de archivos y manda por cola la orden de achicarla. Si la cola llega antes que la replicación del almacén, el que achica lee una versión vieja o nada. La foto grande y la chica quedan distintas para siempre. | El evento del Outbox que apunta a un archivo, a un objeto o a una fila que el consumidor lee de una réplica. |

Dos matices del libro. Una restricción dura, como la unicidad típica de una base relacional, necesita linealizabilidad. Las claves foráneas y las restricciones de atributo pueden darse sin ella. Y a veces el negocio acepta tratar la restricción como laxa: un vuelo sobrevendido se resuelve reubicando y compensando. Eso lo trata `ddia-12-datos-derivados-y-correccion`.

En el caso de los dos canales, la linealizabilidad es la salida más fácil de entender, no la única. Si controlas el segundo canal, puedes usar técnicas del estilo "leer lo propio", a cambio de más complejidad.

```sql
-- Unicidad: la base decide cuál de dos altas gana.
CREATE UNIQUE INDEX usuario_correo_uk ON usuario (lower(correo));
-- Stock: una sola sentencia; 0 filas afectadas = sin stock.
UPDATE stock SET cantidad = cantidad - $1
 WHERE producto_id = $2 AND cantidad >= $1;
-- Folio sin huecos: fila contador, bloqueada en la transacción que lo usa.
UPDATE folio_contador SET ultimo = ultimo + 1 WHERE serie = $1 RETURNING ultimo;
```

En el arnés: el chequeo "¿ya existe?" seguido de un `INSERT` deja una ventana donde dos peticiones pasan el chequeo. La restricción cierra esa ventana. La validación previa solo sirve para dar un mensaje amable antes; no decide.

### Cómo se implementa según la replicación

| Replicación | ¿Linealizable? | Por qué |
| --- | --- | --- |
| Un líder | Puede serlo | Si se lee del líder o de seguidores síncronos. No toda base lo es: por diseño (*snapshot isolation*) o por defectos. Un nodo que se cree líder sin serlo rompe la garantía. Un failover con replicación asíncrona puede perder escrituras confirmadas. |
| Consenso | Sí | Parecido a un líder, con medidas contra el *split brain* y las réplicas viejas. Así funcionan ZooKeeper y etcd. |
| Varios líderes | No | Aceptan escrituras en paralelo y replican después. Los conflictos que generan son la prueba de que no hay una copia única. |
| Sin líder (estilo Dynamo) | Probablemente no | *Last write wins* con relojes casi seguro no lo es. Los *sloppy quorums* tampoco. Aun con quórum estricto hay carreras. |

El ejemplo del quórum: tres réplicas (n = 3), escritura a las tres (w = 3), lecturas de dos (r = 2). El cliente A lee y ve el valor nuevo en una. El cliente B lee después, de otras dos, y ve el viejo. Se cumple w + r > n y aun así no es linealizable. Se puede arreglar con *read repair* síncrono y haciendo que quien escribe lea antes el estado de un quórum. El libro cuenta que Riak no hace la reparación síncrona por su costo, y que Cassandra la hace pero pierde la garantía con escrituras concurrentes por usar *last write wins*. Un CAS linealizable no se logra así: necesita consenso. La conclusión del libro: lo más seguro es suponer que un sistema sin líder no es linealizable.

Particionar una base de un líder, con un líder por partición, no afecta la garantía, porque es de un solo objeto. Las transacciones entre particiones son otro problema.

En el arnés: PostgreSQL con primario y réplicas asíncronas es el caso de un líder. Las réplicas de lectura no son linealizables. Un failover con réplica asíncrona puede perder lo último confirmado. Un AC no promete "lo confirmado nunca se pierde" sin replicación síncrona declarada en el SDD. Un almacén en memoria con réplica asíncrona tiene el mismo riesgo para un lock o una clave de idempotencia (aplicación del arnés).

### El costo, y la crítica a CAP

El libro parte de dos centros de datos con la red entre ellos cortada. Con varios líderes, cada centro sigue: encola sus escrituras y las cruza al volver la red. Con un líder, los clientes del centro seguidor no pueden escribir ni leer de forma linealizable: quedan sin servicio hasta que vuelve el enlace. Solo pueden leer datos posiblemente viejos.

Eso vale para cualquier base linealizable y en cualquier red poco confiable, no solo entre centros de datos. Si la aplicación exige linealizabilidad y una réplica queda aislada, esa réplica espera o da error. Si no la exige, cada réplica puede atender sola y seguir disponible. A esa idea se la conoce como teorema CAP, nombrado por Eric Brewer en 2000; el libro dice que el dilema se conocía desde los años 70.

La crítica del libro:

* CAP nació como regla práctica sin definiciones precisas, para abrir la discusión. Su mérito fue cultural: empujó a explorar sistemas sin almacenamiento compartido.
* "Elige dos de tres" engaña. La partición de red es una falla y no se elige: ocurre. Mejor formulado: ante una partición, consistente o disponible.
* Hay definiciones contradictorias de disponibilidad. Muchos sistemas "de alta disponibilidad" no cumplen la de CAP.
* Su alcance es estrecho: un modelo (linealizabilidad) y una falla (partición). No dice nada de demoras, nodos muertos u otros costos. Resultados más precisos lo superaron. Hoy tiene interés sobre todo histórico.
* Las etiquetas CP y AP tienen fallas. El libro recomienda evitarlas.

El costo real es otro y es permanente. La RAM de un procesador de varios núcleos no es linealizable sin una barrera de memoria: cada núcleo tiene su caché. Se pierde la garantía por rendimiento, no por tolerancia a fallas. Muchas bases hacen lo mismo. La linealizabilidad es lenta siempre, no solo durante una falla. Attiya y Welch prueban que su tiempo de respuesta es al menos proporcional a la incertidumbre de las demoras de red. No existe un algoritmo más rápido; los modelos más débiles sí lo son.

En el arnés: una `D-n` no dice "AP" ni "CP". Dice, por operación, qué pasa cuando no llega a quien decide: error, espera o dato viejo marcado como tal. Y cuenta la latencia: leer siempre de la primaria cuesta siempre.

### Orden y causalidad

El orden vuelve en todo el libro: el líder ordena el log de replicación, la serializabilidad simula un orden serial, los relojes intentan decir qué escritura fue después. Una razón de fondo es la causalidad. La pregunta va antes que la respuesta. La fila se crea antes de modificarse. En el *write skew*, salir de guardia depende de lo que se observó. Una foto consistente es consistente con la causalidad: si contiene la respuesta, contiene la pregunta. Un sistema que respeta ese orden es causalmente consistente; el *snapshot isolation* lo es.

| Orden | Modelo | Qué significa |
| --- | --- | --- |
| Total | Linealizabilidad | Dos operaciones cualesquiera se comparan. Hay una sola línea de tiempo, sin concurrencia. |
| Parcial | Causalidad | Dos operaciones relacionadas se ordenan; dos concurrentes no se comparan. La historia se ramifica y se une, como en Git. |

La linealizabilidad implica causalidad. Por eso preserva el orden aun entre varios canales sin hacer nada especial. Ese es su atractivo y su costo. El libro señala un punto medio: la consistencia causal es el modelo más fuerte que no se frena por las demoras de red y sigue disponible ante fallas de red. Muchos sistemas que parecen pedir linealizabilidad solo piden causalidad. En 2017 esa investigación era reciente y había llegado poco a producción.

Para capturar la causalidad hay que saber qué sabía un nodo cuando escribió. La pregunta es la de una investigación: ¿el director sabía X cuando decidió Y? Una réplica no aplica una operación hasta haber aplicado las que la preceden. Los *version vectors* se generalizan para eso. La base necesita saber qué versión leyó la aplicación: por eso la versión leída vuelve en la escritura.

En el arnés: el `version` que el cliente lee y devuelve en el `UPDATE` es esa marca de "lo que sabía al decidir". Un evento que depende de un estado lleva la versión del agregado que vio. El consumidor que recibe la versión 7 sin haber aplicado la 6 espera o reintenta.

### Números de secuencia y timestamps de Lamport

Rastrear toda dependencia causal no es práctico: una aplicación lee mucho antes de escribir. La alternativa son números de secuencia de un reloj lógico: contadores, no la hora. Son compactos y dan un orden total. Pueden ser consistentes con la causalidad: si A causó B, A tiene número menor. Con un líder es fácil: el líder numera cada operación del log, y un seguidor que aplica en ese orden queda causalmente consistente aunque vaya atrasado.

Sin un líder único, el libro describe tres generadores que escalan mejor pero no respetan la causalidad: pares e impares por nodo (o bits con el identificador del nodo), la hora física de cada operación, y bloques prerreservados (1 a 1.000 para un nodo, 1.001 a 2.000 para otro). Los nodos avanzan a ritmos distintos, los relojes se desfasan y los bloques no dicen nada del orden real. Un UUID aleatorio también da un orden total, pero no dice qué pasó primero.

El *Lamport timestamp*, propuesto por Leslie Lamport en 1978, sí respeta la causalidad. Es el par (contador, identificador de nodo): se compara el contador y, si empata, el nodo. La clave: cada nodo y cada cliente lleva el máximo contador que vio y lo manda en cada petición. Quien recibe un máximo mayor que el suyo salta a ese valor. En el ejemplo del libro, el nodo 1 tenía 1, recibe 5 de un cliente y su siguiente operación lleva 6. No es un *version vector*: este distingue lo concurrente de lo causal; Lamport siempre impone un orden total y no lo distingue. A cambio, es más compacto.

Y no alcanza. Para un nombre de usuario único, "gana el timestamp menor" sirve después, cuando ya se juntaron todas las operaciones. No sirve al decidir ahora: el nodo no sabe si otro está registrando el mismo nombre con un número menor. Tendría que preguntarle a cada nodo, y con uno caído el sistema se detiene. Hace falta saber cuándo el orden quedó cerrado.

| Generador | ¿Sirve para decidir orden en el arnés? |
| --- | --- |
| Secuencia o `bigserial` de la primaria | Identifica. Ordena la asignación, no la confirmación. Deja huecos si la transacción aborta (documentación de PostgreSQL, no el libro). |
| `created_at` o `NOW()` de procesos distintos | No: es un reloj físico (`ddia-08-problemas-distribuidos`). |
| UUID aleatorio | No. |
| Fila contador bloqueada en la transacción | Sí, sin huecos, a costa de serializar a quien numera (documentación de PostgreSQL). |
| Partición de un log por agregado | Sí, dentro del agregado. |

En el arnés, inferencia de la idea de "orden cerrado": un relay que avanza "desde el último ID visto" puede saltarse un ID menor que se confirma después. El relay del Outbox elige filas por estado, no por un ID que supone cerrado (`patrones-datos-ddia.md`).

### Broadcast de orden total

Un líder ordena todo en un solo núcleo. El problema es escalar más allá de ese líder y sobrevivir a su caída. En la literatura se llama *total order broadcast* (o *atomic broadcast*, nombre que el libro considera confuso). Pide dos propiedades de seguridad, aun con nodos o red en falla: entrega confiable (si un nodo recibe un mensaje, lo reciben todos) y entrega en el mismo orden en todos. Una base particionada con un líder por partición suele ordenar solo dentro de cada partición; ordenar entre todas pide coordinación extra.

Usos que el libro nombra:

* ZooKeeper y etcd lo implementan. Es la pista de su parentesco con el consenso.
* Replicación de bases: si cada mensaje es una escritura y todas las réplicas las aplican en el mismo orden, quedan iguales. Es la *state machine replication*.
* Transacciones serializables como procedimientos deterministas, ejecutados en el mismo orden en cada nodo.
* El orden queda fijo al entregar: nadie inserta un mensaje antes de uno ya entregado. Eso lo hace más fuerte que ordenar por timestamps. Visto de otro modo, es un log.
* Un servicio de locks con *fencing tokens*: el número de cada mensaje crece siempre y sirve de turno. En ZooKeeper se llama `zxid`.

Sobre este log se construye almacenamiento linealizable. Para reclamar un nombre: se agrega al log un mensaje tentativo, se espera a verlo de vuelta y se mira cuál fue el primer reclamo de ese nombre. Si es el propio, se confirma; si no, se aborta. Todos ven el mismo orden y acuerdan el ganador. Así las escrituras son linealizables, pero leer de un almacén que se actualiza en forma asíncrona puede dar un dato viejo. Eso es consistencia secuencial, algo más débil. Para leer de forma linealizable: secuenciar la lectura por el log (las lecturas de quórum de etcd se parecen), pedir la última posición y esperar a llegar (el `sync()` de ZooKeeper), o leer de una réplica actualizada en forma síncrona (*chain replication*).

Al revés también funciona. Con un entero linealizable con incremento atómico, cada mensaje toma un número y se entrega en orden. Esos números no tienen huecos: quien entregó el 4 y recibe el 6 espera al 5. Esa es la diferencia clave con los timestamps de Lamport. Hacer ese entero tolerante a fallas termina en un algoritmo de consenso. Está probado que el CAS linealizable, el incremento atómico y el broadcast de orden total equivalen al consenso.

En el arnés: el orden total disponible es el de la primaria o el de una partición de log. Con varias particiones no hay orden entre ellas. No hace falta Kafka para tener orden: la regla "sin Kafka salvo volumen real" es de `patrones-datos-ddia.md`.

### Consenso, commit atómico y 2PC

Consenso es lograr que varios nodos acuerden algo. Muchos sistemas fallidos nacieron de creer que era fácil. Dos casos lo piden: elegir líder sin *split brain*, y el *atomic commit*, donde todos los nodos de una transacción confirman o todos abortan. El resultado FLP (Fischer, Lynch y Paterson) prueba que ningún algoritmo llega siempre al consenso si un nodo puede caer. Pero lo prueba en el modelo asíncrono, sin relojes ni timeouts. Con timeouts, aunque a veces sospechen mal, o con números aleatorios, el problema tiene solución. En la práctica se alcanza.

En un solo nodo, el commit depende del orden de escritura en disco: primero los datos, después el registro de commit. El disco de ese nodo decide. Con varios nodos, mandar "confirma" a cada uno no basta: uno detecta una violación de restricción, a otro se le pierde el mensaje, otro cae antes de escribir su registro. Y un commit es irrevocable: lo confirmado ya es visible y otros se apoyan en ello. Una transacción compensatoria puede deshacer el efecto después, pero para la base es otra transacción. La corrección entre las dos es problema de la aplicación.

El *two-phase commit* (2PC) agrega un *coordinator* (gestor de transacciones), a menudo una librería dentro del proceso de la aplicación. No confundirlo con 2PL: uno da commit atómico, el otro aislamiento serializable.

1. La aplicación pide un ID de transacción global y hace sus lecturas y escrituras en transacciones locales de cada participante.
2. Al confirmar, el coordinador manda *prepare*. El participante escribe todo a disco, revisa conflictos y restricciones, y al votar "sí" renuncia a abortar.
3. Con todos los votos, el coordinador decide y escribe la decisión en su log. Ese es el punto de commit.
4. Manda commit o abort y reintenta para siempre hasta que cada participante lo aplique.

Hay dos puntos sin vuelta: el "sí" del participante y la decisión del coordinador. Si el coordinador cae después de los "sí", el participante queda *in doubt*: no puede abortar ni confirmar solo, porque otro ya pudo hacer lo contrario. Solo queda esperar a que el coordinador vuelva y lea su log. El *three-phase commit* busca no bloquearse, pero supone demoras acotadas, y un timeout no detecta caídas de forma confiable. Por eso 2PC se sigue usando.

### Transacciones distribuidas en la práctica

El libro les da reputación mixta. Dan una garantía difícil de lograr de otra forma, pero traen problemas operativos. Muchos servicios en la nube no las ofrecen. Se informó que las transacciones distribuidas de MySQL son más de 10 veces más lentas que las de un nodo. El costo sale del `fsync` extra para recuperarse y de los viajes de red adicionales.

Hay dos tipos. Las internas de una base distribuida usan el mismo software en todos los nodos y pueden optimizar: suelen andar bien. Las heterogéneas cruzan tecnologías distintas, como dos bases de proveedores distintos o una base y un broker. Esas prometen, por ejemplo, procesar un mensaje exactamente una vez: el ack del mensaje y las escrituras se confirman juntos. Solo funciona si todo participante habla el mismo protocolo. Un servidor de correo sin 2PC puede mandar el correo dos veces.

XA, estándar de 1991, es una API en C para hablar con el coordinador, no un protocolo de red. En Java llega por JTA. El coordinador suele vivir en el proceso de la aplicación y guarda su log en el disco local. Si ese proceso muere, los participantes preparados quedan en duda hasta que reinicie y lea su log. La base no puede llamar al coordinador.

El problema de fondo son los locks. Una transacción en duda retiene sus locks de fila. Si el coordinador tarda 20 minutos en volver, los locks duran 20 minutos. Si perdió su log, duran para siempre, o hasta que un administrador decida a mano y bajo presión. Reiniciar la base no ayuda: debe conservar esos locks. Las "decisiones heurísticas" de XA dejan a un participante resolver solo. El libro advierte que eso probablemente rompe la atomicidad y sirve solo para catástrofes.

Límites que el libro enumera:

* El coordinador es en sí una base: sin réplica, es un punto único de falla. Muchos no vienen con alta disponibilidad.
* Su log vuelve con estado al servidor de aplicación, que deja de ser desechable.
* XA es el mínimo común: no detecta *deadlocks* entre sistemas ni funciona con SSI.
* Todo participante debe responder. Una parte rota hace fallar la transacción: amplifica las fallas.

| Lo que 2PC daría | Cómo lo da el arnés |
| --- | --- |
| Entidad y evento juntos | Outbox en la transacción local (`patrones-datos-ddia.md`) |
| Mensaje procesado una vez | El consumidor deduplica por el ID del evento con una restricción única, en la transacción de su efecto (fondo en `ddia-11-procesamiento-de-streams`) |
| Deshacer en otro servicio | Compensación explícita, con su AC |
| Efecto externo sin 2PC | `Idempotency-Key` y resultado en duda resuelto por consulta (`patrones-datos-ddia.md`) |

### Consenso tolerante a fallas

Formalmente, uno o más nodos proponen valores y el algoritmo decide uno. En una venta del último asiento, cada nodo propone a su cliente y la decisión dice quién se lo lleva. Propiedades:

* Acuerdo uniforme: ningún par de nodos decide distinto.
* Integridad: ningún nodo decide dos veces.
* Validez: lo decidido lo propuso algún nodo.
* Terminación: todo nodo que no cae termina decidiendo.

Las tres primeras se cumplen con un "dictador" fijo, pero si cae nadie decide. Es lo que pasa con el coordinador de 2PC. La terminación es la tolerancia a fallas, una propiedad de progreso; las otras son de seguridad. Para terminar hace falta una mayoría de nodos sanos. La seguridad, en cambio, se mantiene aunque caiga la mayoría: una caída grande detiene el sistema, pero no lo hace decidir mal. Casi todos los algoritmos suponen nodos honestos; tolerar nodos bizantinos exige que sean menos de un tercio.

Los algoritmos conocidos son Viewstamped Replication, Paxos, Raft y Zab. El libro desaconseja implementar uno propio. Casi todos deciden una secuencia de valores: son broadcast de orden total, que equivale a rondas repetidas de consenso.

Para elegir un líder hace falta consenso, y el consenso usa un líder. La salida es la época (*ballot number* en Paxos, *view number* en Viewstamped Replication, *term number* en Raft). Cada elección sube la época, y dentro de una época el líder es único. Ante dos líderes, gana el de época mayor. Un líder no confía en sí mismo: para cada decisión pide los votos de un quórum, y un nodo vota solo si no conoce una época mayor. Los quórums de la elección y de la propuesta se solapan. Si la votación no revela una época mayor, el líder sigue siéndolo. Frente a 2PC: el coordinador no se elige, 2PC pide el "sí" de todos y no solo de una mayoría, y el consenso define cómo se recuperan los nodos tras elegir un líder nuevo.

En el arnés: la época es el mismo número de turno que protege un recurso. Un `Lease` de Kubernetes cuenta sus cambios de dueño en `leaseTransitions` (documentación de Kubernetes, no el libro). Si el recurso compara ese número, cumple el papel de la época.

### Límites del consenso

Votar antes de decidir es replicación síncrona, y muchas bases eligen la asíncrona por rendimiento, aceptando perder algo en un failover. El consenso pide mayoría estricta: tres nodos toleran una caída, cinco toleran dos. Si la red se parte, solo avanza el lado mayoritario. La mayoría de los algoritmos suponen un conjunto fijo de nodos; cambiarlo en marcha está mucho menos estudiado. Detectan caídas por timeout. En redes con demoras variables, un nodo cree muerto al líder sin estarlo, y las elecciones frecuentes hunden el rendimiento. El libro cita un borde de Raft: con un solo enlace inestable, el liderazgo puede rebotar entre dos nodos sin que el sistema avance.

En el arnés: el servicio gestionado ya paga estos costos. El SDD no despliega un clúster de consenso de dos nodos; si despliega uno propio, son tres o cinco y lo declara.

### Servicios de membresía y coordinación

ZooKeeper y etcd tienen una API parecida a una base clave-valor, pero no son una base de propósito general. Rara vez se usan directo: otros sistemas se apoyan en ellos por debajo, y el libro nombra HBase, Hadoop YARN, OpenStack Nova y Kafka. Guardan pocos datos, que caben en memoria, replicados con broadcast de orden total tolerante a fallas. ZooKeeper sigue el modelo de Chubby, el servicio de locks de Google. Lo que ofrecen:

* Operaciones atómicas linealizables: un CAS da un lock. Un lock distribuido suele ser un *lease* con vencimiento, para que se libere si el cliente muere.
* Orden total de operaciones: cada una lleva un número que crece (`zxid`, `cversion`), útil como *fencing token*.
* Detección de fallas: sesiones con latidos. Si los latidos cesan más que el timeout, la sesión muere y sus *ephemeral nodes* (y los locks atados a ellos) desaparecen.
* Avisos de cambio: un cliente se entera de que otro entró o cayó sin consultar a cada rato.

De todo eso, solo las operaciones atómicas necesitan consenso. La combinación es lo que los hace útiles para elegir un primario entre instancias (también para planificadores de trabajos) y para repartir particiones al sumar o perder nodos. Es difícil aun con librerías como Curator, pero mucho mejor que escribir consenso propio, que tiene un mal historial. Corren en un número fijo de nodos, en general tres o cinco, y atienden a muchos clientes: la coordinación se tercerizó. Sus datos cambian lento, en minutos u horas, del tipo "este nodo es líder de la partición 7". No sirven para el estado del negocio, que cambia miles o millones de veces por segundo.

El descubrimiento de servicios (ZooKeeper, etcd, Consul) no necesita consenso. El DNS no es linealizable y un resultado algo viejo no suele molestar; importa más que esté disponible. La elección de líder sí lo necesita. Algunos sistemas de consenso ofrecen réplicas de solo lectura, que no votan, para lecturas que no piden linealizabilidad.

Los servicios de membresía vienen de investigación de los años 80, usada por ejemplo en control de tráfico aéreo. Como no se detecta una caída con certeza, se acopla la detección al consenso: los nodos acuerdan quién está vivo. Puede declararse muerto a un nodo vivo, pero el acuerdo sigue siendo útil: "líder es el miembro de número más bajo" solo funciona si todos ven los mismos miembros.

| Necesidad | Fuente en el arnés |
| --- | --- |
| Lock corto dentro de una operación de base | `pg_advisory_xact_lock` o `SELECT ... FOR UPDATE` en la primaria. Se liberan al terminar la transacción. El lock de sesión no respeta el rollback y vive lo que viva la conexión del pool (documentación de PostgreSQL). |
| Un solo ejecutor entre réplicas en Kubernetes | Un `Lease` de `coordination.k8s.io`, que se toma con control optimista y vence si el dueño no lo renueva (documentación de Kubernetes). |
| Coordinación entre varios servicios | etcd o ZooKeeper gestionado. |
| Descubrimiento de servicios | El DNS de la plataforma. No necesita consenso. |

### Lo que se reduce a consenso

El resumen del capítulo junta problemas equivalentes: quien resuelve uno resuelve los demás.

| Problema equivalente | Quién lo decide en el arnés |
| --- | --- |
| Registro con CAS linealizable | `UPDATE ... WHERE version = $n` en la primaria |
| Commit atómico | La transacción local; entre servicios, Outbox y compensación |
| Broadcast de orden total | El log de la primaria, o una partición de log por agregado |
| Locks y leases | Lock de la primaria o lease de un servicio gestionado |
| Membresía y coordinación | La plataforma o un servicio de coordinación gestionado |
| Restricción de unicidad | `UNIQUE` en la base |

Con un solo nodo, o con todo el poder en un líder, todo eso es fácil. Por eso una base de un líder da operaciones linealizables, unicidad y un log ordenado. El problema es cuando ese líder cae. El libro da tres salidas: esperar a que vuelva, como hacen muchos coordinadores XA/JTA, sin terminación garantizada; un failover manual, el consenso "por acto divino" de un operador, a velocidad humana; o un algoritmo probado que elija solo. Tener líder solo patea el problema: el consenso sigue haciendo falta para elegirlo, aunque con menos frecuencia. Si algo se reduce a consenso y tiene que tolerar fallas, el libro aconseja algo como ZooKeeper. Y no todo sistema necesita consenso: con varios líderes o sin líder se convive con historias que se ramifican y se unen.

En el arnés: el failover de la base gestionada lo resuelve el proveedor. El SDD declara qué pasa con lo confirmado que no alcanzó a replicarse (`ddia-05-replicacion`).

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | `## Datos e integraciones` nombra cada invariante de una sola verdad y quién lo decide. Cada `D-n` dice, por operación, la garantía, la conducta ante una partición y el costo en latencia, sin CAP. Sin 2PC entre servicios. Lock o líder de un servicio gestionado. |
| Implementer | Restricción `UNIQUE` y violación traducida a error de negocio. Sentencia condicional para saldo y stock. Lecturas que deciden, en la primaria. Correlativo con fila contador. Lock de transacción o lease, con número de turno y trabajo idempotente. Test de dos altas concurrentes. |
| Revisor (con `datos \| si`) | Lee la checklist. La severidad sale del registro: leer y luego insertar sin restricción y una transacción XA o 2PC entre servicios son mayores de `datos`. Lo que no tiene severidad propia va a `## Observaciones`, salvo que caiga en otra norma. |

### Conflictos cerrados

* 2PC y XA como solución del commit heterogéneo y del procesamiento exactamente una vez (libro) frente a "sin 2PC entre servicios" (arnés). Gana el arnés. El propio capítulo documenta el precio: bloqueo en duda, locks retenidos, coordinador como punto único, servidores con estado y fallas amplificadas. Va Outbox con consumidor idempotente.
* [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) atribuía a 2PC "cuellos de botella". Se corrigió con DDIA con el diagnóstico del capítulo: 2PC logra la atomicidad, y su problema principal es de disponibilidad y de operación. La conclusión, Outbox, no cambia.
* Validación de unicidad en la capa de aplicación (un validador de "único" del framework) frente a la restricción de la base. Gana la base. La validación previa solo adelanta un mensaje amable.
* OCC con `version` (norma `datos`) frente al alta de una fila que aún no existe. En un alta no hay `version` que comparar: decide la restricción única. Las dos reglas conviven.
* CAP como argumento de una `D-n` frente a la crítica del libro. Gana el libro: la decisión se describe por operación.
* Consenso o elección de líder propios frente a un servicio gestionado. Gana el servicio: el libro desaconseja implementarlo.
* Linealizabilidad en todo "por seguridad" frente a su costo permanente. Gana pedirla solo donde un invariante la exige. Lo demás declara el atraso aceptado.
* Orden total con un broker frente a "sin Kafka salvo volumen real". Gana `patrones-datos-ddia.md`: la primaria ya ordena, y un log particionado solo ordena por partición.
* Restricción laxa con compensación (libro, capítulo 12) frente a restricción estricta. La decide el PRD por escrito. Sin esa línea, es estricta.
