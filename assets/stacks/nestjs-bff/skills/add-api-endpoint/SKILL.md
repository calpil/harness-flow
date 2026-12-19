---
name: add-api-endpoint
description: Add or modify a REST endpoint in this CALPIL NestJS backend, including HTTP DTOs, validation, response mapping, errors and endpoint tests.
---

# Add API Endpoint

Follow `AGENTS.md`. Treat the endpoint as a transport contract over an application use case, not as the place to implement business behavior.

## Objetivo y activación

Use when adding or modifying a REST endpoint: HTTP DTOs, input validation, response mapping, error mapping and endpoint tests. Business behavior belongs in an application use case (`add-feature`), not in this skill.

## Inspección obligatoria

### Contract first

Before editing the controller, identify:

- HTTP method and versioned path;
- path/query/body fields and validation constraints;
- success status and response shape;
- pagination semantics when applicable;
- authorization requirement;
- expected domain/application errors and their Problem Details mapping;
- idempotency expectations for commands when relevant.

Preserve an existing public contract unless the request explicitly changes it.

## Procedimiento ejecutable

Hexagonal boundary: the controller is an **inbound adapter**. It may depend on an inbound application port/use-case contract, but it must never call `adapter/out`, Redis or persistence stores, downstream HTTP clients or external SDKs directly.

1. Inspect the nearest endpoint and existing use-case contract.
2. Reuse an existing use case when it already represents the behavior. Do not push orchestration into the controller.
3. Keep request DTOs transport-only and validate untrusted path/query/body input.
4. Use the repository's shared global app configuration; do not add endpoint-local validation conventions that conflict with it.
5. Map application/domain results explicitly to stable response DTOs/objects. Never return ORM entities.
6. Keep controllers thin: translate request -> invoke one use case -> map response.
7. Route errors through the shared Problem Details mechanism. Do not catch broad exceptions in controllers to manufacture `200`/custom error payloads.
8. Keep collection reads bounded. Do not add unbounded `findAll` HTTP endpoints.

## Patrón de implementación

```text
request DTO (transport-only, validated)
  -> controller (adapter/in): translate request, invoke ONE use case
  -> inbound application port / use case
  -> explicit response DTO (never an ORM entity)
errors -> shared Problem Details mechanism
```

### Tests

Use `INestApplication` + `supertest` and the same shared app configuration as production. Test the representative success path and applicable invalid UUID/query/body, unknown fields, unauthorized/forbidden, not-found, conflict or invariant-error mappings. Stub the inbound use-case port, not controller internals.

## Decisiones y anti-patrones

### Security

- Authentication extraction belongs at inbound/platform boundaries.
- Authorization must be explicit when required; authentication alone is not authorization.
- Never trust identity/role fields supplied in request bodies when they should come from the authenticated principal.
- Do not expose secrets, internal exception details or unnecessary personal data in responses/errors.

## Verificación / Definition of Done

Apply `swagger-contract skill (.agents/skills/swagger-contract/ o .claude/skills/swagger-contract/)` before considering the endpoint complete.

The endpoint has an explicit contract, thin controller, validated input, explicit response mapping, shared error behavior, required authz, focused HTTP tests, updated OpenAPI contract checks and green focused validation. When the change touches controllers, ports, adapters, use-case wiring or module composition, run `npm run architecture` and treat any violation as blocking.

## Contrato de entrega del agente

The agent's final message must report:

1. HTTP method, versioned path and the contract fields added or changed.
2. Result of the OpenAPI contract check (`swagger-contract`).
3. Files changed, grouped by layer (`domain`, `application`, `adapter/in`, `adapter/out`, module wiring).
4. Commands actually run and their result, including `npm run architecture` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
