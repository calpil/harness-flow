---
name: dependency-review
description: Evaluate, add, remove or update an npm dependency in this CALPIL NestJS backend.
---

# Dependency Review

Follow `AGENTS.md`. Dependencies are an architecture and supply-chain decision, not just a package.json edit.

## Objetivo y activación

Use to evaluate, add, remove or update an npm dependency. Not for bundling unrelated upgrades or refreshing the whole lockfile.

## Inspección obligatoria

### Before adding

State the concrete capability missing today. Check whether Node 24, NestJS, an existing package or an approved platform capability already solves it. Prefer no new dependency when the local implementation is small, obvious and safer.

## Procedimiento ejecutable

1. State the concrete capability missing today and the code that needs it.
2. Check whether Node 24, NestJS, an existing package or an approved platform capability already solves it.
3. Evaluate the candidate against the criteria in *Evaluate*.
4. Make the smallest change in `package.json`, in the correct runtime or dev section.
5. Update the lockfile intentionally; do not mass-refresh it.
6. Run the relevant tests/build and verify a clean `npm ci` path when practical.
7. Report security or compatibility failures instead of suppressing them.

## Patrón de implementación

### Evaluate

- exact use and owning boundary;
- runtime vs dev-only placement;
- Node 24 / NestJS / TypeScript compatibility;
- maintenance/release posture and known security concerns from available project tooling;
- transitive/runtime footprint;
- licensing/organizational policy when relevant;
- whether it leaks vendor types into controller DTOs or into service signatures that other feature modules consume;
- whether it duplicates an existing capability;
- lockfile/install reproducibility.

## Decisiones y anti-patrones

### Change rules

Make the smallest dependency change. Do not bundle unrelated upgrades or mass-refresh the lockfile. Never add a package solely to avoid writing a few clear lines of code or tests. Do not install global tools as part of repository behavior.

## Verificación / Definition of Done

After changing dependencies, update the lockfile intentionally, run the relevant tests/build and verify a clean `npm ci` path when practical. Security or compatibility failures are reported; do not suppress them to land the package.

## Contrato de entrega del agente

The agent's final message must report:

1. Dependency and version added, removed or updated, and the capability that justifies it.
2. Result of the evaluation: compatibility, maintenance, security, license and footprint.
3. Files changed, grouped by feature module and layer (`*.controller.ts`, `*.service.ts`, `*.entity.ts` + migration, `*.dto.ts`, `*.module.ts` wiring, `src/platform/`).
4. Commands actually run and their result, including `python3 scripts/check-architecture.py` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
