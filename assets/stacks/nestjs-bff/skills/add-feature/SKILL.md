---
name: add-feature
description: Implementa una nueva capability en NestJS BFF siguiendo arquitectura hexagonal, puertos de entrada/salida, integración downstream segura y contrato OpenAPI actualizado.
---

# Add Feature — CALPIL NestJS BFF Engineering Skill

## Objetivo y activación
Activar al agregar una nueva capability de negocio o agregación BFF dentro de `src/<capability>/` asegurando límites hexagonales estrictos, aislamiento frente a servicios downstream y contrato Swagger/OpenAPI sincronizado.

## Inspección obligatoria
Inspecciona antes de crear la nueva capability:
1. `src/bff-proxy/` y `src/feature-flags/`: referencias canónicas de capas hexagonales en el BFF.
2. `src/bootstrap/configure-app.ts` y `src/app.module.ts`: configuración global HTTP, CORS, Problem Details y registro de módulos.
3. `scripts/check-architecture.py`: reglas de frontera entre `domain`, `application`, `adapter/in` y `adapter/out`.

## Procedimiento ejecutable
1. **Crear la estructura hexagonal por capability:** crear `src/<capability>/{domain,application/ports/in,application/ports/out,application/services,adapter/in/http,adapter/out}` y `src/<capability>/<capability>.module.ts`.
2. **Modelar `domain/` puro:** definir entidades, reglas y errores de dominio en TypeScript puro sin `@nestjs/*`, HTTP ni clientes de almacenamiento.
3. **Definir puertos y casos de uso en `application/`:** declarar puertos `ports/in` y `ports/out` más el servicio de aplicación puro que orquesta downstream o almacenes sin importar `@nestjs/*` ni adaptadores concretos.
4. **Implementar adaptadores de entrada y salida:** crear controladores finos + DTOs con validación y decoradores Swagger en `adapter/in/http/`, y adaptadores HTTP downstream o Redis en `adapter/out/` (sin `@nestjs/swagger` en `adapter/out/`).
5. **Cablear el módulo Nest y probar:** registrar tokens de puertos en `<capability>.module.ts`, importarlo en `src/app.module.ts`, actualizar `openapi/openapi.json` y correr `npm test` + `python3 scripts/check-architecture.py`.

## Patrón de implementación
```text
src/<capability>/
├── domain/                    # Reglas puras y errores (sin @nestjs)
├── application/
│   ├── ports/in/              # Contratos de casos de uso
│   ├── ports/out/             # Contratos downstream / store
│   └── services/              # Orquestación pura
├── adapter/
│   ├── in/http/               # Controllers + DTOs + Swagger
│   └── out/                   # Clientes downstream / Redis / config
└── <capability>.module.ts     # Composition Root del módulo
```

## Decisiones y anti-patrones
- **NO** llamar `adapter/out/` o `application/ports/out/` directamente desde un controller en `adapter/in/`.
- **NO** importar adapters internos de otra capability.
- **NO** aceptar URLs downstream arbitrarias desde el request del cliente (protección SSRF).

## Verificación / Definition of Done
- `python3 scripts/check-architecture.py` (y `npm run architecture` si existe) en verde.
- Tests de dominio, aplicación y HTTP con `supertest` pasan con `npm test`.
- Contrato OpenAPI actualizado si se añadieron endpoints públicos.

## Contrato de entrega del agente
El agente debe reportar:
1. Capability creada, puertos definidos y adaptadores cableados.
2. Rutas HTTP expuestas y cambios en `openapi/openapi.json`.
3. Evidencia de `npm test` y `check-architecture.py`.
