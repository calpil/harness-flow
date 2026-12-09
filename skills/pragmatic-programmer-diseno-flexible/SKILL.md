---
name: pragmatic-programmer-diseno-flexible
description: "Usar en harness-flow al implementar, cuando creas un modulo o decides de que depende: no duplicar conocimiento (DRY), ortogonalidad, desacoplar (ley de Demeter), configuracion fuera del codigo, acoplamiento temporal y eventos. The Pragmatic Programmer, secciones 7, 8 y 26 a 30."
---

# Diseño flexible: DRY, ortogonalidad y desacoplamiento (The Pragmatic Programmer, secciones 7, 8 y 26 a 30)

Esta skill decide dónde vive cada conocimiento de una feature y de qué depende cada módulo: quién es dueño de una regla, qué pieza conoce a cuál, qué va en configuración y qué orden se le exige a quien llama. La carga el implementer del arnés al crear un módulo o al elegir una dependencia, dentro del TDD vertical sobre la costura pública de cada AC y de la arquitectura de su stack. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer, al crear un módulo o al decidir de qué depende.

Disparadores:

* Vas a escribir una regla, una constante, un formato o una validación que quizá ya existe en el repo.
* Vas a copiar un bloque, un DTO o un tipo "para cambiarle dos líneas".
* Una rutina necesita un dato que está tres objetos más allá, o un módulo nuevo va a importar a otro.
* Vas a traer una librería y dudas hasta dónde dejar que se vea.
* Un valor puede cambiar por ambiente o por negocio y dudas entre constante, configuración o flag.
* La pieza exige llamar sus métodos en un orden, guarda estado entre llamadas, o dos peticiones pueden tocarla a la vez.
* Un cambio de estado tiene que llegar a otra pieza: una pantalla, otro módulo u otro servicio.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Diseño de clases y rutinas en detalle, barricada, errores | skill `code-complete-diseno-y-rutinas` |
| Módulo profundo, fuga de información, classitis, métodos pass-through | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) |
| Olores (Duplicate Code, Message Chains, Middle Man, Shotgun Surgery), sus técnicas y los dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) |
| Observer, Mediator, Strategy, Singleton y cuándo entra un patrón | [`design-patterns-gof.md`](../../references/design-patterns-gof.md) |
| Eventos entre servicios, síncrono o asíncrono, contratos, Database per Service | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) |
| Outbox, idempotencia, control optimista, CQRS, Expand-Contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |
| Secretos y configuración insegura | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md) |
| Costuras, TDD vertical, las 5 paradas | [`vertical-slice.md`](../../references/vertical-slice.md) |
| Capas, punto de configuración y flags de cada stack | La skill del stack y Context7 |
| Contratos, aserciones, excepciones y recursos (secciones 21 a 25) | skill `pragmatic-programmer-paranoia` |
| Refactor, código fácil de probar y programar por coincidencia (secciones 31 a 35) | skill `pragmatic-programmer-codigo-y-pruebas` |
| Reversibilidad, prototipos y lenguajes de dominio (secciones 9 a 12) | skill `pragmatic-programmer-requisitos-y-enfoque` |
| Manipulación de texto y generadores de código (secciones 19 y 20) | skill `pragmatic-programmer-automatizacion-y-entrega` |

## Reglas del paso

1. Busca en el repo, con el grafo y el buscador, la regla, la constante o la validación antes de escribirla: si ya tiene dueño, úsalo. (sec. 7)
2. Da a cada conocimiento un solo dueño y haz que lo demás lo derive o lo consulte: no guardes en un segundo campo lo que se calcula de otros. (sec. 7)
3. Une dos fragmentos solo si cambian por el mismo motivo: DRY trata de conocimiento, no de texto parecido. (sec. 7)
4. Deja cada cambio de requisito en un solo módulo: si el AC te lleva a capas que no le tocan, corrige el reparto antes de seguir. (sec. 8)
5. Pasa cada dependencia por el constructor desde la raíz de composición: sin estado global y sin singleton de acceso estático. (sec. 8)
6. Encierra cada librería de terceros en el adaptador del stack: sus tipos no cruzan al dominio ni a la interfaz del puerto. (sec. 8)
7. No atravieses objetos de otro módulo para alcanzar un dato: pídelo como parámetro o mueve la conducta a donde viven los datos. (sec. 26)
8. No cortes una cadena con un método que solo reenvía: la delegación se queda si nombra un concepto del dominio y esconde una decisión. (sec. 26)
9. Respeta el sentido de las dependencias del stack y no abras ciclos: corre el verificador de arquitectura y `guardrails.py check` antes de commitear. (sec. 26)
10. Saca del código lo que cambia por ambiente, léelo en el punto de configuración del stack y valídalo al arrancar: ningún secreto entra al repo. (sec. 27)
11. No agregues una opción, un flag ni un motor de reglas que ningún AC ni `D-n` pide: una constante con nombre en un solo lugar basta. (sec. 27)
12. Diseña la interfaz sin orden oculto: el objeto queda válido al construirse y ninguna llamada depende del estado que dejó otra. (sec. 28)
13. No compartas estado mutable entre peticiones ni sincronices un test con una espera fija: usa el control de concurrencia que el spec declara. (sec. 28)
14. Mantén el modelo sin conocer a quien lo muestra o lo escucha: dentro del proceso avisa con el mecanismo del stack, y hacia otro servicio publica solo lo que el SDD decide, por Outbox. (sec. 29)
15. No uses una tabla, una caché ni un tópico como tablero común entre servicios: cada servicio guarda lo suyo y el manejador tolera cualquier orden de llegada. (sec. 30)

## Checklist

### No duplicar conocimiento (sec. 7)

- [ ] ¿Buscaste en el repo (grafo, buscador, skills del stack) una pieza que ya exprese esta regla, constante o validación antes de escribirla?
- [ ] ¿Cada regla de negocio, constante y formato que tocaste tiene un solo lugar donde se cambia?
- [ ] ¿Ningún campo guarda un valor que se calcula de otros? Si lo guardas por rendimiento, ¿lo pide un AC y la copia queda escondida dentro del módulo?
- [ ] ¿El mismo atributo no vive en dos entidades que pueden contradecirse?
- [ ] Si el dato existe en dos formas (DTO y dominio, esquema y tipo, contrato y cliente): ¿una manda y la otra se deriva o se comprueba contra ella en cada corrida?
- [ ] ¿Los fragmentos que uniste cambian por el mismo motivo? ¿Los que dejaste separados cambian por motivos distintos?
- [ ] ¿Ningún comentario repite lo que el código ya dice?
- [ ] ¿El valor esperado de cada test sale del AC, y no de la fórmula ni de la constante de producción?
- [ ] ¿La duplicación que viste fuera de los archivos de la feature quedó anotada con `hallazgo.py`, y no arreglada de paso?

### Ortogonalidad (sec. 8)

- [ ] Si cambia el requisito detrás de este AC: ¿cuántos módulos hay que tocar? ¿Es uno por cada función que cambia?
- [ ] ¿Un cambio de pantalla no toca el esquema, y un cambio de almacén no toca la pantalla?
- [ ] ¿El módulo recibe lo que necesita por el constructor o por parámetros, sin leer estado global ni un singleton?
- [ ] ¿Los tipos de la librería nueva quedan en el adaptador y no aparecen en el dominio ni en la interfaz del puerto?
- [ ] ¿La librería obliga a crear o a llamar tus objetos de una forma especial? ¿Esa obligación quedó encerrada en un lugar?
- [ ] ¿El módulo depende de una propiedad de algo que no controlas (un teléfono como identificador, el formato de un id ajeno)?
- [ ] ¿El test de la costura se arma sin levantar medio sistema? Si no, ¿qué dependencia sobra?
- [ ] ¿El cambio quedó en un lugar, o salió repartido en archivos que no tenían por qué enterarse?
- [ ] ¿Las funciones que se parecen comparten lo común sin estrenar un patrón que ningún eje real pide?

### Acoplamiento y ley de Deméter (sec. 26)

- [ ] ¿Cada rutina habla solo con lo suyo: sus campos, sus parámetros, lo que ella crea y sus colaboradores directos?
- [ ] ¿Alguna línea atraviesa dos o más objetos con conducta de otro módulo para llegar a un dato?
- [ ] ¿Resolviste la cadena pidiendo el dato como parámetro o moviendo la conducta, antes de pensar en un método que delega?
- [ ] ¿Cada método que delega cambia el nombre o la abstracción, en vez de repetir la firma de lo que llama?
- [ ] ¿Ninguna capa quedó reenviando uno a uno a la de abajo "para no saltársela"?
- [ ] ¿La cadena que dejaste es un builder fluido, una tubería de colecciones o un dato sin conducta del mismo módulo?
- [ ] ¿El módulo nuevo importa solo lo que la regla del stack permite, y el verificador de arquitectura sigue en verde?
- [ ] ¿No abriste un ciclo entre módulos ni un import entre capas internas de dos features?
- [ ] Si acoplaste dos módulos por rendimiento: ¿lo pide un AC y está medido?

### Configuración fuera del código (sec. 27)

- [ ] ¿El valor cambia por ambiente, por cliente o por negocio sin que cambie el código? Si no cambia, ¿es una constante con nombre?
- [ ] ¿La opción la pide un AC o una `D-n`? ¿Quitaste la que agregaste "por si acaso"?
- [ ] ¿La configuración se lee una vez, en el punto que fija el stack, y llega al resto por inyección?
- [ ] ¿Se valida y se convierte a su tipo al arrancar? ¿Un valor que falta detiene el arranque, en vez de inventar un default de negocio?
- [ ] ¿Ningún secreto quedó en el código, en un archivo de configuración versionado, en un test ni en un fixture?
- [ ] ¿Lo que llega al navegador o a la app móvil es solo configuración pública?
- [ ] ¿Elegir base, broker o proveedor quedó como una `D-n` y un adaptador, y no como un interruptor en ejecución que nadie pidió?
- [ ] ¿La regla de negocio que varía está en una tabla o en un tipo del dominio con su test, y no en un mini lenguaje nuevo?
- [ ] ¿Recargar la configuración sin reiniciar lo pide un AC?

### Acoplamiento temporal (sec. 28)

- [ ] ¿Quien usa la pieza tiene que llamar métodos en un orden que ningún tipo exige?
- [ ] ¿El objeto queda válido al construirse, sin un `init` aparte?
- [ ] ¿Alguna rutina guarda entre llamadas un estado que el llamador no ve?
- [ ] ¿Dos usos simultáneos de la misma pieza se estorban?
- [ ] ¿Hay estado mutable compartido entre peticiones: variable de paquete, campo estático, caché sin dueño?
- [ ] ¿El orden que impusiste lo exige el AC, o es solo el orden en que lo pensaste?
- [ ] ¿La escritura concurrente sobre una misma entidad usa el control que el spec declara (versión, clave de idempotencia)?
- [ ] ¿Los tests corren en paralelo y sin esperas fijas, como pide la regla de pruebas del stack?
- [ ] ¿No montaste una cola, un worker ni un servicio aparte que el SDD no decidió?

### Vistas, modelo y eventos (sec. 29)

- [ ] ¿El modelo o el dominio ignora quién lo muestra y quién lo escucha?
- [ ] ¿La misma regla sirve a dos presentaciones (pantalla, API, reporte) sin copiarse?
- [ ] ¿El aviso dentro del proceso usa el mecanismo del stack o la llamada explícita del caso de uso?
- [ ] ¿Cada receptor recibe solo lo que pidió, sin una rutina central que reparte todo con un `switch`?
- [ ] ¿Un aviso dispara otro aviso? ¿Esa cascada se ve leyendo el código?
- [ ] ¿El evento hacia otro servicio está decidido en el SDD, sale por Outbox y lleva versión e id de correlación?
- [ ] ¿El evento dice lo que pasó en el idioma del dominio, sin filas ni columnas?
- [ ] ¿La vista de lectura que agregaste la pide un AC?

### Pizarras y coordinación por datos (sec. 30)

- [ ] ¿Los datos de este flujo llegan de fuentes distintas y en cualquier orden, o alcanza una secuencia simple?
- [ ] ¿Cada manejador decide con lo que ya está guardado, y da el mismo resultado si el hecho llega dos veces o tarde?
- [ ] ¿El estado del flujo vive en la base del servicio que es su dueño?
- [ ] ¿Ningún otro servicio lee o escribe esa tabla, esa caché o ese tópico como punto de encuentro?
- [ ] ¿Lo que se publica tiene un esquema con versión?
- [ ] ¿El broker, el espacio compartido o el motor de reglas nuevo está en una `D-n` del SDD? Si no, ¿paraste y preguntaste?

## Sección 7 — Un dueño para cada conocimiento

El conocimiento de un sistema cambia todo el tiempo: una regla, un plazo, un formato. Mantener es trabajo de todos los días, no una fase que empieza después de entregar. Si la misma cosa está dicha en dos lugares, alguien cambia uno, olvida el otro y el sistema se contradice. DRY (tip 11) pide que cada conocimiento tenga un solo dueño y que el resto lo derive o lo consulte.

DRY trata de conocimiento, no de texto. Dos bloques iguales que cambian por motivos distintos no son duplicación. Dos bloques distintos que codifican la misma regla sí lo son.

La duplicación entra por tres puertas:

* **La que parece obligatoria.** El mismo dato vive en varias formas: tabla y tipo, contrato y cliente, documento y código, comentario y código. La salida es que una forma mande y las otras se generen o se comprueben contra ella en cada corrida. Una conversión hecha a mano una sola vez es otra copia. El comentario guarda el porqué. El cómo ya lo dice el código.
* **La que nace del modelo.** Dos entidades guardan el mismo atributo, o un campo guarda lo que se calcula de otros. Una `Factura` que guarda `neto`, `iva` y `total` puede contradecirse sola: el total se calcula. Si una medición obliga a guardarlo, la copia queda dentro del módulo, detrás de un método, y nadie de fuera la mantiene.
* **La que nace del apuro o de no mirar.** Copiar una rutina y cambiarle dos líneas, repetir un literal, escribir un cálculo de días hábiles que otro módulo ya tenía. La primera pide disciplina. La segunda pide buscar.

El reuso depende de lo que cuesta encontrar (tip 12). Una pieza que no aparece en una búsqueda corta se escribe de nuevo.

En el arnés:

| Idea | Pieza del arnés |
| --- | --- |
| Buscar antes de escribir | El implementer se orienta con el grafo (`codebase-memory-mcp`, graphify) antes de editar. La checklist del capítulo 9 de `code-complete-diseno-y-rutinas` ya lo pregunta. |
| Un cambio conceptual toca un lugar | Norma `refactor`: mueve la conducta a donde viven sus datos, en el sombrero de refactor y en su commit. |
| Concepto del dominio repetido como primitivo | Norma `refactor`: Value Object con su validación. |
| Comentario que repite el código | Norma `diseno`. Dueña del detalle: skill `code-complete-codigo-legible`. |
| Spec y tests dicen lo mismo | La lista de tests sale de los AC y se sella. `gate.py close` se niega si el spec ganó un AC que la lista no cubre. |
| Duplicación fuera de los archivos de la feature | `hallazgo.py anotar`. No se arregla de paso. |
| Cómo se extrae lo repetido | Olor Duplicate Code y su técnica: [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). |

## Sección 8 — Ortogonalidad: un cambio, un lugar

Dos piezas son ortogonales cuando cambiar una no obliga a tocar la otra (tip 13). En un sistema así el arreglo es local. En uno que no lo es, cada ajuste pide compensar en otros tres lugares y nadie sabe qué rompe un cambio. DRY evita que un conocimiento esté repetido. La ortogonalidad evita que esté repartido entre piezas que no deberían enterarse.

Se gana en dos frentes. Productividad: piezas chicas y autocontenidas se escriben, se prueban y se combinan sin reabrir lo hecho. Riesgo: el daño queda en la pieza enferma, el sistema es menos frágil y depende menos de un proveedor.

Cuatro pruebas prácticas:

* Imagina que el requisito de este AC cambia por completo y cuenta los módulos que tendrías que abrir. Un diseño sano responde con uno por función afectada.
* Mira qué supone el módulo sobre cosas que no controla: un dato del mundo usado como identificador, el formato de un id ajeno. Cuando eso cambie, el módulo cambia.
* Escribe el test de la costura. Lo que haya que levantar para que corra es la lista real de dependencias del módulo.
* Mira el arreglo de un bug. Si salió repartido en muchos archivos, hay una frontera mal puesta.

Al escribir, la ortogonalidad se pierde por tres caminos: código que conoce o revela de más (sección 26), datos globales y funciones casi iguales. El contexto se pasa de forma explícita. Un singleton usado como global ata igual que la variable. Una librería que impone cómo crear o llamar tus objetos mete su decisión en tu código: se encierra en un lugar.

La parte de equipos, la de EJB y la de programación orientada a aspectos no bajan a reglas del implementer: quedan fuera.

En el arnés:

* Capas y quién llama a quién: la regla de arquitectura del stack y su `check-architecture.py`. La feature no las rediseña.
* Contexto explícito: el objeto único se construye una vez en la raíz y se inyecta, sin `getInstance`. Detalle en [`design-patterns-gof.md`](../../references/design-patterns-gof.md), capítulo 3.
* Librería de terceros: Adapter en el puerto (norma `patrones`). Su API se contrasta con Context7 (norma `documentacion`).
* Funciones parecidas: lo común se extrae en el sombrero de refactor. Strategy entra solo si el eje de variación ya es real.
* Prueba del test: la costura pública del AC. Un test que pide medio sistema es señal de diseño, no motivo para un mock de lo interno.
* Arreglo repartido: es Shotgun Surgery, de la norma `refactor`.
* Qué esconde cada pieza y cuán profunda es: [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) y skill `code-complete-diseno-y-rutinas`.

## Sección 26 — Desacoplar sin escribir reenvíos

Un módulo bien desacoplado esconde su interior y trata con pocos. El libro lo llama código tímido (tip 36). Cuenta el número de módulos que una pieza conoce. Cuenta más el camino: si los recibió, o si fue a buscarlos a través de otros. Atravesar un objeto para alcanzar a otro, y a otro más, ata la rutina a toda la cadena: un cambio en cualquier eslabón la rompe. Se nota cuando un cambio chico aparece en módulos sin relación y nadie se anima a tocar.

La ley de Deméter para funciones limita con quién habla un método: consigo mismo, con sus parámetros, con lo que él crea y con los objetos que su clase tiene directamente. No habla con lo que esos objetos devuelven. Hay evidencia de que las clases que invocan más funciones distintas fallan más.

El libro admite el precio: cumplir la ley a ciegas llena el código de métodos que solo pasan la llamada. En el arnés ese método es un pass-through, y la norma `diseno` lo audita. Por eso el orden de salida es este:

1. **Pide lo que usas.** La rutina recibe el dato por parámetro y deja de conocer el camino.
2. **Mueve la conducta.** Si la rutina vive de los datos de otro objeto, el cálculo pertenece a ese objeto.
3. **Delega solo con abstracción nueva.** El método se queda si nombra un concepto del dominio y esconde de dónde sale el dato. Si repite la firma, sobra.

```go
// Antes: el cálculo conoce Pedido, Cliente y Direccion.
comuna := pedido.Cliente().Direccion().Comuna()

// Después: recibe lo que usa. Quién guarda la comuna ya no le importa.
func CostoDespacho(comuna Comuna, peso Kilos) Monto
```

La ley no cuenta puntos. Un builder fluido, una tubería de colecciones y un dato sin conducta dentro del mismo módulo no esconden nada que proteger.

El desacoplamiento también es físico: qué archivo importa a cuál. Un ciclo entre paquetes sale caro de deshacer cuando el código ya creció.

En el arnés:

* Cadena entre objetos: olor Message Chains. Método que solo delega: olor Middle Man. Los dos están en [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md).
* Reenvío entre capas: pass-through. Dueño: [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), sección 7.
* Dependencias permitidas: `stack.py arquitectura --repo <repo>`. Imports entre capas internas de dos features: `guardrails.py check --feature <id>`.
* Acoplar a propósito por rendimiento: solo con un AC que lo pida y una medición. Skill `code-complete-refactor-y-rendimiento`.
* Mover la conducta cambia una interfaz pública o sale de los archivos de la feature: parada 1.

## Sección 27 — Configuración: lo que cambia sin tocar el código

Cada detalle que vive en el código obliga a editar, compilar y desplegar para cambiarlo, con el riesgo de romper algo. El capítulo propone sacar los detalles: el código expresa el caso general, y los datos que describen la aplicación dicen cómo corre en cada lugar (tips 37 y 38). Trabajar así empuja a desacoplar, porque la pieza ya no puede dar el detalle por sabido.

El libro lo lleva lejos. Propone como opciones el algoritmo, el producto de base de datos, el estilo de la interfaz y las reglas de negocio, hasta con un motor de reglas o un mini lenguaje embebido. Cuándo se lee la configuración depende del uso: un proceso de vida larga gana si la recarga sin reiniciar, y una aplicación que arranca rápido no lo necesita.

Qué queda en estos stacks:

* **Lo que cambia por ambiente sale del código:** URL, credenciales, límites, tiempos de espera. Se lee en un punto, y se valida y se convierte a su tipo al arrancar. Es un dato externo: pasa por la misma barricada que una petición.
* **Lo que cambia por negocio y tiene dueño fuera del equipo** (un plazo, un tramo, una tarifa) puede ser dato y no código, si un AC lo pide.
* **Lo que no cambia es una constante con nombre.** Volverlo opción agrega una rama que nadie prueba.

El ejemplo de EJB y la configuración cooperativa entre aplicaciones envejecieron: quedan fuera.

En el arnés:

| Qué | Dónde |
| --- | --- |
| Punto de lectura | El que fija la regla del stack: `internal/platform/config` en Go, `Config::from_env()` y el composition root en Rust, `@nestjs/config` en NestJS, `pydantic-settings` en Python. |
| Frontend | Skills de stack `runtime-configuration` y `feature-flag-rollout` (Angular y Next.js). Al navegador llega solo configuración pública. |
| Secretos | Norma `seguridad` y guardrail `sin-secretos`. `.env` es ruta protegida del usuario. |
| Elegir base, broker o proveedor | Una `D-n` del SDD y un Adapter en el puerto. No un interruptor en ejecución. |
| Opción que ningún AC pide | Parada 2: no se agrega y se anota como hallazgo. |
| Motor de reglas o mini lenguaje | Decisión de diseño: parada 1. Lenguajes de dominio: skill `pragmatic-programmer-requisitos-y-enfoque`. |

## Sección 28 — Acoplamiento temporal: ni orden oculto ni estado compartido

El tiempo entra al diseño por dos lados: el orden (qué va antes de qué) y la concurrencia (qué pasa a la vez). Quien diseña suele imaginar una sola secuencia, y el código hereda un orden que el problema no pedía. Eso es acoplamiento temporal: un método que solo funciona después de otro, un cierre de caja que no admite dos corridas a la vez, un formulario que espera una carga que no necesita.

Se mira en tres niveles:

* **Flujo.** Al analizar el trabajo del usuario se separa lo que de verdad depende de un paso previo de lo que solo se contó en fila (tip 39). Lo independiente puede ir en paralelo o en cualquier orden.
* **Arquitectura.** Dos piezas que se pasan trabajo por una cola no se esperan. Con varios consumidores sobre la misma cola, uno lento no frena al resto y la carga se reparte sola. El libro llama servicios a esas piezas: independientes, concurrentes y detrás de una interfaz estable (tip 40).
* **Interfaz.** Pensar que dos llamadores pueden llegar a la vez limpia el diseño aunque nunca haya hilos (tip 41). Salen a la luz el estado global, el objeto que no es válido entre el constructor y un `init`, y la rutina que recuerda entre llamadas dónde iba.

Un ejemplo de interfaz. Un exportador con `Abrir`, `Agregar` y `Cerrar` deja al llamador la tarea de no equivocar el orden, y dos exportaciones a la vez se pisan. Una sola `Exportar(filas)` no tiene orden que equivocar ni estado que compartir.

Diseñar así no obliga a ser concurrente. Deja la opción abierta. Agregar concurrencia a un diseño que no la previó cuesta mucho más que no usarla en uno que sí.

En el arnés:

* Orden exigido al llamador: anti-patrón en [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), sección 5. La checklist de clases de `code-complete-diseno-y-rutinas` pide que el tipo o el constructor exijan la regla.
* Estado compartido: se construye en la raíz y se inyecta. Sin variable de paquete mutable.
* Dos escritores sobre una entidad: control optimista con `version`. Reintento: `Idempotency-Key`. Los declara el AC y los fija la norma `datos`.
* Cola con varios consumidores: es el relay del Outbox de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md). Una cola nueva es una `D-n`.
* Síncrono o por eventos entre servicios: decisión del SDD. [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), sección 4.
* Tests: deterministas, en paralelo y sin esperas fijas, según la regla de pruebas de cada stack (`go test -race` en Go).
* Cambiar el orden o la concurrencia que el AC describe: parada 1.

## Sección 29 — Vistas y eventos: el modelo no conoce a quien lo mira

Separar en módulos por responsabilidad abre otro problema: cómo se entera uno de lo que cambió en otro sin conocerlo de más. La respuesta del capítulo es el evento: el aviso de un hecho ya ocurrido. Quien lo emite no sabe quién escucha ni cuántos son.

**Publicar y suscribir.** El receptor elige qué escucha, y nadie le manda lo que no pidió. Lo contrario es una rutina central por donde pasan todos los eventos: termina conociendo el interior de todos y crece como una cadena de condiciones. Hay variantes: de par a par, con un bus en el medio, por empuje o por consulta.

**Modelo y vistas.** El modelo guarda los datos y sus operaciones. La vista los interpreta, con gráficos o sin ellos. El controlador coordina. La dependencia va en un solo sentido: vista y controlador conocen al modelo, y el modelo a ninguno (tip 42). Por eso admite varias vistas a la vez, cambia de presentación sin tocarse y se prueba solo.

La idea no es solo de pantallas. Una vista puede ser el modelo de otra, y así se arma una red donde cada eslabón resume lo que recibe: un total, un indicador, un texto ya formateado. En esas redes ahorran tiempo una vista de depuración y una traza de eventos.

Dos límites. Emisor y receptor siguen atados por el contrato del evento. Y el flujo deja de leerse en el código de quien llama.

El servicio de eventos de CORBA y el árbol de Swing envejecieron: quedan fuera.

En el arnés:

| Caso | Qué manda |
| --- | --- |
| Pantalla y regla | El corte ya está en el manifiesto de los stacks de UI: dominio sin framework, UI sustituible. Una feature no redescubre MVC ([`design-patterns-gof.md`](../../references/design-patterns-gof.md), capítulo 1). |
| Aviso dentro del proceso | El mecanismo del stack (Signals en Angular) o la llamada explícita del caso de uso. La lista de observadores no entra en el dominio. |
| Lo que ve el cliente | Sin esquema de base ni infraestructura: norma `diseno`. |
| Evento hacia otro servicio | Decisión del SDD. Transactional Outbox en la misma transacción y contrato con versión: normas `datos` y `servicios`. Dueños: [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) y [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md). |
| Vista de lectura aparte | CQRS, sección 5 de `patrones-datos-ddia.md`. Solo si un AC la pide. |
| Traza de eventos | `X-Correlation-ID` o `traceparent` en cada llamada saliente y en cada evento. |

## Sección 30 — Pizarras: coordinar por datos, dentro de una frontera

Una pizarra es un espacio común donde productores y consumidores dejan y toman datos sin conocerse y sin coincidir en el tiempo. Nadie llama a nadie: cada participante mira lo que aparece, aporta lo suyo y se va. Sirve cuando los hechos llegan de fuentes distintas y en cualquier orden, y unos dependen de otros o abren preguntas nuevas.

El capítulo la combina con reglas (tip 43). Cada hecho publicado dispara las reglas que ya se pueden evaluar, y el resultado vuelve a la pizarra. Así el orden de llegada deja de importar y no hace falta prever cada combinación en un flujo rígido. Hay una sola interfaz en vez de una llamada a medida por cada interacción. Cuando el espacio crece, se ordena por zonas.

Los productos que cita, espacios de tuplas para Java, no se usan en estos stacks: quedan fuera. Queda el criterio, que es de diseño del manejador y no de infraestructura:

* Si los datos de un trámite llegan sin orden, cada manejador guarda su hecho y vuelve a preguntar qué se puede decidir con lo que ya hay.
* El resultado no depende del orden de llegada ni de que un hecho llegue dos veces.
* El estado del trámite es un registro con dueño, no mensajes en vuelo.

El costo es doble. Un espacio donde cabe cualquier cosa no tiene contrato. Y un flujo donde nadie llama a nadie cuesta de seguir.

En el arnés:

* Una pizarra entre servicios es una base compartida. Database per Service la prohíbe: cada servicio guarda lo suyo y los demás pasan por su API o sus eventos ([`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), sección 3).
* Dentro de un servicio, el espacio común es su propia base: la tabla del trámite, más el Outbox para avisar.
* Lo que se publica lleva contrato con versión. "Cabe cualquier cosa" no vale entre servicios.
* Hecho repetido o tardío: idempotencia y control optimista, norma `datos`.
* Broker, espacio compartido o motor de reglas nuevo: `D-n` del SDD. Sin ella, parada 1. Kafka, solo con la condición de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), sección 7.

## Conflictos cerrados

* Ley de Deméter cumplida con métodos envoltorio frente al pass-through que audita la norma `diseno`. Gana el arnés: la cadena se resuelve pasando el dato o moviendo la conducta, y la delegación se queda solo si cambia la abstracción.
* Ocultar el delegado para cortar una cadena (Message Chains) frente a quitar al intermediario (Middle Man), los dos en `patrones-gof-y-refactoring.md`. Manda el módulo profundo de Ousterhout: ni cadena entre módulos ni reenvío con la misma firma.
* Acoplar fuerte por rendimiento cuando el equipo lo sabe y lo acepta frente a no afinar sin un AC y una medición. Gana el arnés.
* DRY frente a la regla de tests de `vertical-slice.md`. Gana el arnés: el valor esperado sale del AC y no reutiliza la fórmula ni la constante de producción.
* DRY frente a Database per Service. Gana `microservicios-sam-newman.md`: no repetir un modelo no autoriza a leer la base de otro servicio. La fuente única entre servicios es el contrato con versión.
* Facilitar el reuso (tip 12) frente a YAGNI. Gana la norma `refactor`: lo común se extrae con el código en verde, cuando la repetición ya existe, y no para un uso futuro.
* Generar código para no mantener dos representaciones frente al alcance no pedido. Un generador nuevo es una decisión de diseño: parada 1.
* Configurar todo (tips 37 y 38) frente a YAGNI. Gana el arnés: una opción entra si un AC o una `D-n` la pide.
* Reglas de negocio en un motor de reglas o un mini lenguaje frente a la función más simple. Gana la norma `patrones`: tabla o función, hasta que un AC pida que alguien escriba reglas.
* Diseñar siempre para la concurrencia (tip 41) frente a YAGNI. Se toma la parte barata: interfaz sin orden oculto ni estado compartido. Colas, workers e hilos entran con un AC o una `D-n`.
* Diseñar con servicios (tip 40) frente a Monolith First. Gana `microservicios-sam-newman.md`: partir en servicios lo decide el SDD, no el implementer.
* Paralelizar el flujo al implementar (tip 39) frente al spec aprobado. Gana el spec: el orden que ve el usuario lo fija el AC, y cambiarlo es parada 1.
* Publicar y suscribir como forma general de avisar frente a la lista de observadores fuera del dominio. Gana `design-patterns-gof.md`: mecanismo del stack o llamada explícita.
* Evento publicado directo al bus frente al Transactional Outbox. Gana la norma `datos`: guardar y publicar van en la misma transacción.
* Pizarra como espacio común sin restricciones (tip 43) frente a Database per Service y al contrato con versión. Gana `microservicios-sam-newman.md`.
