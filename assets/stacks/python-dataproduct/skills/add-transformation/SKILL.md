---
name: add-transformation
description: Implement source-to-canonical mapping or replace the generic CanonicalTransformer with a typed Data Product transformer.
---

# Add Transformation — CALPIL Python Data Product

## Objetivo y activación

Activar al implementar el mapeo de origen a canónico, o al reemplazar el `CanonicalTransformer` genérico por un transformador tipado de un Data Product concreto. La transformación convierte `RawRecord` validados en entidades canónicas/de dominio gobernadas.

## Inspección obligatoria

Antes de escribir código, inspecciona:

1. El `CanonicalTransformer` actual y cómo lo invoca el pipeline.
2. La entidad canónica/de dominio destino y sus invariantes.
3. Los campos del `RawRecord` validado que llegan a la transformación.
4. Cómo se define hoy la identidad del registro, para conservar la idempotencia.

## Procedimiento ejecutable

1. Identifica los campos de origen y su significado; esa semántica se queda fuera del modelo canónico/de dominio.
2. Decide si corresponde un transformador y una entidad fuertemente tipados: sí cuando la semántica de negocio lo justifica.
3. Escribe el mapeo campo a campo de forma explícita.
4. Conserva la semántica de identidad idempotente: el mismo registro de origen produce la misma entidad.
5. Mantén el transformador libre de FastAPI, SQLAlchemy y de cualquier adaptador de fuente concreto.
6. Cubre los casos límite del mapeo con tests unitarios enfocados.
7. Corre los tests de transformación y luego los de la capa siguiente.

## Patrón de implementación

```text
RawRecord validado -> transformador (mapeo explícito, sin frameworks)
                   -> entidad canónica / de dominio (identidad idempotente)
```

## Decisiones y anti-patrones

- **NO** filtrar la semántica de los campos de origen al modelo canónico/de dominio.
- **NO** acoplar el transformador a FastAPI, SQLAlchemy ni a un adaptador de fuente concreto.
- **NO** dejar mapeos implícitos (copiar el payload completo) ni identidades que cambian entre corridas.
- **NO** tipar fuerte por ceremonia: solo cuando la semántica de negocio lo justifica.

## Verificación / Definition of Done

- Los tests unitarios del mapeo pasan, incluidos los casos límite: `pytest -q tests/unit`.
- Reprocesar el mismo registro produce la misma identidad.
- `python3 scripts/check-architecture.py` sin violaciones (dominio sin frameworks).

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Transformador agregado o reemplazado y entidad que produce.
2. Tabla de mapeo de campos de origen a campos canónicos.
3. Cómo queda definida la identidad idempotente.
4. Tests ejecutados y su resultado.
