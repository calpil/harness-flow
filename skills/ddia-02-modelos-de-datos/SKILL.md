---
name: ddia-02-modelos-de-datos
description: "Usar en harness-flow al decidir el modelo de datos en el SDD (rol producto) o al crear tablas, columnas JSONB y documentos (rol implementer): relacional, documento o grafo, relaciones uno a muchos y muchos a muchos, IDs en vez de texto repetido, esquema en escritura o en lectura, consultas declarativas. Designing Data-Intensive Applications (Kleppmann), capitulo 2."
---

# Modelos de datos y lenguajes de consulta (DDIA, cap. 2)

Esta skill decide qué modelo de datos lleva un servicio y cómo se representan las relaciones entre sus entidades: tabla, documento (en PostgreSQL, una columna JSONB) o grafo. También decide cuándo se guarda un ID y cuándo un texto, quién impone el esquema y dónde vive la consulta. La usa el rol producto al escribir la `D-n` del modelo en el SDD. La usa el implementer al escribir la migración, la entidad y el repositorio. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD, sección `## Datos e integraciones` y la `D-n` que elige el modelo) e implementer (migración, entidad, repositorio y consulta).

Disparadores:

- Vas a escribir la `D-n` que elige la base y el modelo de datos.
- Vas a crear una tabla, una columna JSON o JSONB, una colección o un documento.
- Vas a guardar en una fila un nombre que se repite en otras: región, categoría, sucursal, moneda, autor.
- Una entidad trae listas anidadas (líneas de pedido, direcciones, contactos) y dudas entre tabla hija y JSONB.
- Aparece una relación muchos a muchos, o una jerarquía de profundidad variable (categorías, ubicaciones, organigrama).
- Alguien propone una base de documentos o de grafos en lugar de PostgreSQL.
- Vas a escribir un bucle que une, filtra o agrega en la aplicación lo que una consulta haría.
- Vas a cambiar la forma de un dato ya guardado: partir un campo, sacar una clave del JSONB a una columna.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Cómo guarda e indexa el motor; carga transaccional frente a analítica | `ddia-03-almacenamiento-e-indices` |
| Formato de codificación y compatibilidad entre versiones del esquema | `ddia-04-codificacion-y-evolucion` |
| Outbox, Idempotency-Key, OCC con `version`, CQRS, Expand-Contract, "sin Kafka salvo volumen real" | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Transacciones y aislamiento de escrituras concurrentes | `ddia-07-transacciones` |
| MapReduce y procesamiento por lotes | `ddia-10-procesamiento-por-lotes` |
| Desnormalización como dato derivado, cachés y vistas | `ddia-12-datos-derivados-y-correccion` |
| Base por servicio; joins entre bases de servicios distintos | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| N+1 y orden de magnitud de la consulta | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Filas y tipos del ORM que se filtran fuera del adaptador | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), norma `diseno` |
| Validar el dato externo en la barricada | skills `code-complete-*`, norma `construccion` |
| Inyección en consultas armadas a mano | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| La lista transversal del revisor | `ddia-revision` |

## Reglas del paso

1. Elige el modelo por la forma de las relaciones. Árbol de uno a muchos que se lee entero: documento. Muchos a uno y muchos a muchos: tablas con clave foránea. Todo conectado con todo, con recorridos de largo variable: grafo. (cap. 2)
2. Parte de PostgreSQL relacional. Una base de documentos o de grafos entra solo con su `D-n` y su `Descartada:`. Esa `D-n` nombra la consulta o la relación que PostgreSQL no resuelve. (cap. 2)
3. En la `D-n` del modelo, lista cada relación con su cardinalidad (1-N, N-1, N-N) y dónde vive: tabla hija, JSONB o tabla puente. (cap. 2)
4. Guarda un ID cuando el dato tiene significado humano y se repite. El nombre vive en una sola fila y las demás lo referencian. Usa texto libre solo si la pantalla lo pide libre y nadie filtra ni agrupa por él. (cap. 2)
5. Referencia con un identificador sin significado, que nunca cambia. No uses como clave foránea el correo, el nombre ni un código que el negocio puede cambiar. (cap. 2)
6. Normaliza el modelo de escritura. Una copia deliberada (el precio o el nombre al momento del pedido) se declara en el spec como instantánea que no se actualiza. Una copia que debe seguir al original lleva una `D-n` que dice quién la mantiene. (cap. 2)
7. Usa JSONB para un árbol autocontenido que pertenece a una fila y se lee y se escribe con ella: preferencias, atributos que varían por tipo, el cuerpo de una respuesta externa. No guardes ahí referencias a otras entidades ni claves por las que filtras o unes a menudo. (cap. 2)
8. Si un elemento anidado debe ser referenciado desde afuera, o lo edita otro escritor, sácalo a su tabla con su ID. (cap. 2)
9. Mantén chicos los documentos y las columnas JSONB. No escribas una lista que crece con cada evento dentro de la misma fila. (cap. 2)
10. Impón el esquema al escribir: tipo de columna, `NOT NULL`, clave foránea, `CHECK`. Deja el esquema en lectura para datos heterogéneos o impuestos por un sistema externo, y valida igual su forma en la barricada. (cap. 2)
11. Haz el join en SQL cuando las dos tablas viven en la misma base. Un bucle que consulta por cada elemento es un join a mano y un N+1. (cap. 2)
12. Escribe la consulta declarativa: qué filas quieres, no cómo recorrerlas. No filtres ni agregues en memoria lo que la base puede filtrar o agregar. (cap. 2)
13. No dependas de un orden que la consulta no pide. Sin `ORDER BY`, el orden de las filas no está garantizado. (cap. 2)
14. Planifica el cambio de forma del dato. Agregar la columna es barato; reescribir todas las filas es lo lento. Rellena por lotes o al leer, dentro de Expand-Contract. En JSONB, el código lee la forma vieja y la nueva mientras convivan. (cap. 2)
15. Consulta una jerarquía de profundidad variable con `WITH RECURSIVE`, no con una consulta por nivel. Indexa cada extremo de la arista que se recorre. (cap. 2)
16. Las funciones que entregas a un marco que puede reejecutarlas (map, reduce, procesador de lotes) son puras: solo usan su entrada, no consultan la base y no tienen efectos. (cap. 2)
17. Mira la consulta que genera el ORM. El ORM ahorra código de traducción, pero no borra la diferencia entre objetos y tablas. (cap. 2)

## Checklist

Úsala sobre el SDD (producto), sobre la migración y el repositorio (implementer) y sobre el diff (revisor, junto con `ddia-revision`). Lo que encuentres va a `## Observaciones` como menor, salvo que sea un hallazgo con severidad de `datos` (`scripts/normas.py`) o caiga en otra norma.

### La decisión del modelo (cap. 2)

- [ ] ¿El SDD tiene una `D-n` que nombra el modelo (relacional, relacional con JSONB, documento o grafo) y una `Descartada:` con su porqué?
- [ ] ¿La `D-n` se justifica por las relaciones y las consultas del dominio, y no por moda ni por una escala sin cifra?
- [ ] ¿Cada relación tiene su cardinalidad (1-N, N-1, N-N) y su lugar: tabla hija, JSONB o tabla puente?
- [ ] Si la `D-n` elige una base fuera de PostgreSQL, ¿nombra la consulta que PostgreSQL no resuelve?
- [ ] Si conviven dos bases, ¿la `D-n` dice cuál es la fuente de verdad y cómo llega el dato a la otra? Escribir en las dos sin Outbox es el hallazgo bloqueante de `datos`.
- [ ] ¿El PRD ya nombra como entidad algo que el modelo guarda como texto (empresa, sucursal, categoría)?

### IDs, referencias y copias (cap. 2)

- [ ] ¿Algún dato con significado humano (región, categoría, sucursal, nombre de cliente) se repite como texto en muchas filas o documentos?
- [ ] ¿Cada referencia a otra entidad es un ID con clave foránea, y no un nombre?
- [ ] ¿El ID referenciado es estable y sin significado, o es un dato que el negocio puede cambiar (correo, nombre, código comercial)?
- [ ] ¿Cada relación muchos a muchos tiene su tabla puente, con clave foránea a los dos lados y unicidad del par?
- [ ] ¿Hay una copia deliberada (precio, nombre o foto al momento del hecho)? ¿El spec dice que no se actualiza?
- [ ] ¿Hay una copia que debía seguir al original y nadie la mantiene al día?
- [ ] ¿Una lista de valores estándar (regiones, monedas, sectores) vive en una tabla o en un enumerado, y no como texto libre?

### JSONB y documentos (cap. 2)

- [ ] ¿Lo que va en JSONB es un árbol que pertenece a una sola fila y se lee entero con ella?
- [ ] ¿El JSONB guarda IDs de otras entidades que después se resuelven con consultas extra o con un join a mano?
- [ ] ¿Alguna consulta frecuente filtra, ordena, une o agrega por una clave de adentro del JSONB? Esa clave pedía columna, o al menos un índice y una `D-n`.
- [ ] ¿Algún elemento anidado necesita que lo referencien desde afuera, o lo edita otro escritor? Pedía tabla e ID propio.
- [ ] ¿Las claves que el código da por obligatorias se validan al escribir (`CHECK`, barricada), o solo se suponen al leer?
- [ ] ¿El documento puede crecer sin tope, con un elemento más por cada evento?
- [ ] ¿Dos escritores pueden cambiar partes distintas del mismo JSONB? ¿La fila tiene control optimista? Sin él es el hallazgo mayor de `datos`.
- [ ] ¿El código que lee el JSONB tolera la forma vieja del documento (clave ausente, nombre anterior)?

### Esquema y su cambio (cap. 2)

- [ ] ¿Las columnas que siempre deben tener valor son `NOT NULL`, y cada referencia tiene su clave foránea?
- [ ] ¿El esquema en lectura se justifica por datos heterogéneos o externos, y no por ahorrarse una migración?
- [ ] ¿La migración agrega la columna sin reescribir la tabla, y rellena una tabla grande por lotes o al leer?
- [ ] ¿Mientras convivan la forma vieja y la nueva, el código lee las dos? (Expand-Contract)
- [ ] ¿El cambio de forma de un JSONB tiene un plan para los documentos ya escritos?

### Consultas (cap. 2)

- [ ] ¿Hay un bucle en la aplicación que une, filtra o agrega lo que una consulta SQL haría?
- [ ] ¿El ORM lanza una consulta por elemento al recorrer una relación? Es N+1, norma `rendimiento`.
- [ ] ¿Algún código o test depende del orden de las filas sin `ORDER BY`?
- [ ] ¿La consulta dice qué quiere y deja el camino al optimizador, o lo fuerza desde el código?
- [ ] ¿Las funciones que se pasan a un marco de map, reduce o lotes son puras: sin consultas extra y sin efectos?
- [ ] ¿Un tipo de fila o una entidad del ORM sale del adaptador hacia el dominio o el controlador? Norma `diseno`.

### Jerarquías y grafos (cap. 2)

- [ ] ¿Hay una jerarquía de profundidad variable? ¿Se consulta con `WITH RECURSIVE`, y no con una consulta por nivel?
- [ ] ¿La consulta recursiva se detiene si los datos traen un ciclo?
- [ ] ¿La tabla de aristas tiene índice en cada extremo que se recorre?
- [ ] Si se propone una base de grafos, ¿los recorridos de largo variable son el centro del producto, o bastaba una tabla de aristas?
- [ ] ¿Una tabla genérica (vértices y aristas con JSON, o entidad-atributo-valor) reemplaza tablas del dominio sin necesidad?

## Capítulo 2 — Modelos de datos y lenguajes de consulta

El capítulo parte de una idea: el modelo de datos condiciona el código y también la forma de pensar el problema. Una aplicación apila modelos. El mundo real se vuelve objetos y estructuras. Esos objetos se guardan en un modelo general: tablas, documentos JSON o XML, un grafo. El motor representa ese modelo en bytes, y el hardware representa los bytes. Cada capa esconde la de abajo detrás de un modelo limpio.

Todo modelo supone un uso. Unas operaciones salen fáciles y rápidas; otras, incómodas o lentas. El capítulo trata la segunda capa, el modelo general. Cómo lo implementa el motor es tema de `ddia-03-almacenamiento-e-indices`.

En el arnés, esa segunda capa se decide una vez por servicio, en el SDD. Cambiarla después cuesta una migración de datos, no un refactor.

### Relacional frente a documento

Codd propuso el modelo relacional en 1970: relaciones (tablas) que son colecciones sin orden de tuplas (filas). Muchos dudaban de que pudiera implementarse con eficiencia. A mediados de los 80, las bases relacionales y SQL ya eran la herramienta habitual para datos con estructura regular. El libro calcula su dominio en 25 a 30 años.

Nació del procesamiento de datos de negocio: transacciones (ventas, banca, reservas de vuelos, inventario) y lotes (facturación, nómina, reportes). Su meta fue esconder la representación interna detrás de una interfaz limpia.

Los competidores pasaron. En los 70 e inicios de los 80, las alternativas eran el modelo de red y el jerárquico, y el relacional se impuso a los dos. Las bases de objetos vinieron y se fueron entre fines de los 80 e inicios de los 90. Las bases XML, a inicios de los 2000, quedaron en un nicho. Cada una tuvo su ola de entusiasmo y ninguna duró. El relacional, en cambio, generalizó bien fuera del negocio: publicación, redes sociales, comercio, juegos, aplicaciones SaaS.

NoSQL es el intento de los 2010. El nombre no designa una tecnología. Nació en 2009 como hashtag de un encuentro sobre bases distribuidas, libres y no relacionales, y después se releyó como *Not Only SQL*. El libro da cuatro motivos para adoptarlas:

* Más escala de la que una relacional da con facilidad: datos muy grandes o mucho caudal de escritura.
* Preferencia por el software libre frente a las bases comerciales.
* Consultas especializadas que el modelo relacional no soporta bien.
* Frustración con esquemas rígidos y deseo de un modelo más dinámico.

La conclusión del libro es la convivencia: relacionales junto a almacenes no relacionales, cada uno en su caso. Se le llama *polyglot persistence* (persistencia políglota).

En el arnés, la persistencia políglota tiene un costo que el capítulo no mide. Cada base extra es otro dato que mantener coherente (Outbox, norma `datos`) y otra pieza que operar. Por eso el arnés parte de PostgreSQL y pide una `D-n` por cada base adicional. Ese criterio es del arnés. El libro solo dice que cada caso puede pedir otra herramienta.

### El desajuste objeto-relacional

El código suele estar en un lenguaje orientado a objetos, y la base, en tablas. Entre los dos hace falta una capa de traducción. El libro toma de la electrónica el nombre *impedance mismatch* (desajuste de impedancia). Los ORM (nombra ActiveRecord e Hibernate) recortan el código repetitivo de esa capa. No esconden del todo la diferencia.

El ejemplo es un currículum. Nombre y apellido aparecen una vez por usuario. Cargos, estudios y datos de contacto son varios: una relación uno a muchos. El libro da tres formas de guardarla:

| Forma | Qué da | En PostgreSQL y el arnés |
| --- | --- | --- |
| Tablas hijas con clave foránea al usuario: la forma normalizada clásica | Cada parte se consulta e indexa sola. Leer el perfil entero pide varias consultas o un join de varias tablas. | `pedido` y `linea_pedido`. La forma por defecto cuando las partes se consultan solas o tienen identidad. |
| Tipos estructurados, XML o JSON dentro de la fila, con consulta e índice adentro (el libro cita a PostgreSQL entre las bases que lo soportan) | Varios valores en una fila, con consulta interna. | Columna JSONB. Razonable para el árbol que se lee entero con su dueño. |
| JSON o XML guardado como texto, que solo la aplicación interpreta | Lo más simple de escribir. En general, la base no consulta adentro. | Columna `text` con JSON. No se usa: si es JSON, va en JSONB. |

Para algo casi autocontenido, como un currículum, el JSON calza bien. Tiene mejor localidad: todo está en un lugar y una consulta basta. Las relaciones uno a muchos del perfil forman un árbol, y el JSON hace visible ese árbol. El libro deja dos advertencias. El JSON tiene problemas propios como formato de codificación (capítulo 4, `ddia-04-codificacion-y-evolucion`). Y la falta de esquema no es solo una ventaja (ver más abajo).

En el arnés, el ORM o el driver del stack (EF Core, Hibernate o JPA, TypeORM, Prisma, pgx, Dapper) vive en el adaptador. La forma de la tabla no sale de ahí: el dominio ve sus tipos, no filas (norma `diseno`). La consulta que el ORM genera se mira. Recorrer en un bucle una colección de carga perezosa es el N+1 de la norma `rendimiento`.

### Muchos a uno y muchos a muchos

En el currículum del ejemplo, la región y el sector se guardan como IDs, no como texto. Si la pantalla pidiera texto libre, guardar texto tendría sentido. Con una lista estándar para elegir, el libro cuenta cinco ventajas:

* Estilo y ortografía iguales en todos los registros.
* Sin ambigüedad, por ejemplo entre dos ciudades con el mismo nombre.
* Un cambio de nombre se hace en un solo lugar.
* La lista se traduce, y cada usuario la ve en su idioma.
* Mejor búsqueda: la lista puede saber que una ciudad está dentro de una región. El texto no lo dice.

ID o texto es una pregunta de duplicación. Con ID, lo que tiene significado para una persona vive en un solo lugar, y el resto lo referencia. El ID no significa nada para nadie, así que nunca tiene que cambiar. Lo que significa algo puede cambiar. Si está copiado, hay que actualizar cada copia: más escrituras y riesgo de copias que no coinciden. Quitar esa duplicación es la idea central de la normalización. El libro da una regla práctica: si duplicas valores que podrían vivir en un solo lugar, el esquema no está normalizado.

Normalizar exige relaciones muchos a uno: muchos usuarios viven en una región. Esas relaciones calzan mal en el modelo de documento, donde los joins suelen ser débiles. Sin join en la base, el join se hace en la aplicación con varias consultas. El trabajo no desaparece: se muda al código.

Además, los datos se interconectan a medida que crecen las features. El libro da dos ejemplos sobre el currículum. La empresa y la escuela pasan de texto a entidades con su propia página. Y una recomendación entre usuarios muestra la foto de quien la escribe: si esa persona cambia su foto, la recomendación debe mostrar la nueva. Por eso referencia su perfil en lugar de copiar la foto. Las dos features traen relaciones muchos a muchos. Lo que cabe en un documento queda adentro. Las referencias a empresas, escuelas y usuarios piden joins.

| Idea del capítulo | En el arnés |
| --- | --- |
| ID para lo que tiene significado humano | La fila de `pedido` guarda `cliente_id` y `sucursal_id`, no el nombre de la sucursal. |
| El ID no cambia porque no significa nada | Clave sustituta (UUID o secuencia). El correo, el nombre o un código comercial van en columnas con unicidad, no como clave foránea. |
| Cada copia obliga a actualizar todas | Una copia que debe seguir al original lleva una `D-n` con quién la mantiene. Si no la tiene, debía ser una referencia. |
| Los datos se interconectan con el tiempo | Si el PRD ya nombra la entidad, nace como referencia. Si no, queda texto, y el paso a entidad es una migración Expand-Contract. |

Una distinción del arnés, no del libro: la instantánea. El precio de un producto en la línea de un pedido no sigue al catálogo. Registra un hecho del pasado. Esa copia es correcta y no es desnormalización, porque nunca se actualiza. El spec la nombra como instantánea para que nadie la "arregle" con una referencia.

### Los modelos jerárquico y de red: la historia como advertencia

El debate entre documento y relacional es más viejo que NoSQL. La base de negocio más popular de los 70 fue IMS, de IBM. Se hizo para el inventario del programa Apollo y salió al mercado en 1968; el libro dice que todavía se mantiene. Usaba el modelo jerárquico: todo es un árbol de registros dentro de registros, muy parecido al JSON. Funcionaba bien para uno a muchos y mal para muchos a muchos, y no tenía joins. Había que duplicar datos o resolver referencias a mano. Son los mismos problemas que el libro ve hoy en las bases de documentos.

Hubo dos respuestas. El modelo de red, estandarizado por el comité CODASYL, dejó que un registro tuviera varios padres. Los enlaces eran punteros guardados en disco, no claves foráneas. A un registro se llegaba solo siguiendo un camino desde la raíz: el *access path* (camino de acceso). La consulta movía un cursor por listas de registros. La aplicación tenía que llevar en la cabeza cada camino posible; miembros del propio comité lo compararon con navegar un espacio de n dimensiones. Escribir el camino a mano exprimía el hardware de los 70, pero volvía rígido el código. Un camino nuevo obligaba a reescribir las consultas escritas a mano. En CODASYL, además, el join quedaba hecho al insertar; en el relacional se hace al consultar.

El modelo relacional dejó los datos a la vista: una tabla es un conjunto de filas y nada más. Se lee cualquier fila que cumpla una condición. El camino de acceso lo elige el optimizador de consultas, no quien programa. Para consultar de otra manera, se agrega un índice y las consultas lo usan sin cambiar. El optimizador cuesta mucho construirlo, pero se construye una vez y todas las aplicaciones lo aprovechan.

Las bases de documentos volvieron al modelo jerárquico en un punto: guardan lo anidado dentro del padre. Para muchos a uno y muchos a muchos no son distintas de las relacionales. El elemento relacionado se identifica con un ID: clave foránea en una, referencia de documento en la otra. Ese ID se resuelve al leer, con un join o con consultas extra. Según el libro, no repitieron el camino de CODASYL.

En el arnés, la advertencia tiene una forma concreta: el repositorio que navega objetos a mano. Cargar el pedido, luego cada línea, luego cada producto, con una consulta por paso, es escribir el camino de acceso en la aplicación. Ese código se rompe cuando cambia el acceso y no aprovecha el índice que se agregue después. La consulta pertenece a SQL, y el camino, al optimizador.

### Relacional o documento hoy

El libro compara aquí solo el modelo de datos. La tolerancia a fallos y la concurrencia quedan para los capítulos 5 y 7. A favor del documento: flexibilidad de esquema, rendimiento por localidad y cercanía a las estructuras de la aplicación. A favor del relacional: joins y relaciones muchos a uno y muchos a muchos.

¿Cuál da código más simple? Depende de las relaciones:

* Si el dato es un árbol de uno a muchos que se carga entero, el documento es probablemente buena idea. Partirlo en varias tablas (el libro lo llama *shredding*) da esquemas pesados y código complicado sin necesidad.
* El documento no deja apuntar directo a un elemento anidado. Hay que decir algo como "el segundo cargo de la lista del usuario 251", parecido al camino jerárquico. Con poco anidamiento no suele importar.
* La falta de joins puede no importar. Una aplicación de analítica que registra eventos quizá nunca necesite muchos a muchos.
* Si hay muchos a muchos, el documento pierde. Desnormalizar obliga al código a mantener coherentes las copias. Emular el join en la aplicación mueve complejidad al código y suele ser más lento que el join de la base.

Para datos muy interconectados, el libro resume: el documento es incómodo, el relacional es aceptable y el grafo es lo más natural.

| Forma del dato | Modelo | En PostgreSQL |
| --- | --- | --- |
| Árbol de uno a muchos que se lee y escribe entero con su dueño | Documento | Columna JSONB en la fila del dueño |
| Partes que se consultan solas, que otros referencian o que edita otro escritor | Relacional | Tabla hija con su ID |
| Muchos a uno hacia una lista estándar | Relacional | Clave foránea a la tabla de la lista |
| Muchos a muchos | Relacional | Tabla puente con unicidad del par |
| Jerarquía o red de profundidad variable | Grafo | Tabla de aristas y `WITH RECURSIVE`; base de grafos solo con `D-n` |

### Esquema en escritura y esquema en lectura

La mayoría de las bases de documentos, y el soporte JSON de las relacionales, no imponen esquema al documento. "Sin esquema" engaña: el código que lee supone una estructura. Hay un esquema implícito que la base no hace cumplir. El libro prefiere llamarlo *schema-on-read*: la estructura se interpreta al leer. Lo opone a *schema-on-write*: la base verifica cada escritura contra un esquema explícito. La analogía es el tipado dinámico frente al estático. El libro no declara un ganador.

La diferencia se nota al cambiar la forma del dato. El ejemplo: pasar de un nombre completo a nombre y apellido separados. Con documentos, se escriben los nuevos con los campos nuevos, y el código completa los viejos al leerlos. Con tablas, se agrega la columna y se rellena con un `UPDATE`.

Los cambios de esquema tienen fama de lentos y de exigir un corte de servicio. El libro dice que la fama no es del todo justa: la mayoría de las relacionales ejecuta el `ALTER TABLE` en milisegundos. La excepción que nombra es MySQL, que copia la tabla entera, con herramientas para rodearlo. Lo lento es el `UPDATE` sobre una tabla grande, porque reescribe cada fila. Si eso no es aceptable, la columna queda en `NULL` y se completa al leer, como haría una base de documentos.

El esquema en lectura conviene cuando los registros no comparten estructura. Pasa si hay muchos tipos de objeto y no es práctico darle una tabla a cada uno. También si la estructura la decide un sistema externo que cambia cuando quiere. Si todos los registros deben tener la misma forma, el esquema documenta y hace cumplir esa forma.

En el arnés:

* Esquema en escritura por defecto: columna tipada, `NOT NULL`, clave foránea, `CHECK`.
* El JSONB de PostgreSQL no trae esquema propio. Si el código da claves por obligatorias, se validan en la barricada al escribir y, si conviene, con un `CHECK` sobre el JSONB. Un JSONB con claves que todos los registros tienen es una tabla escondida.
* El cambio de forma va en Expand-Contract ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 6). El capítulo aporta al paso "Migrar": lo caro es reescribir filas, así que el relleno va por lotes o se resuelve al leer mientras la columna esté en `NULL`. En PostgreSQL, agregar una columna sin valor por omisión, o con uno no volátil, no reescribe la tabla (documentación de PostgreSQL, no dato del libro).
* Dentro de un JSONB rige lo mismo: el código lee la clave vieja y la nueva hasta que ningún documento tenga la vieja.

### Localidad de los datos

Un documento se guarda como una cadena continua: JSON, XML o una variante binaria. Si la aplicación suele necesitarlo entero, por ejemplo para mostrar una página, esa localidad rinde. Repartido en varias tablas, hacen falta varias búsquedas en índices, con más lecturas de disco y más tiempo.

La ventaja vale solo si se usa gran parte del documento a la vez. La base suele cargarlo entero aunque se lea un pedazo. Al actualizarlo, suele reescribirlo entero; solo un cambio que no altera el tamaño codificado se hace en el lugar. Por eso el libro recomienda documentos chicos y evitar escrituras que los agranden. Esas limitaciones, dice, reducen bastante los casos en que una base de documentos sirve.

La localidad no es exclusiva del documento. El libro cita tres casos fuera de él: Spanner deja declarar filas intercaladas dentro de una tabla padre, Oracle tiene *multi-table index cluster tables* y el modelo de Bigtable usa familias de columnas.

En el arnés, para una columna JSONB:

* PostgreSQL escribe una versión nueva de la fila en cada `UPDATE`. El valor JSONB que cambia se escribe entero, aunque cambie una sola clave (comportamiento de PostgreSQL, no dato del libro). Un JSONB grande que se toca seguido es caro.
* El control optimista con `version` (norma `datos`) protege la fila entera. Dos escritores que tocan claves distintas del mismo JSONB chocan entre sí. Si eso pasa a menudo, la parte que se edita por separado pide su tabla.
* La lista que crece por evento (historial, comentarios, intentos) no va dentro del JSONB: va en su tabla.

### Convergencia de documento y relacional

Las relacionales, salvo MySQL, soportan XML desde mediados de los 2000, con cambios locales, consultas e índices dentro del documento. El libro fecha un soporte JSON parecido en PostgreSQL 9.3, MySQL 5.7 e IBM DB2 10.5. Del otro lado, alguna base de documentos agregó joins a su lenguaje. Algunos drivers resuelven referencias del lado del cliente: es un join en el cliente, más lento porque suma viajes de red y está menos optimizado. Una nota del libro recuerda que la descripción original de Codd ya admitía valores anidados (los dominios *nonsimple*).

El libro ve bien esta convergencia. Los modelos se complementan, y un híbrido de relacional y documento le parece buen camino.

En el arnés, ese híbrido es la opción por defecto: PostgreSQL con tablas para las entidades y sus relaciones, y JSONB para los árboles autocontenidos. La regla para no abusar del JSONB sale del capítulo. Si adentro hay IDs que se resuelven con consultas extra, o nombres que se repiten en otros documentos, el JSONB esconde una relación. Esa relación va a una tabla.

### Lenguajes declarativos e imperativos

SQL es declarativo. IMS y CODASYL se consultaban con código imperativo, en general COBOL que recorría registro a registro. El ejemplo del libro es filtrar los tiburones de una lista de animales. El código imperativo recorre la lista, compara y acumula. El álgebra relacional y SQL solo dicen la condición.

Una consulta declarativa dice qué datos quieres: condiciones, orden, agrupación, agregados. No dice cómo obtenerlos. La base elige índices, métodos de join y orden de ejecución. El libro da tres ventajas:

* Es más corta y más fácil de usar.
* Esconde el motor. La base puede mejorar su rendimiento sin que nadie cambie las consultas. Como SQL no garantiza un orden, la base puede mover registros (por ejemplo, para recuperar espacio) sin romper nada. Con código imperativo, la base nunca sabe si el código depende del orden.
* Se presta a la ejecución en paralelo. Las CPU crecen en núcleos más que en frecuencia. El código imperativo fija un orden de pasos y es difícil de repartir.

El libro lleva la idea a la web. Pintar de azul el título de la sección seleccionada es una regla de CSS, o un patrón XPath en XSL. Con la API del DOM en JavaScript es un doble bucle más largo y con dos defectos. Si la clase se quita, el azul queda hasta recargar la página. Y para usar una API nueva y más rápida hay que reescribir el código. El navegador, en cambio, mejora CSS y XPath sin romper a nadie.

En el arnés:

* Backend: el filtro, el join, el orden y la agregación van en la consulta. Un `for` que filtra en memoria trae más filas de las necesarias y queda atado a un orden.
* Ningún código ni test depende del orden de las filas sin `ORDER BY`.
* Frontend (Angular): la plantilla con enlaces de datos y clases condicionales es la forma declarativa. Tocar el DOM a mano repite los dos defectos del ejemplo. La analogía es del libro; aplicarla a Angular es del arnés.

### MapReduce como consulta

MapReduce es un modelo para procesar grandes volúmenes en muchas máquinas, popularizado por Google. Algunas bases NoSQL (el libro nombra MongoDB y CouchDB) ofrecen una forma limitada, para consultas de solo lectura sobre muchos documentos. Queda entre lo declarativo y lo imperativo: la lógica va en fragmentos de código que el marco llama una y otra vez.

El ejemplo es contar los tiburones avistados por mes. En PostgreSQL es un `SELECT` con `date_trunc`, `WHERE` y `GROUP BY`. En MapReduce son dos funciones. `map` emite una clave año-mes y la cantidad de cada observación. `reduce` suma las cantidades de cada clave. Las dos deben ser puras: solo usan su entrada, no hacen consultas extra y no tienen efectos. Eso deja a la base correrlas donde quiera, en cualquier orden, y repetirlas si algo falla.

El libro marca dos problemas de uso. Escribir dos funciones coordinadas cuesta más que una consulta. Y una consulta declarativa le da más margen al optimizador. Por eso MongoDB 2.2 agregó un lenguaje declarativo, el *aggregation pipeline*: expresividad parecida a un subconjunto de SQL, con sintaxis JSON. La moraleja del libro: un sistema NoSQL puede terminar reinventando SQL sin querer. También aclara que nada en SQL lo ata a una sola máquina.

En el arnés, un reporte o un agregado en línea es un `GROUP BY` en PostgreSQL, no un recorrido en la aplicación. La regla de las funciones puras rige para toda función que un marco pueda reejecutar: procesadores de lotes y de streams (`ddia-10-procesamiento-por-lotes`, `ddia-11-procesamiento-de-streams`). Una consulta o un efecto dentro de esa función rompe la reejecución.

### Modelos de grafo

Si las relaciones muchos a muchos son muy comunes, el grafo se vuelve el modelo natural. Un grafo tiene vértices (nodos, entidades) y aristas (relaciones). El libro da tres ejemplos de un solo tipo de vértice: red social, grafo de la web, red vial o ferroviaria. Sobre ellos corren algoritmos conocidos, como el camino más corto y PageRank. Un grafo también puede mezclar tipos: Facebook mantiene uno solo con personas, lugares, eventos, check-ins y comentarios. El ejemplo del capítulo son Lucy, de Idaho, y Alain, de Beaune, casados y residentes en Londres.

**Property graph.** En el *property graph*, cada vértice tiene ID, aristas de salida, aristas de entrada y propiedades clave-valor. Cada arista tiene ID, vértice de origen (*tail*), vértice de destino (*head*), una etiqueta con el tipo de relación y propiedades. El libro lo muestra como dos tablas de PostgreSQL, vértices y aristas, con índice en cada extremo de la arista. Tres rasgos le dan flexibilidad:

* Cualquier vértice puede unirse a cualquier otro.
* Desde un vértice se recorren sus aristas hacia adelante y hacia atrás.
* Las etiquetas guardan varios tipos de relación en un mismo grafo.

El ejemplo muestra lo que a un esquema relacional le cuesta. Cada país divide su territorio de otra forma. Hay países dentro de otros. Y la granularidad varía: de Lucy se sabe la ciudad donde vive, pero solo el estado donde nació. Sumar un tipo de vértice nuevo, como alérgenos y alimentos, no exige rediseñar nada.

**Cypher.** Lenguaje declarativo para property graphs, creado para Neo4j. Usa flechas: `(persona) -[:BORN_IN]-> ()`. La consulta del ejemplo busca personas nacidas en Estados Unidos que viven en Europa. `-[:WITHIN*0..]->` significa "seguir aristas `WITHIN` cero o más veces", como el `*` de una expresión regular. El optimizador decide si empieza por las personas o por los dos lugares.

**Grafos en SQL.** Se puede, con dificultad. En SQL se suele saber de antemano cuántos joins hay. En un grafo, el número de saltos no se conoce: la residencia puede ser una calle, una ciudad o una región. Desde SQL:1999 existe la consulta recursiva (`WITH RECURSIVE`), que PostgreSQL soporta entre otras. La misma consulta ocupa 4 líneas en Cypher y 29 en SQL. Para el libro, esa diferencia muestra que cada modelo sirve a casos distintos.

**Triple-store y SPARQL.** En un *triple-store*, todo se guarda como (sujeto, predicado, objeto). Si el objeto es un valor, el triple es una propiedad del sujeto. Si es otro vértice, el triple es una arista. El modelo es casi equivalente al property graph. El libro lo separa de la web semántica. RDF quiso que los sitios publicaran datos combinables entre sí; se sobrevendió a inicios de los 2000 y no se realizó. Aun así, los triples sirven como modelo interno. RDF usa URIs en los predicados para que los datos de dos fuentes no choquen. SPARQL es anterior a Cypher, que le tomó el *pattern matching*, y escribe la consulta del ejemplo aún más corta.

**Grafo frente a CODASYL.** No es el modelo de red de vuelta. El libro da cuatro diferencias:

* No hay un esquema que limite qué se une con qué.
* A cualquier vértice se llega por su ID o por un índice, no solo por un camino.
* Vértices y aristas no guardan un orden.
* Las consultas pueden ser declarativas.

**Datalog.** Es más viejo que SPARQL y Cypher; la academia lo estudió en los 80, y es la base de los lenguajes que vinieron después. Escribe los hechos como `predicado(sujeto, objeto)`. Define reglas que derivan predicados nuevos, y las reglas se llaman entre sí, también de forma recursiva. Se combinan y se reutilizan entre consultas. Es menos cómodo para una consulta simple y aislada, y rinde mejor cuando los datos son complejos.

En el arnés, el grafo se justifica por la consulta, no por la forma del dibujo:

| Señal | Qué basta |
| --- | --- |
| Una jerarquía (categorías, ubicaciones, organigrama) que se consulta de vez en cuando | Columna `padre_id` o tabla de aristas en PostgreSQL, con `WITH RECURSIVE` |
| Muchos tipos de relación, con consultas de uno o dos saltos | Tablas puente, con su tipo de relación si hace falta |
| Recorridos de largo variable en el centro del producto, largos y lentos en SQL según una medición | Base de grafos, con `D-n`, `Descartada:` PostgreSQL con la medición, y Outbox si convive con la base principal |

Una jerarquía en PostgreSQL (los productos de una categoría y de todas sus subcategorías):

```sql
WITH RECURSIVE bajo(id) AS (
    SELECT id FROM categorias WHERE id = $1
  UNION
    SELECT c.id FROM categorias c JOIN bajo b ON c.padre_id = b.id
)
SELECT p.id, p.nombre FROM productos p JOIN bajo b ON p.categoria_id = b.id;
```

`UNION` descarta filas repetidas. En una consulta como esta, eso basta para que un ciclo en los datos no la deje girando sin fin. Si la consulta arrastra la profundidad o el camino, las filas dejan de repetirse: hace falta la cláusula `CYCLE` o un arreglo de visitados (documentación de PostgreSQL, no dato del libro).

### Lo que el capítulo deja fuera

El resumen del libro ordena la historia. El árbol jerárquico no servía para muchos a muchos, y por eso nació el relacional. NoSQL se abrió en dos direcciones. Los documentos sirven cuando los datos vienen en documentos autocontenidos y las relaciones entre ellos son raras. Los grafos sirven cuando cualquier cosa puede relacionarse con cualquier otra. Un modelo puede emularse sobre otro, pero el resultado suele ser incómodo. Documentos y grafos no suelen imponer esquema; la aplicación igual supone una estructura. La pregunta es si esa estructura es explícita o implícita.

Quedan fuera otros modelos. El libro nombra tres:

* La búsqueda por similitud de secuencias genéticas (GenBank).
* El análisis de la física de partículas, a escala de cientos de petabytes (el LHC).
* La búsqueda de texto completo, que el libro retoma en el capítulo 3 y en la Parte III.

En el arnés, la búsqueda de texto completo es otro modelo, no un `LIKE` con comodines sobre una columna. Su índice es tema de `ddia-03-almacenamiento-e-indices`.

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | Una `D-n` del modelo: relacional, relacional con JSONB, documento o grafo, con `Descartada:`. Cada relación con su cardinalidad y su lugar. Una base fuera de PostgreSQL solo con la consulta que la justifica. |
| Implementer | IDs para lo que tiene significado humano. Tabla puente para muchos a muchos. JSONB solo para el árbol autocontenido. Esquema en escritura. Join y agregado en SQL. `WITH RECURSIVE` para jerarquías. Cambio de forma en Expand-Contract, con relleno por lotes o al leer. |
| Revisor (con `ddia-revision`) | Texto repetido donde iba un ID, JSONB que esconde relaciones, join en la aplicación, orden supuesto sin `ORDER BY`. Va a `## Observaciones` como menor, salvo que sea un hallazgo de `datos` o caiga en `rendimiento`, `diseno` o `servicios`. |

### Conflictos cerrados

* Persistencia políglota (libro) frente a PostgreSQL por defecto (arnés). Gana el arnés. El híbrido que el propio libro elogia ya vive en PostgreSQL: tablas y JSONB. Una segunda base pide una `D-n` con la consulta que la justifica, y Outbox si recibe datos de la primera.
* "Los datos tienden a interconectarse" (libro) frente a YAGNI (arnés). Gana YAGNI, con una condición: si el PRD ya nombra la entidad, o un AC filtra o agrupa por ella, nace como referencia. Si no, queda texto, y su paso a entidad es una migración Expand-Contract.
* Esquema en lectura como opción legítima (libro, sin ganador) frente a esquema en escritura por defecto (arnés). Gana el arnés para datos homogéneos, que es donde el propio libro le da valor al esquema. El esquema en lectura queda para datos heterogéneos o externos, validados en la barricada.
* Normalizar o desnormalizar: el libro suspende el juicio hasta la Parte III. El arnés lo cierra así: el modelo de escritura va normalizado; la vista desnormalizada es dato derivado con quien la mantiene ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 5, y `ddia-12-datos-derivados-y-correccion`).
* `ALTER TABLE` en milisegundos (libro) frente a "nunca un cambio de esquema en un solo paso" (Expand-Contract). No chocan. La duración del `ALTER` no es el riesgo; la compatibilidad con la versión desplegada sí. Gana Expand-Contract, y el libro aporta el relleno al leer como forma del paso "Migrar".
* Grafo como modelo más natural para datos muy conectados (libro) frente al costo de operar otra base (arnés). Gana la medición. La tabla de aristas con `WITH RECURSIVE` va primero. La base de grafos entra cuando la consulta central sale larga y lenta en SQL, con la cifra en la `D-n`.
* Severidad. Esta skill no la fija. Los hallazgos con severidad de `datos` salen del registro (`scripts/normas.py`). Lo demás va a `## Observaciones` o a la norma dueña: `rendimiento`, `diseno`, `servicios`, `seguridad` o `construccion`.
