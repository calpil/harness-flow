#!/usr/bin/env python3
"""Paridad visual: compara capturas de la interfaz contra una imagen base, pixel a pixel.

  paridad.py comparar <base.png> <actual.png> [--umbral 0.01] [--tolerancia 8]
  paridad.py feature --feature <id> [--umbral 0.01]

Una feature con un AC `[visual]` guarda sus imagenes base en docs/visual/<id>/base/
(las aprueba quien escribe el spec) y el comando del AC deja las capturas nuevas, con
el mismo nombre, en docs/visual/<id>/actual/. `feature` compara cada par.

Se cuenta la fraccion de pixeles donde algun canal difiere en mas de `tolerancia`
(0 a 255). Falla si esa fraccion pasa el umbral (por defecto 1%, o
`rules.paridad_umbral`), si los tamaños difieren o si falta una captura. En los
proyectos con playbook lo corre `gate.py verify` (decision del usuario, 2026-12-19).

Lee PNG de 8 bits sin entrelazar (gris, RGB o RGBA, con o sin paleta): lo que
generan Playwright y los navegadores. No necesita librerias.
"""
from __future__ import annotations

import argparse
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

UMBRAL = 0.01
TOLERANCIA = 8
_CANALES = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}


class NoSoportado(ValueError):
    pass


def leer_png(ruta: Path) -> tuple[int, int, list[bytes]]:
    """(ancho, alto, filas RGBA). Cada fila son ancho*4 bytes."""
    datos = Path(ruta).read_bytes()
    if datos[:8] != b"\x89PNG\r\n\x1a\n":
        raise NoSoportado(f"{Path(ruta).name} no es un PNG")
    pos, idat, paleta, trns, cab = 8, [], None, None, None
    while pos < len(datos):
        largo, tipo = struct.unpack(">I4s", datos[pos:pos + 8])
        cuerpo = datos[pos + 8:pos + 8 + largo]
        pos += 12 + largo
        if tipo == b"IHDR":
            cab = struct.unpack(">IIBBBBB", cuerpo)
        elif tipo == b"PLTE":
            paleta = cuerpo
        elif tipo == b"tRNS":
            trns = cuerpo
        elif tipo == b"IDAT":
            idat.append(cuerpo)
        elif tipo == b"IEND":
            break
    if cab is None:
        raise NoSoportado(f"{Path(ruta).name}: PNG sin cabecera")
    ancho, alto, bits, color, _, _, entrelazado = cab
    if bits != 8 or entrelazado or color not in _CANALES:
        raise NoSoportado(f"{Path(ruta).name}: solo PNG de 8 bits sin entrelazar (bits={bits}, color={color}, "
                          f"entrelazado={entrelazado})")
    n = _CANALES[color]
    crudo = zlib.decompress(b"".join(idat))
    paso = ancho * n
    filas, previa = [], bytearray(paso)
    for y in range(alto):
        ini = y * (paso + 1)
        filtro, linea = crudo[ini], bytearray(crudo[ini + 1:ini + 1 + paso])
        if filtro == 1:
            for i in range(n, paso):
                linea[i] = (linea[i] + linea[i - n]) & 255
        elif filtro == 2:
            for i in range(paso):
                linea[i] = (linea[i] + previa[i]) & 255
        elif filtro == 3:
            for i in range(paso):
                izq = linea[i - n] if i >= n else 0
                linea[i] = (linea[i] + ((izq + previa[i]) >> 1)) & 255
        elif filtro == 4:
            for i in range(paso):
                a = linea[i - n] if i >= n else 0
                b, c = previa[i], (previa[i - n] if i >= n else 0)
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                linea[i] = (linea[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        elif filtro != 0:
            raise NoSoportado(f"{Path(ruta).name}: filtro PNG desconocido ({filtro})")
        previa = linea
        filas.append(_a_rgba(bytes(linea), color, paleta, trns))
    return ancho, alto, filas


def _a_rgba(linea: bytes, color: int, paleta: bytes | None, trns: bytes | None) -> bytes:
    if color == 6:
        return linea
    out = bytearray()
    if color == 2:
        for i in range(0, len(linea), 3):
            out += linea[i:i + 3] + b"\xff"
    elif color == 0:
        for v in linea:
            out += bytes((v, v, v, 255))
    elif color == 4:
        for i in range(0, len(linea), 2):
            out += bytes((linea[i], linea[i], linea[i], linea[i + 1]))
    else:                                           # paleta
        if paleta is None:
            raise NoSoportado("PNG con paleta y sin PLTE")
        for v in linea:
            alfa = trns[v] if trns and v < len(trns) else 255
            out += paleta[v * 3:v * 3 + 3] + bytes((alfa,))
    return bytes(out)


def comparar(base: Path, actual: Path, tolerancia: int = TOLERANCIA) -> dict:
    """{ok_tamano, pixeles, distintos, fraccion}."""
    a1, h1, f1 = leer_png(base)
    a2, h2, f2 = leer_png(actual)
    if (a1, h1) != (a2, h2):
        return {"ok_tamano": False, "base": (a1, h1), "actual": (a2, h2), "pixeles": a1 * h1, "distintos": a1 * h1,
                "fraccion": 1.0}
    distintos = 0
    for fila_a, fila_b in zip(f1, f2):
        if fila_a == fila_b:
            continue
        for i in range(0, len(fila_a), 4):
            if fila_a[i:i + 4] != fila_b[i:i + 4] and any(abs(fila_a[i + k] - fila_b[i + k]) > tolerancia for k in range(4)):
                distintos += 1
    total = a1 * h1
    return {"ok_tamano": True, "pixeles": total, "distintos": distintos, "fraccion": distintos / total if total else 0.0}


def carpeta(p: dict, f: dict) -> Path:
    return p["docs"] / "visual" / str(f["id"])


def umbral_de(rules: dict | None, pedido: float | None = None) -> float:
    v = pedido if pedido is not None else (rules or {}).get("paridad_umbral", UMBRAL)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not 0 <= v <= 1:
        raise ValueError(f"umbral de paridad invalido ({v!r}): un numero entre 0 y 1")
    return float(v)


def problemas(p: dict, data: dict, f: dict, umbral: float | None = None) -> tuple[list[str], list[str]]:
    """(lo que impide dar por buena la paridad visual, lineas de detalle)."""
    u = umbral_de(data.get("rules"), umbral)
    base, actual = carpeta(p, f) / "base", carpeta(p, f) / "actual"
    bases = sorted(base.glob("*.png")) if base.is_dir() else []
    if not bases:
        return [f"un AC [visual] necesita al menos una imagen base en docs/visual/{f['id']}/base/"], []
    faltas, detalle = [], []
    for b in bases:
        a = actual / b.name
        if not a.is_file():
            faltas.append(f"falta la captura docs/visual/{f['id']}/actual/{b.name}: el comando del AC [visual] la genera")
            continue
        try:
            r = comparar(b, a)
        except NoSoportado as exc:
            faltas.append(str(exc))
            continue
        if not r["ok_tamano"]:
            faltas.append(f"{b.name}: el tamaño cambio ({r['base'][0]}x{r['base'][1]} -> {r['actual'][0]}x{r['actual'][1]})")
        elif r["fraccion"] > u:
            faltas.append(f"{b.name}: {r['fraccion']:.2%} de los pixeles difiere (umbral {u:.2%})")
        else:
            detalle.append(f"{b.name}: {r['fraccion']:.3%} de diferencia (umbral {u:.2%})")
    return faltas, detalle


def cmd_comparar(a) -> None:
    try:
        r = comparar(Path(a.base), Path(a.actual), a.tolerancia)
    except (NoSoportado, OSError) as exc:
        sys.exit(f"[!!] {exc}")
    if not r["ok_tamano"]:
        sys.exit(f"[!!] tamaños distintos: base {r['base'][0]}x{r['base'][1]}, actual {r['actual'][0]}x{r['actual'][1]}")
    print(f"{r['distintos']} de {r['pixeles']} pixeles difieren ({r['fraccion']:.3%}); umbral {a.umbral:.2%}")
    if r["fraccion"] > a.umbral:
        sys.exit(1)


def cmd_feature(a) -> None:
    from comun import get_feature, load_backlog, paths
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    try:
        faltas, detalle = problemas(p, data, f, a.umbral)
    except ValueError as exc:
        sys.exit(f"[!!] {exc}")
    for x in detalle:
        print(f"[ok] {x}")
    for x in faltas:
        print(f"[!!] {x}")
    if faltas:
        sys.exit(1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("comparar")
    s.add_argument("base")
    s.add_argument("actual")
    s.add_argument("--umbral", type=float, default=UMBRAL)
    s.add_argument("--tolerancia", type=int, default=TOLERANCIA)
    s.set_defaults(fn=cmd_comparar)
    s = sub.add_parser("feature")
    s.add_argument("--feature", required=True)
    s.add_argument("--umbral", type=float)
    s.set_defaults(fn=cmd_feature)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
