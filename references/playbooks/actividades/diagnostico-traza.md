# Actividad: diagnóstico desde una traza guardada

Hay un perfil, una traza o un volcado de un problema que ya pasó. Se diagnostica desde el archivo, sin acceso al proceso.

## Antes de leer

1. Anota de dónde salió el archivo: qué versión, qué ambiente, qué carga y cuánto duró la captura. Una traza sin contexto se lee mal.
2. Comprueba que mide lo que se pregunta: un perfil de CPU no explica una espera de red, y uno de memoria no explica una latencia.

## Lectura

3. Empieza por lo agregado: dónde se va el tiempo o la memoria en total. Después baja al detalle del camino más caro.
4. Separa el tiempo propio del tiempo de lo que llama: una función cara puede ser cara por lo que invoca.
5. Compara con una traza sana de la misma operación, si existe. Sin esa referencia, di que no la hay.
6. Cruza cada hallazgo con el código (`archivo:línea`) y con `porque.py` para saber cuándo cambió.

## Entrega

7. Escribe el informe con la pregunta, la respuesta y la evidencia: qué parte de la traza sostiene cada afirmación. Si es una investigación del backlog, va en `docs/investigacion-<id>.md`.
8. Lo que la traza no alcanza a mostrar se dice como no verificado, con la captura que haría falta.
