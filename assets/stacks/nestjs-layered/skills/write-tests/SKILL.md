---
name: write-tests
description: Design, add or repair tests for service, controller (HTTP), TypeORM persistence or end-to-end behavior in a CALPIL NestJS Layered service.
---

# Write Tests

Follow `AGENTS.md`. Treat tests as executable behavioral contracts, not as a coverage exercise.

## Objetivo y activación

Use to design, add or repair tests for service, HTTP, persistence or end-to-end behavior. Tests are executable behavioral contracts; not for raising coverage with assertions that prove nothing.

## Inspección obligatoria

### Start from the behavior

Before writing a test, identify:

- the behavior or defect being proved;
- the owning boundary: service, HTTP (controller), persistence (TypeORM/PostgreSQL), integration or e2e;
- the observable result;
- the meaningful failure modes;
- the lowest-cost test that can prove those facts.

Do not start by mocking classes or copying an existing spec. If the requested behavior is already fully proven by an existing test, extend it only when the new case adds information.

For bug fixes, reproduce the defect with a failing regression test first when practical, then make the smallest production change that makes it pass.

## Procedimiento ejecutable

1. Identify the behavior or defect, its owning boundary and its observable result.
2. Choose the test boundary that proves it at the lowest cost.
3. Select the minimum cases that distinguish one business or contract rule from another.
4. Write the tests following the design rules, the mocking policy and the assertion guidance below.
5. Run the validation workflow progressively and report what could not be run.

### Choose the correct test boundary

Tests follow the layers `controller -> service -> TypeORM repository` rather than bypass them. A test that needs a controller to reach TypeORM directly is evidence of a layering problem, not a reason to weaken the architecture. HTTP tests override the feature service provider; service tests fake `Repository<Entity>`; persistence tests exercise TypeORM against PostgreSQL.

#### Service unit test
Use for business rules, invariants, state transitions and deterministic behavior inside `<recurso>.service.ts`.

- Instantiate the service with a typed fake `Repository<Entity>` (`getRepositoryToken(Entity)` when the Nest testing module is needed).
- Do not mock the service under test.
- Prove allowed behavior and prohibited behavior.
- Assert the semantic exception type (`NotFoundException`, `ConflictException`, `UnprocessableEntityException`); do not assert only `toThrow()` if the error contract matters.
- Include idempotency/boundary values and optimistic-concurrency (`@VersionColumn`) conflicts where they are part of the rule.

#### DTO and entity unit test
Use for class-validator rules in `<recurso>.dto.ts` and pure helper methods of an entity.

- Validate DTOs directly with `class-transformer` + `class-validator`; no database and no HTTP server.
- Prove accepted and rejected inputs, including unknown fields when the global contract forbids them.
- Do not mock the DTO or entity under test.
- Keep entity helpers free of repository calls; persistence behavior belongs to persistence tests.
- Cover only rules that the HTTP or service tests do not already prove more cheaply.

#### HTTP/API test
Use for routing, request validation, transport mapping, authorization boundary, status code, headers and Problem Details.

- Use Nest testing utilities plus `supertest` against an `INestApplication`.
- Configure the test application through the same shared app configuration used by production bootstrap. Do not hand-create a weaker ValidationPipe/filter setup.
- Override the feature service provider with a typed fake, not the controller internals.
- Exercise the real route including the global `/api/v1` prefix when applicable.
- Assert status plus the stable response fields that are part of the API contract.
- Test validation for path/query/body, including unknown fields when the global contract forbids them.
- Test relevant `401`, `403`, `404`, `409`, `422` or other Problem Details mappings when the endpoint can produce them.
- Do not snapshot entire error payloads if a few stable contract fields prove the behavior better.
- If the change affects the public HTTP contract, include/adjust OpenAPI contract verification (for example via `npm run openapi:check` or focused structural OpenAPI tests) in the same change.

#### Persistence integration test
Use when correctness depends on PostgreSQL/TypeORM behavior: entity mappings, SQL semantics, constraints, transactions, locking, migrations or query shape.

- Exercise the real TypeORM repository and migrations against PostgreSQL using the repository's existing integration-test harness.
- Do not replace PostgreSQL with SQLite when PostgreSQL semantics are material.
- Do not mock TypeORM in a test whose purpose is to prove an entity mapping or query.
- Isolate test data and clean it deterministically.
- Prove both mapping directions when custom mapping exists.
- Include relevant uniqueness/foreign-key/transaction rollback behavior.
- Never point automated tests at shared `sb`, `np` or production databases.
- Do not add Testcontainers or another infrastructure dependency unless the repository/platform has chosen that pattern or the user explicitly requests it.

#### End-to-end test
Use sparingly for behavior that genuinely crosses runtime boundaries and is not already proven more cheaply.

- Prefer a small set of critical journeys over duplicating every unit/API case.
- Use real module wiring for the behavior being proven.
- Keep external systems controlled through approved test doubles or dedicated test dependencies.
- Never use e2e as a substitute for missing service tests.

### Minimum case selection

For changed behavior, consider this matrix and include only applicable cases:

1. one representative success path;
2. boundary values and state transitions;
3. invalid/malformed input;
4. missing resource;
5. conflict/invariant violation;
6. missing identity and forbidden identity for protected operations;
7. outbound dependency failure only when the service owns a defined response to it;
8. regression case for the bug being fixed.

Do not mechanically test every permutation. Prefer cases that distinguish one business or contract rule from another.

### Validation workflow

Run progressively:

1. the single changed spec/test name;
2. the related spec file;
3. the affected boundary/feature test set;
4. if the testing task also changes architecture-relevant production files (dependencies, modules, services, entities, migrations or controllers), run `python3 scripts/check-architecture.py` before finalizing;
5. `npm run validate` only for cross-cutting/final-gate work or when requested.

Typical commands:

```bash
npm test -- test/work-item.service.spec.ts
npm test -- test/work-item.controller.spec.ts -t "rejects unknown fields"
npm run validate
```

If a required integration dependency is unavailable, do not silently replace it with a weaker test. Report what could be run and the exact command/environment needed to complete validation.

## Patrón de implementación

### Test design rules

- Use Arrange / Act / Assert structure, visually separated when the test is non-trivial.
- Name tests after behavior: `rejects TODO -> DONE`, not `test changeStatus`.
- Keep one primary reason to fail per test.
- Prefer typed fixture builders/factories once setup becomes repetitive; do not create a generic testing framework for two tests.
- Keep tests deterministic. Do not depend on wall-clock timing, test order, random data or network availability.
- For time-sensitive behavior, inject/control time if the production design supports it; otherwise assert ranges/relative behavior rather than sleeping.
- For generated IDs, assert contract/shape or use rehydrated fixed objects when the exact ID is not the behavior.
- Always `await` async expectations. Do not leave unresolved promises or fire-and-forget calls.
- Restore fake timers/spies/environment mutations in teardown.
- Never log secrets, access tokens or real credentials in fixtures.
- Avoid `any` in test doubles where the real type (`Repository<Entity>`, the service class) is available.
- Prefer explicit objects over giant fixtures containing irrelevant fields.

### Assertions and contracts

Assert the smallest stable surface that proves the behavior.

- Service: resulting state, returned value, semantic exception type and meaningful repository calls/arguments.
- DTO: accepted/rejected input and the validation messages that are part of the contract.
- HTTP: status, response contract, relevant headers, Problem Details fields.
- Persistence: persisted/reloaded state, query semantics, constraints/transaction outcome.

Do not couple tests to private methods, local variable names, Nest implementation internals, SQL generated text or incidental call ordering unless that ordering is itself required behavior.

Coverage percentage is a signal, not the goal. Never add meaningless assertions or tests only to raise coverage.

## Decisiones y anti-patrones

### Mocking policy

Mock only at a boundary that the test intentionally does not exercise.

Good examples:

- service test -> fake `Repository<Entity>` (via `getRepositoryToken`);
- HTTP test -> fake feature service provider;
- external API adapter test -> stub the external HTTP client boundary.

Bad examples:

- mocking the service under test in a service test;
- mocking `ValidationPipe` in an HTTP contract test;
- mocking TypeORM in a PostgreSQL mapping test;
- mocking so many collaborators that no production behavior remains.

Prefer a small in-memory fake when stateful behavior makes assertions clearer than a collection of `jest.fn()` calls. Use `jest.fn()` when call/argument verification itself is meaningful and simple.

## Verificación / Definition of Done

A testing task is complete when:

- the intended behavior is proven at the correct boundary;
- meaningful negative/regression paths are covered;
- the test would fail for the defect or contract break it is intended to catch;
- the test does not depend on implementation details unnecessarily;
- focused validation passes;
- no unrelated production refactor or new dependency was introduced just to make testing convenient.

## Contrato de entrega del agente

The agent's final message must report:

1. Behavior proven and the boundary where each test lives.
2. Negative and regression cases covered.
3. Files changed, grouped by feature module and layer (`*.controller.ts`, `*.service.ts`, `*.entity.ts` + migration, `*.dto.ts`, `*.module.ts` wiring, `src/platform/`).
4. Commands actually run and their result, including `python3 scripts/check-architecture.py` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
