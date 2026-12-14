---
description: Estándares de pruebas deterministas en NestJS Layered con Jest (servicios, controladores, configuración BD y migraciones)
globs: ["test/**", "**/*.spec.ts"]
trigger: always_on
---

# Reglas de Pruebas en NestJS Layered

- Pruebas deterministas sin dependencias de red externas ni esperas arbitrarias (`setTimeout`/`sleep` prohibidos salvo con fake timers explícitos).
- **Servicios (`*.service.spec.ts`):** probar lógica de negocio, transiciones, conflictos de concurrencia (`VersionColumn`) y errores con repositorios simulados o fakes tipados.
- **Controladores (`*.controller.spec.ts`):** probar validación de DTOs, códigos HTTP, mapeo de errores RFC 7807 y `x-correlation-id` sin depender de una BD viva.
- **Configuración de BD (`database.config.spec.ts`):** verificar fallo explícito ante variables `DB_*` faltantes y exigencia de `DB_SSL=true` en `production`.
- Ejecutar `npm test` y `python3 scripts/check-architecture.py` al 100% antes de cerrar.
