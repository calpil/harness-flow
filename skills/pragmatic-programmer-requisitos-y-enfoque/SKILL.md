---
name: pragmatic-programmer-requisitos-y-enfoque
description: "Usar en harness-flow al redactar el PRD o el SDD (rol producto) y al escribir o enmendar un spec (rol leader): requisitos que se descubren, decisiones reversibles, balas trazadoras, prototipos, estimacion y expectativas del usuario. The Pragmatic Programmer, secciones 3, 4, 9 a 13, 36 a 40 y 45."
---

# Requisitos y enfoque antes de construir (The Pragmatic Programmer, secciones 3, 4, 9 a 13, 36 a 40 y 45)

Esta skill decide cómo se descubre lo que el usuario necesita y con qué enfoque se empieza: qué queda reversible, qué entra en la primera rebanada, qué se prueba antes con un prototipo y cuánto detalle lleva cada documento. La usan el rol producto al redactar el PRD y el SDD, y el leader al escribir o enmendar un spec. Resume criterios con palabras propias. No reproduce el libro.

## Cuándo se carga

Rol producto (`producto.py`, o `/harness-flow:producto` en Claude Code):

- Antes de redactar o cambiar el PRD: la historia, los `O-n` / `NO-n`, los datos y el pseudo-código del acuerdo.
- Antes de nombrar en el SDD una `D-n` que será cara de deshacer.
- Al elegir `F-1` y al ordenar las candidatas `F-n`.
- Cuando una duda de factibilidad pide un prototipo antes de decidir.

Rol leader (`contexto.py brief`, o `/harness-flow:spec` en Claude Code):

- Antes de escribir los AC, el `## Plan vertical` y `## Fuera de alcance`.
- Cuando el usuario pide "una cosa más" o cambia de idea con el spec ya aprobado.
- Cuando el spec crece en detalle y nadie empieza a construir.
- Cuando un requisito parece imposible, o algo te frena antes de pedir el sí.

Esta skill no cubre lo que sigue. Cada tema tiene dueño.

| Tema | Dueño |
| --- | --- |
| Si el problema, los requisitos y la arquitectura están listos; lista de sanidad del PRD y del SDD; clase de software | skill `code-complete-prerrequisitos` |
| El spike en detalle: pregunta concreta, código mínimo, fuera del merge | skill `code-complete-diseno-y-rutinas` |
| Control de cambio de un documento sellado y tamaño de la feature | skill `code-complete-integracion-y-cambio` |
| DRY, ortogonalidad, desacoplamiento y metadatos (secciones 7, 8 y 26 a 30) | skill `pragmatic-programmer-diseno-flexible` |
| Ventanas rotas, comunicación y equipo (secciones 1, 2, 5, 6 y 41) | skill `pragmatic-programmer-revision` |
| Automatización y entrega (secciones 14 a 17, 19, 20, 42, 44 y 46) | skill `pragmatic-programmer-automatizacion-y-entrega` |
| Costuras, corte de las `F-n`, `F-1` sin mocks, TDD vertical y paradas | [`vertical-slice.md`](../../references/vertical-slice.md) |
| Design docs, no-objetivos, entrega de 1 a 3 días | [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) |
| Diseñar dos veces, módulo profundo | [`filosofia-diseno-ousterhout.md`](../../references/filosofia-diseno-ousterhout.md) |
| Evolución de esquemas, expand-contract | [`patrones-datos-ddia.md`](../../references/patrones-datos-ddia.md) |
| Fronteras de servicio, versión de un contrato | [`microservicios-sam-newman.md`](../../references/microservicios-sam-newman.md) |
| Orden de magnitud y estructura de datos | [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md) |
| Cuándo entra un patrón (Interpreter incluido) | [`design-patterns-gof.md`](../../references/design-patterns-gof.md) |
| Redacción, término canónico único | [`comunicacion-ste100-y-prompts.md`](../../references/comunicacion-ste100-y-prompts.md) |
| Casos de abuso y AC negativos | [`seguridad-owasp-y-zap.md`](../../references/seguridad-owasp-y-zap.md) |
| Destino de un hallazgo: rama, enmienda, anotación o ficha | [`hallazgos.md`](../../references/hallazgos.md) |

## Reglas del paso

1. Propón primero la rebanada más chica que funciona y deja que el usuario pida el resto: cada agregado entra con su sí, nunca por hechos consumados. (sec. 3)
2. Compara cada pedido nuevo con los `O-n`, los `NO-n` y `## Fuera de alcance` antes de aceptarlo: el alcance se desborda de a un pedido. (sec. 3)
3. Pregunta al usuario qué alcance y qué nivel de calidad bastan, y escríbelo en un `O-n` con número, en un AC o en `## Fuera de alcance`. (sec. 4)
4. Detente cuando los AC cubren lo pactado: lo que ningún AC pide no entra al spec ni al plan. (sec. 4)
5. Escribe en cada `D-n` cara qué cuesta deshacerla y detrás de qué puerto queda el proveedor, sin comprar flexibilidad que ningún `O-n` pide. (sec. 9)
6. Define `F-1` como bala trazadora: un flujo real que cruza todas las capas, sin mocks, y que se queda en el producto. (sec. 10)
7. Usa un prototipo solo para responder una pregunta con riesgo, di antes que se descarta y lleva la respuesta a una `D-n` o a `## Riesgos`. (sec. 11)
8. Escribe el PRD, los AC y los mensajes de error con las palabras del dominio, una sola palabra por cosa. (sec. 12)
9. Da cada cifra con su supuesto y con la unidad que refleja su precisión, y deja las candidatas sin plazo: la que no cabe en 1 a 3 días se parte. (sec. 13)
10. Excava el requisito: pregunta el porqué, una pregunta a la vez con respuesta sugerida, y separa la necesidad de la política vigente y del control de pantalla. (sec. 36)
11. Ante un requisito que parece imposible, lista las restricciones, separa las reales de las supuestas y lleva la reinterpretación al usuario. (sec. 37)
12. No pidas el sí con una duda sin nombrar: conviértela en una pregunta, en un riesgo escrito o en un prototipo acotado. (sec. 38)
13. Especifica hasta donde el implementer puede empezar y no más: 2 o 3 AC observables y un plan de hasta 5 pasos sin código. (sec. 39)
14. Escribe para quien aprueba en la notación que él entiende, y no agregues diagramas ni métodos que el arnés no pide. (sec. 40)
15. Di pronto lo que no se va a entregar, y propón el detalle que agradaría como AC o como candidata: no lo construyas por tu cuenta. (sec. 45)

## Checklist

### Alcance y calidad pactados (secs. 3, 4 y 45)

- [ ] ¿`F-1` es lo más chico que el usuario puede usar, y el resto quedó como candidatas que él puede pedir después?
- [ ] ¿Comparaste cada pedido posterior al primer borrador con los `O-n`, los `NO-n` y `## Fuera de alcance`?
- [ ] ¿Contaste cuántos cambios lleva ya esta feature (enmiendas `E-n`, hallazgos anotados) antes de aceptar otro?
- [ ] ¿Le preguntaste al usuario qué nivel de calidad basta: tiempo de respuesta, volumen, casos borde que importan?
- [ ] ¿Ese nivel quedó escrito con un número o una condición medible, en un `O-n` o en un AC?
- [ ] ¿Lo que el usuario aceptó dejar fuera está en un `NO-n` o en `## Fuera de alcance`, y no solo en el chat?
- [ ] ¿Le dijiste al usuario, antes del sí, qué parte de su idea no se puede cumplir o no entra en esta rebanada?
- [ ] ¿Quitaste del spec y del plan lo que ningún AC pide?
- [ ] Si viste un detalle barato que agradaría al usuario, ¿lo propusiste como AC o como candidata en vez de sumarlo?

### Decisiones reversibles (sec. 9)

- [ ] ¿Identificaste qué decisiones del SDD son caras de deshacer: el almacén, el proveedor externo, el contrato público, el modelo de despliegue?
- [ ] ¿Cada una es una `D-n` con su `Descartada:` y con lo que cuesta volver atrás?
- [ ] ¿El proveedor o el SDK externo queda detrás de un puerto con su adaptador, y no repartido por el dominio?
- [ ] ¿Un cambio de esquema o de contrato compartido está planeado en pasos que se pueden detener (expand-contract)?
- [ ] Si el PRD pide que el cambio sea reversible para el usuario, ¿`## Los datos` nombra el interruptor que lo apaga?
- [ ] ¿Evitaste capas o configuración para un futuro que ningún `O-n` nombra?

### Bala trazadora y prototipo (secs. 10 y 11)

- [ ] ¿`F-1` cruza UI o API, lógica, datos y tests con un caso real, sin mocks de la infraestructura propia?
- [ ] ¿`F-1` está escrita para quedarse, y pasa por spec, lista de tests, review y verify como cualquier feature?
- [ ] Donde todavía falta la lógica completa, ¿hay una regla simple pero real, y no una función fingida?
- [ ] ¿Las candidatas siguientes engordan ese esqueleto por comportamiento observable, y no por capa?
- [ ] Si `F-1` mostró que el blanco estaba en otro lado, ¿el ajuste fue al PRD o al spec por su ritual?
- [ ] ¿La duda que tienes es una pregunta concreta y con riesgo? Si no lo es, no hay prototipo.
- [ ] ¿Alcanza con un prototipo sin código: el flujo dibujado, el pseudo-código o el diagrama?
- [ ] Si hubo prototipo en código, ¿dijiste antes que se descarta, y quedó fuera del merge?
- [ ] ¿La respuesta del prototipo quedó escrita en una `D-n` o en `## Riesgos`?

### Lenguaje del dominio y estimación (secs. 12 y 13)

- [ ] ¿El PRD y los AC usan las palabras del usuario, y una sola palabra por cada cosa?
- [ ] ¿El pseudo-código del acuerdo se lee como una regla del negocio, sin código final?
- [ ] ¿Las líneas `F-n`, `D-n` y `AC-n` siguen el formato exacto que el gate lee?
- [ ] ¿Cada AC con camino de error dice el mensaje en términos del dominio, y no el error técnico?
- [ ] Si propones un lenguaje propio o un intérprete, ¿hay un eje de variación real y una `D-n` con su alternativa?
- [ ] ¿Cada cifra del PRD o del SDD trae su supuesto y la unidad que corresponde a su precisión?
- [ ] ¿Calculaste primero los factores que multiplican el resultado: filas, llamadas por fila, reintentos?
- [ ] ¿Las candidatas van sin plazo en su línea, y cada una cabe en 1 a 3 días?
- [ ] ¿Revisaste el orden y el tamaño de las candidatas después de cerrar la anterior?

### Requisitos que se excavan (sec. 36)

- [ ] ¿Preguntaste por qué el usuario hace hoy lo que hace, y no solo cómo lo hace?
- [ ] ¿Cada hueco fue una pregunta al usuario, una a la vez y con tu respuesta sugerida?
- [ ] ¿Separaste la necesidad de la política vigente (un tope, un rol, un plazo)? La política va como dato.
- [ ] ¿Separaste la necesidad del control de pantalla? Un control entra al AC solo si el usuario lo necesita así.
- [ ] ¿El requisito es un enunciado corto y general que todavía se puede comprobar?
- [ ] ¿El concepto que va a durar (dinero, fecha, documento) está nombrado como tal, y no por su formato de hoy?
- [ ] ¿Cada promesa del Contexto o del pseudo-código tiene un caso nombrado en un AC?
- [ ] ¿Queda registro de quién pidió cada cambio de alcance y de quién lo aprobó?

### Restricciones, dudas y cuánto especificar (secs. 37 a 40)

- [ ] Ante un requisito que parece imposible, ¿listaste las restricciones y marcaste cuáles son reales?
- [ ] ¿Puedes citar la fuente de cada restricción real: una regla del stack, una `D-n`, un `NO-n`, un gate?
- [ ] ¿Te preguntaste si hay que hacerlo así, y si hay que hacerlo?
- [ ] ¿La reinterpretación del requisito fue al usuario, y no quedó decidida en el spec por tu cuenta?
- [ ] ¿Queda alguna duda que no puedes nombrar? Conviértela en pregunta, riesgo o prototipo antes de pedir el sí.
- [ ] ¿Afirmas algo que no mediste, como "ninguna otra prueba cambia"?
- [ ] ¿El spec tiene 2 o 3 AC observables y un plan de hasta 5 pasos, sin código ni nombres de archivos?
- [ ] ¿Dejaste al implementer el cómo: el orden de los tests, la partición de los pasos, el refactor en verde?
- [ ] ¿Pusiste más detalle solo donde otro lo consume: un contrato compartido, un permiso, un camino de error?
- [ ] ¿El usuario puede leer lo que va a aprobar sin que le traduzcas un diagrama?

## Sección 3 — Empezar chico y no perder el conjunto

La sección mira el cambio gradual desde sus dos lados: la sopa de piedra y la rana hervida.

El lado útil es el del catalizador (tip 5). Pedir permiso para el sistema entero suele trabarse: cada área cuida lo suyo y la decisión se diluye. Funciona mejor pedir lo que es razonable, construirlo bien y mostrarlo. Un resultado visible convence más que un plan, y quien lo ve pide lo que falta.

El lado peligroso es el de la rana (tip 6). Ningún desborde llega de golpe. El alcance crece con pedidos que, uno por uno, parecen razonables, y nadie lleva la suma. No es el caso de las ventanas rotas de la sección 2 (skill `pragmatic-programmer-revision`): allí el equipo ve el deterioro y deja de cuidarlo. Aquí nadie lo ve. El remedio es levantar la vista cada cierto tiempo y mirar el conjunto, no solo la tarea propia.

**En el arnés**

| Idea | Pieza que la cumple |
| --- | --- |
| Empezar por algo chico que funciona | `F-1`, la historia más pequeña usable de punta a punta. El PRD lleva pocas candidatas, 15 como máximo. Agregar una después cuesta menos que recortar un backlog inflado. |
| El resto lo pide el usuario | Cada candidata entra con `add.py --candidata F-n`. Un corte nuevo entra solo con su sí: `add.py --yes --peso`. |
| Ver el desvío a tiempo | Los `NO-n` y `## Fuera de alcance`. El aviso `[!]` sobre 5 AC o 5 pasos. Las enmiendas `E-n` numeradas dentro del spec. El sello del spec contra la versión del PRD y del SDD. |
| Mirar el conjunto | `estado.py` al arrancar la sesión. `leccion.py list` y `hub.py impacto` antes de diseñar. |

- Producto: cuando la idea es grande, no pidas aprobar el sistema entero. Propón `F-1` y deja el resto en candidatas de una línea.
- Leader: antes de aceptar un pedido, cuenta las enmiendas y los hallazgos que la feature ya lleva. Si el pedido no cumple ningún `O-n`, vuelve al rol producto.

El libro tolera catalizar con algo de disimulo. El arnés no: ver `## Conflictos cerrados`.

## Sección 4 — Suficientemente bueno lo decide el usuario

El software perfecto no existe, y perseguirlo retrasa el software útil. "Suficientemente bueno" no autoriza código descuidado. Quiere decir que el punto de corte lo decide quien usa el sistema. Por eso el nivel de calidad se pregunta y se escribe junto con lo demás que se pide (tip 7). No es un margen que el equipo administra a solas.

Dos consecuencias. La primera: hay que preguntar. Con frecuencia el usuario elige una versión modesta que puede usar ya, y lo que aprende al usarla mejora la solución final. Otros productos no admiten ese canje, y esa diferencia es la clase de software (skill `code-complete-prerrequisitos`). La segunda: hay que saber parar. Seguir puliendo lo que ya cumple lo empeora. El código puede quedar imperfecto un tiempo.

El canje tiene piso. Ni una fecha que no se puede cumplir ni un atajo en la ingeniería básica entran en la negociación.

**En el arnés**

| Qué se pacta | Dónde queda escrito |
| --- | --- |
| Nivel de calidad | Un `O-n` asociado a algo observable. Si el volumen o la latencia importan, el PRD da el número (norma `rendimiento`). |
| Alcance | Los `NO-n` del PRD y `## Fuera de alcance` del spec. |
| Qué significa "terminado" | Los AC. `verify` mide los que declaran comando. |
| Un atajo aceptado a sabiendas | Una `D-n` del SDD con su justificación y su plan de pago. |

- Saber parar ya tiene freno. Lo que ningún AC pide no se construye: es la parada de alcance no pedido. El revisor manda lo menor a Observaciones y no abre ronda por eso.
- El usuario canjea alcance. No canjea los gates: ver `## Conflictos cerrados`.

## Sección 9 — Decisiones que se pueden deshacer

Lo que un diseño da por fijo (el proveedor, la base, la forma de desplegar) cambia durante la vida del proyecto. Cada decisión crítica quita opciones. Con varias acumuladas, un cambio chico del entorno ya no tiene arreglo barato. El error no es decidir. Es tratar la decisión como definitiva y no prepararse para revisarla (tip 14).

La defensa es estructural. Un producto de terceros queda detrás de una interfaz propia, de modo que reemplazarlo toque un solo componente. Vale para el código y también para la arquitectura, el despliegue y la integración con proveedores. Si un generador inserta código, quitarlo también debe ser un paso automático. Los ejemplos de la sección con CORBA y con las versiones de Windows envejecieron y quedan fuera. El cómo en el código (desacoplar, metadatos) es de la skill `pragmatic-programmer-diseno-flexible`.

**En el arnés**

- `## Decisiones` del SDD. Cada `D-n` trae su `Descartada:`. Sin ella, `producto.py aprobar` se niega. La alternativa descartada es el camino de vuelta ya pensado.
- Esta skill pide un dato más en las `D-n` caras: qué cuesta deshacerla. El lugar natural es la `Consecuencia:` del formato recomendado.
- Las 4 decisiones caras (multi-tenant, permisos, offline, idioma o moneda) se preguntan solo si aplican. Al resto se le aplica YAGNI.
- El proveedor va detrás de un puerto. La plantilla del SDD pide adaptadores para aislar la infraestructura.
- Un esquema o un contrato compartido cambia por expand-contract, en pasos que no rompen la app.
- La reversibilidad que ve el usuario es un objetivo del PRD. La plantilla lo muestra: un interruptor por cliente en `## Los datos`.
- Cambiar una `D-n` ya sellada pasa por `producto.py aprobar --doc sdd --yes`. El comando lista los specs abiertos aprobados contra la versión anterior, y el leader los revisa.

Ejemplo propio. "D2: el emisor de correo va detrás del puerto de notificaciones. Descartada: llamar al SDK del proveedor desde cada caso de uso, porque cambiar de proveedor tocaría todos. Consecuencia: reemplazarlo toca un adaptador."

## Sección 10 — La primera rebanada es una bala trazadora

Cuando el blanco no se ve bien, hay dos formas de apuntar. Una es calcular todo antes: especificar cada requisito, amarrar cada incógnita y disparar una vez. La otra es disparar algo que deja rastro y corregir según dónde cae. La sección prefiere la segunda cuando los requisitos son vagos, la tecnología es poco conocida o el entorno va a cambiar antes de terminar (tip 15).

El código trazador es un camino delgado que conecta todas las piezas del sistema, de punta a punta, en el entorno real. Se escribe para quedarse, con la misma exigencia que el resto del producto. Lo único incompleto es la funcionalidad.

Qué se gana: el usuario ve pronto algo que funciona y corrige el rumbo. El equipo tiene una estructura donde trabajar y una base donde integrar a diario. El avance se mide por caso terminado, y no por un bloque que lleva semanas "casi listo". Si el primer intento no da en el blanco, se ajusta: poco código cambia rápido y barato.

No es un prototipo. El prototipo explora un aspecto y se tira. El trazador es el esqueleto del sistema final.

**En el arnés**

| Idea | Pieza que la cumple |
| --- | --- |
| Camino delgado de punta a punta | `F-1`, el walking skeleton de [`vertical-slice.md`](../../references/vertical-slice.md): UI o API, lógica, datos y tests, sin mocks de la infraestructura propia. |
| Es producto y no se tira | `F-1` pasa por spec, lista de tests, review, verify y cierre. |
| Engordar el esqueleto | Cada `F-n` siguiente es otra rebanada vertical sobre él, nunca una capa. |
| Integrar seguido | Una feature por cierre, con el postmerge medido (skill `code-complete-integracion-y-cambio`). |
| Corregir la puntería | Si falló el spec: re-aprobación, o enmienda cuando ya hay evidencia. Si falló el problema: el PRD, por `producto.py aprobar`. |

Donde la lógica completa aún no entra, `F-1` lleva una regla simple pero real. En una feature con IA, por ejemplo, es el baseline heurístico. Una función fingida no vale: ver `## Conflictos cerrados`.

## Sección 11 — Prototipos para aprender, no para entregar

Un prototipo es la forma barata de exponer un riesgo antes de pagarlo en producción. Se hace para aprender algo, y lo aprendido es lo único que se conserva (tip 16). Por eso no hace falta que sea código: una pizarra, unas notas adhesivas o un dibujo de la pantalla sirven para un flujo o una interfaz.

Como responde pocas preguntas, puede ignorar todo lo demás. Según lo que se pregunte, usa datos inventados, cubre un solo camino, omite el manejo de errores o no tiene interfaz. Si no puedes renunciar a esos detalles, lo que necesitas es una bala trazadora.

Merece prototipo lo que tiene riesgo: lo que nadie probó, lo crítico y lo que te incomoda. Los casos típicos son la arquitectura, los datos externos, un componente de terceros, el rendimiento y la interfaz. En un prototipo de arquitectura se mira si las responsabilidades y las colaboraciones están claras y si el acoplamiento es bajo. La comprobación que más sorpresas da es seguir un dato: de dónde sale, quién lo tiene y si está disponible cuando otro módulo lo pide.

El peligro es que alguien lo tome por producto. Hay que decir antes de mostrarlo que es desechable e incompleto. Si el contexto lo va a malinterpretar igual, conviene una bala trazadora. Las herramientas que la sección sugiere (Tcl, Visual Basic, Perl como pegamento) envejecieron y quedan fuera.

**En el arnés**

- Los prototipos sin código ya son parte del PRD y del SDD: el flujo dibujado dos veces, el pseudo-código del acuerdo y el diagrama Mermaid. Úsalos primero.
- El prototipo en código es el spike. Su dueño es la skill `code-complete-diseno-y-rutinas`: pregunta concreta, código mínimo, fuera del merge. `F-1` sigue siendo producto.
- Esta skill agrega el destino de la respuesta: una `D-n` con su `Descartada:`, o una línea de `## Riesgos`. Un prototipo sin respuesta escrita no enseñó nada.
- Como no se mergea, se escribe con lo que responda antes. Si la pregunta es de rendimiento absoluto, se mide en el stack real.
- Producto: lo dudoso del SDD se prueba antes del sí. Leader: si la duda aparece al escribir el spec, resuélvela antes de sellar.

## Sección 12 — Hablar el lenguaje del dominio

Cada lenguaje empuja hacia cierto tipo de solución. Vale para los lenguajes de programación y más para el vocabulario del negocio. La sección pide escribir con las palabras del dominio y, cuando conviene, ir más lejos: definir un lenguaje chico con el vocabulario y las reglas de ese dominio (tip 17).

Ese lenguaje puede quedarse en el papel, como notación para escribir el requisito. Si más adelante se implementa, el mismo texto que especifica pasa a ejecutarse, y un requisito nuevo se expresa en una línea más.

Hay grados. Un lenguaje de datos describe una estructura o una configuración. Uno imperativo se ejecuta. Puede ser un formato de una línea por regla o una gramática completa. El formato mínimo es fácil de leer para la máquina y puede volverse críptico. El legible cuesta más al inicio y se paga en mantenimiento. Una ventaja directa: los errores se pueden decir en términos del dominio. El usuario final no es el único dominio: operación y mantenimiento tienen el suyo.

Las herramientas de la sección (generadores de parsers de los años noventa, Perl, formatos de recursos de Windows) quedan fuera.

**En el arnés**

- El pseudo-código del PRD (`CUANDO ... ENTONCES ... Promesas:`) es ese lenguaje no ejecutable: el acuerdo, en palabras del negocio. Nunca código final.
- Los AC van en Given/When/Then con las mismas palabras. La norma `comunicacion` pide un solo término por cosa.
- El arnés usa lenguajes de datos chicos que un gate lee: `- F-1: nombre: resultado (cumple O1; requiere: F-m)`, `- D1: ... Descartada: ...`, `- AC-1 [costura: endpoint] [negativo]: ...`. Se escriben exactos.
- Error en términos del dominio. La norma `construccion` pide que cada AC con camino de error diga qué ve el usuario. "El plazo 45 no existe. Los plazos son 30, 60 y 90 días" sirve. "Violación de llave foránea" no.
- Implementar un lenguaje propio o un intérprete es una `D-n` con alternativa descartada, y solo si el eje de variación ya es real (norma `patrones`). Un AC no pide un patrón.

## Sección 13 — Estimar con supuestos a la vista

Un cálculo aproximado hecho a tiempo muestra lo inviable antes de construirlo (tip 18). También obliga a entender el sistema antes de comprometerse.

La precisión útil depende de quién pregunta y para qué. Eso se averigua primero. La unidad comunica la precisión: "unas tres semanas" promete menos que "15 días hábiles", aunque duren lo mismo.

De dónde sale el número. Primero, de alguien que ya lo hizo. Si no lo hay, de un modelo: entender qué se pregunta y con qué alcance, armar un modelo tosco, partirlo en componentes con sus parámetros y dar valor a cada uno. El esfuerzo va a los parámetros que multiplican o dividen el resultado. Los que solo suman pesan poco. Se calcula variando los críticos y se responde con los supuestos al lado. Un resultado raro no se descarta: suele decir que el modelo o la comprensión del problema están mal.

El calendario de un proyecto no sale de un cálculo inicial. Sale de la experiencia en ese mismo proyecto: se entrega un incremento y con eso se corrige el plan del siguiente (tip 19). Por lo mismo, un número pedido al pasar no se contesta al pasar. La sección también pide anotar cada estimado y compararlo con lo ocurrido.

**En el arnés**

- Cantidades. Si el volumen o la latencia importan, el `O-n` trae el número (norma `rendimiento`). El SDD estima el orden de magnitud de N. El detalle es de [`algoritmos-y-estructuras-clrs.md`](../../references/algoritmos-y-estructuras-clrs.md).
- El supuesto va junto a la cifra. Una cifra medida que el spec cita sale del árbol base de esa feature.
- Tiempo. La línea de una candidata no lleva estimación. Cada candidata cabe en 1 a 3 días. Si no cabe, se parte. Dueños: [`ingenieria-software-gergely-orosz.md`](../../references/ingenieria-software-gergely-orosz.md) y la skill `code-complete-integracion-y-cambio`.
- El plan se corrige con el código: después de cerrar `F-1`, se revisan el orden y el corte de las candidatas que siguen.

Ejemplo propio. "Exportar las facturas del mes" con 200.000 filas de 1 KB son unos 200 MB. No cabe en una respuesta armada en memoria. El supuesto (filas por mes) va en el PRD. La consecuencia (paginar o generar en segundo plano) es una `D-n`.

## Sección 36 — El requisito hay que excavarlo

Lo primero que el usuario dice rara vez es el requisito. Hay que preguntar hasta llegar a la necesidad (tip 51). Un requisito enuncia un resultado que el negocio necesita. Lo difícil es separarlo de lo que viene pegado.

Tres separaciones. Necesidad y política: "la nota de crédito sobre 500.000 pesos la aprueba el jefe de sucursal" mezcla las dos. La necesidad es que un monto sobre el tope requiera la aprobación de un rol autorizado. El tope y el rol son política de hoy, y van como dato. Necesidad e interfaz: "un botón verde para reenviar la factura" puede ser solo un ejemplo de "el usuario puede reenviar la factura". Necesidad y motivo: el porqué del pedido guía cada decisión que el spec no previó.

Para entender, hay que ponerse en el lugar de quien usa el sistema (tip 52). Para documentar, sirve el caso de uso: la descripción de un uso por su objetivo, con sus variantes y errores, en la notación que la audiencia entienda. No conviene sobreespecificar. Sirve el enunciado corto y general, siempre que siga siendo comprobable. La arquitectura, el diseño y la pantalla son respuestas a esa necesidad, y van en otro documento. Tampoco hace falta predecir cambios. Basta nombrar el concepto que dura (una fecha, un monto) y no su formato de hoy (tip 53).

El alcance crece de a un pedido. Se controla anotando quién pidió cada cosa, quién la aprobó y qué costó. Un glosario del proyecto evita que dos personas llamen distinto a lo mismo (tip 54). El documento se publica donde todos lo leen.

**En el arnés**

| Idea | Pieza que la cumple |
| --- | --- |
| Excavar | No se inventan requisitos. Cada hueco es una pregunta al usuario, una a la vez, con respuesta sugerida. |
| Pensar como usuario | La historia del PRD, con nombre y momento, antes y después. |
| Necesidad y política | La necesidad va en un `O-n`. Lo que cambia por cliente va en `## Los datos`, como el interruptor de la plantilla. |
| Necesidad y diseño | Dueño: skill `code-complete-prerrequisitos`. Un bloque de código final hace que `producto.py aprobar` se niegue. |
| Caso de uso | Historia, pseudo-código y AC en Given/When/Then. Cada promesa del Contexto tiene un caso nombrado en un AC. |
| Seguir el alcance | El gate anota cada `E-n` en el spec con quién, cuándo y qué AC tocó. `hallazgo.py` guarda lo que no entra. Una ficha nueva exige `add.py --yes --peso`. |
| Glosario | La norma `comunicacion`: un término canónico por cosa, sin sinónimos. |
| Publicar | `docs/` es el vault. Jira y Confluence, solo si el usuario lo pide. |

## Sección 37 — Encontrar las restricciones reales

Un problema parece imposible cuando las salidas obvias no funcionan y se insiste en ellas. La salida está en otra parte. Hay que distinguir las restricciones absolutas de las que solo se dan por supuestas. Las absolutas se respetan aunque molesten. Las otras se cuestionan.

La pregunta útil no es cómo salirse del marco. Es dónde está el marco de verdad, que suele ser más amplio de lo que se creía (tip 55). El método: anotar todos los caminos, también los que suenan absurdos, y explicar por qué cada uno no sirve, con prueba. Después se ordenan las restricciones y se acomoda primero la más restrictiva.

Cuando algo cuesta mucho más de lo esperado, conviene dar un paso atrás. Tres comprobaciones: que se esté resolviendo el problema y no un detalle lateral, que la forma elegida sea obligatoria, y que la tarea misma haga falta. A veces basta leer el requisito de otro modo para que el problema desaparezca.

**En el arnés**

| Restricción real | Restricción supuesta |
| --- | --- |
| Las reglas del stack que imprime el brief | "Siempre se hizo así" |
| Una `D-n` sellada, un `O-n` o un `NO-n` | Un control de pantalla que nadie pidió |
| Los gates y las rutas protegidas | Un plazo que nadie dijo |

- La lista de caminos descartados ya tiene formato: el `Descartada:` de cada `D-n`.
- "¿Hay que hacerlo?" termina en un `NO-n` o en `## Fuera de alcance`, con el sí del usuario.
- La reinterpretación no la decide el agente. Si cambia el problema, es el PRD por `producto.py aprobar`. Si cambia un AC con trabajo encima, es una enmienda.
- Si la restricción que estorba es una regla del stack, la salida es una `D-n` con alternativa descartada que el usuario aprueba.
- Durante la construcción, el freno a repetir el mismo intento ya existe: dos intentos sin verde, vuelta al último verde y pregunta.

## Sección 38 — La duda antes de empezar

La experiencia avisa antes de saber explicar por qué. Cuando algo incomoda al sentarse a escribir, conviene escuchar esa duda y darle tiempo hasta que tome forma (tip 56).

El riesgo es confundirla con las ganas de postergar: empezar algo nuevo siempre cuesta. La prueba que propone la sección es empezar una prueba de concepto en la parte que más preocupa. Si al poco rato aburre, era resistencia a empezar: se abandona y se arranca en serio. Si aparece que una premisa estaba mal, la duda tenía razón y se ahorró trabajo. En ambos casos hay que recordar que era un prototipo.

**En el arnés**

- Antes del sí, una duda no se guarda. Tiene tres salidas: una pregunta al usuario por formulario, un riesgo escrito en `## Riesgos`, o un spike acotado por una pregunta (Sección 11).
- El spec sigue en `Estado: draft` hasta el sí del usuario. Nada obliga a pedirlo con la duda adentro.
- Para un agente, la duda suele ser algo sin comprobar. La regla dura es no afirmar lo que no se puede comprobar. "Ninguna otra prueba cambia" es una medición, no una previsión.
- Si el terreno está listo o no, lo decide la lista de la skill `code-complete-prerrequisitos`.
- El freno contrario está en la Sección 39. Una duda con nombre se resuelve. No se tapa con más páginas de spec.

## Sección 39 — Cuánto especificar

Un spec deja de crecer cuando quien programa ya puede seguir solo con su oficio. Cumple tres funciones: comunica a quien implementa, deja registro a quien mantenga y fija el acuerdo con el usuario. La trampa es no saber parar.

Tres razones para parar. Ningún documento captura todo, y el usuario descubre lo que necesita cuando ve el sistema funcionando. El lenguaje natural no alcanza: hay tareas que se muestran más rápido de lo que se describen (tip 57). Y un diseño que no deja margen funciona como camisa de fuerza: muchas opciones aparecen recién al codificar.

De ahí la postura de la sección. Requisitos, diseño e implementación son caras de un mismo trabajo, y cada una informa a la anterior. El detalle fino se justifica en sistemas de vida crítica y en las interfaces que otros consumen. Fuera de eso cada página rinde menos. Un documento que se apoya solo en otros documentos, sin nada que corra, puede describir algo imposible de construir. Cuando el equipo se refugia en el documento, la salida es un prototipo o una bala trazadora.

**En el arnés**

| Idea | Pieza que la cumple |
| --- | --- |
| Parar a tiempo | 2 o 3 AC, con tope en `rules.max_acs_por_slice`. Plan vertical de hasta 5 pasos, sin código ni nombres de archivos. |
| Margen para quien implementa | Los AC dicen qué ve el usuario, nunca cómo. El orden de los tests, la partición de un paso y el refactor en verde los decide el implementer. |
| Vuelta del código al spec | La parada por una decisión de diseño no prevista, el hallazgo anotado y la enmienda. |
| Más detalle donde otro consume | Un contrato compartido declara su versión (norma `servicios`). Un endpoint con permisos lleva su AC `[negativo]`. |
| Mostrar en vez de describir | `F-1`, y `[costura: manual]` para un criterio visual. |

Parar no es dejar huecos. Cada promesa del spec tiene un caso en un AC. Una promesa sin caso llega al review sin implementar. El sello del spec antes del código se mantiene: ver `## Conflictos cerrados`.

## Sección 40 — El método es una herramienta

Los métodos de desarrollo se suceden, cada uno con sus seguidores, y casi todos pasan. Adoptar uno sin mirar el contexto propio trae decepción (tip 58).

La sección les señala tres límites. Sus diagramas muestran lo que entendió quien diseña. Muchas veces el usuario no los puede leer, así que aprueba una explicación y no el requisito. Sirve más mostrarle algo que funciona. Empujan a especializar: unos modelan datos, otros la arquitectura, otros juntan casos de uso, y se pierde la vista del conjunto. Y modelan relaciones estáticas donde el sistema necesita ser dinámico.

Adoptar un método cuesta: la productividad baja antes de subir. La recomendación es usarlo como una herramienta más, quedarse con lo que sirve y revisar el proceso de forma continua. Un resultado no vale más por lo que costó la herramienta ni por las páginas que ocupa (tip 59). El diagrama no es la aplicación.

**En el arnés**

- El usuario aprueba una historia en sus palabras, con el flujo de hoy y el de después. El diagrama Mermaid del SDD es para quien construye.
- El SDD pide diagramas Mermaid. UML aparte, tarjetas CRC o una wiki no son artefactos del arnés.
- El conjunto llega a cada rol por el brief: los `O-n` y las `D-n`, las reglas del stack, las lecciones y el impacto en otros repos.
- El proceso se mejora por dos caminos: una lección (`leccion.py`) y un cambio de regla en `rules`, que decide el usuario. Un agente no se salta un gate porque le parece ceremonia.
- Una herramienta o una librería nueva se nombra en el SDD o en el plan (norma `documentacion`). Su costo de adopción es el de la ola temprana (skill `code-complete-prerrequisitos`).
- Un sello tampoco prueba el contenido. `approve-spec` avisa si falta la cita de un `O-n`. Que la cita sea la correcta lo decide el usuario.

## Sección 45 — Lo que el usuario espera

Un sistema que cumple su especificación puede fracasar igual. El éxito se mide contra lo que el usuario esperaba. Un entregable excelente que no era lo esperado se vive como un fracaso. Pasarse de largo con algo que nadie pidió también.

El usuario llega con una imagen propia del resultado, aunque tenga huecos o pida algo que no se puede. Hay que decirle pronto dónde no se va a cumplir y dónde está pidiendo de menos, y repetirlo durante todo el desarrollo. El objetivo no es moldear lo que espera. Es que los dos entiendan lo mismo sobre qué se entrega y cómo. Las mejores herramientas son las que le muestran algo: la bala trazadora y el prototipo.

Con eso la entrega no trae sorpresas malas. La sección pide además una buena: superar por poco lo esperado (tip 69) con algún detalle de cara al usuario que cueste poco y no cargue el sistema, como ayuda en el lugar, un atajo o una instalación sin pasos manuales.

**En el arnés**

| Idea | Pieza que la cumple |
| --- | --- |
| Una misma idea, por escrito | `Hoy:` / `Despues:`, la historia, los `NO-n` y `## Fuera de alcance`. El usuario aprueba ese texto. |
| Decir pronto lo que no se puede | La pregunta con respuesta sugerida al redactar. El `NO-n` que lo deja dicho. |
| Mostrar | El ritual muestra el borrador o el spec enteros antes de preguntar. `F-1` deja algo que se puede usar. |
| Durante todo el desarrollo | Las paradas que preguntan, la enmienda en un solo formulario y los AC manuales que el agente no pudo comprobar. |
| El detalle que agrada | Se propone: otro AC si cabe en la rebanada, u otra candidata. Entra con el sí del usuario. |

Lo que ningún AC pide no se construye por iniciativa propia: ver `## Conflictos cerrados`.

## Conflictos cerrados

* Catalizar el cambio con disimulo, o actuar primero y avisar después (sec. 3), frente al sí explícito del usuario. Gana el arnés: nada entra al PRD, al spec ni al backlog sin su sí.
* Canjear calidad por fecha (sec. 4) frente a los gates. El usuario canjea alcance en `O-n`, AC y `## Fuera de alcance`. El agente no rebaja spec, review ni verify. Apagar una regla es decisión del usuario.
* Preparar por adelantado el cambio de despliegue o de proveedor (sec. 9) frente a YAGNI en el SDD. Gana el arnés: la reversibilidad se compra en las decisiones caras y en el adaptador que el SDD ya pide.
* Rutinas fingidas que se completan después dentro del código trazador (sec. 10) frente a `F-1` sin mocks. Gana el arnés: una regla simple pero real.
* Prototipo en código (sec. 11) frente a `F-1`. Manda la skill `code-complete-diseno-y-rutinas`: el spike no es la candidata y no se mergea.
* Invertir desde el inicio en un mini-lenguaje completo (sec. 12) frente a "un patrón solo con eje real". Gana el arnés: primero el formato simple, y el lenguaje propio solo como `D-n`.
* Escala de días, semanas y meses para un estimado, y bitácora de estimados (sec. 13), frente a la candidata sin plazo que cabe en 1 a 3 días. Ganan Orosz y el arnés: el tamaño se corrige partiendo la feature.
* Plantilla formal de casos de uso (sec. 36) frente a la historia del PRD y los AC en Given/When/Then. Ganan las plantillas del arnés.
* Especificación e implementación sin fronteras entre sí (sec. 39) frente al sello del spec antes del código. Gana el arnés: la vuelta del código al spec es la parada, el hallazgo o la enmienda.
* Desconfianza hacia el diagrama (sec. 40) frente al Mermaid obligatorio del SDD. Gana el arnés: el diagrama es para quien construye, y el usuario valida la historia.
* Desaconsejar la especialización por roles (sec. 40) frente al revisor aislado. Gana el arnés: el aislamiento es deliberado, y el contexto completo llega por el brief y el briefing.
* Tomar lo mejor de cada método y ajustarlo sobre la marcha (sec. 40) frente al flujo fijo de roles y gates. Gana el arnés: se mejora con una lección o con una regla que cambia el usuario.
* El detalle extra que sorprende al usuario (sec. 45) frente a la parada de alcance no pedido. Gana el arnés: se propone y entra con su sí.
