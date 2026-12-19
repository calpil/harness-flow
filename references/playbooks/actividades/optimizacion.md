# Actividad: optimización medida

Hacer algo más rápido, más liviano o más barato. Se trabaja como una feature cuyo spec tiene un AC `[rendimiento]`.

## El ciclo

1. **Define el número.** El AC dice qué se mide, con qué comando y qué valor hay que alcanzar: `- AC-1 [rendimiento]: el listado responde en menos de 200 ms con 10.000 filas. \`verificar: ...\``.
2. **Mide antes de tocar.** Corre el comando varias veces sobre la base y anota la mediana. Sin el número de antes, no hay mejora que mostrar.
3. **Encuentra dónde se va el tiempo.** Usa un profiler o trazas. No optimices lo que supones lento.
4. **Un cambio a la vez.** Cambia una cosa, vuelve a medir con el mismo comando y los mismos datos, y quédate con el cambio solo si el número mejora.
5. **Compara alternativas con la arena.** Si hay dos formas, `arena.py correr --metrica` las mide con el mismo comando.
6. **Deja la medición escrita.** En `docs/impl-<id>.md`, una sección `## Medicion` con el comando, el número de antes y el de después.

## Lo que el gate exige

- `gate.py revision` no aprueba una feature con un AC `[rendimiento]` si la evidencia no trae `## Medicion` con el número de antes y el de después.
- Los AC `[invariante]` prueban que el comportamiento no cambió: una optimización que cambia resultados es un bug.
