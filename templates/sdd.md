# SDD - {{PROYECTO}}

Estado: draft

<!-- Borrador del rol producto (diseno de arquitectura). Vive en
     docs/borrador-sdd.md; docs/sdd.md solo lo escribe `producto.py aprobar
     --yes` tras el SI del usuario. Las guias en comentarios HTML como este se
     reemplazan por contenido o se borran: una seccion que solo tiene guia cuenta como vacia
     y la aprobacion se niega. El bloque generado por feature lo agrega
     documentacion.py sync al cerrar cada una; no lo escribas aqui. -->

## Contexto

<!-- Que sistema existe hoy y que restricciones hereda: stack, repos,
     datos, despliegue. Cruzalo con `contexto.py estado` y `hub.py impacto`
     en vez de suponerlo. Pregunta solo si aplica alguna de las 4 decisiones
     caras de cambiar despues (no las disenes si no aplican):
       1. Multi-tenant o multi-organizacion
       2. Modelo de permisos o roles
       3. Operacion offline o sincronizacion
       4. Multi-idioma o multi-moneda -->

## Componentes

<!-- Microservicios / repos con la responsabilidad de cada uno, sus
     fronteras y los contratos entre ellos (API, eventos, tablas). El flujo,
     los datos y el pseudo-codigo de cada cambio ya estan en el PRD: aqui va
     lo que el PRD no fija, la arquitectura que los sostiene.
     Regla ASD-STE100 (Karpathy): modela la arquitectura y dependencias con
     diagramas Mermaid obligatorios (`flowchart` o `sequenceDiagram`); prohibida
     la prosa larga explicativa (> 3 líneas).
     Filosofía Ousterhout (ver `references/filosofia-diseno-ousterhout.md`): diseña
     interfaces y puertos profundos (contratos minimalistas con implementación rica internamente);
     prohibida la sobre-fragmentación (*classitis*) y capas con métodos *pass-through*.
     Patrones GoF & Fowler (ver `references/patrones-gof-y-refactoring.md` y la skill
     `design-patterns-cuando-entra-un-patron`). Un patrón se nombra en un `D-n` solo si su eje de
     variación ya existe o el PRD lo declara; nunca "por si acaso". Donde el eje existe, su lugar es:
       - Puertos y adaptadores: el Adapter aísla la infraestructura del puerto que el stack define y permite fakes en tests.
       - Lógica de negocio: Strategy o State solo si ya hay dos algoritmos o dos estados con conducta distinta. Con uno, una función.
       - Cross-cutting: Decorator o Proxy para Outbox, OCC, métricas o reintentos, solo si un AC o un `D-n` los pide.
       - Composition Root: si hay Factory o Builder, viven únicamente en el arranque (`main`).
     Algoritmos y Estructuras de Datos CLRS (ver `references/algoritmos-y-estructuras-clrs.md`):
       - Estima el orden de magnitud de N (volumen en memoria, throughput req/s, concurrencia).
       - Selecciona la estructura adecuada para la carga: Hash Table O(1) amortizado para búsquedas exactas,
         Heap / Cola de Prioridad O(log N) para tareas o eventos ponderados, B-Tree O(log N) para rangos.
       - Prohibidas complejidades asintóticas accidentales O(N^2) en componentes críticos.
     Arquitectura de AI Engineering (Chip Huyen - ver `references/ai-engineering-chip-huyen.md`):
       - Modela el pipeline defensivo de 5 capas: Guardrail de entrada -> Context Assembly & Prompt Caching -> Model Router -> Foundation Model (Structured Outputs) -> Validador de salida & Circuit Breaker.
       - Maximiza Prompt Caching ordenando prefijos estáticos (instrucciones, schemas, contratos) antes de variables dinámicas.
     Principios de Microservicios y Sistemas Distribuidos (Sam Newman - ver `references/microservicios-sam-newman.md`):
       - Modela fronteras alineadas a Bounded Contexts y capacidades de negocio; prioriza Monolito Modular si no hay necesidad de distribución.
       - Trazabilidad distribuida: propaga Correlation IDs (`X-Correlation-ID` o W3C `traceparent`) en toda llamada HTTP o evento.
       - Resiliencia distribuida: especifica Circuit Breakers, Bulkheads y Timeouts agresivos en clientes remotos.
     Estrategia de Errores y Barricada Defensiva (Steve McConnell - skills `code-complete-prerrequisitos` y `code-complete-diseno-y-rutinas`; mapa en `references/code-complete-mcconnell.md`):
       - Declara la filosofía por subsistema: Corrección estricta (abortar, rollback y fallo explícito en transacciones, dinero, folios, seguridad; prohibido inventar datos) vs Robustez (tolerar fallos con fallbacks neutros e inocuos en UI, feeds, analítica).
       - Diseña la Barricada en puertos/adaptadores: valida y convierte la entrada externa sucia al entrar; el interior asume datos limpios y usa aserciones solo para bugs internos de desarrollo.
       - Protocolo observable: estandariza el error de salida hacia clientes (ej. RFC 7807 ProblemDetails o tipos DomainError de dominio; prohibido filtrar excepciones crudas de infraestructura).
     Seguridad y Modelado de Amenazas (OWASP Top 10:2025 & SAMM - ver `references/seguridad-owasp-y-zap.md`):
       - Modela explícitamente en el diagrama Mermaid las Fronteras de Confianza (Trust Boundaries) entre cliente, BFF y backend core.
       - Control de Acceso (A01:2025): define el modelo de autorización (RBAC/ABAC) y la prevención estricta de cruce de organizaciones/tenants (Tenant Crossing).
       - Anti-SSRF (A01:2025): en clientes HTTP salientes hacia servicios externos, especifica whitelist estricta de dominios y bloqueo de IPs privadas y metadata cloud (169.254.169.254).
     Diseño simple (YAGNI & Anti-Speculative Generality): no agregues capas, repositorios, factories ni
     abstracciones "por si acaso" para un futuro hipotético. Todo patrón debe justificarse por necesidad real. -->

## Datos e integraciones

<!-- Esquemas, migraciones, colas y sistemas externos. Si hay migraciones
     numeradas, decir aqui contra que rama se reserva el numero.
     Pull Complexity Downwards (Ousterhout): la persistencia y adaptadores absorben
     la complejidad técnica (Outbox, OCC, Idempotencia); el llamador ve una API limpia y atómica.
     Patrones de Datos DDIA (Martin Kleppmann - ver `references/patrones-datos-ddia.md`; el porqué de cada
     punto vive en la skill `ddia-*` del capítulo que se nombra entre paréntesis):
       1. Perfil de datos: clasifica la carga de cada almacén (OLTP interactivo, OLAP analítico, streaming o
          batch) con números: tasa promedio y de pico por operación, lecturas frente a escrituras, el caso
          extremo (fan-out, cliente grande) y de dónde sale cada número (caps. 1 y 3).
       2. Modelo de datos: relacional por defecto; JSONB solo para un árbol que pertenece a una fila; cada
          relación con su cardinalidad y su lugar (tabla hija, JSONB, tabla puente). Una base de documentos o de
          grafos entra solo con un `D-n` que nombra la consulta que PostgreSQL no resuelve (cap. 2).
       3. Motor de persistencia: B-Tree (PostgreSQL) por defecto, para igualdad y rango. LSM-Tree solo con
          escritura alta medida, y el `D-n` dice cómo se vigila la compactación. Un almacén en memoria declara su
          durabilidad. Di dónde corre la analítica: réplica, almacén aparte o agregado precalculado (cap. 3).
       4. Prevención de Dual-Write: si el servicio persiste entidades y notifica eventos, o mantiene una
          caché o un índice propio, especifica el Transactional Outbox (tabla outbox local en la misma TX ACID)
          en lugar de llamadas separadas a colas, APIs externas u otros almacenes (caps. 11 y 12).
       5. Control de concurrencia: operación atómica con guarda cuando el cambio cabe en una sentencia; OCC con
          columna `version` cuando el ciclo leer-modificar-escribir cruza peticiones; `FOR UPDATE` (bloquea
          filas, no la tabla), SERIALIZABLE o una restricción para los invariantes que cruzan filas. Di el nivel
          de aislamiento de cada flujo: PostgreSQL usa read committed por defecto (cap. 7).
       6. Evolución de esquemas y contratos: migraciones sin downtime bajo el patrón Expand-Contract; cada
          contrato (API, evento) con su esquema escrito; la forma de versionar la API es un `D-n`; di qué
          versiones conviven durante el despliegue (instancias, SPA, apps móviles, consumidores) (cap. 4).
       7. Réplicas y failover: qué lecturas van a una réplica y cuánto atraso toleran; si es síncrona o
          asíncrona según el proveedor; el RPO, el RTO y quién dispara el failover. Offline o varias regiones
          son varios líderes: un `D-n` con la estrategia de conflictos, sin "gana el último" para datos de
          negocio. Particionar entra solo con la cifra que lo obliga (caps. 5 y 6).
       8. Fallas parciales: por cada integración, qué pasa si el otro lado no responde, responde tarde o
          responde dos veces. Un `D-n` si algo depende de relojes sincronizados o de un lock distribuido (cap. 8).
       9. Una sola verdad: lista los invariantes que no admiten dos respuestas (unicidad, saldo o stock que no
          baja de cero, un solo ejecutor, un correlativo) y quién decide cada uno. Nombra la garantía de cada
          operación, no "AP o CP". Entre servicios, sin XA/2PC (cap. 9).
       10. Datos derivados: el sistema de registro de cada dato y sus copias (caché, índice de búsqueda,
          modelo de lectura), con el camino ordenado que las alimenta y el atraso que toleran. Di qué
          restricciones se validan antes de escribir y cuáles se compensan después, y la retención y el
          borrado de cada dato personal, también en logs, eventos y copias (cap. 12).
       11. Eficiencia de acceso (CLRS): índices B-Tree para igualdad y rangos O(log N); un índice hash solo con
          una medición que lo pida. Previene explícitamente consultas N+1 mediante batching / IN queries (O(1) roundtrips).
       12. Integración con Modelos Fundacionales / LLM (Chip Huyen): define esquemas formales JSON Schema
          o Tool Calling nativo para toda salida de IA; prohibido el parsing de texto libre en integraciones de sistema.
       13. Database per Service (Sam Newman): encapsulamiento estricto de persistencia; PROHIBIDO el acceso directo o joins a bases de datos de otros microservicios.
       14. Estilo de comunicación pragmático (YAGNI): Request/Response síncrono (REST/gRPC) por defecto; Event-Driven (EDA / Brokers) solo si el negocio exige desacoplamiento temporal o múltiples suscriptores reales.
       15. Criptografía y Secretos (OWASP A04:2025 y A07:2025 - ver `references/seguridad-owasp-y-zap.md`): especifica algoritmos modernos (Argon2id/Bcrypt para contraseñas, AES-256-GCM para datos en reposo); PROHIBIDOS secretos quemados en código (Zero Hardcoded Secrets vía .env protegido). -->

## Decisiones

<!-- Principio "Design It Twice" (John Ousterhout): toda decisión D-n debe contrastar
     al menos dos alternativas de diseño radicalmente diferentes. Para decisiones algorítmicas
     o de estructuras de datos (CLRS), incluye la complejidad asintótica en el trade-off (ej. O(1) vs O(N)).
     Para componentes de IA (Chip Huyen), incluye el trade-off de modelos (Model Routing: costo vs latencia vs inteligencia), o RAG vs Fine-tuning.
     Para arquitectura de servicios (Sam Newman), documenta el trade-off de Monolito vs Microservicios, y Síncrono (REST/gRPC) vs Asíncrono (EDA/colas).
     Estándar RFC / Design Docs (Gergely Orosz - ver `references/ingenieria-software-gergely-orosz.md`):
       - Toda decisión técnica relevante se formaliza aquí como un ADR conciso. Si se asume deuda técnica deliberada (atajo temporal), documéntala con su justificación y plan de pago.
     Una decisión sin alternativa descartada no es una decisión, es una descripción. El nombre
     es para que el spec de cada feature la cite ("decisiones que aplica: D2").
     Sin `Descartada:` (o `Descartado:`) con texto, aprobar se niega.
     Formato STE100 recomendado (terna de 3 frases activas):
       - D1: Clave de idempotencia en base de datos. Descartada: cache distribuido,
         porque no sobrevive a un reinicio. Consecuencia: requiere índice único en PostgreSQL. -->

## Riesgos

<!-- Que puede romperse, como se detecta y que lo mitiga. -->
