# Plantilla de spec

`add.py` copia el bloque de abajo a `docs/spec-feature-<id>-<slug>.md` y rellena
los `{{...}}` con los datos de la feature. El `Estado:` arranca en `draft` y SOLO
lo cambia `gate.py approve-spec --yes` tras el sí del usuario.

```markdown
# Spec - Feature #{{ID}}: {{NAME}}

Estado: draft

## Contexto

Qué problema resuelve y por qué ahora.

PRD: `{{PRD}}` · candidata: {{CANDIDATA}} · cumple: <O-n del PRD, o ninguno>
SDD: `docs/sdd.md` · decisiones que aplica: <D-n del SDD, o ninguna>

## Objetivo y cambio minimo

<Que cambia y para quien, en una frase. Y el cambio mas chico que lo logra: lo que no hace falta para eso queda fuera.>

## Criterios de aceptacion

Cada AC es verificable por un tercero en Given/When/Then o formato directo y declara su costura
publica de prueba (`[costura: endpoint|servicio|ui|integracion|manual]`).
Regla ASD-STE100 (Karpathy): redacta cada AC en frases de máximo 20 palabras, en voz activa,
con una sola acción verificable y sin sinónimos ambiguos (ver `references/comunicacion-ste100-y-prompts.md`).
Filosofía Ousterhout (ver `references/filosofia-diseno-ousterhout.md`): la costura pública debe
probar la interfaz del módulo profundo (Deep Module), no micro-métodos internos. Define errores
fuera de la existencia: casos límite normales (listas vacías, borrado idempotente) se modelan
como respuestas ordinarias de negocio, no como excepciones técnicas.
Principio GoF & Fowler (ver `references/patrones-gof-y-refactoring.md`): la costura pública mide el
puerto y el contrato estable, no los detalles internos de la implementación. Eso no pide declarar una
interfaz por clase: una interfaz con un solo implementador, sin motivo de test, es un hallazgo (norma `patrones`).
Patrón de ACs para Features de IA / Predictivas (Chip Huyen - ver `references/ai-engineering-chip-huyen.md`):
  - Inferencia estructurada: salida feliz tipada y validada contra JSON Schema.
  - Fallback determinista: regla heurística base infalible si la IA falla o supera el timeout.
  - Human-in-the-Loop: persistencia de telemetría y veredicto humano para calibrar el Golden Dataset.
AC negativos (OWASP - ver `references/seguridad-owasp-y-zap.md`): todo AC que expone un endpoint o
una acción con permisos lleva al menos un AC marcado `[negativo]` (sin permiso, entrada inválida,
fuera de límite). `approve-spec` avisa si falta; el revisor lo marca como hallazgo mayor.
Feedback Loop y Feature Map (ver `references/autonomia-agentes-spacex.md`): todo AC con costura
`ui`/`endpoint`/`cli` se registra en `harness/feature-map.json` (`feature_map.py registrar`) para
que los agentes sepan cómo acceder y verificarlo sobre la app; todo `--kind bug` exige paso de
reproducción autónoma en rojo antes del fix.
Apunta a 2-5 AC por vertical slice; si necesita mas de 5, considera dividir la
feature en slices verticales mas chicos antes de aprobar.

- AC-1 [costura: endpoint] [negativo]: El endpoint rechaza credenciales inválidas. Devuelve HTTP 401 con RFC 7807. `verificar: pytest tests/test_auth.py -q`
- AC-2 [costura: servicio]: El servicio descuenta stock al confirmar pago. Devuelve orden confirmada.
  Comando: `npm test -- checkout`
- AC-3 [costura: manual]: <sin comando: lo verifica el reviewer a mano>

<!-- Por tipo (playbook.py --tipo <tipo> --paso leader): un bug lleva un AC [reproduccion] con el comando que hoy
falla; un refactor, un AC [invariante] con el comando que prueba el comportamiento actual; una guarda de regresion
en cualquier tipo va como [invariante]; un AC que pide rendimiento va como [rendimiento] (optimizar.py); uno que
compara la interfaz contra una imagen base va como [visual] (paridad.py). Una investigacion reemplaza esta nota por
una seccion `## Pregunta`. Una feature de dominio critico (pagos, cobros, folios) agrega `## Propiedades`
(`- P-1: un folio no se asigna dos veces`) y un AC [formal] cuyo comando las comprueba (formal.py guia). -->

<!-- Datos (norma `datos`, skills `ddia-*`): si un AC escribe, lee, consume o copia datos, toma el modelo que le
toca y cambia el ejemplo por el de tu feature. Entre parentesis, la skill que lo explica.
- Escritura concurrente (ddia-07): "Dos pedidos simultaneos compiten por la ultima unidad. Uno recibe 201 y el
  otro 409. El stock queda en 0, nunca en -1." El comando lanza las dos peticiones a la vez.
- Unicidad (ddia-09): "Dos altas simultaneas con el mismo correo: una recibe 201 y la otra 409." La sostiene una
  restriccion UNIQUE, no una lectura previa.
- Reintento (ddia-12): "El cliente reenvia el cobro con la misma Idempotency-Key. Recibe la misma respuesta y el
  cobro ocurre una vez." La clave nace con la intencion del usuario, no con cada intento.
- Leer lo propio (ddia-05): "Tras crear la venta, el mismo usuario la ve en su listado." Si el listado lee de una
  replica o de una cache, el AC dice el atraso: "la ve en menos de 5 s".
- Evento repetido o fuera de orden (ddia-11): "El consumidor recibe `venta.creada` dos veces y registra una venta.
  Si la version 2 llega despues de la 3, la descarta."
- Copia derivada (ddia-12): "El buscador muestra el producto nuevo en menos de 30 s." Mas un AC [invariante] cuyo
  comando compara la copia con la base y no encuentra diferencias.
- Cambio de esquema o de contrato (ddia-04): un AC [invariante] cuyo comando prueba que la version desplegada lee
  y escribe con el esquema nuevo.
- Job o backfill (ddia-10): "El backfill lee las ventas hasta el corte del 2026-12-01. Correrlo dos veces deja los
  mismos totales." Y como se revierte: "revertir borra solo las filas del lote 42".
- Integracion sin respuesta (ddia-08), como [negativo]: "El proveedor no responde y la venta queda pendiente.
  Reintentar con la misma clave no cobra dos veces."
- Rendimiento (ddia-01), como [rendimiento]: "El 99 % de las busquedas responde en menos de 300 ms con 200
  peticiones por segundo." El comando mide del lado del cliente. -->

## Diseno

<Solo si la feature toca mas de un servicio o modulo; si no, borra esta seccion.>

- Interfaces: <lo que cada servicio expone o consume por este cambio, sin detalles internos>
- Dependencias: <quien llama a quien, y que pasa si el otro lado falla, no responde, responde tarde, responde
  dos veces o entrega fuera de orden>
- Alternativa descartada: <la otra forma de hacerlo y por que no>

## Decisiones abiertas

<Solo si hay dos diseños y no se sabe cual conviene; si no, borra esta seccion. Se resuelven con arena.py antes de
aprobar: `- DA-1: cache en memoria o en Redis`, y ya resuelta `- DA-1 (decidida: memoria): ...`.>

## Plan vertical

Maximo 5 pasos cortos (sin codigo ni nombres de archivos) que atraviesan las capas
(datos, backend, UI/contrato) con lo mas simple que cumpla los AC (YAGNI: sin
capas ni patrones "por si acaso"):

- Paso 1: <costura y caso principal de punta a punta>
- Paso 2: <persistencia o regla de dominio minima requerida>
- Paso 3: <integracion o validacion de borde observable>

## Fuera de alcance

Lo que esta feature NO hace, para que el reviewer no lo exija. Los no-objetivos
(NO-n) del PRD que la rozan van aqui.

## Sugerencias (decision del usuario)

Opcional ("sugiere, no decidas"): patrones o extracciones con su por que, SOLO si
hay una senal concreta en el codigo actual (por ejemplo, algo que ya se repite),
nunca por adelantado.

## Riesgos

Qué se puede romper. Cruzalo con `hub.py impacto`. Un dato que escribio un job o una migracion no
se deshace con `git revert`: di como se revierte.
```

## Reglas del formato

- Los AC se numeran `AC-1`, `AC-2`, ... sin saltos. `gate.py` los extrae con
  `^[^\S\n]*[-*]?[^\S\n]*(AC-\d+)[^\S\n]*(?:\((?:[^()\n]|\([^()\n]*\))*\))?[^\S\n]*:`:
  el id admite un título corto entre paréntesis, con un nivel de anidamiento,
  y todo tiene que caber en UNA línea (`- AC-1 (cola por estado): ...`). Ese mismo parser alimenta
  el PRD, el brief y el briefing del revisor. (La evidencia y el review usan
  además `declara_ac`, que reconoce la *sección* de un AC — `## AC-1`, una fila
  de tabla — no su declaración en el spec.)
- El comando de verificacion admite dos formas: dentro del backtick
  (`` `verificar: <cmd>` ``) o fuera (`Comando: `` `<cmd>` ``). Las dos se parsean.
- Un AC sin comando es legitimo: lo verifica el reviewer a mano y queda en su acta.
- **Vertical Slice y costuras (seams)**: cada AC declara donde se prueba usando la
  interfaz publica mas alta practica (`[costura: endpoint]`, `[costura: servicio]`,
  `[costura: ui]`, `[costura: integracion]`, `[costura: manual]`, o una linea
  `Costura: <seam>` debajo del AC). Nunca acoplado a detalles internos ni mocks
  de privados. Si el spec supera `rules.max_acs_por_slice` (por defecto 5 AC) o
  el `## Plan vertical` supera 5 pasos, `approve-spec` y `check` emiten `[!]`
  sugiriendo dividir en slices mas chicos.
- El Contexto cita lo que la feature cumple del PRD (`cumple: O1`) y las
  decisiones del SDD que aplica (`decisiones que aplica: D2`). `approve-spec`
  avisa si no cita ninguno de los que el documento declara, o si cita uno que no
  existe; `cumple: ninguno` / `decisiones que aplica: ninguna` lo dicen a
  proposito. Es un aviso: que la cita sea la correcta lo decide el usuario.
- Cambiar el spec despues de aprobarlo INVALIDA el sello (firma sha256 del cuerpo).
  Hay que volver a mostrarlo y re-aprobarlo. Esto es deliberado.
- Si ya hay evidencia, review o verify, no se re-aprueba: se enmienda con
  `gate.py enmienda` y una propuesta (`templates/enmienda.md`). La seccion
  `## Enmiendas posteriores a la aprobacion` la escribe ese comando.
- `## Objetivo y cambio minimo`, `## Diseno` y `## Decisiones abiertas` son del playbook
  (`references/metodo-de-trabajo.md`). En un proyecto con `rules.require_playbook`, `approve-spec`
  exige el objetivo siempre; el diseño y el interrogatorio (`interrogar.py`), cuando la feature cruza
  servicios; y las decisiones abiertas, resueltas con `arena.py` o por el usuario.
