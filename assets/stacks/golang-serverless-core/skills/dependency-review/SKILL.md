---
name: dependency-review
description: Audita go.mod y go.sum del núcleo compartido Go serverless validando Go 1.27, ausencia de drivers SQL, vulnerabilidades con govulncheck e impacto transitivo sobre las funciones consumidoras.
---

# Dependency Review — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar al agregar, actualizar o eliminar dependencias en `go.mod` del núcleo compartido `pkg-*-core`, ya que cualquier dependencia nueva se propaga transitivamente a todas las Cloud Run Functions consumidoras.

## Inspección obligatoria
Inspecciona antes de aprobar cambios en dependencias:
1. `go.mod` y `go.sum`: versión de Go (`1.27+`), dependencias directas e indirectas y ausencia de `replace` temporales.
2. `contracts/**`: confirmar que `contracts/` mantiene cero dependencias externas de infraestructura.
3. `scripts/check-architecture.py`: lista de imports prohibidos (drivers SQL/ORM, transporte en `contracts/`).
4. `.gitlab-ci.yml` o `Makefile`: pasos de verificación y caché de módulos.

## Procedimiento ejecutable
1. **Justificar el impacto transversal:** validar que la dependencia nueva sea indispensable en el núcleo compartido y no corresponda únicamente a una función específica (`fn-*`).
2. **Verificar política cero SQL y versión Go:** confirmar que `go.mod` declara `go 1.27` (o superior) y no introduce `database/sql`, `pgx`, `sqlx` ni `gorm`.
3. **Ejecutar auditoría de vulnerabilidades:** correr `govulncheck ./...` (o `stack.py auditar`) y confirmar cero vulnerabilidades conocidas alcanzables.
4. **Verificar higiene de módulo y pureza transitiva:** correr `go mod tidy`, `go vet ./...`, `go test -race -count=1 ./...` y `python3 scripts/check-architecture.py`.
5. **Evaluar compatibilidad SemVer con consumidores:** documentar si el cambio requiere bump minor/major de `pkg-*-core` y actualización de `go.mod` en las funciones `fn-*`.

## Patrón de implementación
```bash
go mod tidy
govulncheck ./...
go vet ./...
go test -race -count=1 ./...
python3 scripts/check-architecture.py
```

## Decisiones y anti-patrones
- **NO** agregar SDKs pesados al núcleo compartido cuando solo los usa una función aislada.
- **NO** dejar directivas `replace` locales en commits de producción ni introducir drivers SQL.
- **NO** ignorar alertas de `govulncheck` en dependencias directas o transitivas.

## Verificación / Definition of Done
- `go.mod` y `go.sum` limpios tras `go mod tidy`.
- `govulncheck ./...` sin vulnerabilidades altas/críticas.
- `python3 scripts/check-architecture.py` y `go test -race -count=1 ./...` en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Dependencias añadidas, actualizadas o retiradas con su justificación.
2. Resultado de `govulncheck ./...` y `check-architecture.py`.
3. Impacto SemVer sobre las Cloud Run Functions consumidoras.
