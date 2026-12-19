---
name: add-auth-authorization
description: Add or modify authentication or authorization for a CALPIL NestJS Layered API using corporate identity boundaries.
---

# Add Authentication / Authorization

Follow `AGENTS.md`. First identify the trust boundary; do not start by adding guards/decorators blindly.

## Objetivo y activación

Use when adding or modifying authentication or authorization for an API or BFF that relies on corporate identity. Start from the trust boundary; do not use it to add guards or decorators to an endpoint whose access rule has not been defined.

## Inspección obligatoria

### Choose the model

- Bearer-token API: backend validates an access token intended for this API.
- Server-side BFF/session: browser talks to the trusted server boundary and backend secrets/tokens remain server-side.

Do not accidentally mix SPA/browser token handling with a BFF session model.

## Procedimiento ejecutable

### Authentication

Layered boundary: token/session parsing and framework guards live in `src/platform/` (guards, decorators) and are applied at the controller. Translate verified identity into a small principal value passed to the service. Services and entities must not depend on Nest guards, HTTP request objects or raw Entra token claims.

1. Reuse the established Microsoft Entra ID/platform integration when corporate identity is required.
2. Validate issuer/audience/signature/expiry according to the chosen platform mechanism.
3. Convert verified identity into the minimum principal needed by the service.
4. Keep raw tokens/claims mechanics in `src/platform/` and at the controller boundary.
5. Never invent tenant IDs, app registrations, client IDs, roles, scopes, groups, secrets or Key Vault names.

## Patrón de implementación

### Authorization

Authentication is not permission. Make authorization explicit using the rule required by the operation: scope, app role, group-derived role, resource ownership or a business policy in the service. Keep business/resource authorization close to the protected operation rather than scattering it across controllers.

## Decisiones y anti-patrones

### Security rules

- No client secret/privileged token in browser/mobile code.
- Do not log tokens, authorization headers or unnecessary claims.
- Fail closed for missing/invalid identity and insufficient authorization.
- Avoid trusting identity or role values supplied by request bodies/headers outside the verified identity mechanism.
- Preserve least privilege; do not broaden permissions just to make integration easier.

## Verificación / Definition of Done

Prove the authorized success path and applicable missing token, invalid token/identity, missing scope/role and forbidden-resource cases. Unit-test business authorization rules separately from token parsing when those are distinct concerns.

When the change touches controllers, platform auth plumbing, services or module wiring, run `python3 scripts/check-architecture.py` and treat any violation as blocking.

## Contrato de entrega del agente

The agent's final message must report:

1. Trust model chosen (bearer-token API or server-side BFF/session) and why.
2. Authorization rule applied to each protected operation (scope, role, ownership or business policy).
3. Files changed, grouped by feature module and layer (`*.controller.ts`, `*.service.ts`, `*.entity.ts` + migration, `*.dto.ts`, `*.module.ts` wiring, `src/platform/`).
4. Commands actually run and their result, including `python3 scripts/check-architecture.py` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
