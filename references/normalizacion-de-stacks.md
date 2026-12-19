# Normalización de stacks: qué repos, qué alcance y qué copias

Léelo cuando un repo del proyecto no reciba las rules o las skills de su stack,
cuando una regla no nombre el código del repo, cuando una copia instalada quede
distinta de la plantilla o cuando `stack.py verificar` diga algo que no esperas.

## Stacks soportados

Cada uno vive en `assets/stacks/<stack-id>/` (manifest, `rules/`, `skills/` y validadores). Lo que exige cada uno:

- **Golang Hexagonal (`golang-hexagonal`)**: dominio Go puro en `internal/*/domain/**` (sin frameworks/SQL), puertos de entrada/salida en `application/`, adaptadores Chi HTTP (RFC 7807) y persistencia `pgx`/in-memory, composition root en `cmd/server/main.go`, tests deterministas sin `time.Sleep` (`go test -race`).
- **Cloud Run Functions Go (`fn-golang`)**: Go 1.27 Hexagonal Ligero para Cloud Run Functions Gen 2 (`function.go` como Composition Root con `sync.Once` registrando `functions.HTTP` o `functions.CloudEvent`), `internal/domain/**` puro (+ `pkg-*-core/contracts`), `internal/application/**` sin adapters ni SDKs GCP, adaptadores primarios HTTP Chi / Eventarc Pub/Sub / OIDC, persistencia dual Firestore ACID + `inmemory` (cero drivers SQL/ORM) y tests deterministas (`go test -race`).
- **Núcleo Compartido Go Serverless (`golang-serverless-core`)**: módulo compartido transversal no monolítico (`pkg-*-core`) en Go 1.27 con `contracts/` puro (directo + transitivo), `platform/` Zero-Trust (Identity Platform RBAC fail-closed, OIDC, App Check, RFC 7807, CORS, observabilidad W3C `traceparent`), `adapters/` reutilizables con paridad `inmemory` (cero SQL) y `firestore.rules` server-authoritative (`allow write: if false`). Prohíbe `function.go` y lógica de negocio de verticales.
- **Arquitectura 100% Serverless GCP (`architecture-serverless`)**: workspace polyrepo serverless en GCP (0 VMs, 0 SQL, scale-to-zero) integrando `services/pkg-*-core`, funciones `services/*fn-*` (Hexagonal Ligero Gen 2), `infra/` en Terraform >= 1.9 (`modules/`, `stacks/workload`, `stacks/shared-edge`, `.tftest.hcl`) y `frontend/` Firebase Hosting con publicación sellada SHA-256 (`guardia-deploy.mjs`).
- **Angular Product (`angular-product`)**: feature-oriented layered (`src/app/features/<feat>/(domain|application|ui|data-access)`), dominio TypeScript puro sin dependencias de `@angular`/RxJS, Signals para reactividad, componentes standalone, composition root en `app.routes.ts` y linter de límites (`check-architecture.py` / `check-architecture.mjs`).
- **.NET Hexagonal (`dotnet-hexagonal`)**: C# 13 / .NET 10 (LTS) con Clean Architecture multi-proyecto (`Domain` puro en BCL sin dependencias externas, `Application` con puertos in/out, `Infrastructure` con Dapper/ADO.NET y `Npgsql`, `WebApi` con MVC Controllers, ProblemDetails RFC 7807 y `Program.cs` como Composition Root, y tests deterministas con xUnit y `WebApplicationFactory`).
- **.NET Layered API (`dotnet-layered`)**: C# / .NET 10, API REST con ASP.NET Core controllers en un solo proyecto. Una carpeta por feature y una clase por capa (`Controller → Service → Repository`); `Platform/` es transversal. SQL Server con Dapper y `Microsoft.Data.SqlClient`, sin ORM; SQL siempre parametrizado, operaciones de estado por procedimiento almacenado con `rowversion` y migraciones T-SQL en `db/migrations/`. Problem Details RFC 9457, `Program.cs` como Composition Root y tests deterministas con xUnit y `TimeProvider`.
- **.NET MVC Web Portal (`dotnet-mvc`)**: C# / .NET 10, portal web ASP.NET Core MVC con vistas Razor y Bootstrap 5. El portal presenta y captura: no tiene base de datos ni reglas de negocio, y todo dato entra y sale por una interfaz `I*Api` (cliente HTTP tipado). Controllers delgados, vistas sin `@inject`, `Html.Raw` ni código en línea (CSP `default-src 'self'`), sesión con cookie + OpenID Connect y todo cambio de estado por POST con antiforgery.
- **Rust Hexagonal (`rust-hexagonal`)**: Rust (edición 2021/2024) con Clean Architecture multi-crate o modular (`crates/domain` puro sin dependencias de red/SQLx, `crates/application` con puertos in/out y casos de uso, `crates/infrastructure` con SQLx PostgreSQL y repositorios en memoria, `crates/api` con handlers Axum, ProblemDetails RFC 7807 y `src/main.rs` como Composition Root, y tests deterministas sin `thread::sleep`).
- **Next.js Product (`nextjs-product`)**: Next.js 15+ / React 19 con Server Components por defecto, aislamiento `server-only` y App Router.
- **Spring Boot Hexagonal (`springboot-hexagonal`)**: Java 21 / Spring Boot 3.4 con dominio puro sin dependencias de Spring/JPA y ArchUnit.
- **NestJS Hexagonal (`nestjs-hexagonal`)**: TypeScript / NestJS modular con Prisma ORM y puertos desacoplados.
- **NestJS BFF (`nestjs-bff`)**: TypeScript / NestJS 12 Backend-for-Frontend hexagonal por capability con proxy genérico anti-SSRF (`/api/v1/bff/{serviceKey}/**`), service registry dinámico en Redis, Swagger/OpenAPI y persistencia opcional. Prohíbe saltos `adapter/in -> adapter/out` y cruce de adapters internos entre capabilities.
- **NestJS Layered (`nestjs-layered`)**: TypeScript / NestJS 11 en capas por módulo de negocio (`src/<feature>/*`: `Controller → Service → Repository TypeORM`) sobre PostgreSQL, `synchronize: false` obligatorio, migraciones en `src/platform/database/migrations/` y `DB_SSL=true` en producción.
- **Python Data Product (`python-dataproduct`)**: Python 3.14 con FastAPI, Polars/Pydantic y adaptadores de origen/destino.
- **iOS SwiftUI Clean (`ios-swiftui-clean`)**: Swift con Clean Architecture por módulos SPM (`*Domain` puro, `*Data`, `*UI`, `*App` como Composition Root).
- **Android Compose Clean (`android-compose-clean`)**: Kotlin y Jetpack Compose con `features/*/(domain|data|presentation)` y `core`.
- **Stacks Futuros**: cualquier nuevo stack se agrega simplemente creando una carpeta `assets/stacks/<nuevo-stack>/manifest.json` con su bloque `"detection"` (indicadores de archivos, extensiones, dependencias y anti-indicadores); el motor lo detectará y normalizará de forma automática sin tocar código Python. `detection.requires_any` declara la señal propia del stack: sin ninguno de esos archivos el repo no es de ese stack (un proyecto Gradle sin `AndroidManifest.xml` no es Android). Para que su código heredado se mida (trinquete), el manifest declara además el bloque `"layout"`.
- **Varios stacks del mismo lenguaje**: el puntaje no alcanza para decidir, porque el stack general suma en cualquier repo de su lenguaje. El stack específico declara tres cosas: `requires_any` (su señal propia), `anti_indicators` (lo que lo descarta) y `supersedes` (el id del stack general al que desplaza cuando ambos califican).
  - **Familia .NET**: con vistas Razor (`Views/_ViewImports.cshtml`) el repo es `dotnet-mvc`; con un proyecto `*Api` que tiene `Program.cs` o repositorios en carpetas de feature es `dotnet-layered`; con proyectos `*Domain`/`*Application`/`*Infrastructure` (o sin señal propia / mixto) queda en `dotnet-hexagonal`.
  - **Familia Go**: con `function.go` en raíz (sin `cmd/server/main.go`) el repo es `fn-golang`; con `contracts/` + `platform/` y `adapters/` o `firestore.rules` (sin `function.go` ni `cmd/server/main.go`) es `golang-serverless-core`; el resto de repos Go queda en `golang-hexagonal`. Un workspace serverless con `services/pkg-*-core`, `services/*fn-*/function.go` o `infra/modules/cloud-run-function` se clasifica como `architecture-serverless`.
  - **Familia NestJS**: con `src/bff-proxy` o `service-registry` (sin Prisma ni `data-source.ts`) el repo es `nestjs-bff`; con archivos planos `src/*/*.controller.ts` / `*.service.ts` / `*.entity.ts` y sin carpetas hexagonales (`domain`/`application`/`adapter`) es `nestjs-layered`; el resto de servicios NestJS queda en `nestjs-hexagonal`.
  - Los stacks unidos por `supersedes` son una familia: dentro de un repo, una subcarpeta que mirada sola califica para otro stack de la familia no es otro destino; la gobierna la norma del repo. Un empate de puntaje lo decide el id, en orden alfabético.

## Qué hace y qué no

`stack.py normalizar` instala en cada repo la norma de su stack: rules, skills,
`AGENTS.md` y validadores. No mueve código. El código que vive fuera de la
arquitectura del stack se mide con `arquitectura.py` y se corrige con features
de normalización (ver [`arquitectura-heredada.md`](arquitectura-heredada.md)).

| Parte | Quién la hace | Cuándo |
| --- | --- | --- |
| Instalar rules, skills, `AGENTS.md` y validadores | `stack.py normalizar` | En cada arranque de sesión (`estado.py`) y a mano |
| Ajustar el alcance de las reglas al código real | `stack.py normalizar` | En cada normalización |
| Excluir la normativa instalada del grafo (`.graphifyignore`) | `stack.py normalizar` | En cada normalización; ver [`contexto.md`](contexto.md) |
| Actualizar una copia que quedó vieja | `stack.py normalizar` | Ver "Copias viejas" |
| Decir cuánto código vive fuera de la norma | `stack.py verificar`, `estado.py`, `arquitectura.py inventario` | Siempre |
| Llevar el código a la norma | Features `--kind normalizacion` | Decisión del usuario |

## Qué repos se normalizan

`stack.detectar_todos_los_destinos` da la lista. La usan la normalización, la
Feature #0, el trinquete y el brief.

- **La raíz del arnés.** Entra siempre que tenga stack, esté o no declarada en
  `harness/grafos.json`.
- **Las raíces de `harness/grafos.json`.**
- **Lo que cuelga de una carpeta sin stack.** Sus repos (`ms-*`, `frontend/` y
  `backend/`). Si ninguno tiene stack, los del nivel siguiente (`apps/web`,
  `apps/api`).
- **Una carpeta con otro stack dentro de un repo.** `api/` en Go dentro de un
  front, o `web/` en Angular dentro de un servicio.

No entran:

- **Una carpeta del mismo stack sin `.git` propio.** `tools/go.mod` dentro de un
  servicio Go es parte del servicio.
- **Un clon propio dentro de un repo.** Un servicio clonado o enlazado dentro de
  la raíz es otro repo. El arnés no escribe en él ni lo mide. Lo lista con
  `[!]` en el arranque de sesión y en `stack.py detectar`. Para normalizarlo:
  decláralo en `harness/grafos.json`, o corre `stack.py normalizar --repo <ruta>`.
- **Los clones de la carpeta de repos de un workspace.** Un stack de workspace
  declara en `detection.carpetas_de_repos` dónde viven sus repos:
  `architecture-serverless` declara `services`. En un polyrepo,
  `services/pkg-*-core` y `services/*fn-*` son clones un nivel más abajo; se
  listan con `[!]` igual que los de arriba, con su stack (`golang-serverless-core`,
  `fn-golang`). En un monorepo esas carpetas no tienen `.git` propio: no se listan
  y las gobierna la norma del workspace.

### Un contrato que declara un stack general

El `AGENTS.md` que generó el arnés manda sobre la heurística. Un repo normalizado
antes de que existiera un stack específico (`nestjs-layered`, `nestjs-bff`,
`fn-golang`, `golang-serverless-core`) quedó con el general en su contrato.
Cuando el código calza con un stack que declara `supersedes` del declarado,
`stack.py verificar`, `stack.py detectar` y el arranque de sesión lo avisan con
el comando para adoptarlo (`stack.py normalizar --repo <r> --stack <específico>`
y commit) y con las skills del general que quedarían instaladas sin estar en el
específico. Es un aviso, no un hallazgo: cambiar de stack lo decide el usuario.

Detección: un stack puede declarar `detection.requires_any` en su manifest. Si
ninguno de esos archivos existe, el repo no es de ese stack. Android lo usa: un
proyecto Gradle sin `AndroidManifest.xml` no es Android.

## El alcance de una regla sale del código del repo

Las plantillas traen `globs` con el layout canónico (`src/app/features/**`,
`internal/**`). Un repo cuyo código vive en otra ruta quedaba con una regla que
no lo nombraba. Caso medido: la regla apuntaba a `src/app/features/**` y el
código vivía en `projects/*/src/app/`.

`normalizar` mira primero dónde vive el código:

1. Toma los archivos versionados del repo con la extensión de código del stack
   (sale de `layout.codigo` del manifest: `go`, `ts`, `py`...).
2. Deja fuera lo de terceros (`node_modules`, `vendor`, `dist`...), las carpetas
   ocultas y los validadores que instala el arnés.
3. Compara con los `globs` de la plantilla. Si todo el código cabe, la regla se
   instala igual a la plantilla, byte a byte.
4. Si algún archivo queda fuera, agrega `**/*.<ext>` a los `globs` de ese repo.
   Los de la plantilla se conservan.

Se repite en cada normalización. Si mañana el código se muda a otra carpeta,
`verificar` reporta la regla como copia vieja y `normalizar` la corrige.

Aplica a las reglas que deben nombrar todo el código: `architecture.md` y
`security.md`. Un stack puede declarar otra lista en
`normative.rules_cubren_codigo`.

En Claude Code el campo que limita una regla a unas rutas es `paths`, no
`globs`: las reglas instaladas se cargan siempre. `globs` es el alcance que
leen los hosts que lo usan y el que declara la regla a quien la lee.

## Copias viejas y copias del proyecto

Una copia distinta de la plantilla puede ser dos cosas:

| Estado | Qué es | Qué hace `normalizar` |
| --- | --- | --- |
| Vieja | Una versión anterior que nadie editó | La actualiza |
| Modificada | El proyecto la editó | La conserva. `verificar` la cuenta como hallazgo hasta que el usuario la declare |

Lo distingue con dos pruebas, en este orden:

1. **El registro de lo instalado.** `<git-dir>/harness-flow-copias.json` guarda
   la huella de cada copia que el arnés dejó. Vive dentro de `.git`: no se
   versiona y no ensucia el árbol. Una copia con la huella del registro no la
   editó nadie.
2. **El historial git de la plantilla.** Una copia igual a una versión anterior
   de la plantilla no la editó nadie. Sirve para lo instalado antes de que
   existiera el registro.

Sin ninguna de las dos pruebas la copia no se toca. Pasa cuando la skill no es
un clon git y no hay registro.

- `stack.py normalizar --repo <r> --reemplazar` cambia por la plantilla también
  las copias modificadas. Es decisión del usuario.
- `stack.py verificar` reporta las viejas como hallazgo (`Copias
  desactualizadas`). Las modificadas sin declarar también son hallazgo; las
  declaradas, advertencia (ver abajo).
- Un `AGENTS.md` que el arnés no generó no se reemplaza nunca.

### Una copia editada se declara

Lo que el arnés instala es código generado: no se edita a mano sin decirlo. La
copia que el proyecto editó se sigue conservando y entregando (su edición
manda), pero no en silencio. Decisión del usuario, 2026-12-09.

- Sin declarar, `stack.py verificar` la cuenta como hallazgo (`Copias editadas
  por el proyecto sin declarar`) y sale con exit 1. El arranque de sesión lo dice
  en una línea `[!]` por repo. El brief la entrega con el origen marcado
  `SIN DECLARAR`. No crea la feature #0: no es deuda de arquitectura.
- La declara el USUARIO, con su sí:

  ```bash
  "$PY" "$H/stack.py" declarar-edicion --repo <r> --copia <ruta> --motivo "<por qué>" --yes --por <nombre>
  "$PY" "$H/stack.py" declarar-edicion --repo <r> --todas --motivo "<por qué>" --yes --por <nombre>
  ```

  Sin `--yes --por` no escribe nada y lista lo que declararía. La ruta es la
  que imprime `verificar`. Solo se declara una copia editada: una al día, vieja
  o que falta da error.
- La declaración queda en `.harness-flow-ediciones.json`, en la raíz del repo,
  **versionada**: el equipo la ve en el diff junto a la copia. Guarda la huella
  de la copia, el motivo, quién y cuándo.
- Vale para la copia tal como está. Si se vuelve a editar, deja de valer y la
  copia vuelve a ser hallazgo (`se volvio a editar despues de declararla`).
- `normalizar --reemplazar` adopta la plantilla y borra la declaración. Una
  copia que volvió a la plantilla a mano también pierde la suya. Sin
  declaraciones, el archivo se borra. En los dos casos `normalizar` lo dice:
  hay que commitear el cambio.

### En el arranque de sesión no se reescribe lo que el repo versiona

`gate.py close` no integra sobre un checkout con cambios sin commit. Por eso
`estado.py` actualiza solo las copias viejas que el repo no versiona. Las que sí
versiona quedan pendientes, y el arranque lo dice en una línea `[!]` con los
repos afectados. Para actualizarlas:

```bash
"$PY" "$H/stack.py" normalizar --repo <ruta>     # y commitea el cambio
```

Mientras tanto nadie lee la copia vieja por el arnés: el brief y `stack.py
skill` entregan la plantilla vigente cuando la copia del repo quedó vieja. La
copia que el proyecto editó sí se entrega: su edición manda.

### Una carpeta nueva de la plantilla aparece sin seguimiento

Cuando la skill suma una carpeta de normativa (`.gemini/skills/` junto a
`.claude/skills/` y `.agents/skills/`), el arranque la instala en TODOS los
repos, y en los que versionan las otras queda como `??`. No es trabajo de otra
sesión ni basura: es la normativa nueva sin commitear.

1. Confirma el origen: fecha de la carpeta (la del arranque) y
   `git log -S'<carpeta>' -- scripts/` en el clone de la skill.
2. Mira cómo trata cada repo a las carpetas hermanas: `git ls-files | grep
   '^\.(claude|agents|gemini)/'` y el `.gitignore` (un front puede ignorar `.gemini/*`
   salvo `!.gemini/rules/`).
3. Pregunta en el formulario, con la recomendada primero: versionar como las
   demás (recomendado), ignorarla en `.gitignore`, o borrarla (vuelve en el
   arranque siguiente: no es arreglo). Pregunta también si se normaliza completo
   (actualiza las copias viejas) y cuándo (después de los cierres en curso).
4. Versionar = `stack.py normalizar --repo <r>` y un commit por repo en la rama
   base; en un repo que habilita carpeta por carpeta, suma la línea `!` que
   falta. Fuera de la rama de una feature y después de los merges en curso, para
   no mezclar normativa con el delta de una feature ni mover la base medida.
5. Mide lo que el commit cambia. Normalizar completo no solo suma la carpeta:
   actualiza las reglas viejas y el validador versionado
   (`scripts/check-architecture.py`). Antes de tocar N repos:
   - `stack.py normalizar --repo <r> --dry-run` en todos y lee las acciones; si
     el dry-run cambia algo más que carpetas nuevas, dilo en el formulario
     antes de elegir el momento.
   - Un repo piloto primero; después el resto uno por uno con un script que
     aborta ante: repo fuera de la rama base o con cambios versionados;
     `git status --porcelain` que, tras normalizar, nombre una ruta que no sea
     normativa (`.claude/`, `.agents/`, `.gemini/`, validadores, `AGENTS.md`);
     o un `postmerge_medido.py check` de la suite unitaria que no quede igual
     que su `base` tomada antes (`--cmd 'go test -count=1 -json ./...'`).
   - Corre la copia del validador antes y después. Una plantilla nueva trae
     reglas nuevas: el mismo código puede pasar de exit 0 a exit 1. No es una
     regresión del código (esas violaciones son las que ya registra la base del
     trinquete), pero rompe a quien ejecute esa copia: busca su nombre en
     Makefile, CI, hooks y tests antes de commitear, y cuéntaselo al usuario.
   - En el repo que no versiona el validador (usa el de la skill) solo cambian
     reglas: comprueba que el verificador de la skill siga dando lo mismo.

## Cada host recibe su copia

Las rules y las skills se instalan tres veces: `.claude/`, `.agents/` y
`.gemini/`. Una skill presente en una carpeta y ausente en otra deja a ese host
sin su copia nativa.

- `stack.py verificar` lo reporta como hallazgo (`Copias que faltan en algun
  host`) y sale con exit 1. `Skills operativas: OK` solo dice que la skill existe
  en al menos un host.
- El arranque de sesión (`estado.py`) repone lo que falta, igual que instala una
  skill nueva. No toca la copia que el proyecto editó; si no está declarada, lo
  avisa.
- Una skill de `rules.stack_skills_excluidas` no cuenta como faltante.

## Un solo contrato para las skills de stack

Cada stack instala `scripts/validate-agent-skills.mjs` y lo declara en
`runners.skills_validator` como `node scripts/validate-agent-skills.mjs`: la
ruta donde queda en el repo. El archivo es el mismo en los 17 stacks. Exige a
cada `SKILL.md`:

- frontmatter con `name` igual a la carpeta y `description` de 35 a 1024 caracteres;
- las siete secciones, con `## Procedimiento ejecutable` seguida de `## Patrón de
  implementación`: Objetivo y activación, Inspección obligatoria, Procedimiento
  ejecutable, Patrón de implementación, Decisiones y anti-patrones, Verificación
  / Definition of Done y Contrato de entrega del agente;
- al menos cinco pasos numerados en el procedimiento y 45 líneas en total;
- enlaces relativos que existan.

La suite lo corre contra las plantillas de los 17 stacks
([`tests/test_skills_de_stack.py`](../tests/test_skills_de_stack.py)); necesita
`node` en el PATH y falla si no está. Una skill nueva o un stack nuevo que no
cumpla el contrato deja la suite en rojo. Para validar las copias de un repo:

```bash
node scripts/validate-agent-skills.mjs            # .agents/skills, .claude/skills o .gemini/skills
node scripts/validate-agent-skills.mjs .claude/skills
```

## Grok, en el rol y no en el commit

`stack.py normalizar` no escribe `.grok/`. Grok carga `.grok/rules/` y
`.grok/skills/` de la sesión, y no entra a un repo hermano. Por eso el brief,
el briefing del revisor y el borrador del SDD copian ahí las rules y skills de
los stacks de ese rol (front y backend), con nombre `<stack>--<nombre>`. Van a
`info/exclude`. El PRD no las copia. Contrato completo:
[`grok-sesion-stacks.md`](grok-sesion-stacks.md).

## Worktrees

`normalizar` instala en el checkout principal. Un repo que no versiona esas
carpetas (un `.gitignore` con `.*`) daba worktrees sin rules ni skills.

`worktree.py start`, `worktree.py register` y el arranque de sesión enlazan al
worktree `.claude/rules`, `.claude/skills`, `.agents/rules`, `.agents/skills`,
`.gemini/rules` y `.gemini/skills` desde el checkout principal. Solo enlazan una
carpeta que el repo no versiona y que falta en el worktree. Una carpeta
versionada la trae la rama.

## `stack.py verificar` no da un OK sin medir

| Línea | Cuándo |
| --- | --- |
| `✅ COMPLIANT` | Instalación completa, sin violaciones, sin código fuera de la norma y sin avisos del verificador |
| `⚠️ INSTALACION CONFORME; ARQUITECTURA CON PENDIENTES` | Hay código fuera de la norma, o el verificador avisó que no midió algo |
| `❌ NON-COMPLIANT` | Falta instalar algo (también en un solo host), hay copias viejas o el verificador encontró violaciones |

- `N archivos en M carpetas viven fuera de la norma`: código dentro del alcance
  del layout y fuera de su estructura. Es el mismo número de `arquitectura.py
  inventario`.
- `N archivos de código quedan fuera del alcance del layout`: tienen extensión
  de código y el layout no los mira (una librería en `projects/ui/src/lib`).
  No cuentan como dentro ni como fuera de la norma. `inventario --detalle` los
  lista por carpeta.
- Los avisos del verificador (`NO se midieron`) se muestran. Antes se perdían al
  traducir su exit 0 a un "OK".

El exit de `verificar` no cambió: 0 si la instalación y el verificador están
bien, 1 si no.

Sin trinquete adoptado, el arranque de sesión dice cuánto código vive fuera de
la norma: `arquitectura: [!] N archivos en M carpetas viven fuera de la norma
del stack y nada los frena`. Adoptarlo es decisión del usuario.

## Qué está garantizado y qué no

- **Garantizado**: cada repo de la lista recibe la norma de su stack; las reglas
  que cubren el código nombran todo el código del repo; una copia vieja se
  actualiza o se reporta; ningún "OK" tapa código fuera de la norma.
- **No garantizado**: que el código cumpla la arquitectura. Eso lo mide el
  trinquete y lo corrigen las features de normalización.
- **Límite conocido**: un repo JVM sin otra señal se detecta como
  `springboot-hexagonal`, y un repo Python como `python-dataproduct`, aunque use
  otro framework.

## Tests

[`tests/test_copias.py`](../tests/test_copias.py): alcance de las reglas, copias
viejas y modificadas, repos del proyecto, `verificar` y worktrees.

[`tests/test_skills_de_stack.py`](../tests/test_skills_de_stack.py): el validador
único, el contrato de cada skill y la paridad entre hosts.
