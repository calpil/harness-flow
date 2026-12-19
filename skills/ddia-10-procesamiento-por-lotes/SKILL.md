---
name: ddia-10-procesamiento-por-lotes
description: "Usar en harness-flow al implementar un job batch, un backfill o una migracion de datos, y en el cierre antes de correrlos: sistema de registro y dato derivado, entrada que no se toca, salida nueva que reemplaza de una vez, re-correr sin duplicar y como se revierte. Designing Data-Intensive Applications (Kleppmann), capitulo 10."
---

# Procesamiento por lotes (DDIA, cap. 10)

Esta skill decide cómo se escribe y cómo se corre un job que procesa un conjunto acotado de datos: un batch periódico, un backfill, una migración de datos o el recálculo de un dato derivado. La usa el implementer mientras escribe el job, y el cierre antes de correrlo contra datos reales. El revisor la lee por su checklist cuando el acta lleva `datos | si`. Incluye la introducción de la Parte III del libro: qué es sistema de registro y qué es dato derivado. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer, cuando el diff trae un job; cierre, antes de correrlo fuera del worktree.

Disparadores:

- Vas a escribir un job que lee muchas filas y produce un resultado: un resumen, una tabla de lectura, un índice, una exportación.
- Vas a escribir un backfill: llenar una columna o una tabla nueva con los datos que ya existen. Es el paso Migrar de Expand-Contract.
- Vas a escribir una migración que cambia filas existentes, no solo el esquema.
- El job une dos conjuntos (cobros con usuarios, pedidos con stock) o agrupa por una clave.
- El job consulta la base o llama a otro servicio por cada registro que lee.
- Vas a correr el job en el cierre, en un entorno compartido o contra datos de producción.
- Un job falló a mitad de camino y hay que decidir si se vuelve a correr.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Outbox, Idempotency-Key, OCC con `version`, Expand-Contract, "sin Kafka salvo volumen real" | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| N+1, consulta por registro dentro de un bucle, orden de magnitud | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Leer la base de otro servicio, contratos entre servicios | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Validar el dato externo en la entrada, errores tragados | skills `code-complete-*`, norma `construccion` |
| Credenciales del job, datos personales en una exportación | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Índices, SSTables, *LSM-tree*, almacenamiento por columnas | `ddia-03-almacenamiento-e-indices` |
| Formatos con esquema (Avro, Parquet) y su evolución | `ddia-04-codificacion-y-evolucion` |
| Particionado y claves calientes dentro de la base | `ddia-06-particionado` |
| Transacciones y aislamiento de la escritura del job | `ddia-07-transacciones` |
| Entrada sin fin, CDC, proceso incremental | `ddia-11-procesamiento-de-streams` |
| El dato derivado como arquitectura, corrección de punta a punta | `ddia-12-datos-derivados-y-correccion` |
| Mecánica de `verify`, `close` y postmerge | skill `code-complete-integracion-y-cambio` |

## Reglas del paso

1. Nombra qué es sistema de registro y qué es dato derivado antes de escribir el job. El SDD o el spec lo dicen. El job lee del primero y escribe el segundo (cap. 10).
2. No modifiques la entrada del job. Léela desde un corte fijo: un *snapshot*, una exportación, una réplica o un filtro `creado_en < :corte` (cap. 10).
3. Pasa el corte como parámetro. No leas el reloj del sistema dentro del cálculo (cap. 10).
4. Haz el cálculo determinista: orden explícito al recorrer un mapa o una consulta, semilla fija si hay azar, ningún dato externo que cambie durante la corrida (cap. 10).
5. Escribe la salida en un destino nuevo: tabla nueva, partición nueva, columna nueva de Expand-Contract o archivo nuevo. Cambia la lectura de una vez, en una transacción o con un puntero (cap. 10).
6. Deja el destino anterior intacto hasta que el nuevo pase su chequeo. Revertir es volver a apuntar al anterior (cap. 10).
7. Haz que una segunda corrida con la misma entrada deje la misma salida. Reemplaza la partición completa o escribe con clave natural y `upsert`. Nunca un `INSERT` ciego (cap. 10).
8. Una corrida que falla no deja salida visible a medias. Escribe en un área de trabajo y publica al final, o marca el avance por lote y retoma desde ahí (cap. 10).
9. No consultes la base ni otro servicio por cada registro. Carga el lado chico una vez en un mapa, o une con SQL dentro de la base (cap. 10).
10. Si el job tiene que escribir en la base operativa, escribe por lotes acotados, en transacciones cortas y con un ritmo con tope. La carga del job no frena las consultas de los usuarios (cap. 10).
11. Separa la lógica del cableado. La transformación recibe registros y devuelve registros. El origen, el destino, el corte y el tamaño del lote entran por parámetro (cap. 10).
12. Agrupa y une por clave, no por consulta. Mide el grupo más grande: una clave caliente no puede agotar la memoria ni dominar el tiempo (cap. 10).
13. Prefiere SQL declarativo (`INSERT ... SELECT`, `JOIN`, `GROUP BY`) cuando entrada y salida viven en la misma base. Escribe código cuando la lógica no cabe en SQL (cap. 10).
14. Empieza por una máquina y el stack. Un motor distribuido entra solo con un volumen que el SDD mide y que una máquina no sostiene (cap. 10).
15. Deja un chequeo de la salida: conteos de entrada y de salida, diferencia con la corrida anterior, totales que deben cuadrar. Córrelo antes de cambiar la lectura (cap. 10).
16. El AC del job dice el corte, la salida, que re-correr no duplica y cómo se revierte. Lleva costura `integracion` y comando (cap. 10).
17. En el cierre, corre primero contra una copia o en modo de prueba. La evidencia guarda el corte, los conteos y el comando que revierte, ya probado (cap. 10).

## Checklist

Úsala sobre el job antes de entregarlo al review, y otra vez en el cierre antes de correrlo. El revisor usa las mismas preguntas sobre el diff. La severidad sale del registro de normas: en `datos` la tienen solo los hallazgos del registro, y el que más toca a un job es el mayor "repetir duplica". Lo demás va a `## Observaciones` como menor, salvo que caiga en otra norma, que entonces pone la severidad.

### Registro y derivado (cap. 10)

- [ ] ¿El SDD o el spec dicen cuál es el sistema de registro y qué dato deriva el job de él?
- [ ] Si el dato derivado se pierde, ¿se recrea corriendo el job otra vez desde el registro?
- [ ] ¿El job escribe en el sistema de registro? Entonces es una migración, no un derivado: ¿hay respaldo de las filas que cambia?
- [ ] ¿Dos lugares se creen dueños del mismo dato? Ante una diferencia, ¿está escrito cuál gana?

### Entrada (cap. 10)

- [ ] ¿La entrada es acotada y fija: un corte por fecha o por id, un *snapshot*, una exportación?
- [ ] ¿El corte entra como parámetro y queda en el log y en la evidencia?
- [ ] ¿El job deja la entrada como estaba, sin `UPDATE` ni `DELETE` sobre lo que lee?
- [ ] ¿Las filas que llegan durante la corrida quedan fuera, o entran por una regla escrita?
- [ ] ¿El dato de otro servicio llega por su contrato (exportación, API por lotes, evento) y no leyendo su base? (norma `servicios`)

### Determinismo (cap. 10)

- [ ] ¿Hay `now()`, `time.Now()`, `DateTime.Now` o `new Date()` dentro del cálculo, en vez del corte?
- [ ] ¿El resultado depende del orden de un mapa o de una consulta sin `ORDER BY`?
- [ ] ¿Hay azar sin semilla fija, o una llamada a un sistema que puede responder distinto en la segunda corrida?

### Salida y cambio de una vez (cap. 10)

- [ ] ¿La salida va a un destino nuevo (tabla, partición, columna, archivo) y no pisa en sitio fila a fila?
- [ ] ¿El cambio de lectura al destino nuevo ocurre en un solo paso: transacción, `RENAME`, vista o bandera?
- [ ] ¿El destino anterior sigue ahí hasta que el nuevo pasa su chequeo?
- [ ] ¿Está escrito el comando que revierte, y alguien lo corrió?
- [ ] ¿Quien lee la salida (endpoint, vista, otro job) ve el destino nuevo solo después del cambio?

### Re-correr y fallar (cap. 10)

- [ ] ¿Una segunda corrida con el mismo corte deja la misma salida, sin filas duplicadas? ¿Un test lo prueba?
- [ ] ¿La escritura usa clave natural con `ON CONFLICT`, o reemplaza la partición entera?
- [ ] Si el job se corta a la mitad, ¿los usuarios ven salida parcial?
- [ ] ¿Un reintento de un lote ya escrito lo duplica?
- [ ] ¿Un registro malo detiene el job, o queda contado y reportado? ¿Nada se traga en silencio? (norma `construccion`)
- [ ] Si el job llama a una API externa con reintentos, ¿cada llamada lleva clave de idempotencia? (norma `datos`, mayor)
- [ ] Si el job escribe en la base y publica un evento, ¿el evento sale por outbox en la misma transacción? (norma `datos`, bloqueante)

### Uniones y agrupaciones (cap. 10)

- [ ] ¿Hay una consulta a la base o una llamada HTTP por cada registro? (norma `rendimiento`, bloqueante)
- [ ] ¿El lado chico de la unión se carga una vez en un mapa, o la unión ocurre en SQL dentro de la base?
- [ ] ¿Lo que el job carga en memoria cabe con el volumen que el spec declara?
- [ ] ¿Se sabe cuántos registros tiene la clave más grande, y el job la aguanta?
- [ ] ¿La agrupación procesa cada clave una vez, sin recorrer la lista entera por cada clave? (norma `rendimiento`)

### Carga sobre la base operativa (cap. 10)

- [ ] ¿El job escribe por lotes de tamaño fijo, en transacciones cortas?
- [ ] ¿Hay un tope de ritmo o una pausa entre lotes para no frenar las consultas de los usuarios?
- [ ] ¿Las transacciones del job toman bloqueos largos sobre tablas que usa la aplicación?
- [ ] ¿El horario o la prioridad de la corrida están declarados en el spec?

### Chequeo y evidencia (cap. 10)

- [ ] ¿El job reporta conteos de entrada, de salida y de rechazados?
- [ ] ¿Hay una comparación con la corrida anterior o con un total que debe cuadrar (suma de saldos, número de pedidos)?
- [ ] ¿La transformación se prueba con datos en memoria, sin base ni red, porque la lógica está separada del cableado?
- [ ] ¿El AC del job declara corte, salida, re-corrida sin duplicados y reversión, con comando?

### En el cierre, antes de correrlo (cap. 10)

- [ ] ¿Corriste primero contra una copia o en modo de prueba, y los conteos cuadran?
- [ ] ¿Sabes en qué entorno y contra qué base corre? Si el entorno es compartido, ¿el usuario dio el sí?
- [ ] ¿La evidencia guarda el corte, los conteos, la duración y el comando de reversión?
- [ ] Si el job es el paso Migrar de Expand-Contract, ¿el paso Contraer espera a que el backfill termine y pase su chequeo?

## Capítulo 10 — Procesamiento por lotes

El capítulo abre la Parte III, sobre datos derivados. Recorre el batch desde las herramientas Unix hasta MapReduce y los motores que lo siguieron. Lo que el arnés toma no es el catálogo de productos de 2017. Es el contrato del job: entrada que no cambia, salida que se reemplaza entera y una corrida que se puede repetir.

### Sistemas de registro y datos derivados

Hasta la Parte II el libro supone una sola base. Una aplicación real combina varias: la base, índices, cachés, sistemas de análisis. Según el libro, integrarlas es una de las tareas más importantes de un sistema no trivial. Ningún producto cubre todas las necesidades, aunque su vendedor lo diga.

| Clase | Qué es | Ejemplos del libro |
| --- | --- | --- |
| Sistema de registro (*system of record*, *source of truth*) | Guarda la versión que manda. El dato nuevo entra aquí primero. Cada hecho aparece una vez, normalizado. Si otro sistema difiere, el registro tiene razón por definición. | La base donde se escribe lo que ingresa el usuario. |
| Dato derivado | Sale de transformar datos de otro sistema. Si se pierde, se recrea desde la fuente. Es redundante, suele ir desnormalizado y existe para que la lectura sea rápida. | Caché, valores desnormalizados, índices, vistas materializadas, resúmenes que un recomendador calcula desde los logs. |

Una fuente puede alimentar varios derivados, cada uno con su punto de vista. La distinción no está en la herramienta: depende de cómo la usa la aplicación. Hacerla explícita aclara el flujo: qué entra a cada parte, qué sale y quién depende de quién.

En el arnés: `## Datos e integraciones` del SDD dice qué tabla o servicio es registro de cada dato y qué derivados existen (proyección CQRS, tabla resumen, índice de búsqueda, caché). Un job que escribe un derivado se puede borrar y re-correr. Un job que escribe en el registro es una migración: pide respaldo y reversión explícita. "Ante una diferencia gana el registro" decide los conflictos de un backfill: se recalcula el derivado, no se corrige el registro desde el derivado.

### Servicios, lotes y streams

| Clase | Entrada | Medida principal |
| --- | --- | --- |
| Servicio (en línea) | Una petición; alguien espera la respuesta | Tiempo de respuesta y disponibilidad |
| Batch (fuera de línea) | Un conjunto grande y fijo; nadie espera; suele correr cada cierto tiempo | *Throughput*: cuánto tarda con una entrada de cierto tamaño |
| Stream (casi en tiempo real) | Eventos poco después de que ocurren | Latencia menor que la del batch equivalente |

Un job batch dura de minutos a días. MapReduce se publicó en 2004 (Dean y Ghemawat). El libro reconoce que su importancia ya bajaba, pero lo estudia porque muestra con claridad por qué sirve el batch. La idea es vieja: las tabuladoras Hollerith del censo de EE. UU. de 1890 ya agregaban grandes entradas por lotes.

En el arnés: un endpoint es un servicio y se mide en latencia. Un backfill o un recálculo nocturno es un batch. Se mide en throughput y en el efecto que tiene sobre los servicios que comparten la base. El AC de un job no promete un p99: promete el corte, la salida y el tiempo total con el volumen que declara (norma `rendimiento` para el número).

### Lotes con herramientas Unix

El libro arranca con un log de nginx y una cadena de comandos: `awk` extrae la URL, `sort` ordena, `uniq -c` cuenta, `sort -r -n` ordena por cuenta y `head` deja los cinco primeros. Un programa equivalente en Ruby guarda en memoria un mapa de URL a contador. La diferencia real no es la sintaxis: es el flujo de ejecución.

* El mapa necesita espacio para cada clave distinta. Ese es el *working set*: la memoria que el job usa con acceso aleatorio. Depende de cuántas claves distintas hay, no de cuántas filas. Según el libro, en un sitio chico o mediano todas las URL caben en algo como 1 GB, incluso en un portátil.
* Si no cabe, ordenar gana. Se ordenan trozos en memoria, se escriben a disco y se mezclan después. Es la técnica de los SSTables del capítulo 3. El acceso secuencial rinde bien en disco.
* El `sort` de GNU Coreutils ya pasa a disco cuando la entrada no cabe y usa varios núcleos. El cuello de botella suele ser leer el archivo.

El libro agrega que muchos análisis salen en minutos con `awk`, `sed`, `grep`, `sort`, `uniq` y `xargs`, y que rinden sorprendentemente bien (cita a Drake 2014).

En el arnés: antes de elegir el mapa en memoria, estima las claves distintas con el volumen del spec. Si las claves crecen con los datos, ese número va al AC (norma `rendimiento`). Si la agrupación cabe en un `GROUP BY`, la base decide entre hash y orden.

### La filosofía Unix

Doug McIlroy, inventor de los *pipes*, los describió en 1964 como una manguera a la que se le enrosca otro tramo. La filosofía Unix se escribió en 1978 (McIlroy, Pinson y Tague): cada programa hace una cosa bien; la salida de uno será la entrada de otro aún desconocido; nada de salida decorativa; se prueba pronto y se tira lo torpe; se construyen herramientas. El libro nota el parecido con lo que hoy se llama Agile y DevOps.

| Idea del capítulo | En Unix | En el arnés |
| --- | --- | --- |
| Interfaz uniforme | Todo es un descriptor de archivo: una secuencia de bytes. Por convención, texto con un registro por línea. Por eso `sort` se combina con `uniq`, aunque los escribieron personas distintas. | La entrada y la salida del job tienen un formato con nombre y esquema: tabla, CSV con encabezado, JSON Lines. El libro critica `{print $7}`: un campo por posición se lee mal. |
| Separar la lógica del cableado | El programa lee `stdin` y escribe `stdout`. Quien lo usa decide de dónde viene y a dónde va. Es acoplamiento débil, atado tardío, inversión de control. | La transformación es una función sobre registros. El origen, el destino, el corte y el tamaño del lote entran por parámetro o configuración. Se prueba con una lista en memoria. |
| Transparencia y experimentación | La entrada no se toca: se re-corre cuantas veces haga falta. Se corta la cadena y se mira la salida. Una etapa escribe a un archivo y la siguiente arranca desde ahí sin repetir todo. | Modo de prueba que escribe a un destino aparte. Salida intermedia que se puede inspeccionar. Una etapa se re-corre sin repetir las anteriores. |

El libro marca también los límites. Un programa con varias entradas o salidas encaja mal en `stdin` y `stdout`. Si el programa abre sus propios archivos o conexiones, el cableado vuelve a quedar adentro. Y la herramienta Unix corre en una sola máquina. Nota además la "balcanización" de los datos: hasta dos bases con el mismo modelo hacen difícil pasar datos de una a otra.

En el arnés: separar lógica y cableado es lo que permite probar el job sin base. El test de la transformación corre en memoria. El test de la costura corre el job entero contra la base del worktree.

### MapReduce y el sistema de archivos distribuido

Un job MapReduce se parece a un proceso Unix repartido en muchas máquinas. Tiene una o más entradas y una o más salidas. No modifica la entrada. No tiene efectos laterales fuera de la salida. Escribe cada archivo de salida una vez, de forma secuencial.

La entrada y la salida viven en un sistema de archivos distribuido. HDFS reimplementa el *Google File System*. Sigue el principio *shared-nothing*: máquinas comunes en una red común, sin un aparato central de almacenamiento. Un servidor central (*NameNode*) sabe qué bloque está en qué máquina. Los bloques se replican o se protegen con *erasure coding*. Según el libro, los despliegues más grandes llegaban a decenas de miles de máquinas y cientos de petabytes. Un almacén de objetos se parece en muchos aspectos.

El modelo repite el ejemplo del log:

1. Lee los archivos de entrada y los parte en registros.
2. El *mapper* extrae una clave y un valor de cada registro. No guarda estado entre un registro y el siguiente.
3. El marco ordena los pares por clave. Este paso es implícito.
4. El *reducer* recibe una clave y un iterador sobre sus valores, y emite la salida.

Cada bloque de entrada es una partición con su tarea map. El planificador intenta correrla en una máquina que ya tiene ese bloque: lleva el cómputo al dato. El reduce se parte por un hash de la clave, así cada clave llega entera a una tarea. Cada map ordena su salida por partición en su disco; cada reduce descarga sus partes y las mezcla en orden. Ese movimiento se llama *shuffle*, aunque no tiene nada de azar.

Un job resuelve poco, así que se encadenan en flujos (*workflows*): la salida de uno es el directorio de entrada del siguiente. La salida de un job solo vale si terminó bien; el marco descarta la salida parcial de un job fallido. Por eso un job arranca cuando terminaron los que producen su entrada, y existen planificadores de flujos para eso. En sistemas de recomendación son comunes flujos de 50 a 100 jobs (Sumbaly, Kreps y Shah 2013).

En el arnés: rara vez hay un clúster. Queda el contrato: entrada que no cambia, salida que se escribe una vez, salida que vale solo si la corrida terminó, y un paso que no arranca hasta que el anterior terminó bien. Un comando del stack o un worker programado puede cumplirlo igual que un job MapReduce.

### Uniones y agrupación del lado reduce

MapReduce no tiene índices: lee la entrada entera, lo que una base llamaría *full table scan*. Para buscar pocos registros es carísimo. Para agregar sobre muchos, en paralelo, es razonable. Por eso en batch "unir" significa resolver todas las asociaciones del conjunto a la vez, no buscar las de un usuario.

El ejemplo del libro: eventos de actividad de usuarios (la tabla de hechos) y la base de usuarios (una dimensión), para saber qué páginas prefiere cada grupo de edad. La forma ingenua consulta la base remota por cada evento. El libro da sus problemas: el throughput queda atado al viaje de ida y vuelta; una caché local depende de cómo se distribuyen los datos; muchas consultas en paralelo pueden saturar la base; y el job deja de ser determinista, porque la base remota cambia durante la corrida.

La alternativa es tomar una copia de la base de usuarios (por ejemplo, con un ETL desde un respaldo), ponerla junto a los eventos y hacer una *sort-merge join*:

* Un conjunto de mappers emite `(user_id, evento)`. Otro emite `(user_id, fecha de nacimiento)`.
* El orden por clave junta al usuario con sus eventos. Con un *secondary sort*, el usuario llega primero y los eventos después, por tiempo.
* El reducer guarda la fecha en una variable y recorre los eventos. Tiene un solo usuario en memoria y no hace llamadas de red.

El libro lo describe como mappers que "envían mensajes" a reducers: la clave funciona como dirección. El modelo separa la red de la lógica, y aísla al código de los fallos parciales: el marco reintenta las tareas caídas.

La misma mecánica sirve para agrupar (`GROUP BY`): contar, sumar, quedarse con los k primeros. También para la *sessionization*: juntar los eventos de una sesión repartidos entre servidores, por ejemplo para un test A/B.

**Sesgo.** Juntar todo lo de una clave en un lugar falla si una clave tiene muchísimos datos. El libro usa una celebridad con millones de seguidores: son *linchpin objects* o *hot keys*. Un reducer recibe mucho más que los demás, y el job no termina hasta que termina el más lento. Remedios que describe:

* El *skewed join* de Pig muestrea para detectar las claves calientes. Reparte sus registros al azar entre varios reducers y replica en todos ellos el otro lado de esas claves.
* El *sharded join* de Crunch hace lo mismo con claves calientes declaradas a mano.
* Hive declara las claves calientes en los metadatos, las guarda aparte y las une del lado map.
* Para agregar una clave caliente: dos etapas. La primera agrega subconjuntos al azar; la segunda combina los parciales.

En el arnés: el job no consulta la base ni otro servicio por cada registro. Eso es un N+1 (norma `rendimiento`, bloqueante). El otro lado se trae una vez: un `JOIN` si ambos lados viven en la misma base, o una carga previa por el contrato del otro servicio. Para el sesgo, el spec dice el grupo más grande que el job aguanta: el cliente con más pedidos, el producto con más movimientos.

### Uniones del lado map

La unión del lado reduce no supone nada de la entrada, pero cuesta: ordenar, copiar y mezclar, a veces escribiendo varias veces a disco. Si se puede suponer algo de la entrada, la unión del lado map es más rápida: sin reducers y sin orden. Cada mapper lee un bloque y escribe un archivo.

| Variante | Qué supone | Cómo trabaja |
| --- | --- | --- |
| *Broadcast hash join* | Un lado es chico y cabe en memoria | Cada mapper carga el lado chico entero en un mapa y recorre su bloque del lado grande. Variante: un índice de solo lectura en disco local, que la caché de páginas mantiene caliente. |
| *Partitioned hash join* | Ambos lados partidos igual: misma clave, misma función hash, mismo número de particiones | Cada mapper carga solo su partición del lado chico. Hive lo llama *bucketed map join*. |
| *Map-side merge join* | Ambos lados partidos y además ordenados por la misma clave | El mapper mezcla los dos archivos en orden, como un reducer. No importa si caben en memoria. |

La elección cambia la forma de la salida. La unión del lado reduce sale partida y ordenada por la clave de unión. La del lado map sale como venía el lado grande. Para elegir hay que conocer la disposición física del dato: cuántas particiones y por qué clave están partidas y ordenadas.

En el arnés: el *broadcast hash join* es la forma común de un job del stack. Se carga una vez el catálogo chico (tarifas, sucursales, estados) en un mapa y se recorre el conjunto grande por páginas. La pregunta es si el catálogo cabe con el volumen del spec. Si los dos lados son grandes y viven en PostgreSQL, un `JOIN` dentro de la base deja elegir al planificador.

### La salida de un flujo batch

El batch no es OLTP ni análisis. Se parece al análisis porque recorre gran parte de la entrada. Pero su salida no suele ser un informe: suele ser otra estructura.

**Índices de búsqueda.** Según el libro, Google usó MapReduce al principio para construir el índice de su buscador, con un flujo de 5 a 10 jobs (Dean y Ghemawat 2004). Cada reducer arma el índice de su partición y lo escribe en archivos que no cambian después. Si cambian los documentos, hay dos caminos. Re-correr todo y reemplazar los archivos de una vez es caro si cambió poco, pero fácil de razonar: documentos entran, índice sale. El otro camino es actualizar de forma incremental.

**Bases clave-valor.** Otro uso es construir lo que lee la aplicación: sugerencias de amigos por usuario, productos relacionados por producto. La tentación es abrir el cliente de la base dentro del job y escribir registro por registro en producción. El libro da tres razones en contra:

1. Una petición de red por registro es órdenes de magnitud más lenta que el throughput normal del batch. Agrupar en el cliente no lo arregla del todo.
2. Muchas tareas en paralelo escribiendo al ritmo de un batch pueden saturar la base. Sufren las consultas, y el problema se extiende a otras partes del sistema.
3. Se pierde la garantía de todo o nada. Si el job falla, deja efectos visibles a medias en otro sistema, y los reintentos y las ejecuciones especulativas los complican.

La alternativa: el job construye una base nueva como archivos en su salida, y esos archivos se cargan en bloque en servidores de solo lectura. Al ser de solo lectura, sus estructuras son simples: no necesitan WAL. El libro describe la carga en Voldemort: sigue sirviendo los archivos viejos mientras copia los nuevos, cambia a los nuevos de forma atómica y, si algo falla, vuelve a los viejos, que siguen ahí.

En el arnés, con PostgreSQL por defecto, el principio se traduce así:

| Idea del capítulo | En el arnés |
| --- | --- |
| Base nueva construida por el job | Tabla nueva (`saldo_resumen_nuevo`) llenada con `INSERT ... SELECT` o por lotes |
| Cambio atómico a los archivos nuevos | Dos `RENAME` en una sola transacción, o una vista que pasa a leer la tabla nueva |
| Volver a los archivos viejos | La tabla anterior queda con otro nombre; otra feature la borra cuando nadie la necesita |
| Columna nueva en una tabla viva | Paso Migrar de Expand-Contract ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md)): el backfill llena la columna nueva y la vieja manda hasta Contraer |

```sql
-- el job ya lleno saldo_resumen_nuevo y paso su chequeo
BEGIN;
ALTER TABLE saldo_resumen RENAME TO saldo_resumen_anterior;
ALTER TABLE saldo_resumen_nuevo RENAME TO saldo_resumen;
COMMIT;
-- revertir: los mismos dos RENAME en sentido contrario
```

Esta forma es del arnés, no del libro. En PostgreSQL el `RENAME` toma un bloqueo exclusivo breve. Las vistas y las claves foráneas siguen a la tabla, no a su nombre: revísalas antes del cambio.

### Filosofía de la salida

Un comando Unix deja la entrada igual, reemplaza entera la salida anterior y no tiene otros efectos. Por eso se re-corre sin miedo. Un job que trata la entrada como inmutable y evita efectos laterales gana lo mismo:

* **Tolerancia al error humano.** Si un defecto corrompe la salida, se vuelve al código anterior y se re-corre. O se guarda la salida vieja en otro lugar y se vuelve a ella. Una base con transacciones de lectura y escritura no tiene esa propiedad: revertir el código no arregla los datos malos que ya escribió. El libro atribuye *human fault tolerance* a Nathan Marz (2011).
* **Minimizar lo irreversible.** Si un error se deshace, el desarrollo avanza más rápido. El libro lo enlaza con Dishman y Fowler (2015).
* **Reintento seguro.** Si una tarea falla, el marco la repite con la misma entrada. Un defecto del código la hace fallar varias veces y el job termina fallando; un fallo pasajero se tolera. Es seguro solo porque la entrada no cambia y la salida de las tareas fallidas se descarta.
* **Una entrada, varios jobs.** Incluidos jobs de control que miden la salida y la comparan con la corrida anterior.
* **Lógica separada del cableado.** Un equipo escribe el job; otro decide dónde y cuándo correrlo.

Hadoop mejora a Unix en un punto: en vez de texto sin tipo que cada herramienta vuelve a parsear, usa formatos con esquema como Avro y Parquet, que además dejan evolucionar el esquema (skill `ddia-04-codificacion-y-evolucion`).

En el arnés, este es el centro de la skill. `git revert` deshace el código de una migración, no las filas que ya cambió. Por eso el AC de un backfill dice cómo se revierte el dato, y la evidencia guarda el comando probado. Re-correr el job es la respuesta normal a un fallo: misma entrada, misma salida, sin duplicados. El chequeo de la salida corre antes del cambio de lectura, no después.

### Hadoop frente a las bases MPP

Los algoritmos de unión paralela no eran nuevos en 2004. Las bases MPP (*massively parallel processing*) los tenían más de una década antes; el libro nombra Gamma, Teradata y Tandem NonStop SQL. La diferencia: una base MPP ejecuta SQL analítico en un clúster; MapReduce con un sistema de archivos distribuido se parece más a un sistema operativo que corre programas arbitrarios.

**Diversidad de almacenamiento.** Un archivo es una secuencia de bytes con cualquier modelo. Hadoop permitió volcar los datos crudos y decidir después cómo procesarlos. El libro sostiene que tener los datos disponibles pronto suele valer más que acertar el modelo ideal por adelantado. Es la idea del *data lake*: el esquema se aplica al leer (*schema-on-read*) y la interpretación pasa al consumidor. Lo llama el principio sushi, "el dato crudo es mejor" (Johnson y Adler 2015). El modelado no desaparece: pasa a un paso aparte, como un ETL que limpia y carga en un almacén analítico.

**Diversidad de modelos de proceso.** SQL no lo expresa todo: aprendizaje automático, ranking de búsqueda o análisis de imágenes piden código. Sobre HDFS se construyó un motor SQL (Hive) y también otros modelos, en el mismo clúster y sobre los mismos archivos, sin mover datos.

**Diseño para fallos frecuentes.** Una base MPP aborta la consulta entera si cae un nodo: con consultas de segundos o minutos, repetir es barato. MapReduce reintenta por tarea y escribe a disco con ganas. Eso tiene sentido en el entorno de Google, donde las tareas de baja prioridad pueden ser desalojadas. Según el libro, una tarea de una hora tenía cerca de un 5 % de riesgo de terminar así, más de un orden de magnitud por encima de los fallos de hardware. Con 100 tareas de 10 minutos, el riesgo de que alguna muera supera el 50 % (Verma y otros 2015). Los planificadores abiertos de entonces no ofrecían desalojo general por prioridad. Donde las tareas casi no mueren, ese diseño pierde sentido.

En el arnés: "volcar crudo y modelar después" no aplica al sistema de registro. El dato que entra al dominio pasa por la barricada (norma `construccion`). Sí aplica a la entrada de un job: guardar la exportación cruda tal como llegó permite re-correr la transformación cuando cambia la regla. Sobre fallos: la unidad de reintento se elige por lo que cuesta repetir. Un backfill de minutos se repite entero. Uno de horas se parte en lotes con marca de avance.

### Más allá de MapReduce

MapReduce es robusto pero laborioso: las uniones se escriben a mano. Por eso surgieron capas encima (Pig, Hive, Cascading, Crunch). Pero el problema de fondo está en el modelo de ejecución, y otras herramientas son, según el libro, órdenes de magnitud más rápidas para ciertos procesos.

**Estado intermedio materializado.** Escribir la salida de cada job a archivos (*materialization*) tiene sentido si esa salida se publica para otros equipos. Si solo la usa el job siguiente del mismo equipo, es estado intermedio, y cuesta: el job siguiente espera a la tarea más lenta del anterior; los mappers a menudo solo releen lo que el reducer acaba de escribir; replicar archivos temporales sobra.

**Motores de dataflow.** Spark, Tez y Flink tratan el flujo entero como un solo job. Sus funciones (*operators*) se conectan de forma flexible: repartir y ordenar por clave, repartir sin ordenar, o difundir una salida a todas las particiones. Ventajas que el libro enumera: ordenan solo donde hace falta; no hay mappers sobrantes; el planificador conoce las dependencias y ubica las tareas cerca; el estado intermedio queda en memoria o en disco local; un operador arranca en cuanto tiene entrada; se reutilizan procesos.

**Tolerancia a fallos por recálculo.** Sin estado intermedio durable, lo perdido se recalcula: Spark guarda el linaje de cada dato y Flink hace *checkpoints* del estado de los operadores. Aquí importa el determinismo. Si el operador recalculado no da lo mismo y parte de lo anterior ya salió, los operadores siguientes también tienen que re-correr. El libro lista fuentes de no determinismo que se cuelan fácil: el orden de recorrido de una tabla hash, los números aleatorios, el reloj del sistema y las fuentes de datos externas. El remedio es quitarlas, por ejemplo con una semilla fija. Recalcular no siempre conviene: si el intermedio es mucho más chico que la fuente, o el cálculo cuesta mucha CPU, materializarlo sale más barato.

**Discusión.** Un orden consume toda su entrada antes de emitir algo, porque el último registro puede ser el primero de la salida. El resto puede ir en tubería. Al final, la salida va a un lugar durable. Como en MapReduce, la entrada no cambia y la salida se reemplaza entera.

En el arnés: materializa un paso intermedio solo si sirve para re-correr el siguiente sin repetir todo, o para inspeccionarlo. La regla del determinismo vale aunque no haya clúster: re-correr un backfill es el plan de recuperación, y solo funciona si la segunda corrida da lo mismo.

### Grafos y procesamiento iterativo

Algunos algoritmos recorren un grafo arista por arista hasta que algo converge; el libro da PageRank como ejemplo. Aclara una confusión de nombres: un motor de dataflow organiza sus operadores como un grafo dirigido acíclico, pero eso no es procesar grafos. En el proceso de grafos, el dato mismo es un grafo.

MapReduce hace una sola pasada. Iterar con un planificador externo funciona, pero relee la entrada entera en cada vuelta aunque cambie poco. El modelo Pregel (*bulk synchronous parallel*) mejora eso: cada vértice guarda su estado en memoria entre iteraciones y solo procesa los mensajes nuevos. Los mensajes viajan en rondas fijas, y cada uno se procesa exactamente una vez en la iteración siguiente. Los fallos se toleran con *checkpoints* al final de cada iteración.

El costo está en la red. El grafo se parte por un identificador arbitrario, y los mensajes entre máquinas suelen superar en tamaño al grafo original. Por eso, si el grafo cabe en la memoria de una máquina, es muy probable que un algoritmo en una sola máquina, incluso de un solo hilo, gane al proceso distribuido (McSherry, Isard y Murray 2015; Gog y otros 2015). Si cabe en el disco de una máquina, una máquina sigue siendo viable.

En el arnés: un recorrido jerárquico (categorías, cadena de aprobaciones) se resuelve con una consulta recursiva en PostgreSQL o en memoria dentro del job. El argumento del libro respalda la regla del arnés: no se trae un motor distribuido sin un volumen que el SDD mida.

### APIs de alto nivel

Con la operación resuelta (el libro habla de clústeres de más de 10 000 máquinas y muchos petabytes), la atención pasó al modelo de programación. Las APIs de alto nivel usan bloques de tipo relacional: unir, agrupar, filtrar, agregar. Permiten trabajar de forma interactiva, como en Unix.

La ventaja mayor es declarar la unión en vez de programarla. El optimizador elige el algoritmo y el orden de las uniones; el libro nombra optimizadores por costo en Hive, Spark y Flink. Las funciones arbitrarias siguen siendo la ventaja frente a las bases MPP, porque usan las librerías del lenguaje. Pero un filtro simple escrito como función obliga a llamarla en cada registro. Escrito de forma declarativa, el motor lee solo las columnas necesarias y ejecuta de forma vectorizada. Así el batch se acerca a las bases MPP, y las MPP se vuelven más programables. El libro cierra con la especialización por dominios: aprendizaje automático, búsqueda de vecinos cercanos, similitud de secuencias genómicas.

En el arnés: si el job se expresa en SQL dentro de PostgreSQL, se escribe en SQL y elige el planificador. El código del stack queda para la lógica que SQL no expresa bien. Un bucle en la aplicación que hace lo que haría un `JOIN`, consultando por registro, es un hallazgo de `rendimiento`.

### Lo que el capítulo deja

El resumen fija dos problemas que todo marco batch distribuido resuelve. Particionar: juntar en un lugar lo que comparte clave. Tolerar fallos: MapReduce escribe a disco y reintenta por tarea; los motores de dataflow guardan menos y recalculan más, y el determinismo reduce lo que hay que recalcular.

El modelo es restringido a propósito: las funciones no guardan estado ni tienen efectos visibles fuera de su salida. A cambio, el marco reintenta y descarta la salida de lo que falló. Si dos intentos de una partición terminan, solo uno se hace visible. La salida final queda igual que sin fallos. El libro subraya que esa garantía es mucho más fuerte que la de un servicio que escribe en la base como efecto lateral de una petición.

Lo que define al batch: lee una entrada acotada, de tamaño conocido, y produce una salida derivada sin tocar la entrada. Por ser acotada, el job sabe cuándo terminó. El stream rompe esa suposición (skill `ddia-11-procesamiento-de-streams`).

En el arnés: un job que escribe en la base operativa pierde esa garantía y la reconstruye a mano. Por eso las reglas de esta skill piden destino nuevo, cambio de una vez, re-corrida sin duplicados y reversión escrita.

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Implementer | Reglas 1 a 16 y los bloques de la checklist hasta "Chequeo y evidencia". El test de la transformación corre en memoria. El test de la costura corre el job dos veces contra la base del worktree y compara. |
| Cierre | Regla 17 y el bloque "En el cierre, antes de correrlo". Primero modo de prueba o copia, después la corrida real, con corte, conteos y comando de reversión en la evidencia. |
| Revisor (por la norma `datos`) | Con la norma `datos` en `si`, la checklist entera. Severidad solo de los hallazgos de `datos` del registro (un job que duplica al correrlo de nuevo es mayor) o de la norma ajena que corresponda; lo demás, observación menor. |

### Conflictos cerrados

* Copiar la base de usuarios con un ETL desde un respaldo y unirla en el job (libro) frente a Database per Service (norma `servicios`, bloqueante). Gana el arnés. Dentro del mismo servicio, una réplica o un *snapshot* propio sirve. El dato de otro servicio llega por su contrato: exportación, API por lotes o eventos.
* Archivos de una base nueva cargados en servidores de solo lectura (libro) frente a PostgreSQL por defecto. El arnés gana en la herramienta y el libro en el principio: tabla nueva, cambio con `RENAME` o vista en una transacción, tabla anterior conservada. No se agrega un almacén clave-valor para esto.
* Hadoop, Spark o Flink para procesar lotes (libro) frente a "sin Kafka salvo volumen real" ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 7). Gana el arnés, y el capítulo lo respalda: una máquina gana mientras el dato cabe. Un motor distribuido entra solo con un `D-n` que mide el volumen.
* Volcar el dato crudo y aplicar el esquema al leer (libro) frente a la barricada (norma `construccion`). Gana la barricada para lo que entra al dominio. El crudo se conserva solo como entrada inmutable del job.
* El paso Migrar de Expand-Contract decía "un worker copia los datos históricos" sin decir cómo. Cerrado en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (sección 6) con DDIA: corte fijo, lotes acotados, se re-corre sin duplicar y un chequeo antes de contraer. Ese worker es un job batch y sigue esta skill.
* Escribir registro por registro desde el job a la base de producción: el libro lo llama mala idea, y el registro de normas no tiene un hallazgo con ese nombre. Si es una consulta o escritura por registro en un bucle, es N+1 (norma `rendimiento`, bloqueante). Si no, es observación menor.
* Reintento automático (libro) frente a la idempotencia de la norma `datos`. No chocan. Un job que duplica al re-correr es el mayor "repetir duplica" de la norma `datos` (decisión del usuario, 2026-12-19). Si además publica fuera de un outbox, es el bloqueante de `datos`.
