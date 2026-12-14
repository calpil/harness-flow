---
name: add-persistence
description: Implementa o extiende adaptadores de salida en NestJS BFF (Redis store, caché o persistencia opcional) detrás de puertos de aplicación con doble en memoria para pruebas deterministas.
---

# Add Persistence — CALPIL NestJS BFF Engineering Skill

## Objetivo y activación
Activar al agregar o modificar almacenamiento de estado en el BFF (por ejemplo Redis para service registry, feature flags o caché acotado) asegurando que toda infraestructura quede aislada en `adapter/out/` detrás de un puerto en `application/ports/out/`.

## Inspección obligatoria
Inspecciona antes de editar adaptadores de salida:
1. `src/bff-proxy/application/ports/out/service-registry.store.ts`: patrón de puerto de salida agnóstico.
2. `src/bff-proxy/adapter/out/service-registry/`: paridad entre `redis-service-registry.store.ts` e `in-memory-service-registry.store.ts`.
3. `src/feature-flags/adapter/out/persistence/`: convención de nombres y configuración de Redis.

## Procedimiento ejecutable
1. **Confirmar necesidad real de estado en el BFF:** validar que el dato corresponde a responsabilidad BFF (registry, flags, caché efímero) y no duplica la fuente de verdad de un servicio downstream.
2. **Definir puerto en `application/ports/out/`:** diseñar una interfaz mínima usando exclusivamente tipos de `domain/`.
3. **Implementar adaptador Redis o persistencia en `adapter/out/`:** manejar serialización explícita, TTL acotados, timeouts y errores controlados sin exponer tipos del driver hacia `application/`.
4. **Implementar doble en memoria para pruebas:** crear o actualizar `in-memory-*.store.ts` manteniendo la misma semántica para pruebas unitarias e integración sin dependencias externas.
5. **Cablear proveedor y verificar:** registrar el token en el módulo Nest según configuración de entorno y validar con `npm test` y `python3 scripts/check-architecture.py`.

## Patrón de implementación
```typescript
// application/ports/out/<recurso>.store.ts
export interface ResourceStore {
  get(key: string): Promise<DomainItem | null>;
  save(item: DomainItem): Promise<void>;
}
```

## Decisiones y anti-patrones
- **NO** introducir SQL/ORM pesado en un BFF sin requisito explícito ni ADR aprobado.
- **NO** importar clientes `redis` ni librerías de almacenamiento dentro de `domain/` o `application/`.
- **NO** depender de un servidor Redis vivo para que pase la suite unitaria.

## Verificación / Definition of Done
- Pruebas del store en memoria y pruebas de integración/contrato pasan con `npm test`.
- `python3 scripts/check-architecture.py` confirma aislamiento de `adapter/out/`.
- Variables de entorno documentadas sin secretos hardcodeados.

## Contrato de entrega del agente
El agente debe reportar:
1. Puerto de salida y adaptadores (Redis/in-memory) implementados.
2. Variables de entorno, TTL o políticas de resiliencia añadidas.
3. Evidencia de `npm test` y `check-architecture.py`.
