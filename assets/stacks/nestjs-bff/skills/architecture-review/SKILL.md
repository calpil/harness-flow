---
name: architecture-review
description: "Audita límites hexagonales y de seguridad de NestJS BFF: pureza de domain/application, no bypass adapter/in->adapter/out, aislamiento entre capabilities y proxy anti-SSRF."
---

# Architecture Review — CALPIL NestJS BFF Engineering Skill

## Objetivo y activación
Activar al revisar cambios relevantes o Pull Requests en un servicio NestJS BFF para verificar que se preservan las fronteras hexagonales, la ausencia de acoplamiento entre capabilities y la postura anti-SSRF del proxy genérico.

## Inspección obligatoria
Inspecciona antes de concluir la revisión:
1. `scripts/check-architecture.py` (y `dependency-cruiser.config.cjs` si existe): reglas automáticas del BFF.
2. `src/bff-proxy/` y módulos modificados: dirección de imports entre `adapter/in`, `application`, `domain` y `adapter/out`.
3. `src/bootstrap/cors.ts` y `src/bootstrap/configure-app.ts`: configuración CORS, `ValidationPipe` y filtro RFC 7807.

## Procedimiento ejecutable
1. **Ejecutar los gates de arquitectura:** correr `python3 scripts/check-architecture.py` (y `npm run architecture` si está definido en `package.json`).
2. **Verificar pureza de `domain/` y `application/`:** confirmar ausencia de `@nestjs/*`, `express`, `fastify`, `axios`, `redis` u ORMs, así como cero imports hacia `adapter/` o `platform/`.
3. **Verificar fronteras de entrada/salida:** comprobar que ningún controller en `adapter/in/` importa `adapter/out/` ni `application/ports/out/`, y que `adapter/out/` no importa `@nestjs/swagger`.
4. **Verificar aislamiento entre capabilities y anti-SSRF:** asegurar que ninguna capability importa adapters internos de otra y que el proxy downstream solo enruta por `serviceKey` registrado sin aceptar URLs del cliente.
5. **Validar contrato OpenAPI y suite de pruebas:** ejecutar `npm test` (y `npm run openapi:check` si cambió el contrato HTTP).

## Patrón de implementación
```text
Checklist de revisión NestJS BFF:
  [x] domain/ y application/ 100% libres de NestJS e infra
  [x] adapter/in entra exclusivamente por puertos/use cases
  [x] Sin cruce de adapters internos entre capabilities
  [x] Proxy downstream protegido contra SSRF (solo serviceKey registrado)
  [x] check-architecture.py y npm test en verde
```

## Decisiones y anti-patrones
- **NO** aceptar excepciones a las reglas de fronteras para acelerar una entrega; corregir la dirección de dependencia.
- **NO** mezclar lógica de enrutamiento/SSRF directamente dentro de controllers en lugar de `domain`/`application`.
- **NO** aprobar cambios públicos de API sin mantener OpenAPI sincronizado.

## Verificación / Definition of Done
- `python3 scripts/check-architecture.py` termina en `[OK]`.
- `npm test` pasa al 100% sin tests saltados ni esperas arbitrarias.
- Hallazgos arquitectónicos resueltos o clasificados con remediación concreta.

## Contrato de entrega del agente
El agente debe reportar:
1. Veredicto de cumplimiento de capas hexagonales y postura BFF/anti-SSRF.
2. Hallazgos con severidad, archivo y acción correctiva.
3. Evidencia de `check-architecture.py` y `npm test`.
