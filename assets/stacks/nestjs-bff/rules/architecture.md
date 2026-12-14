---
description: Límites de arquitectura hexagonal para Backend-for-Frontend (BFF) NestJS con proxy genérico y service registry
globs: ["src/**", "test/**"]
trigger: always_on
---

# Reglas de Arquitectura Hexagonal en NestJS BFF

- **Organización por Capability (`src/<capability>/`):**
  - Cada capability sigue `adapter/in -> application/ports/in -> application/services -> domain -> application/ports/out <- adapter/out`.
  - Prohibido que una capability importe adapters internos (`adapter/in` o `adapter/out`) de otra capability.
- **Capa Dominio (`src/**/domain/**/*.ts`):**
  - TypeScript puro libre de frameworks. Prohibido importar `@nestjs/*`, `express`, `fastify`, `axios`, `redis`, ORMs (`@prisma/client`, `typeorm`), `application/`, `adapter/` o `platform/`.
- **Capa Aplicación (`src/**/application/**/*.ts`):**
  - Solo depende de `domain` y de sus propios puertos (`ports/in`, `ports/out`). Prohibido importar `@nestjs/*`, adaptadores concretos o `platform/`.
- **Frontera BFF (`adapter/in` y `adapter/out`):**
  - `adapter/in/` nunca llama directamente a `adapter/out/` ni a `application/ports/out/`: toda operación entra por un caso de uso.
  - El proxy genérico (`/api/v1/bff/{serviceKey}/**`) resuelve destinos únicamente mediante el service registry interno (estático o dinámico); jamás acepta URLs arbitrarias del cliente.
  - `adapter/out/` no importa `@nestjs/swagger`. La persistencia en BD es opcional y solo se agrega con justificación concreta.
- **Composition Root (`src/main.ts`, `src/app.module.ts`, `src/**/*.module.ts`):**
  - Cablea puertos, adaptadores HTTP/Redis/config y configuración compartida (`src/bootstrap/`).
