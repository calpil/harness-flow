---
name: add-feature
description: Implementa una nueva capacidad funcional completa en la Cloud Run Function Go respetando las capas Hexagonal Ligero, núcleo compartido y persistencia dual.
---

# Add Feature — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al implementar una nueva capacidad de negocio dentro de una Cloud Run Function Gen 2 derivada de el stack `fn-golang`, asegurando pureza del dominio, puertos ligeros y compatibilidad con despliegue serverless.

## Inspección obligatoria
Inspecciona antes de modificar código:
1. `AGENTS.md`: invariantes de Hexagonal Ligero y relación con `pkg-<producto>-core`.
2. `internal/domain/work_item.go` y `internal/application/service.go`: referencia canónica del dominio y casos de uso.
3. `function.go`: punto único de composición y registro de entrypoints Gen 2.

## Procedimiento ejecutable
1. **Modelar `internal/domain/`:** definir entidades, estados, reglas e invariantes en Go puro (solo stdlib + `pkg-<producto>-core/contracts`) con constructores validados y tests unitarios.
2. **Declarar puertos y casos de uso en `internal/application/`:** extender `ports.go` y `service.go` usando interfaces mínimas (`Repository`, `Publisher`, `Clock`, `IDGenerator`), sin importar `net/http` ni SDKs GCP.
3. **Implementar adaptador de salida dual (`internal/adapter/out/persistence/`):** implementar la operación en `firestore.go` (usando transacciones ACID cuando haya invariantes compuestos) y su paridad exacta en `memory.go` (`sync.RWMutex`).
4. **Implementar adaptador de entrada (`internal/adapter/in/`):** exponer el caso de uso vía HTTP Chi (`http/`), Eventarc Pub/Sub (`cloudevent/`) o Cloud Tasks/Scheduler (`oidc/`) mapeando errores a RFC 7807.
5. **Cablear en `function.go`:** conectar cualquier dependencia nueva únicamente dentro de `getContainer()` (`sync.Once`).
6. **Actualizar contrato y validar:** reflejar cambios HTTP en `api/openapi.yaml` y ejecutar `make validate`.

## Patrón de implementación
```text
internal/
├── domain/          # Entidades puras, FSM y errores centinela
├── application/     # Puertos ligeros + casos de uso deterministas
└── adapter/
    ├── in/          # http (Chi), cloudevent (Pub/Sub) u oidc (Tasks/Cron)
    └── out/         # persistence/firestore.go + persistence/memory.go
```

## Decisiones y anti-patrones
- **NO** importar `internal/adapter` ni `pkg-<producto>-core/platform` dentro de `internal/domain` o `internal/application`.
- **NO** subir lógica de negocio de la función hacia `pkg-<producto>-core`.
- **NO** omitir `memory.go`; las pruebas deben ejecutarse offline sin credenciales GCP.

## Verificación / Definition of Done
- `make test` pasa con `-race -count=1`.
- `make test-arch` imprime `[ARCH-OK]`.
- `make validate` finaliza 100% en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Entidades, puertos, casos de uso y adaptadores añadidos.
2. Paridad Firestore vs In-Memory implementada.
3. Evidencia exacta de `make validate`.
