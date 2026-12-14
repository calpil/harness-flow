---
name: add-persistence
description: Evoluciona entidades, repositorios y migraciones TypeORM sobre PostgreSQL en NestJS Layered con synchronize desactivado, consultas parametrizadas y TLS seguro.
---

# Add Persistence — CALPIL NestJS Layered Engineering Skill

## Objetivo y activación
Activar al agregar o modificar entidades TypeORM, índices, consultas de repositorio o migraciones de esquema en un servicio NestJS Layered.

## Inspección obligatoria
Inspecciona antes de modificar persistencia:
1. `src/platform/database/database.config.ts` y `src/platform/database/data-source.ts`: variables `DB_*`, `DB_SSL`, `synchronize: false` y lista `entities`.
2. `src/platform/database/migrations/index.ts`: orden de migraciones registradas.
3. `src/<feature>/*.entity.ts` y `src/<feature>/*.service.ts`: uso actual de `Repository<Entity>` y control de concurrencia.

## Procedimiento ejecutable
1. **Actualizar o crear la entidad TypeORM (`src/<feature>/*.entity.ts`):** declarar columnas, restricciones e índices explícitamente sin acoplar la entidad a controllers o services.
2. **Registrar la entidad en `data-source.ts` y el módulo:** asegurar inclusión en `entities` de `src/platform/database/data-source.ts` y en `TypeOrmModule.forFeature([...])` del módulo.
3. **Crear migración explícita y revisable:** generar o escribir una nueva clase `MigrationInterface` bajo `src/platform/database/migrations/`, registrarla en `migrations/index.ts` y revisar tanto `up` como `down` sin editar migraciones ya aplicadas.
4. **Implementar consultas parametrizadas en el service:** usar métodos de `Repository<Entity>` o `QueryBuilder` con parámetros nombrados (`:id`); encapsular escrituras compuestas en transacciones.
5. **Validar configuración, tests y arquitectura:** comprobar que `synchronize` sigue en `false`, cubrir lógica de persistencia con tests deterministas y correr `npm test` + `python3 scripts/check-architecture.py`.

## Patrón de implementación
```typescript
// En src/<feature>/<recurso>.service.ts (nunca en controller)
const item = await this.repo.findOneBy({ id });
if (!item) {
  throw new NotFoundException(`Recurso ${id} no encontrado`);
}
```

## Decisiones y anti-patrones
- **NO** habilitar `synchronize: true` ni siquiera en desarrollo local; el esquema pertenece exclusivamente a las migraciones.
- **NO** interpolar valores externos en consultas SQL crudas (`query(\`... ${val}\`)`).
- **NO** introducir valores por defecto hardcodeados para `DB_HOST`, `DB_USERNAME` o `DB_PASSWORD`.

## Verificación / Definition of Done
- `synchronize: false` verificado y nueva migración registrada en `migrations/index.ts`.
- `npm test` y `python3 scripts/check-architecture.py` pasan al 100%.
- Pruebas de `database.config.spec.ts` confirman fail-fast ante variables faltantes y `DB_SSL=true` en producción.

## Contrato de entrega del agente
El agente debe reportar:
1. Entidades modificadas, migración generada y cambios de esquema.
2. Impacto de compatibilidad (expansión/contracción) y rollback (`down`).
3. Evidencia de `npm test` y `check-architecture.py`.
