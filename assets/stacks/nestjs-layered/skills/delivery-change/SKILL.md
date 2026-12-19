---
name: delivery-change
description: Modify Docker, Azure DevOps pipeline or CALPIL workload metadata for this NestJS backend.
---

# Delivery Change

Follow `AGENTS.md`. Delivery files are platform contracts; application repositories should consume shared platform capabilities rather than reimplement them.

## Objetivo y activación

Use when modifying Docker, the Azure DevOps pipeline or CALPIL workload metadata of this backend. Not for application code or for inventing platform values that the repository does not already define.

## Inspección obligatoria

### Before changing

Identify which concern owns the requested change: build, test/security gate, image creation, registry/promotion, deployment metadata, runtime configuration or environment wiring. Inspect the existing shared-template usage first.

## Procedimiento ejecutable

1. Identify which concern owns the change: build, test/security gate, image creation, registry/promotion, deployment metadata, runtime configuration or environment wiring.
2. Inspect the existing shared-template usage and the files that implement that concern.
3. Make the smallest change in the owning file, reusing approved CALPIL base images and shared Azure DevOps templates when they are available.
4. Keep environment configuration, secrets and credentials out of source and image layers.
5. Validate the changed YAML/Docker contract and the dependency install (`npm ci`) it relies on.
6. Run the application build/test surface needed to prove the change.
7. Report the platform-dependent checks that cannot run locally instead of replacing them with guessed values.

## Patrón de implementación

```text
npm ci (committed lockfile)
  -> test and security gates (SAST/SCA/dependency scanning)
  -> build ONE immutable OCI image
  -> promote the same artifact across environments
```

## Decisiones y anti-patrones

### Rules

- Target the repository-supported Node 24 runtime.
- Use `npm ci` with the committed lockfile.
- Prefer approved CALPIL base images and shared Azure DevOps templates when already available.
- Keep SAST/SCA/dependency scanning before build/promotion according to platform policy; never add a bypass by assumption.
- Build immutable OCI images. Keep runtime images minimal and non-root when the base/platform supports it.
- Do not bake environment configuration, secrets or credentials into source/image layers.
- Do not invent ACR, subscription, resource group, service connection, DNS, Key Vault, identity, namespace or environment values.
- Keep application pipeline logic independent of one developer workstation; do not require local Azure CLI/Terraform assumptions.
- Preserve artifact traceability from source/build to promoted image.
- Environment promotion should reuse the same built artifact rather than rebuild different bits per environment when the platform template supports that model.

## Verificación / Definition of Done

Validate the changed YAML/Docker contract, dependency install reproducibility and application build/test surface needed to prove it. Report platform-dependent checks that cannot be executed locally rather than replacing them with guessed values.

## Contrato de entrega del agente

The agent's final message must report:

1. Delivery concern changed and the files touched.
2. Platform values that were required and are not defined in the repository (never invented).
3. Files changed, grouped by feature module and layer (`*.controller.ts`, `*.service.ts`, `*.entity.ts` + migration, `*.dto.ts`, `*.module.ts` wiring, `src/platform/`).
4. Commands actually run and their result, including `python3 scripts/check-architecture.py` when the change is architecture-relevant.
5. Checks that could not be run, with the exact command or environment needed to complete them.
