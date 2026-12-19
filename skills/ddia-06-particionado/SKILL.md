---
name: ddia-06-particionado
description: "Usar en harness-flow al redactar el SDD (rol producto) cuando un dato o su carga puede no caber en un solo nodo: si particionar o no, clave de particion, puntos calientes, indices secundarios locales o globales, rebalanceo y enrutamiento de peticiones. Designing Data-Intensive Applications (Kleppmann), capitulo 6."
---

# Particionado (DDIA, cap. 6)

Esta skill decide si una feature reparte sus datos entre varios nodos y, si lo hace, cómo: la clave de partición, el punto caliente, el índice secundario, el rebalanceo y quién enruta cada petición. La usa el rol producto al escribir `## Datos e integraciones` y `## Decisiones` del SDD. El punto de partida del arnés es no particionar. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto, al redactar el SDD.

Disparadores:

- El PRD declara un volumen de datos o un ritmo de escrituras que pone en duda un solo PostgreSQL con réplicas.
- Alguien propone *sharding*, una base distribuida, particiones de tabla o "una base por cliente".
- El sistema es multi-tenant y uno de los tenants es mucho más grande que el resto.
- Una sola clave concentra la carga: el día de hoy, la cuenta famosa, el folio del evento.
- Una búsqueda por un campo que no es la clave tendría que consultar todas las particiones.
- Vas a escribir una `D-n` que nombra particiones, nodos o rebalanceo.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature. Basta `normas.py --ref ddia-06-particionado --seccion checklist --feature <id>`.

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Líder y seguidores, réplicas de lectura, retraso de réplica | `ddia-05-replicacion` |
| Índices dentro de un nodo: B-tree, LSM, índice compuesto | `ddia-03-almacenamiento-e-indices` |
| Escritura atómica que toca varias particiones | `ddia-07-transacciones` y `ddia-09-consistencia-y-consenso` |
| Nodo lento que parece muerto, detección de fallos | `ddia-08-problemas-distribuidos` |
| Consenso y servicio de coordinación | `ddia-09-consistencia-y-consenso` |
| Topic particionado por clave, índice global alimentado por un log | `ddia-11-procesamiento-de-streams` y `ddia-12-datos-derivados-y-correccion` |
| Consulta paralela de análisis y joins distribuidos | `ddia-10-procesamiento-por-lotes` |
| Percentiles y latencia de cola | `ddia-01-confiable-escalable-mantenible` |
| Escala vertical y réplicas antes que Kafka, Outbox, CQRS | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Base por servicio: partir servicios no es partir datos | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Filtro por tenant en cada consulta | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Orden de magnitud y N+1 | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |

## Reglas del paso

1. No particiones por defecto. El SDD parte de un solo PostgreSQL, con escala vertical y réplicas de lectura. Particionar entra solo por una `D-n`, que además decide las copias de cada partición (`ddia-05-replicacion`) (cap. 6).
2. La `D-n` de particionado trae la cifra que la obliga: volumen del dato, escrituras o lecturas por segundo. Dice por qué un nodo con réplicas no alcanza y de dónde sale la cifra (cap. 6).
3. Separa las dos cosas que se llaman igual. La partición de tabla de PostgreSQL en un nodo sirve para podar o archivar. No reparte carga entre máquinas. La `D-n` dice cuál de las dos usa (cap. 6; distinción del arnés).
4. Elige la clave por la consulta más frecuente: esa consulta lleva la clave y toca una sola partición. La `D-n` lista las consultas que no la llevan (cap. 6).
5. Usa rango de clave solo si se piden rangos sobre la clave. El primer componente nunca crece con el tiempo: una fecha o un id secuencial mandan toda escritura a la última partición (cap. 6).
6. Usa hash de clave si buscas reparto parejo y nadie pide rangos. Si hacen falta rangos dentro de una entidad, usa clave compuesta: la primera parte elige la partición y la segunda ordena (cap. 6).
7. El hash que elige la partición es estable entre procesos, versiones y lenguajes. No uses el hash nativo de cadenas del lenguaje (cap. 6).
8. En multi-tenant, el `tenant_id` es la primera candidata a clave. La `D-n` dice qué pasa con el tenant más grande. La clave de partición no reemplaza el filtro por tenant de cada consulta (cap. 6; norma `seguridad`).
9. Nombra la clave caliente previsible y su táctica. El sufijo aleatorio va solo en las claves calientes. Registra cuáles están partidas y cuenta el costo de la lectura que junta los pedazos (cap. 6).
10. Por cada búsqueda que no usa la clave, decide índice local o global. El local escribe en una partición y lee en todas. El global lee en una, escribe en varias y casi siempre llega con retraso (cap. 6).
11. Un índice global o una vista pueden llegar con retraso. Entonces el AC que lee justo después de escribir declara qué ve el usuario y en cuánto tiempo (cap. 6).
12. Un índice que vive en otro almacén se alimenta por Outbox o por el log de cambios. Nunca por una segunda escritura desde el código (cap. 6; norma `datos`).
13. Nunca asignes claves a nodos con `hash(clave) % N`: al cambiar N se mueve casi todo. Usa muchas particiones fijas repartidas entre los nodos, o rangos de hash (cap. 6).
14. Nombra la estrategia de rebalanceo y su número: particiones fijas con margen de crecimiento, dinámicas con pre-división si la base arranca vacía, o proporcionales a los nodos (cap. 6).
15. En un clúster que operas, una persona aprueba el rebalanceo. Si es automático, la `D-n` dice qué evita que un nodo lento dispare una cascada (cap. 6).
16. Nombra quién enruta cada petición y de dónde saca el mapa de particiones. Usa el enrutamiento del producto o un servicio de coordinación. No escribas uno propio (cap. 6).
17. Una escritura que toca dos particiones no es atómica gratis. Si un caso de uso la necesita, la `D-n` dice cómo y cita `ddia-07-transacciones` o el Outbox (cap. 6).
18. Una consulta de análisis que recorre casi todo el dato no se diseña como *scatter/gather* sobre la base transaccional. Va a un motor que paraleliza o a una proyección (cap. 6).

## Checklist

Se contesta mirando el SDD. El revisor la usa sobre el diff cuando la feature toca una base particionada.

### Si hace falta particionar (cap. 6)

- [ ] ¿El SDD trae la cifra (tamaño, escrituras o lecturas por segundo) que un PostgreSQL con réplicas no sostiene, y su fuente?
- [ ] ¿La `D-n` de particionado tiene `Descartada:` con la escala vertical o con las réplicas de lectura, y el porqué?
- [ ] ¿El cuello que se quiere resolver es de verdad el volumen, o es una consulta sin índice, un N+1 o un bloqueo?
- [ ] ¿Queda claro si es partición de tabla en un nodo (poda, archivo) o reparto entre nodos?
- [ ] Si reparte entre nodos, ¿lo hace un producto que particiona y enruta, y no un *sharding* escrito en la aplicación?
- [ ] ¿La `D-n` decide también cuántas copias tiene cada partición y dónde viven?

### Clave de partición (cap. 6)

- [ ] ¿La `D-n` nombra la clave y la consulta más frecuente que se resuelve en una sola partición?
- [ ] ¿Lista las consultas que no llevan la clave y harán *scatter/gather*, con su frecuencia?
- [ ] Si es por rango, ¿el primer componente de la clave no crece con el tiempo?
- [ ] Si es por hash, ¿alguien pide rangos sobre esa clave? Entonces, ¿se usa clave compuesta?
- [ ] ¿La función de hash es estable entre procesos, versiones y lenguajes, y no es la nativa del lenguaje?
- [ ] En multi-tenant, ¿la clave empieza por `tenant_id`, o la `D-n` dice por qué no?
- [ ] ¿Cada consulta sigue filtrando por tenant aunque la clave ya lo enrute?

### Carga sesgada y puntos calientes (cap. 6)

- [ ] ¿El SDD nombra la clave más caliente previsible (el tenant grande, la cuenta famosa, el día de hoy) y su carga?
- [ ] ¿Dice qué pasa cuando una sola clave recibe gran parte de las escrituras?
- [ ] Si una clave se parte con sufijo aleatorio, ¿se parten solo las calientes, con un registro de cuáles?
- [ ] ¿La lectura de una clave partida junta todos los sufijos, y su costo está contado?
- [ ] ¿Hay una métrica de carga por partición que muestre el sesgo antes de que duela?

### Índices secundarios (cap. 6)

- [ ] ¿Cada búsqueda por un campo que no es la clave tiene decidido índice local o global?
- [ ] Con índice local, ¿el SDD acepta que la lectura va a todas las particiones y paga su latencia de cola?
- [ ] Con índice global, ¿el AC declara el retraso: qué ve el usuario justo después de escribir?
- [ ] ¿Un índice o una vista en otro almacén se alimenta por Outbox o por el log, y no por una segunda escritura?
- [ ] ¿Una búsqueda que combina dos filtros cabe en una partición, o la `D-n` acepta el costo de consultarlas todas?

### Rebalanceo (cap. 6)

- [ ] ¿Aparece `hash(clave) % N` con N igual al número de nodos, bases o shards?
- [ ] ¿La estrategia está nombrada: particiones fijas, dinámicas o proporcionales a los nodos?
- [ ] Con particiones fijas, ¿el número deja margen para el crecimiento previsto sin un costo fijo absurdo?
- [ ] Con particiones dinámicas, ¿la base vacía arranca con una sola partición? ¿Hace falta pre-división?
- [ ] ¿La base sigue aceptando lecturas y escrituras mientras mueve datos?
- [ ] ¿Quién aprueba un rebalanceo? ¿Puede dispararlo un nodo que solo está lento?

### Enrutamiento y operaciones entre particiones (cap. 6)

- [ ] ¿El SDD dice quién decide a qué nodo va cada petición: cualquier nodo, una capa de enrutamiento o el cliente?
- [ ] ¿El mapa de particiones lo mantiene el producto o un servicio de coordinación, y no una tabla a mano?
- [ ] ¿Algún caso de uso escribe en dos particiones a la vez? ¿Qué pasa si una escritura falla y la otra no?
- [ ] ¿Las consultas de análisis que recorren todo van a otro motor y no a un *scatter/gather* sobre la base transaccional?

## Capítulo 6 — Particionado

Particionar es partir a propósito una base grande en bases chicas. Cada registro pertenece a una sola partición. El libro advierte que no tiene que ver con la partición de red, que es un fallo y va en el capítulo 8. Los productos le dan otros nombres: *shard* (MongoDB, Elasticsearch, SolrCloud), *region* (HBase), *tablet* (Bigtable), *vnode* (Cassandra, Riak), *vBucket* (Couchbase).

El motivo es la escala. En una arquitectura *shared-nothing*, cada nodo atiende sus particiones con su disco y su CPU. La consulta que toca una partición escala al sumar nodos. La consulta grande que cruza muchas se puede paralelizar, pero cuesta bastante más. El libro ubica el origen en los años ochenta (Teradata, Tandem NonStop SQL). Los fundamentos valen igual para cargas transaccionales y analíticas.

En el arnés, casi ninguna feature llega aquí. La regla de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (sección 7) pone primero la escala vertical de PostgreSQL y las réplicas de lectura. El capítulo da los criterios para el día en que eso no alcanza.

### Particionado y replicación

Partir y replicar se combinan. Cada partición tiene copias en varios nodos para tolerar fallos. Un nodo guarda varias particiones: puede ser líder de unas y seguidor de otras. Lo que el capítulo 5 dice de la replicación vale para cada partición. Las dos elecciones son casi independientes.

En el arnés: la `D-n` de particionado decide también la réplica de cada partición, con el criterio de `ddia-05-replicacion`. Un SDD que reparte datos y no dice cuántas copias tiene cada pedazo está incompleto.

### Repartir datos clave-valor

La meta es repartir parejo el dato y la carga. En teoría, 10 nodos sostienen 10 veces el dato y el tráfico de uno. Si el reparto es injusto, hay sesgo (*skew*). La partición con carga desmedida es un punto caliente (*hot spot*). En el caso extremo, 9 de 10 nodos esperan mientras uno se satura.

Asignar cada registro a un nodo al azar reparte bien, pero después no sabes dónde está nada: toda lectura consulta todos los nodos. Por eso la partición se calcula desde la clave.

En el arnés: la `D-n` dice cómo se calcula la partición desde la clave. "Se reparte solo" no es una decisión.

### Por rango de clave

Cada partición tiene un tramo continuo de claves, como los tomos de una enciclopedia. Con los bordes conocidos, se sabe qué partición tiene cada clave. Los bordes no van a distancias iguales: se ajustan a cómo se reparte el dato. Los fija un administrador o la base.

Dentro de la partición las claves quedan ordenadas. Eso abarata la consulta por rango y permite usar la clave como índice compuesto. El costo es el punto caliente. El libro usa sensores cuya clave es la fecha y hora de la medición. Todas las escrituras van a la partición de hoy y las demás quedan quietas. El arreglo es anteponer el nombre del sensor. La escritura se reparte entre sensores, pero leer varios sensores en un tramo de tiempo pide una consulta por sensor.

En el arnés: una clave que empieza por `created_at`, por la fecha del folio o por un id secuencial repite el caso del sensor. La `D-n` antepone la entidad dueña (tenant, cuenta, sensor) y acepta una consulta por entidad.

### Por hash de clave

Una buena función de hash convierte claves sesgadas en números parejos. No necesita ser criptográfica: el libro cita MD5 en Cassandra y MongoDB, y Fowler–Noll–Vo en Voldemort. El hash nativo del lenguaje puede no servir. El libro da `Object.hashCode()` de Java y `Object#hash` de Ruby: la misma clave puede dar otro valor en otro proceso. En los stacks del arnés pasa lo mismo: Python sala el hash de las cadenas en cada proceso, y el .NET actual aleatoriza por proceso el hash de cadenas.

Cada partición toma un tramo de valores de hash. Los bordes pueden ir parejos o elegirse al azar. Al segundo caso a veces se le llama *consistent hashing* (Karger y otros). El libro aconseja evitar el término: no tiene que ver con la consistencia de réplicas ni con la de ACID, y para bases de datos funciona mal. Mejor decir particionado por hash.

El precio es perder el rango. Claves vecinas quedan esparcidas. En MongoDB con *sharding* por hash, el rango consulta todas las particiones. Riak, Couchbase y Voldemort no ofrecen rango sobre la clave primaria. Cassandra da un punto medio: en una clave compuesta, solo la primera parte se hashea y las demás ordenan dentro de la partición. Con `(user_id, update_timestamp)` se leen las publicaciones de un usuario en un intervalo, ordenadas, desde una sola partición.

En el arnés: la clave compuesta es la forma natural del multi-tenant. `(tenant_id, ...)` manda todo un tenant a una partición y deja ordenar dentro de él. El hash que elige la partición sale de una función fija y documentada, no de `GetHashCode()` ni de `hash()`.

### Carga sesgada y puntos calientes

El hash no salva a una clave que recibe toda la carga: la misma clave da el mismo hash. El libro pone el caso de la celebridad con millones de seguidores. Cuando hace algo, llueven escrituras sobre su id o sobre el de su publicación. La mayoría de los sistemas no lo compensan solos. Le toca a la aplicación.

La táctica simple es sumar un número aleatorio al principio o al final de la clave caliente. Dos dígitos la parten en 100 claves que caen en particiones distintas. Cuesta en dos lados. La lectura tiene que leer las 100 y juntarlas. Y hay que llevar la cuenta de qué claves están partidas, porque partir las frías solo agrega costo.

En el arnés: en multi-tenant, la celebridad es el tenant grande. El SDD nombra el más grande previsible, su parte de la carga y la táctica: partición propia, sufijo solo para él, o aceptar el punto caliente. La métrica de carga por partición es lo que avisa a tiempo.

### Índices secundarios por documento

El índice secundario busca por un valor, no por la clave: todos los autos rojos. No calza con las particiones. El libro usa un sitio de autos usados, partido por id de aviso, que filtra por color y por marca.

Con el índice por documento, o local, cada partición indexa solo sus documentos. Escribir toca una sola partición. Leer por color obliga a preguntar a todas y juntar: *scatter/gather*. Aunque vaya en paralelo, la lectura espera a la partición más lenta y amplifica la latencia de cola. Los fabricantes recomiendan diseñar la clave para que la búsqueda frecuente caiga en una partición. Con dos filtros a la vez eso rara vez se logra.

Una nota del capítulo avisa contra mantener el índice a mano en código de aplicación: una carrera o una escritura a medias lo desincroniza.

En el arnés: si el índice vive en la misma base y en la misma transacción, no hay problema. Si vive en otro almacén (un buscador, una caché), escribirlo desde el código después de la base es doble escritura. La norma `datos` la marca bloqueante. Ese índice se alimenta por Outbox.

### Índices secundarios por término

El índice por término, o global, cubre todas las particiones y está partido a su vez por el valor indexado. Por ejemplo, los colores de la a a la r en una partición y de la s a la z en otra. "Término" viene de los índices de texto completo. Partir por el término permite rangos (el precio). Partir por su hash reparte mejor.

La lectura va a una sola partición del índice. La escritura de un documento puede tocar varias, en nodos distintos. Mantenerlo al día pediría una transacción distribuida, y no todas las bases la tienen. En la práctica se actualiza con retraso. El libro cita la documentación de DynamoDB: sus índices globales se ponen al día en una fracción de segundo en condiciones normales, y tardan más ante fallos de infraestructura.

En el arnés: un índice global con retraso es una lectura que puede no ver la propia escritura. El AC que busca justo después de crear lo declara: "el aviso aparece en la búsqueda en menos de N segundos". El fondo de cómo se mantiene un índice derivado está en `ddia-12-datos-derivados-y-correccion`.

### Rebalanceo y por qué no hash mod N

Con el tiempo sube el tráfico, crece el dato o cae una máquina. Hay que mover particiones entre nodos. El rebalanceo debe dejar la carga pareja, seguir aceptando lecturas y escrituras mientras ocurre y mover solo lo necesario.

El atajo `hash(clave) mod N` falla en lo último. El libro da el ejemplo: el hash 123456 va al nodo 6 con 10 nodos, al 3 con 11 y al 0 con 12. Cada cambio de N mueve casi todas las claves.

En el arnés: `% len(shards)`, `% cantidadNodos` o `% numBases` en código que elige dónde guardar un dato es este error. Pasa también con "una base por cliente" asignada por módulo.

### Particiones fijas, dinámicas o proporcionales a los nodos

| Estrategia | Cómo funciona | Cuándo falla | En el arnés |
| --- | --- | --- | --- |
| Número fijo | Muchas más particiones que nodos (el libro: 1000 para 10 nodos, unas 100 por nodo). El nodo nuevo roba particiones enteras. La clave nunca cambia de partición. | El número inicial es el máximo de nodos. Si el dato varía mucho, las particiones quedan muy grandes o muy chicas. | La `D-n` fija el número con la cuenta de crecimiento. Un nodo más potente puede llevar más particiones. |
| Dinámica | La partición se divide al pasar un tamaño (en HBase, 10 GB por omisión) y se fusiona al encogerse, como la raíz de un B-tree. | La base vacía arranca con una partición y un solo nodo recibe todo. La pre-división exige conocer el reparto de claves. | Es la de las bases por rango, y también sirve con hash. La `D-n` dice si pre-divide. |
| Proporcional a los nodos | Un número fijo de particiones por nodo (Cassandra: 256 por omisión). El nodo nuevo parte algunas al azar y se queda con la mitad. | Las divisiones al azar pueden salir injustas. Pide particionado por hash. | Es lo que hace el producto. El SDD lo registra; no lo implementa. |

Durante la transferencia, las lecturas y escrituras siguen usando la asignación vieja. Mover datos lleva tiempo.

### Rebalanceo automático o manual

Hay un gradiente entre el todo automático y el todo manual. Algunos productos proponen la asignación y esperan que un administrador la confirme. Lo automático ahorra operación, pero es impredecible. Mover particiones cuesta red y disco y frena las demás peticiones. Junto con la detección automática de fallos puede empeorar todo. Un nodo sobrecargado responde lento. Los demás lo dan por muerto y le quitan carga. Ese movimiento carga más a todos y puede terminar en una caída en cascada. Por eso el libro ve bien tener una persona en el lazo.

En el arnés: en un clúster propio, el rebalanceo es un paso aprobado por una persona. Con un producto gestionado, la `D-n` registra cómo rebalancea y qué protege del caso del nodo lento. El fondo de "lento no es muerto" está en `ddia-08-problemas-distribuidos`.

### Enrutamiento de peticiones

El cliente tiene que saber a qué nodo ir, y la asignación cambia con cada rebalanceo. Es un caso de descubrimiento de servicios. El libro ve tres formas. El cliente habla con cualquier nodo y ese nodo reenvía. Una capa de enrutamiento que conoce las particiones reparte. O el cliente conoce el mapa y va directo.

El problema de fondo es que todos acuerden el mapa vigente. Ponerse de acuerdo es consenso, y es difícil de implementar bien (capítulo 9). Muchos sistemas delegan el mapa en un servicio de coordinación como ZooKeeper. Los nodos se registran y la capa de enrutamiento se suscribe a los cambios. Otros difunden el estado entre nodos por *gossip* y aceptan peticiones en cualquiera. Las direcciones de los nodos cambian poco: para eso suele bastar DNS.

En el arnés: un *sharding* escrito en la aplicación convierte al servicio en ese cliente que conoce el mapa. Hereda el mapa, su consenso y el rebalanceo. El SDD lo evita y usa el enrutamiento del producto. Si no hay otra salida, la `D-n` dice dónde vive el mapa y cómo se entera cada instancia de un cambio.

### Consultas paralelas

La mayoría de los almacenes distribuidos solo leen o escriben una clave, más el *scatter/gather* del índice local. Las bases relacionales de procesamiento masivamente paralelo (*MPP*) sirven al análisis. Parten una consulta con joins, filtros y agregados en etapas que corren en paralelo en varios nodos. Rinden sobre todo en consultas que recorren gran parte del dato. El libro lo retoma en el capítulo 10.

En el arnés: el reporte que agrega todo no se resuelve con *scatter/gather* sobre la base transaccional. Va a una proyección (CQRS en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md)) o a un proceso por lotes (`ddia-10-procesamiento-por-lotes`).

### Lo que queda abierto

Cada partición trabaja casi sola, y eso es lo que permite escalar. La escritura que toca varias es difícil de razonar: ¿qué pasa si una tiene éxito y la otra falla? El libro lo deja para los capítulos siguientes.

En el arnés: si un caso de uso escribe en dos particiones, la `D-n` lo nombra y cita `ddia-07-transacciones`, el Outbox o `ddia-09-consistencia-y-consenso`. Si la respuesta es "eso no pasa", la clave está bien elegida.

### Qué deja el SDD si particiona

Una `D-n` con este contenido. Ejemplo de forma, con cifras inventadas:

```text
D4: Particionar movimientos por hash de tenant_id, en 64 particiones fijas.
    Cifra: 40 000 escrituras/s previstas (O-2); un nodo con réplicas sostiene 8 000 (prueba de carga).
    Descartada: escala vertical, porque el tope medido queda bajo la cifra.
    Descartada: rango por fecha, porque toda escritura caería en la partición de hoy.
    Consecuencia: la búsqueda por folio sin tenant hace scatter/gather;
    el tenant más grande se vigila con una métrica por partición; 3 copias por partición.
```

Además, `## Datos e integraciones` dice quién enruta, qué índices son locales o globales y quién aprueba el rebalanceo. `## Riesgos` nombra la clave caliente.

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | No particionar sin cifra. Si particiona: clave por la consulta frecuente, punto caliente nombrado, índice local o global por búsqueda, estrategia de rebalanceo con su número, quién enruta, réplica de cada partición. |
| Leader y revisor, si el SDD ya particiona | El AC declara el retraso del índice global. El diff no trae `hash % N`, ni hash nativo del lenguaje para elegir partición, ni un índice en otro almacén escrito fuera de un Outbox. |

### Conflictos cerrados

* El libro presenta el particionado como la respuesta a la escala. El arnés pone primero la escala vertical y las réplicas ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 7). No chocan: el libro lo pide cuando una máquina no alcanza, y el arnés exige la cifra que lo muestra.
* La tabla de la sección 7 de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) ponía las particiones por entidad solo en la columna de Kafka. Cerrado con DDIA: el particionado de la base tiene su fila, sin cifra no se particiona, y un topic particionado no reparte la base.
* *Consistent hashing* frente a particionado por hash. Gana el libro: el arnés escribe "particionado por hash" y no usa el otro término.
* Persona en el lazo frente a producto gestionado que rebalancea solo. En un clúster propio gana la persona. Con un producto gestionado, la `D-n` registra cómo rebalancea.
* Clave de partición por tenant frente al filtro por tenant de la norma `seguridad`. Van las dos: enrutar no es autorizar.
* Índice mantenido a mano (nota del capítulo) frente a la norma `datos`. En otro almacén es doble escritura, y la severidad sale del registro. En la misma base y transacción no hay hallazgo.
* `hash % N` y hash nativo del lenguaje no tienen fila con severidad en la norma `datos`. Van a `## Observaciones` como menor, salvo que caigan en `rendimiento` o en otra norma con fila.
