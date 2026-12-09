---
name: pragmatic-programmer-codigo-y-pruebas
description: "Usar en harness-flow al implementar, mientras escribes el codigo y sus tests y cuando un test no pasa: no programar por coincidencia, estimar el orden del algoritmo, refactorizar pronto, codigo facil de probar, codigo generado que entiendes, depurar sin panico y probar sin piedad. The Pragmatic Programmer, secciones 18, 31 a 35 y 43."
---

# Mientras codificas: intención, pruebas y depuración (The Pragmatic Programmer, secciones 18, 31 a 35 y 43)

Esta skill decide cómo trabaja el implementer mientras codifica: que cada línea tenga una razón, que el código nazca fácil de probar, que el código generado se entienda antes de entregarlo y qué se hace cuando un test no pasa. Se usa en el rol implementer de harness-flow, dentro del ciclo Red, Green, Refactor. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el rol implementer, cuando estás por hacer una de estas cosas:

- Escribir el código que pone en verde un test de la lista.
- Aceptar un verde al que llegaste probando variantes.
- Escribir un bucle o una recursión sobre una colección cuyo tamaño decide un dato externo.
- Entrar al paso Refactor, o ver un olor que no vas a arreglar ahora.
- Aceptar código de una plantilla, un generador, un scaffold, un fragmento pegado o un subagente.
- Buscar la causa de un test que no pasa, o trabajar una ficha `--kind bug`.
- Dar por terminado un AC.

Qué no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Casos de prueba (nominal, borde, dato sucio, valor esperado) y depuración por hipótesis | Skill `code-complete-pruebas-y-depuracion`. Aquí solo va lo que este libro agrega. |
| Refactor sin romper, nivel del refactor y medir antes de afinar | Skill `code-complete-refactor-y-rendimiento`. |
| Catálogo de olores, técnicas de refactoring y dos sombreros | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md). |
| Orden de magnitud, estructuras de datos, cuadrático oculto y N+1 | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md). |
| Costuras, lista de tests, ciclo TDD y las 5 paradas | [`vertical-slice.md`](../../references/vertical-slice.md). |
| API vigente de una librería o framework | [`context7-documentacion-oficial.md`](../../references/context7-documentacion-oficial.md). |
| Contratos, aserciones, errores y recursos (secciones 21 a 25) | Skill `pragmatic-programmer-paranoia`. |
| DRY, ortogonalidad y desacoplamiento (secciones 7, 8 y 26 a 30) | Skill `pragmatic-programmer-diseno-flexible`. |
| Generadores de código propios, automatización y entrega (secciones 20, 42 y 44) | Skill `pragmatic-programmer-automatizacion-y-entrega`. |
| Lectura del diff por el revisor | Skill `pragmatic-programmer-revision`. |

## Reglas del paso

1. Ante un rojo inesperado, deja de escribir: lee el fallo entero y di qué ves antes de cambiar una línea. (sec. 18)
2. No gastes el paso en buscar culpable: si el defecto está en tu feature lo arreglas, y si está fuera lo anotas como hallazgo. (sec. 18)
3. Deja el bug en un solo comando que lo muestra: el test rojo de la costura. (sec. 18)
4. Sospecha primero de tu código y de tu último cambio. Culpa a la librería, a la base o al sistema solo con un caso mínimo que lo demuestre. (sec. 18)
5. Si el fallo te sorprende, una suposición tuya es falsa: demuéstrala con un test sobre el caso que falló. (sec. 18)
6. No des por bueno un verde que no sabes explicar: quita lo que agregaste probando y deja solo lo que el test exige. (sec. 31)
7. Apóyate solo en el comportamiento documentado de lo que llamas, y deja cada suposición propia en un test o en una aserción. (sec. 31)
8. Estima el orden de cada bucle y de cada recursión que escribes, en tiempo y en memoria, contra el tamaño que el AC declara. (sec. 32)
9. Contrasta la estimación con una medición solo cuando un AC nombra el presupuesto. Sin él, corrige el orden y no afines. (sec. 32)
10. Refactoriza en el ciclo en que viste el problema, en su commit. Lo que no cabe en la feature se anota como hallazgo en ese momento. (sec. 33)
11. Si el código cuesta probarlo por la costura, es una señal de diseño: desacopla dentro de la feature o pregunta. No añadas un mock de la lógica. (sec. 34)
12. Convierte en test de la lista toda comprobación a mano que encontró algo, y vuelve a sellar. (sec. 34)
13. No entregues código generado, por una herramienta o por ti como agente, que no puedes explicar bloque por bloque contra un AC. (sec. 35)
14. Comprueba que cada test puede fallar: si no lo viste en rojo por la razón esperada, rompe el código, míralo fallar y revierte. (sec. 43)
15. Elige los casos por los estados que el dato puede tomar, no por las líneas que recorren. El defecto que escapó se queda con su test en la suite. (sec. 43)

## Checklist

### Depurar con la cabeza fría (sec. 18)

- [ ] ¿Leíste el fallo entero y dijiste qué síntoma ves, antes de cambiar una línea?
- [ ] ¿Tienes el bug en un solo comando, y ese comando es un test de la costura?
- [ ] Si el reporte viene de otra persona, ¿reprodujiste lo que esa persona hizo, con sus datos y en su orden, y no tu versión del caso?
- [ ] ¿Miraste el dato real (el valor, la estructura, la secuencia en el tiempo) en vez de suponerlo?
- [ ] ¿Puedes contar el fallo paso a paso a alguien que no conoce el código? ¿En qué paso tu relato deja de cuadrar?
- [ ] ¿Descartaste tu código y tu último cambio antes de sospechar de la librería, la base o el sistema?
- [ ] ¿Qué dabas por cierto sin haberlo probado? ¿Lo probaste ahora, sobre el caso que falló?
- [ ] ¿Lo que arreglas es la causa, o el sitio donde el síntoma se hizo visible?
- [ ] ¿Por qué no lo atrapó un test antes? ¿Quedó el test que lo atrapa la próxima vez?
- [ ] ¿La misma condición existe en otro sitio? Dentro de la feature, ¿la arreglaste? Fuera, ¿la anotaste como hallazgo?

### Programar con intención (sec. 31)

- [ ] ¿Puedes decir por qué pasa cada test que pasó, y no solo que pasó?
- [ ] ¿Cada línea del cambio responde a un test de la lista? ¿Queda alguna llamada que agregaste probando y nunca quitaste?
- [ ] ¿Lo que usas de una librería o de otro módulo está en su documentación o en su contrato, o solo en lo que viste que devuelve hoy?
- [ ] ¿El código depende de algo del entorno que nadie garantiza: zona horaria, idioma, directorio de trabajo, orden de ejecución de los tests?
- [ ] ¿El test pasa solo, en la suite entera y en otra máquina, o solo en tu sesión?
- [ ] ¿Cada suposición que hiciste quedó en un test, en una aserción o en el micro-reporte del ciclo?
- [ ] ¿Sigues el plan vertical y la lista sellada, o estás cambiando cosas hasta que algo funcione?
- [ ] ¿Empezaste por el test que más duda carga, y no por el más cómodo?
- [ ] ¿Copiaste la forma del código vecino sin saber si sirve para este caso?

### Orden del algoritmo (sec. 32)

- [ ] ¿Cada bucle y cada recursión nueva tiene su orden estimado, aunque sea de cabeza?
- [ ] ¿Sabes qué tamaño puede alcanzar la entrada? ¿Lo acota el AC, o lo decide un dato externo como las filas de un lote?
- [ ] ¿Hay un recorrido dentro de otro, o una búsqueda, una consulta o una llamada remota dentro de un bucle?
- [ ] ¿Estimaste también la memoria y la profundidad de la recursión, no solo el tiempo?
- [ ] Con el tamaño que el AC declara, ¿la versión simple basta?
- [ ] ¿Pensaste en la entrada que degrada el algoritmo: ya ordenada, toda repetida, mucho más grande que la de la prueba?
- [ ] Si un AC nombra un presupuesto, ¿mediste con tres o cuatro tamaños y miraste la forma de la curva?
- [ ] ¿Dejaste sin tocar lo que ninguna medición señala como cuello de botella?

### El refactor no espera (sec. 33)

- [ ] ¿Qué viste en este ciclo que ya no encaja: algo dicho dos veces, dos cosas atadas sin motivo, un nombre o una regla que quedó vieja?
- [ ] ¿Lo arreglaste en el paso Refactor de este ciclo, o lo estás dejando "para el final"?
- [ ] ¿El refactor va solo, en su commit, sin funcionalidad mezclada?
- [ ] ¿La suite estaba verde antes, y la corriste después de cada paso chico?
- [ ] Si el cambio toca una firma, ¿dejaste que el compilador o el grafo te muestren todos los que la llaman?
- [ ] ¿La interfaz es pública, o es un contrato con otro servicio? Entonces, ¿paraste y preguntaste?
- [ ] Lo que no cabe en los archivos de la feature, ¿quedó anotado como hallazgo con el archivo y el motivo?
- [ ] ¿El motivo del refactor es un problema que viste, y no tu preferencia por otra convención?

### Código que se deja probar (sec. 34)

- [ ] ¿Escribiste el test antes y usaste la interfaz como la usará quien la llame? ¿Resultó cómoda?
- [ ] ¿Los casos salen del contrato: lo que rechaza, el borde que acepta y lo que promete para la entrada válida?
- [ ] ¿Al escribir el test viste que el AC admite dos lecturas? Entonces, ¿devolviste la pregunta en vez de elegir una?
- [ ] ¿La lógica se ejecuta por la costura sin levantar la UI, la red ni una base que el caso no necesita?
- [ ] ¿Necesitaste un mock de la lógica para llegar a un caso? Eso señala acoplamiento: ¿revisaste el diseño?
- [ ] ¿El test vive donde las reglas del stack lo ponen y corre con el runner del stack?
- [ ] ¿Cada comprobación a mano que usaste al depurar quedó como test, o la tiraste?
- [ ] ¿Quitaste las trazas temporales y las pausas de depurador antes del commit?
- [ ] ¿El log que dejas tiene formato regular, permite reconstruir el camino y no lleva secretos ni datos personales?

### Código generado (sec. 35)

- [ ] ¿Puedes decir qué hace cada bloque del código que generó una herramienta, una plantilla o un agente?
- [ ] ¿Cada parte del código generado responde a un AC? ¿Borraste lo que el generador trajo y ningún AC pide?
- [ ] ¿Lo habrías escrito así a mano? Si no, ¿sabes por qué el generador lo hace distinto?
- [ ] ¿Las APIs que ese código llama existen en la versión del stack, contrastadas con la documentación vigente y no con la memoria del modelo?
- [ ] ¿Respeta las capas y las reglas del stack, o trae la estructura por defecto del generador?
- [ ] ¿Tiene su test en la costura, visto en rojo, igual que el código escrito a mano?
- [ ] ¿La evidencia cita `archivo:linea` de ese código y dice cómo cumple el AC?
- [ ] Si delegaste en un subagente, ¿leíste su código y contrastaste su informe antes de darlo por bueno?

### Probar para encontrar (sec. 43)

- [ ] ¿Cada test de la lista se vio en rojo por la razón esperada antes de verse en verde?
- [ ] El test que escribiste sobre código que ya existía, ¿falla cuando rompes ese código a propósito?
- [ ] ¿Miraste cuántos casos corrió el comando, y no solo que salió con cero?
- [ ] ¿Elegiste los casos por combinaciones de estado (valores, orden de las llamadas, estado previo) y no para pasar por cada línea?
- [ ] ¿Hay casos con datos de forma real y casos sintéticos hechos para el borde?
- [ ] ¿Probaste qué pasa cuando un recurso falta o falla: la base, la red, el tiempo de espera?
- [ ] ¿El resultado lo decide la máquina, por aserción y código de salida, sin que nadie lea una salida?
- [ ] ¿Corriste la suite antes de cada commit, y `verify` midió los AC en el worktree?
- [ ] ¿Sabes qué AC no midió `verify` porque no declaran comando?
- [ ] ¿El defecto que escapó tiene ya su test en la suite?

## Sección 18 — Depurar con la cabeza fría

Depurar es resolver un problema. El libro pide tratarlo así y sacar de en medio lo que estorba: buscar a quién culpar (tip 24), negar el fallo y apurarse (tip 25). Decir "eso es imposible" no sirve. El fallo está ahí, y lo único imposible es alguna de tus suposiciones. El arreglo apunta a la causa: el síntoma suele verse varios pasos después del defecto.

Antes de buscar hacen falta dos cosas. El código compila sin avisos, para no cazar a mano lo que la herramienta ya encuentra. Y la observación es exacta: un reporte que llega por terceros pierde detalle, y la prueba cómoda del autor no hace lo que hace el usuario.

El método por hipótesis es de la skill `code-complete-pruebas-y-depuracion`. Este libro le agrega técnicas:

* Reproducir con un solo comando. Reducir los pasos obliga a aislar la condición, y a veces eso ya muestra la causa.
* Mirar el dato. Imprimirlo o dibujar la estructura dice más que releer el código.
* Trazar. El depurador muestra el ahora. La traza muestra la secuencia, que es lo que hace falta con concurrencia, eventos y tiempo. Con formato regular, un script la procesa.
* Contarlo en voz alta (el "pato de goma"). Explicar el código paso a paso obliga a decir lo que dabas por hecho.
* Descartar por orden. Primero tu código y tu último cambio. La librería, la base y el sistema fallan mucho menos que el código que los llama (tip 26). Sin punto de partida, se corta por mitades.

Un fallo sorprende cuando toca código que dabas por bueno. Esa confianza es lo que hay que revisar: se demuestra con un test sobre el caso que falló, no con el recuerdo de que antes andaba (tip 27). Después del arreglo quedan cuatro preguntas: por qué no lo atrapó un test, dónde más puede estar, qué acortaría la próxima búsqueda y quién más comparte la suposición falsa.

En el arnés:

| Idea | Pieza del arnés |
| --- | --- |
| Un solo comando que lo muestra | El test rojo de la costura. En una ficha `--kind bug`, además, `## Reproduccion` en `docs/impl-<id>.md` antes de editar código. |
| No apurarse ni parchear a ciegas | Parada 4: a los dos intentos sin verde, volver al último verde y preguntar. |
| Trazas temporales | Son código que ningún AC pide: se quitan antes del commit. El guardrail `no-debugger` bloquea las pausas de depurador. |
| El defecto también está al lado | Dentro de la feature se arregla en la rama. Fuera, `hallazgo.py anotar`. |
| La suposición falsa era compartida | Se propone una lección (`leccion.py`). |
| El fallo aparece al subir una dependencia | Norma `documentacion` del brief: contrastar la API con la documentación vigente antes de culpar a la librería. |

## Sección 31 — Saber por qué funciona

Programar por coincidencia es seguir adelante porque algo funcionó, sin saber por qué. Cuando deja de funcionar tampoco se sabe por qué, y no hay por dónde empezar (tip 44). El libro separa tres fuentes:

* Accidentes de implementación. Te apoyas en lo que una rutina hace hoy con un dato malo, en un borde o en un orden de llamadas que su autor nunca prometió. Cuando la corrigen, se rompe lo tuyo. Entran aquí las llamadas que se sumaron hasta que "salió" y que nadie quitó después.
* Accidentes de contexto. El código supone algo del entorno que nadie garantiza. Ejemplo propio: un test de vencimiento que pasa en tu máquina porque tu zona horaria coincide con la fecha esperada, y falla en UTC.
* Suposiciones implícitas. Creer que una cosa causa otra porque coincidieron una vez. En las pruebas es frecuente: el test pasó, pero por otra razón.

"Funciona, no lo toques" no es un argumento. Puede que solo parezca funcionar, el borde en que te apoyas puede cambiar con la versión siguiente, y cada llamada de sobra es costo y sitio para otro defecto.

Programar con intención se resume en tres hábitos. Saber qué estás haciendo y seguir un plan, sin construir sobre una tecnología o un dominio que no entiendes. Apoyarte solo en lo firme: lo documentado, y las suposiciones escritas y puestas a prueba. Y poner el esfuerzo primero en lo difícil, sin dejar que el código que ya existe decida la forma del que falta.

En el arnés:

* El plan es el `## Plan vertical` del spec y la lista de tests sellada. Lo que ningún test de la lista pide no se escribe (parada 2).
* El "código mínimo que hace pasar el test" es la defensa contra las llamadas de sobra. Si llegaste al verde probando variantes, quítalas una por una.
* Lo documentado se contrasta: la norma `documentacion` manda mirar Context7 o la documentación oficial del stack antes de usar una API.
* Una decisión de diseño que el spec no trae no se resuelve suponiendo: es la parada 1. La decisión menor va en el micro-reporte del ciclo.
* Un verde que no corre ningún caso es la coincidencia más barata: mira cuántos casos corrió el comando.
* El orden de los tests lo decides tú: empieza por el que más duda carga. El test de rechazo de un AC `[negativo]` va antes que su camino feliz.
* Aserciones y contratos para fijar una suposición: skill `pragmatic-programmer-paranoia`.

## Sección 32 — Cuánto crece el costo con la entrada

Casi todo algoritmo recibe una entrada de tamaño variable, y el tiempo o la memoria crecen con ella. No crecen siempre en proporción: unos crecen menos que la entrada y otros mucho más, hasta ser inservibles con un tamaño que la prueba no vio. La notación O dice cómo crece la cota superior y nada más. Descarta constantes y términos menores, y por eso dos algoritmos del mismo orden pueden diferir mucho en la práctica.

El libro propone un hábito, no un análisis formal (tip 45): al escribir un bucle o una recursión, estimar su orden de cabeza y preguntar hasta dónde puede crecer la entrada. Un recorrido es lineal, uno dentro de otro multiplica, descartar la mitad en cada paso es logarítmico y enumerar combinaciones se dispara con entradas de un dígito. Lo mismo vale para la memoria y para la profundidad de la pila. La pregunta que decide es quién fija el tamaño: una cota del problema o un dato de fuera.

La otra mitad es contrastar la estimación (tip 46). Se corre el código con varios tamaños y se mira la forma de la curva. La teoría no lo ve todo: con poco dato casi todo parece lineal, con mucho la máquina se queda sin memoria real, y una entrada ya ordenada puede hundir un algoritmo que con datos al azar iba bien. La estimación se da por buena cuando la confirma el código real con datos de producción.

Tampoco hay que elegir siempre el algoritmo de mejor orden. Con una entrada chica la versión simple rinde igual, se escribe antes y se depura antes. Antes de mejorar algo se confirma que es el cuello de botella.

En el arnés:

| Idea | Pieza del arnés |
| --- | --- |
| Hasta dónde crece la entrada | El AC declara el tamaño o el límite (norma `rendimiento`, parte del spec). Si lo necesitas para decidir y el spec no lo trae, es la parada 1. |
| Estimar el orden al escribir | Norma `rendimiento` del brief: sin consulta ni llamada remota dentro de un bucle, sin búsqueda lineal anidada. El revisor la audita. |
| Qué estructura corresponde a cada tamaño | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md). |
| La entrada que degrada el algoritmo | Es un caso sucio del mismo AC: skill `code-complete-pruebas-y-depuracion`. |
| Medir la curva | Solo con un AC que nombra el presupuesto. Cómo se mide: skill `code-complete-refactor-y-rendimiento`. |
| Corregir un cuadrático o un N+1 | No es afinado. Se corrige al escribir, sin esperar un AC de presupuesto. |

## Sección 33 — El refactor no espera al final

El libro cambia la metáfora. El software no se construye como un edificio, con plano, obra y entrega. Se cuida como un jardín: se planta según un plan, se poda, se mueve y se vigila todo el tiempo. Cambiar código que ya funciona es parte normal del trabajo.

Los motivos que nombra se reducen a dos. El código dice algo dos veces o ata cosas que deberían moverse solas. O dice algo que ya no es cierto, porque el requisito o tu comprensión cambiaron. Mover una función de sitio por rendimiento es el tercero, y en el arnés pide un AC.

La tesis (tip 47) es de calendario: hacerlo en cuanto se ve, y muchas veces. La falta de tiempo no es excusa. El costo crece con cada dependencia nueva que se apoya en el código torcido, y más adelante tampoco habrá tiempo. Lo que no se puede arreglar ahora se anota, se agenda y se avisa a quien usa ese código.

El cómo coincide con el arnés y con la skill `code-complete-refactor-y-rendimiento`: no mezclar refactor con funcionalidad, tener tests antes y avanzar en pasos cortos. El libro agrega tres matices. Refactorizar es rediseñar con cuidado: arrancar mucho código de golpe deja peor que al empezar. Cuando un cambio es incompatible, conviene que el compilador falle en cada cliente viejo, porque así aparecen todos. Y reescribir lo ajeno solo porque prefieres otra convención no es refactor.

En el arnés:

* El momento es el paso Refactor de cada ciclo y el chequeo final, con la suite verde y en un commit `refactor:`. Dentro de los archivos de la feature no se pide permiso.
* "Anotarlo y agendarlo" es `hallazgo.py anotar`, a la feature abierta que cubre ese código o al proyecto. El olor que está fuera de la feature no se abre ahora.
* Qué olor es y qué técnica le toca: [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md).
* El refactor no toca los tests existentes. Si un test tuvo que cambiar, el cambio era de comportamiento.
* La norma `revision` del brief pone el mismo límite que el libro: dejar mejor lo que tocas, sin salir del slice.
* Dejar que el compilador encuentre a los clientes vale dentro de los archivos de la feature. Donde el compilador no alcanza, los encuentran el grafo (`codebase-memory-mcp`) y la suite.
* Un cambio de interfaz pública es la parada 1. Un contrato que otro servicio consume cambia con versión o con Expand-Contract.
* Un refactor amplio es su propio slice (norma `refactor`, parte del spec).

## Sección 34 — La prueba se decide al diseñar

La capacidad de probarse se diseña desde el principio, como un chip que trae sus puntos de prueba. No se agrega al final.

Probar contra el contrato. Lo que una rutina exige y lo que promete dicta los casos: la entrada que debe rechazar, el borde que debe aceptar y el rango válido donde se comprueba lo prometido. El test responde dos preguntas: si el código cumple el contrato, y si el contrato significa lo que creías.

Diseñar para probar (tip 48). El contrato y su test se diseñan juntos. Pensar el test antes hace aparecer bordes que no habrías visto. Escribirlo antes deja usar la interfaz como cliente antes de comprometerte con ella.

El libro pide además cinco cosas. Probar cada pieza aislada, y las de abajo antes que la de arriba, para localizar el fallo. Tener los tests a mano, donde sirven de ejemplo de uso y de regresión. Un arnés de pruebas común, que prepare, seleccione, compruebe y reporte igual para todos. Convertir en test permanente la comprobación improvisada al depurar. Y dejar una ventana para mirar el sistema ya desplegado: logs de formato regular o una vista de estado. Cierra con una tesis cultural (tip 49): los defectos que no busca quien escribe los encuentra quien usa.

En el arnés:

| Idea del libro | En el arnés |
| --- | --- |
| Probar contra el contrato | El contrato visible es el AC y su costura. La entrada que se rechaza es el AC `[negativo]`, y su test va antes del camino feliz. |
| El test dice si el contrato significa lo que creías | Si al escribir el test el AC admite dos lecturas, se devuelve la pregunta. El spec no se reinterpreta. |
| Escribir el test antes | La lista sellada y el Red de cada ciclo. |
| Localizar el fallo | Lo da el ciclo: un test por paso y pasos de unas 50 líneas. El fallo está en lo último que escribiste. |
| Arnés de pruebas común | El runner del stack y las skills de stack que el brief lista. `gate.py verify` corre los comandos de los AC. |
| Comprobación improvisada | Entra a la lista de tests y se vuelve a sellar (`gate.py sellar-tests`). |
| Ventana de diagnóstico | El log sigue las normas `seguridad` (sin secretos ni datos personales) y `servicios` (correlación). Una vista de estado que ningún AC pide no se agrega (parada 2). |
| Cuesta probarlo por la costura | Es señal de acoplamiento: skill `pragmatic-programmer-diseno-flexible`. No se resuelve con un mock de la lógica. |

## Sección 35 — Código generado: si lo entregas, es tuyo

La sección habla de los asistentes de los entornos de desarrollo del año 2000, que generaban el esqueleto de una aplicación con unos clics. Hoy se lee igual para una plantilla de proyecto, el generador de un framework, un scaffold, un fragmento pegado y, sobre todo, el código que escribe un agente de IA. En el arnés quien implementa suele ser un agente: la regla es para ti.

La idea (tip 50): producir mucho código que funciona no te hace dueño de él. Si no entiendes lo que se generó en tu nombre, programas por coincidencia (sección 31). El generador no acompaña lo que generó. Cuando el código no encaja del todo, o el requisito cambia, lo mantiene y lo depura quien lo recibió.

El libro contesta la objeción obvia. Nadie entiende todo lo que usa: el procesador, el sistema, el interior de una librería. La diferencia es la frontera. Una librería queda detrás de una interfaz y se usa por su contrato. El código generado se mezcla línea a línea con el tuyo y pasa a ser tuyo. El libro no está contra los generadores: la sección 20 (skill `pragmatic-programmer-automatizacion-y-entrega`) enseña a escribirlos. Está contra entregar lo que no se entiende.

Criterio para un agente. "Entender" no es que el test pase. Es poder decir, por cada bloque, qué hace, qué AC lo pide y por qué tiene esa forma y no otra. Lo que no puedes explicar se estudia hasta poder explicarlo, o se reemplaza por algo más simple. Lo que ningún AC pide se borra, aunque el generador lo traiga por defecto.

En el arnés:

* La evidencia (`docs/impl-<id>.md`) pide una sección por AC con `archivo:linea`. El código que no puedes atar a un AC no tiene dónde citarse.
* Lo que el generador trae y ningún AC pide es alcance no pedido: parada 2.
* El código generado entra por el mismo ciclo que el escrito a mano: un test en la costura, visto en rojo, antes de aceptarlo.
* Una API que el modelo "recuerda" se contrasta con Context7 o con la documentación oficial del stack antes de usarla (norma `documentacion`). Sin esa consulta, se dice en la evidencia.
* El código generado cumple las reglas del stack que trae el brief, no la estructura por defecto del generador. El esqueleto de `stack.py refactorizar --scaffold` también se lee antes de construir encima.
* `guardrails.py check`, antes del commit, bloquea los comentarios de narración que un agente deja en el código.
* El informe de un subagente es un autoinforme: la sesión principal contrasta su evidencia contra el código antes del review.
* El revisor aislado solo ve el spec y el diff. El código tiene que explicarse sin el historial de tu sesión.

## Sección 43 — Probar para encontrar, no para confirmar

El autor de un código conoce sus puntos débiles y, sin proponérselo, sus pruebas los evitan. El libro pide lo contrario: buscar el defecto ahora, porque cada etapa que sobrevive lo encarece. El tip 62 pide tres cosas a la prueba: que empiece en cuanto hay código, que se repita todo el tiempo y que no dependa de una persona. Un plan de pruebas guardado no encuentra nada. Y "terminado" significa que pasan todas las pruebas que existen, no que dejaste de escribir (tip 63).

Qué probar, agrupado: la pieza y la unión de piezas; que el sistema sirve a lo que el usuario necesita, usabilidad incluida; y cómo se porta fuera de la condición ideal, sin recursos, con errores y bajo carga.

Sobre el cómo, el libro deja tres ideas que no envejecen:

* Los datos. Los reales enseñan qué es "típico", y ahí aparecen los malentendidos del requisito. Los sintéticos dan el volumen, los bordes y las distribuciones que el dato real no trae.
* La lógica sin pantalla. Si la lógica solo se puede ejercitar a través de la interfaz gráfica, el problema es de acoplamiento. Lo que de verdad no se automatiza se interpreta a mano.
* La calidad de la propia prueba. Un test que nunca falló no demuestra nada: se provoca el defecto a propósito y se mira si avisa (tip 64). Y lo que hay que cubrir son los estados que el programa puede tomar, porque las líneas ejecutadas dicen poco (tip 65). Ejemplo propio: un precio con descuento de mayorista y descuento de cupón, cada uno de monto fijo. Dos tests recorren todas las líneas. Solo la combinación de ambos en un pedido chico deja el total en negativo.

El cuándo: de forma automática, también la lectura del resultado, y siempre antes de integrar. La regla que el libro pone primero es la del defecto que escapó (tip 66): se agrega el test que lo atrapa, y desde ahí lo vigila la suite y no una persona.

En el arnés:

| Idea del libro | En el arnés |
| --- | --- |
| Pronto, seguido y sin persona | Red antes del código, la suite en cada ciclo, `gate.py verify` en el worktree y el postmerge medido en la rama destino. |
| Terminado es que pasa todo | `close` aplica las reglas activas (`require_verify_green`, `require_review`). `verify` solo mide los AC con comando y lista los demás como no medidos. |
| El test puede fallar | El Red visto por la razón esperada. Sobre código que ya existía: romperlo, ver el rojo y revertir. Mirar cuántos casos corrió el comando. |
| Estados, no líneas | La cobertura no es gate. Bordes y dato sucio: skill `code-complete-pruebas-y-depuracion`. |
| Recurso que falla | El AC con camino de error dice qué ve el usuario (norma `construccion`). Su test es del mismo AC. |
| Lo que no se automatiza | `[costura: manual]` si el spec lo declara. El agente lo comprueba primero (`comprobacion.py registrar`). |
| Carga y estrés | Solo si un AC nombra el presupuesto. |
| El defecto que escapó | Ficha `--kind bug` con `## Reproduccion`, y el test queda en la suite. Ante un rojo nuevo del postmerge no se baja la aserción que lo detectó. |

## Conflictos cerrados

* Probar cada unidad por separado, y las de abajo antes que la de arriba (sec. 34 y 43), frente al TDD vertical. Gana la costura pública: un test por AC en el nivel práctico más alto, sin test por método privado ni fase de pruebas unitarias previa.
* Arnés de pruebas propio y tests embebidos en el módulo de producción (sec. 34) frente al stack. Gana el stack: sus reglas dicen dónde vive el test y con qué corre, y `gate.py verify` corre los comandos de los AC.
* Ambiente artificial para aislar el módulo (sec. 34) frente a "sin mock de la lógica". Gana el arnés. El adaptador en memoria del stack es el puerto, como ya cerró la skill `code-complete-pruebas-y-depuracion`.
* Herramienta de cobertura como medida de lo probado (sec. 43) frente a "la cobertura no es gate". Gana el arnés. El propio libro prefiere los estados a las líneas: ningún porcentaje entra a `verify` ni al acta.
* Saboteador del proyecto que siembra defectos en una copia del árbol (sec. 43) frente al review con tope de dos rondas. Gana el arnés: cada test lo prueba quien lo escribe, y al revisor no se le pide buscar mutantes nuevos.
* Métricas de código como nota de aprobación (sec. 43) frente al módulo profundo. No son gate: manda [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md).
* Pruebas de carga y de estrés por calendario (sec. 43) frente a medir por feature y por cierre. Gana el arnés: entran si un AC nombra el presupuesto.
* Validación con usuarios y prueba de usabilidad (sec. 43) frente al alcance del implementer. Quedan fuera del paso: el arnés tiene el sí del usuario al spec y los AC `[costura: manual]`.
* "Arregla el código y todo lo que depende de él, ahora" (sec. 33) frente al alcance de la feature. Gana el arnés: dentro de los archivos de la feature, sí. Fuera, hallazgo.
* Romper el build a propósito para encontrar a los clientes viejos (sec. 33) frente a Expand-Contract. En un contrato que otro servicio o una versión desplegada consume, gana Expand-Contract ([`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md)).
* "Todo código se puede reemplazar si dejó de servir" (sec. 31) frente al test sellado y al spec aprobado. Un test existente no se cambia, salta ni borra sin preguntar (parada 3). El spec cambia por enmienda.
* Ventana de diagnóstico embebida, como un servidor de estado o una tecla oculta (sec. 34), frente a YAGNI y a la norma `seguridad`. No se agrega sin un AC. Si un AC la pide, es un endpoint y lleva su AC negativo.
* Insistir hasta encontrar la causa (sec. 18) frente a la parada 4. Gana el arnés: al segundo intento sin verde se vuelve al último verde y se pregunta.
* Queda fuera por edad: el depurador gráfico y el navegador de refactoring que el libro nombra, Perl para procesar logs, `make test`, los tests bajo `#ifdef` o en el `main` de cada clase, y los límites de paleta y resolución de pantalla.
