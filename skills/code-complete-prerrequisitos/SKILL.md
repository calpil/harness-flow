---
name: code-complete-prerrequisitos
description: "Usar en harness-flow al redactar el PRD o el SDD (rol producto) y al escribir o enmendar un spec (rol leader): comprueba que el problema, los requisitos y la arquitectura estan listos antes de construir. Code Complete, capitulos 1 a 4."
---

# Prerrequisitos antes de construir (Code Complete, capítulos 1 a 4)

Esta skill decide si el terreno está listo antes de que alguien escriba código: el problema, los requisitos, la arquitectura y las prácticas de construcción. La usan el rol producto al redactar el PRD y el SDD, y el leader al escribir o enmendar un spec. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Rol producto (`producto.py`, o `/harness-flow:producto` en Claude Code):

- Antes de redactar o cambiar el PRD: la historia, los `O-n` / `NO-n` y el pseudo-código del acuerdo.
- Antes de redactar o cambiar el SDD: los componentes, los datos, las decisiones `D-n` y los riesgos.
- Al proponer las candidatas `F-n` y su `requiere:`.

Rol leader (`contexto.py brief`, o `/harness-flow:spec` en Claude Code):

- Antes de escribir el spec de una feature y antes de pedir el sí del usuario.
- Cuando el terreno no está listo: falta un `O-n`, falta una `D-n` o el requisito es flojo.
- Cuando un requisito nuevo aparece a mitad de feature. Hay que decidir entre otra candidata, una enmienda o dejarlo fuera.

Esta skill no cubre lo que sigue. Cada tema tiene dueño.

| Tema | Dueño |
| --- | --- |
| Diseño de la clase y de la rutina, barricada y pseudocódigo (capítulos 5 a 9) | skill `code-complete-diseno-y-rutinas` |
| Datos y control dentro de la rutina (capítulos 10 a 19) | skill `code-complete-datos-y-control` |
| Tests del desarrollador y depuración (capítulos 20, 22 y 23) | skill `code-complete-pruebas-y-depuracion` |
| Revisión del diff (capítulo 21) | skill `code-complete-revision` |
| Refactor y AC de rendimiento (capítulos 24 a 26) | skill `code-complete-refactor-y-rendimiento` |
| Tamaño del proyecto, integración y cambio de un spec aprobado (capítulos 27 a 30) | skill `code-complete-integracion-y-cambio` |
| Layout, comentarios y oficio (capítulos 31 a 35) | skill `code-complete-codigo-legible` |

Otras referencias del arnés siguen dueñas de su tema. Esta skill no las reescribe.

| Tema | Dueño | Qué aporta McConnell aquí |
| --- | --- | --- |
| Módulos, complejidad, design it twice | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) | El SDD debe dejar evidencia de alternativas. El formato `D-n` / `Descartada:` no cambia. |
| Design docs, no-objetivos, entrega de 1 a 3 días | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) | El presupuesto de prerrequisitos y el costo de cambiar un requisito tarde. |
| Datos, outbox, OCC, expand-contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) | Nada sobre outbox, OCC ni expand-contract. El almacén sigue siendo el subsistema que esconde el acceso. |
| Fronteras de servicio | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) | Programar *hacia* el lenguaje cuando el framework empuja a mezclar capas. |
| Costuras, `F-n`, TDD, pair | [`vertical-slice.md`](../../references/vertical-slice.md) | La acreción incremental. El esqueleto del arnés sigue sin mocks. |

## Reglas del paso

1. Juzga la clase de software por la feature, no por la empresa. Si la feature es de vida crítica, para y pregunta. (cap. 3)
2. En `--kind bug|task` no exijas PRD ni SDD. Mantén las reglas activas de spec, review, verify y lección. (cap. 1)
3. Escribe el problema en lenguaje del usuario, con nombre, momento, antes y después, sin nombrar la solución. (cap. 3)
4. No inventes requisitos. Responde la lista de sanidad en el borrador o pregunta, una pregunta a la vez. (cap. 3)
5. Deja cada `O-n` comprobable y cada AC comprobable en su costura. Un ítem que no se puede probar no entra como AC. (cap. 3)
6. Mantén el diseño fuera del requisito: sin código final en el PRD, sin clases, tablas ni frameworks en el PRD ni en el spec. (cap. 3)
7. Escribe el SDD como marco, no como rutinas: el 20 % de las clases o puertos que cubre el 80 % del comportamiento. (cap. 3)
8. Da a cada `D-n` su alternativa descartada y su motivo. (cap. 3)
9. Pregunta las cuatro decisiones caras (multi-tenant, permisos, offline, idioma o moneda) solo si aplican. Deja el resto en YAGNI. (cap. 3)
10. Declara en el SDD la estrategia de errores de todo el sistema: corrección o robustez por subsistema, la barricada en los puertos y el protocolo observable. (cap. 3)
11. Nombra en `## Riesgos` del SDD cada riesgo con detección y mitigación, y cada dependencia de ola temprana. (caps. 3 y 4)
12. Planea por acreción real: `F-1` conecta UI o API, lógica, datos y tests sin mocks, y `requiere:` va solo cuando una historia no existe sin la otra. (cap. 2)
13. Escribe el spec con 2 o 3 AC, la costura de cada uno y un plan vertical de hasta 5 pasos. Cita los `O-n` y las `D-n`. (cap. 1)
14. Si el requisito es flojo, para y corrige el PRD. Si aparece un deseo nuevo, costéalo: otra candidata, una enmienda con el sí del usuario, o fuera. (cap. 3)
15. No reabras el lenguaje ni las prácticas ya elegidas en una feature. Si el default del framework y la regla del stack discrepan, gana el stack. (cap. 4)

## Checklist

### Terreno y clase de software (cap. 3)

- [ ] ¿Clasificaste esta feature (negocio, misión crítica, vida crítica) por lo que ella toca, y no por la empresa?
- [ ] Si la feature mueve dinero, folio o datos personales, o cruza varios repos, ¿el plan trae el formalismo de misión crítica: `D-n` con alternativa descartada, enmienda, revisor aislado y postmerge medido?
- [ ] Si la feature es de vida crítica, ¿paraste y preguntaste en vez de abrirla?
- [ ] Si es `--kind bug|task`, ¿dejaste de exigir PRD y SDD y mantuviste spec, review, verify y lección?
- [ ] ¿Están aprobados el PRD y el SDD que `require_docs_al_dia` exige? Si falta uno, el siguiente paso es el rol 0, no un spec.
- [ ] ¿Los requisitos están definidos y estables como para abrir la feature? Si no se pueden nombrar, el trabajo de requisitos es su propio paso.
- [ ] ¿El SDD cubre lo que esta feature toca, o falta una decisión cara antes del spec?
- [ ] ¿Queda algún riesgo propio de este proyecto sin nombrar, que la construcción va a pagar?
- [ ] ¿La preparación que pides baja un riesgo concreto? Preparar de más también sube el riesgo.
- [ ] ¿Te preguntaste si el problema pide software, o lo resuelve un cambio de proceso o algo que ya existe?
- [ ] ¿Lo caro de cambiar después (un contrato público, un esquema, una integración con otro repo) quedó decidido antes, y lo barato quedó para la feature?
- [ ] Si el código ya desmintió al PRD o al SDD, ¿corregiste el documento por su ritual, en vez de seguir construyendo contra él?

### Plan por acreción (caps. 1 y 2)

- [ ] ¿`F-1` es un esqueleto real que conecta UI o API, lógica, datos y tests, sin mocks y sin plan de tirarlo?
- [ ] ¿Cada candidata `F-n` es una rebanada que el usuario puede observar, y no una capa técnica suelta?
- [ ] ¿Cada `requiere:` existe porque una historia no existe sin la otra? ¿El grafo de `requiere` no tiene ciclos?
- [ ] ¿Separaste las paredes de carga (una `D-n`, el esquema, un contrato público) de los tabiques (un AC periférico), y decidiste primero las paredes?
- [ ] ¿Buscaste una librería o una capacidad del stack antes de planear algo hecho a medida?
- [ ] ¿El plan deja la calidad dentro de la construcción (test en la costura, revisor aislado), sin un gate nuevo al final?
- [ ] ¿El volumen de cada documento corresponde a su tamaño? El sistema entero se reparte en PRD, SDD y specs. Un spec sigue en 2 o 3 AC.
- [ ] ¿El orden de las candidatas deja cada una fácil de construir y de probar sobre la anterior?

### Problema y requisitos en el PRD (cap. 3)

- [ ] ¿La historia suena a problema, en lenguaje de quien lo usa, con nombre, momento, antes y después, y sin nombrar la solución?
- [ ] ¿Cada entrada y cada salida que el usuario ve tiene origen, destino, formato y rango de valores?
- [ ] Si la feature cruza otro sistema, ¿el PRD nombra la interfaz, el protocolo y lo que pasa cuando el otro lado falla?
- [ ] ¿Cada tarea del usuario está escrita, con los datos que lee y los datos que deja?
- [ ] Cuando un `O-n` promete tiempo de respuesta, volumen, seguridad o confiabilidad, ¿trae un número o una condición que se puede medir?
- [ ] ¿El PRD dice qué pasa si el sistema falla: qué dato no se puede perder, cómo se detecta el error y cómo se recupera?
- [ ] ¿Éxito y fracaso están definidos? ¿Cada `O-n` se puede comprobar?
- [ ] ¿Los `NO-n` frenan el alcance que alguien va a pedir a mitad de camino?
- [ ] ¿Ningún objetivo contradice a otro? Donde dos atributos compiten (corrección contra robustez, por ejemplo), ¿el PRD dice cuál gana?
- [ ] ¿El pseudo-código del acuerdo describe comportamiento observable, sin clases, tablas, frameworks ni código final?
- [ ] ¿Cada ítem se traza al problema? ¿Sacaste lo que nadie puede construir y lo que solo está para complacer a alguien?
- [ ] ¿Los huecos conocidos quedaron como preguntas al usuario, sin rellenarlos con una suposición? Si el producto cumple todo lo escrito, ¿el usuario lo acepta?

### Arquitectura en el SDD (cap. 3)

- [ ] ¿El diagrama Mermaid muestra los bloques? ¿Cada bloque tiene una responsabilidad, sus interfaces y los bloques con los que puede hablar?
- [ ] ¿Cada `O-n` del PRD cae en algún bloque, sin bloques de más y sin una parte sobrediseñada junto a otra ausente?
- [ ] ¿Cada `D-n` trae su alternativa descartada y su motivo? "Siempre se hizo así" no es un motivo.
- [ ] ¿El SDD describe solo el 20 % de las clases o puertos que cubre el 80 % del comportamiento, y deja las rutinas a la construcción?
- [ ] ¿Dice qué datos y tablas hay, quién los accede y por qué hay un solo almacén o uno por servicio?
- [ ] ¿Nombra las reglas de negocio que condicionan el diseño? ¿La UI se puede sustituir sin moverlas, por el puerto de entrada del stack?
- [ ] ¿Declara una sola estrategia de errores: corrección o robustez por subsistema, la barricada en los puertos y el protocolo de error que ve el cliente?
- [ ] Si el problema los nombra, ¿responde seguridad, presupuesto de espacio y tiempo, recursos escasos, escalabilidad, interoperabilidad y tolerancia a fallos? ¿Calla lo que el problema no pide?
- [ ] ¿Preguntaste las cuatro decisiones caras y diseñaste solo las que aplican?
- [ ] ¿Está probada la factibilidad de lo dudoso? ¿Está decidido qué se compra, qué se construye y cómo lo reutilizado cumple el resto del SDD?
- [ ] ¿`## Riesgos` nombra cada riesgo con detección y mitigación? ¿Los cambios probables caben sin sobrediseño?
- [ ] ¿El marco no depende del lenguaje, se lee como una sola idea y quien va a implementar lo entiende?

### Supuestos, metas y cambio en el SDD (cap. 3)

- [ ] ¿El SDD dice qué atributo manda (facilidad de cambio, rendimiento, corrección) cuando compiten?
- [ ] ¿Cada supuesto que sostiene el diseño (no crece, una sola organización, una sola moneda) está escrito en una frase?
- [ ] Si un `O-n` fija una meta de rendimiento, ¿el SDD dice por qué se alcanza y qué zona está en riesgo de no cumplirla?
- [ ] ¿La estrategia de errores dice si el sistema se recupera o solo detecta y avisa, dónde se atrapa y se registra el error, y qué bloque valida la entrada?
- [ ] ¿Los bloques principales traen sus transiciones de estado y cómo persisten? ¿Está dicho qué otros programas tocan los mismos datos?
- [ ] ¿El cambio más probable es el más fácil de hacer, y cae en pocas piezas?
- [ ] Si se construye a medida algo que se podía comprar, ¿el SDD dice en qué lo va a superar?
- [ ] ¿El modelo de amenazas se hizo al diseñar, con las fronteras de confianza en el diagrama?

### Spec antes del sí (caps. 1 y 3)

- [ ] ¿El spec tiene 2 o 3 AC? Si necesita más, ¿propusiste partir la historia en otra candidata?
- [ ] ¿Cada AC dice qué ve o qué recibe el usuario, y declara su costura pública?
- [ ] ¿Un tercero puede comprobar cada AC sin preguntarte nada?
- [ ] ¿El Contexto cita los `O-n` que la feature cumple y las `D-n` que aplica?
- [ ] ¿Los `NO-n` que la feature roza están en "Fuera de alcance"?
- [ ] ¿El plan vertical tiene hasta 5 pasos y atraviesa las capas?
- [ ] ¿Cada AC sale del PRD? Un requisito que nació al escribir el spec vuelve al rol producto.
- [ ] ¿Queda una decisión de diseño que el SDD no cubre? Resuélvela antes del sí. En el implementer es una parada de pair.
- [ ] Si apareció un "ya que estamos", ¿nombraste el costo y decidiste si es otra candidata?
- [ ] Si el spec ya tiene evidencia, review o verify encima, ¿el cambio va por `gate.py enmienda` y no por editar el AC?
- [ ] ¿El usuario dio el sí sobre este texto? Ese sí es la revisión del plan antes de construir.

### Cambio de requisitos durante la construcción (cap. 3)

- [ ] ¿Trataste el cambio como algo normal (el usuario entiende su necesidad al ver el producto) y no como una falta de alguien?
- [ ] ¿Pesaste el deseo nuevo contra el problema y los `O-n`, además de costearlo?
- [ ] ¿Dijiste qué se rehace y qué review o verify se invalida, antes de pedir el sí?
- [ ] ¿Los cambios probables que ya se conocen están escritos, para que el SDD los aísle?
- [ ] ¿Lo que todavía no se sabe quedó escrito como hueco, y no rellenado con una suposición?
- [ ] Si los requisitos no dejan de moverse, ¿consideraste no abrir la feature hasta estabilizar el problema?

### Prácticas de construcción (cap. 4)

- [ ] ¿El SDD y el spec respetan el lenguaje y el framework que `stack.py` detecta, sin proponer otro?
- [ ] ¿`stack.py normalizar` instaló las convenciones antes de la primera feature de negocio? ¿La feature 0 no bloquea `approve-spec`?
- [ ] ¿El SDD se queda en la arquitectura y deja el diseño de la rutina a la construcción?
- [ ] ¿Las prácticas que la arquitectura impone (errores, seguridad, interfaces, reuso) están en el SDD o en las skills del stack?
- [ ] ¿Algún AC pide rendimiento con un número? Si ninguno lo pide, nadie afina.
- [ ] ¿Cada dependencia nueva (una librería, un SDK de modelo, un runtime inestable) está nombrada en el SDD como ola temprana, con tiempo de descubrimiento?
- [ ] ¿Context7 o `stack.py auditar` confirmaron la API vigente de cada dependencia que el SDD nombra?
- [ ] Donde el default del framework mezcla capas, ¿el SDD y el spec siguen la regla del stack?
- [ ] ¿Cada AC con comando se puede medir con `verify` en el worktree de la feature?
- [ ] ¿La evidencia de cada AC es un test en la costura, y no una sesión de depurador?
- [ ] ¿El spec deja sin reabrir las prácticas ya elegidas (TDD vertical, pair por defecto, revisor aislado)? Solo la clase de software del capítulo 3 puede subirlas.
- [ ] Si el SDD o el spec se apoya en una característica experimental o no estándar del lenguaje o del framework, ¿la skill del stack la permite?

## Capítulo 1 — La construcción es el centro

Construcción es diseño detallado, codificación, depuración, integración y pruebas del propio desarrollador (unitarias y de integración). Fuera de ese círculo quedan la definición del problema, los requisitos, la arquitectura, la prueba de sistema independiente y el mantenimiento correctivo.

McConnell mide la construcción en el 30 % al 80 % del tiempo del proyecto, según el tamaño. Es la única actividad que ningún proyecto logra saltarse. El código suele ser la única descripción que no se desactualiza. Llamarla "coding" es engañoso: no es traducir un diseño ya cerrado.

| Actividad | Fase del arnés |
| --- | --- |
| Problema y requisitos | Rol 0, PRD |
| Arquitectura | Rol 0, SDD |
| Plan de construcción | Candidatas `F-n` y `## Plan vertical` del spec |
| Terreno listo antes de codificar | `gate.py check-spec` |
| Cómo se prueba | Costura pública de cada AC |
| Diseño detallado de rutinas | Capítulo 9 (skill `code-complete-diseno-y-rutinas`), como guía. El implementer piensa la rutina antes del primer test de la costura. El ciclo sigue en Red-Green. |
| Codificación y prueba unitaria | Implementer, TDD vertical |
| Depuración | Capítulo 23 (skill `code-complete-pruebas-y-depuracion`), como guía. Estabilizar, una hipótesis, un experimento, la causa, el arreglo, el mismo defecto al lado. La parada a los dos intentos sin verde sigue. El depurador no es evidencia. |
| Revisión de diseño bajo y de código | Sí del usuario al spec, y después el revisor aislado sobre el diff |
| Integración | `close`, `--integrated`, `postmerge_medido.py` |
| Prueba de sistema independiente | Fuera del arnés |
| Mantenimiento | `--kind bug\|task`, enmienda, `leccion.py` |

`--kind bug|task` no exige PRD ni SDD. La construcción igual ocurre, y las reglas activas de spec, review, verify y lección siguen valiendo.

La calidad se decide durante la construcción. No se agrega otro gate después del revisor para "poner calidad al final".

## Capítulo 2 — Metáforas

Las metáforas son heurísticas. Iluminan el proceso. No son un algoritmo que una línea de código pueda violar. Se combinan. Ninguna metodología ocupa el 100 % de la caja de herramientas: Ousterhout, Orosz, DDIA, GoF, Newman y esta guía se eligen según el problema.

### Escribir

La metáfora de la carta (sentarse y redactar de principio a fin, originalidad, documento terminado al enviarlo) describe mal un sistema. Pigoski (1997) sitúa hasta el 90 % del esfuerzo después del primer release, con dos tercios como cifra típica. Reusar diseño, código y tests pesa más que la originalidad.

Brooks aconsejó planear el descarte del primer sistema, porque de todos modos se descarta. McConnell lo trata como mal consejo al extenderlo a un sistema grande. Zerouni responde que quien planea tirar uno tira dos. Brooks, años después, señaló el desarrollo incremental como el cambio que más mejoró su práctica.

En el arnés, `F-1` es un walking skeleton real. No es un prototipo para descartar.

### Cultivar

Hacer un poco cada vez es una buena técnica con una mala metáfora. Cultivar sugiere que el sistema sale si se planta y se espera. Las decisiones `D-n` se eligen. No "crecen".

### Acreción

La ostra agrega capas sobre un grano. El sistema crece por fuera, de a poco: incremental, iterativo, adaptativo. Primero un esqueleto que corre. Después se reemplaza cada función fingida por la real.

McConnell acepta clases dummy como grano de arena. El arnés no: `F-1` conecta UI o API, lógica, datos y tests sin mocks. Un dummy que nadie reemplaza deja la costura sin medir. La acreción que sí se adopta es una rebanada real por candidata, con `requiere:` solo cuando una historia no existe sin la otra.

### Construir

La metáfora que McConnell recomienda. El tamaño cambia el tipo de preparación, no solo la cantidad.

| Obra | Software | En el arnés |
| --- | --- | --- |
| Caseta (un error cuesta una tarde) | Un diseño malo en unas mil líneas se rehace | `--kind bug\|task`. PRD y SDD no se exigen. |
| Casa (mover un muro de carga es caro) | Problema, arquitectura y plano antes de construir. El acabado se decide después. | PRD con historia y `O-n` / `NO-n`. SDD con las decisiones caras. Cada `F-n` es una habitación, no otro rascacielos. |
| Rascacielos o reactor | Jones (1998): un sistema de un millón de líneas promedia 69 clases de documentos; el spec de requisitos ronda 4.000 a 5.000 páginas y el diseño lo duplica o triplica. | Ese volumen es del sistema entero, repartido en PRD maestro, SDD y specs. Un spec de feature sigue en 2 o 3 AC. |

Comprar lo ya construido (librerías, lenguaje de alto nivel) antes de fabricarlo. Lo hecho a medida se reserva para lo que el producto necesita distinto. Una pared de carga (decisión `D-n`, esquema, contrato público) cuesta más de mover que un tabique (un AC periférico).

Planear bien no es planearlo todo. Fijar la estructura deja libre el detalle y permite cambiarlo después sin costo. Cuanta más experiencia hay con ese tipo de software, más detalle se da por sabido. El orden también es parte del plano: construir en mal orden deja el código difícil de escribir, de probar y de depurar. En el arnés el orden lo dan las paredes de carga primero y `requiere:`.

La caja de herramientas cierra el capítulo: el artesano elige la herramienta. Un solo método para todo el mundo hace perder las demás.

## Capítulo 3 — Medir dos veces

El objetivo de la preparación es bajar el riesgo. Preparar de más también lo sube. Los riesgos más comunes son los requisitos flojos y el plan flojo: ahí se concentra la preparación.

La prueba no detecta el producto equivocado, ni el producto correcto construido de la manera equivocada. Eso se corrige antes de construir. Un `verify` en verde dice que el código cumple el AC. No dice que el AC sea el que hacía falta.

### Costo de llegar tarde al defecto

En proyectos grandes, un defecto de requisitos cuesta unas 3 veces más si se ve en arquitectura, de 5 a 10 veces si se ve al codificar, unas 10 en prueba de sistema y de 10 a 100 después del release, comparado con corregirlo en requisitos. En proyectos chicos el factor post-release baja a 5–10 (Boehm y Turner 2004). Un defecto de arquitectura de 1.000 durante la arquitectura cuesta unos 15.000 en prueba de sistema y de 25 a 100 veces más después del release. Un defecto de construcción cuesta unas 10 veces más en prueba de sistema y de 10 a 25 después del release. El defecto de arriba, además, llega más lejos: todo lo que se construye sobre él lo hereda.

El retrabajo y la depuración se llevan cerca de la mitad del ciclo en un proyecto típico. Corregir más cerca de la inserción ha recortado costo y calendario por factores de dos o más en mediciones que McConnell recoge.

Eso justifica el ritual de rol 0 y el sello de `approve-spec` contra la versión del PRD y del SDD. También justifica la enmienda: un AC que cambia con trabajo encima invalida review y verify, porque el defecto de especificación ya no se "arregla en el diff".

La iteración abarata el daño de saltarse prerrequisitos. No lo elimina. En las tablas ilustrativas del capítulo, un secuencial sin preparación termina más caro que uno iterativo sin preparación, y ambos salen más caros que cualquiera de los dos con preparación. Un walking skeleton no autoriza a saltarse el problema, los objetivos y las decisiones caras.

El retrabajo iterativo se paga en cuotas, y por eso parece menor. Sigue siendo retrabajo: el defecto aparece al final de cada iteración y obliga a rediseñar, recodificar y volver a probar. Antes de cada pieza se identifican los requisitos y los elementos de arquitectura que esa pieza toca.

### Qué clase de software es esta feature

La clase se juzga por la feature, no por la empresa. Un portal puede tener una feature de negocio y otra que mueve dinero o datos personales.

| Clase (McConnell) | Ejemplos del libro | Cómo se construye | En el arnés |
| --- | --- | --- | --- |
| Sistemas de negocio | Sitio, intranet, inventario, nómina, MIS | Iterativo. Requisitos informales. Diseño y codificación juntos en el detalle. Test-first. Control de cambio informal. | Default CALPIL. PRD en historia de usuario. Pair automático en stack normativo. `close` a la rama de integración. |
| Misión crítica | Empaquetado, herramientas, web services, cierto embebido | Requisitos semiformales. Arquitectura explícita. Control de cambio formal. Prueba aparte del autor. | Multi-repo, folio, pago, datos personales. `D-n` con alternativa descartada. Enmienda. Revisor aislado. Postmerge medido. |
| Vida crítica | Aviónica, dispositivo médico, sistema operativo | Secuencial. Requisitos e inspecciones formales. QA separada. | Fuera de alcance. Los gates no son un caso de seguridad ni una certificación. Si una feature es de este tipo, se para y se pregunta. |

Regla del 80/20 que el libro ofrece, y la variante inversa: especificar cerca del 80 % de los requisitos al inicio y controlar el resto, o especificar el 20 % crítico y construir el resto en incrementos. El arnés usa la segunda en el cuerpo y la primera en el control del cambio. El PRD fija el problema, la historia, `O-n` / `NO-n` y el acuerdo. Cada `F-n` precisa el incremento. Un requisito nuevo pasa por producto o por enmienda, con el sí del usuario.

Los estudios que cita (Boehm, Jones) sitúan el cambio de requisitos durante el desarrollo cerca del 25 %, y ese cambio explica del 70 % al 85 % del retrabajo. Por eso un "ya que estamos" a mitad de feature no entra al código: se nombra el costo y se decide si es otra candidata.

### Cuánto se fija antes y cuánto sobre la marcha

El capítulo da criterio para decidirlo. Conviene fijar más al inicio cuando los requisitos son estables, el diseño es conocido, el equipo conoce el dominio, el riesgo es bajo, importa predecir a largo plazo o cambiar después sale caro. Conviene ir por incrementos cuando pasa lo contrario. McConnell dice que lo segundo es lo más frecuente.

En el arnés eso no cambia el ciclo. Cambia cuánto entra al SDD antes de la primera `F-n`: lo caro de cambiar después (un contrato público, un esquema, una integración con otro repo) se decide antes. Lo barato se decide en la feature.

Hay dos formas de fallar. Preparar de menos expone la construcción a cambios que la desestabilizan. Preparar de más lleva a aferrarse a un requisito o a un plan que la construcción ya desmintió. Cuando el código desmiente al PRD o al SDD, se corrige el documento por su ritual. No se defiende el documento.

### Definición del problema

Una definición de problema dice el problema y no nombra la solución. En lenguaje del usuario. Una o dos páginas bastan como prueba de que existe. "Las facturas del día salen con dos días de atraso" es un problema. "Hay que paralelizar el job de emisión" ya es una solución.

El PRD cumple esto con la historia antes/después, con nombre y momento, y con los no-objetivos. El pseudo-código del acuerdo describe el comportamiento observable. Un bloque de código final en el PRD se rechaza por el gate, y también falla esta prueba: el requisito no debe fijar el diseño.

La mejor solución puede no ser software. Si el dato ya sale en un reporte y lo que falta es que alguien lo mire cada lunes, el arreglo es un aviso o un cambio de proceso, no una feature. El rol producto se lo pregunta antes de proponer candidatas. Escribir el problema en lenguaje del usuario, y no en términos técnicos, es lo que deja ver esa salida.

La excepción es el problema que es de la máquina: el build tarda 20 minutos, un test es inestable. Ese se escribe en términos técnicos. En el arnés suele entrar como `--kind task`.

Sin esa definición se construye el problema equivocado. El doble costo es no haber construido el correcto.

### Requisitos

Los requisitos explícitos los conduce quien usa el sistema. Sin ellos, quien programa los inventa durante la construcción. También cortan la discusión de alcance: el desacuerdo se resuelve leyendo el escrito.

El requisito estable es un mito. Quien usa el sistema no puede describir del todo lo que necesita antes de ver algo funcionando. Entiende su necesidad al usar el producto, igual que quien construye entiende el problema al construir. El cambio de requisitos es normal y no es falta de nadie. Un plan de seguir el requisito al pie de la letra es un plan de no responderle al usuario. Por eso el arnés no congela: abre un camino para el cambio.

Lista de sanidad, traducida al PRD y al spec. En un bug no hace falta recorrerla entera. En una feature de negocio, las que apliquen se responden en el borrador o se preguntan, una a la vez.

* Entradas, salidas y formatos que el usuario ve, con origen y destino. Exactitud y frecuencia, cuando importan.
* Interfaces externas y protocolos, si la feature cruza un sistema.
* Tareas del usuario y datos que cada tarea lee y escribe.
* Tiempo de respuesta, seguridad, confiabilidad y qué pasa si falla, cuando el `O-n` lo promete. Qué tiene que poder cambiar sin rehacer el sistema (una función, el entorno, la interfaz con otro sistema), si se sabe.
* Éxito y fracaso definidos. Cada `O-n` comprobable. Cada AC comprobable en su costura.
* Escritos en lenguaje del usuario. Sin contradicciones. Sin fijar clases, tablas ni frameworks: eso es SDD.
* Nivel de detalle parejo: ningún ítem mucho más fino ni mucho más vago que los demás.
* Cada ítem se traza al problema. Un ítem que no se puede probar no entra como AC.
* Los cambios probables, con su probabilidad, si ya se conocen. El SDD los usa para aislar.
* Lo que todavía no se sabe queda escrito como hueco. No se rellena.

Cambios durante la construcción, en este orden:

1. Si el requisito es flojo, se para y se corrige el PRD antes de seguir codificando.
2. Un deseo nuevo se costea: otra candidata, otra enmienda, o se deja fuera. La frase "horario y costo" del libro es, en el arnés, "esto no está en `O-n`; hace falta el sí y, si ya hay trabajo, una enmienda".
3. Se mira el motivo de negocio. Un deseo que suena bien como función puede dejar de sonar bien cuando se pesa lo que agrega frente al problema y a los `O-n`.
4. El control del cambio ya existe: `producto.py aprobar` para el cuerpo del PRD o del SDD, y `gate.py enmienda` para un spec con evidencia encima.
5. Los ciclos cortos (`F-n` de una rebanada) son la entrega evolutiva que el capítulo recomienda.
6. Si nada de eso estabiliza el problema, la opción honesta es no abrir la feature.

### Arquitectura

La arquitectura es el marco de alto nivel: restricciones de sistema, no el diseño de cada rutina. Buena arquitectura hace la construcción fácil. Mala arquitectura la vuelve casi imposible. El costo de cambiarla crece con cada línea escrita sobre el marco equivocado. También reparte el trabajo: con bloques y contratos claros, dos features avanzan a la vez sin pisarse.

El SDD del arnés responde estas preguntas cuando aplican. Las cuatro decisiones caras (multi-tenant, permisos, offline, idioma o moneda) se preguntan solo si aplican. El resto sigue en YAGNI.

* Organización y bloques, con responsabilidad e interfaces. Cada objetivo del PRD cae en algún bloque, sin bloques de más. Si dos bloques reclaman la misma función, cooperan: no se pisan. Cada bloque sabe lo menos posible de los demás.
* Alternativa considerada en cada `D-n`. McConnell pide esa evidencia en la arquitectura. El formato ya es el de Ousterhout y Orosz. La razón de una decisión le sirve al mantenimiento tanto como la decisión misma (Rombach 1990).
* El 20 % de las clases o puertos que cubren el 80 % del comportamiento. No todas las clases. De cada una: su responsabilidad, con quién habla, sus transiciones de estado y cómo persiste.
* Datos, tablas y la razón de un solo almacén o de uno por servicio. Un dato lo toca directamente un solo bloque: los demás pasan por él. Si otro programa lee o escribe los mismos datos, el SDD lo nombra. El detalle de outbox, OCC y expand-contract está en DDIA y Newman.
* Reglas de negocio que el sistema debe cumplir, y su efecto.
* UI sustituible sin mover las reglas. Encaja con el puerto de entrada del stack.
* Recursos escasos (conexiones, hilos, ancho de banda) cuando el volumen lo exige, con la estimación del caso normal y del caso extremo. CLRS cubre el orden de magnitud.
* Seguridad, presupuesto de espacio y tiempo, escalabilidad e interoperabilidad, si el problema los nombra. El modelo de amenazas se hace al diseñar, no al codificar: su dueño es [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md). Si un `O-n` fija una meta de rendimiento, el SDD dice por qué cree que se alcanza, qué zona está en riesgo de no cumplirla y si alguna exige un algoritmo o un tipo de dato concreto.
* Supuestos que sostienen el diseño, en una frase cada uno: no se espera crecimiento, hay una sola organización, hay una sola moneda. Callar el diseño de lo que no aplica no es callar el supuesto. Escrito, nadie lo descubre tarde.
* Internacionalización, si la cuarta decisión cara aplica.
* Una estrategia de errores coherente para todo el sistema. Queda integrada en `templates/sdd.md` (Componentes): declara si cada subsistema opera bajo corrección o robustez, la barricada en los puertos y el protocolo observable. La estrategia responde cinco cosas: si el sistema intenta recuperarse o solo detecta y avisa, si valida antes o reacciona después, dónde se atrapa y se registra el error, cuál es la única convención de mensajes, y qué bloque valida la entrada para que los de adentro la den por limpia.
* Tolerancia a fallos, solo si el problema la pide. Las opciones van de reintentar desde un punto sano a usar un camino alterno, operar degradado o reiniciar. Se elige una y se dice.
* Factibilidad técnica. Lo dudoso se investiga antes de construir a escala (una prueba de concepto, una lectura) y el SDD dice cómo. Comprar o construir: si se hace a medida algo que se podía comprar, el SDD dice en qué lo va a superar. Cómo el código reutilizado cumple el resto de la arquitectura.
* Cambios probables anticipados, sin sobrediseñar. El cambio más probable tiene que ser el más fácil de hacer, y su efecto cae en pocas piezas. Integridad conceptual: pocas piezas añadidas a último momento.
* Qué atributo manda. Un sistema hecho para cambiar fácil se diseña distinto de uno hecho para rendir al máximo, aunque los dos hagan lo mismo.
* Cuánta robustez se espera de quien implementa. Sin esa expectativa escrita, una clase sale blindada y la de al lado apenas alcanza. La robustez mínima de muchas piezas, además, se multiplica hacia abajo. En el arnés la expectativa ya está dicha: lo más simple que cumple el AC, y corrección donde hay dinero, folio o datos personales.
* Motivación de cada decisión mayor. Independencia del lenguaje en el marco. Quien va a implementar lo entiende.
* Riesgos nombrados, con detección y mitigación. La sección `## Riesgos` del SDD es ese lugar.
* Varias vistas. El SDD ya pide un diagrama Mermaid. Una vista que no cabe en el diagrama se dice en una frase.

Ni de menos ni de más. Una parte sobrediseñada y otra ausente es el fallo que el capítulo marca.

### Cuánto tiempo

Un proyecto bien llevado dedica un 10 % a un 20 % del esfuerzo y un 20 % a un 30 % del calendario a problema, requisitos, arquitectura y plan inicial. El diseño detallado no entra en esa cuenta: es construcción.

Ese presupuesto es el rol 0, una vez por producto, no una vez por feature. Si los requisitos no se pueden nombrar, el trabajo de requisitos es su propio paso y el calendario de construcción se estima después. Pedir el costo de la casa antes del plano es el ejemplo del capítulo. Si el tipo de software o el dominio es nuevo para el equipo, la arquitectura pide más tiempo: se diseña con incertidumbre.

Explicar por qué hace falta el terreno es parte del oficio. Si el usuario pide saltárselo, se le dice el costo con los números de este capítulo y decide él. No se escribe código para que parezca que hay avance.

`require_docs_al_dia` mantiene ese presupuesto encendido. Apagarlo es decisión del usuario.

## Capítulo 4 — Decisiones de construcción

Con el terreno evaluado, cada proyecto elige prácticas. Hay más prácticas buenas que las que caben en un solo esfuerzo. El arnés ya eligió las suyas. Una feature no reabre el menú salvo que el tipo de software del capítulo 3 lo suba de clase.

### Lenguaje

La familiaridad pesa: Cocomo II estima cerca de un 30 % más de productividad con tres años o más en el lenguaje, frente a alguien nuevo de experiencia equivalente. Un estudio IBM anterior (Walston y Felix, 1977) hablaba de más del triple. Los lenguajes de alto nivel se han acreditado con factores de 5 a 15 frente a ensamblador y C en productividad y calidad (Brooks, Jones, Boehm). La tabla de líneas equivalentes a C (C++ y Java en 2,5, Python y Perl en 6, Visual Basic en 4,5) es de 1998–2000. No se usa para elegir stack en 2026.

El stack lo detecta `stack.py`. No se cambia de lenguaje porque una tabla vieja prometa más líneas por enunciado. Sí se exige conocer las fortalezas del lenguaje del repo y no imitar el lenguaje anterior dentro del nuevo (el Fortran disfrazado de C++ del capítulo).

### Convenciones antes de construir

La integridad conceptual llega hasta el nombre, el comentario y el formato. Sin una disciplina común, la variación arbitraria gasta atención. Las convenciones son casi imposibles de poner después, cuando el código ya está escrito.

`stack.py normalizar` las instala antes de las features de negocio. Si `check-architecture.py` reporta violaciones, la feature 0 bloquea `approve-spec` y `worktree.py start` hasta normalizar. Eso es este capítulo vuelto gate.

### Ola tecnológica

En la parte madura de la ola hay lenguaje, compilador, depurador y documentación. El día se va en funcionalidad. En la parte temprana el día se va en entender la herramienta, rodear defectos de la librería y perseguir releases que rompen código.

Los stacks CALPIL (Go, Angular, .NET, Rust, Next.js, Spring, NestJS, el data product Python) se tratan como ola madura. Context7 y `stack.py auditar` mantienen la API vigente. Una librería nueva, un SDK de modelo o un runtime inestable es ola temprana: se presupuesta tiempo de descubrimiento y se programa *hacia* el lenguaje. La ola temprana no se prohíbe: de ahí salen productos nuevos. Ahí las prácticas de esta guía pesan más, no menos, porque la herramienta ayuda menos.

Programar *en* el lenguaje es pensar solo lo que el framework sugiere (lógica de negocio en el componente, en el controller o en el `.frm` del ejemplo Visual Basic). Programar *hacia* el lenguaje es decidir el pensamiento primero y expresarlo con lo que el lenguaje da, inventando la convención que le falta. El ejemplo del capítulo separa UI, reglas y datos aunque Visual Basic empujaba a meterlo todo en el formulario. En el arnés esa convención ya está en los manifiestos de stack. Si el default del framework y la regla del stack discrepan, gana el stack.

### Prácticas mayores, ya elegidas

| Pregunta del capítulo | Respuesta del arnés |
| --- | --- |
| ¿Cuánto diseño antes y cuánto en el teclado? | Arquitectura en el SDD. Diseño de la rutina durante la construcción. El procedimiento es el capítulo 9 (skill `code-complete-diseno-y-rutinas`). |
| ¿Convenciones de nombres, comentarios y layout? | Stack normativo y formateador. El capítulo 31 (skill `code-complete-codigo-legible`) no abre un debate de estilo en el review. |
| ¿Errores, seguridad, interfaces, reuso, rendimiento? | SDD y skills del stack. El rendimiento se afina solo si un AC lo pide (capítulos 25 y 26, skill `code-complete-refactor-y-rendimiento`). |
| ¿Dónde estás en la ola? | Stack maduro por defecto. Ola temprana se nombra en el SDD cuando la dependencia es nueva. |
| ¿Procedimiento de integración antes del master? | Worktree, `verify` en ese worktree, review, `close`, postmerge medido. |
| ¿Pareja o solo? | Pair por defecto en toda feature, con stack detectado o sin él. Implementer delegado solo si el usuario lo pide (`--delegado`) o la sesión no tiene usuario. |
| ¿Tests antes del código? | Sí. TDD vertical, un test en la costura pública. |
| ¿Tests unitarios aunque no sean primero? | Sí, en la costura. El valor esperado sale del AC. |
| ¿Pasar el depurador antes de integrar? | No es gate. La evidencia es el test. Exclusión consciente. |
| ¿Prueba de integración antes de integrar? | `verify` de los AC con comando, y postmerge en la rama destino. |
| ¿Revisión entre pares? | Revisor aislado, tope de dos rondas. Hallazgos menores no abren ronda. |
| ¿Control de versiones, lenguaje, framework, herramientas? | Git, worktree, stack detectado, test runner del stack. |

## Matriz y conflictos cerrados

### Matriz de la Parte I

| Fase | Criterio |
| --- | --- |
| PRD | Suena a problema, en lenguaje de quien lo usa, con antes y después. Los `O-n` se pueden comprobar. Los `NO-n` frenan el alcance. El pseudo-código no es código. Cada candidata es una rebanada observable. |
| SDD | Marco, no rutinas. Cada `D-n` tiene alternativa descartada. Cubre el 20 % estructural que sostiene el 80 % del comportamiento. Nombra riesgos. Presupuesto del rol 0: 10–20 % del esfuerzo, 20–30 % del calendario, diseño detallado aparte. |
| Plan y alta de `F-n` | Acreción real. `F-1` sin mocks. `requiere` sin ciclos. La clase de software de la feature decide cuánto formalismo añade. |
| Spec | 2 o 3 AC, costura, plan vertical de hasta 5 pasos. Cita `O-n` y `D-n`. El sí del usuario es la revisión del plan antes de construir. |
| Implementer | `check-spec` primero. Test-first. No inventa requisitos. Una decisión de diseño que el SDD no cubre es parada de pair. |
| Revisor y cierre | La integración es parte de la construcción. El postmerge mide choques que el worktree no ve. |
| Bug o task | Caseta: se puede rehacer. Los prerrequisitos de producto no se exigen. Las prácticas de construcción elegidas en el capítulo 4 siguen. |

### Conflictos cerrados en la Parte I

* Esqueleto con clases dummy (capítulo 2) frente a `F-1` sin mocks. Gana el arnés.
* Volumen de documentación de un sistema de un millón de líneas frente al tamaño del spec. El volumen es del sistema, repartido. El spec de una feature sigue corto.
* "Tira el primero" frente al walking skeleton real. No se adopta el descarte planificado.
* Tabla de lenguajes de 1998 frente al stack del repo. No elige lenguaje.
* Inspección formal de vida crítica frente a `gate.py`. El gate no certifica seguridad.
* Paso por depurador antes de integrar. Excluido a propósito. Manda el test de la costura.
* Reservar campos o estructura "para uso futuro" como plan de cambio (capítulo 3) frente a YAGNI. No se reserva nada. Se aísla el cambio probable y el resto espera a que alguien lo pida.
* Pecar de robusto como expectativa general de la arquitectura (capítulo 3) frente a lo más simple que cumple el AC. Gana el arnés. La corrección estricta se reserva a dinero, folio y datos personales.
