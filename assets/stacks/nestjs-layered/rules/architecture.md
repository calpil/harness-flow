---
description: Límites de arquitectura en capas por módulo de negocio en NestJS Layered (Controller -> Service -> Repository TypeORM)
globs: ["src/**", "test/**"]
trigger: always_on
---

# Reglas de Arquitectura en Capas en NestJS Layered

- **Organización por Módulo de Negocio (`src/<feature>/`):**
  - Cada feature agrupa sus archivos planos dentro de `src/<feature>/`: `*.module.ts`, `*.controller.ts`, `*.service.ts`, `*.entity.ts`, `*.dto.ts` y tipos/estados propios.
  - Prohibido crear carpetas técnicas en la raíz de `src/` (`src/controllers`, `src/services`, `src/repositories`, `src/entities`).
  - `src/platform/` contiene infraestructura transversal (`database/`, `health`, `correlation-id`, `problem-details`) y no depende de controllers ni services de features.
- **Dirección de Capas (`Controller -> Service -> Repository`):**
  - `*.controller.ts`: solo valida/transforma DTOs e invoca su `*.service.ts`; prohibido importar `typeorm`, `@nestjs/typeorm`, `*.entity`, `*.repository` o usar `@InjectRepository`.
  - `*.service.ts`: encapsula reglas de negocio y accede a `Repository<Entity>` de TypeORM; prohibido importar `*.controller`.
  - `*.entity.ts`: modelo persistido TypeORM; prohibido importar `*.controller` o `*.service`.
- **Migraciones TypeORM Obligatorias:**
  - `synchronize` debe permanecer siempre en `false` en todos los entornos; el esquema evoluciona únicamente mediante migraciones en `src/platform/database/migrations/`.
- **Composition Root (`src/main.ts` y `src/app.module.ts`):**
  - Centraliza pipes globales, filtros RFC 7807, configuración de BD y registro de módulos de feature.
