---
name: code-complete-diseno-y-rutinas
description: "Usar en harness-flow al implementar, antes de escribir una clase, un modulo o una rutina nueva: diseno durante la construccion, clases, rutinas, programacion defensiva y pseudocodigo. Code Complete, capitulos 5 a 9."
---

# Diseño, clases y rutinas (Code Complete, capítulos 5 a 9)

Esta skill decide cómo se diseña la clase, el módulo o la rutina que sostiene la costura de un AC: qué esconde, qué recibe y qué hace con el dato malo. La carga el implementer del arnés antes de escribir, dentro del TDD vertical (Red, Green, Refactor). Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer, antes de escribir una clase, un módulo o una rutina nueva.

Disparadores:

* Vas a crear una clase, un módulo o un tipo nuevo para sostener la costura de un AC.
* Vas a escribir una rutina que no es trivial y todavía no tiene su primer test en rojo.
* Un dato llega de fuera (HTTP, archivo, cola, usuario, otro servicio) y tienes que decidir dónde se valida y qué pasa si es malo.
* Vas a elegir entre heredar y contener.
* Vas a elegir cómo se reporta un fallo: excepción, código de error o el tipo de error del stack.
* Aparece una decisión de diseño que el plan vertical no tenía. Eso es parada de pair.
* Dudas si una pregunta de diseño pide un spike.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Problema, requisitos, arquitectura, estrategia de errores del sistema en el SDD (capítulos 1 a 4) | skill `code-complete-prerrequisitos` |
| Variables, nombres, tipos, condicionales, bucles, complejidad del flujo (capítulos 10 a 19) | skill `code-complete-datos-y-control` |
| Lista de tests, cada test, y la depuración cuando algo falla (capítulos 20, 22 y 23) | skill `code-complete-pruebas-y-depuracion` |
| Paso Refactor, catálogo de olores y AC de rendimiento (capítulos 24 a 26) | skill `code-complete-refactor-y-rendimiento` |
| Lectura del diff por el revisor (capítulo 21) | skill `code-complete-revision` |
| Layout, comentarios y oficio (capítulos 31 a 35) | skill `code-complete-codigo-legible` |
| Seguridad de la entrada (desborde, inyección, entero) y reglas propias del lenguaje | La skill del stack y Context7 |

Otras referencias del arnés siguen dueñas de su tema. Esta skill no las reescribe.

| Tema | Dueño | Qué aporta McConnell aquí |
| --- | --- | --- |
| Módulos, complejidad, design it twice | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) | El largo de la rutina y la clase omnisciente quedan en conflicto: manda el módulo profundo. |
| Design docs, no-objetivos, entrega de 1 a 3 días | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) | El diseño de la clase y de la rutina cabe en la feature, sin un segundo documento. |
| Datos, outbox, OCC, expand-contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) | Nada sobre outbox, OCC ni expand-contract. El dinero y el folio se guardan en un tipo exacto. El almacén sigue siendo el subsistema que esconde el acceso. |
| Fronteras de servicio | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) | Programar *hacia* el lenguaje cuando el framework empuja a mezclar capas. La barricada del capítulo 8 es el puerto del stack. |
| Patrones y dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) | El patrón es vocabulario compartido. No se fuerza ni se inventa en el sombrero de feature. |
| Costuras, `F-n`, TDD, pair | [`vertical-slice.md`](../../references/vertical-slice.md) | La acreción incremental. El esqueleto del arnés sigue sin mocks. El pseudocódigo no reemplaza el test de la costura. |

## Reglas del paso

1. Confirma que el SDD está sellado y que un AC pide este trabajo antes de diseñar: sin ese marco no arrancas. (cap. 5)
2. Piensa la costura y la clase que la sostiene dentro de la feature: el plan vertical, los `D-n` y el código capturan el diseño, sin un segundo documento. (cap. 5)
3. No estrenes un patrón en el sombrero de feature: entra en el de refactor, cuando un smell del código ya en verde lo pide. (cap. 5)
4. Abre un spike solo para una pregunta concreta, con el mínimo código, y no lo mergees: `F-1` sigue siendo producto. (cap. 5)
5. Da a cada clase una responsabilidad y un secreto, con una interfaz que se usa sin conocer el interior: sin dato público, sin clase dios, sin clase verbo. (cap. 6)
6. Contén por defecto y hereda solo cuando la relación es "es un" y la derivada sustituye a la base (Liskov). (cap. 6)
7. Haz que cada rutina haga una sola cosa y que su nombre diga la verdad: verbo más objeto para el procedimiento, el valor devuelto para la función. (cap. 7)
8. Ordena los parámetros entrada, entrada-y-salida, salida, y trata una lista de más de unos siete como olor para el sombrero de refactor. (cap. 7)
9. No uses un número de líneas como gate: manda una responsabilidad, un nivel de abstracción y el módulo profundo, sin micro-método que solo reenvía y sin rutina de 200 líneas absuelta. (cap. 7)
10. Valida y convierte a su tipo todo dato externo en el puerto de entrada (la barricada): de ahí hacia adentro, un dato malo es un bug y la herramienta es la aserción. (cap. 8)
11. No tragues ningún error: ni `catch` vacío ni código de error ignorado, y si de verdad corresponde callar, deja registrado por qué. (cap. 8)
12. No inventes ningún valor de negocio: en dinero, folio y datos personales gana la corrección, y devolver nada o un error definido es mejor que devolver algo mal. (cap. 8)
13. No conviertas en error el caso ordinario (colección vacía, borrado idempotente): es flujo normal. (cap. 8)
14. Reporta el fallo con el tipo de error del stack y al nivel de abstracción de la interfaz, con el dato que lo causó y sin pista de ataque. (cap. 8)
15. Escribe varias ideas para la rutina, quédate con la mejor y pon enseguida el test de la costura en rojo: el pseudocódigo es pensamiento, no reemplaza el TDD ni queda como comentario que repite el código. (cap. 9)

## Checklist

### Diseño durante la construcción (cap. 5)

- [ ] ¿Probaste más de una forma de partir el problema y elegiste la mejor, en vez de quedarte con la primera?
- [ ] ¿Miraste el diseño desde arriba (la costura del AC) y desde abajo (las piezas que el stack o el contrato ya dictan)?
- [ ] ¿El diseño llegó al punto en que implementar la costura es obvio?
- [ ] ¿Una parte del código nuevo se entiende sin cargar el resto en la cabeza?
- [ ] ¿Sabes qué esconde cada pieza nueva, y el cambio probable cae en una sola?
- [ ] ¿La pieza nueva respeta quién puede llamar a quién (`check-architecture.py`) y no abre un ciclo entre bloques?
- [ ] ¿Ninguna pieza depende del orden interno de otra, de un cast al tipo derivado o de un dato global que "ya fue inicializado"?
- [ ] ¿Cada conocimiento no trivial (una regla, una constante, un formato) vive en un solo lugar?
- [ ] ¿Todo lo que agregaste lo pide un AC? ¿Quitaste lo que estaba "por si otro sistema lo pide"?
- [ ] ¿Usaste la técnica estándar del stack, y lo exótico solo donde el problema pide algo distinto?
- [ ] ¿La decisión que no cabía en el plan vertical ni en un `D-n` fue una parada de pair, y no un diseño improvisado?
- [ ] Si hubo spike: ¿respondía una pregunta concreta, fue el mínimo código y quedó fuera del merge?

### Esconder, cambio y acoplamiento (cap. 5)

- [ ] ¿Sabes qué clase de secreto guarda cada pieza: complejidad que nadie más necesita ver, o una fuente de cambio?
- [ ] ¿Lo que suele cambiar (una regla de negocio, un formato de entrada o salida, un proveedor externo, una característica no estándar, una zona difícil) quedó detrás de una interfaz que no se entera del cambio?
- [ ] ¿El alcance de cada cambio es proporcional a su probabilidad, sin construir lo que todavía nadie pidió?
- [ ] ¿Cada conexión entre piezas es chica, se ve en la firma y deja que otro módulo llame sin fabricar un objeto que no tiene?
- [ ] ¿Ningún llamador manda una bandera que le dice a otro módulo qué hacer, ni pasa un objeto a medio inicializar porque "solo usa tres métodos"?
- [ ] ¿Te preguntaste cómo puede fallar este diseño, además de copiar lo que ya funcionó?
- [ ] ¿El diseño resuelve lo que el SDD dejó a propósito para la construcción?
- [ ] ¿Los puntos sin información suficiente quedaron anotados como pendientes, y la decisión cara de cambiar fue a parada de pair?
- [ ] ¿Evitaste exponer el interior "por rendimiento" sin una medición ni un AC?

### Clases (cap. 6)

- [ ] ¿Puedes decir en una frase el propósito central de la clase, y su nombre lo dice?
- [ ] ¿La interfaz presenta una sola abstracción, y todos sus métodos hablan del dominio y no de la fila o del arreglo que hay debajo?
- [ ] ¿Se puede usar la clase leyendo solo su interfaz, sin abrir el interior?
- [ ] ¿La interfaz está completa, de modo que nadie de fuera tiene que meter mano en sus datos?
- [ ] ¿Ningún dato miembro es público, y cada miembro tiene la visibilidad mínima que el lenguaje permite?
- [ ] ¿Las reglas de uso (inicializar antes de llamar, llamar en cierto orden) las exige el tipo o el constructor, y no la memoria del llamador?
- [ ] ¿El objeto queda completo y válido en cuanto termina de construirse?
- [ ] Si heredas: ¿la relación es "es un", la derivada sustituye a la base sin romper al llamador y el árbol es poco profundo? Si solo querías la implementación, ¿contuviste?
- [ ] ¿La clase colabora con pocas clases? Si usa más de unas siete, o tiene más de unos siete datos miembro, ¿te preguntaste si hace de más? Es señal, no gate.
- [ ] ¿No es una clase dios, una bolsa de datos sin conducta ni una rutina disfrazada de clase con nombre de verbo?
- [ ] Al tocar una clase que ya existía: ¿el método nuevo pertenece a la misma abstracción, o la está erosionando?
- [ ] ¿Las reglas propias del lenguaje (constructores, sellado, traits, copia) las consultaste en la skill del stack o en Context7, y no de memoria?

### Encapsulamiento y herencia (cap. 6)

- [ ] ¿El nombre de la clase y de sus operaciones calla el medio donde vive el dato (archivo, tabla, memoria)?
- [ ] Si es un envoltorio o un adaptador: ¿expone solo lo que el sistema usa, y no toda la superficie de la librería?
- [ ] ¿Tu código depende solo de lo que la interfaz promete, y no de un detalle que viste al leer la implementación?
- [ ] Si una clase no se podía usar sin abrir su código: ¿corregiste el contrato de la interfaz, en vez de programar según lo que viste adentro?
- [ ] ¿Evitaste encadenar llamadas sobre objetos que otro objeto devuelve?
- [ ] ¿La clase que no se pensó para heredarse quedó sellada con lo que da el lenguaje?
- [ ] ¿Ninguna base tiene una sola derivada sin que la regla del stack lo pida, y ninguna derivada redefine una rutina para dejarla vacía?
- [ ] ¿Los datos de la base son privados, y la derivada entra por un acceso?
- [ ] ¿El `switch` sobre el tipo que se repite pasó a polimorfismo en el sombrero de refactor, y el que solo reparte órdenes se quedó?
- [ ] ¿Copias por valor por defecto, y compartes la referencia solo con una medición o un AC de rendimiento?

### Rutinas (cap. 7)

- [ ] ¿Hay una razón suficiente para que la rutina exista (bajar complejidad, esconder un detalle, no duplicar), y no es un método que solo reenvía la llamada?
- [ ] ¿Hace una sola cosa? ¿Su nombre describe todo lo que hace, incluidos los efectos, sin necesitar una "y"?
- [ ] ¿El procedimiento se llama verbo más objeto, y la función se llama por el valor que devuelve?
- [ ] ¿El nombre sigue la convención del stack para las operaciones repetidas, en vez de otra forma de decir lo mismo?
- [ ] ¿La función devuelve un valor válido por todos los caminos?
- [ ] ¿La lista de parámetros, leída entera, presenta una abstracción? ¿Los datos que siempre viajan juntos van en un objeto?
- [ ] ¿El orden es entrada, entrada-y-salida, salida, igual que en las rutinas hermanas?
- [ ] ¿Cada parámetro se usa, y ninguno de entrada se recicla como variable de trabajo?
- [ ] ¿Las suposiciones de la interfaz (unidades, rangos, quién es dueño del dato) están en el tipo o en el contrato escrito?
- [ ] ¿La rutina se conecta con pocas rutinas, por parámetros y retorno a la vista, y no por estado global?
- [ ] ¿El largo sale de la lógica: un solo nivel de abstracción, poco anidamiento, sin partirla en micro-métodos de 3 a 5 líneas?

### Cohesión y nombres de la rutina (cap. 7)

- [ ] ¿Ninguna rutina recibe una bandera que elige cuál de varias operaciones sin relación ejecuta, salvo el despachador que solo reparte?
- [ ] ¿La rutina que agrupa por momento (arranque, cierre) orquesta llamando a otras, en vez de hacer ella el trabajo?
- [ ] ¿La rutina corta que creaste esconde algo (un orden, un test booleano enredado, una conversión repetida)?
- [ ] ¿El nombre evita los verbos que no dicen nada (`manejar`, `procesar`, `gestionar`) y no se distingue de otro solo por un número?
- [ ] ¿El método no repite el nombre de su objeto, y los opuestos van en pares simétricos?
- [ ] ¿Los parámetros seguidos del mismo tipo no se pueden cruzar: van con nombre o con un tipo propio por concepto?
- [ ] ¿Objeto entero o campos sueltos lo decidió la abstracción de la rutina, sin armar un objeto solo para la llamada?

### Programación defensiva (cap. 8)

- [ ] ¿Todo dato externo (HTTP, archivo, cola, usuario, otro servicio) se valida y se convierte a su tipo en el puerto de entrada, antes de tocar el dominio?
- [ ] ¿La validación vive una sola vez, en el borde, y no copiada en cada rutina privada?
- [ ] ¿Seguiste la estrategia de errores del SDD (corrección o robustez), en vez de decidir en local?
- [ ] ¿Ningún camino inventa un valor de negocio (monto, folio, fecha, estado, dato personal) cuando el dato falta o es malo?
- [ ] ¿Ningún error queda tragado: `catch` vacío, error de retorno ignorado, `Result` descartado, promesa sin esperar? ¿El silencio que sí corresponde dice por qué?
- [ ] ¿Usaste el mecanismo de error del stack (`error` en Go, `Result` en Rust, ProblemDetails, la excepción del framework), y no una doctrina traída de otro lenguaje?
- [ ] ¿El error que cruza el puerto habla en el idioma de la interfaz ("pedido no disponible") y no en el del disco o del driver?
- [ ] ¿El mensaje lleva el dato que causó el fallo, y no lleva nada que ayude a un atacante?
- [ ] ¿El caso ordinario (lista vacía, borrar algo que ya no existe) es flujo normal y no un error inventado?
- [ ] ¿Las aserciones guardan solo lo que nunca debe pasar con dato interno ya saneado, y no llevan código con efecto?
- [ ] ¿La evidencia del AC es el test de la costura, y no una aserción ni un registro?
- [ ] ¿Hay el código defensivo justo: el cálculo que importa protegido, sin chequear cada parámetro en cada rincón?

### Desarrollo y producción (cap. 8)

- [ ] ¿El caso no previsto (la rama por defecto, el estado que "no puede darse") falla de forma imposible de ignorar en desarrollo?
- [ ] ¿En producción ese mismo fallo se recupera o termina en un error definido, sin perder el trabajo de quien usa el sistema?
- [ ] ¿Las comprobaciones del cálculo que importa (dinero, folio) siguen activas en producción?
- [ ] Si arriba se maneja el error y abajo solo se reporta: ¿arriba lo maneja de verdad?
- [ ] ¿Miras el error de las llamadas al sistema y a la librería, aunque "nunca fallen"?
- [ ] ¿Conoces los errores que lanza la librería que usas (Context7 o un spike), en vez de descubrirlos en producción?
- [ ] ¿El registro de errores no expone datos sensibles a quien no debe leerlos?
- [ ] ¿El texto de error que ve el usuario dice que es interno y cómo reportarlo?

### Pensar la rutina antes del primer test (cap. 9)

- [ ] ¿El trabajo está definido, encaja en el diseño y lo pide un AC (`check-spec` en verde)?
- [ ] ¿Puedes decir qué problema resuelve la clase y dar un buen nombre a ella y a cada rutina? Si no puedes, falta diseño.
- [ ] ¿Sabes por qué costura pública se va a probar, antes de escribirla?
- [ ] ¿Buscaste primero en la librería estándar, en el stack y en el repo una pieza que ya lo haga? ¿El algoritmo sale de una fuente conocida y no se inventa en la feature?
- [ ] Si el dato es el protagonista: ¿pensaste la estructura antes que las ramas?
- [ ] ¿Escribiste los pasos en lenguaje llano, al nivel de la intención, sin sintaxis del lenguaje, y los repasaste de cabeza?
- [ ] ¿Comparaste varias ideas y guardaste la mejor antes de que hubiera código?
- [ ] ¿Atendiste las señales que mandan de vuelta al diseño: un dato global, una operación que pertenece a otra clase, un renglón que esconde demasiado?
- [ ] ¿El test de la costura quedó en rojo enseguida, sin posponerlo hasta tener la rutina diseñada en comentario?
- [ ] Con el verde: ¿recorriste el camino nominal, los extremos y los errores, y entiendes cada línea que escribiste?
- [ ] ¿Borraste el pseudocódigo que repetía el cómo y dejaste solo el comentario que dice el porqué?
- [ ] Si la rutina salió mal: ¿volviste a pensarla, en vez de parchar?

### Antes de dar la rutina por buena (cap. 9)

- [ ] ¿Dejaste dicho qué esconde la rutina, qué entra, qué sale y qué garantiza cada lado?
- [ ] ¿Pensaste la eficiencia como interfaz estable y código legible, salvo que un AC o el SDD fijen un presupuesto?
- [ ] ¿Puedes explicar por qué pasa el test, y no solo que pasa?
- [ ] ¿Sospechaste primero de tu código, antes que del compilador, del framework o del entorno?
- [ ] ¿Evitaste tantear cambios contra el test hasta que pasara? A los dos intentos sin verde se para.
- [ ] ¿Resolviste en su causa cada advertencia del compilador y del linter del stack?
- [ ] Si al codificar apareció un error del SDD o del requisito: ¿fue parada de pair, y no un arreglo dentro de la rutina?

---

## Capítulo 5 — Diseño durante la construcción

En un proyecto chico, mucho diseño ocurre sentado al teclado. En uno grande, la arquitectura del capítulo 3 (skill `code-complete-prerrequisitos`) cubre el sistema y deja el resto para la construcción. El diseño rara vez llega tan cerrado que codificar sea mecánico. Tratarlo como actividad explícita es lo que saca provecho. El marco ya tiene que estar satisfecho: sin SDD sellado, este capítulo no arranca.

El diseño enlaza requisitos con código. Es un problema perverso: a menudo solo se define al resolver una parte. El puente de Tacoma Narrows aguantaba la carga prevista y se cayó por un efecto que el plano no había nombrado. En el arnés esa perversidad se recorre con rebanadas `F-n`, no saltándose el problema ni las decisiones caras.

El proceso es desordenado y el resultado tiene que verse ordenado. El error de diseño es más barato que el mismo error ya escrito en código. Una buena solución y una mala suelen diferir poco. Saber "cuánto basta" es parte del desorden: la respuesta floja es "cuando se acaba el tiempo". El diseño también restringe. Sin restricciones el sistema es un edificio con una habitación por zapato. `NO-n` y YAGNI son esas restricciones. Tres personas pueden devolver tres diseños aceptables del mismo problema. Por eso las técnicas son heurísticas, no un algoritmo que una línea de código viole. El diseño emerge: revisiones, la conversación del pair, escribir el código y corregirlo. Casi todo sistema cambia durante la primera construcción y más al extenderse. Cuánto cambio se acepta depende de la clase de software del capítulo 3 (skill `code-complete-prerrequisitos`).

### El imperativo técnico

El imperativo técnico primario es manejar la complejidad. Brooks separa dificultad esencial (el mundo real, las dependencias, el caso que tiene que ser exacto) y accidental (la que las herramientas ya fueron quitando). Cuando un proyecto falla por causa técnica, suele ser complejidad sin dueño: nadie puede decir qué rompe un cambio. Dijkstra: ningún cráneo contiene un programa moderno. El objetivo es poder ignorar el resto mientras se trabaja una parte.

Tres diseños salen caros: solución compleja para un problema simple, solución simple e incorrecta para un problema complejo, y solución compleja inapropiada para un problema complejo. El ataque es doble. Bajar la complejidad esencial que alguien tiene que tener en la cabeza a la vez. Impedir que la accidental se multiplique.

Características internas que el capítulo pide, traducidas. Varias se pisan entre sí: elegir el balance es el trabajo.

| Característica | En el arnés |
| --- | --- |
| Complejidad mínima | Una parte del código se entiende sin cargar el resto. Un diseño "ingenioso" que obliga a tenerlo todo presente falla esta prueba. |
| Fácil de mantener | El lector del diff es la audiencia. El revisor aislado es ese lector. |
| Acoplamiento bajo | Puertos del stack. Pocas mangueras entre subsistemas. |
| Extensión sin violencia | El cambio probable cae en una pieza. El resto no se entera. |
| Reuso | Sale de piezas ya factorizadas. No se diseña "por si otro sistema lo pide". |
| Fan-in alto | Muchas clases usan una utilidad baja. La utilidad es profunda. |
| Fan-out bajo o medio | Más de unas siete clases usadas desde una clase es señal de complejidad (Card y Glass 1990; Basili, Briand y Melo 1996). Señal, no gate. |
| Portabilidad y delgadez | Sin piezas de más. Lo extra hay que escribirlo, revisarlo, probarlo y mantenerlo compatible. |
| Estratificación | Una capa se lee sin bajar a la de abajo. El código viejo y malo se esconde detrás de una capa nueva. |
| Técnicas estándar | Lo exótico se reserva para lo que el problema pide distinto. |

### Niveles

| Nivel | Qué se decide | Dónde vive |
| --- | --- | --- |
| 1. Sistema | El producto entero | PRD y SDD |
| 2. Subsistemas o paquetes | Bloques y quién puede llamar a quién | SDD. Reglas, UI, acceso a datos, dependencias del sistema. El diagrama de sistema es un grafo sin ciclos. |
| 3. Clases | La interfaz de cada clase dentro del bloque | Construcción de la feature. Capítulo 6. |
| 4. Rutinas | La interfaz pública ya dicha, más las privadas | Implementer. Capítulo 7. Definir las rutinas suele corregir la interfaz de la clase. |
| 5. Interior de la rutina | Pseudocódigo, algoritmo, orden de los párrafos | Implementer, antes del primer test de esa rutina. Capítulos 8 y 9. |

El nivel 2 hace falta en cualquier trabajo de más de unas semanas. Sin reglas de comunicación, cada bloque habla con todos y separar deja de servir. La relación más simple es que un subsistema llame rutinas de otro. Contener clases de otro es más enredado. Heredar a través del subsistema es lo más enredado. En duda, restringir temprano y aflojar después. Saltar el nivel 2 es una decisión consciente, no un olvido. El nivel 3 hace falta en un trabajo de más de unos días. El 4, en uno de más de unas horas, aunque sea solo en la cabeza. El 5 siempre ocurre: o consciente y bien, o sin darse cuenta y mal.

Los subsistemas de siempre ya están en el stack: reglas de negocio, UI sustituible, acceso a datos, dependencias del sistema. `check-architecture.py` es la regla de quién habla con quién.

### Heurísticas, no un segundo método

Se prueban. Ninguna garantiza el resultado. Si una no ilumina, se deja y se prueba otra. Si un enfoque no avanza, se cambia de forma: escribirlo en prosa, dibujarlo, pensar la fuerza bruta.

Tampoco hace falta cerrar todo el diseño de una vez. Un punto que todavía no tiene información suficiente se anota y se decide en la vuelta siguiente, cuando el código de la rebanada ya enseñó algo. Decidirlo antes es decidir con la menor experiencia. La excepción es la decisión cara de cambiar: esa no espera, es parada de pair.

* Objetos del mundo real y objetos sintéticos. Atributos, qué se les puede hacer, qué pueden hacerse entre sí, qué queda público. El dominio del stack es ese lugar. El mapeo uno a uno con el mundo es el arranque, no la última palabra.
* Abstracción consistente y detalles escondidos. Dueño: Ousterhout. La pregunta que cierra muchos nudos es "¿qué escondo?". Lo que McConnell agrega está en "Esconder", más abajo.
* Heredar cuando simplifica. El capítulo 6 afina esto: la contención es el default.
* Zonas que van a cambiar, aisladas. Eso ya es un `D-n` cuando el cambio es caro. Un cambio local no abre otro documento. La lista de sospechosos está en "Qué suele cambiar".
* Acoplamiento flojo. El acoplamiento semántico (un módulo que sabe el orden interno de otro, un cast al tipo derivado, un dato global que "ya fue inicializado") no lo ve el compilador y rompe lejos del cambio. Los criterios están en "Cómo se juzga el acoplamiento".
* Modos de falla. Preguntar de qué maneras puede fallar el diseño, y no solo copiar lo que ya funcionó (Petroski 1994). Los puentes que cayeron copiaban puentes que seguían en pie.
* Patrones comunes. Ver abajo. El catálogo no se copia aquí.
* Cohesión fuerte, contrato de la clase, responsabilidades, diseño pensado para probarse. La prueba del arnés es la costura pública del AC.
* Momento de enlace elegido a propósito. Atar temprano simplifica. Atar tarde flexibiliza. La pregunta es cuál de los dos pide el problema.
* Un solo lugar correcto para cada conocimiento no trivial (Plauger). Una constante con nombre ya es ese lugar.
* Fuerza bruta que funciona, antes que una solución elegante que no funciona. La búsqueda binaria se publicó en 1946 y tardó 16 años en ser correcta para todos los tamaños (Knuth). El orden de magnitud lo cubre CLRS. No se inventa un algoritmo en la feature.
* Un diagrama. El SDD ya pide Mermaid. El spec no abre un segundo dibujo.
* Caja negra: se sabe qué entra y qué sale. Si hace falta saber el interior para predecir la salida, el módulo no está haciendo su trabajo.

### Esconder

El dueño del tema es Ousterhout. McConnell agrega criterio práctico.

Hay dos clases de secreto. Una es la complejidad que nadie necesita ver mientras no trabaja en ella: un tipo enredado, un formato de archivo, un test booleano largo, un algoritmo. La otra es la fuente de cambio, para que el cambio caiga en un solo lugar.

La pregunta "¿qué escondo?" encuentra salidas que "¿esto es un objeto?" no ve. Un folio declarado como entero en veinte sitios invita a sumarlo y a compararlo, y obliga a tocar los veinte sitios el día que lleve letras. Un tipo propio para el folio lo evita sin crear una clase con toda su ceremonia.

A la interfaz pública entra solo lo que no compromete el secreto. La tentación es publicar lo que le resulta cómodo al llamador de hoy, y eso termina exponiendo casi todo. Si la interfaz no se estabiliza después de varios intentos, el que falla es el enfoque: se prueba otro.

Cuatro cosas estorban:

* Información repartida: el literal repetido, la interacción con el usuario mezclada por todo el código, el dato global leído desde todas partes.
* Dependencia circular: A llama a B y B llama a A. Ninguna se prueba sin la otra.
* Confundir dato de clase con dato global. El dato de una clase chica lo tocan pocas rutinas que se conocen entre sí: no tiene el riesgo del global. En una clase enorme la diferencia se borra.
* Miedo al costo en rendimiento. Es prematuro. Un diseño modular es la mejor preparación: cuando la medición señale el punto caliente, se optimiza esa pieza sin tocar el resto. Sin un AC de rendimiento no se abre el interior.

Los programas grandes que esconden información resultaron unas 4 veces más fáciles de modificar que los que no (Korson y Vaishnavi 1986).

### Qué suele cambiar

Tres pasos: nombrar lo que puede cambiar, separarlo en su pieza y dejar la interfaz insensible a ese cambio. Los sospechosos de siempre:

* Reglas de negocio: impuestos, tarifas, políticas.
* Dependencias del entorno: hardware, sistema operativo, proveedor externo.
* Entrada y salida: formatos de archivo, de pantalla y de reporte, y toda interfaz externa.
* Características no estándar del lenguaje o de una librería. Van detrás de una interfaz propia.
* Zonas difíciles de diseñar o de construir. Se encierran porque pueden salir mal y haber que rehacerlas.
* Variables de estado. Un booleano de hoy tiene tres valores mañana: mejor un tipo enumerado y una consulta con nombre que el campo leído por todos lados. El detalle es de la skill `code-complete-datos-y-control`.
* Límites de tamaño. El número va en una constante con nombre.

El alcance del efecto es proporcional a la probabilidad. Un cambio probable tiene que caber fácil. Solo un cambio muy improbable puede tocar varias clases. También pesa el costo de prever: un cambio poco probable y barato de prever merece más atención que uno poco probable y caro.

Para encontrar las zonas se identifica el núcleo mínimo que le sirve al usuario, que casi no cambia, y se piensan los incrementos más chicos sobre él. Cuentan también los de calidad: concurrencia, idioma. Esos incrementos son los cambios posibles.

Esto no es diseñar ni codificar por adelantado. Se aísla la zona. No se construye lo que todavía nadie pidió.

### Cómo se juzga el acoplamiento

Tres criterios:

* Tamaño. Menos conexiones es mejor: un parámetro antes que seis, cuatro métodos públicos antes que treinta.
* Visibilidad. La conexión se ve. Pasar el dato por parámetro es visible. Modificar un dato global para que otro lo lea es a escondidas.
* Flexibilidad. Qué tan fácil le resulta a otro módulo llamar a este. Una rutina que recibe el objeto entero y usa dos de sus campos obliga a fabricar el objeto a quien solo tiene esos dos campos.

Pasar datos simples por parámetro o instanciar un objeto es acoplamiento normal. Exigir que el llamador conozca un tercer objeto para pasarlo aprieta más. El peor es el semántico. A los casos de la lista de heurísticas se suman dos: una bandera que le dice al otro módulo qué hacer, y un objeto a medio inicializar porque "el otro solo usa tres métodos".

Si usar un módulo obliga a pensar en su interior, el módulo ya no simplifica nada.

### Patrones

McConnell trata el patrón como núcleo de solución ya hecha: baja complejidad, guarda los matices que la primera vez se descubren tarde, sugiere alternativas y sube la conversación de nivel. La trampa es forzar el código hasta que parezca el patrón, y la otra es usarlo por ganas de probarlo. Las dos suben la complejidad que el capítulo quiere bajar.

El dueño sigue siendo [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). En el sombrero de feature se escribe el código más simple que pone el test en verde. El patrón entra en el sombrero de refactor, cuando un smell del código ya escrito lo pide. Nombrar Adapter, Factory o Strategy en el plan vertical solo si el SDD o el stack ya lo usan. Una feature no estrena un patrón que el spec no necesitaba.

### Cuánto diseño, y cómo se practica

Se itera. El segundo intento suele mejorar al primero, y cada intento enseña algo que el otro no veía. Arriba y abajo a la vez: el panorama ordena el detalle, y el detalle impide que el panorama flote. Se parte el problema (Dijkstra: el cráneo no alcanza) y se sigue descomponiendo hasta que codificar el siguiente nivel sea más fácil que seguir partiéndolo. También basta cuando el diseño baja hasta una tarea ya hecha antes, o a una variación simple de ella. Si ahora ya es un poco tramposo, después será inaguantable para quien lo lea.

De arriba hacia abajo se difieren los detalles de construcción y se esconden abajo. De abajo hacia arriba se ven pronto las utilidades y las piezas que el hardware o el contrato ya dictan. Usar solo una de las dos deja cajas con piezas sueltas o una cima que el detalle de abajo desmiente. Se prueban las dos.

El prototipo experimental del capítulo es el mínimo código desechable que responde una pregunta concreta. "¿Este almacén sostiene 1.000 transacciones por segundo bajo los supuestos X, Y y Z?" es una pregunta. "¿El framework sirve?" no lo es. Si quien escribe cree que el código va a quedar en producción, deja de escribir el mínimo y empieza a construir el sistema. McConnell sugiere otro lenguaje, o un prefijo que delate el descarte.

Eso choca con `F-1`. El esqueleto del arnés es producto, se mide en la costura y no se tira. Un spike que responde una pregunta de diseño no es la candidata, no se mergea y no se bautiza como código de producción. Si la pregunta ya está respondida por el stack o por una decisión `D-n`, no hay spike.

El diseño de a dos ya existe: el sí del usuario al spec, el pair por defecto en toda feature, la parada cuando aparece una decisión que el plan no tenía. La inspección formal es el capítulo 21 (skill `code-complete-revision`). No se agrega un gate. Cada forma sirve para algo distinto. La conversación suelta genera alternativas: eso es el pair. La revisión estructurada encuentra errores: eso es el revisor aislado. No se le pide a una lo de la otra.

Capturar el diseño es el `## Plan vertical`, los `D-n` y el propio código. La decisión local se escribe donde la ve quien toca el código: el comentario de cabecera de la clase o del módulo, que dice el porqué. Wiki, tarjetas CRC o un UML aparte no son artefactos del arnés. El esfuerzo de diseño va a explorar alternativas, no a pulir su descripción. McConnell casi no ve proyectos con diseño de más. A veces sí los ve con documentación de diseño de más.

Diseñarlo todo antes y no diseñar nada son las dos únicas cantidades de diseño que fallan siempre.

Cuánto detalle antes de codificar, según la tabla del capítulo, pesada con la clase de software:

| Situación | Detalle antes de construir | Formalidad |
| --- | --- | --- |
| Equipo ducho en el dominio, feature de negocio, vida corta | Bajo. El plan vertical de hasta 5 pasos. | Baja. El spec. |
| Equipo ducho en el oficio y nuevo en el dominio | Medio. | Media. |
| Misión crítica (dinero, folio, datos personales), vida larga | Medio, con la decisión cara ya en el SDD. | Media-alta. Enmienda. |
| Vida crítica | Alto. | Alta. Fuera de alcance. |

Si los factores se contradicen, pesa el que más daño hace al equivocarse. McConnell se inclina a detallar de más cuando duda: los peores huecos son las zonas que parecían fáciles y se dejaron sin diseño. En el arnés ese "de más" es pensar la costura y la clase que la sostiene, dentro de la feature. No es un segundo documento de diseño. El diseño de la clase y de la rutina es construcción. La arquitectura sigue en el SDD.

---

## Capítulo 6 — Clases que se pueden ignorar

Una clase es datos y rutinas con una responsabilidad cohesiva, o un conjunto cohesivo de servicios aunque no compartan datos. Su trabajo es ampliar la parte del programa que se puede ignorar con seguridad mientras se toca otra. Una clase que no permite eso no está haciendo su trabajo.

El fundamento es el tipo abstracto de datos: datos más las operaciones que los tocan, con la representación escondida. Sin esa idea se crean clases que solo lo son de nombre, bolsas de datos y rutinas. Con ella, el resto del programa habla de la fuente, el empleado o la tasa, no del arreglo o del entero que hay debajo. Hasta un ítem simple (una luz, una tarifa) gana con esa envoltura si el nombre y el lugar del cambio quedan en un solo sitio. La clase, en el sentido del capítulo, es ese tipo abstracto más herencia y polimorfismo.

El nombre de la clase y de sus operaciones no delata el medio donde vive el dato: `Clientes`, no `ArchivoDeClientes`. Si mañana los clientes viven en memoria o en otro almacén, el nombre sigue diciendo la verdad.

### Interfaz

La interfaz presenta una abstracción consistente. Esconder algo: una interfaz de sistema, una decisión de diseño o un detalle de implementación. Muchos problemas salen de romper esa sola regla. La abstracción y la cohesión se miran juntas. Si la cohesión es débil y no se ve el corte, la pregunta útil es si la abstracción es una sola.

El dato miembro no se publica. Quien lee el código importa más que quien lo escribe: el atajo de escritura se paga cada vez que alguien lee. La parte semántica de la interfaz (hay que inicializar antes de llamar, el llamador cumple un orden que el compilador no exige) es la que se malusa. Donde se pueda, esa regla pasa a ser programática. Ousterhout ya marca el mismo olor: que el llamador ejecute varios métodos en un orden fijo para que la operación exista.

Más de unos siete datos miembro es señal de que la clase está haciendo de más (Miller 1956). Señal, no tope de gate. El número tolera más si los datos son primitivos y menos si son objetos complejos. Otra señal: la mitad de las rutinas trabaja con la mitad de los datos y la otra mitad con el resto. Son dos clases con un solo nombre.

Un envoltorio expone lo que el sistema necesita, no todo lo que trae la librería envuelta. Un adaptador que republica cada método del SDK no esconde nada, y el día que el SDK cambie hay que sostenerlos todos.

Al diseñar se revisa si cada operación pide su contraria: activar y desactivar, agregar y quitar. Se revisa. No se crea por simetría: entra si un AC la usa.

La abstracción se erosiona al modificar. Cada método nuevo responde si pertenece a la misma abstracción. Un método que formatea el PDF o que decide el reintento del envío no pertenece a `Factura`, aunque ponerlo ahí sea lo más rápido. En duda sobre la visibilidad de un miembro, se esconde. La pregunta que decide es si exponerlo es coherente con la abstracción.

La clase cumple su contrato y no sabe quién la usa. Un comentario del tipo "este campo va vacío porque el reporte de ventas lo espera así" delata que sabe de más.

### Encapsulamiento semántico y colaboración

Declarar privado es fácil. Lo difícil es no depender de lo que uno sabe del interior. Tres ejemplos: saltarse la inicialización porque "la primera operación ya la hace", no renovar el token porque "el cliente HTTP lo renueva solo", usar el límite de otra clase porque "valen lo mismo". En los tres el llamador depende de la implementación y no de la interfaz. Un cambio interno lo rompe y el compilador no avisa.

Si para usar una clase hay que abrir su código, la respuesta no es leerlo y programar según lo visto. Es corregir la interfaz: el contrato o su comentario se arregla hasta que alcance, y así le sirve al siguiente. Leer la implementación para entender está bien. Escribir código que depende de un detalle que la interfaz no promete, no.

Una clase llama a sus propias rutinas y a las de los objetos que crea o recibe. Evita encadenar llamadas sobre lo que esos objetos devuelven (`pedido.cliente().direccion().comuna()`): cada eslabón es una dependencia más. Es la ley de Demeter, y su dueño es la skill `pragmatic-programmer-diseno-flexible`. Los defectos de una clase crecen con la cantidad de rutinas distintas que llama y de clases que usa (Basili, Briand y Melo 1996).

### Contención y herencia

Se escribe más sobre herencia que sobre contención, y la contención es la que conviene por defecto. "Tiene un" se modela conteniendo. "Es un" es el único caso en que heredar dice la verdad. Heredar de un contenedor de lista para un censo de empleados miente: el censo no es una lista. Si se quiere la implementación y no la interfaz, se contiene.

La herencia suma complejidad, en contra del imperativo del capítulo 5. Se usa cuando simplifica y cuando se cumple la sustitución de Liskov: un programa escrito contra la clase base sigue siendo correcto si recibe la derivada (Liskov 1988; el resumen de Hunt y Thomas). Si no, la herencia está de adorno. Sustituir quiere decir que cada rutina de la base significa lo mismo en cada derivada. Si el llamador tiene que recordar que en una derivada `total()` incluye el impuesto y en otra no, no hay sustitución. Los stacks hexagonales ya prefieren composición.

Quien hereda acepta que la base le dicte la interfaz. Quien contiene decide la suya. Esa pregunta separa los dos casos. Si varias clases comparten datos y no conducta, contienen un objeto común. Si comparten conducta, hay una base o una interfaz.

Una clase se piensa y se documenta para que la hereden, o se cierra con lo que dé el lenguaje (`final`, `sealed`, no exportarla). Señales de herencia mal puesta:

* Una base con una sola derivada. Es diseño adelantado. No cuenta el puerto que la regla del stack exige.
* Una derivada que redefine una rutina para dejarla vacía. El error está en la base: lo que varía sale a un objeto contenido.
* Una clase con una sola instancia, cuando la diferencia cabía en un dato.
* Un dato de la base declarado protegido. La herencia le abre el interior de la base a la derivada. La derivada entra por un acceso, no al campo.
* Un árbol de más de dos o tres niveles. Es el límite práctico que da McConnell, y los árboles profundos se asocian a más defectos (Basili, Briand y Melo 1996). El 7±2 sirve mejor para contar las derivadas de una base.

Un `switch` sobre el tipo que se repite en varios sitios pide polimorfismo, en el sombrero de refactor. Un `switch` que reparte órdenes distintas se queda: forzarle una jerarquía diluye el significado. La herencia múltiple sirve solo para sumar una capacidad independiente (una interfaz, un trait, un mixin).

El constructor deja inicializados todos los datos. La copia es completa por defecto. Compartir la referencia para ahorrar es una optimización que agrega código frágil (contar referencias, comparar, borrar). Sin medición ni AC de rendimiento no se hace. Las reglas de constructores, destructores, `virtual` y `final` cambian con el lenguaje: las responde el stack y Context7, no una tabla de C++, Java o Visual Basic copiada a otro repo.

### Cuándo crear una, y cuándo no

La razón principal es reducir complejidad: escribirla una vez y después usarla sin saber el interior. También sirven aislar un algoritmo o un protocolo, esconder un detalle (aunque sea mundano), limitar el efecto de un cambio, esconder un dato global detrás de acceso, reunir rutinas que se pasan el mismo parámetro una y otra vez, y tener un solo lugar que controla una tabla, un archivo o una conexión.

Si el producto va a existir en variantes (por cliente, por país), lo que varía va en su propia clase y el resto no se entera. Pensar en la familia de programas, y no en uno solo, anticipa categorías enteras de cambio. Vale cuando la variación ya está en el PRD o en una `D-n`. No vale como apuesta.

El reuso que el capítulo cuenta (NASA SEL, McGarry, Waligora y McDermott 1989: los proyectos siguientes orientados a objetos reutilizaron más del 70 % del código, frente a cerca del 35 % en diseño funcional) no autoriza a dorar la feature. El núcleo de ese enfoque identifica candidatos al final del proyecto, como trabajo aparte, no "por si acaso" durante la construcción. Empaquetar operaciones relacionadas (las trigonométricas, las de cadena) puede ser una clase, un paquete o un namespace, según el lenguaje. Un refactor concreto del capítulo 24 (skill `code-complete-refactor-y-rendimiento`) también crea clases. El catálogo de olores sigue en GoF y Fowler. Este archivo no lo repite.

Clases que se evitan:

* La clase dios, que todo lo sabe y todo lo manda, y vive de leer y escribir a las demás. Esa conducta vuelve a las clases que tienen los datos (Riel 1996).
* La clase que solo tiene datos y ninguna conducta. Pasa a ser atributo de otra.
* La clase bautizada con un verbo y sin datos (`DatabaseInitialization`). Es una rutina de otra clase.

Por encima de la clase, el paquete agrupa y declara qué paquetes pueden usar a cuáles, y si ese uso es herencia, contención o las dos. En el arnés ese paquete es el módulo del stack, y la regla de uso es `check-architecture.py`.

---

## Capítulo 7 — Rutinas de una sola cosa

Una rutina es un método o procedimiento invocable para un solo propósito. La razón principal para crearla es que el programa quepa en la cabeza. Leer mejor, fallar menos y poder cambiarla pesan más que ahorrar espacio. A veces la operación que más gana al extraerse es una simple. Eso no autoriza el método de tres líneas que solo pasa la llamada: ese corte está cerrado en el conflicto de largo, más abajo.

### Razones para crearla

Además de bajar la complejidad y de no duplicar, valen estas:

* Dar nombre a un bloque. El nombre documenta la intención mejor que un comentario.
* Sacar un bloque muy anidado: un bucle interior, un condicional profundo.
* Esconder una secuencia. Dos pasos que tienen que ir en cierto orden viven en una rutina, y el orden deja de estar repartido por el sistema.
* Dar nombre a un test booleano enredado. El flujo principal se lee sin el detalle, y el test gana un lugar donde quedar claro.
* Aislar lo que no es portable, y dejar un solo lugar para optimizar después.

Que todas las rutinas sean chicas no es una razón.

La operación chica crece. Una conversión de una línea repetida en varios sitios recibe un día un caso límite, y el arreglo va en todos los sitios o en uno.

El criterio del arnés no cambia. La rutina corta vale cuando esconde algo: un orden, un test, una conversión. No vale cuando solo reenvía.

### Cohesión, nombre, parámetros

La cohesión funcional es la meta: hace una cosa y la hace bien. Un estudio de Card, Church y Agresti (1986) encontró las rutinas de cohesión funcional libres de defectos con más frecuencia. Otro (Selby y Basili) encontró que las de peor razón acoplamiento/cohesión tenían unas 7 veces más errores y costaban unas 20 veces más de corregir. La cohesión secuencial, comunicacional o temporal es más débil. La procedural, lógica o coincidental se reescribe. Un `Startup` con un solo propósito claro puede ser funcional. El mismo cuerpo bautizado por el reloj ("todo lo que pasa al arrancar, junto") no lo es.

Qué es cada una y cómo se arregla:

| Cohesión | Qué une las operaciones | Arreglo |
| --- | --- | --- |
| Secuencial | Van en orden y se pasan el dato, sin formar una función completa. | Una rutina por resultado. Una puede llamar a la otra. |
| Comunicacional | Solo usan el mismo dato. | Cada operación va cerca de donde ese dato se crea o se cambia. |
| Temporal | Pasan en el mismo momento. | La rutina orquesta: llama a otras y no hace ella el trabajo. |
| Procedural | Un orden que viene de fuera, como el de la pantalla. | Cada operación en su rutina, y la que llama tiene un trabajo completo. |
| Lógica | Una bandera elige cuál de varias operaciones sin relación corre. | Una rutina por operación. Se salva el despachador, que solo reparte la orden y no procesa. |
| Coincidental | Nada. | Rediseñar. |

Con cohesión mala rinde más reescribir que diagnosticar.

El nombre delata la calidad. Si es malo y es exacto, la rutina está mal diseñada. Si es malo y es inexacto, no dice lo que el programa hace. En los dos casos se cambia el código, no se acostumbra el lector. Un procedimiento se nombra verbo más objeto. Una función se nombra por el valor que devuelve, y ese valor existe en todos los caminos. Las operaciones repetidas comparten la convención del stack. Inventar cuatro formas de leer el mismo identificador obliga a todo el equipo a recordar un detalle que no importa.

Más señales en el nombre. Los verbos que no dicen nada (`manejar`, `procesar`, `gestionar`) delatan una rutina sin propósito claro, o un nombre flojo para una rutina buena: hay que distinguir cuál de las dos. Dos rutinas no se distinguen por un número. Un método no repite el nombre de su objeto (`factura.emitir()`, no `factura.emitirFactura()`): al heredar, la repetición termina mintiendo. Los opuestos van en pares simétricos (abrir y cerrar, agregar y quitar). Si para decir la verdad el nombre necesita una "y", sobra un efecto lateral, no falta nombre. El largo es el que haga falta para que se entienda.

Una rutina es función cuando su propósito es devolver el valor que su nombre dice. Si su propósito es un efecto, es procedimiento, y cómo reporta el fallo lo dice el stack.

Los parámetros son de las zonas más defectuosas. Basili y Perricone (1984) atribuyen el 39 % de los errores a interfaces internas entre rutinas. El tope comprensible ronda los siete. Once es el ejemplo malo del capítulo. El orden es entrada, luego entrada-y-salida, luego salida, alineado con las rutinas hermanas. Cada parámetro se usa. Uno de entrada no se recicla como variable de trabajo. La lista, tomada entera, presenta una abstracción. La lista larga ya es un smell de Fowler (`Long Parameter List`): se trata en el sombrero de refactor, con un objeto de parámetros cuando el dato viaja junto. No es un gate nuevo.

Las rutinas con variables sin usar tuvieron más errores (Card, Church y Agresti 1986): el parámetro que sobra se quita. El estado o el error van al final, o donde la convención del stack los ponga. Las suposiciones de la interfaz se escriben al hacerlas, no después: si el parámetro es de entrada o se modifica, la unidad, el rango, los valores que nunca deben llegar. Mejor en el tipo o en una aserción que en un comentario.

Objeto entero o campos sueltos: decide la abstracción de la rutina. Si necesita tres datos que por casualidad viven en el mismo objeto, recibe los tres datos. Si trabaja "con este objeto", recibe el objeto. Dos señales corrigen la elección. Si el objeto se arma solo para la llamada y se desarma después, tocaba pasar los campos. Si la lista cambia a cada rato con campos del mismo objeto, tocaba pasar el objeto. En general, el código que prepara una llamada y limpia después de ella dice que la rutina está mal diseñada.

Varios parámetros seguidos del mismo tipo se cruzan sin que el compilador avise. Lo evitan los argumentos con nombre, o un tipo propio por concepto (monto, folio, identificador).

### Cuánto puede medir

McConnell recoge el debate y no lo cierra con un número mágico. El ideal teórico que se cita a menudo es una pantalla o una o dos páginas, unas 50 a 150 líneas. IBM llegó a limitar a 50. TRW, a dos páginas. Los estudios que resume:

* Al crecer la rutina, hasta 200 líneas, bajaban los errores por línea (Basili y Perricone 1984).
* El tamaño no correlacionó con errores cuando sí lo hacían la complejidad estructural y la cantidad de datos (Shen y otros 1985).
* Las rutinas de 32 líneas o menos no salieron más baratas ni con menos defectos. Las de 65 o más salían más baratas por línea (Card, Church y Agresti 1986; Card y Glass 1990).
* Por debajo de 143 enunciados, un 23 % más de errores por línea, y a la vez 2,4 veces más baratas de arreglar (Selby y Basili 1991).
* Menos cambios cuando el promedio rondaba 100 a 150 líneas (Lind y Vairavan 1989).
* Las más defectuosas pasaban de 500 líneas. Desde ahí la tasa sigue al tamaño (Jones 1986a).

La conclusión del libro: en un programa orientado a objetos muchas rutinas son de acceso y serán cortas. Un algoritmo complejo puede crecer de forma orgánica hasta 100–200 líneas de código no vacías y no comentario. La cohesión, el anidamiento, las variables, los puntos de decisión y los comentarios que hagan falta mandan sobre un tope artificial. Pasar de unas 200 líneas pide cuidado: los estudios que ven ventaja en la rutina larga no distinguen tamaños por encima de eso.

Ousterhout, y el implementer del arnés, prefieren la función profunda y cohesiva de unas 30 a 80 líneas, con un solo nivel de abstracción, y prohíben partirla en micro-métodos de 3 a 5 líneas. Los dos textos tienen razón en lo que atacan y se pisan en el número.

Resolución: ningún número es gate. Una rutina de tres líneas que solo reenvía la llamada sigue siendo un olor, y gana Ousterhout. Una rutina de 200 líneas no queda absuelta por el estudio de 1984: se mira anidamiento, decisiones y si hace más de una cosa. El criterio es una responsabilidad, un nivel de abstracción, módulo profundo. La parada de pair a unas 50 líneas o 3 archivos es el tamaño de un ciclo TDD, no el tamaño de la rutina terminada.

Macros e inline, solo como último recurso. El inline rompe el encapsulamiento (el cuerpo queda en el encabezado) y puede inflar el código. Afinarlo por rendimiento exige medirlo. Sin un AC que pida ese rendimiento, no se toca. Los capítulos 25 y 26 (skill `code-complete-refactor-y-rendimiento`) siguen siendo el lugar de esa medición.

---

## Capítulo 8 — Programación defensiva

La idea es la del conductor defensivo: si a la rutina le llega un dato malo, no resulta herida, aunque la culpa sea de otra. En producción, "entra basura, sale basura" es programa flojo. Las respuestas aceptables son no dejar entrar la basura, no sacar nada, o sacar un error definido.

Eso viene después de no insertar el defecto. Diseño iterativo, pensar la rutina, escribir el test antes del código y la revisión pesan más que el código defensivo. El código defensivo también tiene defectos, y de más engorda y ralentiza. Se elige dónde hace falta. No se chequea cada parámetro en cada rincón.

Tres movimientos. Comprobar todo dato que llega de archivo, usuario, red u otra fuente externa, sobre todo si puede ser desborde, SQL, HTML o un entero que no cabe. Comprobar las entradas en la frontera, no en cada rutina privada. Decidir una sola vez qué se hace con la entrada mala.

### Aserciones y errores esperados

La aserción documenta una suposición durante el desarrollo y dispara cuando el programa se contradice. El manejo de errores es para lo que se espera que ocurra. La aserción es para el bug. No llevan código con efecto: si el build de producción las retira, ese efecto desaparece con ellas. Precondiciones y postcondiciones de datos internos ya saneados caben en aserciones. El dato externo no se "afirma": se valida. Cuando una aserción dispara, el arreglo es cambiar el código. No se "maneja".

En sistemas muy grandes y de vida larga el libro acepta las dos cosas para el mismo error: afirmar y además manejarlo. En el arnés eso vale para el cálculo que importa (dinero, folio): la comprobación se queda en producción y termina en un error definido. No autoriza a copiar la validación del borde en cada rutina.

Una aserción no es evidencia de AC. La evidencia sigue siendo el test de la costura. El usuario de producción no ve el texto de una aserción.

Técnicas para lo esperado, y cuándo no:

| Técnica | Cuándo se considera | Cuándo se descarta |
| --- | --- | --- |
| Valor neutro, siguiente válido, último valor, valor legal más cercano | Un sensor, un color de juego, un dato donde seguir es inocuo. | Un resultado que alguien va a creer. La radiografía y el cajero del capítulo no inventan un valor. |
| Registrar y seguir | Junto con otra técnica, si el registro no ayuda a un atacante. | Como única respuesta de un dato que cambia dinero o un folio. |
| Código de error o excepción hacia arriba | La frontera reporta y un nivel alto decide. | Ignorar el código. En los lenguajes que lo permiten, se mira igual. |
| Manejador central | Ya existe en el stack. | Crearlo "por el capítulo". Acopla el reuso, y tras un desborde de búfer la dirección del manejador puede estar comprometida (Howard y LeBlanc). |
| Mensaje en el punto del fallo | Casi nunca, en estos stacks. | Esparce UI, rompe el idioma y le cuenta el sistema a quien ataca. |
| Cada quien decide en local | Solo si el SDD ya fijó el criterio. | Como política: la corrección del conjunto deja de ser predecible. |
| Apagar | Vida crítica. Fuera de alcance. | Un portal de negocio. |

En la fila del código de error importa menos el mecanismo que la decisión de qué partes manejan el error y cuáles solo lo reportan. Si arriba se maneja y abajo se reporta, arriba tiene que manejarlo de verdad. Eso incluye las llamadas al sistema y a la librería: su error se mira aunque "nunca falle", y se reporta con su código y su descripción. Un registro de errores puede llevar datos sensibles: se decide quién lo lee.

Corrección: no devolver un resultado inexacto. Devolver nada es mejor que devolver algo mal. Robustez: seguir operando aunque a veces el resultado sea inexacto. Seguridad e instrumentos médicos se inclinan a la corrección. Aplicaciones de consumo, a la robustez. En CALPIL la feature de negocio se inclina a un fallo explícito en el puerto, visible para quien usa el sistema. Dinero, folio y datos personales se inclinan a la corrección: no hay folio inventado ni fila de más. Cuál de las dos vale en este producto es la estrategia de errores del SDD, incorporada en la plantilla `templates/sdd.md` bajo Componentes para guiar el borrador sin crear un gate rígido.

Ousterhout manda cuando el "error" es un caso ordinario: colección vacía, borrado idempotente. Ese caso es flujo normal. Inventarle un código de error crea el error que el diseño podía no tener. El dato no confiable que cruza la frontera sigue siendo manejo de errores, no un caso definido fuera de existencia.

### La barricada

Unas clases trabajan con dato sucio. Otras solo ven dato ya limpio. Las públicas del borde comprueban, convierten al tipo correcto en el momento de entrar (un "sí" no viaja como texto hasta el fondo) y rechazan. De ahí hacia adentro, un dato malo es un defecto del programa, y la herramienta es la aserción, no otra copia de la validación. Puede hacer falta más de un borde (UI y API). Decidir qué queda dentro es decisión de arquitectura: en estos stacks, el puerto. La misma idea vale dentro de una clase: los métodos públicos desconfían y sanean, y los privados dan el dato por bueno.

La excepción se reserva para lo verdaderamente excepcional. Usada con tino baja complejidad, porque el fallo no se puede ignorar. Usada por costumbre la sube: el llamador tiene que conocer lo que la rutina lanza, y eso rompe el encapsulamiento. No se relanza si se puede resolver ahí. No se lanza desde un constructor o un destructor salvo que se atrape en el mismo sitio: en C++ el destructor no corre si el constructor no terminó, y las reglas se vuelven las que solo un especialista recuerda. Se lanza al nivel de la abstracción de la interfaz. Un fin de archivo del disco no sale por la puerta de empleado: sale "dato de empleado no disponible". El mensaje lleva el dato que la causó (el índice ilegal y los límites) y no lleva una pista de ataque. Un `catch` vacío dice que el `try` no debía lanzar o que el `catch` no hace su trabajo. Si de verdad corresponde callar, queda registrado por qué. Hay que conocer las excepciones de la librería aunque el lenguaje no obligue a declararlas. Si la librería no las documenta, se consulta Context7 o se la ejercita en un spike.

El uso del error se estandariza por proyecto: qué se lanza, una base común, cuándo se maneja en local y cuándo sube. En el arnés eso ya es la skill del stack y la estrategia del SDD. La feature no inventa otra convención.

Elegir la excepción solo porque el lenguaje la tiene es programar *en* el lenguaje. Go, Rust, ProblemDetails o el tipo de error del stack ganan sobre una doctrina copiada de Java. El capítulo 4 (skill `code-complete-prerrequisitos`) ya cerró ese criterio.

### Qué queda en producción

La versión de desarrollo no hereda las restricciones de producción. Puede ser lenta, gastar memoria y traer operaciones extra, como verificar la integridad de una estructura que tiende a corromperse. Ese auxilio rinde más cuanto antes se escribe: después del primer tropiezo, no del cuarto.

En desarrollo el fallo tiene que ser imposible de pasar por alto: la aserción aborta, el caso no previsto hace ruido. La rama por defecto de un `switch` que no esperaba más casos es el ejemplo: ahí no se calla. Donde el lenguaje comprueba que el `match` cubre todos los casos, esa comprobación hace el trabajo. En producción el mismo fallo se recupera o cae con gracia, sin perder el trabajo de quien usa el sistema. Se dejan las comprobaciones de los errores que importan (el cálculo, no el pixel). Se retiran del binario de producción, por build o por bandera, las que solo sirven para cazar y las que tumban el proceso en un descuido trivial. Un auxilio que permitió diagnosticar después del release puede quedarse, cambiando el aborto por un registro. El texto que ve el usuario dice "error interno" y cómo reportarlo, no un insulto al puntero.

Eso no crea un gate de depurador ni una bandera `DEBUG` obligatoria. La evidencia del AC sigue siendo el test. El método para cazar el defecto, más allá de parar a los dos intentos sin verde, está en el capítulo 23 (skill `code-complete-pruebas-y-depuracion`).

La seguridad de la entrada (desborde, inyección, entero) la cubren las skills del stack. Este capítulo recuerda el criterio: comprobar, no confiar, y no informar de más.

---

## Capítulo 9 — Pensar la rutina antes del primer test

Construir una clase es iterativo. Se diseña en general (responsabilidad, secreto, abstracción de la interfaz, si alguien hereda, métodos públicos, datos no triviales). Se construye cada rutina. Al construirla aparecen rutinas que el diseño general no tenía, y eso corrige la clase. Al final se revisa la clase entera por lo que una rutina suelta no muestra. El test de cada rutina ocurre mientras se construye. En el arnés ese test es el de la costura del AC, no un test por método privado.

La rutina complicada sigue cuatro pasos: diseñarla, revisar el diseño, codificarla, revisar el código. El proceso de pseudocódigo es el favorito de McConnell para el diseño. El test-first (Beck 2003), el refactor y el diseño por contrato son alternativas o complementos. El arnés ya eligió el test-first como ciclo. Este capítulo no lo sustituye.

### Cómo se escribe el pseudocódigo

Enunciados precisos, en idioma de quien lee, sin sintaxis del lenguaje de destino. Al nivel de la intención: qué significa el paso, no cómo lo escribirá el lenguaje. Lo bastante bajo para que codificar sea casi automático. Si un renglón esconde un problema, se baja otro nivel. Si bajar ya es más lento que escribir el código, se para.

El pseudocódigo malo del capítulo mete `malloc`, punteros y códigos de retorno del lenguaje. Solo se podría implementar en ese lenguaje y no dice la intención. El bueno dice "si hay otro recurso, reservar la estructura, anotar que hay uno más en uso, inicializar, guardar el número donde el llamador indicó, devolver si se creó".

Beneficios que el capítulo atribuye: se revisan unas pocas líneas y se ven suposiciones que en código quedan escondidas (el ejemplo habla de 11 líneas de pseudocódigo frente a 35 de C++ o Java); el error se caza en el momento de menor costo; cambiar una línea de plano es más barato que mover el muro; y, en el libro, el pseudocódigo se convierte en comentario y el comentario nace alineado con el código.

Ese último paso choca con la regla de comentarios del implementer: se documenta contrato, invariante e intención, y se prohíbe parafrasear el código. McConnell mismo pide quitar el comentario que resultó redundante. Resolución: el pseudocódigo es pensamiento, no un estilo de comentario obligatorio. Se queda escrito en el código solo donde dice el porqué. Lo que repite el cómo se borra al codificar.

### El orden dentro del ciclo

Antes de la rutina se confirma que el trabajo está definido, que encaja en el diseño y que el requisito lo pide, aunque sea de forma indirecta. Eso ya es `check-spec` más el AC. Si el dato es el protagonista, se piensa antes que las ramas.

Antes de escribirla, la rutina tiene dicho qué esconde, qué entra, qué sale, qué garantiza quien llama y qué garantiza ella al volver. Se empieza por una frase que diga qué hace. Si esa frase cuesta, falta entender su papel en el programa.

Se busca primero en la librería estándar, en el stack y en el repo. Reusar código bueno es la mayor palanca de calidad y de productividad que el capítulo nombra. Se piensa qué puede salir mal (una entrada mala, un valor inválido que devuelve otra rutina) y se sigue la estrategia de errores del SDD.

La eficiencia tiene dos casos. En casi toda rutina basta una interfaz bien abstraída y código legible: eso deja cambiar la implementación después sin tocar a nadie. Si un AC o el SDD fijan un presupuesto de tiempo o de recursos, la rutina se diseña para cumplirlo. Fuera de esos dos casos, afinar la rutina suelta es esfuerzo perdido: la mejora grande sale del diseño de arriba, y no se sabe si hace falta hasta medir el conjunto.

Se escriben varias ideas y se guarda la mejor. En cuanto hay código, cuesta tirar el diseño malo: uno se encariña. Si aparece dato global, o una operación que pertenece a otra clase, se vuelve al diseño. Se aplica el mismo proceso de forma recursiva cuando un renglón se convierte en demasiado código, o el renglón sale a una rutina propia, cuyo nombre ya está escrito en él. Explicárselo al pair es la revisión más barata: lo que no se entiende en prosa no se va a entender en código.

En el arnés ese pensamiento ocurre antes de escribir el primer test de la costura, o en la parada de pair cuando el diseño no estaba en el plan. No es un artefacto nuevo. No es un comentario obligatorio. No abre otro gate. El primer ejecutable que demuestra la rutina sigue siendo el test en rojo. McConnell presenta el pseudocódigo como método principal y el test-first como alternativa. Gana el arnés: las dos cosas conviven, y el rojo no se pospone hasta tener la rutina diseñada en comentario.

Al revisar el código se recorren el camino nominal, los extremos y las excepciones. Si la rutina sale mal, se vuelve al pseudocódigo en vez de parchar. El verde de la costura es esa revisión hecha ejecutable. El revisor aislado mira el diff, no un documento de pseudocódigo aparte.

### Que funcione no basta

Una rutina que pasa el test no está terminada si no se sabe por qué pasa. Un verde que nadie sabe explicar es un defecto que todavía no se vio. Se entiende el papel de cada línea. Sospechar del compilador, del framework o del hardware es superstición: cerca del 95 % de los errores son del propio programa (Ostrand y Weyuker 1984). Primero se sospecha del código propio.

El libro pide no compilar hasta estar convencido de la rutina, para no caer en "una compilación más y sale". Hoy compilar y correr el test es gratis. Lo que queda de la idea es no tantear cambios contra el test hasta que pase. La parada a los dos intentos sin verde es ese freno.

Las advertencias del compilador y del linter del stack se resuelven en su causa. Una advertencia que se deja repetir tapa la que importa.

Al codificar puede aparecer un error que no es de la rutina: es del SDD o del requisito. Ese no se arregla en la rutina. Es parada de pair, y de ahí sale una enmienda o una vuelta al rol producto.

Con el verde, una pasada antes de cerrar el ciclo: la interfaz (todo parámetro se usa), una sola cosa, las variables, la lógica (límites, bucles, recursos que se liberan) y que cada comentario siga diciendo la verdad. Es el paso Refactor. El detalle de cada punto es de las skills `code-complete-datos-y-control` y `code-complete-codigo-legible`.

Señales de que faltó pensar antes: quedar arrinconado en la rutina y tener que empezar de nuevo, perder el hilo a mitad de camino, olvidar una parte.

---

## Matriz y conflictos cerrados

### Matriz

| Fase | Criterio |
| --- | --- |
| SDD | Nivel de sistema y de subsistema. Grafo de bloques sin ciclos. Estrategia de errores (corrección o robustez) y barricada en puertos guiadas en la plantilla. |
| Spec | El plan vertical deja la costura obvia de implementar. Una decisión que no cabe en cinco pasos y no está en un `D-n` es parada, no un segundo diseño. |
| Patrones | Vocabulario del dueño GoF. Entran en el sombrero de refactor. No se fuerzan ni se estrenan por ganas. |
| Implementer, clase | Una responsabilidad, un secreto, interfaz que se puede usar sin conocer el interior. Contención por defecto. Herencia solo si es "es un" y sustituye (Liskov). Sin clase dios, sin clase verbo, sin dato público. |
| Implementer, rutina | Una cosa, cohesión funcional, nombre que dice la verdad, parámetros en el orden entrada / modificación / salida, alrededor de siete como olor. Largo: módulo profundo. Ni micro-método ni rutina de 200 líneas absuelta. |
| Implementer, ciclo | Pensar la rutina (varias ideas, quedarse con la mejor) y enseguida el test de la costura en rojo. El pseudocódigo no reemplaza el TDD ni se queda como comentario que repite el código. |
| Defensivo | El borde valida y convierte. Adentro, el dato malo es un bug. La aserción no demuestra el AC. El caso ordinario no se vuelve error. El caso no confiable sí se rechaza. |
| Revisor | Barricada rota, `catch` vacío, excepción del disco que cruza el puerto, lista de parámetros que no abstrae, clase que no deja ignorar el resto. Hallazgo sobre el diff. Sin gate nuevo. |
| Spike | Pregunta concreta, código mínimo, no se mergea. `F-1` sigue siendo producto. |

### Conflictos cerrados

* Largo de rutina. McConnell deja crecer hasta unas 100–200 líneas de código no vacías y no comentario, con cuidado al pasar de 200, y dice que el tope artificial estorba. Ousterhout y el implementer prefieren unas 30 a 80 y prohíben el corte de 3 a 5 líneas. Ningún número es gate. Gana el criterio de una responsabilidad y un nivel de abstracción. La parada de ~50 líneas es el ciclo TDD, no la rutina terminada.
* "Heredar cuando se pueda" (lista del capítulo 5) frente a "la contención suele ser preferible" (puntos clave del capítulo 6). Manda el capítulo 6, y ya es la composición de los stacks.
* Pseudocódigo como método principal, convertido en comentarios, frente al TDD vertical y a los comentarios que no parafrasean el código. Gana el arnés. El pseudocódigo es el pensamiento previo al primer rojo. El comentario se queda solo si dice el porqué.
* Prototipo experimental desechable frente a `F-1` sin mocks. El spike no es la candidata y no se mergea. El esqueleto sigue siendo producto.
* Código de error para un caso ordinario frente a definir el error fuera de existencia. Gana Ousterhout en el caso ordinario. El dato que cruza la barricada sigue validándose.
* Patrón como herramienta de diseño desde el primer intento frente a los dos sombreros. El patrón entra con el código ya en verde, cuando un smell lo pide.
* Manejador global de errores y aserciones que abortan en producción. No se adoptan como pieza obligatoria. El stack manda. La evidencia del AC es el test.
* Recorrer cada rutina en el depurador antes de integrar (capítulo 9). Excluido a propósito, igual que en el capítulo 4 (skill `code-complete-prerrequisitos`). Manda el test de la costura.
* Probar cada rutina suelta con su propio andamiaje (capítulo 9) frente al test en la costura pública del AC. Gana el arnés: no hay un test por método privado.
* Diseñar clases "para que otro sistema las reuse" (lista de metas del capítulo 5, razones del capítulo 6) frente a YAGNI. El reuso sale de piezas ya factorizadas. No se construye por si acaso.