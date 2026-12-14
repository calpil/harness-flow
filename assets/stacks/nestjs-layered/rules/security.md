---
description: Reglas de seguridad para NestJS Layered — configuración sin defaults inseguros, TLS obligatorio en producción, validación estricta y RFC 7807
globs: ["src/**", ".env*"]
trigger: always_on
---

# Reglas de Seguridad en NestJS Layered

- **Base de Datos y Secretos:** cargar `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USERNAME`, `DB_PASSWORD` exclusivamente desde variables de entorno sin valores por defecto en el código; fallar al arrancar si falta alguna variable obligatoria.
- **TLS Obligatorio en Producción:** con `NODE_ENV=production`, exigir `DB_SSL=true` con verificación del certificado del servidor (`rejectUnauthorized: true`).
- **Validación y Consultas Seguras:** `ValidationPipe` global con `{ whitelist: true, forbidNonWhitelisted: true, transform: true }`; usar APIs parametrizadas de TypeORM y nunca concatenar valores externos en SQL crudo.
- **Errores y Cabeceras:** respuestas de error en RFC 7807 (`application/problem+json`) sin filtrar stack traces ni errores SQL; aplicar cabeceras de seguridad (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Content-Security-Policy`) y `x-correlation-id`.
- **Migraciones Seguras:** `synchronize: false` siempre; nunca exponer credenciales ni PII en logs.
