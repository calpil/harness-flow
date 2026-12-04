---
name: debug-targeted
description: Diagnose a specific test, import, ingestion, API, source or persistence failure with minimal evidence-driven investigation.
---

# Targeted Debugging — CALPIL Python Data Product

## Objetivo y activación

Activar para diagnosticar una falla concreta de test, import, ingesta, API, fuente o persistencia con la investigación mínima guiada por evidencia. No empieza con una exploración de todo el repositorio ni con refactors ajenos.

## Inspección obligatoria

Antes de cambiar nada, reúne:

1. El mensaje de falla exacto y el comando que lo produce.
2. El primer frame o símbolo relevante del repositorio en la traza.
3. La implementación de ese símbolo y su llamador o dependencia más cercanos.

## Procedimiento ejecutable

1. Lee la falla exacta.
2. Identifica el primer frame/símbolo relevante del repositorio.
3. Inspecciona esa implementación y su llamador o dependencia más cercanos.
4. Reproduce con el comando más pequeño.
5. Aplica el arreglo más pequeño sobre la causa raíz.
6. Vuelve a correr el reproductor; amplía la validación solo si hace falta.
7. Si el arreglo cambia el comportamiento en ejecución, ejercita el flujo local real por separado, después de que pase el reproductor.

## Patrón de implementación

```text
falla exacta -> primer frame del repositorio -> implementación + vecino más cercano
             -> reproductor mínimo -> arreglo de la causa raíz -> reproductor en verde
```

Reproductor típico: `pytest -q ruta/al/test.py::nombre_del_test`.

## Decisiones y anti-patrones

- **NO** empezar con una exploración de todo el repositorio.
- **NO** hacer refactors no relacionados con la falla.
- **NO** parchear el síntoma en una capa posterior cuando la causa está antes.
- **NO** agregar `time.sleep` ni debilitar una validación para que la falla desaparezca.

## Verificación / Definition of Done

- El reproductor falla antes del arreglo y pasa después.
- Los tests del archivo afectado pasan: `pytest -q`.
- El arreglo toca solo al dueño del comportamiento que fallaba.
- Si cambió el comportamiento en ejecución, el flujo local se ejercitó.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Causa raíz, con `archivo:línea`.
2. Reproductor usado y su salida antes y después.
3. Arreglo aplicado.
4. Validación realmente ejecutada y qué quedó sin validar.
