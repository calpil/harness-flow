---
name: design-patterns-revision
description: "Usar en harness-flow al revisar el diff de una feature (rol revisor) cuando el cambio introduce una interfaz, una jerarquia, una fabrica o una indireccion: patron sin eje de variacion, patron fuera de su capa y patron confundido con otro, por checklist. Design Patterns (GoF), capitulo 6 y la lista de revision de los demas."
---

# Revisión de patrones en el diff (Design Patterns, capítulo 6)

Esta skill decide qué mira el revisor cuando el diff trae una interfaz, una jerarquía, una fábrica o una indirección: si el patrón tiene motivo, si está en su capa y si es el que dice ser. Es la skill del paso revisor de este libro: resume en una sola lista lo que las demás skills `design-patterns-*` le piden a quien escribe, para que quien revisa audite lo mismo. Se lee junto con `code-complete-revision` y `pragmatic-programmer-revision` y no repite sus preguntas. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

- Eres el revisor aislado y el diff introduce una interfaz, una jerarquía, una fábrica o una indirección. Ese es el alcance de la norma `patrones`. Cárgala antes de juzgar la primera abstracción nueva.
- Vas a llenar la fila `patrones` de `## Normas auditadas`. Esta skill pertenece a la norma `patrones`: con `patrones | si`, `gate.py revision` exige esta skill leída en la feature. Léela con el comando del briefing, que registra la lectura.
- La feature activa la norma cuando el diff declara una interfaz o un tipo con nombre de patrón (`Factory`, `Adapter`, `Strategy` y los demás del catálogo). Entonces `patrones` sale en `MATERIAS DETECTADAS` y su fila no puede ir como `no`.
- Un tipo con nombre de patrón activa además la skill de catálogo de su familia. El briefing la marca `[exigida]` y el gate la pide leída.
- Sin esa señal decides tú la fila contra el alcance de la norma. Un patrón que no lleva su nombre no se detecta solo: una jerarquía o un envoltorio sin sufijo también es materia. Un `no` dice qué tiene el diff para que no aplique.
- Eres el implementer y vas a entregar al review. Pasa la lista por tu propio diff antes.

Lo que esta skill no cubre:

| Tema | Dueño |
| --- | --- |
| El veredicto por AC, el formato del acta y las severidades | El briefing (`revision.py --briefing`). Manda sobre esta skill. |
| Catálogo de los 23 patrones, capa hexagonal de cada uno, dos sombreros y olores | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), norma `refactor`. El nombre del patrón es vocabulario. La matriz de capa no cambia y esta skill no la copia. |
| Módulos y YAGNI: pass-through, classitis, módulo profundo | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), norma `diseno`. Una delegación que solo reenvía sigue siendo un middle man. |
| Costura y TDD | [`vertical-slice.md`](../../references/vertical-slice.md). El patrón no entra en el primer verde. Entra en el sombrero de refactor, si el olor ya está. |
| Datos y fronteras: concurrencia, sistemas distribuidos, tiempo real | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) y [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md). El libro de 1994 no los cubre. |
| Límites de capa de cada stack | El bloque `REGLAS DEL STACK` del briefing y las skills de revisión del stack. |
| Errores tragados, barricada, rutinas, datos, control, tests y comentarios | La skill `code-complete-revision`. |
| Ventanas rotas, duplicación, acoplamiento y redacción del hallazgo | La skill `pragmatic-programmer-revision`. |
| Tope de dos rondas, cero nitpicking | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md), norma `revision` |
| Si un patrón entra a un `D-n` del SDD o al plan del spec | La skill `design-patterns-cuando-entra-un-patron` (capítulos 1 y 2). |
| El fondo de cada pregunta de los bloques por familia | La skill `design-patterns-*` que nombra cada bloque de la checklist. |

## Reglas del paso

1. Juzga el porqué antes que la forma. Un patrón se reconoce por el problema que resuelve en este código, no por el dibujo ni por el sufijo de la clase (cap. 6).
2. Busca el eje de variación en tres lugares: un AC, un `D-n` del SDD o un segundo caso real en el código. "Podría extenderse" no es ninguno de los tres (cap. 6).
3. La severidad sale del registro de normas (`scripts/normas.py`), no de esta skill. Esta skill no crea hallazgos. De la norma `patrones` son dos, las dos mayores, y se citan tal cual en las reglas 4 y 5.
4. Primera línea `audita` de `patrones`: "MAYOR: Speculative Generality: un patron o una abstraccion sin eje de variacion real, que ningun AC pide (interfaz con una sola implementacion sin motivo de test, fabrica vacia)" (cap. 6).
5. Segunda línea `audita` de `patrones`: "MAYOR: un patron aplicado fuera de su capa: fabricas o cableado fuera del composition root, logica de negocio dentro de un Adapter" (caps. 3 y 4).
6. Un método o una clase que solo reenvía no es de `patrones`. Cae en la norma `diseno` (pass-through) o en `refactor` (Middle Man), con la severidad de esa norma (cap. 4).
7. El dominio que conoce la infraestructura es de la norma `diseno` (fuga entre capas) y de las reglas del stack del briefing. Lleva esa severidad (cap. 4).
8. Lo demás que encuentres con esta lista va a `## Observaciones` como menor: un patrón confundido con otro, el nombre del rol en la clase, un costo sin decir (caps. 3 a 5).
9. Pedir un patrón que el código no necesita no es un hallazgo: es gusto del revisor. No lo escribas, tampoco como observación (cap. 6).
10. Usa el nombre del patrón para describir lo que ves, con su cita. No lo uses como orden de construcción (cap. 6).
11. Deja pasar el código plano. Un `if`, un `new` en la raíz o una función no piden patrón mientras el segundo caso no exista (cap. 6).
12. Deja pasar la densidad: un módulo profundo que cumple dos intenciones reales no se parte. Lo que se marca es la sarta: una clase por patrón, con el nombre del libro en cada una (cap. 6).
13. Una clase que el spec no nombra no es por eso alcance no pedido. Del refactor salen piezas que el análisis no tenía. Júzgala por su eje (cap. 6).
14. Si una skill `design-patterns-*` aparece marcada `[exigida]` en tu briefing, léela con el comando del briefing antes de escribir la fila `patrones`. Con `patrones | si | ok`, la última celda dice qué miraste: el eje y la capa de cada abstracción nueva, con una cita.

## Checklist

La lista tiene cuatro partes: el motivo, la capa, un bloque por familia del catálogo y tu propia revisión. Cada bloque de familia nombra la skill que tiene el fondo. Si una pregunta te deja en duda, lee esa sección de la skill antes de marcar un hallazgo.

Dónde cae lo que encuentras. La severidad de cada fila está en el briefing, no aquí:

| Lo que encuentras | Dónde cae |
| --- | --- |
| Una interfaz, una jerarquía, una fábrica o un patrón sin eje real, que ningún AC pide | Norma `patrones`, primera línea (regla 4) |
| Una fábrica o el cableado fuera de la raíz de composición. Lógica de negocio dentro de un Adapter | Norma `patrones`, segunda línea (regla 5) |
| Un método o una clase que solo reenvía, sin traducir ni añadir nada | Norma `diseno` (pass-through) o norma `refactor` (Middle Man) |
| Una clase por patrón que dispersa un flujo que cabía en un módulo | Norma `diseno` (classitis) |
| El dominio nombra un tipo de la infraestructura | Norma `diseno` (fuga entre capas) y las reglas del stack del briefing |
| Una petición que nadie atiende y que sale como éxito | Norma `construccion` |
| Lo demás: un patrón confundido con otro, el nombre del rol en la clase, un `D-n` sin costo, una hoja con operaciones de hijos, una comparación de identidad contra un envoltorio | `## Observaciones`, como menor |

Si el defecto impide cumplir un AC, la fila de ese AC es `falla`. Eso lo decide el briefing, no esta lista.

### El patrón tiene motivo (cap. 6)

- [ ] ¿Existe en el código el eje de variación: un segundo concreto, un segundo algoritmo o un segundo estado, en el diff o en la base de la rama?
- [ ] ¿Algún AC pide lo que el patrón da (deshacer, duplicar, elegir entre variantes, dos familias)? ¿O lo nombra un `D-n` del SDD con su eje?
- [ ] ¿Hay una interfaz con una sola implementación? ¿Tiene motivo de test: un doble que algún test del diff usa, o un adaptador de test que el stack ya pide?
- [ ] ¿Una función, un `if` o un `new` en la raíz bastaba para pasar los mismos tests?
- [ ] ¿La evidencia justifica la abstracción con "queda reusable", "por si mañana" o "es más flexible", sin un segundo cliente en el código?
- [ ] ¿El patrón trae piezas que ningún AC usa: un método vacío, un parámetro sin lector, un gancho que nadie redefine?
- [ ] Si el diff refactoriza hacia un patrón: ¿el dolor se ve en el código de antes (el condicional repetido, el segundo caso que ya no cabía)?
- [ ] ¿La evidencia o el `D-n` dicen el costo del patrón y la alternativa descartada, o solo su nombre?

### El patrón está en su capa (caps. 3 y 4)

La capa de cada patrón está en la matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), sección 4. Esta skill no la copia. Léela con el comando del briefing: `normas.py --ref refactor --seccion matriz`.

- [ ] ¿Las fábricas, los builders de arranque y el cableado de dependencias están en la raíz de composición que nombran las reglas del stack?
- [ ] ¿Alguna clase del dominio o de la aplicación construye su dependencia concreta, o la pide a un `Instance()`, a un localizador o al contenedor?
- [ ] ¿El Adapter traduce y nada más? ¿O decide negocio: valida una regla, calcula un importe, elige un estado?
- [ ] ¿Un Decorator o un Proxy de infraestructura cambia el resultado de negocio, además de añadir lo transversal (telemetría, caché, reintento, outbox)?
- [ ] ¿El dominio nombra un tipo de la infraestructura o de una librería: un cliente HTTP, una fila de la base, un tipo del framework? (norma `diseno` y reglas del stack)
- [ ] ¿Una regla de negocio quedó en el adaptador porque ahí estaba el dato, en vez de en la Strategy o el State del dominio?
- [ ] ¿El patrón que el diff añade duplica uno que el stack ya trae: el middleware como cadena, las señales del framework como observador, el caso de uso como fachada?

### Creacionales (cap. 3, skill `design-patterns-creacionales`)

- [ ] ¿Hay una fábrica de un solo producto, o una fábrica abstracta con una sola familia concreta?
- [ ] ¿Hay una subclase que solo existe para devolver otro producto, sin que hiciera falta por otra razón?
- [ ] ¿Hay un builder con una sola representación, o con pasos vacíos que ninguna representación usa?
- [ ] ¿Hay `Clone` o copia en tipos que ningún AC duplica? ¿La copia comparte estado que el clon debía tener propio?
- [ ] ¿Hay un `Instance()`, un `getInstance` o un estático que da acceso global a un objeto único, en vez de construirlo una vez en la raíz e inyectarlo?
- [ ] ¿La fábrica se elige una vez en el arranque, o se llama desde cada pantalla y cada caso de uso?
- [ ] ¿El nombre dice otra cosa que el código: un "builder" que devuelve el objeto de un golpe, una "factory" que arma por pasos?

### Estructurales (cap. 4, skill `design-patterns-estructurales`)

- [ ] ¿El envoltorio dice para qué existe? Cuatro patrones reenvían igual: el Adapter reconcilia dos interfaces que ya existían, la Facade inventa una puerta nueva, el Decorator añade conducta que se apila y el Proxy controla el acceso a un sujeto.
- [ ] ¿Hay un adaptador entre dos interfaces propias que podían cambiarse, un adaptador por herencia, o un puente con un solo eje?
- [ ] ¿La hoja del Composite tiene operaciones de hijos que fallan en ejecución, o hay un cast para saber si es grupo? ¿El dominio es de verdad un árbol o es una lista plana?
- [ ] ¿El decorador es uno solo y no se apila? ¿Algún código compara identidad contra el objeto envuelto?
- [ ] ¿La fachada envuelve una sola clase o reenvía un solo método? (norma `diseno` o `refactor` si solo reenvía)
- [ ] ¿Se comparte una entidad con identidad (una orden, un usuario, un folio), o se parte el estado sin una medición de memoria?
- [ ] ¿Hay un proxy que finge local un objeto de otro servicio, o un proxy de protección que repite lo que el puerto y el stack ya controlan?

### De comportamiento (cap. 5, skill `design-patterns-comportamiento`)

- [ ] ¿Quién elige la variante? Si la elige quien llama, es Strategy. Si cambia sola con el estado, es State. ¿El diff las cruza, o trae un State de dos booleanos o una Strategy de un solo algoritmo?
- [ ] ¿Hay una clase base abstracta nueva con una sola hija, para compartir unas líneas? ¿El framework obligaba a heredar?
- [ ] ¿Hay una lista de observadores dentro del dominio, o un aviso que dispara otro sin que el ciclo se vea? ¿El framework ya traía señales o un flujo?
- [ ] ¿Hay un mediador que todos conocen y que sabe el negocio entero, al lado del caso de uso que ya coordinaba?
- [ ] ¿Hay una cadena de manejadores para dos condiciones? Si nadie atiende la petición, ¿el puerto responde un error o la petición se pierde en silencio? (norma `construccion` si sale como éxito)
- [ ] ¿Hay objetos comando, una historia o una foto del estado sin un AC que pida guardar, encolar o deshacer? ¿La foto copia el agregado entero, o deja leer el interior a quien la guarda?
- [ ] ¿Hay un visitante para un solo análisis o sobre nodos que cambian en cada feature, un intérprete para tres operadores fijos, o una clase de iterador propia donde el lenguaje ya recorre?

### Tu propia revisión (cap. 6)

- [ ] ¿Pides un patrón por gusto? Si el código plano cumple los AC, quita el pedido: no es hallazgo ni observación.
- [ ] ¿Confundes "podría extenderse" con un eje real? Tampoco se lo aceptes al diff: el eje está en un AC, en un `D-n` o en un segundo caso del código.
- [ ] ¿Marcaste un patrón por su nombre o por su figura, sin mirar qué problema resuelve en este código?
- [ ] ¿Marcaste como sin motivo una interfaz que un test sustituye de verdad, o un puerto que el stack exige?
- [ ] ¿Marcaste como alcance no pedido una clase que el spec no nombra y que salió del refactor con el eje ya real?
- [ ] ¿Marcaste como hallazgo un módulo que cumple dos intenciones reales en el mismo código? Eso es densidad y se queda.
- [ ] ¿Cada hallazgo de `patrones` cae en una de las dos líneas del registro? Lo que no cae, ¿fue a su norma o a `## Observaciones`?
- [ ] ¿La fila `patrones` dice qué miraste, con una cita?

## Capítulo 6 — Un vocabulario, no un método

El cierre no añade patrones. Dice qué se puede esperar de los que ya están, de dónde salió el catálogo, y qué no promete. El catálogo no es un lenguaje que, aplicado en orden, genere el programa. Alexander da un orden y pretende generar el edificio. Este libro no da orden y no pretende generar la aplicación. El diseño no queda determinado ni repetible. La creatividad sigue. En el arnés el orden ya está elegido: el eje real, el verde, y después el patrón. No se abre un proceso nuevo porque el libro no trajo el suyo.

### Para qué sirven

Sirven para hablar más arriba que el diagrama y que el lenguaje. Quien los conoce dice el nombre y el otro entiende el problema, la solución y el costo, sin repetir la estructura. En el review y en el `D-n` eso es el uso. "Usemos un Observer aquí", dicho antes de que haya varios avisados de verdad, es el nombre usado como orden de construcción. El nombre entra cuando el eje ya está. Quien no lo conoce lo busca en la matriz de capa ([`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md)), no en el código de 1994.

Sirven para leer un sistema que ya los tiene. Gran parte de lo que parece herencia enredada es un patrón que no se reconoció. Describir el stack con los patrones que usa evita que cada lector los desentierre. Esa descripción ya es la matriz de capa. Una feature no escribe un ensayo de patrones. Nombra el que aplicó, en el `D-n`, y sigue.

Sirven como complemento de un método, no como el método. Un método de diseño trae notación y reglas, y no guarda la experiencia de quien ya diseñó. El patrón muestra cómo se usan los objetos, la herencia y el polimorfismo, y deja el porqué en la aplicabilidad y en las consecuencias. El paso del modelo de análisis a la implementación no es liso. Un diseño reusable tiene objetos que el análisis no tenía. El lenguaje y las librerías cambian el diseño. Eso, en el arnés, es el sombrero de refactor: aparecen piezas que el PRD no nombró como clases. No es una fase de rediseño del PRD.

Sirven de blanco del refactor. El libro cita el ciclo de Foote. Primero el prototipo: actividad rápida, jerarquías que copian el dominio, reuso de caja blanca por herencia. Luego la expansión: más requisitos, más clases, hasta que la jerarquía ya no calza con un solo problema y el cambio se vuelve artrítico. Entonces la consolidación: se parten clases, se suben o bajan operaciones, y la composición reemplaza a la herencia. El ciclo se repite. Los patrones capturan estructuras que salen de esa consolidación. Usarlos pronto puede evitar un refactor posterior. Y si no se vieron hasta después de construir, igual indican cómo cambiar.

Esa última frase es la que manda aquí. La primera, usarlos pronto para no refactorizar después, anticipa un cambio que puede no llegar. Gana el ciclo: el primer verde se parece al problema, con herencia o con código plano si eso es lo simple. La consolidación llega cuando la expansión ya duele. El patrón es el destino del refactor, no el andamio del primer commit. Un buen diseñador sabe qué requisitos van a moverse. Esa lista es el eje del PRD y del SDD, no los veintitrés por si acaso.

### Lo que no son

No son un lenguaje de patrones completo. Por la variedad de sistemas, el libro duda de que alguna vez exista uno que dé instrucciones paso a paso para cualquier aplicación. Se puede para una clase estrecha de programas, un generador de informes o un sistema de formularios. Este catálogo es una colección relacionada. Habría que sumar frameworks, interfaz, análisis y el resto del desarrollo para acercarse a un lenguaje. Los patrones de diseño son una parte.

En el arnés esa parte ya está repartida. El framework es el stack. La interfaz tiene sus skills. El análisis es el PRD. El rendimiento, cuando un AC lo pide, es la medición. No se completa el lenguaje de Alexander dentro de una feature, ni se formaliza el catálogo en una herramienta. El libro mismo dice que, en ese momento, importaba más explorar el espacio que automatizarlo. No se añade un generador de patrones.

La historia del catálogo no cambia el arnés. Los nombres se movieron: Wrapper pasó a Decorator, Glue a Facade, Solitaire a Singleton, Walker a Visitor. Descubrir que algo es un patrón es lo fácil. Describirlo para quien no lo vio es lo difícil. El conjunto quedó estable a fines de 1992. Las descripciones siguieron moviéndose. Aquí no se rebautiza lo que la matriz ya llama.

### La invitación, y la frase final

Usarlos y buscar otros que encajen con cómo se diseña de verdad. Ser un lector crítico: el patrón saca la decisión de la intuición vaga y deja el costo a la vista, así se puede discutir. Escribir los que uno usa, con otra persona que los apriete.

En el arnés escribir un patrón nuevo no es una feature. Si la misma lección nombra el mismo eje varias veces, esa lección puede volverse una línea del stack. No un catálogo privado en el repositorio de la feature.

La frase final cita a Alexander. Se pueden ensartar patrones de forma floja y obtener un montón de patrones, no algo denso. También se pueden superponer en el mismo espacio, y ahí el conjunto dice más de lo que dice cada pieza. En el arnés la densidad es un módulo profundo que resulta ser dos patrones porque las dos intenciones están en el mismo código. La sarta floja es una clase por patrón, con el nombre del libro en cada una. La densidad no se busca: cuando aparece, el revisor la deja pasar. La sarta floja es la que marca.

### El porqué antes que la forma

Al contar cómo se escribió el catálogo, el capítulo admite un sesgo. La solución se ve sola: es una técnica que se repite. Cuesta más decir cuándo corresponde, es decir, qué problema resuelve y en qué contexto conviene. El catálogo además detalla más la solución que el problema. En Alexander pesa más el problema. Quien aprende del catálogo aprende primero la figura.

Eso ordena la lectura del revisor. Reconocer la figura en el diff es la mitad fácil: un objeto que guarda a otro y le reenvía, una interfaz con dos implementaciones. La auditoría es la otra mitad: qué problema de esta feature resuelve esa figura. Si la evidencia y el `D-n` dicen qué se construyó y no por qué, el eje está sin demostrar. El revisor se aplica la misma regla. No llama Proxy ni Strategy a una clase por su dibujo, y no la da por buena ni por mala por eso.

Un ejemplo propio:

- Gusto del revisor: "`internal/cobro/total.go:40` debería usar una Strategy para los descuentos." Hay un solo descuento y ningún AC pide otro. No se escribe.
- Hallazgo: "`internal/cobro/descuento.go:12` declara `Descuento` con una sola implementación. Ningún test la sustituye y ningún AC pide otra."

### El nombre en la clase

Los autores reconocen que usan sus patrones de forma modesta, y uno de esos usos es bautizar clases con el nombre del patrón. El arnés ya decidió lo contrario en el capítulo 1 (skill `design-patterns-cuando-entra-un-patron`): la clase lleva el nombre del dominio y el `D-n` guarda el nombre del patrón, salvo que el stack ya use el rol en el nombre.

Para el revisor el sufijo es una pista, no una prueba. Un `Factory` o un `Strategy` en una declaración activa la norma y dice dónde mirar. No demuestra que el patrón esté bien puesto ni que sobre. La misma estructura sin el sufijo se audita igual. Un nombre de rol donde cabía el del dominio va a `## Observaciones`.

### Reusar como motivo

El ciclo del capítulo lo empujan dos necesidades que tiran para lados distintos: cumplir más requisitos y ser más reusable. La segunda es la que más abstracciones trae a un diff. "Queda reusable" se escribe antes de que exista quien reuse.

En el arnés reusar es un motivo cuando el segundo cliente ya está en el código o en un AC. Sin él es la generalidad que la norma `patrones` audita. El libro pone la generalización en la consolidación, después de la expansión. No la pone antes.

## Matriz y conflictos cerrados

### Matriz del capítulo 6

| Fase | Criterio |
| --- | --- |
| PRD | El eje que va a moverse en la vida del producto. Sin catálogo y sin orden de aplicación. |
| SDD | El `D-n` nombra el patrón y el costo. No describe la estructura entera. |
| Implementer | El primer verde es la fase de prototipo: se parece al problema. El patrón es el blanco del refactor, cuando la expansión ya no entra. |
| Revisor | Una sarta de clases con nombre de patrón, o un "usemos X" sin el segundo caso. La densidad en el mismo módulo, con las dos intenciones reales, se queda. |
| Lección | El eje que se repite puede subir al stack. No abre un catálogo en la feature. |

### Conflictos cerrados del capítulo 6

* Aplicar los patrones pronto para no refactorizar después, frente a esperar el dolor. El libro dice las dos cosas. Gana la segunda: el patrón es el destino del refactor. Anticipar los veintitrés no evita trabajo. Lo adelanta.
* "Usemos un Observer aquí" como primer movimiento de diseño frente al nombre dicho cuando el eje ya existe. El vocabulario se usa en el `D-n` y en el review. No sustituye al código simple del primer verde.
* Un lenguaje de patrones que genere el programa, al estilo de Alexander, frente al proceso del arnés. El libro niega esa generación. El catálogo no diseña la feature.
* Ensartar patrones en cadena para que el diseño se vea completo, frente a superponerlos en el mismo módulo cuando las dos intenciones son reales. Gana la densidad. La sarta floja es classitis.
* Bautizar las clases con el nombre del patrón, como hacen los autores, frente al nombre del dominio. Gana el dominio, como en el capítulo 1 (skill `design-patterns-cuando-entra-un-patron`). El sufijo orienta al revisor. No prueba nada.
* Rediseñar el modelo de análisis para hacerlo reusable frente al PRD aprobado. Gana el arnés: las piezas nuevas salen del sombrero de refactor. Una feature no rediseña el PRD.
* Reusar como necesidad que empuja el diseño frente al segundo cliente real. Gana el arnés: se generaliza en la consolidación, cuando quien reusa ya existe.
* Severidad sugerida por una checklist frente al registro de normas. Gana el registro (`scripts/normas.py`): esta skill no crea hallazgos, y pedir un patrón no es uno.
