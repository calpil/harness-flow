---
name: architecture-review
description: Audita límites hexagonales ligeros en polyrepo, no-monolitismo de pkg-<producto>-core, dependencias transitivas, estructura Terraform y sincronía de gobernanza IA.
---

# Architecture Review — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar al revisar pull/merge requests, antes de introducir nuevas funciones o colecciones, o al auditar si el código mantiene el diseño Hexagonal Ligero Polyrepo con núcleo compartido sin degradación arquitectónica.

## Inspección obligatoria
Inspeccionar antes de emitir el veredicto:
1. `AGENTS.md`: invariantes arquitectónicas no negociables.
2. `scripts/check-architecture.py`: reglas automatizadas de pureza y aislamiento directo/transitivo.
3. `services/pkg-<producto>-core/README.md`: alcance permitido del núcleo compartido.
4. `docs/ARQUITECTURA-SERVERLESS.md`: mapa oficial de funciones, eventos y colecciones.

## Procedimiento ejecutable
1. **Ejecutar el validador automático:** correr `python3 scripts/check-architecture.py` para verificar pureza directa y transitiva (`go list`) en `contracts/`, `internal/domain/` e `internal/application/`.
2. **Auditar el núcleo compartido (`pkg-<producto>-core`):** comprobar que ninguna regla de negocio propia de un caso de uso fue movida al núcleo compartido; solo `contracts/`, `platform/` y `adapters/` genéricos están permitidos.
3. **Auditar Composition Roots (`function.go`):** verificar que las variables de entorno, clientes GCP y cableado ocurran únicamente en `function.go` dentro de `sync.Once`.
4. **Auditar acoplamiento entre funciones:** confirmar que las funciones `fn-*` NO importan código de otra `fn-*`; la comunicación es estrictamente vía HTTP/ALB, Pub/Sub (`contracts/`) o Cloud Tasks.
5. **Auditar alineación IaC vs Código:** verificar que cada `fn-*` tiene su `module` en `infra/stacks/workload/functions.tf`, SA dedicada en `iam.tf`, y `cloudbuild.yaml` / `.gitlab-ci.yml`.
6. **Auditar gobernanza IA Tier 1:** ejecutar `make test-skills` y confirmar paridad exacta entre `.agents/`, `.claude/` y `.gemini/`.

## Patrón de implementación
```text
Dependencias permitidas en cada fn-*:
  function.go (Composition Root)
      ├── internal/adapter/in   ──► internal/application ──► internal/domain
      └── internal/adapter/out  ──► internal/application ──► internal/domain
                                          └──► pkg-<producto>-core/contracts (puro)
```

## Decisiones y anti-patrones
- **NO** aceptar dependencias transitivas ocultas (ej. un helper de `platform/` importado en `application/` que arrastre `net/http`).
- **NO** importar paquetes de otra función `fn-*` en `go.mod`.
- **NO** omitir pruebas de arquitectura para "destrabar" un PR.

## Verificación / Definition of Done
- `python3 scripts/check-architecture.py` imprime `[ARCH-OK]`.
- `make test-skills` valida 9/9 skills en `.agents`, `.claude` y `.gemini`.
- Cero hallazgos críticos de acoplamiento entre capas o funciones.

## Contrato de entrega del agente
El agente debe reportar:
1. Resumen de cumplimiento por capa (`pkg-<producto>-core`, `fn-*`, `infra`, `frontend`).
2. Lista de hallazgos clasificados por severidad (Alta / Media / Baja) con archivo y corrección propuesta.
3. Evidencia de `make test-arch` y `make test-skills`.
