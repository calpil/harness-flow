---
name: security-review
description: Review a scoped security concern in this CALPIL NestJS web backend, including identity, authorization, input, secrets, persistence and disclosure boundaries.
---

# Security Review

Follow `AGENTS.md`. Scope the attack surface and trust boundaries first; report evidence rather than generic checklist findings.

## Objetivo y activación

Use to review a scoped security concern: identity, authorization, input, secrets, persistence or disclosure boundaries. It is a review: report evidence, not a generic checklist, and do not change code unless asked.

## Inspección obligatoria

### Review as applicable

- server-side access-token/session validation and trust boundaries;
- issuer/audience/expiry handling through the approved identity mechanism;
- explicit authorization for protected operations and resource ownership;
- path/query/body validation, unknown-field behavior and mass assignment;
- secret/token/credential handling and configuration injection;
- logs/errors for sensitive-data or stack/internal disclosure;
- CORS, cookie/session/CSRF behavior for BFF scenarios;
- parameterized database access and injection risk;
- outbound URL/input handling and SSRF-like trust issues when external calls are user-influenced;
- file upload/content handling when present;
- dependency risk relevant to the requested scope;
- security negative-path tests.

## Procedimiento ejecutable

1. Scope the attack surface and the trust boundaries of the requested change.
2. Select the items of *Review as applicable* that the scope actually touches.
3. Trace each selected item through the code and collect file/symbol evidence.
4. Check that security negative-path tests exist for the protected operations in scope.
5. Separate confirmed issues from hypotheses that need environment or platform verification.
6. Write each finding with evidence, affected boundary, realistic impact, smallest remediation and the test that prevents regression.

## Patrón de implementación

```text
Finding: <title>
Evidence: <file/symbol>
Affected boundary: <identity | authorization | input | secrets | persistence | disclosure>
Impact: <realistic impact>
Smallest remediation: <change>
Regression test: <test needed>
Status: confirmed | hypothesis (needs environment/platform verification)
```

## Decisiones y anti-patrones

### Rules

Never invent Entra tenant/client IDs, roles, scopes, groups, secrets or Key Vault names. Do not treat authentication as authorization. Do not weaken a security gate or validation rule to make tests/build pass. Avoid logging sensitive payloads as proof.

## Verificación / Definition of Done

- Every item of the review list that applies to the scope was checked or reported as not verifiable.
- Each finding has evidence; none is a generic checklist entry.
- No secret, token or sensitive payload was printed or logged as proof.
- No security gate or validation rule was weakened.

## Contrato de entrega del agente

For each finding: evidence, affected boundary, realistic impact, smallest remediation and test needed to prevent regression. Separate confirmed issues from hypotheses requiring environment/platform verification.
