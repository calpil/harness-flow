---
name: write-tests
description: Add focused pytest coverage for ingestion, validation, transformation, FastAPI serving or output persistence.
---

# Write Tests — CALPIL Python Data Product

## Objetivo y activación

Activar para agregar cobertura pytest enfocada de ingesta, validación, transformación, servicio FastAPI o persistencia de salida. Se elige el nivel de test más bajo que pruebe el comportamiento.

## Inspección obligatoria

Antes de escribir un test, inspecciona:

1. El comportamiento a probar y la capa que lo posee.
2. Los fixtures y el estilo de los tests existentes de esa capa, para reutilizarlos.
3. Si un test existente ya lo prueba; extiéndelo solo cuando el caso nuevo aporta información.

## Procedimiento ejecutable

1. Identifica el comportamiento y la capa que lo posee.
2. Elige el nivel más bajo que lo pruebe (ver *Patrón de implementación*).
3. Reutiliza los fixtures y el estilo existentes.
4. Escribe el caso de éxito y los casos negativos o límite que distinguen una regla de otra.
5. Mantén el test determinista: sin `time.sleep`, sin reloj, aleatoriedad ni red sin controlar.
6. Corre primero el archivo de test afectado.
7. Amplía a `pytest -q` cuando el cambio cruza capas.

## Patrón de implementación

| Qué se prueba | Dónde | Cómo |
| --- | --- | --- |
| Ingesta, validación, transformación | `tests/unit` | Modelos de dominio directos, DataFrames en memoria o dobles de conectores |
| FastAPI | `tests/api` | `TestClient`: contrato HTTP, validación de esquema y códigos de estado |
| Repositorio de base de datos | `tests/integration` | El adaptador real contra el almacén de pruebas |

## Decisiones y anti-patrones

- **NO** debilitar el comportamiento de producción para simplificar un test.
- **NO** usar `time.sleep`: usa `freezegun`, un reloj falso o sincronización determinista.
- **NO** recalcular el valor esperado con la misma lógica del código bajo prueba.
- **NO** tratar los tests como sustituto completo de ejercitar el flujo local cuando cambia el comportamiento.

## Verificación / Definition of Done

- El archivo de test afectado pasa y falla si se revierte el cambio que prueba.
- Los tests son deterministas: pasan al repetirlos y en cualquier orden.
- `pytest -q` pasa cuando el cambio cruza capas.
- Si el comportamiento en ejecución cambió, ejercita además el flujo local real: los tests no lo reemplazan.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Comportamiento probado y nivel elegido para cada test.
2. Casos negativos y límite cubiertos.
3. Comandos realmente ejecutados y su resultado.
4. Lo que no se pudo probar y por qué.
