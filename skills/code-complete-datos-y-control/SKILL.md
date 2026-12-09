---
name: code-complete-datos-y-control
description: "Usar en harness-flow al implementar, mientras escribes el cuerpo de una rutina: variables, nombres, tipos, condicionales, bucles, tablas y complejidad del flujo. Code Complete, capitulos 10 a 19."
---

# Datos y control (Code Complete, capítulos 10 a 19)

Esta skill decide cómo se escribe el cuerpo de una rutina: la variable, su nombre, su tipo, el orden de las líneas, la condición, el bucle, la tabla y la complejidad del flujo. La usa el implementer de harness-flow mientras escribe, y el revisor la cita cuando el diff rompe uno de estos criterios. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Paso del arnés: implementer, mientras escribes el cuerpo de una rutina cuya firma ya está decidida.

Disparadores:

- Vas a declarar una variable, a darle nombre o a decidir dónde vive.
- Vas a elegir el tipo de un importe, un folio, una tasa, un estado o un identificador.
- Vas a escribir un `if` encadenado, un `switch`, un bucle o una recursión.
- Una cadena de condiciones ya confunde y dudas entre el `if`, la tabla y la jerarquía.
- La rutina acumula anidamiento o puntos de decisión y dudas si partirla.
- Eres el revisor y el diff trae un off-by-one, un flotante comparado con `==`, un `default` que traga o un nombre que miente.

Las Partes III y IV del libro bajan al enunciado: la variable, el nombre, el tipo, el orden de las líneas, el `if`, el bucle y la complejidad del flujo. El formateador del stack ya fija llaves, indentación y el orden que una herramienta puede imponer. Eso no se reabre aquí ni en el review. Lo que sigue es criterio de construcción. El implementer lo aplica mientras escribe. El revisor lo cita en el diff cuando el código lo rompe. No es un gate nuevo ni un linter distinto del que el stack ya corre.

El layout, el comentario que explica el cómo y el carácter del oficio siguen en los capítulos 31 a 34 (skill `code-complete-codigo-legible`).

Lo que esta skill no cubre, y quién es el dueño:

- El diseño de la clase y de la rutina, la barricada y el pseudocódigo (capítulos 5 a 9): skill `code-complete-diseno-y-rutinas`.
- El layout, el comentario y los hábitos del oficio (capítulos 31 a 35): skill `code-complete-codigo-legible`.
- La lista de tests, el test del extremo y la depuración (capítulos 20, 22 y 23): skill `code-complete-pruebas-y-depuracion`.
- El paso Refactor y el AC de rendimiento (capítulos 24 a 26): skill `code-complete-refactor-y-rendimiento`.
- La lectura del diff como revisor (capítulo 21): skill `code-complete-revision`.

Otras referencias del arnés siguen dueñas de su tema. Esta skill no las reescribe.

| Tema | Dueño | Qué aporta McConnell aquí |
| --- | --- | --- |
| Módulos, complejidad, design it twice | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) | El tope de McCabe queda en conflicto con el módulo profundo. Manda el módulo profundo. |
| Datos, outbox, OCC, expand-contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) | Nada sobre outbox, OCC ni expand-contract. El dinero y el folio se guardan en un tipo exacto. |
| Fronteras de servicio | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) | La barricada del capítulo 8 (skill `code-complete-diseno-y-rutinas`) es el puerto del stack. El borde convierte el tipo una vez. |
| Patrones y dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) | Una tabla de búsqueda puede ser más simple que una jerarquía. El value object se extrae en el sombrero de refactor. |
| Costuras, `F-n`, TDD, pair | [`vertical-slice.md`](../../references/vertical-slice.md) | El test de la costura demuestra el orden observable y el extremo que el AC nombra. No lo sustituye una bandera en el código. |
| Algoritmos y costo | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md) | Nada. Cuando la estructura o la tabla cambian el orden de magnitud, manda CLRS. |

## Reglas del paso

1. Inicializa cada variable en su declaración, con el valor que el camino va a usar, y declárala inmutable si no vuelve a cambiar. No cuentes con el cero del lenguaje si el cero no es el significado. (cap. 10)
2. Da a cada variable un solo propósito y el alcance más corto que el uso permite. Deja juntas sus referencias. No le supongas una duración que no tiene. (cap. 10)
3. Nombra para quien lee: nombre específico y del problema, opuestos del idioma en pareja, booleano en positivo, como pregunta o estado. No uses `flag`. (cap. 11)
4. Sigue la convención de nombres del stack. No instales prefijos húngaros ni un diccionario de abreviaturas. (cap. 11)
5. Guarda el dinero, el folio y la tasa en unidades enteras menores o en el decimal del stack. No compares flotantes con `==`. Piensa el divisor cero y el desborde, también el del resultado intermedio. (cap. 12)
6. Usa un enumerado o un tipo del dominio para el estado y para la opción que se pasa como argumento, y una constante con nombre para cada literal de negocio. (cap. 12)
7. No guardes estado de la feature en un global ni en un singleton. El estado vive en el objeto que el puerto ya definió. La configuración entra por la raíz de composición. Quien adquiere un recurso lo libera. (cap. 13)
8. Evita la dependencia de orden si puedes. Si existe, ordena las líneas por ella y deja que el nombre y los parámetros la muestren. El orden observable lo demuestra el test de la costura, no una bandera de "paso ya corrido". (cap. 14)
9. Escribe el camino normal primero y en el `if`. Deja el `else` para lo que se sale de eso. (cap. 15)
10. Atrapa el caso no previsto en el `default` o en el último `else` y trátalo según la estrategia de errores. No lo tragues, y no metas ahí un caso legítimo. (cap. 15)
11. Recorre la colección con el iterador del lenguaje. Haz que el bucle termine también con cero y con un elemento. No alteres el índice dentro del cuerpo. Recorre a mano el primero, el del medio y el último antes de tocar un `<`. (cap. 16)
12. Retorna temprano solo si no queda limpieza colgada. Usa recursión solo con una parada clara. No escribas `goto`. (cap. 17)
13. Cambia la cadena de `if` por una tabla o un mapa cuando ya confunde. Deja como `if` el caso corto que el AC describe. Calcula la clave en una sola rutina. (cap. 18)
14. Escribe la expresión booleana en positivo, con la guarda primero. Si no cabe en la cabeza, ponle nombre con una variable o una función booleana. (cap. 19)
15. Trata el número de McCabe como señal, no como tope. No extraigas un método solo para bajar la cuenta. (cap. 19)

## Checklist

Úsala sobre la rutina que acabas de escribir, antes de pasar al siguiente test. El revisor usa las mismas preguntas sobre el diff. Las llaves, la sangría y el orden que el formateador impone no se preguntan aquí.

### Variables (cap. 10)

- [ ] ¿Cada variable nace con el valor que el camino va a usar, en su declaración o pegada a su primer uso?
- [ ] ¿El cero, el nulo o el vacío que el lenguaje pone por omisión es de verdad el significado que quieres?
- [ ] ¿Un contador o un acumulador que se reutiliza vuelve a su valor inicial en cada vuelta y en cada llamada?
- [ ] ¿El dato que viene de fuera ya pasó por la barricada (capítulo 8, skill `code-complete-diseno-y-rutinas`) antes de llegar a esta rutina?
- [ ] ¿El compilador y el linter del stack pasan sin avisos de variable sin usar, sin valor o sombreada?
- [ ] ¿Lo que no cambia después de nacer está declarado inmutable? ¿El constructor deja todos los campos con valor?
- [ ] ¿Cada variable vive en el alcance más chico (el bloque antes que la rutina, la rutina antes que la clase), con sus usos juntos y pocas líneas entre uno y otro?
- [ ] ¿Una variable con vida larga te está diciendo que la rutina hace de más?
- [ ] ¿Cada variable tiene un solo propósito, sin reciclarla a mitad de la rutina?
- [ ] ¿Algún valor especial esconde un segundo significado, como un `-1` que quiere decir "no hay"?
- [ ] ¿Lo que debe sobrevivir a la llamada vive en el objeto que el puerto definió, y no en un estático local? ¿Un campo de un servicio compartido guarda algo que era de una sola petición?
- [ ] ¿Decidiste a conciencia cuándo se ata cada valor: en el código, en la configuración del stack o en ejecución? ¿El valor que el AC fija ya está atado?

### Nombres (cap. 11)

- [ ] Si lees solo el nombre, ¿sabes qué cifra o qué cosa es, sin ir a mirar dónde se asigna?
- [ ] ¿Usa la palabra del dominio que el PRD ya usa, y no la del mecanismo (`lista`, `mapa`, `dto`)?
- [ ] ¿Se entiende sin descifrarlo y se puede decir en voz alta?
- [ ] ¿Un nombre con `num` o `nro` deja claro si es una cantidad o una posición? ¿El calificador (total, promedio, máximo) va siempre en el mismo lugar del nombre?
- [ ] ¿`i`, `j` y `k` aparecen solo en un bucle corto y sin anidar? ¿El bucle con significado nombra lo que recorre?
- [ ] ¿Queda algún `temp`, `aux`, `data` o `x` que pide un nombre de verdad?
- [ ] ¿Cada booleano se lee como pregunta o como estado, en positivo, y queda claro qué significa cuando es verdadero?
- [ ] ¿Los opuestos van en pareja y con la palabra que el idioma ya tiene?
- [ ] ¿Cada estado es un enumerado o una constante con nombre? ¿La constante se llama por lo que representa (`maxReintentos`) y no por su valor (`tres`)?
- [ ] ¿El nombre respeta la convención del stack para local, campo, tipo, constante y enumerado, sin prefijos añadidos?
- [ ] ¿Hay dos nombres que significan casi lo mismo (podrías intercambiarlos y nadie lo notaría), que se distinguen por una letra, un número o una mayúscula, que suenan igual, o que pisan un nombre de la librería?
- [ ] ¿Las abreviaturas son pocas, y cada sigla es la que el PRD ya usa? ¿Los nombres van en un solo idioma natural, el del repo?

### Tipos (cap. 12)

- [ ] ¿Queda algún literal de negocio desnudo, número o cadena? ¿La constante se usa en todos los lugares, y no en unos sí y en otros el literal?
- [ ] ¿Cada división tiene pensado el divisor cero? ¿La división entera entrega lo que el AC promete, con las divisiones al final de la expresión, o pierde un resto que importaba?
- [ ] ¿Un contador, una suma o un producto puede pasar el máximo de su tipo con los datos que el AC admite, aunque sea en un resultado intermedio?
- [ ] ¿Una llamada con varios `true` y `false` seguidos se entiende sin abrir la firma? Si no, cada opción pedía su enumerado.
- [ ] ¿El dinero, el folio y la tasa van en unidades enteras menores o en el decimal del stack, nunca en binario de punto flotante?
- [ ] ¿Ningún flotante se compara con `==`, sino con una tolerancia que tiene nombre? Si la rutina suma magnitudes muy distintas o acumula en un bucle, ¿está decidido quién redondea y dónde?
- [ ] ¿Cada conversión de tipo se ve en el código y ocurre una sola vez, en el borde? ¿Ninguna comparación mezcla tipos?
- [ ] ¿El texto que ve el usuario sale del requisito o del recurso de idioma, y no de un literal suelto?
- [ ] ¿El corte de una subcadena está probado en el extremo: cadena vacía, un carácter, largo exacto, un carácter de varios bytes?
- [ ] ¿Un estado con más de dos valores es un enumerado o un tipo del dominio, y no un booleano ni un `int` comentado? ¿El código trata el valor que no espera, incluido el valor por omisión que nadie asignó?
- [ ] ¿El acceso por índice acierta en el primero y en el último, con los índices en su orden si hay varias dimensiones? ¿O bastaba el iterador?
- [ ] ¿El alias de tipo protege una regla? Si la protege, ¿es un tipo del dominio con su invariante? Si no, ¿basta el tipo del lenguaje?

### Estructuras, referencias y globales (cap. 13)

- [ ] ¿Los datos que viajan juntos van en una estructura o un registro, y no en variables sueltas?
- [ ] ¿El grupo tiene conducta o un invariante? Entonces es un tipo con conducta, no una bolsa de campos públicos.
- [ ] ¿Es un DTO de borde sin invariante? Entonces es el registro del stack, sin métodos "por si acaso".
- [ ] ¿Hay un objeto enorme que se pasa a todas las rutinas y del que cada una usa un pedazo? ¿Una rutina recibe el grupo entero para leer un solo campo?
- [ ] ¿Algún dato es global, estático mutable o singleton sin necesidad? ¿Podía ser local, de la clase o inyectado? ¿Lo pueden tocar dos peticiones a la vez?
- [ ] ¿La configuración de proceso entra por la raíz de composición y queda inmutable después del arranque?
- [ ] ¿Un envoltorio de acceso o un singleton está escondiendo un global? Sigue siendo un global.
- [ ] ¿Las referencias siguen las reglas de propiedad y de nulabilidad del stack, sin aritmética de punteros?
- [ ] ¿Cada referencia que puede venir nula o vacía se comprueba antes de usarla, con el tipo opcional o la comprobación que el lenguaje ofrece?
- [ ] ¿La entrada cuyo tamaño viene de fuera pasa por la barricada antes de llegar a un búfer o a un índice?
- [ ] ¿Quien adquiere un recurso lo libera, en el mismo nivel? ¿Una cadena larga de accesos (`a.b.c.d`) tiene nombre?
- [ ] ¿Hay una conversión forzada de tipo (un cast, un `as`, una aserción) que apaga al compilador? ¿Cada una tiene su razón?

### Orden de las líneas (cap. 14)

- [ ] ¿Podías escribirlo sin que el orden importara?
- [ ] Si dos enunciados dependen del orden, ¿el código deja ver por qué?
- [ ] ¿El nombre de cada rutina dice lo que deja listo para la que sigue? ¿Alguna inicializa a escondidas lo que las demás usan?
- [ ] ¿Lo que un paso produce entra como argumento del siguiente, en vez de viajar por estado compartido?
- [ ] Si la dependencia sigue escondida, ¿hay un comentario que dice el porqué del orden?
- [ ] ¿El orden que el AC promete lo demuestra el test de la costura, sin una bandera que el dominio no pide?
- [ ] ¿La rutina se lee de arriba abajo, sin saltar de un lado a otro?
- [ ] ¿Lo relacionado queda junto, de modo que los grupos de líneas no se solapan?
- [ ] ¿Un grupo independiente, con responsabilidad propia, merece su rutina? ¿Dejaste sin extraer el grupo de tres líneas que solo reenvía?

### Condiciones (cap. 15)

- [ ] Al leer la rutina de arriba abajo, ¿lo primero que encuentras es el negocio, con el caso normal en el `if` y lo raro en el `else`, y no al revés?
- [ ] ¿El `switch` decide sobre el dato real, y no sobre una clave fabricada (la primera letra, un código recortado) que junta entradas distintas?
- [ ] ¿Cada comparación acierta en el borde: `>` o `>=`, `<` o `<=`? ¿El borde que el AC nombra es un caso del test?
- [ ] ¿Pensaste qué pasa cuando la condición no se cumple? Si no hay `else`, ¿es a propósito? Si lo hay, ¿su camino también tiene test?
- [ ] ¿Cada rama hace lo que su condición dice, y no lo de la otra?
- [ ] ¿Una condición complicada tiene nombre, con una función o una variable booleana?
- [ ] ¿La cadena de `if` o los casos están ordenados para leerse: por frecuencia o por el orden del dominio?
- [ ] ¿La cadena cubre todos los casos? ¿El compilador comprueba que no falte ninguno, donde el stack lo ofrece?
- [ ] ¿El `default` o el último `else` atrapa lo no previsto y lo trata según la estrategia de errores, sin tragarlo?
- [ ] ¿El `default` quedó libre de casos legítimos que merecían su propia rama?
- [ ] ¿El constructo es el que toca: `if` para dos caminos, `switch` o `match` para un conjunto cerrado, tabla cuando la cadena confunde?
- [ ] ¿Cada caso hace poco y llama a una rutina si necesita más? ¿Ninguno cae al siguiente sin querer?

### Bucles (cap. 16)

- [ ] ¿Elegiste la clase de bucle por lo que sabes: iterador para recorrer, contado si conoces el número, evaluado cada vuelta si no?
- [ ] ¿Se entra por arriba, con la inicialización justo antes y la cabecera del `for` solo con el control del bucle?
- [ ] ¿Se sabe cuándo termina el bucle leyendo solo su cabecera? ¿Las mismas líneas aparecen antes del bucle y al final del cuerpo?
- [ ] ¿El bucle hace una sola cosa y se ve entero sin desplazar la pantalla?
- [ ] ¿Hay más de tres niveles de bucles, uno dentro de otro?
- [ ] ¿El avance del bucle (el incremento, la lectura del siguiente) está junto, al principio o al final del cuerpo?
- [ ] ¿El índice tiene un nombre con significado, es entero u ordinal, y nadie lo toca dentro del cuerpo? En bucles anidados, ¿cada índice se usa en su nivel y no en el del otro?
- [ ] ¿Recorriste a mano el primero, uno del medio y el último, en vez de tantear `<` y `<=` hasta que el test pasara?
- [ ] ¿El valor que necesitas después del bucle se copió a una variable con nombre, en vez de leer el índice afuera?
- [ ] ¿El bucle termina con cero elementos, con uno y con el máximo? ¿Cero y uno son casos del test cuando el conjunto puede llegar así?
- [ ] ¿La condición de salida se ve? ¿Cada `break` está junto a su causa, son pocos, y sale de donde crees cuando hay un `switch` o un bucle interior? ¿Cada `continue` se lee mejor que el `if` que reemplaza?
- [ ] ¿El tope de seguridad existe solo donde la salida no es obvia y el dominio puede no avanzar? ¿Hay un `for` sin fin dentro de un caso de uso?

### Salidas, recursión y goto (cap. 17)

- [ ] ¿Cada retorno temprano hace más fácil leer el camino normal?
- [ ] ¿Los retornos son pocos, con las guardas arriba, antes del trabajo, y no repartidos por la rutina?
- [ ] ¿Algún retorno a mitad deja un recurso abierto? ¿La limpieza va en el mecanismo del lenguaje (`defer`, `using`, `finally`)?
- [ ] ¿La recursión es la forma más clara, o el iterador del stack o un bucle lo dicen mejor?
- [ ] ¿Hay un caso que para, y siempre llega? ¿El test lo cubre?
- [ ] Si el dato puede tener un ciclo, ¿hay un tope o un conjunto de visitados que sobrevive de una llamada a la siguiente (un parámetro o un campo, no un local)?
- [ ] ¿La profundidad cabe en la pila con el tamaño de entrada que el AC admite?
- [ ] ¿La recursión se queda en una sola rutina, sin una cadena en la que A llama a B y B vuelve a A?
- [ ] ¿Hay un `goto` o un salto con etiqueta en el diff? Se reescribe con la estructura del lenguaje.

### Tablas (cap. 18)

- [ ] ¿La cadena de `if` o el `case` solo elige un valor o una acción según una clave? ¿Una tabla o un mapa lo dirían mejor?
- [ ] ¿Hay una jerarquía de subclases que existe solo para devolver un valor distinto por tipo?
- [ ] ¿El `if` corto que el AC describe se quedó como `if`, sin tabla prematura?
- [ ] ¿Sabes qué acceso usa la tabla: directo, por índice o por escalones?
- [ ] ¿El cálculo de la clave está en una sola rutina, y no repetido en cada consulta?
- [ ] ¿La tabla repite entradas para que la clave sirva directa? ¿Las repetidas dicen todas lo mismo?
- [ ] En una tabla por escalones, ¿probaste el valor que cae justo en el límite de un rango y el que pasa del último?
- [ ] ¿Decidiste qué guarda la tabla: un valor, una acción o las dos?
- [ ] ¿La clave que no está en la tabla tiene un trato definido, y no un valor por omisión silencioso?
- [ ] Si el negocio cambia esos valores sin desplegar, ¿la tabla vive fuera del código porque el spec lo pide, y no "por si acaso"?
- [ ] ¿La tabla ya es un algoritmo con costo (búsqueda, orden)? Entonces manda CLRS.

### Complejidad del flujo (cap. 19)

- [ ] ¿Las expresiones usan `true` y `false`, y no `1` y `0`? ¿Ningún booleano se compara con `== true`, y cada número, cadena o referencia se compara con su valor, en vez de apoyarse en la veracidad implícita del lenguaje?
- [ ] ¿La guarda va primero en la condición (el divisor distinto de cero, la referencia no nula, el índice dentro del rango)? ¿Algún operador evalúa los dos lados aunque el primero ya decidió?
- [ ] ¿Cada expresión booleana está en positivo? ¿Las negaciones encadenadas pasaron por De Morgan?
- [ ] ¿La expresión que no cabe en la cabeza tiene nombre, o es una tabla?
- [ ] ¿Los paréntesis muestran la agrupación sin obligar a recordar la precedencia?
- [ ] ¿La prueba de rango se lee en el orden de la recta numérica, como `minimo <= x && x <= maximo`?
- [ ] ¿La igualdad compara valor y no identidad, donde el lenguaje distingue las dos?
- [ ] ¿Queda un bloque vacío o un enunciado nulo? Se borra o se explica.
- [ ] ¿El anidamiento hondo (más de tres niveles es la señal) se resolvió con retorno temprano, camino normal al frente, cadena `else if`, tabla o una extracción con responsabilidad propia, y no con migajas?
- [ ] ¿La rutina pasa de 10 puntos de decisión? ¿Además hace dos cosas? Si es un `case` largo con una sola responsabilidad, se queda.
- [ ] ¿Extrajiste algo solo para que el número baje? Se deshace.
- [ ] ¿Miraste las otras señales: datos que la rutina toca, niveles de anidamiento, líneas, tramo y vida de cada variable, entradas y salidas?

## Capítulo 10 — Cada variable, un propósito

La construcción rellena huecos chicos del requisito y de la arquitectura. Este capítulo es ese relleno: cómo se usa el dato. "Variable" incluye el objeto y el tipo de lenguaje. El repertorio de tipos es el del stack, más CLRS cuando la estructura cambia el orden de magnitud.

* Se inicializa en la declaración, con el valor que el camino va a usar. Un dato sin valor inicial es una fuente típica de error. No se cuenta con que el lenguaje ponga cero si el cero no es el significado.
* El alcance es el más corto que el uso permite: el bloque, la rutina, la clase. Las referencias a la misma variable quedan juntas. El tramo (líneas entre dos usos) y la vida (de la primera referencia a la última) se mantienen cortos. Una vida larga es el síntoma de que la rutina está haciendo de más, y enlaza con el corte del capítulo 7 (skill `code-complete-diseno-y-rutinas`).
* Una variable, un solo propósito. Reciclar `total` para otra suma a mitad de la rutina miente el nombre.
* Lo que debe sobrevivir a la llamada no se esconde en un estático local. Eso es un global disfrazado. El estado de la feature vive en el objeto que el puerto ya definió.
* Atar temprano simplifica. Atar tarde flexibiliza. La elección es consciente, la misma del capítulo 5 (skill `code-complete-diseno-y-rutinas`). Un valor que el AC fija se ata en el código o en la configuración del stack, no se deja para "ver luego".

### Inmutable, completo y sin valor viejo

Un valor inicial inesperado tiene tres orígenes: nunca se asignó, quedó viejo o se asignó a medias. Cada uno tiene su remedio.

* Lo que no cambia después de nacer se declara inmutable con lo que el stack ofrece: `const`, `final`, `readonly`, `val`, `let` sin `mut`. Vale para la constante de clase, para el local y para el parámetro de entrada. Un parámetro de entrada no se reasigna ni se muta.
* El constructor deja todos los campos con valor. Un objeto a medio inicializar es una variable sin valor con otro nombre.
* El contador y el acumulador se inicializan justo antes del bucle que los usa, no al principio de la rutina. El día que ese bucle queda dentro de otro, la inicialización lejana corre una sola vez y el valor viejo se cuela en la segunda vuelta.
* Una variable declarada que nadie usa se borra. Card, Church y Agresti (1986) vieron más fallos en el código con variables sin referencias. El aviso del compilador o del linter no se silencia.
* En un lenguaje donde asignar crea la variable (Python), un nombre mal tecleado crea otra sin avisar. El linter y el chequeo de tipos del stack lo cazan. Corren con sus avisos encendidos.

### Duración y momento de atar

Un dato dura lo que dura su bloque, su objeto, el proceso o el almacenamiento. El error es suponerle una duración que no tiene.

* No se supone que una variable conserva su valor de una llamada a la siguiente, salvo que el lenguaje lo garantice.
* Tampoco se supone que muere con la petición. Un campo de un servicio que el contenedor comparte entre peticiones (alcance singleton) sigue vivo cuando la petición terminó. Lo que es de una petición viaja por parámetro o vive en un objeto de esa petición.
* El dato que aparece usado sin una inicialización cerca se mira con sospecha.

Atar más tarde tiene grados: el literal, la constante con nombre, el valor leído al arrancar, el valor leído al crear el objeto, el valor leído en cada uso. Del literal a la constante se gana legibilidad sin pagar nada. De ahí en adelante, cada grado agrega código y caminos que fallan. Se pone la flexibilidad que el requisito pide, no más.

### La visibilidad se abre, no se cierra

Se empieza por la visibilidad más restringida: el bucle, la rutina, lo privado de la clase. Se amplía solo cuando un uso real lo pide. Ampliar es un cambio chico. Reducir obliga a revisar a todos los que ya dependen del dato, y casi nunca se hace.

### El control sigue la forma del dato

Datos que se usan en un orden piden enunciados en secuencia. Un dato que es una cosa o la otra pide un `if` o un `match`. Un dato repetido pide un bucle. Cuando el control no se parece al dato que procesa, se mira de nuevo: suele sobrar una estructura o faltar otra.

## Capítulo 11 — El nombre es la variable

El nombre y el dato son la misma cosa para quien lee. El ejemplo malo del capítulo (`x`, `xx`, `xxx`, `fido`) no deja saber cuál cifra es la factura de las compras nuevas. El nombre específico sí.

Gorla, Benander y Benander (1990) vieron menos esfuerzo de depuración con nombres que promediaban 10 a 16 caracteres. De 8 a 20 salía casi igual. Eso no es un largo obligatorio. Si el diff está lleno de nombres de una o dos letras, se mira si dicen lo que son. `i`, `j` y `k` se reservan al índice de un bucle corto. Un bucle con significado lleva el nombre de lo que recorre.

* El nombre sirve para una sola cosa. Si vale para dos, está flojo.
* Los opuestos se usan en pareja y con la palabra que el idioma ya tiene: abrir/cerrar, primero/último, mínimo/máximo, origen/destino, anterior/nuevo. Una pareja inventada se olvida.
* Un booleano se lee como pregunta o como estado: `encontrado`, `listo`, `tieneSaldo`. `flag` no dice nada. `status` y `sourceFile` tampoco son booleanos.
* Un estado es un enumerado o una constante con nombre. `statusFlag = 0x80` obliga a recordar una tabla que el código no muestra.
* Se evitan nombres que mienten, que significan casi lo mismo, que se distinguen por una letra, que suenan igual, que meten un número para diferenciarlos, que están mal escritos a propósito, o que pisan un nombre de la librería.
* Se abrevia poco. Con los lenguajes de ahora casi nunca hace falta. Si un dominio usa una sigla, es la sigla que el PRD ya usa, no un diccionario paralelo.

La convención distingue local, campo y global, y distingue tipo, constante, enumerado y variable. El capítulo ofrece prefijos estandarizados (la notación húngara y los `ps` / `ach` del C). En estos stacks gana el idioma del repo: exportación de Go, tipos de Rust, Pascal público de C#, el nombre de dominio de Angular. No se instala un esquema de prefijos encima del formateador.

El código se lee muchas más veces de las que se escribe. El nombre favorece a quien lee. Eso ya lo decía el capítulo 6 (skill `code-complete-diseno-y-rutinas`).

### Cómo se encuentra el nombre

* Se dice con palabras qué representa la variable. Esa frase, recortada, suele ser el nombre.
* El nombre habla del problema, no de la solución: `saldoVencido`, no `registroEntrada`. Un nombre que menciona el mecanismo (`lista`, `dto`, `valorCalculado`) dice el cómo.
* El largo sigue al alcance. Un nombre corto avisa que la variable vive pocas líneas. La que vive mucho, o se usa poco, lleva el nombre más largo.
* El calificador de un valor calculado (total, promedio, máximo, mínimo) va siempre en el mismo lugar del nombre. El libro lo pone al final, para que primero se lea qué se mide. Con los dos órdenes en el mismo repo, `totalVentas` y `ventasTotal` parecen dos cifras.
* `num` y `nro` son ambiguos: cantidad o posición. Se escribe la palabra que lo dice: `cantidadClientes` o `indiceCliente`.
* El nombre de un límite dice si el extremo entra. `ultimo` es un elemento válido. `limite` ya no lo es. Esa distinción previene el off-by-one del capítulo 16.
* Un booleano se nombra en positivo. `noEncontrado` negado obliga a leer dos negaciones.
* `temp` y `aux` avisan que todavía no está claro qué guarda la variable. Se nombra por lo que guarda.

### Nombres que se confunden entre sí

* Si al intercambiar dos nombres el código se leería igual de bien, ninguno distingue nada. Se renombran los dos.
* Dos nombres no se distinguen solo por mayúsculas, ni por un carácter que se confunde con otro (`l` y `1`, `O` y `0`).
* Los nombres del repo van en un solo idioma natural, el que el repo ya usa. No hay dos palabras de dos idiomas para el mismo concepto.

## Capítulo 12 — El tipo que el problema pide

Cada tipo tiene sus fallos propios. El checklist reemplaza la memoria.

| Tipo | Qué se cuida | En el arnés |
| --- | --- | --- |
| Entero | `7/10` es 0, no 0,7. El desborde de 32 bits existe. | La división que el AC promete se hace en el tipo que conserva el resto. Un contador que puede pasar el máximo usa el ancho del stack. |
| Flotante | `0,1` sumado diez veces casi nunca es `1,0`. `1.000.000 + 0,1` puede perder el `0,1`. No se comparan con `==`. | Dinero, folio, tasa que alguien va a creer: unidades enteras menores o el decimal del stack. El binario de punto flotante no cierra una cuenta. |
| Mezcla | Comparar flotante con entero promociona y miente. | El borde convierte una vez, capítulo 8 (skill `code-complete-diseno-y-rutinas`). Adentro el tipo ya es el del dominio. |
| Carácter y cadena | Literales mágicos (`"A"`, un título de programa). Índices que se salen. En C, el puntero a cadena. | El texto de usuario sale del requisito o del recurso de idioma. El corte de una subcadena se prueba en el extremo. |
| Booleano | `0` y `1` como verdad. | `true` y `false` del lenguaje. La expresión se lee sola. |
| Enumerado | Un entero con significado escondido. | El estado de un caso de uso es un tipo del dominio, no un `int` comentado. |
| Constante con nombre | El literal `100` o `47524` en medio del código. | El `0` y el `1` de un índice pueden quedar. Cualquier otro literal de negocio tiene nombre. |
| Arreglo | El primero y el último, el off-by-one. | El iterador del lenguaje recorre la colección. El índice a mano se reserva al caso que el AC mide. |

Crear un alias de tipo documenta y localiza el cambio. Si el alias no tiene invariante, se pregunta si basta el tipo del lenguaje. Si el alias protege una regla (un identificador, un importe, un periodo), es un tipo del dominio: el value object que el sombrero de refactor ya extrae ante *primitive obsession*. No se crea una clase por cada alias.

El tipo propio se llama por lo que representa en el dominio (`Importe`, `Periodo`), no por su representación (`EnteroLargo`). No recibe el nombre de un tipo que el lenguaje ya tiene.

### Aritmética que falla callada

* Cada división tiene pensado el divisor cero.
* En enteros el orden cambia el resultado: `(3 / 4) * 100` da 0 y `(3 * 100) / 4` da 75. Las divisiones van al final de la expresión.
* El desborde también ocurre en un resultado intermedio. El resultado final cabe y el producto de camino no. Se piensa el mayor valor que cada término puede tomar con los datos que el AC admite, y con los que llegarán cuando el sistema crezca.
* Dos flotantes legítimos (una medida, una estadística) se comparan con una tolerancia, en una función con nombre. Una tolerancia fija no sirve si las magnitudes varían mucho: se calcula según el tamaño de lo que se compara.
* Sumar magnitudes muy distintas pierde la chica. Si hay que sumarlas, se suma de la menor a la mayor. Eso reduce el error. No lo elimina.
* La conversión de tipo se escribe. La que el lenguaje hace sola en una expresión mixta es un aviso del compilador, y el aviso se arregla.

### Texto, estados y constantes

* Adentro el texto va en una sola codificación y en un solo tipo de cadena. La conversión ocurre pegada a la entrada y a la salida. Si el PRD pide más de un idioma, dónde viven los textos se decide en el spec, antes del primer literal.
* Una llamada con una fila de `true` y `false` no se entiende sin abrir la firma. Cada opción es un enumerado con nombre.
* Un booleano que mañana tendrá un tercer valor nace como enumerado: un `aprobado` que un día necesita `pendiente`.
* El enumerado deja al compilador rechazar el valor de otro conjunto. La constante suelta no puede.
* Donde el lenguaje le da al enumerado un valor por omisión (el valor cero de Go), ese valor significa "sin asignar" y no es un estado legítimo. Así un dato que nadie inicializó no pasa por válido.
* La constante se usa en todos los lugares. Con la constante en un sitio y el literal en otro, el próximo cambio queda a medias.

## Capítulo 13 — Estructuras, punteros y globales

Una estructura agrupa datos que viajan juntos. Cambiar un campo se ve en quien usa el grupo, no en cada variable suelta que casualmente se llamaba `title`. En Java y C++ una clase de solo datos públicos es una estructura con otro nombre.

Se prefiere la clase cuando hay conducta o un secreto. Un DTO de borde, sin invariante, puede ser el registro o la estructura del stack. Meterle métodos "por si acaso" es la clase que el capítulo 6 (skill `code-complete-diseno-y-rutinas`) manda evitar cuando solo tiene datos.

El puntero es de las zonas más defectuosas. Muchos fallos de seguridad, en especial el desborde de búfer, salen de un puntero mal usado (Howard y LeBlanc 2003). Java, C# y Visual Basic del libro ya no ofrecen el tipo. Go y Rust lo tienen con otras reglas, y esas reglas las dice el stack. No se adopta aritmética de punteros, ni marcas manuales en el bloque, ni un preprocesador de depuración de punteros. La propiedad del dato es la del lenguaje. El desborde de entrada sigue siendo la barricada del capítulo 8 (skill `code-complete-diseno-y-rutinas`).

El global se evita. No solo porque es peligroso: porque hay algo mejor. Un dato de proceso que de verdad es uno (la configuración leída al arrancar) entra por la raíz de composición, inmutable después del arranque. Esconder un global detrás de rutinas de acceso, o detrás de un singleton, sigue siendo un global: todo el programa queda acoplado a ese lugar. El capítulo 6 (skill `code-complete-diseno-y-rutinas`) ya lo decía. El patrón Singleton no se estrena para guardar estado de la feature.

### Lo que viaja en el grupo

Se agrupa lo que el dominio agrupa, no más. Una rutina que usa uno o dos campos recibe esos campos, no el grupo entero: cada rutina conoce solo lo que necesita. El extremo opuesto es el objeto gigante que se pasa a todas partes. Es un global que viaja por parámetro, sin ninguna ventaja del encapsulamiento.

### Lo que queda del puntero en estos stacks

* Quien adquiere un recurso lo libera, en el mismo nivel: la misma rutina, o el constructor y el cierre del mismo objeto. Una rutina que abre y espera que quien llama cierre deja la fuga servida.
* Una cadena larga de accesos (`pedido.cliente.plan.tarifa.neto`) se asigna a una variable con nombre. El lector lee qué es, no cómo se llega.
* Una conversión forzada (un cast, un `as` de TypeScript, una aserción de tipo de Go) apaga la comprobación del compilador. Muchas en un mismo módulo avisan de un hueco de diseño.
* El código que el lenguaje marca como inseguro (`unsafe`) queda aislado en una rutina o en un tipo, no repartido por la feature.

### Por qué el global cuesta

* Efecto lateral: una rutina lo cambia y otra cree que sigue igual.
* Alias: el mismo dato llega por parámetro y por el global, y una escritura cambia los dos.
* Concurrencia: en un servicio, dos peticiones lo leen y lo escriben a la vez.
* Reutilización: la clase que lo usa no se puede llevar a otro lado sin llevárselo.
* Orden de inicialización: un global que depende de otro queda a merced del orden de carga.

El dato que solo pasa de mano en mano por la cadena de llamadas no justifica un global. Se inyecta en quien lo usa.

## Capítulo 14 — El orden de las líneas

La dependencia manda. Leer, calcular, imprimir va en ese orden porque cada paso consume el anterior. Si el nombre y los parámetros no dejan ver la dependencia (`ComputeQuarterly` antes de `ComputeAnnual` sin decirlo), el lector tiene que saber contabilidad para no invertirlos. En código crítico, el libro sugiere una variable de control que falle si el paso anterior no ocurrió. En el arnés esa comprobación es el test de la costura: el AC fija el orden observable. No se añade una bandera de "ya calculé el mes" salvo que el dominio la necesite.

Donde el orden no importa, lo relacionado queda junto. Cajas que se solapan son el síntoma. Un grupo independiente, con una responsabilidad propia, puede ser su rutina. Un grupo de tres líneas que solo reenvía no se extrae: el conflicto de largo del capítulo 7 (skill `code-complete-diseno-y-rutinas`) sigue cerrado.

El código se lee de arriba abajo. Un comentario que existe solo para explicar una dependencia escondida dice el porqué. Si hace falta, la dependencia no está en el nombre.

### Tres intentos, en este orden

Primero se intenta escribir el código sin dependencia de orden. Si no se puede, la dependencia se hace visible con el nombre y con los parámetros. El comentario es el último recurso.

* Una rutina que además inicializa lo que las otras usan esconde la dependencia en su cuerpo. La inicialización va en su propia rutina, con un nombre que dice que va primero.
* Si varias llamadas reciben el mismo dato, el lector sospecha que el orden importa. Si cada una recibe el suyo, ve que no importa.
* Una función que recibe el dato y devuelve el dato actualizado muestra la cadena mejor que una que lo modifica por dentro.

## Capítulo 15 — Condiciones

El camino normal se escribe primero. Los casos raros no lo tapan. El caso normal va en el `if`. El `else` queda para lo que se sale de eso. Poner el error adelante y el éxito en el `else` obliga a leer el fallo para encontrar el negocio.

La igualdad es el off-by-one del condicional. `>` donde iba `>=` falla en el borde. Ese borde es un caso del test de la costura cuando el AC lo nombra.

Cadenas de `if` y `case` se ordenan para que se lean: por frecuencia, por el orden del dominio, o por una tabla si la cadena ya confunde (capítulo 18). El `default`, o el último `else`, atrapa lo que no estaba previsto. En desarrollo hace ruido. En producción sigue la estrategia del capítulo 8 (skill `code-complete-diseno-y-rutinas`). No se traga el caso desconocido.

El constructo se elige. Un `if` de dos caminos no se escribe como `switch` de veinte. Un conjunto cerrado de estados no se escribe como una escalera de `if` que el siguiente estado deja incompleta.

### El else, el default y la clave del switch

* El libro cita un análisis de General Motors (Elshoff 1976): entre el 50 y el 80 por ciento de los `if` debían llevar `else`. No hace falta escribir un `else` vacío. Hace falta haber pensado el caso y, si su ausencia no es obvia, decir por qué no está.
* El camino del `else` se prueba igual que el del `if`. Las dos ramas cruzadas, o la condición al revés, son un error común que el test del camino normal no ve.
* El `default` no se usa para el último caso legítimo que quedaba. Ese caso pierde su etiqueta. El día que aparece un valor nuevo, cae ahí en silencio.
* Casos de igual peso se ordenan alfabética o numéricamente: así se encuentra uno.
* El `switch` decide sobre el dato real. Una clave fabricada para poder usarlo (la primera letra de un comando, un código recortado) hace que entradas distintas caigan en el mismo caso. El `default` ya no detecta la entrada inválida.
* Caer de un caso al siguiente a propósito se comenta. Sin querer es un defecto.

## Capítulo 16 — Bucles

El bucle es de lo más complejo del control. Se elige por flexibilidad y por dónde está la prueba de fin.

| Clase | Cuándo | Prueba |
| --- | --- | --- |
| Contado | Se sabe cuántas veces. Una por empleado, una por ítem. | El índice no se altera dentro. No es flotante. |
| Evaluado cada vuelta | No se sabe el número. Mientras quede saldo, hasta que quien usa sale, hasta un error. | La condición de salida se ve. El cuerpo que está antes de una prueba a mitad se ejecuta al menos una vez. |
| Iterador | Una vez por elemento de una colección. | Es el default al recorrer. El índice a mano pide una razón. |
| Sin fin | Un proceso que vive mientras el servicio vive. | Fuera de una feature de negocio. Un `for` infinito en un caso de uso es un defecto. |

El índice tiene un propósito y un nombre. No se usa fuera del bucle para guardar un resultado: se copia a una variable con el significado. No se cruzan índices de dos bucles anidados.

El bucle termina en todas las condiciones, también en la vacía y en la de un elemento. Esas dos son extremos del AC cuando el conjunto puede llegar vacío. Un contador de seguridad (un tope para no colgarse) solo si la salida no es obvia y el dominio puede no avanzar. Puesto por costumbre, añade un camino más que también falla.

`break` cerca de la condición que lo causa puede leerse mejor que una bandera booleana que simula la salida. Muchos `break` repartidos vuelven opaca la terminación. `continue` es un `if` invertido: si el cuerpo se entiende menos, se escribe el `if`. Entrar al medio del bucle con `goto` es el ejemplo malo del capítulo. Se reescribe con la estructura del lenguaje.

La correspondencia entre bucle y arreglo se mantiene: el mismo rango, el mismo extremo. Un off-by-one aquí es el defecto clásico. El test del extremo lo caza.

### El bucle como caja negra

El control del bucle se lee desde afuera. Quien lee la cabecera sabe cuándo se ejecuta el cuerpo y cuándo termina, sin abrirlo. De ahí salen las demás reglas.

* `for` cuando el control es simple y se arma una vez, arriba. Si hace falta salir por una condición del cuerpo, es un `while`. No se fuerza el índice para terminar.
* La cabecera del `for` lleva solo lo que inicia, prueba y hace avanzar el bucle. Lo demás va en el cuerpo. Tampoco se esconde el trabajo en la condición para dejar el cuerpo vacío.
* Si las mismas líneas aparecen antes del bucle y al final del cuerpo, el bucle pide la prueba en el medio: un solo cuerpo, una salida, las condiciones de salida en un solo lugar. Las líneas duplicadas se desincronizan en el primer cambio.
* Un bucle hace una sola cosa. Dos tareas son dos bucles. Unirlos por rendimiento espera a la medición (skill `code-complete-refactor-y-rendimiento`).
* Un `break` sale de la construcción más interna. Dentro de un `switch` que está dentro de un bucle, en varios de estos lenguajes sale del `switch` y el bucle sigue. Para salir de dos niveles, el bucle se extrae a una rutina y se sale con `return`.
* `continue` sirve arriba del cuerpo, para descartar el elemento que no aplica. A mitad o al final se escribe el `if`.

### Largo, anidamiento y extremos del bucle

* Un bucle se ve entero de una mirada. Más de tres niveles de anidamiento ya no se siguen: el interior pasa a una rutina.
* Un bucle largo lleva una sola salida y una condición inconfundible. Las salidas múltiples son para el bucle corto.
* El índice se declara en la cabecera, para que no exista fuera del bucle.
* Los extremos se recorren a mano: el primero, uno del medio y el último. Un off-by-one no se arregla tanteando operadores hasta que el test pase. Así se llega a una combinación que funciona sin saber por qué, o se cambia un error por otro más fino.
* Un bucle difícil se escribe de adentro hacia afuera: un caso con valores concretos, después el bucle alrededor con esos valores vueltos índice, después el siguiente nivel, y al final las inicializaciones.
* Si el lenguaje opera sobre la colección entera (transformar, filtrar, sumar), no hay índice ni extremo que equivocar.

## Capítulo 17 — Salidas, recursión y goto

Varios `return` ayudan cuando, al saber la respuesta, no queda limpieza pendiente y un solo retorno hundiría el camino normal en anidamiento. En Go el retorno temprano es el idioma. En un lenguaje con `defer` o `using`, la limpieza no se salta. Un retorno a mitad que deja un recurso abierto es el caso que el capítulo pide evitar.

La recursión resuelve bien un conjunto chico de problemas (un árbol, una estructura que se contiene). Para el resto, la iteración se entiende mejor. Tiene que haber un caso que pare. Si ese caso puede no llegar (un grafo con ciclo, una ruta que vuelve a sí misma), hace falta un tope. La recursión cíclica, A llama a B llama a C llama a A, es difícil de ver y se evita. El algoritmo y su costo siguen en CLRS. No se reescribe un recorrido como recursión elegante si el stack ya tiene el iterador, ni se añade un contador ceremonial cuando el caso base es obvio y el test lo cubre.

El `goto` queda como último recurso, en los pocos casos en que el lenguaje no tiene otra salida legible. En estos stacks ese caso casi no aparece. Un `goto` en el diff se mira como defecto salvo que el idioma del stack lo use para un fin ya aceptado, y hoy ninguno de los ocho lo pide.

### Lo que el retorno y la recursión cuestan

* Los retornos son pocos. Quien lee el final de la rutina no sabe que más arriba ya se salió. Las guardas arriba, juntas, son la forma que menos sorprende.
* El tope de una recursión no puede ser un local: se recrea en cada llamada. Viaja como parámetro o vive en el objeto. Su valor sale de la pila disponible, no de un número redondo.
* Un objeto grande declarado como local de una rutina recursiva se multiplica por la profundidad.
* Lo que un bucle simple calcula no se escribe recursivo. Todo lo que hace la recursión se puede hacer con una pila explícita y un bucle. Se miran las dos formas antes de elegir.

## Capítulo 18 — Tablas en vez de lógica enredada

Lo que se elige con una cadena de `if` o con un `case` se puede elegir en una tabla. En lo simple, el `if` es más directo. Cuando la cadena confunde, la tabla es más simple de cambiar y esconde la clasificación en un solo lugar.

Tres accesos: directo (la clave es el índice), por índice (una clave se traduce al índice) y por escalones (rangos: de 0 a 10, de 11 a 50). Hay que decidir qué se guarda: un valor, una acción, o las dos. Una tabla de mensajes o de tarifas que el negocio cambia es dato, no una jerarquía de clases. El capítulo lo dice con claridad: un diseño orientado a objetos no es mejor solo por serlo.

Eso encaja con los dos sombreros. En el sombrero de feature, el `if` corto que el AC describe se queda. Cuando la cadena o la herencia existen para elegir un valor, la tabla o el mapa del lenguaje es el refactor. No se crea una subclase por cada carácter, cada tarifa o cada código de error. El día que la tabla sea un algoritmo con costo (búsqueda, orden), manda CLRS, no este capítulo.

### La clave y los extremos de la tabla

* Si el dato no sirve directo como clave, hay dos salidas. Una es repetir entradas hasta que sirva: la tabla queda simple, pero las entradas repetidas se pueden desincronizar. La otra es transformar el dato en clave: acotarlo entre un mínimo y un máximo, o dividirlo por el ancho del tramo.
* La transformación vive en una sola rutina con nombre. Dos consultas con dos transformaciones distintas son el defecto.
* En la tabla por escalones se cuida el extremo de cada rango (`<` o `<=`) y que el último escalón recoja todo lo que queda.
* Una tabla también describe una forma: los campos de un mensaje y el tipo de cada uno. Cuando el formato cambia más que el código, una rutina general que lee esa descripción reemplaza a una rutina o una subclase por formato.
* Sacar la tabla del código (un archivo, una tabla de la base) es atar más tarde, capítulo 10. Se hace cuando el spec lo pide.

## Capítulo 19 — Complejidad del flujo

La expresión booleana se lee en positivo. `true` y `false`, no `1` y `0`. Un número se compara con su valor. Un booleano no se compara con `== true` si el lenguaje ya lo evalúa. Las negaciones encadenadas se simplifican con De Morgan hasta que la frase dice lo que se quiere, no lo que se descarta. Si la expresión no cabe en la cabeza, una variable booleana con nombre, o una función booleana, le pone el significado. La tabla del capítulo 18 es la otra salida.

El anidamiento hondo se domina sin partir la rutina en migajas: retorno temprano del caso que no aplica, el camino normal al frente, una tabla, o extraer un trozo que ya es una responsabilidad. Un bloque vacío, o un enunciado nulo que parece un error de llave, se borra o se explica. El formateador equilibra las llaves. El revisor no discute el estilo del bloque.

La programación estructurada sigue siendo el cimiento: cualquier flujo se arma con secuencia, selección e iteración. Las salidas del capítulo 17 se suman con cuidado. No reemplazan el cimiento.

La complejidad de McCabe cuenta puntos de decisión: se empieza en 1 y se suma cada `if`, `while`, `for`, `and`, `or` y cada caso de un `case`. Guía del capítulo:

| Puntos | Qué hacer |
| --- | --- |
| 0 a 5 | La rutina está holgada. |
| 6 a 10 | Se piensa cómo simplificar. |
| Más de 10 | Señal de partir. El propio texto dice que no es un límite absoluto: un `case` largo puede pasar de 10 y partirlo sería peor. |

Mover decisiones a otra rutina no baja la complejidad del programa. Baja la que alguien tiene en la cabeza a la vez. Partir solo para que el número caiga, dejando un método de tres líneas, choca con el módulo profundo. Gana el criterio ya cerrado en el capítulo 7 (skill `code-complete-diseno-y-rutinas`): una responsabilidad, un nivel de abstracción. El número de McCabe es una señal para el revisor, igual que el fan-out de siete. No es un gate ni un tope que el implementer persiga.

Otras señales del mismo capítulo, ya usadas antes: datos que la rutina toca, niveles de anidamiento, líneas, tramo y vida de cada variable, entradas y salidas.

### Cómo se evalúa la condición

* El orden de los operandos importa. La guarda va primero: el divisor distinto de cero antes de dividir, la referencia no nula antes de usarla, el índice dentro del rango antes de indexar.
* Eso solo protege con los operadores de cortocircuito. Los que evalúan siempre los dos lados (el `&` y el `|` sobre booleanos en Java y en C#) no protegen.
* Si la dependencia entre las dos partes no salta a la vista, se anidan dos `if` en vez de confiar en el orden de evaluación.
* Los paréntesis muestran la agrupación. No se le pide al lector que recuerde la precedencia.
* La prueba de rango se escribe en el orden de la recta numérica: el mínimo a la izquierda, el valor al medio, el máximo a la derecha.
* La referencia se compara con nulo de forma explícita, igual que el número con su valor. Donde el lenguaje distingue igualdad de valor e identidad, se usa la de valor.
* Positivo y camino normal chocan a veces: el caso normal es justo el negado. Se elige lo que deja más claro el camino normal. Muchas veces basta renombrar la variable al sentido opuesto.

### Anidamiento: la señal y dos salidas más

* Pocos lectores siguen más de tres niveles de `if` anidados. Tres es la señal, no un tope.
* Los `if` anidados se aplanan en una cadena `else if` cuando las pruebas de adentro repiten las de afuera.
* Parte de la condición se vuelve a probar en un segundo `if`, en vez de anidarlo. Eso cambia anidamiento por una condición más larga. No es gratis.
* El despacho polimórfico es otra salida cuando cada rama es una variante con conducta propia. Lo decide [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md) en el sombrero de refactor. La tabla del capítulo 18 se considera antes.
* Un anidamiento hondo suele decir más del entendimiento que del problema: cuando se entiende mejor, sale más plano. Dejarlo como está es una decisión con su razón, no un descuido.

## Matriz y conflictos cerrados

### Matriz de las Partes III y IV

| Fase | Criterio |
| --- | --- |
| Implementer, datos | Un propósito por variable. Alcance corto. Inicializada con su significado. Tipo del problema: enumerado para el estado, decimal o entero menor para el dinero, iterador para la colección. |
| Implementer, nombres | Específicos, leíbles, opuestos del idioma. Sin húngaro encima del stack. Sin `flag`, sin literal de negocio desnudo. |
| Implementer, control | Dependencias visibles de arriba abajo. Camino normal en el `if`. Bucle que termina, índice intacto. Tabla cuando la cadena de `if` ya confunde. |
| Implementer, flujo | Retorno temprano si no deja limpieza colgada. Recursión solo con parada clara. Sin `goto`. Sin global de feature. |
| Revisor | Off-by-one, float comparado con `==` en una cifra que se cree, `catch` o `default` que traga, bucle que no termina, nombre que miente, McCabe alto en una rutina que además hace dos cosas. Hallazgo sobre el diff. |
| Layout | Del formateador. Estas partes no lo discuten. |

### Conflictos cerrados

* Prefijos húngaros y diccionario de abreviaturas frente a la convención del stack. Gana el stack. El estudio de 10 a 16 caracteres no fija un largo.
* McCabe por encima de 10 como orden de partir la rutina frente al módulo profundo. El número es señal. No se extrae un método para bajar la cuenta. El `case` largo puede quedarse.
* Estructura de solo datos frente a "siempre una clase". El DTO de borde puede ser un registro. El dominio con invariante es un tipo con conducta.
* Rutinas de acceso o singleton que envuelven un global frente al estado inyectado en la raíz de composición. El envoltorio sigue siendo global. No se adopta.
* Variable de control para dependencias secuenciales frente al test de la costura. El AC demuestra el orden. La bandera de "paso ya corrido" no se añade por el capítulo.
* Contador de seguridad en toda recursión o todo bucle frente al caso base ya obvio y probado. El tope entra cuando la parada puede no llegar.
* Global para ahorrarse el dato que pasa de mano en mano, o el parámetro que se repite en muchas firmas, frente al estado inyectado. El libro lo cuenta entre los usos disciplinados del global. Gana la inyección: el dato entra en quien lo usa.
