---
name: add-function
description: Crea una nueva Cloud Run Function Gen 2 en Go 1.27 siguiendo el patrón Hexagonal Ligero Polyrepo con núcleo compartido pkg-<producto>-core, IaC Terraform y pipelines CI/CD.
---

# Add Function — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar cuando se requiera agregar un nuevo micro-servicio o worker serverless (`fn-<nombre>`) dentro de `services/` como repositorio polyrepo independiente, respetando las fronteras hexagonales ligeras, la observabilidad transversal y su declaración declarativa en Terraform.

## Inspección obligatoria
Antes de crear archivos, inspecciona:
1. `AGENTS.md`: revisar invariantes del núcleo compartido no monolítico y límites hexagonales.
2. `services/fn-workitems-api/function.go`: referencia para funciones HTTP detrás de ALB.
3. `services/fn-event-worker/function.go`: referencia para workers Eventarc Pub/Sub.
4. `infra/stacks/workload/functions.tf` e `infra/stacks/workload/iam.tf`: registro del módulo `cloud-run-function` y permisos IAM mínimos.

## Procedimiento ejecutable
1. **Crear el esqueleto polyrepo desde el template oficial:** ejecutar `scripts/new-function.sh` (que instancia el stack `fn-golang` especializado al trigger `http`, `pubsub` u `oidc` y lo conecta a `services/pkg-*-core`). Si se crea manualmente, copiar `go.mod`, `.gitignore`, `Makefile`, `README.md`, `cloudbuild.yaml` y `.gitlab-ci.yml`.
2. **Modelar `internal/domain/`:** definir entidades, reglas e invariantes en Go puro (solo stdlib + `pkg-<producto>-core/contracts`) junto con pruebas unitarias `*_test.go`.
3. **Declarar `internal/application/`:** definir puertos ligeros de salida (`Repository`, `Publisher`, `Clock`) y servicios de casos de uso sin importar `net/http`, adapters ni SDKs GCP.
4. **Implementar adaptadores `internal/adapter/in/` y `internal/adapter/out/`:** crear el adaptador primario (HTTP Chi con `ObservabilityMiddleware` + RFC 7807, o CloudEvent con `DecodePubSubJSON`) y los adaptadores secundarios con paridad obligatoria `firestore` + `inmemory`.
5. **Implementar Composition Root `function.go` y `function_test.go`:** inicializar dependencias una sola vez con `sync.Once`, leer configuración con `platform.LoadBaseConfig` y registrar `functions.HTTP` o `functions.CloudEvent`.
6. **Declarar infraestructura Terraform:** agregar `module "fn_<nombre>"` en `infra/stacks/workload/functions.tf`, otorgar permisos mínimos en `iam.tf`, registrar ruta en `infra/stacks/shared-edge/loadbalancer.tf` (si es HTTP pública) y añadir aserción en `tests/serverless_workload.tftest.hcl`.
7. **Registrar en orquestación global:** agregar el nuevo módulo a `GO_MODULES` en `Makefile`, a `POLYREPOS` en `scripts/init-polyrepos.sh` y a `DefaultTrackedServices` si aplica observabilidad.

## Patrón de implementación
```text
services/fn-<nombre>/
├── function.go
├── function_test.go
├── internal/
│   ├── domain/                  # Go puro + contracts
│   ├── application/             # Puertos ligeros y casos de uso
│   └── adapter/
│       ├── in/{http|cloudevent}/
│       └── out/persistence/     # firestore.go + memory.go
├── go.mod
├── cloudbuild.yaml
├── .gitlab-ci.yml
├── Makefile
└── README.md
```

## Decisiones y anti-patrones
- **NO** colocar lógica de negocio de la nueva función dentro de `pkg-<producto>-core`.
- **NO** usar `allUsers` en IAM; detrás de ALB usar `ingress_settings = "ALLOW_INTERNAL_AND_GCLB"` y `allow_unauthenticated_via_lb = true`.
- **NO** omitir el adaptador `inmemory`; es indispensable para pruebas rápidas deterministas sin credenciales GCP.
- **NO** olvidar el filtro `--no-invoker-iam-check` en `cloudbuild.yaml` para funciones HTTP expuestas por ALB (y omitirlo en workers privados).

## Verificación / Definition of Done
- `go vet ./...` y `go test -race -count=1 ./...` pasan en la nueva función.
- `python3 scripts/check-architecture.py` valida fronteras directas y transitivas en verde.
- `make test-tf` (`fmt-check`, `validate`, `test`) pasa con la nueva función declarada.
- `make validate` global termina en verde al 100%.

## Contrato de entrega del agente
El agente debe reportar:
1. Nombre, tipo de trigger y estructura hexagonal creada en `services/fn-<nombre>/`.
2. Recursos Terraform e IAM de mínimo privilegio agregados.
3. Evidencia exacta de ejecución de `make validate`.
