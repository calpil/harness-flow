---
name: ddia-01-confiable-escalable-mantenible
description: "Usar en harness-flow al redactar el PRD o el SDD (rol producto) y al escribir el spec (rol leader), antes de sellarlos: que fallas de hardware, software y humanas se toleran, con que parametros de carga, que tiempo de respuesta en percentiles (p50, p99) medido en el cliente, y como se opera y evoluciona el sistema. Designing Data-Intensive Applications (Kleppmann), capitulo 1."
---

# Sistemas confiables, escalables y mantenibles (DDIA, cap. 1)

Esta skill decide qué promete un sistema de datos antes de construirlo: ante qué fallas sigue funcionando, con qué carga, en qué tiempo de respuesta y cómo se opera y se cambia. La usa el rol producto al redactar el PRD y el SDD, y el leader al escribir los AC del spec. El revisor la lee cuando el acta marca la norma `datos`. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: producto (PRD y SDD) y leader (spec), antes de sellar el documento.

Disparadores:

- Vas a escribir un `O-n` que promete tiempo de respuesta, disponibilidad, volumen o crecimiento.
- Vas a describir en el SDD la carga esperada: qué operaciones, cuántas por segundo, con qué pico y con qué reparto.
- Vas a escribir una `D-n` que elige entre una máquina más grande y varias máquinas, entre calcular al escribir y calcular al leer, o entre escalar a mano y escalar solo.
- Vas a llenar `## Riesgos` del SDD o del spec: qué falla se tolera y cuál se acepta.
- Vas a escribir un AC que pide rendimiento, o un AC que dice "rápido", "en tiempo real", "escalable" o "siempre disponible".
- La feature agrega una tarea que un operador hace a mano: un cambio de configuración, un reproceso, una migración, un interruptor.
- Eres el revisor y el acta marca `datos | si`.

Con `datos | si` en el acta, `gate.py revision` la exige leída en la feature. Basta `normas.py --ref ddia-01-confiable-escalable-mantenible --seccion checklist --feature <id>`.

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Orden de magnitud de N, consultas N+1, índice y estructura de datos | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Cómo se afina el código y cómo se mide antes y después | Skill `code-complete-refactor-y-rendimiento` |
| Timeouts, circuit breaker, bulkhead y fallas en cascada entre servicios | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Outbox, Idempotency-Key, OCC con `version`, Expand-Contract, "sin Kafka salvo volumen real" | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| Acceso no autorizado y abuso | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Módulo profundo y complejidad de una interfaz | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), norma `diseno` |
| Manejo de errores y barricada | Skills `code-complete-*`, norma `construccion` |
| No-objetivos, métricas de impacto, design docs | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) |
| Lista de sanidad de los requisitos del PRD | Skill `code-complete-prerrequisitos` |
| Modelo de datos y lenguaje de consulta | `ddia-02-modelos-de-datos` |
| Motor de almacenamiento e índices | `ddia-03-almacenamiento-e-indices` |
| Despliegue con dos versiones vivas (*rolling upgrade*) | `ddia-04-codificacion-y-evolucion` |
| Réplicas y conmutación por falla | `ddia-05-replicacion` |
| Partición, carga desigual entre nodos, rebalanceo | `ddia-06-particionado` |
| Red no confiable, relojes y pausas | `ddia-08-problemas-distribuidos` |
| Recalcular datos derivados; caché e índice en sincronía con la base | `ddia-10-procesamiento-por-lotes`, `ddia-12-datos-derivados-y-correccion` |
| Lectura del diff con la norma `datos` | `ddia-revision` |

## Reglas del paso

1. Escribe cada promesa no funcional como un número que un tercero puede medir. "Rápido", "escalable", "confiable" y "alta disponibilidad" no entran solos a un `O-n` ni a un AC. (cap. 1)
2. Describe la carga de hoy antes de discutir el crecimiento. El SDD da los parámetros de carga: la tasa de cada operación principal en promedio y en pico, la relación entre lecturas y escrituras, y el volumen de datos. (cap. 1)
3. Si el costo de una operación depende de un reparto desigual (usuarios por cuenta, ítems por pedido, destinatarios por aviso), el SDD da ese reparto: el valor típico y el caso más grande. (cap. 1)
4. Decide en una `D-n` dónde se hace el trabajo: al escribir (precalcular) o al leer (calcular a pedido). La decisión cita la relación lectura/escritura y el reparto, y dice qué casos extremos van por otro camino. (cap. 1)
5. Escribe el tiempo de respuesta como percentil con umbral: p50 para la espera típica; p95, p99 o p999 para la cola. Nunca el promedio. (cap. 1)
6. Un AC que pide rendimiento nombra seis cosas: la operación de punta a punta, el percentil, el umbral, la carga, el punto de medición y el comando. (cap. 1)
7. Mide el tiempo de respuesta del lado de quien llama, no dentro del servicio. Así entran la red y la espera en cola. (cap. 1)
8. Genera la carga de la prueba a tasa fija, sin esperar la respuesta anterior para mandar la siguiente. Una prueba que espera acorta la cola y mide de menos. (cap. 1)
9. Si una petición del usuario espera varias llamadas internas, fija el presupuesto de cada llamada en un percentil más alto que el del usuario. La llamada más lenta decide la respuesta. (cap. 1)
10. No promedies percentiles entre instancias ni entre ventanas de tiempo. Suma los histogramas y calcula el percentil sobre el total. (cap. 1)
11. Para cada falla que el sistema tolera, el SDD dice cuál es (disco, máquina, dependencia lenta, dato que rompe, error de operador) y qué impide que el usuario la vea. Lo que no se tolera va a `## Riesgos`, aceptado por escrito. (cap. 1)
12. Si el SDD dice que tolera una falla, un AC o un test la provoca: la dependencia que no responde, el proceso que muere a mitad, la entrada que rompe. (cap. 1)
13. Si el sistema promete un invariante que se puede contar (lo que entra es igual a lo que sale, el saldo cuadra), deja un chequeo en marcha que lo compare y avise. (cap. 1)
14. Diseña para el error humano: cada cambio de configuración o de datos tiene vuelta atrás rápida, el código nuevo sale de a poco o detrás de un interruptor, y existe una forma de recalcular lo derivado. (cap. 1)
15. Mantén la base con estado en un nodo y crece en vertical mientras el costo o la disponibilidad no obliguen a repartirla. La `D-n` dice qué número de carga cambiaría la decisión. (cap. 1)
16. No diseñes para una carga que nadie midió. La arquitectura se apoya en los parámetros de carga del SDD. Si se espera crecer diez veces, el SDD dice en qué punto se revisa el diseño. (cap. 1)
17. El SDD dice cómo se opera: qué métricas expone el sistema, qué máquina se puede sacar sin parar el servicio, y qué pasa con cada acción manual ("si hago X, pasa Y"). (cap. 1)
18. Una capa o una abstracción nueva entra en una `D-n` solo si quita complejidad que no viene del problema. Si solo agrega forma, se descarta. (cap. 1)

## Checklist

Úsala sobre el PRD, el SDD o el spec antes de pedir el sí. El revisor la usa sobre el spec y el diff. Lo que encuentre va a `## Observaciones` como menor, salvo que caiga en otra norma: entonces lleva la severidad de esa norma.

### Promesas en el PRD (cap. 1)

- [ ] ¿Cada `O-n` que habla de tiempo, volumen o disponibilidad trae un número y una forma de medirlo?
- [ ] ¿El tiempo prometido es un percentil con umbral ("el 99 % en menos de 800 ms"), y no un promedio ni un "siempre"?
- [ ] ¿La promesa dice con qué carga vale: tasa de pico y volumen de datos?
- [ ] ¿Queda claro si el número es un objetivo interno (SLO) o un compromiso con un cliente (SLA)? Si no hay contrato, ¿el PRD no lo inventa?
- [ ] Si se recorta confiabilidad a propósito (prototipo, margen estrecho), ¿queda escrito como `NO-n`?
- [ ] ¿El PRD dice qué pierde el usuario si el dato se corrompe o se pierde, y cómo lo recupera?

### Carga en el SDD (cap. 1)

- [ ] ¿El SDD nombra las operaciones principales con su tasa promedio y de pico, y dice de dónde sale cada número?
- [ ] ¿Da la relación entre lecturas y escrituras, y el volumen de datos?
- [ ] ¿Hay un reparto desigual que manda en el costo (*fan-out*, cliente grande)? ¿Están su valor típico y su extremo?
- [ ] ¿La `D-n` que elige calcular al escribir o al leer cita esos números y trae `Descartada:`?
- [ ] ¿El caso extremo (la cuenta enorme) tiene su camino, o la `D-n` dice por qué no hace falta?
- [ ] ¿La clasificación de la carga (OLTP, OLAP, streaming) va con números, y no en lugar de ellos?

### Rendimiento en el AC (cap. 1)

- [ ] ¿Cada AC de rendimiento dice operación, percentil, umbral, carga, punto de medición y comando?
- [ ] ¿La operación es la que espera el usuario, de punta a punta, y no una rutina interna?
- [ ] ¿Se mide en el cliente o en la costura pública, y no con un temporizador dentro del handler?
- [ ] ¿El generador de carga manda a tasa fija, sin esperar cada respuesta?
- [ ] ¿La corrida tiene muestras de sobra para el percentil pedido?
- [ ] Si la petición espera varias llamadas internas, ¿cada una tiene su presupuesto en un percentil más alto?
- [ ] ¿La `## Medicion` de la evidencia da el mismo percentil del AC antes y después, con la misma carga y el mismo comando?

### Fallas (cap. 1)

- [ ] ¿El SDD separa fallas de hardware, de software y humanas, y dice cuáles se toleran?
- [ ] ¿Cada falla tolerada tiene el mecanismo que impide que llegue al usuario?
- [ ] ¿Está pensada la pérdida de una máquina entera, y no solo la de un disco?
- [ ] ¿Las fallas que golpean a todas las instancias a la vez tienen respuesta: el dato que las tumba, el proceso que se come la memoria, la dependencia lenta, la cascada?
- [ ] ¿Cada dependencia lenta tiene timeout y un camino degradado? (detalle y severidad: norma `servicios`)
- [ ] ¿Hay un AC o un test que provoca la falla que el SDD dice tolerar?
- [ ] ¿El invariante que se puede contar tiene un chequeo en marcha que avisa?
- [ ] ¿Lo que no se tolera está en `## Riesgos`, aceptado?

### Error humano y operación (cap. 1)

- [ ] ¿Cada acción manual nueva tiene vuelta atrás rápida?
- [ ] ¿El código nuevo puede salir a una parte de los usuarios o detrás de un interruptor?
- [ ] ¿Hay forma de recalcular los datos derivados si el cálculo estaba mal?
- [ ] ¿Existe un entorno no productivo para probar con datos de forma y volumen reales, sin datos personales reales?
- [ ] ¿El sistema expone, por operación, la tasa de errores y los percentiles de tiempo?
- [ ] ¿El valor por defecto es seguro, y el operador lo puede cambiar cuando hace falta?

### Escalar, simplificar y evolucionar (cap. 1)

- [ ] ¿La `D-n` de escala dice vertical u horizontal, y qué número de carga la haría cambiar?
- [ ] ¿Lo que se reparte entre máquinas es sin estado? Si la base se reparte, ¿el costo o la disponibilidad lo obligan?
- [ ] ¿El escalado automático se justifica con una carga impredecible, o basta el manual?
- [ ] ¿Cada capa nueva quita complejidad accidental, o solo agrega forma?
- [ ] ¿El caché o el índice aparte tienen escrito en el SDD quién los mantiene en sincronía con la base?
- [ ] ¿La `D-n` de dónde se calcula se puede cambiar después sin parar el sistema?

### En el diff (cap. 1)

- [ ] ¿La métrica de duración nueva es un histograma, y no solo un promedio o un contador?
- [ ] ¿Algún código promedia percentiles de varias instancias o de varias ventanas?
- [ ] ¿El test de carga del AC espera cada respuesta antes de mandar la siguiente?
- [ ] ¿El diff deja una suposición sobre el entorno sin chequeo (la dependencia siempre responde, el lote nunca pasa de N, el disco nunca se llena)?

## Capítulo 1 — Sistemas confiables, escalables y mantenibles

### La Parte I y el punto de partida

La Parte I del libro trata las ideas que valen para cualquier sistema de datos, en una máquina o en muchas. El capítulo 1 fija el vocabulario. El 2 compara modelos de datos (`ddia-02-modelos-de-datos`). El 3 baja a los motores de almacenamiento (`ddia-03-almacenamiento-e-indices`). El 4 trata la codificación y la evolución del esquema (`ddia-04-codificacion-y-evolucion`).

El capítulo parte de una observación. En muchas aplicaciones la CPU no es el límite. El límite es la cantidad de datos, su complejidad y la velocidad con que cambian. A esas aplicaciones el libro las llama intensivas en datos (*data-intensive*). Se arman con piezas estándar: una base que guarda, un caché que recuerda un resultado caro, un índice de búsqueda, un mecanismo de mensajes entre procesos y un proceso por lotes que recorre lo acumulado.

En el arnés, esas piezas son las que el SDD nombra en `## Componentes` y en `## Datos e integraciones`. La base por defecto es PostgreSQL.

### Pensar en sistemas de datos

Una base y una cola guardan datos un tiempo, pero se acceden de forma distinta. Por eso rinden distinto y se construyen distinto. El libro igual las junta bajo "sistemas de datos" por dos motivos. Primero, las fronteras se borran: hay almacenes que hacen de cola y colas con la durabilidad de una base. Segundo, una sola herramienta ya no cubre todo, y el código de la aplicación cose varias.

Ejemplo del capítulo: un caché administrado por la aplicación y un índice de búsqueda aparte de la base. Mantenerlos en sincronía con la base es trabajo del código de la aplicación. La API del servicio oculta esa costura. Quien la escribe ya no es solo quien desarrolla una aplicación: diseña un sistema de datos nuevo, con sus propias garantías. Por ejemplo, que el caché se invalide en cada escritura.

Ese diseño abre preguntas que el capítulo lista: cómo siguen correctos y completos los datos cuando algo falla por dentro; cómo se da buen rendimiento con partes degradadas; cómo se escala; cómo es una buena API. También pesan la experiencia del equipo, los sistemas heredados, el plazo, la tolerancia al riesgo y la regulación.

| Idea del capítulo | En el arnés |
| --- | --- |
| La aplicación cose varias herramientas | Cada costura es una `D-n` con su `Descartada:` |
| El sistema compuesto ofrece garantías | La garantía se escribe en el SDD: qué se mantiene en sincronía, quién lo mantiene y con qué demora |
| Escribir en la base y después en el índice o el caché | Es una doble escritura. Contra un broker o una API externa, la norma `datos` la marca bloqueante. El remedio es el Outbox de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |

El libro se concentra en tres preocupaciones. Confiabilidad: el sistema sigue haciendo lo correcto, con el rendimiento pedido, aunque falle el hardware, el software o una persona. Escalabilidad: cuando crecen los datos, el tráfico o la complejidad, hay formas razonables de absorberlo. Mantenibilidad: mucha gente distinta trabaja en el sistema con el tiempo, y todos pueden hacerlo de forma productiva.

### Confiabilidad

Lo que se espera de un software que funciona: hace lo que el usuario esperaba, tolera que el usuario se equivoque, rinde lo suficiente con la carga y el volumen previstos, y no deja entrar a quien no debe. Confiable, entonces, es seguir funcionando bien cuando algo sale mal.

El capítulo separa dos palabras. Una falla (*fault*) es un componente que se aparta de su especificación. Una caída (*failure*) es el sistema entero que deja de dar el servicio al usuario. La probabilidad de falla nunca llega a cero. Por eso se diseñan mecanismos que impiden que una falla se convierta en caída. Un sistema así es tolerante a fallas (*fault-tolerant*). Tolerar toda falla posible no es factible: se elige qué fallas se toleran.

Hay una idea que parece al revés. En un sistema tolerante a fallas conviene provocar fallas a propósito, por ejemplo matar procesos al azar. Muchos errores críticos vienen de un manejo de errores pobre (Yuan y otros, según el libro). Provocar la falla mantiene ejercitado el mecanismo que la tolera. El libro da como ejemplo el Chaos Monkey de Netflix.

Tolerar suele ser mejor que prevenir, con una excepción: cuando no hay cura. La seguridad es el caso: un dato filtrado no se puede deshacer. El libro trata sobre todo las fallas que tienen cura. La seguridad es de la norma `seguridad`.

| Término | Qué es | En el arnés |
| --- | --- | --- |
| Falla | Un componente se aparta de lo esperado | El SDD lista las que se toleran |
| Caída | El usuario se queda sin servicio | Lo que el `O-n` o el SLO prometen que no pasa |
| Tolerancia | El mecanismo que corta el paso de falla a caída | Una `D-n` y un AC o un test que provoca la falla |

#### Fallas de hardware

Los discos se rompen, la memoria se daña, se corta la luz, alguien desenchufa el cable equivocado. Con muchas máquinas, pasa todo el tiempo. El libro da un tiempo medio hasta la falla (*MTTF*) de los discos de unos 10 a 50 años. Con 10.000 discos, se espera en promedio uno roto por día.

La primera respuesta es la redundancia por componente: discos en RAID, fuentes dobles, generadores. Durante años bastó: la caída total de una máquina era rara, y restaurar un respaldo en otra máquina era aceptable para casi todas las aplicaciones. Eso cambió con más máquinas por aplicación, que suman más fallas. Además, en algunas nubes las máquinas virtuales desaparecen sin aviso (el libro cita AWS), porque la plataforma prioriza la elasticidad sobre la confiabilidad de una máquina.

Por eso el diseño se mueve hacia sistemas que toleran perder una máquina entera, con técnicas de software además del hardware redundante. La ventaja operativa: los parches se aplican a un nodo por vez, sin parar todo (*rolling upgrade*, capítulo 4, `ddia-04-codificacion-y-evolucion`).

En el arnés: la instancia del servicio es desechable. El estado vive en la base, no en la memoria del proceso. El SDD dice qué pasa si la instancia muere a mitad de una petición. Si quien llama reintenta, la mutación es idempotente (norma `datos`).

#### Errores de software

Las fallas de hardware suelen ser al azar e independientes. Los errores de software son sistemáticos: golpean a todos los nodos a la vez y por eso causan más caídas. El capítulo da cuatro formas:

| Forma | Caso del libro | En el arnés |
| --- | --- | --- |
| Una entrada mala tumba todas las instancias | El segundo intercalar del 30 de junio de 2012 colgó a la vez muchas aplicaciones por un error del kernel de Linux | Barricada en el puerto (skills `code-complete-*`) y un test con el dato malo |
| Un proceso se come un recurso compartido | CPU, memoria, disco o red | Límite de tamaño de lote y de memoria por operación. El costo del recorrido es de CLRS |
| Una dependencia se pone lenta, no responde o devuelve basura | — | Timeout y camino degradado (norma `servicios`) |
| Fallas en cascada | Una falla chica dispara otra, y esa otra más | Bulkhead y circuit breaker (norma `servicios`) |

Estos errores duermen hasta que una circunstancia rara los despierta. Entonces se ve que el software suponía algo del entorno que casi siempre era cierto y dejó de serlo. No hay remedio rápido. Ayudan muchas cosas chicas: pensar los supuestos y las interacciones, probar a fondo, aislar procesos, dejar que un proceso caiga y se reinicie, y medir y vigilar en producción.

Un recurso del capítulo es barato y fuerte. Si el sistema promete una garantía que se puede contar, se chequea solo mientras corre y avisa si no cuadra. El ejemplo del libro: en una cola, los mensajes que entran son los que salen. En el arnés: el total cobrado contra el total de cobros confirmados, el stock contra las reservas, los eventos del outbox pendientes contra su edad.

#### Errores humanos

Las personas diseñan, construyen y operan los sistemas, y se equivocan. Un estudio de servicios grandes de internet que el libro cita (Oppenheimer, Ganapathi y Patterson) encontró que los errores de configuración de los operadores eran la primera causa de caídas. Las fallas de hardware aparecían solo en el 10 % a 25 % de las caídas.

El capítulo combina varias defensas:

| Defensa | En el arnés |
| --- | --- |
| Interfaces que facilitan lo correcto y frenan lo incorrecto, sin ser tan rígidas que la gente las rodee | La API y la pantalla de administración se diseñan en el SDD. Un parámetro peligroso no queda a un clic |
| Separar donde la gente se equivoca de donde el error hace daño: un entorno de prueba completo, no productivo | Un entorno compartido de desarrollo, con datos de forma y volumen reales y sin datos personales reales (ver conflictos cerrados) |
| Probar en todos los niveles, de la unidad al sistema entero y a mano | Un AC por costura, con la costura que el spec declara |
| Recuperar rápido: revertir configuración, sacar código de a poco, recalcular datos | Interruptor por cliente (el ejemplo `O2` de la plantilla del PRD), Expand-Contract, y un reproceso (`ddia-10-procesamiento-por-lotes`) |
| Vigilancia detallada: métricas de rendimiento y tasa de errores | El SDD nombra las métricas por operación |
| Buenas prácticas de gestión y formación | Fuera del arnés, igual que fuera del libro |

#### Cuánto importa la confiabilidad

No es solo para centrales nucleares. Un error en una aplicación de negocio cuesta productividad, y riesgo legal si informa cifras mal. Una caída de una tienda en línea cuesta ventas y reputación. El libro pone un caso doméstico: una persona guarda todas las fotos de sus hijos en una aplicación, y la base se corrompe. ¿Sabría restaurar un respaldo?

A veces se sacrifica confiabilidad para bajar costo: un prototipo para un mercado sin probar, o un servicio de margen muy chico. Se puede, pero sabiendo dónde se corta.

En el arnés: el recorte consciente se escribe como `NO-n` en el PRD. El SDD ya separa los subsistemas de corrección estricta (dinero, folios, saldos) de los de robustez (feeds, analítica). En los primeros, el recorte no entra.

### Escalabilidad

Que un sistema funcione hoy no dice que funcione mañana. La causa común es más carga: de 10.000 usuarios concurrentes a 100.000, o de un millón a diez millones. Escalabilidad es la capacidad de absorber más carga. No es una etiqueta: decir "X escala" no significa nada. La pregunta útil es "si el sistema crece de esta forma, ¿qué opciones hay?".

#### Describir la carga: el caso del fan-out

Primero se describe la carga actual con pocos números: los parámetros de carga (*load parameters*). Cuáles sirven depende de la arquitectura: peticiones por segundo, relación lectura/escritura, usuarios activos a la vez, tasa de acierto del caché. A veces importa el promedio. A veces el cuello lo ponen unos pocos casos extremos.

El caso del libro es Twitter, con datos publicados en noviembre de 2012 (Krikorian, según el libro). Publicar un mensaje: 4,6 mil peticiones por segundo en promedio, más de 12 mil en el pico. Leer la línea de tiempo: 300 mil por segundo. Escribir 12 mil mensajes por segundo sería fácil. El problema es el *fan-out*: cada usuario sigue a muchos y lo siguen muchos.

| Enfoque | Qué hace | Costo |
| --- | --- | --- |
| 1. Calcular al leer | Publicar inserta en una colección global. Leer busca a quién sigue el usuario, junta sus mensajes y ordena por fecha | Cada lectura es cara. El sistema no daba abasto con las lecturas de la línea de tiempo |
| 2. Calcular al escribir | Cada usuario tiene un buzón precalculado. Publicar copia el mensaje al buzón de cada seguidor | La lectura es barata. Las lecturas son casi dos órdenes de magnitud más que las publicaciones |

El segundo enfoque tiene su precio. En promedio, cada mensaje llega a unos 75 seguidores: 4,6 mil mensajes por segundo son 345 mil escrituras por segundo en los buzones. Pero el promedio esconde el reparto. Hay cuentas con más de 30 millones de seguidores, y un mensaje suyo son más de 30 millones de escrituras. La empresa intenta entregar en menos de cinco segundos. El parámetro de carga clave resulta ser el reparto de seguidores por usuario, quizá ponderado por cuánto publica cada uno.

El final del caso: un híbrido. La mayoría se reparte al publicar. Las cuentas con muchísimos seguidores quedan fuera del reparto: sus mensajes se buscan al leer y se mezclan con el buzón. El libro vuelve sobre el caso en el capítulo 12 (`ddia-12-datos-derivados-y-correccion`).

En el arnés, el mismo razonamiento aparece con nombres del dominio. Un aviso que se entrega a cada usuario de una cuenta: casi todas tienen 4 usuarios, una tiene 40.000. Un cambio de precio que se copia a cada carrito abierto. El SDD lo deja en `## Datos e integraciones`, junto al perfil de datos, con una tabla corta:

| Parámetro | Valor | De dónde sale |
| --- | --- | --- |
| Avisos creados | 20/s promedio, 120/s pico | Métrica de producción del último mes |
| Lecturas de la bandeja por aviso creado | 50 a 1 | Registro de acceso |
| Usuarios por cuenta | p50 = 4, máximo = 40.000 | Consulta a la base |

La `D-n` cita esa tabla para elegir calcular al escribir o al leer, y dice qué hace con la cuenta de 40.000. La columna "De dónde sale" es del arnés, no del libro: separa lo medido de lo supuesto.

#### Describir el rendimiento: percentiles

Con la carga descrita, se pregunta qué pasa cuando sube. Hay dos formas: con los mismos recursos, ¿cuánto empeora el rendimiento? Y para mantener el rendimiento, ¿cuántos recursos más hacen falta? Las dos piden números.

En un proceso por lotes importa el *throughput*: registros por segundo, o cuánto tarda un trabajo sobre un volumen dado. En un sistema en línea importa el tiempo de respuesta. El libro distingue dos términos que se usan como sinónimos (siguiendo a Fowler). El tiempo de respuesta (*response time*) es lo que ve el cliente: el tiempo de servicio más la red y la espera en cola. La latencia (*latency*) es el tiempo que una petición espera a ser atendida.

La misma petición repetida tarda distinto cada vez. Por eso el tiempo de respuesta es una distribución, no un número. Las causas de la variación son muchas: un cambio de contexto, un paquete perdido y su retransmisión, una pausa del recolector de basura, un fallo de página, hasta la vibración del rack.

El promedio aritmético no dice cuántos usuarios sufrieron una demora. Los percentiles sí. Se ordenan los tiempos de menor a mayor. La mediana (p50) es el punto medio: con mediana de 200 ms, la mitad de las peticiones tarda menos y la otra mitad más. La mediana habla de una petición. Si el usuario hace varias (una sesión, una página con varios recursos), la probabilidad de que al menos una pase la mediana es mucho mayor que la mitad.

Para ver los casos malos se miran p95, p99 y p999: el umbral bajo el cual queda el 95 %, el 99 % o el 99,9 % de las peticiones. Con p95 de 1,5 segundos, 5 de cada 100 tardan 1,5 segundos o más. Los percentiles altos son la latencia de cola (*tail latency*).

Los datos del capítulo sobre por qué importa la cola:

- Amazon fija los tiempos de sus servicios internos en p999, aunque afecte a 1 de cada 1.000 peticiones. Los más lentos suelen ser los clientes con más datos, que son los que más compran.
- Amazon observó que 100 ms más de respuesta bajan las ventas un 1 % (Linden, según el libro). Otros informan que un segundo más baja un 16 % una métrica de satisfacción.
- Optimizar el percentil 99,99 le resultó a Amazon demasiado caro para lo que rendía. Los percentiles muy altos dependen de eventos al azar fuera del control propio.

Los percentiles entran en los SLO (*service level objectives*) y los SLA (*service level agreements*). El ejemplo del libro: el servicio cuenta como arriba si la mediana queda bajo 200 ms y p99 bajo 1 segundo, y debe estar arriba al menos el 99,9 % del tiempo. El libro los trata juntos y agrega que un SLA incumplido puede dar al cliente derecho a un reembolso. Separar el SLO como objetivo propio del SLA como contrato es uso corriente de la industria, no una definición del libro.

La cola tiene una causa frecuente: la espera. Un servidor atiende pocas cosas en paralelo. Unas pocas peticiones lentas retienen a las que vienen detrás, aunque esas sean rápidas. Es el bloqueo de cabeza de fila (*head-of-line blocking*). Por eso el tiempo se mide del lado del cliente. Y por eso el generador de carga de una prueba tiene que mandar peticiones sin esperar la respuesta anterior: si espera, la cola de la prueba es más corta que la real y la medición sale mejor de lo que es (Treat, según el libro).

Cómo queda un AC en el arnés:

```text
- AC-3 [costura: endpoint] [rendimiento]: Con 50 pedidos/s y 10.000 pedidos en la base,
  el p99 de POST /pedidos queda bajo 800 ms. Se mide en el cliente con carga a tasa fija.
  `verificar: <comando de carga del stack>`
```

| Así no | Así sí |
| --- | --- |
| "La API responde rápido" | "El p95 de `GET /saldo` queda bajo 300 ms con 200 consultas/s, medido en el cliente" |
| "Tiempo promedio de 150 ms" | "p50 bajo 150 ms y p99 bajo 600 ms, con la carga de pico del SDD" |
| "Toda notificación llega en menos de 5 s" | "El 99 % de las notificaciones llega en menos de 5 s con 120 avisos/s" |
| "Soporta alta carga" | "Sostiene 120 pedidos/s durante 10 minutos sin pasar el p99 de 800 ms" |

Un percentil alto necesita muestras. Con 500 peticiones, el p999 es solo la más lenta de la corrida. Un p999 creíble pide muchas más de mil peticiones (cálculo del arnés, no del libro). En la evidencia, la sección `## Medicion` da el mismo percentil que promete el AC, antes y después, con la misma carga y el mismo comando. La mediana sola no prueba un p99.

#### Percentiles en la práctica

Los percentiles altos pesan más en un servicio interno que se llama varias veces por cada petición del usuario. Aunque las llamadas vayan en paralelo, la petición espera a la más lenta. Basta una llamada lenta para que toda la petición sea lenta. Cuantas más llamadas, más peticiones del usuario salen lentas: es la amplificación de la latencia de cola (*tail latency amplification*, Dean y Barroso, según el libro).

Un cálculo propio, no del libro, lo hace concreto. Si cada llamada pasa su umbral el 1 % de las veces, con 10 llamadas independientes cerca del 9,6 % de las peticiones del usuario pasan el umbral (1 − 0,99¹⁰). Por eso la regla 9: la llamada interna tiene su presupuesto en un percentil más alto que el del usuario.

Para el tablero hay que calcular percentiles de forma continua. El libro describe una ventana móvil de los últimos 10 minutos, recalculada cada minuto. Ordenar todos los tiempos de la ventana es lo ingenuo. Hay algoritmos que aproximan bien con poca CPU y memoria: *forward decay*, *t-digest*, *HdrHistogram*. Y un aviso: promediar percentiles, para bajar la resolución o para juntar máquinas, no tiene sentido matemático. Lo correcto es sumar los histogramas (Schwartz, según el libro).

En el arnés: la métrica de duración se registra como histograma en la librería de métricas del stack (un histograma de Prometheus u OpenTelemetry, por ejemplo; el libro no los nombra). El percentil del tablero se calcula sobre la suma de los histogramas de todas las instancias. Un código que promedia el p99 de cada instancia es una observación del revisor.

#### Cómo se enfrenta la carga

Una arquitectura pensada para un nivel de carga rara vez aguanta diez veces más. En un servicio que crece rápido, hay que repensar la arquitectura con cada orden de magnitud, o antes. Estimar el orden de magnitud de N es del SDD con [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md). Esta skill solo pide que el SDD diga a qué carga se revisa el diseño.

| Opción | Qué es | Qué dice el capítulo |
| --- | --- | --- |
| Escalar en vertical (*scaling up*) | Una máquina más potente | Más simple. Las máquinas de gama alta salen muy caras |
| Escalar en horizontal (*scaling out*) | Repartir la carga entre varias máquinas, sin nada compartido (*shared-nothing*) | A menudo inevitable con cargas muy intensas. Unas pocas máquinas potentes pueden salir más simples y baratas que muchas chicas |
| Elástico | El sistema agrega recursos solo al detectar más carga | Útil si la carga es muy impredecible |
| Manual | Una persona mira la capacidad y agrega máquinas | Más simple, con menos sorpresas operativas (`ddia-06-particionado`) |

Repartir servicios sin estado es directo. Llevar una base con estado de un nodo a varios agrega mucha complejidad. Por eso la práctica común era mantener la base en un nodo y crecer en vertical hasta que el costo o la alta disponibilidad obligaran a repartirla. El libro anticipa que eso podría cambiar con mejores herramientas.

No hay una arquitectura escalable genérica: la "salsa mágica" no existe. El problema puede ser el volumen de lecturas, de escrituras o de datos, la complejidad, los tiempos de respuesta, el patrón de acceso, o casi siempre una mezcla. El ejemplo del libro: 100.000 peticiones por segundo de 1 kB y 3 peticiones por minuto de 2 GB mueven el mismo volumen, y son sistemas muy distintos.

Una arquitectura que escala bien se apoya en supuestos sobre qué operaciones son comunes y cuáles raras: los parámetros de carga. Si los supuestos fallan, el esfuerzo de escalar se pierde, o estorba. En un producto sin probar importa más iterar rápido sobre las funciones que escalar para una carga hipotética.

En el arnés esto coincide con YAGNI y con [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md): PostgreSQL crece en vertical o con réplicas de lectura antes de repartirse, y no entra un broker sin una carga que lo pida. La `D-n` de escala nombra el número de carga que la haría cambiar.

### Mantenibilidad

La mayor parte del costo del software no está en construirlo. Está en mantenerlo: arreglar errores, mantenerlo en operación, investigar fallas, llevarlo a plataformas nuevas, adaptarlo a casos nuevos, pagar deuda técnica y agregar funciones. Cada sistema heredado es incómodo a su manera, y no hay receta general. Lo que sí se puede es diseñar para no fabricar el próximo heredado. El capítulo propone tres principios: operabilidad, simplicidad y evolucionabilidad.

#### Operabilidad: facilitar la operación

El libro toma de Kreps una idea: la operación pesa más que el software. Un buen equipo de operación rodea los huecos de un software incompleto. El mejor software falla con una operación mala. Parte de la operación se automatiza, y una persona igual tiene que montar la automatización y comprobar que funciona.

El capítulo lista, con Hamilton como fuente, lo que hace un equipo de operación:

- Vigila la salud del sistema, restaura rápido y busca la causa de cada falla.
- Mantiene al día plataformas y parches de seguridad, y cuida la seguridad al cambiar la configuración.
- Sabe cómo se afectan los sistemas entre sí y anticipa problemas, como la capacidad.
- Fija prácticas de despliegue y configuración, y hace los mantenimientos complejos.
- Hace predecible la operación y conserva lo que la organización sabe del sistema cuando la gente se va.

Lo que un sistema de datos puede hacer para facilitarlo, y dónde queda en el arnés:

| El sistema ofrece | En el arnés |
| --- | --- |
| Visibilidad del comportamiento en ejecución | Métricas por operación nombradas en el SDD: errores y percentiles |
| Automatización con herramientas estándar | Lo que se puede correr, se corre en un script o en CI, no en una nota |
| No depender de una máquina en particular | La instancia es desechable; la `D-n` de escala lo dice |
| Documentación y un modelo operativo claro ("si hago X, pasa Y") | Cada acción manual nueva queda descrita en `docs/`, con su efecto y su vuelta atrás |
| Buenos valores por defecto que el operador puede cambiar | Configuración con un valor seguro y una forma documentada de cambiarlo |
| Se repara solo donde conviene, con control manual | Reintento automático, y un interruptor para que una persona lo detenga |
| Comportamiento predecible | Sin efectos sorpresa: lo que el AC no dice no pasa |

#### Simplicidad: manejar la complejidad

Un proyecto chico puede tener código simple. Al crecer, se vuelve complejo y difícil de entender, y eso frena a todos y encarece el mantenimiento. El libro llama a ese estado gran bola de barro (*big ball of mud*, Foote y Yoder). Los síntomas: el espacio de estados explota, los módulos quedan muy acoplados, las dependencias se enredan, los nombres no son consistentes, hay atajos para el rendimiento y casos especiales que rodean problemas de otro lado.

Con más complejidad, el presupuesto y el plazo se pasan, y cada cambio arriesga más errores: los supuestos ocultos y las interacciones raras se escapan.

Simplificar no es quitar funciones. Es quitar la complejidad accidental (*accidental complexity*). Moseley y Marks la definen como la que no viene del problema, tal como lo ve el usuario, sino solo de la implementación. La mejor herramienta es la abstracción: esconde mucho detalle detrás de una fachada clara, y sirve a muchas aplicaciones. El libro pone SQL como ejemplo: esconde las estructuras en disco y en memoria, la concurrencia de otros clientes y las inconsistencias tras una caída. Encontrar buenas abstracciones es difícil, y más en sistemas distribuidos.

En el arnés: el módulo profundo de [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) es el dueño de la abstracción en el código. De este capítulo queda una consecuencia para el SDD. La base relacional ya es una abstracción que resuelve concurrencia y recuperación tras una caída. Una `D-n` que las reimplementa en el código de la aplicación agrega complejidad accidental. La transacción es de `ddia-07-transacciones`.

#### Evolucionabilidad: facilitar el cambio

Los requisitos no se quedan quietos. Se aprenden hechos, aparecen casos de uso, cambian las prioridades, los usuarios piden funciones, las plataformas se reemplazan, la ley cambia y el crecimiento obliga a cambiar la arquitectura. Las prácticas ágiles, el TDD y el refactor ayudan, pero se piensan a escala chica: unos pocos archivos de una aplicación. El libro busca la misma agilidad a escala de un sistema de datos con varios servicios, y la llama evolucionabilidad (*evolvability*). Su ejemplo: ¿cómo se "refactoriza" la arquitectura de Twitter del enfoque 1 al 2? La facilidad de cambio depende de la simplicidad y de las abstracciones.

| Escala | En el arnés |
| --- | --- |
| El código | Rojo, verde y refactor del implementer |
| El esquema | Expand-Contract ([`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md)) y compatibilidad entre versiones (`ddia-04-codificacion-y-evolucion`) |
| La arquitectura | Una `D-n` que se puede deshacer, y un camino de migración escrito cuando cambia dónde se calcula algo |
| El requisito | La enmienda del spec y el ritual de aprobación del PRD y el SDD |

### Requisitos funcionales y no funcionales

El cierre del capítulo separa dos clases de requisito. Los funcionales dicen qué hace el sistema: guardar, buscar, procesar. Los no funcionales son propiedades generales: seguridad, confiabilidad, cumplimiento, escalabilidad, compatibilidad y mantenibilidad. Ninguno de los tres temas del capítulo tiene un arreglo fácil. Hay patrones que se repiten, y el resto del libro los recorre.

En el arnés, el requisito funcional es un AC con su costura. El no funcional vive en varios lugares, cada uno con su dueño:

| Requisito no funcional | Dónde queda | Dueño |
| --- | --- | --- |
| Confiabilidad | Fallas toleradas en el SDD; lo no tolerado en `## Riesgos`; un test que provoca la falla | Esta skill |
| Escalabilidad | Parámetros de carga y `D-n` de escala en el SDD; AC de rendimiento en percentil | Esta skill; el N y la estructura, CLRS |
| Mantenibilidad | Métricas, modelo operativo y abstracciones en el SDD | Esta skill y la norma `diseno` |
| Seguridad | `O-n` y `NO-n` de seguridad, AC `[negativo]` | Norma `seguridad` |
| Compatibilidad | Contratos y esquemas que conviven con la versión desplegada | `ddia-04-codificacion-y-evolucion` |
| Cumplimiento | `O-n` y `NO-n` del PRD | El PRD |

## Matriz y conflictos cerrados

### Matriz

| Paso | Criterio |
| --- | --- |
| Producto, PRD | Cada `O-n` no funcional trae número, percentil, carga y forma de medirlo. El recorte consciente de confiabilidad es un `NO-n`. |
| Producto, SDD | Parámetros de carga con su fuente y su reparto. `D-n` de dónde se calcula y de escala, con el número que la haría cambiar. Fallas toleradas y su mecanismo; lo no tolerado en `## Riesgos`. Métricas por operación y modelo operativo. |
| Leader, spec | El AC de rendimiento nombra operación, percentil, umbral, carga, punto de medición y comando. La falla que el SDD tolera tiene un AC o un test que la provoca. Cada acción manual tiene vuelta atrás. |
| Revisor, con la norma `datos` en si | Lee la sección de preguntas. Mira el histograma en lugar del promedio, los percentiles promediados, el generador que espera y la `## Medicion` con el percentil del AC. Lo que encuentra es menor, salvo que caiga en `servicios`, `rendimiento` o `construccion`. |

### Conflictos cerrados

* Entorno de prueba "con datos reales" (capítulo 1) frente a la protección de datos personales. Gana la protección de datos personales (dueña: norma `seguridad`): datos con la forma y el volumen de producción, sin datos personales reales salvo enmascarados. Es criterio del arnés, no del libro.
* Provocar fallas a propósito en producción (el Chaos Monkey del libro) frente al ciclo de una feature, que se prueba en el worktree y en entornos no productivos. Gana el arnés: la falla se provoca en el test de la costura o en un entorno no productivo. Inyectar fallas en producción es una decisión del usuario, fuera de la feature.
* "Anota la mediana" en el ciclo de optimización medida frente a un AC que promete p99. Gana el percentil del AC: la `## Medicion` da ese percentil. La mediana puede ir al lado, no en su lugar.
* "Toda venta cerrada recibe su llamada en menos de 5 segundos" (el ejemplo `O1` de la plantilla del PRD) frente a los percentiles. Gana el percentil con umbral: un máximo absoluto no se puede medir ni garantizar. Si el negocio necesita un tope duro, es un timeout con camino degradado, no una meta de tiempo de respuesta.
* El libro (2017) anticipa que los sistemas distribuidos podrían ser la opción por defecto frente a YAGNI y "sin Kafka salvo volumen real". Gana el arnés: un nodo y crecimiento vertical hasta que los parámetros de carga o la disponibilidad lo obliguen. Es también la práctica que el propio capítulo describe.
* "Una buena abstracción sirve a muchas aplicaciones" frente a YAGNI ("ninguna abstracción por si acaso"). Gana YAGNI: la abstracción entra porque quita complejidad accidental hoy. El reuso es una consecuencia, no el motivo.
* Un solo número de volumen como umbral para un broker frente a los parámetros de carga. Cerrado en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (sección 7) con DDIA: la regla ya no fija un umbral; la `D-n` que pide un log lo justifica con la tasa de pico, el *fan-out* y los consumidores reales.
* Clasificar la carga (OLTP, OLAP, streaming) en el SDD frente a describirla con parámetros. Se complementan: la clase orienta el motor, los números deciden la arquitectura.
