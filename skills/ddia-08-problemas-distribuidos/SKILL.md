---
name: ddia-08-problemas-distribuidos
description: "Usar en harness-flow al redactar el SDD (rol producto) o al implementar (implementer) cuando el cambio llama por red, pone un timeout o un reintento, usa un reloj para ordenar eventos o medir duraciones, o toma un lock o un lease distribuido: fallas parciales, relojes, pausas y fencing tokens. Designing Data-Intensive Applications (Kleppmann), capitulo 8."
---

# Problemas de los sistemas distribuidos (DDIA, cap. 8)

Esta skill decide qué se puede suponer cuando el código habla con otra máquina: qué dice y qué no dice un *timeout*, qué reloj sirve para qué, y qué protege de verdad un *lock* o un *lease* distribuido. La usa el rol producto al escribir el SDD y el implementer mientras escribe la llamada, el reintento, la lectura del reloj o el lock. El revisor la lee para la fila `datos` del acta. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (SDD: `## Datos e integraciones`, `## Decisiones` y `## Riesgos`) e implementer (mientras escribes el código que cruza la red).

Disparadores:

- Vas a escribir en el SDD una integración por red: otro servicio, una API externa, un broker, un proveedor de cobros o de folios.
- Vas a decidir en una `D-n` si un componente corre en varias máquinas o réplicas, o si algo exige "solo uno a la vez".
- Vas a escribir un cliente HTTP o gRPC, a usar el SDK de un proveedor o a publicar en una cola.
- Vas a poner o cambiar un timeout, un reintento, una espera entre intentos o un healthcheck que saca un nodo de rotación.
- Vas a leer el reloj para medir una duración, vencer un cache, comparar una expiración u ordenar eventos.
- Vas a resolver un conflicto con "gana el más reciente".
- Vas a tomar un lock distribuido o un lease: un lock en un cache, un *advisory lock* de PostgreSQL, una fila de "dueño del job", una elección de líder.
- Eres el revisor y el diff trae cualquiera de lo anterior.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature (basta `--seccion checklist`).

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| `Idempotency-Key`, Outbox, OCC con `version` | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos`. Esta skill da el porqué: un timeout no dice si la operación se hizo. |
| Timeout explícito, circuit breaker, bulkhead, backoff con jitter y degradación entre servicios | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios`. Esta skill da el fondo: por qué no hay un valor correcto y cómo se elige. |
| Manejo de errores, barricada, valor por defecto inventado | skills `code-complete-*`, norma `construccion` |
| Validar la entrada del cliente, autenticación, control de acceso | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Confiabilidad, falla frente a defecto, provocar fallas a propósito | `ddia-01-confiable-escalable-mantenible` |
| Failover, retraso de réplica, LWW en multi-leader y sin líder, *version vectors* | `ddia-05-replicacion` |
| *Lost update*, *write skew*, *snapshot isolation* | `ddia-07-transacciones` |
| Linealizabilidad, orden total, consenso, cómo se construye un servicio de locks correcto | `ddia-09-consistencia-y-consenso` |
| Duplicados en consumidores de eventos | `ddia-11-procesamiento-de-streams` |
| Identificador de operación de punta a punta | `ddia-12-datos-derivados-y-correccion` |

## Reglas del paso

1. Si el requisito cabe en un proceso y una base, no lo repartas. Reparte por tolerancia a fallas, por latencia geográfica o por una escala que el PRD mide, y escribe esa razón en una `D-n` (cap. 8).
2. El SDD declara el modelo de fallas que asume. Por defecto: red con demoras sin cota, procesos que se pausan, relojes que saltan, nodos que caen y vuelven con su disco, y nodos honestos salvo el cliente del usuario (cap. 8).
3. Por cada llamada por red que muta estado, el SDD dice qué pasa sin respuesta. El timeout no dice si el otro lado procesó: el reintento lleva la misma `Idempotency-Key`, o el código consulta el estado antes de repetir (cap. 8).
4. La clave de idempotencia nace con la intención del usuario, no con cada intento. Un reintento que genera una clave nueva no protege nada (cap. 8).
5. Toda llamada por red lleva un timeout explícito: esa regla es de la norma `servicios`. El valor sale de medir la latencia real de esa llamada, y la constante dice de dónde salió (cap. 8).
6. No declares muerto a un nodo o a un servicio por una sola espera vencida. Declarar muerto de más duplica acciones y carga a quien ya está saturado. El reintento tiene tope (cap. 8).
7. El éxito solo lo prueba una respuesta positiva de la aplicación remota. Que el envío no fallara o que TCP confirmara la entrega no prueba nada (cap. 8).
8. Mide toda duración con el reloj monotónico del stack: timeout, latencia, tiempo transcurrido, vencimiento local. El reloj de pared da la fecha y la hora para mostrar, guardar y auditar (cap. 8).
9. No ordenes eventos de máquinas distintas por su reloj de pared. No resuelvas un conflicto con "gana el timestamp mayor" sobre datos que no se pueden perder. Ordena con un contador que asigna un solo lugar: `version`, una secuencia de la base, el offset de la cola (cap. 8).
10. La hora que decide algo de negocio la pone el servidor. El reloj del dispositivo del usuario es dato de entrada, no verdad (cap. 8).
11. Si una decisión depende de relojes sincronizados entre máquinas, el SDD la escribe como `D-n`: qué error tolera y cómo se vigila el desfase de cada nodo (cap. 8).
12. Un lock o un lease distribuido no protege solo. El recurso rechaza la escritura que trae un *fencing token* menor que el último que vio. Sin token, la guarda es una condición en el mismo recurso: `version`, o el lock y la escritura en la misma transacción de la base (cap. 8).
13. No supongas que entre "compruebo que tengo el lease" y "escribo" pasa poco tiempo. Una pausa de GC, de la VM o del disco cabe en cualquier línea. El chequeo ocurre en el recurso, al escribir (cap. 8).
14. Un nodo no se nombra líder por su cuenta ni declara muerto a otro. "Solo una réplica corre este job" y "este nombre es único" los decide un árbitro: la base con su restricción o su lock transaccional, o un servicio de consenso (cap. 8).
15. El servicio no supone que el cliente se porta bien: decide en el servidor, limita tamaños y rechaza el token viejo. Donde el dato lo merece (archivo, lote), el protocolo de la aplicación lleva un checksum (cap. 8).
16. El AC de una integración por red cubre una falla parcial además del camino feliz: sin respuesta, respuesta perdida después de procesar o respuesta tardía. Se prueba con un fake que demora o corta (cap. 8).
17. El SDD separa lo que nunca debe pasar (*safety*: doble cobro, dos dueños del mismo lease, folio repetido) de lo que debe pasar en algún momento (*liveness*: el cobro se confirma, el evento sale). Lo primero vale en toda falla. Lo segundo puede esperar a que la red vuelva (cap. 8).
18. Lo que el modelo da por imposible (token repetido, fila confirmada que no está) falla en voz alta y deja el caso a una persona. El código no sigue como si nada (cap. 8).

La severidad en el review sale del registro, no de esta skill. Un timeout que falta es el bloqueante de `servicios`. Un reintento declarado sin idempotencia es el mayor de `datos`. Una escritura concurrente sin guarda en el recurso (LWW por reloj, lock sin token ni `version`) es el mayor de `datos`: update concurrente sin control optimista. Lo demás va a `## Observaciones` como menor.

## Checklist

### Distribuir o no, y el modelo de fallas (cap. 8)

- [ ] ¿La `D-n` que reparte el sistema en varias máquinas o réplicas da una razón medida y descarta la opción de un solo nodo?
- [ ] ¿El SDD dice qué fallas asume: demoras sin cota, pausas de proceso, relojes que saltan, nodos que caen y vuelven?
- [ ] ¿Cada integración de `## Datos e integraciones` dice qué pasa si el otro lado no responde, responde tarde o responde dos veces?
- [ ] ¿`## Riesgos` nombra la falla parcial de cada dependencia externa, y no solo la caída total?
- [ ] ¿El SDD separa lo que nunca debe pasar de lo que debe pasar "en algún momento"?

### Llamadas por red y timeouts (cap. 8)

- [ ] ¿Cada llamada nueva por red tiene un timeout explícito? Si falta, es el bloqueante de `servicios`.
- [ ] ¿El valor del timeout dice de dónde salió (latencia medida, percentil, presupuesto del AC), o es un número sin origen?
- [ ] Ante el timeout de una mutación, ¿el código sabe que la operación pudo hacerse? ¿Reintenta con la misma clave o consulta el estado?
- [ ] ¿La clave de idempotencia se genera una vez por intención y viaja igual en cada reintento, también en el de un interceptor o un operador `retry`?
- [ ] ¿El reintento tiene tope y espera entre intentos, o puede multiplicar la carga sobre un servicio lento?
- [ ] ¿El código cuenta como éxito solo la respuesta positiva de la aplicación remota, y no la ausencia de error al enviar?
- [ ] ¿La respuesta que llega después del timeout se descarta sin efectos, o puede aplicar algo dos veces?
- [ ] ¿Hay un test con un fake que no responde, que responde tarde o que procesa y pierde la respuesta?

### Detectar que algo cayó (cap. 8)

- [ ] ¿El healthcheck saca un nodo de rotación por una sola espera vencida, o pide varias fallas seguidas?
- [ ] Si sacar un nodo mueve su carga a otros, ¿se pensó que quizá estaba lento por carga y que la carga extra tumba a los demás?
- [ ] ¿Un nodo lento pero vivo se trata como falla, o queda en rotación y degrada a todos?
- [ ] ¿El código distingue "no pude conectar" (la petición no salió) de "se cortó a mitad" (no se sabe cuánto se procesó)?

### Relojes (cap. 8)

- [ ] ¿Cada duración (timeout, latencia, tiempo transcurrido, vencimiento local) se mide con el reloj monotónico del stack?
- [ ] ¿Algún valor monotónico se guarda, se envía a otra máquina o se compara con el de otro proceso?
- [ ] ¿Se ordenan eventos de varias máquinas por un timestamp de pared, o se resuelve un conflicto con "gana el más nuevo"?
- [ ] ¿Un vencimiento calculado en una máquina (lease, token, reserva) se compara contra la hora local de otra?
- [ ] ¿La hora que decide algo de negocio sale del servidor y no del dispositivo del usuario?
- [ ] ¿Un cursor "lo nuevo desde la hora X" puede saltar o repetir filas si el reloj salta o si dos escrituras traen la misma hora?
- [ ] ¿El código supone que un día tiene 86 400 segundos o que la hora nunca retrocede?
- [ ] Si el diseño depende de relojes sincronizados, ¿hay una `D-n` con el error tolerado y una alarma por desfase?

### Pausas, leases y locks (cap. 8)

- [ ] ¿El código comprueba que tiene el lease y después escribe, como si entre las dos líneas no pudiera pasar nada?
- [ ] ¿El recurso protegido (la base, el almacenamiento, la API) rechaza al dueño viejo, con fencing token o con condición de `version`?
- [ ] ¿El token sale de un contador que solo crece (secuencia, contador del servicio de locks), y no de la hora ni del azar?
- [ ] ¿El lock y la escritura que protege viven en la misma transacción de la base? Si el efecto sale de la base (API, archivo, correo), ¿es idempotente o lleva el token?
- [ ] ¿"Solo una réplica corre este job" se apoya en un árbitro, y no en la hora local ni en "el primero que arrancó"?
- [ ] ¿La unicidad de negocio (nombre de usuario, folio, reserva) la garantiza una restricción única en la base, y no un chequeo previo?
- [ ] ¿Un estado "en curso" que bloquea a otros (clave `in_progress`, job tomado) vence si su dueño se pausa o muere? ¿El dueño que vuelve tarde queda cercado?

### Clientes y nodos que mienten (cap. 8)

- [ ] ¿El servidor decide lo que el cliente pide (rango, tamaño, permiso), sin confiar en que el cliente se porte bien? (norma `seguridad`)
- [ ] ¿Un dato que viaja en archivo o en lote lleva un checksum que el receptor comprueba?
- [ ] ¿Un servicio interno hace al menos un chequeo básico de cordura de lo que recibe?

### Lo imposible y la evidencia (cap. 8)

- [ ] ¿El caso que "no puede pasar" (token repetido, fila que debía existir) falla en voz alta en vez de seguir?
- [ ] ¿La evidencia del AC muestra la falla parcial ejercitada, y no solo el camino feliz?
- [ ] ¿Cada hallazgo lleva la severidad del registro, y lo que no está en el registro va como menor a `## Observaciones`?

## Capítulo 8 — Problemas de los sistemas distribuidos

Los capítulos 5 a 7 ya trataron fallas: failover, retraso de réplica, aislamiento débil. Este capítulo asume lo peor: todo lo que puede fallar, falla. No trae soluciones; esas llegan en el capítulo 9 (`ddia-09-consistencia-y-consenso`). Trae el inventario de lo que no se puede suponer.

### Fallas parciales y no determinismo

Un programa en una sola máquina es determinista: funciona o cae entero. Las computadoras se diseñan así a propósito, porque un resultado equivocado confunde más que una caída. Con varias máquinas en red, esa idealización se acaba. Una parte falla y otra sigue (*partial failure*). La falla es no determinista: la misma operación a veces anda y a veces no. Y a veces no se sabe si anduvo, porque el tiempo de viaje de un mensaje también varía.

El libro muestra la variedad con una anécdota de Coda Hale: particiones largas dentro de un centro de datos, fallas de distribución eléctrica y de switches, racks reiniciados por accidente y un camión contra la climatización del edificio.

Una supercomputadora guarda puntos de control. Si un nodo falla, detiene todo y reanuda desde el último. Convierte la falla parcial en total. Un servicio de internet no puede hacer eso: atiende en línea, corre sobre hardware común que falla más, y con miles de nodos siempre hay algo roto. Si la estrategia es rendirse, el sistema pasa más tiempo recuperándose que trabajando. Tolerar nodos caídos además facilita operar: actualizar de a un nodo o matar una VM lenta y pedir otra.

Se puede construir algo confiable sobre partes que no lo son: un código corrector de errores sobre un canal ruidoso, TCP sobre IP. El límite existe. TCP oculta la pérdida, el duplicado y el desorden de paquetes. No oculta la demora.

| Idea del capítulo | En el arnés |
| --- | --- |
| La falla parcial es la condición normal, también en sistemas chicos. | El SDD declara el modelo de fallas (regla 2). `## Riesgos` nombra la falla parcial de cada dependencia. |
| Las fallas improbables se prueban, provocándolas. | El AC de una integración incluye una falla parcial con un fake que demora o corta (regla 16). |
| Lo confiable sobre lo no confiable tiene límite. | El reintento con idempotencia hace confiable una red que no lo es. No borra la latencia: un AC de tiempo cuenta los reintentos. |

### Redes no confiables

El libro trata sistemas *shared-nothing*: cada máquina tiene su memoria y su disco, y solo se hablan por red. Internet y la red interna de un centro de datos son redes asíncronas de paquetes. No garantizan cuándo llega un mensaje ni si llega. Al enviar una petición y esperar respuesta, puede pasar cualquiera de estas seis cosas:

1. La petición se perdió.
2. La petición espera en una cola y llegará después.
3. El nodo remoto cayó.
4. El nodo remoto está detenido un rato (por ejemplo, una pausa de GC) y volverá.
5. El nodo procesó y la respuesta se perdió.
6. El nodo procesó y la respuesta viene demorada.

Desde el emisor son indistinguibles: lo único que sabe es que todavía no tiene respuesta. El timeout pone un límite a la espera. No resuelve la duda. La petición que quedó en una cola puede llegar después de que el emisor se rindió.

| Caso | En el arnés |
| --- | --- |
| 1 o 3: no se procesó | Reintentar es seguro. |
| 5 o 6: se procesó | Reintentar sin clave duplica el cobro, el pedido o el folio. Con la misma `Idempotency-Key` el servidor devuelve la respuesta guardada ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md)). |
| 2 o 4: se procesará después | La petición vieja puede llegar después del reintento. La clave tiene que seguir guardada cuando llegue. |

#### Fallas de red en la práctica

Los datos que cita el libro: un estudio en un centro de datos mediano contó unas 12 fallas de red por mes, la mitad aisló una máquina y la otra mitad un rack entero. Otro estudio midió switches y balanceadores: duplicar equipos redujo las fallas menos de lo esperado, porque no protege del error humano, como un switch mal configurado. Las nubes públicas tienen fama de cortes transitorios frecuentes. Una actualización de software de un switch demoró paquetes más de un minuto. Tiburones mordieron cables submarinos. Una tarjeta de red descartaba lo entrante y enviaba bien lo saliente: que un enlace ande en un sentido no dice nada del otro. El libro dice "falla de red" y no *network partition*, para no confundirla con el particionado de datos.

Si el manejo de la falla de red no está definido ni probado, puede pasar cualquier cosa. El libro cita un clúster que quedó trabado aun después de que la red volvió, y otro que borró sus datos. Manejar no es tolerar: mostrar un error mientras dura la falla puede bastar. Lo que no vale es ignorar cómo reacciona el software y si se recupera.

#### Detectar fallas

Un balanceador saca de rotación al nodo muerto. Una base con líder promueve a un seguidor cuando el líder cae. Ambos necesitan saber si el otro vive. A veces llega una señal explícita: la conexión rechazada si no hay proceso escuchando, un aviso del propio nodo al morir, la consola de los switches, un ICMP de destino inalcanzable. Sirven, pero no se puede contar con ellas. Si el nodo cayó a mitad de la petición, no se sabe cuánto procesó. Ni la confirmación de TCP prueba que la aplicación procesó: hace falta una respuesta positiva de la aplicación (el libro cita el argumento de punta a punta de Saltzer, Reed y Clark). En general hay que suponer que no llegará nada: reintentar unas veces, esperar el timeout y declarar muerto. En el arnés: "no pude conectar" y "se cortó a mitad" son casos distintos en el código. El primero no salió. El segundo es el caso 5 o 6 de la tabla.

#### Timeouts y demoras sin cota

Un timeout largo hace esperar mucho al usuario antes de declarar la falla. Uno corto declara muerto a un nodo que solo estaba lento. Declarar muerto de más cuesta: si el nodo estaba a mitad de una acción (enviar un correo) y otro la retoma, la acción ocurre dos veces. Además, su carga pasa a los demás. Si ya estaban cargados, la falla se propaga en cascada. En el extremo, todos se declaran muertos entre sí.

Si la red garantizara una demora máxima *d* y el servidor un tiempo máximo *r*, el timeout correcto sería 2*d* + *r*. Ninguna de las dos garantías existe. La red asíncrona tiene demora sin cota (*unbounded delay*) y el servidor no garantiza su tiempo de respuesta. Para detectar fallas no alcanza con que la red sea rápida casi siempre: con un timeout bajo, un pico pasajero basta para desbalancear el sistema.

La variación de la demora sale casi siempre de colas:

- Varios emisores hacia un mismo destino llenan la cola del switch (congestión). Si se llena, el switch descarta el paquete, aunque la red esté sana.
- Si las CPU del destino están ocupadas, el sistema operativo encola la petición.
- Una VM se pausa decenas de milisegundos mientras otra usa el núcleo, y lo que llega espera.
- TCP limita su propio ritmo de envío (*backpressure*), y eso encola en el emisor.
- TCP retransmite lo perdido tras su propio timeout: la aplicación no ve la pérdida, sí la demora.

Las colas crecen rápido cerca del máximo de capacidad. En la nube, un vecino ruidoso (*noisy neighbor*), como un proceso por lotes que satura los enlaces, cambia la demora sin que se vea. El libro menciona de pasada que la voz sobre IP usa UDP: un dato que llega tarde ya no sirve, y el reintento lo hace la persona ("¿me repites?").

Cómo se elige: midiendo la distribución del tiempo de ida y vuelta durante un período largo y en muchas máquinas, y pesando detectar tarde contra declarar muerto de más. Mejor aún, el sistema ajusta el timeout solo, midiendo los tiempos y su variación (*jitter*). Eso hace el detector *Phi Accrual*, que usan Akka y Cassandra, y el timeout de retransmisión de TCP.

| Idea del capítulo | En el arnés |
| --- | --- |
| No hay un valor correcto: se mide. | La constante del timeout dice su origen: un percentil medido en el entorno, o el presupuesto del AC. Los ejemplos de [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) son punto de partida, no el valor. |
| Declarar muerto de más duplica acciones. | La acción que otro puede retomar es idempotente o lleva fencing token. |
| Declarar muerto de más carga a quien ya está saturado. | Reintento con tope y espera, y cortacircuito: dueño `servicios`. El reintento no tapa la lentitud. |
| La demora crece cerca de la capacidad. | Un AC de tiempo se mide con carga, no en vacío. |

#### Redes síncronas frente a asíncronas

La telefonía fija reserva un circuito: un ancho de banda fijo en toda la ruta mientras dura la llamada. En una red ISDN, 4000 tramas por segundo, y la llamada recibe 16 bits por trama y por sentido: 16 bits cada 250 microsegundos. Sin colas, la demora máxima es fija (*bounded delay*). Ethernet e IP conmutan paquetes. Están hechos para tráfico a ráfagas (una página, un correo, un archivo) que no pide un ancho fijo, solo terminar rápido. Un circuito para un archivo obliga a adivinar el ancho: poco es lento, mucho no se puede reservar. TCP se adapta a lo disponible. Hay híbridos (ATM, InfiniBand), y con calidad de servicio y control de admisión se puede emular un circuito o acotar la demora en términos estadísticos.

Un cable que lleva 10 000 llamadas reparte estático: una llamada sola conserva su porción aunque el resto esté vacío. Internet reparte dinámico: usa mejor el cable, a cambio de colas. Lo mismo pasa con las CPU y las VM. Con recursos dedicados se puede garantizar latencia, y cuesta más. La demora variable no es una ley natural: es una decisión de costo. Las nubes, los centros de datos compartidos e internet no ofrecían esa calidad de servicio en 2017. Hay que suponer congestión y demora sin cota.

En el arnés: los stacks corren en nube y red compartida. El modelo por defecto es asíncrono. Un diseño que necesita latencia garantizada lo pide en el PRD y paga recursos dedicados. No lo supone.

### Relojes no confiables

El reloj se usa para dos cosas. Medir duraciones: si venció el timeout, el percentil 99, las consultas por segundo, cuánto estuvo el usuario. Y fijar puntos en el tiempo: cuándo se publicó algo, cuándo sale el recordatorio, cuándo vence el cache, la hora de una línea del log. Cada máquina tiene su reloj de cuarzo, que adelanta o atrasa. NTP lo corrige contra servidores que toman la hora de una fuente más precisa, como un receptor GPS.

#### Reloj de hora del día frente a reloj monotónico

| | Hora del día (*time-of-day*, *wall-clock*) | Monotónico (*monotonic*) |
| --- | --- | --- |
| Qué da | Fecha y hora: segundos desde el epoch, sin contar segundos intercalares. | Un número que solo avanza. Su valor absoluto no significa nada. |
| Ejemplos del libro | `clock_gettime(CLOCK_REALTIME)`, `System.currentTimeMillis()` | `clock_gettime(CLOCK_MONOTONIC)`, `System.nanoTime()` |
| Riesgo | NTP puede reponerlo de golpe hacia atrás. Resolución gruesa en sistemas viejos (pasos de 10 ms en Windows antiguos). | No se compara entre máquinas. Con varios sockets de CPU, su garantía se toma con cautela. |
| Sirve para | Puntos en el tiempo. | Duraciones: timeouts y tiempos de respuesta. |

NTP puede acelerar o frenar el monotónico hasta un 0,05 % (*slewing*). No puede hacerlo saltar. Su resolución suele ser de microsegundos o menos.

En el arnés, las equivalencias del stack (no son del libro): en Go, `time.Now()` lleva una lectura monotónica y `time.Since` la usa, pero se pierde al serializar o al pasar por `UTC()`. En Java y Spring, `System.nanoTime()`; `Instant.now()` es de pared. En .NET, `Stopwatch`; `DateTime.UtcNow` es de pared. En Node, NestJS y Angular, `performance.now()`; `Date.now()` es de pared. En Python, `time.monotonic()`; `time.time()` es de pared.

#### Sincronización y precisión

Lo que el libro enumera:

- El cuarzo deriva según la temperatura. Google asume 200 ppm para sus servidores: 6 ms con resincronización cada 30 s, 17 s con una al día.
- Si el reloj se aleja mucho del servidor NTP, puede negarse a sincronizar o reponerse de golpe. La hora retrocede o salta.
- Un nodo aislado de NTP por un firewall puede pasar un tiempo sin que nadie lo note.
- NTP no supera la demora de la red. Un experimento por internet logró 35 ms de error mínimo, con picos de cerca de un segundo. Con demoras grandes, el cliente puede rendirse.
- Hay servidores NTP equivocados por horas. Los clientes consultan varios y descartan al atípico.
- El segundo intercalar hace minutos de 59 o 61 segundos, y ha tumbado sistemas grandes. Una salida es repartir el ajuste a lo largo de un día (*smearing*).
- En una VM el reloj es virtual. La VM pausada ve que el reloj salta hacia adelante.
- En un dispositivo que no controlas, el usuario cambia la hora a propósito, por ejemplo para burlar límites de un juego.
- Con inversión se logra mucha precisión. El borrador de MiFID II pedía a los fondos de alta frecuencia sincronizar a 100 µs de UTC, con GPS, PTP y monitoreo.

#### Confiar en relojes sincronizados

Un día puede no tener 86 400 segundos. El reloj de pared retrocede. Dos nodos discrepan. Lo grave es que un reloj malo no se nota: una CPU rota falla a la vista, un reloj que deriva deja todo "funcionando" y pierde datos en silencio. Si el software depende de relojes sincronizados, hay que vigilar el desfase de cada máquina y sacar del clúster a la que se aleja demasiado.

#### Ordenar eventos con timestamps

El ejemplo del libro: replicación multi-leader con menos de 3 ms de desfase entre nodos. El cliente A escribe x = 1 con hora 42,004 s. El cliente B incrementa después a x = 2, con hora 42,003 s. El nodo que recibe las dos réplicas se queda con x = 1 y descarta el incremento. Esa regla es *last write wins* (LWW), común en replicación multi-leader y sin líder (el libro nombra Cassandra y Riak). Poner la hora en el cliente no cambia nada.

Lo que falla con LWW:

- Escrituras que desaparecen sin error: un nodo con reloj atrasado no puede pisar lo que escribió uno adelantado hasta que pase el desfase.
- No distingue escrituras en secuencia de escrituras concurrentes. Hace falta seguir la causalidad (*version vectors*, `ddia-05-replicacion`).
- Con resolución de milisegundos, dos nodos generan la misma hora. Desempatar al azar también puede romper la causalidad.

Ni con NTP fino: un paquete enviado a los 100 ms puede llegar a los 99 ms según el reloj del receptor. Para ordenar bien, el reloj tendría que ser mucho más preciso que la demora de red que intenta medir. La alternativa segura son los relojes lógicos: contadores que dicen qué pasó antes, no qué hora es.

| Idea del capítulo | En el arnés |
| --- | --- |
| LWW con reloj de pared pierde escrituras sin avisar. | Una entidad que dos escritores tocan usa `version` (OCC de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md)). Pisar "por el más nuevo" sin `version` es el mayor de `datos`. |
| El orden lo da un contador. | Se ordena por `version`, por secuencia de la base o por offset de la cola. `created_at` es para mostrar y auditar. |
| La hora del cliente no arregla nada. | La hora de negocio la pone el servidor (regla 10). |

#### Las lecturas del reloj tienen un intervalo de confianza

Leer con resolución de microsegundos no da precisión de microsegundos. Con NTP en la red local cada minuto, la deriva igual llega a varios milisegundos. Por internet, lo mejor son decenas de milisegundos, con picos de más de 100 ms. Una lectura es un rango, no un punto: "95 % de confianza de que son entre 10,3 y 10,5 s". El error suma la deriva desde la última sincronización, el error del servidor y la ida y vuelta. Casi ningún sistema lo expone: `clock_gettime()` no dice si el error es de 5 ms o de 5 años. La excepción que cita el libro es TrueTime de Spanner, que devuelve `[earliest, latest]`.

#### Relojes sincronizados para snapshots globales

*Snapshot isolation* necesita un identificador de transacción que crezca y respete la causalidad. En una máquina basta un contador. Repartido entre particiones y centros de datos, generarlo exige coordinación y se vuelve cuello de botella. Un generador distribuido como Snowflake da identificadores casi crecientes, sin garantizar orden causal. Spanner usa el intervalo de TrueTime: si dos intervalos no se solapan, el orden es seguro. Antes de confirmar una transacción, espera el ancho del intervalo. Para que la espera sea corta, pone GPS o reloj atómico en cada centro de datos: unos 7 ms. En 2017 el libro dice que la idea no había llegado a bases de uso general fuera de Google. En el arnés (idea propia, en la línea de la nota sobre Snowflake): un identificador ordenado por tiempo generado en varias máquinas (UUIDv7, ULID) sirve como clave y para el índice. No decide qué pasó antes.

### Pausas de proceso

Un *lease* es un lock con vencimiento. El líder lo renueva antes de que venza y, mientras lo tiene, acepta escrituras. El libro muestra un bucle que renueva si quedan menos de 10 s y luego procesa la petición. Tiene dos fallas. La expiración la fijó otra máquina y se compara con el reloj local: depende de relojes sincronizados. Y aun con el monotónico local, supone que entre el chequeo y el proceso pasa poco tiempo.

```text
si lease.vence_en - ahora() > 10 s:      <- vence_en lo fijó otra máquina
    ...el hilo se detiene 15 s aquí...
    procesar(peticion)                    <- el lease ya es de otro nodo
```

Las causas de una pausa larga que lista el libro:

- El GC que detiene todo (*stop-the-world*), a veces por minutos. Aun los GC llamados concurrentes paran de vez en cuando.
- La VM suspendida y reanudada, o migrada en vivo: la pausa dura lo que sea.
- La laptop que se cierra.
- El cambio de contexto del sistema operativo o del hipervisor (*steal time*). Con carga, la espera crece.
- La E/S síncrona de disco, a veces escondida (Java carga clases cuando las usa por primera vez). Si el disco es de red, suma la demora de red.
- El *swapping*, que en el extremo deja al sistema solo moviendo páginas. Por eso muchos servidores lo desactivan.
- Un `SIGSTOP` enviado por error.

Es el problema del código multihilo, sin sus herramientas: en una máquina hay mutex, semáforos y contadores atómicos; en un sistema distribuido no hay memoria compartida. Un nodo tiene que suponer que se puede pausar en cualquier línea, que los demás lo darán por muerto y que al volver no sabrá que durmió.

#### Garantías de tiempo de respuesta

Un sistema de tiempo real estricto (el airbag de un auto) tiene un plazo que no puede incumplir. Eso exige un sistema operativo de tiempo real, el peor tiempo de cada función documentado, memoria dinámica restringida y mucha prueba. Es caro y limita lenguajes y librerías. Tiempo real no es alto rendimiento: suele procesar menos. Para sistemas de datos del lado servidor no es económico, y hay que convivir con pausas y relojes inestables.

#### Limitar el impacto del GC

Una idea es tratar el GC como una parada planificada: el runtime avisa, el resto deja de mandarle peticiones, el nodo termina las que tiene y recolecta sin nadie esperando. Baja los percentiles altos; el libro cita sistemas de trading que lo usan. Otra variante recolecta solo objetos de vida corta y reinicia cada proceso antes de que acumule los de vida larga, de a uno, como una actualización gradual. Reducen el impacto. No eliminan las pausas.

| Idea del capítulo | En el arnés |
| --- | --- |
| Una pausa cabe en cualquier línea. | Ningún "compruebo y después actúo" con un lease. El chequeo va en el recurso (regla 13). |
| El nodo pausado no sabe que durmió. | Al volver, el recurso rechaza su escritura por token o por `version`. No depende de que él se dé cuenta. |
| Tiempo real no es para servidores. | Un AC de tiempo se expresa como percentil, no como "siempre menos de X ms". |

### Conocimiento, verdad y mentiras

Un nodo no sabe nada con certeza. Adivina por los mensajes que recibe o que no recibe, y no distingue una falla de red de una falla del otro nodo. Lo que sí se puede hacer es declarar el modelo del sistema (*system model*) y diseñar algoritmos que sean correctos dentro de él.

#### La verdad la define la mayoría

Tres escenarios del libro. Un nodo recibe todo pero nada de lo que envía llega (falla asimétrica): los demás lo declaran muerto aunque funciona. El mismo nodo nota que no le confirman nada, y aun así no puede evitarlo. Un nodo queda un minuto en una pausa de GC: lo declaran muerto y vuelve como si nada, sin saber que pasó un minuto. Moraleja: un nodo no puede confiar en su propio juicio.

Por eso las decisiones se toman por *quorum*, casi siempre mayoría absoluta. Con 3 nodos se tolera 1 caído; con 5, 2. Es seguro porque no puede haber dos mayorías a la vez. Si la mayoría declara muerto a un nodo, ese nodo tiene que bajarse aunque se sienta vivo. El detalle es del capítulo 9.

#### El líder y el lock

Muchas veces el sistema necesita que algo sea único: un líder por partición (para evitar *split brain*), un dueño por lock, un usuario por nombre. Que un nodo se crea "el elegido" no significa que la mayoría opine igual. El caso del libro, que HBase sufrió de verdad: un cliente toma un lease para escribir un archivo y se pausa. El lease vence. Otro cliente toma el lease y escribe. El primero vuelve, cree que su lease sigue vigente, escribe también, y el archivo se corrompe.

#### Fencing tokens

Cada vez que el servicio de locks concede un lock o un lease, entrega un número que crece con cada concesión: el *fencing token*. Cada escritura al recurso lleva su token. El recurso recuerda el mayor que procesó y rechaza los menores. En el ejemplo del libro, el cliente 1 recibe 33 y se pausa; el cliente 2 recibe 34 y escribe; el cliente 1 vuelve con 33 y el almacenamiento lo rechaza. Con ZooKeeper, `zxid` o `cversion` sirven de token.

El recurso tiene que comprobar el token él mismo: no basta con que el cliente revise su lock. Si el recurso no entiende tokens, a veces se puede rodear (en un almacenamiento de archivos, el token va en el nombre). Comprobar en el servidor es sano: un servicio no debe suponer que sus clientes se portan bien.

En el arnés, con PostgreSQL como recurso, la guarda es una escritura condicional:

```sql
-- $2 sale de una secuencia o del servicio de locks
UPDATE reserva
   SET estado = $1, ultimo_token = $2
 WHERE id = $3
   AND ultimo_token < $2;
-- 0 filas: un dueño más nuevo ya escribió; este aborta y no reintenta
```

| Mecanismo (ejemplos del arnés) | ¿Protege la escritura? |
| --- | --- |
| Lock en un cache con vencimiento (por ejemplo `SET NX` con TTL en Redis), sin token | No. Un dueño pausado escribe después de que venció. |
| Lock de la base y escritura en la misma transacción (`SELECT ... FOR UPDATE`, `pg_advisory_xact_lock`) | Sí, para lo que se escribe en esa base: si la sesión muere, la transacción se deshace. A cambio, la pausa del dueño frena a los demás. No protege lo que sale de la base. |
| `UPDATE ... WHERE version = :leida` | Sí. La `version` cumple el papel del token dentro del recurso. |
| Lease con fencing token que el recurso comprueba | Sí. Es la técnica del capítulo. |
| `FOR UPDATE SKIP LOCKED` en el relay del Outbox | Reparte trabajo entre réplicas. Si el relay publica y cae antes de marcar, otro publica de nuevo: el consumidor deduplica. |

#### Fallas bizantinas

El token frena al nodo que se equivoca sin querer. No frena al que miente: uno malicioso manda un token falso. El libro supone nodos poco confiables pero honestos. Un nodo que miente (dice haber recibido lo que no recibió) comete una falla bizantina (*Byzantine fault*). Acordar en ese entorno es el problema de los generales bizantinos de Lamport, que generaliza el de los dos generales. El nombre se eligió para no ofender a ningún lector; a Lamport le desaconsejaron "generales albaneses".

Importa en dos casos que da el libro: el aeroespacial, donde la radiación corrompe memoria, y varias organizaciones que no confían entre sí, como Bitcoin y otras blockchains. En un centro de datos propio no suele importar: los protocolos bizantinos son complejos y caros. La mayoría exige más de dos tercios de nodos sanos (con 4 nodos, falla a lo sumo 1). Contra un bug del mismo software en todos los nodos no sirven: harían falta cuatro implementaciones independientes. Contra un atacante tampoco: quien compromete un nodo suele poder con todos. La defensa sigue siendo autenticación, control de acceso, cifrado y firewall.

La aplicación web sí recibe clientes arbitrarios o maliciosos: el navegador está en manos del usuario. No se usa un protocolo bizantino. El servidor es la autoridad, con validación, saneamiento y escape de la salida contra inyección SQL y XSS. Ese tema es de [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md).

#### Mentiras débiles

Protecciones baratas, que no resisten a un adversario pero suben la confiabilidad:

- Un paquete corrupto a veces escapa al checksum de TCP o UDP. Un checksum en el protocolo de la aplicación lo detecta.
- La entrada pública se valida: rango razonable y tamaño máximo de cadena, para que una asignación enorme no tumbe el servicio. Un servicio interno puede chequear menos, pero un chequeo básico al parsear conviene.
- NTP con varios servidores: el cliente descarta al que no coincide con la mayoría.

#### Modelo del sistema y realidad

| Modelo | Qué supone | Lectura en el arnés |
| --- | --- | --- |
| Síncrono | Demora de red, pausas y error de reloj acotados. | No es realista. Un diseño que lo supone sin decirlo es un riesgo. |
| Parcialmente síncrono | Casi siempre acotados; a veces no, y entonces sin límite. | El modelo por defecto del SDD. |
| Asíncrono | Ninguna suposición de tiempo: ni reloj ni timeouts. | Muy restrictivo. No se usa en features. |
| *Crash-stop* | El nodo cae y no vuelve. | Demasiado optimista para servicios con disco. |
| *Crash-recovery* | El nodo cae y puede volver. El disco sobrevive; la memoria no. | El modelo por defecto: lo que importa se confirma en disco antes de responder. |
| Bizantino | El nodo hace cualquier cosa, incluso engañar. | Solo el cliente del usuario; lo cubre `seguridad`. |

El libro concluye que el modelo más útil para sistemas reales es el parcialmente síncrono con *crash-recovery*.

#### Seguridad y vivacidad

Un algoritmo es correcto si cumple sus propiedades. El generador de fencing tokens debería cumplir tres: unicidad (dos pedidos nunca reciben el mismo token), secuencia monótona (el pedido que terminó antes recibe el menor) y disponibilidad (un nodo que pide y no cae recibe respuesta). Las dos primeras son de seguridad (*safety*). La tercera es de vivacidad (*liveness*). Una pista: la vivacidad suele decir "eventualmente", y la consistencia eventual es una propiedad de vivacidad.

Una violación de seguridad ocurre en un momento que se puede señalar, y el daño no se deshace. Una propiedad de vivacidad puede no cumplirse ahora y cumplirse después. Por eso los algoritmos exigen seguridad siempre, aunque caigan todos los nodos. La vivacidad admite condiciones: si la mayoría vive y la red vuelve.

| Idea del capítulo | En el arnés |
| --- | --- |
| La seguridad vale en toda falla. | AC verificable en cualquier momento: "dos reintentos con la misma clave dejan un solo cobro". |
| La vivacidad admite condiciones. | AC con plazo y condición: "con la red restaurada, el evento sale en menos de N s". Sin plazo, no se puede verificar. |

#### Del modelo a la realidad

Un modelo es una simplificación. El disco que debía sobrevivir se corrompe o se borra. Un firmware no reconoce los discos al reiniciar. Un nodo que olvida lo que dijo haber guardado rompe el quorum. La implementación igual maneja lo que el modelo da por imposible, aunque sea con un mensaje y una salida que dejan el lío a una persona; el libro lo ilustra con un `printf` y un `exit(666)`. Probar correcto un algoritmo no prueba su implementación. El análisis teórico y la prueba empírica pesan lo mismo.

### Lo que deja el capítulo

- Un nodo que cojea puede ser peor que uno caído. El libro cita una tarjeta de red gigabit que bajó a 1 Kb/s por un bug del driver.
- No hay variable global ni memoria compartida entre máquinas. Los nodos no acuerdan ni la hora. Las decisiones importantes las toma un quorum.
- Si se puede evitar repartir el sistema, conviene: una sola máquina hace mucho hoy. Pero la tolerancia a fallas y la latencia baja cerca del usuario no se logran con un nodo.
- La red y el reloj no son confiables por costo, no por ley natural. Casi todos los sistemas eligen lo barato y no confiable.
- Una configuración mala desplegada en todos los nodos tumba igual al sistema.

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto (SDD) | `D-n` de repartir o no, con la opción de un nodo descartada. Modelo de fallas declarado. Por integración: qué pasa sin respuesta, tarde o dos veces. `D-n` para todo lo que dependa de relojes sincronizados o de un lock distribuido. `## Riesgos` con seguridad y vivacidad separadas. |
| Implementer | Timeout con origen. Reintento con tope y con la misma clave. Monotónico para duraciones. Orden por contador, no por reloj. Lock con guarda en el recurso. Test con un fake de falla parcial. |
| Revisor (vía `ddia-revision`) | Fila `datos`: reintento sin idempotencia y escritura concurrente sin guarda en el recurso, con la severidad del registro. Timeout faltante en la fila `servicios`. El resto, menor. |

### Conflictos cerrados

* Timeouts "agresivos" con valores de ejemplo en `microservicios-sam-newman.md` frente a "no hay valor correcto: se mide". La norma `servicios` manda en que el timeout exista y sea explícito. El valor sale de la medición. El ejemplo es punto de partida.
* Reloj de pared "bien sincronizado" frente a un contador para ordenar. Gana el contador. NTP no baja el error por debajo de la demora de red.
* LWW como resolución por defecto frente a OCC con `version`. Gana `version` para lo que no puede perder escrituras. LWW queda para datos donde perder una escritura no importa, con la decisión escrita.
* Lock distribuido con vencimiento frente a fencing token. Sin token o condición en el recurso, no protege. El arnés prefiere la base como árbitro.
* Tolerancia bizantina frente al servidor como autoridad. Gana el servidor como autoridad, con las defensas de `seguridad`. Lo bizantino no aplica a sistemas de una sola organización.
* Vencimiento fijo de la clave de idempotencia frente a la petición que llega tarde. La retención cubre la ventana más larga de reintento y de entrega demorada. Si no la cubre, el AC dice qué pasa después.
* Estado `in_progress` sin vencimiento frente a un dueño que se pausa o muere. Cerrado en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (sección 3) con DDIA: el `in_progress` es un lease con `locked_until`, vence, y el dueño que vuelve tarde no pisa la respuesta de otro porque su escritura final es condicional.
