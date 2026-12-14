---
name: dependency-review
description: Audita dependencias Go en pkg-<producto>-core y fn-*, versiones de providers Terraform, sincronización de tags polyrepo y políticas de imágenes CI/CD.
---

# Dependency Review — CALPIL Serverless Engineering Skill

## Objetivo y activación
Activar al agregar o actualizar dependencias en cualquier `go.mod`, cambiar `versions.tf` en Terraform o modificar imágenes/pipelines en `cloudbuild.yaml`, `.gitlab-ci.yml` o `frontend/cloudbuild/`.

## Inspección obligatoria
Inspeccionar antes de aprobar cambios de dependencias:
1. `services/pkg-<producto>-core/go.mod`: dependencias transversales oficiales GCP/Firebase/Chi.
2. `services/fn-workitems-api/go.mod`: resolución de `pkg-<producto>-core` y `functions-framework-go`.
3. `infra/stacks/workload/versions.tf`: restricciones de Terraform y `hashicorp/google`.
4. `docs/OPERACION-Y-DESPLIEGUE.md`: regla crítica de sincronización de esquemas Firestore entre funciones.

## Procedimiento ejecutable
1. **Auditar pertinencia y peso de cold-start:** evaluar si la dependencia nueva es estrictamente necesaria y no introduce drivers SQL/ORMs prohibidos ni aumenta significativamente el tamaño del paquete `vendor/`.
2. **Verificar alineación de versiones en polyrepo:** comprobar que todas las `fn-*` consumen la misma versión objetivo de `pkg-<producto>-core` y `go 1.27` (especialmente cuando cambia un struct serializado en Firestore).
3. **Verificar directiva `replace` local vs release GitLab:** en desarrollo local sobre este template se permite `replace ... => ../pkg-<producto>-core`, pero antes de publicar a GitLab real debe retirarse con `go mod edit -dropreplace` y fijar un tag SemVer real (`@vX.Y.Z`).
4. **Auditar providers Terraform y scripts Node:** confirmar `hashicorp/google ~> 8.0`, ausencia de providers no oficiales no aprobados, y cero dependencias externas innecesarias en `frontend/scripts/`.
5. **Ejecutar verificación de integridad:** correr `go mod tidy` (sin cambios inesperados), `go vet ./...`, `go test -race ./...` y `make validate`.

## Patrón de implementación
```bash
# Al liberar a GitLab real con tag publicado en pkg-<producto>-core:
export GOPRIVATE="git.example.com/<org>/*" GONOSUMDB="git.example.com/<org>/*"
go mod edit -dropreplace=git.example.com/<org>/<producto>/pkg-<producto>-core.git
go get git.example.com/<org>/<producto>/pkg-<producto>-core.git@v0.1.0
go mod tidy && go test -race -count=1 ./...
```

## Decisiones y anti-patrones
- **NO** commitear carpetas `vendor/` ni `node_modules/` dentro de los repositorios Git.
- **NO** introducir `pgx`, `database/sql` o `gorm` en servicios 100% Firestore Native.
- **NO** dejar funciones desplegadas en versiones desfasadas de `pkg-<producto>-core` tras un cambio de contrato en Firestore o eventos Pub/Sub.

## Verificación / Definition of Done
- Todos los `go.mod`/`go.sum` están ordenados y sincronizados.
- `make test-arch` confirma cero imports prohibidos directos o transitivos.
- `make validate` pasa 100% en verde.

## Contrato de entrega del agente
El agente debe reportar:
1. Tabla de dependencias agregadas, actualizadas o removidas con justificación.
2. Impacto en cold-start, licencias y compatibilidad de contratos Firestore/PubSub.
3. Evidencia de `make validate`.
