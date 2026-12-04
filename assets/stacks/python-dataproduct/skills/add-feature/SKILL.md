---
name: add-feature
description: Implement a scoped feature in the generic Python Data Product by changing only the layers genuinely required.
---

# Add Feature — CALPIL Python Data Product

## Objetivo y activación

Activar al implementar una funcionalidad acotada del Data Product. Cambia solo las capas que el resultado pedido necesita de verdad; para un cambio limitado a una frontera usa la skill específica (`add-source-adapter`, `add-validation`, `add-transformation`, `add-output-adapter`, `add-api-endpoint`).

## Inspección obligatoria

Clasifica primero el resultado pedido. Puede tocar una o varias de estas áreas:

1. Adquisición desde la fuente.
2. Validación.
3. Transformación / dominio.
4. Persistencia / salida.
5. API de servicio.
6. Una preocupación de plataforma.

Inspecciona solo las capas de las áreas afectadas y los puertos que ya existen.

## Procedimiento ejecutable

1. Clasifica el resultado pedido en las áreas de arriba y descarta las que no cambian.
2. Revisa los puertos existentes y reutilízalos antes de crear una abstracción nueva.
3. Implementa de adentro hacia afuera: dominio y aplicación antes que los adaptadores.
4. Mantén la dirección de dependencias y los mapeos explícitos entre capas.
5. Agrega tests en cada frontera que cambió, empezando por la capa afectada más baja.
6. Valida progresivamente hacia arriba: unidad, luego integración, luego API.
7. Si cambió el comportamiento, ejercita el flujo local como paso aparte.

## Patrón de implementación

```text
fuente -> adaptador de origen -> validación -> transformación -> entidad canónica
       -> puerto de repositorio -> adaptador de salida -> API de servicio
```

Las capas viven en `src/**/domain`, `src/**/application` y `src/**/adapters`; el arranque y el cableado, en `main.py` o `app.py`.

## Decisiones y anti-patrones

- **NO** modificar todas las capas automáticamente: cada capa tocada tiene un motivo en el pedido.
- **NO** romper la dirección de dependencias: aplicación y dominio no importan adaptadores ni frameworks.
- **NO** crear puertos o abstracciones nuevas si uno existente ya expresa la necesidad.
- **NO** dar el cambio por validado solo con tests cuando cambió el comportamiento.

## Verificación / Definition of Done

- Los tests de cada capa afectada pasan, de la más baja a la más alta: `pytest -q`.
- `python3 scripts/check-architecture.py` sin violaciones.
- Los mapeos entre representación de origen, entidad canónica y persistencia son explícitos.
- Si el comportamiento en ejecución cambió, ejercita además el flujo local real: los tests no lo reemplazan.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Áreas clasificadas y capas realmente modificadas.
2. Puertos reutilizados o creados, con su motivo.
3. Tests agregados y comandos realmente ejecutados, con su resultado.
4. Si el flujo local se ejercitó y qué quedó sin validar.
