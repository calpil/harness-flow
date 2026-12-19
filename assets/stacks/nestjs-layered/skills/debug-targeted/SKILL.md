---
name: debug-targeted
description: Diagnose and fix a specific failing test, runtime exception, build failure or backend bug in this CALPIL NestJS repository.
---

# Debug Targeted

Follow `AGENTS.md`. Debug from evidence and keep the patch narrower than the investigation.

## Objetivo y activación

Use to diagnose and fix one specific failing test, runtime exception, build failure or backend bug. Not for refactoring or for exploring the repository without a concrete failure.

## Inspección obligatoria

Before patching, collect:

- the exact failing command or request and its full output;
- the first project frame in the error;
- the test that covers that code, if one exists;
- whether the failure is a code defect or an environment/configuration problem.

## Procedimiento ejecutable

1. Capture the exact failing command/request, error and first relevant project frame.
2. Reproduce with the smallest deterministic case available.
3. Classify the failure boundary: HTTP/bootstrap, controller, service, persistence (TypeORM entity, query or migration), external integration, configuration or delivery.
4. Maintain one primary hypothesis at a time and inspect only direct evidence needed to test it.
5. Find the earliest point where actual behavior diverges from expected behavior; fix the owner of that behavior.
6. Add a regression test that fails for the original defect when practical.
7. Rerun the reproduction first, then affected tests/build; broaden only if the fix crosses boundaries.

## Patrón de implementación

```text
reproduce (smallest deterministic case)
  -> one hypothesis at a time
  -> earliest point where actual != expected
  -> fix the owner of that behavior
  -> regression test
  -> rerun the reproduction, then affected tests/build
```

## Decisiones y anti-patrones

- Do not patch symptoms in a downstream layer when the root cause is upstream.
- Do not add retries/timeouts/null catches without understanding the failure mode.
- Do not weaken validation, authorization, type checks or security gates to make a failure disappear.
- Do not install tools or upgrade unrelated dependencies while debugging.
- Distinguish code defects from environment/configuration failures. Never invent missing Azure/Entra/DB values.
- For intermittent failures, look for shared mutable state, uncontrolled time/randomness, async races, DB isolation and external dependencies before adding sleeps.

## Verificación / Definition of Done

- The original reproduction now passes.
- A regression test fails without the fix, when practical.
- Affected tests and build are green.
- No validation, authorization, type check or security gate was weakened to make the failure disappear.

## Contrato de entrega del agente

Report the root cause, evidence, patch and validation actually performed.
