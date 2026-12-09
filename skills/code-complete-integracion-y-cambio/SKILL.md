---
name: code-complete-integracion-y-cambio
description: "Usar en harness-flow al cerrar una feature (verify, close, postmerge) y al cambiar un requisito o un spec ya aprobado: tamano, control de cambios, integracion incremental y herramientas. Code Complete, capitulos 27 a 30."
---

# Integración y control de cambios (Code Complete, capítulos 27 a 30)

Esta skill decide cómo entra una feature a la rama destino y cómo se cambia un requisito que ya tiene el sí del usuario. Se usa en el cierre del arnés (`gate.py verify`, la base pre-merge medida, `gate.py close` y el postmerge) y al enmendar un spec aprobado. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el cierre de una feature y en el cambio de un spec aprobado. Los disparadores:

* Vas a correr `gate.py verify` y `gate.py close --to <rama>` de una feature.
* Vas a medir la base pre-merge de la rama destino, o a leer el postmerge.
* El postmerge trajo un rojo nuevo, un build roto o un test que desapareció.
* Vas a cambiar un AC de un spec que ya tiene evidencia, review o verify encima.
* Alguien pide cambiar el problema, un objetivo o una decisión del SDD en medio de una feature.
* Una feature no cabe en unos días, o hay que ordenar las candidatas `F-n`.
* Alguien propone un gate, un script o una herramienta nueva para poder cerrar.

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño | Qué queda aquí |
| --- | --- | --- |
| Costuras, `F-n`, `F-1` sin mocks, TDD | [`vertical-slice.md`](../../references/vertical-slice.md) | La integración por feature y la rebanada en T del capítulo 29 son `F-n` y `F-1`. Esta skill no redefine el corte. |
| Design docs, no-objetivos, entrega de 1 a 3 días | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) | El costo de cambiar un requisito tarde. El tamaño de la feature es el de Orosz. |
| Problema, requisitos, arquitectura y presupuesto del rol 0 (capítulos 1 a 4) | skill `code-complete-prerrequisitos` | El control del cambio una vez que el documento está sellado. |
| Depurar el rojo por hipótesis (capítulo 23) | skill `code-complete-pruebas-y-depuracion` | Dónde se busca primero: en lo que acaba de entrar. |
| Leer el diff (capítulo 21) | skill `code-complete-revision` | Que el review se repite después de una enmienda. |
| Mecánica del cierre multi-repo, `--integrated`, tests retirados | [`multirepo.md`](../../references/multirepo.md) | Que cada repo integra en su rama. |
| Destino de un hallazgo y de un rojo tras el merge | [`hallazgos.md`](../../references/hallazgos.md) | Que el rojo se entiende y se corrige antes del cierre siguiente. |

## Reglas del paso

1. Corre `gate.py verify` en el worktree de la feature antes de `close`: es la prueba privada, y sin verde no hay integración. (cap. 29)
2. Mide la base de la rama destino antes del merge: el postmerge necesita saber qué corría antes de que entrara la feature. (cap. 29)
3. Integra una feature por vez, al cerrarla, con `gate.py close` hacia la rama destino: el fallo nuevo está en lo que acaba de entrar o en su junta con lo que ya corría. (cap. 29)
4. Corre `postmerge_medido.py` sobre la rama destino después de cada cierre: es la prueba de humo del conjunto. (cap. 29)
5. Trata un rojo nuevo del postmerge como el build roto: entiéndelo y corrígelo antes de apilar otro cierre encima. (cap. 29)
6. No cierres con un stub, un mock o una parte que no opera en la costura: un hueco que nadie reemplaza no cuenta como integrado. (cap. 29)
7. Respeta el orden de las candidatas como orden de integración, con lo que un `D-n` dejó en duda antes. (cap. 29)
8. En multi-repo, integra cada repo en su rama y apóyate en el contrato del SDD; no levantes todos los servicios en un build común. (cap. 29)
9. Cambia un AC con evidencia encima solo con `gate.py enmienda` y el sí del usuario, y repite después el review y `verify`; no arregles el spec en el diff. (cap. 28)
10. Lleva un cambio de problema, objetivo o decisión de arquitectura a `producto.py aprobar`, con el sí; no reescribas el PRD ni el SDD dentro de la feature. (cap. 28)
11. Mantén cada feature en su worktree y su rama: dos construcciones no editan el mismo árbol. (cap. 28)
12. Integra la copia que pasó `verify`, no otra; si hace falta volver, git tiene la anterior. (cap. 28)
13. Si la feature no cabe en unos días con un plan vertical de hasta cinco pasos, pártela en otra candidata; no la estimes en personas-mes ni des un número de pasillo. (cap. 28)
14. Cuando el sistema crece, sube la formalidad del producto (SDD, enmienda, postmerge); no subas el número de AC de la feature. (cap. 27)
15. Cierra con las herramientas que ya están (git, el build y el test runner del stack, los gates, Context7); no añadas un cron, un gate de cobertura ni un script privado. (cap. 30)

## Checklist

### Tamaño y formalidad (cap. 27)

- [ ] ¿La feature sigue chica, o arrastra trabajo de producto (arquitectura, contratos entre partes, prueba de sistema) que vive en el PRD, el SDD, `close` o el postmerge?
- [ ] ¿Lo que el sistema ganó en tamaño subió la formalidad del producto, y no el número de AC de esta feature?
- [ ] ¿Alguien usó una cifra de proyecto entero (densidad de defectos, líneas por persona-año) para predecir los defectos de la feature o para ponerle un cupo? Si es así, la cifra sale.
- [ ] ¿La feature abrió un presupuesto de arquitectura propio, cuando ese presupuesto se gasta una vez en el rol 0?
- [ ] ¿La coordinación con otro repo pasa por el contrato del SDD, y no por una ronda nueva de todos con todos?
- [ ] ¿Otro leyó el diseño y el diff antes de este cierre?
- [ ] ¿El "cabe en unos días" contó el camino entero (tests de costura, evidencia, review, `verify` y cierre), y no solo escribir el código?
- [ ] ¿Alguna sección del spec o del SDD quedó rellenada con texto genérico, sin una decisión detrás?

### Cambio de un requisito o de un spec aprobado (cap. 28)

- [ ] ¿Qué cambia: el problema, un objetivo o una decisión de arquitectura? Entonces va a `producto.py aprobar`, no a la feature.
- [ ] ¿Cambia un AC que ya tiene evidencia, review o verify? Entonces es una enmienda con `gate.py enmienda`.
- [ ] ¿La propuesta nombra cada AC que cambia, se agrega o se retira, y el usuario dijo que sí a esa propuesta?
- [ ] ¿El diff de código deja el spec como estaba, sin arreglos que nadie aprobó?
- [ ] ¿Los cambios pendientes de la feature van juntos en una propuesta, en vez de entrar de a uno a medida que se le ocurren a alguien?
- [ ] ¿Antes de pedir el sí quedó dicho lo que el cambio cuesta: qué AC se reabren, que el review y `verify` se repiten, y si hace falta otra vuelta del implementer?
- [ ] ¿El review y `verify` se lanzaron después de sellar la enmienda, y no antes?
- [ ] ¿Es la segunda o la tercera enmienda de la misma feature? Tanto cambio avisa que el requisito no estaba listo: muéstraselo al usuario antes de seguir.
- [ ] ¿El control se quedó en lo que ya existe (git, el sello del documento, la enmienda), sin un trámite nuevo que frene el trabajo?
- [ ] ¿Hay un cambio que el usuario aceptó en la conversación y que todavía no pasó por `gate.py enmienda` ni por `producto.py aprobar`?
- [ ] ¿El costo que se le dijo al usuario cuenta la onda completa del cambio (diseño, código, tests y documentos), y no solo la línea que cambia?

### Código, copias y norma (cap. 28)

- [ ] ¿La feature vive en su worktree y su rama, y ninguna otra construcción edita ese árbol?
- [ ] ¿El commit que se integra es el mismo que pasó `verify`, o entró algo después?
- [ ] ¿Está bajo git todo lo que la feature produjo: código, spec, evidencia, migraciones y datos de prueba?
- [ ] ¿Queda algo sin commitear en el worktree o en la rama destino antes de `close`?
- [ ] Si este cierre sale mal, ¿sabes a qué commit de la rama destino se vuelve?
- [ ] ¿Lo cerrado existe en un remoto además de este disco, o el usuario sabe que falta publicarlo?
- [ ] ¿El repo fija lo que hace falta para repetir el build (lockfile y versión del toolchain del stack)?
- [ ] ¿La norma de estilo que se citó es el manifiesto del stack, sin un manual escrito para este producto?
- [ ] ¿El tamaño se corrigió partiendo la feature, sin una libreta de estimados?
- [ ] ¿Lo que se mide sigue siendo el test de la costura, el postmerge y la lección, sin un tablero nuevo de líneas o de defectos?
- [ ] ¿El mensaje de cada commit dice por qué cambió el código?
- [ ] ¿Un clon limpio del remoto compila y pasa sus tests, o el respaldo nunca se probó?

### Atraso y medición (cap. 28)

- [ ] ¿La feature tenía spec aprobado cuando se dijo que cabía en unos días? Lo que no está definido no tiene tamaño.
- [ ] ¿La feature ya pasó de los días que prometía? No esperes recuperarlos más adelante: recorta o parte.
- [ ] ¿El recorte pasó por el usuario, como enmienda o como otra candidata, o se entregó una versión rebajada sin decirlo?
- [ ] ¿Se sumó otro agente u otra mano a un trabajo que no se puede partir en tareas independientes?
- [ ] ¿Quedó dicho lo que `verify` no mide, para que no se descuide por no tener cifra?
- [ ] ¿La medida nueva que alguien propone responde una pregunta con la que alguien va a decidir?
- [ ] ¿Una métrica fuera de lo normal llevó a mirar de nuevo esa rutina, sin tomar la cifra como veredicto?

### Antes de integrar (cap. 29)

- [ ] ¿`gate.py verify` corrió en el worktree de la feature, con cada repo que un AC toca en su rama correcta?
- [ ] ¿El verde cubre todos los AC, o solo los que declaran comando? Di cuáles no se midieron.
- [ ] ¿La base de la rama destino quedó medida y guardada antes del merge?
- [ ] ¿La costura está conectada de verdad, sin stub, sin mock y sin una parte que "operará después"?
- [ ] ¿La interfaz con lo que ya corría (el puerto del stack, el contrato entre repos del SDD) está escrita, y la feature la cumple tal como está?
- [ ] ¿Las candidatas entran en el orden del plan, con lo incierto antes?
- [ ] ¿La feature deja sus tests de costura en el repo, para que la prueba del conjunto crezca con ella?
- [ ] ¿La rama destino tiene un rojo sin resolver de un cierre anterior? Entonces este cierre espera.
- [ ] ¿El apuro hizo saltar `verify`, el review o la base? Con apuro se corren igual.
- [ ] ¿Lo que toca la interfaz difícil del sistema (una API externa, la base de datos, un límite de rendimiento) se probó pronto, o quedó para la última candidata?
- [ ] ¿El worktree lleva abierto más días de los que la feature prometía? El árbol se desalinea: se parte.

### Integrar y leer el postmerge (cap. 29)

- [ ] ¿Entra una sola feature en este cierre?
- [ ] ¿El merge existe en la rama destino, visto en el log, y no solo en el mensaje del script?
- [ ] ¿El postmerge corrió sobre la rama destino y contra la base medida?
- [ ] ¿El conjunto compila, además de pasar sus tests?
- [ ] ¿Hay un rojo que la base no tenía, o falta un test que la base sí midió?
- [ ] Si hay un rojo nuevo, ¿lo buscaste primero en lo que acaba de entrar y en su junta con lo que ya corría?
- [ ] ¿El rojo quedó entendido y corregido antes de abrir el cierre siguiente?
- [ ] ¿La aserción que lo detectó sigue igual de exigente que antes?
- [ ] En multi-repo, ¿cada repo integró en su rama, en el orden del plan vertical?
- [ ] ¿Alguien propuso un cron, un merge diario o un guion de humo aparte? El arnés no los añade.
- [ ] ¿Los tests de costura de esta feature corrieron en el postmerge, o el verde es solo de los tests de antes?
- [ ] ¿El avance que se informa cuenta features que corren en la rama destino, y no código "casi listo"?

### Herramientas (cap. 30)

- [ ] ¿El cierre usó lo que el arnés ya trae: git y el worktree, el build y el test runner del stack, los gates y el postmerge?
- [ ] ¿La comparación con lo último que funcionaba se hizo con `git diff`?
- [ ] ¿El formateador del stack corrió antes del review, de modo que nadie discutió la sangría?
- [ ] ¿`check-architecture.py` del stack pasó antes de integrar?
- [ ] Si la feature depende de una librería donde la versión importa, ¿la API se comprobó en Context7 y no de memoria?
- [ ] ¿Se usó la librería o el gancho que el stack ya tenía, antes de escribir código o un script propio?
- [ ] ¿La feature se detuvo a fabricar un script privado? No corresponde: el arnés es la herramienta propia del proyecto, hecha una vez.
- [ ] ¿Alguien pide para cerrar un monitor de cobertura, un generador de tests, un depurador interactivo o un tracker de defectos aparte? Siguen fuera: la evidencia es el test de la costura.
- [ ] ¿El diagrama que hizo falta está en Mermaid dentro del SDD, sin un UML aparte?
- [ ] ¿El defecto que apareció quedó en la feature o en la lección, y no en un sistema distinto?
- [ ] Antes de cambiar un nombre o una firma pública, ¿buscaste todos sus usos? Después de corregir un defecto, ¿buscaste el mismo error en otros archivos?
- [ ] ¿El diff trae restos de intentos que no sirvieron, o código generado que alguien editó a mano?

## Capítulo 27 — El tamaño no escala en línea recta

Hacer el sistema diez veces más grande no lo hace diez veces más caro. El ejemplo del capítulo: un paquete de 25.000 líneas, hecho en 20 personas-mes, con 500 errores en campo. La versión de 250.000 líneas no cuesta 10 veces. Cuesta del orden de 30 veces el esfuerzo total, unas 25 veces la construcción y unas 40 veces la arquitectura y la prueba de sistema, y trae unas 15 veces los errores, o más. Es una ilustración de cómo crece el trabajo, no una fórmula para estimar una feature.

Los caminos de comunicación crecen con el cuadrado de la gente. Dos personas tienen un camino. Cinco, diez. Un proyecto de 50 programadores tiene al menos unos 1.200. Cada camino de más es un lugar donde el requisito se desalinea. El recorte sensato es limitar quién habla con quién: el contrato del SDD entre repos, no una conversación de todos con todos. El multi-repo existe para eso. No se añade un método de comunicación encima.

| Tamaño | Qué cambia | En el arnés |
| --- | --- | --- |
| Por debajo de unas 2.000 líneas | Manda la habilidad de quien escribe (Jones 1998). Cerca del 75 % de los errores son de construcción. | Una feature, aunque viva en un sistema grande. El spec sigue corto. |
| Mediano | La construcción baja hacia la mitad del esfuerzo. Arquitectura, integración y prueba de sistema crecen más rápido que el código. | El rol 0, una vez por producto. Cada `F-n` sigue siendo construcción. |
| Grande, hacia cientos de miles de líneas | La densidad de defectos sube: el doble de líneas trae más del doble de errores. En algunos sistemas de 500.000 líneas la construcción sigue causando hasta el 75 % (Grady 1987). | Sube la formalidad del producto (SDD, enmienda, postmerge). No sube el número de AC. |

Las bandas de densidad del capítulo (de 0–25 errores por mil líneas por debajo de 2.000, hasta rangos más anchos por encima de 64.000) describen proyectos enteros. No se usan para predecir los defectos de una feature ni para poner un cupo.

La productividad en un proyecto chico puede ser de 2 a 3 veces la de uno grande, y de 5 a 10 veces entre el más chico y el más grande. La tabla de líneas por persona-año (de unos miles a unas decenas de miles, según el tamaño) depende de cómo se cuente la línea, del lenguaje y de si entra el tiempo de quien no programa. No estima el arnés. Un equipo de dos rindió un 39 % más que uno de tres en el experimento de Boehm, Gray y Seewaldt (1984). Eso no cambia la política de pair.

Boehm y Turner (2004) vieron el costo más bajo con cerca de un 5 % del esfuerzo en requisitos y arquitectura alrededor de 10.000 líneas, y con un 15 % a un 20 % alrededor de 100.000. El 10 % a 20 % del capítulo 3 (skill `code-complete-prerrequisitos`) es esa banda, gastada una vez en el rol 0, según el tamaño del producto. Una feature no abre su propio presupuesto de arquitectura.

Crece más que la línea: comunicación, planificación, gestión, requisitos, diseño funcional, contratos entre partes, arquitectura, integración, quita de defectos, prueba de sistema y documentos. Esas actividades viven en el PRD, el SDD, `close` y el postmerge. La feature se mantiene chica para que no las arrastre.

En cualquier tamaño siguen valiendo las mismas cuatro: código con disciplina, que otro lea el diseño y el diff, herramientas que de verdad se usan, y un lenguaje de alto nivel. Ya están elegidas.

### Escribir el código no es terminar la feature

El capítulo separa cuatro cosas que se confunden. Un programa lo usa quien lo escribió. Un producto lo usan otros: está probado, documentado, y otro lo puede mantener. Cuesta cerca de tres veces más. Un sistema son varios programas que encajan por sus interfaces, y también cuesta cerca de tres veces más. Un producto de sistema junta las dos cosas y cuesta cerca de nueve veces el programa (Brooks 1995).

Quien calcula con su experiencia de escribir código se queda corto. En un programa chico la construcción es cerca del 65 % del trabajo total. En uno mediano baja hacia la mitad. Lo demás no se ve al programar: el requisito, la prueba, la integración y el documento. Quien además olvida el pulido que separa un producto de un programa puede errar por un factor de tres o más.

En el arnés, una feature entrega producto dentro de un sistema. No entrega un programa suelto. Al juzgar si cabe en unos días se cuenta el camino entero: el spec, los tests de la costura, la evidencia, el review, `verify` y el cierre. "El código ya está" no dice que la feature esté cerca de cerrar.

### La formalidad justa

El método existe para que las cabezas se coordinen. Cuantas más cabezas, más hay que escribir. Un proyecto de mil líneas gasta cerca del 7 % del esfuerzo en documentos. Uno de cien mil gasta cerca del 26 % (Jones 1998). El documento es la huella de un trabajo de pensar. No es el trabajo. Una sección del spec o del SDD rellenada con texto genérico, por cumplir, avisa que ese trabajo no se hizo.

Boehm y Turner (2004) recomiendan empezar con un método liviano y subirlo cuando el proyecto crece. Recortar un método pesado para un proyecto chico sale peor. Por eso el arnés sube la formalidad en el producto y deja corto el spec de la feature.

Con el tamaño cambia también de dónde vienen los errores. En lo chico casi todos son de construcción. En lo grande, una parte cada vez mayor viene del requisito y de la arquitectura. Un rojo que vuelve después de corregir el código es razón para mirar el contrato del SDD antes de escribir otro parche.

## Capítulo 28 — Controlar el cambio sin parar el trabajo

El estándar lo pone quien el equipo respeta por el oficio, no un manual bajado desde la gestión. Si el grupo resiste una norma rígida, el capítulo ofrece guías flexibles, una colección de ejemplos y la revisión, que con el tiempo alinea el estilo. El libro mismo pide que no se use para justificar un reglamento rígido.

En el arnés esa norma es el manifiesto del stack, instalado por `stack.py normalizar` antes de las features de negocio. No se escribe un manual de estilo por producto. El revisor cita el stack. No inventa otro.

La gestión de configuración es el control del cambio: saber qué piezas existen, evaluar un cambio propuesto, y poder volver a una copia que sí funcionaba. Cubre requisitos, código, documentos y datos de prueba. Sin eso, se escribe código para un requisito que ya no existe, dos personas pisan la misma rutina, y la versión probada no es la que se integró. El exceso también para el trabajo: la forma segura de evitar choques es no dejar cambiar nada.

Dos niveles, y los dos ya existen:

| Qué cambia | Control | Qué no se hace |
| --- | --- | --- |
| Problema, objetivo o decisión de arquitectura | `producto.py aprobar`, con el sí. | Reescribir el PRD o el SDD dentro de la feature. |
| Un AC con evidencia encima | `gate.py enmienda`. Invalida review y verify. | "Arreglar el spec en el diff". |
| Código de la feature | Worktree y rama propios. `verify` antes de `close`. | Dos construcciones editando el mismo árbol. Un estimado de pasillo, de los que fallan por un factor de dos o más. |

El worktree es el aislamiento que el capítulo pide para que el cambio de uno no pise el del otro. La copia que se integró es la que pasó `verify`. Si hace falta volver, git tiene la anterior. En un trabajo de una persona el capítulo basta con copias periódicas. En uno de cincuenta pide un esquema completo. El arnés no abre un departamento de configuración: git, el sello del documento y la enmienda cubren los dos extremos. Apretar más sería el exceso que el capítulo advierte.

Estimar es difícil. El desarrollador se queda corto un 20 % a un 30 % (van Genuchten 1991). Un número dicho al pasar se equivoca por un factor de dos o más. El capítulo pide varios métodos, apretar el número a medida que se sabe más, y guardar el estimado contra lo que ocurrió. El arnés no estima en personas-mes ni guarda una libreta de estimados. El tamaño de la feature es el de Orosz: cabe en unos días, con un plan vertical de hasta cinco pasos. Si no cabe, se parte en otra candidata. Esa es la corrección del estimado. No es un documento nuevo.

Medir algo gana a no medir. Lo que el arnés ya mide es el test de la costura, el postmerge y la lección. No se añade un tablero de líneas ni de defectos por hora.

La gente del capítulo, oficinas, motivación y cómo hablar con quien gestiona, no cambia los roles. Quien decide sigue siendo el usuario. No se crea un proceso de gestión de personas.

### Qué norma vale la fricción

El capítulo lista las cuestiones de gusto donde una orden desde arriba solo trae roce: la sangría, las llaves, el estilo de comentario, el editor. Su salida es la del arnés: que lo decida una herramienta, y que el review pida claridad. Lo que sí vale la fricción es lo que afecta al conjunto, como el estado global sin control o un código que nadie más puede leer. El matiz de estilo no la vale.

El código y cada corrida son del proyecto, no de quien los escribió. El equipo que el capítulo pone de ejemplo trataba todas sus corridas como públicas, también las que fallaban. Aquí el diff, la evidencia y el review quedan en el repo, a la vista de quien venga después. Un rojo no se esconde: se registra y se corrige.

### Cambios pedidos en medio de la feature

Las ideas llegan mientras se construye. Si cada una se aplica apenas aparece, el sistema cambia todo el tiempo y no termina. También sale mal para las ideas: la que llega temprano entra porque hay tiempo, y la que llega tarde queda fuera aunque sea mucho mejor. Por eso se anotan y se miran juntas.

El costo de un cambio incluye su onda: el requisito, el diseño, el código, los tests y lo que ya se documentó. Un cambio que parece chico se calcula igual. El número dicho en el momento es el que falla por dos.

Muchos cambios seguidos avisan que el requisito, la arquitectura o el diseño de arriba no estaban listos. Volver al spec o al SDD parece caro. Construir dos veces, o tirar el código de algo que no hacía falta, cuesta más.

El capítulo propone un comité de cambios y acepta su equivalente: una sola persona que aprueba, rechaza o posterga. En el arnés esa persona es el usuario, y el trámite es la enmienda. No se arma un comité.

El capítulo ve mucho más seguido el problema contrario al exceso de trámite: el cambio que se acordó de palabra y nadie anotó. Nadie cuenta esos cambios, y después explican buena parte de los atrasos. Un cambio que el usuario aceptó en la conversación y que no pasó por `gate.py enmienda` o por `producto.py aprobar` es ese cambio.

### Copias, entorno y respaldo

El control de versiones pide una razón en cada cambio. El mensaje del commit dice por qué cambió el código. El qué ya lo muestra el diff.

Algunos productos necesitan reconstruir el entorno exacto de una versión. Para eso el compilador, las librerías y las herramientas se fijan junto al código: el lockfile y la versión del toolchain del stack. Un entorno igual en cada máquina evita los fallos que solo ocurren en una.

El respaldo cubre todo el material, no solo el código, y vive fuera de la máquina donde se trabaja. Un respaldo que nunca se restauró no está probado. La prueba es un clon limpio del remoto que compila y pasa sus tests. Lo que git ignora, como la configuración local o un dato de prueba sin versionar, no viaja en el push.

### Cuando la feature se atrasa

Nadie puede dar el tamaño de algo que no está definido. Una feature sin spec aprobado todavía no tiene tamaño. Partir el trabajo en piezas chicas ayuda al cálculo: el error de una pieza compensa el de otra. Es lo que hace el plan vertical.

Al capítulo le importa más controlar que predecir. Con el alcance fijado, lo que cuenta es gobernar el trabajo, no haber acertado el primer número. El arnés hace eso: no predice, parte.

Esperar a recuperar el tiempo más adelante no funciona. En más de trescientos proyectos medidos, el atraso creció hacia el final (van Genuchten 1991). Una feature que ya se pasó de sus días no se pone al día sola.

Sumar manos a un trabajo atrasado lo atrasa más. Quien llega tiene que aprender, y quien estaba tiene que enseñar (Brooks 1995). Solo ayuda si el trabajo se puede partir en tareas independientes. Aquí eso es otra candidata con su worktree, no un segundo agente sobre el mismo árbol.

Lo que sí funciona es recortar el alcance. Una función que sale se lleva todo su trabajo: diseñarla, escribirla, probarla y juntarla con las demás. El capítulo ordena lo pedido en imprescindible, deseable y opcional, y suelta primero lo opcional. También acepta una versión más barata de lo mismo. En el arnés las dos salidas pasan por el usuario. Un AC que sale o que se rebaja es una enmienda. Lo que queda para después es otra candidata. Entregar la versión barata sin decirlo no es recortar el alcance. Es no cumplir el AC.

### Lo que la medición provoca

Medir algo le pone el foco encima, porque quien trabaja cree que por ahí lo van a juzgar. Y se lo quita a lo que queda sin cifra. Por eso se elige con cuidado qué se mide. Si `verify` solo corre los AC que declaran comando, los demás no quedaron medidos, y hay que decirlo.

Una medida entra cuando responde una pregunta que alguien va a usar para decidir. Primero el objetivo, después la pregunta, después la cifra. Juntar datos sin pregunta entierra lo que importa.

Las métricas de código no distinguen fino entre dos rutinas parecidas. Sirven para ver la que se sale del resto. Esa rutina se vuelve a mirar. La cifra no dice qué hacerle.

## Capítulo 29 — Integrar en rebanadas, no de un golpe

El estadio se cayó durante la obra porque el orden de construcción no aguantaba el peso de ese paso, aunque el edificio terminado sí habría aguantado. El software igual: si nada corre hasta que todo corre, el conteo de fallos parece imposible y el avance no se ve. El orden de integración es el orden en que se diseñan, se escriben y se prueban las clases.

La integración por fases, el "big bang", junta todo al final. Solo se justifica en un programa minúsculo, de dos o tres clases. En cualquier otro, la integración incremental es mejor. El fallo nuevo está en lo que acaba de entrar o en la junta con lo que ya corría. El sistema se puede usar en cada paso.

| Estrategia del capítulo | Qué aporta | En el arnés |
| --- | --- | --- |
| De arriba abajo, pura | Prueba pronto el control. Exige stubs en cada nivel, y el orden rígido por capas no se cumple en la práctica. | No. El stub que se queda es el mock que `F-1` prohíbe. |
| De abajo arriba, pura | Prueba pronto las interfaces de sistema. Deja el diseño de arriba para el final, y el detalle de abajo acaba mandando. | No es el plan de una feature. El puerto del stack puede existir antes. La costura pública se prueba igual desde el primer AC. |
| Sándwich | Arriba y abajo primero, el medio después. | No es un plan distinto. El medio entra en la rebanada que lo necesita. |
| Por riesgo | Lo más incierto primero. | Si un `D-n` está en duda, la candidata que lo toca va antes. No es una fase aparte. |
| Por feature | Una función identificable por vez. Casi sin andamiaje. Cada paso añade algo que se puede mostrar. Encaja con objetos. | Esta es `F-n`. El incremento puede tener varias clases. Se prueban en la costura antes de `close`. |
| En T | Una rebanada de punta a punta primero, para comprobar el diseño. Después el ancho. | Esta es `F-1`, el esqueleto real, y luego el resto de las candidatas. |
| Rebanada vertical | De arriba abajo, pero por una función, no por toda una capa. | El mismo corte. El nombre del capítulo y el de [`vertical-slice.md`](../../references/vertical-slice.md) dicen lo mismo. |

El esqueleto del capítulo a veces necesita un poco de andamiaje, o partes que no operan hasta que llega la feature. El arnés no: `F-1` conecta la costura de verdad. Un hueco que nadie reemplaza no cuenta como integrado.

El build diario con prueba de humo compila todo cada día y lo recorre de punta a punta. Si ayer corría y hoy no, el fallo está en lo que entró. El build roto se arregla antes de seguir. La prueba de humo crece con el sistema y se automatiza. Quien va a integrar prueba en privado antes de tocar el árbol común.

Eso ya tiene forma, sin un cron nuevo:

* La prueba privada es `verify` en el worktree, antes de `close`. El código que no pasa no entra en la rama de integración.
* La prueba de humo del conjunto es `postmerge_medido.py` sobre esa rama. Un rojo ahí es el build roto del capítulo: se entiende y se corrige antes de apilar otro cierre encima.
* La prueba crece porque cada feature deja sus tests de costura. No hace falta un guion de humo paralelo que se pudra.
* El capítulo pide integrar al menos cada día. Una feature que cabe en unos días se integra al cerrarla, no cada tarde. Partirla es la defensa contra el árbol que se desalinea. Un merge diario a la rama común no se añade como ritual.

En multi-repo, cada repo integra en su rama. El contrato entre repos está en el SDD. Una feature que cruza repos sigue siendo una `F-n`, con el orden en el plan vertical. No se inventa un build diario que levante todos los servicios a la vez.

### Por qué una feature por vez

Cuando entran varias cosas juntas, los fallos se mezclan. Uno tapa a otro, y dos se combinan en un síntoma que no es de ninguno. Con una sola entrada, el sospechoso es uno. El capítulo cita un proyecto donde el 39 % de los errores eran de interfaz entre módulos (Basili y Perricone 1984). La junta es donde más conviene mirar.

Si el incremento tiene varias clases, se sabe un poco menos de dónde viene un fallo nuevo. Se compensa probando bien esas clases antes de integrar. También ayuda que las features sean independientes. Pueden compartir la librería de abajo. Si dos comparten código del medio, el fallo de una puede estar en lo que tocó la otra.

El avance se cuenta en features que corren en la rama destino. Una parte del sistema que funciona informa más que un código "casi terminado".

### Lo que la rebanada hereda

El corte vertical hereda, más débil, el riesgo de integrar de arriba abajo. Si la interfaz difícil del sistema (una API externa, la base de datos, un límite de rendimiento) queda para la última candidata, un problema de abajo puede subir y obligar a cambiar lo que ya estaba integrado. Lo que toca esa interfaz se prueba pronto. Es la misma razón por la que la candidata de un `D-n` en duda va antes.

El stub tiene otro costo además de quedarse. Es código de prueba, escrito con menos cuidado que el de producción, y puede traer su propio error. Entonces el fallo nuevo ya no está solo en lo que acaba de entrar, y se pierde la ventaja de integrar de a uno.

Las estrategias del capítulo son heurísticas. El propio capítulo pide armar la mezcla que el proyecto necesita, no seguir una receta. El arnés ya eligió la suya: por feature, en T y con lo incierto antes.

### Lo que hace útil al humo

Sin prueba de humo, el build solo confirma que el código compila. Y una prueba de humo que no crece con el sistema engaña: unos pocos casos viejos en verde dan una confianza que el sistema ya no merece. El postmerge vale por los tests de costura que cada feature le suma. Si los de la feature recién cerrada no corrieron ahí, ese verde no habla de ella.

Quien integra seguido siente que avanza más lento. No avanza más lento: ve a tiempo el trabajo que, de otro modo, aparece todo junto al final. `verify` y el postmerge cobran ese trabajo cuando todavía es chico.

El apuro es cuando más atajos se toman con el review y con la prueba del código propio. Es también cuando la prueba del conjunto más sirve. Con apuro se corre igual.

El capítulo pone un límite por cada lado. No hace falta integrar cada cambio a las pocas horas: le parece demasiado, y acepta que el código se desalinee un rato corto. Pero el trabajo que pasa varios días sin integrarse está en riesgo. A veces eso obliga a partir una función en varias entregas, y el capítulo acepta ese costo. Un worktree que lleva abierto más días de los que la feature prometía es esa señal. Se parte.

## Capítulo 30 — Las herramientas que sí se usan

Un juego de herramientas bueno, y conocerlo, puede subir la productividad un 50 % o más (Jones 2000; Boehm y otros 2000). El 20 % de las herramientas hace el 80 % del uso (Boehm 1987). Faltar una de esas pocas duele más que faltar diez que no se abren. El capítulo habla de clases de herramienta, no de marcas: las marcas envejecen antes de que se seque la tinta.

El 20 % del arnés, el que se usa en cada feature:

| Clase del capítulo | Qué es aquí |
| --- | --- |
| Versión y diff | Git y el worktree. Comparar con lo último que funcionaba es `git diff`, no un comparador aparte. |
| Edición, formato, aviso del compilador | El IDE de quien escribe y el formateador del stack. El review no debate la sangría. |
| Build | El del stack. No se instala un `make` genérico encima. |
| Prueba | El test runner del stack, enganchado por `verify` y por el postmerge. |
| API vigente | Context7 cuando la librería importa. La ola temprana se nombra en el SDD. |
| Calidad de arquitectura | `check-architecture.py` del stack. |

Lo que el checklist del capítulo pregunta y el arnés no adopta: un depurador interactivo como requisito, generadores de tests, monitores de cobertura, perturbadores del sistema y un tracker de defectos distinto de la feature y de la lección. La cobertura y el depurador ya quedaron fuera como gates en la Parte V (skill `code-complete-pruebas-y-depuracion`).

Diseñar no pide una herramienta nueva. El diagrama del SDD es Mermaid. Un UML aparte no entra.

Construir una herramienta propia vale cuando automatiza una repetición del proyecto. El arnés es esa herramienta, hecha una vez. Una feature no se detiene a fabricar un script privado. Si el stack ya tiene el gancho, se usa ese.

El cierre del capítulo: las herramientas quitan trabajo tedioso y siguen cambiando lo que significa programar. No quitan el diseño, la prueba ni la revisión.

### Otras clases de herramienta

El capítulo recorre más clases que las seis de arriba. Estas cambian lo que se hace en una feature:

| Clase del capítulo | Criterio |
| --- | --- |
| Búsqueda en todos los archivos y referencias cruzadas | Antes de cambiar un nombre o una firma pública, la búsqueda (el IDE, `grep`, el grafo del código) dice quién lo usa. Después de corregir un defecto, la misma búsqueda encuentra a sus hermanos en otros archivos. |
| Refactor automático | Renombrar y extraer con la herramienta del IDE o del lenguaje se equivoca menos que hacerlo a mano. Renombrar no debe costar: si cuesta, los nombres malos se quedan. |
| Análisis estático | El linter del stack ve lo que el compilador deja pasar: la variable sin usar, la comparación sospechosa, el código que nunca corre. Su aviso se entiende y se corrige. No se apaga. |
| Diff | Además de comparar con lo último que funcionaba, muestra los restos de los intentos que no sirvieron. Se quitan antes del review. |
| Generadores de código | Ahorran escribir, y su salida suele leerse mal. El cliente que sale de un contrato o el andamio del CLI del framework no se edita a mano mientras se regenere desde su fuente. Si va a mantenerse a mano, se lee y se revisa como código propio. |
| Conversores y traductores | Un conversor traslada también los defectos. Lo que estaba mal sigue mal, y además ya no se parece a lo que el equipo conocía. |
| Librerías | Lo más barato de escribir es lo que no se escribe. Antes de programar una pieza común (un contenedor, una fecha, un cifrado, un cliente HTTP) se mira si el stack ya la trae. |
| Diccionario de datos | En sistemas grandes evita dos choques: el mismo nombre para dos cosas, y dos nombres para la misma. Aquí lo cubre la norma de comunicación del arnés: un término por cosa, igual en el spec, el contrato y el código. |

### Lo que un guion garantiza

Un guion no vale por las teclas que ahorra. Vale porque corre todos los pasos, siempre, y en el mismo orden. Esa es la razón de cerrar con `gate.py` y no con los mismos comandos escritos a mano. A mano, un día falta un paso.

El capítulo pide prever, al planificar, las herramientas propias que el proyecto va a necesitar: datos de prueba, un verificador de archivos, un simulador de algo que todavía no existe. Aquí eso refuerza la regla. Una herramienta así no se improvisa a mitad de una feature. Si hace falta, se le dice al usuario y se trata como trabajo aparte.

Ninguna herramienta elimina la programación. Cada una quita una dificultad accidental y deja la esencial: ordenar secuencias, dependencias y excepciones, entender una interfaz mal definida, y traducir reglas del negocio que vienen de afuera. Una herramienta que promete quitar eso promete de más.

## Matriz y conflictos cerrados

### Matriz de la Parte VI

| Fase | Criterio |
| --- | --- |
| Rol 0 | El presupuesto de requisitos y arquitectura es del producto, una vez, y crece con el tamaño del sistema. Una feature no lo repite. |
| Alta de `F-n` | El orden de las candidatas es el orden de integración. Lo incierto que un `D-n` dejó abierto va antes. `F-1` es la rebanada en T, real. |
| Worktree | Aísla el cambio. Dos features no editan el mismo árbol. |
| `verify` y `close` | La prueba privada antes de tocar la rama común. Sin verde no hay integración. |
| Postmerge | La prueba de humo del conjunto. Un rojo se corrige antes de apilar otro cierre. |
| Multi-repo | Cada repo integra en su rama. El contrato entre ellos está en el SDD. |
| Herramientas | Git, stack, gates, Context7. Sin lista de compras de 2004 y sin script nuevo por feature. |

### Conflictos cerrados en esta parte

* Diez veces más líneas implican treinta veces más esfuerzo, y las tablas de líneas por persona-año, frente a estimar una feature. Esas cifras describen proyectos enteros. Una feature se parte si no cabe. No se estima en personas-mes.
* El 5 % o el 15–20 % de Boehm y Turner frente al 10–20 % del capítulo 3 (skill `code-complete-prerrequisitos`). Es el mismo presupuesto del rol 0, según el tamaño del producto. No es un porcentaje por feature.
* Integrar de arriba abajo con stubs, o de abajo arriba por capas, frente a `F-1` sin mocks y al corte vertical. Gana la rebanada real. El andamiaje del esqueleto no se adopta.
* Build y humo cada día, con check-in al menos diario, frente a integrar al cerrar la feature. `verify` es la prueba privada y el postmerge es el humo del conjunto. No se añade un cron ni un merge diario.
* Manual de estilo impuesto por la gestión, y el propio libro como reglamento, frente al manifiesto del stack. Gana el stack.
* Cobertura, generadores de tests y depurador obligatorio, otra vez, en el checklist de herramientas. Siguen fuera. La evidencia es el test de la costura.
* Comité de control de cambios frente al sí del usuario. El capítulo acepta como equivalente a una sola persona que decide. Aquí decide el usuario, y el trámite es la enmienda. No se arma un comité.
* Grupo de build, castigo por romperlo y build de madrugada, frente a un cierre por vez. Son rituales de equipo. Queda la sustancia: el rojo se corrige antes de seguir.
* Herramientas propias previstas al planificar frente a no fabricar un script por feature. El arnés es la herramienta del proyecto. Lo que falte no se improvisa dentro de una feature.
* Varios métodos de estimación, reestimar cada tanto y la tabla de factores de Cocomo II, frente a partir la feature. No se estima con modelo. Queda lo que sí cambia el trabajo: sin spec no hay tamaño, y el atraso se resuelve recortando.
