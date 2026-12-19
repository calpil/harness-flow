# PRD - {{PROYECTO}}

Estado: draft
Dueño: {{DUENO}}
Creado: {{FECHA}}
Alcance: <!-- una linea: que toca y que NO toca. "Llamada de voz al cerrar la venta; NO toca correos ni recordatorios" -->

<!-- Borrador del rol producto. Vive en docs/borrador-prd.md, que NO es ruta
     protegida; docs/prd/PRD-master.md solo lo escribe `producto.py aprobar
     --yes` tras el SI del usuario. Las guias en comentarios HTML como este se
     reemplazan por contenido o se borran: una seccion que solo tiene guia
     cuenta como vacia y la aprobacion se niega.

     Un PRD cuenta una historia y raya la cancha de lo que hay que construir.
     Contiene: la historia (antes y despues), hoy -> manana, las tablas y
     entidades a tocar, pseudo-codigo y la explicacion de los cambios.
     NUNCA contiene: codigo final, la implementacion exacta, pantallas
     terminadas ni configuracion. Eso se escribe despues, en el spec y en el
     codigo; un bloque ```go, ```sql o ```ts aqui hace que la aprobacion se
     niegue. Si el razonamiento esta bien en papel, el codigo es la parte
     facil; si esta mal, ningun codigo lo arregla.

     El tamano lo decide el cambio: un ajuste cabe en una pagina, una
     funcionalidad en 3-8, una grande en 10 o mas. Un producto grande no se
     parte en otros archivos: el ritual solo sella docs/prd/PRD-master.md.
     Cada "Feature candidata" es una linea F-n de ese maestro; entra al
     backlog y su spec, con AC, cuenta la historia de esa candidata. Un
     titulo con tilde o mayusculas es la misma seccion. Las secciones van
     en este orden. -->

## Resumen

<!-- El antes y el despues en dos lineas: el dibujo mas barato que existe.
       Hoy: se cierra una venta y no pasa nada. Alguien tiene que acordarse.
       Despues: al marcar la venta cerrada, se agenda una llamada que agradece. -->

Hoy:
Despues:

## La historia

<!-- El corazon del documento. Contala en palabras, sin tecnicismos, con
     nombre y momento: quien es el usuario, como lo usa, cual es el dolor y
     que experiencia quiere vivir. Si la historia no convence, el resto no
     importa.
       Asi NO: "escuchar el cambio de estado, agendar una tarea de llamada".
       Asi SI: "Marta cerro su compra un viernes a las 6 de la tarde. Nadie la
       llamo. El lunes le llego la misma plantilla de siempre, y esa confianza
       recien ganada se enfrio justo cuando mas cerca estaba de recomendarnos."
     Casos de Abuso y Seguridad (OWASP SAMM, evaluación de amenazas - ver `references/seguridad-owasp-y-zap.md`):
       - Identifica cómo un actor no autorizado o usuario malicioso intentaría abusar de esta historia (ej. acceder a recursos ajenos, bypass de pago o inyección).
       - Define quién tiene permitido operar y qué rechazo explícito debe ocurrir ante accesos indebidos. -->

Antes:
Despues:

## Objetivos y no-objetivos

<!-- Con nombre y apellido, para que las secciones siguientes los citen
     ("cumple O2"). Los no-objetivos frenan el "ya que estamos".
       - O1: el 99 % de las ventas cerradas recibe su llamada en menos de 5 segundos, con 200 ventas por minuto
         en el pico (un tiempo prometido es un percentil con umbral y con su carga, no un máximo:
         skill `ddia-01-confiable-escalable-mantenible`)
       - O2: reversible: interruptor por cliente, se apaga en 1 clic
       - NO1: no vende ni reagenda nada, solo agradece
     Estándar RFC / Design Docs (Gergely Orosz - ver `references/ingenieria-software-gergely-orosz.md`):
       - Los Objetivos (Goals) deben asociarse a métricas observables de negocio o experiencia.
       - Los No-Objetivos (Non-Goals) delimitan taxativamente el alcance para erradicar el *scope creep*.
     Componentes de Inteligencia Artificial / LLM (Chip Huyen - ver `references/ai-engineering-chip-huyen.md`):
       - Prohibidos requisitos vagos como "el agente responde de forma inteligente".
       - Define Contratos de Incertidumbre y SLAs cuantificables (ej. "clasificación con >= 95% de precisión; fallback determinista si confianza < 0.85").
       - Exige la definición de un Golden Dataset (mínimo 10-20 casos reales de prueba con entradas y salidas esperadas).
     Requisitos de Seguridad y No-Objetivos (OWASP SAMM y ASVS - ver `references/seguridad-owasp-y-zap.md`):
       - Fija en Objetivos la protección estricta de datos confidenciales y la política de acceso (ej. O3: aislamiento estricto por tenant).
       - Fija en No-Objetivos las exposiciones de superficie de ataque que quedan prohibidas (ej. NO2: no expone endpoints sin pasar por autenticación del BFF). -->

## Como funciona hoy y como va a funcionar

<!-- El flujo, dibujado dos veces. Reusa lo que ya existe: el cambio de
     estado, las colas, el pipeline.
       Hoy:     venta cerrada -> (nada)
       Despues: venta cerrada -> agenda la llamada
                                 -> el agente agradece
                                 -> el pipeline guarda el resultado -->

## Los datos

<!-- El plano de los datos: que dispara el cambio, que entidades o tablas se
     tocan y como cambian, el interruptor por cliente y el candado que evita
     hacerlo dos veces.
       disparador    el lead pasa al estado "venta cerrada"
       por cliente   llamada_gracias: apagado | prueba | activo   <- interruptor
       por lead      agradecido_en: fecha                          <- candado -->

## Pseudo-codigo: el acuerdo

<!-- La receta en palabras: que lo dispara, que lo frena y que promete. Sin
     una sola linea de codigo.
       CUANDO se cierra una venta
         el cliente activo "las gracias"?      -> si no, no hacemos nada
         ya lo llamamos por esta venta?         -> si si, no hacemos nada
         tenemos su numero?                     -> si no, no hacemos nada
       ENTONCES lo llamamos en 5 segundos, con un guion que agradece,
                solo en horario habil
       Promesas: una sola llamada por venta; nunca fuera de horario;
                 si no contesta, no insiste.
     Para flujos basados en IA o LLMs (Chip Huyen):
       - Diseña la ruta Human-in-the-Loop o fallback determinista cuando la confianza sea baja o el modelo falle.
       - Promesas: salida siempre validada contra esquema formal; nunca enviar payloads malformados a capas internas. -->

## Features candidatas

<!-- Una linea por candidata, en orden de prioridad, con el formato exacto
       - F-1: <nombre>: <resultado observable punta a punta para el usuario> (cumple O1)
       - F-2: <nombre>: <resultado observable> (cumple O1; requiere: F-1)
     Reglas de Vertical Slice (/backlog de hola-ai):
       - No inventes requisitos: si falta algo, pregunta (una pregunta a la vez, con respuesta sugerida).
       - F-1 es un walking skeleton: flujo minimo real punta a punta (sin mocks).
       - Cortar por comportamiento observable del usuario (UI/API -> logica -> datos
         -> tests), NUNCA por capa horizontal ("crear esquema DB", "hacer endpoints",
         "armar UI") ni como historia del desarrollador/sistema.
       - Pocas candidatas: 10-15 maximo, una linea por historia, sin estimaciones ni detalles tecnicos.
       - Si un cambio requiere refactor amplio o migracion, usar expand-contract
         (agregar -> migrar -> eliminar el camino viejo) para no romper la app.
       - Declara bloqueos con (requiere: F-1, F-2) solo cuando una historia no tiene sentido sin otra.
       - Para features de negocio con IA o predicción (Chip Huyen - ver `references/ai-engineering-chip-huyen.md`):
         corta verticalmente por activo o caso de uso (ej. F-1: Walking skeleton bombas con baseline y JSON Schema; F-2: Pozos de agua; F-3: Ascensores; F-4: Feedback técnico Human-in-the-Loop), NUNCA por tareas de ML horizontales ("entrenar modelo", "hacer EDA").
       - Entrega predecible (Gergely Orosz): cada candidata F-n debe representar un incremento acotado de 1 a 3 días de trabajo; si supera ese horizonte, divídela en slices verticales más pequeños.
     Cada una entra al backlog con
       add.py --name "<nombre>" --prd docs/prd/PRD-master.md
     y recibe su spec con AC en el rol leader. -->
