#!/usr/bin/env python3
"""Normas de ingenieria del arnes: UNA fuente para quien escribe y para quien revisa.

Las normas que salen de los libros de referencia (DDIA, Ousterhout, Fowler y
GoF, CLRS, Chip Huyen, Sam Newman, McConnell, OWASP, Context7, ASD-STE100,
Orosz) vivian repartidas en prompts distintos. El briefing del revisor mandaba
marcar sus violaciones como bloqueantes o mayores, pero el implementer en modo
pair -el modo por defecto- no recibia ninguna, y el revisor de un host sin
`agents/revisor.md` no auditaba OWASP ni la construccion defensiva.

Aqui cada norma dice las tres cosas juntas: que escribe el leader en el spec,
que hace el implementer y que audita el revisor, y antes que eso que deja el rol
producto en el PRD y el SDD. `producto.py borrador` imprime lo del rol producto,
el brief (`contexto.py brief`) lo del leader y el implementer, y el briefing
(`revision.py --briefing`) lo del revisor.
Salen del mismo registro, asi que el revisor no puede bloquear por algo que a
quien escribio el codigo no se le dijo: tests/test_normas.py lo comprueba.

Una norma aplica solo si el cambio toca su materia (una feature sin llamadas a
un LLM no tiene nada que cumplir de la norma de IA). Eso lo dice `cuando`.

Que cada norma se miro queda escrito: el acta del revisor lleva la seccion
`## Normas auditadas`, una fila por norma, y `gate.py revision` no sella sin
ella (`problemas_acta`). Antes no se distinguia "audito OWASP y esta limpio" de
"no lo miro".

Las referencias se leen por indice, por seccion o enteras (`--ref <id>`,
`--seccion <texto>`, `--completa`): Code Complete pesa 118 KB y nadie lo abre
entero para una duda puntual. `--ref <id>` solo lista las secciones.

Tres cosas que el acta sola no garantizaba y ahora se miden:
- que norma toca el cambio no queda solo a criterio: `materias_detectadas` lee
  el spec y el diff, y una norma detectada no puede ir como "no aplica";
- leer la referencia deja rastro: `--feature <id>` registra la consulta, y una
  norma marcada "si" sin su referencia consultada no se sella;
- a una feature en curso no se le cambia la regla: todo esto rige para los specs
  aprobados desde que existe (`normas_en_acta` en el backlog); las anteriores
  reciben el aviso.

Un libro entero no cabe en una norma de cuatro lineas. Code Complete, The
Pragmatic Programmer y Design Patterns entran ademas como SKILLS DE LIBRO (`skills/<libro>-*/SKILL.md`,
`LIBROS` y `SKILLS_LIBRO`): una por paso del arnes, con sus reglas, su checklist y
el fondo de cada capitulo o seccion. Designing Data-Intensive Applications entra
con una skill por capitulo mas la del revisor (decision del usuario, 2026-12-19). El
brief, el briefing, el borrador del rol producto y el cierre listan las de su
paso, con el comando que las imprime y registra la lectura (`--ref <skill>`).
Cada skill pertenece a una norma. Con esa norma en `si`, el acta exige leidas
TODAS sus skills de libro (`skills_del_acta`; decision del usuario, 2026-12-09).
Las que el spec y el diff activan (`skills_activadas`) van marcadas: por esas se
empieza. Rige para los specs aprobados desde
que existe (`skills_libro` en el backlog; las de DDIA, desde que entraron:
`skills_ddia`). En Claude Code y en Hermes cargan
tambien como skills nativas; ese camino no deja registro.
"""
from __future__ import annotations

from pathlib import Path

REFERENCIAS = Path(__file__).resolve().parent.parent / "references"
SKILLS = REFERENCIAS.parent / "skills"

BLOQUEANTE, MAYOR, MENOR = "BLOQUEANTE", "MAYOR", "MENOR"

# Cada norma:
#   id, titulo, ref (archivo en references/), cuando (a que cambios aplica),
#   producto  -> {"prd": [...], "sdd": [...]}: lo que el rol producto deja en cada documento,
#   spec      -> lo que el leader deja escrito en el spec,
#   construye -> lo que hace quien implementa, en pair o delegado,
#   audita    -> [(severidad, texto)] que el revisor busca en el diff.
# Las cuatro partes son obligatorias en cada norma: es el cuadro norma x rol, y
# tests/test_normas.py falla si una celda queda vacia.
NORMAS: list[dict] = [
    {
        "id": "datos",
        "titulo": "Datos confiables (DDIA, Kleppmann)",
        "ref": "patrones-datos-ddia.md",
        "cuando": "el cambio escribe en una base de datos, publica eventos o expone una mutacion por red",
        # Las lineas que siguen a las cuatro primeras de cada lista salen de las skills `ddia-*`, una por
        # capitulo (decision del usuario, 2026-12-19): el detalle y el porque viven en ellas.
        "producto": {"sdd": [
            "Una `D-n` por cada decision de persistencia: que base, que consistencia entre "
            "servicios (Outbox o no), como se versionan las filas y como evoluciona el esquema.",
            "El modelo de datos (relacional por defecto; JSONB solo para un arbol que pertenece a una fila) y "
            "donde vive cada relacion muchos a uno y muchos a muchos.",
            "Los parametros de carga con su fuente (tasa promedio y de pico, lecturas frente a escrituras, el caso "
            "extremo) y las fallas que se toleran, cada una con su mecanismo.",
            "Si hay replicas: que lecturas van a ellas, si son sincronas o asincronas, el RPO, el RTO y como es el "
            "failover. Particionar entra solo con la cifra que lo obliga.",
            "El sistema de registro de cada dato y sus copias derivadas (cache, indice, modelo de lectura), con el "
            "camino ordenado que las alimenta y el atraso que toleran; que invariantes piden una sola verdad "
            "(unicidad, saldo, stock, un solo ejecutor) y quien los decide.",
            "La retencion y el borrado de cada dato personal, tambien en logs, eventos y copias derivadas.",
        ]},
        "spec": [
            "Si un AC muta estado por red o dispara un efecto externo, declara en el AC como se "
            "comporta el reintento (idempotencia) y la escritura concurrente.",
            "Si un AC lee justo despues de escribir y la lectura puede salir de una replica, una cache o una vista "
            "derivada, declara si el usuario ve su escritura de inmediato o con cuanto atraso.",
            "Si un AC consume eventos, declara que pasa si el mismo evento llega dos veces o fuera de orden.",
            "Si un AC cambia un esquema, un contrato o un evento, el spec lleva un AC `[invariante]` que prueba "
            "el lado viejo.",
            "Si un AC corre un job o un backfill, declara el corte, que correrlo de nuevo no duplica y como se "
            "revierte el dato.",
        ],
        "construye": [
            "Nunca guardes en la base y despues llames al broker o a una API externa: usa Transactional "
            "Outbox en la MISMA transaccion.",
            "Una entidad mutable que dos escritores pueden tocar se actualiza con control de concurrencia: "
            "operacion atomica con la guarda en el `WHERE`, control optimista (columna `version`, mirando las filas "
            "afectadas), `FOR UPDATE` o SERIALIZABLE. Read committed, el nivel por defecto de PostgreSQL, no "
            "evita actualizaciones perdidas.",
            "Una mutacion expuesta a la red acepta `Idempotency-Key` cuando el spec declara reintentos. La clave "
            "nace una vez por intencion del usuario y viaja igual en cada reintento.",
            "Un cambio de esquema va en Expand-Contract: nunca una migracion que rompa la version desplegada "
            "(borrar, renombrar, cambiar de tipo o volver obligatoria una columna en un solo paso).",
            "Un invariante que cruza filas (unicidad, cupo, saldo, una sola reserva) lo sostiene una restriccion "
            "`UNIQUE`/`CHECK`/`EXCLUDE`, un `FOR UPDATE` de la premisa o SERIALIZABLE con reintento: nunca un "
            "`SELECT` previo que decide y despues inserta.",
            "Repetir no duplica: el consumidor guarda el id del evento en la misma transaccion que su efecto y "
            "descarta el repetido; un job o un backfill lee de un corte fijo, se corre de nuevo sin duplicar y "
            "deja escrito como se revierte.",
            "Entre servicios no hay transaccion distribuida (XA, JTA, 2PC): Outbox, consistencia eventual y una "
            "compensacion con su AC.",
            "Una transaccion abortada por serializacion o por deadlock (`40001`, `40P01`) se reintenta entera, "
            "con tope y espera, sin efectos externos dentro.",
            "Un indice sobre una tabla con datos de produccion se crea sin bloquear escrituras "
            "(`CREATE INDEX CONCURRENTLY` o su equivalente).",
            "Nunca ordenes eventos de varias maquinas ni resuelvas un conflicto por reloj de pared; las duraciones "
            "se miden con el reloj monotonico. Un lock o un lease distribuido protege la escritura solo con un "
            "fencing token o una condicion de `version` en el recurso.",
        ],
        "audita": [
            (BLOQUEANTE, "doble escritura (Dual-Write): persistir y luego invocar un broker o una API "
                         "externa fuera de un Transactional Outbox atomico en la misma TX"),
            (MAYOR, "updates concurrentes de una entidad mutable sin control de concurrencia (operacion atomica "
                    "con guarda, OCC con `version`, `FOR UPDATE` o SERIALIZABLE)"),
            (MAYOR, "mutaciones de red no idempotentes cuando el spec declara reintentos"),
            (MAYOR, "migracion que rompe la version desplegada: borrar, renombrar, cambiar de tipo o volver "
                    "obligatoria una columna en un solo paso, sin Expand-Contract"),
            (MAYOR, "invariante que cruza filas sin proteccion: un `SELECT` previo que decide y despues inserta o "
                    "escribe (unicidad, cupo, saldo), sin restriccion `UNIQUE`/`CHECK`/`EXCLUDE`, sin `FOR UPDATE` "
                    "de la premisa y sin SERIALIZABLE"),
            (MAYOR, "repetir duplica: un consumidor que no descarta el evento repetido (la entrega es al menos una "
                    "vez) o un job o backfill que duplica al correrlo de nuevo"),
            (MAYOR, "transaccion distribuida (XA, JTA, 2PC) entre servicios en vez de Outbox y consistencia "
                    "eventual"),
        ],
    },
    {
        "id": "diseno",
        "titulo": "Filosofia de diseno (Ousterhout)",
        "ref": "filosofia-diseno-ousterhout.md",
        "cuando": "el cambio agrega o modifica modulos, clases o funciones",
        "producto": {"sdd": ["Cada componente se describe por su interfaz y lo que oculta. Diseña dos veces: "
                             "cada `D-n` nombra la alternativa descartada."]},
        "spec": ["En el plan vertical, nombra la interfaz publica que el slice agrega o cambia: "
                 "compacta, y sin exponer detalles de persistencia o transporte."],
        "construye": [
            "Modulos profundos: interfaz chica, implementacion completa. No desmenuces una funcion "
            "cohesiva en micro-metodos de 3 a 5 lineas.",
            "Ningun metodo pass-through: si solo reenvia argumentos con la misma firma, sobra o le falta abstraccion.",
            "Nada de esquema de BD, queries ni detalles de infraestructura en el dominio ni en lo que ve el cliente.",
            "Define los errores fuera de la existencia: un caso limite ordinario (coleccion vacia, borrado "
            "repetido) es flujo normal, no una excepcion.",
            "Los comentarios dicen contrato, invariante e intencion (que y por que), nunca parafrasean el codigo.",
            "La interfaz no exige un orden de llamadas que el tipo no muestra (inicializar antes de usar, abrir "
            "antes de agregar) ni depende de estado compartido oculto.",
        ],
        "audita": [
            (MAYOR, "metodos pass-through que solo reenvian llamadas sin abstraer"),
            (MAYOR, "acoplamiento temporal: una interfaz que solo funciona si se la llama en un orden que no "
                    "esta a la vista, o que depende de estado compartido oculto"),
            (MAYOR, "fuga de informacion entre capas (Information Leakage): esquema de BD, queries o "
                    "infraestructura en el dominio o hacia el cliente"),
            (MAYOR, "sobre-fragmentacion artificial (classitis, micro-funciones que dispersan el flujo)"),
            (MENOR, "comentarios que parafrasean la sintaxis en vez de documentar invariantes"),
        ],
    },
    {
        "id": "refactor",
        "titulo": "Dos sombreros y code smells (Beck, Fowler)",
        "ref": "patrones-gof-y-refactoring.md",
        "cuando": "todo cambio de codigo",
        "producto": {"sdd": ["El SDD no reserva abstracciones para features futuras: describe lo que el "
                             "sistema necesita hoy y deja el saneamiento al sombrero de refactor."]},
        "spec": ["El plan vertical separa lo que agrega comportamiento de lo que solo sanea: un refactor "
                 "amplio es su propio slice, no un paso escondido."],
        "construye": [
            "Sombrero 1 (Red -> Green): un test en la costura publica y el codigo mas simple que lo pasa. "
            "Sin jerarquias ni patrones en este paso.",
            "Sombrero 2 (refactor en verde): con el test verde, sanea los smells de abajo. Aplicalo tu, en "
            "pair y en delegado, dentro de los archivos que la feature ya toca y en su propio commit. Un "
            "refactor que cambia una interfaz publica o sale de esos archivos es una decision de diseno: "
            "parada (1).",
            "Un concepto del dominio (identificador, importe, estado) es un Value Object con validacion, "
            "no un `string` o `int` crudo.",
            "Un cambio conceptual toca un lugar: si te obliga a editar muchos archivos, mueve el "
            "comportamiento a donde viven sus datos (Move Method).",
            "Ninguna interfaz con una sola implementacion sin motivo de test, ni fabrica o abstraccion "
            "'por si acaso' que ningun AC pide.",
            "Commits separados: `feat:`/`fix:` para comportamiento, `refactor:` para saneamiento. Los "
            "tests existentes no se tocan durante el refactor.",
        ],
        "audita": [
            (MAYOR, "Primitive Obsession: identificadores o importes del dominio como strings/ints sin Value Objects"),
            (MAYOR, "Shotgun Surgery o Divergent Change: un cambio conceptual disperso en muchos archivos, "
                    "o una clase modificada por motivos dispares (BLOQUEANTE si rompe un limite de capa)"),
            (MAYOR, "Feature Envy: metodos que manipulan los atributos de otra clase en vez de delegarle"),
            (MAYOR, "Middle Man: clases o metodos que solo delegan sin aportar transformacion"),
        ],
    },
    {
        "id": "patrones",
        "titulo": "Design Patterns (GoF: Gamma, Helm, Johnson, Vlissides)",
        "ref": "design-patterns-gof.md",
        "cuando": "el cambio introduce una interfaz, una jerarquia, una fabrica o una indireccion",
        "producto": {"sdd": ["Un patron entra en una `D-n` solo si el eje de variacion ya es real, con su costo y "
                             "la alternativa descartada. El catalogo no disena el sistema."]},
        "spec": ["No pidas un patron en un AC: el AC describe comportamiento observable. Un patron entra "
                 "al plan solo si el eje de variacion ya existe en el codigo."],
        "construye": [
            "Un patron es el destino de un refactor cuando el eje ya es real, nunca el punto de partida "
            "del primer verde.",
            "Programa contra el puerto que el stack define, no contra la implementacion: Adapter en los "
            "puertos, Strategy o State en el dominio, Factory solo en el composition root.",
            "Si dudas entre un patron y una funcion, escribe la funcion.",
        ],
        "audita": [
            (MAYOR, "Speculative Generality: un patron o una abstraccion sin eje de variacion real, que "
                    "ningun AC pide (interfaz con una sola implementacion sin motivo de test, fabrica vacia)"),
            (MAYOR, "un patron aplicado fuera de su capa: fabricas o cableado fuera del composition root, "
                    "logica de negocio dentro de un Adapter"),
        ],
    },
    {
        "id": "rendimiento",
        "titulo": "Algoritmos y estructuras de datos (CLRS)",
        "ref": "algoritmos-y-estructuras-clrs.md",
        "cuando": "el cambio recorre colecciones, consulta persistencia o llama servicios dentro de un bucle",
        "producto": {"prd": ["Si el volumen o la latencia importan al usuario, el PRD da el numero "
                             "(cuantos registros, en cuanto tiempo)."],
                     "sdd": ["Para cada camino con volumen, el SDD nombra la estructura de datos o el indice "
                             "que lo sostiene y su orden de crecimiento."]},
        "spec": ["Si un AC procesa una coleccion o consulta por lote, declara el tamano esperado o el limite "
                 "que debe soportar."],
        "construye": [
            "Ninguna consulta a base de datos ni llamada HTTP dentro de un bucle: agrupa en batch "
            "(`IN (...)`, un solo viaje de red).",
            "Ninguna busqueda lineal anidada sobre listas: indexa por Map o Set antes de recorrer.",
            "Ninguna concatenacion de strings con `+=` en un bucle no acotado: usa un buffer o builder.",
            "Pre-aloca la coleccion cuando el tamano se conoce.",
        ],
        "audita": [
            (BLOQUEANTE, "consultas N+1: queries a base de datos o llamadas HTTP en bucles sin batching"),
            (MAYOR, "busquedas lineales anidadas O(N^2) sobre colecciones sin indexar"),
            (MAYOR, "concatenacion iterativa de strings en bucles sin buffer contiguo (StringBuilder)"),
            (MENOR, "colecciones de tamano conocido sin pre-alocar capacidad"),
        ],
    },
    {
        "id": "ia",
        "titulo": "Ingenieria de IA (Chip Huyen)",
        "ref": "ai-engineering-chip-huyen.md",
        "cuando": "el cambio llama a un modelo de lenguaje o construye un prompt",
        "producto": {"prd": ["Una feature con IA declara su respaldo determinista y como se mide que acierta "
                             "(Golden Dataset), no un 'se ve bien'."],
                     "sdd": ["Las capas de una llamada a un modelo van en el SDD: guardrail de entrada, armado de "
                             "contexto, modelo, salida estructurada y validador con cortacircuito."]},
        "spec": ["Si la feature llama a un LLM, declara en un AC el esquema de la salida y que pasa "
                 "cuando el modelo falla o devuelve algo invalido."],
        "construye": [
            "Toda llamada a una API de IA lleva timeout explicito y reintentos con backoff exponencial y jitter.",
            "Un bucle de auto-correccion o agentico tiene un tope estricto de 2 iteraciones; despues degrada o aborta.",
            "La salida de un LLM se consume como Structured Output (JSON Schema o Tool Calling), nunca con "
            "regex sobre texto libre.",
            "El input del usuario entra al prompt entre delimitadores semanticos, nunca concatenado crudo "
            "(Prompt Injection, OWASP Top 10 for LLM Applications).",
            "La salida de un LLM es entrada no confiable: validala antes de ejecutarla, renderizarla o pasarla "
            "a SQL, shell o una decision de permisos (Improper Output Handling); una tool del agente lleva el "
            "permiso minimo (Excessive Agency).",
        ],
        "audita": [
            (BLOQUEANTE, "llamadas a APIs de LLMs sin timeout ni reintentos resilientes (backoff + jitter)"),
            (BLOQUEANTE, "loops agenticos o de auto-correccion sin limite estricto de <= 2 iteraciones"),
            (MAYOR, "parsing de texto libre en lugar de Structured Outputs (JSON Schema / Tool Calling)"),
            (MAYOR, "concatenacion directa de inputs de usuario en prompts sin delimitadores semanticos "
                    "(Prompt Injection, OWASP Top 10 for LLM Applications)"),
            (MAYOR, "salida de un LLM usada sin validar en SQL, shell, HTML o una decision de permisos "
                    "(Improper Output Handling), o tools de agente con mas permiso del que el AC pide "
                    "(Excessive Agency)"),
        ],
    },
    {
        "id": "servicios",
        "titulo": "Microservicios y sistemas distribuidos (Sam Newman)",
        "ref": "microservicios-sam-newman.md",
        "cuando": "el cambio llama a otro servicio, publica un evento o cambia un contrato compartido",
        "producto": {"sdd": ["Los servicios se cortan por contexto delimitado, cada uno con su base. Cada "
                             "interaccion entre servicios dice si es sincrona o por eventos, y por que."]},
        "spec": ["Si un AC cambia un contrato que otro servicio consume, declara la version nueva o los "
                 "pasos Expand-Contract, y los repos afectados en `microservicios`."],
        "construye": [
            "Database per Service: nunca leas ni escribas la base de otro servicio; pasa por su API o sus eventos.",
            "Toda llamada remota lleva timeout explicito y cortacircuito.",
            "Un contrato compartido (API o evento) cambia con version o con Expand-Contract, nunca rompiendo "
            "al consumidor desplegado.",
            "Propaga `X-Correlation-ID` o `traceparent` en cada llamada saliente y en cada evento.",
        ],
        "audita": [
            (BLOQUEANTE, "acceso a la base de datos de otro servicio (violacion de Database per Service)"),
            (BLOQUEANTE, "llamadas remotas sin timeouts ni circuit breakers"),
            (BLOQUEANTE, "breaking changes de APIs o eventos sin version ni Expand-Contract"),
            (MAYOR, "omision de correlation IDs (X-Correlation-ID o traceparent) en llamadas remotas o eventos"),
        ],
    },
    {
        "id": "construccion",
        "titulo": "Construccion y programacion defensiva (McConnell, Code Complete)",
        "ref": "code-complete-mcconnell.md",
        "cuando": "todo cambio de codigo",
        "producto": {"sdd": ["El SDD fija la estrategia de errores (que falla en voz alta y que se degrada) y "
                             "donde esta la barricada que valida los datos externos."]},
        "spec": ["Cada AC con un camino de error dice que ve el usuario o el consumidor cuando falla, "
                 "segun la estrategia de errores del SDD."],
        "construye": [
            "Ningun error tragado: un `catch` o manejador registra el motivo y relanza o devuelve el fallo; "
            "nunca simula exito.",
            "Barricada defensiva: los datos externos se validan y convierten en el adaptador o puerto de "
            "entrada; el dominio no recibe datos sucios.",
            "Donde el SDD o el dominio exige correccion, no inventes un valor por defecto (saldo, folio, "
            "estado): falla.",
            "El formato lo decide el formateador del stack, no tu criterio.",
            "Quien abre un recurso (archivo, conexion, transaccion, suscripcion) lo libera en todos los caminos, "
            "tambien el de error, con el mecanismo del stack (`defer`, `using`, try-with-resources, `with`, `Drop`).",
        ],
        "audita": [
            (BLOQUEANTE, "errores tragados (OWASP A10:2025): `catch` vacios o manejadores que silencian la "
                         "falla y simulan exito (MAYOR si el fallo queda registrado pero no se propaga)"),
            (MAYOR, "ruptura de la barricada defensiva: el dominio procesa datos externos sin validar"),
            (MAYOR, "datos de negocio inventados (defaults no comprobados) donde se exige correccion estricta"),
            (MAYOR, "recurso que se abre y no se libera en algun camino (archivo, conexion, transaccion, "
                    "suscripcion), sobre todo en el de error"),
        ],
    },
    {
        "id": "seguridad",
        "titulo": "Seguridad de aplicaciones (OWASP Top 10:2025, ASVS, SAMM)",
        "ref": "seguridad-owasp-y-zap.md",
        "cuando": "el cambio expone un endpoint, consulta datos, llama a una URL externa o toca credenciales",
        "producto": {"prd": ["El PRD incluye los casos de abuso: quien podria usar mal la funcionalidad, "
                             "que datos sensibles toca y que no debe poder hacer."],
                     "sdd": ["El diagrama de componentes marca las fronteras de confianza. Autenticacion, "
                             "cifrado, rate limiting y salidas a URLs externas van como `D-n`."]},
        "spec": ["Todo AC que expone un endpoint o una accion con permisos lleva al menos un AC negativo, "
                 "marcado `[negativo]`: que pasa SIN permiso, con entrada invalida o fuera del limite. "
                 "Si la feature no tiene nada que rechazar, dilo en `## Fuera de alcance`."],
        "construye": [
            "Por cada AC `[negativo]` el test de rechazo (401/403/422 o el error de dominio) se escribe "
            "antes que el camino feliz de ese AC.",
            "Consultas siempre parametrizadas: ninguna concatenacion de parametros en SQL, NoSQL, shell o scripts; "
            "en frontends/vistas usa escape automatico y nunca `innerHTML`, `dangerouslySetInnerHTML`, "
            "`bypassSecurityTrustHtml` ni `Html.Raw` con datos no confiables.",
            "Ningun secreto, token, clave ni certificado en el codigo, los tests, los fixtures o los commits.",
            "Todo acceso a datos filtra por el tenant y el usuario autenticado: nada de IDs que otro puede adivinar.",
            "Valida JWT de forma estricta (firma, `iss`, `aud`, `exp`, nunca `alg: none`), protege cookies de sesion "
            "con `HttpOnly`/`Secure`/`SameSite` y aplica rate limiting en login y operaciones sensibles.",
            "Nunca deserialices entrada externa con `pickle.loads` o deserializadores binarios inseguros; "
            "registra eventos de seguridad sin volcar passwords, tokens ni PII en los logs.",
            "Una peticion saliente a una URL que viene de fuera se valida contra una lista permitida y "
            "bloquea IPs privadas y metadata de la nube.",
        ],
        "audita": [
            (BLOQUEANTE, "inyeccion (A05:2025): concatenacion dinamica de parametros en SQL/NoSQL, scripts o shell, "
                         "o XSS por HTML crudo sin sanitizar (`innerHTML`, `dangerouslySetInnerHTML`, "
                         "`bypassSecurityTrustHtml`, `Html.Raw`)"),
            (BLOQUEANTE, "secretos o credenciales en el diff o en los commits (A07:2025; claves criptograficas A04:2025)"),
            (BLOQUEANTE, "control de acceso roto (A01:2025): endpoints o queries que no filtran por tenant/usuario (IDOR)"),
            (BLOQUEANTE, "autenticacion rota (A07:2025): JWT sin validar firma/iss/aud/exp, algoritmo `none` o bypass de sesion"),
            (BLOQUEANTE, "deserializacion insegura (A08:2025): `pickle.loads` o deserializadores binarios sobre entrada no confiable"),
            (MAYOR, "SSRF (A01:2025): peticiones salientes a URLs externas sin lista permitida ni bloqueo de IPs privadas"),
            (MAYOR, "fuga en logs (A09:2025): passwords, tokens, secretos o PII expuestos en logs o trazas"),
            (MAYOR, "falta de tests negativos: endpoints con autenticacion o autorizacion sin un test de rechazo"),
            (MENOR, "configuracion insegura (A02:2025) y diseno inseguro (A06:2025): cabeceras de seguridad omitidas (CSP, HSTS, nosniff; "
                    "sin `X-XSS-Protection` obsoleta), cookies sin `HttpOnly`/`Secure`/`SameSite`, falta de "
                    "rate limiting en auth o stack traces expuestos"),
        ],
    },
    {
        "id": "documentacion",
        "titulo": "Versiones vigentes y documentacion oficial (Context7)",
        "ref": "context7-documentacion-oficial.md",
        "cuando": "el cambio agrega o sube una dependencia, o usa una API de una libreria o framework",
        "producto": {"sdd": ["El SDD declara la version mayor vigente de cada stack y de cada servicio externo, "
                             "contrastada con la documentacion oficial o Context7 del bloque del stack."]},
        "spec": ["Si el slice introduce una libreria o un servicio externo nuevo, nombralo en el plan: "
                 "es lo que el implementer contrasta contra la documentacion vigente."],
        "construye": [
            "Antes de usar una API de libreria o framework, contrastala con Context7 (`resolve-library-id`, "
            "`query-docs`) o con la documentacion oficial del stack: el bloque del stack trae el id y la URL.",
            "Ninguna API marcada como obsoleta (`@deprecated`).",
            "Si agregas o subes una dependencia, corre `stack.py auditar --repo <repo> --feature <id>`: "
            "exit 1 son vulnerabilidades, exit 2 es que no se pudo medir. Ninguno de los dos se da por bueno, "
            "y close se niega sin esa auditoria en verde.",
            "Sin Context7 ni acceso web, dilo en la evidencia con la lista de dependencias nuevas: no des "
            "la verificacion por hecha.",
        ],
        "audita": [
            (BLOQUEANTE, "dependencias nuevas con vulnerabilidades conocidas de severidad alta o critica "
                         "(cadena de suministro, OWASP A03:2025; corre `stack.py auditar --repo <repo> "
                         "--feature <id>` si el diff toca dependencias: close exige esa auditoria)"),
            (MAYOR, "uso de APIs obsoletas (`@deprecated`) o de una sintaxis que la documentacion vigente retiro"),
            (MAYOR, "auditoria de versiones sin hacer: si no tienes Context7 ni acceso web, escribe en el acta "
                    "'versiones y APIs sin contrastar' con la lista de dependencias nuevas"),
        ],
    },
    {
        "id": "comunicacion",
        "titulo": "Comunicacion ASD-STE100 y principios de Karpathy",
        "ref": "comunicacion-ste100-y-prompts.md",
        "cuando": "todo cambio",
        "producto": {"prd": ["Historias y criterios en frases de hasta 20 palabras, voz activa, sin sinonimos ambiguos."],
                     "sdd": ["Componentes e interacciones en diagramas Mermaid; ningun parrafo de mas de 3 lineas."]},
        "spec": ["Cada AC es atomico y comprobable en menos de 5 minutos: frases de hasta 20 palabras, voz activa."],
        "construye": [
            "Micro-reportes y evidencia en frases de hasta 20 palabras, voz activa, con `archivo:linea`.",
            "Sin alcance no pedido: lo que ningun AC pide no se escribe.",
        ],
        "audita": [
            (MENOR, "tu propia acta: cada hallazgo en una frase de hasta 20 palabras, voz activa, con "
                    "`archivo:linea`; sin parrafos decorativos"),
        ],
    },
    {
        "id": "revision",
        "titulo": "Entrega predecible y code review pragmatico (Gergely Orosz)",
        "ref": "ingenieria-software-gergely-orosz.md",
        "cuando": "todo cambio",
        "producto": {"prd": ["Objetivos y no-objetivos con nombre (`O-n`, `NO-n`); cada candidata cabe en 1 a 3 dias."],
                     "sdd": ["Cada `D-n` trae contexto, alternativa descartada y lo que queda fuera de alcance."]},
        "spec": ["El slice cabe en 1 a 3 dias y dice que queda fuera (`## Fuera de alcance`)."],
        "construye": [
            "Incrementos chicos: un paso que supera ~50 lineas o 3 archivos se parte.",
            "Regla del Boy Scout dentro del slice: deja lo que tocas un poco mejor, sin salir del alcance.",
        ],
        "audita": [
            (MENOR, "cero nitpicking: el formato y el estilo cosmetico no son hallazgos; las sugerencias van "
                    "a '## Observaciones' y NO abren otra ronda"),
        ],
    },
    {
        "id": "autonomia",
        "titulo": "Autonomia y confianza en agentes (Feedback Loop, Agent Evals y Guardrails)",
        "ref": "autonomia-agentes-spacex.md",
        "cuando": "todo cambio con UI, endpoints, bugs, nuevas lecciones/skills o limites entre modulos",
        "producto": {
            "prd": ["Cada flujo observable define como un agente lo comprueba por si mismo (costura E2E/app) "
                    "sin convertir al humano en cuello de botella."],
            "sdd": ["La estructura de modulos/features se disena con railes para agentes ('el camino mas corto "
                    "es el correcto'): fronteras verificables y guardrails deterministas en harness/guardrails.json."],
        },
        "spec": ["Todo AC con costura UI/endpoint se vincula al Feature Map (harness/feature-map.json) y "
                 "declara como verificarlo sobre la app; todo bug (--kind bug) exige reproduccion autonoma previa al fix."],
        "construye": [
            "Feedback Loop: ademas de unit tests, comprueba el comportamiento interactuando con la app/costura "
            "real usando harness/feature-map.json; en bugs, reproduce el fallo en rojo antes de editar codigo y "
            "registra comando y evidencia en `## Reproduccion` de docs/impl-<id>.md.",
            "Feature Map al dia: al agregar o cambiar rutas UI, endpoints o flujos, actualiza harness/feature-map.json "
            "con `feature_map.py registrar` antes de cerrar.",
            "Agent Evals: al crear o modificar una leccion/skill, evalua que los agentes la sigan con `evals.py` "
            "(corridas paralelas + juez aislado); si tras el tope de rondas siguen fallando, promueve la regla a "
            "guardrail determinista con `guardrails.py promover`.",
            "Guardrails: corre `guardrails.py check --feature <id>` antes de commitear; cero patrones prohibidos, "
            "cero comentarios narrativos de IA y cero imports cruzados entre capas internas de features distintas.",
            "No apagues un chequeo (`//nolint`, `eslint-disable`, `# type: ignore`, `#[allow]`, `@SuppressWarnings`) "
            "ni silencies un aviso del compilador: arregla la causa, o escribe al lado por que no aplica.",
        ],
        "audita": [
            (BLOQUEANTE, "violacion de guardrail determinista activo en el diff (patron prohibido, frontera "
                         "entre features rota o comentario bloqueado por harness/guardrails.json)"),
            (MAYOR, "feature con UI/endpoint sin entrada vigente en harness/feature-map.json o bug sin evidencia "
                    "verificable de reproduccion previa al fix en docs/impl-<id>.md"),
            (MAYOR, "atajo de acoplamiento entre modulos/features que rompe el aislamiento por funcionalidad"),
            (MAYOR, "chequeo apagado sin motivo escrito al lado (`//nolint`, `eslint-disable`, `# type: ignore`, "
                    "`#[allow]`, `@SuppressWarnings`) o aviso del compilador silenciado"),
            (MENOR, "leccion nueva/modificada sin eval vigente en evals.py o comentarios redundantes de IA"),
        ],
    },
]

PASOS = ("producto", "leader", "implementer", "revisor", "cierre")

# Los libros que entran como skills. `unidad`: como numera el libro sus partes
# (singular, plural). `partes`: cuantas tiene: las skills del libro las cubren una vez.
# `encabezado`: como empieza el `##` de cada parte en la skill. `mapa`: el archivo de
# references/ que dice que skill cubre que. `general`: el libro habla de todo cambio de
# codigo y tiene skill en cada paso; uno que no lo es (un catalogo, o un libro cuya norma
# no aplica a todo cambio) se carga cuando su tema aparece, y el sellado del spec y el
# cierre no avisan por el. `marca`: el campo del backlog que approve-spec pone en la primera
# aprobacion; el acta exige las skills del libro solo a las features que lo tienen. A una
# feature en curso no se le cambia la regla cuando entra un libro nuevo.
LIBROS: dict[str, dict] = {
    "code-complete": {"titulo": "Code Complete (McConnell)", "unidad": ("cap.", "caps."), "partes": 35,
                      "encabezado": "capitulo", "mapa": "code-complete-mcconnell.md", "general": True,
                      "marca": "skills_libro"},
    "pragmatic-programmer": {"titulo": "The Pragmatic Programmer (Hunt y Thomas)", "unidad": ("sec.", "secs."),
                             "partes": 46, "encabezado": "seccion", "mapa": "pragmatic-programmer-hunt-thomas.md",
                             "general": True, "marca": "skills_libro"},
    "design-patterns": {"titulo": "Design Patterns (GoF)", "unidad": ("cap.", "caps."), "partes": 6,
                        "encabezado": "capitulo", "mapa": "design-patterns-gof.md", "general": False,
                        "marca": "skills_libro"},
    "ddia": {"titulo": "Designing Data-Intensive Applications (Kleppmann)", "unidad": ("cap.", "caps."),
             "partes": 12, "encabezado": "capitulo", "mapa": "ddia-kleppmann.md", "general": False,
             "marca": "skills_ddia"},
}

# Skills de libro: el conocimiento de un libro, partido por paso del arnes.
#   id        -> carpeta en skills/ (y nombre de la skill nativa),
#   norma     -> la norma del registro a la que pertenece (su fila del acta la exige),
#   libro     -> clave de LIBROS,
#   capitulos -> las partes del libro que cubre (capitulos o secciones, segun el libro); vacio en
#                una skill del revisor que solo junta la checklist de las demas (`ddia-revision`),
#   pasos     -> donde se lista siempre,
#   para      -> que estas por hacer cuando la cargas.
# Que mas pasos la reciben lo decide `skills_activadas`, con senales del spec y el diff.
SKILLS_LIBRO: list[dict] = [
    {"id": "code-complete-prerrequisitos", "norma": "construccion", "libro": "code-complete",
     "capitulos": (1, 2, 3, 4), "pasos": ("producto", "leader"),
     "para": "antes de sellar el PRD, el SDD o el spec: problema, requisitos y arquitectura listos"},
    {"id": "code-complete-diseno-y-rutinas", "norma": "construccion", "libro": "code-complete",
     "capitulos": (5, 6, 7, 8, 9), "pasos": ("implementer",),
     "para": "antes de escribir una clase, un modulo o una rutina nueva (incluye la barricada y los errores)"},
    {"id": "code-complete-datos-y-control", "norma": "construccion", "libro": "code-complete",
     "capitulos": (10, 11, 12, 13, 14, 15, 16, 17, 18, 19), "pasos": ("implementer",),
     "para": "mientras escribes el cuerpo de una rutina: variables, nombres, tipos, condicionales y bucles"},
    {"id": "code-complete-pruebas-y-depuracion", "norma": "construccion", "libro": "code-complete",
     "capitulos": (20, 22, 23), "pasos": ("implementer",),
     "para": "al escribir la lista de tests y cada test, y cuando un test no pasa o la feature es un bug"},
    {"id": "code-complete-refactor-y-rendimiento", "norma": "construccion", "libro": "code-complete",
     "capitulos": (24, 25, 26), "pasos": ("implementer",),
     "para": "en el paso Refactor del ciclo y cuando un AC pide rendimiento"},
    {"id": "code-complete-revision", "norma": "construccion", "libro": "code-complete",
     "capitulos": (21,), "pasos": ("revisor",),
     "para": "al auditar el diff: como se inspecciona y que se mira de construccion, por checklist"},
    {"id": "code-complete-integracion-y-cambio", "norma": "construccion", "libro": "code-complete",
     "capitulos": (27, 28, 29, 30), "pasos": ("cierre",),
     "para": "al cerrar (verify, close, postmerge) y al cambiar un requisito o un spec ya aprobado"},
    {"id": "code-complete-codigo-legible", "norma": "construccion", "libro": "code-complete",
     "capitulos": (31, 32, 33, 34, 35), "pasos": ("implementer",),
     "para": "cuando dudas de un comentario, del formato o de un nombre que no se explica solo"},
    {"id": "pragmatic-programmer-requisitos-y-enfoque", "norma": "diseno", "libro": "pragmatic-programmer",
     "capitulos": (3, 4, 9, 10, 11, 12, 13, 36, 37, 38, 39, 40, 45), "pasos": ("producto", "leader"),
     "para": "antes de sellar el PRD, el SDD o el spec: requisitos que se descubren, decisiones reversibles, "
             "bala trazadora, prototipo y expectativas"},
    {"id": "pragmatic-programmer-diseno-flexible", "norma": "diseno", "libro": "pragmatic-programmer",
     "capitulos": (7, 8, 26, 27, 28, 29, 30), "pasos": ("implementer",),
     "para": "cuando creas un modulo o decides de que depende: DRY, ortogonalidad y desacoplamiento"},
    {"id": "pragmatic-programmer-paranoia", "norma": "construccion", "libro": "pragmatic-programmer",
     "capitulos": (21, 22, 23, 24, 25), "pasos": ("implementer",),
     "para": "cuando escribes un contrato, un manejo de error o un recurso que se abre y se cierra"},
    {"id": "pragmatic-programmer-codigo-y-pruebas", "norma": "construccion", "libro": "pragmatic-programmer",
     "capitulos": (18, 31, 32, 33, 34, 35, 43), "pasos": ("implementer",),
     "para": "mientras escribes el codigo y sus tests, y cuando un test no pasa: nada por coincidencia"},
    {"id": "pragmatic-programmer-revision", "norma": "diseno", "libro": "pragmatic-programmer",
     "capitulos": (1, 2, 5, 6, 41), "pasos": ("revisor",),
     "para": "al auditar el diff: ventanas rotas, duplicacion, acoplamiento y codigo por coincidencia"},
    {"id": "pragmatic-programmer-automatizacion-y-entrega", "norma": "diseno", "libro": "pragmatic-programmer",
     "capitulos": (14, 15, 16, 17, 19, 20, 42, 44, 46), "pasos": ("cierre",),
     "para": "al cerrar y preparar la entrega: todo versionado, ningun paso manual, trabajo firmado"},
    {"id": "design-patterns-cuando-entra-un-patron", "norma": "patrones", "libro": "design-patterns",
     "capitulos": (1, 2), "pasos": ("producto", "leader"),
     "para": "cuando alguien propone un patron, una interfaz o una jerarquia en el SDD o en el plan del spec"},
    {"id": "design-patterns-creacionales", "norma": "patrones", "libro": "design-patterns",
     "capitulos": (3,), "pasos": ("implementer",),
     "para": "en el paso Refactor, antes de introducir una fabrica, un builder o un singleton"},
    {"id": "design-patterns-estructurales", "norma": "patrones", "libro": "design-patterns",
     "capitulos": (4,), "pasos": ("implementer",),
     "para": "en el paso Refactor, antes de envolver, adaptar o componer objetos (Adapter, Decorator, Facade...)"},
    {"id": "design-patterns-comportamiento", "norma": "patrones", "libro": "design-patterns",
     "capitulos": (5,), "pasos": ("implementer",),
     "para": "en el paso Refactor, cuando un condicional crece por tipo o por estado (Strategy, State, Observer...)"},
    {"id": "design-patterns-revision", "norma": "patrones", "libro": "design-patterns",
     "capitulos": (6,), "pasos": ("revisor",),
     "para": "al auditar un diff que introduce una interfaz, una jerarquia, una fabrica o una indireccion"},
    # DDIA: una skill por capitulo (decision del usuario, 2026-12-19), todas de la norma `datos`.
    {"id": "ddia-01-confiable-escalable-mantenible", "norma": "datos", "libro": "ddia",
     "capitulos": (1,), "pasos": ("producto", "leader"),
     "para": "antes de sellar el PRD, el SDD o el spec: que confiabilidad, carga y latencia (percentiles) se "
             "promete, y como se opera y evoluciona"},
    {"id": "ddia-02-modelos-de-datos", "norma": "datos", "libro": "ddia",
     "capitulos": (2,), "pasos": ("producto", "implementer"),
     "para": "al decidir el modelo de datos en el SDD o al crear tablas y documentos: relacional, documento o "
             "grafo, y como se relacionan las entidades"},
    {"id": "ddia-03-almacenamiento-e-indices", "norma": "datos", "libro": "ddia",
     "capitulos": (3,), "pasos": ("producto", "implementer"),
     "para": "al elegir el motor o agregar un indice, y al separar la carga transaccional de la analitica"},
    {"id": "ddia-04-codificacion-y-evolucion", "norma": "datos", "libro": "ddia",
     "capitulos": (4,), "pasos": ("implementer", "cierre"),
     "para": "al cambiar un esquema, un contrato de API o el formato de un evento, y al cerrar: compatibilidad "
             "hacia atras y hacia adelante mientras conviven la version vieja y la nueva"},
    {"id": "ddia-05-replicacion", "norma": "datos", "libro": "ddia",
     "capitulos": (5,), "pasos": ("producto", "implementer"),
     "para": "al leer de una replica o disenar replicacion: retraso, leer lo propio, lecturas monotonas y "
             "conflictos de escritura"},
    {"id": "ddia-06-particionado", "norma": "datos", "libro": "ddia",
     "capitulos": (6,), "pasos": ("producto",),
     "para": "al disenar particionado o sharding en el SDD: clave, puntos calientes, indices secundarios y "
             "rebalanceo"},
    {"id": "ddia-07-transacciones", "norma": "datos", "libro": "ddia",
     "capitulos": (7,), "pasos": ("leader", "implementer"),
     "para": "al escribir un AC con escritura concurrente y al implementar una transaccion: aislamiento, "
             "actualizaciones perdidas, write skew y fantasmas"},
    {"id": "ddia-08-problemas-distribuidos", "norma": "datos", "libro": "ddia",
     "capitulos": (8,), "pasos": ("producto", "implementer"),
     "para": "al llamar por red, poner un timeout o un reintento, usar un reloj o tomar un lock o un lease"},
    {"id": "ddia-09-consistencia-y-consenso", "norma": "datos", "libro": "ddia",
     "capitulos": (9,), "pasos": ("producto", "implementer"),
     "para": "cuando algo necesita una sola verdad: unicidad, un lider, un orden total, un commit atomico "
             "entre sistemas o consenso"},
    {"id": "ddia-10-procesamiento-por-lotes", "norma": "datos", "libro": "ddia",
     "capitulos": (10,), "pasos": ("implementer", "cierre"),
     "para": "al escribir un job batch, un backfill o una migracion de datos, y al correrlos en el cierre"},
    {"id": "ddia-11-procesamiento-de-streams", "norma": "datos", "libro": "ddia",
     "capitulos": (11,), "pasos": ("producto", "implementer"),
     "para": "al publicar o consumir eventos: broker o log, CDC y outbox, event sourcing y consumidores "
             "idempotentes"},
    {"id": "ddia-12-datos-derivados-y-correccion", "norma": "datos", "libro": "ddia",
     "capitulos": (12,), "pasos": ("producto", "cierre"),
     "para": "en el SDD al derivar datos entre sistemas (cache, indice, modelo de lectura), y al cerrar: "
             "correccion de punta a punta, auditoria y datos personales"},
    {"id": "ddia-revision", "norma": "datos", "libro": "ddia",
     "capitulos": (), "pasos": ("revisor",),
     "para": "al auditar un diff que toca datos: la checklist de los 12 capitulos, en un solo lugar"},
]

# Skills de principios de trabajo: como se trabaja en cada paso, sea cual sea el tipo de tarea.
# No salen de un libro ni pertenecen a una norma del acta: `gate.py revision` las exige leidas
# en las features con playbook (`rules.require_playbook`), igual que las de libro.
SKILLS_PRINCIPIO: list[dict] = [
    {"id": "principios-enfoque", "pasos": ("producto", "leader"),
     "para": "antes de escribir el PRD, el SDD o el spec: objetivo, cambio minimo y decisiones con evidencia"},
    {"id": "principios-construccion", "pasos": ("implementer",),
     "para": "mientras implementas: rojo antes que verde, un cambio a la vez y nada de relleno"},
    {"id": "principios-revision", "pasos": ("revisor",),
     "para": "al revisar: evidencia y no confianza, el test falla sin el cambio, lo que sobra se quita"},
    {"id": "principios-entrega", "pasos": ("cierre",),
     "para": "al cerrar: verde medido, base al dia, entrega chica y reversible, y dejar limpio"},
]
STACKS = REFERENCIAS.parent / "assets" / "stacks"
_REF_STACK = r"stack:([a-z0-9][a-z0-9-]*)/([a-z0-9][a-z0-9-]*)"


def ruta_skill_stack(nombre: str) -> Path | None:
    """El SKILL.md de `stack:<stack>/<skill>`: una skill de la plantilla de un stack."""
    import re
    m = re.fullmatch(_REF_STACK, nombre or "")
    if not m:
        return None
    ruta = STACKS / m.group(1) / "skills" / m.group(2) / "SKILL.md"
    return ruta if ruta.is_file() else None


def comando(script: str, *args: str) -> str:
    """Un comando listo para pegar: interprete y script con ruta absoluta.

    El brief lo imprime para que un agente delegado lea una skill o una
    referencia sin tener `$PY`/`$H` en su entorno y sin depender de que su host
    le deje abrir archivos fuera del proyecto.
    """
    import re
    import shlex
    import sys

    def cita(x: str) -> str:   # un hueco como <nombre> se deja a la vista, sin comillas
        return x if re.fullmatch(r"<[\w -]+>", x) else shlex.quote(x)
    return " ".join(cita(x) for x in (sys.executable, str(Path(__file__).resolve().parent / script), *args))


def ruta_skill(nombre: str) -> Path | None:
    """El SKILL.md de una skill de libro o de principios. Solo las del registro: el nombre no sale de skills/."""
    if nombre not in {s["id"] for s in SKILLS_LIBRO} | {s["id"] for s in SKILLS_PRINCIPIO}:
        return None
    ruta = SKILLS / nombre / "SKILL.md"
    return ruta if ruta.is_file() else None


def ruta_referencia(nombre: str) -> Path | None:
    """Lo que nombra `nombre`: el id de una norma, un archivo de references/, una skill de libro o de
    principios, o una skill de stack (`stack:<stack>/<skill>`)."""
    de_skill = ruta_skill(nombre) or ruta_skill_stack(nombre)
    if de_skill is not None:
        return de_skill
    por_id = {n["id"]: n["ref"] for n in NORMAS}
    archivo = por_id.get(nombre, nombre)
    if not archivo.endswith(".md"):
        archivo += ".md"
    ruta = REFERENCIAS / archivo
    # Solo archivos de references/: el nombre no puede salir de la carpeta.
    return ruta if ruta.is_file() and ruta.resolve().parent == REFERENCIAS.resolve() else None


def nombre_ref(ruta: Path) -> str:
    """Con que nombre queda registrada la lectura de `ruta`: el archivo de references/ o el id de la skill."""
    return _id_ref(ruta) if ruta.name == "SKILL.md" else ruta.name


def _id_ref(ruta: Path) -> str:
    """Lo que se le pasa a `--ref` para volver a `ruta`."""
    if ruta.name != "SKILL.md":
        return ruta.stem
    try:
        partes = ruta.resolve().relative_to(STACKS.resolve()).parts     # <stack>/skills/<skill>/SKILL.md
        return f"stack:{partes[0]}/{partes[2]}"
    except (ValueError, IndexError):
        return ruta.parent.name


def referencia(norma: dict) -> str:
    """Ruta absoluta de la referencia de una norma: abrible desde cualquier host."""
    return str(REFERENCIAS / norma["ref"])


def _sin_tildes(texto: str) -> str:
    import unicodedata
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()


def _en_fence(lineas: list[str]) -> list[bool]:
    """True para cada linea dentro de un bloque de codigo: un `# titulo` ahi no es un encabezado."""
    import re
    abierto: tuple[str, int] | None = None
    out: list[bool] = []
    for ln in lineas:
        m = re.match(r"^[^\S\n]*(`{3,}|~{3,})(.*)$", ln)
        if m and abierto is None:
            abierto = (m.group(1)[0], len(m.group(1)))
            out.append(True)
        elif m and m.group(1)[0] == abierto[0] and len(m.group(1)) >= abierto[1] and not m.group(2).strip():
            abierto = None
            out.append(True)
        else:
            out.append(abierto is not None)
    return out


def secciones(texto: str) -> list[dict]:
    """Los encabezados de una referencia: nivel, titulo y el rango de lineas que cubre cada uno.

    Una seccion llega hasta el siguiente encabezado de su nivel o de uno mas alto:
    pedir `3. Guia` trae tambien `3.1` y `3.2`.
    """
    import re
    lineas = texto.splitlines()
    fences = _en_fence(lineas)
    cabezas = []
    for i, ln in enumerate(lineas):
        m = None if fences[i] else re.match(r"^(#{1,6})\s+(.+?)\s*#*\s*$", ln)
        if m:
            cabezas.append({"nivel": len(m.group(1)), "titulo": m.group(2).strip(), "desde": i})
    for k, c in enumerate(cabezas):
        c["hasta"] = next((o["desde"] for o in cabezas[k + 1:] if o["nivel"] <= c["nivel"]), len(lineas))
    return cabezas


def _de_feature(feature=None, raiz=None) -> list[str]:
    """Los argumentos que atan una consulta a una feature: con ellos queda registrada."""
    if feature is None:
        return []
    return ["--feature", str(feature)] + (["--raiz", str(raiz)] if raiz else [])


def lineas_indice(ruta: Path, feature=None, raiz=None) -> list[str]:
    """El indice de una referencia: cada seccion con su tamano, para pedir solo la que hace falta."""
    texto = ruta.read_text(encoding="utf-8")
    L = [f"# indice de {nombre_ref(ruta)} ({len(texto.splitlines())} lineas)"]
    for c in secciones(texto):
        L.append(f"{'  ' * (c['nivel'] - 1)}- {c['titulo']}  ({c['hasta'] - c['desde']} lineas)")
    de = _de_feature(feature, raiz)
    L.append("")
    L.append("para leer una seccion: " + comando("normas.py", "--ref", _id_ref(ruta), "--seccion", "<texto>", *de))
    L.append("para leerla entera:    " + comando("normas.py", "--ref", _id_ref(ruta), "--completa", *de))
    return L


def lineas_seccion(ruta: Path, busca: str) -> list[str] | None:
    """Las secciones cuyo titulo contiene `busca` (sin tildes ni mayusculas). None si ninguna."""
    texto = ruta.read_text(encoding="utf-8")
    lineas = texto.splitlines()
    aguja = _sin_tildes(busca).strip()
    if not aguja:
        return None
    L: list[str] = []
    cubierto = -1
    for c in secciones(texto):
        if aguja in _sin_tildes(c["titulo"]) and c["desde"] >= cubierto:   # una hija ya impresa no se repite
            L += lineas[c["desde"]:c["hasta"]] + [""]
            cubierto = c["hasta"]
    return L or None


def lineas_para_construir(con_spec: bool, feature=None, raiz=None,
                          detectadas: dict[str, str] | None = None,
                          activadas: dict[str, str] | None = None) -> list[str]:
    """El bloque del brief: lo que cumple quien escribe el spec y el codigo.

    `con_spec` agrega lo que el leader deja en el spec; se pide mientras el
    spec no esta sellado y mientras tiene una enmienda en curso. Despues solo
    queda lo que hace el implementer. Con `feature`, los comandos registran la
    consulta en esa feature. `detectadas` marca las normas que el spec o el diff
    de la feature ya tocan, y `activadas` las skills de libro (`skills_activadas`).
    """
    de = _de_feature(feature, raiz)
    detectadas = detectadas or {}
    L = ["", "=" * 72,
         "NORMAS DE INGENIERIA - las mismas que audita el revisor (su violacion es hallazgo)",
         "cada una aplica solo si el cambio toca su materia (`alcance`); detalle en " + str(REFERENCIAS) + "/<ref>",
         "Las lineas de abajo son el resumen. Si tu cambio toca la materia de una norma, LEE su referencia",
         "antes de escribir: trae el porque, los ejemplos y los casos limite que el resumen no tiene.",
         "  indice de una referencia: " + comando("normas.py", "--ref", "<id>", *de),
         "  una seccion:              " + comando("normas.py", "--ref", "<id>", "--seccion", "<texto>", *de),
         "para leer una referencia sin abrir el archivo: " + comando("normas.py", "--ref", "<id>", "--completa", *de),
         "El revisor deja en su acta una fila por norma (`## Normas auditadas`): lo que no cumplas queda escrito."]
    if de:
        L.append("Leer una seccion o la referencia entera con esos comandos queda registrado en la feature: "
                 "es la prueba de que se consulto.")
    if detectadas:
        L.append("TU FEATURE YA TOCA (detectado en el spec y el diff): " + ", ".join(detectadas)
                 + ". Lee esas referencias primero.")
    L.append("=" * 72)
    for n in NORMAS:
        toca = f" · TU FEATURE LA TOCA: {detectadas[n['id']]}" if n["id"] in detectadas else ""
        L.append(f"[{n['id']}] {n['titulo']} · alcance: {n['cuando']} · ref: {n['ref']}{toca}")
        if con_spec:
            L += [f"  en el spec: {x}" for x in n.get("spec", [])]
        L += [f"  - {x}" for x in n["construye"]]
    L += lineas_skills(("leader", "implementer") if con_spec else ("implementer",), feature, raiz, activadas)
    return L


def lineas_para_producto(doc: str) -> list[str]:
    """El bloque que recibe el rol producto al crear el borrador de `doc` (prd o sdd)."""
    L = ["", "=" * 72,
         f"NORMAS DE INGENIERIA - lo que el {doc.upper()} deja escrito (el spec, el codigo y el review las heredan)",
         "cada una aplica solo si el producto toca su materia; detalle en " + str(REFERENCIAS) + "/<ref>",
         "para leer una referencia sin abrir el archivo: " + comando("normas.py", "--ref", "<id>"),
         "=" * 72]
    for n in NORMAS:
        for x in n["producto"].get(doc, []):
            L.append(f"[{n['id']}] {n['titulo']} · ref: {n['ref']}")
            L.append(f"  - {x}")
    L += lineas_skills(("producto",))
    return L


# --- skills de libro: que se carga en cada paso -----------------------------

def _caps(capitulos, unidad: tuple[str, str] = ("cap.", "caps.")) -> str:
    """(5, 6, 7, 8, 9) -> 'caps. 5-9'; (20, 22, 23) -> 'caps. 20, 22-23'; (21,) -> 'cap. 21'."""
    tramos: list[list[int]] = []
    for c in sorted(capitulos):
        if tramos and c == tramos[-1][1] + 1:
            tramos[-1][1] = c
        else:
            tramos.append([c, c])
    texto = ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in tramos)
    return (unidad[0] if len(capitulos) == 1 else unidad[1]) + " " + texto


def _partes(skill: dict) -> str:
    """Las partes del libro que cubre una skill, con la unidad de ese libro: 'caps. 5-9', 'secs. 21-25'.

    Una skill sin partes propias (la del revisor de DDIA) junta la checklist de todo el libro.
    """
    if not skill["capitulos"]:
        return "checklist de todo el libro"
    return _caps(skill["capitulos"], LIBROS[skill["libro"]]["unidad"])


def skills_exigidas(paso: str, activadas: dict[str, str] | None = None) -> dict[str, str]:
    """skill -> por que hay que leerla en `paso`: las del paso y las que el spec y el diff activan."""
    activadas = activadas or {}
    out: dict[str, str] = {}
    for s in SKILLS_LIBRO:
        if paso in s["pasos"]:
            out[s["id"]] = f"es la skill del paso {paso}"
        elif s["id"] in activadas:
            out[s["id"]] = activadas[s["id"]]
    return out


def skills_del_acta(activadas: dict[str, str] | None = None, f: dict | None = None) -> dict[str, str]:
    """skill -> por que el acta la exige leida: todas las skills de libro.

    Decision del usuario (2026-12-09): con una norma en `si`, se leen todas sus
    skills, no solo la del revisor y las activadas. `problemas_acta` pide las de
    cada norma que va como `si`; las de una norma en `no` no se piden. El motivo
    dice cuales activa la feature: por esas se empieza.

    Con `f`, solo las de los libros cuya `marca` tiene la feature: un libro que
    entro despues de aprobado el spec no se le exige (su norma cae a la referencia).
    """
    activadas = activadas or {}
    out: dict[str, str] = {}
    for s in SKILLS_LIBRO:
        if f is not None and not f.get(LIBROS[s["libro"]]["marca"]):
            continue
        if s["id"] in activadas:
            out[s["id"]] = activadas[s["id"]]
        elif "revisor" in s["pasos"]:
            out[s["id"]] = "es la skill del paso revisor"
        else:
            out[s["id"]] = f"el acta exige todas las skills de libro de la norma {s['norma']}"
    return out


def lineas_skills(pasos: tuple[str, ...], feature=None, raiz=None,
                  activadas: dict[str, str] | None = None, exige=False) -> list[str]:
    """El bloque de skills de libro de un paso: cuales cargar, con que comando y cuales activa la feature.

    Primero las del paso y las que la feature activa; las demas quedan nombradas
    para quien necesita profundizar. Con `exige` (el briefing del revisor de una
    feature con `skills_libro`) salen todas, cada una marcada con la norma cuya
    fila del acta la pide leida (`skills_del_acta`). `exige` puede ser el conjunto
    de las que el acta pide: las demas salen sin la marca.
    """
    de = _de_feature(feature, raiz)
    activadas = activadas or {}
    propias = [s for s in SKILLS_LIBRO if exige or set(pasos) & set(s["pasos"]) or s["id"] in activadas]
    resto = [s for s in SKILLS_LIBRO if s not in propias]
    L = ["", "-" * 72,
         f"SKILLS DE LIBRO PARA ESTE PASO ({', '.join(pasos)}) - "
         + "; ".join(lib["titulo"] for lib in LIBROS.values()),
         "Cada una trae las reglas del paso, su checklist y el fondo de cada capitulo o seccion del libro.",
         "CARGA la que cubre lo que vas a hacer ANTES de hacerlo:",
         "  entera:         " + comando("normas.py", "--ref", "<skill>", "--completa", *de),
         "  solo checklist: " + comando("normas.py", "--ref", "<skill>", "--seccion", "checklist", *de),
         "  indice:         " + comando("normas.py", "--ref", "<skill>", *de)]
    if de and exige:
        L.append("Leerla con ese comando queda registrado en la feature. Con una norma en `si`, gate.py revision "
                 "no sella sin TODAS sus skills leidas: las marcadas [exigida, norma <id>]. Empieza por la del "
                 "revisor de cada libro y por las que la feature activa.")
    elif de:
        L.append("Leerla con ese comando queda registrado en la feature: con su norma en `si`, el acta del "
                 "revisor exige leidas todas las skills de libro de esa norma.")
    L.append("En Claude Code (harness-flow:<skill>) y en Hermes existen tambien como skill nativa. Ese camino "
             "no deja registro: dentro de una feature usa el comando.")
    L.append("-" * 72)
    for clave, lib in LIBROS.items():
        del_libro = [s for s in propias if s["libro"] == clave]
        if del_libro:
            L.append(f"  {lib['titulo']}:")
        for s in del_libro:
            activa = f" · TU FEATURE LA ACTIVA: {activadas[s['id']]}" if s["id"] in activadas else ""
            exigida = exige is True or (not isinstance(exige, bool) and s["id"] in exige)
            marca = f" [exigida, norma {s['norma']}]" if exigida else ""
            L.append(f"  - {s['id']} ({_partes(s)}): {s['para']}{activa}{marca}")
    if resto:
        L.append("  las demas, para profundizar: " + ", ".join(f"{s['id']} ({_partes(s)})" for s in resto))
    return L


ROLES = ("producto", "leader", "implementer pair", "implementer delegado", "revisor")


def cuadro() -> list[tuple[str, dict[str, bool]]]:
    """Norma x rol: True si el registro tiene que decirle a ese rol.

    Pair y delegado comparten `construye` a proposito: el brief es el mismo.
    """
    filas = []
    for n in NORMAS:
        construye = bool(n.get("construye"))
        filas.append((n["titulo"], {
            "producto": any(n.get("producto", {}).get(d) for d in ("prd", "sdd")),
            "leader": bool(n.get("spec")),
            "implementer pair": construye,
            "implementer delegado": construye,
            "revisor": bool(n.get("audita")),
        }))
    return filas


def lineas_cuadro() -> list[str]:
    L = ["| Norma | " + " | ".join(r.capitalize() for r in ROLES) + " |",
         "|---|" + "---|" * len(ROLES)]
    for titulo, celdas in cuadro():
        L.append(f"| {titulo} | " + " | ".join("Sí" if celdas[r] else "NO" for r in ROLES) + " |")
    return L


def lineas_para_revisar(feature=None, raiz=None) -> list[str]:
    """Las instrucciones de auditoria del briefing del revisor, una por norma.

    Llevan el comando que imprime la referencia, igual que el brief de quien
    escribe: un revisor en segundo plano puede no tener permiso para abrir un
    archivo fuera del proyecto, y con solo la ruta auditaba sin el libro.
    """
    de = _de_feature(feature, raiz)
    L = ["- Las normas de abajo traen el resumen de lo que se audita. Antes de auditar una norma que el diff toca, "
         "LEE su referencia: " + comando("normas.py", "--ref", "<id>", *de) + " lista sus secciones y "
         + comando("normas.py", "--ref", "<id>", "--seccion", "<texto>", *de) + " imprime una "
         "(`--completa` en vez de `--seccion` imprime la referencia entera)."
         + (" Leer una seccion o la referencia entera con ese comando queda registrado en la feature: "
            "gate.py revision no sella una norma marcada `si` cuya referencia no se consulto." if de else "")]
    for n in NORMAS:
        partes = "; ".join(f"{sev}: {texto}" for sev, texto in n["audita"])
        L.append(f"- Audita {n['titulo']} [{n['id']}] (alcance: {n['cuando']}; "
                 f"ref: {referencia(n)}). Detecta y clasifica: {partes}.")
    return L



# --- las consultas quedan registradas --------------------------------------

MODOS_QUE_LEEN = ("seccion", "completa")      # ver el indice no es leer la referencia


def ruta_consultas(raiz: Path) -> Path:
    """Donde se anotan las consultas de un proyecto.

    Fuera del arbol cuando la raiz es un repo git (`<git-dir>/`, como el registro
    de copias de stack): una consulta no ensucia el repo ni bloquea un cierre. En
    una raiz sin `.git` (multi-repo) va con el resto del estado del arnes.
    """
    return _rutas_consultas(raiz)[0]


def _rutas_consultas(raiz: Path) -> list[Path]:
    """Donde se escribe (primero) y donde ademas se lee.

    Se leen los dos lugares: una raiz sin `.git` que despues se vuelve repo no
    pierde las consultas que ya tenia anotadas.
    """
    raiz = Path(raiz)
    import comun
    en_arnes = comun.ruta_arnes(raiz, "progress/harness-flow-consultas.jsonl")
    if not isinstance(en_arnes, Path):
        # Proyecto en Firestore: las consultas viven con el resto del estado, y cuentan
        # desde cualquier maquina. Las que quedaron en .git de antes de migrar se leen igual.
        return [en_arnes, raiz / ".git" / "harness-flow-consultas.jsonl"]
    en_git = raiz / ".git" / "harness-flow-consultas.jsonl"
    return [en_git, en_arnes] if (raiz / ".git").is_dir() else [en_arnes]


def registrar_consulta(raiz: Path, feature, ref: str, modo: str, seccion: str | None = None) -> bool:
    """Anota que se leyo `ref` para `feature`. False si no se pudo escribir (no rompe la lectura)."""
    import json
    from datetime import datetime, timezone
    linea = {"feature": str(feature), "ref": ref, "modo": modo,
             "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    if seccion:
        linea["seccion"] = seccion
    try:
        destino = ruta_consultas(raiz)
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("a", encoding="utf-8") as fh:      # una linea por consulta: dos agentes no se pisan
            fh.write(json.dumps(linea, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def consultadas(raiz: Path, feature) -> set[str]:
    """Los archivos de referencia que se leyeron (una seccion o entera) para `feature`."""
    import json
    raiz = Path(raiz)
    import comun
    lineas: list[str] = []
    for ruta in (raiz / ".git" / "harness-flow-consultas.jsonl",
                 comun.ruta_arnes(raiz, "progress/harness-flow-consultas.jsonl")):
        try:
            lineas += ruta.read_text(encoding="utf-8").splitlines()
        except OSError:
            continue
    out = set()
    for ln in lineas:
        try:
            d = json.loads(ln)
        except ValueError:
            continue                                          # una linea cortada no invalida las demas
        if isinstance(d, dict) and d.get("feature") == str(feature) and d.get("modo") in MODOS_QUE_LEEN:
            out.add(str(d.get("ref")))
    return out


# --- que normas toca el cambio ---------------------------------------------

_EXT_CODIGO = frozenset((".go", ".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".cs", ".java", ".kt",
                         ".kts", ".rs", ".swift", ".rb", ".php", ".scala", ".vue", ".sql", ".tf", ".sh"))
_LLM_PATRON = (r"\b(?:anthropic|openai|langchain|llama_index|llamaindex|vertexai|generativeai|genai|"
               r"bedrock-runtime|mistralai|cohere|ollama)\b|@anthropic-ai/sdk|@ai-sdk/|"
               r"chat\.completions|messages\.create\(")
_SQL_PATRON = r"\b(?:SELECT\s+[\w*,.\s()]+?\s+FROM|INSERT\s+INTO|UPDATE\s+[\w.\"`]+\s+SET|DELETE\s+FROM|CREATE\s+TABLE|ALTER\s+TABLE)\b"


_EXT_RUTINAS = _EXT_CODIGO - {".sql", ".tf"}
_TEST_PATRON = (r"(?:^|/)(?:tests?|__tests__|spec|e2e)/"
                r"|(?:_test\.(?:go|py|rs)|\.test\.[jt]sx?|\.spec\.[jt]sx?|Tests?\.cs|Tests?\.java|Test\.kt|Tests?\.swift)$"
                r"|(?:^|/)test_[^/]+\.py$")
_RENDIMIENTO_PATRON = (r"\b(?:rendimiento|latencia|performance|throughput|p(?:50|9[059]|999)|percentil\w*|"
                       r"optimiz\w*|refactor\w*)\b")
# Manejo de errores o de recursos en una linea agregada: lo que la skill de paranoia cubre.
_ERRORES_PATRON = (r"\b(?:try|catch|except|finally|defer|throw|raise)\b|\b(?:panic|recover|assert\w*)\(|\.unwrap\(|"
                   r"\busing\s*\(|\busing\s+var\b|\bwith\s+open\(|\.(?:close|Close|Dispose)\(")


# Un tipo declarado con nombre de patron, por familia del catalogo (GoF, capitulos 3 a 5).
_FAMILIAS_PATRON = (
    ("design-patterns-creacionales", "Factory|Builder|Singleton|Prototype"),
    ("design-patterns-estructurales", "Adapter|Bridge|Composite|Decorator|Facade|Flyweight|Proxy"),
    ("design-patterns-comportamiento", "Strategy|Observer|Visitor|Mediator|Memento|Interpreter|Command|"
                                       "ChainOfResponsibility"),
)
# DDIA: lo que una linea agregada de codigo o SQL (no un test) hace con los datos, y la skill
# del capitulo que lo trata. Solo marcan por cual empezar: con `datos | si` el acta exige todas.
_SENALES_DDIA = (
    ("ddia-02-modelos-de-datos", r"(?i)\bCREATE\s+TABLE\b|\bWITH\s+RECURSIVE\b|\bjsonb\b|@db\.Json\b",
     "crea una tabla, una columna JSON o una jerarquia"),
    ("ddia-03-almacenamiento-e-indices",
     r"(?i)\bCREATE\s+(?:UNIQUE\s+)?INDEX\b|\b(?:CREATE|REFRESH)\s+MATERIALIZED\s+VIEW\b|@Index\(|\.HasIndex\(|"
     r"@@index\(|\bdb_index\s*=\s*True", "agrega un indice o una vista materializada"),
    ("ddia-04-codificacion-y-evolucion",
     r"(?i)\bALTER\s+TABLE\b|\bDROP\s+COLUMN\b|\bRENAME\s+(?:COLUMN|TO)\b|DisallowUnknownFields|"
     r"FAIL_ON_UNKNOWN_PROPERTIES|forbidNonWhitelisted", "cambia un esquema o como se leen los campos"),
    ("ddia-05-replicacion",
     r"(?i)read[_-]?replica|(?<![a-z])replica[_-]?(?:url|dsn|host|pool|db|datasource|conn)|"
     r"(?<![a-z])reader[_-]?(?:endpoint|url|dsn|host|pool)|target_session_attrs|ApplicationIntent\s*=\s*ReadOnly|"
     r"pg_last_wal_(?:replay|receive)_lsn|pg_current_wal_lsn|synchronous_(?:commit|standby_names)|"
     r"replication[_-]?lag", "lee o configura una replica"),
    ("ddia-07-transacciones",
     r"\bBEGIN\b|\bSTART TRANSACTION\b|\.Begin(?:Tx)?\(|[Bb]eginTransaction|@Transactional|\$?\btransaction\(|"
     r"\bFOR (?:NO KEY )?(?:UPDATE|SHARE)\b|\bSERIALIZABLE\b|\bREPEATABLE READ\b|IsolationLevel|ISOLATION LEVEL|"
     r"\bversion\s*=\s*version\s*\+\s*1\b|\bAND\s+version\s*=|\b40001\b|\b40P01\b|ON CONFLICT\b.*\bDO UPDATE\b",
     "abre una transaccion, bloquea filas o fija el aislamiento"),
    ("ddia-08-problemas-distribuidos",
     r"(?i)(?<!set)time_?out|retr(?:y|ies)\b|backoff|heartbeat|\blease|fencing|circuit_?breaker",
     "pone un timeout, un reintento o un lease"),
    ("ddia-09-consistencia-y-consenso",
     r"(?i)advisory_(?:xact_)?lock|pg_try_advisory|redlock|distributed_?lock|leader_?elect|\betcd\b|zookeeper|"
     r"\bShedLock\b|@SchedulerLock\b|\bSETNX\b|\bADD\s+CONSTRAINT\s+\w+\s+UNIQUE\b|\bUNIQUE\s*\(|\.IsUnique\(|"
     r"\bunique\s*[=:]\s*true\b|\bXA(?:Resource|DataSource|Connection)\b|JtaTransactionManager|"
     r"\bPREPARE\s+TRANSACTION\b", "toma un lock distribuido, declara unicidad o usa XA"),
    ("ddia-10-procesamiento-por-lotes",
     r"@Scheduled\s*\(|@Cron\s*\(|\bcron\.New\s*\(|\bIHostedService\b|\bBackgroundService\b|\bschedule\.every\b",
     "programa un job"),
    ("ddia-11-procesamiento-de-streams",
     r"(?i)\b(?:kafka|pubsub|rabbitmq|amqp|nats|sqs|sns|eventbridge|outbox|debezium|masstransit)\b|"
     r"\.(?:publish|subscribe)\(|@(?:Kafka|Rabbit|Sqs|Jms)Listener\b|@(?:EventPattern|MessagePattern)\b|"
     r"\.(?:ack|nack)\(\)", "publica o consume eventos"),
    ("ddia-12-datos-derivados-y-correccion",
     r"(?i)idempoten|\b(?:redis|memcached|elasticsearch|opensearch|meilisearch|typesense|algolia)\b|"
     r"\bcache\.(?:set|put|del|delete|invalidate|evict)\(|read_?model|"
     r"(?:\bSET\b|,)\s*(?!version\b)(\w+)\s*=\s*\1\s*[-+]",
     "maneja idempotencia, una copia derivada o un cambio relativo de saldo"),
)
# Un archivo de contrato (esquema de mensajes o de API), de migracion, de job o de consumidor, por su ruta.
_CONTRATO_PATRON = (r"\.(?:proto|avsc|graphql|gql)$|(?:^|/)(?:openapi|swagger)[^/]*\.(?:ya?ml|json)$"
                    r"|\.schema\.json$")
_MIGRACION_PATRON = r"(?:^|/)(?:migrations?|db/migrate|flyway|liquibase)/|(?:^|/)V\d+(?:_\d+)*__\w+\.sql$"
_BATCH_PATRON = r"(?:^|/)(?:jobs?|batch|cron|backfills?)/|backfill"
_CONSUMIDOR_PATRON = (r"(?:^|/)(?:consumers?|listeners?|subscribers?|outbox|relay|projections?|proyecciones?)/"
                      r"|(?:Consumer|Listener|Subscriber|Projection|Relay|Outbox)\.\w+$")
# Una migracion que cambia datos (no esquema) es un backfill; una que agrega un dato personal toca su borrado.
_DML_PATRON = r"(?i)^\s*(?:UPDATE\s+[\w.\"]+\s+SET\b|INSERT\s+INTO\s+[\w.\"]+(?:\s*\([^)]*\))?\s+SELECT\b|DELETE\s+FROM\b)"
_PERSONAL_PATRON = r"(?i)\b(?:email|correo|telefono|phone|direccion|address|fecha_nacimiento|birth\w*|rut|national_id)\b"
# Lo que un AC declara (lo que la norma `datos` pide declarar en el spec), por capitulo.
_AC_DDIA = (
    ("ddia-01-confiable-escalable-mantenible",
     r"\b(?:p(?:50|9[059]|999)|percentil\w*|tiempo de respuesta|latencia|SLO|SLA|req(?:uests)?/s|por segundo)\b"),
    ("ddia-05-replicacion",
     r"\b(?:tras|despu[eé]s de)\b.*\b(?:guardar|crear|editar|actualizar|POST|PUT|PATCH)\b.*"
     r"\b(?:ve|muestra|devuelve|recibe|lee|aparece)\b"),
    ("ddia-07-transacciones",
     r"\b(?:concurren\w*|simult[aá]ne\w*|a la vez|al mismo tiempo|en paralelo|dos escritores|lost update|"
     r"sobreventa|[uú]ltim[oa] (?:unidad|cupo))\b"),
    ("ddia-09-consistencia-y-consenso",
     r"\b(?:[uú]nic[oa]s?|duplicad[oa]s?|correlativ[oa]s?|sin huecos|un solo (?:l[ií]der|proceso|nodo|ejecutor)|"
     r"exactamente una vez)\b"),
    ("ddia-10-procesamiento-por-lotes",
     r"\b(?:backfill\w*|batch|jobs?|cron|migraci[oó]n de datos|reproces\w*|rec[aá]lcul\w*)\b"),
    ("ddia-11-procesamiento-de-streams",
     r"\b(?:eventos?|consumidor\w*|broker|topic|outbox|reentreg\w*|webhook)\b"),
    ("ddia-12-datos-derivados-y-correccion", r"\b(?:idempoten\w*|reintent\w*|Idempotency-Key)\b"),
)
_DECLARA_TIPO = r"\b(?:class|interface|struct|trait|protocol|type|object|record|enum)\s+"
_INTERFAZ_PATRON = (r"\b(?:interface|trait|protocol)\s+(\w+)|\babstract\s+class\s+(\w+)|"
                    r"\btype\s+(\w+)\s+interface\b|\bclass\s+(\w+)\([^)]*\b(?:ABC|Protocol)\b")


def _patron_declarado(linea: str) -> tuple[str, str] | None:
    """(que es, nombre) si la linea declara una interfaz o un tipo con nombre de patron.

    `que es` es el id de la skill de catalogo de su familia, o "interfaz". Solo
    declaraciones: usar un `Factory` que ya existia no introduce nada.
    """
    import re
    for skill, nombres in _FAMILIAS_PATRON:
        m = re.search(_DECLARA_TIPO + r"(\w*(?:" + nombres + r")\w*)", linea)
        if m:
            return skill, m.group(1)
    m = re.search(_INTERFAZ_PATRON, linea)
    if m:
        return "interfaz", next(g for g in m.groups() if g)
    return None


def _archivos_nuevos(diff: str) -> list[str]:
    """Los archivos que un unified diff crea (`new file mode`)."""
    import re
    import seguridad
    out = []
    for bloque in re.split(r"(?m)^(?=diff --git )", diff or ""):
        if not re.search(r"(?m)^new file mode ", bloque):
            continue
        m = re.search(r"(?m)^\+\+\+ .*$", bloque)
        ruta = seguridad._decodificar_ruta_diff(m.group(0)) if m else None
        if ruta:
            out.append(ruta)
    return out


def skills_activadas(f: dict, stext: str, diffs: list[tuple[str, str]] | None,
                     en_enmienda: bool = False) -> dict[str, str]:
    """skill de libro -> por que esta feature la activa.

    Solo senales que no dependen de una opinion: los archivos que el diff crea o
    cambia, el tipo de la feature y lo que un AC pide. Una skill activada la
    recibe el implementer marcada en su brief, y el acta del revisor la exige
    leida. Las que no tienen senal (datos y control, codigo legible, diseno
    flexible) se listan en su paso y las decide quien escribe. Las de DDIA
    salen de lo que una linea hace con los datos (`_SENALES_DDIA`), de un
    archivo de contrato o de job, y de un AC que declara concurrencia o reintento.
    """
    import re
    import comun
    import seguridad
    es_test = re.compile(_TEST_PATRON, re.I)
    nuevos: list[str] = []
    tests: list[str] = []
    errores: str | None = None
    patrones: dict[str, str] = {}
    ddia: dict[str, str] = {}
    senales_ddia = [(sid, re.compile(rx), que) for sid, rx, que in _SENALES_DDIA]
    con_errores = re.compile(_ERRORES_PATRON)
    for prefijo, diff in diffs or []:
        etiqueta = (lambda a, pre=prefijo: f"{pre}/{a}" if pre else a)
        archivos, agregadas = seguridad.iterar_diff_unificado(diff)
        tests += [etiqueta(a) for a in archivos if Path(a).suffix.lower() in _EXT_RUTINAS and es_test.search(a)]
        nuevos += [etiqueta(a) for a in _archivos_nuevos(diff)
                   if Path(a).suffix.lower() in _EXT_RUTINAS and not es_test.search(a)]
        for a in archivos:
            if es_test.search(a):
                continue
            if re.search(_CONTRATO_PATRON, a, re.I):
                ddia.setdefault("ddia-04-codificacion-y-evolucion", f"{etiqueta(a)} cambia un contrato")
            elif re.search(_MIGRACION_PATRON, a, re.I):
                ddia.setdefault("ddia-04-codificacion-y-evolucion", f"{etiqueta(a)} es una migracion")
            elif Path(a).suffix.lower() in _EXT_CODIGO and re.search(_BATCH_PATRON, a, re.I):
                ddia.setdefault("ddia-10-procesamiento-por-lotes", f"{etiqueta(a)} es un job batch o un backfill")
            if Path(a).suffix.lower() in _EXT_CODIGO and re.search(_CONSUMIDOR_PATRON, a, re.I):
                ddia.setdefault("ddia-11-procesamiento-de-streams", f"{etiqueta(a)} publica o consume eventos")
        for archivo, num, linea in agregadas:
            if Path(archivo).suffix.lower() in _EXT_CODIGO and not es_test.search(archivo):
                for sid, rx, que in senales_ddia:
                    if sid not in ddia and rx.search(linea):
                        ddia[sid] = f"{etiqueta(archivo)}:{num} {que}"
                if re.search(_MIGRACION_PATRON, archivo, re.I):
                    if re.search(_DML_PATRON, linea):
                        ddia.setdefault("ddia-10-procesamiento-por-lotes",
                                        f"{etiqueta(archivo)}:{num} cambia datos en una migracion")
                    if re.search(_PERSONAL_PATRON, linea):
                        ddia.setdefault("ddia-12-datos-derivados-y-correccion",
                                        f"{etiqueta(archivo)}:{num} guarda un dato personal")
            if Path(archivo).suffix.lower() not in _EXT_RUTINAS or es_test.search(archivo):
                continue
            if errores is None and con_errores.search(linea):
                errores = f"{etiqueta(archivo)}:{num}"
            declarado = _patron_declarado(linea)
            if declarado and declarado[0] != "interfaz":
                patrones.setdefault(declarado[0], f"{etiqueta(archivo)}:{num} declara {declarado[1]}")

    def varios(xs: list[str]) -> str:
        return xs[0] + (f" y {len(xs) - 1} mas" if len(xs) > 1 else "")

    act: dict[str, str] = {}
    if nuevos:
        act["code-complete-diseno-y-rutinas"] = f"el diff crea codigo nuevo ({varios(nuevos)})"
    if errores:
        act["pragmatic-programmer-paranoia"] = f"{errores} maneja un error o un recurso"
    if f.get("kind") == "bug":
        act["code-complete-pruebas-y-depuracion"] = "la feature es un bug: se reproduce antes de arreglar"
        act["pragmatic-programmer-codigo-y-pruebas"] = "la feature es un bug: se depura por la causa, sin panico"
    elif tests:
        act["code-complete-pruebas-y-depuracion"] = f"el diff cambia tests ({varios(tests)})"
    pide = None
    for ac, linea in comun.spec_ac_lineas(stext or "").items():
        m = re.search(_RENDIMIENTO_PATRON, linea, re.I)
        if m:
            pide = (ac, m.group(0))
            break
    if f.get("kind") in ("normalizacion", "refactor"):
        act["code-complete-refactor-y-rendimiento"] = (f"la feature es un {f.get('kind')}: cambia la estructura "
                                                        "sin cambiar el comportamiento")
    elif pide:
        act["code-complete-refactor-y-rendimiento"] = f"{pide[0]} pide rendimiento o refactor ('{pide[1]}')"
    if en_enmienda:
        act["code-complete-integracion-y-cambio"] = "el spec tiene una enmienda en curso: control de cambios"
    act.update(patrones)
    for ac, linea in comun.spec_ac_lineas(stext or "").items():
        for sid, rx in _AC_DDIA:
            m = re.search(rx, linea, re.I)
            if m and sid not in ddia:
                ddia[sid] = f"{ac} declara '{m.group(0)}'"
    act.update(ddia)
    return {s["id"]: act[s["id"]] for s in SKILLS_LIBRO if s["id"] in act}


def detectar(p: dict, data: dict, f: dict, stext: str,
             en_enmienda: bool = False) -> tuple[dict[str, str], dict[str, str], list[str]]:
    """(normas que la feature toca, skills de libro que activa, lo que no se pudo medir).

    Las dos listas salen del mismo diff: se mide una sola vez.
    """
    import seguridad
    sec = seguridad.auditar_diff_feature(p, data, f)
    return (_materias(f, stext, sec), skills_activadas(f, stext, sec.get("diffs") or [], en_enmienda),
            list(sec.get("errores_medicion") or []))


def materias_detectadas(p: dict, data: dict, f: dict, stext: str) -> tuple[dict[str, str], list[str]]:
    """(norma -> por que la toca la feature, lo que no se pudo medir)."""
    det, _, sin_medir = detectar(p, data, f, stext)
    return det, sin_medir


def _materias(f: dict, stext: str, sec: dict) -> dict[str, str]:
    """norma -> por que la toca la feature, con el diff ya medido en `sec`.

    Solo senales que no dependen de una opinion: la costura que el spec declara,
    los archivos que el diff cambia y lo que sus lineas agregadas importan o
    ejecutan. Una norma detectada no puede ir como "no aplica" en el acta. Las
    que no tienen senal determinista (rendimiento, servicios, comunicacion,
    revision) las sigue decidiendo quien revisa: que aqui no salgan no quiere
    decir que no apliquen. `patrones` sale cuando el diff declara una interfaz o
    un tipo con nombre de patron; un patron sin ese nombre lo ve quien revisa.
    """
    import re
    import comun
    import seguridad
    det: dict[str, str] = {}
    costuras = comun.ac_costuras(stext or "")
    expuestos = [ac for ac, val in costuras.items() if comun._COSTURA_EXPUESTA_RE.search(val)]
    if expuestos:
        det["seguridad"] = f"{', '.join(expuestos)} exponen un endpoint (costura del spec)"
    try:
        import feature_map
        interactivas = feature_map.costuras_interactivas(stext or "")
    except Exception:
        interactivas = {}
    if interactivas or f.get("kind") == "bug":
        det["autonomia"] = ("la feature es un bug: exige reproduccion previa al fix" if not interactivas
                            else f"{', '.join(sorted(interactivas))} tienen costura sobre la app (UI, endpoint o CLI)")

    if sec["secrets"]:
        s0 = sec["secrets"][0]
        det["seguridad"] = f"posible {s0['rule']} en {s0['file']}:{s0['line']}"
    if sec["deps_por_repo"]:
        d0 = sec["deps_por_repo"][0]
        det["documentacion"] = f"el diff toca dependencias ({d0['repo_name']}: {', '.join(d0['files'][:3])})"
    llm, sql = re.compile(_LLM_PATRON, re.I), re.compile(_SQL_PATRON)
    for prefijo, diff in sec.get("diffs") or []:
        archivos, agregadas = seguridad.iterar_diff_unificado(diff)
        etiqueta = lambda a: f"{prefijo}/{a}" if prefijo else a
        codigo = [a for a in archivos if Path(a).suffix.lower() in _EXT_CODIGO]
        if codigo and "construccion" not in det:
            motivo = f"el diff cambia codigo ({etiqueta(codigo[0])}" + (f" y {len(codigo) - 1} mas" if len(codigo) > 1 else "") + ")"
            for nid in ("diseno", "refactor", "construccion"):
                det.setdefault(nid, motivo)
        migracion = next((a for a in archivos if a.lower().endswith(".sql")), None)
        if migracion:
            det.setdefault("datos", f"el diff cambia SQL ({etiqueta(migracion)})")
        for archivo, num, linea in agregadas:
            if Path(archivo).suffix.lower() not in _EXT_CODIGO:
                continue
            if "patrones" not in det and Path(archivo).suffix.lower() in _EXT_RUTINAS \
                    and not re.search(_TEST_PATRON, archivo, re.I):
                declarado = _patron_declarado(linea)
                if declarado:
                    que = "una interfaz" if declarado[0] == "interfaz" else "un tipo con nombre de patron"
                    det["patrones"] = f"{etiqueta(archivo)}:{num} declara {que} ({declarado[1]})"
            if "ia" not in det and llm.search(linea):
                det["ia"] = f"{etiqueta(archivo)}:{num} usa un SDK o una API de modelo de lenguaje"
            if "datos" not in det and sql.search(linea):
                det["datos"] = f"{etiqueta(archivo)}:{num} ejecuta SQL"
    orden = [n["id"] for n in NORMAS]
    return {k: det[k] for k in orden if k in det}


def lineas_detectadas(detectadas: dict[str, str], sin_medir: list[str]) -> list[str]:
    """El bloque del briefing: que normas toca la feature segun el spec y el diff."""
    L = ["MATERIAS DETECTADAS EN EL SPEC Y EL DIFF (normas que esta feature toca):"]
    L += [f"  [{nid}] {motivo}" for nid, motivo in detectadas.items()] or ["  ninguna con senal determinista"]
    L += [f"  [!!] sin medir: {x}" for x in sin_medir]
    L.append("  Una norma de esta lista NO puede ir como 'no' en '## " + ACTA_TITULO + "': gate.py revision se niega.")
    L.append("  Las demas las decides tu contra su `alcance`: que no esten aqui no quiere decir que no apliquen.")
    return L


# --- el acta: una fila por norma -------------------------------------------

ACTA_TITULO = "Normas auditadas"
RESULTADOS = ("ok", "bloqueante", "mayor", "menor")
_GRAVES = ("bloqueante", "mayor")


def lineas_acta() -> list[str]:
    """Lo que el briefing le pide al revisor dejar escrito de cada norma."""
    ids = ", ".join(n["id"] for n in NORMAS)
    return [
        f"Debajo de la tabla de AC, una seccion '## {ACTA_TITULO}' con UNA fila por norma del registro",
        f"({ids}):",
        "",
        "| Norma | Aplica | Resultado | Cita o motivo |",
        "|-------|--------|-----------|---------------|",
        "| datos | no | - | el diff no escribe en base de datos ni publica eventos |",
        "| seguridad | si | ok | internal/http/cobro.go:40 filtra por tenant; consulta parametrizada |",
        "| construccion | si | mayor | internal/cobro/servicio.go:88 traga el error del gateway |",
        "",
        "- Norma: el id entre corchetes de cada linea `- Audita ... [id]` de las Reglas.",
        "- Aplica: `si` o `no`, segun el `alcance` de la norma contra el diff. Con `no`, la ultima celda dice por que.",
        f"- Resultado, con `si`: {' / '.join(RESULTADOS)}. `ok` dice que miraste; un hallazgo "
        "(bloqueante, mayor o menor) cita `archivo:linea`.",
        "- gate.py revision no sella si falta una norma, ni sella 'approved' con una fila bloqueante o mayor.",
        "- Tampoco sella un 'no' en una norma de MATERIAS DETECTADAS, ni un 'si' cuya referencia no leiste con "
        "el comando de las Reglas (una seccion o `--completa`; ver solo el indice no cuenta).",
        "- Una norma con skills de libro (`construccion`, `diseno`, `patrones`) en `si` se lee en ellas: TODAS "
        "las marcadas [exigida, norma <id>] con esa norma en SKILLS DE LIBRO PARA ESTE PASO.",
    ]


def _filas_acta(texto: str) -> list[list[str]] | None:
    """Las filas de la tabla bajo `## Normas auditadas`. None si la seccion no existe.

    Solo cuenta la seccion declarada: una mencion de la norma en otra parte del
    acta, en un bloque de codigo o en un comentario HTML no es una fila.
    """
    import re
    texto = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), texto, flags=re.S)
    lineas = texto.splitlines()
    fences = _en_fence(lineas)
    ini = None
    for i, ln in enumerate(lineas):
        m = None if fences[i] else re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", ln)
        if not m:
            continue
        if ini is not None:
            fin = i
            break
        if _sin_tildes(m.group(1)).strip() == _sin_tildes(ACTA_TITULO):
            ini = i
    else:
        fin = len(lineas)
    if ini is None:
        return None
    filas = []
    for i in range(ini + 1, fin):
        ln = lineas[i].strip()
        if fences[i] or not ln.startswith("|"):
            continue
        celdas = [c.strip() for c in ln.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) for c in celdas if c) and any(celdas):
            continue                                           # el separador |---|---|
        filas.append(celdas)
    return filas


def problemas_acta(texto: str, veredicto: str | None = None, detectadas: dict[str, str] | None = None,
                   leidas: set[str] | None = None, feature=None, raiz=None,
                   skills: dict[str, str] | None = None) -> list[str]:
    """Por que el acta no responde por las normas. Lista vacia: responde por todas.

    Es lo que `gate.py revision` exige antes de sellar. No decide si el codigo
    cumple (eso es del revisor): decide si el revisor dejo dicho, norma por
    norma, que la miro y que encontro.

    `detectadas` (de `materias_detectadas`): una norma que el spec o el diff tocan
    no puede ir como "no aplica". `leidas` (de `consultadas`): una norma marcada
    "si" exige que su referencia se haya leido para esta feature. Con `None` esa
    comprobacion no se hace.

    `skills` (de `skills_del_acta`): las skills de libro que hay que haber leido
    cuando su norma va como "si". Una norma con skills de libro se lee en ellas,
    no en su archivo de references/. Con `None` (spec anterior a la regla) vale
    cualquiera de las dos lecturas.
    """
    import re
    from comun import hay_cita
    filas = _filas_acta(texto)
    if filas is None:
        return [f"falta la seccion '## {ACTA_TITULO}' (una fila por norma: {', '.join(n['id'] for n in NORMAS)})"]
    por_id: dict[str, list[str]] = {}
    problemas: list[str] = []
    ids = {n["id"] for n in NORMAS}
    for celdas in filas:
        nid = _sin_tildes(re.sub(r"[`\[\]*]", "", celdas[0])).strip()
        if nid not in ids:
            continue                                           # el encabezado, o una fila que no es de una norma
        if nid in por_id:
            problemas.append(f"la norma '{nid}' tiene dos filas: deja una")
            continue
        por_id[nid] = celdas
    faltan = [n["id"] for n in NORMAS if n["id"] not in por_id]
    if faltan:
        problemas.append("sin fila en '## " + ACTA_TITULO + "': " + ", ".join(faltan))
    graves = []
    for nid, celdas in por_id.items():
        if len(celdas) < 4:
            problemas.append(f"'{nid}': la fila necesita 4 celdas (Norma | Aplica | Resultado | Cita o motivo)")
            continue
        aplica = _sin_tildes(re.sub(r"[`*]", "", celdas[1])).strip()
        resultado = _sin_tildes(re.sub(r"[`*]", "", celdas[2])).strip()
        ultima = " | ".join(celdas[3:]).strip()
        vacia = not re.sub(r"[-–—.\s]", "", ultima)
        if aplica == "no":
            if nid in (detectadas or {}):
                problemas.append(f"'{nid}': dice 'no aplica' y la feature la toca: {detectadas[nid]}")
            elif vacia:
                problemas.append(f"'{nid}': 'no aplica' sin motivo (di que tiene el diff para que no aplique)")
        elif aplica == "si":
            archivo = next(n["ref"] for n in NORMAS if n["id"] == nid)
            de_la_norma = [s["id"] for s in SKILLS_LIBRO if s["norma"] == nid]
            if leidas is None:
                pass
            elif skills is not None and any(sid in skills for sid in de_la_norma):
                for sid in de_la_norma:
                    if sid in skills and sid not in leidas:
                        problemas.append(
                            f"'{nid}': aplica y la skill {sid} no se leyo en esta feature ({skills[sid]}). Leela: "
                            + comando("normas.py", "--ref", sid, "--completa", *_de_feature(feature, raiz)))
            elif archivo not in leidas and not leidas.intersection(de_la_norma):
                problemas.append(
                    f"'{nid}': aplica y su referencia no se consulto en esta feature. Lee la seccion que toca "
                    "el diff: " + comando("normas.py", "--ref", nid, "--seccion", "<texto>", *_de_feature(feature, raiz)))
            if resultado not in RESULTADOS:
                problemas.append(f"'{nid}': resultado '{celdas[2]}' no vale (usa {' / '.join(RESULTADOS)})")
            elif resultado == "ok" and vacia:
                problemas.append(f"'{nid}': 'ok' sin decir que se miro")
            elif resultado != "ok" and not hay_cita(ultima):
                problemas.append(f"'{nid}': hallazgo {resultado} sin cita `archivo:linea`")
            elif resultado in _GRAVES:
                graves.append(f"{nid} ({resultado})")
        else:
            problemas.append(f"'{nid}': 'Aplica' debe ser 'si' o 'no', no '{celdas[1]}'")
    if veredicto == "approved" and graves:
        problemas.append("el veredicto es 'approved' y el acta declara hallazgos graves en: " + ", ".join(graves)
                         + " (un hallazgo bloqueante o mayor no se aprueba: changes_requested o blocked)")
    return problemas


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Normas de ingenieria del arnes, por rol")
    ap.add_argument("--rol", choices=["producto", "leader", "implementer", "revisor"], default="implementer")
    ap.add_argument("--doc", choices=["prd", "sdd"], default="sdd", help="con --rol producto")
    ap.add_argument("--cuadro", action="store_true", help="tabla norma x rol; exit 1 si una celda esta vacia")
    ap.add_argument("--ref", help="imprime una referencia: el id de una norma (seguridad, datos...), el "
                                  "nombre de un archivo de references/ (vertical-slice) o una skill de libro "
                                  "(code-complete-revision)")
    ap.add_argument("--skills", action="store_true", help="las skills de libro de un paso (--paso), con el "
                                                          "comando que imprime cada una")
    ap.add_argument("--paso", choices=list(PASOS), help="con --skills: el paso del arnes (por defecto, todos)")
    ap.add_argument("--indice", action="store_true", help="con --ref: las secciones y su tamano (es lo que "
                                                          "imprime --ref sin --seccion ni --completa)")
    ap.add_argument("--seccion", help="con --ref: solo las secciones cuyo titulo contiene este texto")
    ap.add_argument("--completa", action="store_true", help="con --ref: la referencia entera")
    ap.add_argument("--feature", help="con --ref: registra la consulta en esa feature (gate.py revision la exige "
                                      "para una norma marcada 'si')")
    ap.add_argument("--raiz", help="con --feature: raiz del proyecto, si no se corre desde ella")
    ap.add_argument("--acta", action="store_true", help="el formato de '## Normas auditadas' del acta del revisor")
    a = ap.parse_args()
    if (a.indice or a.seccion or a.completa) and not a.ref:
        ap.error("--indice, --seccion y --completa van con --ref <id>")
    if a.feature and not (a.ref or a.skills):
        ap.error("--feature va con --ref <id> o con --skills")
    if a.paso and not a.skills:
        ap.error("--paso va con --skills")
    if a.seccion and a.completa:
        ap.error("--seccion y --completa no van juntas")
    if a.acta:
        print("\n".join(lineas_acta()))
        raise SystemExit(0)
    if a.skills:
        print("\n".join(lineas_skills((a.paso,) if a.paso else PASOS, a.feature, a.raiz)[1:]))
        raise SystemExit(0)
    if a.ref:
        ruta = ruta_referencia(a.ref)
        if ruta is None:
            import sys
            ids = ", ".join(n["id"] for n in NORMAS)
            archivos = ", ".join(sorted(x.stem for x in REFERENCIAS.glob("*.md")))
            de_libro = ", ".join(s["id"] for s in SKILLS_LIBRO)
            print(f"[!!] normas: no hay referencia '{a.ref}'. Ids de norma: {ids}. Archivos: {archivos}. "
                  f"Skills de libro: {de_libro}", file=sys.stderr)
            raise SystemExit(2)
        import sys

        def anotar(modo: str) -> None:
            """Deja la consulta en la feature. No poder anotar no impide leer, pero se dice."""
            if not a.feature:
                return
            raiz = Path(a.raiz) if a.raiz else None
            if raiz is None:
                try:
                    from comun import find_root
                    raiz = find_root()
                except SystemExit:
                    raiz = None
            from comun import es_raiz_arnes
            if raiz is None or not es_raiz_arnes(raiz):
                print("[!] normas: no encuentro el proyecto para registrar la consulta de la feature "
                      f"{a.feature}: correlo desde la raiz o pasa --raiz <ruta>.", file=sys.stderr)
            elif not registrar_consulta(raiz, a.feature, nombre_ref(ruta), modo, a.seccion):
                print(f"[!] normas: no se pudo registrar la consulta en {ruta_consultas(raiz)}.", file=sys.stderr)

        if a.seccion:
            cuerpo = lineas_seccion(ruta, a.seccion)
            if cuerpo is None:
                # Una seccion que no existe no devuelve verde con la salida vacia.
                print(f"[!!] normas: ninguna seccion de {nombre_ref(ruta)} se llama como '{a.seccion}'. Las que hay:\n"
                      + "\n".join(lineas_indice(ruta, a.feature, a.raiz)[1:]), file=sys.stderr)
                raise SystemExit(2)
            anotar("seccion")
            print(f"# referencia {nombre_ref(ruta)} · seccion '{a.seccion}' ({ruta})\n")
            print("\n".join(cuerpo))
            raise SystemExit(0)
        if a.completa:
            anotar("completa")
            print(f"# referencia {nombre_ref(ruta)} ({ruta})\n")
            print(ruta.read_text(encoding="utf-8"))
            raise SystemExit(0)
        # Sin --seccion ni --completa: el indice. Nadie carga 118 KB para una duda puntual.
        print("\n".join(lineas_indice(ruta, a.feature, a.raiz)))
        raise SystemExit(0)
    if a.cuadro:
        print("\n".join(lineas_cuadro()))
        raise SystemExit(0 if all(all(c.values()) for _, c in cuadro()) else 1)
    if a.rol == "producto":
        print("\n".join(lineas_para_producto(a.doc)))
    elif a.rol == "revisor":
        print("\n".join(lineas_para_revisar()))
    else:
        print("\n".join(lineas_para_construir(con_spec=(a.rol == "leader"))))
