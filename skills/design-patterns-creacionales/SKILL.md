---
name: design-patterns-creacionales
description: "Usar en harness-flow al implementar, en el paso Refactor, cuando vas a introducir una fabrica, un builder o un singleton, o el codigo nombra clases concretas donde no debe: Abstract Factory, Builder, Factory Method, Prototype y Singleton, cuando si y cuando no. Design Patterns (GoF), capitulo 3."
---

# Patrones creacionales (Design Patterns, capítulo 3)

Esta skill decide si un patrón de creación es el destino de un refactor, y cuál de los cinco: Abstract Factory, Builder, Factory Method, Prototype o Singleton. Se usa en el rol implementer de harness-flow, en el paso Refactor del ciclo Red, Green, Refactor: el test ya está en verde y ves un eje de variación real o un olor. En el primer verde no se usa ningún patrón. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el rol implementer, con el sombrero de refactor y la suite en verde, cuando estás por hacer una de estas cosas:

- Introducir una fábrica, un builder o un singleton.
- Agregar un `Clone` a un tipo, o un registro de ejemplares.
- Quitar el nombre de una clase concreta de un sitio donde no debe estar: el dominio, un caso de uso, una pantalla.
- Abrir una subclase cuyo único trabajo es crear otro objeto.
- Declarar un tipo cuyo nombre lleva `Factory`, `Builder`, `Prototype` o `Singleton`.
- Guardar una instancia única en un estático, o escribir un `getInstance`. Se carga para no hacerlo.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Catálogo de los 23 patrones, capa hexagonal de cada uno, dos sombreros y olores | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). El nombre del patrón es vocabulario. La matriz de capa no cambia. Este capítulo solo separa formas que la matriz junta. |
| Módulos y YAGNI | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md). Componer gana a heredar. Una delegación que solo reenvía sigue siendo un middle man. |
| Costura y TDD | [`vertical-slice.md`](../../references/vertical-slice.md). El patrón no entra en el primer verde. Entra en el sombrero de refactor, si el olor ya está. |
| Datos y fronteras | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md). El libro de 1994 no cubre concurrencia, sistemas distribuidos ni tiempo real. Esos temas no se buscan aquí. |
| Si un patrón entra al SDD o al plan del spec (capítulos 1 y 2) | Skill `design-patterns-cuando-entra-un-patron`. |
| Componer y envolver objetos (capítulo 4) | Skill `design-patterns-estructurales`. |
| Repartir responsabilidades y algoritmos (capítulo 5) | Skill `design-patterns-comportamiento`. |
| Auditoría del diff por el revisor (capítulo 6) | Skill `design-patterns-revision`. |
| Globales y estado compartido (Code Complete, capítulo 13) | Skill `code-complete-datos-y-control`. |
| Cómo se hace el refactor sin romper | Skill `code-complete-refactor-y-rendimiento`. |

## Reglas del paso

1. No uses un patrón de creación en el primer verde. Construye con el lenguaje, en `main` o en el caso de uso. (cap. 3)
2. Introduce un patrón de creación solo en el refactor, cuando el segundo concreto ya está en el código. (cap. 3)
3. Si dudas entre un patrón y una función, escribe la función. (cap. 3)
4. Pon la fábrica, el builder y el cableado en la raíz de composición. No los pongas en el dominio ni los llames desde cada pantalla. (cap. 3)
5. Elige Abstract Factory solo con dos familias reales que no se mezclan y un conjunto de tipos de producto quieto. (cap. 3)
6. Elige Builder solo cuando el mismo proceso de armado deja dos representaciones reales. No dejes pasos vacíos en su interfaz. (cap. 3)
7. No abras una subclase solo para devolver otro producto. Factory Method entra cuando la subclase ya existía por otra razón. (cap. 3)
8. Agrega `Clone` solo donde un AC duplica, o donde el producto se elige en ejecución entre ejemplares ya armados. Decide qué comparte la copia. (cap. 3)
9. Cumple "una sola instancia" construyéndola una vez en la raíz y pasándola por el constructor. No escribas `Instance()` ni `getInstance`. (cap. 3)
10. No cambies el singleton por una clase de estáticos con estado ni por un registro global que se consulta por nombre. Son el mismo global. (cap. 3)
11. No hagas que el cliente convierta con un cast lo que una fábrica le devolvió. Si lo necesita, la interfaz del producto no alcanza. (cap. 3)
12. No llames una operación de creación redefinible desde el constructor del creador. (cap. 3)
13. Si un patrón de creación entra, deja escrito en el `Descartada:` cuál de los otros se dejó. (cap. 3)
14. Si el refactor cambia una interfaz pública o sale de los archivos que la feature toca, para y pregunta. Es una decisión de diseño. (cap. 3)

## Checklist

### Abstract Factory (cap. 3)

- [ ] ¿Hay hoy dos familias, en el código o en el PRD, y los productos de una no se pueden mezclar con los de la otra? Con una sola familia la fábrica abstracta es una abstracción sin eje de variación real: hallazgo mayor de la norma `patrones`.
- [ ] ¿El conjunto de tipos de producto está quieto? Cada tipo nuevo obliga a tocar la fábrica abstracta y todas las concretas.
- [ ] ¿Basta construir el kit en `main` y pasar cada pieza por el constructor? En estos stacks eso, o una función constructora pasada como valor, suele alcanzar.
- [ ] ¿La fábrica concreta se elige y se instancia una sola vez, en la raíz de composición, y nadie la llama desde el dominio ni desde cada pantalla? Una fábrica o un cableado fuera de la raíz es hallazgo mayor.
- [ ] ¿El cliente usa los productos solo por su interfaz, sin un cast al tipo concreto?

### Builder (cap. 3)

- [ ] ¿El mismo proceso de armado deja hoy dos representaciones reales, o dos procesos reutilizan los mismos pasos? Con una sola representación el builder es un objeto de más: abstracción sin eje de variación real.
- [ ] ¿Solo quieres dar nombre a los parámetros opcionales de un objeto que se arma de un golpe? Eso lo resuelve el lenguaje del stack: un literal con campos, parámetros con nombre o valores por defecto.
- [ ] ¿Cada paso de la interfaz lo usa alguna representación real? Un paso que casi todas dejan vacío es generalidad de más.
- [ ] ¿El cliente recibe el producto cuando el armado terminó, y no un objeto a medio construir?
- [ ] ¿En qué capa cae? El catálogo pone Factory y Builder en la raíz de composición. Un builder que cablea dependencias fuera de ella es hallazgo mayor de la norma `patrones`.

### Factory Method (cap. 3)

- [ ] ¿La clase que crea de verdad no puede saber qué concreto crear? Si la clase concreta no cambia, un `new` en la raíz basta, y el método de fábrica es una abstracción sin eje de variación real.
- [ ] ¿La subclase del creador ya existía por otra razón? Si la abres solo para devolver otro producto, no entra.
- [ ] ¿Una función constructora o un tipo genérico, pasados como parámetro, dan la misma elección sin una jerarquía de creadores?
- [ ] Si la creación es parametrizada (un `crear(tipo)` con un condicional), ¿vive en un solo sitio, en la raíz de composición? Repartida por el dominio es una fábrica fuera de su capa: hallazgo mayor.
- [ ] ¿Alguien llama la operación de creación desde el constructor del creador? En ese momento la subclase todavía no está inicializada.

### Prototype (cap. 3)

- [ ] ¿Un AC pide duplicar, o el producto se elige en ejecución entre ejemplares ya armados? Sin eso, un `Clone` en cada tipo es una abstracción sin eje de variación real.
- [ ] ¿El lenguaje ya copia el valor: un struct que se asigna, una copia derivada, un `copy` o un `with`? Entonces no escribes un `Clone` a mano.
- [ ] ¿Sabes qué comparte la copia con el original: colecciones, punteros, conexiones? ¿Un test muta la copia y comprueba que el original no cambió?
- [ ] ¿El tipo tiene referencias circulares, o partes que no admiten copia, como una conexión, un archivo abierto o un candado? Entonces clonar no es el camino.
- [ ] ¿El registro de ejemplares, si existe, se arma en la raíz de composición y se inyecta? Como global al que cualquiera acude es cableado fuera de la raíz: hallazgo mayor.

### Singleton (cap. 3)

- [ ] ¿El requisito es "una sola instancia" o es "acceso desde cualquier parte"? El primero se cumple en la raíz. El segundo es un global y no entra.
- [ ] ¿La instancia se construye una vez en la raíz de composición, o la registra con vida única el contenedor de inyección del stack, y llega por el constructor a quien la usa?
- [ ] ¿El test recibe el doble por ese mismo constructor, sin tocar un estático?
- [ ] ¿Queda algún `Instance()`, un `getInstance`, un estático con estado o un registro global que se consulta por nombre? Cualquiera de ellos es cableado fuera de la raíz: hallazgo mayor de la norma `patrones`.
- [ ] ¿Dos objetos únicos dependen uno del otro? El orden se fija en la raíz, no en la inicialización estática del lenguaje.

## Capítulo 3 — Crear sin nombrar la clase concreta

Los patrones de creación esconden qué clase concreta se instancia, quién la crea, cómo y cuándo. El de clase usa herencia para variar el producto. El de objeto le pasa la creación a otro objeto. Importan cuando el sistema ya se compone más de lo que hereda: el comportamiento sale de armar piezas, y crear deja de ser un `new` fijo.

Dos temas se repiten. Encapsulan el conocimiento de qué clases concretas usa el sistema. Esconden cómo se arman las instancias. El resto del programa solo ve interfaces. A veces compiten. A veces se combinan: un Builder puede usar otro patrón para las partes, y un Prototype puede guardar su registro como Singleton. El capítulo los compara con un mismo ejemplo, un laberinto de juego. El laberinto no se copia. Lo que se copia es la diferencia entre las cinco formas.

La matriz del arnés, en [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), ya dice el lugar: la raíz de composición, no una fábrica suelta en el dominio. Este capítulo dice cuál de las cinco, si es que hace falta alguna.

El capítulo avisa de entrada que estos patrones no achican el código: compran flexibilidad. Si no hay una flexibilidad que comprar, solo agregan código. La variante se puede fijar al compilar o en ejecución. Si queda fija al arrancar, el cableado de la raíz ya la cubre.

| Si esto ya es cierto | Patrón | Si no |
| --- | --- | --- |
| Hay varias familias, y los productos de una no se mezclan con los de otra. El conjunto de tipos de producto está quieto. | Abstract Factory | Un solo kit. Se construye en `main`. Sumar un tipo de producto obliga a tocar la fábrica y todas sus concretas. |
| El mismo proceso arma un objeto complejo, paso a paso, y el resultado cambia de representación. | Builder | El objeto se arma de un golpe, o la representación es una sola. Una interfaz de builder con métodos vacíos para partes que nadie construye es generalidad de más. |
| Quien crea no puede saber la clase, y la subclase ya tenía que existir por otra razón. | Factory Method | La clase concreta no cambia. Un `new` en la raíz basta. No se abre una subclase solo para devolver otro producto. |
| El producto se elige en ejecución, o hace falta no duplicar una jerarquía de fábricas, o el estado inicial es una de pocas combinaciones. | Prototype | Copiar es un riesgo: la copia superficial comparte lo que debía ser propio. Sin un AC de duplicar o de registrar prototipos, no hay `Clone` en cada tipo. |
| Tiene que haber una sola instancia. | Ninguno de estos cinco como acceso global. Se construye una vez en la raíz y se inyecta. | `Instance()` estático. Es el global que el capítulo 13 de Code Complete (skill `code-complete-datos-y-control`) ya rechazó. |

### Abstract Factory

El cliente pide "un scroll" y no nombra Motif. Una fábrica concreta entrega toda la familia, y el uso de una sola fábrica impide mezclar un scroll de un estándar con un botón de otro. Cambiar de familia es cambiar la fábrica donde se instancia, una vez, y reconstruir. El conjunto de operaciones de creación queda fijo: sumar un tipo de producto nuevo obliga a cambiar la fábrica abstracta y todas las concretas.

Eso ya se dijo en Lexi (capítulo 2, skill `design-patterns-cuando-entra-un-patron`). El delta es el costo, que el capítulo numera: aislar las clases concretas, cambiar la familia de un golpe, y forzar la coherencia. El pasivo es el conjunto cerrado de productos. En el arnés, con un kit de UI, no hay familia que cambiar. Si el PRD trae dos familias reales, la fábrica vive en la raíz. No se llama desde cada pantalla.

Para escapar del conjunto cerrado, el capítulo ofrece una variante: una sola operación que recibe qué producto crear. Gana flexibilidad y pierde la comprobación del compilador. Todo vuelve con el mismo tipo abstracto. Quien necesita algo del concreto tiene que convertir, y la conversión puede fallar. Si el cliente hace un cast sobre lo que la fábrica le dio, la interfaz del producto no alcanza.

La fábrica concreta tampoco pide una subclase por familia. Donde el constructor o el tipo se pasa como valor, la fábrica es un mapa de esos valores, armado en la raíz.

### Builder

El lector de un documento y el conversor no son la misma cosa. El lector avisa cada parte. El conversor la acumula en su representación: texto plano, TeX, o un control editable. El mismo lector, con otro conversor, produce otra representación. El cliente recupera el producto del builder cuando el director terminó, no a medio camino. A diferencia de la fábrica, que devuelve el producto de un golpe, aquí el proceso manda y se puede controlar cada paso.

Hace falta cuando el algoritmo de armado es independiente de las partes y de cómo se juntan, y cuando el mismo proceso debe poder dejar representaciones distintas. Si solo hay una representación, el builder es un objeto de más entre el lector y el resultado. Los métodos que el builder deja vacíos, para las partes que esa representación no usa, no se copian como estilo: una interfaz con huecos es el olor de una abstracción que todavía no tiene dos concretos.

Los productos de dos builders pueden no tener nada en común. No se les inventa una interfaz común: quien eligió el builder concreto sabe qué producto pedirle. El eje también puede estar del otro lado: dos procesos de armado que reutilizan los mismos builders.

### Factory Method

El framework sabe cuándo crear un documento y no sabe de qué subclase. La aplicación redefine la operación que crea el documento. El código del framework solo ve la interfaz del producto. El patrón es de clase: la subclase decide.

El capítulo mismo marca el límite. Hace falta cuando la clase no puede anticipar lo que crea, cuando las subclases ya especifican el producto, o cuando hay que localizar cuál ayudante se usa. El inconveniente es subclasificar al creador solo para elegir el producto. Si el cliente ya subclasificaba al creador, el gancho es barato. Si no, aparece un punto de evolución de más. Una jerarquía de creadores paralela a la de productos es el classitis que el arnés ya prohíbe.

No hace falta cuando la clase instanciada no cambia, ni cuando la creación ya está en una operación que la subclase puede redefinir, como la inicialización. En estos stacks esa operación es `main`. Un método de fábrica "por si una subclase quiere otro producto" no se agrega en el primer verde.

La variante parametrizada recibe qué producto crear y decide con un condicional. En el arnés esa función vive en la raíz, y su condicional es el único sitio que nombra los concretos. Donde la función constructora o el tipo se pasa como parámetro, ese parámetro ya elige el producto sin una subclase de creador.

Si dos jerarquías ya existen en paralelo por otra razón, el método de fábrica de una dice qué pareja le toca en la otra, y ese conocimiento queda en un solo sitio. Eso no autoriza a crear la segunda jerarquía para tener el patrón.

La operación de creación no se llama desde el constructor del creador. La subclase que la redefine todavía no está inicializada.

### Prototype

En vez de una subclase de herramienta por cada figura, la herramienta guarda un ejemplar y lo clona. Notas redondas y blancas pueden ser la misma clase con otro mapa de bits y otra duración. Sumar un producto es registrar un ejemplar, incluso en ejecución, sin una jerarquía de fábricas al lado. Si el objeto compuesto implementa la copia profunda, una estructura armada por el usuario puede volver a la paleta como prototipo.

El libro lo prefiere, en el editor de dibujo, frente a Factory Method y frente a Abstract Factory: aquellos multiplican clases que no hacen casi nada. Prototype pide una operación de clonado en cada producto. En un lenguaje estático el clonado no sale gratis, y inicializar el clon después de copiarlo es incómodo. La copia superficial comparte estado que el clon debía tener propio.

En el arnés, clonar entra si el AC es duplicar, o si el producto se elige en ejecución entre ejemplares ya armados. No se añade `Clone` a cada tipo del dominio para evitar un `new`. El registro de prototipos, si existe, vive en la raíz, no como un singleton al que cualquiera acude.

Clonar es difícil justo donde más tienta: en tipos que ya existen, con referencias circulares, o con partes que no admiten copia, como una conexión o un archivo abierto. Cada campo pide una decisión: se copia o se comparte. Los lenguajes donde el tipo o su constructor se pasa como valor sacan menos provecho del patrón: ese valor ya hace de ejemplar.

### Singleton

Algunas cosas del ejemplo son únicas: el spooler, el sistema de archivos, el gestor de ventanas. Una variable global las hace accesibles y no impide crear otra. El libro hace que la clase guarde su única instancia, impida otra, y la entregue por una operación de clase. Las consecuencias que enumera: acceso controlado, menos nombres globales, poder sustituir la instancia por una subclase en ejecución, y poder pasar de una instancia a varias tocando solo esa operación.

Ese último punto es el problema. Quien llama a `Instance()` no declara la dependencia. Cambiar a varias instancias, o a una de prueba, obliga a cazar llamadas escondidas. El acceso global que el libro presenta como mejora sobre la variable global sigue siendo un global. En el arnés la unicidad se cumple construyendo el objeto una vez en la raíz y pasándolo por el constructor. El test recibe el doble por el mismo sitio. No hay `getInstance`. Subclasificar el singleton para cambiar el proceso, como permite el patrón, no se usa: la variante entra por inyección.

Dos formas vecinas son el mismo global. Una es la clase de solo operaciones estáticas con estado, que el propio libro encuentra más rígida que el singleton. La otra es el registro donde los singletons se inscriben por nombre y se buscan después: es un localizador de servicios, y tampoco declara la dependencia.

Construir en la raíz, además, fija el orden. Dos objetos únicos que dependen uno del otro no quedan a merced del orden de inicialización estática del lenguaje.

### Cómo se elige entre ellos

Hay dos maneras de parametrizar qué clases crea el sistema. Subclasificar a quien crea es Factory Method. El defecto es la cascada: si el creador también nace de un método de fábrica, hay que redefinir al creador del creador. La otra manera es composición: un objeto sabe qué clases de producto hay, y ese objeto es un parámetro del sistema. Abstract Factory produce varios productos de una familia. Builder arma un producto complejo con un protocolo de pasos. Prototype arma copiando, y el prototipo es a la vez la fábrica.

En el editor de dibujo del capítulo, Factory Method es lo más fácil al principio y llena el programa de subclases de herramienta que no hacen nada. Abstract Factory no mejora si la jerarquía de fábricas es igual de grande. Prototype gana ahí porque solo pide clonar. El libro dice que mucha gente usa Factory Method como forma estándar de crear, y que no hace falta cuando la clase no cambia. También dice que los diseños suelen empezar en Factory Method y mudarse a los otros cuando descubren que necesitan más flexibilidad.

En el arnés el orden es el inverso de ese hábito. Se empieza en el `new` de la raíz. Se muda a un patrón de creación cuando el segundo concreto ya no cabe. No se abre el método de fábrica "porque complica poco". Los tres de composición son más flexibles y más complejos. Esa complejidad se paga cuando el eje ya está en el PRD o en el olor, y se escribe en el `Descartada:` cuál de los otros se dejó.

## Matriz y conflictos cerrados

### Matriz del capítulo 3

| Fase | Criterio |
| --- | --- |
| PRD | "Hay dos familias que no se mezclan", "el mismo proceso deja dos representaciones", "se duplica este objeto". Sin nombrar la fábrica. |
| SDD | Un `D-n` elige una de las cinco y nombra la descartada. La construcción queda en la raíz de composición. |
| Implementer | El primer verde construye con el lenguaje, en `main` o en el caso de uso. El patrón de creación entra en el refactor, cuando el segundo concreto ya está. |
| Revisor | Fábrica de un solo producto, builder con métodos vacíos, subclase que solo existe para hacer `new`, `Clone` en cada tipo, `Instance()` o un singleton de dominio. |

### Conflictos cerrados del capítulo 3

* Factory Method como forma estándar de crear frente a un `new` en la raíz. El libro dice que no hace falta cuando la clase no cambia. Gana ese límite. La subclase solo para elegir el producto no se crea.
* Empezar por Factory Method y evolucionar, frente a empezar por el código simple. Gana el arnés. La flexibilidad de Abstract Factory, Builder o Prototype se añade cuando el eje ya duele.
* Singleton con operación de clase frente a una sola instancia inyectada. La unicidad se queda. El punto de acceso global no. El capítulo 13 de Code Complete (skill `code-complete-datos-y-control`) ya cerró el mismo conflicto.
* Prototype para no tener fábricas, con `Clone` en todos los productos, frente a copiar solo lo que el AC duplica. La copia superficial que comparte estado no se adopta como atajo.
* Builder con métodos vacíos por defecto, al estilo del ejemplo en C++, frente a una interfaz que solo tiene los pasos que las representaciones reales usan.
* Fábrica concreta o registro de prototipos como Singleton, que es lo que el libro sugiere, frente a una instancia construida en la raíz. Gana la inyección. Es el mismo conflicto del punto de acceso global.
* Registro de singletons por nombre, para elegir la variante en ejecución, frente a la inyección por constructor. Gana el arnés. La variante la elige la raíz.
