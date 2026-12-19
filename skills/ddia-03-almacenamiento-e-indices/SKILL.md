---
name: ddia-03-almacenamiento-e-indices
description: "Usar en harness-flow al redactar el SDD (rol producto) o al implementar (rol implementer) cuando eliges el motor de almacenamiento, una migracion agrega un indice o hay que separar la carga transaccional (OLTP) de la analitica (OLAP): reportes, agregados, vistas materializadas, datos solo en memoria. Designing Data-Intensive Applications (Kleppmann), capitulo 3."
---

# Almacenamiento e índices (DDIA, cap. 3)

Esta skill decide dónde se guardan los datos y cómo se encuentran después: qué motor sostiene cada almacén, qué índice vale lo que cuesta y dónde corre la consulta analítica para no dañar a la transaccional. La usa el rol producto al llenar "perfil de datos" y "motor de persistencia" en el SDD. La usa el implementer cuando una migración agrega un índice o una feature pide un reporte. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD, sección `## Datos e integraciones` y sus `D-n`) e implementer (migración, consulta nueva, reporte).

Disparadores:

- Vas a llenar los puntos 1 y 2 de `## Datos e integraciones` del SDD: perfil de datos y motor de persistencia.
- Vas a proponer un almacén distinto de PostgreSQL: clave-valor, LSM, en memoria, columnar o motor de búsqueda.
- Una migración del diff agrega `CREATE INDEX`, o el ORM declara un índice.
- Una consulta nueva filtra, ordena o une por una columna que ningún índice cubre.
- Una feature pide un reporte, un tablero, una exportación o un total sobre meses de historial.
- Vas a crear una vista materializada, una tabla de resumen o un caché de agregados.
- Vas a guardar algo solo en memoria y tienes que decir si sobrevive a un reinicio.
- La búsqueda tiene que tolerar errores de tipeo o sinónimos, o filtrar por un área de un mapa.

Con `datos | si` en el acta, `gate.py revision` exige esta skill leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre:

| Tema | Dueño |
| --- | --- |
| Percentiles, carga y latencia que promete el PRD | skill `ddia-01-confiable-escalable-mantenible` |
| Relacional, documento o grafo; esquema al escribir o al leer | skill `ddia-02-modelos-de-datos` |
| Cambio de esquema y formato de los datos; Expand-Contract | skill `ddia-04-codificacion-y-evolucion` y [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |
| Réplicas de lectura y su retraso | skill `ddia-05-replicacion` |
| Índices secundarios en una base partida | skill `ddia-06-particionado` |
| Aislamiento, bloqueo de rangos, OCC con `version` | skill `ddia-07-transacciones` y [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| ETL por lotes hacia el almacén analítico | skill `ddia-10-procesamiento-por-lotes` |
| CDC, outbox y el stream que alimenta otro almacén | skill `ddia-11-procesamiento-de-streams` y [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |
| Vistas derivadas, CQRS y su corrección | skill `ddia-12-datos-derivados-y-correccion` y [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |
| N+1, orden de magnitud, estructura en memoria | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Base por servicio; no leer la base de otro servicio | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Datos personales copiados a la analítica, cifrado en reposo | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |

## Reglas del paso

1. Clasifica cada almacén del SDD por su carga: OLTP (pocas filas por clave, escrituras del usuario, baja latencia) u OLAP (agregados sobre muchas filas, carga masiva). Escribe su patrón de lectura y su patrón de escritura, una frase cada uno (cap. 3).
2. Para OLTP, el motor por defecto es PostgreSQL con índices B-tree. Una `D-n` que elige otro motor trae los números de la carga que el B-tree no sostiene, y deja el B-tree en `Descartada:` (cap. 3).
3. Elige un motor LSM solo por escritura sostenida alta. La `D-n` dice cómo se vigila la compactación: segmentos sin fusionar, disco libre y latencia de lectura (cap. 3).
4. Si el PRD fija un percentil alto de latencia, pesa la previsibilidad y no solo el promedio. La compactación de un LSM puede subir los percentiles altos. El B-tree puede ser más previsible (cap. 3).
5. Decide entre motores con tu carga, no con un benchmark ajeno ni con la regla gruesa "LSM escribe más rápido, B-tree lee más rápido". Si la duda sigue, mide con un prototipo antes de sellar la `D-n` (cap. 3).
6. Cada índice nuevo nombra la consulta que lo usa y su forma: igualdad, rango u orden. Sin una consulta que lo use, no se crea (cap. 3).
7. Cuenta el costo de escritura. Cada índice se actualiza cuando se escribe la tabla. En una tabla de mucha escritura (outbox, eventos, bitácora), justifica cada índice además de la clave (cap. 3).
8. En un índice compuesto, el orden de las columnas decide qué consultas sirve: las que fijan sus primeras columnas. Ordénalas según los filtros reales del código (cap. 3).
9. Usa un índice de cobertura (`INCLUDE`) o agrupado solo para una lectura caliente que ya mediste. Duplica datos y encarece la escritura (cap. 3).
10. Para filtrar por dos rangos a la vez, usa un índice multidimensional. Para texto con sinónimos o errores de tipeo, usa uno de texto completo o difuso. El B-tree responde valor exacto y rango sobre una sola dimensión (cap. 3).
11. No corras consultas analíticas pesadas (barrer historial, agregar meses) contra la base OLTP de producción. Van a una réplica, a un almacén analítico o a un agregado precalculado, y el SDD dice cuál (cap. 3).
12. No construyas un almacén analítico por adelantado. Con pocos sistemas y pocos datos alcanza la base SQL o su réplica (cap. 3).
13. Si hay almacén analítico, modélalo en estrella: una tabla de hechos con un evento por fila y dimensiones para quién, qué, dónde y cuándo. Pasa a copo de nieve solo si una dimensión lo pide (cap. 3).
14. Cada agregado materializado (vista materializada, tabla resumen, cubo) declara quién lo refresca, cuándo, y cuánto atraso tolera quien lo lee. Conserva los hechos crudos: el agregado acelera, no reemplaza (cap. 3).
15. Declara la durabilidad de lo que vive en memoria: caché que se puede perder, o log, snapshot o réplica. Un dato de negocio que no se puede perder no vive solo en un caché (cap. 3).
16. Toda tabla o archivo de solo agregar que crece (outbox, eventos, auditoría) tiene un plan para recuperar espacio: compactar, borrar lo ya procesado o partir por fecha (cap. 3).
17. Agrega un índice a una tabla con datos de producción sin bloquear sus escrituras: en PostgreSQL, `CREATE INDEX CONCURRENTLY` en una migración sin transacción. El costo es del capítulo; el mecanismo es de PostgreSQL (cap. 3).

## Checklist

El rol producto la pasa sobre el SDD. El implementer, sobre la migración y las consultas del diff. Ninguna pregunta es de un hallazgo con severidad de la norma `datos`. Lo que el revisor encuentre con ella va a `## Observaciones` como menor, salvo que caiga en otra norma: una consulta dentro de un bucle es N+1 de `rendimiento`; leer la base de otro servicio es de `servicios`; copiar datos personales al almacén analítico es de `seguridad`.

### Perfil de carga y motor (cap. 3)

- [ ] ¿El SDD clasifica cada almacén como OLTP, OLAP o streaming, con su patrón de lectura y su patrón de escritura?
- [ ] ¿La `D-n` del motor trae números de la carga (escrituras por segundo, filas, tamaño) y una `Descartada:` con texto?
- [ ] Si propone un motor LSM o clave-valor, ¿dice qué no sostiene el B-tree de PostgreSQL y cómo se vigila la compactación?
- [ ] Si el PRD fija un percentil alto, ¿la decisión pesa la latencia de cola y no solo el promedio?
- [ ] ¿La comparación entre motores sale de medir la carga propia, y no de un benchmark ajeno?
- [ ] Si el SDD pide un índice hash, ¿hay una razón medida? ¿O el B-tree por defecto ya responde la igualdad y también el rango?

### Índices en la migración (cap. 3)

- [ ] ¿Cada índice nuevo tiene al lado, o en el spec, la consulta que lo usa?
- [ ] ¿Alguna consulta nueva filtra u ordena por una columna sin índice en una tabla que crece?
- [ ] ¿La tabla del índice nuevo es de mucha escritura (outbox, eventos, bitácora)? ¿Quedó justificado su costo?
- [ ] ¿El índice nuevo repite a uno existente, o es el prefijo de un compuesto que ya existe?
- [ ] ¿El orden de columnas del índice compuesto coincide con lo que fijan los filtros del código?
- [ ] En una tabla con datos de producción, ¿la migración crea el índice sin bloquear escrituras (`CONCURRENTLY`, fuera de una transacción)?
- [ ] Si la creación concurrente se corta, ¿se sabe que deja un índice inválido que hay que borrar y crear de nuevo?

### Forma del índice (cap. 3)

- [ ] ¿El índice de cobertura (`INCLUDE`) o agrupado responde a una lectura caliente medida, y no a "por si acaso"?
- [ ] ¿La búsqueda por dos rangos a la vez (área del mapa, fecha y monto) usa un índice multidimensional y no dos B-tree separados?
- [ ] ¿La búsqueda con errores de tipeo o sinónimos usa un índice de texto completo o difuso, y no un barrido de la tabla?
- [ ] Si la búsqueda sale a un motor aparte, ¿hay una `D-n` que descarta el texto completo de PostgreSQL?

### Logs de solo agregar y datos en memoria (cap. 3)

- [ ] ¿Cada tabla o archivo de solo agregar que crece tiene su plan para recuperar espacio?
- [ ] ¿El borrado en un log o en un flujo de eventos se expresa con una marca de borrado que los consumidores entienden?
- [ ] ¿El archivo que el código escribe a mano detecta un registro a medias tras una caída (largo y checksum por registro)?
- [ ] ¿Lo que vive solo en memoria (caché del proceso, Redis) se puede perder sin dañar un dato de negocio?
- [ ] Si un almacén en memoria guarda algo que no se puede perder, ¿el SDD dice su durabilidad: log, snapshot o réplica?
- [ ] ¿El arranque que rehace estado leyendo un log entero tarda lo aceptable, o hace falta un snapshot?

### Transaccional frente a analítica (cap. 3)

- [ ] ¿Algún endpoint, job o reporte nuevo barre historial o agrega meses contra la base OLTP de producción?
- [ ] Si lo hace, ¿corre contra una réplica, un almacén analítico o un agregado precalculado, y el SDD lo nombra?
- [ ] ¿Es de verdad análisis (agregado de muchas filas) o es una consulta de usuario por clave mal clasificada?
- [ ] ¿Se propone un almacén analítico sin los sistemas ni el volumen que lo justifican?
- [ ] ¿La analítica que cruza servicios se alimenta de eventos o de una copia, y no de leer la base de otro servicio?

### Modelo y almacén analítico (cap. 3)

- [ ] ¿La tabla de hechos guarda un evento por fila, y las dimensiones el quién, qué, dónde y cuándo?
- [ ] ¿La fecha es una dimensión cuando el análisis distingue feriados o períodos?
- [ ] ¿El copo de nieve está justificado, o una estrella más simple le basta a quien analiza?
- [ ] ¿Las consultas analíticas piden solo las columnas que usan, sin `SELECT *`?
- [ ] En un almacén columnar, ¿la primera clave de orden (casi siempre la fecha) sigue a las consultas más comunes?
- [ ] ¿La carga al almacén columnar va por lotes y no fila a fila?

### Agregados materializados (cap. 3)

- [ ] ¿Cada vista materializada o tabla resumen dice quién la refresca, cuándo y cuán vieja puede estar al leerla?
- [ ] ¿Se conservan los hechos crudos, o el agregado borró el dato que responde otras preguntas?
- [ ] ¿Hay una vista materializada en una base OLTP de mucha escritura, donde su refresco compite con las transacciones?
- [ ] ¿El AC que lee un agregado declara el atraso que tolera?

## Capítulo 3 — Almacenamiento y recuperación

Una base hace dos cosas: guarda lo que le das y te lo devuelve cuando lo pides. El capítulo 2 lo mira desde quien escribe la aplicación. Este lo mira desde el motor. Nadie en una feature va a escribir un motor. Pero hay que elegir uno, y afinarlo, y para eso hace falta una idea de qué hace por dentro. El capítulo separa dos familias de motores para OLTP (los de log y los de páginas, como el B-tree) y después separa OLTP de analítica.

### El log y el índice

El almacén más simple es un archivo al que solo se agrega: cada escritura va al final, y la lectura busca la última aparición de la clave. Escribir así es muy barato. Leer es O(n): el doble de registros, el doble de tiempo. En el libro, *log* es cualquier secuencia de registros de solo agregar, legible o no. No es el log de la aplicación.

Para leer rápido hace falta un índice: una estructura extra, derivada de los datos, que dice dónde está cada cosa. Agregar o quitar un índice no cambia los datos, solo la velocidad de las consultas. Esa estructura se mantiene en cada escritura. De ahí sale el trato que atraviesa el capítulo: un buen índice acelera la lectura y todo índice frena la escritura. Por eso las bases no indexan todo, y elegir índices es trabajo de quien conoce las consultas.

| Idea del capítulo | En el arnés |
| --- | --- |
| El índice se deriva de los datos y se paga en cada escritura. | Cada índice de una migración nombra su consulta. La tabla `outbox_events` de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) se escribe en cada comando. Su único índice, parcial sobre lo pendiente, es el que usa el relay. Otro índice ahí se paga en cada comando. |
| Se indexa por las consultas típicas. | La consulta sale del AC y del código. Un índice "por si acaso" es costo sin uso. |

### Índice hash sobre un log

El índice más simple es un mapa hash en memoria: cada clave apunta al desplazamiento de su último valor en el archivo. Así funciona, en esencia, Bitcask, el motor por defecto de Riak según el libro. Lee y escribe rápido con una condición: todas las claves caben en RAM. Los valores pueden ser más grandes que la memoria, porque se leen del disco con un solo acceso. Sirve cuando hay muchas escrituras por clave y pocas claves distintas. El ejemplo del libro es un contador de reproducciones por video.

Para no llenar el disco, el log se corta en segmentos. Un proceso de fondo compacta cada segmento (deja solo el último valor por clave) y fusiona varios en uno nuevo. Mientras tanto se sigue leyendo de los viejos. Al terminar, las lecturas pasan al nuevo y los viejos se borran. Cada segmento tiene su mapa, y la lectura recorre los mapas del más nuevo al más viejo.

Lo que hace funcionar la idea en la práctica:

* Formato binario con el largo antes del dato, sin escapes.
* Borrar es agregar una marca de borrado (*tombstone*). La fusión descarta los valores anteriores de esa clave.
* Tras un reinicio, los mapas se rehacen leyendo los segmentos, o se cargan de un snapshot guardado en disco para arrancar más rápido.
* Un checksum por registro detecta el registro escrito a medias por una caída.
* Un solo hilo escribe. Los segmentos no cambian después de escritos, así que muchos hilos leen a la vez.

Solo agregar parece un derroche, pero gana por tres razones: la escritura secuencial es más rápida que la aleatoria (sobre todo en discos magnéticos, y en parte también en SSD); la concurrencia y la recuperación son más simples, porque no existe un valor medio sobrescrito; y la fusión evita la fragmentación. Sus límites son dos: el mapa tiene que caber en memoria (un hash en disco rinde mal), y no hay consultas por rango.

| Idea del capítulo | En el arnés |
| --- | --- |
| El hash en memoria es O(1), pero no responde rangos y tiene que caber en RAM. | El mapa hash de CLRS es para memoria. En la base, el índice por defecto es el B-tree. |
| La marca de borrado viaja en el log. | Un flujo de eventos que necesita borrar publica un evento de borrado. El fondo está en la skill `ddia-11-procesamiento-de-streams`. |
| Checksum y largo por registro. | Un archivo que el código escribe y relee (exportación, bitácora propia) detecta el registro cortado. |

### SSTables y LSM-tree

Un cambio al formato de los segmentos: las claves van ordenadas y cada una aparece una sola vez por segmento. Eso es una *SSTable* (*Sorted String Table*). Tres ventajas sobre el hash:

* Fusionar es simple aunque los archivos no quepan en memoria: se leen en paralelo, como en mergesort, y gana el valor del segmento más nuevo.
* El índice en memoria puede ser disperso: una clave cada pocos kilobytes basta, porque el orden dice entre qué dos claves buscar.
* Los registros de un tramo se comprimen juntos en un bloque. Se ahorra disco y ancho de banda de E/S.

Para ordenar escrituras que llegan en cualquier orden, el motor las mete primero en un árbol balanceado en memoria, la *memtable*. Cuando pasa de un umbral (típicamente unos pocos megabytes), la vuelca a disco como SSTable nueva. Una lectura busca en la memtable, luego en el segmento más nuevo, luego en el anterior. Un proceso de fondo fusiona y compacta. Si el proceso cae, la memtable se pierde. Por eso cada escritura va también a un log de solo agregar en disco, que solo sirve para rehacerla y se descarta tras el volcado.

Este esquema es el *LSM-tree* (*Log-Structured Merge-Tree*), descrito por Patrick O'Neil y otros. Lo usan bibliotecas embebibles como LevelDB y RocksDB, y bases inspiradas en el paper de Bigtable de Google, que acuñó los términos SSTable y memtable. Lucene guarda su diccionario de términos de forma parecida.

Dos afinados que el libro destaca:

* Buscar una clave que no existe es caro: recorre la memtable y todos los segmentos. Un filtro de Bloom (*Bloom filter*), una estructura compacta que aproxima un conjunto, dice "no está" sin tocar el disco.
* La compactación tiene estrategias. Por tamaño (*size-tiered*): las SSTables nuevas y chicas se fusionan en otras más viejas y grandes. Por niveles (*leveled*): el rango de claves se parte en SSTables chicas y los datos viejos bajan a niveles; compacta más de a poco y usa menos disco.

El LSM-tree sigue rindiendo con datos mucho más grandes que la memoria, responde rangos porque guarda en orden y sostiene un caudal de escritura alto porque escribe en secuencia.

### B-tree

Es el índice más usado. Apareció en 1970 y menos de diez años después ya lo llamaban ubicuo. Es el estándar de casi todas las bases relacionales. Como la SSTable, guarda las claves en orden. Ahí termina el parecido.

El B-tree parte la base en páginas de tamaño fijo, tradicionalmente de 4 KB, y lee o escribe una página por vez. Una página apunta a otras, como un puntero pero en disco. La raíz tiene claves y referencias a páginas hijas. Cada hija cubre un rango continuo. Se baja hasta una hoja, que tiene el valor o la referencia a él. La cantidad de hijos por página es el factor de ramificación: típicamente varios cientos. Actualizar es buscar la hoja, cambiarla y reescribirla. Insertar en una página llena la parte en dos mitades y actualiza al padre. El árbol queda balanceado, con profundidad O(log n). La mayoría de las bases caben en tres o cuatro niveles. Según el libro, cuatro niveles de páginas de 4 KB con factor 500 guardan hasta 256 TB.

La escritura básica sobrescribe una página en su lugar. Partir una página sobrescribe varias. Si la base cae a mitad, el índice queda corrupto, por ejemplo con una página huérfana. Por eso el B-tree lleva un *write-ahead log* (WAL, o *redo log*): un archivo de solo agregar donde cada cambio se escribe antes de tocar el árbol. Tras una caída, el WAL deja el árbol consistente. Varios hilos tocando el árbol a la vez piden control de concurrencia con *latches* (locks livianos). El motor de log es más simple en esto: fusiona de fondo y cambia segmentos de golpe.

Afinados que el libro lista: copiar la página al escribirla (*copy-on-write*) en vez de sobrescribir y usar WAL, como LMDB, lo que además ayuda al aislamiento por snapshot (skill `ddia-07-transacciones`); abreviar las claves de las páginas internas para subir el factor de ramificación; intentar que las hojas vecinas queden seguidas en disco, cosa difícil de mantener al crecer; punteros entre hojas hermanas para recorrer en orden sin volver al padre.

| Idea del capítulo | En el arnés |
| --- | --- |
| B-tree poco profundo: pocas páginas por búsqueda, por igualdad o por rango. | Es el índice por defecto de PostgreSQL. La regla del SDD de "B-Tree para rangos y Hash para O(1)" no obliga a un índice hash: el B-tree ya responde la igualdad. |
| El WAL se escribe antes que las páginas. | Es el mismo log que lee un conector de CDC (dato de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), no de este capítulo). |
| Cada clave existe en un solo lugar del árbol. | Permite bloquear rangos de claves en el índice. El fondo de aislamiento está en la skill `ddia-07-transacciones`. |

### B-tree frente a LSM-tree

La regla gruesa: el LSM suele escribir más rápido y el B-tree suele leer más rápido, porque el LSM revisa varias estructuras por lectura. El libro advierte que los benchmarks son poco concluyentes y dependen de la carga. Hay que probar con la propia.

| Criterio | B-tree | LSM-tree |
| --- | --- | --- |
| Escritura | Cada dato se escribe al menos dos veces (WAL y página) y se reescribe la página entera por pocos bytes. Algunos motores escriben la página dos veces para sobrevivir a un corte de luz. | Reescribe datos en cada compactación. A veces amplifica menos y escribe en secuencia: suele sostener más caudal. |
| Espacio en disco | Fragmentación: las páginas partidas dejan huecos. | Comprime mejor y reescribe sin fragmentar, sobre todo con compactación por niveles. |
| Latencia | Más previsible. | La compactación compite por el disco. El promedio casi no se mueve, pero los percentiles altos pueden subir mucho. |
| Caudal alto sostenido | Sin deuda de fondo. | Si la compactación no alcanza, los segmentos sin fusionar crecen hasta llenar el disco y las lecturas se frenan. El motor no frena las escrituras: hace falta monitoreo explícito. |
| Transacciones | Cada clave en un lugar: los locks de rango se atan al árbol. | La misma clave puede estar en varios segmentos. |

La amplificación de escritura (*write amplification*) es que una escritura a la base termine en varias escrituras a disco durante su vida. Pesa en SSD, que soportan un número limitado de sobrescrituras. Y en una aplicación de mucha escritura, el cuello puede ser el ancho de banda del disco: cuanto más escribe el motor por cada escritura, menos escrituras por segundo atiende. En muchos SSD, el firmware ya convierte escrituras aleatorias en secuenciales, así que la diferencia de patrón pesa menos. Pero ocupar menos disco sigue rindiendo.

En el arnés, esta tabla es el criterio de la `D-n` del motor. PostgreSQL con B-tree gana por defecto: es maduro, previsible y lo conoce el stack. Un LSM entra con escritura sostenida alta y medida, y con alguien que vigile la compactación. Si el PRD promete un p99 (skill `ddia-01-confiable-escalable-mantenible`), la columna de latencia pesa más que la de escritura.

### Índices secundarios, agrupados y de cobertura

La clave primaria identifica una fila y su índice resuelve las referencias a ella. Un índice secundario (`CREATE INDEX`) busca por otra columna. Suele ser clave para unir tablas, como el `usuario_id` de las tablas que cuelgan de un usuario. Su clave no es única: el índice guarda una lista de filas por clave, o vuelve única la clave agregándole el identificador de la fila.

El valor del índice puede ser la fila misma o una referencia a ella. Con referencia, las filas viven en un *heap file*, sin orden, y cada índice apunta ahí: el dato no se duplica entre índices. Si una fila crece y no cabe en su lugar, se mueve, y hay que actualizar todos los índices o dejar un puntero de reenvío. Cuando el salto del índice al heap cuesta demasiado, la fila va dentro del índice: es un índice agrupado (*clustered index*). En InnoDB, de MySQL, la clave primaria siempre es agrupada y los secundarios apuntan a ella. Entre ambos está el índice de cobertura (*covering index*): guarda algunas columnas además de la clave, y responde ciertas consultas sin ir a la fila. Toda duplicación acelera la lectura, ocupa disco, encarece la escritura y obliga a la base a mantener las copias consistentes.

En PostgreSQL (dato del motor, no del libro), las filas viven en un heap y el índice de cobertura se declara con `INCLUDE`. Se usa para una lectura caliente que ya se midió.

```sql
-- Consulta: GET /pedidos?estado=pendiente, del usuario, más nuevos primero.
-- Migración sin transacción: CONCURRENTLY no corre dentro de una.
CREATE INDEX CONCURRENTLY idx_pedidos_usuario_estado_creado
    ON pedidos (usuario_id, estado, creado_en DESC);
```

### Varias columnas, texto completo y búsqueda difusa

El índice compuesto (*concatenated index*) une varias columnas en una clave, en un orden fijo. Es la guía telefónica por apellido y nombre: sirve para buscar por apellido, o por apellido y nombre, pero no solo por nombre. En el arnés: el orden de las columnas sigue a los filtros del código, y un índice cuyo prefijo ya cubre otro sobra.

El índice compuesto no resuelve dos rangos a la vez. Un mapa que muestra restaurantes de un rectángulo pide latitud y longitud dentro de rangos. Un B-tree o un LSM da todos los de un rango de latitudes, a cualquier longitud, o al revés. Las salidas son una curva que convierte el punto en un número, o un índice espacial como el R-tree. El libro cuenta que PostGIS implementa R-trees sobre GiST, la infraestructura de índices genéricos de PostgreSQL. La idea no es solo geográfica: el libro da colores por (rojo, verde, azul) y observaciones del clima por (fecha, temperatura).

Lo anterior busca valores exactos o rangos. La búsqueda difusa encuentra lo parecido: sinónimos, variantes gramaticales, palabras cercanas, errores de tipeo. Lucene busca palabras a una distancia de edición dada (distancia 1: una letra agregada, quitada o cambiada). Su índice en memoria es un autómata sobre los caracteres de las claves, parecido a un trie, que se convierte en un autómata de Levenshtein. Más allá, la búsqueda difusa entra en clasificación y aprendizaje automático.

En el arnés (equivalentes de PostgreSQL, no del libro): GiST para lo espacial, GIN sobre `tsvector` para texto completo, y `pg_trgm` con GIN para parecido entre palabras. Un motor de búsqueda aparte entra con una `D-n` y su `Descartada:`.

### Todo en memoria

Las estructuras anteriores existen por los límites del disco. Se tolera el disco porque es durable y más barato por gigabyte. Con RAM más barata, muchos conjuntos de datos caben enteros en memoria, y aparecen las bases en memoria.

* Algunas son solo caché, como Memcached: perder los datos al reiniciar es aceptable.
* Otras buscan durabilidad: hardware especial, un log de cambios en disco, snapshots periódicos o réplicas. Al reiniciar recargan su estado del disco o de una réplica. Siguen siendo bases en memoria: el disco es un log para durar, y las lecturas salen de la memoria.
* Según el libro, Redis y Couchbase dan durabilidad débil: escriben a disco de forma asíncrona.

El dato contraintuitivo: su ventaja no es evitar leer del disco, porque el sistema operativo ya guarda en caché los bloques recientes. Es evitar el costo de codificar las estructuras de memoria en un formato de disco. Además permiten modelos difíciles en disco, como colas de prioridad y conjuntos. El libro menciona una línea de investigación, el *anti-caching*, que expulsa a disco lo menos usado pero sigue pidiendo que los índices quepan en memoria.

En el arnés: lo que vive solo en un caché se puede perder. El ejemplo de `templates/sdd.md` ya lo aplica: la clave de idempotencia va en la base, y el caché distribuido queda descartado porque no sobrevive a un reinicio.

### Transacciones o analítica

Transacción, aquí, es un grupo de lecturas y escrituras que forman una unidad lógica. No implica ACID (eso es el capítulo 7). El procesamiento transaccional (OLTP) busca pocas filas por clave, con índice, y escribe lo que el usuario ingresa, con baja latencia. El analítico (OLAP) barre muchísimas filas, lee pocas columnas de cada una y calcula agregados, como el ingreso por tienda en un mes.

| Rasgo | OLTP | OLAP |
| --- | --- | --- |
| Lectura | Pocas filas por consulta, por clave | Agregados sobre muchas filas |
| Escritura | Aleatoria, de baja latencia, desde la entrada del usuario | Carga masiva (ETL) o flujo de eventos |
| Quién la usa | El usuario final, por la aplicación | Analistas, para decidir |
| Qué representa | El estado actual | La historia de lo que pasó |
| Tamaño típico | De gigabytes a terabytes | De terabytes a petabytes |

El límite no siempre es nítido. SQL sirve para las dos cargas, y al principio una misma base hacía las dos. Desde fines de los ochenta y comienzos de los noventa, las empresas empezaron a correr la analítica en una base aparte.

En el arnés, esta tabla es el punto 1 de `## Datos e integraciones`: el perfil de datos se escribe por almacén, con su lectura y su escritura. Un reporte de usuario final que trae pocas filas por clave es OLTP aunque se llame "reporte".

### El almacén de datos (*data warehouse*)

Una empresa grande tiene decenas de sistemas OLTP, cada uno con su equipo. Esos sistemas tienen que estar disponibles y responder rápido. Por eso quienes los administran no dejan correr consultas analíticas ad hoc sobre ellos: barren gran parte de los datos y dañan a las transacciones que corren a la vez.

El *data warehouse* es una base aparte, de solo lectura para los analistas, con una copia de los datos de todos los sistemas. Los datos se extraen (volcado periódico o flujo continuo de cambios), se transforman a un esquema cómodo para analizar, se limpian y se cargan: es el ETL (*Extract–Transform–Load*). La ventaja es optimizar para la consulta analítica, porque los índices de la primera mitad del capítulo sirven a OLTP y no a la analítica. Por fuera, ambos hablan SQL. Por dentro divergen, y los fabricantes tienden a especializarse en una de las dos cargas. Los productos que hacen las dos se están volviendo dos motores detrás de una misma interfaz SQL.

El libro observa que en las empresas chicas el almacén de datos casi no existe: tienen pocos sistemas y pocos datos, que caben en una base SQL común o en una planilla.

En el arnés:

* La consulta analítica pesada no corre contra la base OLTP de producción. Va a una réplica de lectura (skill `ddia-05-replicacion`), a un almacén analítico o a un agregado precalculado.
* Sin varios sistemas ni volumen real, no hay almacén analítico: es la misma regla YAGNI de "sin Kafka salvo volumen real" de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md).
* Con base por servicio (norma `servicios`), la analítica que cruza servicios se alimenta de eventos o de una copia: nunca de leer la base de otro servicio. El ETL por lotes es de la skill `ddia-10-procesamiento-por-lotes`; el flujo continuo, de `ddia-11-procesamiento-de-streams`.

### Estrella y copo de nieve

La analítica usa pocos modelos. El más común es el esquema en estrella (*star schema*), o modelado dimensional. En el centro está la tabla de hechos: cada fila es un evento en un momento, por ejemplo la compra de un producto. Se guardan eventos sueltos porque dan la mayor libertad de análisis después, aunque la tabla crezca muchísimo: el libro cita a Apple, Walmart y eBay con decenas de petabytes de historia, casi todo en tablas de hechos.

Algunas columnas del hecho son atributos (precio de venta, costo). Otras son claves foráneas a tablas de dimensiones, que responden quién, qué, dónde, cuándo, cómo y por qué. Hasta la fecha suele ser una dimensión, para marcar feriados. El copo de nieve (*snowflake schema*) parte las dimensiones en subdimensiones (marca y categoría en tablas propias). Está más normalizado, pero la estrella suele preferirse porque es más simple para quien analiza. Las tablas son anchas: los hechos suelen pasar de 100 columnas, a veces varios cientos.

En el arnés: si una feature define un esquema de reportes, es una estrella con un evento por fila, y la `D-n` dice por qué se normaliza una dimensión.

### Almacenamiento por columnas

Las tablas de hechos llegan a billones de filas. Las de dimensiones, a millones. Una consulta analítica típica lee 4 o 5 columnas de más de 100, y casi nunca necesita `SELECT *`. Un motor por filas, como los de OLTP, igual carga cada fila entera, la decodifica y filtra. El almacenamiento por columnas guarda juntos los valores de cada columna, en archivos separados. La consulta lee solo las columnas que usa. Todas las columnas guardan las filas en el mismo orden: la fila 23 se rearma con el valor 23 de cada columna. Parquet aplica la idea a un modelo de documentos.

Los valores de una columna suelen repetirse, y eso comprime bien. Una técnica muy usada en análisis es el bitmap: una columna con n valores distintos se vuelve n mapas de bits, uno por valor, con un bit por fila. Con pocos valores distintos (unos 200 países, según el ejemplo del libro) basta un bit por fila. Con muchos, los mapas quedan casi todos en cero y se comprimen con codificación por largo de racha (*run-length encoding*). Un filtro `IN` es un OR de mapas. Dos filtros con `AND` son un AND de mapas, porque el bit k de cada columna es la misma fila.

Ojo con un nombre engañoso: las "familias de columnas" de Cassandra y HBase, heredadas de Bigtable, guardan juntas todas las columnas de una fila. Ese modelo sigue siendo por filas.

El otro cuello, además del disco, es llevar los datos de la memoria a la CPU. El formato por columnas ayuda: un trozo comprimido cabe en la caché L1 y se recorre en un bucle sin llamadas. Los operadores trabajan directo sobre el trozo comprimido. Esto se llama procesamiento vectorizado.

En el arnés: PostgreSQL guarda por filas (dato del motor, no del libro). El almacén por columnas es para OLAP. No es motivo para sacar de PostgreSQL una carga OLTP.

### Orden y escritura en el almacén por columnas

Las filas pueden guardarse en el orden de llegada, o en un orden elegido que funciona como índice. Se ordena la fila entera, no cada columna por su cuenta: si no, se pierde qué valor va con qué fila. La primera clave de orden se elige por las consultas comunes. Si se pide mucho el último mes, la fecha va primero. La segunda clave agrupa dentro de la primera, por ejemplo el producto dentro del día. El orden además comprime: la primera columna queda en rachas largas, que la codificación por largo de racha reduce a pocos kilobytes aunque haya miles de millones de filas. Las columnas siguientes comprimen menos.

C-Store, y luego Vertica, guardan los mismos datos en varios órdenes: igual hay que replicarlos, así que cada réplica puede ir ordenada para un tipo de consulta. Se parece a tener varios índices secundarios, pero sin punteros: cada copia tiene los valores.

Escribir es el precio. Una columna comprimida no se actualiza en su lugar. Insertar una fila en medio de una tabla ordenada reescribe todos los archivos de columna. La salida es el LSM-tree: las escrituras van a un almacén en memoria y, cuando se juntan suficientes, se fusionan en bloque con los archivos de disco. Las consultas combinan las dos partes sin que el analista lo note.

En el arnés: la carga a un almacén por columnas va por lotes. Escribir fila a fila contra él es usarlo al revés.

### Agregados: vistas materializadas y cubos

No todo almacén analítico es por columnas, pero el formato por columnas puede ser mucho más rápido para consultas ad hoc. Otra herramienta son los agregados materializados. Si muchas consultas piden los mismos conteos o sumas, se guardan calculados. Una vista común es un atajo: la base la expande en cada consulta. Una vista materializada es una copia real del resultado en disco. Cuando cambian los datos de base, hay que actualizarla. Eso encarece la escritura, y por eso el libro dice que se usan poco en bases OLTP. En un almacén de mucha lectura pueden convenir, según el caso.

El cubo de datos (*data cube* u *OLAP cube*) es un caso especial: una grilla de agregados por dimensiones, por ejemplo ventas por fecha y producto, con totales por fila y por columna. Con más dimensiones es un hipercubo. Ciertas consultas quedan instantáneas, como las ventas de ayer por tienda. Pero el cubo es rígido: no responde una pregunta sobre un atributo que no es dimensión. El ejemplo del libro es la proporción de ventas de artículos de más de 100 dólares. Por eso se guardan los datos crudos, y los cubos solo aceleran ciertas consultas.

En el arnés: en PostgreSQL (dato del motor, no del libro) la vista materializada no se refresca sola. Se corre `REFRESH MATERIALIZED VIEW`, y el refresco recalcula la consulta entera. La `D-n` o el spec dicen quién lo corre, cada cuánto y qué atraso tolera el AC que la lee. El modelo de lectura de CQRS de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) sigue la misma regla.

### Las dos escuelas

El resumen del capítulo deja un mapa. OLTP atiende muchas consultas chicas por clave, y su cuello suele ser el tiempo de búsqueda en disco. OLAP atiende pocas consultas enormes, y su cuello es el ancho de banda; ahí el formato por columnas gana terreno. Para OLTP hay dos escuelas. La de log solo agrega y borra archivos viejos: Bitcask, SSTables, LSM-trees. La de actualizar en el lugar trata el disco como páginas fijas: el B-tree. La de log convierte escrituras aleatorias en secuenciales, y por eso sostiene más caudal de escritura. Con este vocabulario se lee la documentación del motor elegido y se entiende qué hace un parámetro de afinado antes de tocarlo.

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | Perfil de datos por almacén, con lectura y escritura. `D-n` del motor con números y `Descartada:`: PostgreSQL con B-tree por defecto, LSM solo con escritura alta medida y compactación vigilada. Dónde corre la analítica. Durabilidad de lo que vive en memoria. Quién refresca cada agregado. |
| Implementer | Cada índice con su consulta y su costo de escritura. Orden de columnas según los filtros. `CONCURRENTLY` en una tabla con datos. Ningún barrido analítico contra la base OLTP de producción. Plan de espacio para los logs de solo agregar. Solo las columnas necesarias en la consulta analítica. |
| Revisor (por la skill `ddia-revision`) | Lo que esta checklist encuentre va a `## Observaciones` como menor, salvo que caiga en otra norma (`rendimiento`, `servicios`, `seguridad`). |

### Conflictos cerrados

* `templates/sdd.md`, punto 6, pide "índices B-Tree para rangos O(log N) y Hash para búsquedas O(1)". El capítulo muestra que el hash rinde en memoria, no responde rangos y en disco rinde mal, y que un B-tree de tres o cuatro niveles ya responde la igualdad. Gana el B-tree por defecto. Un índice hash en la base entra solo con una medición. El mapa hash en memoria de CLRS no cambia.
* [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 5, atribuía a Kleppmann que las consultas complejas sobre el modelo normalizado saturan el pool con locks de tabla. El libro no lo dice; la frase se corrigió con DDIA. El capítulo 3 da otra razón para separar la analítica: barrer gran parte de los datos daña el rendimiento de las transacciones que corren a la vez.
* La misma sección propone vistas materializadas locales para el modelo de lectura. El capítulo dice que encarecen la escritura y se usan poco en OLTP. Gana la combinación: se permiten en la base OLTP con refresco declarado y su costo medido. Un agregado pesado va a una réplica o a un almacén aparte.
* "LSM escribe más rápido, B-tree lee más rápido" frente a medir la carga propia. Gana medir: el libro mismo dice que los benchmarks son poco concluyentes. La regla gruesa no basta para una `D-n`.
* Almacén analítico frente a YAGNI. No chocan: el libro observa que las empresas chicas casi no lo tienen. Sin varios sistemas ni volumen real, no se construye.
* Índice faltante o de más frente a la severidad. Ninguno es hallazgo del registro de `datos`, y `rendimiento` solo marca N+1 y búsquedas lineales anidadas. Un índice que falta o sobra va a `## Observaciones` como menor. Una consulta dentro de un bucle sigue siendo N+1, bloqueante en `rendimiento`.
