---
name: add-api-endpoint
description: Add or modify a REST endpoint in a CALPIL NestJS Layered service (controller -> service -> TypeORM repository), including HTTP DTOs, validation, response mapping, errors and endpoint tests.
---

# Add API Endpoint

Follow `AGENTS.md`. Treat the endpoint as a transport contract over its feature service (`<recurso>.service.ts`), not as the place to implement business behavior.

## Objetivo y activación

Use when adding or modifying a REST endpoint: HTTP DTOs, input validation, response mapping, error mapping and endpoint tests. Business behavior belongs in the feature service (`add-feature`), not in this skill.

## Inspección obligatoria

### Contract first

Before editing the controller, identify:

- HTTP method and versioned path;
- path/query/body fields and validation constraints;
- success status and response shape;
- pagination semantics when applicable;
- authorization requirement;
- expected service errors (`NotFoundException`, `ConflictException`, `UnprocessableEntityException`) and their Problem Details mapping;
- idempotency expectations for commands when relevant.

Preserve an existing public contract unless the request explicitly changes it.

## Procedimiento ejecutable

Layered boundary: the controller only validates/transforms DTOs and calls its `*.service.ts`. It must never import `typeorm`, `@nestjs/typeorm`, `*.entity` or `*.repository`, use `@InjectRepository` or call external SDKs directly (`scripts/check-architecture.py` blocks it).

1. Inspect the nearest endpoint in `src/<feature>/` and the service method it calls.
2. Reuse an existing service method when it already represents the behavior. Do not push orchestration into the controller.
3. Keep request DTOs transport-only and validate untrusted path/query/body input.
4. Use the repository's shared global app configuration; do not add endpoint-local validation conventions that conflict with it.
5. Map service results explicitly to stable response DTOs (`<recurso>.dto.ts`). Never return TypeORM entities.
6. Keep controllers thin: translate request -> invoke one service method -> map response.
7. Route errors through the shared Problem Details mechanism. Do not catch broad exceptions in controllers to manufacture `200`/custom error payloads.
8. Keep collection reads bounded. Do not add unbounded `findAll` HTTP endpoints.

## Patrón de implementación

```text
request DTO (<recurso>.dto.ts, class-validator)
  -> controller (<recurso>.controller.ts): translate request, invoke ONE service method
  -> service (<recurso>.service.ts): business rules + Repository<Entity> (TypeORM)
  -> explicit response DTO (never a TypeORM entity)
errors -> shared Problem Details mechanism
```

### Tests

Use `INestApplication` + `supertest` and the same shared app configuration as production. Test the representative success path and applicable invalid UUID/query/body, unknown fields, unauthorized/forbidden, not-found, conflict or invariant-error mappings. Override the feature service provider with a typed fake, not controller internals.

## Decisiones y anti-patrones

### Security

- Authentication extraction belongs in guards under `src/platform/`, applied at the controller.
- Authorization must be explicit when required; authentication alone is not authorization.
- Never trust identity/role fields supplied in request bodies when they should come from the authenticated principal.
- Do not expose secrets, internal exception details or unnecessary personal data in responses/errors.

## Verificación / Definition of Done

Apply `swagger-contract skill (.agents/skills/swagger-contract/ o .claude/skills/swagger-contract/)` before considering the endpoint complete.

The endpoint has an explicit contract, thin controller, validated input, explicit response mapping, shared error behavior, required authz, focused HTTP tests, updated OpenAPI contract checks and green focused validation. When the change touches controllers, services, entities or module composition, run `python3 scripts/check-architecture.py` and treat any violation as blocking.

## Contrato de entrega del agente

The agent's final message must report:

1. HTTP method, versioned path and the contract fields added or changed.
2. Result of the OpenAPI contract check (`swagger-contract`).
3. Files changed, grouped by feature module and layer (`*.controller.ts`, `*.service.ts`, `*.entity.ts` + migration, `*.dto.ts`, `*.module.ts` wiring, `src/platform/`).
4. Commands actually run and their result, including `python3 scripts/check-architecture.py` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
