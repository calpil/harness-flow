---
name: architecture-review
description: Audita límites arquitectónicos del núcleo compartido Go serverless verificando pureza de contracts/, carácter no monolítico, paridad inmemory y reglas Firestore server-authoritative.
---

# Architecture Review — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar al revisar cambios relevantes o Merge Requests en el módulo compartido `pkg-*-core` para asegurar que siga siendo transversal, no monolítico y libre de acoplamientos indebidos.

## Inspección obligatoria
Inspecciona antes de emitir veredicto:
1. `contracts/**`: pureza directa y transitiva (cero transporte, cero SDKs GCP, cero imports de `platform/` o `adapters/`).
2. `platform/**` y `adapters/**`: ausencia de lógica de negocio específica de una función y paridad con `adapters/inmemory/`.
3. `firestore.rules` y `firestore.indexes.json`: contrato server-authoritative y consistencia con colecciones.
4. `scripts/check-architecture.py` y `go.mod`: dependencias declaradas y reglas automatizadas.

## Procedimiento ejecutable
1. **Ejecutar el validador arquitectónico:** correr `python3 scripts/check-architecture.py` y verificar ausencia de errores o advertencias de partes no medidas.
2. **Auditar pureza de `contracts/`:** confirmar con `go list -deps ./contracts/...` que ningún paquete arrastra `net/http`, `chi`, SDKs GCP/Firebase ni drivers SQL.
3. **Detectar señales de monolito:** verificar que no existan `function.go`, `internal/domain/`, `internal/application/` ni reglas de negocio específicas de una sola vertical dentro del core.
4. **Revisar paridad `inmemory` y contratos SemVer:** comprobar que todo nuevo adaptador GCP tenga su doble en `adapters/inmemory/` y que no haya rupturas silenciosas en structs serializados.
5. **Verificar determinismo y pruebas:** ejecutar `go vet ./...` y `go test -race -count=1 ./...` comprobando ausencia de `time.Sleep` y cobertura en casos críticos.

## Patrón de implementación
```text
Checklist de revisión del núcleo compartido:
  [x] contracts/ 100% Go puro (directo + transitivo)
  [x] Sin function.go ni lógica de negocio de vertical
  [x] Cero drivers SQL/ORM en go.mod y código fuente
  [x] Paridad adapters/gcp <-> adapters/inmemory
  [x] firestore.rules server-authoritative (allow write: if false)
```

## Decisiones y anti-patrones
- **NO** aprobar la inclusión de lógica de dominio de una función dentro del núcleo compartido.
- **NO** aceptar cambios en `contracts/` que importen `platform/` o `adapters/`.
- **NO** dar por válida una revisión sin ejecutar `check-architecture.py` y `go test -race`.

## Verificación / Definition of Done
- `python3 scripts/check-architecture.py` termina en `[ARCH-OK]`.
- `go vet ./...` y `go test -race -count=1 ./...` pasan sin advertencias.
- Hallazgos arquitectónicos resueltos o clasificados con remediación concreta.

## Contrato de entrega del agente
El agente debe reportar:
1. Veredicto de cumplimiento por capa (`contracts`, `platform`, `adapters`, `firestore.rules`).
2. Lista de hallazgos bloqueantes/mayores con archivo y corrección sugerida.
3. Evidencia de `check-architecture.py` y `go test -race`.
