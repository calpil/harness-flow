# Normas de ingeniería: una lista para quien escribe y para quien revisa

Léelo cuando una norma no llegue a un rol, cuando quieras agregar o cambiar una,
o cuando el revisor bloquee por algo que el implementer dice no haber recibido.

## Qué problema resuelve

Las normas que salen de los libros de referencia vivían repartidas en prompts
distintos. El resultado, medido antes de este cambio:

- El briefing del revisor mandaba marcar sus violaciones como bloqueantes o
  mayores. El implementer en modo pair, que es el modo por defecto, no recibía
  ninguna: estaban solo en `agents/implementer.md`, el prompt del modo delegado
  en algunos hosts.
- OWASP, la construcción defensiva y STE100 se auditaban solo donde el revisor
  carga `agents/revisor.md`. Un host que recibe solo el briefing no las veía.
- El rol producto y el leader recibían unas sí y otras no, según la plantilla.

Ahora hay un registro, `scripts/normas.py`, y cada rol recibe su parte por la
salida de un script. Los prompts de `agents/` y `commands/` solo mandan a leer
esa salida: si contradicen al script, gana el script.

## El cuadro norma × rol

```bash
"$PY" "$H/normas.py" --cuadro      # exit 1 si una celda queda vacía
```

Son 13 normas y 5 columnas. Todas las celdas dicen "Sí" y un test falla si una
queda vacía (`tests/test_normas.py`).

| id | Norma | Referencia |
| --- | --- | --- |
| `datos` | Datos confiables (DDIA, Kleppmann) | `patrones-datos-ddia.md`, el mapa `ddia-kleppmann.md` y las skills `ddia-*` |
| `diseno` | Filosofía de diseño (Ousterhout) | `filosofia-diseno-ousterhout.md` |
| `refactor` | Dos sombreros y code smells (Beck, Fowler) | `patrones-gof-y-refactoring.md` |
| `patrones` | Design Patterns (GoF) | `design-patterns-gof.md` (mapa) y las skills `design-patterns-*` |
| `rendimiento` | Algoritmos y estructuras de datos (CLRS) | `algoritmos-y-estructuras-clrs.md` |
| `ia` | Ingeniería de IA (Chip Huyen) | `ai-engineering-chip-huyen.md` |
| `servicios` | Microservicios y sistemas distribuidos (Sam Newman) | `microservicios-sam-newman.md` |
| `construccion` | Construcción y programación defensiva (McConnell) | `code-complete-mcconnell.md` (mapa) y las skills `code-complete-*` |
| `seguridad` | Seguridad de aplicaciones (OWASP Top 10:2025, ASVS, SAMM) | `seguridad-owasp-y-zap.md` |
| `documentacion` | Versiones vigentes y documentación oficial (Context7) | `context7-documentacion-oficial.md` |
| `comunicacion` | ASD-STE100 y principios de Karpathy | `comunicacion-ste100-y-prompts.md` |
| `revision` | Entrega predecible y code review pragmático (Orosz) | `ingenieria-software-gergely-orosz.md` |
| `autonomia` | Autonomía y confianza en agentes (Feedback Loop, Agent Evals y Guardrails) | `autonomia-agentes-spacex.md` |

Cada norma dice a qué cambios aplica (`cuando`). Una feature sin llamadas a un
modelo de lenguaje no tiene nada que cumplir de la norma `ia`.

## Cómo llega a cada rol

| Rol | Script que la imprime | Qué recibe |
| --- | --- | --- |
| Producto | `producto.py borrador --doc prd\|sdd` | Lo que cada norma pide dejar en ese documento |
| Leader | `contexto.py brief --feature <id>`, con el spec sin sellar | Líneas `en el spec: ...` y lo que hará el implementer |
| Implementer, pair o delegado | `contexto.py brief --feature <id>` | Bloque `NORMAS DE INGENIERIA` |
| Revisor | `revision.py --feature <id> --briefing` | Una línea `- Audita ... [id]` por norma, con severidades, el comando que imprime cada referencia y el formato de `## Normas auditadas` |

- El bloque va fuera del recorte de `--max-lineas`: un brief recortado no lo pierde.
- Pair y delegado reciben lo mismo. No depende de `agents/implementer.md`.
- El briefing no repite el bloque del implementer: el revisor recibe qué
  auditar, no la lista de quien escribe.
- Para verlas sueltas: `"$PY" "$H/normas.py" --rol producto|leader|implementer|revisor [--doc prd|sdd]`.
- Para leer una referencia: `"$PY" "$H/normas.py" --ref <id>` (sus secciones), `--seccion <texto>` (una) o `--completa` (entera).

Es igual en Claude Code, Hermes, Codex, Grok, AGY y Kimi: todos corren los
mismos scripts. `commands/*.md` y `agents/*.md` solo los lee Claude Code (y Kimi
con el plugin), y por eso no llevan la lista: llevan la instrucción de leerla.

## Delegar: el brief es el paquete completo

Un agente que delega no anexa nada: pega el brief entero. El brief trae, además
de las reglas y las normas:

- **El protocolo de implementación**, en cualquier modo: TDD vertical (un test
  a la vez en la costura pública) y las 5 paradas. En modo delegado dice a quién
  devolver la pregunta.
- **El comando que imprime cada skill del stack**:
  `stack.py skill <nombre> --stack <id> [--repo <ruta>]`. Con `--repo` prefiere
  la copia instalada en el repo; sin ella usa la plantilla.
- **El comando que imprime cada referencia**: `normas.py --ref <id>`, con el id
  de una norma (`seguridad`, `comunicacion`...) o el nombre de un archivo de
  `references/` (`vertical-slice`). Solo, lista las secciones; con
  `--seccion <texto>` imprime una y con `--completa` la referencia entera. El
  brief y el briefing lo imprimen con `--feature <id> --raiz <ruta>`: la lectura
  queda registrada en la feature. El briefing del revisor trae el mismo comando.

Los dos comandos van impresos con el intérprete y el script en ruta absoluta.
Sirven en un subagente que no tiene `$PY` ni `$H`, y que no tiene permiso para
abrir un archivo fuera del proyecto. Salen con exit 2 si la skill o la
referencia no existe.

**La ruta que se imprime.** Es la ruta real de la instalación. Si un host llega
a la skill por un enlace (`~/.claude/skills/harness-flow` →
`~/.hermes/skills/software-development/harness-flow`), las dos rutas son los
mismos archivos: `entorno.py` exporta `H` con la ruta real, y por eso el brief
la muestra así. No hay una copia distinta en cada host.

**No se guarda en la memoria de un agente.** Que un agente recuerde "anexar las
skills y las referencias al delegar" solo vale para ese agente en ese host. La
garantía es del script: cualquier agente, en cualquier host, la recibe en el
brief.

## El invariante

Una norma cuyo incumplimiento el revisor clasifica como bloqueante o mayor tiene
siempre su instrucción para quien escribe. El revisor no bloquea por algo que al
implementer no se le dijo. Lo comprueba
`test_nada_que_el_revisor_bloquea_queda_sin_decir_a_quien_escribe`.

El revisor sigue clasificando una violación real como bloqueante o mayor. Lo que
cambió es que la lista es la misma en los dos lados.

## El resumen llega solo; la referencia se lee

El bloque `NORMAS DE INGENIERIA` trae de 2 a 7 líneas por norma. Es el resumen:
qué hacer y qué se audita. El porqué, los ejemplos y los casos límite están en la
referencia del libro o del estándar. La regla, para quien escribe y para quien
revisa:

- Si el cambio **toca la materia** de una norma (su `alcance`), se lee la
  referencia antes de escribir o de auditar. Si no la toca, no se carga.
- Una referencia no se lee entera para una duda puntual. Design Patterns pesa
  63 KB. Code Complete está partido en ocho skills, una por paso.

```bash
"$PY" "$H/normas.py" --ref seguridad                      # las secciones y su tamaño
"$PY" "$H/normas.py" --ref seguridad --seccion "A05"      # solo esa sección y sus hijas
"$PY" "$H/normas.py" --ref seguridad --completa           # la referencia entera
```

`--seccion` compara sin tildes ni mayúsculas contra el título. Si ninguna
sección se llama así, sale con exit 2 y muestra el índice: una salida vacía no
es un verde. `--indice` sigue valiendo: es lo mismo que no pasar opción.

## Skills de libro: un libro partido por paso o por capítulo

Una norma de cuatro líneas no lleva un libro entero. Cuatro libros entran además
como skills en `skills/<libro>-*/SKILL.md`. Tres van una por paso del arnés.
Designing Data-Intensive Applications va una por capítulo, más una del revisor
(decisión del usuario, 2026-12-19). Cada una trae `## Reglas del paso`,
`## Checklist` y un `##` por cada capítulo o sección que cubre. El registro es
`LIBROS` y `SKILLS_LIBRO` en `scripts/normas.py`.

| Paso | Code Complete (35 capítulos) | The Pragmatic Programmer (46 secciones) | Design Patterns (6 capítulos) |
| --- | --- | --- | --- |
| Producto y leader | `code-complete-prerrequisitos` (1 a 4) | `pragmatic-programmer-requisitos-y-enfoque` (3, 4, 9 a 13, 36 a 40, 45) | `design-patterns-cuando-entra-un-patron` (1 y 2) |
| Implementer | `code-complete-diseno-y-rutinas` (5 a 9) | `pragmatic-programmer-diseno-flexible` (7, 8, 26 a 30) | `design-patterns-creacionales` (3) |
| Implementer | `code-complete-datos-y-control` (10 a 19) | `pragmatic-programmer-paranoia` (21 a 25) | `design-patterns-estructurales` (4) |
| Implementer | `code-complete-pruebas-y-depuracion` (20, 22, 23) | `pragmatic-programmer-codigo-y-pruebas` (18, 31 a 35, 43) | `design-patterns-comportamiento` (5) |
| Implementer | `code-complete-refactor-y-rendimiento` (24 a 26) | | |
| Implementer | `code-complete-codigo-legible` (31 a 35) | | |
| Revisor | `code-complete-revision` (21) | `pragmatic-programmer-revision` (1, 2, 5, 6, 41) | `design-patterns-revision` (6) |
| Cierre | `code-complete-integracion-y-cambio` (27 a 30) | `pragmatic-programmer-automatizacion-y-entrega` (14 a 17, 19, 20, 42, 44, 46) | no tiene |

DDIA (12 capítulos, norma `datos`), una skill por capítulo:

| Cap. | Skill | Pasos |
| --- | --- | --- |
| 1 | `ddia-01-confiable-escalable-mantenible` | producto, leader |
| 2 | `ddia-02-modelos-de-datos` | producto, implementer |
| 3 | `ddia-03-almacenamiento-e-indices` | producto, implementer |
| 4 | `ddia-04-codificacion-y-evolucion` | implementer, cierre |
| 5 | `ddia-05-replicacion` | producto, implementer |
| 6 | `ddia-06-particionado` | producto |
| 7 | `ddia-07-transacciones` | leader, implementer |
| 8 | `ddia-08-problemas-distribuidos` | producto, implementer |
| 9 | `ddia-09-consistencia-y-consenso` | producto, implementer |
| 10 | `ddia-10-procesamiento-por-lotes` | implementer, cierre |
| 11 | `ddia-11-procesamiento-de-streams` | producto, implementer |
| 12 | `ddia-12-datos-derivados-y-correccion` | producto, cierre |
| — | `ddia-revision` (checklist de todo el libro) | revisor |

Cada libro tiene su mapa: [`code-complete-mcconnell.md`](code-complete-mcconnell.md),
[`pragmatic-programmer-hunt-thomas.md`](pragmatic-programmer-hunt-thomas.md),
[`design-patterns-gof.md`](design-patterns-gof.md) y
[`ddia-kleppmann.md`](ddia-kleppmann.md).

Hay dos clases de libro (`general` en `LIBROS`). Un libro **general** (Code
Complete, The Pragmatic Programmer) habla de todo cambio de código: tiene skill
en cada paso y sus skills se exigen en toda feature que cambia código.
Uno que no lo es (Design Patterns, un catálogo; DDIA, cuya norma no aplica a
todo cambio) se carga cuando su tema aparece: `approve-spec` y `close` no
avisan por él y sus skills se exigen solo cuando la fila de su norma
(`patrones`, `datos`) va como `si`.

**Cómo llega a cada paso.** `producto.py borrador`, `contexto.py brief` y
`revision.py --briefing` cierran con el bloque `SKILLS DE LIBRO PARA ESTE PASO`:
las del paso agrupadas por libro, el comando que imprime cada una y las que la
feature activa. El leader las recibe mientras el spec no está sellado o tiene
una enmienda en curso. Para el cierre: `normas.py --skills --paso cierre --feature <id>`.

```bash
"$PY" "$H/normas.py" --ref code-complete-revision                                   # sus secciones
"$PY" "$H/normas.py" --ref code-complete-revision --seccion checklist --feature 7   # solo la lista
"$PY" "$H/normas.py" --ref code-complete-diseno-y-rutinas --seccion "capitulo 8" --feature 7
"$PY" "$H/normas.py" --ref pragmatic-programmer-paranoia --seccion "seccion 25" --feature 7
"$PY" "$H/normas.py" --skills --paso implementer                                    # las de un paso
```

**Qué skills activa una feature** (`normas.skills_activadas`). Solo señales que
no dependen de una opinión:

| Señal | Skill |
| --- | --- |
| El diff crea un archivo de código nuevo que no es un test | `code-complete-diseno-y-rutinas` |
| El diff cambia un archivo de test | `code-complete-pruebas-y-depuracion` |
| La feature es `--kind bug` | `code-complete-pruebas-y-depuracion` y `pragmatic-programmer-codigo-y-pruebas` |
| Un AC pide rendimiento o refactor, o la feature es una normalización | `code-complete-refactor-y-rendimiento` |
| El spec tiene una enmienda en curso | `code-complete-integracion-y-cambio` |
| Una línea agregada en código que no es test maneja un error o un recurso (`try`, `catch`, `except`, `finally`, `defer`, `throw`, `raise`, `panic(`, una aserción, `.unwrap(`, `using (`, `.close(`) | `pragmatic-programmer-paranoia` |
| Una línea agregada en código que no es test declara un tipo con nombre de patrón (`CobroFactory`, `PgCobroAdapter`, `DescuentoStrategy`) | la skill de su familia: `design-patterns-creacionales`, `-estructurales` o `-comportamiento` |
| Una línea agregada en código o SQL que no es test agrega un índice, cambia un esquema, nombra una réplica, abre una transacción o bloquea filas, pone un timeout o un reintento, toma un lock distribuido, publica o consume eventos o maneja idempotencia; o el diff cambia un contrato (`.proto`, OpenAPI) o un job batch; o un AC declara concurrencia o reintento | la skill del capítulo de DDIA que lo trata (tabla completa en [`ddia-kleppmann.md`](ddia-kleppmann.md)) |

La misma declaración, o la de una interfaz (`interface`, `trait`, `protocol`,
`abstract class`, `type X interface`), detecta además la norma `patrones`: no
puede ir como `no` en el acta. Solo cuentan las declaraciones: usar una fábrica
que ya existía no introduce nada.

La palabra fuera de un AC no activa nada: el plan de todo spec dice "Refactor".
La misma señal general (código nuevo, un test) marca la skill de un solo
libro. La marca dice por cuál empezar; no decide qué se exige. `datos-y-control`,
`codigo-legible` y `diseno-flexible` no tienen señal: se listan en el paso del
implementer y las decide quien escribe.

**Qué exige el acta.** Cada skill pertenece a una norma. Las de Code Complete
son de `construccion`. Las de The Pragmatic Programmer se reparten: `paranoia`
y `codigo-y-pruebas` en `construccion`, las demás en `diseno`. Las de Design
Patterns son de `patrones`. Las trece de DDIA son de `datos`. Con una norma en
`si`, `gate.py revision` no sella si en la feature no se leyeron **todas** sus
skills de libro: 10 en `construccion`, 4 en `diseno`, 5 en `patrones`, 13 en
`datos`. El
usuario lo decidió así (2026-12-09): se lee todo, no solo la skill del revisor
y las activadas. El briefing de una feature con la regla las lista todas con
`[exigida, norma <id>]`. Leer una sección basta para que cuente. La regla es la misma
`require_consulta_normas`. Rige para los specs aprobados desde que existe:
`approve-spec` deja `skills_libro` en la primera aprobación. Un spec anterior se
sella con la referencia de la norma o con cualquiera de sus skills leída. Cada
libro dice desde cuándo se exige con su `marca` en `LIBROS`: las de DDIA, que
entraron después, se exigen solo a las features con `skills_ddia`. A una feature
aprobada antes, la fila `datos` se le sella con la referencia, como antes.

**Avisos, no bloqueos.** `approve-spec` avisa si el leader no leyó las skills
de su paso. `close` avisa si faltan las del cierre.

**Skills nativas.** `skills/` es la carpeta que Claude Code escanea en un
plugin: aparecen como `harness-flow:<skill>` y se activan por su descripción.
Hermes las encuentra al recorrer la carpeta de la skill y las suma a su índice
(`hermes skills list`). El usuario lo decidió así; `tests/test_indice_hermes.py`
fija que no entre nada más (ninguna plantilla de stack). Ese camino no pasa por
`normas.py` y no deja registro. Dentro de una feature se usa el comando.

**El texto de los libros no está en el repo.** Las skills resumen criterios con
palabras propias y citan el capítulo o la sección. Las checklists están
reescritas para el arnés y sus stacks, y los tips numerados no se copian. Donde
un libro y el arnés chocan, la skill lo dice en su sección de conflictos
cerrados y manda el arnés.

**Agregar un libro.** Una entrada en `LIBROS` (título, unidad, cuántas partes,
encabezado, mapa y si es general), sus skills en `SKILLS_LIBRO`, las carpetas
en `skills/` y el mapa en `references/`. `tests/test_skills_libro.py` falla si
una parte queda sin cubrir, si a un libro general le falta un paso, si a
cualquiera le falta la skill del revisor o si falta el mapa.

## Qué normas toca la feature: lo dicen el spec y el diff

Que una norma aplique no queda solo a criterio. `normas.materias_detectadas`
lee el spec y el diff de la feature y marca las normas con una señal que no
depende de una opinión:

| Señal | Normas |
| --- | --- |
| Un AC con costura `endpoint`, `api`, `http`, `rest`, `grpc`, `webhook`... | `seguridad` |
| Un AC con costura sobre la app (UI, endpoint o CLI), o una feature `--kind bug` | `autonomia` |
| El diff cambia un archivo de código | `diseno`, `refactor`, `construccion` |
| El diff toca un manifiesto o un lockfile | `documentacion` |
| El diff cambia un `.sql` o agrega una línea con SQL | `datos` |
| Una línea agregada usa un SDK o una API de modelo de lenguaje | `ia` |
| El diff agrega un posible secreto | `seguridad` |
| Una línea agregada declara una interfaz o un tipo con nombre de patrón | `patrones` |

- El brief marca esas normas con `TU FEATURE LA TOCA: <motivo>`.
- El briefing las lista en `MATERIAS DETECTADAS EN EL SPEC Y EL DIFF`.
- En el acta, una norma detectada **no puede ir como "no aplica"**.
- `rendimiento`, `servicios`, `comunicacion` y `revision` no tienen señal
  determinista: las decide quien revisa contra su `alcance`. Que una norma no
  salga detectada no quiere decir que no aplique. `patrones` solo se detecta por
  el nombre o por la interfaz declarada: un patrón sin ese nombre lo ve quien
  revisa.
- Un documento que solo nombra SQL o un SDK no cuenta: se miran archivos de código.

## Leer la referencia queda registrado

Los comandos del brief y del briefing traen `--feature <id> --raiz <ruta>`. Al
leer una sección o la referencia entera, `normas.py` anota la consulta:

- En `<raíz>/.git/harness-flow-consultas.jsonl` si la raíz es un repo git. Queda
  fuera del árbol: no ensucia el repo ni bloquea un cierre.
- En `harness/progress/harness-flow-consultas.jsonl` si la raíz no tiene `.git`
  (multi-repo).
- Ver solo el índice no cuenta como leer. Una sección que no existe tampoco.
- Si no puede anotar, imprime la referencia igual y lo avisa por stderr.

`gate.py revision` exige la consulta para cada norma que el acta marca `si`. La
puede haber hecho quien implementó o quien revisa: es de la feature. Quien sella
no la corre para destrabar el sello. Se apaga con
`rules.require_consulta_normas: false`; es decisión del usuario.

## El acta: una fila por norma

Antes, que una norma se hubiera auditado no quedaba escrito en ningún lado. Un
acta sin hallazgos de seguridad no distinguía "auditó OWASP y está limpio" de
"no lo miró". Ahora el acta del revisor lleva la sección `## Normas auditadas`:

```markdown
## Normas auditadas

| Norma | Aplica | Resultado | Cita o motivo |
|-------|--------|-----------|---------------|
| datos | no | - | el diff no escribe en base de datos ni publica eventos |
| seguridad | si | ok | internal/http/cobro.go:40 filtra por tenant; consulta parametrizada |
| construccion | si | mayor | internal/cobro/servicio.go:88 traga el error del gateway |
```

`gate.py revision` no sella si (`normas.problemas_acta`):

- falta la sección, o falta la fila de una norma del registro;
- `Aplica` no es `si` ni `no`, o un `no` no trae motivo;
- un `si` no trae resultado (`ok`, `bloqueante`, `mayor`, `menor`);
- un `ok` no dice qué se miró, o un hallazgo no cita `archivo:linea`;
- el veredicto es `approved` y una fila es `bloqueante` o `mayor`;
- una fila dice `no` y la norma está entre las detectadas en el spec o el diff;
- una fila dice `si` y la referencia de esa norma no se consultó en la feature.

**Rige para los specs nuevos.** `approve-spec` deja `normas_en_acta` en la primera
aprobación. Una feature cuyo spec se aprobó antes recibe estos problemas como
aviso y se sella: a una feature en curso no se le cambia la regla. Lo mismo vale
para la auditoría de dependencias en `close`.

Solo cuenta la tabla bajo ese encabezado. Una mención de la norma en otra parte
del acta, en un bloque de código o en un comentario HTML no es una fila. El
formato lo imprimen el briefing y `"$PY" "$H/normas.py" --acta`. La completa el
revisor: quien sella no la rellena.

El gate comprueba que el revisor respondió por cada norma. No comprueba que el
código la cumpla: eso sigue siendo del revisor.

## AC negativos

Un AC negativo dice qué pasa cuando NO debe funcionar: sin permiso, con entrada
inválida, fuera del límite. Se marca en su línea, igual que la costura:

```markdown
- AC-2 [costura: endpoint] [negativo]: sin token responde 401. `verificar: pytest tests/test_auth.py -q`
```

- `gate.py approve-spec` **no sella** un spec nuevo que tiene un AC con costura
  `endpoint`, `api`, `http`, `rest`, `grpc` o `webhook` y ningún AC `[negativo]`.
  `gate.py check-spec` lo muestra como aviso en un spec ya sellado: a una feature
  en curso no se le cambia la regla.
- El brief pide escribir el test de rechazo antes que el camino feliz.
- El revisor marca como hallazgo mayor un endpoint con permisos sin test de rechazo.
- Si la feature no tiene nada que rechazar, se dice en `## Fuera de alcance`
  (por ejemplo: "endpoint público sin auth: no aplica AC negativo"). Con eso
  `approve-spec` sella.

## Documentación vigente y Context7, por stack

Cada stack declara en su `manifest.json` dónde contrastar versiones y APIs. El
brief, el briefing y el borrador del SDD lo imprimen en el bloque
`DOCUMENTACION VIGENTE DEL STACK <id>`.

```json
"documentation": {
  "official_docs": "https://go.dev/doc/",
  "security_advisories": "https://pkg.go.dev/vuln/",
  "context7": {
    "library_id": "/golang/go",
    "ecosystem": "go",
    "suggested_queries": ["Go net/http routing and middleware"]
  }
},
"security_audit": {
  "command": "govulncheck ./...",
  "alternative_commands": ["./gradlew dependencyCheckAnalyze"],
  "findings_pattern": "has the following vulnerable packages",
  "minimum_version": "1.23.0"
}
```

| Clave | Para qué |
| --- | --- |
| `documentation.official_docs` | URL de la documentación oficial del stack |
| `documentation.context7.library_id` | Id real de Context7 (`/org/proyecto`). Se resuelve con `resolve-library-id`, no se inventa |
| `security_audit.command` | Escáner de dependencias que corre `stack.py auditar` |
| `security_audit.alternative_commands` | Otros escáneres válidos; corre el primero cuya herramienta exista. Opcional |
| `security_audit.findings_pattern` | Texto que delata hallazgos cuando el escáner sale con 0 (`dotnet list package --vulnerable`). Opcional |
| `security_audit.minimum_version` | Versión mínima recomendada del lenguaje o framework. Opcional |

La consulta a Context7 la hace el agente con el MCP de su host. Ningún script se
conecta a Context7. Cómo conectarlo por host:
[`context7-documentacion-oficial.md`](context7-documentacion-oficial.md).

`stack.py auditar --repo <ruta>` mide, no informa:

| Exit | Significado |
| --- | --- |
| 0 | El escáner corrió y está limpio |
| 1 | El escáner reportó hallazgos |
| 2 | No se pudo medir: escáner no instalado, stack sin escáner o repo sin stack |

Un exit 2 no es un verde. Un wrapper del repo (`./mvnw`, `./gradlew`) se busca
en el repo, no en el `PATH`. Con `--dast` (OWASP ZAP), las alertas `High`
marcan `FAIL` y elevan el exit a `1` (hallazgos); las `Medium`/`Low` quedan como
advertencias y sin Docker se marca `skipped` sin bloquear.

## Secretos y dependencias: se miden antes del cierre

Las etiquetas son del OWASP Top 10:2025 y llevan el año. La numeración cambió
respecto de 2021; la tabla de equivalencias está en
[`seguridad-owasp-y-zap.md`](seguridad-owasp-y-zap.md).

**Secretos (A07:2025).** El guardrail fijo `sin-secretos` mira las líneas
agregadas en cada punto donde corren los guardrails:

| Dónde | Cuándo |
| --- | --- |
| `guardrails.py check --feature <id>` | Antes de commitear |
| `gate.py verify` | Al medir los AC |
| Hook `pre-push` (`guardrails.py instalar-hook`) | Antes de subir |
| `revision.py --briefing` | Alerta para el revisor |
| `gate.py close` | Bloquea el cierre |

Antes corría solo en `close` y en el briefing: el secreto ya estaba en la
historia de la rama. No es una regla del proyecto, así que no se desactiva. La
única exención es `harness-ignore-secret` en la línea de un valor sintético de
prueba. Nunca imprime el valor: solo archivo, línea y regla.

**Dependencias (A03:2025).** Si el diff de la feature toca un manifiesto o un
lockfile, `gate.py close` exige la auditoría del escáner registrada:

```bash
"$PY" "$H/stack.py" auditar --repo <arbol-de-la-feature> --feature <id>
```

- El comando registra en la feature (`auditoria_deps`) el estado y la huella de
  los manifiestos. `close` y el briefing lo imprimen con la ruta ya puesta.
- Vale mientras los manifiestos no cambien. Si cambian, la huella cambia y
  `close` pide correrla de nuevo.
- `limpio` cierra. `hallazgos` y `sin_medir` bloquean.
- Cerrar con un resultado que no es limpio (vulnerabilidad heredada, sin escáner
  en la máquina) lo decide el usuario. El agente pregunta por formulario y, con
  su SÍ: `--aceptar "<motivo>" --yes --por <su nombre>`. `close` lo muestra como
  aviso, con el nombre y el motivo.
- `rules.require_auditoria_deps: false` lo baja a aviso. Es decisión del usuario.

## Los libros detras de las normas

Cada libro entra al flujo por las normas del registro (`scripts/normas.py`), no por este resumen. Lo que aporta cada uno:

- **A Philosophy of Software Design (John Ousterhout):** diseño guiado por módulos profundos (*Deep Modules*), erradicación de la sobre-fragmentación artificial (*classitis* y micro-funciones de 3 líneas), ocultamiento de información, absorción de complejidad técnica hacia abajo (*pull complexity downwards*), decisiones contrastadas (*design it twice*) y definición de errores fuera de la existencia. Ver [`references/filosofia-diseno-ousterhout.md`](filosofia-diseno-ousterhout.md).
- **Patrones de Datos Confiables (Martin Kleppmann - DDIA):** prevención de dual-write con Transactional Outbox atómico, Optimistic Concurrency Control (OCC) con versionado, Idempotency-Key en mutaciones y migraciones Expand-Contract. Ver [`references/patrones-datos-ddia.md`](patrones-datos-ddia.md). El libro entero (1.ª edición) entra además como trece skills, una por capítulo más la del revisor: confiabilidad y percentiles, modelos de datos, almacenamiento e índices, codificación y evolución, replicación, particionado, transacciones, fallas de red y de reloj, consistencia y consenso, batch, streams, y datos derivados y corrección. Ver [`references/ddia-kleppmann.md`](ddia-kleppmann.md).
- **Design Patterns (Gamma, Helm, Johnson, Vlissides):** un patrón es nombre, problema, solución y costo. Entra en un `D-n` si el eje ya es real, y en el código solo en el sombrero de refactor. El catálogo de los 23 no se copia: sigue en la referencia de GoF y Fowler. Capítulos 1 a 6 cerrados en el mismo archivo. El catálogo no genera el programa: el patrón es el blanco del refactor. Ver [`references/design-patterns-gof.md`](design-patterns-gof.md).
- **Code Complete (Steve McConnell):** la construcción (diseño detallado, código, depuración, integración y pruebas del desarrollador) es el centro del trabajo. El rol 0 prepara el terreno: problema en lenguaje de usuario, requisitos comprobables, arquitectura con alternativas y un 10–20 % del esfuerzo upstream. La clase de software de la feature (negocio, misión crítica, vida crítica) fija cuánto formalismo cabe. La estrategia de errores (corrección vs robustez) y la barricada defensiva quedan fijadas en el SDD. La Parte II lleva el diseño de clases y rutinas, la barricada defensiva y el pseudocódigo al implementer, sin sustituir el TDD de la costura. Las Partes III y IV son el checklist de datos y de control; el layout lo pone el formateador. La Parte V fija la calidad durante la construcción, el revisor junto al test, la depuración por hipótesis y el afinado solo con medición. La Parte VI fija el tamaño del sistema, el control del cambio, la integración por rebanadas y las herramientas que ya se usan. La Parte VII cierra el libro: el formateador manda el layout, el comentario dice el porqué, y el oficio es el hábito que los gates ya fijan. Partes I a VII cerradas en el mismo archivo. Ver [`references/code-complete-mcconnell.md`](code-complete-mcconnell.md).
- **Seguridad de Aplicaciones (OWASP Top 10:2025, ASVS, SAMM y ZAP; API y LLM Top 10; MASVS en móvil):** enfoque *Shift-Left* integral. El PRD delimita casos de abuso (*misuse cases*); el SDD modela fronteras de confianza (*Trust Boundaries*), barricadas y mitigación de SSRF/inyecciones; los specs exigen *Negative Acceptance Criteria*; el implementer programa defensivamente con parámetros vinculados y zero hardcoded secrets; el revisor aislado audita severidades bloqueantes/mayores; y `stack.py auditar --dast` ejecuta análisis dinámico DAST con OWASP ZAP contra endpoints o contratos OpenAPI. Ver [`references/seguridad-owasp-y-zap.md`](seguridad-owasp-y-zap.md).

- **Refactoring y los dos sombreros (Kent Beck, Martin Fowler):** primero el verde más simple, después el saneamiento en su propio commit. Catálogo de *code smells* (Primitive Obsession, Shotgun Surgery, Feature Envy, Middle Man) que el revisor clasifica. Ver [`references/patrones-gof-y-refactoring.md`](patrones-gof-y-refactoring.md).
- **Introduction to Algorithms (CLRS):** orden de crecimiento como criterio de revisión: sin consultas N+1, sin búsquedas lineales anidadas, sin concatenación en bucles. Ver [`references/algoritmos-y-estructuras-clrs.md`](algoritmos-y-estructuras-clrs.md).
- **AI Engineering (Chip Huyen):** las cinco capas de una llamada a un modelo, salida estructurada, timeout y reintentos, tope de iteraciones y defensa del prompt. Se cruza con el OWASP Top 10 for LLM Applications. Ver [`references/ai-engineering-chip-huyen.md`](ai-engineering-chip-huyen.md).
- **Building Microservices (Sam Newman):** una base por servicio, timeout y cortacircuito en toda llamada remota, contratos con versión o Expand-Contract, correlación en cada salto. Ver [`references/microservicios-sam-newman.md`](microservicios-sam-newman.md).
- **The Software Engineer's Guidebook (Gergely Orosz):** documentos de diseño con alternativa descartada, entregas de 1 a 3 días y code review sin nitpicking. Ver [`references/ingenieria-software-gergely-orosz.md`](ingenieria-software-gergely-orosz.md).
- **ASD-STE100 y los principios de Karpathy:** frases de hasta 20 palabras, voz activa, una idea por frase y sin alcance no pedido. Ver [`references/comunicacion-ste100-y-prompts.md`](comunicacion-ste100-y-prompts.md).
- **Context7 y documentación oficial:** ninguna API se escribe de memoria; se contrasta con la documentación vigente del stack. Ver [`references/context7-documentacion-oficial.md`](context7-documentacion-oficial.md).
- **Autonomía de agentes (Feedback Loop, Agent Evals, Guardrails):** el agente comprueba sobre la app, las skills se evalúan y lo que no se sigue se vuelve guardrail determinista. Ver [`references/autonomia-agentes-spacex.md`](autonomia-agentes-spacex.md).

## Agregar o cambiar una norma

1. Edita `NORMAS` en `scripts/normas.py`. Las cuatro partes son obligatorias:
   `producto` (`prd` o `sdd`), `spec`, `construye` y `audita`.
2. Pon en `audita` la severidad de cada hallazgo: `BLOQUEANTE`, `MAYOR` o `MENOR`.
3. Si citas una referencia nueva, créala en `references/` y agrégala a la tabla
   de `SKILL.md`.
4. Corre `"$PY" "$H/normas.py" --cuadro` y `tests/test_normas.py`.

No hace falta tocar `commands/`, `agents/` ni `SKILL.md`: el brief y el briefing
imprimen la norma nueva en la siguiente llamada.

## Qué está garantizado y qué no

- **Garantizado**: que cada rol recibe su parte, en cualquier host y en
  cualquier modo; que el revisor responde por cada norma en el acta; que un
  secreto en las líneas agregadas y un cambio de dependencias sin auditar no
  cierran.
- **No garantizado**: que el código cumpla una norma. Eso lo decide el revisor.
  Ningún script analiza el código contra las normas; los límites de capas sí los
  mide `check-architecture.py` de cada stack (ver
  [`arquitectura-heredada.md`](arquitectura-heredada.md)).
- **Garantizado**: que una norma con señal en el spec o el diff no se marca "no
  aplica", y que una norma marcada "si" tiene su referencia consultada en la
  feature.
- **No garantizado**: que el agente haya entendido lo que leyó. El registro
  prueba que el comando corrió; el criterio sigue siendo del revisor.
- **Garantizado**: que cada paso recibe sus skills de libro, y que una norma
  con skills en `si` no se sella sin todas sus skills leídas en la feature.
- **No garantizado**: que una skill cargada como skill nativa quede registrada.
  Solo el comando registra.

## Tests

- `tests/test_normas.py`: registro, cuadro, brief, briefing, AC negativos,
  documentación por stack, `auditar`, plan de refactor y textos por host.
- `tests/test_normas_consulta.py`: el acta por norma y `gate.py revision`, la
  referencia por índice y por sección, el comando para el revisor, el leader en
  una enmienda, secretos antes del cierre, auditoría de dependencias registrada,
  materias detectadas, consulta registrada y vigencia para specs nuevos.
- `tests/test_skills_libro.py`: el registro de skills de libro (las partes de
  cada libro una vez, frontmatter, secciones, enlaces, mapa), su lectura por comando,
  la entrega por paso, las señales que las activan, lo que exige el acta, los
  avisos de `approve-spec` y `close`, y la vigencia para specs nuevos.
- `tests/test_normativa_por_rol.py`: índice de skills, rol producto,
  restricciones de arquitectura y modo pair al aprobar el spec.
