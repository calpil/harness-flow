---
name: add-validation
description: Add deterministic ingestion validation or data-quality rules before canonical persistence.
---

# Add Validation — CALPIL Python Data Product

## Objetivo y activación

Activar al agregar validación determinista de ingesta o reglas de calidad de datos antes de la persistencia canónica. La validación se ejecuta antes de la transformación y de la persistencia.

## Inspección obligatoria

Antes de escribir código, inspecciona:

1. En qué punto del pipeline se ejecuta hoy la validación.
2. Las reglas existentes y cómo reportan un registro rechazado.
3. El esquema de los datos de entrada que llegan a la validación.
4. Los tests unitarios de validación más cercanos.

## Procedimiento ejecutable

1. Define la regla: qué se acepta, qué se rechaza y cuál es su valor límite.
2. Clasifícala: validación de transporte/esquema o semántica de negocio/calidad de datos; sepáralas cuando ayude.
3. Impleméntala determinista e independiente de HTTP y del ORM.
4. Ubícala antes de la transformación y de la persistencia.
5. Deja los registros rechazados observables (contados o registrados con su motivo).
6. Agrega tests unitarios enfocados para el caso válido, el inválido y el límite.
7. Corre los tests de validación y luego los del pipeline que la usa.

## Patrón de implementación

```text
RawRecord -> validación (esquema | calidad de datos)
              |-> válido    -> transformación -> persistencia canónica
              |-> rechazado -> observable (motivo), nunca persistido como salida canónica
```

## Decisiones y anti-patrones

- **NO** persistir en silencio un registro rechazado como salida canónica.
- **NO** acoplar las reglas a HTTP ni al ORM.
- **NO** escribir reglas no deterministas (reloj, aleatoriedad o red sin controlar).
- **NO** mezclar la validación de esquema con la semántica de negocio cuando separarlas aclara el motivo del rechazo.

## Verificación / Definition of Done

- Los tests unitarios cubren válido, inválido y límite: `pytest -q tests/unit`.
- Un registro rechazado queda observable y no llega a la salida canónica.
- `python3 scripts/check-architecture.py` sin violaciones.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Regla agregada y su clasificación (esquema o calidad de datos).
2. Punto del pipeline donde se ejecuta.
3. Cómo se observa un registro rechazado.
4. Tests ejecutados y su resultado.
