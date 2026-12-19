#!/usr/bin/env python3
"""Pasada anti-relleno: lo que el diff de una feature agrega y no deberia llegar al review.

  relleno.py check    --feature <id> [--json]
  relleno.py declarar --feature <id> --clave <clave> --motivo "<por que se queda>"

Busca, en las lineas que agrega la feature:
- codigo-comentado: un comentario que es una linea de codigo.
- depuracion: console.log, debugger, pdb, dbg!, var_dump, printStackTrace y similares.
- todo-sin-ficha: TODO, FIXME, XXX o HACK sin un #n, una clave de Jira o un enlace.
- comentario-redundante: un comentario corto que solo repite los nombres de la linea siguiente.
- prosa-de-relleno: frases de relleno en los documentos de la feature (impl, investigacion).

`gate.py revision` no sella un `approved` mientras haya hallazgos sin resolver
(decision del usuario, 2026-12-19). Uno legitimo se declara con su motivo y queda
en el backlog (`relleno_declarado`). Rige para los specs aprobados desde que existe
(marca `anti_relleno` de la feature).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from comun import get_feature, impl_path, load_backlog, now_iso, paths, save_backlog  # noqa: E402

COMENTARIO = {
    "//": {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".go", ".java", ".cs", ".kt", ".kts", ".swift",
           ".rs", ".c", ".h", ".cc", ".cpp", ".hpp", ".scss", ".dart", ".php", ".groovy", ".scala"},
    "#": {".py", ".rb", ".sh", ".bash", ".zsh", ".yaml", ".yml", ".toml", ".tf", ".ps1", ".r", ".pl", ".cfg"},
    "--": {".sql", ".lua", ".hs"},
}
DIRECTIVA = re.compile(r"^\s*(?:noqa|type:|pragma|eslint|prettier|@ts-|ts-|go:|\+build|nolint|istanbul|c8 |"
                       r"jscpd|#?region|#?endregion|fmt:|isort|mypy|pylint|shellcheck|!|-\*-|swiftlint|"
                       r"rubocop|sonar|NOSONAR|coverage|tslint|biome|deno-)", re.I)
_CLAVE_CODIGO = re.compile(
    r"^(?:if|for|while|return|const|let|var|def|class|import|from|func|public|private|protected|static|"
    r"await|async|try|catch|else|elif|switch|case|throw|raise|new|package|using|fn|val|struct|interface)\b")
_ASIGNACION = re.compile(r"^[A-Za-z_$][\w$.\[\]]*\s*(?:=(?!=)|\+=|-=|:=)\s*\S")
_PROSA = re.compile(r"(?:\b[A-Za-zÁÉÍÓÚáéíóúñÑ]+\b[ ,]+){4}\b[A-Za-zÁÉÍÓÚáéíóúñÑ]+\b")
_LLAMADA = re.compile(r"^[A-Za-z_$][\w$.]*\([^)]*\)\s*;?\s*$")
_PUNTUACION = re.compile(r"[(){};=<>\[\]]|:\s*$")


def _parece_codigo(cuerpo: str) -> bool:
    """Un comentario que es una linea de codigo. Prosa que empieza con 'if' o 'return' no cuenta:
    sin puntuacion de codigo (parentesis, llaves, =, ;, : final) se lee como frase."""
    if re.match(r"^[A-ZÁÉÍÓÚ][a-záéíóúñ]+\s+[a-záéíóúñ]+\s+[a-záéíóúñ]", cuerpo) or _PROSA.search(cuerpo):
        return False                       # cinco palabras seguidas: es una explicacion, no codigo
    if _ASIGNACION.match(cuerpo) or _LLAMADA.match(cuerpo):
        return True
    if re.search(r"[;{]\s*$", cuerpo) or re.fullmatch(r"\}\s*[;)]?", cuerpo):
        return True
    return bool(_CLAVE_CODIGO.match(cuerpo) and _PUNTUACION.search(cuerpo))


DEPURACION = [
    (re.compile(r"\bconsole\.(?:log|debug|trace|dir)\s*\("), {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}),
    (re.compile(r"^\s*debugger\s*;?\s*$"), {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}),
    (re.compile(r"\b(?:i?pdb)\.set_trace\s*\(|^\s*breakpoint\s*\(\s*\)|^\s*import\s+i?pdb\b"), {".py"}),
    (re.compile(r"\bbinding\.pry\b|^\s*byebug\b"), {".rb"}),
    (re.compile(r"\b(?:var_dump|print_r|dd)\s*\("), {".php"}),
    (re.compile(r"\bSystem\.(?:out|err)\.print|\.printStackTrace\s*\(\s*\)"), {".java", ".kt", ".groovy", ".scala"}),
    (re.compile(r"\bDebugger\.Break\s*\("), {".cs"}),
    (re.compile(r"\bdbg!\s*\("), {".rs"}),
    (re.compile(r"\b(?:debugPrint|dump)\s*\("), {".swift"}),
    (re.compile(r"\bspew\.Dump\s*\("), {".go"}),
]
GO_PRINT = re.compile(r"\bfmt\.Print(?:ln|f)?\s*\(")
TODO = re.compile(r"\b(?:TODO|FIXME|XXX|HACK)\b")
FICHA = re.compile(r"#\d+|\b[A-Z][A-Z0-9]+-\d+\b|https?://")
EXPLICA = re.compile(r"\b(?:porque|because|ya que|para que|so that|why|por que|ojo|nota|note|warning|cuidado|"
                     r"workaround|ver |see )\b", re.I)
VACIAS = {"the", "and", "for", "with", "from", "into", "this", "that", "los", "las", "del", "con", "para",
          "por", "una", "uno", "que", "por", "sin", "sobre"}
PROSA = re.compile(
    r"\b(?:cabe (?:destacar|mencionar|se[nñ]alar|resaltar)|es importante (?:destacar|mencionar|se[nñ]alar|notar|resaltar)"
    r"|vale la pena (?:mencionar|destacar)|en resumen,|en conclusi[oó]n|sin lugar a dudas"
    r"|a continuaci[oó]n se (?:presenta|detalla|describe)n?|como se mencion[oó] anteriormente"
    r"|robust[oa] y escalable|de manera (?:eficiente|robusta|integral)|soluci[oó]n (?:integral|robusta)"
    r"|juega un papel (?:fundamental|crucial|clave)|en el mundo actual"
    r"|it(?:'s| is) worth noting|it is important to note|in conclusion|in summary,|seamless(?:ly)?"
    r"|leverag(?:e|ing) the power|\bdelve\b|comprehensive solution|robust and scalable"
    r"|plays? a (?:crucial|vital|pivotal|key) role|in today's)", re.I)

REGLAS = {
    "codigo-comentado": "codigo comentado: si no se usa, se borra; git lo recuerda",
    "depuracion": "rastro de depuracion: se quita antes del review",
    "todo-sin-ficha": "TODO sin ficha: o se hace ahora, o se anota como hallazgo y se cita su #n",
    "comentario-redundante": "el comentario repite lo que dice el codigo: se borra o explica el por que",
    "prosa-de-relleno": "frase de relleno: dila directa o borrala",
}


def _ext(archivo: str) -> str:
    return Path(archivo).suffix.lower()


def _marca(ext: str) -> str | None:
    return next((m for m, exts in COMENTARIO.items() if ext in exts), None)


def _cuerpo_comentario(linea: str, marca: str) -> str | None:
    s = linea.strip()
    if s.startswith("/*") and s.endswith("*/") and marca == "//":
        return s[2:-2].strip()
    if s.startswith(marca) and not (marca == "#" and s.startswith("#!")):
        return s[len(marca):].strip().lstrip("/#- ").strip()
    return None


def _palabras(texto: str) -> list[str]:
    return [w.lower() for w in re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]{3,}", texto) if w.lower() not in VACIAS]


def _identificadores(codigo: str) -> set[str]:
    out = set()
    for tok in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", codigo):
        for parte in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", tok.replace("_", " ")):
            out.add(parte.lower())
        out.add(tok.lower())
    return out


def _clave(repo: str, archivo: str, regla: str, texto: str) -> str:
    return hashlib.sha1(f"{repo}|{archivo}|{regla}|{texto.strip()}".encode("utf-8")).hexdigest()[:10]


def _hallazgo(repo: str, archivo: str, linea: int, regla: str, texto: str) -> dict:
    return {"clave": _clave(repo, archivo, regla, texto), "regla": regla, "repo": repo, "archivo": archivo,
            "linea": linea, "texto": texto.strip()[:160], "mensaje": REGLAS[regla]}


def en_lineas(repo: str, agregadas: list[tuple[str, int, str]]) -> list[dict]:
    """Hallazgos en las lineas agregadas de un diff: [(archivo, n, texto)]."""
    out = []
    por_archivo: dict[str, list[tuple[int, str]]] = {}
    for archivo, n, t in agregadas:
        por_archivo.setdefault(archivo, []).append((n, t))
    for archivo, lineas in por_archivo.items():
        ext = _ext(archivo)
        marca = _marca(ext)
        siguientes = {n: t for n, t in lineas}
        for n, t in lineas:
            for rx, exts in DEPURACION:
                if ext in exts and rx.search(t):
                    out.append(_hallazgo(repo, archivo, n, "depuracion", t))
                    break
            else:
                if ext == ".go" and GO_PRINT.search(t) and not (archivo.endswith("main.go") or "/cmd/" in f"/{archivo}"):
                    out.append(_hallazgo(repo, archivo, n, "depuracion", t))
            if not marca:
                continue
            cuerpo = _cuerpo_comentario(t, marca)
            if TODO.search(t) and (cuerpo is not None or re.search(rf"{re.escape(marca)}.*\b(?:TODO|FIXME|XXX|HACK)\b", t)) \
                    and not FICHA.search(t):
                out.append(_hallazgo(repo, archivo, n, "todo-sin-ficha", t))
                continue
            if cuerpo is None or not cuerpo or DIRECTIVA.match(cuerpo):
                continue
            if _parece_codigo(cuerpo):
                out.append(_hallazgo(repo, archivo, n, "codigo-comentado", t))
                continue
            sig = siguientes.get(n + 1)
            if sig is not None and _cuerpo_comentario(sig, marca) is None and sig.strip() and not EXPLICA.search(cuerpo):
                palabras = _palabras(cuerpo)
                if " " in cuerpo.strip() and 2 <= len(palabras) <= 8 and set(palabras) <= _identificadores(sig):
                    out.append(_hallazgo(repo, archivo, n, "comentario-redundante", t))
    return out


def en_documento(archivo: str, texto: str) -> list[dict]:
    out = []
    fence = False
    for n, t in enumerate(texto.splitlines(), 1):
        if t.lstrip().startswith("```"):
            fence = not fence
            continue
        if not fence and PROSA.search(t):
            out.append(_hallazgo("", archivo, n, "prosa-de-relleno", t))
    return out


def hallazgos(p: dict, data: dict, f: dict) -> tuple[list[dict], list[str]]:
    """(hallazgos de la feature, errores de medicion)."""
    import seguridad
    res = seguridad.auditar_diff_feature(p, data, f)
    out = []
    for repo, diff in res["diffs"]:
        _, agregadas = seguridad.iterar_diff_unificado(diff)
        out += en_lineas(repo, [(a, n, t) for a, n, t in agregadas if not a.endswith(".md")])
    docs = [impl_path(p, f), p["docs"] / f"investigacion-{f['id']}.md"]
    for d in docs:
        if d.is_file():
            out += en_documento(f"docs/{d.name}", d.read_text(encoding="utf-8"))
    return out, list(res["errores_medicion"])


def pendientes(p: dict, data: dict, f: dict) -> tuple[list[dict], list[str]]:
    todos, errores = hallazgos(p, data, f)
    declarados = f.get("relleno_declarado") or {}
    return [h for h in todos if h["clave"] not in declarados], errores


def lineas_pendientes(hs: list[dict]) -> list[str]:
    out = []
    for h in hs:
        loc = f"{h['repo']}/{h['archivo']}" if h["repo"] else h["archivo"]
        out.append(f"[{h['clave']}] {loc}:{h['linea']} ({h['regla']}) {h['texto'][:90]}")
    return out


def cmd_check(a) -> None:
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    hs, errores = pendientes(p, data, f)
    if a.json:
        print(json.dumps({"pendientes": hs, "errores_medicion": errores}, ensure_ascii=False, indent=2))
    else:
        for e in errores:
            print(f"[!]  sin medir: {e}")
        if not hs:
            print(f"[ok] #{f['id']}: sin relleno pendiente"
                  + (f" ({len(f.get('relleno_declarado') or {})} declarado(s))" if f.get("relleno_declarado") else ""))
        else:
            print(f"[!!] #{f['id']}: {len(hs)} hallazgo(s) de relleno")
            por_regla: dict[str, list[dict]] = {}
            for h in hs:
                por_regla.setdefault(h["regla"], []).append(h)
            for regla, xs in por_regla.items():
                print(f"\n-- {regla}: {REGLAS[regla]}")
                for ln in lineas_pendientes(xs):
                    print(f"   {ln}")
            print(f"\n     Limpia el codigo. Si alguno es legitimo: relleno.py declarar --feature {f['id']} "
                  "--clave <clave> --motivo \"<por que se queda>\"")
    if hs:
        sys.exit(1)


def cmd_declarar(a) -> None:
    if len((a.motivo or "").strip()) < 10:
        sys.exit("[!!] el motivo tiene que explicar por que se queda (10 caracteres o mas)")
    p = paths()
    data = load_backlog(p)
    f = get_feature(data, a.feature)
    todos, _ = hallazgos(p, data, f)
    h = next((x for x in todos if x["clave"] == a.clave), None)
    if h is None:
        sys.exit(f"[!!] no hay un hallazgo con clave {a.clave} en #{f['id']} (relleno.py check --feature {f['id']})")
    import getpass
    f.setdefault("relleno_declarado", {})[a.clave] = {
        "motivo": a.motivo.strip(), "regla": h["regla"], "archivo": h["archivo"], "texto": h["texto"],
        "por": getpass.getuser(), "at": now_iso()}
    save_backlog(p, data)
    print(f"[ok] {a.clave} declarado en #{f['id']}: {h['regla']} en {h['archivo']}:{h['linea']}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("--feature", required=True)
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_check)
    d = sub.add_parser("declarar")
    d.add_argument("--feature", required=True)
    d.add_argument("--clave", required=True)
    d.add_argument("--motivo", required=True)
    d.set_defaults(fn=cmd_declarar)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
