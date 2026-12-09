---
name: design-patterns-estructurales
description: "Usar en harness-flow al implementar, en el paso Refactor, cuando vas a envolver, adaptar o componer objetos: Adapter, Bridge, Composite, Decorator, Facade, Flyweight y Proxy, cuando si y cuando no, y como no confundirlos. Design Patterns (GoF), capitulo 4."
---

# Patrones estructurales (Design Patterns, capítulo 4)

Esta skill decide si un patrón de estructura es el destino de un refactor, y cuál de los siete: Adapter, Bridge, Composite, Decorator, Facade, Flyweight o Proxy. Varios tienen la misma figura y distinta intención, y la skill los separa. Se usa en el rol implementer de harness-flow, en el paso Refactor del ciclo Red, Green, Refactor: el test ya está en verde y ves un eje de variación real o un olor. En el primer verde no se usa ningún patrón: el puerto del stack ya es el adaptador. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el rol implementer, con el sombrero de refactor y la suite en verde, cuando estás por hacer una de estas cosas:

- Envolver un objeto en otro que guarda una referencia y reenvía.
- Adaptar una librería o un servicio ajeno a un puerto, o agregar un segundo adaptador.
- Tratar igual una pieza y un grupo de piezas: un árbol.
- Agregar telemetría, caché, reintentos u outbox alrededor de un caso de uso o de un puerto.
- Poner una puerta simple delante de varias clases.
- Compartir instancias para ahorrar memoria.
- Declarar un tipo cuyo nombre lleva `Adapter`, `Bridge`, `Composite`, `Decorator`, `Facade`, `Flyweight` o `Proxy`.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Catálogo de los 23 patrones, capa hexagonal de cada uno, dos sombreros y olores | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). El nombre del patrón es vocabulario. La matriz de capa no cambia. Este capítulo solo separa formas que la matriz junta. |
| Módulos, YAGNI y métodos que solo reenvían | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md). Componer gana a heredar. Una delegación que solo reenvía sigue siendo un middle man. |
| Costura y TDD | [`vertical-slice.md`](../../references/vertical-slice.md). El patrón no entra en el primer verde. Entra en el sombrero de refactor, si el olor ya está. |
| Datos y fronteras, incluida la frontera entre servicios | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md), [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md). El libro de 1994 no cubre concurrencia, sistemas distribuidos ni tiempo real. Esos temas no se buscan aquí. |
| Si un patrón entra al SDD o al plan del spec (capítulos 1 y 2, con el caso Lexi) | Skill `design-patterns-cuando-entra-un-patron`. |
| Crear objetos sin nombrar la clase concreta (capítulo 3) | Skill `design-patterns-creacionales`. |
| Strategy, Mediator, Visitor y el resto de los de comportamiento (capítulo 5) | Skill `design-patterns-comportamiento`. |
| Auditoría del diff por el revisor (capítulo 6) | Skill `design-patterns-revision`. |
| Medir memoria y tiempo antes de afinar | Skill `code-complete-refactor-y-rendimiento`. |

## Reglas del paso

1. No agregues un envoltorio en el primer verde. El puerto del stack ya es el adaptador. (cap. 4)
2. Nombra la intención antes que el patrón. Varios comparten la figura de un objeto que guarda a otro y reenvía. (cap. 4)
3. Usa el adaptador de objeto, en infraestructura, detrás del puerto. No heredes del adaptado. (cap. 4)
4. No pongas lógica de negocio en un Adapter ni en un Decorator. El adaptador traduce. El decorador añade un corte transversal. (cap. 4)
5. No escribas un envoltorio que solo reenvía con la misma firma. Si no traduce, no añade conducta y no controla el acceso, sobra. (cap. 4)
6. No abras un Bridge con un solo eje. Hacen falta abstracciones e implementaciones que ya crecen las dos. (cap. 4)
7. En un Composite, deja común la operación de dominio y deja el añadir hijos solo en el tipo compuesto. (cap. 4)
8. Usa Decorator cuando la conducta se añade sin cambiar la interfaz y se puede apilar. Usa Proxy cuando controlas el acceso a un solo sujeto. No le pongas los dos nombres a la misma clase. (cap. 4)
9. No dependas de la identidad de un objeto decorado o puesto detrás de un proxy. El envoltorio no es el objeto de dentro. (cap. 4)
10. No escribas una fachada de un solo método ni sobre un solo repositorio. La puerta que agrupa varios puertos es el caso de uso. (cap. 4)
11. No compartas instancias sin las cinco condiciones del Flyweight y una medición de memoria. No compartas nunca una entidad con identidad. (cap. 4)
12. No uses un proxy remoto como frontera entre servicios, ni un proxy de protección por cada regla de acceso. (cap. 4)
13. Junta dos patrones solo cuando las dos intenciones ya son reales. (cap. 4)
14. Arma los envoltorios en la raíz de composición. Quién envuelve a quién, y en qué orden, es cableado. (cap. 4)

## Checklist

### Adapter (cap. 4)

- [ ] ¿Las dos interfaces ya existen y una no es tuya? Si las dos son nuestras y puedes cambiar una, no hay nada que adaptar: el adaptador sería una abstracción sin eje de variación real, hallazgo mayor de la norma `patrones`.
- [ ] ¿El puerto del stack ya es el objetivo, y este tipo es su adaptador en infraestructura? Entonces no se añade otro envoltorio encima.
- [ ] ¿El adaptador solo traduce: tipos, errores, nombres, unidades? Una regla de negocio dentro de un Adapter es hallazgo mayor de la norma `patrones`.
- [ ] ¿Hay métodos que solo reenvían con la misma firma que la librería? La norma `diseno` los audita: o el método sobra, o al puerto le falta abstracción.
- [ ] ¿El puerto pide lo mínimo que el cliente usa? Si son una o dos operaciones, ¿una función pasada como valor adapta sin un tipo nuevo?

### Bridge (cap. 4)

- [ ] ¿Hay hoy dos ejes que crecen: varias abstracciones y varias implementaciones? Con un solo eje el puente es una indirección vacía: abstracción sin eje de variación real.
- [ ] ¿El producto de los dos ejes ya explota en subclases, o solo lo temes?
- [ ] ¿La abstracción arma operaciones de más nivel sobre primitivas de la implementación? Si las dos interfaces son iguales y cada método reenvía, es un middle man, y la norma `diseno` lo audita.
- [ ] ¿Basta el puerto que ya existe, con un adaptador por plataforma?
- [ ] ¿La raíz de composición elige la implementación y la inyecta, sin que la abstracción nombre a las concretas?

### Composite (cap. 4)

- [ ] ¿El grupo contiene grupos, y el cliente trata igual a la hoja y al grupo? Sin anidamiento una lista basta, y la jerarquía es una abstracción sin eje de variación real.
- [ ] ¿La operación de dominio es común, y añadir hijos existe solo en el tipo compuesto? Ni un `Add` que falla en la hoja, ni un `GetComposite` seguido de un cast.
- [ ] ¿Algún compuesto admite solo ciertos hijos? El tipo común ya no lo impide: ¿dónde se comprueba, y qué test lo cubre?
- [ ] ¿Alguien necesita subir del hijo al padre? Si no, no guardes esa referencia. Si sí, se cambia solo al añadir y al quitar.
- [ ] ¿En qué capa cae? El catálogo lo pone en el dominio, para reglas de negocio compuestas. No arrastra dependencias de infraestructura.

### Decorator (cap. 4)

- [ ] ¿La conducta se añade sin cambiar la interfaz, y se apila con otras? Si el adorno es uno solo y no se apila, se queda en el componente.
- [ ] ¿Lo que añade es un corte transversal (telemetría, outbox, caché, reintentos) y no una regla de negocio? La regla de negocio dentro del decorador es un patrón fuera de su capa.
- [ ] ¿Cada método añade algo, o hay métodos que solo reenvían? Si la interfaz del componente es ancha, conviene más una estrategia con su propia interfaz chica (skill `design-patterns-comportamiento`).
- [ ] ¿Alguien compara por identidad, o necesita el objeto de dentro? El objeto decorado no es el mismo objeto.
- [ ] ¿El apilado se arma en la raíz de composición, en un orden que se lee en un solo sitio?

### Facade (cap. 4)

- [ ] ¿Hay de verdad un subsistema detrás: varias clases o varios puertos que el cliente no debe recorrer? Una fachada sobre una sola clase o un solo repositorio es microscópica: abstracción sin eje de variación real.
- [ ] ¿Esa puerta ya existe y es el caso de uso? Entonces no se añade otra clase "para cumplir el patrón".
- [ ] ¿La fachada define una interfaz nueva y más simple, o solo reenvía una llamada? El reenvío lo audita la norma `diseno`.
- [ ] ¿Las clases de dentro ignoran a la fachada? Si la conocen y se hablan a través de ella, es un Mediator (skill `design-patterns-comportamiento`).
- [ ] ¿Cada pieza que el cliente elige al construir la fachada hace falta para el caso común? Cada una le devuelve complejidad.

### Flyweight (cap. 4)

- [ ] ¿Hay una medición de memoria que muestra que la cantidad de objetos duele? Sin medición no se parte el estado en intrínseco y extrínseco.
- [ ] ¿Se cumplen juntas las cinco condiciones: muchísimos objetos, costo por la cantidad, casi todo el estado puede salir del objeto, quedan pocos compartidos, y la identidad no importa?
- [ ] ¿El objeto es una entidad con identidad: una orden, un usuario, un folio? Entonces no se comparte.
- [ ] ¿El objeto compartido es inmutable, y el estado de contexto llega en cada llamada? ¿Mediste también el tiempo que cuesta buscarlo o calcularlo?
- [ ] ¿Un solo almacén entrega los compartidos por clave, armado en la raíz de composición, y el número de claves está acotado?

### Proxy (cap. 4)

- [ ] ¿La intención es controlar el acceso a un solo sujeto, con su misma interfaz: es caro de crear, es lento, o el acceso se decide? Si añade conducta alrededor, es un decorador.
- [ ] ¿El costo está medido, o un AC lo pide? Sin eso, el proxy virtual o la caché son una abstracción sin eje de variación real.
- [ ] ¿Es un proxy remoto entre servicios? Esa frontera tiene dueño en [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md). No se copia.
- [ ] ¿Duplica una regla de acceso que el puerto o el stack ya aplican?
- [ ] ¿El proxy que crea a su sujeto recibe de la raíz de composición la función que lo crea, sin nombrar la clase concreta?

## Capítulo 4 — Envoltorios que se parecen y no son lo mismo

Los patrones de estructura arman objetos más grandes a partir de otros. El de clase usa herencia, y el ejemplo simple es la herencia múltiple. El de objeto compone, y la composición se puede cambiar en ejecución. El arnés se queda con el de objeto. La herencia múltiple del adaptador de clase no está en estos stacks.

El capítulo junta siete. Lexi (capítulo 2, skill `design-patterns-cuando-entra-un-patron`) ya mostró Composite, Decorator y Bridge en un editor. La matriz de [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) ya pone Adapter en el puerto, Facade como módulo profundo, y Decorator o Proxy en el corte transversal. Aquí va lo que esa matriz no separa: la intención, no el dibujo. Varios comparten la misma figura, un objeto que guarda a otro y reenvía. Se distinguen por para qué.

| Si la intención ya es esta | Patrón | No es |
| --- | --- | --- |
| Dos interfaces ya existen y no coinciden. Hay que hacerlas trabajar sin copiar la librería. | Adapter de objeto | Bridge, que se diseña antes, cuando abstracción e implementación van a variar las dos. Facade, que inventa una interfaz nueva en vez de reconciliar dos viejas. |
| Hay varias abstracciones y varias implementaciones, y el producto de las dos explota en subclases. | Bridge | Un Adapter. Con una sola plataforma no hay segunda jerarquía. |
| Hoja y grupo se tratan igual, y el grupo contiene grupos. | Composite | Decorator. El grupo representa. No adorna. |
| Se añade una conducta, la interfaz no cambia, y se puede apilar. | Decorator | Proxy. El proxy no apila adornos: sustituye el acceso a un solo sujeto. |
| Un subsistema entero se usa por una puerta simple, y quien está detrás no conoce esa puerta. | Facade | Un Adapter de una sola clase, ni una fachada que reenvía una llamada. |
| Hay muchísimos objetos casi iguales, el estado propio es poco, y la identidad no importa. Medido. | Flyweight | Una entidad de dominio con identidad. Compartirla miente el `==`. |
| Conviene no tocar al sujeto directo: está lejos, es caro de crear, o el acceso se controla. | Proxy | Decorator. El proxy no añade la otra mitad de la conducta. |

### Adapter

El cliente espera una interfaz y la clase que ya existe ofrece otra: el adaptador traduce entre las dos. Hace falta cuando la clase ya existe y no coincide, cuando se quiere cooperar con clases que no se diseñaron juntas, o cuando hay varias subclases y no conviene adaptarlas una por una. El adaptador de objeto envuelve y sirve para toda la familia. El de clase hereda del adaptado, puede redefinir, y no cubre a las subclases. El de objeto es el que usa el arnés: el puerto es el objetivo, la librería es lo adaptado, la infraestructura es el adaptador. Si las dos interfaces son nuestras y podemos cambiar una, no hay nada que adaptar.

El adaptador llega después del diseño, cuando se descubre que dos clases incompatibles deben trabajar juntas. El puente se entiende de antemano. La diferencia es de momento: el adaptador repara un desajuste que ya existe y el puente se decide antes de que exista. Ninguno es mejor. Resuelven problemas distintos. Una fachada no es un adaptador de un conjunto: la fachada define una interfaz nueva. El adaptador hace coincidir dos que ya estaban.

Un adaptador no siempre se limita a renombrar. A veces tiene que aportar algo que el puerto pide y la librería no trae. En el arnés eso que completa es traducción: tipos, errores, unidades. Una regla de negocio no entra.

Cuanto más angosto es lo que se pide del adaptado, más barato es adaptarlo. El puerto pide lo mínimo que el cliente usa. Si son una o dos operaciones, una función pasada como valor adapta sin una clase nueva.

El adaptador cambia la interfaz. El decorador y el proxy la conservan. Por eso un decorador se puede apilar sobre otro, y un adaptador no.

### Bridge

Si cada tipo de ventana se hereda por cada plataforma, el número de clases es el producto de los dos ejes, y quien crea la ventana nombra la plataforma. El puente parte las jerarquías: una para la abstracción, otra para la implementación, y la primera delega en la segunda. Hace falta cuando el vínculo no debe ser permanente, cuando las dos se extienden por separado, o cuando un cambio de implementación no debe recompilar a los clientes. Esconder la representación por una limitación de C++ no es motivo en estos lenguajes.

Lexi ya cerró el caso de una sola plataforma. Este capítulo añade el otro: las dos dimensiones ya están creciendo. Si no, el puente es la indirección vacía.

En un puente de verdad las dos interfaces son distintas. La de abajo ofrece operaciones básicas, y la de arriba las combina en lo que el cliente pide. Si son iguales y cada método reenvía, no hay puente: hay un middle man.

Quién elige la implementación también se decide. En el arnés la elige la raíz de composición y la inyecta. La abstracción no nombra a las concretas ni va a buscarlas a una fábrica global.

### Composite

La hoja y el compuesto comparten interfaz para que el cliente no pregunte el tipo. El libro discute dónde viven las operaciones de hijos. Ponerlas en la raíz da transparencia y quita seguridad: alguien puede añadir un hijo a una hoja. Ponerlas solo en el compuesto da seguridad, el compilador lo rechaza, y quita transparencia: las interfaces ya no son iguales. El capítulo se inclina por la transparencia.

En estos stacks se puede tener las dos cosas que importan. La operación de dominio, evaluar o dibujar el resultado, es común. Añadir hijos existe solo en el tipo compuesto. Una hoja con `Add` que falla en ejecución es la opción que el libro acepta y el arnés no. Un `GetComposite` seguido de un cast es el mismo olor. Si el lenguaje obliga a un solo tipo, la operación de hijos en la hoja no se llama, y el revisor lo marca.

Leer los hijos sí puede ser común. Para una hoja la respuesta natural es la colección vacía. Eso no falla, y evita preguntar el tipo al recorrer. Añadir y quitar no tienen una respuesta así.

El costo que el capítulo nombra es la generalidad de más. El tipo común ya no impide meter cualquier componente en cualquier compuesto. Si un grupo solo admite ciertos hijos, la restricción se comprueba en ejecución y pide su test.

Si los hijos guardan a su padre, hay dos datos que deben decir lo mismo: la lista del padre y la referencia del hijo. Siguen de acuerdo si un solo sitio, el que añade y quita, escribe los dos. Si nadie sube por el árbol, la referencia no se guarda. Un nodo compartido entre dos padres no puede tenerla.

### Decorator

Añade conducta sin subclasificar, con la misma interfaz, y se anida. La explosión que evita es la de una subclase por cada combinación de adornos. El costo que el capítulo nombra y Lexi no cerró: el objeto decorado ya no es el mismo objeto. Una comparación de identidad falla. Quien dependa de la identidad tiene que referirse al componente de dentro. Muchos decoradores pequeños pueden salir más caros que el componente. La conducta de negocio no entra en el decorador. Si el adorno es uno solo y no se apila, se queda en el componente.

Cuando el decorador entra, no pide una clase base de decoradores. Con una sola responsabilidad, el decorador concreto implementa la interfaz y reenvía él mismo.

La interfaz común tiene que ser liviana, porque cada decorador la carga entera. Si el componente es pesado o su interfaz es ancha, la alternativa es cambiarlo por dentro: el componente delega esa parte en una estrategia con interfaz propia y chica (capítulo 5, skill `design-patterns-comportamiento`). La diferencia: el componente no sabe que lo decoran, y sí conoce a su estrategia, así que hay que tocarlo para añadirla.

Un sistema armado con muchos envoltorios parecidos se entiende mal leyendo los tipos. La conducta sale de cómo quedó armado el apilado, y eso solo se ve en la raíz o en ejecución.

### Facade

Una puerta simple sobre un subsistema que se fue haciendo más complejo. La mayoría de los clientes no necesita cada clase de dentro. Quienes sí, pueden seguir entrando: la fachada no las esconde por completo. Las clases de dentro no conocen a la fachada. Sirve para desacoplar clientes, para una entrada por capa, y para que dos subsistemas se hablen solo por sus fachadas.

En el arnés esa puerta, cuando de verdad agrupa varios puertos, es el caso de uso. Una clase que llama a un solo repositorio y no traduce nada es la fachada microscópica que la matriz ya prohíbe. No se añade para "cumplir el patrón".

No es un Mediator (capítulo 5, skill `design-patterns-comportamiento`). La diferencia está en quién conoce a quién. Las piezas de un mediador saben que existe, y le hablan a él en vez de hablarse entre sí. Las piezas de detrás de una fachada no saben que existe.

Para cambiar las piezas del subsistema hay dos caminos: subclasificar la fachada o pasarle otras piezas. En el arnés componer gana a heredar: las recibe por constructor. Cada pieza que el cliente tiene que elegir al construir la fachada le devuelve la complejidad que la fachada le quitaba.

El libro no podía esconder las clases de dentro: casi ningún lenguaje de su época lo permitía. Estos stacks sí pueden, con la visibilidad de paquete o de módulo. Qué queda público además de la fachada se decide, y su dueño es [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md).

### Flyweight

Compartir objetos chicos para ahorrar espacio, no para que sean consistentes. El estado intrínseco vive en el objeto compartido. El extrínseco, el que depende del contexto, se pasa en cada llamada. Sin estado de contexto, se puede compartir. Hace falta que se cumplan juntas estas condiciones: muchísimos objetos, el almacenamiento duele por la cantidad, casi todo el estado puede salir del objeto, al sacarlo quedan pocos objetos compartidos, y la aplicación no depende de la identidad. Si el estado extrínseco es tan numeroso como los objetos originales, no hay ahorro. El ejemplo del capítulo: un documento largo no necesita un objeto por carácter y por posición. El código del carácter se comparte. La posición viaja aparte.

Una orden, un usuario o un folio tienen identidad. No son flyweight. Compartirlos hace que dos cosas distintas comparen igual. El capítulo 2 (skill `design-patterns-cuando-entra-un-patron`) ya dejó el compartir glifos para después de medir. Aquí se queda igual. Sin una medición de memoria, no se parte el estado en intrínseco y extrínseco.

Tres costos acompañan al ahorro. Quien comparte no instancia: pide el objeto a un único almacén, que busca por clave y crea si falta. Un `new` suelto rompe el compartir. El ahorro de espacio se paga en tiempo: el estado extrínseco se busca, se pasa o se calcula en cada llamada, y la medición mira las dos cosas. Y el almacén retiene: si las claves no son un conjunto chico y fijo, crece sin tope, y hace falta decir cuándo suelta.

El objeto compartido no cambia después de creado. Un cambio lo verían todos los contextos.

### Proxy

Un objeto que se pone en el lugar de otro, con su misma interfaz, para decidir cuándo y cómo se llega a él. El remoto representa a un objeto en otro espacio de direcciones. El virtual crea al sujeto caro cuando hace falta. El de protección decide si la llamada pasa. El inteligente cuenta referencias o carga el objeto persistente la primera vez que alguien lo usa. No está pensado para anidar adornos ni para cambiar la interfaz. El sujeto tiene la conducta. El proxy da o niega el acceso. La identidad tiene el mismo problema que el decorador: el sustituto no es el sujeto.

El proxy remoto de objetos distribuidos no es el corte entre servicios de estos stacks. Esa frontera ya tiene dueño. Un proxy de protección por cada regla de acceso duplica lo que el puerto y el stack ya hacen. El virtual, o una caché que está delante de un sujeto lento sin cambiar el contrato, entra si el costo está medido o el AC lo pide. Añadir telemetría u outbox, que es conducta nueva alrededor, sigue siendo decorador, como dice la matriz. No se bautiza la misma clase con los dos nombres.

Mientras el proxy solo use la interfaz del sujeto, un mismo proxy vale para todas sus implementaciones. El virtual rompe eso: como crea al sujeto, alguien tiene que decirle cuál. En el arnés recibe de la raíz la función que lo crea, y no nombra la clase concreta.

Con un proxy de protección, una llamada que el sujeto aceptaría puede volver rechazada. El cliente tiene que tener prevista esa respuesta.

### Juntarlos

El cierre del capítulo insiste en que la figura parecida no autoriza a tratarlos como uno, y que a veces se usan juntos: un compuesto puede ser el componente de un decorador. Juntarlos en el arnés exige que las dos intenciones ya sean reales. Armar una aplicación enchufando objetos sin clases nuevas es el ideal del libro en este tramo, y es el classitis si se hace antes de que el segundo caso exista.

## Matriz y conflictos cerrados

### Matriz del capítulo 4

| Fase | Criterio |
| --- | --- |
| PRD | La interfaz que no coincide, las dos plataformas, el árbol, el adorno apilable, el subsistema que el cliente no debe recorrer, el volumen medido, el acceso que no puede ser directo. Sin los siete nombres. |
| SDD | Un `D-n` con la intención y el patrón descartado de la tabla de arriba. El adaptador y la fachada no se intercambian por gusto. |
| Implementer | El puerto del stack ya es el adaptador. No se añade otro envoltorio en el primer verde. |
| Revisor | Adaptador de clase, puente de un eje, `Add` en la hoja, fachada de un solo método, flyweight de una entidad con identidad, proxy remoto entre servicios, decorador que cambia la regla de negocio. |

### Conflictos cerrados del capítulo 4

* Transparencia del Composite, con `Add` en la hoja, frente a seguridad. El libro prefiere la transparencia. Gana la seguridad cuando el lenguaje puede expresar el hijo solo en el compuesto. La operación de dominio sigue siendo común.
* Adaptador de clase por herencia múltiple frente al adaptador de objeto. Gana el de objeto, que ya es el puerto.
* Proxy remoto como forma de distribuir objetos frente a la frontera de servicio. Gana el dueño de microservicios. El proxy remoto no se copia.
* Flyweight en cuanto hay muchos objetos parecidos frente a las cinco condiciones y una medición. Sin identidad estable y sin ahorro medido, no se comparte.
* Decorador y proxy como sinónimos porque los dos reenvían. La matriz puede citarlos en la misma capa. La intención no se mezcla: o se añade conducta, o se controla el acceso.
* Adaptador que añade funcionalidad que el adaptado no tiene, como admite el libro, frente a la norma que prohíbe lógica de negocio en un Adapter. El adaptador completa la traducción que el puerto pide. La regla de negocio se queda en el dominio.
* Puente con una sola implementación, que el libro acepta como caso degenerado para no recompilar clientes, frente al puente de un eje que el revisor marca. Gana el arnés. Lexi ya cerró el caso de una sola plataforma.
* Fachada que no define conducta nueva, como la describe el libro, frente al caso de uso del arnés, que orquesta varios puertos. La puerta del arnés es el caso de uso. La regla de negocio sigue en el dominio.
* Fachada, o fábrica de implementaciones de un puente, como Singleton, que es lo que el libro sugiere, frente a una instancia construida en la raíz. Gana la inyección, igual que en el capítulo 3 (skill `design-patterns-creacionales`).
