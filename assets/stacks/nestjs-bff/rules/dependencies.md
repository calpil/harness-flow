---
description: Reglas de dependencias y gobierno de paquetes npm en NestJS BFF (Node 24, NestJS 12, Redis opcional)
globs: ["package.json", "package-lock.json"]
trigger: always_on
---

# Reglas de Dependencias en NestJS BFF

- Mantener versiones consistentes de `@nestjs/*` alineadas al runtime soportado (Node 24 LTS, NestJS 12+).
- Cero dependencias externas en `domain/` y `application/`.
- No agregar ORMs ni clientes SQL si el BFF solo enruta hacia servicios downstream o almacena registry/flags en Redis.
- Versionar `package-lock.json` para instalaciones reproducibles (`npm ci`) y auditar vulnerabilidades con `npm audit --audit-level=high`.
- Mantener actualizado el contrato OpenAPI (`openapi/openapi.json`) ante cualquier cambio de contrato HTTP.
