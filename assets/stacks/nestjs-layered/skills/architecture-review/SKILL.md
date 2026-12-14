---
name: architecture-review
description: Audita arquitectura en capas por módulo de NestJS Layered verificando dirección Controller -> Service -> Repository, ausencia de carpetas técnicas raíz y política TypeORM synchronize false.
---

# Architecture Review — CALPIL NestJS Layered Engineering Skill

## Objetivo y activación
Activar al revisar cambios relevantes o Pull Requests en un servicio NestJS Layered para asegurar que se mantiene la organización module-by-feature, la dirección de capas y la disciplina de migraciones TypeORM.

## Inspección obligatoria
Inspecciona antes de emitir el veredicto:
1. `scripts/check-architecture.py`: reglas automatizadas de capas, carpetas prohibidas y `synchronize: false`.
2. `src/<feature>/*`: separación entre `*.controller.ts`, `*.service.ts`, `*.entity.ts` y `*.dto.ts`.
3. `src/platform/database/`: `database.config.ts`, `data-source.ts` y `migrations/index.ts`.

## Procedimiento ejecutable
1. **Ejecutar el verificador arquitectónico:** correr `python3 scripts/check-architecture.py` y confirmar cero infracciones.
2. **Auditar estructura de carpetas:** verificar que todo código de negocio vive bajo `src/<feature>/` y que no se crearon `src/controllers/`, `src/services/`, `src/repositories/` ni `src/entities/`.
3. **Auditar dirección de dependencias:** comprobar que los controllers solo dependen de services y DTOs (cero `typeorm`, `@InjectRepository` o entidades), que los services no importan controllers y que `src/platform/` no importa controllers ni services de features.
4. **Auditar esquema y configuración de BD:** confirmar `synchronize: false`, migraciones registradas para cada cambio de entidad y ausencia de credenciales por defecto o SQL concatenado.
5. **Validar pruebas y determinismo:** ejecutar `npm test` verificando ausencia de `setTimeout`/`sleep` arbitrarios y cobertura de caminos negativos.

## Patrón de implementación
```text
Checklist de revisión NestJS Layered:
  [x] Organización por feature en src/<feature>/ (sin carpetas técnicas raíz)
  [x] Controller -> Service -> Repository (controllers sin TypeORM ni entidades)
  [x] TypeORM synchronize: false + migraciones explícitas registradas
  [x] Sin credenciales por defecto y DB_SSL=true obligatorio en producción
  [x] check-architecture.py y npm test en verde
```

## Decisiones y anti-patrones
- **NO** mezclar arquitectura hexagonal (`domain/`, `application/`, `adapter/`) dentro de un servicio layered sin decisión explícita de migración de stack.
- **NO** permitir acceso directo al repositorio desde un controller.
- **NO** aprobar cambios de entidad sin su migración correspondiente registrada.

## Verificación / Definition of Done
- `python3 scripts/check-architecture.py` finaliza en `[OK]`.
- `npm test` pasa al 100% con pruebas deterministas.
- Hallazgos arquitectónicos resueltos o documentados con acción correctiva.

## Contrato de entrega del agente
El agente debe reportar:
1. Veredicto de cumplimiento de capas, carpetas y política de migraciones TypeORM.
2. Hallazgos clasificados por severidad con archivo y remediación.
3. Evidencia de `check-architecture.py` y `npm test`.
