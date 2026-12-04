---
name: dependency-review
description: Evaluate a proposed Python dependency addition or upgrade before changing pyproject metadata.
---

# Dependency Review — CALPIL Python Data Product

## Objetivo y activación

Activar para evaluar la incorporación o actualización de una dependencia Python antes de cambiar los metadatos de `pyproject.toml`. No es para actualizaciones oportunistas.

## Inspección obligatoria

Inspecciona `pyproject.toml` y solo el código que motiva la dependencia:

1. La necesidad concreta y dónde se usaría.
2. Si la biblioteca estándar o una dependencia ya instalada la cubre.
3. La versión de Python del proyecto y las restricciones de versión existentes.

## Procedimiento ejecutable

1. Enuncia la necesidad técnica frente a la biblioteca estándar.
2. Evalúa la candidata: necesidad, alternativas existentes, compatibilidad con Python 3.14, madurez de mantenimiento, licencia, seguridad y huella en ejecución.
3. Comprueba que la instalación siga siendo compatible con la política de Azure Artifacts de EA Corp.
4. Fija la versión en `pyproject.toml` con el cambio más pequeño; no actualices otras dependencias de paso.
5. Corre primero la validación acotada: import, tests y tipos del código que la usa.
6. Escanea vulnerabilidades conocidas: `pip-audit` (o `stack.py auditar --repo <repo>`).
7. Reporta los problemas de seguridad o compatibilidad en vez de suprimirlos.

## Patrón de implementación

| Criterio | Qué se comprueba |
| --- | --- |
| Necesidad | No lo resuelve la biblioteca estándar ni una dependencia ya instalada |
| Compatibilidad | Python 3.14 y el resto de `pyproject.toml` |
| Mantenimiento | Madurez y ritmo de versiones |
| Licencia | Compatible con uso empresarial |
| Seguridad | Sin vulnerabilidades conocidas (`pip-audit`) |
| Huella | Peso en ejecución y dependencias transitivas |

## Decisiones y anti-patrones

- **NO** hacer actualizaciones oportunistas de otras dependencias.
- **NO** introducir dependencias de I/O en la capa `domain/`.
- **NO** agregar una dependencia sin licencia compatible con uso empresarial.
- **NO** instalar por fuera de la política de Azure Artifacts.

## Verificación / Definition of Done

- La validación acotada (import, tests, tipos) pasa.
- `pip-audit` no reporta vulnerabilidades altas o críticas en la dependencia nueva.
- La versión quedó fijada en `pyproject.toml` y no cambió ninguna otra dependencia.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Dependencia, versión y necesidad que la justifica.
2. Resultado de cada criterio de la evaluación.
3. Comandos realmente ejecutados y su resultado.
4. Riesgos abiertos o criterios que no se pudieron comprobar.
