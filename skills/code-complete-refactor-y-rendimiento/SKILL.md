---
name: code-complete-refactor-y-rendimiento
description: "Usar en harness-flow en el paso Refactor del ciclo y cuando un AC pide rendimiento: cuando refactorizar, como hacerlo sin romper y medir antes de afinar. Code Complete, capitulos 24 a 26."
---

# Refactor y rendimiento (Code Complete, capítulos 24 a 26)

Esta skill decide cuándo un cambio es un refactor, cómo se hace sin romper el comportamiento y cuándo se permite afinar el rendimiento. Se usa en el rol implementer de harness-flow: en el paso Refactor del ciclo Red, Green, Refactor, y cuando un AC nombra un presupuesto de tiempo o de memoria. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el rol implementer, cuando estás por hacer una de estas cosas:

- Entrar al paso Refactor del ciclo, con la suite en verde.
- Preparar un commit `refactor:`.
- Decidir si un olor que viste se arregla ahora o se anota.
- Implementar un AC que nombra un presupuesto de tiempo o de memoria.
- Cambiar código "para que vaya más rápido" sin que un AC lo pida. Se carga para no hacerlo.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Catálogo de olores, técnicas de refactoring y dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). El catálogo de olores del capítulo 24 no se copia: sigue en Fowler. El patrón no se fuerza ni se inventa en el sombrero de feature. |
| Estructuras de datos, orden de magnitud, cuadrático oculto y \(N+1\) | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md). |
| Módulo profundo, largo de la rutina, definir el caso fuera de la existencia | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md). En el conflicto por el largo manda el módulo profundo. |
| Código heredado y cuánto se normaliza en una feature | [`arquitectura-heredada.md`](../../references/arquitectura-heredada.md). El trinquete y sus umbrales mandan sobre la estrategia de refactor del capítulo 24. |
| Diseño de la clase y de la rutina (capítulos 5 a 9) | Skill `code-complete-diseno-y-rutinas`. |
| Tablas de búsqueda y estructuras de control (capítulos 10 a 19) | Skill `code-complete-datos-y-control`. |
| Lista de tests, casos y depuración (capítulos 20, 22 y 23) | Skill `code-complete-pruebas-y-depuracion`. |
| Lectura del diff por el revisor (capítulo 21) | Skill `code-complete-revision`. |

## Reglas del paso

1. Refactoriza solo con la red de tests en verde. Sin red es una reescritura, y esa pide un AC o una enmienda. (cap. 24)
2. Haz un refactor chico cada vez. Recompila y vuelve a probar antes del siguiente. (cap. 24)
3. No muevas el comportamiento observable. Si un AC deja de cumplirse, el cambio era de feature. (cap. 24)
4. Separa los sombreros: el commit `refactor:` no toca el test, y el commit de la feature no ordena. (cap. 24)
5. Refactoriza durante la construcción, con el test todavía fresco. No lo dejes para después del release. (cap. 24)
6. Busca el olor y su técnica en el catálogo de Fowler del arnés. No copies ni inventes otro catálogo. (cap. 24)
7. Parte una rutina cuando tiene dos responsabilidades, no cuando el número de líneas incomoda. (cap. 24)
8. Usa un objeto nulo solo cuando el caso ordinario puede definirse fuera de la existencia. (cap. 24)
9. No afines sin un AC que nombre un presupuesto de tiempo o de memoria. (cap. 25)
10. Mide antes y después de cada cambio. Sin las dos mediciones, el cambio es una apuesta. (cap. 25)
11. Sigue el orden de palanca: requisitos y arquitectura, algoritmo y estructura de datos, compilador, y el afinado al final. (cap. 25)
12. Afina solo el punto caliente que el perfil señala, y vuelve a perfilar cada optimización. (cap. 25)
13. No decidas con la tabla de costos del libro ni con la experiencia de otra máquina, otro lenguaje u otro compilador. (cap. 25)
14. Aplica una técnica de afinado a la vez, y solo si se cumplen las tres: AC de presupuesto, perfil que señala el punto y mejora medida. (cap. 26)
15. Corrige un algoritmo cuadrático o un \(N+1\) con CLRS, antes de tocar el cuerpo del bucle. Eso no es afinado de código. (cap. 26)

## Checklist

### Cuándo refactorizar (cap. 24)

- [ ] ¿El olor que viste está en el catálogo de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), y vas a aplicar la técnica que el catálogo le asigna?
- [ ] ¿El mismo conocimiento quedó escrito en dos sitios del código que la feature tocó?
- [ ] ¿El cambio de esta feature te obligó a tocar en paralelo varias clases distantes, varios `switch` o dos jerarquías?
- [ ] ¿La rutina o la clase tiene dos responsabilidades? Esa es la razón para partirla. El largo, solo, no lo es.
- [ ] ¿La interfaz que tocaste sigue en un solo nivel de abstracción, o deja ver el interior: campo público, dato que solo pasa de mano en mano, clase que conoce el interior de otra?
- [ ] ¿Un comentario explica código difícil que un nombre mejor o una extracción harían claro?
- [ ] ¿Algún nombre ya no dice lo que la rutina hace?
- [ ] ¿Hay código "por si acaso" que ningún AC pide? Se quita.
- [ ] ¿El código está roto? Entonces no es refactor: vuelve al rojo y al verde.
- [ ] ¿El cambio que imaginas es tan grande que equivale a reescribir? Entonces pide un AC o una enmienda.
- [ ] ¿El olor está en código que la feature toca? Si está en otro sitio, ¿lo anotaste como hallazgo en vez de abrirlo ahora?
- [ ] ¿Quien llama a la rutina tiene que preparar un objeto antes y desarmarlo después? Entonces la interfaz no ofrece la abstracción que hace falta.

### Estrategia del refactor (cap. 24)

- [ ] Al agregar una rutina o una clase, ¿miraste si sus vecinas quedaron bien organizadas?
- [ ] Al arreglar un bug, ¿usaste lo que entendiste para mejorar el código propenso al mismo defecto?
- [ ] ¿La clase que tocas es de las que acumulan defectos o de las más enredadas? Ahí el refactor rinde más. Si pide rediseño, se pregunta.
- [ ] ¿Dejaste como está el código que nadie va a tocar?
- [ ] En código heredado, ¿lo nuevo queda del lado limpio de una interfaz, y lo viejo se pasa por partes, dentro de lo que el trinquete permite?
- [ ] ¿Guardaste un commit verde después de cada paso, además del punto de partida?
- [ ] ¿El cambio que deja el código más claro va como refactor, sin anotarlo como mejora de rendimiento que nadie midió?

### En qué nivel refactorizas (cap. 24)

- [ ] ¿Sabes en qué nivel está el cambio: dato, sentencia, rutina, clase o sistema?
- [ ] ¿Elegiste el nivel más bajo que quita el olor?
- [ ] Nivel de dato (un nombre, una constante, una variable con un solo uso, un tipo propio en vez de un primitivo): ¿el cambio queda dentro de la rutina o del tipo?
- [ ] Nivel de sentencia (una condición, una salida temprana, un condicional repetido que pasa a polimorfismo): ¿cada rama de la condición tiene un test antes de tocarla?
- [ ] Nivel de rutina (extraer, poner en línea, cambiar parámetros, separar la consulta de la modificación): ¿cambia la firma, y sabes quién la llama?
- [ ] Nivel de clase, implementación: ¿el cambio queda detrás de la interfaz, sin que quien la usa lo note?
- [ ] Nivel de clase, interfaz: ¿la interfaz que cambia es la costura pública o un contrato con otro servicio? Entonces es una decisión de diseño: para y pregunta.
- [ ] Nivel de sistema (cómo se crean los objetos, quién conoce a quién, la estrategia de errores, la fuente única de un dato ajeno): ¿lo decide el SDD? Entonces no entra en un commit `refactor:` sin preguntar.
- [ ] ¿Subiste el cuidado con el nivel: más alto el nivel, más chico el paso y más pronto la pregunta?

### Refactor sin romper (cap. 24)

- [ ] ¿La suite estaba verde antes de empezar, y el último commit verde es tu punto de retorno?
- [ ] ¿Tienes escrita la lista corta de pasos que lleva del código de ahora al que quieres?
- [ ] ¿Cada paso es un solo refactor, chico, que entiendes entero?
- [ ] ¿Recompilaste y corriste los tests después de cada paso, antes del siguiente?
- [ ] ¿El compilador y el linter del stack siguen sin avisos?
- [ ] ¿El commit `refactor:` deja los tests sin tocar? Si un test tuvo que cambiar, el cambio no era refactor.
- [ ] ¿La idea que apareció a mitad de camino quedó anotada como hallazgo, sin abrir un segundo refactor encima del primero?
- [ ] ¿Ajustaste el cuidado al riesgo: un renombre no pesa lo mismo que una firma, un esquema de datos o una condición booleana?
- [ ] ¿Trataste el cambio de una línea con el mismo rigor que el grande?
- [ ] ¿El interior quedó mejor que antes: menos duplicado, interfaz más simple, nombres más claros?
- [ ] ¿El refactor no tapa un "tocar hasta que funcione" ni evita una reescritura que hacía falta?
- [ ] ¿El revisor puede leer el refactor separado del commit de la feature?

### Antes de afinar (cap. 25)

- [ ] ¿Un AC nombra el presupuesto de tiempo o de memoria, y dice cómo se mide?
- [ ] ¿El código es correcto y la suite está verde antes de afinar?
- [ ] ¿El presupuesto se cumple cambiando un requisito o un `D-n` (el almacén, el corte del servicio, el momento del cálculo)? Eso se pregunta, no se decide en el bucle.
- [ ] ¿Revisaste el algoritmo y la estructura de datos contra [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md): cuadrático oculto, \(N+1\), estructura que no corresponde al acceso?
- [ ] ¿Sacaste del camino caliente la entrada y salida, la red y las llamadas al sistema que no hacen falta?
- [ ] ¿Mediste con el build y las opciones de optimización que el stack usa en producción, no con el de depuración?
- [ ] ¿Mediste con un perfilador o un benchmark del stack, con datos de tamaño real, y sabes cuál es el punto caliente?
- [ ] ¿La medición se repite: misma máquina, mismo dato, varias corridas?
- [ ] ¿El afinado de código es el último recurso que te queda?
- [ ] ¿El presupuesto mide la operación entera que la persona espera, y no la velocidad de una rutina?
- [ ] ¿La lentitud viene de un defecto: una traza encendida, un índice que falta, memoria que no se libera, trabajo escondido en un constructor? Eso sigue el camino del bug, no el del afinado.
- [ ] ¿Mides solo el tramo que afinas, sin el arranque ni el costo de medir? ¿El punto caliente es trabajo y no espera?

### Al afinar (cap. 25 y 26)

- [ ] ¿Aplicas una técnica a la vez, y solo en el punto caliente?
- [ ] ¿Mediste después de cada cambio con la misma medición de antes?
- [ ] ¿Revertiste el cambio que no mejoró o que empeoró?
- [ ] ¿Probaste más de una alternativa en el mismo punto antes de quedarte con una?
- [ ] ¿Probaste primero las técnicas que casi no dañan la lectura (salir en cuanto hay respuesta, sacar del bucle lo que no cambia, guardar un valor ya calculado, una tabla en lugar de lógica enredada) antes que las que sí la dañan (desenrollar o fundir bucles, poner una rutina en línea)?
- [ ] ¿La técnica sale de una medición en este stack, y no de la tabla del libro ni de la costumbre de otro lenguaje?
- [ ] ¿Volviste a medir con otro dato: otro tamaño, otra distribución?
- [ ] Si guardas un valor ya calculado, ¿sabes cuándo deja de valer, y hay un test que lo cubre?
- [ ] ¿Dejaste fuera la aritmética de punteros y el ensamblador a mano?
- [ ] ¿El afinado quedó fuera del commit de la feature y del commit `refactor:`, con las dos mediciones en la evidencia del AC?
- [ ] ¿Un comentario dice por qué el código quedó menos legible y qué medición lo justifica?
- [ ] ¿El benchmark queda en el repo, para volver a medir cuando cambie el compilador, el runtime o una dependencia?

## Capítulo 24 — Que el cambio mejore el interior

El código cambia durante la construcción, no solo después del release. Codificar, depurar y probar la unidad se llevan del 30 % al 65 % del esfuerzo. Si fuera un trámite, bastaría el 20 % o el 30 %. Los requisitos se mueven cerca de un 1 % a un 4 % al mes (Jones 2000) y el código se mueve con ellos.

La regla cardinal: la evolución mejora la calidad interna. El refactor, en la definición de Fowler que el capítulo adopta, cambia la estructura para que se entienda y se modifique más barato, sin cambiar el comportamiento observable. Los dos sombreros ya separan ese cambio del cambio de conducta. El commit de `refactor:` no toca el test. El commit de la feature no aprovecha para "ordenar".

Los olores que el capítulo lista (duplicado, rutina larga, bucle hondo, cohesión pobre, interfaz que ya no abstrae, lista de parámetros larga, cambios que siempre tocan las mismas clases distantes, subclase que usa poco del padre) tienen dueño en [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). No se copian aquí. "Más larga que una pantalla" choca con el largo ya cerrado en el capítulo 7 (skill `code-complete-diseno-y-rutinas`): se parte si hay dos responsabilidades, no si el número de líneas incomoda.

El refactor seguro del capítulo cabe en el ciclo que ya existe:

* Chico, y de uno en uno. Se recompila y se vuelve a probar antes del siguiente.
* Con la red de tests verde. Sin red, no es refactor: es una reescritura, y esa pide un AC o una enmienda.
* El comportamiento observable no se mueve. Si el AC deja de cumplirse, el cambio era de feature.
* La oportunidad buena es durante la construcción, con el test todavía fresco. Dejarlo para "después del release" es dejar que la calidad interna baje.

El objeto nulo, para no preguntar por ausencia en cada llamada, es una opción del capítulo. Se usa cuando el caso ordinario puede definirse fuera de la existencia, que es la regla de Ousterhout. No se instala un Null Object por el catálogo.

### Dónde rinde refactorizar

Los refactors posibles no se acaban, y cada uno rinde menos que el anterior. El capítulo da una guía para elegir:

* Al agregar una rutina o una clase, mira las vecinas. Lo nuevo suele dejar a la vista lo que estaba mal organizado.
* Al arreglar un defecto, usa lo que entendiste para mejorar el código propenso al mismo fallo.
* Ve primero a los módulos que acumulan defectos y a los más enredados. Son los que todos evitan tocar, y donde mejorar rinde más (Jones 2000; Henry y Kafura 1984).
* Mejora lo que tocas. Lo que nadie va a tocar se deja como está.
* En código heredado, traza una interfaz entre lo limpio y lo sucio, y pasa código de un lado al otro cada vez que lo tocas. Lo nuevo nace del lado limpio.

En el arnés esa frontera es el trinquete de [`arquitectura-heredada.md`](../../references/arquitectura-heredada.md). Sus umbrales dicen cuánto se normaliza en una feature. El olor que está fuera del código que la feature toca se anota como hallazgo.

### El cambio chico falla más

Quien cambia código tiene más de la mitad de probabilidad de equivocarse al primer intento (Yourdon 1986). El riesgo sube de una a cinco líneas cambiadas y después baja (Weinberg 1983). El cambio chico se trata con descuido: nadie lo relee ni lo ejecuta. Una organización que empezó a revisar los cambios de una línea bajó su tasa de error del 55 % al 2 % (Freedman y Weinberg 1982). Otra pasó del 86 % de cambios correctos al 99,6 % (Perrott 2004). El refactor de una línea pasa por los mismos tests y por el mismo revisor que el grande.

### Dos avisos que el capítulo razona

El código "por si acaso" se quita, y el capítulo dice por qué. El requisito futuro todavía no existe: se adivina mal, y lo adivinado se tira. Quien llega después cree que ese código está probado y revisado como el resto, y construye encima. Y es complejidad de más, que hay que probar y mantener. La mejor preparación para el cambio que viene es que el código de hoy sea claro y deje ver lo que hace y lo que no hace.

El otro aviso es el código que prepara un objeto antes de llamar a una rutina y lo desarma después. Dice que la interfaz de la rutina no ofrece la abstracción que necesita quien llama. Vale también al revés: tener el objeto en la mano y pasar sus campos uno por uno. Cuál es la interfaz correcta depende de qué abstracción promete la rutina. No hay una regla fija.

### Lo que no es refactor

El capítulo nombra dos abusos. Tocar código roto hasta que funcione no es refactor: el refactor parte de código que funciona. Y un refactor que no termina puede estar evitando una reescritura. Si la sesión se alarga, pregunta si ese tramo pide rediseño. Tampoco se deja una feature a medias con la idea de completarla "en el refactor".

## Capítulo 25 — Medir antes de afinar

Afinar el código es una forma de ir más rápido, y suele no ser la primera. Wulf advirtió que perseguir la eficiencia sin alcanzarla estropea más programas que ninguna otra causa. El orden del capítulo, de mayor palanca a menor:

1. Requisitos y arquitectura. Un `D-n` que elige el almacén, el corte del servicio o el momento del cálculo mueve más que un bucle reescrito.
2. El algoritmo y la estructura de datos. El orden de magnitud está en CLRS. Un \(O(N^2)\) o un \(N+1\) se corrige ahí, antes de tocar el cuerpo del bucle.
3. El compilador y sus opciones. El stack ya las trae. No se reescribe en ensamblador lo que el compilador hace.
4. El afinado de código, al final, y solo en el punto caliente.

El principio de Pareto: el 20 % de las rutinas consume el 80 % del tiempo (Boehm). Knuth midió que menos del 4 % de un programa suele llevarse más de la mitad del tiempo. Su propio perfilador pasaba la mitad del tiempo en dos bucles, y los mejoró en menos de una hora después de medir. Bentley cuenta un programa de unas mil líneas que pasaba el 80 % del tiempo en un sitio. Medir, cambiar ese sitio, volver a medir.

La experiencia de otra máquina, otro lenguaje u otro compilador no transfiere. La tabla de costos relativos del capítulo (llamada, aritmética, acceso a arreglo) es de su entorno y el propio texto dice que cambió desde la primera edición y que hay que volver a medirla. No se usa para decidir en 2026.

Sin un AC que nombre un presupuesto de tiempo o de memoria, no se afina. Sin una medición de antes y de después, el cambio es una apuesta: el daño a la lectura es seguro y la ganancia no. Cada optimización se vuelve a perfilar. Una que ayudó con un dato puede empeorar con otro.

### Rendimiento no es velocidad del código

A quien usa el sistema le importa cuánto tarda en hacer su trabajo, no cuánto tarda una rutina. Menos pasos para terminar la tarea rinde más que el mismo recorrido con código más rápido. El presupuesto de un AC se escribe sobre la operación que la persona espera, de punta a punta.

Muchos presupuestos de rendimiento son más estrictos de lo que el uso necesita. Boehm cuenta un sistema de TRW que pedía respuesta en menos de un segundo, con un costo estimado de 100 millones de dólares. Al estudiarlo, bastaban cuatro segundos el 90 % de las veces, y el costo bajó unos 70 millones (Boehm 2000). Antes de pagar un presupuesto, se pregunta si hace falta.

Más máquina puede salir más barata que afinar, y no deja código difícil de mantener. Es una decisión de infraestructura: se pregunta.

### Por qué no se afina sobre la marcha

* Antes de que el programa funcione entero no se sabe dónde está el cuello. Quien afina mientras escribe gasta casi todo el esfuerzo en código que no lo necesitaba.
* El rendimiento se arregla después con más facilidad que la corrección o la lectura. El trabajo de rendimiento hecho al final toca menos del 5 % del código.
* El compilador optimiza mejor el código directo que el rebuscado. Un afinado a mano puede estorbar una optimización más fuerte, y una versión nueva del compilador puede dejarlo inútil o dañino. Un buen optimizador puede dar del orden de un 40 % sin tocar el código, aunque en la prueba del capítulo unos compiladores dieron la mitad y otros nada. Muchas técnicas manuales dan del 15 % al 30 %.
* Menos líneas no es más rápido. No hay relación previsible entre el largo del fuente y la velocidad.

La excepción confirma el orden de palanca. Si el afinado del final no alcanza, el problema era de arquitectura, y los retoques locales tampoco lo habrían salvado. Donde la velocidad o el tamaño mandan de verdad, el riesgo se trata antes: el presupuesto va en el spec y el diseño se hace para cumplirlo, con un presupuesto por pieza. La mejor preparación mientras se escribe es código claro y modular: una pieza lenta se cambia sin tocar las demás.

### Dónde suele estar el tiempo

El perfil decide. Antes de leerlo, estos son los sospechosos de siempre:

* Entrada y salida que no hace falta. El capítulo midió el acceso en memoria del orden de mil veces más rápido que el mismo acceso a un archivo.
* Llamadas al sistema escondidas. Una clase base de una librería pedía la hora al sistema en su constructor, y el programa creaba decenas de miles de objetos. Quitar esa llamada rindió tanto como todos los demás cambios juntos.
* Recorridos que saltan por la memoria. El mismo doble bucle, con los índices en el otro orden, cambió el tiempo entre dos y mil veces según la máquina.
* Defectos. Una traza de depuración encendida, memoria que no se libera, una tabla sin índice, una espera por algo que no existe. El capítulo cuenta una operación lenta que nadie entendía: la tabla no tenía índice, y ponerlo la aceleró treinta veces. En otro caso, cambiar una búsqueda lineal por una tabla hash no movió el tiempo, porque el tiempo se iba en un defecto del asignador de memoria.

Lo último importa para el arnés. Una lentitud que viene de un defecto no es afinado. Sigue el camino del bug, con su rojo y su verde, o se anota como hallazgo si está fuera de la feature. El índice que la consulta necesita no espera un AC de presupuesto: es parte de escribir bien la consulta.

### Medir bien, y contar con fallar

La medición cubre solo el tramo que se afina. Se mide el tiempo que el proceso consumió, no la hora del reloj, para que otra carga de la máquina no entre en la cuenta. Se descuentan el arranque y el costo de medir. Hay que mirar que el punto caliente sea trabajo y no espera: Bentley cuenta un equipo que aceleró diez veces el bucle donde el sistema pasaba la mitad del tiempo, y era el bucle de espera.

Más de la mitad de los intentos de afinado no mejora nada o empeora. En el caso más agresivo que el autor cuenta, dos tercios de lo que probó no sirvió, y la meta se alcanzó sumando muchas mejoras chicas: ninguna, sola, bastaba. Revertir es el resultado normal de un intento, no un fracaso. Ese mismo caso terminó en el código menos legible que el autor escribió. Ese es el precio.

Quien afina se compromete a volver a medir cada vez que cambia el compilador, el runtime o una librería. El benchmark queda en el repo para eso.

## Capítulo 26 — Las técnicas, solo con el perfil en la mano

El capítulo recorre lógica, bucles, transformaciones de datos, expresiones, rutinas y el salto a un lenguaje de más bajo nivel: salir temprano de un caso, desenrollar, bajar la fuerza de una operación, aplanar un arreglo, guardar un valor ya calculado, reescribir en línea, pasar a punteros. Los resultados varían con el lenguaje, el compilador, la librería y las opciones. Sin medir esa combinación, no se sabe si ayuda o empeora. La primera idea casi nunca es la mejor, y tampoco la segunda hasta que el perfil lo diga.

El propio cierre del capítulo baja el tono: en esta edición hubo que repetir muchas pruebas de un millón a cien millones de veces para ver una diferencia. En un programa de escritorio o en un servicio de negocio, esa diferencia no se nota. Sigue importando donde hay un presupuesto duro de tiempo o de espacio. El afinado cambia complejidad, lectura y mantenimiento por velocidad, y obliga a reprofilar siempre.

Esas técnicas no entran al sombrero de feature ni al de refactor. Entran, de una en una, cuando se cumplen las tres: el AC pide el presupuesto, el perfil señala el punto, y la medición de después muestra la mejora. La aritmética de punteros y el ensamblador a mano quedan fuera de estos stacks. El arreglo de un \(N+1\) o de un algoritmo cuadrático no es afinado de código: es el paso 2 del capítulo 25, y ya tiene dueño en CLRS.

### El afinado es lo contrario de un refactor

El capítulo llama a estas técnicas "anti-refactorings": empeoran la estructura a cambio de velocidad. Lo son por definición. Una técnica que no cuesta lectura no necesita permiso: es escribir bien.

De ahí sale una distinción. Sacar del bucle una expresión que no cambia y darle nombre, o nombrar una subexpresión repetida, deja el código más claro. Ese cambio se justifica por la lectura y va como refactor, con sus reglas. No se anota como mejora de rendimiento sin medirla. Lo que deja el código peor es afinado, y pide las tres condiciones.

Un AC de memoria rara vez se cumple afinando código. El tamaño baja rediseñando las clases y los datos. Y una buena partición en rutinas chicas es la mejor base para afinar: el cambio se hace en un sitio y lo reciben todos los que llaman.

### Qué rompe cada técnica

Esta tabla no invita a aplicarlas. Si una entra, con sus tres condiciones, el defecto que suele traer es este. Sirve a quien la aplica y a quien la revisa.

| Técnica | Riesgo |
| --- | --- |
| Sacar la condición fuera del bucle y duplicar el bucle | Dos bucles que hay que mantener iguales. |
| Fundir dos bucles | Los rangos dejan de coincidir más adelante, o cambia el orden respecto del resto del código. |
| Desenrollar | Error de uno en el tramo que recoge los elementos sobrantes. |
| Ordenar las pruebas por frecuencia | Depende de la distribución del dato, que cambia. En la forma `switch`, dos de los tres lenguajes medidos no ganaron nada o perdieron. |
| Guardar o precalcular un valor | Más código y más estado. Rinde solo si generar el valor es caro y se pide muchas veces el mismo. El valor guardado puede quedar viejo. |
| Evaluación perezosa | El costo no desaparece: pasa al primer uso. |
| Bajar la fuerza de una operación | La teoría no siempre se cumple. En una prueba del capítulo, el código "más barato" salió más lento. |
| Poner una rutina en línea | En máquinas actuales la llamada casi no cuesta. Es tan probable empeorar como mejorar. |

## Matriz y conflictos cerrados

Filas de la matriz de la Parte V que tocan los capítulos 24 a 26. La fila del revisor nombra también el test y la depuración: su criterio está en la skill `code-complete-pruebas-y-depuracion`.

| Fase | Criterio |
| --- | --- |
| Implementer, refactor | Con la red verde, de a uno, sin mover el comportamiento. Commit distinto del de la feature. Si la misma clase acumula defectos, se rediseña. |
| Implementer, afinado | Solo con AC de presupuesto y con medición de antes y de después. Antes, el algoritmo y el acceso a datos. |
| Revisor | Defectos que el test no ve: el borde que falta, el test que calcula el esperado con la misma lógica, el parche que no toca la causa, el refactor mezclado con la feature, el micro-afinado sin perfil. |

Conflictos cerrados:

* "Partir toda rutina más larga que una pantalla" (capítulo 24) frente al módulo profundo. Sigue cerrado como en el capítulo 7 (skill `code-complete-diseno-y-rutinas`).
* Catálogo de micro-afinados (desenrollar, punteros, bajar la fuerza, ensamblador) frente a medir y frente a CLRS. Sin AC de presupuesto y sin perfil, no se aplican. La tabla de costos del libro no elige técnica en 2026.
* Agregar tests nuevos y borrar los obsoletos dentro del refactor (capítulo 24) frente al commit `refactor:` que no toca el test. Gana el arnés. Si un test tiene que cambiar, el cambio no era refactor.
* Juntar varios refactors de bajo riesgo en un solo paso y solo volver a probar (capítulo 24) frente a uno por vez. Gana el arnés: uno por vez, y el cuidado sube con el riesgo.
