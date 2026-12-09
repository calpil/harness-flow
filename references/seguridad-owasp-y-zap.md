# Seguridad de Aplicaciones: OWASP Top 10:2025, ASVS, SAMM y ZAP en Harness Flow

Léelo cuando un cambio expone un endpoint, consulta datos, llama a una URL externa, toca
credenciales, agrega una dependencia o llama a un modelo de lenguaje. La norma `[seguridad]`
del brief es el resumen; aquí están el porqué, la contramedida y el caso límite.

Qué estándar de OWASP se usa para qué:

| Estándar | Edición | Para qué se usa aquí |
| :--- | :--- | :--- |
| **OWASP Top 10** | 2025 | Catálogo de riesgos. Toda etiqueta lleva el año: `A05:2025`. |
| **OWASP ASVS** | 5.0.0 | Requisitos comprobables para redactar un AC negativo o un `D-n` de seguridad. |
| **OWASP SAMM** | v2 | Proceso: en qué fase y qué rol hace cada práctica. |
| **OWASP API Security Top 10** | 2023 | Riesgos propios de una API (autorización por objeto y por función). |
| **OWASP Top 10 for LLM Applications** | por nombre de riesgo | Features con IA (norma `[ia]`). La numeración cambia entre ediciones: se cita el nombre. |
| **OWASP MASVS** | grupos de control | Stacks móviles (`android-compose-clean`, `ios-swiftui-clean`). |
| **OWASP ZAP** | `zaproxy/zap-stable` | Verificación dinámica (DAST) de APIs y aplicaciones web. |

**La numeración cambió respecto de 2021.** Una etiqueta sin año es ambigua: `A03` era
inyección en 2021 y es cadena de suministro en 2025. Equivalencias:

| 2021 | 2025 |
| :--- | :--- |
| A01 Broken Access Control | **A01:2025** Broken Access Control |
| A10 SSRF | **A01:2025** (se absorbió en control de acceso) |
| A05 Security Misconfiguration | **A02:2025** Security Misconfiguration |
| A06 Vulnerable and Outdated Components | **A03:2025** Software Supply Chain Failures (ampliada) |
| A02 Cryptographic Failures | **A04:2025** Cryptographic Failures |
| A03 Injection | **A05:2025** Injection |
| A04 Insecure Design | **A06:2025** Insecure Design |
| A07 Identification and Authentication Failures | **A07:2025** Authentication Failures |
| A08 Software and Data Integrity Failures | **A08:2025** Software or Data Integrity Failures |
| A09 Security Logging and Monitoring Failures | **A09:2025** Security Logging and Alerting Failures |
| (nueva) | **A10:2025** Mishandling of Exceptional Conditions |

---

## 1. Filosofía de Seguridad y el Modelo SAMM en Harness Flow

**La seguridad no es un parche que se agrega al final** con un pentest tardío. El principio es
*Shift-Left*: llevar las decisiones defensivas a las fases donde corregir un defecto cuesta
órdenes de magnitud menos (McConnell, Cap. 3).

OWASP SAMM v2 ordena las prácticas en cinco funciones de negocio. Cada una ya tiene dueño en
el arnés. (SAMM reemplaza aquí a CLASP, el proceso que este documento citaba. La wiki de OWASP,
hoy archivada, marca las páginas de CLASP como históricas y sin mantenimiento, y remite a
SAMM; CLASP no tiene página de proyecto en owasp.org.)

| Función SAMM | Prácticas | Cómo se aplica en Harness Flow |
| :--- | :--- | :--- |
| **Gobierno** | Estrategia, política, formación. | Las normas del registro (`scripts/normas.py`), iguales para quien escribe y para quien revisa; las lecciones (`leccion.py`). |
| **Diseño** | Evaluación de amenazas, requisitos de seguridad, arquitectura segura. | **Rol producto**: casos de abuso en el PRD, fronteras de confianza y `D-n` en el SDD. **Leader**: AC `[negativo]` en el spec. |
| **Implementación** | Construcción segura, despliegue seguro, gestión de defectos. | **Implementer**: test de rechazo primero, consultas parametrizadas, cero secretos; `guardrails.py check` y `stack.py auditar --feature`. |
| **Verificación** | Evaluación de arquitectura, pruebas guiadas por requisitos, pruebas de seguridad. | **Revisor aislado**: fila `seguridad` del acta; `gate.py verify`; DAST con `stack.py auditar --dast`. |
| **Operaciones** | Gestión de incidentes, del entorno y operativa. | El hallazgo bloqueante se vuelve lección; el hook pre-push frena la subida de un secreto. |

---

## 2. OWASP Top 10:2025: Matriz de Amenazas y Contramedidas por Capa

```
+-------------------------------------------------------------------------+
|                        ZONA PÚBLICA (Internet / Clientes)               |
+-------------------------------------------------------------------------+
                                    |
            [BARRICADA DE ENTRADA: Validadores / Sanitizadores]
                                    |
                                    v
+-------------------------------------------------------------------------+
| PUERTOS & ADAPTADORES (BFF / Controllers / Consumidores)                |
| - A01: Autorización (RBAC / Tenant Crossing) y Anti-SSRF saliente       |
| - A02: Headers de Seguridad (CSP, HSTS) & Cookies seguras               |
| - A07: Autenticación, sesión y JWT                                      |
+-------------------------------------------------------------------------+
                                    | (Datos limpios y tipados)
                                    v
+-------------------------------------------------------------------------+
| DOMINIO & CASOS DE USO (Hexagonal Core)                                 |
| - A06: Lógica de Negocio Inmune por Diseño                              |
| - A05: Value Objects inmutables autovalidados (Anti-Inyección)          |
| - A10: Errores que fallan en voz alta (nunca simulan éxito)             |
+-------------------------------------------------------------------------+
                                    | (Prepared Statements)
                                    v
+-------------------------------------------------------------------------+
| PERSISTENCIA & SERVICIOS EXTERNOS (Bases de Datos / Brokers)            |
| - A05: Consultas SQL/NoSQL parametrizadas al 100%                       |
| - A04: Cifrado en Reposo y en Tránsito                                  |
| - A03: Auditoría de Dependencias y CVEs (stack.py auditar)              |
| - A09: Logs de Auditoría Estructurados (sin secretos ni PII)            |
+-------------------------------------------------------------------------+
```

### A01:2025 — Broken Access Control (Control de Acceso Deficiente, incluye SSRF)
* **El Riesgo:** Usuarios que acceden a datos o funciones no autorizadas: *IDOR*, cruce de organizaciones/tenants (*Tenant Crossing*), escalamiento horizontal o vertical. Desde 2025 incluye **SSRF**: el servidor hace una petición saliente a una URL que vino de fuera y alcanza servicios internos o metadatos cloud (`http://169.254.169.254`).
* **En el SDD:** Todo endpoint dice su requisito de autenticación y el rol o permiso mínimo (RBAC/ABAC). Las salidas a URLs externas van como `D-n`.
* **En el Código:**
  * Las consultas **siempre** filtran por el tenant o usuario autenticado (`WHERE tenant_id = :current_tenant AND id = :resource_id`), nunca solo por el `id` de la URL.
  * Clientes HTTP salientes: lista permitida de dominios y protocolos, y resolución DNS previa que bloquea rangos privados y locales (`127.0.0.0/8`, `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254`, `::1`).
* **En los Specs:** Toda feature que exponga datos lleva un AC `[negativo]` que prueba el acceso con un token no autorizado y espera `403 Forbidden` o `404 Not Found`.
* **En una API (API Security Top 10:2023):** comprueba la autorización por objeto (API1), por propiedad del objeto (API3) y por función (API5), no solo que haya sesión.

### A02:2025 — Security Misconfiguration (Configuración Insegura)
* **El Riesgo:** Funcionalidades innecesarias habilitadas, cuentas o passwords por defecto, cabeceras HTTP de seguridad ausentes o mensajes de error que exponen stack traces.
* **En el Stack:**
  * Cabeceras obligatorias: `Content-Security-Policy` (CSP), `Strict-Transport-Security` (HSTS), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`. No uses `X-XSS-Protection`: está obsoleta.
  * Cookies de sesión con `Secure`, `HttpOnly` y `SameSite=Lax` o `SameSite=Strict`.
  * Manejador centralizado de errores: hacia fuera sale un `ProblemDetails` sin rutas de disco ni tecnologías internas.

### A03:2025 — Software Supply Chain Failures (Fallas en la Cadena de Suministro)
* **El Riesgo:** Una dependencia, un paquete transitivo, una imagen base o una herramienta de build con una vulnerabilidad conocida o comprometida. Amplía la categoría de 2021 (componentes vulnerables) a toda la cadena.
* **En el Arnés:**
  * `stack.py auditar --repo <repo> --feature <id>` corre el escáner del stack (`npm audit`, `cargo audit`, `govulncheck`, `pip-audit`, `dotnet list package --vulnerable`) y registra el resultado en la feature.
  * `gate.py close` **bloquea** una feature cuyo diff tocó manifiestos o lockfiles sin esa auditoría en verde sobre las dependencias actuales. Si el manifiesto cambia después, la auditoría deja de valer.
  * Cerrar con un resultado que no es limpio (vulnerabilidad heredada, sin escáner en la máquina) lo decide el usuario: `--aceptar "<motivo>" --yes --por <nombre>`.
  * Las APIs vigentes se contrastan con Context7 o la documentación oficial del stack.

### A04:2025 — Cryptographic Failures (Fallas Criptográficas)
* **El Riesgo:** Datos confidenciales (passwords, tarjetas, PII) transmitidos o guardados en texto plano o con algoritmos obsoletos (MD5, SHA1, DES); claves criptográficas escritas en el código.
* **En el Código:**
  * **Argon2id** o **Bcrypt** para credenciales de acceso; **AES-256-GCM** o **ChaCha20-Poly1305** para cifrado en reposo.
  * Ninguna clave criptográfica en el código fuente (CWE-321). Ver *Zero Hardcoded Secrets* en A07.

### A05:2025 — Injection (Inyecciones: SQL, NoSQL, OS, XSS)
* **El Riesgo:** Interpretar datos no confiables como comandos o sentencias en bases de datos, sistemas operativos o navegadores.
* **En el Código:**
  * **SQL/NoSQL:** *Prepared Statements* o bindings del ORM o driver. Prohibida toda concatenación (`"SELECT * FROM users WHERE name = '" + name + "'"`).
  * **Comandos del sistema:** prohibido `shell=True` o ejecutar strings del usuario. Usa listas de argumentos (`subprocess.run(["ls", clean_dir])`).
  * **XSS en frontends:** motores de plantillas con escape automático (Angular, React/Next.js). Prohibido `bypassSecurityTrustHtml`, `dangerouslySetInnerHTML`, `innerHTML` o `Html.Raw` con datos no confiables.

### A06:2025 — Insecure Design (Diseño Inseguro)
* **El Riesgo:** Vulnerabilidades que nacen de no analizar las amenazas antes de programar. No es un error de sintaxis: es una falla conceptual.
* **En el SDD:**
  * Límites de tasa (*Rate Limiting*) en autenticación y operaciones costosas.
  * Barricada defensiva en puertos: validación de esquemas y tipos antes de tocar el dominio.
  * Filosofía de fallos declarada: **corrección estricta** en los módulos que mueven dinero o identidad.

### A07:2025 — Authentication Failures (Fallas de Autenticación)
* **El Riesgo:** Suplantación de identidad, ataques de diccionario, *session fixation*, tokens sin revocación y **credenciales escritas en el código** (CWE-798, CWE-259).
* **En el Código:**
  * **Zero Hardcoded Secrets:** ninguna cadena de conexión, API key, token ni certificado en el código, los tests, los fixtures o los commits. Las credenciales entran en tiempo de ejecución por variables de entorno (`.env` en `.gitignore`).
  * El arnés lo mide: el guardrail `sin-secretos` corre en `guardrails.py check` (antes de commitear), en `gate.py verify`, en el hook pre-push y en `gate.py close`. Un secreto detectado se retira **y se rota**.
  * Bloqueo progresivo ante reintentos fallidos de login.
  * JWT validado con rigor: algoritmo (`alg != "none"`), firma, emisor (`iss`), audiencia (`aud`) y expiración (`exp` $\le 15$ min con refresh tokens rotativos).
  * Destrucción explícita de la sesión en el servidor al hacer logout.

### A08:2025 — Software or Data Integrity Failures (Fallas de Integridad)
* **El Riesgo:** Consumir datos serializados no confiables (deserialización insegura de Java, Python `pickle`) o artefactos de despliegue sin firmar.
* **En el Código:**
  * Prohibido `pickle.loads` o deserializadores binarios crudos sobre datos de la red o del usuario. Usa formatos estructurados: JSON Schema o Protocol Buffers.

### A09:2025 — Security Logging and Alerting Failures (Fallas de Registro y Alerta)
* **El Riesgo:** Ataques que pasan desapercibidos por falta de trazas de auditoría, o datos sensibles que terminan en un log (CWE-532).
* **En el Código:**
  * Registra con `WARN` o `ERROR`: fallos de autenticación, accesos denegados (403), validaciones de esquema fallidas y cambios de permisos.
  * **Privacidad en logs:** PROHIBIDO registrar passwords, tokens completos, números de tarjeta o datos personales identificables (PII).

### A10:2025 — Mishandling of Exceptional Conditions (Mal Manejo de Condiciones Excepcionales)
* **El Riesgo:** Un error que se traga, se ignora o deja al sistema en un estado abierto: `catch` vacíos, códigos de retorno sin revisar, un fallo que se responde como éxito (CWE-390, CWE-391, CWE-754, CWE-755). Es categoría nueva en 2025.
* **En el SDD:** la estrategia de errores (qué falla en voz alta y qué se degrada) y la barricada que valida los datos externos (McConnell).
* **En el Código:**
  * Ningún error tragado: un manejador registra el motivo y relanza o devuelve el fallo. Nunca simula éxito.
  * Ante un fallo en autorización o validación, el sistema **cierra** (deniega), no abre.
  * Es la norma `[construccion]` del registro: el revisor la clasifica como bloqueante.

### Features con IA: OWASP Top 10 for LLM Applications
Aplican a la norma `[ia]` del registro. Se citan por nombre, porque la numeración cambia entre ediciones:
* **Prompt Injection:** el input del usuario entra al prompt entre delimitadores semánticos, nunca concatenado crudo.
* **Improper Output Handling:** la salida de un modelo es entrada no confiable. Se valida contra un esquema antes de ejecutarla, renderizarla o pasarla a SQL, shell o una decisión de permisos.
* **Excessive Agency:** una tool del agente lleva el permiso mínimo que el AC pide.
* **Sensitive Information Disclosure:** ni secretos ni PII en el prompt, el contexto o los logs de la llamada.
* **Unbounded Consumption:** timeout, tope de reintentos y tope de iteraciones en todo bucle agéntico.

### Stacks móviles: OWASP MASVS
Las reglas `rules/security.md` de `android-compose-clean` e `ios-swiftui-clean` se ordenan por los grupos de control de MASVS: `MASVS-STORAGE` (almacenamiento), `MASVS-CRYPTO`, `MASVS-AUTH`, `MASVS-NETWORK` (transporte), `MASVS-PLATFORM` (interacción con la plataforma), `MASVS-CODE`, `MASVS-RESILIENCE` y `MASVS-PRIVACY`.

---

## 3. Guía de Ejecución por Fase (funciones de OWASP SAMM)

```mermaid
flowchart LR
    A["PRD: Misuse Cases"] --> B["SDD: Trust Boundaries & ADRs"]
    B --> C["Spec: Negative ACs"]
    C --> D["Implementer: TDD & Barricada"]
    D --> E["Revisor: Auditoría OWASP Diff"]
    E --> F["Verify / DAST: OWASP ZAP"]
```

### 3.1. Fase PRD (Rol Producto)
1. **Casos de Abuso (*Misuse Cases*):** Además del flujo feliz, el PRD debe responder:
   * *¿Cómo podría un usuario malicioso o no autorizado intentar abusar de esta feature?*
   * *Ejemplo:* En una feature de "Descarga de Facturas", el caso de abuso es: *"Un usuario autenticado cambia el ID de factura en la URL para descargar la factura de otra empresa"*.
2. **Delimitación de Datos y No-Objetivos:**
   * Declarar en `## Objetivos y no-objetivos` qué datos sensibles se tocan y qué queda fuera de alcance para evitar expansiones peligrosas.

### 3.2. Fase SDD (Rol Arquitectura)
1. **Fronteras de Confianza (*Trust Boundaries*):** En el diagrama Mermaid de `## Componentes`, marcar visualmente los límites entre redes públicas, gateways/BFFs y servicios core.
2. **Barricada en Puertos (McConnell):** Los adaptadores de entrada validan y sanitizan antes de tocar el dominio.
3. **Decisiones de Seguridad ($D-n$):** Formalizar las elecciones criptográficas, de autenticación y anti-SSRF como ADRs con su alternativa descartada.

### 3.3. Fase de Planificación y Specs (`F-n`)
1. **Negative Acceptance Criteria (ACs Negativos):**
   * Toda feature con lógica de acceso debe incluir al menos un AC negativo comprobable, marcado `[negativo]` en su línea (`- AC-2 [costura: endpoint] [negativo]: ...`). `gate.py approve-spec` **no sella** un spec nuevo que expone un endpoint y no tiene ninguno (o que no dice en `## Fuera de alcance` por qué no aplica); `check-spec` lo avisa en uno ya sellado. El brief pide escribir su test de rechazo antes que el camino feliz. Para redactarlo, ASVS 5.0.0 trae el requisito comprobable de cada control.
   * *Ejemplo:* `AC-2: Petición sin header Authorization o con token vencido retorna 401 Unauthorized`.
   * *Ejemplo:* `AC-3: Inyección de payload SQL (' OR 1=1 --) en campo de búsqueda retorna 422 Unprocessable Entity o lista vacía, sin errores de base de datos`.

### 3.4. Fase Implementer (TDD Defensivo)
1. **Escribir el Test Negativo Primero:** En el ciclo Red-Green, se prueba el rechazo de la entrada maliciosa antes de implementar la funcionalidad.
2. **Construcción Inmune:**
   * Usar prepared statements de forma invariable.
   * Modelar conceptos clave con Value Objects inmutables que encapsulan la validación (evitando *Primitive Obsession*).
   * Mantener secrets fuera del código y variables de entorno aisladas.
3. **Antes de commitear:** `guardrails.py check --feature <id>` corre el guardrail `sin-secretos` sobre las líneas agregadas. Si el cambio tocó un manifiesto o un lockfile, `stack.py auditar --repo <repo> --feature <id>`.

### 3.5. Fase Revisor Aislado (`revision.py --briefing`)
El revisor recibe la norma `[seguridad]` en su briefing, igual en todos los hosts, y deja en el
acta la fila `seguridad` de `## Normas auditadas`. `gate.py revision` no sella sin esa fila, ni
sella `approved` con un hallazgo bloqueante o mayor. Severidades (las fija `scripts/normas.py`;
si esta tabla y el registro difieren, manda el registro):

| Severidad | Vector OWASP (Top 10:2025) | Acción en el Acta de Revisión |
| :--- | :--- | :--- |
| **Bloqueante** | **A01:2025** (Tenant crossing o bypass de autorización) | Veredicto `changes_requested` o `blocked`. |
| **Bloqueante** | **A07:2025** (Secretos o API keys en código o tests; claves criptográficas, A04:2025) | Veredicto `blocked`. Rotar y limpiar en git. |
| **Bloqueante** | **A05:2025** (Concatenación de strings en SQL/shell o XSS por HTML crudo) | Veredicto `changes_requested`. |
| **Bloqueante** | **A03:2025** (Dependencia introducida con CVE alta o crítica) | Veredicto `changes_requested`. |
| **Bloqueante** | **A07:2025** (JWT sin validar firma/`iss`/`aud`/`exp`, `alg: none` o bypass de sesión) | Veredicto `changes_requested`. |
| **Bloqueante** | **A08:2025** (Deserialización insegura: `pickle.loads` o binarios sin lista permitida) | Veredicto `changes_requested`. |
| **Bloqueante** | **A10:2025** (Errores tragados que simulan éxito; norma `[construccion]`) | Veredicto `changes_requested`. Mayor si el fallo queda registrado pero no se propaga. |
| **Mayor** | **A01:2025** (SSRF: petición saliente a URL externa sin lista permitida) | Veredicto `changes_requested`. |
| **Mayor** | **A09:2025** (Fuga de passwords, tokens o PII en logs) | Veredicto `changes_requested`. |
| **Mayor** | Falta de test negativo para endpoint protegido | Veredicto `changes_requested`. |
| **Menor** | **A02:2025 / A06:2025** (Headers omitidos, cookies inseguras o falta de rate limiting) | Observación menor en el acta (no bloquea el cierre). |

---

## 4. OWASP ZAP: Verificación Dinámica de Seguridad (DAST)

OWASP ZAP se integra en Harness Flow para auditar dinámicamente servicios y APIs en tiempo de ejecución.

### 4.1. Modos de Ejecución en el Arnés

#### A. Escaneo Dinámico de APIs con OpenAPI (`zap-api-scan`)
Ideal para microservicios backend y APIs REST/gRPC que exponen un contrato OpenAPI (`openapi.json` o `swagger.json`):
```bash
# Ejecución mediante contenedor Docker oficial de ZAP:
docker run --rm -v $(pwd):/zap/wrk/:rw -t zaproxy/zap-stable zap-api-scan.py \
  -t /zap/wrk/openapi.json \
  -f openapi \
  -J /zap/wrk/zap-report.json \
  -w /zap/wrk/zap-report.md \
  -c /zap/wrk/zap-rules.conf \
  -I
```

#### B. Escaneo Pasivo y de Línea Base (`zap-baseline`)
Inspecciona un servicio levantado en local o staging (ej. `http://localhost:8080`) sin lanzar ataques destructivos:
```bash
docker run --rm -t zaproxy/zap-stable zap-baseline.py \
  -t http://localhost:8080 \
  -J zap-baseline-report.json \
  -I
```

### 4.2. Integración en `stack.py auditar --dast`

El comando de auditoría del arnés incorpora soporte para invocar escaneos DAST:
```bash
# Audita dependencias (SAST) y lanza escaneo ZAP (DAST) si hay un contrato OpenAPI o target activo:
$PY "$H/stack.py" auditar --dast [--openapi ruta/a/openapi.json] [--target-url http://localhost:8080]
```

* **Comportamiento:**
  1. Si `docker` está disponible, monta un directorio temporal en `/zap/wrk` (sin ensuciar el repo), reescribe `localhost`/`127.0.0.1` a `host.docker.internal` en Docker Desktop (macOS/Windows), pasa `-O <url>` en modo OpenAPI si se indicó `--target-url` y genera reporte JSON (`-J`).
  2. Parsea las alertas generadas (`High`, `Medium`, `Low`, `Informational`) desde el JSON (o desde stdout como respaldo).
  3. Si se detectan alertas de nivel **High** (ej. SQLi confirmada o bypass de acceso), el reporte marca **FAIL** y eleva la salida de `stack.py auditar` a **exit 1** (`hallazgos`). Alertas `Medium`/`Low` se reportan como advertencias.
  4. Si Docker no está instalado en el host, emite un aviso con el comando exacto listo para ejecución y no bloquea el flujo si la verificación estática está en orden.

---

## 5. Matriz de Auditoría y Resumen Operativo

| Fase del Arnés | Práctica OWASP (SAMM) | Artefacto Generado / Verificado |
| :--- | :--- | :--- |
| **Rol 0: PRD** | Casos de Abuso (*Misuse Cases*) y No-Objetivos de seguridad. | `docs/prd/PRD-master.md` |
| **Rol 0: SDD** | Límites de Confianza, Barricadas y ADRs $D-n$ (Cifrado, Anti-SSRF). | `docs/sdd.md` |
| **Spec (`F-n`)** | Criterios de Aceptación Negativos (*Negative ACs*). | `feature_list.json` / Spec de feature |
| **Patrones GoF** | Proxy de Auth, Value Objects autovalidados, Adapter HTTP seguro. | `references/design-patterns-gof.md` |
| **Implementer** | Test-first negativo, Prepared Statements y Zero Hardcoded Secrets. | Código fuente y tests de costura |
| **Revisor Aislado** | Auditoría contra OWASP Top 10:2025 en el diff: norma `[seguridad]` del briefing (`revision.py --briefing`), igual en todos los hosts. La fila `seguridad` de `## Normas auditadas` es obligatoria para sellar. | `docs/review-<id>.md` |
| **Implementer y Revisor**| Guardrail `sin-secretos` antes de commitear (`guardrails.py check`), en `gate.py verify` y en el hook pre-push. Escáner de dependencias (`stack.py auditar --feature <id>`, exit 1 = hallazgos, exit 2 = sin medir) cuando el diff toca dependencias; DAST (`stack.py auditar --dast`, OWASP ZAP; alertas `High` => exit 1) a pedido. `revision.py --briefing` alerta ante secretos o dependencias tocadas en el diff. | Salida de `auditar`, `auditoria_deps` en el backlog y reportes ZAP |
| **Cierre / Post-Mortem**| `gate.py close` bloquea si detecta secretos en el diff (A07:2025) y si el diff tocó dependencias sin auditoría vigente en verde o aceptada por el usuario (A03:2025; `rules.require_auditoria_deps`). Los incidentes se vuelven lección con `leccion.py`. | `gate.py close` y `references/lecciones-del-arnes.md` |
