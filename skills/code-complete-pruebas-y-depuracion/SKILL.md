---
name: code-complete-pruebas-y-depuracion
description: "Usar en harness-flow al escribir la lista de tests y cada test, y cuando un test no pasa o la feature es un bug: casos de prueba del desarrollador y depuracion por hipotesis. Code Complete, capitulos 20, 22 y 23."
---

# Pruebas del desarrollador y depuración (Code Complete, capítulos 20, 22 y 23)

Esta skill decide qué casos de prueba escribe el implementer y cómo busca la causa cuando un test no pasa. Se usa en el rol implementer de harness-flow: al sellar la lista de tests, en cada test del ciclo Red, Green, Refactor, y cuando la feature es un bug. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el rol implementer, cuando estás por hacer una de estas cosas:

- Escribir y sellar la lista de tests de la feature, antes del código.
- Escribir un test del ciclo Red, Green, Refactor.
- Elegir los datos de un test o su valor esperado.
- Buscar la causa de un test que no pasa.
- Arreglar un bug: antes del arreglo va el test que lo reproduce.
- Llegar a dos intentos sin verde.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Costuras, `F-n`, ciclo TDD y paradas de pair | [`vertical-slice.md`](../../references/vertical-slice.md). El test-first del capítulo 22 refuerza ese ciclo. No lo cambia. El esqueleto sigue sin mocks. La cobertura de cada rama privada no sustituye al test de la costura. |
| Pair, revisión del diff e inspección (capítulo 21) | Skill `code-complete-revision`. |
| Paso Refactor y AC de rendimiento (capítulos 24 a 26) | Skill `code-complete-refactor-y-rendimiento`. |
| Aserciones, barricada y manejo de errores (capítulo 8) | Skill `code-complete-diseno-y-rutinas`. |
| Clase de software y prerrequisitos (capítulos 1 a 4) | Skill `code-complete-prerrequisitos`. |
| Integración y regresión al cierre (capítulos 27 a 30) | Skill `code-complete-integracion-y-cambio`. |
| Estructuras de datos y orden de magnitud | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md). |

## Reglas del paso

1. Escribe y sella la lista de tests antes del código: un test por AC, sobre la costura pública. (cap. 22)
2. Empieza cada ciclo por el rojo de la costura. Ese test es el primer ejecutable. (cap. 22)
3. Suma al mismo AC los casos sucios: dato vacío, repetido, en el borde y mal formado. No abras una feature por ellos. (cap. 22)
4. Toma el valor esperado del AC o de una cuenta a mano con números limpios. Nunca de la fórmula del código. (cap. 22)
5. Agrega casos por decisión y por flujo de datos dentro de la costura. No escribas un test por método privado ni persigas un porcentaje. (cap. 22)
6. No añadas un mock de la lógica. El adaptador en memoria del stack es la segunda implementación del puerto. (cap. 22)
7. Si la misma clase vuelve a fallar, plantea rediseñarla y registra la clase de fallo en la lección. No sumes otro parche. (cap. 22)
8. No des un AC por seguro solo con el test: el revisor aislado encuentra defectos que el test no ve. (cap. 20)
9. Deja que la clase de software diga qué característica manda. Trata la eficiencia solo si un AC la nombra. (cap. 20)
10. Reproduce el bug con un test rojo de la costura antes de arreglarlo. Si no se repite, diseña el experimento. (cap. 23)
11. Trabaja con una hipótesis y un cambio a la vez. Atiende antes los avisos del compilador en el nivel más estricto del stack. (cap. 23)
12. Si un dato no cabe en la hipótesis, cambia la hipótesis. No tires el dato. (cap. 23)
13. Arregla la causa, no el síntoma. No debilites la aserción para llegar al verde. (cap. 23)
14. A los dos intentos sin verde, vuelve al último verde, para y pregunta. No hagas un tercer parche al azar. (cap. 23)
15. Después del arreglo, busca el mismo defecto al lado. El depurador y el log reúnen datos: la evidencia del AC es el test. (cap. 23)

## Checklist

### La calidad de esta feature (cap. 20)

- [ ] ¿Sabes qué característica externa manda en esta feature, según la clase de software: corrección o robustez?
- [ ] ¿Sabes qué característica cede cuando empujas otra, y esa cesión coincide con lo que el spec pide?
- [ ] ¿Algún AC nombra la eficiencia? Si ninguno la nombra, ¿la dejaste fuera?
- [ ] ¿Cada AC pasa por dos técnicas distintas: el test de la costura y la lectura del revisor aislado?
- [ ] ¿La evidencia de cada AC deja al revisor leer el código y el test sin depender de tu explicación?
- [ ] ¿Pusiste el esfuerzo antes (AC claro, test primero) y no en depurar al final?
- [ ] ¿La señal de calidad que usas es la del arnés (`verify`, revisor, postmerge) y no un porcentaje de remoción ni un plan de calidad aparte?
- [ ] ¿Lo que queda fuera (prueba de sistema independiente, beta, aceptación del cliente) no aparece como hecho en tu evidencia?
- [ ] ¿La característica que manda está escrita en el spec, o la estás suponiendo?
- [ ] ¿Releíste tu diff entero antes de entregarlo, como lo leería otro?

### Lista de tests y casos (cap. 22)

- [ ] ¿Cada AC tiene su test en la lista sellada, y ese test entra por la costura pública?
- [ ] ¿Escribiste el test antes del código y lo viste fallar por la razón que esperabas?
- [ ] ¿El AC tiene, además del caso nominal, los casos sucios que su entrada admite: vacío, repetido, mal formado, de tipo o signo imposible?
- [ ] ¿Probaste cada borde simple: el mínimo, el máximo, uno antes y uno después?
- [ ] ¿Probaste el borde compuesto: la combinación de entradas que deja un valor calculado demasiado grande o demasiado chico, como un total que desborda?
- [ ] ¿Hay un caso con valores corrientes de mitad de rango, uno con la configuración mínima normal y uno con la máxima normal?
- [ ] ¿Cada decisión de la lógica (condición, bucle, rama de un `switch` o `match`) tiene un caso que la recorre, sin bajar a un test por método privado?
- [ ] ¿Hay un caso para cada camino que importa entre el punto donde un dato toma valor y el punto donde se usa? ¿Viste algún dato que se asigna dos veces sin usarse, o que se asigna y nunca se usa?
- [ ] ¿El valor esperado sale del AC o de una cuenta a mano que se comprueba de un vistazo?
- [ ] ¿Agregaste el caso del fallo que esta clase ya tuvo, o del que las lecciones del arnés registran?
- [ ] Si la feature lee datos escritos por una versión anterior, ¿hay un caso con ese dato viejo?
- [ ] ¿El test corre solo en `verify`, sin mock de la lógica y sin pasos a mano?

### Que cada caso diga algo distinto (cap. 22)

- [ ] ¿Cada caso de la lista dice algo que los demás no dicen? Dos casos de la misma clase de entrada son uno solo.
- [ ] ¿Contaste las decisiones de la lógica, con cada `&&` y cada `||` como una más, para saber el mínimo de casos?
- [ ] ¿Cada condición compuesta tiene un caso con cada término en verdadero y otro con cada término en falso?
- [ ] Si la cuenta de casos sale alta, ¿simplificaste la rutina en vez de sumar tests?
- [ ] ¿Hay un caso con dato de más: la colección enorme, el texto demasiado largo?
- [ ] ¿El dato de prueba es chico, de contenido conocido y armado para que un error salte a la vista?
- [ ] ¿Miraste la salida del test, y no solo el color? ¿Lo viste fallar alguna vez?
- [ ] ¿Leíste el test y su dato con el mismo cuidado que el código?
- [ ] Si usas datos generados al azar, ¿la semilla queda fija o impresa, y el caso que falló pasó a ser un test fijo de la costura?

### Encontrar la causa (cap. 23)

- [ ] ¿El fallo se repite igual cada vez, con un test rojo de la costura?
- [ ] Si es intermitente, ¿diseñaste el experimento que lo fija: reloj, orden de ejecución, concurrencia, datos compartidos entre tests?
- [ ] ¿Redujiste el caso al más chico que todavía falla?
- [ ] ¿Tu hipótesis explica todos los datos, también los casos vecinos que sí pasan?
- [ ] ¿Escribiste más de una hipótesis antes de probar la primera, y la lista de lo que falta por probar?
- [ ] ¿El experimento que descartó una hipótesis te dejó un dato nuevo, y lo usaste?
- [ ] ¿Acotaste la zona sospechosa por mitades, en el código o en los commits? Si no apareció ahí, ¿la ampliaste?
- [ ] ¿Miraste primero lo que cambió hace poco y las clases que ya fallaron antes?
- [ ] ¿El compilador, el linter y el analizador del stack están en su nivel más estricto y sin avisos?
- [ ] ¿Leíste el mensaje de error entero, sabiendo que la línea que señala y los errores en cascada pueden engañar?
- [ ] ¿Partiste de que el defecto está en tu código y no en la librería, el framework o el compilador?
- [ ] ¿Van dos intentos sin verde? Entonces, ¿volviste al último verde y preguntaste?

### Cuando la búsqueda se traba (cap. 23)

- [ ] ¿Puedes predecir, caso por caso, cuál falla y cuál pasa? Prueba un caso vecino que debería pasar.
- [ ] Si el fallo no se repite, ¿miraste las tres causas usuales: un valor sin inicializar, el orden o el tiempo, y un recurso usado después de cerrarlo o liberarlo?
- [ ] ¿Corriste el test con el detector de carreras y con el orden aleatorio de tests, si el stack los tiene?
- [ ] Si el rojo no cabe en ninguna hipótesis, ¿revisaste el test y su dato antes de seguir con el código?
- [ ] ¿Leíste lo que el código dice, y no lo que querías escribir? ¿Hay dos nombres casi iguales que puedas estar confundiendo?
- [ ] ¿Callaste un aviso con una directiva que lo silencia, en vez de entenderlo?
- [ ] Antes del segundo intento, ¿sabes qué técnica lenta pero segura te queda: leer entero el código roto, aislar la pieza, instrumentarla o reescribirla desde el último verde?
- [ ] Al parar, ¿la pregunta al usuario dice lo que ya descartaste y la vía segura que propones?
- [ ] ¿Puedes decir en qué otro sitio puede estar el mismo defecto? Si no puedes, todavía falta entenderlo.

### Arreglar y cerrar el bug (cap. 23)

- [ ] ¿Puedes explicar el mecanismo del defecto antes de tocar el código?
- [ ] ¿Entiendes el código de alrededor, y no solo la línea que falla?
- [ ] ¿Confirmaste el diagnóstico con un experimento antes de arreglar?
- [ ] ¿Tu punto de retorno es el último commit verde?
- [ ] ¿El arreglo cambia el mecanismo, o es un caso especial que tapa este dato?
- [ ] ¿Hiciste un solo cambio, con una razón que puedes decir en una frase?
- [ ] ¿El test que reproducía el bug pasa, los demás siguen verdes y ninguna aserción quedó más débil?
- [ ] ¿El test que expone el defecto queda en la suite?
- [ ] ¿Buscaste el mismo defecto en el código hermano?
- [ ] ¿La evidencia del AC es el test, y no una sesión de depurador ni un log?
- [ ] Si la clase de fallo puede repetirse, ¿quedó registrada como lección?

## Capítulo 20 — La calidad se decide en el proceso

Quien usa el sistema ve las características externas: corrección, usabilidad, eficiencia, confiabilidad, integridad, adaptabilidad, exactitud y robustez. Quien lo construye ve además las internas: facilidad de cambio, flexibilidad, portabilidad, reuso, lectura, capacidad de probarse y de entenderse. Las externas son las únicas que le importan a quien usa el producto. Las internas importan porque sin ellas no se sostiene la corrección ni la confiabilidad. Empujar una suele mover otra. Corrección y robustez se estorban: ya quedó dicho en el capítulo 8 (skill `code-complete-diseno-y-rutinas`). La clase de software del capítulo 3 (skill `code-complete-prerrequisitos`) elige cuál manda en esta feature. La eficiencia entra solo si un AC la nombra.

Ninguna técnica, sola, pasa de una moda de cerca del 75 % de defectos detectados. El promedio de las técnicas ronda el 40 %. La prueba unitaria tiene una moda del 30 % y la de integración del 35 %. La inspección formal de código tiene una moda del 60 % (Jones 1986, 1996; Shull y otros 2002). Una organización que solo prueba se queda cerca del 85 % de remoción. Las que combinan técnicas pasan del 95 % (Jones 2000). Myers (1978) dio el mismo programa, con 15 defectos conocidos, a programadores de unos once años de oficio: encontraron de 1 a 9, con media de 5. La prueba y la lectura encuentran defectos distintos. Hacen falta las dos.

El arnés ya las combina: el sí del usuario al spec, el test de la costura, el revisor aislado y el postmerge. No se añade un plan de aseguramiento al estilo IEEE ni un porcentaje de remoción como gate. La prueba de sistema independiente, la beta y la aceptación del cliente siguen fuera.

El principio general del capítulo: mejorar la calidad baja el costo de desarrollo. El retrabajo y la depuración se llevan cerca de la mitad de un ciclo ingenuo. En 50 proyectos y casi 3 millones de líneas, más aseguramiento se asoció con menos defectos y sin subir el costo total (Card 1987, NASA SEL). Los proyectos con menos defectos tuvieron los calendarios más cortos (Jones 2000). En el estudio de DeMarco y Lister (1985), 166 programadores escribieron el mismo encargo: quienes tardaron el tiempo mediano produjeron más defectos. Los más rápidos y los más lentos produjeron menos. Ir más despacio no compra calidad. Prevenir el defecto, en el requisito, en el diseño y en el test de antes, sí. El rol 0, el test-first y el review son esa reasignación. No es una fase nueva al final.

### El objetivo de calidad se escribe

Quien programa optimiza lo que le piden. Weinberg y Schulman (1974) dieron el mismo programa a cinco equipos, cada uno con un objetivo distinto: menos memoria, salida más clara, código más legible, menos sentencias, menos tiempo de desarrollo. Cuatro equipos quedaron primeros en su objetivo y el quinto quedó segundo. Ninguno quedó bien en todos.

Dos consecuencias para el arnés. El objetivo que el spec no escribe no se cumple: el implementer optimiza otra cosa. Y no se piden todos a la vez: el spec nombra el que manda.

No toda pareja de características se estorba. Algunas se ayudan, como la adaptabilidad y la robustez. Otras no se tocan. Mira la pareja que esta feature pone en juego antes de dar la cesión por hecha.

### Cada técnica ve defectos distintos

La lectura del código encuentra más defectos de interfaz. La prueba funcional encuentra más defectos de control (Basili, Selby y Hutchens 1986). En los estudios de inspección, solo cerca del 20 % de los errores lo encontró más de un lector (Kouchakdjian y otros 1989; Schneider y otros 1992). En el experimento de Myers, dos técnicas cualesquiera juntas casi duplicaron lo encontrado. También lo hicieron dos grupos distintos con la misma técnica. La prueba unitaria, la funcional y la de sistema, sumadas, suelen quedar bajo el 60 % (Jones). Por eso el revisor aislado no repite el test: mira lo que el test no ejercita, y primero las interfaces.

La lectura sale más barata por otra razón. Encuentra el síntoma y la causa en un solo paso. El test encuentra el síntoma, y la causa hay que buscarla después: ese segundo paso es la depuración del capítulo 23. En Microsoft, encontrar y arreglar un defecto costaba unas 3 horas por inspección y unas 12 por prueba (Moore 1992).

Releer el código propio tiene una moda del 40 % de detección, más que la prueba unitaria (misma tabla de Jones). El implementer relee su diff entero antes del review.

## Capítulo 22 — La prueba del que escribe

La prueba del desarrollador cubre la unidad, el componente y la integración que él mismo puede ejecutar. La de sistema, la beta, la de aceptación, la de estrés y la de usabilidad de un equipo aparte quedan fuera, igual que en el capítulo 1 (skill `code-complete-prerrequisitos`). Caja negra: no se ve el interior. Caja blanca: se ve. Quien escribió el código hace la segunda. Las dos tienen huecos. El capítulo se concentra en la blanca.

McConnell recomienda escribir los casos antes del código. No cuesta más: cambia el orden. El defecto se ve antes, el requisito flojo se atasca al intentar escribir el test, y los casos guardados sirven otra vez al final. Lo llama una de las prácticas más útiles de la década, y no un remedio total, porque la prueba del autor tiene límites. Eso coincide con el TDD vertical. El primer ejecutable sigue siendo el rojo de la costura.

Límites que el capítulo marca, y cómo se traducen:

* El autor prueba que funciona y se olvida de cómo se rompe. Una organización inmadura tiene unos cinco tests limpios por cada uno sucio. Una madura, al revés, y no lo consigue borrando los limpios sino multiplicando los sucios (Beizer, en Johnson 1994). En la costura, el AC nominal no basta si el dato puede venir vacío, repetido, en el borde o mal formado. Esos casos son del mismo AC, no una feature nueva.
* Quien prueba cree cubrir cerca del 95 %. En el mejor caso ronda el 80 %, en el peor el 30 %, y el promedio anda por el 50 % al 60 % (Beizer). Cubrir enunciados no alcanza. Cubrir ramas es mejor y tampoco es un gate. El revisor mira si los bordes que el AC nombra están en el test. No pide un porcentaje.
* La base estructurada (un caso por cada decisión, el mínimo que recorre los caminos) y el flujo de datos suman casos dentro de la costura. No autorizan un test por método privado ni un TDD horizontal.
* El valor esperado sale del AC o de una cuenta hecha a mano con números limpios. Un esperado calculado con la misma fórmula que el código, o con una cifra incómoda que el autor también puede sumar mal, es un defecto del test. El capítulo advierte que el dato de prueba tiene más densidad de errores que el código que prueba. Cazar eso no mejora el producto.
* Los defectos se agrupan. Cerca del 80 % está en el 20 % de las clases o rutinas (Endres, Gremillion, Boehm, Shull). Cerca del 50 % está en el 5 % de las clases (Jones 2000). En IMS, reparar 31 de 425 clases bajó los defectos reportados diez a uno y el mantenimiento cerca de un 45 %. Si la misma clase vuelve a fallar, se rediseña. No se le suma otro parche. La lección registra la clase de fallo.
* La regresión es automática: `verify` en el worktree y el postmerge en la rama destino. Un verde que no engancha ningún test no cuenta.

El andamiaje del capítulo, para probar una rutina aislada, no autoriza un mock de la lógica. `F-1` sigue sin mocks. El adaptador en memoria que el stack ya prescribe es la segunda implementación del puerto, no un sustituto del caso de uso.

### Pocos casos, y que cada uno diga algo distinto

Probar todas las entradas es imposible: tres campos de texto corto ya dan más combinaciones de las que se pueden ejecutar. El oficio está en elegir. Dos casos que destaparían los mismos errores son un solo caso. Las entradas se parten en clases, y de cada clase basta un representante. Un número feo no encuentra más errores que uno limpio de su misma clase. Esa partición sirve sobre todo cuando el caso se escribe desde fuera, desde el AC y no desde el código. Así se escribe el test de la costura.

La base estructurada da el mínimo. Se cuenta uno por el camino recto, uno más por cada decisión (`if`, bucle, rama de un `switch` o `match`) y uno más por cada `&&` o `||` dentro de una condición. Ese número es el piso, no la garantía. Los casos tienen que dejar cada término una vez en verdadero y una vez en falso. Si la cuenta sale alta, la rutina pide ser más simple, no más tests.

Recorrer todas las líneas no recorre todas las parejas de "aquí toma valor, allá se usa". Dos condiciones seguidas dan cuatro parejas, y dos casos bastan para pasar por todas las líneas con solo dos de ellas. Ahí suma casos el flujo de datos.

### El test también se prueba

Un test que pasa no dice si el código está bien o si el test es flojo: las dos cosas dan verde. En el experimento de Myers, la causa principal de los errores no encontrados fue que nadie miró la salida con cuidado. El error estaba a la vista. Se prueba esperando encontrar el fallo, y se mira la salida, no solo el color. Probar tampoco mejora el código: lo mide. Lo que lo mejora pasó antes, en el AC y en el diseño.

Si el rojo no cabe en ninguna hipótesis, el sospechoso siguiente es el test y su dato. El test se escribe con el cuidado del código. El dato de prueba va chico, de contenido conocido y armado para que un error salte a la vista.

A mano, cerca de la mitad de las pruebas se ejecuta mal (Beizer, en Johnson 1994). Por eso el test corre solo, el mismo cada vez, y los viejos se quedan cuando entran nuevos.

### Qué errores esperar

Los estudios no coinciden en las proporciones, y el propio capítulo desconfía de sumarlos. Lo que se repite sirve de guía:

* La mayoría de los errores toca una sola rutina y se arregla en pocas horas. Cerca del 20 % se lleva cerca del 80 % del costo de arreglar (Boehm 1987). Esa minoría se evita antes, en el spec y en el SDD.
* Entender mal el diseño aparece en todos los estudios: del 16 % al 19 % de los errores (Beizer 1990; Weiss 1975). Lee el spec y sus `D-n` antes de escribir.
* El error de tipeo es frecuente: del 18 % al 36 % de los errores de construcción según el estudio (Card 1987; Weiss 1975). Tres de los errores más caros que Weinberg (1983) registra fueron el cambio de un solo carácter en un programa que funcionaba. El cambio de un carácter también pasa por `verify`.
* Tres fuentes de error quedan fuera del código: poco conocimiento del dominio, requisitos que cambian o se contradicen, y fallas de coordinación (Curtis, Krasner e Iscoe 1988). Un test que no se deja escribir suele señalar una de las tres. Eso se pregunta.
* La experiencia de otra organización no transfiere. La lista que sirve es la propia: las lecciones del arnés.

### Herramientas que suman casos

* Datos generados. Un generador de datos al azar arma combinaciones que nadie pensaría. Rinde donde hay ida y vuelta: codificar y decodificar, guardar y leer. Conviene cargarlo hacia los tamaños que se usan de verdad, en vez de repartirlo parejo. Tiene que dejar lo necesario para repetir el fallo. En el arnés: semilla fija o impresa, y el caso que falló pasa a ser un test fijo de la costura.
* Monitor de cobertura. Sin él, una suite ejercita del 50 % al 60 % del código (Wiegers 2002). Muestra qué línea no corrió ningún test. Sirve para descubrir el caso que le falta a un AC. No se convierte en meta ni en gate.

## Capítulo 23 — Encontrar la causa

Depurar es diagnosticar. No mejora la calidad por sí mismo. La calidad se construye antes: requisito, diseño, código. Depurar es el último recurso. En algunos proyectos se lleva hasta la mitad del tiempo, y la diferencia entre quien depura bien y quien depura mal es de al menos diez a uno. Encontrar el defecto, y entenderlo, es cerca del 90 % del trabajo. El arreglo es el resto.

El defecto no se cuela solo. Lo puso quien escribió. Asumir que es de otro alarga la búsqueda. El método del capítulo:

1. Estabilizar. El fallo ocurre de la misma manera cada vez. En el arnés, el test de la costura que está rojo es esa estabilización. Si no se puede repetir, todavía no hay un defecto que arreglar: hay un experimento que diseñar.
2. Localizar la causa. Reunir el dato que lo produce. Formar una hipótesis que explique ese dato, no solo el primer síntoma. Diseñar un experimento que la confirme o la descarte: el mismo test, un caso vecino, o una lectura del código. Si el dato no cabe en la hipótesis, no se tira el dato. Se cambia la hipótesis.
3. Arreglar la causa, no el síntoma. Un parche que hace pasar este caso y deja el mecanismo intacto no es el arreglo.
4. Probar el arreglo. El test que estaba rojo pasa, y los que ya pasaban siguen pasando. No se debilita la aserción para conseguir el verde.
5. Buscar el mismo defecto al lado. El error que se agrupó en un sitio suele tener un hermano.

Reglas que evitan empeorar el código: una hipótesis a la vez, un cambio a la vez, el aviso del compilador en el nivel más estricto del stack se atiende antes de cazar lo sutil. Adivinar y recompilar deja el programa peor que al empezar.

El depurador, el chequeo de memoria y el log son herramientas para reunir el dato del paso 2. No son la evidencia del AC. El capítulo 4 (skill `code-complete-prerrequisitos`) ya excluyó el paso obligatorio por el depurador antes de integrar. Esa exclusión se mantiene. Usar la herramienta durante la búsqueda no la convierte en gate.

La parada de pair a los dos intentos sin verde es el freno contra la hipótesis única y el callejón. Esos dos intentos son dos experimentos. Al segundo fallo se vuelve al último verde y se replantea, que es el "repetir el método" del capítulo cuando la hipótesis quedó descartada. No es un tercer parche al azar.

### Qué dice un defecto

Un defecto dice que no entiendes del todo lo que el programa hace. Antes de cerrarlo, pregunta cómo entró, cómo se habría visto antes, cómo se habría evitado y si hay otros iguales. Esas respuestas son la lección.

El arreglo es la parte fácil, y por eso falla. Más de la mitad de las correcciones sale mal al primer intento (Yourdon 1986). En el estudio de Gould (1975), quienes peor depuraban metieron más del doble de defectos nuevos al arreglar que quienes mejor lo hacían. Por eso el paso 4 no se salta.

### Estabilizar y entender

Un fallo que no se repite suele ser una de tres cosas: un valor sin inicializar, un problema de orden o de tiempo, o un recurso que se usa después de liberarlo o cerrarlo. Empieza por ahí. El detector de carreras y el orden aleatorio de tests, donde el stack los tiene, hacen que ese fallo aparezca siempre.

Estabilizar incluye achicar. Se quita un factor por vez. Si el fallo sigue, el factor sobraba. Si desaparece, ya sabes algo más. El caso queda listo cuando cambiar cualquier parte cambia el fallo.

Entiendes el defecto cuando puedes predecir, caso por caso, cuál falla y cuál pasa. Se comprueba desde dos lados: con casos que deben fallar y con un caso vecino que debe pasar. Si el vecino también falla, la hipótesis está incompleta. Si el fallo puede venir de varias causas, se descartan las otras antes de arreglar una. Hay una segunda señal de que falta entender: no saber decir en qué otro sitio puede estar el mismo defecto.

### Lo que traba la búsqueda

* La lectura con expectativa. Al leer código propio se lee lo que se quiso escribir. Dos nombres casi iguales pasan por uno. Lee lo que está escrito y desconfía de los nombres que difieren en una letra. Elegir nombres bien separados es del capítulo 11 (skill `code-complete-datos-y-control`).
* La zona descartada. Quien depura bien recorta mentalmente lo que no importa. A veces recorta justo donde está el defecto. Si la zona sospechosa no lo tiene, se amplía.
* El test equivocado. Si ninguna hipótesis explica el rojo, revisa el test y su dato.
* El aviso callado. Una directiva que silencia un aviso del compilador o del linter no quita el defecto: lo esconde. Se entiende el aviso y se arregla.
* La vía rápida que se alarga. Adivinar puede dar el defecto en cinco minutos o comerse la tarde. El capítulo pide un tope para la vía rápida y, pasado el tope, una técnica lenta pero segura: leer entero el código roto, aislar la pieza y ejercitarla sola, instrumentarla o reescribirla. Si depurar ya costó más que escribir el tramo de nuevo, reescribirlo es la salida barata. En el arnés el tope son los dos intentos. Al parar, la pregunta al usuario lleva lo descartado y la vía segura que propones.
* El problema sin contar. Explicarle el problema a otro suele destaparlo antes de que el otro hable. Escribir la pregunta de la parada cumple ese papel.

Aislar la pieza en un caso chico es un experimento de búsqueda. No entra a la lista de tests ni reemplaza el rojo de la costura. Lo que quede en la suite entra por la costura.

## Matriz y conflictos cerrados

Filas de la matriz de la Parte V que tocan los capítulos 20, 22 y 23. La fila del revisor nombra también el refactor y el afinado: su criterio está en la skill `code-complete-refactor-y-rendimiento`.

| Fase | Criterio |
| --- | --- |
| Rol 0 y spec | La clase de software dice qué característica externa manda. El sí al spec es la revisión del diseño. No hay un plan de calidad aparte. |
| Implementer, test | Primero el caso de la costura, en rojo. Nominal, borde y dato malo del mismo AC. El valor esperado no sale de la fórmula del código. Sin mock de la lógica. |
| Implementer, depuración | El rojo estabiliza el fallo. Una hipótesis, un cambio, el test como experimento. A los dos intentos, volver al verde y replantear. Buscar el defecto hermano. |
| Revisor | Defectos que el test no ve: el borde que falta, el test que calcula el esperado con la misma lógica, el parche que no toca la causa, el refactor mezclado con la feature, el micro-afinado sin perfil. |
| Cierre | `verify` y postmerge son la regresión. La prueba de sistema independiente sigue fuera. |

Conflictos cerrados:

* Cubrir cada enunciado o cada rama de cada rutina frente al test de la costura. Gana la costura. Los bordes y el dato malo se prueban ahí. El porcentaje de cobertura no es gate.
* Andamiaje y dobles de prueba frente a `F-1` sin mocks. El adaptador en memoria del stack es el puerto. Un mock de la lógica no se añade.
* Paso obligatorio por el depurador frente a la evidencia del test. El depurador puede reunir datos. No demuestra el AC y no es requisito de cierre.
