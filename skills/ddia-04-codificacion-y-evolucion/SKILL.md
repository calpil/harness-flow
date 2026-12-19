---
name: ddia-04-codificacion-y-evolucion
description: "Usar en harness-flow al implementar un cambio de esquema de base, de contrato de API o de formato de evento, y al cerrar la feature: compatibilidad hacia atras y hacia adelante mientras conviven la version vieja y la nueva (despliegue gradual, clientes viejos, datos viejos). Designing Data-Intensive Applications (Kleppmann), capitulo 4."
---

# Codificación y evolución (DDIA, cap. 4)

Esta skill decide cómo cambia un formato de datos sin romper a quien lo lee: una columna, el cuerpo de un endpoint, el payload de un evento. La usa el implementer cuando toca un esquema o un contrato, y el cierre antes de integrar. La pregunta de fondo es una sola: mientras convivan la versión vieja y la nueva, ¿cada una lee lo que escribe la otra? Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer, al cambiar un esquema o un contrato; cierre, antes de `gate.py close`.

Disparadores:

- Vas a escribir una migración que agrega, renombra, cambia de tipo o borra una columna o una tabla.
- Vas a cambiar el cuerpo de una petición o de una respuesta: un campo nuevo, uno que se va, uno que cambia de nombre, de tipo o de obligatoriedad.
- Vas a cambiar el payload de un evento que pasa por el outbox, una cola o un topic.
- Vas a leer, modificar y reescribir un documento o un JSON guardado en una columna (`jsonb`).
- Vas a elegir cómo se codifica algo que se guarda o viaja: JSON, Protocol Buffers, Avro o el serializador del lenguaje.
- Vas a exponer en JSON un identificador de 64 bits, un importe o un binario.
- Vas a versionar una API o a retirar una versión vieja.
- Vas a cerrar una feature que tocó cualquiera de lo anterior.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Expand-Contract en la base: los tres pasos y su mecánica | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 6, norma `datos`. Aquí solo va el porqué. |
| Outbox para publicar el evento, Idempotency-Key en el reintento | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Versión o Expand-Contract de un contrato entre servicios, timeouts y circuit breaker | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Deserializar entrada externa con un deserializador inseguro | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Validar el dato externo en la barricada y convertirlo al tipo del dominio | skills `code-complete-*`, norma `construccion` |
| Esquema en escritura frente a esquema en lectura; documento frente a relacional | `ddia-02-modelos-de-datos` |
| Formato columnar y motor de almacenamiento | `ddia-03-almacenamiento-e-indices` |
| Qué significa un timeout y por qué la red no es confiable | `ddia-08-problemas-distribuidos` |
| Volcados y archivos de lotes | `ddia-10-procesamiento-por-lotes` |
| Brokers, logs de eventos, CDC, idempotencia del consumidor | `ddia-11-procesamiento-de-streams` |
| La evolvabilidad como objetivo del sistema | `ddia-01-confiable-escalable-mantenible` |

## Reglas del paso

1. Supón que la versión vieja y la nueva corren a la vez: en el despliegue gradual, en el cliente que no actualizó y en la fila escrita hace años. Juzga cada cambio de formato en esas condiciones (cap. 4).
2. Exige las dos direcciones. Hacia atrás: el código nuevo lee lo que escribió el viejo. Hacia adelante: el código viejo lee lo que escribe el nuevo. En la base y en los eventos hacen falta las dos (cap. 4).
3. Agrega cada campo nuevo como opcional o con valor por defecto. Un campo nuevo obligatorio rompe la lectura de todo lo escrito antes (cap. 4).
4. Retira solo un campo opcional. No reutilices el nombre ni el número de un campo retirado: queda dato viejo que lo trae con otro significado (cap. 4).
5. No cambies el tipo de un campo en el lugar. El lector viejo con un tipo más chico trunca o pierde precisión. Agrega un campo nuevo y migra con Expand-Contract (cap. 4).
6. Renombra en dos pasos. En JSON y en SQL el nombre identifica el campo: renombrar es agregar uno nuevo y retirar el viejo después (cap. 4).
7. Haz que todo lector ignore el campo que no conoce, sin fallar. No actives el rechazo de campos desconocidos donde se leen respuestas, eventos o filas (cap. 4).
8. Conserva lo que no conoces al leer, modificar y reescribir. Actualiza solo las columnas o claves que cambias. No reescribas el documento entero desde un objeto que no tiene todos sus campos (cap. 4).
9. Trata cada fila como escrita por cualquier versión anterior. El dato vive más que el código: la migración no supone que todas las filas ya tienen el formato nuevo (cap. 4).
10. No guardes ni envíes datos con el serializador propio del lenguaje (`pickle`, `java.io.Serializable` y similares). Ata el dato a un lenguaje, descuida las versiones y puede ejecutar código ajeno. Úsalo solo para algo efímero dentro del mismo proceso (cap. 4).
11. En JSON, envía como texto el identificador de 64 bits y el importe decimal exacto. JavaScript lee todo número como doble precisión y pierde exactitud por encima de 2^53 (cap. 4).
12. Escribe el esquema de cada contrato en el mismo diff: la migración SQL, OpenAPI para REST, el `.proto` para gRPC, un esquema versionado para el evento. Lo que el esquema no dice, cada cliente lo adivina (cap. 4).
13. En REST, cuenta con que el servidor se actualiza antes que sus clientes. La petición pide compatibilidad hacia atrás; la respuesta, hacia adelante. Agregar un parámetro opcional o un campo de respuesta es compatible. Quitar, renombrar o volver obligatorio no lo es (cap. 4).
14. Un cambio que rompe el contrato lleva una versión nueva que convive con la vieja (en la URL o en `Accept`), o va por Expand-Contract. La forma de versionar es una `D-n` del SDD (cap. 4).
15. Trata la llamada remota como red, no como función local: se pierde, tarda o vuelve sin respuesta. Pon un timeout explícito y reintenta solo una operación idempotente (cap. 4).
16. Un consumidor que republica un mensaje conserva los campos que no conoce (cap. 4).
17. Si un AC cambia un contrato o un esquema, pide en el spec un AC `[invariante]` que pruebe el lado viejo: el cliente o el código anterior sigue funcionando con el dato nuevo (cap. 4).
18. No hagas el Contract (borrar la columna, retirar la versión) en la misma entrega que el Expand. Contrae cuando ninguna instancia desplegada, ningún cliente vivo y ningún dato guardado usen lo viejo (cap. 4).

## Checklist

### Las dos direcciones (cap. 4)

- [ ] ¿El SDD o el spec dicen qué versiones conviven durante el despliegue: instancias del servidor, el frontend, apps móviles, consumidores de eventos?
- [ ] ¿El código nuevo lee una fila, una petición o un evento escrito por la versión anterior? ¿Hay un test con ese dato viejo?
- [ ] ¿El código de la rama destino lee lo que escribe el código nuevo, sin fallar y sin perder datos?
- [ ] Si hay que volver atrás tras el despliegue, ¿la versión anterior lee lo que la nueva ya escribió?
- [ ] ¿Hay un AC `[invariante]` que prueba el lado viejo con un dato o un payload de la versión anterior?

### Cambios de esquema y de campo (cap. 4)

- [ ] ¿Cada campo o columna nueva es opcional o tiene valor por defecto?
- [ ] ¿Algún campo se volvió obligatorio (`NOT NULL`, `required`, una validación nueva) sin backfill ni periodo de convivencia?
- [ ] ¿Se renombró, se borró o se cambió de tipo un campo en un solo paso? En una columna de la base es el mayor de `datos`; en un contrato de API o de evento, de `servicios`.
- [ ] ¿Se reutiliza un nombre, una columna o un número de campo que antes significaba otra cosa?
- [ ] ¿Un cambio de tipo trunca o redondea en el lector viejo (entero de 64 a 32 bits, decimal a flotante, texto libre a enumerado)?
- [ ] ¿Un enumerado ganó un valor nuevo? ¿El lector viejo lo trata como desconocido sin romperse?
- [ ] ¿La migración corre sobre los datos viejos tal como están, sin suponer que todas las filas tienen el formato nuevo?

### Campos desconocidos y lectura-escritura (cap. 4)

- [ ] ¿Algún lector de respuestas, eventos o filas rechaza campos desconocidos (`DisallowUnknownFields` en Go, `extra="forbid"` en Pydantic, `forbidNonWhitelisted` en NestJS, `FAIL_ON_UNKNOWN_PROPERTIES` activo en Jackson)?
- [ ] ¿Un camino lee un documento o un JSON, lo pasa a un objeto y lo reescribe entero? ¿Qué pasa con los campos que ese objeto no tiene?
- [ ] ¿El `UPDATE` toca solo las columnas que cambia, o reescribe la fila completa desde el modelo?
- [ ] ¿Un `INSERT` sin lista de columnas, o un `SELECT *` mapeado a un tipo estricto, se rompe cuando aparece una columna?
- [ ] ¿Un consumidor que republica o reenvía un mensaje conserva los campos que no conoce?

### Formato y tipos en el cable (cap. 4)

- [ ] ¿Se guarda o se envía algo con el serializador nativo del lenguaje? Si la entrada viene de fuera, es de la norma `seguridad`.
- [ ] ¿Un identificador de 64 bits o un importe decimal viaja como número JSON hacia un cliente JavaScript?
- [ ] ¿Un binario viaja en Base64 sin que el contrato lo declare, o pesa tanto que pedía un enlace al almacenamiento de objetos?
- [ ] ¿Un CSV de entrada o de salida define el escape de comas, comillas y saltos de línea, y lee las columnas por nombre?
- [ ] ¿Cada contrato tocado tiene su esquema escrito y actualizado en el mismo diff (migración, OpenAPI, `.proto`, esquema del evento)?
- [ ] ¿Un formato binario nuevo está en una `D-n` con su descartada y con un volumen que lo justifica?

### Servicios y versiones de API (cap. 4)

- [ ] ¿El cambio de la petición es compatible hacia atrás (solo parámetros nuevos opcionales) y el de la respuesta hacia adelante (solo campos nuevos)?
- [ ] ¿Se quitó, renombró o cambió de tipo un campo de respuesta que un cliente desplegado usa? Es de la norma `servicios`.
- [ ] Si el cambio rompe el contrato, ¿hay una versión nueva que convive con la vieja, o pasos de Expand-Contract en el spec?
- [ ] ¿El frontend y el backend salen en el mismo despliegue? Una pestaña con el bundle viejo llama al backend nuevo, y un bundle nuevo puede caer en una instancia vieja.
- [ ] ¿La llamada remota tiene timeout y trata "sin respuesta" como un resultado posible, distinto de "falló"?
- [ ] ¿El reintento repite una operación no idempotente? Si el spec declara reintentos, es de la norma `datos`.

### Eventos y mensajes (cap. 4)

- [ ] ¿El evento lleva su tipo y su versión, para que el consumidor sepa con qué esquema se escribió?
- [ ] ¿Los consumidores desplegados toleran el campo nuevo, y el consumidor nuevo tolera los eventos viejos que siguen en la cola o en el log?
- [ ] ¿Se pueden desplegar el productor y el consumidor en cualquier orden?

### Antes de cerrar (cap. 4)

- [ ] ¿La migración corrió sobre una base con datos de la versión anterior? ¿La suite de la rama destino sigue en verde contra ese esquema?
- [ ] ¿El Contract (borrar la columna vieja, retirar la versión vieja) queda para una entrega posterior?
- [ ] ¿Quedó escrito qué falta para contraer (qué clientes, qué datos, desde cuándo) en `## Riesgos` o en una candidata `F-n`?
- [ ] ¿El backfill corre cuando ya ninguna instancia vieja escribe solo el formato viejo, o se repite después?

## Capítulo 4 — Codificación y evolución

### Por qué conviven dos versiones

Casi todo cambio de una feature cambia también el dato que guarda: un campo nuevo, un tipo de registro nuevo, otra forma de mostrar lo mismo. Una base relacional tiene un solo esquema vigente, que se cambia con `ALTER`. Una base sin esquema fijo guarda mezclados registros de varias épocas.

El código no cambia en un instante. En el servidor conviene el *rolling upgrade* (despliegue gradual): la versión nueva entra en pocos nodos, se observa y avanza. Así se despliega sin cortar el servicio y con más frecuencia. En el cliente manda el usuario, que puede tardar en instalar la actualización. Por eso conviven código viejo y nuevo, y datos viejos y nuevos.

El capítulo nombra las dos propiedades que lo hacen posible:

* *Backward compatibility* (hacia atrás): el código nuevo lee lo que escribió el viejo. Suele ser fácil: quien escribe lo nuevo conoce el formato anterior.
* *Forward compatibility* (hacia adelante): el código viejo lee lo que escribe el nuevo. Es la difícil: el viejo tiene que ignorar lo que el nuevo agregó.

El resumen del capítulo suma un motivo: el despliegue gradual deja detectar una versión mala y volver atrás antes de que afecte a muchos usuarios. Una inferencia del arnés, no del libro: volver atrás solo funciona si la versión anterior lee lo que la nueva ya escribió. El *rollback* también pide compatibilidad hacia adelante.

| Idea del capítulo | En el arnés |
| --- | --- |
| Despliegue gradual | Varias instancias del servicio con versiones distintas durante minutos. Cada cambio de formato se piensa con las dos vivas. |
| Cliente que no actualiza | La app móvil vieja, la pestaña del SPA abierta con el bundle anterior, el sistema de otra organización. |
| Dos direcciones | El spec lleva un AC `[invariante]` por el lado viejo cuando un AC cambia un contrato o un esquema. |

### Codificar: de la memoria a los bytes

En memoria el dato vive en objetos, listas y tablas hash, con punteros. Para escribirlo en un archivo o mandarlo por la red se convierte en una secuencia de bytes que se sostiene sola. La ida se llama *encoding* (codificar; también serializar o *marshalling*). La vuelta, *decoding* (decodificar, parsear, deserializar).

El libro evita la palabra "serializar" porque en transacciones significa otra cosa (capítulo 7, skill `ddia-07-transacciones`). Esta skill hace lo mismo: dice "codificar".

### Formatos propios del lenguaje

Muchos lenguajes traen su serializador: `java.io.Serializable` en Java, `Marshal` en Ruby, `pickle` en Python, y librerías como Kryo. Guardan y recuperan objetos con muy poco código. El capítulo les encuentra cuatro problemas:

* Atan el dato al lenguaje. Leerlo desde otro es muy difícil, y eso cierra la integración con sistemas ajenos.
* Para reconstruir el objeto, el decodificador instancia clases arbitrarias. Si un atacante controla los bytes, puede llegar a ejecutar código remoto.
* El versionado queda en segundo plano. La compatibilidad en las dos direcciones no es su objetivo.
* La eficiencia también. El serializador nativo de Java es conocido por lento y por inflar el tamaño.

La conclusión del libro: sirven solo para fines muy pasajeros.

En el arnés, `pickle`, `BinaryFormatter` de .NET, `encoding/gob` de Go o `ObjectOutputStream` de Java no van a una columna, a una cola ni a una respuesta. Si leen entrada externa, es deserialización insegura y bloquea por la norma `seguridad`. Si solo guardan algo propio en la base o en una cola, va a `## Observaciones` como menor. Un caché compartido entre instancias tampoco es pasajero: durante el despliegue gradual lo leen dos versiones (inferencia del arnés).

### JSON, XML y CSV

Son los formatos que casi todos los lenguajes leen. JSON debe su éxito al navegador y a ser más simple que XML. CSV es independiente del lenguaje, pero más pobre. Los tres son texto y se leen a ojo. Sus problemas son sutiles:

* **Números.** XML y CSV no distinguen un número de una cadena de dígitos sin un esquema externo. JSON distingue texto de número, pero no entero de flotante, y no fija precisión. Un entero mayor que 2^53 no cabe exacto en un doble IEEE 754, y un lenguaje como JavaScript lo lee mal. El libro da el caso de Twitter: sus identificadores de tweet son de 64 bits, y su API los devolvía dos veces, como número y como texto decimal.
* **Binarios.** JSON y XML no tienen cadenas de bytes. Se codifican en Base64, el esquema dice cómo leerlas y el tamaño crece un 33 %.
* **Esquema opcional.** XML Schema y JSON Schema existen, pero son complejos y muchas herramientas de JSON no los usan. Sin esquema, cada aplicación fija a mano cómo leer números y binarios.
* **CSV.** No tiene esquema: la aplicación decide qué significa cada fila y columna, y una columna nueva se maneja a mano. El escape de comas y saltos de línea está especificado, pero no todos los parsers lo respetan.

Aun así, el capítulo los da por buenos para intercambiar datos entre organizaciones: ponerse de acuerdo cuesta más que cualquier ineficiencia.

Dentro de una organización hay menos presión por el mínimo común. Las variantes binarias de JSON (MessagePack y otras) ahorran poco porque siguen guardando los nombres de campo: el registro de ejemplo del libro pasa de 81 bytes en JSON a 66 en MessagePack. El libro duda de que eso compense perder la lectura a ojo.

| Idea del capítulo | En el arnés |
| --- | --- |
| Entero mayor que 2^53 | Un `bigint` de PostgreSQL o un identificador de 64 bits sale como texto hacia Angular. El tipo del dinero lo fija `code-complete-datos-y-control`; aquí solo cuenta cómo cruza el JSON. |
| Binario en Base64 | El contrato lo declara (en OpenAPI 3.0, `format: byte`). Si es grande, mejor un enlace al almacenamiento de objetos (criterio del arnés). |
| Esquema opcional | El contrato REST tiene OpenAPI. El evento tiene su esquema versionado. |
| CSV | Columnas por nombre, escape definido y un test con una coma y un salto de línea dentro de un valor. |

### Thrift y Protocol Buffers

Thrift nació en Facebook y Protocol Buffers en Google; ambos se abrieron en 2007-08. Los dos exigen un esquema escrito en un lenguaje de definición, del que una herramienta genera clases para cada lenguaje.

La diferencia clave con JSON: el dato codificado no lleva nombres de campo. Lleva *field tags*, los números que el esquema asigna a cada campo, junto con el tipo. El mismo registro ocupa 59 bytes en BinaryProtocol de Thrift, 34 en su CompactProtocol y 33 en Protocol Buffers. Marcar un campo `required` u `optional` no cambia los bytes: `required` solo agrega un chequeo en tiempo de ejecución.

Las reglas de evolución salen de los tags:

* El nombre de un campo se puede cambiar. El tag no: invalidaría todo lo ya codificado.
* Un campo nuevo lleva un tag nuevo. El código viejo salta el tag que no conoce, porque el tipo le dice cuántos bytes saltar. Eso da compatibilidad hacia adelante.
* El código nuevo lee lo viejo mientras cada tag conserve su significado. Pero un campo agregado después del primer despliegue no puede ser `required`: el dato viejo no lo trae. Tiene que ser opcional o tener un valor por defecto.
* Quitar un campo es el caso inverso. Solo se quita uno opcional, y su tag no se reutiliza nunca: queda dato escrito que lo trae.
* Cambiar el tipo puede servir, pero arriesga precisión. De 32 a 64 bits, el código nuevo lee bien lo viejo; el viejo trunca lo nuevo si no cabe en 32 bits.
* En Protocol Buffers, un campo `repeated` se codifica repitiendo el tag. Por eso un campo opcional de un valor puede pasar a `repeated`: el código nuevo ve una lista de cero o un elemento y el viejo ve solo el último. La lista de Thrift no permite ese paso, pero admite listas anidadas.

En el arnés, gRPC entre servicios usa un `.proto`. La guía actual de Protocol Buffers pide declarar `reserved` el número y el nombre de cada campo borrado, para que nadie los reutilice; eso viene de su documentación, no del libro. En JSON y en SQL no hay tags: el nombre hace de tag. Por eso allí renombrar rompe, y va en dos pasos.

### Avro: esquema del escritor y esquema del lector

Avro nació en 2009 dentro de Hadoop, porque Thrift no encajaba con sus usos. Su esquema no tiene números de campo, y su codificación es la más compacta del capítulo: 32 bytes. Los bytes no dicen qué campo ni qué tipo viene. Para leerlos hace falta el esquema exacto con que se escribieron.

La idea central: el *writer's schema* (el que usó quien escribió) y el *reader's schema* (el que espera quien lee) no tienen que ser iguales, solo compatibles. La librería los pone lado a lado y traduce. Los campos se emparejan por nombre, en cualquier orden. Un campo que solo tiene el escritor se ignora. Uno que solo espera el lector recibe el valor por defecto del esquema del lector.

| Cambio en Avro | Hacia atrás | Hacia adelante |
| --- | --- | --- |
| Agregar o quitar un campo con valor por defecto | Sí | Sí |
| Agregar un campo sin valor por defecto | No | Sí |
| Quitar un campo sin valor por defecto | Sí | No |
| Renombrar con alias en el esquema del lector | Sí | No |
| Agregar una rama a una unión | Sí | No |

En Avro, `null` no vale para cualquier campo: hay que declarar una unión que lo incluya, y solo entonces puede ser el valor por defecto. Es más largo de escribir, pero deja explícito qué puede faltar. Cambiar el tipo se puede si Avro sabe convertirlo.

¿Cómo sabe el lector con qué esquema se escribió el dato? Depende del uso. Un archivo grande con millones de registros lo lleva una vez al principio. En una base, cada registro se escribe en otro momento: la solución simple es anteponer un número de versión a cada registro y guardar la lista de esquemas en la base. El libro cita a Espresso, de LinkedIn, que funciona así. En una conexión de red, las dos partes negocian la versión al abrirla. Un registro de versiones de esquema sirve además como documentación y para comprobar la compatibilidad. La versión puede ser un entero creciente o un hash del esquema.

Sin tags, Avro se lleva bien con esquemas generados: un volcado de una base relacional genera un esquema por tabla, y si la tabla cambia, se genera otro. Con Thrift o Protocol Buffers alguien tendría que asignar tags a mano sin repetir los viejos. La generación de código le sirve a un lenguaje con tipos estáticos (Java, C++, C#), no tanto a uno dinámico (JavaScript, Ruby, Python). En Avro es opcional: un archivo que trae el esquema del escritor se describe solo.

El arnés no usa Avro por defecto. Lo que se transfiere es la idea: cada dato dice con qué versión de esquema se escribió, y el lector resuelve la diferencia. Un evento del outbox lleva tipo y versión. Un JSON en una columna `jsonb` puede llevar su versión.

### Lo que aporta un esquema

Los lenguajes de esquema de Protocol Buffers, Thrift y Avro son mucho más simples que XML Schema o JSON Schema. Estos dos validan detalles como una expresión regular o un rango de 0 a 100. Esa simpleza les dio soporte en muchos lenguajes. La idea no es nueva: ASN.1 se estandarizó en 1984 y su codificación DER todavía codifica los certificados X.509, pero es compleja y está mal documentada. Los protocolos de red de las bases de datos también son binarios propios, que el driver (ODBC, JDBC) decodifica.

El capítulo enumera las ventajas de un esquema:

* Ocupa menos, porque el dato no repite los nombres de campo.
* Es documentación que no se desactualiza: sin el esquema el dato no se decodifica.
* Un registro de esquemas deja comprobar la compatibilidad antes de desplegar.
* Con tipos estáticos, el código generado se comprueba al compilar.

Su conclusión: un esquema que evoluciona da la misma flexibilidad que una base sin esquema, con mejores garantías y herramientas.

En el arnés, con REST y JSON, la segunda ventaja solo vale si el OpenAPI sale del código o un test lo compara con el código (inferencia del arnés). Un OpenAPI escrito a mano y nunca probado es documentación que diverge.

### Flujo por la base de datos

La compatibilidad es una relación entre el proceso que codifica y el que decodifica. El capítulo recorre tres caminos: la base, los servicios y los mensajes.

En la base, quien escribe codifica y quien lee decodifica. Si un solo proceso usa la base, escribir es mandarle un mensaje a su yo futuro: hace falta compatibilidad hacia atrás. Lo normal es que varios procesos la usen a la vez, o varias instancias del mismo servicio. Durante un despliegue gradual, una instancia nueva escribe y una vieja lee. Por eso la base también suele pedir compatibilidad hacia adelante.

Hay una trampa más. El código nuevo escribe un campo nuevo. El código viejo lee ese registro, lo actualiza y lo reescribe. Lo deseable es que el campo nuevo sobreviva, aunque el viejo no lo entienda. Los formatos lo permiten, pero la aplicación lo puede perder: si decodifica a un objeto del modelo y vuelve a codificar ese objeto, el campo desconocido se cae. El libro dice que no es difícil de resolver, solo hay que tenerlo presente.

| Dónde se pierde el campo | Qué hacer (criterio del arnés) |
| --- | --- |
| Documento `jsonb` leído a un tipo y reescrito entero | Actualizar solo la clave que cambia (`jsonb_set` o la concatenación de `jsonb`). Si no, guardar lo desconocido en el objeto: `[JsonExtensionData]` en .NET, `@JsonAnySetter` con `@JsonAnyGetter` en Jackson, `extra="allow"` en Pydantic. |
| `UPDATE` que reescribe todas las columnas desde el modelo | `UPDATE ... SET` solo con las columnas que el caso de uso cambia. |
| DTO con lista blanca que descarta lo que no conoce | La lista blanca sirve en la petición entrante. No en el lector de un dato guardado que después se reescribe. |

**El dato vive más que el código.** En una misma base conviven valores escritos hace cinco milisegundos y hace cinco años. Una versión nueva reemplaza a la vieja en minutos; la fila de hace cinco años sigue en su codificación original hasta que alguien la reescriba. Migrar todo el dato es caro en un volumen grande, y las bases lo evitan cuando pueden. La mayoría de las relacionales agregan una columna con `null` por defecto sin reescribir la tabla, y rellenan el `null` al leer la fila vieja; el libro señala que MySQL a menudo reescribe igual. En PostgreSQL, según su documentación actual, agregar una columna sin valor por defecto o con uno no volátil tampoco reescribe la tabla; cambiar el tipo de una columna normalmente sí.

Así la base parece escrita con un solo esquema, aunque guarde registros de muchas versiones.

Esto es el porqué de Expand-Contract. La mecánica es de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md); aquí solo qué dirección protege cada paso:

| Paso | Qué protege | Qué rompe si se salta |
| --- | --- | --- |
| Expand: columna nueva, nullable o con valor por defecto | Hacia adelante: la instancia vieja sigue escribiendo sin conocer la columna. | Una columna nueva `NOT NULL` sin valor por defecto hace fallar los `INSERT` de la instancia vieja. |
| Migrate: backfill de las filas viejas | Hacia atrás: el código nuevo encuentra el dato en la columna nueva. | Hasta que termine, el código nuevo tiene que tolerar el `null`. Si corre con instancias viejas aún escribiendo, deja filas nuevas sin migrar. |
| Contract: borrar lo viejo, volver obligatorio lo nuevo | Nada: cierra la convivencia. | Si queda una instancia, un cliente o un rollback que lee lo viejo, falla. |

**Archivo.** Un volcado para respaldo o para el data warehouse suele escribirse con el esquema más reciente, aunque la base mezcle versiones. Como se escribe una vez y no cambia, le sirve un formato de archivo como el contenedor de Avro, o uno columnar como Parquet (capítulo 3, skill `ddia-03-almacenamiento-e-indices`). El uso del archivo sigue en el capítulo 10 (skill `ddia-10-procesamiento-por-lotes`).

### Flujo por servicios: REST y RPC

Un servidor expone una API por la red, y los clientes le hacen peticiones: eso es un servicio. Un servidor puede ser a su vez cliente de otro, y así una aplicación grande se parte en servicios (SOA, hoy microservicios). Un servicio se parece a una base, pero solo admite las entradas y salidas que su lógica de negocio decide: eso lo encapsula. El objetivo de partir en servicios es desplegarlos y cambiarlos por separado, cada uno con su equipo. Entonces conviven servidores y clientes de versiones distintas, y la codificación tiene que ser compatible entre versiones de la API.

El libro distingue tres usos del servicio web sobre HTTP: la app del usuario que llama por internet, un servicio que llama a otro de la misma organización, y un servicio que llama a otra organización (cobros con tarjeta, OAuth). Compara REST, una filosofía sobre los principios de HTTP, con SOAP, un protocolo XML lleno de estándares que depende de herramientas y genera problemas de interoperabilidad. Una API REST se describe con OpenAPI (Swagger).

**La falla del RPC.** EJB, RMI, DCOM y CORBA quisieron que una llamada remota se viera igual que una función local: la *location transparency* (transparencia de ubicación). El libro la llama una idea fallada de raíz, porque la red es otra cosa:

| Función local | Petición por red | En el arnés |
| --- | --- | --- |
| Falla o funciona según sus parámetros | Se pierde la petición o la respuesta; el otro lado está lento o caído | Timeout explícito y cortacircuito: norma `servicios`. |
| Devuelve, lanza o no vuelve | Puede volver sin resultado por timeout, y no sabes si se ejecutó | "Sin respuesta" es un resultado del adaptador, distinto de "falló". Fondo en `ddia-08-problemas-distribuidos`. |
| Llamarla dos veces es explícito | Reintentar puede ejecutar dos veces si solo se perdió la respuesta | Idempotency-Key cuando el spec declara reintentos: norma `datos`. |
| Tarda siempre parecido | De menos de un milisegundo a varios segundos | El AC de latencia mide con la red de verdad. |
| Recibe punteros | Todo se codifica en bytes; un objeto grande es un problema | El contrato pasa datos, no grafos de objetos. |
| Un solo lenguaje | Cada lado traduce tipos; JavaScript y el 2^53 | Identificadores de 64 bits como texto. |

Los marcos de RPC actuales (gRPC sobre Protocol Buffers, Thrift, Avro RPC, Finagle, Rest.li) ya no esconden la red: usan futuros o promesas, y gRPC admite streams. Un RPC binario propio rinde más que JSON sobre REST. REST gana en otras cosas: se prueba con un navegador o con `curl`, todo lenguaje lo habla y hay un ecosistema enorme de herramientas. Por eso domina en las APIs públicas, y el RPC queda entre servicios de una misma organización.

**Evolución del contrato.** El libro hace una simplificación razonable: primero se actualizan todos los servidores y después los clientes. Entonces la petición necesita compatibilidad hacia atrás y la respuesta, hacia adelante. La compatibilidad la hereda del formato. En REST con JSON, agregar un parámetro opcional a la petición o un campo a la respuesta suele ser compatible.

Si el cliente es de otra organización, el proveedor no lo controla ni lo obliga a actualizar. La compatibilidad dura mucho, quizá para siempre. Ante un cambio que rompe, el proveedor termina manteniendo varias versiones de la API a la vez. No hay acuerdo sobre cómo elige el cliente la versión: un número en la URL, la cabecera `Accept`, o una versión guardada en el servidor por clave de API y cambiable desde una consola aparte.

En el arnés, la forma de versionar es una `D-n` del SDD con su descartada. Un cambio que rompe sin versión ni Expand-Contract es bloqueante por la norma `servicios`. La simplificación "servidor primero" falla en dos casos, y entonces se exigen las dos direcciones en petición y respuesta: cuando el frontend y el backend salen juntos (un bundle nuevo puede llegar a una instancia vieja) y cuando hay rollback del servidor.

### Flujo por mensajes

La mensajería asíncrona queda entre el RPC y la base. Como el RPC, entrega con poca latencia. Como la base, el mensaje pasa por un intermediario, el *message broker*, que lo guarda por un tiempo. Frente al RPC directo, el broker tiene cinco ventajas:

* Sirve de buffer si el receptor está caído o saturado.
* Reentrega el mensaje a un proceso que se cayó.
* Libera al emisor de conocer la dirección del receptor.
* Entrega un mensaje a varios receptores.
* Desacopla a quien publica de quien consume.

La comunicación suele ser de una vía: el emisor no espera respuesta. Una respuesta, si hace falta, va por otra cola.

El broker no impone modelo de datos: el mensaje son bytes con metadatos. Si el formato es compatible en las dos direcciones, productores y consumidores se despliegan por separado y en cualquier orden. Un consumidor que republica a otro topic tiene que conservar los campos que no conoce, igual que en la base.

El modelo de actores lleva la mensajería dentro de un proceso, y los marcos de actores distribuidos la llevan entre nodos. Ahí la transparencia de ubicación funciona mejor que en el RPC, porque el modelo ya supone que un mensaje se puede perder. Pero el despliegue gradual sigue pidiendo compatibilidad. El libro da tres casos: Akka usa por defecto la serialización de Java, sin compatibilidad, y se puede cambiar por Protocol Buffers; Orleans exige levantar un clúster nuevo para cada versión; en Erlang OTP cambiar el esquema de un registro es difícil.

En el arnés, el evento sale por el outbox y la elección del broker es de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md). Un evento que queda en un log con retención también vive más que el código: un consumidor nuevo puede releer eventos escritos con la versión anterior (inferencia del arnés; el log es tema de `ddia-11-procesamiento-de-streams`).

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Implementer | Campo nuevo opcional o con valor por defecto. Nada se renombra, se borra ni cambia de tipo en un paso. Lector tolerante a lo desconocido, escritor que conserva lo que no conoce. Esquema del contrato en el mismo diff. Identificador de 64 bits como texto en JSON. Un test lee un dato de la versión anterior. |
| Cierre | La suite de la rama destino corre contra el esquema nuevo. El Contract queda para otra entrega, con su condición escrita. El backfill corre cuando ya no escribe ninguna instancia vieja. |
| Revisor, con la fila `datos` en `si` | Lee la checklist. Una migración de base que borra, renombra, cambia de tipo o vuelve obligatoria una columna en un solo paso es mayor de `datos`. Un contrato roto sin versión es de `servicios`; un deserializador inseguro sobre entrada externa, de `seguridad`. Lo demás va a `## Observaciones` como menor. |

### Conflictos cerrados

* Formato binario con esquema (Protocol Buffers, Avro) frente al REST con JSON por defecto del SDD. Gana el arnés: JSON con esquema escrito. Un formato binario entra con una `D-n` y un volumen que lo justifique; el propio libro dice que en un dataset chico la ganancia es despreciable.
* "Primero el servidor, después el cliente" del libro frente a un frontend que sale con el backend o a un rollback del servidor. Gana la regla más estricta: en esos casos petición y respuesta piden las dos direcciones.
* Renombrar sin costo con tags (Protocol Buffers, Thrift) frente a JSON y SQL, donde el nombre es el tag. En el arnés el formato por defecto es JSON y SQL: renombrar es Expand-Contract.
* El chequeo `required` que el libro aprecia para cazar errores frente a la evolución. La obligatoriedad de un dato de entrada se valida en la barricada de la petición. En el esquema de almacenamiento o del evento, lo nuevo nace opcional y se vuelve obligatorio en el Contract, después del backfill.
* Rechazar campos desconocidos en la barricada frente a tolerarlos para la compatibilidad hacia adelante. La petición entrante puede descartarlos con lista blanca; descartar basta contra la asignación masiva. Todo lector de respuestas, eventos o filas los ignora sin fallar, y los conserva si reescribe.
* "El código escribe en ambas columnas" frente al despliegue gradual del capítulo: las instancias viejas siguen escribiendo solo la columna vieja. Cerrado en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (sección 6) con DDIA: el backfill corre cuando ninguna instancia vieja queda, o se repite, y el Contract espera a que nada lea lo viejo. Manda la referencia en la mecánica.
