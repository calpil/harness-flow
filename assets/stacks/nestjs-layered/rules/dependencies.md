---
description: Reglas de dependencias, TypeORM y gobierno de paquetes npm en NestJS Layered
globs: ["package.json", "package-lock.json"]
trigger: always_on
---

# Reglas de Dependencias en NestJS Layered

- Mantener versiones consistentes de `@nestjs/*`, `@nestjs/typeorm` y `typeorm` alineadas al runtime (NestJS 11+).
- No mezclar múltiples ORMs (ej. Prisma y TypeORM) dentro del mismo servicio layered.
- Versionar `package-lock.json` para instalaciones reproducibles (`npm ci`) y auditar vulnerabilidades con `npm audit --audit-level=high`.
- Separar `dependencies` de runtime y `devDependencies` de tooling/testing (`jest`, `eslint`, `@types/*`).
