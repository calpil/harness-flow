# Memoria Técnica de Implementaciones en Harness Flow

Este documento recopila y estructura de manera exhaustiva todas las capacidades, stacks tecnológicos, marcos teóricos y mejoras arquitectónicas implementadas en el repositorio de **Harness Flow**.

---

## 1. Resumen Ejecutivo de la Evolución del Arnés

**Harness Flow** ha evolucionado de un arnés de desarrollo guiado por gates a una **plataforma integral de ingeniería de software para sistemas multi-agente y desarrollo en pair programming**. Su arquitectura integra gobernanza multi-stack, verificación continua en caliente y la convergencia de cuatro marcos metodológicos de vanguardia:

```mermaid
flowchart TD
    subgraph Marcos["Cuatro Marcos Metodológicos Fundacionales"]
        M1["<b>Andrej Karpathy & ASD-STE100</b><br/>Comunicación de alta densidad, frases &le; 20 palabras, diagramas Mermaid y micro-reportes."]
        M2["<b>Martin Kleppmann (DDIA)</b><br/>Fiabilidad distribuida, Transactional Outbox, OCC, Idempotency-Key y Expand-Contract."]
        M3["<b>John Ousterhout (Stanford)</b><br/>A Philosophy of Software Design: Deep Modules, anti-classitis, pull complexity downwards y Design It Twice."]
        M4["<b>Gang of Four & Martin Fowler</b><br/>Patrones GoF en arquitectura hexagonal, regla de los dos sombreros de Beck/Fowler y catálogo de Code Smells."]
    end

    subgraph Stacks["Gobernanza Multi-Stack de CALPIL"]
        S1["Golang Hexagonal"]
        S2["Angular Product (Zoneless)"]
        S3["<b>.NET Hexagonal (C# 13 / .NET 10)</b>"]
        S4["<b>Rust Hexagonal (Axum / SQLx)</b>"]
        S5["Next.js / Spring Boot / NestJS / Python"]
        S6["<b>.NET Layered API y .NET MVC Web Portal</b>"]
    end

    subgraph Flujo["Flujo de Roles y Puertas de Calidad (Gates)"]
        F0["Rol 0: Producto (PRD & SDD)"]
        F1["Rol 1: Leader (Spec & ACs)"]
        F2["Rol 2: Implementer (TDD & Pair Mode)"]
        F3["Rol 3: Revisor Aislado (Auditoría)"]
        F4["Rol 4: Cierre & Atlassian Sync"]
    end

    Marcos --> Flujo
    Stacks --> Flujo
```

---

## 2. Hito 1: Incorporación del Stack Tecnológico .NET Hexagonal (`dotnet-hexagonal`)

Se diseñó e integró formalmente el stack backend C# 13 / .NET 10 (LTS) bajo Clean Architecture / Arquitectura Hexagonal.

### Componentes Principales:
* **Manifiesto Declarativo**: [`assets/stacks/dotnet-hexagonal/manifest.json`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/manifest.json)
  * Detección por solución (`*.sln`, `*.slnx`, `*.csproj`), estructura de proyectos (`src/**/*.Domain`, `Application`, `Infrastructure`, `WebApi`) y dependencias clave (`Microsoft.AspNetCore`, `Dapper`, `Npgsql`).
  * Restricciones de arquitectura: pureza de Dominio en BCL sin dependencias externas, aislamiento de Application, Composition Root único en `Program.cs`, headers de seguridad y respuestas RFC 7807 (`application/problem+json`).
* **Reglas Normativas Modulares (`rules/`)**:
  * [`architecture.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/rules/architecture.md): Límites de Clean Architecture en .NET.
  * [`dependencies.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/rules/dependencies.md): Gobierno de paquetes NuGet, versiones estables LTS y prohibición de dependencias en Dominio.
  * [`security.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/rules/security.md): Consultas SQL parametrizadas en Dapper, middlewares RFC 7807, headers HTTP y cero secretos en código.
  * [`testing.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/rules/testing.md): Pruebas deterministas con xUnit, `WebApplicationFactory<Program>`, in-memory fakes y prohibición de `Thread.Sleep`.
* **9 Habilidades Operativas (`skills/`)**:
  * Implementadas con frontmatter YAML, descripción válida (35–1024 caracteres), 7 secciones obligatorias y procedimiento ejecutable de ≥ 5 pasos: `add-api-endpoint`, `add-feature`, `add-persistence`, `architecture-review`, `debug-targeted`, `dependency-review`, `prepare-release`, `security-review`, `write-tests`.
* **Herramientas de Auditoría**:
  * [`assets/stacks/dotnet-hexagonal/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/scripts/check-architecture.py): Validador AST/regex de límites entre proyectos `.csproj` y archivos `.cs`.
  * [`assets/stacks/dotnet-hexagonal/scripts/validate-agent-skills.mjs`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/scripts/validate-agent-skills.mjs): Validador de esquemas de skills.
* **Integración en `scripts/stack.py`**:
  * Scaffolding de estructura canónica (.Domain, .Application, .Infrastructure, .WebApi, Program.cs con middlewares).
  * Auditoría de versión de .NET en archivos `.csproj` frente a versión mínima `8.0.0` / `10.0.0`.
  * Plan de refactorización vertical para alinear soluciones .NET existentes.

---

## 3. Hito 2: Principios de Andrej Karpathy y Norma Aeroespacial ASD-STE100

A partir del análisis de las lecciones de Andrej Karpathy y el estándar Simplified Technical English (ASD-STE100), se rediseñó la interacción de los agentes para maximizar la densidad informativa y erradicar el *token bloat*.

### Documentación y Referencias:
* [`docs/principios-karpathy-ste100-harness-flow.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/docs/principios-karpathy-ste100-harness-flow.md): Informe exhaustivo de los 7 principios de Karpathy y su aplicación en software agentic.
* [`references/comunicacion-ste100-y-prompts.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/comunicacion-ste100-y-prompts.md): Manual normativo de comunicación técnica y prompts compactos.

### Principios Integrados:
1. **Comunicación de Alta Densidad sin Sobre-restricción (*Over-Constraining*)**:
   * Instrucciones breves y precisas; delegar la ejecución a la capacidad de razonamiento del LLM sin ahogarlo en micro-reglas redundantes.
2. **Regla de Oro ASD-STE100**:
   * Frases de **máximo 20 palabras**, en **voz activa**, con **una sola instrucción por frase** y sin sinónimos ambiguos.
   * Aplicada en redacción de criterios AC-n en specs, observaciones del revisor y micro-reportes.
3. **Diagramas Mermaid Prioritarios**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md), se prohíben descripciones en prosa de más de 3 líneas para flujos complejos; se exige modelar arquitecturas y secuencias con diagramas Mermaid (`flowchart` / `sequenceDiagram`).
4. **Micro-reportes de Pantalla de Instrumentos en Pair Mode**:
   * Formato telegráfico durante TDD:
     ```text
     [TEST: AC-1] Rojo: Esperaba HTTP 200, obtuvo 404.
     [CODE] Creado handler en crates/api/src/handlers/items.rs:18.
     [TEST: AC-1] Verde: 1 passed in 0.04s.
     [REFACTOR] Extraída validación a Domain::Item::validate. Verde confirmado.
     ```
5. **Optimización de Comandos Slash**:
   * Refactorizados [`commands/producto.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/commands/producto.md), [`commands/spec.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/commands/spec.md) e [`commands/implementar.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/commands/implementar.md) reduciendo hasta un 60% los tokens de prompt manteniendo el 100% de la fuerza prescriptiva.

---

## 4. Hito 3: Patrones de Datos Confiables y Escalables (DDIA - Martin Kleppmann)

Basado en la obra *Designing Data-Intensive Applications* de Martin Kleppmann, se incorporaron patrones fundamentales de fiabilidad distribuida y gestión de datos.

### Documentación y Referencias:
* [`references/patrones-datos-ddia.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/patrones-datos-ddia.md): Guía canónica de implementación en Go, C# .NET y Rust.

### Patrones Normativos Incorporados:
1. **Prevención de Doble Escritura (*Dual-Write*) mediante Transactional Outbox**:
   * Prohibición absoluta de guardar una entidad en base de datos y acto seguido publicar un evento en un broker (RabbitMQ/Kafka) en operaciones separadas.
   * Obligatoriedad de escribir el evento en una tabla local `outbox` dentro de la **misma transacción ACID** del negocio. Un worker en segundo plano (relay) lee y publica hacia el exterior con reintentos garantizando entrega *at-least-once*.
2. **Matriz Arquitectónica: ¿Kafka vs. Sin Kafka?**:
   * Se clarificó la frontera de diseño: **no incorporar Kafka prematuramente**.
   * Para la mayoría de servicios OLTP, PostgreSQL + Outbox Relay + índices b-tree resuelve la resiliencia con órdenes de magnitud menos complejidad operativa. Kafka solo se justifica formalmente cuando se superan 50.000 eventos/segundo, se requiere retención prolongada con *event sourcing* masivo o particionamiento horizontal por claves de ordenación causal.
3. **Control de Concurrencia Optimista (OCC - Optimistic Concurrency Control)**:
   * Prevención de pérdidas de actualización (*Lost Updates*) en entornos concurrentes mediante una columna `version INT DEFAULT 1`.
   * Actualizaciones atómicas condicionales: `UPDATE tabla SET campo = @val, version = version + 1 WHERE id = @id AND version = @expectedVersion`.
4. **Idempotencia de Red con `Idempotency-Key`**:
   * Endpoints mutadores (POST/PUT) soportan cabecera `Idempotency-Key` respaldada por una tabla de operaciones procesadas con índice único, devolviendo la respuesta almacenada en reintentos de red sin re-ejecutar efectos colaterales.
5. **Evolución de Esquemas sin Downtime (*Expand-Contract*)**:
   * Migraciones en fases desacopladas: Expandir (añadir columna nullable), Migrar/Escribir dualmente, Contraer (eliminar columna antigua).
6. **Integración en Agentes y Scripts**:
   * [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md): Sección obligatoria de clasificación de datos (OLTP vs OLAP) y diseño de Outbox/OCC.
   * [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py): Auditoría automatizada que clasifica como **bloqueante** cualquier anti-patrón de Dual-Write detectado en el diff.

---

## 5. Hito 4: Incorporación del Stack Tecnológico Rust Hexagonal (`rust-hexagonal`)

Se diseñó e integró formalmente el stack backend Rust (edición 2021/2024) con Axum, Tokio y SQLx.

### Componentes Principales:
* **Manifiesto Declarativo**: [`assets/stacks/rust-hexagonal/manifest.json`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/manifest.json)
  * Detección por `Cargo.toml`, `Cargo.lock`, extensiones `.rs`, dependencias (`axum`, `tokio`, `sqlx`) y crates (`crates/domain`, `application`, `infrastructure`, `api`) o estructura de carpetas `src/(domain|application|infrastructure)`.
  * Restricciones de arquitectura: Pureza de Dominio en Rust estándar (sin Axum, SQLx, Tokio net), Application aislada por traits, Composition Root en `src/main.rs`, serialización RFC 7807 y pruebas sin sleep.
  * Configuración Context7 (`/tokio-rs/axum`), documentación oficial en [doc.rust-lang.org](https://doc.rust-lang.org/) y auditoría con `cargo audit`.
* **Reglas Normativas Modulares (`rules/`)**:
  * [`architecture.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/rules/architecture.md): Límites de arquitectura hexagonal en Rust.
  * [`dependencies.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/rules/dependencies.md): Dependencias centralizadas en workspace `[workspace.dependencies]`, versiones fijas y versionado de `Cargo.lock`.
  * [`security.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/rules/security.md): Consultas parametrizadas con `sqlx::query!`, headers HTTP de seguridad, `x-correlation-id` y contenedores Docker sin privilegios (`appuser`).
  * [`testing.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/rules/testing.md): Pruebas deterministas de dominio sin I/O, adaptador `InMemoryWorkItemRepository`, pruebas HTTP con `tower::ServiceExt::oneshot` y cero llamadas a `thread::sleep`.
* **9 Habilidades Operativas (`skills/`)**:
  * `add-api-endpoint`, `add-feature`, `add-persistence`, `architecture-review`, `debug-targeted`, `dependency-review`, `prepare-release`, `security-review`, `write-tests`.
  * 100% conformes con el validador [`validate-agent-skills.mjs`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/scripts/validate-agent-skills.mjs).
* **Herramientas de Auditoría**:
  * [`assets/stacks/rust-hexagonal/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/scripts/check-architecture.py): Validador AST/regex de pureza de Dominio, aislamiento de Application, verificación de `Cargo.toml` por crate, composición en `main.rs` y testing determinista.
* **Integración en `scripts/stack.py`**:
  * Scaffolding de estructura canónica (Cargo.toml con Axum 0.8/Tokio, `src/main.rs`, `src/domain/`, `src/application/`, `src/infrastructure/`).
  * Detección y auditoría de edición mínima (`edition = "2021"`).
  * Plan de refactorización vertical guiado para proyectos Rust desalineados.
* **Pruebas de Integración y Regresión**:
  * Casos añadidos en [`tests/test_stack.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/tests/test_stack.py) para detección de stack, verificación sobre plantilla real de CALPIL (`rust-hexagonal`), captura de violaciones arquitectónicas y scaffolding.

---

## 6. Hito 5: Filosofía de Diseño de Software de John Ousterhout (*A Philosophy of Software Design*)

A partir del análisis del video de BettaTech (*¿Es este libro el Clean Code Moderno?*) y el libro de **John Ousterhout** (catedrático de Stanford), se implementaron los principios fundamentales de gestión de complejidad.

### Documentación y Referencias:
* [`references/filosofia-diseno-ousterhout.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/filosofia-diseno-ousterhout.md): Manual técnico con los 9 principios de Ousterhout y matriz de aplicación en el arnés.

### Principios Integrados en el Flujo:
1. **Módulos Profundos (*Deep Modules*) vs. Superficiales (*Shallow Modules*)**:
   * Los mejores componentes tienen una interfaz mínima y compacta, pero encapsulan una implementación rica y potente (ej. interfaz Unix `open`, `read`, `write`, `close`).
   * **Combate a la *Classitis***: Se refuta el dogma de Clean Code de forzar funciones microscópicas (<5 líneas). La atomización artificial fragmenta la lógica y dispara la carga cognitiva (*cognitive load*). En Harness Flow se prefieren funciones cohesivas y profundas (de 30 a 80 líneas) que completen el flujo en un único nivel de abstracción.
2. **Programación Estratégica (Inversión del 10%–20%)**:
   * En el bucle TDD del Implementer, la fase *Refactor* es una inversión obligatoria del 10% al 20% del esfuerzo para sanear interfaces y eliminar duplicación antes de pasar al siguiente AC.
3. **Ocultamiento de Información vs. Fuga de Información (*Information Leakage*)**:
   * Prohibición del anti-patrón de descomposición temporal (*Temporal Decomposition*, e.g., `Opener -> Reader -> Parser -> Writer`). Los módulos se estructuran en torno a invariantes y datos encapsulados.
4. **Empujar la Complejidad Hacia Abajo (*Pull Complexity Downwards*)**:
   * La infraestructura y los servicios absorben la dificultad (Outbox, reintentos, OCC); la API expone contratos limpios y el frontend jamás coordina transacciones complejas.
5. **Definir los Errores Fuera de la Existencia (*Define Errors Out of Existence*)**:
   * Rediseñar APIs para que casos límite normales (colecciones vacías, borrado idempotente) sean respuestas ordinarias válidas en lugar de detonar excepciones complejas y no testeadas.
6. **Diseñar Dos Veces (*Design It Twice*)**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md), cada decisión de arquitectura ($D-n$) debe contrastar al menos **dos alternativas radicalmente distintas** justificando la descartada.
7. **Detección de Métodos de Paso (*Pass-Through Methods*)**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py), el revisor audita y clasifica como hallazgo mayor métodos o capas intermediarias que solo reenvían parámetros sin aportar abstracción.
8. **Comentarios de Abstracción Superior**:
   * Los comentarios y docstrings deben describir contratos, invariantes e intenciones (*what/why*), prohibiendo parafrasear la sintaxis del código (*how*).

---

## 7. Matriz de Trazabilidad de Archivos y Componentes

| Archivo / Componente | Tipo | Propósito y Contenido Principal |
| :--- | :--- | :--- |
| [`assets/stacks/dotnet-hexagonal/manifest.json`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/manifest.json) | Manifiesto | Configuración declarativa del stack .NET Hexagonal C# 13 / .NET 10 |
| [`assets/stacks/dotnet-hexagonal/rules/*`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/rules/) | Reglas | Reglas modulares de arquitectura, dependencias, seguridad y testing .NET |
| [`assets/stacks/dotnet-hexagonal/skills/*`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/skills/) | Habilidades | 9 skills operativas para ingeniería .NET (API, persistencia, release, tests, etc.) |
| [`assets/stacks/dotnet-hexagonal/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/dotnet-hexagonal/scripts/check-architecture.py) | Script | Validador estricto de límites de Clean Architecture en .NET |
| [`assets/stacks/rust-hexagonal/manifest.json`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/manifest.json) | Manifiesto | Configuración declarativa del stack Rust Hexagonal (Axum, Tokio, SQLx) |
| [`assets/stacks/rust-hexagonal/rules/*`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/rules/) | Reglas | Reglas modulares de arquitectura, dependencias, seguridad y testing en Rust |
| [`assets/stacks/rust-hexagonal/skills/*`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/skills/) | Habilidades | 9 skills operativas de ingeniería Rust (API endpoints, persistencia SQLx, tests, etc.) |
| [`assets/stacks/rust-hexagonal/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/rust-hexagonal/scripts/check-architecture.py) | Script | Validador estricto de pureza de dominio y límites hexagonales en Rust |
| [`references/comunicacion-ste100-y-prompts.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/comunicacion-ste100-y-prompts.md) | Referencia | Norma de comunicación técnica ASD-STE100 y optimización de prompts Karpathy |
| [`docs/principios-karpathy-ste100-harness-flow.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/docs/principios-karpathy-ste100-harness-flow.md) | Documento | Análisis de los 7 principios de Karpathy y su integración en Harness Flow |
| [`references/patrones-datos-ddia.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/patrones-datos-ddia.md) | Referencia | Patrones de datos DDIA (Transactional Outbox, OCC, Idempotencia, Kafka vs No-Kafka) |
| [`references/filosofia-diseno-ousterhout.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/filosofia-diseno-ousterhout.md) | Referencia | Guía de diseño de software de John Ousterhout (Deep Modules, anti-classitis, Design It Twice) |
| [`references/patrones-gof-y-refactoring.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/patrones-gof-y-refactoring.md) | Referencia | Patrones GoF en arquitectura hexagonal, regla de dos sombreros de Beck/Fowler y catálogo de Code Smells |
| [`references/design-patterns-gof.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/design-patterns-gof.md) | Referencia | Lectura cerrada de *Design Patterns* (capítulos 1 a 6): cuándo entra un patrón en cada fase. No repite el catálogo |
| [`references/context7-documentacion-oficial.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/context7-documentacion-oficial.md) | Referencia | Matriz de fuentes oficiales, bibliotecas Context7 y escáneres de seguridad por stack |
| [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md) | Plantilla | Diseño de arquitectura enriquecido con Mermaid, DDIA, Design It Twice y Deep Modules |
| [`templates/spec.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/spec.md) | Plantilla | Especificación de features con regla STE100 (≤20 palabras), costuras en módulos profundos |
| [`agents/implementer.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/implementer.md) | Agente | Directrices de TDD vertical, anti-classitis, inversión 10-20% y reporte ASD-STE100 |
| [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) | Agente | Auditoría de dual-write, OCC, métodos pass-through, fuga de información e integridad de tests |
| [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py) | Script | Generador del briefing automatizado para subagentes revisores con cheques DDIA y Ousterhout |
| [`scripts/stack.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/stack.py) | Script | Gestor de stacks: detección, verificación, scaffolding, refactorización y auditoría |
| [`tests/test_stack.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/tests/test_stack.py) | Pruebas | Suite de tests automatizados para los 8 stacks, checkers de arquitectura y templates |
| [`README.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/README.md) y [`SKILL.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/SKILL.md) | Documentación | Actualización de catálogo activo, metodología y comandos oficiales del arnés |

---

## 8. Hito 6: Auditoría Integral y Estandarización de los 8 Stacks Tecnológicos

Se realizó una auditoría rigurosa y exhaustiva sobre la totalidad de los 8 stacks tecnológicos soportados en `harness-flow`:
1. `golang-hexagonal`
2. `angular-product`
3. `dotnet-hexagonal`
4. `rust-hexagonal`
5. `nextjs-product`
6. `springboot-hexagonal`
7. `nestjs-hexagonal`
8. `python-dataproduct`

### Hallazgos y Correcciones Implementadas:
1. **Sincronización de Manifiestos (`manifest.json`)**:
   * `nextjs-product`: Corregida discrepancia entre la habilidad declarada `changelog` y la habilidad real `add-api-endpoint`.
   * `springboot-hexagonal`: Corregida discrepancia entre `add-persistence` declarada y las habilidades reales existentes (`changelog` y `documentation-maintenance`).
   * `nestjs-hexagonal`: Añadidas 3 habilidades faltantes en la lista del manifiesto (`add-auth-authorization`, `delivery-change`, `observability-change`), completando las 9 habilidades operativas.
2. **Creación de Reglas Normativas Modulares (`rules/`)**:
   * En `assets/stacks/nestjs-hexagonal/rules/` y `assets/stacks/python-dataproduct/rules/`, se crearon los 4 estándares normativos obligatorios: `architecture.md`, `dependencies.md`, `security.md` y `testing.md`.
3. **Despliegue de Verificadores de Arquitectura (`check-architecture.py`)**:
   * Se diseñaron e implementaron los checkers AST y de regex arquitectónico faltantes en:
     * [`assets/stacks/springboot-hexagonal/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/springboot-hexagonal/scripts/check-architecture.py)
     * [`assets/stacks/nextjs-product/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/nextjs-product/scripts/check-architecture.py)
     * [`assets/stacks/nestjs-hexagonal/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/nestjs-hexagonal/scripts/check-architecture.py)
     * [`assets/stacks/python-dataproduct/scripts/check-architecture.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/assets/stacks/python-dataproduct/scripts/check-architecture.py)
   * Se distribuyó el script [`validate-agent-skills.mjs`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/validate-agent-skills.mjs) a todos los directorios `assets/stacks/*/scripts/`.
4. **Normalización y Validación de Plantillas CALPIL**:
   * Ejecutado `stack.py normalizar` sobre `nestjs-hexagonal` y `python-dataproduct` para desplegar las reglas en `.claude/rules/`.
   * Verificación en vivo de las 8 plantillas oficiales en la carpeta local de plantillas:
     * `golang-hexagonal`: **COMPLIANT** (100% confianza)
     * `angular-product`: **COMPLIANT** (100% confianza)
     * `dotnet-hexagonal`: **COMPLIANT** (100% confianza)
     * `rust-hexagonal`: **COMPLIANT** (100% confianza)
     * `nextjs-product`: **COMPLIANT** (100% confianza)
     * `springboot-hexagonal`: **COMPLIANT** (100% confianza)
     * `nestjs-hexagonal`: **COMPLIANT** (85% confianza)
     * `python-dataproduct`: **COMPLIANT** (100% confianza)

---

## 9. Hito 7: Patrones GoF y Refactorización Disciplinada (Martin Fowler, Kent Beck y Gang of Four)

A partir del análisis de las obras fundamentales de diseño orientado a objetos (*Design Patterns* de GoF, *Head First Design Patterns* y *Refactoring* de Martin Fowler), se integraron formalmente los patrones clásicos y la disciplina de saneamiento de código en el ciclo de vida de Harness Flow.

### Documentación y Referencias:
* [`references/patrones-gof-y-refactoring.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/patrones-gof-y-refactoring.md): Manual normativo de patrones GoF por capa hexagonal, regla de los dos sombreros y catálogo de los 24 *Code Smells*.

### Principios y Mecanismos Integrados:
1. **La Regla de los Dos Sombreros (*The Two Hats* - Kent Beck & Martin Fowler)**:
   * En el rol Implementer ([`agents/implementer.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/implementer.md)), se separa estrictamente el trabajo:
     * **Sombrero 1 (Feature / Red -> Green)**: Test en costura pública y código mínimo, plano y directo. Prohibido introducir patrones GoF aquí.
     * **Sombrero 2 (Refactor to Patterns / Green -> Verde Saneado)**: Con el test pasando, se aplica la inversión del 10%–20% auditando *Code Smells* y refactorizando *hacia* el patrón solo cuando la duplicación o complejidad lo justifique.
2. **Catálogo de Code Smells en Auditoría del Revisor**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py), se audita el diff contra 5 hedores críticos:
     * *Primitive Obsession* (Mayor): Identificadores o conceptos clave modelados con primitivos crudos sin Value Objects.
     * *Shotgun Surgery / Divergent Change* (Bloqueante/Mayor): Cambios dispersos en múltiples archivos para un solo concepto.
     * *Feature Envy* (Mayor): Métodos que manipulan atributos internos de otra clase.
     * *Speculative Generality / Over-Engineering* (Mayor): Abstracciones o fábricas prematuras no requeridas por los AC.
     * *Middle Man* (Mayor): Intermediarios vacíos que solo delegan sin transformar.
3. **Mapeo de Patrones GoF por Capa Hexagonal**:
   * *Adapter* en puertos de infraestructura (driving/driven).
   * *Strategy* y *State* en lógica de dominio para algoritmos intercambiables y máquinas de estado.
   * *Decorator / Proxy* en cross-cutting para Outbox, OCC, telemetría y reintentos.
   * *Factory / Builder* centralizado exclusivamente en el Composition Root (`main`).
4. **"Program to an Interface, Not an Implementation"**:
   * En [`templates/spec.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/spec.md), los ACs se redactan contra contratos públicos y puertos desacoplados de detalles de implementación.

---

## 10. Hito 8: Auto-Normalización Automática (Nivel 1) y Feature #0 Prioritaria (Nivel 2)

Se diseñó e integró en el ciclo de arranque y ejecución de Harness Flow el mecanismo de **detección temprana, auto-normalización de entorno y priorización arquitectónica obligatoria**:

### Mecanismos Implementados:
1. **Auto-Normalización de Entorno (Nivel 1)**:
   * Al ejecutar [`scripts/estado.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/estado.py) o comandos de inicio, el arnés detecta el stack y verifica si faltan reglas (`.claude/rules/`), skills (`.claude/skills/`, `.agents/skills/`), `AGENTS.md` o `scripts/check-architecture.py`.
   * Si faltan, los instala automáticamente de inmediato mediante [`stack.auto_normalizar_y_asegurar_cumplimiento`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/stack.py), dejando el repositorio 100% listo para los agentes sin requerir intervención manual.
2. **Priorización de Normalización del Código Fuente (Nivel 2 - Feature #0)**:
   * Si el verificador de arquitectura AST/regex (`check-architecture.py`) detecta violaciones en el código existente:
     * El arnés crea automáticamente la **Feature #0 (`F-0: normalizacion-arquitectura-<stack>`)** al inicio del backlog (`feature_list.json`).
     * Todas las demás features abiertas (`F-1`, `F-2`, etc.) quedan automáticamente bloqueadas exigiendo `requiere: [0]`.
     * Se genera automáticamente el spec formal de refactorización (`docs/spec-feature-0-*.md`) con ACs que exigen que `check-architecture.py` finalice con 0 errores y sin regresiones en tests.
3. **Bloqueo Determinístico en Gates**:
   * [`scripts/gate.py approve-spec`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/gate.py) y [`scripts/worktree.py start`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/worktree.py) impiden aprobar o iniciar ramas de features de negocio ($n \neq 0$) mientras la Feature #0 no esté en estado `done`.
   * En [`scripts/estado.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/estado.py), se despliega un banner prominente de advertencia indicando que la Feature #0 es la única tarea permitida.
4. **Saneamiento de Dependencias con ID Cero**:
   * En [`scripts/comun.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/comun.py), se corrigió la evaluación de falsedad de `item or ""` para soportar enteros `0` en `requiere_declarados` y `bloqueos_feature`.

---

## 11. Hito 9: Fundamentos de Algoritmos y Estructuras de Datos (CLRS - Cormen, Leiserson, Rivest, Stein)

A partir del análisis del tratado canónico *Introduction to Algorithms* (CLRS) de Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest y Clifford Stein, se integraron los fundamentos de complejidad asintótica, teoría de grafos y selección óptima de estructuras de datos en todas las fases del ciclo de vida de Harness Flow.

### Documentación y Referencias:
* [`references/algoritmos-y-estructuras-clrs.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/algoritmos-y-estructuras-clrs.md): Tratado normativo de complejidad asintótica ($O(1), O(\log N), O(N), O(N^2)$), catálogo de estructuras de datos canónicas según stack tecnológico y directivas de prevención de anti-patrones.

### Principios y Mecanismos Integrados:
1. **Modelado y Validación de Dependencias como Grafos Acíclicos Dirigidos (DAG)**:
   * En [`scripts/comun.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/comun.py):
     * `detectar_ciclos_dependencias(data)`: Implementación de DFS canónico de 3 colores ($O(V + E)$) para detectar aristas de retroceso (*back-edges*) en el backlog de features, reportando la secuencia exacta del ciclo si existe.
     * `orden_topologico_features(data)`: Implementación del algoritmo de Kahn basado en colas de grados de entrada ($O(V + E)$) para derivar la secuencia lineal determinista óptima de implementación de features.
   * En [`scripts/gate.py check`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/gate.py) y [`scripts/estado.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/estado.py): Detección y bloqueo inmediato si se introducen dependencias circulares en `feature_list.json`.
2. **Estimación de $N$ y Complejidad Asintótica en Decisiones de Arquitectura (SDD)**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md):
     * `## Componentes`: Obligatoriedad de estimar el orden de magnitud de $N$ (concurrencia, throughput, volumen en memoria) y justificar la elección de estructuras según la carga (Hash Tables $O(1)$, Heaps $O(\log N)$, B-Trees $O(\log N)$).
     * `## Datos e integraciones`: Especificación de índices eficientes y eliminación de consultas $N+1$ mediante batching / queries con cláusula `IN`.
     * `## Decisiones`: Inclusión explícita de la complejidad asintótica en el trade-off de decisiones no triviales ($D-n$).
3. **Optimización Asintótica en Refactorización TDD (Implementer)**:
   * En [`agents/implementer.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/implementer.md): En Sombrero 2 (Refactor to Patterns), se aplican directivas de eficiencia de CLRS:
     * Pre-alocación obligatoria de colecciones con capacidad conocida (`make([]T, 0, cap)`, `Vec::with_capacity(cap)`) para evitar realocaciones geométricas $O(N)$.
     * Reemplazo de búsquedas lineales anidadas ($O(N^2)$) por índices o Lookups en Hash Sets / Maps ($O(1)$ amortizado / $O(N)$ total).
     * Prohibición de concatenación iterativa de strings (`+=`) en bucles no acotados; uso de `strings.Builder` o buffers contiguos.
     * Prevención de consultas $N+1$ agrupando accesos a persistencia en batch ($O(1)$ roundtrips de red).
4. **Auditoría de Complejidad y Anti-Patrones en el Revisor**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py): El revisor aislado audita el diff y clasifica:
     * Consultas $N+1$ a base de datos o llamadas HTTP en bucles como **Bloqueante**.
     * Búsquedas lineales anidadas $O(N^2)$ y concatenación iterativa de cadenas como **Mayor**.
     * Reasignaciones dinámicas sin pre-alocación de capacidad como **Menor**.

---

## 12. Hito 10: Ingeniería de Inteligencia Artificial y Modelos Fundacionales (Chip Huyen)

A partir del análisis del tratado canónico *AI Engineering: Building Applications with Foundation Models* de Chip Huyen (O'Reilly, 2025; Stanford CS 329S / CS 25) y su reseña por BettaTech (*The AI book every developer should read*), se formalizaron los principios de ingeniería determinista para gobernar sistemas construidos sobre modelos de lenguaje probabilísticos.

### Documentación y Referencias:
* [`references/ai-engineering-chip-huyen.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/ai-engineering-chip-huyen.md): Tratado normativo de arquitectura de IA en 5 capas, estructuración jerárquica para *Prompt Caching*, mitigación de los 3 sesgos en *AI-as-a-Judge*, prevención de *Indirect Prompt Injection* y resiliencia con *Bounded Reflection*.

### Principios y Mecanismos Integrados:
1. **Contratos de Incertidumbre y Golden Datasets en PRD**:
   * En [`templates/prd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/prd.md):
     * Prohibición de requisitos ambiguos ("el agente responderá inteligentemente").
     * Exigencia de SLAs cuantificables de precisión y recall con fallbacks deterministas si la confianza decae.
     * Definición obligatoria de un **Golden Dataset** (20–50 casos representativos) antes de iniciar la construcción.
     * Diseño explícito de la ruta de escape **Human-in-the-Loop** para flujos no deterministas.
2. **Pipeline Defensivo Canónico de 5 Capas en Arquitectura (SDD)**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md):
     * Modelado obligatorio de las 5 capas: *Ingress Guardrail* $\rightarrow$ *Context Assembly & Prompt Caching* $\rightarrow$ *Model Router* $\rightarrow$ *Foundation Model con Structured Outputs* $\rightarrow$ *Egress Validator & Circuit Breaker*.
     * Jerarquización de prompts con prefijos estáticos para maximizar la tasa de acierto del **Prompt Caching** (reduciendo hasta 80% de latencia y costo).
     * Prohibición del parsing artesanal de texto libre; uso estricto de **JSON Schema** o **Tool Calling** nativo en interfaces de datos.
     * Justificación de decisiones $D-n$ mediante trade-offs de modelos (Model Routing) y matrices RAG vs. Fine-tuning.
3. **Resiliencia, TDD y Bounded Reflection en Implementación**:
   * En [`agents/implementer.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/implementer.md):
     * Timeouts deterministas obligatorios y reintentos con *exponential backoff* y *jitter* ante errores de red o códigos 429/5xx.
     * Patrón **Bounded Reflection**: reintentos de auto-corrección ante fallos de validación de esquema acotados estrictamente a **máximo 2 ciclos** para erradicar bucles infinitos y consumo desmedido de tokens.
     * Sanitización de entradas no confiables mediante delimitadores semánticos explícitos (`<user_input>`) para neutralizar inyecciones de prompts.
4. **Auditoría Especializada y Neutralización de Sesgos en el Revisor (AI-as-a-Judge)**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py):
     * **Mitigación activa de los 3 sesgos del juez IA**:
       1. *Position bias*: Evaluación atómica e independiente por AC-n.
       2. *Verbosity bias*: Brevedad extrema exigida por la norma aeroespacial ASD-STE100 ($\le 20$ palabras).
       3. *Self-enhancement bias*: Amnesia deliberada del subagente revisor, que arranca sin memoria de la sesión de implementación y evalúa el código en frío desde el árbol de git.
     * **Auditoría en el diff**:
       * Clasificación como **Bloqueante** de llamadas a APIs de LLMs sin timeouts ni backoff, o bucles agénticos sin parada estricta ($\le 2$).
       * Clasificación como **Mayor** del parsing de texto libre sin Structured Outputs y de la concatenación de prompts sin sanitizar.
5. **Formulación y Rebanado Vertical de Features de Negocio con IA (Ej. Mantenimiento Predictivo Industrial)**:
   * En [`references/ai-engineering-chip-huyen.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/ai-engineering-chip-huyen.md) y [`references/vertical-slice.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/vertical-slice.md):
     * Guía paso a paso para traducir requerimientos de negocio complejos (como *"Aplicar IA predictiva para mantenimiento de ascensores, sala de bombas y pozos de agua"*) en Vertical Slices punta a punta.
     * **Problem Framing**: Definición formal de la tarea analítica (Detección de anomalías no supervisada + Clasificación de riesgo con ventana de $K$ días), análisis de la **asimetría de pérdida** (alto recall para evitar costos catastróficos por fallas no previstas) y **regla del baseline heurístico obligatorio** (toda IA debe superar una regla simple determinista y contar con ella como fallback).
     * **Rebanado Vertical Canónico (`F-1` a `F-4`)**: Prohibición de historias horizontales (*"hacer modelo"*, *"diseñar pantalla"*); corte vertical por activo y funcionalidad (`F-1` walking skeleton de bomba con baseline y JSON Schema $\rightarrow$ `F-2` pozos de agua y achique $\rightarrow$ `F-3` ascensores por fatiga y vibración $\rightarrow$ `F-4` loop de confirmación técnica en terreno para calibración de Golden Datasets).
     * **Plantilla de ACs Predictivos** en [`templates/spec.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/spec.md): Patrones Given/When/Then con salida feliz tipada, fallback heurístico ante timeout/error y persistencia de veredicto humano.

---

## 13. Hito 11: Microservicios y Sistemas Distribuidos (Sam Newman)

A partir del análisis del tratado canónico *Building Microservices: Designing Fine-Grained Systems* (2ª Edición, O'Reilly, 2021) y *Monolith to Microservices* de Sam Newman, reseñado por BettaTech (*Este libro me hizo madurar como ingeniero*), se integraron los principios de diseño y gobierno de sistemas distribuidos y microservicios en Harness Flow.

### Documentación y Referencias:
* [`references/microservicios-sam-newman.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/microservicios-sam-newman.md): Tratado normativo de los 7 principios de microservicios, encapsulamiento estricto *Database per Service*, selección pragmática de comunicación (Síncrono vs EDA bajo YAGNI), resiliencia distribuida y trazabilidad con *Correlation IDs*.

### Principios y Mecanismos Integrados:
1. **Regla de Oro: Database per Service y Bounded Contexts**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md): Prohibición absoluta de bases de datos compartidas (*Shared Database*) entre microservicios; interacción exclusiva vía APIs públicas o eventos. Delimitación de entidades por *Bounded Contexts* (DDD).
2. **Selección Pragmática de Comunicación (Síncrono vs EDA sin Dogmas)**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md): Se adopta el principio YAGNI de Newman: Request/Response síncrono (REST/gRPC) por defecto; Event-Driven Architecture (EDA) solo cuando el negocio exige desacoplamiento temporal, múltiples suscriptores o streaming masivo (ej. IoT).
3. **Resiliencia Distribuida y Prevención de Fallos en Cascada**:
   * En [`agents/implementer.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/implementer.md) y [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md): Implementación obligatoria de *Circuit Breakers*, *Bulkheads*, timeouts agresivos (< 3s), reintentos con *exponential backoff* y *jitter*, y degradación grácil (*Graceful Degradation*).
4. **Trazabilidad Distribuida con Correlation IDs**:
   * Propagación mandatoria de `X-Correlation-ID` o W3C `traceparent` en todas las llamadas de red salientes y eventos para observabilidad end-to-end con OpenTelemetry.
5. **Despliegue Independiente y Evolución de Contratos (Expand-Contract)**:
   * En [`references/vertical-slice.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/vertical-slice.md): Cada rebanada vertical multi-servicio se planifica bajo el patrón de cambio paralelo (*Expand-Contract*) y se coordina con el subsistema [`scripts/multirepo.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/multirepo.py).
6. **Auditoría Automatizada en el Revisor Aislado**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py): Detección y bloqueo estricto de accesos cruzados a bases de datos ajenas, llamadas remotas sin timeouts/circuit breakers, breaking changes destructivos y omisión de Correlation IDs.

---

## 14. Hito 12: Ingeniería de Software Pragmática y Design Docs (Gergely Orosz)

A partir del análisis del libro *The Software Engineer's Guidebook* (2023) y las publicaciones de *The Pragmatic Engineer* de Gergely Orosz, analizados por BettaTech (*"La habilidad más importante de un Ingeniero no es programar"*), se formalizaron los principios de ingeniería de software madura, entrega predecible y revisiones de código de alto impacto en Harness Flow.

### Documentación y Referencias:
* [`references/ingenieria-software-gergely-orosz.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/ingenieria-software-gergely-orosz.md): Tratado normativo de madurez técnica, estándar de Design Docs / RFCs, entrega predecible en incrementos de 1 a 3 días, disciplina de code review sin nitpicking y gestión de deuda técnica.

### Principios y Mecanismos Integrados:
1. **Estándar de Design Docs (RFCs de Big Tech) en PRD y SDD**:
   * En [`templates/prd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/prd.md) y [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md):
     * Formalización de Objetivos (Goals) asociados a métricas observables de negocio o experiencia.
     * Definición taxativa de No-Objetivos (Non-Goals) para neutralizar el *scope creep*.
     * Inclusión obligatoria de *Alternatives Considered* (Alternativas Evaluadas y Descartadas) en las decisiones técnicas $D-n$.
2. **Entrega Predecible (*Predictable Delivery*) en Rebanadas de 1 a 3 Días**:
   * En [`templates/prd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/prd.md) y [`references/vertical-slice.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/vertical-slice.md): Toda candidata `F-n` se acota a un incremento entregable en máximo 3 días con un *Walking Skeleton* (`F-1`) que valida la integración completa desde el día uno.
3. **Gestión Pragmática de Deuda Técnica (Regla del Boy Scout)**:
   * En [`agents/implementer.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/implementer.md): Sustitución del mito de los "sprints de refactorización" por el pago continuo y gradual de la deuda técnica (inversión estratégica del 10%-20% en cada ciclo TDD).
4. **Disciplina de Code Review Pragmático (Sin Nitpicking)**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md) y [`scripts/revision.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/revision.py):
     * Prohibición del *nitpicking* cosmético de formato y estilo (delegado a linters automáticos).
     * Enfoque estricto en corrección de negocio (ACs), límites de arquitectura, seguridad, casos borde y rendimiento.
     * Severidad graduada (Bloqueante vs Menor) y respeto estricto del límite de 2 rondas por feature para evitar fricción y parálisis.
5. **Cultura de Post-Mortems Sin Culpa (*Blameless Post-Mortems*)**:
   * Institucionalización de lecciones aprendidas mediante [`scripts/leccion.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/leccion.py) y [`references/lecciones-del-arnes.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/lecciones-del-arnes.md) para blindar el sistema ante fallos recurrentes.

---

## 15. Hito 13: Construcción de Software, Formato y Estrategia de Errores (Steve McConnell - *Code Complete*)

A partir del tratado canónico *Code Complete, Second Edition* (Microsoft Press, 2004) de Steve McConnell, se integraron en Harness Flow las 7 partes del ciclo de construcción de software, el gobierno del layout mediante formateadores automáticos, la estrategia arquitectónica de errores y la programación defensiva sin burocracia de gates vacíos.

### Documentación y Referencias:
* [`references/code-complete-mcconnell.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/code-complete-mcconnell.md): Tratado normativo que cubre las siete partes de *Code Complete* adaptadas a los roles y flujos del arnés (prerrequisitos, diseño de clases y rutinas, datos y control, calidad y pruebas, integración y oficio).

### Principios y Mecanismos Integrados:
1. **El Formateador del Stack como Único Dueño del Layout**:
   * En [`references/code-complete-mcconnell.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/code-complete-mcconnell.md), [`SKILL.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/SKILL.md) y [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md): El formateador automático del stack (`gofmt`, `prettier`, `rustfmt`, `dotnet format`, etc.) es el dueño absoluto de indentación, llaves, espacios y ancho de columna. Prohibición estricta de debates cosméticos en el code review.
2. **Estrategia de Errores del Sistema (Corrección vs Robustez)**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md) (sección `## Componentes`): Incorporación de la directriz STE100 para definir la filosofía de fallos por subsistema:
     * *Corrección estricta*: Abortar, hacer rollback y fallar explícitamente en módulos de transacciones, dinero, folios y seguridad (prohibido inventar datos o disimular fallas).
     * *Robustez*: Degradar con fallbacks neutros e inocuos (listas vacías, caché previo) en subsistemas no críticos (UI, feeds, recomendaciones).
3. **La Barricada Defensiva y Protocolo Observable**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md) y [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md): Validación y conversión de datos sucios exclusivamente en los adaptadores/puertos de entrada; el interior asume datos limpios. Estandarización de errores públicos (ej. RFC 7807 `ProblemDetails` o tipos `DomainError`), prohibiendo la fuga de excepciones crudas de infraestructura.
4. **Checklist Semántico de Datos y Control (Partes III y IV)**:
   * Variables de un único propósito, ámbito y vida cortos, nombres descriptivos del dominio sin notación húngara obsoleta, tipos exactos (evitar flotantes en cuentas contables), camino feliz en el `if`, bucles con parada comprobada y tablas de decisión frente a escaleras de `if/else`.
5. **Auditoría Automatizada en el Revisor Aislado**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md): Detección y bloqueo como hallazgo mayor de errores silenciados (*swallowed errors* / `catch` vacíos), ruptura de la barricada defensiva e invención de datos ficticios en dominios de corrección.

---

## 16. Hito 14: Seguridad Web en el SDLC (OWASP Top 10, OWASP CLASP y OWASP ZAP)

A partir de los estándares internacionales de seguridad en aplicaciones de OWASP, se integró en Harness Flow la metodología *Shift-Left* de OWASP CLASP, el catálogo taxonómico de riesgos de OWASP Top 10 (2021) y la verificación dinámica automatizada (DAST) con OWASP ZAP.

### Documentación y Referencias:
* [`references/seguridad-owasp-y-zap.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/seguridad-owasp-y-zap.md): Tratado normativo completo de seguridad en el SDLC, modelado de amenazas, barricadas defensivas, casos de abuso y pruebas DAST.

### Principios y Mecanismos Integrados:
1. **Casos de Abuso (*Misuse Cases*) en el PRD**:
   * En [`templates/prd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/prd.md): Identificación obligatoria de vectores de abuso en `## La historia` y delimitación estricta de alcance y datos sensibles en `## Objetivos y no-objetivos` para erradicar el *scope creep* vulnerable.
2. **Fronteras de Confianza (*Trust Boundaries*) y Barricadas en el SDD**:
   * En [`templates/sdd.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/templates/sdd.md):
     * Modelado visual explícito de *Trust Boundaries* en el diagrama Mermaid de `## Componentes`.
     * Control de Acceso (A01) y prevención de *Tenant Crossing*.
     * Mitigación de SSRF (A10) en clientes HTTP salientes mediante whitelists de dominios y bloqueo de IPs privadas/metadata cloud.
     * Criptografía moderna (A02) y política estricta de *Zero Hardcoded Secrets* vía `.env` protegido.
3. **Criterios de Aceptación Negativos (*Negative ACs*) en Specs**:
   * En la planificación de features, exigencia de al menos un AC negativo comprobable (401/403/422/SQLi neutralizada) para endpoints o funciones protegidas.
4. **Auditoría Estricta en el Revisor Aislado**:
   * En [`agents/revisor.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/agents/revisor.md): Nueva sección de auditoría OWASP Top 10 clasificando como hallazgos **bloqueantes**: concatenación de comandos/SQL (A03), secretos quemados (A02) y fallas de control de acceso / tenant crossing (A01); y como **mayores**: SSRF (A10), fallos silenciados (A09) y omisión de tests negativos.
5. **Verificación Dinámica DAST con OWASP ZAP**:
   * En [`scripts/stack.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/stack.py): Soporte de escaneo dinámico vía CLI:
     ```bash
     $PY "$H/stack.py" auditar --dast [--openapi ruta/a/openapi.json] [--target-url http://localhost:8080]
     ```
     Ejecución con contenedor oficial `zaproxy/zap-stable` (`zap-api-scan.py` o `zap-baseline.py`) con detección y reporte de alertas.

---

## 17. Hito 15: Lectura de *Design Patterns* por fase (Gamma, Helm, Johnson, Vlissides)

A partir de *Design Patterns: Elements of Reusable Object-Oriented Software* (Addison-Wesley, 1994) se cerró la guía operativa de los seis capítulos. No se reescribió el catálogo de los 23 patrones y no se cambiaron gates, plantillas ni agentes. La guía dice cuándo un patrón entra en cada fase. La matriz de capa sigue en [`references/patrones-gof-y-refactoring.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/patrones-gof-y-refactoring.md).

### Documentación y Referencias:
* [`references/design-patterns-gof.md`](file:///Users/alan/.hermes/skills/software-development/harness-flow/references/design-patterns-gof.md): Lectura cerrada, capítulos 1 a 6. Enlazada desde `SKILL.md`, `README.md`, `docs/README.md` y una línea de estado en el catálogo.

### Qué fija cada capítulo:
1. **Capítulo 1 — Cuándo un patrón no entra**:
   * Un patrón es nombre, problema, solución y costo. Entra en un `D-n` solo si el eje ya está en el PRD, en una decisión o en un olor del código verde.
   * Las clases entran en el sombrero de refactor. El primer verde se queda en el código más simple.
   * No se crea una interfaz de un solo implementador. Una delegación que solo reenvía sigue siendo un middle man.
   * Los stacks CALPIL son el framework. Una feature no reinventa MVC ni la arquitectura del stack. El libro de 1994 no cubre concurrencia, distribución ni tiempo real.
2. **Capítulo 2 — Lexi no es el esqueleto**:
   * El editor del libro recorre ocho patrones. `F-1` no los instala juntos. Un eje real por candidata.
   * Composite solo si el dominio es un árbol. Strategy solo con dos algoritmos reales. Decorator solo si el envoltorio añade conducta que se apila.
   * Un kit de UI no pide Abstract Factory. Una plataforma es Adapter, no Bridge. Command solo si un AC pide deshacer. El iterador es el del lenguaje. Visitor solo si se suman análisis y los tipos de nodo no. Flyweight espera una medición. El dominio no recibe la ventana.
3. **Capítulo 3 — Crear en la raíz de composición**:
   * Se empieza con `new` en la raíz. Factory Method solo si la subclase ya existía por otra razón. Abstract Factory solo con dos familias reales de producto. Builder solo si el mismo proceso deja dos representaciones. Prototype solo si un AC duplica o registra ejemplares.
   * El `Instance()` global de Singleton se rechaza. La unicidad es inyección.
4. **Capítulo 4 — El envoltorio se distingue por la intención**:
   * Adapter de objeto, y solo cuando las dos interfaces ya existen. Bridge solo si la abstracción propia y la implementación ajena ya crecen las dos.
   * En Composite, añadir hijos vive en el tipo compuesto. Decorator añade conducta apilable y rompe la identidad. Facade define una interfaz nueva sobre un subsistema real, no un reenvío de una llamada.
   * Flyweight solo si se cumplen las cinco condiciones del capítulo y la memoria se midió. El proxy controla el acceso a un sujeto. El proxy remoto no es la frontera entre servicios. Decorator y Proxy no se usan como sinónimos.
5. **Capítulo 5 — Quién habla con quién**:
   * Chain of Responsibility solo si la cadena ya existe y una petición sin dueño es un error explícito del puerto.
   * Command para deshacer. Memento solo como foto estrecha dentro de ese comando, no como ceremonia de tres clases.
   * Interpreter solo para un lenguaje chico que escribe el usuario. El mediador es el caso de uso, no una clase dios. Observer se queda en la UI del stack.
   * State se transiciona solo. Strategy la elige quien llama. Template Method solo si la clase base ya existía y el framework obliga a redefinir un paso.
6. **Capítulo 6 — El catálogo no genera el programa**:
   * El catálogo es vocabulario y blanco del refactor. No hay un orden de aplicación que produzca la feature.
   * El primer verde se parece al problema. El patrón es la consolidación, cuando la expansión ya duele.
   * Dos intenciones reales en un mismo módulo profundo se quedan. Una sarta de clases con el nombre del patrón es classitis.

### Qué no cambió:
* Gates, plantillas y agentes. Los apéndices del libro (glosario, notación y clases de fundación) no se mapearon: los cubre el idioma del stack.

---

## 18. Hito 16: Paridad Total de Reglas Modulares Multi-LLM en Stacks CALPIL

Se erradicó la asimetría de reglas hacia Claude Code implementando paridad nativa y completa para todos los ecosistemas de LLM (OpenAI/Codex, Gemini/AGY, Grok, Kimi, Hermes, Cursor y Claude Code):

### Principios y Mecanismos Integrados:
1. **Espejado Multi-LLM de Reglas Modulares**:
   * En [`scripts/stack.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/scripts/stack.py): La función `normalizar_repositorio` ahora instala simultáneamente las reglas modulares (`architecture.md`, `dependencies.md`, `security.md`, `testing.md`) en:
     - `.claude/rules/` (formato nativo con globs para Claude Code).
     - `.agents/rules/` (estándar abierto interoperable para OpenAI Codex, Grok, Kimi y Hermes).
     - `.gemini/rules/` (para Google Gemini CLI y Antigravity AGY).
2. **Validador de Cumplimiento Tolerante e Interoperable**:
   * En `stack.py verificar_cumplimiento`: La verificación de reglas modulares (`rules_ok`) ahora comprueba la presencia en cualquiera de los tres directorios canónicos (`.claude/rules/`, `.agents/rules/` o `.gemini/rules/`), eliminando la dependencia rígida del directorio de Claude.
3. **Síntesis Arquitectónica en `AGENTS.md`**:
   * En `_generar_agents_md()`: Se extraen los límites arquitectónicos detallados directamente de `architecture.md` (descartando frontmatter específico de un solo host) e integrándolos en el cuerpo de `AGENTS.md`. Todo agente que consulte `AGENTS.md` absorbe de inmediato las restricciones de arquitectura hexagonal sin necesidad de tool calls adicionales.
4. **Cobertura de Pruebas Unitarias**:
   * En [`tests/test_stack.py`](file:///Users/alan/.hermes/skills/software-development/harness-flow/tests/test_stack.py): Se añadieron aserciones para la presencia de reglas en `.agents/rules/` y `.gemini/rules/` y un nuevo test `test_verificar_multi_llm_rules_ok` validando repositorios exclusivos de agentes no-Claude.

---

## 19. Hito 17: Stacks Mobile iOS SwiftUI y Android Jetpack Compose con Clean Architecture y Paridad Multi-LLM

Se incorporó soporte oficial, gobernanza y validación automática para desarrollo móvil nativo mediante dos nuevos stacks: **iOS SwiftUI Clean Architecture** (`ios-swiftui-clean`) y **Android Jetpack Compose Clean Architecture** (`android-compose-clean`), manteniendo paridad multi-LLM total para Claude Code, OpenAI Codex, Google Antigravity (AGY), Gemini CLI, Hermes, Grok y Kimi Code:

### Stacks Definidos:
* [`assets/stacks/ios-swiftui-clean/`](../assets/stacks/ios-swiftui-clean/):
  - **Tecnología**: Swift 6, SwiftUI, Swift Package Manager (SPM) modular.
  - **Capas Canónicas**: `Sources/CalpilDomain` (Swift puro sin UIKit ni SwiftUI), `Sources/CalpilData` (adaptadores de red y persistencia), `Sources/CalpilUI` (vistas y componentes declarativos) y `Sources/CalpilApp` (Composition Root centralizado con `@main`).
  - **Reglas Modulares (4)**: `architecture.md`, `dependencies.md`, `security.md`, `testing.md`.
  - **Skills Especializadas (9)**: `add-data-source`, `add-feature`, `add-screen`, `architecture-review`, `debug-targeted`, `dependency-review`, `prepare-release`, `security-review`, `write-tests`.
  - **Verificador de Arquitectura AST/Regex**: [`assets/stacks/ios-swiftui-clean/scripts/check-architecture.py`](../assets/stacks/ios-swiftui-clean/scripts/check-architecture.py).
  - **Auditoría & Context7**: Context7 `/apple/swift`, docs oficiales Swift/Apple, `swift package audit`.
* [`assets/stacks/android-compose-clean/`](../assets/stacks/android-compose-clean/):
  - **Tecnología**: Kotlin 2.0+, Jetpack Compose, Material 3, Gradle Version Catalogs (`libs.versions.toml`).
  - **Capas Canónicas**: `domain` (Kotlin puro sin dependencias de `android.*`, Compose o Room), `data` (DTOs, DAOs, Room y repositorios), `presentation` (composables y ViewModels que consumen casos de uso de Domain sin acoplarse a DTOs de datos), `core` (UI theme y utilidades compartidas) y Composition Root en `CalpilApplication.kt` o `MainActivity.kt`.
  - **Reglas Modulares (4)**: `architecture.md`, `dependencies.md`, `security.md`, `testing.md`.
  - **Skills Especializadas (9)**: `add-data-source`, `add-feature`, `add-screen`, `architecture-review`, `debug-targeted`, `dependency-review`, `prepare-release`, `security-review`, `write-tests`.
  - **Verificador de Arquitectura AST/Regex**: [`assets/stacks/android-compose-clean/scripts/check-architecture.py`](../assets/stacks/android-compose-clean/scripts/check-architecture.py).
  - **Auditoría & Context7**: Context7 `/google/android`, docs oficiales Android Developers, `./gradlew dependencyCheckAnalyze`.

### Principios y Mecanismos Integrados:
1. **Reglas de Detección Dinámica**:
   - `ios-swiftui-clean`: Detección por `Package.swift`, targets `CalpilDomain`/`CalpilData`/`CalpilUI`/`CalpilApp` y exclusión de anti-indicadores de backend/web.
   - `android-compose-clean`: Detección por `settings.gradle.kts`, `app/build.gradle.kts`, `gradle/libs.versions.toml`, `AndroidManifest.xml` y exclusión de anti-indicadores de otros ecosistemas.
2. **Validadores de Arquitectura Host-Agnósticos**:
   - Ejecutados en Python puro sin requerir Xcode ni Android SDK en el entorno del host o CI/CD.
   - Validan pureza de dominio, aislamiento de capas de presentación/UI, detección de Composition Root y determinismo en tests (bloqueo de `Task.sleep` o `Thread.sleep`).
3. **Scaffolding y Planes de Refactorización Vertical**:
   - `stack.py refactorizar --scaffold` genera la estructura modular completa y los puntos de entrada canónicos (`CalpilApp.swift` y `CalpilApplication.kt`).
4. **Validación de Cumplimiento sobre Plantillas CALPIL**:
   - Ambas plantillas reales en la carpeta local de plantillas evaluadas con 100% de cumplimiento:
     - `ios-swiftui`: `compliant=True`, `architecture_ok=True`, `rules_ok=True`, `skills_ok=True`.
     - `android-compose`: `compliant=True`, `architecture_ok=True`, `rules_ok=True`, `skills_ok=True`.

---

## 20. Hito 18: Neutralización de Rutas a Host, Descubrimiento Universal de Skills y Diagnóstico de Paridad Multi-LLM

Tras incorporar los stacks móviles, una auditoría profunda de interoperabilidad entre LLMs (Claude Code, OpenAI Codex, Google Antigravity, Gemini CLI, Hermes, Grok y Kimi Code) identificó acoplamientos remanentes en los textos internos de skills y scripts. Se ejecutó una neutralización exhaustiva y se elevó el motor de diagnóstico normativo:

### Principios y Mecanismos Integrados:
1. **Neutralización de Rutas Host-Específicas en 56 Archivos de Skills y Reglas**:
   - En [`assets/stacks/`](../assets/stacks/): Se sustituyeron todas las rutas cableadas (`.claude/rules/`, `.claude/skills/`) por referencias abiertas y neutrales (`.agents/rules/` o `.claude/rules/` / `AGENTS.md`, y `.agents/skills/` o `.claude/skills/`).
   - Se eliminaron cláusulas excluyentes heredadas (tales como `Skill ejecutable únicamente por Claude Code`) en `springboot-hexagonal`, `ios-swiftui-clean`, `android-compose-clean`, `rust-hexagonal` y `nestjs-hexagonal`, garantizando que cualquier modelo (GPT-6, Gemini 4, Claude 5.5, Grok, Kimi) pueda ejecutar las tareas procedurales sin sesgo de host.
2. **Descubrimiento Dinámico y Agnóstico en `validate-agent-skills.mjs`**:
   - En los 10 validadores de skills de los stacks, se implementó detección automática de directorio:
     ```javascript
     const defaultSkillsDir = existsSync('.agents/skills') ? '.agents/skills' : '.claude/skills';
     const ROOT = resolve(process.argv[2] ?? defaultSkillsDir);
     ```
   - Permite que `validate-agent-skills.mjs` valide tanto en entornos que usan `.claude/skills` como en repositorios gobernados exclusivamente con el estándar abierto `.agents/skills`.
3. **Métrica Dual de Paridad en `stack.py verificar`**:
   - En [`scripts/stack.py`](../scripts/stack.py): Se desacopló la viabilidad operativa básica (`multi_llm_ready`) de la sincronización simétrica total (`full_multi_llm_parity`).
   - El diagnóstico CLI ahora reporta con precisión:
     - `Multi-LLM Ready: SI` (las reglas y skills mínimas están presentes para operar).
     - `Paridad Multi-LLM: TOTAL (todos los hosts)` o `PARCIAL (hosts sincronizados: ...)`, alertando al desarrollador si a una plantilla le falta sincronizar carpetas mediante `stack.py normalizar`.
4. **Validación Automatizada en Suite de Pruebas**:
   - En [`tests/test_stack.py`](../tests/test_stack.py): `test_normalizar_repositorio` ahora comprueba explícitamente `full_multi_llm_parity=True` y que `hosts_active` incluya simultáneamente `claude-code`, `openai-codex/hermes/grok/kimi` y `gemini-cli/agy`.

---

## 21. Hito 19: Argumentos de los Comandos de Claude Code en Base Cero

**Problema.** En Claude Code `$N` abrevia `$ARGUMENTS[N]`, y el índice empieza en cero. Los cinco comandos con argumentos usaban `$1` como id de la feature. Con `/harness-flow:cierre 12 develop` el modelo recibía "feature `develop`" y el `12` desaparecía del prompt; con un solo argumento `$1` quedaba literal y el shell lo expandía a vacío.

**Qué se implementó.**
1. En [`commands/`](../commands/): `$1` pasó a `$ARGUMENTS[0]` y `$2` a `$ARGUMENTS[1]`. Se usa la forma larga porque `$0` dentro de un bloque bash se confunde con el del shell.
2. [`commands/implementar.md`](../commands/implementar.md) recibe además `$ARGUMENTS` completo, para que `--pair` (segundo argumento) llegue al modelo.
3. Regresión en [`tests/test_plugin_claude.py`](../tests/test_plugin_claude.py): ningún comando usa la abreviatura `$N`, y el índice mayor cabe en lo que declara `argument-hint`.

**Cómo se comprobó.** Invocando los comandos con la tool `Skill`: antes `review 777 ZZZ` se expandía a "feature `ZZZ`"; después `implementar 777 --pair` da "feature `777`" y "Argumentos recibidos: `777 --pair`".

---

## 22. Hito 20: Las Plantillas de Stack Dejan de Ser Skills de Hermes

**Problema.** Hermes recorre `~/.hermes/skills` entero y registra como skill propia cada `SKILL.md`. Dentro de una skill solo poda `references/`, `templates/`, `assets/` y `scripts/`. Con `stacks/` en la raíz, las 153 plantillas de los stacks entraban a su índice: `hermes skills list` mostraba 226 skills, 21 de ellas con nombres genéricos (`auto-git-commit`, `springboot`, `adr`) y 132 con la ruta completa como nombre.

**Qué se implementó.**
1. `stacks/` se movió a [`assets/stacks/`](../assets/stacks/), y `STACKS_DIR` en [`scripts/stack.py`](../scripts/stack.py) apunta ahí.
2. Se actualizaron las rutas en los manifests y en la documentación.
3. [`tests/test_indice_hermes.py`](../tests/test_indice_hermes.py) replica el recorrido de Hermes y exige que solo vea la `SKILL.md` de la raíz.

**Cómo se comprobó.** `hermes skills list` bajó de 226 a 73 skills habilitadas. Claude Code nunca cargó esas plantillas.

---

## 23. Hito 21: Verificadores de Stack sin Falsos Positivos en Proyectos Reales

Tres falsos positivos que salieron de un mismo proyecto y valen para cualquiera:

1. **Workspace Angular con varios proyectos.** [`assets/stacks/angular-product/scripts/check-architecture.py`](../assets/stacks/angular-product/scripts/check-architecture.py) medía la raíz, donde no hay `src/app`: dos violaciones falsas y una Feature #0 que bloqueaba el backlog. Ahora, si `angular.json` declara `projects`, verifica cada proyecto de tipo `application` en su propia raíz. El resultado nombra las aplicaciones verificadas y las librerías que no verificó.
2. **Servicio Go sin `internal/`.** En [`assets/stacks/golang-hexagonal/scripts/check-architecture.py`](../assets/stacks/golang-hexagonal/scripts/check-architecture.py) la ausencia de `internal/` es aviso y no error (adopción progresiva), y el verde dice que los límites hexagonales no se midieron. Dentro de `internal/` las reglas siguen siendo error y la composition root en `cmd/` se exige siempre.
3. **Raíces de `harness/grafos.json`.** [`scripts/stack.py`](../scripts/stack.py) las leía como texto; el formato real son objetos `{nombre, path}`. El `TypeError` se tragaba y el diagnóstico no veía los microservicios. Ahora las lee bien y, si una raíz es una carpeta que agrupa repos, recorre cada uno.

**Tests.** [`tests/test_stack_adopcion.py`](../tests/test_stack_adopcion.py). Los verificadores se corren como procesos: lo que se mide es el exit code.

---

## 24. Hito 22: `normalizar` Respeta las Decisiones del Usuario

**Problema.** `stack.py normalizar`, que `estado.py` dispara solo en cada arranque de sesión, deshacía dos decisiones del usuario:
- reemplazaba un `AGENTS.md` existente por la plantilla del stack si el texto no contenía la palabra "CALPIL";
- reinstalaba las skills del stack que el usuario había quitado por no aplicar al proyecto.

**Qué se implementó** en [`scripts/stack.py`](../scripts/stack.py):
1. Un `AGENTS.md` que ya existe no se toca; se avisa.
2. Regla nueva `rules.stack_skills_excluidas` en `harness/feature_list.json`, con la forma `{"<stack-id>": ["<skill>", ...]}`. `normalizar` no instala esas skills y `verificar` no las cuenta como faltantes.
3. Un valor mal formado detiene la normalización en vez de apagar la regla; un nombre que no existe en el stack sale como aviso.
4. La CLI lee las reglas del arnés que contiene al repo o, si el repo vive fuera de la raíz, del proyecto desde donde se corre.

**Tests.** [`tests/test_stack_normalizar.py`](../tests/test_stack_normalizar.py).

---

## 25. Hito 23: Trinquete de Arquitectura para Código Heredado

**Problema.** Un proyecto con mucho código anterior al arnés tenía dos opciones malas. La Feature #0 bloqueaba todo el backlog hasta reestructurar todo de una vez; la adopción progresiva no bloqueaba nada y tampoco medía nada, así que lo heredado no convergía y el código nuevo podía nacer fuera de la norma.

**Qué se implementó.** [`scripts/arquitectura.py`](../scripts/arquitectura.py) mide cuánto código vive fuera de la norma del stack, lo sella como base con el SÍ del usuario, y desde ahí solo puede bajar. Es el criterio de `postmerge_medido.py` aplicado a la arquitectura: fallan los rojos nuevos, no la deuda.

| Regla | Dónde se aplica |
| --- | --- |
| Ninguna unidad heredada gana archivos y no nacen unidades heredadas | `gate.py close` |
| Un archivo heredado que la feature cambia en más de `rules.arquitectura_umbral_lineas` líneas (50) sale de lo heredado en esa feature | `gate.py close` |
| Las violaciones del verificador que no estaban en la base fallan | `gate.py close` |
| Tras `rules.arquitectura_cuota` (3) features de negocio, hay que cerrar una `--kind normalizacion` mientras quede algo heredado | `gate.py approve-spec` |
| Una normalización que no vacía ninguna unidad ni baja las violaciones no cierra | `gate.py close` |

Decisiones de diseño:
- **Cada feature se mide contra su propio commit base**, no contra la base global: dos features paralelas no se pisan cuando una normaliza lo que la otra aún trae.
- **La Feature #0 deja de ser un muro.** `arquitectura.py adoptar --yes` quita el bloqueo y la conserva como una normalización más; con la base presente, `estado.py`, `approve-spec` y `worktree.py start` dejan de imponerla.
- **Lo que ya estaba en curso al adoptar queda exento** hasta cerrar; la base absorbe lo que agregue y la bitácora lo registra.
- **Repos donde la feature no registra árbol** se miden por su checkout contra la base.
- La base nunca sube sola: `base --yes` se niega si re-sellar la aflojaría; admitirlo es `--ampliar --motivo`.

Comandos: `inventario`, `base`, `adoptar`, `check [--feature]`, `siguiente` (lo más tocado primero) y `eximir`. Guía de uso: [`references/arquitectura-heredada.md`](../references/arquitectura-heredada.md). Tests: [`tests/test_arquitectura.py`](../tests/test_arquitectura.py), con repos git reales en directorios temporales.

---

## 26. Hito 24: Trinquete y Brief Genéricos para Cualquier Stack

1. **Los diez stacks declaran su norma.** Cada `manifest.json` trae un bloque `layout` (`codigo`, `excluir`, `normalizado`, y `unidad_tras` opcional). La plantilla oficial de cada stack mide cero código heredado con su propio layout: la plantilla es la norma.
2. **El brief anuncia el stack de cada repo de la feature**, con sus reglas y skills, también los que viven fuera de la raíz ([`scripts/contexto.py`](../scripts/contexto.py)). Antes detectaba uno solo. Avisa si las reglas no están instaladas en un repo y si un microservicio declarado no tiene repo localizable.
3. **El briefing del revisor** trae la normativa una vez por stack, con los repos donde aplica ([`scripts/revision.py`](../scripts/revision.py)).
4. **`stack.py` reconoce repos de cualquier stack**: los marcadores salen de los `files_any` de todos los manifests, no de una lista fija.
5. **Las instrucciones del implementer y del revisor** remiten a las reglas del stack de cada repo en vez de nombrar solo Go y Angular.

**Tests.** [`tests/test_brief_stacks.py`](../tests/test_brief_stacks.py) y la clase `CadaStackTests` de [`tests/test_arquitectura.py`](../tests/test_arquitectura.py).

---

## 27. Hito 25: Context7 al Alcance del Revisor y de Cada Host

**Problema.** Las instrucciones del revisor le pedían contrastar versiones y APIs contra Context7 o la documentación oficial, y su lista de herramientas no traía ninguna de las dos. Además, la referencia solo explicaba cómo conectar Context7 en Claude Code y Cursor.

**Qué se implementó.**
1. [`agents/revisor.md`](../agents/revisor.md) suma Context7 y lectura web, que son de solo consulta; sigue sin poder editar código.
2. [`references/context7-documentacion-oficial.md`](../references/context7-documentacion-oficial.md) explica la conexión en Codex, Gemini CLI, Antigravity, Grok y Hermes. Cada host nombra distinto la clave de la URL (`url`, `httpUrl`, `serverUrl`); Kimi queda sin verificar.
3. Si Context7 no está conectado se usa la documentación oficial por web; sin ninguna de las dos, implementer y revisor lo declaran en vez de dar la verificación por hecha.

---

## 28. Hito 26: Memory Hub Genérico por Repos Reales

**Problemas**, vistos contra un hub en uso:
- `derivar-graphify` solo reconocía servicios llamados `ms-*-service` o `*-ui`.
- `descubrir` solo miraba la raíz del arnés y registraba worktrees como microservicios.
- Una dependencia que desaparecía del código seguía en el hub para siempre.
- El brief decía "sin dependencias" de un servicio que el hub ni conocía.
- Leer exigía permiso de DDL, y un test podía abrir la base real.

**Qué se implementó** en [`scripts/hub.py`](../scripts/hub.py), [`scripts/comun.py`](../scripts/comun.py) y [`scripts/contexto.py`](../scripts/contexto.py):
1. `servicios_del_proyecto`: los servicios salen de los repos de cada raíz de `grafos.json`, y de la propia raíz cuando es un repo. Un worktree no es un servicio.
2. `derivar-graphify` retira las dependencias de origen graphify que ya no están en el grafo, solo entre servicios que el grafo contiene. Las manuales y las de otros proyectos no se tocan.
3. El brief distingue "NO está en el hub" de "sin dependencias declaradas", y nombra los servicios que no consulta.
4. `mapa`, `impacto` y `consultar` no ejecutan DDL.
5. `HARNESS_SIN_HUB=1` impide toda conexión; con `HARNESS_SIN_CONTEXTO=1` el brief tampoco consulta.

**Tests.** [`tests/test_hub.py`](../tests/test_hub.py), con una conexión falsa que registra el SQL. Sobre un grafo real, la lógica anterior y la nueva derivan las mismas dependencias para los nombres convencionales.

---

## 29. Hito 27: Fable 5.2 u Opus 5.5 a Elección del Usuario

**Problema.** Fable estaba excluido, y los comandos fijaban `claude-opus-5-5` en su frontmatter: aunque la sesión estuviera en Fable 5.2, invocar `/harness-flow:spec` pasaba el turno a Opus sin preguntar.

**Qué se implementó.**
1. Solo Producto y Leader eligen. [`commands/producto.md`](../commands/producto.md) y [`commands/spec.md`](../commands/spec.md) van en `model: inherit`, sin `effort`.
2. Paso 0 de ambos roles: el usuario elige el modelo en un formulario, una vez por feature (por documento en el rol producto). [`scripts/modelo.py`](../scripts/modelo.py) guarda la elección en el backlog y los turnos siguientes la reutilizan.
3. Fable 5.2 corre en `high` (`xhigh` solo ante un riesgo concreto) y Opus 5.5 en `xhigh`.
4. Si la sesión no está en lo elegido, el rol lo aplica solo invocando [`commands/usar-opus.md`](../commands/usar-opus.md) o [`commands/usar-fable.md`](../commands/usar-fable.md), que solo fijan modelo y esfuerzo. Vale para el resto del turno; el usuario no escribe `/model` ni `/effort`.
5. Cierre y Revisor siguen en Opus 5.5, el Implementer en Sonnet 5.5 y Estado en Haiku 5.5.

**Actualización 2026-12-22.** Opus pasa a 5.6 y Sonnet a 5.6 en todos los roles, comandos y subagentes; Fable 5.2 y Haiku 5.5 no cambian. El backlog guarda el alias (`opus`, `fable`) y no el ID, así que las elecciones ya hechas siguen valiendo y corren en 5.6 sin migrar nada. El esfuerzo por rol es el mismo.

**Límites medidos.** El modelo fijado vale por el turno. En `claude -p`, invocar el comando no cambia el modelo: ahí lo fija quien lanza la sesión con `--model` y `--effort`. Detalle en [`references/modelos.md`](../references/modelos.md). Tests: [`tests/test_modelo.py`](../tests/test_modelo.py).

---

## 30. Hito 28: Modo Pair y Reglas del Stack Garantizados por Scripts

**Problema.** Dos cosas dependían de que el agente leyera bien el brief y decidiera cumplir, y ningún gate las comprobaba:
- **Las reglas del stack.** El brief solo las nombraba. En un repo fuera del proyecto de la sesión, o en un worktree, el host no las carga solo.
- **El modo pair.** Solo se "activaba" si se detectaba un stack, y no dejaba rastro: la lista de tests que aprueba el usuario vivía en el chat.

**Qué se implementó.**
1. **Reglas completas en el brief.** [`scripts/contexto.py`](../scripts/contexto.py) (`lineas_reglas`) agrega el texto de las reglas de cada stack que toca la feature, una vez por stack, tomando la copia del proyecto si existe y si no la plantilla de la skill. Va aparte del índice: `--max-lineas` no lo recorta. El briefing del revisor lo trae en su bloque de normativa ([`scripts/revision.py`](../scripts/revision.py)).
2. **Pair por defecto en cualquier repo.** [`scripts/worktree.py`](../scripts/worktree.py) registra el modo en el backlog al hacer `start`: `pair` salvo `--delegado`. `register` no lo fija, porque registra worktrees con el trabajo ya hecho. `worktree.py modo --feature <id> --pair|--delegado` lo cambia. El brief lo repite en la cabecera.
3. **Lista de tests sellada.** `gate.py aprobar-tests --feature <id> --yes` sella `docs/tests-<id>.md` ([`templates/tests.md`](../templates/tests.md)) si declara al menos un test por AC. En features en modo pair, `gate.py close` se niega si falta el sello, si la lista cambió después de aprobarla o si el spec ganó un AC que la lista no cubre. `gate.py check` lo avisa antes.
4. Las features arrancadas antes de este registro no tienen `modo` y no quedan sujetas al gate.

**Dato de Claude Code que condiciona el diseño.** En `.claude/rules/` el host solo lee la clave `paths`; las 44 reglas de los stacks usan `globs`, que se ignora, así que se cargan siempre en el proyecto donde se abrió la sesión. No se cargan para un worktree o un repo fuera de ese proyecto: por eso el texto va en el brief.

**Tests.** [`tests/test_pair_y_reglas.py`](../tests/test_pair_y_reglas.py).

---

## 31. Hito 29: Feature #0 Completa y Medible

**Problema.** La Feature #0 de normalización tenía tres defectos de origen, reproducidos en un proyecto con un servicio Go y uno Rust fuera de la raíz:
- No declaraba a qué repos aplica. Su brief miraba solo el árbol de la raíz y salía sin las reglas del stack que había que normalizar.
- Cubría un solo stack: el primer repo con violaciones le daba nombre y spec; los demás solo quedaban como bloqueo.
- Los comandos de sus AC no corrían. El del verificador iba por una ruta relativa a la skill (`assets/stacks/...`), que desde el proyecto no existe, y el de tests era `go test ./...` también para un repo Rust.

**Qué se implementó** en [`scripts/stack.py`](../scripts/stack.py):
1. La #0 se crea después de revisar todos los repos y los cubre todos: los declara en `microservicios` y lista sus stacks en `stacks`. Con un solo stack conserva el nombre `normalizacion-arquitectura-<stack>`.
2. Su spec trae, por repo, un AC de arquitectura y uno de tests. El de arquitectura usa `"$PY" "$H/stack.py" arquitectura --repo <ruta>`; el de tests, el `runners.test_command` del stack de ese repo, ejecutado dentro del repo.
3. Subcomando nuevo `stack.py arquitectura`: corre solo el verificador y sale con su exit code. Sin repo, sin stack o sin verificador sale con 2: no devuelve verde.
4. Si aparece una violación en otro repo con la #0 ya abierta, el repo se suma a `microservicios`; el spec ya escrito no se reescribe.
5. El spec avisa que, si el trabajo va en worktrees, hay que cambiar cada ruta por la del worktree de ese repo.

**Sin cambio:** el worktree de la #0 sigue creándose sobre la raíz; los repos externos se registran con `worktree.py register`. Con el trinquete adoptado la #0 no se crea.

**Tests.** [`tests/test_feature_cero.py`](../tests/test_feature_cero.py). Los comandos de los AC se ejecutan de verdad: dan rojo con la violación y verde al normalizar el repo.

---

## 32. Hito 30: La Norma del Stack y el Modo Pair Llegan a Cada Rol

**Problema.** Medido en un proyecto con el front Angular en la raíz y un servicio Go fuera de ella:
- El rol producto no veía el stack: no pasa por el brief de una feature, y el SDD se redactaba sin la norma de los stacks que el proyecto ya usa.
- Las skills del stack solo se nombraban, y la lista del stack principal se cortaba a seis. Usarlas dependía de que estuvieran instaladas en el repo de la sesión.
- El modo pair lo registraba solo `worktree.py start`. Una feature que llega al código por `worktree.py register` (raíz multi-repo) cerraba sin modo, y sin modo `close` no exige la lista de tests.
- El briefing del revisor imprimía vacías las restricciones de arquitectura que no traen `rationale` (límites de capas en Angular, iOS y Android; cabeceras y estándares de test en Go, Rust y .NET).

**Qué se implementó.**
1. [`scripts/contexto.py`](../scripts/contexto.py): el bloque de cada stack trae, además del texto de sus reglas, el **índice de todas sus skills** (nombre, descripción y ruta del `SKILL.md`). La ruta es la copia del repo si está instalada y, si no, la plantilla de harness-flow: existe siempre. Va fuera del recorte de `--max-lineas`.
2. `contexto.py stacks [--resumen]`: los stacks de todos los repos del proyecto con sus restricciones, reglas y skills. [`scripts/producto.py`](../scripts/producto.py) lo imprime al crear el borrador: completo para el SDD, en resumen para el PRD.
3. [`scripts/gate.py`](../scripts/gate.py): `approve-spec` deja la feature en `modo: pair` al sellar el spec por **primera** vez. Un spec que ya estaba sellado no cambia de regla. `worktree.py register` avisa si la feature no tiene modo.
4. `contexto.texto_restriccion`: una restricción sin `rationale` se imprime con sus sub-reglas.

**Decisión.** No se bloquea cuando las skills no están instaladas en el repo: el brief ya las entrega desde la plantilla, así que la instalación dejó de ser condición para que lleguen al agente.

**Efecto en los tests existentes.** Los fixtures que aprueban un spec y cierran con el trabajo hecho por un script declaran ahora su modo (`worktree.py modo --delegado`).

**Tests.** [`tests/test_normativa_por_rol.py`](../tests/test_normativa_por_rol.py): 29 tests, que fallan contra el código anterior.

---

## 33. Hito 31: Una Sola Lista de Normas de Ingeniería para Quien Escribe y para Quien Revisa

**Problema.** Los libros de referencia (DDIA, Ousterhout, Fowler, GoF, CLRS, Chip Huyen, Sam Newman, McConnell, OWASP, Context7, ASD-STE100, Orosz) no se aplicaban parejo por rol:
- El briefing del revisor mandaba marcar sus violaciones como bloqueantes o mayores. El implementer en modo pair, que es el modo por defecto, no recibía ninguna: estaban solo en `agents/implementer.md`, el prompt del modo delegado en algunos hosts.
- OWASP, McConnell y STE100 se auditaban solo donde el revisor carga `agents/revisor.md`. Codex y Hermes con OpenAI reciben solo el briefing.
- El revisor marcaba como mayor un endpoint sin test de rechazo y a nadie se le pedía el AC negativo.
- `design-patterns-gof.md` no lo citaba ningún rol.
- Context7: cuatro manifests (NestJS, Next.js, Python, Spring Boot) no declaraban documentación ni escáner; iOS y Android declaraban ids de librería que no existen en Context7; el escáner de iOS era `swift package audit`, un subcomando que SwiftPM no tiene; y `stack.py auditar` salía con exit 0 con el escáner ausente o con hallazgos.

**Qué se implementó.**
1. [`scripts/normas.py`](../scripts/normas.py): registro de 12 normas. Cada una dice qué deja el rol producto en el PRD y el SDD, qué deja el leader en el spec, qué hace el implementer y qué audita el revisor. `normas.py --cuadro` imprime la tabla norma × rol y sale con exit 1 si una celda está vacía:

| Norma | Producto | Leader | Implementer pair | Implementer delegado | Revisor |
|---|---|---|---|---|---|
| Datos confiables (DDIA, Kleppmann) | Sí | Sí | Sí | Sí | Sí |
| Filosofia de diseno (Ousterhout) | Sí | Sí | Sí | Sí | Sí |
| Dos sombreros y code smells (Beck, Fowler) | Sí | Sí | Sí | Sí | Sí |
| Design Patterns (GoF: Gamma, Helm, Johnson, Vlissides) | Sí | Sí | Sí | Sí | Sí |
| Algoritmos y estructuras de datos (CLRS) | Sí | Sí | Sí | Sí | Sí |
| Ingenieria de IA (Chip Huyen) | Sí | Sí | Sí | Sí | Sí |
| Microservicios y sistemas distribuidos (Sam Newman) | Sí | Sí | Sí | Sí | Sí |
| Construccion y programacion defensiva (McConnell, Code Complete) | Sí | Sí | Sí | Sí | Sí |
| Seguridad de aplicaciones (OWASP Top 10, CLASP) | Sí | Sí | Sí | Sí | Sí |
| Versiones vigentes y documentacion oficial (Context7) | Sí | Sí | Sí | Sí | Sí |
| Comunicacion ASD-STE100 y principios de Karpathy | Sí | Sí | Sí | Sí | Sí |
| Entrega predecible y code review pragmatico (Gergely Orosz) | Sí | Sí | Sí | Sí | Sí |

2. Entrega por la salida de un script, igual en todos los hosts: `producto.py borrador` (producto), `contexto.py brief` (leader mientras el spec no está sellado; implementer en pair y en delegado) y `revision.py --briefing` (revisor). El revisor sigue clasificando las violaciones como bloqueantes o mayores, pero ya no bloquea por algo que a quien escribió el código no se le dijo.
3. AC negativos: se marcan `[negativo]` en la línea del AC. `approve-spec` y `check-spec` avisan si un spec expone un endpoint y no tiene ninguno ([`scripts/comun.py`](../scripts/comun.py)).
4. Context7: los 10 manifests declaran documentación oficial, id de librería (resueltos contra Context7 el 2026-11-12) y escáner. El brief, el briefing y el borrador del SDD lo imprimen en el bloque `DOCUMENTACION VIGENTE` de cada stack.
5. `stack.py auditar` mide: exit 0 limpio, exit 1 con hallazgos, exit 2 si no pudo medir. Un wrapper del repo (`./mvnw`, `./gradlew`) se busca en el repo; `findings_pattern` delata a los escáneres que listan vulnerabilidades y salen con 0 (`dotnet list package --vulnerable`).
6. `stack.py refactorizar` ya no devuelve un plan vacío en los stacks sin plan propio: un paso por cada incumplimiento que midió el verificador. `producto.py aprobar` avisa si el SDD no trae ningún diagrama Mermaid.
7. Textos por host alineados: `SKILL.md`, `references/openai.md`, `grok.md`, `kimi.md`, `claude.md` y `modelos.md` dicen que pair es el modo por defecto y mandan al bloque `NORMAS DE INGENIERIA` del brief.

**Lo que sigue siendo instrucción y no gate.** Ningún script comprueba que el código cumple una norma: eso lo decide el revisor. Lo garantizado es la entrega: que cada rol recibe su parte, en cualquier host. Ningún gate corre `stack.py auditar` solo; el escaneo DAST sigue siendo informativo.

**Guía operativa.** [`references/normas-de-ingenieria.md`](../references/normas-de-ingenieria.md): el cuadro, cómo llega cada norma a cada rol, los AC negativos, las claves `documentation` y `security_audit` del manifest, los exit de `auditar` y cómo agregar una norma sin tocar prompts.

**Corrección posterior (commit `04a4fc5`).** La corrida completa mostró tres tests que el cambio dejó desactualizados: el recorte del brief (`test_contexto`), el modo tras `register` (`test_multirepo_close`) y el spec "limpio" con un endpoint sin AC negativo (`test_spec_acs`). Se corrigieron junto con una llamada sin `eval` en `commands/producto.md`.

**Tests.** [`tests/test_normas.py`](../tests/test_normas.py): 57 tests al cerrar este hito (68 con los del Hito 32). El invariante central: una norma con hallazgo bloqueante o mayor tiene siempre su instrucción para quien escribe, y el cuadro no tiene celdas vacías.

---

## 34. Hito 32: El Brief como Paquete Completo de un Agente Delegado

**Problema.** Reportado desde un proyecto real con ocho subagentes en ejecución. El agente que delegaba les pegó el brief y además tuvo que mandarles un anexo con las skills del stack y las referencias de STE100 y vertical slice, y guardó en su memoria que "todo agente que delegue recibe también las skills y las referencias". Dos causas:
- El brief daba **rutas de archivo**. Un subagente puede no tener permiso para abrir un archivo fuera del proyecto, y la ruta mostrada (`~/.hermes/...`) no coincidía con la que el host conoce (`~/.claude/skills/harness-flow`), que es un enlace a los mismos archivos.
- El **protocolo de implementación** (TDD vertical, 5 paradas) vivía solo en `commands/implementar.md`, `agents/implementer.md` y `SKILL.md`. Un subagente genérico con el brief pegado no lo recibía, y `vertical-slice.md` no aparecía en el brief.

**Qué se implementó.**
1. `stack.py skill <nombre> [--stack <id>] [--repo <ruta>]`: imprime el `SKILL.md` de una skill de stack, la copia del repo si existe y si no la plantilla. Exit 2 si no existe; un nombre con ruta se rechaza.
2. `normas.py --ref <id|archivo>`: imprime una referencia entera, por id de norma o por nombre de archivo de `references/`. Exit 2 si no existe o si sale de la carpeta.
3. El brief imprime esos comandos junto a cada índice, con el intérprete y el script en **ruta absoluta**: sirven en un subagente sin `$PY`/`$H`.
4. `contexto.lineas_modo`: el protocolo va en el brief en cualquier modo (pair, delegado o sin registrar), con el comando que imprime `vertical-slice.md`. En modo delegado dice a quién devolver la pregunta y que el brief es el paquete completo.

**Decisión.** No se cambia la ruta impresa: es la ruta real de la instalación, la misma que exporta `entorno.py` en `H`. Y la garantía no se deja en la memoria de un agente, que vale para un solo host: va en la salida del script.

**Documentación alineada.** `references/contexto.md` y `references/claude.md` describen el paquete; `references/vertical-slice.md` decía todavía que el modo delegado era el modo por defecto y que pair se activaba con `--pair`: corregido.

**Tests.** `PaqueteParaDelegarTests` y `LeerSkillYReferenciaTests` en [`tests/test_normas.py`](../tests/test_normas.py): los comandos que el brief imprime se ejecutan de verdad, también invocando la skill por un enlace.

---

## 35. Hito 33: La Norma del Stack Sigue al Código y no se Queda Vieja

**Problema.** Medido en dos proyectos reales (Epsilon y Gamma) el 2026-11-12, en solo lectura:

- **Copias viejas.** `normalizar` solo agregaba lo que faltaba. En el front de Gamma, `architecture.md` apuntaba a `src/app/features/**` y el código vivía en `projects/*/src/app/`; la plantilla ya estaba corregida y la copia no se actualizó. El verificador copiado en sus servicios Go tenía 146 líneas contra 285 de la plantilla. El brief entregaba el texto de la copia del repo, o sea el viejo.
- **Un OK sin medir.** `stack.py verificar` decía "Arquitectura: OK / COMPLIANT" en 12 de 13 repos de Gamma, con 1.361 archivos en 256 carpetas fuera del layout del stack. El verificador de Go avisa "límites NO medidos" cuando no hay `internal/` y sale con 0; ese aviso se perdía.
- **Repos sin norma.** La raíz se perdía si no estaba declarada en `grafos.json` o si una subcarpeta traía un `package.json`. Un back dentro de un front, y un monorepo `apps/web` + `apps/api`, no se veían. Un proyecto Gradle cualquiera se detectaba como Android.
- **Worktrees sin norma.** Un repo que no versiona `.claude/` daba worktrees con 0 rules y 0 skills.
- **Errores tragados.** `estado.py` envolvía la normalización en `except Exception: pass`.

**Qué se implementó.**

1. **`scripts/copias.py`** (nuevo). Alcance real de una regla, huellas, registro de lo instalado (`<git-dir>/harness-flow-copias.json`, fuera del árbol) e historial git de la plantilla.
2. **El alcance sale del código del repo.** `copias.ajustar_alcance`: si algún archivo de código queda fuera de los `globs` de la plantilla, la regla de ese repo suma `**/*.<ext>`. Aplica a `architecture.md` y `security.md` (`normative.rules_cubren_codigo` lo cambia). Se mide en cada normalización: mudar el código no deja la regla atrás.
3. **`stack.plan_de_copias`**: la única lista de lo que se instala, con el estado de cada copia (falta, al día, vieja, modificada). `normalizar` instala lo que falta, actualiza lo viejo y conserva lo modificado; `--reemplazar` lo cambia por la plantilla. `verificar` reporta las viejas como hallazgo.
4. **El arranque de sesión no reescribe una copia que el repo versiona.** Quedaría como cambio sin commit y `gate.py close` no integra sobre un árbol con cambios. Avisa en una línea con los repos afectados. El brief (`contexto._texto_regla`, `_skill_md`) y `stack.py skill` entregan la plantilla vigente cuando la copia del repo quedó vieja.
5. **`stack.detectar_todos_los_destinos`** reescrito: la raíz entra siempre; entran las carpetas con otro stack dentro de un repo y el segundo nivel de un monorepo. Un clon propio dentro de un repo no entra: `stack.repos_sin_declarar` lo lista y el arranque lo avisa, sin escribir en él.
6. **`detection.requires_any`** en el manifest: la señal propia del stack. Android exige un `AndroidManifest.xml`.
7. **`verificar` honesto**: `heredado` (archivos y carpetas fuera de la norma, y archivos que el layout no mira), `architecture_warnings` y la etiqueta `INSTALACION CONFORME; ARQUITECTURA CON PENDIENTES`. `arquitectura.py inventario` lista el código sin medir, y `arquitectura.resumen` cuenta lo heredado cuando no hay trinquete.
8. **`comun.enlazar_normativa`**: `worktree.py start`, `register` y el arranque de sesión enlazan al worktree las carpetas de rules y skills que el repo no versiona.

**Decisiones.**

- El arnés no commitea en los repos del usuario ni escribe en un repo que nadie declaró. Dice lo que falta y con qué comando.
- Sin prueba de que nadie editó una copia (registro o historial), no se toca.
- `stack.py verificar` conserva su exit: el código heredado lo gobierna el trinquete, que es decisión del usuario adoptar.
- No se cambió la detección de Spring Boot ni de Python: un repo JVM o Python sin otra señal sigue cayendo en esos stacks. Queda documentado como límite.

**Hallazgo al implementar.** La primera versión reescribía las copias viejas en el arranque de sesión. Al probarla contra los proyectos reales se vio que dejaba 13 checkouts con cambios sin commit, y `close` se niega a integrar así. De ahí el punto 4.

**Tests.** [`tests/test_copias.py`](../tests/test_copias.py), 41 tests. Tres tests existentes cambiaron por diseño: la raíz no declarada ahora entra (`test_stack_adopcion`), el arreglo Android trae su manifiesto y la plantilla externa puede traer copias viejas (`test_stack`).

**Guía.** [`references/normalizacion-de-stacks.md`](../references/normalizacion-de-stacks.md).

---

## 36. Hito 34: El Medidor de Frontend Mide el Layout que el Repo Declara

**Problema.** Reportado por el usuario el 2026-11-12 con dos repos de un proyecto real (`Eta` y `front-panel`): el proyecto Angular había quedado dentro de `projects/<nombre>`, repetido bajo la raíz del repo. No lo hizo `stack.py normalizar`. Lo causó el contrato de `postmerge_frontend.py`, el medidor de tests de frontend que corre `gate.py close`:

```python
root = 'projects/' + name
require(project['root'] == root, 'contrato Angular requiere raiz projects/<nombre>')
```

El contrato se escribió sobre un workspace de varios proyectos y exigía ese layout a todos. Un workspace de un solo proyecto, el que crea `ng new` (`root: ""`, fuentes en `src/`), no podía cerrar una feature. El 2026-11-11 los agentes de ese proyecto movieron el proyecto entero a `projects/<nombre>` para pasar el gate (commits `653da98` y `6b923f5` de sus repos).

La intención era la contraria: usar `projects/` cuando el repo ya la tiene, no crearla.

**Qué se implementó.** `postmerge_frontend.project_tree`: la carpeta de cada proyecto es la que declara `angular.json`.

- `root` no vacío: esa carpeta entera, como antes. Los workspaces con `projects/<nombre>` no cambian.
- `root` vacío: el proyecto es la raíz del repo y sus fuentes son `sourceRoot`. Lo que queda fuera (`e2e/`, scripts) no es del proyecto: `ng test` tampoco lo recoge.
- Se rechaza un `root` fuera del repo, un proyecto en la raíz sin `sourceRoot` y dos proyectos que comparten carpeta.

**Consecuencia para las features en curso.** La base de frontend graba el sha256 del runner. Al cambiar `postmerge_frontend.py`, las bases medidas antes quedan STALE y hay que volver a medirlas antes de integrar. Es el protocolo ya documentado en `references/multirepo.md`.

**Verificación.** Cinco tests nuevos en [`tests/test_frontend_runner.py`](../tests/test_frontend_runner.py): un proyecto en la raíz se mide donde vive, detecta un rojo nuevo, no cuenta los specs de `e2e/`, exige `sourceRoot` y rechaza un `root` fuera del repo. Los cuatro archivos de frontend con el toolchain: 98 tests, 98 pasan. Medido además en solo lectura: el contrato nuevo acepta ADR (5 proyectos en `projects/`), los dos repos como están hoy y los dos repos con el proyecto de vuelta en la raíz.

**Lección.** Una regla sacada de un proyecto real no se generaliza sin mirar el caso más simple. El contrato se validó contra un workspace de varios proyectos y nunca contra el que crea `ng new`.

---

## 37. Hito 35: Un Hallazgo no Abre una Ficha

**Problema.** Reportado por el usuario el 2026-11-13 sobre ADR: "de los hallazgos del código empezó a crear como loco feat y bugfix en vez de crear enmiendas". Medido en el backlog y en la transcripción de la sesión de ese proyecto:

- En cuatro horas y media (2026-11-12, 22:06 a 02:34 UTC) el agente dio de alta 16 fichas, de la #190 a la #205.
- Salieron de hallazgos de specs y reviews: una constante repetida (#197), un tipo sin un valor (#198), un test lento (#201), los cortes de una feature sin arrancar (#202 a #204), un bug vecino (#205).
- El agente preguntó por formulario en siete ocasiones. Cada pregunta ofrecía solo la ficha aparte ("¿Lo doy de alta como bug aparte?"), y la recomendaba. Ninguna ofreció la enmienda.
- El usuario retiró siete fichas a mano, con la nota "no es ficha aparte; entra como enmienda".

Cada ficha paga spec, aprobación, lista de tests, review aislado, verify y cierre. Una constante repetida no vale ese costo.

**Qué fallaba en el arnés.**

| # | Falla | Efecto |
| --- | --- | --- |
| 1 | Ningún texto decía qué hacer con un hallazgo | El agente usaba lo único que conocía: `add.py` |
| 2 | No había dónde dejar un hallazgo que no fuera una ficha | "Anotarlo para después" no existía |
| 3 | `add.py` era el único ritual sin `--yes`, y no pedía un motivo | Una ficha entraba sin que nadie dijera por qué no era una enmienda |
| 4 | La guía decía "propón partir la historia en nuevas `F-n`" y "ficha el choque" | Se leía como dar de alta |

**Qué se implementó.**

- **La regla**, en `SKILL.md`, en los roles (`commands/`, `agents/`) y en [`references/hallazgos.md`](../references/hallazgos.md): un hallazgo va, en orden, a la feature en curso (rama, o enmienda si cambia un AC), a otra feature abierta, o al proyecto. Una ficha nueva la decide el usuario y solo con peso propio: un comportamiento nuevo que ve el usuario del producto, o un riesgo de plata, datos o seguridad.
- **`scripts/hallazgo.py`** (nuevo): `anotar`, `list`, `mover` y `resolver`. Los hallazgos viven en `hallazgos` del backlog, con id `H-n`. Una feature cerrada no los recibe.
- **`add.py` exige `--yes --peso "<por qué es ficha y no enmienda>"`**. Sin `--yes` entran solo la primera ficha de una candidata `F-n` del PRD y una normalización con el trinquete adoptado: el usuario ya las decidió. La negativa repite la regla, pide que el formulario ofrezca primero el destino sin ficha y lista las features abiertas donde el hallazgo cabe. El peso queda escrito en la ficha.
- **Nadie pierde un hallazgo**: el brief de la feature lista los suyos y los del proyecto que tocan sus repos; `estado.py` los cuenta; `approve-spec` los avisa; `gate.py close --status done` **se niega** mientras la feature tenga hallazgos abiertos.
- El brief agrega la regla al protocolo de quien implementa, en pair y en delegado. El revisor no recibe los hallazgos y no recomienda fichas.

**Decisiones.**

- `anotar` no pide `--yes`: anotar no gasta ni compromete trabajo. Lo que cuesta es la ficha.
- Un rojo nuevo tras un merge se anota y se muestra al usuario: tiene peso, y la ficha de bug la decide él.
- `--yes` y `--peso` son una barrera de proceso, igual que la de `approve-spec`. No impiden que un agente los pase por su cuenta; lo obligan a escribir por qué.

**Verificación.** [`tests/test_hallazgos.py`](../tests/test_hallazgos.py): 34 tests. 19 fallan contra el código anterior; los otros 15 miden `hallazgo.py`, que no existía. Probado además contra el backlog real de ADR, sin escribir: el alta de "contract de la 179 sin email_normalizado" (la #204 que el usuario retiró) se niega y nombra primero la #180.

**Lo que este hito no hace.** No toca el backlog de ningún proyecto. Las fichas que ya existen en ADR siguen como el usuario las dejó.

---

## 38. Hito 36: El Pair Avanza Solo

**Problema.** Reportado por el usuario el 2026-11-13: "la idea es que pregunte en formulario cuando sea realmente necesario; ahora se da muchas vueltas y no avanza". Medido en la transcripción de una sesión de un proyecto real:

| Qué se midió | Resultado |
| --- | --- |
| Preguntas de formulario en la sesión | 166 |
| Preguntas donde el usuario eligió la primera opción | 150 |
| Listas de tests que el usuario aprobó | 17 de 17, sin cambiar una línea |
| Preguntas con opción recomendada, y cuántas aceptó | 103, aceptó 92 |

El usuario había pedido "pair automatic", y aun así una corrección chica costó tres formularios seguidos: dónde arreglarlo, si aprobaba la enmienda, y si aprobaba la lista de tests con tres tests nuevos.

**Qué fallaba en el arnés.**

| # | Falla | Efecto |
| --- | --- | --- |
| 1 | Los textos decían dos cosas a la vez: "avanza de forma autónoma" (`vertical-slice.md`, sección 6) y "haz 1 paso y detente" con `¿seguimos?` (`commands/implementar.md`, sección 4 de la misma guía, guías de Kimi, Codex, Grok y Claude) | El agente no sabía cuál seguir |
| 2 | `gate.py aprobar-tests` exigía `--yes`, y `close` exigía el sello fresco | Un formulario por lista, y otro cada vez que la lista crecía |
| 3 | Las 5 paradas no decían cuáles preguntan | Alcance no pedido y paso grande terminaban en pregunta |
| 4 | El commit y el refactor en verde esperaban el OK del usuario | Más pausas sin decisión real |
| 5 | Ningún texto decía qué no se pregunta, ni cómo juntar preguntas | Un formulario por duda |

**Decisiones del usuario** (formulario del 2026-11-13):

- La lista de tests no pide formulario. El agente pregunta solo si quita un test o no puede cubrir un AC.
- Una decisión de diseño que el spec no trae se sigue preguntando, como antes.
- El rol de spec no cambia.

**Qué se implementó.**

- **`gate.py sellar-tests --feature <id>`** reemplaza a `aprobar-tests`, que sigue valiendo como nombre anterior. La sella quien implementa, sin `--yes`, si la lista declara un test por AC. Exige `--yes`, con el SÍ del usuario, en dos casos: la lista quita un test que ya estaba sellado (renombrarlo cuenta), o deja un AC solo con verificación manual sin que el spec lo declare `[costura: manual]`. El backlog guarda las líneas selladas (`tests_sellados`) para medirlo. Los tests de un AC que una enmienda quitó se van sin preguntar.
- **El brief** (`contexto.py brief`) dice en modo pair: sella la lista y empieza, avanza ciclo tras ciclo sin preguntar si sigues, commitea en la rama sin pedir permiso, cuándo un formulario hace falta, cómo juntar las preguntas, y que un subagente devuelve la pregunta a quien lo lanzó.
- **Las 5 paradas dicen qué hace cada una.** Preguntan la 1 (decisión de diseño), la 3 (cambiar o borrar un test) y la 4 (dos intentos sin verde). La 2 (alcance no pedido) no pregunta: no se agrega y se anota como hallazgo. La 5 (paso grande) no pregunta: lo parte quien implementa.
- **El refactor en verde** dentro de los archivos de la feature lo aplica quien implementa, en su commit. Uno que cambia una interfaz pública es una decisión de diseño: parada 1.
- **"Paso a paso"** queda como pedido del usuario: ahí sí se pausa tras cada ciclo.
- **Varias features en paralelo**: un implementer por feature. El modo sigue siendo pair, la sesión principal sella las listas y lleva las paradas al usuario en un solo formulario.
- **Los textos dicen lo mismo**: `SKILL.md`, `commands/implementar.md`, `references/vertical-slice.md` (dos tablas: cuándo un formulario hace falta y cuándo no), `references/modelos.md`, las guías de Claude, Kimi, Codex y Grok, `README.md` y el contrato `AGENTS.md` que genera `stack.py`.

**Decisiones.**

- El gate de `close` sigue: sin lista sellada, con el sello viejo o con un AC sin test, no cierra. Se quitó el formulario, no la comprobación.
- Renombrar un test sellado cuenta como quitarlo. Comparar por cantidad de tests por AC dejaría cambiar un test por otro más débil sin que nadie lo vea.
- Una lista sellada antes de este hito no tiene línea base. El primer sello nuevo la crea.
- El contrato `AGENTS.md` cambió una frase. Las copias de los repos salen como desactualizadas hasta correr `stack.py normalizar`; no bloquean nada.

**Verificación.** [`tests/test_pair_automatico.py`](../tests/test_pair_automatico.py): 28 tests. 27 fallan contra el código anterior; el otro es un control (un delegado no recibe el protocolo de formularios). Un test recorre los textos de rol y falla si alguno vuelve a decir "1 paso y detente", "pausando tras cada" o "lista de tests aprobada".

**Lo que este hito no hace.** No cambia las preguntas del rol de spec ni las aprobaciones del usuario (`approve-spec`, `enmienda`, ficha nueva, cierre). No comprueba el ritmo: que el agente no pause lo ve el usuario en la sesión.

---

## 39. Hito 37: Grok Carga el Stack del Rol

**Problema.** En Grok el brief imprimía las reglas y el índice de skills, y la sesión no las tenía. Grok carga `.grok/rules/*.md` y `.grok/skills/<nombre>/SKILL.md` del repo donde está parada. No entra a un repo hermano: un front en la raíz y un servicio fuera dejaban al backend fuera. Varios stacks repiten el mismo nombre (`security-review`, `write-tests`, `add-feature`): copiarlos juntos haría que Grok se quede con uno.

**Qué se implementó.**

- **`scripts/grok_sesion.py`** copia, solo con host `grok`, las rules y skills del conjunto de ese rol. El nombre es `<stack>--<nombre>`. El `name` del frontmatter y el arranque de la descripción dicen el stack.
- **Leader, implementer y revisor** (`contexto.py brief`, y el briefing porque llama a `lineas_reglas`) publican los stacks de la feature.
- **El SDD** (`producto.py borrador --doc sdd` y `contexto.py stacks`) publica los stacks de todo el proyecto. **El PRD no copia.**
- La copia va a la raíz del arnés, a cada repo del conjunto y al worktree. Lleva la marca `harness-flow-grok`. El rol siguiente retira lo que ya no nombra. Una skill creada por el usuario, sin marca, no se toca.
- **`info/exclude`** deja la copia fuera de git. `close` no ve el árbol sucio. `stack.py normalizar` no escribe `.grok/` y sigue instalando `.claude/`, `.agents/` y `.gemini/`.
- No se escribe a través de un enlace. Un destino sin git solo recibe los archivos.

**Verificación.** [`tests/test_grok_sesion.py`](../tests/test_grok_sesion.py): 6 tests. Front Angular, servicio Go fuera y worktree; git limpio; skill excluida ausente y skill del usuario intacta; el rol siguiente retira el stack que ya no toca; el SDD publica y el PRD no; otro host no escribe `.grok/`.

**Lo que este hito no hace.** No llama a Context7. No convierte las normas de los libros en gates. No publica al abrir Grok: hace falta correr el comando del rol. Dos features en paralelo, en la misma sesión, se pisan. Guía: [`references/grok-sesion-stacks.md`](../references/grok-sesion-stacks.md).

---

## 40. Hito 38: Stacks .NET en Capas y .NET MVC

**Problema.** CALPIL tiene tres plantillas .NET y el arnés conocía una. Medido antes del cambio: la plantilla de la API en capas (`dotnet-layered`) y la del portal MVC (`dotnet-mvc`) se detectaban como `dotnet-hexagonal` con 55% de confianza. Recibían la norma hexagonal, que no es la suya. Con tres stacks del mismo lenguaje el puntaje no decide: el stack general suma puntos en cualquier repo con un `.csproj`, y un empate lo resolvía el orden del disco.

**Qué se implementó.**

- **`assets/stacks/dotnet-layered/`** (API REST). C# / .NET 10, un solo proyecto, una carpeta por feature y una clase por capa (`Controller → Service → Repository`). SQL Server con Dapper y `Microsoft.Data.SqlClient`, sin ORM. 4 reglas, 9 skills (`add-feature`, `add-api-endpoint`, `add-persistence`, `write-tests`, `architecture-review`, `security-review`, `dependency-review`, `debug-targeted`, `prepare-release`).
- **`assets/stacks/dotnet-mvc/`** (portal web). C# / .NET 10, ASP.NET Core MVC con vistas Razor. El portal no tiene base de datos ni reglas de negocio: todo dato pasa por una interfaz `I*Api`. 4 reglas, 9 skills (las de arriba, con `add-page` y `add-api-client` en lugar de `add-api-endpoint` y `add-persistence`).
- **Reglas y skills** salen de las plantillas de CALPIL. Las reglas llevan además `trigger: always_on` (AGY) y el validador de skills es el del arnés, que descubre `.agents/skills` o `.claude/skills`.
- **Verificador de cada stack** (`scripts/check-architecture.py`). Lee el código fuente, como `LayeringTests` y `ArchitectureTests` de las plantillas, y vale para cualquier nombre de proyecto.
  - `dotnet-layered`: dirección de capas por `using` y por identificador; SQL con un valor interpolado en un repositorio (solo se acepta una `const` del propio archivo); carpetas por capa (`Controllers/`, `Services/`, `Repositories/`); `Platform/` que referencia una feature; una feature que usa el repositorio de otra; paquete de ORM; `Thread.Sleep` en pruebas.
  - `dotnet-mvc`: controller con `HttpClient`, con el cliente concreto o con acceso a datos; vista con `@inject`, `Html.Raw` o código en línea; paquete o `using` de un proveedor de datos; CSP con `'unsafe-inline'`; `Thread.Sleep` en pruebas.
  - Los dos dicen lo que no pudieron medir (`NO se midieron`) y su encabezado lista lo que queda al review.
- **Detección entre stacks del mismo lenguaje.** El stack específico declara su señal propia (`requires_any`), lo que lo descarta (`anti_indicators`) y a qué stack general desplaza (`detection.supersedes`, clave nueva del motor). Con vistas Razor el repo es `dotnet-mvc`. Con un proyecto `*Api` con `Program.cs`, o con repositorios en carpetas de feature, es `dotnet-layered`. Con proyectos `*Domain`, `*Application` o `*Infrastructure` es `dotnet-hexagonal`, aunque sirva vistas. Un repo .NET sin esas señales queda en `dotnet-hexagonal`, como antes; también el que trae las dos (API y vistas en la misma solución, o un MVC con repositorios), porque ninguna de las dos normas es la suya. Un empate de puntaje lo decide el id.
- **Familia de stacks** (`stack.familia_de`). Los stacks unidos por `supersedes` compiten por el mismo tipo de repo. Dentro de un repo, la carpeta de un proyecto que mirada sola califica para otro stack de la familia (`Acme.WebApi/` con vistas, en una solución con los proyectos en la raíz) no es otro destino: la gobierna la norma del repo. Una carpeta de otra familia (`web/` Angular) sigue siendo otro destino.
- **Versión mínima de .NET** (`stack.py auditar`). Vale para todo stack con `framework: dotnet` y lee también `Directory.Build.props`, donde las dos plantillas nuevas declaran el `TargetFramework`. Se corrigió además la comparación: `net8.0` contra el mínimo `8.0.0` avisaba de la versión mínima misma.
- **Repo recién creado.** `arquitectura.rutas_en_disco` mide lo que hay en disco cuando el repo git no versiona nada todavía. Antes un proyecto nuevo salido de la plantilla (`git init`, sin commits) salía como un repo sin código.
- **Multi-LLM.** No hay código por host: `stack.py normalizar` instala las reglas y skills en `.claude/`, `.agents/` y `.gemini/`, y el brief, el briefing del revisor y el borrador del SDD entregan el texto de la norma a cualquier agente.

**Verificación.** [`tests/test_stacks_dotnet.py`](../tests/test_stacks_dotnet.py): 55 tests, con repos armados en carpetas temporales. Detección de los tres stacks .NET, del caso mixto y de un proyecto con API y portal en repos separados; `supersedes` y la familia con manifests de prueba; cada regla de los dos verificadores, con su caso aceptado; paridad multi-LLM completa al normalizar; versión mínima; repo sin commits. Con el motor anterior (`stack.py` y `arquitectura.py` de `deec6f8`) fallan 8. Las tres plantillas .NET de CALPIL se detectan como su stack con 100% y pasan su verificador sin avisos.

**Lo que este hito no hace.** No agrega plan de refactor detallado ni scaffolding para los dos stacks: reciben el plan genérico, un paso por incumplimiento medido. No mide SQL armado por concatenación, reglas de negocio dentro de un controller, cambios de estado por GET ni el uso de `[AllowAnonymous]`. No agrega stacks para las plantillas `nestjs-layered`, `nestjs-bff` y `springboot-layered`. Un repo .NET sin proyectos `*Domain`, `*Application` ni `*Infrastructure`, normalizado antes como `dotnet-hexagonal`, pasa al stack específico en la siguiente detección si tiene una sola de las dos señales: vistas Razor, o un proyecto `*Api` o repositorios en carpetas de feature.

---

## 41. Hito 39: Tres Mecanismos de Autonomía y las Decisiones del Usuario

**Problema.** Un agente al que hay que revisarle cada paso deja al humano como el paso lento. Origen: los tres mecanismos de una ingeniera de SpaceX que coordina decenas de agentes (feedback loop, agent evals y guardrails; resumen en `https://www.youtube.com/watch?v=PXd2KzUhDUc`).

**Qué se implementó en `6f03db9`.** `scripts/feature_map.py` (mapa de funcionalidades en `harness/feature-map.json`, en el brief, y reproducción de bugs en `docs/impl-<id>.md`), `scripts/evals.py` (examen de una skill: corridas en paralelo, juez aislado, score y hash de la skill) y `scripts/guardrails.py` (reglas del proyecto y defaults por stack, política de comentarios y fronteras; bloquean `verify` y `close`). Guía: [`references/autonomia-agentes-spacex.md`](../references/autonomia-agentes-spacex.md). Tests: `tests/test_mecanismos_autonomia.py`.

**Decisiones del usuario (2026-11-22) y qué se agregó para cumplirlas.**

- **Los AC de verificación manual los comprueba primero el agente** (`scripts/comprobacion.py`, nuevo). Antes iban directo al usuario y `close` cerraba sin constancia de que alguien los mirara. `registrar` guarda qué hizo el agente, qué vio y la huella de la evidencia. Lo que no pudo comprobar (`no-pude`) llega al usuario, y su respuesta se registra con `--usuario --yes --por`; el agente no puede registrar por él. `gate.py close` exige una comprobación `ok` por cada AC que la lista de tests cubre solo con verificación manual. Una comprobación anterior a una enmienda no vale.
- **Un guardrail lo propone el agente y lo registra el SÍ del usuario.** `guardrails.py agregar` y `promover` registraban sin preguntar. Ahora, sin `--yes --por`, muestran la propuesta y salen con error.
- **Los guardrails bloquean también la subida.** `guardrails.py instalar-hook --yes` instala un hook `pre-push` por repo. Mide las líneas que se suben con el mismo motor. Deja pasar las líneas commiteadas antes de que la regla rigiera (una subida puede llevar trabajo viejo). No reemplaza un hook ajeno ni toca `core.hooksPath`. Si no puede medir, bloquea.
- **Un eval lleva un grupo de control.** Corridas que resuelven el caso sin la skill, que el juez corrige sin saberlo (`corridas_control` en la suite, `registrar --control <caso>:<n>`). No entran al score. Si la skill no sube el score 15 puntos sobre el control, la ronda no aprueba: un examen que se aprueba igual sin la skill no dice nada de la skill.
- **La regla rige para los specs nuevos.** `require_feature_map` bloqueaba en `close` también a las features que ya estaban en curso. Ahora `approve-spec` deja `autocomprobacion` en la primera aprobación, y solo esas features se bloquean por el mapa, la reproducción de bugs y los AC manuales. Las demás reciben el mismo mensaje como aviso.

**Verificación.** [`tests/test_autonomia_decisiones.py`](../tests/test_autonomia_decisiones.py): 36 tests. Se actualizó un test de `test_mecanismos_autonomia.py` que promovía un guardrail sin el SÍ.

**Lo que este hito no hace.** No usa la aplicación por el agente ni lanza los agentes de un eval: eso lo hace el host. El arnés guarda la huella de la evidencia; no mira la captura. El hook no corre los `comandos` de `guardrails.json` y no se versiona: cada clon lo instala. Los guardrails por defecto sí miden las features en curso, porque actúan sobre las líneas nuevas.

---

## 42. Hito 40: Las Normas se Consultan y Queda Escrito

**Problema.** El Hito 31 garantizó que cada rol *recibe* las normas de los libros y de OWASP. No garantizaba que se *consultaran*. Auditoría del 2026-12-08, sobre `6fdbc20`, con un brief y un briefing generados en un proyecto de prueba:

- Leer la referencia de una norma era opcional y no dejaba rastro. Ni la evidencia ni el acta decían qué normas aplicaban ni cuáles se auditaron, y `gate.py` no leía nada de normas. "Auditó OWASP y está limpio" era igual a "no lo miró".
- El briefing del revisor traía la ruta de cada referencia y no el comando que la imprime. El brief del implementer sí lo traía.
- Los secretos se escaneaban solo en `close` y como alerta en el briefing: ya estaban commiteados.
- Un diff que tocaba dependencias recibía un aviso "confirma que corriste `stack.py auditar`". Nada registraba que hubiera corrido.
- Las etiquetas OWASP eran de la edición 2021 y no decían el año. En el Top 10:2025, `A03` dejó de ser inyección. La referencia citaba CLASP, un proceso que OWASP ya no mantiene.
- En una enmienda el leader no recibía las líneas `en el spec:` de las normas.
- Una referencia solo se podía leer entera (Code Complete: 118 KB).
- `approve-spec` sellaba un spec con un endpoint y sin AC negativo: solo avisaba.
- `agents/implementer.md` y `agents/revisor.md` repetían las normas con detalles que el registro no tiene.
- Qué norma tocaba un diff lo decidía solo el revisor: podía marcar "no aplica" la seguridad de un endpoint.

**Decisiones del usuario (2026-12-08) y qué se implementó.**

- **El acta responde por cada norma.** `normas.problemas_acta` y `gate.py revision`: el acta lleva `## Normas auditadas`, una fila por norma (si aplica, resultado y cita o motivo). Sin ella no se sella, ni se sella `approved` con una fila bloqueante o mayor. El formato lo imprimen el briefing y `normas.py --acta`.
- **La referencia es el conocimiento; el bloque es el resumen.** El brief y el briefing mandan a leer la referencia de la norma que el cambio toca y dan el comando. `normas.py --ref <id>` lista las secciones, `--seccion <texto>` imprime una y `--completa` la entera. Una sección que no existe sale con exit 2.
- **Qué normas toca la feature lo dicen el spec y el diff.** `normas.materias_detectadas` marca las normas con una señal que no depende de una opinión: costura de endpoint (`seguridad`), costura sobre la app o bug (`autonomia`), código cambiado (`diseno`, `refactor`, `construccion`), manifiesto tocado (`documentacion`), SQL (`datos`), SDK de un modelo de lenguaje (`ia`), posible secreto (`seguridad`). El brief las marca `TU FEATURE LA TOCA`, el briefing las lista en `MATERIAS DETECTADAS` y el acta no puede decir "no aplica" de ninguna.
- **Leer la referencia queda registrado.** Los comandos del brief y del briefing llevan `--feature <id> --raiz <ruta>`. Leer una sección o la referencia entera anota la consulta fuera del árbol (`<raíz>/.git/harness-flow-consultas.jsonl`; en una raíz sin `.git`, en `harness/progress/`). `gate.py revision` no sella una norma marcada `si` cuya referencia no se consultó. Ver el índice no cuenta. Regla `require_consulta_normas` (por defecto `true`).
- **Rige para los specs nuevos.** `approve-spec` deja `normas_en_acta` en la primera aprobación. En una feature anterior, los problemas del acta y la auditoría de dependencias faltante son avisos: a una feature en curso no se le cambia la regla.
- **OWASP Top 10:2025 con el año en cada etiqueta**, en el registro, los gates, los guardrails, las plantillas y las reglas de los stacks. La referencia trae la equivalencia 2021→2025, SAMM en lugar de CLASP, ASVS 5.0.0, API Security Top 10:2023, los riesgos del Top 10 for LLM Applications por nombre (norma `ia`) y los grupos de MASVS en los stacks móviles. Los errores tragados (norma `construccion`) quedan ligados a A10:2025.
- **Secretos antes del cierre.** El guardrail fijo `sin-secretos` corre donde corren los guardrails: `guardrails.py check`, `gate.py verify`, hook pre-push, briefing y `close`. No se desactiva.
- **Auditoría de dependencias registrada.** `stack.py auditar --feature <id>` guarda el estado y la huella de los manifiestos. `close` bloquea un diff que tocó dependencias sin esa auditoría vigente en verde. Aceptar un resultado que no salió limpio es del usuario (`--aceptar "<motivo>" --yes --por`). Regla `require_auditoria_deps` (por defecto `true`).
- **`approve-spec` no sella un endpoint sin AC negativo**, salvo que `## Fuera de alcance` diga por qué no aplica. En un spec ya sellado `check-spec` solo avisa.
- **El leader recibe lo del spec en una enmienda** (spec cambiado después del sello).
- **`agents/*.md` ya no repite las normas**: manda al brief, al briefing, a la referencia y al acta.

**Verificación.** [`tests/test_normas_consulta.py`](../tests/test_normas_consulta.py): 88 tests. Contra el árbol anterior (`6fdbc20`) fallan 77; los 11 que pasan son los controles de lo que debe seguir permitido. Las fixtures que sellan un review agregan la sección con `tests/acta_normas.py` (`sellable`: todas las normas auditadas y su referencia consultada). Se actualizaron los tests que certificaban el comportamiento anterior: etiquetas de 2021, cierre que solo avisaba por dependencias, sello de un endpoint sin AC negativo y la lista de normas copiada en `agents/`.

**De paso.** `postmerge_frontend.py` dice ahora el motivo de un "Angular error tardío/no controlado" (la razón y el primer error que reportó Vitest). En la primera corrida de la suite un test falló con ese mensaje y sin él no se podía saber por qué. Seis corridas en paralelo del mismo test no lo reprodujeron: la causa quedó sin confirmar.

**Lo que este hito no hace.** El registro de una consulta prueba que el comando corrió, no que el agente entendió lo que leyó. No analiza el código contra las normas: eso sigue siendo del revisor. `patrones`, `rendimiento`, `servicios`, `comunicacion` y `revision` no tienen señal determinista: su columna `Aplica` la decide el revisor. El registro de la auditoría vive en el backlog y se commitea antes de cerrar, como los demás sellos. El registro de consultas es local a la máquina: no viaja con el repo.

---

## 43. Hito 41: Los Libros como Skills por Paso

**Problema.** Los hitos 13 y 14 resumieron *Code Complete* y *Design Patterns* en un archivo cada uno (`references/code-complete-mcconnell.md`, 1.085 líneas; `references/design-patterns-gof.md`, 510 líneas), atados a una norma de cuatro líneas para quien escribe y tres para quien revisa. El Hito 40 hizo que su lectura quedara registrada. Seguía faltando lo demás:

- Nada decía qué parte de un libro le toca a cada paso. El leader, el implementer, el revisor y quien cierra recibían el mismo nombre de archivo.
- El acta se conformaba con cualquier sección leída. Leer el capítulo 2 valía para auditar el manejo de errores del capítulo 8.
- Las 37 checklists de *Code Complete*, su parte más operativa, no estaban como checklists.
- *The Pragmatic Programmer* no estaba en el arnés.
- En Claude Code y en Hermes ese conocimiento no existía como skill: solo como un archivo que había que saber abrir.
- La norma `patrones` no tenía ninguna señal: que un diff introdujera una interfaz o una fábrica lo decidía solo el revisor.

**Decisiones del usuario (2026-12-09).** Solo skills redactadas con palabras propias: el arnés no lee el texto de los libros. Una skill por paso. Carga determinista (brief, briefing, registro y acta) y, además, skills nativas, también en Hermes. Para los libros que ya tenían resumen: revisar el libro entero por si al resumen le faltaba algo. El acta exige leídas todas las skills de cada norma que aplica, no solo la del revisor y las activadas. La norma `patrones` se detecta por interfaces y por nombres de patrón. Las cuatro inconsistencias que los redactores encontraron en el arnés se arreglan, y tres hallazgos sin severidad entran al registro como mayores.

**El texto de los libros no entra al repo.** El repo es público y los tres libros tienen copyright. Las skills resumen criterios, citan el capítulo o la sección y reescriben las checklists como preguntas propias para el arnés y sus stacks. No hay frases, tips numerados, muestras de código ni diagramas de los libros. Al trasladar los resúmenes anteriores se reescribieron las frases que habían quedado pegadas al original (dos citas en *Code Complete*, tres definiciones en *Design Patterns*) y se corrigieron dos datos que el resumen daba mal (una cifra de Knuth y cuándo carga un proxy inteligente).

**Qué se implementó.**

- **19 skills en `skills/<libro>-*/SKILL.md`**, 6.244 líneas y 1.160 preguntas de checklist. Cada una trae `## Cuándo se carga`, `## Reglas del paso`, `## Checklist`, un `##` por cada capítulo o sección que cubre y sus conflictos cerrados con el arnés. Las de cada libro cubren sus partes una sola vez.

  | Paso | Code Complete (35 capítulos) | The Pragmatic Programmer (46 secciones) | Design Patterns (6 capítulos) |
  | --- | --- | --- | --- |
  | Producto y leader | `code-complete-prerrequisitos` | `pragmatic-programmer-requisitos-y-enfoque` | `design-patterns-cuando-entra-un-patron` |
  | Implementer | `code-complete-diseno-y-rutinas`, `-datos-y-control`, `-pruebas-y-depuracion`, `-refactor-y-rendimiento`, `-codigo-legible` | `pragmatic-programmer-diseno-flexible`, `-paranoia`, `-codigo-y-pruebas` | `design-patterns-creacionales`, `-estructurales`, `-comportamiento` |
  | Revisor | `code-complete-revision` | `pragmatic-programmer-revision` | `design-patterns-revision` |
  | Cierre | `code-complete-integracion-y-cambio` | `pragmatic-programmer-automatizacion-y-entrega` | no tiene |
  | Líneas | 3.033 | 1.959 | 1.252 |

- **Dos clases de libro** (`general` en `LIBROS`). Un libro general habla de todo cambio de código: tiene skill en cada paso y sus skills se exigen en toda feature que cambia código. Un catálogo (*Design Patterns*) se carga cuando su tema aparece: no tiene skill de cierre, `approve-spec` no avisa por él y sus skills se exigen solo con `patrones | si`.
- **El fondo de los resúmenes se trasladó, no se reescribió.** El texto de los hitos 13 y 14 pasó a la skill de su capítulo con las mismas decisiones y las mismas tablas. Las dos referencias quedaron como mapas (84 y 67 líneas). El catálogo de los 23 patrones y su capa sigue en `patrones-gof-y-refactoring.md`.
- **Revisión de brechas contra el libro.** Después del traslado, cada capítulo de *Code Complete* y de *Design Patterns* se leyó entero contra su skill. Lo que el resumen no traía y cambia lo que alguien hace o mira en un paso se agregó con palabras propias; lo que el arnés ya había dejado fuera, lo que es de otro dueño y lo que envejeció quedó fuera con su motivo. Las skills de *Code Complete* pasaron de 2.073 a 3.033 líneas. Ejemplos de lo agregado: el desborde en un resultado intermedio, el `break` que sale del `switch` y no del bucle, dónde rinde refactorizar, la lectura a solas (en una inspección, el 90 % de los defectos aparece en la preparación individual), el comentario que no cuenta la historia del cambio, las violaciones semánticas del encapsulamiento, push frente a pull en Observer, quién decide la transición en State. Cada choque nuevo entre el libro y el arnés quedó escrito como conflicto cerrado, y gana el arnés. *The Pragmatic Programmer* no tenía resumen previo: sus skills se escribieron leyendo cada sección del libro.
- **Registro único.** `LIBROS` y `SKILLS_LIBRO` en `scripts/normas.py`: libro, norma, partes, pasos y para qué. `normas.py --ref <skill>` lee una skill igual que una referencia (índice, `--seccion`, `--completa`) y registra la lectura con el nombre de la skill. `normas.py --skills --paso <paso>` lista las de un paso.
- **Cada paso recibe las suyas.** `normas.lineas_skills` arma el bloque `SKILLS DE LIBRO PARA ESTE PASO`, agrupado por libro. Lo imprimen `producto.py borrador` (producto), `contexto.py brief` (leader mientras el spec no está sellado o está en enmienda; implementer siempre) y `revision.py --briefing` (revisor). `commands/cierre.md` abre con las del cierre.
- **La feature activa skills** (`normas.skills_activadas`), con señales que no dependen de una opinión:

  | Señal | Skill |
  | --- | --- |
  | Archivo de código nuevo que no es test | `code-complete-diseno-y-rutinas` |
  | Test en el diff | `code-complete-pruebas-y-depuracion` |
  | `--kind bug` | `code-complete-pruebas-y-depuracion` y `pragmatic-programmer-codigo-y-pruebas` |
  | Un AC pide rendimiento o refactor, o la feature es una normalización | `code-complete-refactor-y-rendimiento` |
  | Enmienda en curso | `code-complete-integracion-y-cambio` |
  | Línea agregada que maneja un error o un recurso | `pragmatic-programmer-paranoia` |
  | Tipo declarado con nombre de patrón | la skill de su familia en `design-patterns-*` |

  La misma señal general marca la skill de un solo libro. La marca (`TU FEATURE LA ACTIVA`) dice por cuál empezar; no decide qué se exige. `normas.detectar` mide el diff una sola vez para las normas y para las skills.
- **La norma `patrones` ya tiene señal.** Una línea agregada que declara una interfaz (`interface`, `trait`, `protocol`, `abstract class`, `type X interface`, una clase que hereda de `ABC`) o un tipo con nombre de patrón la detecta: no puede ir como `no` en el acta. Usar una fábrica que ya existía no cuenta. `State` e `Iterator` no están en la lista.
- **El acta las exige todas.** Cada skill pertenece a una norma: 10 a `construccion`, 4 a `diseno`, 5 a `patrones`. Con esa norma en `si`, `gate.py revision` no sella si en la feature falta leer una sola de sus skills (`normas.skills_del_acta`). El briefing las lista todas con `[exigida, norma <id>]`. Leer una sección basta para que cuente. Todo diff que cambia código detecta `construccion` y `diseno`: son 14 lecturas en toda feature con código, y 19 si `patrones` aplica. Usa la regla `require_consulta_normas`.
- **Rige para los specs nuevos.** `approve-spec` deja `skills_libro` en la primera aprobación. Un spec anterior se sella con la referencia de la norma o con cualquiera de sus skills leída.
- **Avisos en el sellado del spec y en el cierre.** `approve-spec` y `close` avisan si falta leer la skill de su paso de un libro general. No bloquean.
- **Skills nativas.** `skills/` es la carpeta que Claude Code escanea por defecto en un plugin: aparecen como `harness-flow:<skill>`. Hermes las encuentra al recorrer la carpeta (no entra a `references/`, `templates/`, `assets/` ni `scripts/`) y las suma a su índice: 19 skills más en `hermes skills list`. Un test anterior (`tests/test_indice_hermes.py`, del commit que movió los stacks a `assets/`) exigía que Hermes indexara solo la skill raíz. El usuario decidió (2026-12-09) que las de libro sí entren. El test exige ahora la raíz más las skills del registro, y ninguna plantilla de stack. `claude plugin validate .` pasa.
- **La severidad sigue saliendo del registro.** Las tres listas del revisor dicen qué mirar. Ninguna skill crea una severidad: los tres hallazgos nuevos entraron por `NORMAS`, con el sí del usuario.

**Verificación.** [`tests/test_skills_libro.py`](../tests/test_skills_libro.py): 58 tests. Cubren el registro (las partes de cada libro una vez, frontmatter, secciones, enlaces, mapa), la lectura por comando, la entrega por paso, las señales, lo que exige el acta, los avisos y la vigencia. Contra el árbol anterior (`dbbe435`) el archivo no carga: `SKILLS_LIBRO` no existe.

**Inconsistencias del arnés que los redactores encontraron, y cómo quedaron.**

- `templates/sdd.md` decía "usa Strategy / State..." en imperativo, y `templates/spec.md` citaba "program to an interface" sin límite. Ahora un patrón se nombra en un `D-n` solo si su eje de variación ya existe o el PRD lo declara, y la costura mide el puerto sin pedir una interfaz por clase.
- `patrones-gof-y-refactoring.md` recetaba `Hide Delegate` para Message Chains y a la vez listaba Middle Man como olor. Ahora dice cuál manda: se mueve la conducta o se pasa el dato; un método que solo reenvía no cumple la Ley de Deméter, cambia una cadena por un pass-through. Su muestra de Strategy usaba `ITaxStrategy` y `DomesticTaxStrategy`; ahora usa `ITaxRule` y `DomesticTax`, el nombre del negocio.
- Las "cuatro decisiones caras" eran una lista en `commands/producto.md` y otra en `SKILL.md`, `templates/sdd.md` y `vertical-slice.md`. Quedó una: multi-tenant, permisos o roles, offline, multi-idioma o multi-moneda. Persistencia, contratos y concurrencia se documentan además en `## Decisiones`.
- Tres hallazgos no caían en ninguna línea `audita` y quedaban como observación menor. Entran al registro como mayores, cada uno con su línea para quien escribe: recurso que se abre y no se libera en algún camino (`construccion`), acoplamiento temporal (`diseno`) y chequeo apagado sin motivo escrito (`autonomia`).
- `stack.py normalizar` conservaba en silencio la copia que el proyecto editó, y `verificar` la reportaba como advertencia: chocaba con "el código generado no se edita a mano". Decisión del usuario: la copia se sigue conservando, pero editar exige declararlo. Sin declarar, `verificar` la cuenta como hallazgo (exit 1), el arranque de sesión lo avisa por repo y el brief la entrega marcada `SIN DECLARAR`. `stack.py declarar-edicion --copia <ruta>|--todas --motivo --yes --por` la declara en `.harness-flow-ediciones.json`, versionado en el repo, con la huella de la copia: si se vuelve a editar, deja de valer. `normalizar --reemplazar` borra la declaración. No crea la feature #0. Tests: `EdicionDeclaradaTests` en `tests/test_copias.py` (13).

**Lo que este hito no hace.** No toca el backlog de ningún proyecto. Las fichas que ya existen en ADR siguen como el usuario las dejó.

---

## 38. Hito 36: El Pair Avanza Solo

**Problema.** Reportado por el usuario el 2026-11-13: "la idea es que pregunte en formulario cuando sea realmente necesario; ahora se da muchas vueltas y no avanza". Medido en la transcripción de una sesión de un proyecto real:

| Qué se midió | Resultado |
| --- | --- |
| Preguntas de formulario en la sesión | 166 |
| Preguntas donde el usuario eligió la primera opción | 150 |
| Listas de tests que el usuario aprobó | 17 de 17, sin cambiar una línea |
| Preguntas con opción recomendada, y cuántas aceptó | 103, aceptó 92 |

El usuario había pedido "pair automatic", y aun así una corrección chica costó tres formularios seguidos: dónde arreglarlo, si aprobaba la enmienda, y si aprobaba la lista de tests con tres tests nuevos.

**Qué fallaba en el arnés.**

| # | Falla | Efecto |
| --- | --- | --- |
| 1 | Los textos decían dos cosas a la vez: "avanza de forma autónoma" (`vertical-slice.md`, sección 6) y "haz 1 paso y detente" con `¿seguimos?` (`commands/implementar.md`, sección 4 de la misma guía, guías de Kimi, Codex, Grok y Claude) | El agente no sabía cuál seguir |
| 2 | `gate.py aprobar-tests` exigía `--yes`, y `close` exigía el sello fresco | Un formulario por lista, y otro cada vez que la lista crecía |
| 3 | Las 5 paradas no decían cuáles preguntan | Alcance no pedido y paso grande terminaban en pregunta |
| 4 | El commit y el refactor en verde esperaban el OK del usuario | Más pausas sin decisión real |
| 5 | Ningún texto decía qué no se pregunta, ni cómo juntar preguntas | Un formulario por duda |

**Decisiones del usuario** (formulario del 2026-11-13):

- La lista de tests no pide formulario. El agente pregunta solo si quita un test o no puede cubrir un AC.
- Una decisión de diseño que el spec no trae se sigue preguntando, como antes.
- El rol de spec no cambia.

**Qué se implementó.**

- **`gate.py sellar-tests --feature <id>`** reemplaza a `aprobar-tests`, que sigue valiendo como nombre anterior. La sella quien implementa, sin `--yes`, si la lista declara un test por AC. Exige `--yes`, con el SÍ del usuario, en dos casos: la lista quita un test que ya estaba sellado (renombrarlo cuenta), o deja un AC solo con verificación manual sin que el spec lo declare `[costura: manual]`. El backlog guarda las líneas selladas (`tests_sellados`) para medirlo. Los tests de un AC que una enmienda quitó se van sin preguntar.
- **El brief** (`contexto.py brief`) dice en modo pair: sella la lista y empieza, avanza ciclo tras ciclo sin preguntar si sigues, commitea en la rama sin pedir permiso, cuándo un formulario hace falta, cómo juntar las preguntas, y que un subagente devuelve la pregunta a quien lo lanzó.
- **Las 5 paradas dicen qué hace cada una.** Preguntan la 1 (decisión de diseño), la 3 (cambiar o borrar un test) y la 4 (dos intentos sin verde). La 2 (alcance no pedido) no pregunta: no se agrega y se anota como hallazgo. La 5 (paso grande) no pregunta: lo parte quien implementa.
- **El refactor en verde** dentro de los archivos de la feature lo aplica quien implementa, en su commit. Uno que cambia una interfaz pública es una decisión de diseño: parada 1.
- **"Paso a paso"** queda como pedido del usuario: ahí sí se pausa tras cada ciclo.
- **Varias features en paralelo**: un implementer por feature. El modo sigue siendo pair, la sesión principal sella las listas y lleva las paradas al usuario en un solo formulario.
- **Los textos dicen lo mismo**: `SKILL.md`, `commands/implementar.md`, `references/vertical-slice.md` (dos tablas: cuándo un formulario hace falta y cuándo no), `references/modelos.md`, las guías de Claude, Kimi, Codex y Grok, `README.md` y el contrato `AGENTS.md` que genera `stack.py`.

**Decisiones.**

- El gate de `close` sigue: sin lista sellada, con el sello viejo o con un AC sin test, no cierra. Se quitó el formulario, no la comprobación.
- Renombrar un test sellado cuenta como quitarlo. Comparar por cantidad de tests por AC dejaría cambiar un test por otro más débil sin que nadie lo vea.
- Una lista sellada antes de este hito no tiene línea base. El primer sello nuevo la crea.
- El contrato `AGENTS.md` cambió una frase. Las copias de los repos salen como desactualizadas hasta correr `stack.py normalizar`; no bloquean nada.

**Verificación.** [`tests/test_pair_automatico.py`](../tests/test_pair_automatico.py): 28 tests. 27 fallan contra el código anterior; el otro es un control (un delegado no recibe el protocolo de formularios). Un test recorre los textos de rol y falla si alguno vuelve a decir "1 paso y detente", "pausando tras cada" o "lista de tests aprobada".

**Lo que este hito no hace.** No cambia las preguntas del rol de spec ni las aprobaciones del usuario (`approve-spec`, `enmienda`, ficha nueva, cierre). No comprueba el ritmo: que el agente no pause lo ve el usuario en la sesión.

---

## 39. Hito 37: Grok Carga el Stack del Rol

**Problema.** En Grok el brief imprimía las reglas y el índice de skills, y la sesión no las tenía. Grok carga `.grok/rules/*.md` y `.grok/skills/<nombre>/SKILL.md` del repo donde está parada. No entra a un repo hermano: un front en la raíz y un servicio fuera dejaban al backend fuera. Varios stacks repiten el mismo nombre (`security-review`, `write-tests`, `add-feature`): copiarlos juntos haría que Grok se quede con uno.

**Qué se implementó.**

- **`scripts/grok_sesion.py`** copia, solo con host `grok`, las rules y skills del conjunto de ese rol. El nombre es `<stack>--<nombre>`. El `name` del frontmatter y el arranque de la descripción dicen el stack.
- **Leader, implementer y revisor** (`contexto.py brief`, y el briefing porque llama a `lineas_reglas`) publican los stacks de la feature.
- **El SDD** (`producto.py borrador --doc sdd` y `contexto.py stacks`) publica los stacks de todo el proyecto. **El PRD no copia.**
- La copia va a la raíz del arnés, a cada repo del conjunto y al worktree. Lleva la marca `harness-flow-grok`. El rol siguiente retira lo que ya no nombra. Una skill creada por el usuario, sin marca, no se toca.
- **`info/exclude`** deja la copia fuera de git. `close` no ve el árbol sucio. `stack.py normalizar` no escribe `.grok/` y sigue instalando `.claude/`, `.agents/` y `.gemini/`.
- No se escribe a través de un enlace. Un destino sin git solo recibe los archivos.

**Verificación.** [`tests/test_grok_sesion.py`](../tests/test_grok_sesion.py): 6 tests. Front Angular, servicio Go fuera y worktree; git limpio; skill excluida ausente y skill del usuario intacta; el rol siguiente retira el stack que ya no toca; el SDD publica y el PRD no; otro host no escribe `.grok/`.

**Lo que este hito no hace.** No llama a Context7. No convierte las normas de los libros en gates. No publica al abrir Grok: hace falta correr el comando del rol. Dos features en paralelo, en la misma sesión, se pisan. Guía: [`references/grok-sesion-stacks.md`](../references/grok-sesion-stacks.md).

---

## 40. Hito 38: Stacks .NET en Capas y .NET MVC

**Problema.** CALPIL tiene tres plantillas .NET y el arnés conocía una. Medido antes del cambio: la plantilla de la API en capas (`dotnet-layered`) y la del portal MVC (`dotnet-mvc`) se detectaban como `dotnet-hexagonal` con 55% de confianza. Recibían la norma hexagonal, que no es la suya. Con tres stacks del mismo lenguaje el puntaje no decide: el stack general suma puntos en cualquier repo con un `.csproj`, y un empate lo resolvía el orden del disco.

**Qué se implementó.**

- **`assets/stacks/dotnet-layered/`** (API REST). C# / .NET 10, un solo proyecto, una carpeta por feature y una clase por capa (`Controller → Service → Repository`). SQL Server con Dapper y `Microsoft.Data.SqlClient`, sin ORM. 4 reglas, 9 skills (`add-feature`, `add-api-endpoint`, `add-persistence`, `write-tests`, `architecture-review`, `security-review`, `dependency-review`, `debug-targeted`, `prepare-release`).
- **`assets/stacks/dotnet-mvc/`** (portal web). C# / .NET 10, ASP.NET Core MVC con vistas Razor. El portal no tiene base de datos ni reglas de negocio: todo dato pasa por una interfaz `I*Api`. 4 reglas, 9 skills (las de arriba, con `add-page` y `add-api-client` en lugar de `add-api-endpoint` y `add-persistence`).
- **Reglas y skills** salen de las plantillas de CALPIL. Las reglas llevan además `trigger: always_on` (AGY) y el validador de skills es el del arnés, que descubre `.agents/skills` o `.claude/skills`.
- **Verificador de cada stack** (`scripts/check-architecture.py`). Lee el código fuente, como `LayeringTests` y `ArchitectureTests` de las plantillas, y vale para cualquier nombre de proyecto.
  - `dotnet-layered`: dirección de capas por `using` y por identificador; SQL con un valor interpolado en un repositorio (solo se acepta una `const` del propio archivo); carpetas por capa (`Controllers/`, `Services/`, `Repositories/`); `Platform/` que referencia una feature; una feature que usa el repositorio de otra; paquete de ORM; `Thread.Sleep` en pruebas.
  - `dotnet-mvc`: controller con `HttpClient`, con el cliente concreto o con acceso a datos; vista con `@inject`, `Html.Raw` o código en línea; paquete o `using` de un proveedor de datos; CSP con `'unsafe-inline'`; `Thread.Sleep` en pruebas.
  - Los dos dicen lo que no pudieron medir (`NO se midieron`) y su encabezado lista lo que queda al review.
- **Detección entre stacks del mismo lenguaje.** El stack específico declara su señal propia (`requires_any`), lo que lo descarta (`anti_indicators`) y a qué stack general desplaza (`detection.supersedes`, clave nueva del motor). Con vistas Razor el repo es `dotnet-mvc`. Con un proyecto `*Api` con `Program.cs`, o con repositorios en carpetas de feature, es `dotnet-layered`. Con proyectos `*Domain`, `*Application` o `*Infrastructure` es `dotnet-hexagonal`, aunque sirva vistas. Un repo .NET sin esas señales queda en `dotnet-hexagonal`, como antes; también el que trae las dos (API y vistas en la misma solución, o un MVC con repositorios), porque ninguna de las dos normas es la suya. Un empate de puntaje lo decide el id.
- **Familia de stacks** (`stack.familia_de`). Los stacks unidos por `supersedes` compiten por el mismo tipo de repo. Dentro de un repo, la carpeta de un proyecto que mirada sola califica para otro stack de la familia (`Acme.WebApi/` con vistas, en una solución con los proyectos en la raíz) no es otro destino: la gobierna la norma del repo. Una carpeta de otra familia (`web/` Angular) sigue siendo otro destino.
- **Versión mínima de .NET** (`stack.py auditar`). Vale para todo stack con `framework: dotnet` y lee también `Directory.Build.props`, donde las dos plantillas nuevas declaran el `TargetFramework`. Se corrigió además la comparación: `net8.0` contra el mínimo `8.0.0` avisaba de la versión mínima misma.
- **Repo recién creado.** `arquitectura.rutas_en_disco` mide lo que hay en disco cuando el repo git no versiona nada todavía. Antes un proyecto nuevo salido de la plantilla (`git init`, sin commits) salía como un repo sin código.
- **Multi-LLM.** No hay código por host: `stack.py normalizar` instala las reglas y skills en `.claude/`, `.agents/` y `.gemini/`, y el brief, el briefing del revisor y el borrador del SDD entregan el texto de la norma a cualquier agente.

**Verificación.** [`tests/test_stacks_dotnet.py`](../tests/test_stacks_dotnet.py): 55 tests, con repos armados en carpetas temporales. Detección de los tres stacks .NET, del caso mixto y de un proyecto con API y portal en repos separados; `supersedes` y la familia con manifests de prueba; cada regla de los dos verificadores, con su caso aceptado; paridad multi-LLM completa al normalizar; versión mínima; repo sin commits. Con el motor anterior (`stack.py` y `arquitectura.py` de `deec6f8`) fallan 8. Las tres plantillas .NET de CALPIL se detectan como su stack con 100% y pasan su verificador sin avisos.

**Lo que este hito no hace.** No agrega plan de refactor detallado ni scaffolding para los dos stacks: reciben el plan genérico, un paso por incumplimiento medido. No mide SQL armado por concatenación, reglas de negocio dentro de un controller, cambios de estado por GET ni el uso de `[AllowAnonymous]`. No agrega stacks para las plantillas `nestjs-layered`, `nestjs-bff` y `springboot-layered`. Un repo .NET sin proyectos `*Domain`, `*Application` ni `*Infrastructure`, normalizado antes como `dotnet-hexagonal`, pasa al stack específico en la siguiente detección si tiene una sola de las dos señales: vistas Razor, o un proyecto `*Api` o repositorios en carpetas de feature.

---

## 41. Hito 39: Tres Mecanismos de Autonomía y las Decisiones del Usuario

**Problema.** Un agente al que hay que revisarle cada paso deja al humano como el paso lento. Origen: los tres mecanismos de una ingeniera de SpaceX que coordina decenas de agentes (feedback loop, agent evals y guardrails; resumen en `https://www.youtube.com/watch?v=PXd2KzUhDUc`).

**Qué se implementó en `6f03db9`.** `scripts/feature_map.py` (mapa de funcionalidades en `harness/feature-map.json`, en el brief, y reproducción de bugs en `docs/impl-<id>.md`), `scripts/evals.py` (examen de una skill: corridas en paralelo, juez aislado, score y hash de la skill) y `scripts/guardrails.py` (reglas del proyecto y defaults por stack, política de comentarios y fronteras; bloquean `verify` y `close`). Guía: [`references/autonomia-agentes-spacex.md`](../references/autonomia-agentes-spacex.md). Tests: `tests/test_mecanismos_autonomia.py`.

**Decisiones del usuario (2026-11-22) y qué se agregó para cumplirlas.**

- **Los AC de verificación manual los comprueba primero el agente** (`scripts/comprobacion.py`, nuevo). Antes iban directo al usuario y `close` cerraba sin constancia de que alguien los mirara. `registrar` guarda qué hizo el agente, qué vio y la huella de la evidencia. Lo que no pudo comprobar (`no-pude`) llega al usuario, y su respuesta se registra con `--usuario --yes --por`; el agente no puede registrar por él. `gate.py close` exige una comprobación `ok` por cada AC que la lista de tests cubre solo con verificación manual. Una comprobación anterior a una enmienda no vale.
- **Un guardrail lo propone el agente y lo registra el SÍ del usuario.** `guardrails.py agregar` y `promover` registraban sin preguntar. Ahora, sin `--yes --por`, muestran la propuesta y salen con error.
- **Los guardrails bloquean también la subida.** `guardrails.py instalar-hook --yes` instala un hook `pre-push` por repo. Mide las líneas que se suben con el mismo motor. Deja pasar las líneas commiteadas antes de que la regla rigiera (una subida puede llevar trabajo viejo). No reemplaza un hook ajeno ni toca `core.hooksPath`. Si no puede medir, bloquea.
- **Un eval lleva un grupo de control.** Corridas que resuelven el caso sin la skill, que el juez corrige sin saberlo (`corridas_control` en la suite, `registrar --control <caso>:<n>`). No entran al score. Si la skill no sube el score 15 puntos sobre el control, la ronda no aprueba: un examen que se aprueba igual sin la skill no dice nada de la skill.
- **La regla rige para los specs nuevos.** `require_feature_map` bloqueaba en `close` también a las features que ya estaban en curso. Ahora `approve-spec` deja `autocomprobacion` en la primera aprobación, y solo esas features se bloquean por el mapa, la reproducción de bugs y los AC manuales. Las demás reciben el mismo mensaje como aviso.

**Verificación.** [`tests/test_autonomia_decisiones.py`](../tests/test_autonomia_decisiones.py): 36 tests. Se actualizó un test de `test_mecanismos_autonomia.py` que promovía un guardrail sin el SÍ.

**Lo que este hito no hace.** No usa la aplicación por el agente ni lanza los agentes de un eval: eso lo hace el host. El arnés guarda la huella de la evidencia; no mira la captura. El hook no corre los `comandos` de `guardrails.json` y no se versiona: cada clon lo instala. Los guardrails por defecto sí miden las features en curso, porque actúan sobre las líneas nuevas.

---

## 42. Hito 40: Las Normas se Consultan y Queda Escrito

**Problema.** El Hito 31 garantizó que cada rol *recibe* las normas de los libros y de OWASP. No garantizaba que se *consultaran*. Auditoría del 2026-12-08, sobre `6fdbc20`, con un brief y un briefing generados en un proyecto de prueba:

- Leer la referencia de una norma era opcional y no dejaba rastro. Ni la evidencia ni el acta decían qué normas aplicaban ni cuáles se auditaron, y `gate.py` no leía nada de normas. "Auditó OWASP y está limpio" era igual a "no lo miró".
- El briefing del revisor traía la ruta de cada referencia y no el comando que la imprime. El brief del implementer sí lo traía.
- Los secretos se escaneaban solo en `close` y como alerta en el briefing: ya estaban commiteados.
- Un diff que tocaba dependencias recibía un aviso "confirma que corriste `stack.py auditar`". Nada registraba que hubiera corrido.
- Las etiquetas OWASP eran de la edición 2021 y no decían el año. En el Top 10:2025, `A03` dejó de ser inyección. La referencia citaba CLASP, un proceso que OWASP ya no mantiene.
- En una enmienda el leader no recibía las líneas `en el spec:` de las normas.
- Una referencia solo se podía leer entera (Code Complete: 118 KB).
- `approve-spec` sellaba un spec con un endpoint y sin AC negativo: solo avisaba.
- `agents/implementer.md` y `agents/revisor.md` repetían las normas con detalles que el registro no tiene.
- Qué norma tocaba un diff lo decidía solo el revisor: podía marcar "no aplica" la seguridad de un endpoint.

**Decisiones del usuario (2026-12-08) y qué se implementó.**

- **El acta responde por cada norma.** `normas.problemas_acta` y `gate.py revision`: el acta lleva `## Normas auditadas`, una fila por norma (si aplica, resultado y cita o motivo). Sin ella no se sella, ni se sella `approved` con una fila bloqueante o mayor. El formato lo imprimen el briefing y `normas.py --acta`.
- **La referencia es el conocimiento; el bloque es el resumen.** El brief y el briefing mandan a leer la referencia de la norma que el cambio toca y dan el comando. `normas.py --ref <id>` lista las secciones, `--seccion <texto>` imprime una y `--completa` la entera. Una sección que no existe sale con exit 2.
- **Qué normas toca la feature lo dicen el spec y el diff.** `normas.materias_detectadas` marca las normas con una señal que no depende de una opinión: costura de endpoint (`seguridad`), costura sobre la app o bug (`autonomia`), código cambiado (`diseno`, `refactor`, `construccion`), manifiesto tocado (`documentacion`), SQL (`datos`), SDK de un modelo de lenguaje (`ia`), posible secreto (`seguridad`). El brief las marca `TU FEATURE LA TOCA`, el briefing las lista en `MATERIAS DETECTADAS` y el acta no puede decir "no aplica" de ninguna.
- **Leer la referencia queda registrado.** Los comandos del brief y del briefing llevan `--feature <id> --raiz <ruta>`. Leer una sección o la referencia entera anota la consulta fuera del árbol (`<raíz>/.git/harness-flow-consultas.jsonl`; en una raíz sin `.git`, en `harness/progress/`). `gate.py revision` no sella una norma marcada `si` cuya referencia no se consultó. Ver el índice no cuenta. Regla `require_consulta_normas` (por defecto `true`).
- **Rige para los specs nuevos.** `approve-spec` deja `normas_en_acta` en la primera aprobación. En una feature anterior, los problemas del acta y la auditoría de dependencias faltante son avisos: a una feature en curso no se le cambia la regla.
- **OWASP Top 10:2025 con el año en cada etiqueta**, en el registro, los gates, los guardrails, las plantillas y las reglas de los stacks. La referencia trae la equivalencia 2021→2025, SAMM en lugar de CLASP, ASVS 5.0.0, API Security Top 10:2023, los riesgos del Top 10 for LLM Applications por nombre (norma `ia`) y los grupos de MASVS en los stacks móviles. Los errores tragados (norma `construccion`) quedan ligados a A10:2025.
- **Secretos antes del cierre.** El guardrail fijo `sin-secretos` corre donde corren los guardrails: `guardrails.py check`, `gate.py verify`, hook pre-push, briefing y `close`. No se desactiva.
- **Auditoría de dependencias registrada.** `stack.py auditar --feature <id>` guarda el estado y la huella de los manifiestos. `close` bloquea un diff que tocó dependencias sin esa auditoría vigente en verde. Aceptar un resultado que no salió limpio es del usuario (`--aceptar "<motivo>" --yes --por`). Regla `require_auditoria_deps` (por defecto `true`).
- **`approve-spec` no sella un endpoint sin AC negativo**, salvo que `## Fuera de alcance` diga por qué no aplica. En un spec ya sellado `check-spec` solo avisa.
- **El leader recibe lo del spec en una enmienda** (spec cambiado después del sello).
- **`agents/*.md` ya no repite las normas**: manda al brief, al briefing, a la referencia y al acta.

**Verificación.** [`tests/test_normas_consulta.py`](../tests/test_normas_consulta.py): 88 tests. Contra el árbol anterior (`6fdbc20`) fallan 77; los 11 que pasan son los controles de lo que debe seguir permitido. Las fixtures que sellan un review agregan la sección con `tests/acta_normas.py` (`sellable`: todas las normas auditadas y su referencia consultada). Se actualizaron los tests que certificaban el comportamiento anterior: etiquetas de 2021, cierre que solo avisaba por dependencias, sello de un endpoint sin AC negativo y la lista de normas copiada en `agents/`.

**De paso.** `postmerge_frontend.py` dice ahora el motivo de un "Angular error tardío/no controlado" (la razón y el primer error que reportó Vitest). En la primera corrida de la suite un test falló con ese mensaje y sin él no se podía saber por qué. Seis corridas en paralelo del mismo test no lo reprodujeron: la causa quedó sin confirmar.

**Lo que este hito no hace.** El registro de una consulta prueba que el comando corrió, no que el agente entendió lo que leyó. No analiza el código contra las normas: eso sigue siendo del revisor. `patrones`, `rendimiento`, `servicios`, `comunicacion` y `revision` no tienen señal determinista: su columna `Aplica` la decide el revisor. El registro de la auditoría vive en el backlog y se commitea antes de cerrar, como los demás sellos. El registro de consultas es local a la máquina: no viaja con el repo.

---

## 43. Hito 41: Los Libros como Skills por Paso

**Problema.** Los hitos 13 y 14 resumieron *Code Complete* y *Design Patterns* en un archivo cada uno (`references/code-complete-mcconnell.md`, 1.085 líneas; `references/design-patterns-gof.md`, 510 líneas), atados a una norma de cuatro líneas para quien escribe y tres para quien revisa. El Hito 40 hizo que su lectura quedara registrada. Seguía faltando lo demás:

- Nada decía qué parte de un libro le toca a cada paso. El leader, el implementer, el revisor y quien cierra recibían el mismo nombre de archivo.
- El acta se conformaba con cualquier sección leída. Leer el capítulo 2 valía para auditar el manejo de errores del capítulo 8.
- Las 37 checklists de *Code Complete*, su parte más operativa, no estaban como checklists.
- *The Pragmatic Programmer* no estaba en el arnés.
- En Claude Code y en Hermes ese conocimiento no existía como skill: solo como un archivo que había que saber abrir.
- La norma `patrones` no tenía ninguna señal: que un diff introdujera una interfaz o una fábrica lo decidía solo el revisor.

**Decisiones del usuario (2026-12-09).** Solo skills redactadas con palabras propias: el arnés no lee el texto de los libros. Una skill por paso. Carga determinista (brief, briefing, registro y acta) y, además, skills nativas, también en Hermes. Para los libros que ya tenían resumen: revisar el libro entero por si al resumen le faltaba algo. El acta exige leídas todas las skills de cada norma que aplica, no solo la del revisor y las activadas. La norma `patrones` se detecta por interfaces y por nombres de patrón. Las cuatro inconsistencias que los redactores encontraron en el arnés se arreglan, y tres hallazgos sin severidad entran al registro como mayores.

**El texto de los libros no entra al repo.** El repo es público y los tres libros tienen copyright. Las skills resumen criterios, citan el capítulo o la sección y reescriben las checklists como preguntas propias para el arnés y sus stacks. No hay frases, tips numerados, muestras de código ni diagramas de los libros. Al trasladar los resúmenes anteriores se reescribieron las frases que habían quedado pegadas al original (dos citas en *Code Complete*, tres definiciones en *Design Patterns*) y se corrigieron dos datos que el resumen daba mal (una cifra de Knuth y cuándo carga un proxy inteligente).

**Qué se implementó.**

- **19 skills en `skills/<libro>-*/SKILL.md`**, 6.244 líneas y 1.160 preguntas de checklist. Cada una trae `## Cuándo se carga`, `## Reglas del paso`, `## Checklist`, un `##` por cada capítulo o sección que cubre y sus conflictos cerrados con el arnés. Las de cada libro cubren sus partes una sola vez.

  | Paso | Code Complete (35 capítulos) | The Pragmatic Programmer (46 secciones) | Design Patterns (6 capítulos) |
  | --- | --- | --- | --- |
  | Producto y leader | `code-complete-prerrequisitos` | `pragmatic-programmer-requisitos-y-enfoque` | `design-patterns-cuando-entra-un-patron` |
  | Implementer | `code-complete-diseno-y-rutinas`, `-datos-y-control`, `-pruebas-y-depuracion`, `-refactor-y-rendimiento`, `-codigo-legible` | `pragmatic-programmer-diseno-flexible`, `-paranoia`, `-codigo-y-pruebas` | `design-patterns-creacionales`, `-estructurales`, `-comportamiento` |
  | Revisor | `code-complete-revision` | `pragmatic-programmer-revision` | `design-patterns-revision` |
  | Cierre | `code-complete-integracion-y-cambio` | `pragmatic-programmer-automatizacion-y-entrega` | no tiene |
  | Líneas | 3.033 | 1.959 | 1.252 |

- **Dos clases de libro** (`general` en `LIBROS`). Un libro general habla de todo cambio de código: tiene skill en cada paso y sus skills se exigen en toda feature que cambia código. Un catálogo (*Design Patterns*) se carga cuando su tema aparece: no tiene skill de cierre, `approve-spec` no avisa por él y sus skills se exigen solo con `patrones | si`.
- **El fondo de los resúmenes se trasladó, no se reescribió.** El texto de los hitos 13 y 14 pasó a la skill de su capítulo con las mismas decisiones y las mismas tablas. Las dos referencias quedaron como mapas (84 y 67 líneas). El catálogo de los 23 patrones y su capa sigue en `patrones-gof-y-refactoring.md`.
- **Revisión de brechas contra el libro.** Después del traslado, cada capítulo de *Code Complete* y de *Design Patterns* se leyó entero contra su skill. Lo que el resumen no traía y cambia lo que alguien hace o mira en un paso se agregó con palabras propias; lo que el arnés ya había dejado fuera, lo que es de otro dueño y lo que envejeció quedó fuera con su motivo. Las skills de *Code Complete* pasaron de 2.073 a 3.033 líneas. Ejemplos de lo agregado: el desborde en un resultado intermedio, el `break` que sale del `switch` y no del bucle, dónde rinde refactorizar, la lectura a solas (en una inspección, el 90 % de los defectos aparece en la preparación individual), el comentario que no cuenta la historia del cambio, las violaciones semánticas del encapsulamiento, push frente a pull en Observer, quién decide la transición en State. Cada choque nuevo entre el libro y el arnés quedó escrito como conflicto cerrado, y gana el arnés. *The Pragmatic Programmer* no tenía resumen previo: sus skills se escribieron leyendo cada sección del libro.
- **Registro único.** `LIBROS` y `SKILLS_LIBRO` en `scripts/normas.py`: libro, norma, partes, pasos y para qué. `normas.py --ref <skill>` lee una skill igual que una referencia (índice, `--seccion`, `--completa`) y registra la lectura con el nombre de la skill. `normas.py --skills --paso <paso>` lista las de un paso.
- **Cada paso recibe las suyas.** `normas.lineas_skills` arma el bloque `SKILLS DE LIBRO PARA ESTE PASO`, agrupado por libro. Lo imprimen `producto.py borrador` (producto), `contexto.py brief` (leader mientras el spec no está sellado o está en enmienda; implementer siempre) y `revision.py --briefing` (revisor). `commands/cierre.md` abre con las del cierre.
- **La feature activa skills** (`normas.skills_activadas`), con señales que no dependen de una opinión:

  | Señal | Skill |
  | --- | --- |
  | Archivo de código nuevo que no es test | `code-complete-diseno-y-rutinas` |
  | Test en el diff | `code-complete-pruebas-y-depuracion` |
  | `--kind bug` | `code-complete-pruebas-y-depuracion` y `pragmatic-programmer-codigo-y-pruebas` |
  | Un AC pide rendimiento o refactor, o la feature es una normalización | `code-complete-refactor-y-rendimiento` |
  | Enmienda en curso | `code-complete-integracion-y-cambio` |
  | Línea agregada que maneja un error o un recurso | `pragmatic-programmer-paranoia` |
  | Tipo declarado con nombre de patrón | la skill de su familia en `design-patterns-*` |

  La misma señal general marca la skill de un solo libro. La marca (`TU FEATURE LA ACTIVA`) dice por cuál empezar; no decide qué se exige. `normas.detectar` mide el diff una sola vez para las normas y para las skills.
- **La norma `patrones` ya tiene señal.** Una línea agregada que declara una interfaz (`interface`, `trait`, `protocol`, `abstract class`, `type X interface`, una clase que hereda de `ABC`) o un tipo con nombre de patrón la detecta: no puede ir como `no` en el acta. Usar una fábrica que ya existía no cuenta. `State` e `Iterator` no están en la lista.
- **El acta las exige todas.** Cada skill pertenece a una norma: 10 a `construccion`, 4 a `diseno`, 5 a `patrones`. Con esa norma en `si`, `gate.py revision` no sella si en la feature falta leer una sola de sus skills (`normas.skills_del_acta`). El briefing las lista todas con `[exigida, norma <id>]`. Leer una sección basta para que cuente. Todo diff que cambia código detecta `construccion` y `diseno`: son 14 lecturas en toda feature con código, y 19 si `patrones` aplica. Usa la regla `require_consulta_normas`.
- **Rige para los specs nuevos.** `approve-spec` deja `skills_libro` en la primera aprobación. Un spec anterior se sella con la referencia de la norma o con cualquiera de sus skills leída.
- **Avisos en el sellado del spec y en el cierre.** `approve-spec` y `close` avisan si falta leer la skill de su paso de un libro general. No bloquean.
- **Skills nativas.** `skills/` es la carpeta que Claude Code escanea por defecto en un plugin: aparecen como `harness-flow:<skill>`. Hermes las encuentra al recorrer la carpeta (no entra a `references/`, `templates/`, `assets/` ni `scripts/`) y las suma a su índice: 19 skills más en `hermes skills list`. Un test anterior (`tests/test_indice_hermes.py`, del commit que movió los stacks a `assets/`) exigía que Hermes indexara solo la skill raíz. El usuario decidió (2026-12-09) que las de libro sí entren. El test exige ahora la raíz más las skills del registro, y ninguna plantilla de stack. `claude plugin validate .` pasa.
- **La severidad sigue saliendo del registro.** Las tres listas del revisor dicen qué mirar. Ninguna skill crea una severidad: los tres hallazgos nuevos entraron por `NORMAS`, con el sí del usuario.

**Verificación.** [`tests/test_skills_libro.py`](../tests/test_skills_libro.py): 58 tests. Cubren el registro (las partes de cada libro una vez, frontmatter, secciones, enlaces, mapa), la lectura por comando, la entrega por paso, las señales, lo que exige el acta, los avisos y la vigencia. Contra el árbol anterior (`dbbe435`) el archivo no carga: `SKILLS_LIBRO` no existe.

**Tensiones que los redactores encontraron en el arnés y que este hito no resuelve.**

- `templates/sdd.md` dice "usa Strategy / State..." en imperativo. La norma `patrones` solo los admite con un eje real.
- `patrones-gof-y-refactoring.md` receta `Hide Delegate` para Message Chains y a la vez lista Middle Man como olor. Su muestra usa `ITaxStrategy`, el nombre que el capítulo 1 de *Design Patterns* dice que no se usa.
- Las "cuatro decisiones caras" son una lista en `commands/producto.md` y otra en `SKILL.md`, `templates/sdd.md` y `vertical-slice.md`.
- Una fuga de recursos, un acoplamiento temporal y un chequeo de linter apagado no caen en ninguna línea `audita`: hoy quedan como observación menor.
- Lo que hace `stack.py normalizar` con una copia que el proyecto editó (la conserva) no coincide con "el código generado no se edita".

**Lo que este hito no hace.** Cargar una skill como skill nativa no deja registro: solo el comando registra. `datos-y-control`, `codigo-legible` y `diseno-flexible` no tienen señal determinista. Un patrón que no lleva su nombre no se detecta. El registro prueba que el comando corrió, no que se entendió. Con tres libros y la exigencia completa, una feature con código pide 14 lecturas registradas (19 con patrones): leer una sección basta, y lo que leyó el implementer cuenta. `kimi.plugin.json` no se tocó: no se comprobó cómo carga Kimi una carpeta `skills/`.

---

## 44. Hito 42: El Estado del Arnés en Firestore

**Problema.** Todo el estado del arnés vivía en `harness/` de la carpeta de desarrollo:
- En Epsilon, cada uno de sus ~40 worktrees tenía su propia copia de `feature_list.json`.
- La coordinación entre desarrolladores dependía de hacer push del backlog a `origin`.
- Si dos procesos escribían a la vez, ganaba el último.
- El backlog llegaba a 2,3 MB y las mediciones archivadas a 77 MB en un solo proyecto.

**Decisiones del usuario (2026-12-10).**
- **Alcance:** todo lo de `harness/` (JSON y markdown) va a Firestore del proyecto de Firebase `calpil`, agrupado por el nombre del proyecto.
- **Marcador:** en la carpeta queda solo `harness/proyecto.toml`, que viaja con git.
- **Sin conexión:** los gates fallan con mensaje claro.
- **Historial:** cada escritura deja historial.

**Qué se implementó.**

- **`scripts/almacen.py`:**
  - el marcador;
  - un puerto de documentos con dos adaptadores: Firestore real con las credenciales de la máquina, y uno falso en archivo para tests y entre procesos;
  - `EstadoProyecto`: backlog por feature, archivos, trozos, historial y migración;
  - `RutaRemota`, que se comporta como `pathlib.Path` para lo que el arnés usa.
- **Modelo:**
  - `harness-flow/{proyecto}` guarda la versión y el backlog sin features;
  - `features/{id}` guarda una ficha por feature con el JSON exacto, más `id`, `nombre`, `estado`, `tipo` y `rev` para la consola;
  - `archivos/{ruta}` guarda cada archivo;
  - `trozos/` guarda lo que pasa de ~900 KB, en gzip, partido y con sha256;
  - `historial/` guarda cada escritura.
- **Un solo punto de cambio en el código:**
  - `comun.paths()` entrega rutas remotas cuando hay marcador.
  - `load_backlog` y `save_backlog` pasan por `EstadoProyecto`.
  - Los 118 usos del backlog en 20 scripts no cambiaron.
  - Se ajustaron los lugares que armaban rutas de `harness/` a mano: normas (consultas), stack, cbm, guardrails, el archivo de mediciones, el cierre (rollback y nota de progreso) y `grafos_config`.
- **Concurrencia:**
  - cada feature tiene su revisión;
  - `save_backlog` escribe en una transacción solo lo que cambió, y exige que cada feature que cambia siga en la revisión leída;
  - si otro proceso la cambió, no se escribe nada y se dice quién y cuándo;
  - la base va con cada objeto de backlog, así que guardar una copia vieja choca.
- **`sync_remoto.py`:** no publica el reclamo de una feature en `origin` para un proyecto en Firestore. Todos ven el mismo backlog, y la transacción resuelve el choque.
- **Worktrees:** uno creado antes de migrar conserva su backlog viejo. `find_root` sigue al marcador de la raíz principal del repo.
- **Fallo claro y rápido:**
  - las credenciales se refrescan al crear el cliente, y una sesión vencida falla en 0,8 segundos con el comando para reconectar (antes, el cliente reintentaba 5 minutos);
  - cada llamada tiene un tope de 30 segundos;
  - `ErrorAlmacen` es una salida del programa: no la traga un `except Exception` y termina sin Traceback;
  - dentro de una transacción se libera antes de salir, para no dejar documentos bloqueados.
- **`init.py --firebase calpil`** crea un proyecto directamente en Firestore.
- **`estado_remoto.py`** ofrece `migrar` (sube, verifica byte a byte con un cliente nuevo, escribe el marcador y mueve lo local a `~/.harness-flow/respaldos/`), `estado`, `historial`, `exportar` y `proyectos`.
- **`entorno.py --instalar-deps`** instala `google-cloud-firestore` en el venv neutro.

**Verificación.**
- `tests/test_almacen.py`: 80 tests.
- `tests/test_cierre_firestore.py`: los 20 tests del cierre histórico de Go con el proyecto migrado, más uno que comprueba que el cierre no escribe nada de `harness/` en la carpeta y archiva la nota de progreso en Firestore. Cada cierre rechazado deja igual también lo que hay en Firestore.

Los dos usan el Firestore falso en archivo. La verificación contra el Firestore real y la migración de los 7 proyectos van abajo.

**Migración de los 7 proyectos (2026-12-10).** Primero se probó contra el Firestore real con un proyecto descartable, que después se borró. Las 7 pruebas de ida y vuelta pasaron en 7 segundos.

| Proyecto | Features | Archivos | Tamaño |
| --- | --- | --- | --- |
| Zeta | 0 | 1 | piloto |
| Alfa | 139 | 4 | 1,1 MB |
| Gamma | 268 | 25 | 1,3 MB |
| Eta | 38 | 37 | 2,9 MB |
| Delta | 26 | 29 | 9,9 MB |
| Beta | 95 | 118 | 59,5 MB |
| Epsilon | 270 | 193 | 79 MB, en 25 segundos |

- **Verificación:** cada uno se verificó byte a byte. Antes de borrar los respaldos, por decisión del usuario, se compararon otra vez contra Firestore.
- **Git:** en los cuatro repos se commiteó solo `harness/`, sin coautor. Se subieron Epsilon y Alfa.
- **Accesos:** una segunda cuenta del equipo recibió `roles/datastore.user` en el proyecto `calpil`: lee y escribe datos, sin administrar la base.

**Otra máquina con archivos locales** (decisión del usuario, 2026-12-10). El arnés los detecta y los fusiona en Firestore sin perder nada:
- en cualquier comando, si el marcador llegó por git y quedaron archivos;
- al abrir sesión, si Firestore tiene un proyecto con el mismo nombre y el mismo remoto git.

Después verifica y borra lo local. Detalle en `references/estado-en-firestore.md`.

**Copias (2026-12-10).**
- `estado_remoto.py copia` hace una copia local exacta y legible, verificada por sha256: 1.396 documentos, 252 MB.
- Con `--en-firestore` la copia va a otra colección de la misma base. Se creó `harness-flow-copia-20261210` y se comparó documento a documento.
- La base `(default)` de `calpil` tiene backups diarios de Google con retención de 14 semanas.

**La fusión es de tres vías.** La primera regla ("la versión que contiene a la otra gana") devolvió en Gamma una dependencia `requiere: [0]` que se había quitado, porque la copia vieja tenía más campos.
- **Reparación:** se restauraron las 26 features desde la copia previa; el historial confirmaba que nada más había escrito.
- **Regla nueva:** la fusión es campo a campo contra la versión de la que partieron las dos, sacada de git (base del merge en curso, o base común con `git_commit`). Sin base, manda Firestore salvo que lo local tenga fecha estrictamente más reciente.
- **Tests:** `TresViasConGitTests` reproduce un merge real donde un lado quitó un campo y el otro agregó un sello.
- **Commit de base por proyecto:** Epsilon, Alfa, Gamma y Eta tienen `git_commit` anotado en Firestore.

**Sin nombres de proyectos privados en el repo.** El repo es público y los proyectos de la empresa son privados (decisión del usuario, 2026-12-10).
- **Nombres:** los proyectos y repos se reemplazaron por nombres genéricos (Alfa, Beta, Gamma, Delta, Epsilon, Eta, Zeta) en código, tests y documentos, igual que el nombre de un cliente que aparecía en el diagnóstico de stacks. Los ejemplos de uso dicen `MiProyecto`.
- **Plantillas:** los tests de plantillas leen el mapa `{stack: ruta}` de `~/.harness-flow/plantillas.json`, fuera del repo.
- **Lo que no cambia:** el ADR como tipo de documento, y el nombre de la empresa, que ya está en el nombre del repo.
- **Historial:** los nombres siguen en los commits anteriores y en 12 mensajes de commit.

**Un proyecto nuevo nace en Firestore.** `init.py --project X` crea el proyecto en Firestore por defecto; `--local` lo deja en disco.
- **Nombre repetido:** con el mismo remoto git, solo escribe el marcador; con otro, se niega.
- **Anotaciones:** el remoto y el commit quedan anotados como base de las fusiones.
- **Archivos sueltos en `harness/`:** suben tal cual.
- **Carpeta temporal:** sin `--firebase` explícito ni Firestore falso, se niega. Así un test que olvide `--local` no crea nada en la base real. Al cambiar el default, la suite en curso tenía cargados tests viejos sin `--local`; se detuvo y se comprobó que en Firestore solo estaban los 7 proyectos reales.
- **Tests:** `InitTests` (8). Tres tests de disco pasan `--local` explícito.

**La configuración del backlog también se fusiona en tres vías.** Al fusionar desde la VM de Alfa, la regla "manda Firestore y se agregan las claves que falten" perdió `documentos` (PRD y SDD re-aprobados en la VM) y las features nuevas de `arquitectura`. La verificación no miraba la configuración, así que la copia local se borró igual; la sesión de la VM restauró las dos claves desde su respaldo.
- **Regla nueva:** tres vías por dentro de los mapas. Un registro con fecha va entero y gana el más reciente; otro valor que cambiaron los dos se resuelve a favor de Firestore. Lo que no quede se guarda entero en `fusiones/`.
- **Verificación:** antes de borrar lo local exige que su configuración esté contenida, fusionada con base o guardada.
- **Tests:** 6 nuevos en `FusionTests`; 5 de ellos fallan con la regla anterior.

La primera vez fue con Alfa: `origin/develop` traía 28 commits de otra máquina que cambiaban `harness/`. Se fusionaron 3 features nuevas, 4 donde ganó el remoto, la bitácora y el feature-map. Se agregaron 22 tests.

**Lo que este hito no hace.**
- Editar una feature a mano en la consola de Firebase se salta las revisiones del arnés.
- El Memory Hub sigue siendo un espejo aparte.
- `docs/` sigue en la carpeta.

---

## 45. Hito 43: El Método de Trabajo con Gates

**Problema.** El arnés obligaba el flujo (spec, evidencia, review, verify, close), pero trataba casi igual un bug, una feature y un refactor, y no decía cómo trabajar dentro de cada paso. Los métodos de trabajo para agentes que circulan (por ejemplo `pstack`, MIT) cubren eso con prompts y skills: nada mide que se cumpla.

**Decisión del usuario (2026-12-19).** Integrar esas ideas escritas con palabras propias, conectadas con los stacks, las skills de libro y las skills de cada stack, y con un gate donde se pueda medir. Lo que no se puede medir queda como guía y se dice cuál es.

**Activación.** `rules.require_playbook: true` por proyecto. `init.py` la deja activa en los proyectos nuevos; en uno anterior no cambia nada hasta que el usuario la agrega. La primera aprobación de un spec deja las marcas `playbook`, `anti_relleno` y `tdd_rojo` en la feature, y los gates nuevos solo miran esas marcas: una feature en curso no cambia de reglas. `rules.tdd_rojo: false` apaga solo el TDD en rojo.

| Idea | Script | Gate que la exige |
| --- | --- | --- |
| Playbook por tipo: `feature`, `bug`, `refactor`, `task`, `normalizacion`, `investigacion` (dos tipos nuevos) | `playbook.py`, `references/playbooks/` | `approve-spec`, `verify` y `revision`, según el tipo |
| Modo guía | `modo.py`, `/harness-flow:modo` | `approve-spec` exige `## Objetivo y cambio minimo` |
| Diseñar antes de cruzar servicios | `## Diseno` en el spec | `approve-spec`, con dos o más servicios o multi-repo |
| Interrogar el diseño | `interrogar.py` | `approve-spec`, si cruza servicios o hay decisiones abiertas |
| Arena | `arena.py` | `approve-spec` no aprueba con una `DA-n` abierta (rige siempre: el spec la declara) |
| TDD en rojo | `playbook.Bases` | `verify`: cada AC con comando falla sobre la base con los tests de la rama |
| Bitácora de decisiones | `decision.py` | `revision`: el review nombra las que se apartan del spec o del SDD |
| Pasada anti-relleno | `relleno.py` | `revision` no sella un `approved` con hallazgos sin resolver |
| Enjambre | `enjambre.py`, `/harness-flow:enjambre` | `revision` no aprueba con la base atrasada en archivos compartidos |
| Skills de stack por tipo y paso | `playbook.skills_stack` | `revision` las exige leídas |
| Principios de trabajo | 4 skills en `skills/principios-*` | `revision` las exige leídas |
| Optimización medida | AC `[rendimiento]` | `revision` exige `## Medicion` con antes y después |
| Entrega, seguimiento de PR, incidente | `playbook.py --actividad` | Ninguno: solo guía |

**Cómo se mide "falla sin el cambio".** `verify` crea un árbol temporal con el commit del que salió la feature y le copia los archivos de test que la rama cambió. El comando del AC tiene que fallar ahí. Un `[invariante]` se corre sobre la base sola y tiene que pasar. Los árboles se crean una vez por `verify` y se quitan al terminar.

**Lo que no se tocó.** El acta de normas, sus 19 skills de libro y sus tests siguen igual. Las skills de principios y de stack se exigen aparte, con el mismo registro de lecturas (`normas.py --ref`), que ahora acepta `stack:<stack>/<skill>`.

**Decisiones de implementación.**
- **La regla falta = apagada.** `load_backlog` rellena las reglas que faltan con `DEFAULT_RULES`; por eso `require_playbook` no está ahí y la escribe `init.py`. Así un proyecto existente y los fixtures de los tests no cambian de reglas solos.
- **El enjambre no adivina archivos.** Antes de que exista el código usa los servicios que la feature declara; con código, compara los archivos de cada rama.
- **El relleno se midió sobre código real.** Las reglas de código comentado y comentario redundante dan 2 falsos positivos en los 53 scripts del arnés; un test fija ese tope.
- **Sin agente nuevo.** El interrogatorio lo corre un subagente genérico con la salida de `interrogar.py briefing`, para no agregar un agente por host.

**Verificación.** `tests/test_playbooks.py`: 44 tests. Con los gates nuevos apagados fallan 17. Dos tests que fijan las carpetas de `skills/` ahora incluyen el registro de principios.

## 46. Hito 44: DDIA por Capítulo

**Problema.** *Designing Data-Intensive Applications* (Martin Kleppmann, O'Reilly, 1.ª edición, 2017) estaba en el arnés solo como `references/patrones-datos-ddia.md`: cuatro patrones (Outbox, Idempotency-Key, OCC, Expand-Contract) atados a la norma `datos`. El libro tiene doce capítulos y el arnés usaba una parte de cuatro. Además la referencia tenía errores que el libro desmiente:

- El upsert de los repositorios de ejemplo subía `version` sin compararla: era la actualización perdida que su propia sección de OCC prohíbe.
- El interceptor de Angular generaba otra `Idempotency-Key` en cada reintento, y la clave se leía y después se insertaba (una carrera).
- Atribuía al libro cosas que no dice ("saturará el pool con *table locks*", un umbral de "millones de eventos por segundo" para Kafka).
- El relay del Outbox no decía que publica al menos una vez ni cuidaba el orden por agregado.
- Traía el namespace de una plantilla privada.

**Decisiones del usuario (2026-12-19).** Una skill por capítulo (no por paso, como Code Complete), más una del revisor que junta la checklist de los doce. Todas pertenecen a la norma `datos`. Cuatro hallazgos nuevos entran como mayores, cada uno con su línea para quien escribe. La norma recibe las líneas sin severidad que los capítulos piden. La referencia se corrige entera. Las plantillas del SDD y del PRD se completan ahora; la del spec queda para después.

**El texto del libro no entra al repo.** Igual que en el Hito 41: palabras propias, sin frases del libro. Las cifras y los casos van con su atribución. Lo que es criterio del arnés o dato de la documentación de un motor (PostgreSQL, Angular, pgx) va marcado así y se verificó en la documentación oficial.

**Qué se implementó.**

- **13 skills en `skills/ddia-*/SKILL.md`**, 4.654 líneas y 547 preguntas de checklist. Cada skill de capítulo se lista en los pasos donde su capítulo decide algo:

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
  | — | `ddia-revision` (sin capítulo propio: la checklist de todo el libro) | revisor |

  Las introducciones de las partes I, II y III van en las skills de los capítulos 1, 5 y 10. El título de cada skill dice "cap. N" y no "capítulo N": así `--seccion "capitulo 7"` trae solo la sección del capítulo y no la skill entera.
- **El libro en el registro.** `LIBROS["ddia"]` (12 partes, no general) y 13 entradas en `SKILLS_LIBRO`. Una skill puede no cubrir partes (`capitulos: ()`); el bloque de skills la muestra como "checklist de todo el libro".
- **La marca de cada libro.** `LIBROS[...]["marca"]` dice desde cuándo se exigen sus skills: `skills_libro` para los tres libros anteriores y `skills_ddia` para este, que `approve-spec` pone en la primera aprobación. `skills_del_acta(activadas, f)` deja fuera las de un libro cuya marca la feature no tiene, y el briefing no las marca `[exigida]`: a una feature aprobada antes, la fila `datos` se le sella con la referencia, como antes. Con `datos | si` y la marca, `gate.py revision` exige leídas las trece.
- **Señales que activan una skill** (`normas.skills_activadas`), sobre líneas agregadas de código o SQL que no es test, rutas y líneas de AC: tabla, JSONB o jerarquía (cap. 2); índice o vista materializada (3); `ALTER TABLE`, lector estricto, contrato (`.proto`, OpenAPI) o archivo de migración (4); conexión a réplica (5); transacción, `FOR UPDATE`, aislamiento, `version` (7); timeout, reintento, lease (8); lock distribuido, `UNIQUE`, XA (9); job programado, ruta de job o DML dentro de una migración (10); broker, listener, acuse o ruta de consumidor (11); idempotencia, caché, modelo de lectura, cambio relativo de saldo o dato personal en una migración (12). Un AC que declara percentiles, leer lo propio, concurrencia, unicidad, un job, eventos o reintentos activa su capítulo. Cada señal se escribió con su falso positivo al lado (`setTimeout`, `replicas: 3`, `retrieve`, `release`, `version = version + 1`). De paso, `_RENDIMIENTO_PATRON` ya reconoce `p50`, `p999` y "percentiles".
- **La norma `datos` crece.** El SDD deja además el modelo, la carga con números y las fallas toleradas, las réplicas (RPO, RTO, failover), el sistema de registro con sus copias derivadas y la retención de datos personales. El spec declara leer lo propio, el evento repetido, el `[invariante]` del lado viejo y el corte de un job. Quien escribe recibe seis líneas nuevas: control de concurrencia (con la operación atómica como primera opción), reintento de transacciones abortadas, índices sin bloquear, sin reloj de pared para ordenar, y las cuatro que acompañan a los mayores nuevos.
- **Siete hallazgos en `datos`.** A la doble escritura (bloqueante), al update concurrente sin control y a la mutación no idempotente se suman, como mayores: migración que rompe la versión desplegada; invariante que cruza filas sin protección; repetir duplica (consumidor o job); transacción distribuida entre servicios. El update concurrente ahora acepta como control una operación atómica con guarda, `FOR UPDATE` o SERIALIZABLE, no solo `version`.
- **La referencia corregida.** `patrones-datos-ddia.md` dice qué es del libro y qué de la industria; suma la carrera de la escritura doble y el diagnóstico real de 2PC; el upsert compara la versión y mira las filas afectadas (Go con `RowsAffected`, .NET con el retorno de `ExecuteAsync`); la clave de idempotencia nace en el cliente una vez por intención (en Angular, por `HttpContextToken`) y entra con `INSERT ... ON CONFLICT` en la misma transacción que el efecto; `in_progress` vence; el relay publica al menos una vez, ordena por partición de agregado y se purga; Expand-Contract dice sus condiciones; la regla de Kafka pide parámetros de carga medidos en vez de un umbral; el particionado de la base tiene su fila.
- **Plantillas.** `templates/sdd.md` pasa de 10 a 15 puntos en `## Datos e integraciones`, cada uno con el capítulo que tiene el fondo, y deja de recomendar el índice hash. El ejemplo `O1` de `templates/prd.md` es un percentil con umbral y con carga.
- **Mapa y documentación.** `references/ddia-kleppmann.md` (qué skill cubre qué capítulo, señales, acta, dueños de cada tema), `normas-de-ingenieria.md`, `claude.md`, `SKILL.md`, `README.md`, los agentes y los comandos `producto`, `spec`, `implementar` y `cierre`.

**Cómo se escribió.** Doce redactores en paralelo, uno por capítulo, con el mismo brief: estructura, estilo ASD-STE100, dueños de cada tema y la obligación de reportar choques con el arnés y señales con su falso positivo. `ddia-revision`, el registro, las señales, la norma, la referencia y las plantillas los integró la sesión principal. Varios redactores encontraron por separado los mismos errores de la referencia (la atribución falsa la marcaron cinco).

**Verificación.** `tests/test_skills_libro.py`: 82 tests. Cubren las doce partes una vez, una skill por capítulo con su número en el nombre, la del revisor que nombra a las doce, la marca de cada libro puesta por `approve-spec`, las señales con sus falsos positivos, el acta que pide las trece con `datos | si` y la que no las pide a un spec anterior, y que cada mayor nuevo tiene su línea para quien escribe.

**Lo que este hito no hace.** `templates/spec.md` no trae todavía los modelos de AC que los capítulos piden (escritura concurrente, consumidor, leer lo propio, copia derivada). La norma `datos` sigue sin señal para "publica eventos": la detecta el SQL del diff, no un broker. Una caché o un índice propio escritos a mano después de la base quedan como observación, no como el bloqueante de la doble escritura. Las decisiones automáticas sobre personas (sesgo, explicación, apelación) son preguntas del PRD, sin norma. Con `datos | si`, una feature pide trece lecturas registradas más; leer la checklist de cada una basta.

---

## 47. Hito 45: Impacto, Relevo y Autonomía

**Problema.** El Hito 43 dejó el método de trabajo con sus gates, pero quedaban huecos que ningún gate medía: lo que un cambio rompe fuera de su diff, el trabajo que se pierde al pasar una feature de una máquina a otra, las lecciones que se repiten sin dejar de repetirse, y las optimizaciones y cambios de interfaz que se daban por buenos con un texto. Y toda aprobación seguía dependiendo de una persona, sin un camino para dejar de depender donde la evidencia lo permitiera.

**Decisiones del usuario (2026-12-19).** Integrar diez piezas más, con gate donde se pueda medir. La verificación formal va solo en dominio crítico (pagos, folios). La meta de la autonomía es llegar a trabajar sin intervención humana: el nivel sube y baja solo con las métricas, en todos los tipos de tarea; en el nivel autónomo un aprobador aislado reemplaza el SÍ; y siempre decide una persona en producción y datos, PRD/SDD y reglas, dominio crítico e integrar a la rama base.

| Pieza | Script | Gate |
| --- | --- | --- |
| Radio de impacto | `impacto.py` | `revision`: el review responde por cada archivo en `## Radio de impacto` |
| Nota de relevo | `relevo.py` | `worktree.py liberar` la exige al día |
| Lecciones repetidas | `aprendizaje.py` | `close` no acepta otra vez una lección repetida y sin guardrail |
| Optimización medida | `optimizar.py` | `revision`, con un AC `[rendimiento]` |
| Paridad visual | `paridad.py` | `verify`, con un AC `[visual]` |
| Dominio crítico | `formal.py` | `approve-spec`: `## Propiedades` y un AC `[formal]` |
| Autonomía | `autonomia.py` | `approve-spec --autonomo`, `add.py --autonomo` y `close --yes` |
| Feature Map al día | `mapa_al_dia.py` | Ninguno: `estado.py` avisa |
| Por qué está así | `porque.py` | Ninguno: solo lee |
| Limpieza de worktrees | `limpieza.py` | Ninguno: nunca quita trabajo sin integrar |

Todo va bajo la marca `playbook` de la feature, salvo la autonomía, que tiene su propia regla (`rules.autonomia`).

**Autonomía: cómo se resolvió un cruce.** El usuario pidió que el nivel se mueva solo y, a la vez, que las reglas del proyecto sean siempre humanas. Quedó así: habilitar la autonomía es una regla que escribe una persona; dentro de eso, el nivel es un valor calculado que nadie sube a mano. Sin la regla, el nivel es asistido aunque el registro diga otra cosa.

**Decisiones de implementación.**
- **La medida de confianza son los cierres.** Una feature cuenta como limpia si se aprobó en el primer review, no tuvo enmiendas, cerró con `verify` en verde y no tiene incidentes. `gate.py revision` anota cada ronda (`revisiones`) para poder medirlo.
- **El aprobador se calibra antes de mandar.** En nivel supervisado su veredicto va antes que el de la persona y se anota si coinciden. Solo con 9 coincidencias en 10 el proyecto pasa a autónomo.
- **El veredicto vale para un spec.** `docs/aprobacion-<id>.md` lleva una huella de los AC y del objetivo. El sello de `approve-spec` no la cambia; editar un AC sí.
- **Integrar es humano.** Con la autonomía habilitada, `close` exige `--yes`. Es también donde la persona ve lo que se aprobó sin ella.
- **El dominio crítico es explícito.** Se detecta por palabras en el nombre o los servicios (`rules.dominio_critico`), y el usuario puede marcar o desmarcar una feature. No se acepta como comprobación un test con ejemplos a mano.
- **Paridad visual sin librerías.** `paridad.py` lee PNG de 8 bits con `zlib`, para no sumar una dependencia al entorno del arnés.
- **El radio de impacto no bloquea sin grafo.** Si el proyecto no tiene grafo, `revision` lo avisa y sella.

**Verificación.** `tests/test_metodo_extra.py`: 33 tests de las piezas por separado; ocho mutaciones, una por pieza, hacen fallar un test cada una. `tests/test_playbooks.py`: 56 tests, 12 nuevos para la conexión con los gates; otras ocho mutaciones sobre las condiciones nuevas de `gate.py`, `worktree.py` y `playbook.py` fallan todas.

### Ajustes al probarlo sobre un proyecto serverless real

Al revisar si el método servía para un proyecto de funciones Go con un core compartido (8 repos bajo una raíz que no es un repo), aparecieron tres huecos. Se corrigieron el mismo día.

| Hueco | Causa | Arreglo |
| --- | --- | --- |
| El core compartido se detectaba como `golang-hexagonal` con 40 % | La detección de `golang-serverless-core` exigía que el repo ya tuviera `contracts/` y `platform/`: mezclaba qué stack es con si cumple su layout | `detection.module_any`: la identidad sale del módulo que declara `go.mod` (`pkg-*-core`), no del nombre de la carpeta, que en un worktree es otro. `files_all` deja de ser requisito cuando el módulo ya dice qué es. El layout lo mide `arquitectura.py`: en el repo real, 32 archivos en 12 unidades salieron como heredados, y el verificador correcto encontró un driver SQL que el de hexagonal no miraba |
| Una feature multi-repo no medía TDD en rojo, reproducción, invariantes ni base al día | `playbook.Bases` y `enjambre` solo sabían de un worktree | Una copia de la raíz con cada repo en su `base_sha` y el resto enlazado; las rutas a los worktrees que el comando nombre se reescriben. `base_atrasada`, `choques`, la nota de relevo y `optimizar.py --repo` trabajan fila por fila del registro |
| El dominio crítico solo miraba el nombre de la feature | "Reintento de envío" no nombra un folio aunque el código lo toque | También cuentan el objetivo y los AC del spec, y `rules.rutas_criticas` (globs) contra el diff en `revision`. `init.py` acepta `--dominio-critico` y `--rutas-criticas` |

**Verificación.** `tests/test_stack_core_compartido.py` (5), cuatro tests de multi-repo y uno de dominio crítico en `test_metodo_extra.py`, y dos en `test_playbooks.py`. Nueve mutaciones, una por condición nueva, hacen fallar al menos un test cada una. Los 156 tests de stacks y arquitectura existentes siguen en verde.

## 48. Estado de Verificación y Métricas de Calidad

* **Medición del Hito 42** (2026-12-10), en una sola corrida con el toolchain de frontend:
  * Con la configuración en tres vías y `init` en Firestore por defecto: 1.828 tests, 1.828 pasaron, en 35 minutos.
  * Medición del primer commit: 1.814 tests, 1.814 pasaron, en 31 minutos, con la fusión de tres vías.
  * Corrida anterior: 1.807 tests, 1.807 pasaron, en 34 minutos.
  * La corrida anterior dio 3 errores en `test_archivo_mediciones`: el archivo de mediciones exigía `root` en un `paths` armado a mano. Ahora deriva la raíz del backlog.
  * Después de esa corrida se agregaron la copia dentro de Firestore y el arreglo de `os.replace` con `RutaRemota`, que avisó la sesión de Beta. Se verificaron con `test_almacen` (62) y con los tests de feature map, guardrails y evals (110).
* **Batería de Pruebas Automatizadas**: 79 archivos de test en `tests/`. Medición del Hito 41 (2026-12-09), en una sola corrida con el toolchain de frontend:
  * Sobre `3ee8ae8` (las 19 skills de libro): 1.714 tests, 1.714 pasaron. Duración: 40 minutos. Antes de ese commit, una corrida dio 2 fallos que el propio hito causaba: una fixture de aprobación "sin avisos" que no registraba la lectura de las skills del leader, y el test del índice de Hermes, que exigía solo la skill raíz. Se ajustaron las dos.
  * Con la edición declarada de las copias de stack: 1.727 tests, 1.724 pasaron. Los 3 fallos eran un solo test con tres subtests (`test_stacks_dotnet`, plantillas .NET de la máquina): filtraba los hallazgos de instalación y no conocía el nuevo. Se agregó al filtro y el archivo pasa entero (72 tests). Ese test mostró que 14 de las 15 plantillas CALPIL locales tenían copias que harness-flow nunca instaló; por decisión del usuario se les aplicó `stack.py normalizar --reemplazar`.
* **Medición del Hito 40** (2026-12-09, sobre su árbol, antes de su commit), en una sola corrida con el toolchain de frontend (`~/.harness-flow/frontend-toolchain`: Angular 22.2.1, Vitest 4.1.11, Node 22):
  * 1.647 tests, 1.647 pasaron. Ningún test falla ni queda sin medir. Duración: 37 minutos.
  * Corridas previas del mismo hito, antes de esta: en la primera (1.618 tests) fallaron 2. Una fixture agregaba un `go.mod` y el cierre exigía antes la auditoría de dependencias; se ajustó la fixture. El otro fue `test_skip_todo_only_y_xit_no_son_baja`, con "Angular error tardío/no controlado": no volvió a fallar en las dos corridas siguientes ni en seis corridas en paralelo, y su causa quedó sin confirmar. En la segunda (1.646 tests) fallaron 2 por un hueco del propio hito: una raíz que se vuelve repo git después de registrar consultas dejaba de verlas. Se corrigió en `normas.consultadas`, con su test.
  * Medición anterior (2026-11-22, sobre el árbol del Hito 39, antes de su commit): 1.473 tests, 1.473 pasaron, 30 minutos.
  * Son los 1.437 que traía el árbol anterior (`6f03db9`) más los 36 de `test_autonomia_decisiones.py`.
  * Medición anterior (2026-11-17, sobre el árbol del Hito 38, antes de su commit): 1.341 tests, 1.341 pasaron, 20 minutos. Son los 1.286 de `deec6f8` más los 55 de `test_stacks_dotnet.py`.
  * Medición anterior (2026-11-13, sobre el árbol del Hito 36, antes de su commit): 1.260 tests, 1.260 pasaron, 29 minutos. Son los 1.232 de antes más los 28 de `test_pair_automatico.py`.
  * Medición anterior (2026-11-13, sobre el árbol del Hito 35, `86379f6`): 1.232 tests, 1.232 pasaron, 24 minutos. Son los 1.198 de antes más los 34 de `test_hallazgos.py`.
  * Medición anterior (2026-11-13, sobre `2475ba3`): 1.198 tests, 1.198 pasaron. Cubre los hitos 33 y 34 y los tres commits posteriores: paridad de Gemini/AGY (`3f7d0ba`), esperas de los tests Go sin `internal/` (`10c29ec`) y el verificador de `angular-product` que mide `shared` y `core` (`cf8bbf7`).
  * Medición anterior (2026-11-12, sobre `e8c269c`), también en una sola corrida con el toolchain: 1.192 tests, 1.192 pasaron.
  * Las mediciones del Hito 33 se hicieron en dos corridas (la suite sin el toolchain y los cuatro archivos de frontend con él). Desde `e8c269c` la suite se mide entera de una vez.
* **Corrección de las mediciones anteriores**: las corridas sobre `50e04e9`, `3ff2f0c` y `77f1eee` reportaron esos 73 fallos como "prerrequisito de entorno". El toolchain estaba instalado desde el 2026-10-01; lo que faltó fue pasar su ruta. En esas corridas el runner de frontend quedó sin medir. La suite se corre siempre así: `T=~/.harness-flow/frontend-toolchain; PATH=$T/node_modules/node/bin:$PATH HARNESS_TEST_FRONTEND_MODULES=$T/node_modules "$PY" -m unittest discover -s tests`.
* **Historial**: la corrida sobre `50e04e9` mostró además 3 tests que ese commit dejó desactualizados (`test_contexto`, `test_multirepo_close` y `test_spec_acs`); se corrigieron en `04a4fc5`.
* **Tests agregados en los hitos 19 a 33**: `test_indice_hermes.py`, `test_stack_adopcion.py`, `test_stack_normalizar.py`, `test_arquitectura.py`, `test_brief_stacks.py`, `test_hub.py`, `test_modelo.py`, `test_pair_y_reglas.py`, `test_feature_cero.py`, `test_normativa_por_rol.py`, `test_normas.py` y `test_copias.py`, más casos nuevos en `test_plugin_claude.py`. Después: 5 casos en `test_frontend_runner.py` (Hito 34) `test_check_angular_shared_core.py` (`cf8bbf7`) y `test_hallazgos.py` (Hito 35). Cada regresión se comprobó contra el código anterior: falla ahí y pasa con la corrección.
* **Aislamiento**: los tests no abren el Memory Hub real (`HARNESS_SIN_CONTEXTO=1`, `HARNESS_SIN_HUB=1`), y la lógica de `hub.py` se prueba con una conexión falsa.
* **Validación de Habilidades de Agentes**: 100% de las habilidades validadas en los 17 stacks (72 reglas, 223 `SKILL.md`) con `validate-agent-skills.mjs`.
* **Hito 43 — Stacks Serverless GCP (`fn-golang`, `golang-serverless-core`, `architecture-serverless`) y NestJS especializados (`nestjs-bff`, `nestjs-layered`) (2026-12-14)**:
  * **Familia Go / Serverless**: `fn-golang` (Cloud Run Functions Gen 2 Go 1.27 Hexagonal Ligero con `function.go` como Composition Root) y `golang-serverless-core` (núcleo compartido transversal no monolítico `pkg-*-core`: `contracts/` puro, `platform/`, `adapters/` con paridad `inmemory`, `firestore.rules` server-authoritative) desplazan a `golang-hexagonal` mediante `detection.supersedes`. `architecture-serverless` gobierna workspaces polyrepo 100% Serverless GCP (`services/pkg-*-core`, `services/*fn-*`, `infra/` Terraform >= 1.9, `frontend/` Firebase Hosting sellado SHA-256).
  * **Familia NestJS**: `nestjs-bff` (BFF hexagonal con proxy genérico anti-SSRF y service registry Redis) y `nestjs-layered` (API en capas por módulo `Controller -> Service -> Repository TypeORM` con `synchronize: false`) desplazan a `nestjs-hexagonal` mediante `detection.supersedes`.
  * **Motor, auditoría y guardrails**: `stack.py auditar` generalizó el chequeo de versión mínima por lenguaje/framework (`golang`, `nestjs`) y sumó soporte `module_globs` para auditar workspaces multi-módulo Go (`services/*/go.mod`); `stack.py refactorizar` y `--scaffold` cubren los 5 stacks nuevos; `guardrails.py` extendió `go-no-sleep-en-tests` a toda la familia Go/Serverless y agregó `serverless-no-sql-drivers`, `firestore-no-client-write-open` y `nestjs-layered-no-synchronize-true`; `seguridad.py` sumó `.terraform.lock.hcl` a los archivos de dependencias.
  * **Verificación**: nuevos tests en `tests/test_stacks_serverless.py` y `tests/test_stacks_nestjs.py`, además de `test_arquitectura.py`, `test_skills_de_stack.py`, `test_normas.py`, `test_seguridad_owasp.py` y `test_auditoria_fixes.py`. Las 5 plantillas locales configuradas en `~/.harness-flow/plantillas.json` se detectan al 100%, pasan sus verificadores con 0 infracciones y tienen 0 archivos heredados.
* **Verificación de Arquitectura en las Plantillas Reales**:
  * Medidas el 2026-11-12 con el `verificar` del Hito 33: 10/10 plantillas sin violaciones del verificador y con 0 archivos fuera de la norma (Golang Hexagonal, Angular Product, .NET Hexagonal, Rust Hexagonal, Next.js Product, Spring Boot Hexagonal, NestJS Hexagonal, Python Data Product, iOS SwiftUI Clean Architecture y Android Jetpack Compose Clean Architecture). Ya no salen todas como `COMPLIANT`: 8 de las 10 traen alguna rule más vieja que la de la skill, y `verificar` lo reporta como hallazgo (`Copias desactualizadas`). Las plantillas `nestjs-bff` y `nestjs-layered` tienen además rules y skills sin instalar.
  * Medidas el 2026-11-17 (Hito 38): las plantillas `dotnet-layered` y `dotnet-mvc` se detectan como su stack con 100%, pasan su verificador sin violaciones ni avisos y tienen 0 archivos fuera de la norma. Sus 4 rules salen como `Copias desactualizadas`: no traen `trigger: always_on`.
