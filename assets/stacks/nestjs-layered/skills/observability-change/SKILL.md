---
name: observability-change
description: Add or modify backend logging, correlation, health, metrics or tracing in this CALPIL NestJS service.
---

# Observability Change

Follow `AGENTS.md`. Every telemetry change should answer an operational question; avoid telemetry for telemetry's sake.

## Objetivo y activación

Use when adding or modifying backend logging, correlation, health, metrics or tracing. Every change answers an operational question; not for adding telemetry without one.

## Inspección obligatoria

### Start with the question

Identify what an operator needs to know: request tracing, dependency latency/failure, readiness, business-operation failure rate, queue/backlog, etc. Choose the smallest signal that answers it.

## Procedimiento ejecutable

1. Identify the operational question the signal must answer.
2. Inspect the existing structured logger, correlation, health and telemetry mechanisms before adding anything.
3. Choose the smallest signal (log event, health check, metric or span) that answers the question.
4. Implement it through the approved platform mechanism, preserving correlation/request context.
5. Check that no token, secret, credential, authorization header or unnecessary personal data is emitted, and that metric labels are low-cardinality.
6. Add focused tests for the changed health behavior, correlation propagation or redaction rule.
7. Run the affected tests and report what was validated.

## Patrón de implementación

### Health

- Liveness proves the process can run and stays independent of downstream dependencies.
- Readiness may check dependencies required to serve traffic, with bounded timeouts.
- Keep health contracts stable for Kubernetes/platform probes.

### Metrics/tracing

Add metrics or spans only for a concrete SLO, capacity or diagnostic question. Avoid high-cardinality labels such as user IDs, request bodies or arbitrary URLs. Bound external dependency timeouts/retries and ensure tracing does not leak sensitive payloads.

## Decisiones y anti-patrones

- No telemetry for telemetry's sake: a signal without an operational question is not added.

### Logging

- Use the approved structured logger/platform mechanism; no production `console.log` scatter.
- Preserve correlation/request context across supported boundaries.
- Log stable event names/fields rather than prose-only messages where possible.
- Never log access tokens, secrets, credentials, authorization headers or unnecessary personal data.
- Expected business failures (semantic exceptions thrown by a service) are not automatically error-level incidents.

## Verificación / Definition of Done

Test stable behavior/configuration boundaries, not the internals of a logging SDK. Health behavior, correlation propagation and redaction rules should have focused tests when changed.

## Contrato de entrega del agente

The agent's final message must report:

1. Operational question answered and the signal added or changed.
2. Evidence that no sensitive data is emitted by the new signal.
3. Files changed, grouped by feature module and layer (`*.controller.ts`, `*.service.ts`, `*.entity.ts` + migration, `*.dto.ts`, `*.module.ts` wiring, `src/platform/`).
4. Commands actually run and their result, including `python3 scripts/check-architecture.py` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
