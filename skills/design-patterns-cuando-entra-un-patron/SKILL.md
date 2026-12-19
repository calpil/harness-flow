---
name: design-patterns-cuando-entra-un-patron
description: "Usar en harness-flow al redactar el SDD (rol producto) y al escribir el spec y su plan (rol leader), cuando alguien propone un patron de diseno, una interfaz o una jerarquia: que es un patron, cuando entra y cuando no, y como se elige. Design Patterns (GoF), capitulos 1 y 2."
---

# Cuándo entra un patrón (Design Patterns, capítulos 1 y 2)

Esta skill decide si un patrón de diseño, una interfaz o una jerarquía entra a un `D-n` del SDD o al plan de un spec, y con qué alternativa descartada. La usan el rol producto al redactar el SDD y el leader al escribir el spec y su `## Plan vertical`. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Rol producto (`producto.py`, o `/harness-flow:producto` en Claude Code), al redactar el SDD:

- Antes de nombrar un patrón en un `D-n` o de dibujarlo en el Mermaid de `## Componentes`.
- Cuando alguien propone una interfaz, un puerto nuevo, una jerarquía, una fábrica o una capa de indirección.
- Al escribir el `Descartada:` de un `D-n` que elige entre dos formas de diseño.
- Cuando el PRD trae un eje que varía (dos proveedores, dos algoritmos, deshacer) y hay que decidir qué lo sostiene.

Rol leader (`contexto.py brief`, o `/harness-flow:spec` en Claude Code), al escribir el spec:

- Antes de escribir un AC que nombra una clase, una interfaz o un patrón. Se carga para no hacerlo.
- Antes de poner un patrón en un paso del `## Plan vertical`.
- Al llenar `## Sugerencias` con un patrón o una extracción.
- Cuando el spec cita un `D-n` que nombra un patrón y hay que decidir cuánto de él entra en esta feature.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Catálogo de los 23 patrones, capa hexagonal de cada uno, dos sombreros y olores | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). El nombre del patrón es vocabulario. La matriz de capa no cambia y no se repite aquí. |
| Módulos y YAGNI | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md). Componer gana a heredar. Una delegación que solo reenvía sigue siendo un middle man. |
| Costura y TDD | [`vertical-slice.md`](../../references/vertical-slice.md). El patrón no entra en el primer verde. Entra en el sombrero de refactor, si el olor ya está. |
| Datos y fronteras | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) y [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md). El libro de 1994 no cubre concurrencia, sistemas distribuidos ni tiempo real. Esos temas no se buscan aquí. |
| Patrones de creación, uno por uno (capítulo 3) | Skill `design-patterns-creacionales`. |
| Patrones estructurales, uno por uno (capítulo 4) | Skill `design-patterns-estructurales`. |
| Patrones de comportamiento, uno por uno (capítulo 5) | Skill `design-patterns-comportamiento`. |
| Lectura del diff por el revisor (capítulo 6) | Skill `design-patterns-revision`. |

## Reglas del paso

1. Nombra un patrón en un `D-n` solo si su eje de variación ya es real: está en el PRD, en otro `D-n` o en el código como olor con el test en verde. (cap. 1)
2. Escribe en cada `D-n` con patrón el problema que ya existe, la alternativa descartada y el costo que deja. (cap. 1)
3. Si la respuesta a "qué tiene que poder variar sin rediseñar" es "nada de este PRD", no escribas ningún patrón. (cap. 1)
4. Cuenta un motivo de rediseño cuando ya ocurrió. No lo anticipes "por si el día de mañana". (cap. 1)
5. Declara una interfaz solo donde hay más de una implementación real o un adaptador de test que el stack ya pide. (cap. 1)
6. Compón antes de heredar, y delega solo si el delegado se cambia de verdad y eso simplifica. (cap. 1)
7. Deja las clases concretas y las fábricas en la raíz de composición. El dominio no las nombra. (cap. 1)
8. Guarda el nombre del patrón en el `D-n` y usa nombres del dominio en las clases. (cap. 1)
9. Comprueba si el lenguaje del stack ya resuelve el eje con una función, un genérico o un tipo suma antes de proponer una jerarquía. (cap. 1)
10. No cambies el framework del stack desde una feature: un patrón nuevo en el manifiesto es una decisión de producto, con su `D-n`. (cap. 1)
11. No pidas un patrón en un AC: escribe el comportamiento que un tercero observa en la costura. (cap. 2)
12. Escribe el plan vertical como pasos de comportamiento, sin participantes del patrón. Un patrón entra al plan solo si su eje ya existe en el código. (cap. 2)
13. Toma un eje por candidata: ninguna feature, y menos `F-1`, instala varios patrones de una vez. (cap. 2)
14. Si dudas entre un patrón y una función, escribe la función. (cap. 2)

## Checklist

### Antes de escribir un patrón en un `D-n` (cap. 1)

- [ ] ¿Qué tiene que poder variar sin rediseñar, dicho con las palabras del PRD? Si la respuesta es "nada", no hay patrón.
- [ ] ¿Dónde está hoy el eje: en un `O-n` del PRD, en otro `D-n`, o en el código como olor con el test en verde? Cita el lugar.
- [ ] ¿Cuál de los ocho motivos de rediseño ya ocurrió, y en qué requisito o archivo se ve?
- [ ] ¿Cuántas variantes reales hay hoy? Con una sola, ¿qué impide escribir una función?
- [ ] ¿El `Descartada:` nombra la alternativa más simple en este stack (una función, un parámetro, un `switch` en un solo lugar) y dice por qué no basta?
- [ ] ¿La consecuencia dice el costo: la indirección que agrega, lo que habrá que tocar cuando llegue una variante nueva, lo que se entiende peor?
- [ ] ¿Miraste la capa del patrón en la matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), y el `D-n` lo deja en esa capa?
- [ ] Si dos patrones resuelven lo mismo, ¿comparaste su costo y dejaste el otro en `Descartada:`?
- [ ] ¿El `D-n` nombra el problema que el patrón resuelve, y no solo la forma del diagrama?
- [ ] ¿Cada patrón que aparece en el Mermaid de `## Componentes` tiene su `D-n`?

### Interfaces, herencia y delegación (cap. 1)

- [ ] ¿La interfaz propuesta tiene más de una implementación real, o un adaptador de test que el stack ya pide?
- [ ] ¿La interfaz es el puerto que el stack define, o una nueva puesta al lado?
- [ ] ¿La herencia propuesta comparte un contrato, o reusa código del padre? Lo segundo se compone.
- [ ] Si se hereda una clase, ¿el padre es una abstracción con poca implementación, y la hija se puede usar donde se espera al padre?
- [ ] ¿El objeto delegado se cambia de verdad (por configuración, por estado, por variante), o el envoltorio solo reenvía?
- [ ] ¿La versión con delegación se lee más fácil que la versión estática?
- [ ] ¿El lenguaje del stack ya da el mecanismo: una función como valor, un genérico, un tipo suma con `match`, el iterador nativo?
- [ ] ¿El eje tiene que cambiar en ejecución, o basta fijarlo al compilar o al arrancar?
- [ ] ¿La raíz de composición crea el objeto concreto, y el SDD dice dónde se conectan los objetos?
- [ ] Si un objeto guarda a otro, ¿está dicho quién responde por su vida cuando es un recurso (una conexión, una transacción)?

### Framework y stack (cap. 1)

- [ ] ¿Lo que se propone ya lo resuelve el framework del stack: la inyección, el árbol de componentes, la iteración?
- [ ] ¿La feature escribe el caso de uso y el adaptador que el puerto ya nombró, o rediseña una pieza del framework?
- [ ] ¿El cambio toca el manifiesto del stack? Entonces, ¿hay un `D-n` de producto, y no un refactor dentro de una feature?
- [ ] ¿Alguien propone una biblioteca de uso general dentro de la feature? ¿Qué AC la pide?
- [ ] ¿El tema es concurrencia, distribución o datos? Entonces el dueño es otra referencia, no este catálogo.

### Antes de escribir un AC o el plan del spec (cap. 1 y 2)

- [ ] ¿Algún AC nombra un patrón, una clase o una interfaz? Reescríbelo como comportamiento que se observa en la costura.
- [ ] ¿El AC se puede cumplir con dos diseños internos distintos? Si no, está pidiendo diseño.
- [ ] ¿Cada paso del `## Plan vertical` describe comportamiento, sin participantes del patrón ni archivos?
- [ ] Si un paso del plan nombra un patrón, ¿su eje de variación ya existe en el código? Di dónde.
- [ ] ¿El plan llega al primer verde sin el andamio del patrón?
- [ ] ¿El spec cita en "decisiones que aplica" el `D-n` que nombra el patrón, en vez de decidirlo otra vez?
- [ ] ¿Esta feature trae la segunda variante real del eje? Si trae solo la primera, el patrón espera.
- [ ] ¿Lo que pusiste en `## Sugerencias` sale de una señal concreta del código actual, y deja la decisión al usuario?
- [ ] ¿Un refactor amplio hacia un patrón quedó como su propio slice, y no como un paso escondido del plan?

### Los ocho de Lexi, antes de nombrarlos (cap. 2)

- [ ] Composite: ¿el dominio se anida de verdad? ¿O la colección es plana, o el árbol ya es el del framework?
- [ ] Strategy: ¿hay un segundo algoritmo real, y el producto elige entre ellos?
- [ ] Decorator: ¿el envoltorio añade una conducta visible y se apila con otro? ¿Está decidido quién envuelve a quién?
- [ ] Abstract Factory: ¿el PRD exige dos familias reales con los mismos tipos de producto?
- [ ] Bridge: ¿ya varían los dos ejes, la abstracción propia y más de una plataforma ajena? Con una plataforma es un Adapter en el puerto.
- [ ] Puerto sobre un sistema ajeno: ¿la interfaz dice lo que el caso de uso necesita, sin quedarse en el mínimo común ni sumar todo lo que el proveedor ofrece?
- [ ] Command: ¿un AC pide deshacer o la historia de operaciones? ¿Están nombradas las operaciones que quedan fuera de la historia?
- [ ] Iterator: ¿el iterador del lenguaje no alcanza?
- [ ] Visitor: ¿qué cambia más seguido, los tipos de nodo o los análisis?
- [ ] ¿El dominio recibe la ventana, la plataforma o el estándar visual? No debe.

## Capítulo 1 — Qué es un patrón, y cuándo no

Diseñar software orientado a objetos es difícil. Diseñarlo para reusarlo es más difícil. Quien ya diseñó no resuelve cada problema desde cero: reconoce una forma que ya le sirvió. El libro registra esas formas. Ninguna es un diseño nuevo. Entran las que se usaron más de una vez, en sistemas distintos. No entran concurrencia, distribución, tiempo real, interfaces de usuario, drivers ni bases orientadas a objetos. Cada uno de esos temas tiene su propio catálogo. En el arnés, distribución y datos ya tienen dueño.

Un patrón no es una lista enlazada ni una tabla hash: eso se codifica y se reusa tal cual. Tampoco es el diseño de una aplicación o de un subsistema entero. Es una descripción de clases y objetos que se hablan, ajustada a un problema general en un contexto. El punto de vista importa: lo que para uno es un patrón, para otro es una pieza primitiva.

### Los cuatro elementos

| Elemento | Qué fija | En el arnés |
| --- | --- | --- |
| Nombre | Una o dos palabras para el problema, la solución y el costo. Sube el nivel de la conversación. | Vocabulario del `D-n` y del review. No es un sufijo obligatorio en cada clase. |
| Problema | Cuándo aplica, y qué estructura rígida lo delata. A veces, condiciones que tienen que cumplirse antes. | El olor ya está en el código verde, o el eje de cambio ya está en el PRD. Sin eso, el patrón no aplica. |
| Solución | Roles, responsabilidades y colaboraciones. Una plantilla, no un diseño concreto ni una implementación. | La matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) dice la capa. El código de muestra del libro es C++ y Smalltalk de 1994. No se copia. Manda el idioma del stack. |
| Consecuencias | Espacio, tiempo, lenguaje, flexibilidad, extensión, portabilidad. Sin nombrarlas, la alternativa no se puede juzgar. | El `Descartada:` del `D-n` es esa consecuencia. Un patrón sin costo dicho no es una decisión. |

Nombrar sube la conversación. También la baja si el nombre reemplaza al dominio. `DomesticTax` dice el negocio. `TaxStrategy` dice el libro. El `D-n` puede decir "Strategy". La clase dice el negocio, salvo que el stack ya use el rol en el nombre.

### El dibujo no es la decisión

Un diagrama de clases muestra el resultado de diseñar. No muestra qué se decidió, qué se descartó ni a qué costo. Sin eso el diseño no se puede reusar ni discutir. En el arnés el Mermaid de `## Componentes` muestra la forma, y el `D-n` guarda la decisión. Un patrón que aparece en el diagrama y no tiene `D-n` es una descripción.

Dos patrones pueden tener casi el mismo dibujo y resolver problemas distintos. Composite y Decorator se parecen en el diagrama. Uno agrupa a muchos para tratarlos como uno. El otro envuelve a uno para añadirle conducta. El `D-n` nombra el problema. El dibujo solo no dice cuál de los dos es.

### MVC, como ejemplo y no como tarea

El libro abre el catálogo con Model/View/Controller. El modelo no conoce sus vistas. Las vistas se suscriben y se enteran del cambio. La vista puede cambiar cómo responde al usuario sin cambiar cómo se dibuja: eso es Strategy sobre el controlador. El mismo modelo sirve a varias vistas.

En los stacks de UI (Angular, Next.js) ese corte ya está en el manifiesto: dominio sin framework, UI sustituible, estado de la pantalla aparte de la regla. Una feature no redescubre MVC. Si el framework empuja la regla al componente, gana el stack, no el componente.

### Cómo está armado el catálogo

Dos ejes. El propósito: creación, estructura o comportamiento. El alcance: de clase (herencia, fijada al compilar) o de objeto (composición, que puede cambiar en ejecución). Casi todo el catálogo es de objeto. El de clase existe, y el arnés ya se inclina al de objeto: componer, no heredar para reusar.

Los patrones de creación existen para que el resto del sistema hable con una interfaz y la clase concreta se elija en un solo lugar. Ese lugar, en estos stacks, es la raíz de composición. No es una fábrica dentro del dominio.

### Objetos que el PRD no nombra

Los sustantivos del PRD dan los objetos del dominio. No dan todos los del diseño. Un algoritmo, un estado o una petición convertidos en objeto no salen del análisis. Aparecen tarde, cuando el diseño ya existe y hay que hacerlo más flexible. El libro lo dice de Strategy y de State. Coincide con los dos sombreros: esos objetos salen del refactor, no del primer modelo. Un SDD que los trae todos desde el primer día los inventó antes de necesitarlos.

El libro añade el aviso contrario: copiar el mundo real al pie de la letra deja un sistema que refleja lo de hoy y no lo de mañana. En el arnés "lo de mañana" cuenta cuando el PRD ya lo declara como eje.

### Dos principios, y el límite de cada uno

Programar contra la interfaz, no contra la clase concreta. El cliente no declara la variable como la implementación. En algún sitio hay que construir el objeto concreto. Los patrones de creación hacen ese sitio explícito. En el arnés la interfaz es el puerto, cuando hay más de una implementación real o un adaptador de test que el stack ya pide. Una interfaz con un solo implementador, sin ese motivo, es generalidad especulativa. El checklist del revisor ya la marca.

Preferir composición a herencia. Heredar es reuso de caja blanca: la subclase ve el interior del padre, el vínculo se fija al compilar, y un cambio del padre arrastra a la hija. Componer es reuso de caja negra: se ve la interfaz, y el objeto se puede cambiar en ejecución si el tipo coincide. La herencia deja jerarquías chicas en teoría y monstruos en la práctica. La composición deja más objetos y menos clases, y el comportamiento queda en cómo se conectan, no en una sola clase. Las dos se ayudan: a veces se hereda de una abstracción para poder componer. La experiencia del libro es que se hereda de más, y el diseño sale más simple al componer más.

Clase y tipo no son lo mismo. La clase dice cómo está hecho el objeto. El tipo dice qué peticiones acepta. Heredar la interfaz es prometer que el objeto sirve donde se espera al otro. Heredar la clase es reusar el código y la representación del padre. Muchos lenguajes escriben las dos cosas con la misma palabra, y por eso se confunden. La regla del arnés, no heredar para reusar, apunta a la segunda. Implementar un puerto es la primera. Go y Rust no tienen herencia de clases: ahí el contrato es una interfaz o un trait, y el reuso es composición. Donde sí se hereda una clase, el padre es una abstracción con poca o ninguna implementación, y la hija añade o redefine operaciones sin esconder las del padre.

Delegar es componer con la fuerza de la herencia: el receptor pasa el trabajo a otro objeto, y a veces se pasa a sí mismo para que el otro pueda volver. Sirve para cambiar el comportamiento al cambiar el delegado (State, Strategy, Visitor). Cuesta: un sistema muy parametrizado se entiende peor que uno estático, y ese costo humano pesa más que el de ejecución. Delegar conviene cuando simplifica, y sobre todo cuando la forma ya es un patrón conocido. Una ventana que guarda un rectángulo y le reenvía cada llamada, sin variar nada, es el middle man que el arnés ya rechaza.

### El lenguaje ya trae parte del catálogo

El catálogo supone un lenguaje del nivel de C++ o Smalltalk de 1994. Esa elección decide qué es patrón y qué viene dado. Con un lenguaje más pobre, la herencia misma sería un patrón. Con uno más rico, algunos patrones se achican: el libro dice que el despacho múltiple reduce la necesidad de Visitor.

Los lenguajes de estos stacks traen de fábrica mecanismos que el libro arma con clases. Una función como valor, con su estado capturado, cubre una Strategy o un Command de una sola operación. Donde el lenguaje tiene tipos suma con `match` exhaustivo, cubren muchos usos de Visitor. La factura es la misma: un tipo nuevo obliga a tocar cada análisis. La diferencia es que el compilador lo señala. El iterador ya es del lenguaje. Antes de escribir un patrón en un `D-n`, la pregunta es si el lenguaje ya da el mecanismo. Si lo da, el `D-n` nombra el eje y ese mecanismo. La jerarquía sobra.

El libro nombra una tercera vía para variar una conducta, junto a heredar y componer: los tipos parametrizados. El mismo punto de variación, por ejemplo cómo se comparan dos elementos al ordenar, se resuelve con una subclase, con un objeto que se pasa, o con un parámetro de tipo o una función. Lo que decide es el momento. Solo el objeto se cambia en ejecución, y paga una indirección. La herencia y el genérico quedan fijos al compilar. Si el eje no cambia en ejecución, el genérico o la función bastan.

### Lo que el código no muestra

Leer las clases no dice cómo corre el sistema. El código fija clases y sus relaciones. Al correr hay otra cosa: objetos que se enlazan y se desenlazan todo el tiempo. Una estructura no se deduce de la otra. Los patrones de objeto arman esa red. Un Decorator apilado, un Observer con sus suscritos o una cadena de manejadores no se ven al leer una clase sola. Ese es un costo de los patrones de objeto, y el `D-n` lo nombra. En el arnés la red se arma en la raíz de composición, y el Mermaid de `## Componentes` la dibuja. Quien lee el SDD ve ahí lo que el código reparte en varios archivos.

Tener y conocer tampoco son lo mismo. Quien tiene a otro objeto responde por su vida. Quien lo conoce solo le pide cosas, a veces durante una sola llamada. El código suele escribir las dos relaciones igual, así que la diferencia la pone quien diseña. Cuando un `D-n` compone objetos que son recursos (una conexión, una transacción), dice quién responde por la vida de cada uno.

Un patrón además le pone condiciones a las interfaces. Un Decorator o un Proxy ofrecen la misma interfaz que lo que envuelven. La interfaz de un Visitor tiene una operación por cada tipo que visita. Un Memento separa lo que ve quien lo guarda de lo que ve quien lo creó. Esas condiciones son parte del costo: fijan lo que habrá que tocar cuando la interfaz cambie.

### Ocho motivos de rediseño

El capítulo lista lo que obliga a tocar muchas clases. Cada motivo señala una familia de patrones. En el arnés el motivo solo cuenta si el eje ya es real: está en el PRD, en un `D-n`, o apareció como olor con el test en verde. Anticiparlo "por si el día de mañana" es el rediseño que el libro quiere evitar, hecho por adelantado.

| Si esto ya duele | La familia, no la obligación |
| --- | --- |
| Cada creación nombra la clase concreta | Creación, en la raíz de composición. |
| El cliente depende de una operación concreta | Encapsular la petición. Command o una cadena solo si hay más de un manejador real. |
| El código depende de la plataforma o de la librería | Adapter en el puerto. Bridge si hay dos ejes de variación ya presentes. |
| El cliente depende de cómo está representado el dato | Esconder la representación. Memento y Proxy no se estrenan por el nombre. |
| El algoritmo cambia, o cambia la estructura que recorre | Strategy, Iterator del lenguaje, o una tabla. Visitor cuando el capítulo 5 (skill `design-patterns-comportamiento`) lo merezca, no antes. |
| El acoplamiento es una masa: no se puede sacar una clase sin entender las demás | Fachada, mediador u observador si el eje es real. Si no, partir la responsabilidad. |
| Cada extensión pide otra subclase, y las subclases explotan | Componer. Decorator o Strategy cuando ya hay más de una variante. |
| No se puede modificar la clase (librería cerrada, o el cambio tocaría a todas las hijas) | Adapter o Decorator alrededor. No se fork de la librería. |

### Aplicación, toolkit y framework

Una aplicación (el producto de una feature) cuida el reuso interno, el mantenimiento y la extensión. El reuso interno quiere decir no diseñar de más. Los patrones que cortan dependencias ayudan a eso. No autorizan piezas para un requisito que no está.

Un toolkit es una biblioteca: listas, mapas, el I/O. No impone el diseño de la aplicación. Quien escribe llama al toolkit. El arnés no fabrica toolkits dentro de una feature.

Un framework impone la arquitectura: el corte en clases, las responsabilidades, la colaboración y el hilo de control. Quien lo usa escribe lo que el framework llama, no al revés. Eso es inversión de control. Los stacks CALPIL son ese framework. Una feature escribe el caso de uso y el adaptador que el puerto ya nombró. No rediseña el framework. Cambiar el framework se paga en todas las aplicaciones que cuelgan de él. Por eso un patrón nuevo en el manifiesto del stack es una decisión de producto, no un refactor de una feature.

Tres diferencias que el capítulo fija, para no confundir los nombres:

* Un patrón es más abstracto que un framework. El framework se ejecuta. Del patrón solo se ejecutan los ejemplos. El patrón además dice la intención y el costo.
* Un patrón es más chico. Un framework contiene varios patrones. Al revés no ocurre.
* Un patrón es menos especializado. El framework tiene dominio. El patrón de este catálogo no dicta la arquitectura de la aplicación. El stack sí.

Documentar el framework con los patrones que usa acorta la curva. En el arnés esa documentación ya es la matriz de capa. No se añade un ensayo por feature.

### Cómo se elige, y cómo se aplica

Elegir, en este orden práctico:

1. Qué tiene que poder variar sin rediseñar. Si la respuesta es "nada de este PRD", no hay patrón.
2. Si el motivo de rediseño de la tabla de arriba ya ocurrió.
3. Leer la intención en la matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), no las veintitrés del libro en cada feature.
4. Si dos patrones se parecen, mirar el costo. Esa diferencia es el `Descartada:`.

Aplicar, cuando el sombrero de refactor ya tiene el verde:

1. Confirmar que el problema y las consecuencias coinciden con esta feature. Si no, no es el patrón.
2. Entender roles y colaboraciones. La estructura del libro no se copia en C++.
3. El ejemplo de código se lee en el idioma del stack, en [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) o en Context7. No en la muestra de 1994.
4. Los nombres de los roles del libro son demasiado abstractos para quedar tal cual. El nombre de la clase es el del dominio. El `D-n` guarda el nombre del patrón.
5. Se declaran las interfaces que el puerto ya necesitaba. No se abre una jerarquía nueva en el sombrero de feature.
6. La operación que el patrón trae se implementa con la responsabilidad del AC. Si el patrón pide una operación que ningún AC usa, sobra.

El libro dice que quien conoce el patrón decide varias cosas de una vez, y que un diseño reusable casi nunca sale bien a la primera: se intenta reusar y se corrige. Eso coincide con probar más de un diseño en el `D-n`, y con no congelar la jerarquía en el primer verde.

Cuando dos patrones del mismo propósito compiten, la comparación entre ellos está en la skill de su capítulo: `design-patterns-creacionales`, `design-patterns-estructurales` o `design-patterns-comportamiento`.

El capítulo termina diciendo cómo no usar el catálogo: no se aplica a todo. La flexibilidad de un patrón sale de una indirección más, y esa indirección se paga en lectura y a veces en velocidad. Sin una necesidad presente de esa flexibilidad, el patrón solo deja el costo. La norma del arnés lo dice más corto: si dudas entre un patrón y una función, escribe la función.

## Capítulo 2 — Lexi, ocho patrones y ni uno de más

El capítulo diseña un editor de documentos, Lexi. Sirve para ver los patrones en un problema, no para copiar un editor. Cada apartado es un problema de diseño, y al final nombra el patrón. El cierre enumera ocho. En el arnés esos ocho no entran juntos en `F-1`. El caso es un recorrido. Cada patrón espera a la candidata cuyo eje ya es real.

Los problemas, en lenguaje de quien usa el sistema, serían objetivos del PRD: armar el documento, partirlo en líneas, adornar una zona, verse como un estándar u otro, correr en otro sistema de ventanas, deshacer, y revisar ortografía o cortes de palabra. El nombre del patrón no está en el PRD.

### La estructura: un árbol, o una lista

El documento es una jerarquía. Un carácter, una imagen, una fila y una columna comparten interfaz: dibujarse, decir cuánto ocupan, decir si un punto cae dentro, y tener hijos. Una fila inserta y quita hijos. El cliente trata igual a la hoja y al grupo. Eso es Composite.

El libro se queda con un árbol estricto. Menciona que compartir glifos ahorraría memoria y formaría un grafo, y que Flyweight serviría, y lo deja para después. El índice entero para nombrar un hijo es flojo si los hijos viven en una lista enlazada. La estructura de datos no debería asomar en la operación.

En el arnés, Composite entra cuando el dominio es de verdad un árbol: reglas que se anidan, un documento que se recorre como árbol. Una lista de filas no lo es. El árbol de componentes de Angular o Next ya es el del framework. Una feature no inventa una clase `Glyph` con `Draw(Window)`. En estos stacks el dominio no recibe la ventana. La UI dibuja. El dominio guarda la estructura si la regla es de dominio. Flyweight espera una medición, igual que el afinado de Code Complete. Compartir nodos complica el padre. Hasta que el AC lo pida, el árbol no se comparte.

El trato uniforme tiene un límite, y el capítulo lo avisa desde el principio. Algunas operaciones solo tienen sentido en ciertos nodos: un análisis de texto no dice nada de una imagen. Si la interfaz común se llena de operaciones que la mitad de los nodos ignora, el árbol uniforme dejó de ayudar. Ese costo va en el `D-n` de un Composite.

### El formateo: un algoritmo, o dos

Partir glifos en líneas es un algoritmo que puede cambiar: uno simple, o el de TeX. El libro separa el contenido (`Composition`) del algoritmo (`Compositor`). El primero le pide al segundo que componga, y el segundo inserta filas y columnas. Se puede cambiar el algoritmo sin tocar los glifos, y al revés. La interfaz de los hijos ya permite insertar y quitar. Eso es Strategy. La clave es que un algoritmo nuevo no obligue a cambiar esa interfaz.

Un solo algoritmo es una función. Strategy entra cuando hay un segundo algoritmo real y el producto elige entre ellos. Partir `Composition` y `Compositor` el primer día, con un solo corte de línea, es la clase de más.

Hay dos algoritmos porque hay un compromiso que el usuario puede querer mover: calidad contra velocidad, o velocidad contra memoria. Ese compromiso es lo que el PRD declara, con su número si lo tiene. El capítulo pide poder cambiar el algoritmo al menos al compilar y, si se puede, en ejecución. Son dos necesidades distintas. Si el algoritmo se fija al compilar o al arrancar, alcanza un parámetro o la raíz de composición. El objeto que se cambia con el sistema andando hace falta cuando el usuario elige en ese momento.

### El adorno: envolver uno, no heredar el borde

Un borde puede contener al glifo, o el glifo puede saber que tiene borde. El libro elige lo primero: el código del borde no entra en cada subclase, y el cliente no distingue al glifo pelado del glifo con borde. Ambos reciben "dibújate". `MonoGlyph` guarda un componente y reenvía todas las operaciones. La subclase redefine una: dibujar el borde y luego pedir al interior que se dibuje. El scroll es otro envoltorio. El envoltorio tiene un hijo. El composite tiene muchos. Eso es Decorator.

Reenviar todo se parece al middle man. Aquí el envoltorio añade una conducta visible: el borde, la barra. Sin esa conducta, el reenvío se borra. Una clase abstracta de envoltorio con una sola subclase es generalidad especulativa. El segundo adorno, o la necesidad de apilar borde y scroll sin que el cliente lo note, es el momento. Hasta entonces, el borde se dibuja en el componente que el AC nombra. La costura observa el borde, no el tipo del envoltorio.

La señal de que heredar ya no sirve es la clase por combinación: con borde, con scroll, con borde y scroll. El orden en que se apilan los envoltorios cambia lo que se ve. Con el borde por fuera del scroll, el borde se queda quieto. Con el borde por dentro, se desplaza con el texto. Las dos composiciones son válidas y el cliente no distingue el tipo. Pasa igual con los envoltorios de infraestructura del arnés: reintento, caché, telemetría. Quién envuelve a quién es comportamiento. Lo decide el `D-n` y se arma en la raíz de composición. Si un AC depende de ese orden, la costura lo observa.

### El estándar visual: una familia, no una fábrica por costumbre

Subclases por cada control y cada estándar (scroll de Motif, botón de Presentation Manager) explotan y se mezclan: un menú de un estándar en medio de una aplicación de otro, porque un `new` se escapó. El libro crea los controles con una fábrica. El cliente pide "un scroll" y no nombra Motif. Una fábrica concreta produce toda la familia, y se usa siempre la misma. Cambiar de estándar es cambiar la fábrica al arranque y reconstruir la interfaz. Los tipos de producto se mantienen. Lo que cambia es la familia. Por eso es Abstract Factory y no una fábrica de un solo producto. Un registro de fábricas permite sumar una sin tocar el `if` del arranque. En una plataforma sin Motif, esa fábrica ni se enlaza.

En el arnés hay un kit de UI por stack. Una familia. No hay fábrica. Abstract Factory entra si el PRD exige dos estándares reales, intercambiables, con el mismo conjunto de controles. La fábrica vive en la raíz de composición, se elige una vez, y el dominio no menciona al estándar. Elegirla en cada pantalla vuelve a mezclar familias.

El libro deja la fábrica en una variable que todos conocen, y sugiere Singleton para cuidarla. De esa parte el arnés toma el momento: la fábrica se inicializa después de saber cuál es el estándar y antes de crear el primer control. El acceso global no se toma.

### El sistema de ventanas: un eje no es un puente

A primera vista, otro sistema de ventanas parece la misma fábrica. No lo es. Las jerarquías de los vendedores no comparten una clase base de producto, y no se puede reescribir el sistema de ventanas. Falta el producto abstracto que la fábrica necesita. El libro separa la ventana de la aplicación (`Window`) de la implementación de plataforma (`WindowImp`). Cada una tiene su jerarquía. La ventana guarda la implementación y le delega el rectángulo de dispositivo. Una fábrica del sistema crea la implementación concreta (X o Presentation Manager). Eso es Bridge: dos jerarquías que cambian por separado.

Si solo hay una plataforma, eso es un Adapter en el puerto, no un puente. El stack ya aísla HTTP, base de datos y ventana. Una feature no añade `Window` y `WindowImp`. Bridge espera dos ejes ya presentes: la abstracción propia y más de una implementación que no controlamos. Con un eje, el puente es una indirección vacía.

Una abstracción sobre varios sistemas ajenos falla por los dos lados. Reducida a lo que todos comparten, no deja usar lo bueno de ninguno. Ampliada a todo lo que alguno ofrece, no hay quien la aprenda, y se mueve con cada versión de cada proveedor. El libro se queda en el medio: lo que la aplicación necesita, dicho en sus términos. En el arnés eso es el puerto. Se escribe para el caso de uso que lo llama, no para calcar al proveedor. La interfaz de implementación sí puede parecerse a la plataforma, con sus rarezas, porque el dominio no la ve. Vale también con un solo proveedor y un Adapter.

La señal de que hay dos ejes es la multiplicación: una clase por cada clase de ventana y por cada plataforma. El libro descarta esa salida, y también la de mantener una versión de cada clase por plataforma.

### Deshacer: si el AC lo pide

Las operaciones del usuario están repartidas, y deshacer no puede ser un caso especial en cada una. Guardar o salir no se deshacen. El número de niveles no debería tener un tope arbitrario. El libro encapsula la petición: ejecutar, deshacer, y saber en ejecución si esa petición se puede deshacer (un cambio de fuente que no cambió nada no entra en la historia). Una lista guarda lo ejecutado, con una marca en el presente. Deshacer camina a la izquierda. Rehacer, a la derecha. Una operación nueva que no es rehacer corta el tramo rehecho. Eso es Command.

Sin un AC de deshacer, no hay lista de comandos. Envolver cada clic "por si luego hay undo" adelanta el patrón. Si el PRD pide deshacer, el `D-n` es Command, y la historia es de esa feature. No es un bus de comandos del framework. Guardar y salir quedan fuera de la historia, como dice el capítulo.

El capítulo trae un segundo motivo para el comando: la misma operación se pide desde un menú, un botón o un atajo, y no debe quedar atada a un control. Para el libro una función suelta no alcanzaba: no guarda estado, no se deshace y se extiende mal. Una función con su estado capturado, o el caso de uso al que llaman todas las entradas, cubre hoy ese motivo sin una jerarquía de comandos. Lo que sigue pidiendo un objeto es guardar la petición: la historia que el AC pide. Cada comando guarda lo que necesita para revertirse. Ese estado guardado es el costo que el `D-n` nombra.

### Recorrer y analizar: el visitante cuando la estructura ya no se mueve

Hace falta recorrer el árbol sin mezclar el recorrido con la ortografía. Un iterador guarda el estado del recorrido. Otro recorrido es otra subclase, sin tocar los glifos. Dos recorridos pueden estar vivos a la vez. El iterador no es solo para árboles: sirve para colecciones. El lenguaje de hoy ya trae el suyo. No se escribe `PreorderIterator` si el lenguaje recorre la estructura.

La ortografía no debe ser una cadena de `dynamic_cast` a carácter, fila e imagen. Ese código se rompe al sumar un tipo. Meter `CheckMe` en cada glifo también falla: cada análisis nuevo toca todas las clases, y la interfaz del glifo deja de verse como estructura. El libro saca el análisis del glifo. El glifo acepta un visitante y se identifica. Ortografía y guionado son dos visitantes. Sumar un análisis no toca los glifos.

La pregunta que el capítulo hace obligatoria: qué jerarquía cambia más a menudo. El visitante conviene cuando se suman análisis y la estructura está quieta. Un glifo nuevo obliga a actualizar la interfaz de todos los visitantes, con una operación `Visit` para ese tipo. Si cada feature trae un nodo nuevo y el análisis es uno, el visitante es el rediseño caro. En ese caso el análisis vive en un solo lugar, o en el nodo, y no se abre la jerarquía de visitantes. El algoritmo de ortografía, si hay más de uno, puede ser Strategy. Con uno, es una función.

### Lo que el cierre pide no hacer

Los siete problemas tienen un solo hilo: encontrar lo que varía y ponerlo detrás de un objeto. El capítulo lo repite en el formateo, el adorno, la plataforma, la petición, el recorrido y el análisis. En el arnés la pregunta va antes: si eso ya varía.

Ninguno de los ocho es exclusivo de un editor. Un portafolio puede ser Composite. Un compilador puede cambiar de algoritmo con Strategy. Casi cualquier interfaz usa Decorator y Command. El libro invita a buscarles otro uso. En el arnés esa invitación no es una feature. Es la prueba de que el patrón se reconoce cuando el problema vuelve, no de que Lexi se copie entero.

| Problema de Lexi | Patrón | Entra cuando | No entra cuando |
| --- | --- | --- | --- |
| Árbol de piezas uniformes | Composite | El dominio se anida. | La colección es plana, o el árbol ya es el del framework. |
| Más de un algoritmo de armado | Strategy | El producto elige entre algoritmos reales. | Hay un solo algoritmo. |
| Adorno apilable y transparente | Decorator | El envoltorio añade conducta y se apila. | Un borde se dibuja en el propio componente. |
| Varias familias de controles | Abstract Factory | El PRD tiene dos estándares, con los mismos tipos de control. | El stack trae un solo kit. |
| Abstracción propia y varias plataformas ajenas | Bridge | Los dos ejes ya varían. | Hay una plataforma. Eso es un Adapter. |
| Deshacer y rehacer sin tope | Command | El AC pide la historia. | Cada clic se envuelve por si acaso. |
| Recorrer sin acoplar el recorrido | Iterator | El del lenguaje no alcanza. | El lenguaje ya recorre. |
| Muchos análisis, estructura quieta | Visitor | Se suman análisis y los nodos no. | Cada feature suma un tipo de nodo. |

## Matriz y conflictos cerrados

Las filas del implementer y del revisor quedan aquí para que producto y leader sepan qué se exigirá después. Su detalle está en las skills de los capítulos 3 a 6.

### Matriz del capítulo 1

| Fase | Criterio |
| --- | --- |
| PRD | El problema y el eje que varía, en lenguaje de quien usa el sistema. Sin nombre de patrón y sin clases. |
| SDD | Un `D-n` nombra el patrón solo si el eje ya es real, con la alternativa descartada y el costo. La raíz de composición es el único lugar de las clases concretas. |
| Plan vertical | Hasta cinco pasos de comportamiento. Sin participantes del patrón y sin archivos. |
| Implementer, sombrero de feature | El código más simple que pone la costura en verde. Sin fábrica, sin estrategia y sin jerarquía. |
| Implementer, sombrero de refactor | El patrón entra si el olor está y el verde se mantiene. Nombres de dominio. Muestras del stack, no del libro. |
| Revisor | Interfaz de un solo uso, delegación que solo reenvía, herencia para reusar, patrón cuyo eje no está en el PRD ni en el diff. |
| Stack | El framework ya contiene los patrones de la arquitectura. Una feature no los reinventa. |

### Conflictos cerrados del capítulo 1

* "Aplicar el patrón en siete pasos en cuanto se elige" frente a los dos sombreros. Gana el arnés. La elección puede quedar en el `D-n`. Las clases entran con el test ya verde, o no entran.
* El nombre del rol (`LayoutStrategy`) en la clase frente al nombre del dominio. Gana el dominio. El patrón se nombra en el `D-n`.
* Programar siempre contra una interfaz frente a la interfaz de un solo implementador. Gana el puerto real o el adaptador que el stack pide. La interfaz ornamental no se crea.
* Delegar para que sea flexible frente al middle man. Delegar solo si el delegado se cambia de verdad y eso simplifica. Reenviar cada método sin variación se rechaza.
* Diseñar reusable por si el futuro cambia frente a YAGNI. El motivo de rediseño cuenta cuando ya ocurrió. Anticipar los ocho motivos en cada feature no se hace.
* Muestras de C++ y Smalltalk frente al idioma del stack. Gana el stack, con Context7 si la API importa.

### Matriz del capítulo 2

| Fase | Criterio |
| --- | --- |
| PRD | Los problemas de Lexi, si aplican, se escriben como comportamiento: deshacer, dos presentaciones, documento anidado. Sin los ocho nombres. |
| SDD | Un `D-n` por eje real. La fábrica o el puente, si existen, se eligen en la raíz de composición. El dominio no nombra la plataforma ni la ventana. |
| Candidatas | Una feature no instala los ocho. El eje que el PRD ya tiene es la candidata. El resto espera. |
| Implementer | El primer verde resuelve el AC sin el andamio del patrón. El patrón entra en el refactor cuando el segundo caso ya no cabe en el código simple. |
| Revisor | `Glyph` que recibe la ventana, fábrica de un solo producto, puente de una sola plataforma, visitante para un solo análisis, lista de comandos sin AC de deshacer. |

### Conflictos cerrados del capítulo 2

* Recorrer Lexi e instalar los ocho patrones en el esqueleto frente a un eje por candidata. El caso es un recorrido didáctico. Gana el arnés: `F-1` no es Lexi.
* El glifo se dibuja solo en una `Window` frente al dominio separado de la UI. Gana el stack. El dominio no recibe la ventana.
* Abstract Factory ante cualquier variación visual frente a un solo kit. Con un kit no hay fábrica.
* Bridge ante cualquier plataforma frente a Adapter. Un solo sistema ajeno es un adaptador en el puerto.
* `MonoGlyph` que reenvía todo frente al middle man. El reenvío se queda si el envoltorio añade una conducta que se apila. Si no, se dibuja en el componente.
* Visitor como forma por defecto de recorrer un árbol frente a la pregunta del propio capítulo. Si los nodos cambian más que los análisis, el visitante no se usa.
* Flyweight para compartir nodos desde el principio frente a medir. El libro lo pospone. El arnés también.
* La fábrica en una variable global o en un Singleton que todos conocen frente a la raíz de composición. Gana el arnés: se construye una vez en el arranque y se inyecta. El capítulo 3 (skill `design-patterns-creacionales`) cierra el mismo conflicto para Singleton.
