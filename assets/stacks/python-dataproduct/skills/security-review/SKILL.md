---
name: security-review
description: Review a scoped source, API, persistence or configuration change for concrete security issues.
---

# Security Review — CALPIL Python Data Product

Sigue `AGENTS.md` y la regla de seguridad del stack (`rules/security.md` en `.agents/rules/`, `.claude/rules/`, `.gemini/rules/` o `.grok/rules/`). Delimita primero la superficie de ataque y las fronteras de confianza; reporta hallazgos respaldados por `archivo:línea`, no listas genéricas.

## Objetivo y activación

Activar para revisar un cambio acotado de fuente, API, persistencia o configuración en busca de problemas de seguridad concretos. Es una revisión: reporta hallazgos con evidencia y no modifica código salvo que se pida.

## Inspección obligatoria

Revisa, por vector del OWASP Top 10:2025, lo que el cambio toca:

1. **Control de acceso (A01:2025):** confirmar que cada endpoint FastAPI verifica autenticación, rol/permiso y filtro por `tenant_id`/propietario en queries (cero IDOR ni tenant crossing).
2. **Secretos y transporte (A07:2025 / A04:2025):** buscar credenciales, API keys, tokens o cadenas de conexión hardcodeadas en `src/`, `tests/` y configuración; verificar carga vía `pydantic-settings` y TLS validado (`verify=True`, prohibido `verify=False`).
3. **Inyección SQL y de comandos (A05:2025):** confirmar consultas parametrizadas al 100% (prohibidos f-strings o concatenación en SQL) y llamadas a subprocesos sin `shell=True`.
4. **Configuración y errores (A02:2025 / A10:2025):** validar esquemas Pydantic estrictos en la frontera, cabeceras de seguridad (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Content-Security-Policy`; sin `X-XSS-Protection`), y respuestas RFC 7807 sin stack traces ni detalles de BD.
5. **Dependencias (A03:2025):** ejecutar `stack.py auditar --repo <repo> --feature <id>` (`pip-audit`) y verificar cero CVEs altos/críticos.
6. **Autenticación y JWT (A07:2025):** validar firma, algoritmo explícito (`alg != "none"`), `iss`, `aud` y `exp`; prohibido omitir verificación de firma.
7. **Deserialización e integridad (A08:2025):** prohibido `pickle.loads`, `marshal`, `eval`, `exec` o `yaml.load` sin `SafeLoader` sobre datos externos o de red; usar JSON/Pydantic o Parquet validado.
8. **Logs y privacidad (A09:2025):** confirmar que los logs estructurados incluyen `correlation_id` pero jamás imprimen contraseñas, tokens, secretos ni PII.
9. **Anti-SSRF (A01:2025):** en clientes HTTP salientes (`httpx`/`requests`) hacia URLs externas, validar whitelist de dominios y bloquear IPs privadas/loopback/metadata cloud (`169.254.169.254`).
10. **Tests negativos:** comprobar al menos un test de rechazo (`401`/`403`/`422`) por endpoint protegido.

## Procedimiento ejecutable

1. Delimita la superficie de ataque y las fronteras de confianza del cambio.
2. Selecciona los vectores de la inspección que esa superficie toca.
3. Recorre cada vector en el código y anota la evidencia `archivo:línea`.
4. Ejecuta `stack.py auditar --repo <repo> --feature <id>` cuando el cambio toca dependencias: `gate.py close` exige ese registro.
5. Comprueba que exista al menos un test de rechazo por endpoint protegido.
6. Separa los hallazgos confirmados de los supuestos que requieren verificación en entorno.
7. Clasifica cada hallazgo por severidad y escribe su remediación mínima.

## Patrón de implementación

```text
Hallazgo: <título>
Vector: <A01:2025..A10:2025>
Evidencia: <archivo:línea>   (nunca el valor del secreto)
Severidad: BLOQUEANTE | MAYOR | MENOR
Impacto: <impacto realista>
Remediación mínima: <cambio>
Estado: confirmado | supuesto (requiere verificación en entorno)
```

## Decisiones y anti-patrones

- **NO** imprimir el valor real de un secreto encontrado: reportar solo `archivo:línea`, severidad (`BLOQUEANTE`/`MAYOR`/`MENOR`), impacto y remediación mínima.
- **NO** modificar código salvo que se solicite explícitamente; separar hallazgos confirmados de supuestos que requieren verificación en entorno.

## Verificación / Definition of Done

- Cada vector que el cambio toca quedó revisado o declarado como no verificable.
- Cada hallazgo tiene `archivo:línea`, severidad, impacto y remediación mínima.
- Ningún valor de secreto aparece en el informe ni en la salida de los comandos.
- El resultado de `stack.py auditar` está en el informe cuando el cambio toca dependencias.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Superficie revisada y vectores aplicados.
2. Hallazgos confirmados, ordenados por severidad.
3. Supuestos que requieren verificación en entorno.
4. Comandos realmente ejecutados y su resultado.
