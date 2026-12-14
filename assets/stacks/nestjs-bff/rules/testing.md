---
description: Estándares de pruebas deterministas en NestJS BFF (dominio puro, servicios con fakes, contratos HTTP/OpenAPI y gate de arquitectura)
globs: ["test/**", "**/*.spec.ts"]
trigger: always_on
---

# Reglas de Pruebas en NestJS BFF

- Pruebas deterministas, sin llamadas de red externas ni esperas arbitrarias (`setTimeout`/`sleep` prohibidos salvo con fake timers explícitos).
- **Dominio y Aplicación:** pruebas unitarias puras sin contenedor NestJS, usando fakes tipados para puertos de salida (registry, HTTP downstream, auth).
- **Contratos HTTP, Seguridad y OpenAPI:** `INestApplication` + `supertest` compartiendo el mismo bootstrap de producción (`src/bootstrap/configure-app.ts`), cubriendo CORS, SSRF, `401`/`403`, Problem Details y paridad OpenAPI.
- **Gate de Arquitectura:** validar límites con `python3 scripts/check-architecture.py` (y `npm run architecture` si existe `dependency-cruiser`) y `npm test` al 100%.
