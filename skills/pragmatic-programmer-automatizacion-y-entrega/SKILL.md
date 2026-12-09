---
name: pragmatic-programmer-automatizacion-y-entrega
description: "Usar en harness-flow al cerrar una feature (verify, close, postmerge) y al preparar la entrega: todo bajo control de versiones, ningun paso manual, texto plano, codigo generado que no se edita a mano, documentacion que no duplica el codigo y firmar el trabajo. The Pragmatic Programmer, secciones 14 a 17, 19, 20, 42, 44 y 46."
---

# Automatización y entrega (The Pragmatic Programmer, secciones 14 a 17, 19, 20, 42, 44 y 46)

Esta skill decide qué queda escrito y versionado, qué se deja a un comando y qué se firma cuando una feature se entrega. Se usa en el cierre del arnés (`gate.py verify`, la base pre-merge medida, `gate.py close` y el postmerge) y al ordenar lo que la feature deja en `docs/` y `harness/`. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

En el cierre de una feature y al preparar su entrega. Los disparadores:

* Vas a correr `gate.py verify` y `gate.py close --to <rama>`, y antes miras qué quedó sin commitear.
* `git status` muestra cambios en `docs/` o en `harness/` que dejó un gate.
* Un paso del cierre te tienta a hacerlo a mano: editar el backlog, tipear un sello, creerle al mensaje de un script.
* Vas a tocar un archivo que un script genera: una nota de `docs/vault/`, el bloque `harness-flow:features`, una copia de la norma del stack.
* Vas a registrar el sí del usuario con `--yes --por`.
* Repetiste a mano el mismo comando o la misma edición por tercera vez.
* Vas a escribir en la evidencia o en un comentario algo que el código o git ya dicen.

Lo que esta skill no cubre, y quién es el dueño:

| Tema | Dueño |
| --- | --- |
| Integración incremental, orden de los cierres, rojo nuevo del postmerge, enmienda de un spec, worktree y rama | skill `code-complete-integracion-y-cambio` |
| Qué se comenta y qué no, el formato, los `TODO` al cierre | skill `code-complete-codigo-legible` |
| Depurar y probar (secciones 18 y 43) | skill `pragmatic-programmer-codigo-y-pruebas` |
| DRY y ortogonalidad como criterio de diseño (secciones 7 y 8) | skill `pragmatic-programmer-diseno-flexible` |
| Redacción de specs, actas y micro-reportes | [`comunicacion-ste100-y-prompts.md`](../../references/comunicacion-ste100-y-prompts.md) |
| PRD, SDD, su sello y el bloque generado | [`documentacion.md`](../../references/documentacion.md) |
| Qué genera el vault y cómo se abre | [`obsidian.md`](../../references/obsidian.md) |
| Copias viejas y copias editadas de la norma del stack | [`normalizacion-de-stacks.md`](../../references/normalizacion-de-stacks.md) |
| Mecánica del cierre multi-repo, `--integrated`, tests retirados | [`multirepo.md`](../../references/multirepo.md) |
| Secretos, auditoría de dependencias, escaneo dinámico | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md) |
| Guardrails, hook `pre-push`, AC de verificación manual | [`autonomia-agentes-spacex.md`](../../references/autonomia-agentes-spacex.md) |
| Identidad de cada dev y features en desarrollo por otro | [`sync-remoto.md`](../../references/sync-remoto.md) |
| Por qué un gate puede dar un falso verde | [`lecciones-del-arnes.md`](../../references/lecciones-del-arnes.md) |

## Reglas del paso

1. Deja en texto plano, con nombres que se entienden solos, todo lo que la feature entrega al siguiente: spec, lista de tests, evidencia, acta y lección. (sec. 14)
2. Corre cada gate como comando y lee su exit code sin un pipe detrás: `| tail` devuelve el estado del `tail`, no el del gate. (sec. 15)
3. Deja el formato al formateador del stack y la edición repetida a un comando; no retoques a mano archivo por archivo. (sec. 16)
4. Commitea lo que la feature produjo en `docs/` y `harness/` antes de `close`: el gate aborta con el árbol sucio. (sec. 17)
5. Muestra con `git status` lo que un gate dejó en `docs/` y `harness/` y pregunta antes de commitearlo; no lo descartes ni lo des por publicado. (sec. 17)
6. Mantén fuera de git solo lo que el arnés deja fuera a propósito: `.env`, las credenciales del hub y el grafo local. (sec. 17)
7. Para leer o transformar texto repetido usa un comando corto y descartable, y revisa el diff que deja; si se vuelve un paso fijo del cierre, es un cambio del arnés y no de la feature. (sec. 19)
8. No edites a mano lo que un script genera: las notas de `docs/vault/`, el bloque `harness-flow:features` y los sellos. Corrige la fuente y regenera. (sec. 20)
9. No retoques una copia de la norma del stack para pasar un cierre: `stack.py normalizar` actualiza la vieja. Una edición del proyecto la declara el usuario (`stack.py declarar-edicion`) o se vuelve a la plantilla (`--reemplazar`): las dos cosas las decide él. (sec. 20)
10. Cierra solo con comandos que devuelven exit distinto de cero cuando falta algo; el mensaje de un script no es evidencia. (sec. 42)
11. No reemplaces un gate por una comprobación a ojo: si un gate no corrió o no pudo medir, dilo junto al verde. (sec. 42)
12. Deja manual solo la decisión del usuario: pídela por formulario y regístrala con `--yes` después de su sí, nunca antes. (sec. 42)
13. Escribe cada dato una vez: el qué en el spec, el cómo en el código y la prueba en `docs/impl-<id>.md` con cita `archivo:linea`. (sec. 44)
14. Deja en el comentario el porqué, y fuera de él el autor, el historial y las listas que git o el grafo ya dan. (sec. 44)
15. Firma con el nombre de quien decidió: pasa `--por` en cada sello y no registres como del usuario un sí que no te dio. (sec. 46)

## Checklist

### Texto plano (sec. 14)

- [ ] ¿Todo lo que esta feature deja para el siguiente (spec, lista de tests, evidencia, acta, verify, lección) es un archivo de texto que se lee sin abrir una aplicación?
- [ ] ¿Cada clave nueva en un fixture, en una configuración o en `harness/feature-map.json` dice qué guarda, sin códigos que solo entiende el programa que los escribió?
- [ ] ¿Los datos de prueba que la feature agregó están en texto, de modo que el diff del review los muestra?
- [ ] ¿La evidencia guarda la salida del comando como texto, y no una captura donde bastaba esa salida?
- [ ] ¿Algún hallazgo o alguna decisión del cierre quedó solo en el chat? Va a `harness/progress/` o a `hallazgo.py`.
- [ ] ¿Un valor que debe ser secreto quedó fuera del repo, en vez de disimulado dentro de un formato opaco?
- [ ] Si entró un archivo binario, ¿era inevitable, y hay un texto al lado que dice qué es y de dónde sale?

### Línea de comandos, edición y texto (secs. 15, 16 y 19)

- [ ] ¿Cada gate corrió como comando, con el bootstrap de `entorno.py` pegado en la misma llamada?
- [ ] ¿Leíste el exit code del gate, y no el de un `tail` o un `grep` puesto detrás?
- [ ] ¿El veredicto que reportas sale del exit code y de lo medido, y no de buscar una palabra en la salida?
- [ ] ¿Comprobaste en qué rama está cada repo antes de creerle a un rojo o a un verde?
- [ ] ¿El formateador del stack corrió, en vez de un retoque manual?
- [ ] ¿La misma edición en varios archivos se hizo con un comando, y después leíste el diff entero?
- [ ] ¿El comando descartable que usaste tocó archivos versionados? Entonces mira `git diff` antes de commitear.
- [ ] ¿El comando descartable se quedó fuera del repo de la feature?

### Control de versiones (sec. 17)

- [ ] ¿Están commiteados el spec, `docs/tests-<id>.md`, `docs/impl-<id>.md`, `docs/review-<id>.md` y `docs/verify-<id>.md`?
- [ ] ¿Esperaste a que el revisor y `verify` terminaran de escribir antes de commitear `docs/`?
- [ ] Con `docs/` como repo anidado, ¿commiteaste primero `docs` y después el puntero y `harness/` en la raíz?
- [ ] ¿Preguntaste antes de commitear lo que los gates dejaron en `docs/` y `harness/`?
- [ ] ¿Lo que aparece sin seguimiento es normativa que instaló el arranque de sesión? No la commitees en la rama de la feature ni la borres: llévala al usuario.
- [ ] ¿Reportaste los cambios que el cierre dejó en `docs/` después del `done`, sin darlos por publicados?
- [ ] ¿Quedó fuera de git solo lo previsto: `.env`, credenciales del hub y `graphify-out/`?
- [ ] ¿El PRD o el SDD tienen cambios sin commit? Los commitea el usuario, no tú.

### Lo que un script genera (sec. 20)

- [ ] ¿El archivo que vas a tocar lleva la marca `generado por harness-flow vault.py`? No se edita: corrige la fuente y corre `vault.py build`.
- [ ] ¿El cambio cae entre los marcadores `harness-flow:features`? Ese bloque lo escribe `documentacion.py sync`.
- [ ] ¿Una nota tuya ocupa una ruta generada del vault? Muévela a `docs/vault/notas/`.
- [ ] ¿Una copia de regla, skill o validador del stack difiere de la plantilla? Mira si quedó vieja o si el proyecto la editó, con `stack.py verificar`.
- [ ] ¿El archivo nació de una plantilla (`templates/spec.md`, `templates/prd.md`)? Entonces es un documento propio: se rellena, se sella y se versiona.
- [ ] Si el stack genera código desde un esquema o un contrato, ¿la fuente está en git y el paso que regenera forma parte del build?
- [ ] ¿El diff trae líneas editadas a mano dentro de un archivo que el stack genera? Muéstralo: el próximo build las borra.
- [ ] ¿`documentacion.py sync` bloqueó por un marcador parcial o duplicado? Llévalo al usuario: el documento es suyo.

### Ningún paso manual (sec. 42)

- [ ] ¿Cada paso del cierre fue un comando del arnés, en el orden verify, base, close y postmerge?
- [ ] ¿Hiciste algo a mano porque era más rápido: cambiar un `status` en `feature_list.json`, tipear `Revisado:`, saltar la base?
- [ ] ¿`verify` listó algún AC como `NO se midieron`, y lo repetiste en la misma línea del verde?
- [ ] ¿Cada AC de verificación manual tiene su comprobación registrada con `comprobacion.py`, hecha primero por ti?
- [ ] ¿Algún gate salió con exit 2 o sin poder medir? Eso no es un verde.
- [ ] ¿Usaste `postmerge_medido.py`, y no el `postmerge.py` viejo?
- [ ] ¿El sí del usuario llegó por formulario antes de pasar `--yes`?
- [ ] ¿Resolviste el bloqueo corrigiendo la causa, y no editando la base, apagando una regla o silenciando un guardrail?
- [ ] ¿Alguien propone un cron, un build nocturno o un paso nuevo para cerrar? No se añade: skill `code-complete-integracion-y-cambio`.

### Documentación que no duplica (sec. 44)

- [ ] ¿La evidencia cita `archivo:linea` en la sección de cada AC, en vez de copiar el código o contarlo en prosa?
- [ ] ¿Algún documento repite una cifra, una lista de rutas o una firma que sale del código? Cítala o derívala.
- [ ] ¿La cifra medida que citas sale del árbol base de esta feature?
- [ ] ¿Cada comentario nuevo dice un porqué, y ninguno narra el cambio?
- [ ] ¿Hay en algún archivo un autor, un historial o una lista de funciones que git o el grafo ya dan?
- [ ] ¿Usaste las notas de `docs/vault/` como panel, y no como evidencia?
- [ ] ¿La lección del cierre patchea una que ya existe, antes de crear otra que diga lo mismo?
- [ ] ¿Vas a publicar en Confluence? Solo si existe `harness/atlassian.json` y el usuario lo pidió.

### Firmar el trabajo (sec. 46)

- [ ] ¿Cada sello que este cierre necesita (spec, lista de tests, enmienda, review) lo estampó su gate, con quién y cuándo?
- [ ] ¿Pasaste `--por` con el nombre de quien dijo que sí, o el sello quedó con el usuario del sistema operativo?
- [ ] ¿Registraste como respuesta del usuario solo lo que el usuario respondió?
- [ ] ¿El review lo hizo un revisor aislado? Si no lo hubo, ¿lo dijiste?
- [ ] ¿Cada AC tiene evidencia con cita, de modo que la firma responde por algo que se puede comprobar?
- [ ] ¿Junto al verde dijiste qué no se midió y qué no quedó?
- [ ] ¿Tocaste una feature que desarrolla otro dev, o el árbol de otro worktree?
- [ ] ¿Encontraste un defecto en código que no es de esta feature? Anótalo con `hallazgo.py`; no lo calles ni lo arregles de pasada.

## Sección 14 — El conocimiento se guarda en texto que se entiende

El material de un proyecto es conocimiento: requisitos, decisiones, pruebas, resultados. La sección pide guardarlo en texto que una persona lee y entiende sin el programa que lo escribió. No basta con que los caracteres se impriman. Un campo con un código opaco está tan cerrado como un binario. El texto puede tener toda la estructura que haga falta: Markdown, JSON y YAML siguen siendo texto.

Tres ganancias, que son una sola. El texto se sigue leyendo cuando la herramienta que lo escribió ya no existe. Cualquier herramienta lo trabaja: git lo compara, un comando lo busca, un gate lo lee. Y las pruebas se arman y se comparan sin fabricar un visor.

El costo es espacio y tiempo de lectura. Donde ese costo manda (un volumen grande, el interior de una base de datos) el dato queda en su formato y el texto describe qué es. Un formato opaco tampoco protege nada: lo que debe ser secreto se protege como secreto.

En el cierre la pregunta es simple: lo que esta feature deja, ¿lo entiende quien llegue después sin esta sesión?

En el arnés:

| Qué | Dónde está, en texto |
| --- | --- |
| Estado del proceso | `harness/feature_list.json`, `harness/progress/current-<id>.md` y la bitácora `harness/progress/history.md`, que solo crece. |
| Promesa y prueba | El spec, `docs/tests-<id>.md`, `docs/impl-<id>.md`, `docs/review-<id>.md` y `docs/verify-<id>.md`. |
| Sellos | Una línea legible dentro del documento: `Aprobado:` en el PRD y el SDD, `Revisado:` en el acta, `Enmienda:` en el spec. |
| Panel | Notas `.md` con wikilinks en `docs/vault/`. Obsidian solo las lee. No hay servidor ni base de datos. |
| Lo que no es texto | El Memory Hub en Postgres y el grafo. Son opcionales para los gates locales. El estado del proceso no vive ahí. |

Una respuesta en el chat no es evidencia persistida. Si importa, queda escrita en `harness/progress/`.

## Sección 15 — La línea de comandos es el banco de trabajo

La sección defiende la línea de comandos frente a la interfaz gráfica. Un comando se combina con otros, se repite igual y se puede guardar. Una secuencia de clics no. El catálogo de shells y de utilidades para cada sistema operativo envejeció y queda fuera.

Para un agente el criterio sigue vigente. Lo que se hace con un comando se puede repetir y auditar. Lo que se hace mirando una pantalla, no.

Hay un matiz: combinar comandos da poder y también cambia qué resultado estás leyendo.

En el arnés:

* Todo el cierre son comandos: `gate.py verify`, `postmerge_medido.py base`, `gate.py close` y `postmerge_medido.py check`. No hay un paso de pantalla.
* En varios hosts cada llamada de terminal abre un shell nuevo. El bootstrap de `entorno.py` va pegado al comando, en la misma llamada.
* El exit code se lee sin pipe. Con `| tail` recibes el estado del `tail`.
* Antes de creerle a un resultado, mira en qué árbol corrió: `git -C <ruta> branch --show-current`.
* Al listar pendientes, el resumen se contrasta con un conteo por programa de `feature_list.json`.
* `stack.py auditar` distingue tres salidas: 0 limpio, 1 con hallazgos y 2 si no pudo medir. Un escáner que no corrió no es un verde.

## Sección 16 — Editar con precisión, no con un editor único

La sección pide dominar un solo editor y usarlo para todo. Ese consejo no aplica: el agente edita con las herramientas de su host y el usuario con su IDE. La lista de editores y de atajos queda fuera.

Lo que sigue vigente es el criterio detrás. Editar bien es hacer cambios exactos, chicos y repetibles.

Lo mecánico se deja a una herramienta. Lo que se repite en muchos archivos se hace con un comando y se revisa en el diff.

En el arnés:

* El formato lo decide el formateador del stack, no quien edita (norma `construccion`).
* Un paso que supera unas 50 líneas o 3 archivos se parte (parada e del modo pair).
* Los commits de funcionalidad y los de refactor puro van separados: una edición de formato no se mezcla con un cambio de conducta.
* Las rutas protegidas no se editan con ninguna herramienta: `docs/prd/**`, `docs/sdd.md`, `docs/constitution.md` y `.env` son del usuario.
* Un archivo que un script genera tampoco se edita: ver la sección 20.
* El detalle del layout está en la skill `code-complete-codigo-legible`.

## Sección 17 — Todo bajo control de versiones

El control de versiones es la memoria del proyecto. Permite volver a un estado anterior, saber quién cambió qué y cuándo, comparar dos momentos e identificar qué se entregó para poder reconstruirlo. La sección lo pide siempre, sin excepción por el tamaño del equipo ni por lo provisorio del trabajo. Y lo pide para todo, no solo para el código: documentos, configuración, guiones de build y procedimientos.

Hay una ganancia que no se ve a primera vista. Si todo está en el repositorio, el build y las pruebas arrancan de una copia limpia sin que nadie lleve archivos a mano. Por eso se pueden repetir. Las herramientas que el libro nombra envejecieron. El arnés usa git.

En el arnés:

| Qué | Cómo queda versionado |
| --- | --- |
| Estado del proceso | `harness/` va versionado: backlog y reglas, progreso, bitácora, feature map y guardrails. |
| Spec, lista de tests, evidencia, acta, verify | Viven en `docs/`. Los gates los escriben o los sellan. Tú los muestras con `git status` y preguntas antes de commitearlos. |
| Código | En la rama de la feature, dentro de su worktree. El review diffea `base..HEAD`: lo que no está commiteado no se revisa. |
| Árbol limpio | `close` aborta ante un árbol sucio o un conflicto, y deja el backlog intacto. |
| `docs/` como repo anidado | Primero el commit de `docs`, uno por feature. Después el puntero y `harness/` en la raíz. Recién entonces `close`. |
| PRD y SDD | Los commitea el usuario cuando quiere. El agente no. |
| Después del `done` | El cierre sincroniza PRD/SDD y regenera el vault. Quedan cambios en `docs/` que se reportan. |
| Fuera de git, a propósito | `.env`, las credenciales del hub (`~/.harness-hub/.env`) y `graphify-out/`. `harness/atlassian.json` nunca lleva credenciales. |

Qué copia se integra, el worktree y la vuelta atrás están en la skill `code-complete-integracion-y-cambio`.

## Sección 19 — Transformar texto con un comando

La sección pide tener a mano un lenguaje para manipular texto: extraer, convertir, generar. Su argumento es de costo: una idea que se prueba en minutos se prueba, y una que cuesta una tarde se deja pasar. Los lenguajes que recomienda quedan fuera: envejecieron como recomendación.

El criterio vigente: cuando una lectura o una transformación de texto se repite, un comando corto y descartable es más barato y más exacto que la mano.

Es una herramienta bruta. Un error estropea muchos archivos a la vez, así que se usa sobre archivos versionados y se lee el diff.

En el arnés:

* Los documentos del arnés tienen forma fija (`## AC-1`, `Comando:`, marcadores de bloque). Por eso se leen por programa.
* Un uso previsto: mientras un formulario espera respuesta, pre-medir los `Comando:` de los AC, extraídos del spec con un script y con salida a archivos. No escribe ningún sello.
* Un veredicto no se deduce con un regex sobre la salida de un runner. Se miden el exit code y el inventario de tests.
* Una cifra medida que citas en un informe sale de un comando corrido sobre el árbol base de esta feature, no del recuerdo ni del log de otra rama.
* Antes de reemplazar una frase compartida, búscala. Un reemplazo que no encuentra nada no cambia el archivo y todo sigue verde.
* El comando descartable no entra al repo de la feature. Si se vuelve un paso fijo, es un cambio del arnés: lee antes [`lecciones-del-arnes.md`](../../references/lecciones-del-arnes.md).

## Sección 20 — Lo generado se regenera, no se edita

Un generador es una plantilla que se hace bien una vez para producir lo mismo muchas veces sin errores de copia. La sección distingue dos clases.

El generador pasivo corre una vez. Su resultado pasa a ser un archivo como cualquier otro: se edita, se versiona y nadie recuerda de dónde salió. Ahorra tipeo y no necesita ser perfecto.

El generador activo corre cada vez que hace falta el resultado. Lo que produce es descartable. El conocimiento vive en una sola fuente y las demás formas se derivan de ella. Así se cumple DRY entre dos mundos que deben coincidir, por ejemplo un contrato OpenAPI de un servicio Go y el cliente TypeScript que usa el front en Angular. Si el contrato pierde un campo, el cliente regenerado deja de compilar donde se usaba, y el error aparece en el build.

De ahí sale la regla. Lo que produce un generador activo no se edita a mano: la próxima corrida borra el cambio, o el generador deja de correrse y las dos copias se separan. Y el generador corre dentro de un paso automático, no cuando alguien se acuerda. Lo generado no tiene que ser código: también documentos y configuración.

En el arnés:

| Pieza | Clase | Qué haces |
| --- | --- | --- |
| Spec, PRD, SDD, lista de tests y propuesta de enmienda, creados desde `templates/` | Pasivo | El archivo creado es un documento propio. Se rellena, se sella y se versiona. Las guías `<!-- -->` se reemplazan. |
| Notas de `docs/vault/` (`vault.py build`) | Activo | No se editan: llevan la marca `generado por harness-flow vault.py`. Se regeneran solas en los gates. Tus notas van en `docs/vault/notas/`. |
| Bloque `harness-flow:features` del PRD y del SDD | Activo | Solo lo escribe `documentacion.py sync`, desde las features `done`. Fuera del bloque el texto es del usuario. |
| Sellos (`Aprobado:`, `Revisado:`, `Enmienda:`) | Activo | Los estampa el gate. Uno tipeado a mano no cuenta. |
| Reglas, skills, `AGENTS.md` y validadores del stack (`stack.py normalizar`) | Activo, con salida | La copia vieja se actualiza. La copia que el proyecto editó se conserva, pero `stack.py verificar` la cuenta como hallazgo hasta que el usuario la declara (`stack.py declarar-edicion --yes --por`, versionado en `.harness-flow-ediciones.json`). Si se vuelve a editar, se declara de nuevo. `--reemplazar` la vuelve a la plantilla y es decisión del usuario. |

El código que genera el propio stack (un cliente desde un contrato, tipos desde un esquema) no tiene un gate del arnés. Vale el criterio: la fuente va en git, el paso que regenera forma parte del build del stack, y un diff que edita a mano lo generado se muestra antes de cerrar.

## Sección 42 — Ningún paso manual

Un procedimiento hecho a mano depende de la memoria y de cómo lo interpreta cada quien. Dos corridas nunca salen iguales. El mismo procedimiento en un guion corre igual cada vez, y queda versionado: se puede comparar el procedimiento de una corrida buena con el de una mala.

La sección lo aplica a todo lo que se repite. Al build: de una copia limpia a un entregable probado, con un comando. A las pruebas: se corren todas y seguido, para que una regresión aparezca cerca del cambio que la causó. Al entregable final: si se construye distinto de lo que se probó, se prueba de nuevo. Y al papeleo: aprobaciones, publicación de documentos y páginas de estado salen del contenido del repositorio, sin que nadie las mantenga. Las herramientas que el libro nombra para esto no se adoptan.

En el arnés:

| Idea | Pieza |
| --- | --- |
| El procedimiento es un guion | Los gates son scripts Python que devuelven exit distinto de cero. El proceso no depende de recordar un paso. `gate.py check` es el gate maestro. |
| El cierre con pocos comandos | `verify`, base, `close` y postmerge. `close` exige las reglas activas del backlog, corre el trinquete de arquitectura y el guardrail `sin-secretos`, y no toca el backlog si falla. |
| Probar todo, cerca del cambio | El postmerge corre sobre la rama destino después de cada cierre. Falla con exit 2 por rojos nuevos, build roto o tests desaparecidos. |
| Volver a probar lo que cambió | Una medición vale para la firma con la que se tomó. Tras una enmienda, `close` rechaza el verify y el review anteriores. |
| El papeleo sale solo | El gate estampa el sello. El cierre `done` archiva el progreso, sincroniza PRD/SDD y regenera el vault. |
| Antes de subir | El hook `pre-push` de guardrails, que instala el usuario. |

Tres cosas quedan manuales a propósito. El sí del usuario, que llega por formulario. El AC `[costura: manual]`, que primero comprueba el agente y registra con `comprobacion.py`. Y la publicación en Atlassian, que solo ocurre a pedido.

Un paso automático también puede mentir. Un gate que no pudo medir no devuelve verdadero, y el mensaje de un script no prueba que el merge exista. Por eso el exit code se lee, y el merge se mira en el log de la rama destino.

## Sección 44 — La documentación no duplica el código

La sección trata la documentación como parte del trabajo y le aplica las mismas reglas que al código: una sola fuente por dato, nada copiado a mano, lo derivado se genera. El comentario, el documento de diseño y el manual son vistas del mismo conocimiento. Cuando una vista se mantiene aparte, envejece.

Sobre el comentario dice dos cosas. Sirve para el porqué: el propósito, el compromiso que se aceptó, la alternativa que se descartó. Y no lleva lo que una herramienta saca sola: la lista de lo que exporta el archivo, sus dependencias, su historial. El nombre pesa más que el comentario, sobre todo cuando promete algo que el código no hace.

La idea más útil para el cierre es el documento ejecutable. Se elige una fuente que manda y las demás formas se derivan de ella. Si el documento es la fuente, la única manera de cambiar lo derivado es cambiar el documento. También pide separar el contenido de su presentación, y fechar cada vista publicada.

En el arnés:

| Idea | Pieza |
| --- | --- |
| Una fuente por dato | El qué está en el PRD, el SDD y el spec. El cómo está en el código. La prueba está en `docs/impl-<id>.md`, con cita `archivo:linea` en la sección de cada AC. Prosa sin cita no cuenta. |
| Documento ejecutable | El AC declara su `Comando:` en el spec y `gate.py verify` lo corre. El spec no describe la prueba: la contiene. |
| Vistas derivadas | `docs/vault/` y el bloque `harness-flow:features` salen del backlog. Son panel, no evidencia. |
| El porqué | El comentario dice contrato, invariante e intención (norma `diseno`). La alternativa descartada vive en el SDD, en cada `D-n`. La política `anti-ruido` de guardrails bloquea el comentario que narra el cambio. |
| Lo que la herramienta ya sabe | El autor y el historial están en git. Quién llama a qué lo dice el grafo. |
| La vista lleva fecha | Cada sello dice quién y cuándo. El spec guarda contra qué versión del PRD y del SDD se aprobó. |
| Contenido aparte de la presentación | El mismo Markdown se lee en Obsidian y, a pedido, se publica en Confluence. |

Qué comentario se queda y cuál se borra lo decide la skill `code-complete-codigo-legible`. Cómo se redacta lo decide [`comunicacion-ste100-y-prompts.md`](../../references/comunicacion-ste100-y-prompts.md).

## Sección 46 — Firmar el trabajo

La última sección pide hacerse cargo de lo que se entrega y ponerle el nombre. El nombre vale lo que vale el trabajo que suele llevarlo. Cuando nadie responde por una pieza, el descuido pasa sin que nadie lo note.

La sección avisa del riesgo. La propiedad se puede volver territorio: cada quien cuida lo suyo y nadie toca lo común. La responsabilidad puede ser del equipo entero, siempre que alguien responda, y el código ajeno no se trata con desprecio.

En el cierre la firma no es un gesto. Es una línea que dice quién responde, con la prueba al lado.

En el arnés:

| Idea | Pieza |
| --- | --- |
| La firma va dentro del sello | `approve-spec`, `sellar-tests`, `enmienda`, `revision` y `producto.py aprobar` estampan quién y cuándo. `--por` da el nombre. Sin `--por`, el sello lleva el usuario del sistema operativo. |
| La firma no se imita | Un `Veredicto:` o un `Revisado:` tipeado a mano no cuenta. El gate exige la firma entera. |
| El sí es de quien lo da | `--yes` se pasa solo después del sí explícito. Un guardrail nuevo, una auditoría de dependencias que no salió limpia y la respuesta del usuario a un AC manual se registran con `--yes --por <su nombre>`. El agente no registra por el usuario. |
| La firma responde por algo | Evidencia por AC con cita, review por AC y por norma, verify en verde. Sin eso `close` no cierra. |
| Nadie se aprueba solo | El review lo hace un revisor aislado. Si no hubo aislamiento, se declara. |
| Propiedad sin territorio | No se toma una feature que desarrolla otro dev. Un defecto en código ajeno va a la feature que lo cubre o al proyecto, con `hallazgo.py`. |
| El cierre | `close` no recibe `--por`: comprueba los sellos anteriores. Un cierre histórico deja en el backlog el motivo y la autorización (`cierre_historico`). |

Firmar también es decir lo que falta. Un conteo parcial no se reporta como total, y lo que un gate no midió se dice en la misma línea del verde.

## Conflictos cerrados

* El nombre del autor en cada archivo fuente (secs. 44 y 46), frente a la skill `code-complete-codigo-legible`. Gana el arnés: el autor está en git y la firma está en el sello. Ningún encabezado de autor.
* Un encabezado en cada módulo, clase y método (sec. 44), frente al comentario solo donde el código no alcanza. Ganan `code-complete-codigo-legible` y la política `anti-ruido`.
* Si el documento y el código discrepan, vale el código (sec. 44), frente al spec sellado. Vale para el comentario y para el vault. Con el spec gana el arnés: se corrige el código o se enmienda el spec con `gate.py enmienda`.
* Aprobaciones automáticas y sin intervención (sec. 42), frente al sí del usuario. Gana el arnés: el gate automatiza el registro, no la decisión.
* Ningún procedimiento manual (sec. 42), frente a `[costura: manual]`. Gana el arnés: un AC manual es legítimo, lo comprueba primero el agente y queda registrado con `comprobacion.py`.
* Build nocturno y tareas programadas (sec. 42), frente al cierre por feature. Ya está cerrado en `code-complete-integracion-y-cambio`: `verify` y el postmerge, sin cron.
* Publicar la documentación en cada build (secs. 42 y 44), frente a la publicación a pedido. Gana el arnés: el vault se regenera solo; Jira y Confluence, solo con `harness/atlassian.json` y el pedido del usuario.
* Todo bajo control de versiones, sin excepción (sec. 17), frente a lo que el arnés deja fuera. Gana el arnés: secretos, credenciales del hub y grafo local quedan fuera, y el PRD y el SDD los commitea el usuario.
* Cifrar el secreto que preocupa dentro del texto (sec. 14), frente al guardrail `sin-secretos`. Gana el arnés: el secreto no entra al repo, y si entró se retira y se rota.
* Lo que produce un generador activo nunca se toca (sec. 20), frente a la copia del stack que el proyecto editó. Quedó a medio camino, por decisión del usuario (2026-12-09): `stack.py normalizar` la conserva, pero no en silencio. Sin declarar es hallazgo de `stack.py verificar`; el usuario la declara con su motivo (`stack.py declarar-edicion`) o la vuelve a la plantilla (`--reemplazar`).
* Fabricar generadores y herramientas propias para lo repetido (secs. 19, 20 y 42), frente a `code-complete-integracion-y-cambio`. Gana el arnés: el arnés es la herramienta del proyecto, y una feature no añade un gate ni un script al repo para poder cerrar.
* Un solo editor para todo (sec. 16) y los catálogos de shells y de lenguajes de script (secs. 15 y 19). No se adoptan: envejecieron. Queda el criterio.
