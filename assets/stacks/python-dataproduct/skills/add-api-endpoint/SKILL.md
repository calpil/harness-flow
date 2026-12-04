---
name: add-api-endpoint
description: Add or modify a FastAPI serving endpoint for transformed Data Product output while preserving hexagonal boundaries.
---

# Add API Endpoint — CALPIL Python Data Product

## Objetivo y activación

Activar al agregar o modificar un endpoint FastAPI que sirve la salida transformada del Data Product. El endpoint es un adaptador de entrada sobre un caso de uso: no es el lugar para lógica de negocio ni para leer una fuente externa.

## Inspección obligatoria

Parte de la operación de router existente más parecida e inspecciona solo lo relevante:

1. El esquema HTTP (Pydantic) de esa operación.
2. El comportamiento de consulta de la capa de aplicación que la atiende.
3. El puerto de repositorio que usa.
4. Su test de API.

## Procedimiento ejecutable

1. Define el contrato: método, ruta, parámetros, esquema de respuesta y códigos de estado.
2. Declara los esquemas HTTP/Pydantic dentro del adaptador HTTP de entrada; no los subas a aplicación ni a dominio.
3. Implementa el handler delgado: valida la entrada, invoca el caso de uso o la consulta de aplicación y mapea el resultado al esquema de respuesta.
4. Expón datos canónicos/transformados: el handler lee a través del puerto de repositorio, nunca de modelos o sesiones SQLAlchemy.
5. Mapea los errores a RFC 7807 (`application/problem+json`) sin exponer trazas ni nombres de tablas.
6. Agrega o ajusta el test de API con `TestClient` y corre primero el test más acotado.
7. Si cambió el comportamiento del endpoint, ejecútalo también en local.

## Patrón de implementación

```text
request -> router FastAPI (adaptador HTTP de entrada, esquemas Pydantic)
        -> consulta / caso de uso de aplicación
        -> puerto de repositorio
        -> salida canónica transformada -> esquema de respuesta
```

## Decisiones y anti-patrones

- **NO** llamar a la API de una fuente externa desde un endpoint de servicio, salvo que la arquitectura exija explícitamente un caso de uso aparte.
- **NO** acceder a modelos ni sesiones SQLAlchemy desde el handler.
- **NO** devolver registros crudos de la fuente: el endpoint sirve la salida canónica.
- **NO** importar FastAPI ni Pydantic en `domain/`.

## Verificación / Definition of Done

- El test de API del endpoint pasa: `pytest -q tests/api`.
- Los errores responden en formato RFC 7807 y la entrada inválida se rechaza por esquema.
- `python3 scripts/check-architecture.py` sin violaciones.
- Si el comportamiento en ejecución cambió, ejercita además el flujo local real: los tests no lo reemplazan.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Método, ruta y esquemas agregados o modificados.
2. Caso de uso o consulta de aplicación que atiende el endpoint.
3. Tests agregados y comandos realmente ejecutados, con su resultado.
4. Si el endpoint se ejercitó en local y qué quedó sin validar.
