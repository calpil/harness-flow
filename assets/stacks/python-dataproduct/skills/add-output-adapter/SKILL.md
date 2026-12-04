---
name: add-output-adapter
description: Add a new output persistence adapter such as PostgreSQL, MongoDB or another governed store behind EntityRepository.
---

# Add Output Adapter — CALPIL Python Data Product

## Objetivo y activación

Activar al agregar un adaptador de persistencia de salida (PostgreSQL, MongoDB u otro almacén gobernado) detrás de `EntityRepository`. Cambiar la tecnología de base de datos no es motivo para tocar el pipeline de ingesta ni la API de servicio.

## Inspección obligatoria

Antes de escribir código, inspecciona:

1. El puerto de repositorio existente (`EntityRepository`) y las operaciones que la aplicación usa de él.
2. Un adaptador de salida que ya exista, como referencia de mapeo y de manejo de sesión.
3. La configuración por variables de entorno (`pydantic-settings`) de donde saldrán las credenciales.
4. El test de integración del repositorio más cercano.

## Procedimiento ejecutable

1. Implementa el puerto de repositorio existente siempre que sea posible; crea uno nuevo solo si la necesidad no cabe en él.
2. Ubica modelos de persistencia, clientes y sesiones dentro del adaptador de salida.
3. Escribe el mapeo explícito entre la representación persistida y la entidad canónica/de dominio, en ambos sentidos.
4. Lee las credenciales desde la configuración de entorno o el almacén de secretos.
5. Usa consultas parametrizadas; nunca interpoles valores en SQL.
6. Cablea el adaptador en el composition root (`main.py` o `app.py`).
7. Valida el comportamiento del repositorio con el test de integración más pequeño que lo pruebe.

## Patrón de implementación

```text
aplicación -> EntityRepository (puerto)
                  ^ implementa
adaptador de salida: modelos de persistencia + cliente/sesión + mapper <-> entidad canónica
```

## Decisiones y anti-patrones

- **NO** alterar el pipeline de ingesta ni la API de servicio solo porque cambia la tecnología de base de datos.
- **NO** exponer modelos de persistencia, clientes ni sesiones fuera del adaptador.
- **NO** hardcodear credenciales ni cadenas de conexión.
- **NO** definir el puerto en términos del ORM o del driver concreto.

## Verificación / Definition of Done

- El test de integración del repositorio pasa: `pytest -q tests/integration`.
- La entidad canónica se guarda y se relee con el mismo valor (mapeo en ambos sentidos).
- `python3 scripts/check-architecture.py` sin violaciones.
- No hay secretos en el código ni en archivos de configuración versionados.

## Contrato de entrega del agente

El agente debe reportar en su mensaje final:

1. Almacén soportado y puerto que el adaptador implementa.
2. Archivos del adaptador y del mapeo.
3. Variables de entorno nuevas que requiere, sin sus valores.
4. Tests de integración ejecutados y su resultado.
