---
name: code-complete-revision
description: "Usar en harness-flow al revisar el diff de una feature (rol revisor) y al preparar el codigo para el review: como se inspecciona y que se audita de construccion, por checklist. Code Complete, capitulo 21 y las checklists de los demas."
---

# Revisión del diff (Code Complete, capítulo 21)

Esta skill decide cómo lee el revisor el diff de una feature y qué mira de construcción. Es la skill del paso revisor: resume en una sola lista lo que las demás skills `code-complete-*` le piden a quien escribe, para que quien revisa audite lo mismo. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

- Eres el revisor aislado y vas a auditar el diff contra el spec. Cárgala antes de abrir el primer archivo.
- Vas a llenar la fila `construccion` de `## Normas auditadas`. Con `construccion | si`, `gate.py revision` exige esta skill leída en la feature.
- Eres el implementer y vas a entregar al review. Pasa la lista por tu propio diff antes.

Lo que esta skill no cubre:

| Tema | Dueño |
| --- | --- |
| El veredicto por AC, el formato del acta y las severidades | El briefing (`revision.py --briefing`). Manda sobre esta skill. |
| Tope de dos rondas, cero nitpicking | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md), norma `revision` |
| Módulo profundo, fuga de información, classitis | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), norma `diseno` |
| Olores y dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), norma `refactor` |
| N+1 y orden de magnitud | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Inyección, control de acceso, secretos | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| El fondo de cada pregunta de la lista | La skill `code-complete-*` que nombra cada bloque de la checklist |

## Reglas del paso

1. Busca defectos. No los arregles: no tocas el código, escribes el acta (cap. 21).
2. Lee el spec antes que el diff. El diff se juzga contra los AC, no contra tu gusto (cap. 21).
3. Lee el código tú mismo. La evidencia del implementer te dice dónde mirar, no qué concluir (cap. 21).
4. Revisa con la lista de abajo en la mano. Una lista enfoca la lectura en lo que ya falló otras veces (cap. 21).
5. Busca lo que el test no ve: el borde que falta, el esperado calculado con la misma lógica, el parche que no toca la causa (cap. 21 y cap. 22).
6. Cada hallazgo cita `archivo:linea`. Un hallazgo sin cita no existe (cap. 21).
7. La severidad sale del registro de normas, no de esta skill. De construcción son cuatro: error tragado (bloqueante, mayor si queda registrado y no se propaga), barricada rota (mayor), dato de negocio inventado (mayor) y recurso que se abre y no se libera en algún camino (mayor).
8. Lo demás que encuentres con esta lista va a `## Observaciones` como menor, salvo que caiga en otra norma (`diseno`, `refactor`, `rendimiento`, `seguridad`, `autonomia`): entonces lleva la severidad de esa norma. Un chequeo apagado sin motivo escrito es de `autonomia`; un orden de llamadas oculto, de `diseno`.
9. El formato no es hallazgo. El formateador del stack es el dueño de la sangría y las llaves (cap. 31).
10. Un menor no abre otra ronda. Son dos rondas como máximo (cap. 21).
11. Si una skill `code-complete-*` aparece marcada `[exigida]` en tu briefing, léela con el comando del briefing antes de escribir la fila `construccion`.
12. Con `construccion | si | ok`, la última celda dice qué miraste: el manejo de errores, la barricada y los valores por defecto, con una cita.
13. Recorre cada rama de cada condición nueva, no solo el camino normal. Lee el test con el mismo cuidado que el código (cap. 21).
14. Lee el diff de una línea con el mismo cuidado que el grande. En la ronda de seguimiento, comprueba que cada arreglo cambia la causa y no rompe otra cosa (cap. 21).
15. El hallazgo dice qué está mal y dónde. Cómo se arregla lo decide quien escribe: una sugerencia va a `## Observaciones` (cap. 21).

## Checklist

Cada bloque nombra la skill que tiene el fondo. Si una pregunta te deja en duda, lee esa sección de la skill antes de marcar un hallazgo.

### Errores y barricada (cap. 8, skill `code-complete-diseno-y-rutinas`)

- [ ] ¿Hay un `catch`, un `except`, un `recover` o un manejador que se queda con el error y sigue como si nada? Es el hallazgo bloqueante de construcción.
- [ ] ¿Cada error que se registra también se propaga o se devuelve a quien llamó?
- [ ] ¿Se ignora algún valor de error devuelto (`_ = f()`, un `Result` sin mirar, una promesa sin `await` ni `catch`)?
- [ ] ¿El dato externo (HTTP, cola, archivo, base, otro servicio) se valida y se convierte al tipo del dominio en el puerto de entrada?
- [ ] ¿Alguna rutina del dominio recibe texto crudo, un mapa sin tipo o un DTO del adaptador?
- [ ] ¿Hay un valor por defecto que inventa un dato de negocio (saldo en cero, folio vacío, estado "ok") donde debía fallar?
- [ ] ¿El mensaje de error le sirve a quien lo recibe y no le cuenta el sistema a quien ataca?
- [ ] ¿El error sale al nivel de la interfaz ("cobro no disponible") y no con el detalle de la capa de abajo?

### Rutinas y clases (caps. 5 a 7, skill `code-complete-diseno-y-rutinas`)

- [ ] ¿Cada rutina nueva hace una sola cosa y su nombre dice cuál?
- [ ] ¿El nombre describe todo lo que la rutina hace, incluidos los efectos laterales?
- [ ] ¿Los parámetros se usan todos, y ninguno se usa como variable de trabajo?
- [ ] ¿La interfaz de cada clase nueva muestra una sola abstracción, sin detalles de cómo guarda sus datos?
- [ ] ¿Se usó herencia donde bastaba contener al otro objeto?
- [ ] ¿Hay una clase que solo guarda datos o que solo reenvía llamadas? (norma `diseno` o `refactor`)

### Datos (caps. 10 a 13, skill `code-complete-datos-y-control`)

- [ ] ¿Cada variable se inicializa donde se declara y vive lo menos posible?
- [ ] ¿Alguna variable se recicla para un segundo propósito?
- [ ] ¿Los nombres dicen qué es el dato, en el idioma del dominio del PRD?
- [ ] ¿El dinero, el folio y el identificador van en un tipo exacto, no en un flotante ni en un texto suelto? (norma `refactor` si es Primitive Obsession)
- [ ] ¿Hay números o textos mágicos donde debía haber una constante con nombre o un enumerado?
- [ ] ¿Se comparan flotantes por igualdad, o se divide sin mirar el cero?
- [ ] ¿Hay estado global o estático nuevo que el puerto no declara?

### Control (caps. 14 a 19, skill `code-complete-datos-y-control`)

- [ ] ¿El caso normal se lee primero y los casos de error salen temprano?
- [ ] ¿Cada cadena `if`/`else` o `switch` cubre todos los casos, con un `default` que falla en vez de callar?
- [ ] ¿Las condiciones compuestas se entienden, o piden una función booleana con nombre?
- [ ] ¿Cada bucle tiene un fin claro, un solo propósito y un índice que no se toca dentro?
- [ ] ¿Hay un error de uno en el primer o el último elemento, o con la colección vacía?
- [ ] ¿El anidamiento pasa de tres niveles donde una salida temprana o una rutina lo bajaba?
- [ ] ¿Una tabla de datos reemplazaría una escalera de condiciones? (observación, no hallazgo mayor)

### Tests (cap. 22, skill `code-complete-pruebas-y-depuracion`)

- [ ] ¿Cada AC tiene su test sobre la costura pública que el spec declara?
- [ ] ¿El valor esperado sale del AC y no de repetir la fórmula del código?
- [ ] ¿Están el caso nominal, el borde y el dato malo de cada AC que los tiene?
- [ ] ¿Se borró, se saltó o se aflojó un test existente para llegar al verde? El briefing lo marca mayor o bloqueante.
- [ ] ¿Un mock reemplaza la lógica que el test dice probar?
- [ ] Si la feature es un bug: ¿hay un test que falla contra el código anterior y la causa está arreglada, no el síntoma?
- [ ] ¿El mismo defecto existe en un lugar hermano que el diff no tocó?

### Refactor y afinado (caps. 24 a 26, skill `code-complete-refactor-y-rendimiento`)

- [ ] ¿El refactor va en un commit distinto del de la funcionalidad?
- [ ] ¿El refactor cambió comportamiento que ningún AC pide?
- [ ] ¿Hay código afinado a mano sin un AC de presupuesto y sin medición de antes y de después?
- [ ] ¿Se sacrificó legibilidad por una ganancia que nadie midió?

### Comentarios y legibilidad (caps. 31 y 32, skill `code-complete-codigo-legible`)

- [ ] ¿Algún comentario repite lo que la línea ya dice? (norma `diseno`, menor)
- [ ] ¿Falta el porqué de una decisión que el código no puede explicar (un límite, un orden obligado, un rodeo por un defecto ajeno)?
- [ ] ¿Quedó código comentado, un `TODO` sin dueño o una traza de depuración?
- [ ] ¿Un comentario contradice el código que tiene al lado?

### Lo que el test no ejercita (cap. 21)

- [ ] ¿Cada llamada entre módulos pasa los argumentos en el orden, el tipo y la unidad que el otro lado espera?
- [ ] ¿Lo que una rutina devuelve o lanza es lo que maneja quien la llama?
- [ ] ¿El diff cambia una firma, un contrato o un formato que usa código fuera del diff? Abre a quien lo llama.
- [ ] ¿El mismo bloque aparece dos veces en el diff, o repite uno que ya existía? (norma `refactor`)
- [ ] ¿Qué ramas del código nuevo no recorre ningún test? Léelas con más cuidado: ahí la única comprobación es tu lectura.

### Tu propia revisión (cap. 21)

- [ ] ¿Leíste el spec y cada archivo del diff en el árbol de la feature, no un resumen?
- [ ] ¿Cada AC tiene veredicto y cita?
- [ ] ¿Cada norma tiene su fila, y las detectadas van como `si`?
- [ ] ¿Separaste lo bloqueante y lo mayor de lo menor, y dijiste por qué?
- [ ] ¿Algún hallazgo es en realidad una preferencia tuya de estilo? Quítalo o bájalo a observación.
- [ ] ¿Leíste el diff con una pregunta por pasada: qué AC no se cumple, qué recibe quien llama a la costura, qué le costará a quien lo mantenga?
- [ ] ¿Seguiste cada rama de cada condición nueva, y no solo el camino normal?
- [ ] ¿Entendiste cada tramo sin apoyarte en la explicación del implementer? Si no, anótalo: el código tiene que entenderse sin su autor.
- [ ] Si el diff es grande, ¿lo leíste por tramos y no de corrido?
- [ ] ¿Leíste el cambio de una línea con su contexto y con el mismo cuidado que el grande?
- [ ] En la ronda de seguimiento, ¿comprobaste que cada arreglo cambia la causa y no rompe otra cosa?
- [ ] ¿Cada hallazgo habla del código y no de quien lo escribió, y deja a quien escribe el cómo arreglarlo?

## Capítulo 21 — Mostrarle el trabajo a otro

Quien escribe no ve algunos de sus propios fallos. Otro no tiene los mismos puntos ciegos. El SEI midió de 1 a 3 defectos por hora en diseño y de 5 a 8 en código (Humphrey 1997). Toda la colaboración del capítulo formaliza el gesto de enseñar el problema y, a mitad de la frase, verlo uno mismo.

| Práctica del capítulo | Qué mide | En el arnés |
| --- | --- | --- |
| Pair | Calidad parecida a la inspección, con un costo del orden del 10 % al 25 % por encima de ir solo y una reducción de tiempo del orden del 45 % en los informes tempranos (Shull y otros 2002; Boehm y Turner 2004). | Ya elegido en el capítulo 4 (skill `code-complete-prerrequisitos`). Automático en stack CALPIL. `--pair` si se pide. Estas cifras no reabren la política. |
| Inspección formal | Lista, preparación, roles, mejora del proceso. Encuentra más que un walk-through. IBM: una hora de inspección evitaba unas 100 de trabajo relacionado. Raytheon bajó el retrabajo de cerca del 40 % a cerca del 20 % (Haley 1996). | No se adopta el ritual Fagan: sin moderador, sin formularios, sin métrica de defectos por hora. Se conserva la lista: es la checklist de esta skill. |
| Review técnico informal | Alguien lee el trabajo con un propósito. | El revisor aislado, sobre spec y diff, sin haber escrito el código. Tope de dos rondas. Un menor no abre ronda. |
| Lectura de código | Cada lector lee el fuente por su cuenta y entrega sus problemas al autor. La reunión es opcional. En el NASA SEL encontró cerca de 3,3 defectos por hora contra 1,8 de la prueba, y entre un 20 % y un 60 % más de errores a lo largo del proyecto (Card 1987). | Es la forma del revisor aislado: lee solo y escribe el acta. No hay reunión. |
| Lectura en voz alta, o dejarlo y volver | El propio autor ve el fallo al explicarlo. | La parada de pair cuando el diseño no estaba en el plan. |

La inspección de todos los requisitos, de toda la arquitectura y de cada diseño crítico que el capítulo recomienda para un programa de calidad alta es, en el arnés, el ritual de rol 0 y el sí al spec. No es una reunión con roles. El revisor no es el autor. Eso conserva lo que la inspección aporta (otro par de ojos, defectos distintos de los del test) y deja fuera el aparato que el arnés no tiene.

### La lectura a solas encuentra los defectos

En 13 revisiones de AT&T, cerca del 90 % de los defectos apareció en la preparación individual y solo el 10 % en la reunión (Votta 1991). El arnés no pierde detección por no reunirse. La pierde si el revisor lee de prisa.

El capítulo también dice qué no justifica una reunión: si el trabajo no merece una inspección formal, tampoco merece juntar gente, y conviene la lectura individual. El recorrido informal en grupo encuentra del 20 % al 40 % de los errores, menos que la inspección.

Mostrarle el producto funcionando a quien lo pidió es otra cosa. El capítulo lo trata como revisión de gestión: muestra que el proyecto avanza, no que el código está bien. Una demo o una captura no reemplazan la lectura del código.

### Qué ve la lectura que el test no ve

La lectura y la prueba encuentran defectos de clases distintas. La lectura encuentra más defectos de interfaz y la prueba más defectos de control (Basili, Selby y Hutchens 1986). Wiegers (2002) lista lo que solo ve quien lee: el mensaje de error confuso, el comentario que no alcanza, el valor fijo metido en el código, el patrón repetido que pedía una sola rutina. Ahí rinde el tiempo del revisor: en las llamadas entre módulos y en lo que ningún test ejercita. Repetir a ojo lo que el test ya comprueba rinde poco.

El test también se lee. Su dato tiene más densidad de errores que el código que prueba (capítulo 22, skill `code-complete-pruebas-y-depuracion`).

### Cómo se lee

El arnés deja fuera el aparato de la inspección formal. Estas ideas de su método no necesitan reunión y se conservan:

* Una pregunta por pasada. La inspección rinde más cuando cada lector prepara desde una perspectiva (quien mantendrá el código, quien lo usa, quien lo diseñó) o con un encargo concreto, como listar qué requisito cumple cada pieza. Para el revisor: una pasada por AC, otra como quien llama a la costura, otra como quien tendrá que cambiar ese código.
* Cada rama. En la inspección, alguien que no es el autor explica toda la lógica, rama por rama. El camino normal ya lo recorrió el test.
* El ritmo. Demasiado rápido se escapan defectos. El capítulo da como punto de partida de 150 a 200 sentencias por hora de reunión, y entre 125 y 500 líneas por hora de preparación según la dificultad del código. No es una métrica del arnés. Es un aviso: un diff grande se lee por tramos, no de corrido.
* El código se entiende sin su autor. El capítulo desconfía del resumen previo del autor, porque tapa lo que el código no deja claro. Si un lector cree ver un defecto donde no lo hay, el código necesita aclararse igual. Si solo entiendes un tramo con la explicación del implementer, eso se anota.
* Detectar, no resolver. La inspección corta la discusión en cuanto el defecto queda identificado. El hallazgo dice qué está mal y dónde. Cómo se arregla lo decide quien escribe.
* El código, no la persona. No se discute quién tiene razón ni qué alternativa prefiere el lector. Una preferencia no es un hallazgo.
* El cambio chico. Antes de revisar los cambios de una línea, el 55 % salía mal. Con revisión, el 2 % (Freedman y Weinberg 1990). Un diff de una línea se lee entero y con su contexto.
* El seguimiento. La inspección comprueba que cada arreglo se hizo bien, porque los arreglos fallan: más de la mitad sale mal al primer intento (Yourdon 1986). La ronda de seguimiento lee cada arreglo: que cambie la causa y que no rompa otra cosa. No sale a buscar hallazgos nuevos fuera de los arreglos.
* La lista vive. Nace de los errores que más se repiten, suma los que aparecen y suelta los que dejaron de ocurrir. Las lecciones del arnés son la vía por la que una clase de error nueva llega a quien escribe y a quien revisa.

## Matriz y conflictos cerrados

### Matriz

| Fase | Criterio |
| --- | --- |
| Rol 0 y spec | El sí al spec es la revisión del diseño. No hay un plan de calidad aparte. |
| Revisor | Defectos que el test no ve: el borde que falta, el test que calcula el esperado con la misma lógica, el parche que no toca la causa, el refactor mezclado con la feature, el micro-afinado sin perfil. |

### Conflictos cerrados

* Inspección formal con roles, listas y métricas frente al revisor aislado y el tope de dos rondas. Gana el arnés. Se conservan el otro par de ojos, la separación entre quien escribe y quien revisa, y la lista.
* Severidad propuesta por una checklist frente al registro de normas. Gana el registro (`scripts/normas.py`): el revisor no bloquea por algo que a quien escribió no se le dijo.
* Debate de estilo en el review frente al formateador del stack. Gana el formateador. El formato no es hallazgo.
* Lista de inspección de una página (capítulo 21) frente a la lista por bloques de esta skill. Gana el arnés: la lista junta lo que piden las demás skills `code-complete-*` y se lee bloque por bloque.
