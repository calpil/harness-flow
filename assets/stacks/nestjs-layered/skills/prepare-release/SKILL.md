---
name: prepare-release
description: Run final release readiness checks for this CALPIL NestJS backend without deploying it.
---

# Prepare Release

Follow `AGENTS.md`. Use only for explicit release/final-gate work. This skill validates readiness; it does not deploy, tag, publish, commit or push unless separately requested.

## Objetivo y activación

Use only for explicit release or final-gate work. This skill validates readiness; it does not deploy, tag, publish, commit or push unless separately requested.

## Inspección obligatoria

Before running the gate, identify:

- the intended release scope;
- the capabilities and public contracts changed since the last release;
- the migrations included in the release;
- the repository-supported path to build the production artifact.

## Procedimiento ejecutable

1. Identify the intended release scope and changed capabilities/contracts.
2. Run `npm test`, `python3 scripts/check-architecture.py` (and `npm run validate` when the repository defines it) plus the required integration/e2e checks for the changed boundaries; any architecture-gate failure is a release blocker.
3. Verify `package-lock.json` consistency and reproducible dependency install.
4. Build the production artifact/image through the repository-supported path when available.
5. Check that no secrets, tokens, real `.env` values, debug logging or local-only switches are committed.
6. Confirm `synchronize` stays `false`, every entity change ships with its TypeORM migration in `src/platform/database/migrations/` (no pending migrations according to the TypeORM CLI `migration:show`) and production keeps `DB_SSL=true`.
7. Confirm public API changes are intentional/backward-compatible or have an explicit migration/version plan.
8. Confirm health endpoints, runtime configuration and workload metadata remain valid.
9. Treat SAST/SCA/image/deployment gates as authoritative; report failures rather than bypassing them.
10. Summarize blockers, warnings and evidence actually validated.

## Patrón de implementación

Report one line per gate:

```text
<gate> | PASS / FAIL / NOT RUN | command or evidence | note
```

`NOT RUN` names the platform or environment validation that is missing.

## Decisiones y anti-patrones

- Do not deploy, tag, publish, commit or push unless separately requested.
- SAST/SCA/image/deployment gates are authoritative: a failure is reported, never bypassed.
- An architecture-gate failure is a release blocker.
- `synchronize: true` is never used in any environment: schema changes ship as TypeORM migrations.

## Verificación / Definition of Done

- `npm test` and `python3 scripts/check-architecture.py` are green (and `npm run validate` when it exists).
- `package-lock.json` is consistent and the install is reproducible.
- Required migrations exist and no secret or local-only switch is committed.
- Blockers and warnings are listed with their evidence.

## Contrato de entrega del agente

Summarize blockers, warnings and the evidence actually validated, one line per gate.

Do not claim release readiness for checks that could not be run; identify the exact missing platform/environment validation.
