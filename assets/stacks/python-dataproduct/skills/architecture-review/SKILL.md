---
name: architecture-review
description: Review the Data Product for concrete hexagonal boundary violations and technology leakage without modifying code unless requested.
---

# Architecture Review — CALPIL Python Data Product

## Objetivo y activación

Activar para revisar el Data Product en busca de violaciones concretas de los límites hexagonales y de fuga de tecnología. Es una revisión: no se modifica código salvo que se pida.

## Inspección obligatoria

Revisa, con evidencia en el código:

1. Independencia del dominio respecto de frameworks.
2. Independencia de la aplicación respecto de adaptadores y frameworks.
3. Que los adaptadores de fuente solo emitan registros crudos.
4. Que las transformaciones no dependan de tecnologías de fuente concretas.
5. Que los adaptadores de base de datos de salida implementen puertos de repositorio.
6. Fuga de FastAPI/Pydantic y de SQLAlchemy hacia adentro.
7. Que la API de servicio lea la salida transformada/canónica.
8. Mapeos explícitos en cada frontera.
9. Fronteras de secretos y configuración.

## Procedimiento ejecutable

1. Corre `python3 scripts/check-architecture.py` y toma cada violación como evidencia.
2. Recorre un flujo representativo: fuente -> validación -> transformación -> salida -> API.
3. Busca imports que crucen la dirección de dependencias en `domain/` y `application/`.
4. Revisa los adaptadores: qué emiten, qué puerto implementan y dónde mapean.
5. Revisa de dónde salen secretos y configuración.
6. Clasifica cada hallazgo y escribe la corrección más pequeña que lo resuelve.

## Patrón de implementación

```text
Hallazgo: <título>
Evidencia: <archivo:línea>
Límite afectado: <dominio | aplicación | adaptador de fuente | transformación | salida | API | configuración>
Impacto: <qué se rompe o se acopla>
Corrección mínima: <cambio>
```

## Decisiones y anti-patrones

- **NO** revisar estilo cosmético: se revisa arquitectura.
- **NO** reportar un hallazgo sin evidencia `archivo:línea`.
- **NO** modificar código durante la revisión salvo pedido explícito.
- **NO** descartar una violación del verificador como falso positivo sin leer el import que la causa.

## Verificación / Definition of Done

- Los nueve puntos de inspección quedaron revisados o declarados como no verificables.
- Cada hallazgo tiene evidencia, impacto y la corrección más pequeña.
- El resultado de `python3 scripts/check-architecture.py` está en el informe.

## Contrato de entrega del agente

Reporta solo hallazgos significativos, cada uno con evidencia, impacto y la corrección más pequeña. Indica además:

1. Flujos recorridos.
2. Resultado del verificador de arquitectura.
3. Puntos que no se pudieron verificar y por qué.
