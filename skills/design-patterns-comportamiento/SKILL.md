---
name: design-patterns-comportamiento
description: "Usar en harness-flow al implementar, en el paso Refactor, cuando un condicional crece por tipo o por estado o hay que repartir un algoritmo entre objetos: Strategy, State, Observer, Command, Template Method, Chain of Responsibility, Mediator, Memento, Iterator, Visitor e Interpreter, cuando si y cuando no. Design Patterns (GoF), capitulo 5."
---

# Patrones de comportamiento (Design Patterns, capítulo 5)

Esta skill decide si un patrón de comportamiento es el destino de un refactor: cómo se reparten un algoritmo y una responsabilidad, y quién habla con quién. Se usa en el rol implementer de harness-flow, en el paso Refactor del ciclo Red, Green, Refactor, con el test en verde y un eje de variación real o un olor a la vista. En el primer verde no se usa ningún patrón. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el rol implementer, con el sombrero de refactor, cuando ves una de estas cosas:

- El mismo condicional sobre un tipo o sobre un estado ya se repite en varias operaciones.
- Llegó el segundo algoritmo real para la misma tarea.
- Un AC pide deshacer, una historia de operaciones o restaurar un estado anterior.
- Un cambio tiene que llegar a varios, y el número de avisados varía.
- Varios colaboradores se llaman entre sí en red.
- Un AC dice que el usuario escribe un filtro o una fórmula.
- Estás por crear una clase base abstracta, una cadena de manejadores, un visitante o una clase con nombre de patrón. Se carga para comprobar si el eje existe.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Catálogo de los 23 patrones, capa hexagonal de cada uno, dos sombreros y olores | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). El nombre del patrón es vocabulario. La matriz de capa no cambia y no se copia aquí. Este capítulo solo separa formas que la matriz junta. |
| Módulos y YAGNI | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md). Componer gana a heredar. Una delegación que solo reenvía sigue siendo un middle man. |
| Costura y TDD | [`vertical-slice.md`](../../references/vertical-slice.md). El patrón no entra en el primer verde. Entra en el sombrero de refactor, si el olor ya está. |
| Aviso entre servicios, comando que viaja a otro proceso, concurrencia | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) y [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md). Un Observer entre servicios es un evento: el estilo de comunicación lo decide Newman y la entrega fiable es el outbox de DDIA. El libro de 1994 no cubre concurrencia, sistemas distribuidos ni tiempo real. |
| Cómo se hace el refactor sin romper, y su commit | Skill `code-complete-refactor-y-rendimiento`. |
| Tabla en lugar de lógica | Skill `code-complete-datos-y-control`. |
| Si un patrón entra al SDD o al plan (capítulos 1 y 2, con el caso Lexi) | Skill `design-patterns-cuando-entra-un-patron`. |
| Crear objetos sin nombrar la clase concreta (capítulo 3) | Skill `design-patterns-creacionales`. |
| Componer y envolver (capítulo 4) | Skill `design-patterns-estructurales`. |
| Lectura del diff por el revisor (capítulo 6) | Skill `design-patterns-revision`. |

## Reglas del paso

1. No uses ningún patrón en el primer verde: es el `if`, la llamada o el iterador del lenguaje. El patrón entra en el refactor, cuando el segundo caso ya no cabe. (cap. 5)
2. Refactoriza hacia un patrón solo si el eje de variación ya está en el código o en un AC. Una suposición sobre el futuro no es un eje. (cap. 5)
3. Prueba primero lo que el stack ya trae: la función como estrategia o como comando, el iterador del lenguaje, el `match` sobre un tipo suma, el middleware y las señales del framework. (cap. 5)
4. Si dudas entre un patrón y una función, escribe la función. (cap. 5)
5. Ubica el patrón en la capa que le asigna la matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md): Strategy y State van en el dominio. (cap. 5)
6. Elige State cuando el estado decide la conducta y la transición. Elige Strategy cuando quien llama elige entre algoritmos reales. No los cruces. (cap. 5)
7. Usa Command solo si un AC pide guardar, pasar o deshacer la petición. Sin historia, es una llamada o una función. (cap. 5)
8. Deshaz con la inversa cuando la inversa deja el estado exacto. Si no, guarda en el comando la foto mínima del interior, y que quien la guarda no pueda leerla. (cap. 5)
9. No pongas una lista de observadores en el dominio. Usa la llamada explícita o las señales del framework de UI. (cap. 5)
10. Trata el aviso que cruza un servicio como un evento: lo deciden [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) y el outbox de [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), no esta skill. (cap. 5)
11. No crees un mediador al lado del caso de uso: el caso de uso ya coordina a sus colaboradores. (cap. 5)
12. No añadas una cadena en el dominio para dos condiciones. Si ningún manejador atiende la petición, el puerto responde un error. (cap. 5)
13. Compón los pasos de un algoritmo con funciones o con una Strategy. Hereda una plantilla solo si la clase base ya existía y el framework obliga a redefinir el paso. (cap. 5)
14. Nombra la clase con el dominio y deja el nombre del patrón para el `D-n`. Si el refactor cambia una interfaz pública o sale de los archivos de la feature, para y pregunta. (cap. 5)

## Checklist

Antes de abrir la subsección de un patrón, comprueba tres cosas. El test está en verde. El eje de variación ya existe en el código o en un AC. La capa donde va a vivir es la que le da la matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). Cada subsección pregunta primero por la alternativa más simple del stack.

### Strategy (cap. 5)

- [ ] ¿Hay ya dos algoritmos reales para la misma tarea, los dos pedidos por un AC? Con uno solo, es una función.
- [ ] ¿Alcanza con pasar una función, una clausura o una lambda del stack? La interfaz con clases entra cuando la variante trae estado o más de una operación.
- [ ] ¿A quien llama le importa la diferencia entre las variantes? Si no le importa, la elección queda dentro y no se le expone.
- [ ] ¿Todas las variantes usan los mismos datos de entrada? Si una necesita al contexto entero, el acoplamiento que querías quitar sigue ahí.
- [ ] ¿La variante vive en el dominio o en aplicación, y se elige en un solo sitio, sin un `switch` nuevo en cada lugar que la usa?

### State (cap. 5)

- [ ] ¿El mismo condicional sobre el estado aparece ya en varias operaciones? Un solo `if`, o dos booleanos, no es una máquina.
- [ ] ¿El stack tiene tipo suma y `match` exhaustivo (el `enum` de Rust o de Swift, la `sealed class` de Kotlin)? Prueba eso antes de una clase por estado: cada variante lleva sus datos y el compilador avisa del caso que falta.
- [ ] ¿Lo único que varía es qué transición vale desde cada estado? Eso es una tabla de transiciones. State entra cuando cada estado tiene conducta propia.
- [ ] ¿El estado quedó en un solo valor, sin combinaciones imposibles de banderas?
- [ ] ¿Sabes quién decide la transición (el estado, que entonces conoce a sus vecinos, o la entidad, si las reglas son fijas), y vive en el dominio?

### Observer (cap. 5)

- [ ] ¿Hay ya más de un avisado de verdad, y su número cambia? Con uno, es una llamada directa.
- [ ] ¿El framework de UI ya tiene señales o un flujo reactivo? Usa ese mecanismo. No escribas una lista de observadores, y menos en el dominio.
- [ ] ¿El aviso cruza un servicio o un proceso? Entonces es un evento: decide con [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) (síncrono o asíncrono) y con [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) (outbox), no con este patrón.
- [ ] ¿El aviso sale cuando el estado ya quedó coherente, y dice lo bastante sobre qué cambió?
- [ ] ¿Quien se suscribe se da de baja al terminar, y ningún aviso dispara otro en cascada?

### Command (cap. 5)

- [ ] ¿Un AC pide deshacer, una historia, encolar o registrar la petición? Sin eso, es una llamada.
- [ ] ¿Alcanza con una función o una clausura que se guarda y se llama después? El objeto comando entra cuando hay que deshacer o mostrar la petición.
- [ ] ¿Cada entrada de la historia guarda sus propios datos, y solo lo mínimo para la inversa?
- [ ] ¿La historia es de esta feature y deja fuera lo que no se deshace? No es un bus de comandos del framework.
- [ ] ¿El comando viaja a otro proceso, o se guarda para reejecutarlo después de una caída? Entonces es un mensaje: lo decide [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md).

### Template Method (cap. 5)

- [ ] ¿La clase base ya existía, y el framework obliga a heredar de ella y redefinir el paso?
- [ ] ¿Los pasos que varían caben como funciones que se pasan, o como una Strategy? Entonces compón.
- [ ] ¿Hay al menos dos subclases reales? Una base abstracta con una sola hija, para no repetir tres líneas, no entra.
- [ ] ¿Se ve qué pasos son obligatorios y cuáles son ganchos opcionales, y los obligatorios son pocos?
- [ ] ¿La subclase tiene que acordarse de llamar a la operación del padre? Si la base es tuya, que el padre llame a un gancho.

### Chain of Responsibility (cap. 5)

- [ ] ¿La cadena ya existe (el middleware del stack, los padres de un árbol)? No se arma otra para dos condiciones.
- [ ] ¿Hay de verdad varios candidatos, y no se sabe de antemano cuál atiende? Si se sabe, es una llamada, un `if` o un `match`.
- [ ] ¿Qué pasa cuando nadie atiende? El puerto responde el error, y un test cubre ese caso.
- [ ] ¿El orden de los eslabones se fija en un solo sitio y tiene un test?
- [ ] ¿La petición viaja con su tipo, sin un código genérico que cada eslabón tiene que descifrar?

### Mediator (cap. 5)

- [ ] ¿Los colaboradores se llaman entre sí en red, y el protocolo es uno y se puede nombrar?
- [ ] ¿El caso de uso ya coordina a esos colaboradores? Entonces ya es el mediador: no se crea otro.
- [ ] ¿Los colegas le avisan de vuelta a quien coordina? Si las llamadas van en un solo sentido, es una fachada o una orquestación simple.
- [ ] ¿El mediador conoce solo el protocolo, o está absorbiendo las reglas de negocio de los colegas?
- [ ] ¿Hay un solo mediador? Entonces va sin interfaz abstracta.

### Memento (cap. 5)

- [ ] ¿Un AC pide restaurar un estado anterior, y la operación inversa no lo deja exacto? Si la inversa basta, basta Command.
- [ ] ¿La foto guarda solo lo que la operación cambia, no el agregado entero?
- [ ] ¿Quien guarda la foto no puede leerla ni cambiarla (un tipo opaco, campos privados del módulo)?
- [ ] ¿La foto cabe dentro del comando, sin una clase Originator y otra Caretaker?
- [ ] ¿Sabes cuánto pesa cada foto y cuántas se guardan?

### Iterator (cap. 5)

- [ ] ¿El `for` del lenguaje, un generador o un adaptador (`map`, `filter`) ya recorre la estructura? Entonces no hay patrón que añadir.
- [ ] Si el agregado es tuyo, ¿ofrece el protocolo de iteración del lenguaje sin exponer cómo guarda los elementos?
- [ ] ¿Hace falta cortar a mitad o avanzar dos recorridos a la par? Usa el recorrido que controla quien llama, no el que recibe una función.
- [ ] ¿Alguien modifica la colección mientras se recorre?

### Visitor (cap. 5)

- [ ] ¿Hay ya más de un análisis sobre la misma estructura, y llega otro? Con uno, es una función o una operación del nodo.
- [ ] ¿Los tipos de nodo están quietos? Si cada feature suma un nodo, el visitante no entra.
- [ ] ¿El stack tiene tipo suma y `match` exhaustivo? Una función por análisis, con un `match` sobre el nodo, da lo mismo sin `accept`, y el compilador marca el nodo que falta.
- [ ] ¿El análisis obliga a publicar campos del nodo que antes eran internos?
- [ ] ¿El recorrido vive en un solo lugar (la estructura o el iterador), sin repetirse en cada visitante?

### Interpreter (cap. 5)

- [ ] ¿Un AC dice que el usuario escribe frases (un filtro, una fórmula)? Si son pocos operadores fijos, es una función o una tabla.
- [ ] ¿La gramática es chica y la velocidad no es un AC? Si es grande, es un parser de librería o un generador, no una clase por regla.
- [ ] ¿Contaste el parseo y la validación de la entrada? El patrón solo cubre la evaluación del árbol.
- [ ] ¿Es un árbol de reglas AND/OR que nadie escribe como texto? Entonces sigue siendo Composite.

## Capítulo 5 — Quién habla con quién

Los patrones de comportamiento reparten algoritmos y responsabilidades, y describen cómo se hablan los objetos. El flujo de control en ejecución es difícil de seguir. El patrón deja ver la conexión y esconde ese flujo. Los de clase usan herencia. En este capítulo son dos: Template Method, el esqueleto de un algoritmo con pasos que redefine la subclase, e Interpreter, una gramática hecha de clases. Los de objeto componen. Unos coordinan a varios pares. Otros meten una conducta en un objeto y le delegan.

El tema que el cierre repite es encapsular lo que varía. Strategy guarda un algoritmo. State guarda la conducta que depende del estado. Mediator guarda el protocolo entre objetos. Iterator guarda la forma de recorrer. Si no fuera por el patrón, ese código viviría dentro del objeto que ya existe. No todos parten así la funcionalidad. Chain of Responsibility reparte la petición entre candidatos que ya están, y el número no está fijo.

La matriz de capas de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) ya tiene Strategy y State en el dominio, e Iterator es el del lenguaje desde Lexi (capítulo 2, skill `design-patterns-cuando-entra-un-patron`). Command, Observer y Visitor ya tuvieron su condición. Este capítulo separa los que se confunden y nombra los que la matriz no lista.

| Si la intención ya es esta | Patrón | No es |
| --- | --- | --- |
| Más de un objeto puede atender la petición, no se sabe cuál, y la cadena ya existe. | Chain of Responsibility | Una cadena nueva para dos `if`. Si nadie atiende, el silencio no vale: el puerto responde el error. |
| La petición se guarda, se pasa o se deshace. | Command | Strategy. El comando es una petición con historia. La estrategia es un algoritmo intercambiable, sin deshacer. |
| El usuario escribe frases de un lenguaje chico, y la eficiencia no es el problema. | Interpreter | Una clase por cada regla de una gramática grande. Eso lo hace un parser, no una jerarquía. |
| Hay que recorrer sin fijar el recorrido al agregado. | Iterator del lenguaje | Una clase de iterador propia. |
| Varios objetos se enredan entre sí y el protocolo es uno, explícito. | Mediator | Observer. El observador reparte el aviso. El mediador lo concentra. Un mediador que lo sabe todo es la clase dios. |
| Hay que guardar el estado interno para restaurarlo, sin abrirlo a quien lo guarda. | Memento | El snapshot público de todo el agregado en cada clic. Si deshacer es la operación inversa, basta Command. |
| Un cambio debe avisar a varios, y el número de avisados varía. | Observer | Una llamada directa. El framework de UI ya observa. Una lista de observadores en el dominio, no. |
| La conducta cambia con el estado, y el estado decide la transición. | State | Strategy. La estrategia la elige el cliente y no se transiciona sola. Dos booleanos no son una máquina. |
| Hay una familia de algoritmos intercambiables. | Strategy | Template Method. El esqueleto heredado ata los pasos a una clase base. |
| El esqueleto ya está en una clase que la subclase tenía que heredar. | Template Method | Una clase abstracta nueva con una sola hija para compartir tres líneas. |
| Se suman análisis y los tipos de nodo no. | Visitor | Un análisis único, o un nodo nuevo en cada feature. |

### Chain of Responsibility

El emisor no nombra al receptor. La petición recorre candidatos hasta que uno la atiende. El conjunto se arma en ejecución. El acoplamiento es más flojo que en los otros, y el precio es que la petición puede caerse del final sin que nadie la atienda. El libro lo da como adecuado cuando la cadena ya es parte de la estructura y uno de varios puede hacerse cargo.

En el arnés, el middleware del stack ya es esa cadena. No se añade otra en el dominio para dos condiciones. Si la petición no tiene dueño, eso es un error del puerto, no un éxito silencioso. La estrategia de errores del sistema, cuando exista en el SDD, dice cuál.

La forma de la petición también cuenta. Una operación fija por cada tipo de petición conserva el tipo y cierra el conjunto. Un único manejador que recibe un código o un objeto genérico abre el conjunto, y a cambio cada eslabón tiene que descifrarlo. El cierre del capítulo le cobra a la cadena la misma pérdida de tipo que al mediador. En el arnés la petición viaja con su tipo.

La petición también se pierde si la cadena está mal armada. El orden de los eslabones es conducta: se fija en un solo sitio. Si la estructura ya tiene el enlace, como el padre en un árbol, la cadena usa ese y no añade otro.

### Command, y el memento al lado

Command ya quedó en Lexi: la petición es un objeto, con ejecutar y deshacer, si el AC pide historia. El capítulo añade el contraste. El comando desacopla emisor y receptor con una operación polimórfica, y en la forma ingenua pide una subclase por cada conexión. Memento también es una ficha que se guarda y se usa después, pero no es una petición: es el estado interno en un momento, con una interfaz tan estrecha que quien la guarda no la lee. Sirve para restaurar sin romper el encapsulamiento.

Si deshacer es aplicar la inversa, el comando basta y guarda lo mínimo para esa inversa. Si deshacer es volver a una foto del interior, el comando puede guardar esa foto sin publicar una clase Originator y otra Caretaker. Una foto del agregado entero en cada clic no se toma. Quien guarda la foto no puede leer los campos.

El libro presenta el comando como el reemplazo, con objetos, de la función que se registra para llamarla después. En los stacks del arnés esa función existe: una función o una clausura que se guarda ya parametriza la acción. El objeto comando queda para cuando la petición necesita algo más que ejecutarse: deshacerse, mostrarse en una historia, encolarse.

Cada entrada de la historia es una petición distinta, con sus propios datos. Un mismo objeto mutable, reusado en cada ejecución, no sirve de historia. La inversa tampoco alcanza siempre. Si deshacer y rehacer varias veces deja el estado un poco corrido, o la interfaz pública del receptor no permite volver al punto exacto, hace falta la foto. Como la historia se deshace en orden, la foto puede ser solo lo que esa operación cambió. Quien guarda las fotos no sabe cuánto pesan: el costo de memoria se mira en la foto, no en la lista.

Un comando que se encola para otro proceso, o que se guarda para reejecutarlo después de una caída, ya no es este patrón. Es un mensaje, con duplicados y reintentos. Eso lo deciden [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) y [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md).

### Interpreter

Si el mismo tipo de problema se repite, puede valer la pena un lenguaje chico: la gramática es una jerarquía y cada nodo sabe interpretarse. El libro avisa que conviene cuando la gramática es simple y la eficiencia no es crítica. Una gramática grande produce una clase por regla y un intérprete lento. Ahí manda un generador de parsers, no este patrón.

En el arnés, un filtro que el usuario escribe es un AC de lenguaje. Si son tres operadores fijos, es una función o una tabla. El árbol AND/OR de reglas de negocio sigue siendo Composite, no un intérprete, mientras nadie escriba frases.

El patrón no cubre el parseo. Dice cómo se evalúa el árbol, no cómo se arma a partir del texto. Ese trabajo se cuenta aparte al decidir. Y si las formas de recorrer el árbol se multiplican (evaluar, imprimir, validar), eso ya es la condición del Visitor.

### Mediator y Observer

Compiten. Observer reparte: no hay un objeto que guarde la restricción. Sujeto y observadores cooperan, un sujeto suele tener muchos, y a veces un observador es sujeto de otro. El flujo se arma al crearlos y después cuesta verlo. Mediator concentra: los colegas solo hablan por él, y la restricción vive en un sitio. El libro encuentra más reutilizables a los observadores, y más fácil de entender al mediador. También dice que la indirección del observador sigue haciendo el sistema más difícil de seguir, y que el despacho a medida del mediador pierde tipo.

En el arnés no se elige el más reusable por deporte. Si dos objetos deben enterarse, y el framework de UI ya tiene señales o un flujo, se usa ese. Una lista de observadores dentro del dominio abre cascadas: un aviso dispara otro y el ciclo no se ve en el diff. Si varios colaboradores de un caso de uso se llaman en red, el caso de uso ya es el mediador. No se crea otro objeto que todos conocen y que termina sabiendo el negocio entero.

El aviso comunica que un dato cambió. No es la forma de pedirle a otro que haga algo: para eso está la llamada. Con el mecanismo del stack ya en uso, el capítulo deja cuatro cuidados. El aviso sale con el estado ya coherente, al final de la operación, no a mitad. Un aviso que no dice qué cambió obliga a cada avisado a deducirlo, y uno que lo dice todo ata al sujeto a lo que sus avisados necesitan. Avisar en cada asignación produce actualizaciones intermedias, y avisar a mano, al final, se olvida. Quien se suscribe se da de baja: una suscripción que sobrevive a su dueño es una referencia colgada.

El libro también usa el aviso para que una capa de abajo informe a una de arriba sin depender de ella. En el arnés ese papel lo cumplen el puerto y el mecanismo del stack. La lista de observadores sigue fuera del dominio. Cuando el aviso cruza un servicio, deja de ser este patrón y pasa a ser un evento: el estilo de comunicación tiene dueño en [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md), y la entrega fiable, con el outbox, en [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md).

Mediador y fachada se confunden. A la fachada el subsistema no la conoce: las llamadas van en un solo sentido. Al mediador los colegas lo conocen y le avisan: el protocolo va en los dos sentidos. Con un solo mediador no hace falta una interfaz abstracta de mediador.

### State y Strategy

State cambia la conducta cuando cambia el estado interno. El objeto parece cambiar de clase. Las transiciones las decide el estado, y los estados se conocen entre sí. Strategy la elige quien llama. Los algoritmos no se transicionan solos. La matriz ya los separa: la máquina de vida de una orden es State. El cálculo intercambiable es Strategy. El delta es no cruzarlos. Un `if` sobre el estado, repetido, es el olor que justifica State. Dos booleanos no lo justifican. Un solo algoritmo no justifica Strategy.

El libro deja abierto quién define la transición. Si las reglas son fijas, puede decidirla la entidad, y los estados no se conocen entre sí. Si la decide cada estado, sumar uno es más fácil y cada estado depende de sus vecinos. La otra salida que el libro nombra es la tabla de transiciones. Cambia con datos y no con código. Le cuesta colgar una acción de cada transición. La tabla modela las transiciones. State modela la conducta de cada estado. Si solo varía a dónde se puede ir, basta la tabla.

El beneficio de State que el diagrama no muestra: el estado es un solo valor, y cambiarlo es una sola asignación. No quedan combinaciones imposibles de banderas. Donde el lenguaje tiene tipo suma y `match` exhaustivo, ese tipo da lo mismo. El costo es repartir la conducta en varias clases. Con pocos estados, eso es menos compacto que el condicional.

Strategy tiene dos costos propios. Quien elige tiene que conocer las variantes: si a quien llama no le importa la diferencia, la elección no se le expone. Y la interfaz es una sola para todas: la variante simple recibe datos que no usa, y la que necesita al contexto entero vuelve a acoplarse a él. Una estrategia sin estado es una función. El contexto puede traer una conducta por defecto, y entonces la estrategia es opcional.

### Template Method

El esqueleto vive en la clase base y nombra los pasos. La subclase llena los que varían. Es el patrón de clase más común del capítulo, y el que más empuja a heredar. En el arnés ese esqueleto, si los pasos son lo que varía, es una Strategy o una función compuesta. Template Method entra solo cuando la clase base ya existía y el framework obliga a redefinir el paso. Una base abstracta creada para una sola hija, para no repetir tres líneas, es la herencia que el capítulo 1 (skill `design-patterns-cuando-entra-un-patron`) ya dejó en segundo lugar.

Cuando sí entra, el libro pide tres cuidados. Que se sepa qué operaciones hay que redefinir y cuáles son ganchos opcionales, con una conducta por defecto. Que las obligatorias sean pocas. Y que la subclase no tenga que acordarse de llamar a la versión del padre: si la base es propia, el padre llama a un gancho y conserva el control del orden.

### Iterator y Visitor

Siguen como en Lexi. El iterador es el del lenguaje. El visitante entra si se suman análisis y la estructura está quieta. El cierre de este capítulo lo trata como un argumento que se pasa, nunca como parte del objeto visitado. Sumar un tipo de elemento obliga a tocar a todos los visitantes. Esa factura no cambia.

Dos cosas del iterador siguen valiendo con el del lenguaje. La primera es quién controla el avance. El recorrido que maneja quien llama deja cortar a mitad o avanzar dos colecciones a la par. El que recibe una función es más corto y no deja. La segunda es la robustez: modificar la colección mientras se recorre salta o repite elementos. Algunos stacks lo rechazan. Otros no avisan.

El visitante trae un costo más que la factura del tipo nuevo. Para trabajar necesita que el nodo publique estado que antes era interno. El recorrido vive en la estructura o en el iterador. Si cada visitante lo repite, queda duplicado, salvo que el recorrido dependa del resultado del propio análisis. La mecánica del visitante es elegir la operación por dos tipos a la vez, el del análisis y el del nodo. Donde el lenguaje tiene tipo suma y `match` exhaustivo, una función por análisis hace esa elección sin `accept`, y el compilador marca el nodo que falta.

### Juntarlos

El resumen dice que casi todos se refuerzan, y que un sistema bien diseñado lleva varios patrones aunque nadie los haya nombrado al diseñarlo. La composición al nivel del patrón, no al de la clase suelta, es lo que el libro celebra. En el arnés esa frase no autoriza a sembrar los once. Describe lo que se reconoce después, cuando cada eje ya dolió. Ponerlos juntos en el primer verde, para que el diseño se parezca al párrafo final, es el exceso.

## Matriz y conflictos cerrados

### Matriz del capítulo 5

| Fase | Criterio |
| --- | --- |
| PRD | El comportamiento: deshacer, avisar a varias pantallas, estados de la orden, un lenguaje que el usuario escribe. Sin los once nombres. |
| SDD | Un `D-n` elige una fila de la tabla y nombra la descartada. El caso de uso no se duplica con un mediador. |
| Implementer | El primer verde es el `if`, la llamada o el iterador del lenguaje. El patrón entra en el refactor cuando el segundo caso ya no cabe. |
| Revisor | Cadena que se traga la petición, observadores en el dominio, mediador omnisciente, State de dos booleanos, Template Method de una sola hija, intérprete de tres `if`, foto completa del agregado en cada clic. |

### Conflictos cerrados del capítulo 5

* Observer más reusable que Mediator, como criterio para elegirlo siempre. El libro dice que el flujo del observador cuesta de seguir. Gana la llamada explícita o el mecanismo del stack. La lista de observadores no entra en el dominio.
* Template Method como forma habitual de compartir un algoritmo frente a componer los pasos. Gana la composición. La plantilla heredada solo si la clase base ya estaba.
* Combinar los once porque un buen diseño los lleva todos. El libro describe lo que se reconoce después. No es una lista de instalación para `F-1`.
* Chain of Responsibility que deja caer la petición frente a un error explícito en el puerto. El silencio no es éxito.
* Memento como ceremonia de tres clases frente a la foto mínima dentro del comando, cuando el AC pide restaurar. Quien guarda la foto no lee el interior.
* El comando como reemplazo de la función que se llama después, frente a la función que el lenguaje ya trae. Gana la función mientras ningún AC pida historia.
* Command como registro para rehacer tras una caída, o como petición que viaja a otro proceso, frente a los dueños de datos y de servicios. Gana el dueño: eso es un mensaje, no un objeto del dominio.
* El aviso como forma de que una capa baja informe a una alta, frente a la lista de observadores fuera del dominio. Gana el arnés: el puerto o el mecanismo del stack.
