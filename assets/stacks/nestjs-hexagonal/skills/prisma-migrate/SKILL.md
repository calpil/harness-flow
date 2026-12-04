---
name: prisma-migrate
description: Create and maintain PostgreSQL schema migrations in this CALPIL NestJS template using Prisma Migrate as the single schema owner.
---

# Prisma Migrate

Follow `AGENTS.md` first.

This skill governs PostgreSQL schema evolution for this repository.

## Objetivo y activación

### Use this skill when

Apply this skill whenever a change:

- creates or drops a table;
- adds, removes or alters a column;
- adds or changes indexes;
- adds or changes constraints;
- adds or changes PostgreSQL enums/types;
- changes defaults required at database level;
- requires data backfill tightly coupled to schema evolution.

### Do not use this skill for

Do not use this skill for changes that are purely:

- domain logic with no schema impact;
- application orchestration;
- HTTP contract/DTO updates with no persistence schema changes;
- in-memory testing setup.

## Inspección obligatoria

Before authoring a migration, inspect the files that own schema evolution.

### Repository paths

- Prisma schema: `prisma/schema.prisma`.
- Prisma migrations: `prisma/migrations`.
- Migration startup runner: `src/platform/database/migration-runner.ts`.
- Shared DB config: `src/platform/database/database.config.ts`.
- CLI wrapper: `scripts/db/run-prisma-migrate.mjs`.

## Procedimiento ejecutable

1. Confirm the change has schema impact and read `prisma/schema.prisma` and the latest entries in `prisma/migrations`.
2. Edit `prisma/schema.prisma` with the smallest schema change required.
3. Create a new migration with a descriptive name: `npm run migrate:dev -- --name <migration-name>`.
4. Review the generated SQL: deterministic, no edits to already applied migrations, and the backfill included when it is coupled to the schema change.
5. Apply and check it: `npm run migrate:deploy`, then `npm run migrate:status`.
6. Run `npm run architecture` and the related tests; broaden to lint/build/test for cross-boundary or release-sensitive changes.

## Patrón de implementación

### Migration authoring rules

- Use descriptive names (`create-users`, `add-work-item-priority-index`).
- Do not edit already applied migrations.
- For follow-up changes, create a new migration.
- Keep SQL deterministic and idempotent for deployment workflows.

Workflow:

```bash
npm run migrate:dev -- --name <migration-name>
npm run migrate:deploy
```

### Commands

Use repository scripts:

```bash
npm run migrate:dev -- --name add-new-column
npm run migrate:deploy
npm run migrate:status
```

### Startup and runtime behavior

- Migrations run before Nest bootstrap.
- If migration fails, app must not start.
- Do not log passwords, full connection strings with credentials, tokens or secrets.

## Decisiones y anti-patrones

### Non-negotiable ownership rule

- Prisma Migrate is the only owner of PostgreSQL DDL.
- Prisma Client is runtime persistence only.
- Never use `prisma db push` as replacement for versioned migrations.
- Never reintroduce legacy ORM migration flows (`runMigrations`, `migration:run`, `migration:generate`, `schema:sync`).

## Verificación / Definition of Done

### Testing and validation

Run focused validation first:

1. migration command/status relevant to the change;
2. related tests (domain/application/controller as applicable);
3. architecture gate for schema ownership guardrails:

```bash
npm run architecture
```

4. broaden to lint/build/test as needed for cross-boundary or release-sensitive changes.

When tests do not require a real database, set:

- `DB_MIGRATIONS_ENABLED=false`

Do not weaken schema ownership rules to make tests pass.

### Definition of done

A schema change is complete only when:

- a new migration exists in `prisma/migrations`;
- migration naming is descriptive;
- startup semantics remain `MIGRATE -> NEST -> READY`;
- Prisma migration flow remains `migrate deploy` before Nest startup;
- architecture checks pass;
- relevant tests/build are green.

## Contrato de entrega del agente

The agent's final message must report:

1. Migration name and the schema change it applies.
2. Result of `npm run migrate:status` and whether the change is backward compatible.
3. Files changed, grouped by layer (`domain`, `application`, `adapter/in`, `adapter/out`, module wiring).
4. Commands actually run and their result, including `npm run architecture` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
