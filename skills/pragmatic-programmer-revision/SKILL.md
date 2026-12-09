---
name: pragmatic-programmer-revision
description: "Usar en harness-flow al revisar el diff de una feature (rol revisor) y al preparar el codigo para el review: ventanas rotas, duplicacion, acoplamiento, codigo por coincidencia y responsabilidad por lo entregado, por checklist. The Pragmatic Programmer, secciones 1, 2, 5, 6 y 41 y la lista de revision de las demas."
---

# Revisión pragmática del diff (The Pragmatic Programmer, secciones 1, 2, 5, 6 y 41)

Esta skill decide qué mira el revisor en el diff con las lentes de este libro: quién responde por lo entregado, qué ventanas rompe el cambio, qué conocimiento duplica y a qué se acopla. También decide cómo escribe lo que encuentra. Es la skill del paso revisor de este libro: se lee junto con `code-complete-revision` y no repite sus preguntas. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

- Eres el revisor aislado y vas a auditar el diff contra el spec. Cárgala junto con `code-complete-revision`, antes de abrir el primer archivo.
- Vas a llenar la fila `diseno` de `## Normas auditadas`. Esta skill pertenece a la norma `diseno`: con `diseno | si`, `gate.py revision` exige esta skill leída en la feature. Léela con el comando del briefing, que registra la lectura.
- El diff cambia un archivo de código. Entonces `diseno` sale en `MATERIAS DETECTADAS` y su fila no puede ir como `no`.
- Eres el implementer y vas a entregar al review. Pasa la lista por tu propio diff y por tu evidencia antes.

Lo que esta skill no cubre:

| Tema | Dueño |
| --- | --- |
| El veredicto por AC, el formato del acta y las severidades | El briefing (`revision.py --briefing`). Manda sobre esta skill. |
| Errores tragados, barricada, rutinas, datos, control, tests y comentarios | La skill `code-complete-revision`. Las dos listas se pasan en el mismo paso. |
| Tope de dos rondas, cero nitpicking | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md), norma `revision` |
| Módulo profundo, pass-through, fuga de información | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md), norma `diseno` |
| Olores: Shotgun Surgery, Feature Envy, Middle Man | [`patrones-gof-y-refactoring.md`](../../references/patrones-gof-y-refactoring.md), norma `refactor` |
| N+1 y orden de crecimiento | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md), norma `rendimiento` |
| Inyección, control de acceso, secretos | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md), norma `seguridad` |
| Versiones y APIs vigentes | [`context7-documentacion-oficial.md`](../../references/context7-documentacion-oficial.md), norma `documentacion` |
| Redacción de cada hallazgo | [`comunicacion-ste100-y-prompts.md`](../../references/comunicacion-ste100-y-prompts.md), norma `comunicacion` |
| A dónde va un hallazgo menor después del review | [`hallazgos.md`](../../references/hallazgos.md) |
| Deuda que ya estaba antes del diff | [`arquitectura-heredada.md`](../../references/arquitectura-heredada.md), el trinquete |
| El fondo de cada pregunta de la segunda parte de la lista | La skill `pragmatic-programmer-*` que nombra cada bloque |

## Reglas del paso

1. Responde por tu veredicto: cada `ok` lo mediste tú, y lo que no pudiste medir va como `no verificable` con el motivo (sec. 1).
2. Si te faltó una herramienta (Context7, acceso web, la app levantada), escribe en el acta qué quedó sin contrastar. No lo des por hecho (sec. 1).
3. Cada hallazgo dice qué falla, dónde y qué condición lo cierra. No escribas el parche: no tocas código (sec. 1).
4. Busca las ventanas que este diff rompe: un chequeo apagado, un aviso nuevo, un atajo copiado del vecino. La deuda anterior al diff no es de esta feature (sec. 2).
5. Una ventana que no se arregla ahora queda tapada y a la vista: falla en voz alta y está anotada. Un sustituto que simula éxito no la tapa (sec. 2).
6. No recomiendes abrir una ficha por una ventana rota. Cítala: la sesión principal la arregla en la rama o la anota (sec. 2).
7. No crees severidades. Lo que encuentres con esta lista lleva la severidad de la norma en la que cae, según las líneas `- Audita ... [id]` del briefing: `diseno`, `refactor`, `construccion`, `rendimiento`, `seguridad` o `autonomia`, y cualquier otra del registro (sec. 41).
8. Si no cae en ninguna norma, va a `## Observaciones` como menor. Esta skill no produce por sí sola hallazgos bloqueantes ni mayores (sec. 41).
9. El formato no es hallazgo. Un menor no abre otra ronda. Son dos rondas como máximo (sec. 41).
10. Busca conocimiento duplicado, no líneas parecidas: la misma regla, el mismo límite o el mismo esquema escrito en dos lugares que cambian juntos (sec. 41).
11. Pide al diff lo que el brief le pidió a quien lo escribió, y nada más. La lista de normas es la misma para los dos (sec. 41).
12. Antes de opinar sobre una API, una versión o una norma, lee la fuente vigente: Context7 o la documentación oficial del stack, y la referencia de la norma con el comando del briefing (sec. 5).
13. Duda de lo que no abriste: la evidencia es un autoinforme, el grafo orienta y un comando verde puede no enganchar ningún test (sec. 5).
14. Escribe cada hallazgo para quien lo arregla sin tu contexto: una frase de hasta 20 palabras, voz activa, `archivo:linea` y el término del spec (sec. 6).
15. Di todo en la primera ronda. La segunda solo comprueba lo bloqueante y lo mayor de la primera, hallazgo por hallazgo (sec. 6).

## Checklist

La lista tiene dos partes. La primera son las lentes de las cinco secciones de esta skill. La segunda es la lista de revisión de las otras cinco skills de este libro: cada bloque nombra la skill que tiene el fondo. Si una pregunta te deja en duda, lee esa sección de la skill antes de marcar un hallazgo.

Dónde cae lo que encuentras. La severidad de cada fila está en el briefing, no aquí:

| Lo que encuentras | Dónde cae |
| --- | --- |
| Un cambio conceptual repartido en muchos archivos por conocimiento duplicado | Norma `refactor` (Shotgun Surgery) |
| Una rutina que hurga en los datos de otra clase | Norma `refactor` (Feature Envy) |
| Esquema, infraestructura o presentación dentro del dominio | Norma `diseno` (fuga de información entre capas) |
| Un atajo entre módulos o entre features | Norma `autonomia` |
| Un manejador que calla el fallo, un dato inventado, un sustituto que simula éxito | Norma `construccion` |
| Un bucle anidado o una consulta dentro de un bucle sobre datos sin tope | Norma `rendimiento` |
| Un secreto fijo en el código | Norma `seguridad` |
| Una abstracción o una opción que ningún AC pide | Norma `patrones` (Speculative Generality) |
| Una API obsoleta | Norma `documentacion` |
| Un comentario que repite el código | Norma `diseno` |
| Un recurso que se abre y no se libera en algún camino, sobre todo el de error | Norma `construccion` |
| Una interfaz que solo funciona si se la llama en un orden que no está a la vista, o que depende de estado compartido oculto | Norma `diseno` (acoplamiento temporal) |
| Un chequeo apagado sin el porqué al lado, o un aviso del compilador silenciado | Norma `autonomia` |
| Lo demás: duplicación local, valor fijo, paso manual, código generado sin leer | `## Observaciones`, como menor |

Si el defecto impide cumplir un AC, la fila de ese AC es `falla`. Eso lo decide el briefing, no esta lista.

### Responsabilidad por lo entregado (sec. 1)

- [ ] ¿La evidencia (`docs/impl-<id>.md`) dice también lo que no se hizo o no se pudo medir, o solo lo que salió bien?
- [ ] ¿Algún AC se da por cumplido con una explicación ("falla el entorno", "el test es inestable", "es un defecto de la librería") en lugar de una medición?
- [ ] ¿El comando de cada AC corrió casos de verdad, o salió verde sin enganchar ninguno?
- [ ] ¿Un riesgo que la feature no controla (un servicio ajeno, una cuota, un dato de otro sistema) tiene su camino de fallo escrito, o el código supone que nunca falla?
- [ ] Tu acta: ¿cada `ok` lo mediste tú en el árbol de la feature?
- [ ] Tu acta: ¿lo que no pudiste medir va como `no verificable`, con el motivo?
- [ ] Tu acta: ¿dijiste qué quedó sin contrastar por falta de herramienta?

### Ventanas rotas (sec. 2)

- [ ] ¿El diff apaga un chequeo para pasar (`//nolint`, `eslint-disable`, `#[allow(...)]`, `@SuppressWarnings`, `# type: ignore`, un `any`) sin el porqué al lado?
- [ ] ¿El diff deja un aviso nuevo del compilador, del linter o de la suite que antes no estaba?
- [ ] ¿El diff copia un atajo del código vecino ("así está el resto") en vez de seguir la regla del stack?
- [ ] ¿Lo que el diff tocó quedó igual o mejor que antes, o sumó desorden a un archivo que ya estaba mal?
- [ ] ¿Un defecto conocido que no se arregla en esta feature falla en voz alta y está anotado, o quedó un sustituto callado? (norma `construccion` si simula éxito o inventa un dato)
- [ ] ¿La ventana es de este diff o ya estaba? La primera es de la feature. La segunda va a `## Observaciones` con su cita.
- [ ] ¿Tu hallazgo reabre una decisión que el usuario ya tomó (una enmienda, un ajuste aceptado)? Quítalo.

### Equipo sin duplicación ni ventanas rotas (sec. 41)

- [ ] ¿El diff escribe de nuevo algo que el repo ya tiene (un validador, un cliente HTTP, un formateo de fecha o de importe)? Búscalo con el grafo y confirma leyendo el archivo.
- [ ] ¿El diff entra al interior de otra funcionalidad para lograr la suya? (norma `autonomia`)
- [ ] ¿El diff cambia lo que un AC dice sin una enmienda sellada, dando por aprobado un cambio que nadie aprobó?
- [ ] ¿La evidencia, los mensajes de error y los commits usan para cada cosa el mismo término que el spec?
- [ ] ¿Un paso que se hizo a mano y se va a repetir (una carga de datos, una comprobación) quedó como comando en el repo?
- [ ] Tu acta: ¿le pides al diff algo que el brief no le pidió a quien lo escribió? Bájalo a observación.

### Comunicar el hallazgo (sec. 6)

- [ ] ¿Sabes qué vas a decir antes de escribir la fila: qué falla, dónde y por qué importa?
- [ ] ¿Quien arregla puede actuar con solo leer el hallazgo, sin tu sesión ni tu contexto?
- [ ] ¿Cada hallazgo es una frase de hasta 20 palabras, en voz activa, con `archivo:linea`?
- [ ] ¿Usas el término del spec para cada cosa, siempre el mismo?
- [ ] ¿El hallazgo dice la condición que lo cierra, de modo que la ronda de seguimiento pueda comprobarla?
- [ ] ¿La tabla de AC y `## Normas auditadas` siguen el formato exacto del briefing? El gate lee la tabla, no la prosa.
- [ ] ¿Dijiste todo en esta ronda, o guardaste algo para la siguiente?
- [ ] En la ronda de seguimiento: ¿respondes por cada hallazgo bloqueante o mayor de la anterior, uno por uno?

### Conocimiento al día (sec. 5)

- [ ] ¿El diff usa una API de librería o de framework? ¿La contrastaste con Context7 o con la documentación oficial del stack antes de opinar?
- [ ] ¿Tu objeción sale de la documentación vigente, o de tu recuerdo de una versión anterior?
- [ ] ¿Leíste la referencia de cada norma que marcas `si`, con el comando del briefing, antes de escribir un hallazgo sobre ella?
- [ ] ¿El diff trae una dependencia o una técnica nueva? ¿La respalda la documentación oficial, o una fuente con interés en promoverla?
- [ ] ¿Diste algo por cierto porque lo dicen la evidencia, el grafo o un comentario, sin abrir el archivo?
- [ ] Sin Context7 ni acceso web: ¿el acta dice "versiones y APIs sin contrastar", con la lista de dependencias nuevas?

### Diseño flexible (secs. 7, 8 y 26 a 30, skill `pragmatic-programmer-diseno-flexible`)

- [ ] ¿El mismo conocimiento (una regla de negocio, un límite, la forma de un mensaje, un esquema) queda escrito en dos lugares que habrá que cambiar juntos? (norma `refactor` si el cambio ya obliga a tocar muchos archivos)
- [ ] ¿Se guarda un dato que se calcula de otros (un total junto a sus líneas) sin un único lugar que lo mantenga al día?
- [ ] Si cambia el requisito detrás de una función de este diff, ¿cuántos módulos hay que tocar? Más de uno pide una explicación.
- [ ] ¿Una cadena atraviesa objetos ajenos para llegar a un dato (`pedido.cliente().direccion().comuna()`)? (norma `refactor`, Feature Envy)
- [ ] ¿Un valor que cambia por ambiente o por decisión del negocio (una URL, un plazo, un tope, una bandera) quedó fijo en el código? (norma `seguridad` si es un secreto)
- [ ] ¿El código depende de un orden de llamadas que nada obliga (`init()` antes de `usar()`), o deja un objeto inválido entre que se construye y se inicializa?
- [ ] ¿La lógica conoce su presentación: el dominio arma HTML, textos de pantalla o el formato de un reporte? (norma `diseno`, fuga entre capas)

### Paranoia pragmática (secs. 21 a 25, skill `pragmatic-programmer-paranoia`)

- [ ] ¿Cada rutina pública nueva deja claro qué exige de quien la llama y qué garantiza al terminar, en el tipo, en una comprobación o en el comentario del contrato?
- [ ] ¿Una implementación nueva de una interfaz, o una subclase, exige más o garantiza menos que el contrato que hereda?
- [ ] Cuando el código detecta algo que "no puede pasar", ¿se detiene ahí, o sigue y escribe con un estado dudoso? (norma `construccion` si simula éxito)
- [ ] ¿Una aserción lleva un efecto lateral o un trabajo que debe correr siempre (avanzar un iterador, guardar, consumir un mensaje)?
- [ ] ¿Una aserción hace el trabajo de la validación de entrada, que es de la barricada?
- [ ] ¿Una excepción lleva el flujo de un caso ordinario (no encontrado, lista vacía, fin de los datos)?
- [ ] ¿Cada recurso que el diff abre (archivo, conexión, transacción, candado, temporizador, suscripción) se cierra donde se abrió, también ante un error o una salida temprana?

### Código y pruebas (secs. 18, 31 a 35 y 43, skill `pragmatic-programmer-codigo-y-pruebas`)

- [ ] ¿El código funciona por una razón que la evidencia puede decir, o por un efecto que nadie documenta (un orden de llamadas, un valor por defecto de la librería, un reintento "por si acaso")?
- [ ] ¿Quedaron llamadas de sobra de cuando "por fin funcionó" (dos refrescos seguidos, una espera fija, un `detectChanges()` extra)?
- [ ] ¿El código se apoya en un comportamiento que la documentación de la librería no promete? (norma `documentacion` si la API está obsoleta)
- [ ] ¿Un bucle dentro de otro recorre datos cuyo tamaño viene de fuera (filas, usuarios, mensajes)? (norma `rendimiento`)
- [ ] ¿Entró código generado (un andamio, una plantilla, la salida de un asistente) con piezas que la feature no usa o que la evidencia no explica?
- [ ] ¿Los tests recorren los estados que importan (combinaciones de entradas, orden de las llamadas, estado previo), o se conforman con pasar una vez por cada línea?
- [ ] ¿Puede fallar cada test nuevo? Un test que seguiría verde con la rutina vacía no prueba nada.

### Requisitos y enfoque (secs. 3, 4, 9 a 13, 36 a 40 y 45, skill `pragmatic-programmer-requisitos-y-enfoque`)

- [ ] ¿El diff trae comportamiento que ningún AC pide y ninguna enmienda `E-n` nombra? Cítalo: la sesión principal decide si es enmienda o se quita.
- [ ] ¿El diff sigue retocando lo que ya cumplía (otra opción, otro caso, otra capa) sin un AC detrás? (norma `patrones` si es una abstracción sin eje real)
- [ ] ¿El diff toma una decisión cara de revertir (un motor de base, un proveedor, un contrato compartido, un formato persistido) que ningún `D-n` del SDD ni el plan del spec nombra?
- [ ] ¿El proveedor o la librería quedó detrás de un puerto, o sus tipos y llamadas están repartidos por el código? (norma `diseno`, fuga entre capas)
- [ ] ¿La rebanada llega de punta a punta por la costura que el AC declara, o una capa quedó en un doble o en un dato fijo?
- [ ] ¿Quedó en el diff código de exploración o de prototipo que debía tirarse?

### Automatización y entrega (secs. 14 a 17, 19, 20, 42, 44 y 46, skill `pragmatic-programmer-automatizacion-y-entrega`)

- [ ] ¿Algún AC se comprobó a mano sin que el spec lo declare `[costura: manual]`?
- [ ] ¿La feature necesita un paso que solo existe en la máquina o en la memoria de alguien (crear una tabla, exportar una variable, correr un script suelto) y no está en el repo?
- [ ] ¿Se editó a mano un archivo que otro paso genera (un cliente de API, un tipo derivado del esquema, un lockfile)? El siguiente generado lo pisa.
- [ ] ¿El diff versiona un artefacto que se construye (un binario, un `dist/`, un reporte) en vez de su fuente y su comando?
- [ ] ¿La documentación que el diff agrega repite lo que el código ya dice (lista de funciones, historial de cambios, nombres de archivos) en vez del porqué? (norma `diseno` si es un comentario que parafrasea)
- [ ] ¿El mismo dato vive en un documento y en el código sin que uno salga del otro (las columnas de una tabla en el README y en la migración)?
- [ ] ¿La ruta, el endpoint o el flujo nuevo quedó en `harness/feature-map.json`, para que el siguiente agente lo compruebe solo? (norma `autonomia`)

## Sección 1 — Responder por lo que se entrega

La responsabilidad se acepta, no se recibe. Quien la acepta responde por el resultado aunque no controle cada pieza. Por eso mira antes los riesgos que no dependen de él y lleva un plan para cuando fallen.

Cuando algo sale mal, quien responde lo dice sin rodeos y llega con salidas: qué se puede hacer, qué cuesta y qué ayuda hace falta. Culpar al proveedor, a la herramienta o a otro equipo deja el problema donde estaba. Antes de dar la mala noticia conviene ensayar las preguntas obvias ("¿probaste esto?") y probarlo primero (tip 3).

En un review responden dos. El implementer responde por el diff y por su evidencia. El revisor responde por el veredicto.

En el arnés:

| Quién | Cómo responde |
| --- | --- |
| Implementer, al entregar | Escribe `docs/impl-<id>.md` con una fila por AC y su `archivo:linea`. Dice lo que no pudo medir. Sin ese archivo ya hay un hallazgo. |
| Implementer, cuando no llega a verde | Tras dos intentos vuelve al último verde y pregunta, con las opciones en un formulario. No cambia ni salta un test para pasar. |
| Implementer, ante un AC manual | Lo comprueba primero él. Lo que no puede comprobar va al usuario por formulario (`comprobacion.py`). |
| Revisor | Mide cada AC él mismo. `no verificable` es un veredicto válido. Dice qué no pudo contrastar. Propone el veredicto y no sella. |
| Sesión principal | Relee el acta y verifica las citas antes de sellar. El veredicto del subagente es un autoinforme. |

La parte de la sección sobre la carrera de cada persona queda fuera: el arnés no la usa.

## Sección 2 — Ventanas rotas

El desorden de un sistema crece solo. Lo que más lo acelera es el descuido a la vista: un defecto pequeño que nadie arregla le dice al siguiente que a nadie le importa, y el siguiente baja su propia vara. "Así está el resto" es la frase que lo delata.

Lo contrario también vale. En un código cuidado nadie quiere ser el primero en ensuciar, ni siquiera con la fecha encima.

De ahí la regla de la sección: no se convive con el defecto conocido. Se arregla al descubrirlo. Si no hay tiempo, se tapa de modo que no haga más daño y se vea que alguien lo tiene controlado (tip 4).

Una ventana rota puede ser un mal diseño, una decisión equivocada o código pobre. En un diff se ve como un chequeo apagado, un aviso nuevo, un atajo copiado o un error manejado a medias.

El revisor separa dos casos. La ventana que este diff rompe es de la feature. La que ya estaba es deuda: se cita y no se cobra aquí.

En el arnés:

| Idea | Pieza |
| --- | --- |
| No romper ventanas nuevas | El briefing clasifica el test borrado, saltado o debilitado. `guardrails.py check` corre antes de commitear. Las reglas del stack fijan los límites de capa. |
| Arreglar lo que tocas | Regla del Boy Scout dentro del slice (norma `revision`). Sombrero 2 en los archivos de la feature, en su propio commit (norma `refactor`). |
| Tapar lo que no se arregla ahora | `hallazgo.py anotar`. `close` se niega mientras la feature tenga hallazgos abiertos. Tapar es fallar en voz alta: nunca un éxito simulado ni un dato inventado (norma `construccion`). |
| La deuda que ya estaba | El trinquete la mide, la sella como base y solo la deja bajar. El postmerge falla por los rojos nuevos, no por la deuda. |
| La ventana que ve el revisor | Va al acta con su cita. La sesión principal la arregla en la rama o la anota antes de cerrar. |

## Sección 5 — Conocimiento al día

Lo que sabes caduca. Una API cambia, una versión retira una sintaxis y la práctica buena de hace tres años es hoy un defecto.

La sección trata el conocimiento como una cartera: se invierte en ella con regularidad, se reparte entre temas y se revisa cada tanto (tip 8). Pide además leer con criterio: quién lo dice, con qué interés y si aplica a tu caso (tip 9). Y pide no quedarse con un "no sé": averiguarlo es parte del trabajo.

Para el revisor la consecuencia es una sola. No opina de memoria.

En el arnés:

- La norma `documentacion` manda contrastar cada API con Context7 (`resolve-library-id`, `query-docs`) o con la documentación oficial. El briefing trae el bloque `DOCUMENTACION VIGENTE DEL STACK`.
- La referencia de cada norma se lee con `normas.py --ref <id>`, por sección. La lectura queda registrada en la feature. `gate.py revision` no sella una fila `si` sin esa consulta.
- Un hallazgo sobre una norma que no leíste es una opinión.
- Sin Context7 ni acceso web, el acta lo dice: "versiones y APIs sin contrastar", con la lista de dependencias nuevas.
- Leer con criterio es dudar de lo que no abriste. La evidencia es un autoinforme. El grafo orienta y no cita. Un verde puede no enganchar ningún test.
- La cartera del equipo son las lecciones (`leccion.py`, `close --leccion`) y `references/`.

El plan de estudio personal de la sección (un lenguaje al año, un libro por trimestre, grupos de usuarios) queda fuera: no es un paso del arnés.

## Sección 6 — Escribir el hallazgo para quien lo arregla

Una idea que no llega al otro no sirve. La sección pide ocho cosas, que aquí se funden en cuatro: saber qué quieres decir antes de escribir, conocer a quien lee, elegir el momento y la forma, y responder siempre a quien pregunta (tip 10).

Un hallazgo correcto y mal escrito no se arregla. Quien lo recibe no estuvo en tu sesión, no leyó lo que tú leíste y solo tiene la fila.

En el arnés:

| Pregunta | En el acta |
| --- | --- |
| Qué decir | Qué falla, dónde y qué condición lo cierra. Una idea por frase. |
| A quién | Tres lectores. El gate lee las tablas. La sesión principal verifica cada cita antes de sellar. Quien arregla llega sin tu contexto. |
| Cuándo | Todo en la primera ronda. La segunda solo comprueba lo bloqueante y lo mayor. |
| Cómo | Frases de hasta 20 palabras, voz activa, `archivo:linea` y un solo término por cosa (norma `comunicacion`). |
| Con qué forma | El formato exacto del briefing. `gate.py revision` no sella un acta con una fila que falta o una celda vacía. |
| Escuchar | Lee el spec y sus enmiendas. No reabras lo que el usuario ya decidió. |
| Responder | En la ronda de seguimiento contesta cada hallazgo bloqueante o mayor de la anterior. |

Un ejemplo propio:

- Mal: "El manejo del total podría mejorarse, ya que parece haber cierta duplicación."
- Bien: "`internal/cobro/total.go:57` repite la tasa de IVA que `internal/cobro/impuesto.go:12` ya define."

Los consejos sobre correo, reuniones y presentaciones quedan fuera: el canal del revisor es el acta.

## Sección 41 — Un equipo que no tolera ventanas rotas ni duplicación

La sección lleva las prácticas de una persona al equipo entero. Las ideas se agrupan así.

La calidad es de todos. Un equipo que nombra a un encargado de calidad delega lo que no se puede delegar. Quien cuida el código necesita que el equipo lo respalde.

Un equipo también se cuece a fuego lento. Cada uno supone que otro aprobó el cambio. Alguien tiene que vigilar el alcance, el plazo y el entorno contra lo acordado.

Hacia afuera el equipo habla con una sola voz: documentos parejos y los mismos términos. La duplicación entre personas es la más difícil de ver: hace falta saber qué existe, y encontrarlo tiene que costar menos que escribirlo otra vez.

El trabajo se reparte por funcionalidad y no por oficio, en grupos chicos que responden de punta a punta por su parte. Así un cambio se queda dentro de quien lo recibe (tip 60). Lo que el equipo repite se automatiza. Y hay que saber cuándo dejar de retocar.

En el arnés:

| Idea | Pieza |
| --- | --- |
| Calidad de todos | Una sola lista de normas para quien escribe y para quien revisa (`scripts/normas.py`). El revisor no bloquea por algo que al implementer no se le dijo. |
| Alcance vigilado | Los AC y `## Fuera de alcance`. Un AC cambia solo con una enmienda sellada (`gate.py enmienda`). El tope `max_acs_por_slice`. El aviso cuando el PRD o el SDD cambian después del spec. |
| Una sola voz | La norma `comunicacion`, el formato del acta y las plantillas. |
| Saber qué existe | El grafo (`codebase-memory-mcp`, graphify), `hub.py impacto` y las lecciones, antes de escribir y al revisar. Orientan: la cita sale del archivo. |
| Por funcionalidad | La rebanada vertical corta cada feature de la interfaz a los datos. La norma `autonomia` cuida la frontera entre features. |
| Automatizar | Los gates son scripts que salen con error. Nadie sella a mano. |
| Dejar de retocar | Dos rondas. Un menor no abre otra. Cero nitpicking. |

La marca del equipo, las reuniones y el reparto de jefaturas quedan fuera.

## Conflictos cerrados

* Arreglar cada ventana rota al descubrirla (sec. 2) frente al alcance del slice. Gana el arnés: se arregla dentro de los archivos de la feature y lo demás se anota con `hallazgo.py`. El revisor no arregla ni recomienda fichas.
* Tapar la ventana con código comentado o con datos de relleno (sec. 2) frente a la norma `construccion`. Gana el arnés: tapar es fallar en voz alta, sin dato inventado ni éxito simulado.
* Ventanas rotas de todo el código frente al trinquete. Gana el arnés: la deuda heredada se mide y solo baja. El revisor juzga el diff.
* Calidad sin un encargado aparte (sec. 41) frente al revisor aislado. Gana el arnés: hay revisor, y no es el dueño de la calidad. Audita la misma lista que recibió quien escribió.
* Equipos por funcionalidad y no por oficio (sec. 41) frente a los roles del arnés. Gana el arnés: producto, leader, implementer y revisor son pasos del flujo. El corte por funcionalidad es la feature.
* Estilo a la medida de cada audiencia (sec. 6) frente a la norma `comunicacion`. Gana el arnés: un solo estilo y el formato de acta del briefing.
* Severidad sugerida por una checklist frente al registro de normas. Gana el registro (`scripts/normas.py`): esta skill no crea bloqueantes ni mayores.
* Métodos que reenvían para no encadenar llamadas (sec. 26) frente a pass-through y Middle Man. Gana el arnés: el revisor pide mover el comportamiento a donde viven los datos, no un envoltorio.
* Todo configurable (sec. 27) frente a la abstracción que ningún AC pide. Gana el arnés: una opción de configuración sin AC es alcance no pedido.
* Sorprender con extras (sec. 45) frente a "sin alcance no pedido". Gana el arnés: lo que ningún AC pide no se escribe.
* Detener el programa ante lo imposible (sec. 22) frente a la estrategia de errores del SDD. Gana el SDD: él dice qué falla en voz alta y qué se degrada.
