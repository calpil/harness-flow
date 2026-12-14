---
name: add-feature
description: Implementa un nuevo módulo funcional en NestJS Layered siguiendo el patrón module-by-feature (controller -> service -> repository TypeORM) con DTOs validados y migraciones explícitas.
---

# Add Feature — CALPIL NestJS Layered Engineering Skill

## Objetivo y activación
Activar al agregar una nueva feature de negocio en un servicio NestJS Layered (`src/<feature>/`), manteniendo la estructura plana por módulo (`controller -> service -> repository TypeORM`) sin introducir sobre-ingeniería ni saltos entre capas.

## Inspección obligatoria
Inspecciona antes de crear el módulo:
1. `src/work-items/`: referencia canónica de archivos planos (`*.module.ts`, `*.controller.ts`, `*.service.ts`, `*.entity.ts`, `*.dto.ts`).
2. `src/platform/database/data-source.ts` y `src/platform/database/migrations/index.ts`: registro de entidades y migraciones TypeORM.
3. `src/app.module.ts` y `scripts/check-architecture.py`: registro de módulos y reglas de dirección de capas.

## Procedimiento ejecutable
1. **Crear carpeta de módulo por feature (`src/<feature>/`):** agrupar `<recurso>.entity.ts`, `<recurso>.dto.ts`, `<recurso>.service.ts`, `<recurso>.controller.ts` y `<feature>.module.ts` dentro del mismo directorio.
2. **Definir entidad TypeORM y migración:** crear `<recurso>.entity.ts` (con `@VersionColumn` si requiere control de concurrencia optimista), registrarla en `src/platform/database/data-source.ts` y generar la migración en `src/platform/database/migrations/` (nunca `synchronize: true`).
3. **Implementar servicio de negocio (`<recurso>.service.ts`):** inyectar `Repository<Entity>` vía `@InjectRepository`, encapsular invariantes/transiciones y lanzar excepciones HTTP semánticas (`NotFoundException`, `ConflictException`, `UnprocessableEntityException`).
4. **Implementar controlador delgado y DTOs (`<recurso>.controller.ts`, `<recurso>.dto.ts`):** validar entradas con `class-validator`, delegar toda operación en el service y mapear salidas sin importar TypeORM ni entidades en el controller.
5. **Registrar módulo y verificar:** exportar/importar `<feature>.module.ts` en `src/app.module.ts`, añadir pruebas `*.service.spec.ts` y `*.controller.spec.ts` en `test/` y ejecutar `npm test` + `python3 scripts/check-architecture.py`.

## Patrón de implementación
```text
src/<feature>/
├── <feature>.module.ts        # TypeOrmModule.forFeature([Entity]) + Controller + Service
├── <recurso>.controller.ts    # Solo DTOs y llamada a Service (cero TypeORM)
├── <recurso>.service.ts       # Lógica de negocio + Repository<Entity>
├── <recurso>.entity.ts        # Entidad TypeORM + VersionColumn
└── <recurso>.dto.ts           # Request/Response DTOs con class-validator
```

## Decisiones y anti-patrones
- **NO** crear carpetas técnicas en raíz de `src/` (`src/controllers`, `src/services`, `src/entities`).
- **NO** usar `@InjectRepository` ni importar `typeorm` dentro de un `*.controller.ts`.
- **NO** activar `synchronize: true` en la configuración de TypeORM.

## Verificación / Definition of Done
- `python3 scripts/check-architecture.py` finaliza en `[OK]`.
- `npm test` pasa con pruebas de servicio y controlador sin BD externa.
- Entidad registrada en `data-source.ts` y migración creada en `src/platform/database/migrations/`.

## Contrato de entrega del agente
El agente debe reportar:
1. Módulo creado bajo `src/<feature>/` y endpoints expuestos.
2. Entidades y migraciones TypeORM añadidas.
3. Evidencia de `npm test` y `check-architecture.py`.
