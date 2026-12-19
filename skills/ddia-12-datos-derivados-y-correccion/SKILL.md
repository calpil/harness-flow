---
name: ddia-12-datos-derivados-y-correccion
description: "Usar en harness-flow al redactar el SDD (rol producto) cuando un dato se copia a otro sistema (cache, indice de busqueda, modelo de lectura, vista) o una restriccion cruza servicios, y al cerrar una feature: correccion de punta a punta, integridad que se verifica, auditoria y datos personales minimos. Designing Data-Intensive Applications (Kleppmann), capitulo 12."
---

# Datos derivados y corrección (DDIA, cap. 12)

Esta skill decide cómo se diseña un dato que vive copiado en varios sistemas y cómo se comprueba que sigue correcto. La usa el rol producto al escribir el SDD (sistema de registro, copias derivadas, retraso tolerado, restricciones) y la usa el cierre para saber qué integridad puede medir antes de integrar. También cubre el dato personal: cuánto se junta, para qué y cuándo se borra. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD, `## Datos e integraciones` y `## Decisiones`) y cierre (antes de `gate.py verify` y `gate.py close`).

Disparadores:

- El SDD copia un dato a otro lugar: caché, índice de búsqueda, réplica de lectura, vista materializada, modelo de lectura (CQRS), almacén analítico o notificación.
- El SDD propone escribir la misma petición en dos sistemas, una transacción distribuida (2PC, XA) o dos pipelines paralelos de lote y stream.
- Una restricción (unicidad, stock, saldo, cupo, reserva) tiene que cumplirse entre servicios o particiones.
- Un efecto externo (correo, notificación, cobro) depende de dos hechos que viven en sistemas distintos.
- Una mutación mueve dinero o stock y el usuario puede reenviarla.
- Cambia la forma de un dato derivado: un índice, una caché o una vista nueva sobre datos existentes.
- La feature junta, cruza, retiene o decide con datos personales.
- Vas a cerrar una feature con datos derivados o con un invariante de dinero: qué comprueba el cierre.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`):

```bash
"$PY" "$H/normas.py" --ref ddia-12-datos-derivados-y-correccion --seccion checklist --feature <id>
```

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Outbox, `Idempotency-Key` (tabla y middleware), OCC con `version`, CQRS, Expand-Contract, "sin Kafka salvo volumen real" | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos`. Aquí va el porqué de punta a punta. |
| CDC, *event sourcing*, joins de streams, exactamente una vez dentro del procesador | skill `ddia-11-procesamiento-de-streams` |
| Salidas de un lote y su reproceso | skill `ddia-10-procesamiento-por-lotes` |
| Orden total, consenso, linealizabilidad | skill `ddia-09-consistencia-y-consenso` |
| Red no confiable, *fencing*, relojes | skill `ddia-08-problemas-distribuidos` |
| Aislamiento, *write skew*, transacción local | skill `ddia-07-transacciones` |
| Índices secundarios entre particiones | skill `ddia-06-particionado` |
| Retraso de réplica, leer lo propio, clientes sin conexión | skill `ddia-05-replicacion` |
| Codificación y evolución de esquemas | skill `ddia-04-codificacion-y-evolucion` |
| Fronteras de servicio, base por servicio, síncrono o asíncrono | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Control de acceso, cifrado, PII fuera de los logs | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Respaldo determinista y humano en el circuito de un modelo de IA | [`ai-engineering-chip-huyen.md`](../../references/ai-engineering-chip-huyen.md), norma `ia` |
| La checklist transversal del revisor | skill `ddia-revision` |

## Reglas del paso

1. Nombra en el SDD el sistema de registro de cada dato. Toda copia (caché, índice, vista, modelo de lectura) dice de qué fuente sale y por qué camino. (cap. 12)
2. Alimenta las copias desde un solo orden de escritura: la base de registro y su log (outbox o CDC). La petición del usuario no escribe en la base y en la copia a la vez. (cap. 12)
3. Haz determinista e idempotente la función que deriva la copia: el mismo evento aplicado dos veces deja el mismo estado. (cap. 12)
4. Entre tecnologías distintas, elige un log con consumidores idempotentes y no una transacción distribuida. Una `D-n` que elige 2PC o XA descarta el log con su motivo. (cap. 12)
5. Usa una sola tecnología si cubre todos los accesos. Compón sistemas solo cuando ninguna basta: construir para una escala que no tienes es optimización prematura. (cap. 12)
6. Declara por cada copia el retraso que tolera la lectura (oportunidad) y el invariante que nunca se rompe (integridad). Si el usuario debe leer su propia escritura, el AC lo dice. (cap. 12)
7. Si un efecto externo depende de dos hechos en sistemas distintos, una `D-n` dice cómo se conserva el orden: misma partición por clave, mismo outbox, o el evento cita el id del hecho previo. (cap. 12)
8. Cambia la forma de una copia rederivándola desde la fuente, con la vista vieja viva al lado y vuelta atrás en cada etapa. No hagas un corte brusco. (cap. 12)
9. No diseñes dos pipelines con la misma lógica, uno de lote y otro de stream. Para reprocesar historia, pasa la fuente por el mismo código que procesa lo nuevo. (cap. 12)
10. Genera el id de la operación en el cliente, una vez por intención del usuario. Llévalo hasta la base y guárdalo con restricción única en la misma transacción que el efecto. (cap. 12)
11. No cuentes con TCP, con la transacción ni con el "exactamente una vez" del broker para evitar un doble cobro: ninguno ve el reenvío del usuario. (cap. 12)
12. Impón la unicidad con un índice único de la base, no con "consulto y después inserto" en el código. (cap. 12)
13. Para cada restricción, decide en una `D-n` si se valida antes de escribir o después con compensación. Escribe el costo de la disculpa. Valida siempre antes de lo que no tiene vuelta atrás. (cap. 12)
14. Si una operación cruza servicios, registra primero un solo mensaje con la intención y deriva de él cada efecto con el mismo id. Cada consumidor deduplica por ese id. (cap. 12)
15. Verifica la integridad, no la supongas: toda copia derivada y todo invariante de dinero o stock tiene un comando que lo reconcilia con su fuente. (cap. 12)
16. Deja la entrada del usuario como un hecho inmutable con su id, y deriva el estado de forma reproducible. Así se audita y se depura. (cap. 12)
17. Junta solo el dato personal que la feature usa, con su fin escrito en el PRD. Escribe cuándo se borra, también en las copias derivadas. (cap. 12)
18. Si la feature decide sobre personas, el PRD dice qué datos usa, qué rasgos protegidos o sustitutos quedan fuera, cómo se explica la decisión y cómo se corrige o se apela. (cap. 12)

## Checklist

Producto la pasa sobre el SDD. El cierre la pasa sobre el spec y el diff antes de `gate.py verify`. El revisor la lee cuando la fila `datos` es `si`. La severidad sale del registro de normas, no de esta lista.

### Sistema de registro y flujo (cap. 12)

- [ ] ¿El SDD nombra el sistema de registro de cada dato que la feature copia?
- [ ] ¿Cada copia dice de qué fuente sale y por qué camino (outbox, CDC, lote)?
- [ ] ¿Algún código escribe la misma petición en la base y en otro sistema? (norma `datos`, doble escritura)
- [ ] ¿Un solo componente decide el orden de las escrituras que alimentan las copias?
- [ ] ¿Aplicar dos veces el mismo evento deja la copia igual?
- [ ] ¿El consumidor retoma desde su posición tras caer, sin perder ni saltar mensajes?

### Orden y causalidad (cap. 12)

- [ ] ¿Los cambios de un mismo agregado llegan al consumidor en orden, o el consumidor descarta una versión menor a la que ya aplicó?
- [ ] ¿Hay un efecto externo que depende de dos hechos en sistemas distintos? ¿El SDD dice qué pasa si llegan al revés?
- [ ] ¿Se usa resolución automática de conflictos solo para estado, y no para efectos que no se deshacen?
- [ ] ¿Un join con un dato que cambia (tipo de cambio, precio, tarifa) guarda el valor vigente al momento del hecho?

### Componer, reprocesar y evolucionar (cap. 12)

- [ ] ¿La base que ya existe (índice de texto, vista materializada) cubría el acceso antes de sumar otro sistema?
- [ ] ¿Cada sistema nuevo tiene una `D-n` con su `Descartada:`?
- [ ] ¿Alguien propuso XA o 2PC entre tecnologías distintas, o dos pipelines con la misma lógica?
- [ ] ¿El cambio de forma de una copia se hace rederivando desde la fuente, con la copia vieja viva hasta el corte?
- [ ] ¿Cada etapa de esa migración tiene vuelta atrás escrita?
- [ ] ¿La caché sabe qué campos usa la pantalla, y se reconstruye si la pantalla cambia?

### Retraso tolerado e integridad (cap. 12)

- [ ] ¿El SDD o el AC dice cuánto retraso tolera cada lectura de una copia?
- [ ] ¿Algún flujo exige que el usuario vea su propia escritura? ¿La lectura sale de la fuente o de la copia?
- [ ] ¿Está escrito qué es integridad para la feature: sumas que cuadran, nada cobrado sin abonar, nada perdido?

### Punta a punta e idempotencia (cap. 12)

- [ ] ¿El id de la operación nace en el cliente, una vez por intención, y no en el servidor al recibir?
- [ ] ¿El reenvío manual del usuario tras un error trae el mismo id?
- [ ] ¿El id se guarda con restricción única en la misma transacción que el efecto?
- [ ] ¿La clave vive lo suficiente para cubrir el plazo en que el cliente puede reintentar? (criterio del arnés)
- [ ] ¿La unicidad la impone un índice único, y el código traduce la violación a una respuesta de negocio?
- [ ] ¿Un cambio de saldo o stock relativo (`saldo = saldo - x`) está protegido por el id de la operación?

### Restricciones y compensación (cap. 12)

- [ ] Para cada restricción, ¿una `D-n` dice si se valida antes de escribir o después?
- [ ] Si se valida después, ¿existe el flujo de compensación (disculpa, reembolso, reasignación) y su costo?
- [ ] ¿Lo irreversible (pago saliente, folio emitido, correo) espera a la validación?
- [ ] ¿Una operación entre servicios se registra primero como un solo mensaje, con efectos derivados que llevan su id?
- [ ] ¿La coordinación síncrona queda solo donde hace falta?

### Verificar y auditar en el cierre (cap. 12)

- [ ] ¿Hay un AC `[invariante]` con comando que reconcilia la copia con su fuente (conteo, suma o diferencia por clave)?
- [ ] ¿El invariante de dinero o stock tiene un test que también corre con un reintento duplicado?
- [ ] ¿Un test reconstruye la copia desde la fuente y la compara con la mantenida en caliente?
- [ ] ¿La entrada del usuario queda como hecho inmutable con su id, o al menos con quién, qué y cuándo?
- [ ] Si el SDD declara un respaldo, ¿dice cada cuánto se prueba restaurarlo?

### Datos personales y decisiones sobre personas (cap. 12)

- [ ] ¿La feature guarda solo el dato personal que un AC usa, con su fin escrito en el PRD?
- [ ] ¿El endpoint devuelve solo lo que la pantalla muestra?
- [ ] ¿Está escrito cuándo se borra el dato, y se borra también en la caché, el índice, la analítica y el log?
- [ ] ¿Una regla o un modelo que decide sobre personas usa un rasgo protegido o un sustituto (código postal, IP)?
- [ ] ¿La persona puede pedir explicación y corregir un dato erróneo?

## Capítulo 12 — El futuro de los sistemas de datos

El último capítulo cambia de tono. El autor avisa que habla en primera persona y que propone, no describe. Por eso esta sección separa lo que el libro afirma como opinión del autor de lo que el arnés adopta. El capítulo tiene cuatro partes: integrar datos, desagregar la base, apuntar a la corrección y hacer lo correcto.

### Combinar herramientas derivando datos

Ninguna herramienta sirve para todos los accesos. Hasta una base "de propósito general" está pensada para un patrón de uso. Una aplicación real combina varias: la base transaccional, un índice de búsqueda, una caché, un almacén analítico, un modelo de recomendación, las notificaciones. El libro anota que PostgreSQL trae índice de texto completo y que puede alcanzar en aplicaciones simples. La búsqueda sofisticada pide una herramienta especializada, y esa herramienta no sirve como registro durable. El autor desconfía de frases como "el 99 % de la gente solo necesita X": dicen más de quien las dice que de la tecnología. La necesidad de integrar aparece al mirar los flujos de toda la organización.

**Razonar sobre el flujo.** Con varias copias del mismo dato hay que contestar tres preguntas. Dónde se escribe primero. Qué representación sale de cuál. Cómo llega cada dato al lugar y a la forma correctos. El arreglo que propone el libro: escribir primero en la base de registro (*system of record*), capturar sus cambios (*change data capture*, CDC) y aplicarlos a la copia en el mismo orden. Si CDC es el único camino que actualiza el índice, el índice se deriva entero de la fuente y es consistente con ella, salvo defectos. Si la aplicación escribe en la base y en el índice, vuelve la carrera del capítulo 11: dos clientes concurrentes, dos sistemas que aplican en distinto orden, inconsistencia permanente. Ninguno de los dos manda en el orden. Lo que importa no es CDC contra *event sourcing*. Importa decidir un orden total. Una copia alimentada por un log se puede actualizar de forma determinista e idempotente, y así se recupera fácil de un fallo.

| Idea del capítulo | En el arnés |
| --- | --- |
| Un sistema de registro por dato | El SDD lo nombra en `## Datos e integraciones`. |
| Las copias salen por un solo camino ordenado | Outbox en la misma transacción (dueño: `patrones-datos-ddia.md`). La tabla outbox ya es un log. |
| Escribir en dos sistemas desde la petición | Hallazgo bloqueante de la norma `datos`. |
| Derivación determinista e idempotente | El AC del consumidor dice qué pasa si el mismo evento llega dos veces. |

**Datos derivados frente a transacciones distribuidas.** Las dos persiguen lo mismo por caminos distintos. La transacción distribuida ordena con bloqueos y aplica cada cambio una vez con commit atómico. El log ordena por posición y logra el "una vez" con reintento determinista e idempotencia. La diferencia grande está en el tiempo. La transacción suele dar linealizabilidad, y con ella leer lo propio. La copia derivada se actualiza de forma asíncrona y no da esas garantías por defecto. El autor opina que XA tolera mal los fallos y rinde poco. Cree que el log con datos derivados es el camino más prometedor para integrar sistemas distintos. También dice que repetir "aguanta la consistencia eventual" sin una guía de cómo manejarla no sirve.

**Los límites del orden total.** En un sistema chico, un log con orden total es viable: la replicación con un solo líder construye justo eso. El libro enumera dónde se rompe. El volumen supera a una máquina y el log se particiona: entre particiones no hay orden. Hay un líder por centro de datos: los eventos de centros distintos no tienen orden. Cada microservicio guarda su estado: dos eventos de servicios distintos no tienen orden. El cliente guarda estado local o trabaja sin conexión: cliente y servidor ven los eventos en distinto orden. Decidir un orden total equivale a consenso (*total order broadcast*, skill `ddia-09-consistencia-y-consenso`). Según el libro, escalar el consenso más allá del rendimiento de un nodo seguía siendo un problema de investigación abierto.

**Ordenar para capturar la causalidad.** Sin vínculo causal, la falta de orden total importa poco. Los cambios de un mismo objeto se ordenan si van a la misma partición por su id. El caso difícil es la causalidad entre objetos que viven en lugares distintos. El ejemplo del libro: alguien quita a su ex de la lista de amigos y después publica un mensaje contra esa persona. Si amistades y mensajes viven en sistemas distintos, el servicio de notificaciones puede procesar el mensaje antes que la baja y avisarle al ex. La notificación es, en el fondo, un join entre mensajes y amistades.

El libro no da una respuesta simple. Da tres puntos de partida:

* Marcas de tiempo lógicas: ordenan sin coordinar, pero el receptor debe manejar el desorden y viaja más metadato.
* Registrar como evento, con un id, el estado que el usuario vio antes de decidir. Los eventos siguientes citan ese id.
* Algoritmos de resolución de conflictos: sirven para mantener estado, no para efectos externos como una notificación.

En el arnés: si el SDD tiene un efecto externo que depende de dos hechos en sistemas distintos (permiso revocado y acceso, baja y notificación, cancelación y despacho), una `D-n` dice cómo se conserva el orden. La salida más simple con PostgreSQL: los dos hechos viven en la misma base y el efecto sale del mismo outbox, en orden.

### Lote y stream

Según el autor, integrar datos es lograr que cada dato termine en la forma correcta en todos los lugares correctos. Lote y stream son las herramientas, y sus salidas son conjuntos derivados: índices, vistas, recomendaciones, métricas. La diferencia de fondo es una: el stream trabaja sobre datos sin fin y el lote sobre una entrada finita. El libro anota que un motor emula al otro: Spark hace stream en microlotes y Flink hace lote sobre un motor de stream. El rendimiento cambia; el microlote rinde mal en ventanas deslizantes.

**Mantener estado derivado.** El lote tiene sabor funcional: funciones deterministas, entradas inmutables, salidas que solo agregan. El stream suma estado gestionado y tolerante a fallos. Pensar en tuberías que derivan una cosa de otra simplifica razonar sobre el flujo. La derivación podría ser síncrona, como el índice secundario dentro de la transacción. El libro defiende la asincronía: contiene un fallo en su parte. La transacción distribuida, en cambio, aborta si falla un participante y contagia el fallo al resto.

**Reprocesar para evolucionar.** El stream refleja cambios con poca demora. El lote reprocesa la historia para derivar vistas nuevas. Sin reproceso, la evolución del esquema se limita a cambios simples, como un campo opcional o un tipo de registro nuevo. Con reproceso se puede llevar el conjunto a otro modelo. El libro lo ilustra con los ferrocarriles ingleses del siglo XIX. Tras fijar una trocha estándar en 1846, las vías se convirtieron agregando un tercer riel. Durante la transición circulaban trenes de las dos trochas, y al final se quitó el riel viejo. Es caro: por eso quedan trochas distintas, como la del BART en la bahía de San Francisco.

Las vistas derivadas permiten lo mismo. El esquema viejo y el nuevo conviven como dos vistas de la misma fuente. Una fracción chica de usuarios pasa a la nueva para probarla. La fracción sube. La vista vieja se borra. Cada etapa se revierte si algo sale mal. Menos riesgo de daño irreversible da confianza para avanzar más rápido.

| Idea del capítulo | En el arnés |
| --- | --- |
| Dos vistas lado a lado, migración gradual | Expand-Contract (dueño: `patrones-datos-ddia.md`). En una copia derivada, "migrar" es rederivar desde la fuente, no copiar la copia vieja. |
| Cada etapa reversible | El SDD dice cómo se vuelve atrás en cada paso. |
| Pocos usuarios primero | Propuesta del arnés, no del libro: si hay banderas de función, el AC del corte dice la fracción y cómo se mide. |

**La arquitectura lambda.** Propone guardar eventos inmutables y correr dos sistemas en paralelo. El stream da una vista rápida y aproximada. El lote, más tarde, da la versión corregida. El libro le reconoce haber difundido las vistas derivadas de eventos inmutables y el reproceso. Le ve tres problemas prácticos:

* Mantener la misma lógica en dos marcos. Aun con una abstracción común, operar dos sistemas sigue costando.
* Fusionar las dos salidas al leer: fácil en un agregado por ventana fija, difícil con joins o sesiones.
* Reprocesar todo seguido es caro. El lote se vuelve incremental y hereda los problemas de tiempo del stream.

**Unificar lote y stream.** Un solo sistema da lo mismo si tiene tres cosas. Reproducir eventos históricos por el mismo motor que procesa los nuevos. Semántica de exactamente una vez, que descarta la salida parcial de una tarea fallida. Ventanas por tiempo del evento, porque el tiempo de proceso no significa nada al reprocesar historia.

En el arnés: el SDD no propone dos pipelines con la misma lógica. Si hay que reprocesar historia, la `D-n` dice cómo se reproduce la fuente (el log, el outbox retenido, la tabla de registro) por el mismo código. Ventanas y tiempo del evento son de la skill `ddia-11-procesamiento-de-streams`.

### Componer tecnologías de almacenamiento

A nivel abstracto, una base, Hadoop y un sistema operativo hacen lo mismo: guardan datos y permiten procesarlos y consultarlos. Unix dio una abstracción baja: archivos de bytes y tuberías. La base relacional dio una alta: SQL y transacciones que esconden el disco, la concurrencia y la recuperación. El autor lee el movimiento NoSQL como el enfoque de Unix aplicado al almacenamiento transaccional distribuido. La sección busca reconciliar las dos filosofías.

**Crear un índice.** `CREATE INDEX` toma una foto consistente de la tabla, ordena los valores, escribe el índice, aplica lo que se escribió mientras tanto y lo mantiene al día. Es casi lo mismo que levantar una réplica nueva o arrancar CDC con una foto inicial. Crear un índice es reprocesar los datos existentes para derivar una vista nueva.

**La meta-base de todo.** Visto así, el flujo de datos de una organización parece una sola base enorme. Cada proceso de lote, stream o ETL hace de subsistema que mantiene índices y vistas. El autor ve dos caminos para que piezas distintas formen un sistema coherente:

* Federación, que unifica lecturas: una interfaz de consulta sobre motores distintos. El libro da como ejemplo los *foreign data wrappers* de PostgreSQL.
* Desagregación (*unbundling*), que unifica escrituras: enchufar sistemas por CDC y logs para que cada cambio llegue a todos los lugares, aun con fallos.

Para el autor, sincronizar escrituras es el problema difícil. Rechaza las transacciones distribuidas entre sistemas heterogéneos y prefiere un log asíncrono con escrituras idempotentes. El acoplamiento débil del log rinde en dos planos. En el sistema: si un consumidor cae, el log guarda los mensajes, el resto sigue y el caído se pone al día. En las personas: cada equipo mantiene su componente detrás de una interfaz clara.

**Desagregado frente a integrado.** La desagregación no reemplaza a las bases: siguen guardando el estado de los procesadores y sirviendo sus salidas. Cada pieza de infraestructura suma aprendizaje, configuración y rarezas de operación, así que conviene tener las menos posibles. El libro recuerda que construir para una escala que no se necesita es esfuerzo perdido y una forma de optimización prematura. Si una sola tecnología hace todo, conviene usarla. Componer tiene sentido solo cuando ninguna basta: la meta es amplitud, no profundidad. Al cerrar la sección, el autor echa de menos un equivalente declarativo del shell de Unix: declarar que una base alimenta un índice, y que la foto inicial y la captura continua ocurran solas. Menciona *differential dataflow* como investigación temprana para cachés declarativas.

| Idea del capítulo | En el arnés |
| --- | --- |
| Una tecnología si basta | Coincide con "sin Kafka salvo volumen real" (`patrones-datos-ddia.md`, sección 7). PostgreSQL con su índice de texto y su vista materializada va primero. |
| Cada pieza nueva cuesta operación | Cada sistema nuevo es una `D-n`. La descartada típica es "la base que ya está". |
| Escrituras sincronizadas por log idempotente | Outbox y consumidores idempotentes. No XA. |

### Diseñar alrededor del flujo de datos

El autor llama a este enfoque "base de datos de adentro hacia afuera" (*database inside-out*), por una charla suya de 2014. Aclara que no es una arquitectura nueva: es un patrón de diseño armado con ideas ajenas. El término *unbundling* lo propuso Jay Kreps. La imagen es la planilla de cálculo: cambia una celda y se recalcula toda fórmula que depende de ella. Según el autor, los sistemas de datos todavía tienen que aprender de VisiCalc (1979), con una diferencia: deben ser durables, escalables y tolerantes a fallos.

**El código como función de derivación.** Cada conjunto derivado sale de una función. El índice secundario extrae y ordena valores. El índice de texto detecta idioma, corta palabras, reduce raíces, suma sinónimos y arma un índice invertido. El modelo de aprendizaje automático sale de rasgos y estadística sobre los datos de entrenamiento. La caché agrega datos en la forma que muestra la interfaz. De la caché el libro saca una consecuencia: llenarla exige saber qué campos usa la pantalla, y cambiar la pantalla puede obligar a reconstruirla.

**Separar código y estado.** Las bases resultaron un mal entorno para correr código de aplicación: no encajan con dependencias, versiones, despliegue gradual, métricas ni llamadas de red. Los orquestadores de despliegue sí. La tendencia es tener servicios sin estado y el estado en la base. En ese modelo la base es una variable compartida y mutable, accesible por red. Nadie se puede suscribir a sus cambios: solo volver a consultarla (*polling*).

**Estado, cambios y código.** Pensar en flujo es que el código reaccione a un cambio de estado en un lugar produciendo cambios en otro. Pero mantener datos derivados no es lo mismo que ejecutar trabajos asíncronos, para lo que se diseñaron las colas tradicionales. Según el libro, las dos exigencias de abajo son fuertes, pero cuestan menos que una transacción distribuida:

* El orden importa. Varias vistas derivadas del mismo log tienen que procesar en el mismo orden para seguir consistentes entre sí. Muchos brokers reordenan al reentregar un mensaje sin confirmar.
* Perder un mensaje basta para que la vista quede desincronizada para siempre. La entrega y la actualización tienen que ser confiables.

**Procesadores de stream y servicios.** El libro compara con los microservicios. Una compra en una moneda pagada en otra necesita el tipo de cambio. Con microservicios, la compra consulta al servicio de tipos de cambio. Con flujo de datos, la compra se suscribe antes a los cambios de tipo, los guarda en una base local y consulta ahí. La segunda forma es más rápida y sigue funcionando si el otro servicio cae: ninguna llamada de red le gana a no hacerla. El join depende del tiempo. Si se reprocesa la compra, hace falta el tipo vigente en el momento de la compra, no el de hoy. Eso vale igual si se consulta un servicio.

En el arnés, este es el fondo de tres cosas:

* El modelo de lectura de CQRS es una vista derivada. Tiene fuente, función de derivación, orden y retraso tolerado, y el SDD los declara.
* El relay del outbox que alimenta una vista no puede reordenar los eventos de un mismo agregado. Observación del arnés, no del libro: varios trabajadores que toman filas con `SKIP LOCKED` y reintentan las fallidas pueden publicar fuera de orden. El consumidor descarta una versión menor a la ya aplicada, o el relay publica en orden por agregado.
* El join con un dato que cambia (tipo de cambio, precio, tarifa) guarda el valor vigente en el momento del hecho.

### Observar el estado derivado

El libro nombra dos caminos. El de escritura (*write path*) es el trabajo que se hace al llegar el dato, lo pida alguien o no: evaluación ansiosa. El de lectura (*read path*) se hace solo cuando alguien pregunta: evaluación perezosa. El conjunto derivado es donde se encuentran, y fija cuánto trabajo va en cada lado.

**Vistas materializadas y cachés.** En un índice de búsqueda, escribir actualiza las entradas de cada término y leer combina los términos de la consulta. Sin índice, leer es recorrer todo. Precalcular todas las consultas posibles es imposible, porque son infinitas. Precalcular solo las comunes es una caché. También es una vista materializada: hay que actualizarla cuando llega un documento que entra en sus resultados. Índices, cachés y vistas mueven la frontera entre los dos caminos: más trabajo al escribir para ahorrar al leer. El libro cierra el círculo con el ejemplo de Twitter del capítulo 1 (skill `ddia-01-confiable-escalable-mantenible`), donde la frontera se traza distinto para las cuentas con muchos seguidores.

**Clientes con estado y sin conexión.** Las aplicaciones de una página y las móviles guardan estado local. Pueden trabajar sin red (*offline-first*) y sincronizar en segundo plano. El estado del dispositivo es una caché del estado del servidor: los píxeles son una vista materializada del modelo del cliente, y ese modelo es una réplica local. Una página web cargada, en cambio, es una caché vieja hasta que se recarga. Con *server-sent events* o WebSockets el servidor empuja los cambios: el camino de escritura llega hasta el usuario. El cliente lee el estado inicial y después se alimenta de cambios. Si estuvo desconectado, retoma desde su posición, como un consumidor de log. Herramientas como Elm y React con Flux y Redux ya manejan el estado del cliente como un stream de eventos. El libro imagina cambios que viajan de un dispositivo a otro en menos de un segundo. Reconoce que el modelo de petición y respuesta está muy arraigado, y pide considerar suscribirse a cambios, no solo consultar.

**Las lecturas también son eventos.** Las lecturas pueden pasar como eventos por el mismo procesador que las escrituras: eso es un join entre el stream de consultas y la base. Guardar las lecturas permite reconstruir qué vio el usuario antes de decidir. El ejemplo del libro es una tienda: la fecha de entrega y el stock mostrados influyen en la compra, y analizarlo exige guardar qué se mostró. Cuesta almacenamiento y E/S. Mandar consultas por un stream también habilita consultas que combinan particiones. El libro da dos ejemplos: contar cuántas personas vieron una URL en Twitter, y evaluar fraude con puntajes de reputación de IP, correo y direcciones, cada uno particionado distinto. Agrega que, si hace falta un join así, probablemente sea más simple una base que lo traiga.

| Idea del capítulo | En el arnés |
| --- | --- |
| Caché y vista mueven la frontera entre escritura y lectura | La `D-n` de una caché dice qué trabajo pasa a la escritura, quién la actualiza o la rederiva y cuánto retraso tolera la pantalla. |
| La caché depende de los campos de la pantalla | Un cambio de pantalla que cambia la caché lleva un AC de reconstrucción. |
| El cliente es una réplica | En Angular, una respuesta vieja no pisa un estado más nuevo: el cliente compara versión. |
| Registrar lo que el usuario vio | Si una decisión depende de lo mostrado (precio, plazo, stock), el comando lleva el valor mostrado o su id. |

### El argumento de punta a punta

Un servicio sin estado que falla se arregla y se reinicia. Un sistema con estado recuerda para siempre, y el error también. Por unas cuatro décadas, las transacciones fueron la herramienta de corrección. Sus bases son más débiles de lo que parecen: la confusión de los niveles de aislamiento débiles lo muestra. Es difícil saber si una aplicación es segura con un aislamiento o una configuración de réplicas. Lo que funciona con poca concurrencia y sin fallos falla en condiciones exigentes. El libro cita los experimentos Jepsen de Kyle Kingsbury: productos cuyo comportamiento ante cortes y caídas no coincide con lo que prometen. Serializabilidad y commit atómico funcionan, pero suelen quedar en un centro de datos y acotan escala y tolerancia a fallos. Una base serializable no salva a una aplicación con un defecto que escribe mal o borra. Por eso el libro defiende los datos inmutables: es más fácil recuperarse si el código defectuoso no puede destruir lo bueno.

**Exactamente una vez.** Si procesar un mensaje falla, se descarta (pérdida) o se reintenta (riesgo de aplicarlo dos veces). Procesar dos veces también corrompe: cobrar dos veces, contar dos veces. "Exactamente una vez" significa que el efecto final es el mismo que sin fallos. La forma más efectiva es la idempotencia. Volver idempotente una operación que no lo es pide metadatos, como el conjunto de ids de operación ya aplicados, y *fencing* al cambiar de nodo.

**Suprimir duplicados.** TCP numera paquetes y descarta duplicados, pero solo dentro de una conexión. El libro muestra una transferencia: sumar 11 a una cuenta, restar 11 a otra, commit. Si la conexión cae después del commit y antes de la respuesta, el cliente no sabe si se aplicó. Si reintenta, puede transferir 22. Según el libro, ese ejemplo clásico de atomicidad no es correcto, y los bancos no trabajan así. El commit en dos fases tampoco alcanza: queda el tramo entre el navegador y el servidor. El usuario con señal débil envía el formulario, no recibe respuesta, ve un error y reintenta. El navegador pregunta si quiere reenviar, y dice que sí. Post/Redirect/Get no ayuda si el POST expira. Para el servidor y la base es otra petición.

**Identificadores de operación.** La solución mira el recorrido entero. El cliente genera un id único de la operación: un UUID en un campo oculto del formulario, o un hash de los campos relevantes. Si el navegador reenvía, el id es el mismo. El id viaja hasta la base y entra en una tabla de peticiones con restricción única, en la misma transacción que los cambios de saldo. Si ya existe, el insert falla y la transacción aborta. Con nombres del arnés:

```sql
ALTER TABLE peticiones ADD UNIQUE (id_peticion);
BEGIN;
INSERT INTO peticiones (id_peticion, cuenta_origen, cuenta_destino, monto) VALUES ($1, $2, $3, $4);
UPDATE cuentas SET saldo = saldo + $4 WHERE id = $3;
UPDATE cuentas SET saldo = saldo - $4 WHERE id = $2;
COMMIT;
```

El libro agrega dos detalles. La base mantiene bien la restricción única aun con aislamiento débil, mientras que "consulto y después inserto" en la aplicación puede fallar sin serializabilidad (*write skew*, skill `ddia-07-transacciones`). Y la tabla de peticiones ya es casi un log de eventos: los saldos podrían derivarse después en un consumidor, siempre que procese cada petición una vez, cosa que el mismo id asegura.

**El argumento.** Saltzer, Reed y Clark lo formularon en 1984. Ciertas funciones solo se implementan completas y correctas con el conocimiento de la aplicación en los extremos. La red puede dar una versión parcial, útil como mejora de rendimiento. TCP, la transacción y el procesador de streams no eliminan solos el duplicado del usuario que reenvía. Lo mismo vale para la integridad: las sumas de control de Ethernet, TCP y TLS no detectan un defecto del software en los extremos ni un disco corrupto. Y para el cifrado: la clave del WiFi no protege del resto de internet, y TLS no protege de un servidor comprometido. Las garantías de bajo nivel siguen sirviendo porque bajan la probabilidad de problemas arriba. No alcanzan solas.

**Aplicarlo a sistemas de datos.** La aplicación tiene que tomar medidas de punta a punta, como suprimir duplicados. Las transacciones reducen muchos problemas (escrituras concurrentes, restricciones, caídas, cortes, discos) a dos resultados: commit o abort. El autor teme que no alcance. Cuando se descartan las transacciones distribuidas por caras, la tolerancia a fallos se reimplementa en la aplicación, y sospecha que la mayoría de esos mecanismos caseros no funciona bien.

| Idea del capítulo | En el arnés |
| --- | --- |
| El id nace en el cliente, una vez por intención | La `Idempotency-Key` (tabla y middleware: `patrones-datos-ddia.md`) identifica la intención del usuario, no la petición HTTP. El reenvío manual tras un error trae la misma clave. |
| El id y el efecto confirman juntos | La clave se registra con restricción única en la misma transacción que el efecto. Una clave en un almacén aparte del efecto no da la garantía del libro. |
| TCP, el broker o el ORM no alcanzan | El AC de una mutación con dinero o stock declara el reenvío del usuario, no solo el reintento automático. |
| Unicidad por la base | Índice único en la migración. El código traduce la violación a la respuesta de negocio. |

### Imponer restricciones

Las restricciones de unicidad (nombre de usuario, asiento, archivo) y sus parientes (saldo no negativo, no vender más stock del que hay, sala sin reservas solapadas) se resuelven con técnicas parecidas.

**La unicidad pide consenso.** Con peticiones concurrentes por el mismo valor, alguien decide cuál gana. Lo común es un líder único que decide todo. Cuesta pasar todo por él, y si cae se vuelve al problema de consenso. Se escala particionando por el valor único: por id de petición, por hash del nombre de usuario. La replicación multi-líder asíncrona queda descartada, porque dos líderes aceptarían el mismo valor. Para rechazar de inmediato una violación, la coordinación síncrona es inevitable.

**Unicidad con un log.** Un procesador lee una partición del log en orden y en un solo hilo. Si el log se particiona por el valor único, el procesador decide sin ambigüedad quién llegó primero. El ejemplo del libro con nombres de usuario:

1. Cada pedido de nombre va como mensaje a la partición del hash del nombre.
2. El procesador lleva en una base local los nombres tomados y emite éxito o rechazo en un stream de salida.
3. El cliente espera su respuesta en ese stream.

Escala sumando particiones. El principio general: toda escritura que puede chocar va a la misma partición y se procesa en secuencia. Qué es un choque lo define la aplicación.

**Petición entre varias particiones.** La transferencia toca tres particiones: la del id de la petición, la de la cuenta que paga y la de la que cobra. Sin commit atómico, el libro llega a la misma corrección en etapas:

1. El cliente da un id único a la petición, que entra a una partición del log según ese id.
2. Un procesador lee la petición y emite dos instrucciones con el mismo id: débito a la cuenta que paga y crédito a la que cobra, cada una en la partición de su cuenta.
3. Otros procesadores consumen débitos y créditos, deduplican por id y aplican.

Escribir un solo mensaje es atómico en casi todo sistema: la petición está o no está. Si el procesador del paso 2 cae, retoma desde su punto de control y puede emitir duplicados. Como es determinista, emite lo mismo, y el paso 3 los descarta por id. Para que la cuenta no quede en negativo, un procesador previo particionado por la cuenta que paga valida antes de que la petición entre al log.

En el arnés: con una sola base PostgreSQL, el índice único y la transacción local resuelven esto sin log particionado. El esquema por etapas sirve cuando la operación cruza servicios con base propia (norma `servicios`): un mensaje con la intención, efectos derivados con su id y deduplicación en cada consumidor.

### Oportunidad e integridad

La transacción suele ser linealizable: quien escribe espera el commit y después todos ven el cambio. En un flujo por etapas, el emisor no espera a los consumidores. Puede esperar una respuesta en el stream de salida, como en la unicidad, pero esa espera solo le avisa el resultado. La corrección de la verificación no depende de ella. El autor propone separar dos exigencias que la palabra "consistencia" mezcla:

| | Oportunidad (*timeliness*) | Integridad (*integrity*) |
| --- | --- | --- |
| Qué es | El usuario ve el sistema al día. | No hay corrupción: nada perdido, nada contradictorio ni falso. Una vista derivada refleja bien su fuente. |
| Si se viola | Inconsistencia temporal: esperar y reintentar la resuelve. | Inconsistencia permanente: hace falta comprobar y reparar. |
| Nombre de la violación en el libro | *eventual consistency* | *perpetual inconsistency* |
| Cómo se logra | Linealizabilidad; más débil, leer lo propio. | Atomicidad y durabilidad la protegen. |

El autor sostiene que, en la mayoría de las aplicaciones, la integridad importa mucho más. Su ejemplo: que una compra de las últimas 24 horas no aparezca en el estado de la tarjeta es normal. Que el saldo no sea la suma de los movimientos más el saldo anterior, o que un cargo no llegue al comercio, es grave.

**Corrección en sistemas de flujo.** ACID da las dos cosas juntas, y por eso la distinción parece irrelevante. Los sistemas de eventos las separan: no garantizan oportunidad salvo que el consumidor espere, pero la integridad es central en ellos. El libro lista con qué se logra integridad sin transacción distribuida:

* El contenido de la escritura va en un solo mensaje, que se escribe de forma atómica.
* El resto del estado se deriva de ese mensaje con funciones deterministas.
* Un id de petición generado por el cliente atraviesa todas las etapas y permite deduplicar de punta a punta.
* Los mensajes son inmutables, y lo derivado se reprocesa para recuperarse de un defecto.

**Restricciones interpretadas con holgura.** La unicidad estricta exige consenso. Muchas aplicaciones toleran algo más débil, y el libro da casos:

* Dos personas toman el mismo nombre o asiento: a una se le pide disculpas y que elija otro. Es una transacción compensatoria (*compensating transaction*).
* Se vende más stock del que hay: se repone, se pide disculpas y se ofrece un descuento. Es lo mismo que haría falta si una grúa horquilla aplastara mercadería.
* Aerolíneas y hoteles sobrevenden a propósito y compensan. Un vuelo cancelado por mal tiempo ya obliga a tener esos procesos.
* El banco cobra un recargo por sobregiro y acota su riesgo con un tope diario de retiro.

El costo de la disculpa varía. Un correo no se puede "desenviar", pero se puede corregir. Un doble cobro se reembolsa. El efectivo de un cajero no vuelve. Si el costo es aceptable es una decisión de negocio. Si lo es, se puede escribir con optimismo y verificar la restricción después, validando siempre antes de lo que es caro de revertir. Estas aplicaciones siguen exigiendo integridad: no perder una reserva, que no desaparezca dinero. Lo que no exigen es oportunidad en la restricción.

**Sistemas que evitan coordinar.** Juntas, las dos observaciones dicen que un sistema de flujo puede dar integridad fuerte sin coordinación síncrona (*coordination-avoiding*), con mejor rendimiento y tolerancia a fallos. Puede operar en varios centros de datos con un líder en cada uno: sin linealizabilidad, con integridad. Las transacciones serializables siguen sirviendo en un ámbito chico. La coordinación síncrona se reserva para lo que no tiene recuperación. Otra mirada del libro: coordinar reduce las disculpas por inconsistencia y puede aumentar las disculpas por caídas. No se llega a cero; se busca el equilibrio.

| Idea del capítulo | En el arnés |
| --- | --- |
| Separar oportunidad e integridad | El SDD declara por cada copia el retraso tolerado y el invariante que nunca se rompe. |
| Validar antes o compensar después | Decisión de negocio: una `D-n` con el costo de la disculpa, aprobada por el usuario con el SDD. El implementer no afloja una restricción por su cuenta. |
| Validar antes de lo irreversible | Pago saliente, folio emitido, correo enviado: la validación va antes. |
| Coordinar solo donde hace falta | La transacción local en PostgreSQL es el "ámbito chico" del libro. |

### Confiar, pero verificar

Todo razonamiento de corrección parte de un modelo de sistema: qué puede fallar y qué no. Suponemos que un proceso cae y que la red pierde mensajes. También suponemos que lo escrito tras `fsync` no se pierde, que la memoria no se corrompe y que la CPU multiplica bien. En la realidad es una cuestión de probabilidad, no de sí o no. El libro recuerda que los datos se corrompen en disco sin tocarlos y que hay corrupción de red que pasa las sumas de control de TCP. El autor cuenta que algunos reportes de fallos que recibía solo se explicaban por bits volteados en memoria. Menciona *rowhammer*, que voltea bits con ciertos patrones de acceso. Aclara que son eventos raros.

**Integridad ante defectos de software.** Hasta las bases maduras tienen defectos: el autor vio a MySQL fallar al mantener una restricción única y al nivel serializable de PostgreSQL mostrar *write skew*. El código de aplicación recibe mucha menos revisión y prueba. Muchas aplicaciones ni siquiera usan bien las claves foráneas o las restricciones únicas. La consistencia de ACID supone que la transacción no tiene defectos. Si la aplicación usa mal la base, por ejemplo con un aislamiento débil, la integridad no está garantizada.

**No creer a ciegas.** Si la corrupción llega tarde o temprano, hay que poder descubrirla: eso es auditar. Los sistemas maduros lo hacen. HDFS y S3 releen archivos en segundo plano, los comparan con otras réplicas y los mueven de disco. Para saber si el dato sigue ahí, hay que leerlo. Por la misma razón, hay que probar de vez en cuando que el respaldo se restaura. Pocos sistemas se auditan solos de forma continua. La mayoría supone que sus garantías son absolutas. El autor cree que la cultura ACID llevó a confiar a ciegas en la transacción y a descuidar la auditoría. Y eso se volvió más peligroso cuando las garantías débiles y las tecnologías menos maduras se hicieron comunes.

**Diseñar para auditar.** Una transacción que cambia varios objetos es difícil de interpretar después. El log de la base dice qué cambió, no por qué, y la invocación que lo decidió no se puede reproducir. En *event sourcing* la entrada del usuario es un evento inmutable y el estado se deriva de él de forma determinista. Mismo log y misma versión del código dan el mismo estado. Con el flujo explícito, la procedencia del dato se ve. Un hash comprueba que el log no se corrompió. Volver a correr la derivación, o correr otra en paralelo, comprueba el estado derivado. Sirve también para depurar: reproducir las circunstancias exactas de un hecho raro. Si ningún componente es confiable del todo, hay que comprobar la integridad de forma periódica, y mejor de punta a punta. Cuantos más sistemas entran en la comprobación, menos lugares quedan para que la corrupción pase sin verse. Como los tests automáticos, la auditoría continua da confianza para cambiar más rápido.

**Herramientas.** Pocas bases hacen de la auditoría algo central. Una tabla de auditoría propia no garantiza que el log y el estado cuadren. Firmar el log con un módulo de seguridad de hardware impide alterarlo, pero no prueba que entraron las transacciones correctas. El autor ve ideas interesantes en las cadenas de bloques, cuyas réplicas se comprueban entre sí. Es escéptico de su tolerancia bizantina y considera la prueba de trabajo un derroche. Destaca los árboles de Merkle (*Merkle trees*), que prueban que un registro está en un conjunto, y su uso en la transparencia de certificados TLS.

| Idea del capítulo | Qué puede comprobar el cierre |
| --- | --- |
| La integridad se verifica, no se supone | Un AC `[invariante]` con comando que reconcilia la copia con su fuente: conteo, suma o diferencia por clave. `gate.py verify` lo mide como a cualquier AC con comando. |
| Rederivar y comparar | Un test reconstruye la vista desde la fuente y la compara con la mantenida en caliente. |
| Invariante de dinero o stock | Un test suma movimientos y compara con el saldo, también después de un reintento duplicado. |
| Probar el respaldo | Fuera de una feature. Si el SDD declara respaldo, una `D-n` dice cada cuánto se prueba restaurarlo. |
| Lo que el cierre no ve | La corrupción en producción. Eso pide una reconciliación periódica en operación, declarada en el SDD. |

### Analítica predictiva

El libro cierra con ética. Todo sistema tiene un propósito y consecuencias buscadas y no buscadas, y quienes lo construyen responden por ellas. Muchos conjuntos de datos tratan de personas. Existen guías, como el código de ética de la ACM, pero rara vez se aplican. Una tecnología no es buena ni mala en sí: importa cómo se usa. Predecir el clima es una cosa. Predecir si alguien reincide, no paga un préstamo o cobra un seguro afecta su vida. Para una organización, perder un negocio cuesta poco y un mal préstamo mucho, así que ante la duda dice que no. Pero a quien un algoritmo marcó como riesgoso, con razón o sin ella, le llueven los "no". El libro recoge el nombre "prisión algorítmica" para esa exclusión sin prueba de culpa y casi sin apelación.

**Sesgo y discriminación.** Un algoritmo no decide mejor ni peor que una persona por sí mismo. Pero en la analítica predictiva las reglas se infieren de los datos, y los patrones son opacos. Si la entrada tiene un sesgo sistemático, el sistema lo aprende y lo amplifica. Las leyes antidiscriminación protegen rasgos como etnia, edad, género, orientación, discapacidad o creencias. Otros datos correlacionan con ellos: en barrios segregados, el código postal o la IP predicen la etnia. Un sistema predictivo extrapola el pasado: si el pasado discrimina, codifica la discriminación. El libro pide que el modelo quede al servicio de las personas, y no al revés.

**Responsabilidad.** Si una persona se equivoca, responde, y la decisión se puede apelar. ¿Quién responde si se equivoca un algoritmo? Un puntaje de crédito clásico usa hechos del historial de la persona y se puede corregir. Uno por aprendizaje automático usa más entradas y es más opaco. El primero resume cómo se portó la persona. El segundo, cómo se portó gente parecida, lo que implica estereotipar. Los datos estadísticos aciertan en el agregado y fallan en el caso: una esperanza de vida promedio de 80 años no dice cuándo muere una persona. El libro advierte también del uso depredador: la misma analítica que orientaría ayuda se usa para vender préstamos caros a personas vulnerables.

**Ciclos de realimentación.** Un sistema de recomendación puede encerrar a la gente en cámaras de eco. Peor es el ciclo que se refuerza solo (*feedback loop*). El ejemplo del libro: un empleador mira el puntaje de crédito, deja sin trabajo a quien tuvo una mala racha, y el desempleo empeora el puntaje. El libro propone pensar el sistema entero, con las personas que interactúan con él (*systems thinking*), y preguntar si amplifica las diferencias o las combate.

En el arnés: una feature que aprueba, rechaza, prioriza o puntúa personas lleva en el PRD su propósito, los datos que usa, los que quedan fuera por ser rasgos protegidos o sustitutos, cómo se explica la decisión y cómo se corrige un dato o se apela. Si decide un modelo de IA, la norma `ia` es dueña del respaldo determinista y del humano en el circuito. Esta skill no agrega severidad: lo que encuentre va a `## Observaciones`.

### Privacidad y rastreo

Cuando el sistema guarda lo que el usuario ingresó para que se lo procese, presta un servicio: el usuario es el cliente. Cuando registra su actividad como efecto lateral, la relación se vuelve ambigua y el servicio toma intereses propios. Parte del rastreo sirve al usuario: mejorar resultados, recomendar, pruebas A/B. Si el negocio vive de publicidad, el cliente real es el anunciante, y el rastreo crece en detalle y en retención. El autor propone un experimento: cambiar "datos" por "vigilancia" en frases comunes y ver si siguen sonando bien.

**Consentimiento.** Los usuarios casi no saben qué datos entregan ni cómo se usan, y las políticas de privacidad oscurecen más que aclaran. Los datos de un usuario dicen cosas de otras personas que no aceptaron nada. Los conjuntos derivados, que cruzan toda la base de usuarios con rastreo y fuentes externas, son justo lo que nadie puede entender. La relación es asimétrica y sin negociación. Dejar un servicio con efecto de red tiene un costo social.

**Privacidad y uso.** Privacidad no es secreto: es decidir qué revelar, a quién y cuándo. Al extraer datos, ese derecho pasa de la persona a quien los junta. Los ajustes de privacidad controlan qué ven otros usuarios, no qué hace el propio servicio. El libro pide esperar que cualquier dato sea erróneo, no deseado o inapropiado, y construir mecanismos para esas fallas.

**Datos como activo y como poder.** Llamar "escape" a los datos de comportamiento sugiere que no valen nada. Si la publicidad paga el servicio, son su activo central. Hay corredores que compran, cruzan y revenden datos personales. Si una empresa quiebra, sus datos se venden. Las filtraciones son frecuentes. Por eso hay quien los llama activo tóxico o material peligroso: el beneficio se balancea con el riesgo de que caigan en malas manos, sean criminales, internos, una gerencia sin escrúpulos o un gobierno futuro. El libro compara con la Revolución Industrial, que tardó en regular la contaminación, el trabajo infantil y la higiene. Cita a Bruce Schneier, que compara los datos con la contaminación industrial y la privacidad con el cuidado del ambiente.

**Ley y autorregulación.** La directiva europea de protección de datos de 1995 pide juntar datos para fines declarados y legítimos, no usarlos para fines incompatibles y no guardar más de lo que el fin requiere. El libro duda de su eficacia, porque choca con la filosofía de Big Data de juntar todo y explorar, y anota que se preparaban normas nuevas. Reconoce que regular de más puede frenar avances, como con los datos médicos. Propone un cambio de cultura: tratar a los usuarios como personas, no como métricas, autorregularse y explicarles cómo se usan sus datos. Para empezar, no guardar datos para siempre y purgarlos cuando ya no hacen falta. El libro admite que purgar choca con la inmutabilidad y dice que se puede resolver. Menciona controlar el acceso con criptografía, y no solo con políticas.

| Idea del capítulo | En el arnés |
| --- | --- |
| Juntar para un fin declarado | El PRD dice qué dato personal entra, para qué objetivo `O-n` y quién lo ve. |
| No guardar más de lo necesario | La migración agrega solo las columnas personales que un AC usa. El endpoint devuelve solo lo que la pantalla muestra. |
| Purgar cuando deja de servir | El SDD dice la retención y cómo se borra, también en las copias derivadas: caché, índice, analítica, log de eventos. |
| Control de acceso, cifrado, PII fuera de los logs | Dueño: `seguridad-owasp-y-zap.md`, norma `seguridad`. Esta skill no los reescribe. |
| El dato puede ser erróneo o inapropiado | La persona puede corregirlo. El AC lo cubre si la feature muestra el dato o decide con él. |

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | Sistema de registro y copias derivadas con su camino ordenado. Retraso tolerado e invariante de integridad por copia. Por cada restricción, validar antes o compensar después, con el costo de la disculpa. Una tecnología antes que componer. Orden de los efectos que dependen de dos hechos. Dato personal con fin, retención y borrado en las copias. |
| Cierre | AC `[invariante]` de reconciliación medido por `gate.py verify`. Test del reintento duplicado con el mismo id. Rederivación de la vista comparada con la mantenida. Migración de una vista con vuelta atrás. Retención y borrado implementados donde el SDD los pide. |
| Revisor (por `ddia-revision`) | Lee la checklist cuando la fila `datos` es `si`. La severidad sale del registro. |

### Conflictos cerrados

* Suscribirse a cambios frente a consultar (el ejemplo del tipo de cambio) contra "síncrono por defecto" del SDD y "sin Kafka salvo volumen real". Gana el arnés, y el mismo capítulo lo respalda: una sola tecnología si basta. El outbox en PostgreSQL ya es el log ordenado. El capítulo da el criterio para cambiar: un camino caliente que consulta datos de otro servicio en cada petición y se cae con él. Ahí una `D-n` puede proponer una copia local alimentada por eventos.
* Restricciones interpretadas con holgura frente a la norma `datos`. No chocan: el control optimista evita la actualización perdida de una entidad. Relajar una restricción de negocio es una `D-n` que el usuario aprueba con su costo de disculpa. Sin esa `D-n`, la restricción se valida antes de escribir.
* Inmutabilidad y reproceso frente a purgar datos personales. Gana el borrado: el dato personal se purga cuando deja de servir, también del log y de las copias. El propio libro nombra la tensión y la da por resoluble. Dueño del control de acceso y del cifrado: norma `seguridad`.
* Qué identifica la `Idempotency-Key`. Gana el criterio del libro: la clave identifica la intención del usuario y confirma en la misma transacción que el efecto. El cómo (tabla, middleware, interceptor) sigue siendo de `patrones-datos-ddia.md`.
* Por qué separar lectura y escritura (CQRS). El libro (capítulo 11) lo justifica por flexibilidad: escribir en una forma y leer en otras, derivadas del log. Esta skill no repite otra justificación en nombre del libro. El patrón sigue siendo de `patrones-datos-ddia.md`.
* Ética como responsabilidad del ingeniero frente a "el producto lo decide el usuario". Gana el ritual del arnés: las preguntas éticas se vuelven secciones del PRD (fin, datos, apelación) que el usuario aprueba. No son hallazgos con severidad propia, salvo que caigan en `seguridad` o en `ia`.
