---
name: pragmatic-programmer-paranoia
description: "Usar en harness-flow al implementar, cuando escribes un contrato, un manejo de error o un recurso que se abre y se cierra: diseno por contrato, fallar pronto, aserciones, cuando usar excepciones y quien libera cada recurso. The Pragmatic Programmer, secciones 21 a 25."
---

# Paranoia pragmática: contratos, errores y recursos (The Pragmatic Programmer, secciones 21 a 25)

Esta skill decide qué exige y qué garantiza cada rutina, qué hace el código cuando descubre un estado que no debía existir y quién libera cada recurso que se abre. La carga el implementer del arnés mientras escribe un contrato, un manejo de error o un recurso, dentro del TDD vertical. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer, al escribir contratos, errores y recursos.

Disparadores:

* Vas a escribir o cambiar la firma de un puerto, de un caso de uso o de una rutina pública del dominio.
* Vas a implementar un puerto que ya tiene otra implementación (el adaptador real, el fake en memoria).
* Escribes un `catch`, un `if err != nil`, un `match` sobre `Result` o la rama `default` de un `switch`.
* Estás por dar algo por imposible: "ese valor nunca llega vacío".
* Dudas entre lanzar una excepción y devolver un resultado vacío o un error definido.
* Abres algo que hay que cerrar: archivo, conexión, transacción, candado, suscripción, temporizador, tarea en segundo plano, archivo temporal.
* Un recurso tiene que vivir más que la rutina que lo crea.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| La barricada, validar el dato externo, corrección frente a robustez, qué aserciones quedan en producción | skill `code-complete-diseno-y-rutinas`, capítulo 8 |
| La estrategia de errores del sistema en el SDD | skill `code-complete-prerrequisitos` y la plantilla `templates/sdd.md` |
| El caso ordinario que no es error (colección vacía, borrado repetido) | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), norma `diseno` |
| El bucle y sus bordes, el retorno temprano | skill `code-complete-datos-y-control` |
| Idempotencia, Outbox, control optimista, la transacción que cruza dos sistemas | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), norma `datos` |
| El contrato entre servicios, su versión, el timeout y el cortacircuito de la llamada remota | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), norma `servicios` |
| Lo que el mensaje de error y el log no deben contar | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Costuras, lista de tests, ciclo TDD y paradas | [`vertical-slice.md`](../../references/vertical-slice.md) |
| Ortogonalidad, ley de Deméter y acoplamiento (secciones 7, 8 y 26 a 30) | skill `pragmatic-programmer-diseno-flexible` |
| Programar por coincidencia, código fácil de probar y depuración (secciones 18, 31 a 35 y 43) | skill `pragmatic-programmer-codigo-y-pruebas` |
| Cómo se levanta y se escribe un requisito (secciones 36 a 40) | skill `pragmatic-programmer-requisitos-y-enfoque` |
| La sintaxis y las reglas propias del lenguaje | La skill del stack y Context7 |

## Reglas del paso

1. Decide el contrato de cada puerto y de cada rutina pública antes de su cuerpo: qué exige, qué garantiza y qué no promete, en el tipo donde quepa y en el comentario donde no. (sec. 21)
2. Exige lo justo y promete poco: cada dato que aceptas y cada garantía que das es código y tests que alguien mantiene. (sec. 21)
3. Trata la precondición rota, de la barricada hacia adentro, como bug de quien llama: no la repares en silencio y no la uses para validar la entrada externa, que es del puerto. (sec. 21)
4. Haz que cada adaptador, fake o subtipo cumpla el contrato del puerto que implementa: puede aceptar más y garantizar más, nunca menos. (sec. 21)
5. No inventes un invariante de negocio: si el código lo necesita y ni el spec ni el SDD lo traen, es parada de pair. (sec. 21)
6. Cuando el código descubre un estado que no debía existir, aborta la operación en curso y devuelve un error definido: no sigas escribiendo con ese estado, y degrada solo donde el SDD declara robustez. (sec. 22)
7. No tumbes el proceso por una petición mala: lo que termina es la operación, y el fallo sale por el puerto con el protocolo de error del stack. (sec. 22)
8. Cierra cada `switch` o `match` sobre un conjunto cerrado con una rama que falla ante el valor no previsto, y mira el resultado de toda llamada que puede fallar, también el del cierre. (sec. 22)
9. Convierte cada "esto no puede pasar" en una comprobación escrita y sin efectos: lo que corre después de que falla no usa el dato que la disparó. (sec. 23)
10. No dejes en una aserción que el build puede retirar la comprobación que protege dinero, folio o datos personales: escríbela como guarda explícita que devuelve el fallo. (sec. 23)
11. Reserva la excepción o el `panic` para lo que no debía ocurrir: lo que ocurre en uso normal vuelve como resultado, valor vacío o error del stack. (sec. 24)
12. Deja el camino normal legible de corrido y traduce el error una sola vez, en el borde, con el manejador que el stack ya trae. (sec. 24)
13. Libera cada recurso en la rutina u objeto que lo abrió, con el mecanismo del stack (`defer`, `Drop`, `using`, `try-with-resources`, `with`, `finally`, `takeUntilDestroyed`), para que una sola línea cubra todas las salidas. (sec. 25)
14. Libera en orden inverso al de apertura y toma los mismos recursos siempre en el mismo orden. (sec. 25)
15. Si un recurso vive más que la rutina que lo crea, nombra a su dueño y deja escrito quién lo cierra: lo que te inyectan no lo cierras tú. (sec. 25)

## Checklist

### Contratos (sec. 21)

- [ ] ¿Puedes decir en una frase qué exige la rutina, qué garantiza y qué deja sin prometer?
- [ ] ¿Lo que el tipo puede expresar (rango, no nulo, estado válido) está en el tipo o en un Value Object, y solo el resto va en el comentario de contrato?
- [ ] ¿La rutina acepta solo lo que necesita y promete solo lo que un AC pide?
- [ ] ¿Quien llama cumple la precondición, en vez de que la rutina llamada adivine o corrija el dato?
- [ ] ¿La precondición habla de dato interno ya saneado, y la entrada externa se sigue validando en el puerto?
- [ ] ¿Un test de la costura demuestra lo que la rutina garantiza, con el valor esperado sacado del AC?
- [ ] ¿El invariante de la clase vale al salir de cada método público, y ningún campo que participa en él se escribe desde fuera?
- [ ] ¿El fake en memoria se comporta como el adaptador real en lo que el contrato dice: mismos errores, mismas garantías?
- [ ] ¿El invariante de negocio que aplicaste está en el PRD, el SDD o el spec, y no lo inventaste?
- [ ] ¿El bucle no trivial tiene dicho qué es cierto antes de entrar y después de cada vuelta?

### Fallar pronto (sec. 22)

- [ ] ¿El fallo se detecta cerca de su causa, y no varias capas después como un valor raro?
- [ ] ¿Ningún camino sigue adelante con un valor centinela (cero, `-1`, cadena vacía, `NaN`) que nadie pidió?
- [ ] ¿La rama `default` o el brazo comodín de un conjunto cerrado falla, en vez de tratar el valor nuevo como uno conocido?
- [ ] ¿Miraste el resultado de cada llamada que puede fallar, también cerrar, confirmar y escribir?
- [ ] ¿Al abortar, la operación deja el estado como estaba: transacción revertida, nada a medio escribir?
- [ ] ¿Abortas la operación y no el proceso?
- [ ] ¿El fallo sale por el puerto con el protocolo de error del stack, sin traza ni detalle interno?
- [ ] ¿Seguiste la estrategia del SDD para ese subsistema (corrección o robustez), en vez de decidir en local?
- [ ] ¿El motivo quedó registrado antes de devolver el fallo?

### Aserciones (sec. 23)

- [ ] ¿Cada suposición que diste por imposible tiene una comprobación en el código?
- [ ] ¿La aserción guarda un bug interno, y no una entrada de usuario ni la respuesta de otro servicio?
- [ ] ¿La condición no tiene efectos: no avanza un cursor, no consume un mensaje, no escribe?
- [ ] ¿Nada que deba ejecutarse siempre vive dentro de una aserción que el build de producción puede retirar?
- [ ] ¿La comprobación que protege dinero, folio o dato personal es una guarda explícita con error definido?
- [ ] ¿Al dispararse, los recursos abiertos se liberan y el código que sigue no usa el dato que la disparó?
- [ ] Si retiraste una comprobación por costo, ¿fue esa sola y con una medición que lo justifica?
- [ ] ¿La evidencia del AC sigue siendo el test de la costura, y no la aserción?

### Excepciones (sec. 24)

- [ ] Si quitaras todos los manejadores, ¿el uso normal seguiría funcionando?
- [ ] ¿Lo que ocurre en uso normal (no encontrado, ya existe, lista vacía) vuelve como resultado y no como excepción?
- [ ] ¿La excepción o el `panic` quedan para lo que debía estar y no está, o para el bug?
- [ ] ¿El camino normal se lee de corrido, sin una escalera de comprobaciones anidadas?
- [ ] ¿Quien llama puede usar la rutina sin conocer qué excepciones internas lanza?
- [ ] ¿Ningún `catch` atrapa de más y presenta un bug como si fuera un caso previsto?
- [ ] ¿El flujo normal no depende de atrapar una excepción para decidir el siguiente paso?
- [ ] ¿Usaste el manejador que el stack ya trae para traducir el error en el borde, sin crear otro?

### Recursos (sec. 25)

- [ ] ¿La rutina u objeto que abre el recurso es quien lo cierra, y abrir y cerrar se leen juntos?
- [ ] ¿La liberación corre por todas las salidas: retorno temprano, error y excepción?
- [ ] ¿Usaste el mecanismo del stack, y no un cierre copiado en cada rama?
- [ ] ¿Los recursos se liberan en orden inverso al de apertura?
- [ ] ¿Dos rutinas que toman los mismos candados o las mismas filas lo hacen en el mismo orden?
- [ ] ¿Miras el error del cierre cuando el cierre confirma una escritura?
- [ ] ¿Ningún recurso viaja por una variable global o un campo compartido para que otra rutina lo cierre?
- [ ] ¿El recurso que vive más que la rutina tiene dueño escrito, y lo inyectado no lo cierras tú?
- [ ] ¿Cada suscripción, temporizador o tarea en segundo plano termina con el componente o la petición que la creó?
- [ ] ¿El test del camino de error pasa por la liberación?

---

## Sección 21 — El contrato entre quien llama y quien es llamado

El capítulo parte de una premisa: nadie escribe software perfecto, y tú tampoco (tip 30). La defensa no termina en desconfiar del dato de fuera. Sigue en protegerte de tu propio error. La primera protección es el contrato.

Un contrato dice tres cosas. La precondición es lo que tiene que ser cierto para llamar: cumplirla es trabajo de quien llama. La postcondición es lo que la rutina deja hecho al terminar, y supone que termina. El invariante es lo que quien usa la clase ve siempre cierto entre una llamada y la siguiente. Si quien llama cumple su parte, la rutina cumple la suya (tip 31). Romper el contrato, de cualquiera de los dos lados, es un bug. No es un caso de uso.

De ahí salen tres consecuencias. La precondición no valida al usuario: ese dato se valida en el puerto, y la precondición protege el interior. La rutina no repara una precondición rota: no vuelve positivo un negativo ni vacío un nulo, porque qué hacer con el dato malo lo sabe quien llama. Y conviene exigir con rigor y prometer poco: cada entrada admitida y cada garantía dada se paga en código y en tests.

El contrato también gobierna las implementaciones de una misma interfaz. Quien usa el puerto no debe notar cuál recibió (Liskov). La implementación puede pedir menos y dar más. No puede pedir más ni dar menos. El compilador solo compara firmas: un método con el nombre correcto que no hace lo prometido compila igual.

Escribir el contrato sirve aunque el lenguaje no lo compruebe. Obliga a decidir el dominio de entrada, los bordes y lo que no se promete. Sin eso se programa por coincidencia. Un ejemplo propio, en un puerto de salida:

```go
// Reservar aparta el siguiente folio de la serie.
// Exige: la serie existe y esta activa.
// Garantiza: el folio devuelto no se entrega a nadie mas.
// Si devuelve error, no consumio ningun folio.
Reservar(ctx context.Context, serie SerieID) (Folio, error)
```

Hay dos invariantes más. El de bucle dice qué es cierto antes de entrar y después de cada vuelta, y sirve para acertar los bordes. El semántico es una ley del negocio que no cambia con la política del mes: "un folio no se entrega dos veces". Se distingue de la regla configurable, y decide qué salida tomar cuando recuperarse de un fallo admite dos: la que no rompe la ley.

Quedan fuera los preprocesadores de contratos, los lenguajes con contratos nativos y los contratos que negocian agentes entre sí: envejecieron o no son de estos stacks.

En el arnés:

| Idea | Pieza del arnés |
| --- | --- |
| Precondición que cabe en el tipo | Value Object con validación (norma `refactor`): el dato inválido no se puede construir. |
| Contrato que el tipo no expresa | Comentario de contrato, invariante e intención (norma `diseno`). No parafrasea el código. |
| Postcondición | Test de la costura pública del AC, con el valor esperado sacado del AC. |
| Contrato de la implementación | El puerto del stack. El adaptador real y el fake en memoria cumplen el mismo. |
| Invariante semántico | Llega en el PRD, en una `D-n` del SDD o en un AC. La norma `datos` ya pide declarar el reintento y la escritura concurrente. Si falta, parada 1. |
| Contrato entre servicios | Norma `servicios`: cambia con versión o con Expand-Contract. |

## Sección 22 — Fallar pronto, sin tumbar el servicio

Un error que "no podía pasar" es la mejor información que hay: dice que el programa ya no está en el estado que el código supone. A veces lo nota primero una librería, lejos de la causa. La tentación es ignorarlo, porque en condiciones normales no ocurre. El criterio del libro es el contrario: detectarlo lo antes posible y dejar de trabajar ahí (tip 32). Seguir sale más caro que parar. Un programa que continúa con estado dudoso escribe datos malos en un lugar que alguien va a creer.

Tres prácticas lo sostienen:

* El conjunto cerrado tiene una rama para lo no previsto, y esa rama falla. Un estado nuevo no se trata como uno viejo.
* Ningún resultado se ignora, tampoco el del cierre o el de la confirmación.
* Ningún valor centinela sigue de largo. Una conversión que devuelve cero cuando no entiende el texto manda ese cero hasta la factura, y ahí nadie sabe de dónde salió.

El libro habla de terminar el programa. Pensaba en un proceso que hace una tarea. En un servicio, matar el proceso por una petición mala tira también las peticiones sanas. La traducción es de unidad: lo que termina es la operación, sea una petición, un mensaje o una transacción. Se aborta, se revierte, se registra el motivo y se devuelve un error definido a quien llama. El libro mismo reconoce que salir sin más no siempre corresponde, porque hay recursos que soltar y transacciones que cerrar. Eso es la sección 25.

En el arnés:

* La norma `construccion` manda lo mismo desde el otro lado: ningún error tragado. El manejador registra el motivo y relanza o devuelve el fallo. Nunca simula éxito.
* El SDD fija la estrategia por subsistema. Bajo corrección (transacciones, dinero, folios, seguridad) se aborta, se revierte y el fallo es explícito. Bajo robustez (UI, feeds, analítica) se degrada con un valor neutro e inocuo. No se decide en local.
* El fallo cruza el puerto con el protocolo del stack (`application/problem+json` en los stacks que lo fijan), sin traza ni detalle interno.
* El spec dice qué ve el usuario o el consumidor cuando un AC falla. Si no lo dice, devuelves la pregunta: no eliges tú la respuesta.
* Por cada AC `[negativo]`, el test de rechazo va antes que el camino feliz.
* Un dato ya corrupto que encuentras fuera de tus AC se anota con `hallazgo.py anotar`. No se corrige en silencio.

Un caso queda solo como criterio del libro: el arranque. Un servicio que no puede leer su configuración no debería empezar a atender. Si la feature toca ese punto y ni el spec ni el SDD lo deciden, es parada 1.

## Sección 23 — Aserciones: comprobar lo que crees imposible

"Eso nunca pasa" es la frase con la que uno se engaña: la lista nunca llega vacía, ese estado ya lo filtró la pantalla, el proveedor siempre manda el campo. La regla es mecánica. En cuanto lo piensas, lo escribes como comprobación (tip 33). También sirve para vigilar el resultado de un algoritmo propio: que la salida quedó ordenada, que el total cuadra con las partes.

Tiene cuatro límites:

* No reemplaza el manejo de errores. Lo que puede ocurrir se maneja. Lo que no debería ocurrir se afirma.
* La condición no tiene efectos. Si avanza un cursor o consume un mensaje, el programa se comporta distinto con la aserción activa que sin ella.
* Nada necesario vive dentro. Python con `-O`, Java sin `-ea` y `debug_assert!` de Rust en release no ejecutan la aserción. Go no trae una.
* Al dispararse no hace falta salir a lo bruto. Puede lanzar o devolver el error del stack, para que la liberación de recursos corra. El código que corre después no se apoya en el dato que falló.

Sobre producción, el libro pide dejarlas encendidas. Las pruebas no recorren todas las combinaciones, y producción trae fallos que el ambiente de pruebas no tiene: un proveedor que cambia un formato, un reloj que salta, una réplica atrasada. Solo se apaga la que una medición muestra cara, y solo esa.

En el arnés:

* Qué aserciones quedan en el binario de producción lo decide el capítulo 8 de la skill `code-complete-diseno-y-rutinas`. No hay bandera de depuración obligatoria ni gate de aserciones.
* Lo que este libro agrega: la comprobación que protege corrección no puede depender de un build. Se escribe como guarda explícita que devuelve el fallo. Coincide con la norma `construccion`: donde se exige corrección no se inventa un valor, se falla.
* El dato externo no se afirma. Se valida en el puerto de entrada.
* Una aserción no es evidencia de un AC. Tampoco lo es una aserción tautológica en un test: es la parada 3.
* El texto que ve el usuario no lleva el detalle interno de la aserción (norma `seguridad`).

## Sección 24 — Excepciones solo para lo excepcional

Comprobar cada error con códigos de retorno anidados entierra el camino normal bajo una escalera de condiciones. La excepción lo despeja: el flujo normal se lee de corrido y el manejo queda aparte. Tiene un costo. Es un salto no local. Ata a quien llama con lo que la rutina lanza y, usada como flujo normal, enreda igual que un salto encadenado. De ahí la regla (tip 34): la excepción es para lo inesperado.

La prueba es mental: borra todos los manejadores. Si el uso normal deja de funcionar, hay excepciones haciendo trabajo que no es excepcional.

El mismo hecho puede ser excepcional o no. Depende de lo que se esperaba. Buscar un pedido por un identificador que escribió el usuario puede no encontrar nada: es un resultado vacío. No encontrar la plantilla de correo que el servicio empaqueta consigo sí es excepcional: tenía que estar.

Como alternativa, el libro propone rutinas de manejo registradas por categoría de error, con un ejemplo de llamadas remotas que envejeció. Lo que sigue vigente es la idea de un solo lugar que traduce. Los stacks ya lo traen: `GlobalExceptionMiddleware` en .NET hexagonal, `HttpExceptionFilter` en NestJS, la serialización a `application/problem+json` en Go, Rust y Python.

En el arnés:

| Situación | Qué haces |
| --- | --- |
| Caso ordinario: no encontrado, lista vacía, borrado repetido | Flujo normal. La norma `diseno` manda definir el error fuera de la existencia. |
| Rechazo esperado de un AC `[negativo]`: 401, 403, 422 o el error de dominio | Resultado con su test. No es "excepcional". |
| Stack sin excepciones | `error` como valor en Go. `Result` y `Option` en Rust. El `panic` queda para el bug. |
| Stack con excepciones | Excepción para lo inesperado. Resultado o error de dominio para lo esperable. |
| Traducir el error hacia el cliente | El manejador del stack, una vez, en el borde. No creas otro. |
| `catch` que atrapa y sigue como si nada | Error tragado: norma `construccion`. |

El detalle del mecanismo de cada lenguaje lo dan la skill del stack y el capítulo 8 de `code-complete-diseno-y-rutinas`.

## Sección 25 — Quien abre, cierra

Recurso es todo lo que se agota: memoria, transacciones, hilos, archivos, temporizadores, conexiones, candados, suscripciones. El uso sigue un patrón: tomar, usar, soltar. La regla (tip 35) es que suelta quien tomó: la misma rutina o el mismo objeto. Cuando una rutina abre y otra cierra, el recurso viaja por estado compartido y el cierre depende de que las dos se llamen siempre. La primera condición nueva que salta la segunda deja el recurso abierto. Agregar otro cierre en esa rama acopla una tercera rutina al mismo estado. El arreglo es de propiedad: la rutina que coordina abre, pasa el recurso por parámetro y cierra.

Con varios recursos hay dos reglas más. Se sueltan en orden inverso al de apertura, porque uno puede depender del otro. Se toman siempre en el mismo orden, porque dos rutinas que los toman cruzados se esperan sin fin. Con errores y excepciones hay más de una salida. Cerrar a mano en cada una duplica código y un día se olvida una. La liberación se ata al ámbito con el mecanismo del stack. El ejemplo de abajo es propio: abre, cierra y no pierde el error del cierre.

| Stack | Mecanismo | Cuidado |
| --- | --- | --- |
| Go | `defer`, justo después de comprobar el error de apertura. Corre en orden inverso. | En un bucle se acumula hasta que la función retorna: saca la vuelta a una función. |
| Rust | RAII: el valor se libera en `Drop` al salir de ámbito, en orden inverso de declaración. | `Drop` no devuelve error: lo que puede fallar al cerrar se cierra con una llamada explícita. |
| .NET | `using` o `await using` sobre `IDisposable` o `IAsyncDisposable`. | Lo que el contenedor inyecta lo libera el contenedor. |
| Java, Spring Boot | `try-with-resources` sobre `AutoCloseable`. Cierra en orden inverso. | No se espera al recolector de basura para soltar un recurso. |
| Python | `with` o `async with` sobre un gestor de contexto. | El gestor propio libera también cuando el cuerpo lanza. |
| NestJS, Next.js | `try` con `finally`. | Una promesa sin `await` dentro del `try` deja correr el `finally` antes de tiempo. |
| Angular | `takeUntilDestroyed`, en contexto de inyección o con un `DestroyRef`. | Skill del stack `async-state-management`. |
| Android, iOS | `use` en Kotlin, `defer` en Swift. | El ciclo de vida lo cubre la skill del stack. |

```go
func exportar(ruta string, filas []Fila) (err error) {
	f, err := os.Create(ruta)
	if err != nil {
		return fmt.Errorf("crear %s: %w", ruta, err)
	}
	defer func() { err = errors.Join(err, f.Close()) }()
	return escribir(f, filas)
}
```

A veces el recurso vive más que la rutina: un pool, una caché, una estructura que guarda lo que otros crean. Ahí se decide por escrito quién responde por lo que la estructura contiene cuando ella se cierra: lo libera ella, lo deja a otro dueño o se niega a cerrarse con contenido. Cualquiera sirve si se aplica igual en todos lados. El libro propone además comprobar el balance: envolver los recursos, contar tomas y sueltas, y revisar en un punto fijo del ciclo que el consumo no creció. Esta skill no agrega un gate de fugas: el criterio es que el test del camino de error pase por la liberación.

En el arnés:

* La transacción es un recurso. El adaptador de persistencia la abre y la confirma o revierte, y quien llama ve una operación atómica (plantilla del SDD). Persistir y publicar en la misma transacción es de la norma `datos`.
* Ignorar el error de un cierre que confirma una escritura es un error tragado (norma `construccion`).
* La llamada remota lleva timeout explícito (norma `servicios`). Sin él retiene conexión e hilo sin plazo.

## Conflictos cerrados

* Terminar el programa ante lo imposible (sec. 22) frente a un servicio que atiende muchas peticiones. Gana el arnés: se aborta la operación, con fallo explícito en el puerto y error definido hacia quien llama. El proceso sigue.
* Fallar siempre (sec. 22) frente a la estrategia de errores del SDD. Gana el SDD: bajo corrección se aborta, bajo robustez se degrada con un valor inocuo. Degradar no es tragar el error: el motivo queda registrado.
* Dejar todas las aserciones encendidas en producción (sec. 23) frente al capítulo 8 de `code-complete-diseno-y-rutinas`, que retira las que solo sirven para cazar. Gana la skill dueña. Del libro queda una regla: la comprobación que protege corrección es una guarda con error definido, no una aserción retirable.
* Aserción que termina el proceso (sec. 23). No se adopta: lanza o devuelve el error del stack y el recurso se libera.
* "La precondición la cumple quien llama y la rutina no valida" (sec. 21) frente a la barricada. Gana la barricada en el borde: el dato externo se valida siempre en el puerto de entrada. El contrato rige de ahí hacia adentro.
* Contrato escrito como comentario en cada rutina (sec. 21) frente a la norma `diseno`. Gana el arnés: primero el tipo. El comentario de contrato va en la interfaz pública y dice solo lo que el tipo no dice.
* Excepción para "debía estar y no está" (sec. 24) frente a Go y Rust. Gana el stack: `error` y `Result`. Del libro queda la pregunta: ¿se esperaba o no?
* Error de retorno para lo esperable (sec. 24) frente a definir el error fuera de la existencia. Gana Ousterhout en el caso ordinario: si el diseño puede hacer que no sea error, no lo es.
* Manejadores de error registrados (sec. 24) frente al traductor único del stack. Gana el stack. No se crea otro.
* Envolver cada recurso para contar tomas y sueltas (sec. 25) frente a YAGNI. Gana el arnés: no se construye infraestructura que ningún AC pide (parada 2).
* Herramientas que el libro nombra: preprocesadores de contratos, lenguajes con contratos nativos, conteo manual de referencias y detectores de fugas de la época. Fuera: no se agrega dependencia ni gate.
