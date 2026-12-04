---
name: add-source-adapter
description: Add a new file, database, API, object-storage or other ingestion source while preserving the source-agnostic ingestion pipeline.
---

# Add Source Adapter — CALPIL Python Data Product

## Objetivo y activación

Activar al agregar una fuente de ingesta nueva (archivo, base de datos, API, object storage u otra) conservando el pipeline de ingesta agnóstico de la fuente. El adaptador solo adquiere y transporta datos.

## Inspección obligatoria

Antes de escribir código, inspecciona:

1. El contrato `DataSource` y el tipo `RawRecord` que el adaptador debe emitir.
2. Una implementación de fuente existente en `adapters/inbound/sources`, para reutilizar su patrón.
3. `pyproject.toml`: si el protocolo de la fuente ya está cubierto por una dependencia instalada.
4. El test de fuente o de ingesta más cercano.

## Procedimiento ejecutable

1. Crea el adaptador en `adapters/inbound/sources` con solo la lógica de adquisición y transporte.
2. Implementa el contrato `DataSource`.
3. Emite valores `RawRecord`; no los conviertas al modelo canónico.
4. Reutiliza el patrón de una fuente existente antes de crear abstracciones nuevas.
5. Agrega una dependencia solo si el protocolo de la fuente la exige de verdad (ver `dependency-review`).
6. Lee credenciales y endpoints desde la configuración de entorno.
7. Valida primero con un test acotado de fuente o de ingesta.

## Patrón de implementación

```text
fuente externa -> adaptador (adapters/inbound/sources, implementa DataSource)
               -> RawRecord -> pipeline de ingesta (validación -> transformación -> salida)
```

## Decisiones y anti-patrones

- **NO** agregar al adaptador mapeo canónico, validación de negocio ni persistencia de salida.
- **NO** crear abstracciones nuevas si el patrón de una fuente existente sirve.
- **NO** sumar una dependencia por conveniencia: solo si el protocolo la requiere.
- **NO** hardcodear credenciales, tokens ni URLs de la fuente.

## Verificación / Definition of Done

- El test acotado de la fuente pasa y usa datos en memoria o un doble del conector.
- El adaptador implementa `DataSource` y solo emite `RawRecord`.
- El pipeline de ingesta no cambió para acomodar la fuente nueva.
- `python3 scripts/check-architecture.py` sin violaciones.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Fuente agregada y archivo del adaptador.
2. Dependencias nuevas, con su justificación, o que no hizo falta ninguna.
3. Variables de entorno que requiere, sin sus valores.
4. Tests ejecutados y su resultado.
