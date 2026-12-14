---
name: architecture-review
description: Audita límites hexagonales ligeros directos y transitivos, Composition Root en function.go, consumo limpio de pkg-<producto>-core y sincronía de gobernanza IA.
---

# Architecture Review — CALPIL Cloud Run Function Go Skill

## Objetivo y activación
Activar al revisar cambios relevantes o Merge Requests en el stack `fn-golang` o cualquier función `fn-*` derivada para garantizar cero degradación arquitectónica.

## Inspección obligatoria
Inspecciona antes de emitir observaciones:
1. `AGENTS.md`: contrato de capas y disciplina polyrepo.
2. `scripts/check-architecture.py`: validador automático de imports directos y transitivos (`go list`).
3. `function.go` y `go.mod`: cableado de dependencias y uso del núcleo compartido.

## Procedimiento ejecutable
1. **Ejecutar el validador automático:** correr `python3 scripts/check-architecture.py` verificando pureza de `internal/domain` y aislamiento directo/transitivo de `internal/application`.
2. **Revisar `function.go`:** comprobar que es el único Composition Root y que inicializa clientes pesados dentro de `sync.Once` para optimizar cold-start.
3. **Auditar frontera con `pkg-<producto>-core`:** verificar que `internal/domain` e `internal/application` solo importen `pkg-<producto>-core/contracts`, nunca `platform` ni `adapters`.
4. **Auditar desacoplamiento de adaptadores:** confirmar que `adapter/in/*` no importa `adapter/out/*` ni contiene reglas de negocio.
5. **Auditar gobernanza IA Tier 1:** ejecutar `make test-skills` y confirmar paridad exacta entre `.agents/`, `.claude/` y `.gemini/`.

## Patrón de implementación
```text
function.go (Composition Root)
 ├── internal/adapter/in/*  ──► internal/application ──► internal/domain
 └── internal/adapter/out/* ──► internal/application ──► internal/domain
```

## Decisiones y anti-patrones
- **NO** permitir imports de `net/http` o SDKs GCP en `domain` o `application`, ni siquiera transitivamente.
- **NO** importar otro repositorio `fn-*` desde `go.mod`.
- **NO** debilitar `check-architecture.py` para omitir infracciones.

## Verificación / Definition of Done
- `make test-arch` imprime `[ARCH-OK]`.
- `make test-skills` valida 9/9 skills en los 3 directorios.
- Cero violaciones críticas de capas.

## Contrato de entrega del agente
El agente debe reportar:
1. Resultado de auditoría por capa (`domain`, `application`, `adapter/in`, `adapter/out`, `function.go`).
2. Hallazgos priorizados con acción correctiva concreta.
3. Evidencia de `make test-arch` y `make test-skills`.
