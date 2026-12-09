---
name: code-complete-codigo-legible
description: "Usar en harness-flow al implementar y al revisar cuando dudas de un comentario, del formato o de un nombre que no se explica solo: layout, codigo autodocumentado, comentarios y habitos del oficio. Code Complete, capitulos 31 a 35."
---

# Código legible: layout, comentarios y oficio (Code Complete, capítulos 31 a 35)

Esta skill decide qué se comenta, qué se deja al formateador y qué hábitos sostienen el oficio. La usan el implementer de harness-flow al escribir y el revisor al leer el diff. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer y revisor.

Disparadores del implementer:

- Vas a escribir un comentario y dudas si dice algo que el código no dice.
- Un nombre o un bloque no se explican solos y dudas entre comentar y reescribir.
- Tienes ganas de reindentar, de alinear a mano o de saltarte el formateador en un bloque.
- Vas a cerrar la feature y quedan `TODO`, `FIXME` o pseudocódigo en comentarios.
- Llevas dos rojos y quieres empujar un tercer parche.

Disparadores del revisor:

- Un comentario contradice el código o parafrasea la línea de abajo.
- Queda un marcador de trabajo a medias.
- Un bloque tiene una sangría que no es la del formateador porque alguien la forzó.
- Estás por comentar un estilo que la herramienta ya cumple. No lo comentes.

Tres decisiones del arnés mandan sobre el libro en esta skill:

- El formateador del stack es el único dueño de la sangría, las llaves y el orden que una herramienta puede imponer.
- El layout no se debate en el review.
- El comentario dice el porqué, no el cómo.

Lo que esta skill no cubre, y quién es el dueño:

- El nombre de una variable, el tipo, la condición y el bucle (capítulos 10 a 19): skill `code-complete-datos-y-control`.
- El nombre y el corte de la clase y de la rutina, y el pseudocódigo de antes del primer rojo (capítulos 5 a 9): skill `code-complete-diseno-y-rutinas`.
- La depuración como método y la parada ante una hipótesis falsa (capítulo 23): skill `code-complete-pruebas-y-depuracion`.
- La lectura del diff como revisor (capítulo 21): skill `code-complete-revision`.
- La clase de software y la elección del proceso (capítulos 3 y 4): skill `code-complete-prerrequisitos`.

Otras referencias del arnés siguen dueñas de su tema. Esta skill no las reescribe.

| Tema | Dueño | Qué aporta McConnell aquí |
| --- | --- | --- |
| Módulos, complejidad, design it twice | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) | Manejar la complejidad es el tema que junta los demás. El módulo profundo sigue mandando. |
| Fronteras de servicio | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) | Programar *hacia* el lenguaje cuando el framework empuja a mezclar capas. |
| Costuras, `F-n`, TDD, pair | [`vertical-slice.md`](../../references/vertical-slice.md) | El pseudocódigo no reemplaza el test de la costura, y no se queda como comentario. |

## Reglas del paso

1. Corre el formateador del stack al escribir. No reindentes ni alinees a mano. (cap. 31)
2. No discutas llaves, ancho de línea ni sangría en el review. Si una mano y el formateador discrepan, gana el formateador. (cap. 31)
3. Separa cada párrafo de código con una línea en blanco. Ese es el layout que sí te toca. (cap. 31)
4. Antes de comentar, mejora el código: el nombre, el corte, la tabla, el retorno temprano. (cap. 32)
5. Comenta solo la intención, el contrato y el invariante: lo que el código no puede decir. (cap. 32)
6. No parafrasees la sintaxis ni dejes el pseudocódigo como comentario. Conserva la frase que dice el porqué. (cap. 32)
7. Borra todo `TODO` y todo `FIXME` antes del cierre. Si queda trabajo, el AC no está cumplido. (cap. 32)
8. Si el comentario y el código discrepan, manda el código: corrige o borra el comentario. (cap. 32)
9. No pongas autor, correo ni historial en el archivo. El autor está en git. (cap. 32)
10. Deja el qué en el PRD, el SDD y el spec, el cómo en el código y la evidencia en `docs/impl-<id>.md`. (cap. 32)
11. Lee el código que ya está y la API vigente antes de escribir desde el recuerdo. (cap. 33)
12. Di qué AC no quedó. No debilites un test para verlo verde. (cap. 33)
13. Para a los dos rojos. Empujar el tercer parche no es carácter. (cap. 33)
14. Trata un "esto está tramposo" y una métrica disparada como señal: duda de la calidad y deja la lección registrada. (cap. 34)
15. Lee el spec, el stack y la referencia del tema que la feature toca. Consulta la API de ahora en Context7 o en el doc del stack. (cap. 35)

## Checklist

El implementer la usa antes de entregar la rutina. El revisor la usa sobre el diff. Ninguna pregunta trata de llaves ni de sangría: eso es del formateador.

### Layout (cap. 31)

- [ ] ¿Corriste el formateador del stack sobre cada archivo que tocaste?
- [ ] ¿El diff quedó libre de cambios de formato hechos a mano, mezclados con el cambio de conducta?
- [ ] ¿Algún bloque quedó forzado contra el formateador, con una directiva de exclusión o una alineación manual?
- [ ] ¿La forma que quedó dice la verdad sobre la estructura: lo que se ve dentro de un bloque está dentro de ese bloque?
- [ ] ¿Una línea en blanco separa cada párrafo de código, y ninguna parte por la mitad un grupo que hace una sola cosa?
- [ ] ¿Hay dos enunciados o dos declaraciones apretados en una misma línea?
- [ ] ¿Algún enunciado esconde un efecto secundario dentro de una expresión, como asignar dentro de una condición?
- [ ] Si una expresión larga se lee mal aun después del formateador, ¿le diste nombre a sus partes en vez de pelear con los saltos de línea?
- [ ] ¿Cada archivo contiene lo que la convención del stack espera, y sus miembros siguen el orden de esa convención y no uno personal?
- [ ] Como revisor, ¿el hallazgo que vas a escribir trata de la estructura, y no de un estilo que la herramienta ya cumple?
- [ ] ¿Una expresión que mezcla operadores lleva sus paréntesis, o deja la precedencia a la memoria del lector?

### Código que se explica solo (cap. 32)

- [ ] ¿El nombre de la clase o del módulo basta para saber para qué existe?
- [ ] ¿La interfaz se puede usar sin abrir la implementación?
- [ ] ¿Quien lee solo el nombre de la rutina sabe todo lo que hace, sin un efecto que el nombre calla?
- [ ] ¿La firma se entiende sola: los tipos y los nombres de los parámetros dicen qué se espera?
- [ ] ¿Cada tipo se llama como la cosa del dominio que representa?
- [ ] ¿Alguna variable termina guardando algo distinto de lo que su nombre anuncia?
- [ ] ¿Hay constantes con nombre y enumerados donde había literales y banderas improvisadas?
- [ ] ¿El camino normal se ve, lo relacionado queda junto y el anidamiento es poco?
- [ ] ¿La expresión booleana complicada tiene nombre?
- [ ] ¿El código es directo? Un "qué ingenioso" al leerlo es una señal, no un elogio.
- [ ] ¿El código habla del problema (factura, folio, periodo) más que de la estructura que lo guarda?
- [ ] Antes de escribir un comentario, ¿probaste mejorar el nombre, el corte, la tabla o el retorno temprano?

El detalle de cada una de estas preguntas está en las skills `code-complete-diseno-y-rutinas` y `code-complete-datos-y-control`.

### Comentarios (cap. 32)

- [ ] ¿Cada comentario dice un porqué, un contrato o un invariante que el código no puede decir?
- [ ] ¿Algún comentario repite el nombre de la función o parafrasea la línea de abajo? Se borra.
- [ ] ¿El código enredado se reescribió, en vez de quedar explicado con un comentario largo?
- [ ] ¿Cada comentario sigue siendo cierto después de tu cambio?
- [ ] ¿Lo que sorprende está explicado: un orden raro, un límite, un rodeo por un defecto de una librería, con la referencia que permite comprobarlo?
- [ ] ¿La unidad, el rango y la restricción de un dato están en el tipo o en el nombre? Si no caben ahí, ¿los dice un comentario junto a la declaración?
- [ ] ¿Un valor codificado es un enumerado, en vez de un comentario que explica los códigos? ¿El literal se reemplazó por una constante, y no solo se comentó?
- [ ] ¿La fuente de un algoritmo que no es obvio está citada?
- [ ] ¿El comentario de una rutina pública dice lo que el tipo no expresa: la precondición, el efecto fuera de la rutina, el límite? ¿Falta donde el tipo o el test de la costura ya lo dicen?
- [ ] ¿Quedan `TODO`, `FIXME`, pseudocódigo o código comentado al cerrar?
- [ ] ¿Hay un encabezado con autor, fecha o historial de cambios? Eso está en git.
- [ ] ¿El comentario se puede editar sin mantener recuadros, columnas ni adornos? ¿Los de fin de línea y de fin de bloque son la excepción?

### Señales al comentar (cap. 32)

- [ ] ¿Algún comentario cuenta el cambio que hiciste ("ahora", "antes", "se corrigió") en vez de explicar el código como está? Eso va en el mensaje del commit.
- [ ] ¿Te costó escribir un comentario, o decir en dos frases qué hace una rutina? Vuelve al código o al diseño antes de seguir.
- [ ] ¿Cada excepción a la norma del stack (una supresión del linter, una directiva del formateador) lleva al lado su porqué?
- [ ] Si dejaste un rodeo por rendimiento, ¿el comentario dice cuál era la forma directa y cuánto se midió de ganancia?
- [ ] ¿El comentario de una interfaz dice cómo se usa, sin describir cómo está hecha por dentro?
- [ ] ¿Cada comentario está antes del código que describe y pegado a él, y no en un encabezado lejano?
- [ ] ¿Los marcadores de trabajo a medias usan la forma estándar, de modo que una búsqueda mecánica sobre el diff los encuentra todos?
- [ ] Como revisor, ¿tuviste que preguntar qué hace un bloque? Pide que la respuesta quede en el código, no en el hilo del review.
- [ ] Como revisor, ¿miraste con más cuidado el bloque más comentado y el lugar donde un comentario contradice al código?

### Hábitos del oficio (caps. 33 a 35)

- [ ] ¿Leíste el código que ya existe y la API vigente antes de escribir de memoria?
- [ ] ¿Dijiste qué AC no quedó? ¿Cada afirmación de `docs/impl-<id>.md` lleva su cita `archivo:linea`?
- [ ] ¿Debilitaste, saltaste o borraste un test para verlo verde?
- [ ] ¿Llevas dos rojos seguidos con la misma hipótesis? Se para y se vuelve al último verde.
- [ ] ¿Algo te pareció tramposo y lo empujaste igual? ¿Quedó registrado como lección?
- [ ] ¿Una métrica disparada (McCabe, fan-out, un postmerge rojo) te hizo dudar de la calidad, sin dictar sola el arreglo?
- [ ] ¿Escribiste para quien lee el diff después, y no para ti?
- [ ] ¿Reabriste el proceso o una convención del stack a mitad de la feature?
- [ ] ¿Automatizaste lo repetido sin fabricar una herramienta por feature?
- [ ] ¿Leíste solo el spec, el stack y la referencia del tema que la feature toca?

### Honestidad y señales de aviso (caps. 33 y 34)

- [ ] ¿Apagaste o pasaste de largo un aviso del compilador o del linter sin entenderlo?
- [ ] ¿Cambiaste una condición y volviste a correr "a ver si pasa", sin saber por qué ahora pasa?
- [ ] ¿Informaste el estado AC por AC, o dijiste "casi listo"?
- [ ] ¿Le dijiste al usuario lo que el cambio cuesta de verdad, sin achicarlo para conseguir el sí?
- [ ] ¿Leíste entera la salida del test o del gate, o solo la última línea?
- [ ] Después de parar, ¿cambiaste de camino (otro diseño, otra hipótesis, reescribir la parte), o volviste con el mismo parche?
- [ ] ¿Te costó armar el test de una clase, o hiciste el mismo cambio en varios lugares? Mira el acoplamiento y la duplicación antes de seguir.
- [ ] Si no sabías cómo se comporta una API, ¿lo comprobaste con un sondeo chico antes de construir encima?
- [ ] ¿La rutina de más arriba se lee en palabras del negocio, o mezcla la cola, el archivo o el JSON?
- [ ] ¿Un guion o un prototipo entró al repo sin convertirse: sin tests y sin sus límites dichos?

## Capítulo 31 — La forma muestra la estructura

El layout no cambia la velocidad ni la memoria. Cambia si alguien puede leer el código, revisarlo y modificarlo meses después. El teorema del capítulo: un buen layout muestra la organización lógica. Se juzga por exactitud, consistencia, lectura y mantenimiento. Que se vea bonito viene después. Si la estructura es clara, el aspecto sale solo.

La herramienta es el espacio en blanco. La sangría sigue el anidamiento. Una línea en blanco separa un párrafo de código del siguiente. Si la sangría dice que tres enunciados están dentro del `if` y solo uno lo está, el layout miente, y ese es el defecto. El detalle de llaves, de dónde cortar la línea y de cuántos espacios es la guerra de religión que el propio capítulo reconoce. El formateador del stack la terminó. Se corre al escribir. El revisor no comenta el estilo que la herramienta ya fijó. Si una mano y el formateador discrepan, gana el formateador. No se reindenta a mano para "que se vea como en el libro".

Eso se decide una vez, en `stack.py normalizar`, antes de las features. No se reabre por feature ni se vota en el review. La programación literaria de Knuth, mezclar el ensayo y el código en un solo tejido, no se adoptó. El spec dice qué se prometió. El código dice cómo está hecho.

### Por qué una sola convención

Los estudios que el capítulo cita llegan a lo mismo. El experto lee rápido porque el código tiene la forma que espera. Si la forma cambia, aunque sea en algo que parece inocuo, rinde mucho menos. Por eso el detalle de la convención importa poco, y que sea una sola importa mucho. Una convención aplicada a medias estorba más que ninguna.

Lo que se siente más cómodo no siempre se lee mejor. En un estudio, la sangría más ancha gustó más y se entendió peor. El gusto no decide. Deciden los cuatro criterios: que la forma sea exacta, que se pueda aplicar igual en todos los casos, que se lea, y que aguante el cambio. Con ellos se elige la configuración del formateador en `stack.py normalizar`.

Aguantar el cambio significa que tocar una línea no obligue a tocar las vecinas. La alineación en columnas falla ahí: un nombre más largo desalinea el bloque entero. En el diff eso es ruido que tapa el cambio de conducta. Es la razón de no alinear a mano.

### Lo que el formateador no decide

El formateador ordena la forma que le dan. No decide qué va junto.

* El párrafo. Un grupo de enunciados que hacen una sola tarea va junto, y una línea en blanco lo separa del siguiente. Decidir dónde va esa línea es decidir qué enunciados forman una unidad y cuáles solo estaban cerca. Deja además el lugar natural para una frase de intención. Demasiadas líneas en blanco también estorban: el capítulo cita un óptimo entre el 8 % y el 16 % del archivo.
* El paréntesis. Una expresión que mezcla operadores lleva paréntesis aunque la precedencia no los pida. Si el lector tiene que recordar la tabla de precedencia, falta uno.
* Un enunciado por línea, sin efecto escondido. La línea densa esconde cuánto hace. El lector que reconoce un modismo conocido deja de leerlo, y ahí se queda el error. En el ejemplo del capítulo, la versión compacta tampoco fue más rápida.
* El archivo. Un archivo sostiene un solo propósito, y su nombre lo dice. Qué va en cada archivo y cómo se llama lo fija la convención del stack, no el formateador.

El formateador no embellece: muestra. Si después de formatear un bloque se ve enredado, el enredo es del código: muchos niveles, una expresión larga, una rutina que hace dos cosas. Se arregla la estructura. No se pelea con la herramienta ni se la apaga en ese bloque.

## Capítulo 32 — El comentario que el código no puede decir

El código que corre es la descripción que más probabilidad tiene de seguir al día. Por eso lo importante que solo vive en un documento aparte se desfasa. En el arnés, el qué prometido está en el PRD, el SDD y el spec. El cómo está en el código. La evidencia de que el AC se cumplió está en `docs/impl-<id>.md`, con cita `archivo:linea`. No se adopta la carpeta de unidad del IEEE ni un encabezado con nombre, correo y teléfono del autor. El autor está en git.

El código bueno es su mejor documentación. Si hace falta un comentario largo para entenderlo, el primer movimiento es mejorar el código: el nombre, el corte, la tabla, el retorno temprano. El comentario entra cuando dice algo que el código no puede decir.

| El comentario | Cuándo se queda | Cuándo se borra |
| --- | --- | --- |
| Intención | El porqué de una decisión que no es obvia: un orden, un límite, una unidad, la fuente de un algoritmo. | Cuando repite el nombre de la función. |
| Resumen | Un bloque cuyo conjunto no se lee en las primeras líneas. | Cuando parafrasea el `if` de abajo. |
| Contrato | Una precondición o un invariante que el tipo no expresa. | Cuando el tipo o el test de la costura ya lo dicen. |
| Marcador (`TODO`, `FIXME`) | Mientras la rutina está a medias, en el worktree. | En el cierre. Si queda trabajo, el AC no está cumplido. |
| Final de bloque | Casi nunca, con las sangrías del formateador y los bloques cortos. | "fin del if" al lado de un `if` de cuatro líneas. |

Hecho mal, el comentario estorba: se desfasa, y el lector no sabe si creer el texto o el código. Si discrepan, manda el código y se corrige o se borra el comentario. El revisor puede citar esa discrepancia. No es un gate de densidad de comentarios.

El capítulo 9 (skill `code-complete-diseno-y-rutinas`) quería convertir el pseudocódigo en comentarios. Ya quedó cerrado: el pseudocódigo es el pensamiento de antes del primer rojo. Se conserva la frase que dice el porqué. El resto, que repite el cómo, no se deja. La regla del implementer es esta: contratos, invariantes e intención. Prohibido parafrasear la sintaxis.

Un estudio que el capítulo cita: quien mantiene dedica del 50 % al 60 % del tiempo a entender el código que tiene que tocar, y un programa promedio pasa por unas diez generaciones antes de reescribirse (Parikh y Zvegintzov 1983; Thomas 1984). Por eso el nombre y la costura pesan más que el volumen de comentarios. El código del repo es público aunque hoy lo escriba una sola persona. Lo privado que después se comparte se vuelve público sin avisar.

### Las señales que da un comentario

* Un comentario que no sale es un síntoma. Apunta al código, que está enredado, o a quien escribe, que aún no lo entiende. El tiempo que parece de comentar es tiempo de entender, y había que gastarlo igual.
* Si no puedes decir en una o dos frases qué hace una rutina, el diseño no está claro. La prueba sirve aunque la frase no se quede escrita.
* Si dentro de una rutina hacen falta comentarios mayores y menores, la rutina mezcla niveles. La parte mayor pide su propia rutina.
* Si el revisor tuvo que preguntar qué hace un bloque, la respuesta va al código: un nombre mejor o una frase de intención. No se queda en el hilo del review.
* Un bloque con muchos comentarios suele ser un bloque difícil. Un estudio que el capítulo cita encontró más defectos justo donde había más comentarios (Lind y Vairavan 1989). El revisor mira ahí con más cuidado.
* Si el comentario y el código discrepan, sigue mandando el código. Pero la discrepancia suele marcar un lugar que alguien cambió de prisa, y es frecuente que los dos estén mal. Antes de corregir el texto, comprueba el código contra el AC.

Para escribir una frase de intención hay una prueba: qué nombre le pondrías a una rutina que hiciera lo mismo que ese párrafo. Esa descripción, sin abreviar, es el comentario. Muchas veces conviene más extraer la rutina: el nombre envejece menos que el comentario.

### Lo que un comentario no cuenta

El comentario habla del código como está hoy. La historia de cómo llegó ahí ("ahora valida el folio", "se corrigió el redondeo", una fecha, el número de un defecto) va en el mensaje del commit. Tampoco es lugar para un chiste, una queja o una nota que solo entiende quien la escribió.

El comentario de una interfaz dice cómo se usa. No describe cómo está hecha por dentro. Ese detalle cambia y deja el comentario mintiendo.

El comentario va antes del código que describe, y pegado a él. Uno que queda lejos, en un encabezado largo al inicio, no se actualiza cuando el código cambia. El encabezado pesado tiene otro costo: si crear una rutina obliga a rellenar una plantilla, se crean menos rutinas de las que hacen falta.

### Lo que solo puede ir en un comentario

Además de la intención, el resumen y el contrato, hay texto que el código no tiene dónde poner:

* El aviso legal o de licencia, si el repo lo exige.
* El formato que pide la herramienta de documentación del lenguaje (godoc, rustdoc, TSDoc, Javadoc, los comentarios XML de .NET). Si el stack la usa, el comentario que sí hace falta sigue ese formato.
* El porqué de una excepción a la norma: una supresión del linter, una directiva del formateador, un estilo roto a propósito. Sin esa frase, alguien con buena intención lo "arregla" y lo rompe.
* El rodeo por rendimiento. El comentario dice cuál sería la forma directa y cuánto se midió de ganancia. Sin la cifra, el lector tiene razón en pensar que es ingenio de más.
* El supuesto que el tipo no expresa sobre lo que la rutina recibe (una lista ya ordenada, un rango), su límite, y lo que hace cuando algo sale mal. Se anota en el momento en que lo notas. Después se olvida.

Reescribir el código enredado en vez de explicarlo vale para el código nuevo. En una unidad heredada que la feature no puede reescribir (ver [`arquitectura-heredada.md`](../../references/arquitectura-heredada.md)), la frase que explica la parte difícil es lo correcto.

El marcador de trabajo a medias sirve si se puede buscar. Con una sola forma de escribirlo (`TODO`, `FIXME`), una búsqueda mecánica antes del cierre los encuentra todos. Un marcador inventado ("pendiente", "arreglar luego", una fila de signos) se escapa de esa búsqueda.

El capítulo cita estudios de IBM donde la claridad fue máxima con cerca de un comentario cada diez enunciados. Con menos se entendía peor, y con más también. No es una cuota: fijar un número trata el síntoma. Cada comentario se juzga por lo que dice.

El capítulo pide además una vista de conjunto del programa, con la forma de un libro: un prefacio, un índice y referencias cruzadas. Aquí esa vista no vive en comentarios. Está en el SDD y en el grafo del código.

## Capítulo 33 — El oficio es un hábito

El material de la programación es el intelecto de quien escribe, y ese cráneo no alcanza para un programa mediano. Dijkstra, en "The Humble Programmer": los mejores aceptan lo chico que es el cerebro y se organizan para compensarlo. Los peores no lo aceptan, y el ego les impide mejorar. La humildad aquí no es un rasgo que se califique. Es usar las prácticas que existen porque uno se equivoca: el revisor, el test, la parada a los dos rojos, partir el problema.

La inteligencia bruta, los años, la persistencia y el coraje ayudan y también estorban. La persistencia que no suelta una hipótesis falsa es el callejón del capítulo 23 (skill `code-complete-pruebas-y-depuracion`). El coraje que empuja otro parche después de dos rojos es el hábito equivocado. Importa más el compromiso con la práctica que el talento. No es un criterio de contratación ni un perfil del agente. Es la razón de que los gates no dependan del ánimo del día.

| Hábito del capítulo | En el arnés |
| --- | --- |
| Curiosidad | Leer el código que ya está y la API vigente (Context7, el doc del stack) antes de inventar desde el recuerdo. |
| Honestidad intelectual | Decir qué AC no quedó. No debilitar el test para verlo verde. Prosa sin cita no es evidencia. |
| Comunicación | Español, frases cortas, el usuario decide. El diff es el mensaje hacia quien lee después. |
| Creatividad y disciplina | Probar más de un diseño es la creatividad. El gate, el plan vertical y los dos sombreros son la disciplina. Las dos. |
| Pereza ilustrada | Automatizar lo repetido. `verify` y el postmerge existen para no recorrer la prueba a mano. No fabricar una herramienta por feature. |
| Cooperación | El revisor no es el autor. El pair existe para el punto ciego, no para lucirse. |

### Honestidad en lo pequeño

El capítulo baja la honestidad a gestos concretos. Cada uno tiene su versión aquí.

* Entender un aviso del compilador o del linter antes de callarlo. El aviso que se apaga sin entender suele ser la pista del defecto que después cuesta horas.
* Entender el programa antes de correrlo. Cambiar un `<` por un `<=` y volver a correr "a ver si pasa" no es probar. Aunque pase, no sabes por qué. La tentación de probar a ver qué sale avisa que hay que volver al diseño. Es la parada de los dos rojos, antes del primero.
* Decir qué tan seguro estás de cada afirmación. Estar siempre seguro del todo es una señal, no una virtud.
* Admitir el error apenas lo ves. Taparlo no funciona: los demás lo ven igual, y lo que se pierde es la confianza.
* Informar el estado como está. "Casi listo" no es un estado. El estado se dice AC por AC: cumplido con su cita, o no cumplido.
* No rebajar un costo para conseguir el sí. Lo que un cambio cuesta no se negocia. Se negocia el alcance. Quien achica la cifra para que el usuario apruebe le quita una decisión que es suya.

### Curiosidad, pereza y hábito, con más detalle

Curiosidad también es probar en chico. Si no sabes cómo se comporta una función del lenguaje o de una librería, un programa de diez líneas o un test de sondeo lo dice antes de construir encima. Que el sondeo falle es el resultado que buscabas. La documentación dice qué promete la API. El sondeo dice qué hace.

La experiencia sirve si se vuelve a comprobar. El hábito traído de otro lenguaje, o de la versión anterior de una librería, estorba más que no saber. Es otra razón para leer la API vigente.

De las tres perezas del capítulo, una es mala: postergar lo que no gusta. La evidencia, la migración o el camino de error que se dejan para el final son esa pereza. La que sirve hace pronto la tarea chica, o la automatiza si de verdad ahorra tiempo.

Verse ocupado no es avanzar. La parte del trabajo que decide el resultado es pensar, y no produce líneas. La sesión maratónica deja defectos que después lleva semanas quitar.

Parar a los dos rojos es la mitad. La otra mitad es no volver con lo mismo: rediseñar la clase, probar otro camino, reescribir desde cero la parte que estorba, o buscar cómo evitar el problema entero. El capítulo mide esa parada en minutos sin avance y propone ponerle plazo a cada intento. El arnés la mide en rojos. Es la misma parada.

Casi todo lo que hace quien programa lo hace por hábito, sin decidirlo. Lo que se revisa por costumbre se revisa bien, y lo demás pasa sin que nadie lo mire. El capítulo cita un caso: se comprueban los índices de un bucle y no las asignaciones, y por eso los errores de asignación cuestan más de encontrar. Un hábito malo no se quita dejando un hueco. Se reemplaza por otro. Una lección que solo dice "no hagas esto" cambia poco. Sirve cuando dice qué se hace en su lugar.

## Capítulo 34 — Los temas, ya elegidos

Este capítulo junta lo que las partes anteriores dejaron suelto. No abre un método nuevo.

* Manejar la complejidad. Es el imperativo del capítulo 5 (skill `code-complete-diseno-y-rutinas`). El módulo profundo, el alcance corto y la barricada existen para que el cráneo no cargue el programa entero.
* Elegir el proceso, y después no reabrirlo en cada feature. El arnés ya eligió. La clase de software del capítulo 3 (skill `code-complete-prerrequisitos`) es la única razón para subir la formalidad.
* Escribir para personas primero. El lector del diff es la audiencia. Unas diez generaciones van a leerlo. "Solo lo veo yo" no aplica a un repo compartido.
* Programar hacia el lenguaje, no dentro de lo que el framework sugiere. Si la regla del stack y el default discrepan, gana el stack. Capítulo 4 (skill `code-complete-prerrequisitos`).
* Las convenciones liberan atención. El nombre, el formateador y los límites del stack se cumplen para no gastar cabeza en lo arbitrario.
* Hablar el dominio del problema. El PRD está en lenguaje de quien usa el sistema. El tipo del dominio no se sustituye por el tipo del transporte en el núcleo.
* Mirar las piedras que caen. "Esto está muy tramposo" es una señal, no un elogio. La misma clase que acumula fallos se rediseña. Mucho código en un día, sin un verde de costura, no es avance. Una métrica disparada (McCabe, fan-out, un postmerge rojo) hace dudar de la calidad. No dicta el arreglo por sí sola.
* Iterar. Otra vez el diseño, otra vez la rebanada, el sombrero de refactor con la red verde.
* Soltar la religión. Las técnicas de las skills `code-complete-*` son heurísticas. Ninguna ocupa el 100 % de la caja. Experimentar, en el nivel que toca: dos alternativas en un `D-n`, un perfil si el AC pide velocidad, no un proceso nuevo a mitad de la feature.

### Lo que el capítulo agrega a esos temas

| Tema | Lo que agrega |
| --- | --- |
| Proceso | La calidad no se agrega al final. Un test detecta fallos. No arregla un diseño difícil de leer o de cambiar. Una suite verde no dice que el diseño esté bien: eso lo miran el review y el sombrero de refactor. |
| Orden | Lo grande se decide antes que el detalle. Pulir pronto gasta tiempo en código que quizá se tire, y después cuesta tirarlo porque ya se pulió. |
| Personas | Un guion, un prototipo o un sondeo escrito para uno mismo puede ser descuidado. Antes de entrar al repo se convierte: legible, con sus tests y con sus límites dichos. |
| Lenguaje | Lo que el lenguaje no trae se arma con disciplina: una convención hace de constante donde no hay constantes. Y que el lenguaje permita algo peligroso no obliga a usarlo: el tipo que apaga el chequeo, el estado global mutable, la reflexión. |
| Convenciones | El lugar de una convención es la decisión arbitraria: se toma una vez y no se discute más. Si la norma recorta una opción que importa al diseño, ya no es convención: se decide como diseño, en el SDD. Si las normas son tantas que nadie las recuerda, dejaron de ayudar. |
| Dominio | El capítulo ordena el código en niveles: el lenguaje, las estructuras de implementación (colas, archivos, árboles), las piezas del dominio y, arriba, el problema en sus propios términos. La rutina de más arriba se lee en palabras del negocio, al punto de que quien usa el sistema reconocería lo que hace. Si ahí aparecen la cola, el archivo o el JSON, hay dos niveles mezclados. Un cambio del negocio debería tocar sobre todo el nivel de arriba. |
| Iterar | Se itera donde es barato: en el requisito, en las alternativas de un `D-n`, en el diseño de la rutina. Que la primera solución funcione no la hace la mejor. Iterar tarde, sobre lo ya cerrado, cuesta el doble. |
| Experimentar | Un experimento sirve si su resultado puede cambiar la decisión. Antes de correrlo se dice qué resultado la cambiaría. Si no hay ninguno, no es un experimento. Quien llega con el método ya elegido termina deformando el problema para que le sirva. |

### Más piedras que caen

El capítulo trae más señales que las de arriba. Ninguna dicta el arreglo. Todas piden mirar.

| Señal | De qué avisa |
| --- | --- |
| Repites código, o haces el mismo cambio en varios lugares. | Falta una rutina o una clase que sea el único lugar de esa decisión. |
| Cuesta armar el test de una clase porque no se puede usar sola. | Está demasiado acoplada a otras. |
| Cuesta nombrar, comentar o partir el problema en piezas con interfaz clara. | El diseño no está listo para escribirse. |
| Para seguir el código tienes que reconstruirlo en la cabeza. | Sobra complejidad. Quien llegue después sabe menos que tú y la va a pasar peor. |
| La feature junta rojos, hallazgos o enmiendas muy por encima de lo normal. | El defecto está antes: el spec o el diseño no estaban listos. |
| El compilador o el linter avisan y se sigue de largo. | Es la señal más fácil de ver. Si esa se deja pasar, las que no traen etiqueta tampoco se van a notar. |

Las señales se pasan por alto con facilidad. En el estudio de Myers que el capítulo cita, la causa más común de no encontrar un error fue no verlo: estaba en la salida de la prueba y nadie lo notó. Por eso la salida de un test o de un gate se lee entera, no solo la última línea. Y el código se escribe para que el problema haga ruido: falla pronto y con un mensaje claro, en vez de seguir con un dato malo.

## Capítulo 35 — Dónde seguir leyendo

Hay más escrito de lo que cabe en un proyecto, y casi todos los errores de hoy ya los cometió alguien. Los manuales de un lenguaje, un sistema o una librería duran cerca de un proyecto. No se copian a esta guía. La API vigente se consulta en Context7 o en el doc del stack en el momento de usarla.

El núcleo que el arnés ya separó por tema, y que esta skill no reescribe:

| Tema | Dónde está |
| --- | --- |
| Módulos, complejidad, design it twice | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) |
| Entrega corta, design docs, review | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) |
| Datos, outbox, OCC, expand-contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |
| Fronteras de servicio | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) |
| Patrones y dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) |
| Costura, `F-n`, TDD, pair | [`vertical-slice.md`](../../references/vertical-slice.md) |
| Algoritmos y costo | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md) |
| Oficio pragmático: duplicación, ortogonalidad, contratos, automatización | [`pragmatic-programmer-hunt-thomas.md`](../../references/pragmatic-programmer-hunt-thomas.md) y las skills `pragmatic-programmer-*` |
| Construcción, de esta guía | Las skills `code-complete-*` |

De los libros de construcción que el capítulo recomienda, tres ya tienen su resumen en el arnés: *The Pragmatic Programmer*, *Design Patterns* y *Refactoring*. Los demás no se adoptan como referencia: los ensayos de Bentley sobre diseño en pequeño, Kernighan y Pike sobre la práctica, Weinberg, Brooks, y DeMarco y Lister sobre las personas, y un texto general de ingeniería de software. El capítulo pide tener un libro de fondo por cada actividad: requisitos, diseño, construcción, gestión y prueba. Aquí ese papel lo cumplen las referencias y las skills de la tabla.

El plan de lectura y las revistas de 2004 no se adoptan como lista. Quien escribe una feature lee el spec, el stack y la referencia del tema que esa feature toca. No lee las siete partes otra vez.

## Matriz y conflictos cerrados

### Matriz de la Parte VII

| Fase | Criterio |
| --- | --- |
| Implementer, layout | Corre el formateador. No reindenta a mano. No discute llaves en el review. |
| Implementer, comentario | Porqué, contrato, invariante. Sin parafrasear el código. Sin `TODO` al cerrar. Si comentario y código discrepan, se arregla el comentario. |
| Revisor | Cita un comentario que miente, un marcador de trabajo a medias, o un bloque cuya sangría no es la del formateador porque alguien lo forzó. No cita el estilo que la herramienta ya cumple. |
| Lección | Una clase que vuelve a fallar, o un "está tramposo" que se empujó igual, queda registrada. |
| Lectura | El spec, el stack y la referencia del tema. Context7 para la API de ahora. |

### Conflictos cerrados

* Guerra de llaves, ancho de línea y estilo visual del capítulo 31 frente al formateador del stack. Gana el formateador. El review no reabre el debate.
* Comentario en cada control, encabezado con el teléfono del autor, y el pseudocódigo dejado como comentario, frente a la regla del implementer. Gana la regla: intención y contrato. El cómo lo dice el código. El autor lo dice git.
* Carpeta de documentación IEEE frente a PRD, SDD, spec e `impl`. Ganan los documentos del arnés. No se añade una carpeta por unidad.
* Programación literaria frente a spec más código. No se adopta.
* Persistencia y coraje como virtudes sin freno frente a la parada a los dos rojos. El hábito que compensa el ego gana. Empujar el tercer parche no es carácter.
* Resumen de una o dos frases en casi toda rutina y descripción al inicio de cada archivo, frente a comentar solo lo que el nombre y el tipo no dicen. Gana la regla del implementer. Queda la prueba: si la frase no sale, el diseño no está claro.
* Un comentario cada diez enunciados como punto de mayor claridad frente a ningún gate de densidad. El dato no se vuelve cuota. Cada comentario se juzga por lo que dice.
* Llaves obligatorias en el bloque de un solo enunciado, como norma de estilo, frente al formateador y al linter del stack. Lo decide la herramienta. Queda el defecto que esa norma evitaba: la sangría que muestra dentro del bloque un enunciado que está fuera.
* La parada medida en minutos sin avance frente a la parada a los dos rojos. Es la misma parada. El arnés la cuenta en rojos.
