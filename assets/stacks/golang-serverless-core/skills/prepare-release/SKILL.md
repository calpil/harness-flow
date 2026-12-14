---
name: prepare-release
description: Prepara un release SemVer seguro del núcleo compartido Go serverless validando tests -race, pureza de contratos, compatibilidad Firestore y coordinación de tags con las funciones consumidoras.
---

# Prepare Release — CALPIL Go Serverless Shared Core Skill

## Objetivo y activación
Activar antes de etiquetar una nueva versión SemVer (`vX.Y.Z`) de `pkg-*-core` para garantizar que todas las funciones consumidoras (`fn-*`) puedan adoptar la liberación sin regresiones ni rupturas de contrato.

## Inspección obligatoria
Inspecciona antes de preparar el tag de release:
1. `Makefile` y `.gitlab-ci.yml`: comandos de validación local y CI del núcleo compartido.
2. `go.mod` y `go.sum`: ausencia de `replace` locales y dependencias limpias.
3. `contracts/`, `firestore.rules` y `firestore.indexes.json`: cambios en eventos, structs persistidos o reglas de seguridad.
4. `CHANGELOG.md`: notas de versión y breaking changes acumulados.

## Procedimiento ejecutable
1. **Ejecutar validación completa local:** correr `go vet ./...`, `go test -race -count=1 ./...`, `python3 scripts/check-architecture.py` y `node scripts/validate-agent-skills.mjs`.
2. **Auditar dependencias y seguridad:** ejecutar `govulncheck ./...` y revisar que `firestore.rules` mantiene `allow write: if false` en toda escritura cliente.
3. **Evaluar compatibilidad de contratos y Firestore:** confirmar si algún struct compartido o evento de `contracts/` exige liberar sincronizadamente todas las funciones `fn-*` consumidoras.
4. **Determinar versión SemVer y actualizar documentación:** definir `vX.Y.Z` (patch/minor/major) y actualizar `CHANGELOG.md` con cambios y pasos de actualización para los consumidores.
5. **Preparar orden de liberación segura:** documentar la secuencia `pkg-*-core@vX.Y.Z` -> actualización de `go.mod` + validación en cada `fn-*` -> despliegue de `firestore.rules` e `infra/`, sin ejecutar `git push` sin autorización explícita.

## Patrón de implementación
```bash
go vet ./...
go test -race -count=1 ./...
python3 scripts/check-architecture.py
node scripts/validate-agent-skills.mjs
# Secuencia de adopcion en cada fn-* tras publicar vX.Y.Z:
# go get git.example.com/<org>/<producto>/pkg-<producto>-core.git@vX.Y.Z && go mod tidy
```

## Decisiones y anti-patrones
- **NO** ejecutar `git tag`/`git push` ni despliegues remotos sin confirmación explícita del usuario.
- **NO** liberar un cambio breaking en structs Firestore sin plan de actualización coordinada de funciones.
- **NO** etiquetar una versión con árbol Git sucio o sin `go.sum` actualizado.

## Verificación / Definition of Done
- `go vet`, `go test -race`, `check-architecture.py` y `validate-agent-skills.mjs` 100% en verde.
- `govulncheck ./...` limpio y `CHANGELOG.md` actualizado.
- Orden de actualización de consumidores documentado.

## Contrato de entrega del agente
El agente debe reportar:
1. Versión SemVer propuesta (`vX.Y.Z`) y resumen de cambios.
2. Resultado de cada gate de validación local y auditoría.
3. Lista de funciones consumidoras que deben actualizar su `go.mod` o reglas Firestore.
