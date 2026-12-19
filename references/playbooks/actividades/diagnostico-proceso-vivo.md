# Actividad: diagnóstico de un proceso vivo

Un proceso que está corriendo se comporta mal ahora: consume CPU sin parar, pierde memoria, se cuelga o responde lento. Se diagnostica mirándolo, sin arreglar nada todavía.

## Antes de tocar

1. Di qué se observa y desde cuándo, con un número: CPU, memoria, latencia o tasa de errores.
2. No reinicies. Reiniciar borra la evidencia; si hay que hacerlo para proteger a los usuarios, captura primero lo del paso 3.
3. Captura el estado ahora: volcado de hilos o goroutines, perfil de CPU de unos segundos, uso de memoria por tipo, conexiones abiertas y los últimos logs. La skill `debug-targeted` del stack del repo dice qué herramienta usar.

## Diagnóstico

4. Toma dos capturas separadas por un rato y compáralas: lo que crece entre las dos es la pista, no lo que es grande.
5. Formula una hipótesis que explique el número del paso 1 y busca la captura que la confirme o la descarte. Una a la vez.
6. Ubica la causa en el código con `porque.py <archivo>`: qué feature lo cambió por última vez y qué se decidió.

## Entrega

7. Escribe qué pasa, con qué evidencia y qué no pudiste comprobar. Esta actividad no arregla.
8. El arreglo es un bug (`add.py --kind bug`), con la captura como reproducción. Si afecta a usuarios ahora, sigue el playbook de incidente.
