# Auditoría Técnica Profunda — `harness-flow`

- **Fecha:** 2026-11-22
- **Commit auditado:** `98403d8` (`main`)
- **Alcance:** 41 scripts Python en `scripts/` (~23 720 líneas), 25 validadores y manifiestos en `assets/stacks/*/`, pruebas en `tests/` y contratos documentados en `SKILL.md` / `references/`.
- **Metodología:** Revisión manual de código fuente, escaneo AST transversal y **reproducción aislada determinista** de cada hallazgo (cero falsos positivos reportados).

> [!IMPORTANT]
> Todos los hallazgos de este reporte fueron verificados directamente contra el código actual y reproducidos en entornos temporales aislados. El patrón más serio encontrado es la presencia de **falsos verdes en gates de seguridad, guardrails y arquitectura** (violando el principio rector del propio arnés en [`references/lecciones-del-arnes.md`](../references/lecciones-del-arnes.md)).

---

## Resumen Ejecutivo

| Severidad | Cantidad | Categorías principales |
| --- | :---: | --- |
| **CRÍTICO / BLOQUEANTE** | **5** | Bypass de guardrails y OWASP A02, falsos verdes en arquitectura, contaminación de Python global, suite de tests rota |
| **ALTO / MAYOR** | **9** | Regresión Atlassian (`code == 0`), pérdida de outbox, rollback incompleto, filtro roto por `.lstrip()`, corrupción YAML en skills, path traversal, bypass de citas en `retiros.py`, falso PASS en `evals.py`, `pre-push` roto en repos `main` |
| **MEDIO** | **7** | Parseo de AC/reproducción/comentarios HTML/fences, fuga de rutas absolutas en `comprobacion.py`, hallazgos invisibles en monorepos, DAST exit 0 ante error, inconsistencias de `HARNESS_SIN_*` y `worktree`/`sync_remoto` |
| **BAJO / PORTABILIDAD** | **3 grupos** | Fugas de conexión y `LIKE` sin escapar en `hub.py`, bugs Windows/espacios, detalles de idempotencia y symlinks |

---

## 1. Hallazgos CRÍTICOS / BLOQUEANTES

### C-1. Bypass total de Guardrails y escáner OWASP A02 en archivos con nombres no-ASCII y líneas iniciadas con `++`

- **Ubicación:**
  - [`scripts/guardrails.py#L378-L395`](../scripts/guardrails.py#L378-L395), [`#L527-L536`](../scripts/guardrails.py#L527-L536), [`#L999-L1000`](../scripts/guardrails.py#L999-L1000)
  - [`scripts/seguridad.py#L300-L320`](../scripts/seguridad.py#L300-L320), [`#L359-L365`](../scripts/seguridad.py#L359-L365)
- **Causa raíz:**
  1. Ninguna invocación de `git diff` pasa `-c core.quotepath=false`. Por defecto Git entrecomilla y escapa en octal rutas con caracteres no-ASCII (muy frecuente en proyectos en español: `diseño.ts`, `configuración.py`, `añadir.go`): emite `+++ "b/src/dise\303\261o.ts"`. Como ambos parsers verifican `raw.startswith("+++ b/")`, el encabezado **no coincide**. Si es el primer archivo del diff (`archivo_actual is None`), todas sus líneas se ignoran; si había un archivo previo, sus líneas se atribuyen al archivo anterior con extensión y líneas incorrectas.
  2. La guarda `if raw.startswith("+") and not raw.startswith("+++"):` descarta silenciosamente cualquier línea agregada en el código fuente que comience por `++` (p. ej. `++i; eval(...)` o `++j; const key = ...`), porque en unified diff se serializa como `+++...`.
  3. El `elif not raw.startswith("-"): linea_actual += 1` incrementa el contador ante `\ No newline at end of file` y ante cabeceras intermedias del diff, desfasando las líneas reportadas (y rompiendo `git blame -L` en el hook `pre-push`).
  4. `seguridad._git_diff_repo()` usa `text=True` sin `errors="replace"` y solo atrapa `(OSError, subprocess.TimeoutExpired)`: un diff con bytes no-UTF-8 (p. ej. CSV latin-1) lanza `UnicodeDecodeError` no capturado y tumba `gate.py verify` y `gate.py close`.
- **Reproducción verificada:** Un commit que añade `src/diseño.ts` con `eval("1+1")` y `-----BEGIN RSA PRIVATE KEY-----` produce `+++ "b/src/dise\303\261o.ts"` y arroja **`guardrails_bloqueos=0` y `sec_secrets=0`** (verde falso total). Un diff con `+++i; eval('pwn');` y una clave privada PEM en la segunda línea también devuelve `[]` en ambos escáneres.
- **Corrección propuesta:**
  - Pasar `-c core.quotepath=false` en todos los `git diff` y además parsear de forma segura cabeceras entrecomilladas si el diff viene de fuera.
  - Usar un parser de estado de hunk explícito (rastrear `en_hunk`, decrementar contadores del encabezado `@@ -a,b +c,d @@`, ignorar líneas `\ `) para que una línea de código `+++...` dentro del hunk sí se procese como `+` (`linea = raw[1:]`) y nunca secuestre `archivo_actual`.
  - Agregar `encoding="utf-8", errors="replace"` en `seguridad._git_diff_repo()` y `guardrails.py`.

---

### C-2. Falso verde en `stack.py verificar` ante fallo/crash de `check-architecture.py`, y 3 validadores que devuelven `[OK]` en directorios vacíos o inexistentes

- **Ubicación:**
  - [`scripts/stack.py#L546-L561`](../scripts/stack.py#L546-L561), [`#L606`](../scripts/stack.py#L606), [`#L1994`](../scripts/stack.py#L1994)
  - [`assets/stacks/nestjs-hexagonal/scripts/check-architecture.py#L33-L100`](../assets/stacks/nestjs-hexagonal/scripts/check-architecture.py#L33-L100)
  - [`assets/stacks/python-dataproduct/scripts/check-architecture.py#L45-L106`](../assets/stacks/python-dataproduct/scripts/check-architecture.py#L45-L106)
  - [`assets/stacks/springboot-hexagonal/scripts/check-architecture.py#L34-L111`](../assets/stacks/springboot-hexagonal/scripts/check-architecture.py#L34-L111)
- **Causa raíz:**
  1. En `stack.py:555-560`, cuando `check-architecture.py` retorna `code != 0`, solo se agregan a `arch_errors` y `findings` las líneas que empiezan por `"  - "`. Si el validador crashea (traceback, timeout exit 124, `SyntaxError`, error sin viñeta), `arch_ok` queda `False` pero `findings` sigue vacío y la línea 606 calcula `compliant = (len(findings) == 0)` -> **`True`** (`exit 0`). Lo mismo ocurre en `auto_normalizar_y_asegurar_cumplimiento` (L1994), que exige `not diag["architecture_ok"] and diag["architecture_errors"]`.
  2. A la inversa, `nestjs-hexagonal`, `python-dataproduct` y `springboot-hexagonal` imprimen sus advertencias bajo `[!] Advertencias de arquitectura:\n  - ...`:
     - Si el script sale `0`, `stack.py:553` solo busca `[WARN]` o `"NO medid"`, así que descarta esas advertencias.
     - Si el script sale `1`, `stack.py:558` captura **también los bullets `"  - "` de advertencias** como si fueran errores bloqueantes (`architecture_errors`).
  3. Los tres validadores mencionados nunca comprueban si `--repo` existe ni si encontraron archivos fuente: ejecutados contra `/tmp/inexistente` o una carpeta vacía devuelven **`rc=0` (`[OK]`)**. Además:
     - `nestjs-hexagonal/check-architecture.py` promete en su docstring (L8) *"Tests deterministas: sin llamadas a sleep o setTimeout arbitrarios"*, pero **esa regla no está implementada en ningún lugar del archivo**.
     - `springboot-hexagonal/check-architecture.py:81` tiene el typo `and not imp.endswith(".ports..")` (doble punto, siempre `False`).
     - `python-dataproduct/check-architecture.py:40` silencia `SyntaxError` en `ast.parse()` con `except Exception: pass` (un archivo de dominio roto sintácticamente pasa limpio) y en L55 no excluye `.git`, `node_modules`, `__pycache__`, `build`, `dist` ni `env/`.
- **Reproducción verificada:**
  - Con `check-architecture.py` devolviendo `(1, "Traceback...\nSyntaxError")`, `verificar_cumplimiento()` devolvió `architecture_ok=False, compliant=True, findings=[]`.
  - Ejecutando los 12 `check-architecture.py` contra un directorio vacío y contra un directorio inexistente, `nestjs-hexagonal`, `python-dataproduct` y `springboot-hexagonal` devolvieron `rc=0` con `[OK]`.
- **Corrección propuesta:**
  - En `stack.py:555-560`: si `code != 0` y no se parseó ningún bullet de error, agregar el error crudo/código de salida a `arch_errors` y `findings`; y calcular `compliant = (len(findings) == 0) and arch_ok`. Parsear la sección de errores separada de la de advertencias (o estandarizar prefijos `[WARN]` vs `[ERR]` / JSON).
  - En todos los `check-architecture.py`: fallar cerrado (`exit 2`) si `--repo` no es un directorio existente, emitir `[WARN]` explícito si no se encontraron archivos fuente que medir, corregir `.ports..`, implementar el check de `sleep`/`setTimeout` en NestJS y reportar errores de sintaxis en Python.

---

### C-3. `entorno.py --instalar-deps` puede instalar `psycopg` en el Python global o en el venv del proyecto del usuario

- **Ubicación:** [`scripts/entorno.py#L264-L276`](../scripts/entorno.py#L264-L276)
- **Causa raíz:**
  ```python
  if py.resolve() != _bin_python(venv_neutro()).resolve():
      venv = venv_neutro()
      r = subprocess.run([str(py), "-m", "venv", str(venv)], stdout=sys.stderr)
      ...
      py = _bin_python(venv)
  r = subprocess.run([str(py), "-m", "pip", "install", "psycopg[binary]"], stdout=sys.stderr)
  ```
  En macOS y Linux, `python -m venv` crea `venv/bin/python` como **symlink** al binario base (`/opt/homebrew/bin/python3.x` o `/usr/bin/python3`). Si `~/.harness-flow/venv` ya existe (p. ej. creado previamente sin `psycopg`) y `py` es el Python del sistema (`HARNESS_PYTHON=...`) o el venv del proyecto del usuario (que apunta al mismo binario base), entonces **`py.resolve() == _bin_python(venv_neutro()).resolve()` es `True`**. El bloque `if` se omite y `pip install psycopg[binary]` corre directamente sobre el intérprete del sistema/proyecto, violando el contrato declarado en las líneas 265–267.
- **Reproducción verificada:** Al crear un venv temporal con `sys.executable -m venv`, `venv_py.is_symlink() == True` y `Path(sys.executable).resolve() == venv_py.resolve()` dio `True`.
- **Corrección propuesta:** Comparar las rutas **sin resolver el symlink final del binario** (comparando `py.parent.resolve() != _bin_python(venv_neutro()).parent.resolve()` o `os.path.abspath(py) != os.path.abspath(_bin_python(venv_neutro()))`), y crear el venv solo si `_bin_python(venv)` aún no existe.

---

### C-4. `guardrails.py check --feature <id>` ignora cambios sin commitear (contradiciendo el brief) y traga fallos multi-repo / ramas base como falso verde

- **Ubicación:**
  - [`scripts/guardrails.py#L549-L587`](../scripts/guardrails.py#L549-L587), [`#L619`](../scripts/guardrails.py#L619)
  - [`scripts/seguridad.py#L350-L365`](../scripts/seguridad.py#L350-L365), [`#L380-L386`](../scripts/seguridad.py#L380-L386)
- **Causa raíz:**
  1. `guardrails.lineas_brief()` (L619) instruye explícitamente al agente: `comprueba antes de commitear: guardrails.py check --feature <id>`. Sin embargo, `auditar_feature()` (L582) llama a `seguridad._git_diff_repo(arbol, base, "HEAD")`, que solo compara `base..HEAD` (commits ya confirmados) e **ignora por completo el working tree y el staging area**.
  2. En `auditar_feature()` (L553) y `seguridad.auditar_diff_feature()` (L384), un `except Exception:` ante fallo de `multirepo.check_registered()` devuelve diccionarios vacíos (`bloqueos=[]`, `errores_medicion=[]`, `secrets=[]`) -> **falso verde**.
  3. En repos donde la rama base es `main` (sin `develop`) y la feature no tiene `base_sha`/`base_branch`, el fallback `"develop"` hace fallar `git diff` con código 128 y `_git_diff_repo()` retorna `""` sin reportar error de medición -> **falso verde** en ambos escáneres.
- **Reproducción verificada:** Con `app.js` sin commitear conteniendo `eval('danger');`, `guardrails.auditar_feature()` devolvió `bloqueos=[]`. Con `multi_repo: {"corrupt": True}`, `auditar_feature()` y `auditar_diff_feature()` devolvieron todo vacío sin errores.
- **Corrección propuesta:**
  - En `guardrails.py check --feature` (modo pre-commit / verify), incluir también cambios staged y unstaged (`git diff <merge-base>` en vez de `<merge-base> HEAD`, o sumar archivos untracked no ignorados).
  - Nunca devolver vacío ante errores de `check_registered` o `git diff`: propagar en `errores_medicion` (exit 2) para fallar cerrado.

---

### C-5. Suite de tests `tests/test_autonomia_decisiones.py` rota por orden de imports

- **Ubicación:** [`tests/test_autonomia_decisiones.py#L28-L30`](../tests/test_autonomia_decisiones.py#L28-L30)
- **Causa raíz:** La línea 28 ejecuta `import evals` **antes** de la línea 30 (`from test_mecanismos_autonomia import ...`, que añade `scripts/` a `sys.path`), y el archivo no agrega `scripts/` a `sys.path` por sí mismo.
- **Reproducción verificada:** `python3 -m unittest discover -s tests` y `python3 -m unittest tests/test_autonomia_decisiones.py` fallan inmediatamente con `ModuleNotFoundError: No module named 'evals'` (`rc=1`).
- **Corrección propuesta:** Insertar `sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))` (o mover el import de `evals` después del setup de `sys.path`) al inicio del módulo de test.

---

## 2. Hallazgos ALTOS / MAYORES

### A-1. `atlassian.py`: regresión de `code == 0` en subtasks, pérdida de datos por sobreescritura en `outbox`, y match por subcadena en AC

- **Ubicación:** [`scripts/atlassian.py#L94-L100`](../scripts/atlassian.py#L94-L100), [`#L234-L248`](../scripts/atlassian.py#L234-L248)
- **Causa raíz:**
  1. **L242 (`if code < 300:`):** `api()` devuelve `code = 0` ante excepciones de red/timeout/DNS (L62). La creación del issue padre (L223) protege explícitamente `if code >= 300 or code == 0:` (lección documentada en [`references/lecciones-del-arnes.md#L43-L45`](../references/lecciones-del-arnes.md#L43-L45)), pero la creación de subtasks en L242 omitió `and code != 0`. Ante un fallo de red persiste `creadas[ac] = None` en `jira_ac_keys`; en reintentos, L235 (`if ac in creadas: continue`) salta permanentemente ese AC.
  2. **L96 (`n = len(list(d.glob("*.json"))) + 1`):** Si existían `0001-jira-upsert.json` y `0002-jira-upsert.json` y el usuario drenó/borró `0001`, el siguiente `_intent()` calcula `n = 1 + 1 = 2` y **sobreescribe silenciosamente `0002-jira-upsert.json`**, perdiendo el intent pendiente.
  3. **L237 (`if ac in l`):** Busca el AC por subcadena cruda en vez de usar `comun.spec_ac_lineas(stext)`. Buscar `"AC-1"` captura `"- AC-10: ..."` si aparece antes.
- **Reproducción verificada:** Las tres fallas se reprodujeron en aislamiento (`creadas[ac]=None`, `0002-jira-upsert.json` sobreescrito con feature 3, y `AC-1` matcheando `AC-10`).
- **Corrección propuesta:** Exigir `if 200 <= code < 300 and r.get("key"):` en L242 (y en L235 verificar `if creadas.get(ac):`); calcular `n = max(prefijos_numéricos, default=0) + 1` o usar timestamp + UUID con `open("x")` en `_intent()`; usar `spec_ac_lineas(stext)` en L237.

---

### A-2. Rollback incompleto en `cierre_local.transaction()` al cerrar una feature

- **Ubicación:** [`scripts/cierre_local.py#L24-L28`](../scripts/cierre_local.py#L24-L28), [`scripts/gate.py#L1333-L1336`](../scripts/gate.py#L1333-L1336), [`scripts/gate.py#L1620-L1657`](../scripts/gate.py#L1620-L1657)
- **Causa raíz:**
  1. Dentro de `with transaction(p, fid):`, `gate.py:1639` invoca `arquitectura.al_cerrar(p, data, f)`, que escribe `harness/arquitectura-base.json`. Sin embargo, `cierre_local.outputs(p, fid)` solo protege `feature_list.json`, `history.md`, `current-<fid>.md`, `PRD-master.md` y `sdd.md`. Si `documentacion.sync()`, la validación de `protected_snapshot` (L1650) o `atlassian.cmd_push()` (L1656) fallan, `feature_list.json` se revierte pero **`harness/arquitectura-base.json` queda mutado**.
  2. Además, `preflight()` no valida `arquitectura-base.json` contra symlinks.
- **Corrección propuesta:** Incluir `p["harness"] / "arquitectura-base.json"` en `cierre_local.outputs(p, fid)`.

---

### A-3. Filtro `_PREFIJOS_RUIDO_SUPERFICIE` en `contexto.superficie()` es código muerto por `.lstrip("./")`

- **Ubicación:** [`scripts/contexto.py#L1194`](../scripts/contexto.py#L1194), [`#L1227-L1240`](../scripts/contexto.py#L1227-L1240)
- **Causa raíz:**
  ```python
  _PREFIJOS_RUIDO_SUPERFICIE = ("docs/vault/", ".claude/", ".agents/", ".gemini/", ".grok/")
  ...
  ruta = str(n.get("source_file") or "").replace("\\", "/").lstrip("./")
  if not ruta or ruta.startswith(_PREFIJOS_RUIDO_SUPERFICIE):
  ```
  `str.lstrip("./")` elimina cualquier conjunto de caracteres `.` y `/` del principio, **no el prefijo `"./"`**. Así `.claude/rules/arch.md` pasa a `claude/rules/arch.md`, `.agents/skills/s/SKILL.md` pasa a `agents/skills/s/SKILL.md`, etc. Ninguna de las 4 carpetas ocultas puede volver a coincidir con `_PREFIJOS_RUIDO_SUPERFICIE`, y además las rutas que se filtran al brief salen mutiladas (sin el punto inicial).
- **Reproducción verificada:** `contexto.superficie()` sobre nodos en `.claude/rules/arch.md` y `.agents/skills/s/SKILL.md` devolvió `archivos=['claude/rules/arch.md', 'agents/skills/s/SKILL.md']`.
- **Corrección propuesta:** Reemplazar `.lstrip("./")` por un helper que solo quite prefijos `"./"` y `"/"` explícitos (`while ruta.startswith("./"): ruta = ruta[2:]`; `ruta = ruta.lstrip("/")`).

---

### A-4. Corrupción de frontmatter YAML al parchear skills en `gemini_sesion.py` / `grok_sesion.py` (y 19 skills base con `: ` sin comillas)

- **Ubicación:**
  - [`scripts/gemini_sesion.py#L312-L321`](../scripts/gemini_sesion.py#L312-L321)
  - [`scripts/grok_sesion.py#L234-L243`](../scripts/grok_sesion.py#L234-L243)
  - 15 skills con `description` entrecomillada (p. ej. [`assets/stacks/springboot-hexagonal/skills/add-api-endpoint/SKILL.md#L1-L5`](../assets/stacks/springboot-hexagonal/skills/add-api-endpoint/SKILL.md#L1-L5)) y 19 skills con `: ` sin comillas (p. ej. [`assets/stacks/angular-product/skills/security-review/SKILL.md#L1-L5`](../assets/stacks/angular-product/skills/security-review/SKILL.md#L1-L5)).
- **Causa raíz:** `_parchear_skill()` construye `linea = f"description: {prefijo} {valor}"` sin detectar si `valor` está delimitado por comillas ni re-escaparlo. Sobre `description: "Design and implement..."` produce:
  ```yaml
  description: Stack springboot-hexagonal. "Design and implement... : ..."
  ```
  que es **YAML inválido** (comillas dentro de un escalar sin comillas y/o `: ` sin comillas), haciendo fallar parsers YAML estrictos en AGY, Gemini CLI y Grok.
- **Reproducción verificada:** 15 `SKILL.md` reales con descripción válida entrecomillada quedan corruptos tras `_parchear_skill()`; además 19 `SKILL.md` originales ya contienen `: ` sin comillas en `description:`.
- **Corrección propuesta:** Si `valor` está entrecomillado (o contiene caracteres especiales YAML como `: `, `#`, `"`, `'`), des-entrecomillar, anteponer `prefijo` y serializar con `json.dumps(f"{prefijo} {limpio}", ensure_ascii=False)` (válido en YAML 1.2). Entrecomillar también las 19 descripciones con `: ` en `assets/stacks/*/skills/*/SKILL.md`.

---

### A-5. Path Traversal en `stack.py` mediante `--stack`

- **Ubicación:** [`scripts/stack.py#L33-L40`](../scripts/stack.py#L33-L40), [`#L678-L680`](../scripts/stack.py#L678-L680), [`#L2270-L2278`](../scripts/stack.py#L2270-L2278)
- **Causa raíz:** `cargar_manifest(stack_id)`, `ruta_skill(nombre, stack_id)` y el subcomando `arquitectura` construyen `STACKS_DIR / stack_id / ...` sin validar formato ni contención en `STACKS_DIR`.
- **Reproducción verificada:** `stack.cargar_manifest("../../../../tmp/...")` cargó exitosamente un `manifest.json` externo. De forma análoga, `stack.py arquitectura --stack ../../../tmp/evil` ejecutaría un script Python arbitrario fuera de `assets/stacks/`.
- **Corrección propuesta:** Validar `stack_id` con `re.fullmatch(r"[a-z0-9][a-z0-9_-]*", stack_id)` y verificar `(STACKS_DIR / stack_id).resolve().is_relative_to(STACKS_DIR.resolve())` en un helper compartido.

---

### A-6. Bypass de verificación de cita en `retiros.py` para tests Go de primer nivel

- **Ubicación:** [`scripts/retiros.py#L686-L702`](../scripts/retiros.py#L686-L702)
- **Causa raíz:** `sin_cita()` elimina el sello `Revisado: ...` (vía `_sin_sello()` y `not SELLO.match()`) al comprobar subtests Go (L699) y frontend (`sin_cita_frontend`, L543), pero para **tests Go de primer nivel** (L695) aplica `re.search(..., texto)` directamente sobre el texto crudo **con el sello incluido**.
- **Reproducción verificada:** Un review sin mencionar `TestLegacy` en su cuerpo, sellado con `--por TestLegacy`, devolvió `sin_cita() == []` para `mod/pkg::TestLegacy` (mientras sí bloqueó `mod/pkg::TestLegacy/sub`).
- **Corrección propuesta:** Construir `cuerpo = "\n".join(lineas)` sin el sello antes del bucle y buscar también los tests de primer nivel exclusivamente sobre `cuerpo`.

---

### A-7. `evals.py`: ponderación desigual del grupo de control (falso PASS), validación permeable a booleanos/`Infinity`, crashes y motivo engañoso

- **Ubicación:** [`scripts/evals.py#L151-L195`](../scripts/evals.py#L151-L195), [`#L250-L268`](../scripts/evals.py#L250-L268), [`#L311-L371`](../scripts/evals.py#L311-L371), [`#L418-L447`](../scripts/evals.py#L418-L447), [`#L621-L637`](../scripts/evals.py#L621-L637), [`#L849-L860`](../scripts/evals.py#L849-L860)
- **Causa raíz:**
  1. **Ponderación asimétrica (falso PASS):** `score_global` es el promedio de medias por caso (`mean(mean_por_caso)`), mientras `score_control` aplana todas las corridas de control en una sola lista (`sum(scores_control) / len(scores_control)`). Si un caso tiene más corridas de control que otro, una skill que rinde **exactamente igual** que el control puede superar el `MARGEN_CONTROL = 0.15` y aprobar falsamente.
  2. **Trampa `bool`/`Infinity` en `validar_suite()`:** L152, L155 y L193 usan `isinstance(x, (int, float))` / `isinstance(x, int)`. En Python `isinstance(True, int)` es `True`, aceptando `umbral: true`, `corridas_por_caso: true`, `peso: true` y `peso: Infinity` (que rompe el cálculo con `NaN`/`0.0`).
  3. **Duplicados silenciosos en `evaluar_ronda()` (L250-267):** Si el juez devuelve dos veces el mismo criterio `C-1`, el segundo sobreescribe al primero sin error; ítems no-dict se ignoran en silencio.
  4. **Motivo engañoso y crashes en `estado_eval()`:**
     - Cuando una ronda reprueba solo por el grupo de control (`score >= umbral`, `control.distingue == False`), L446 reporta `"score 100% < umbral 85% o criterio obligatorio fallido"`.
     - Si `rondas[-1]` no es `dict`, L428 lanza `AttributeError` no capturado; si `max_rondas_mejora` no es entero (no validado en `validar_suite`), L433 lanza `ValueError` no capturado.
  5. `cmd_init` escribe suites inválidas sin validar `--umbral`, `--corridas`, `--control`, `--max-rondas`; `cmd_estado` no acepta `--skill-path` (a diferencia de `init`/`briefing`/`registrar`).
- **Reproducción verificada:** Con `E-1` (skill=1.0, 1 control=1.0) y `E-2` (skill=0.0, 3 controles=0.0), `evaluar_ronda()` devolvió `score=0.5, control.score=0.25, margen=0.25, aprobado=True`. Confirmados también `bool`/`inf` aceptados, motivo falso en `estado_eval` y ambos crashes.
- **Corrección propuesta:** Calcular `score_control` promediando primero por caso (igual que `score_global`); rechazar `isinstance(x, bool)` y `not math.isfinite(x)` en `validar_suite`; rechazar criterios duplicados/no-dict; validar `max_rondas_mejora`, `isinstance(ultima, dict)` y reportar explícitamente fallo de control en `estado_eval`; agregar `--skill-path` a `cmd_estado`.

---

### A-8. `gate.py verify` salta los guardrails cuando no hay comandos en AC, y `gate.py close` atribuye fallos de guardrails a "AC en rojo"

- **Ubicación:** [`scripts/gate.py#L1165-L1167`](../scripts/gate.py#L1165-L1167), [`#L1208-L1234`](../scripts/gate.py#L1208-L1234), [`#L1456-L1457`](../scripts/gate.py#L1456-L1457)
- **Causa raíz:**
  1. En `cmd_verify`, si ningún AC declara comando (`if not cmds: return`, L1165-1167), la función retorna **antes** de correr `guardrails.auditar_feature()` (L1211) y sin generar `verify-<id>.md`.
  2. En `cmd_close` (L1456-1457), `if lv["fallos"] != 0:` imprime `f"verify con {lv['fallos']} AC en rojo"`, aun cuando todos los AC pasaron y los fallos provienen de `guardrails_fallos` o de deriva de contexto multi-repo.
- **Corrección propuesta:** Ejecutar `guardrails.auditar_feature()` también cuando `not cmds` (o avisar/fallar si hay infracciones), y desglosar en `cmd_close` cuántos fallos son de AC vs `guardrails_fallos`.

---

### A-9. `guardrails.py`: hook `pre-push` bloquea repos con rama base `main`, `reinstalar` reinicia la exención temporal, `comandos` multi-repo sin filtro y `_match_glob` roto en `/**/`

- **Ubicación:** [`scripts/guardrails.py#L263-L273`](../scripts/guardrails.py#L263-L273), [`#L565-L566`](../scripts/guardrails.py#L565-L566), [`#L890-L907`](../scripts/guardrails.py#L890-L907), [`#L916-L931`](../scripts/guardrails.py#L916-L931), [`#L987-L998`](../scripts/guardrails.py#L987-L998)
- **Causa raíz:**
  1. `_base_de_subida()` (L899-906) solo busca `merge-base` contra `f"{remoto}/{rama_base}"` y `rama_base` (que por defecto en `DEFAULT_RULES` es `"develop"`). En repos que usan `main` o `master` sin haber editado `rules.rama_base` —o en el primer push de un repo nuevo— devuelve `None` y **bloquea toda subida de rama nueva**.
  2. Reinstalar el hook (`instalar-hook --yes`) sobreescribe `--desde {now_iso()}` con la hora actual, eximiendo retroactivamente en `_linea_anterior_a_la_regla()` todos los commits previos de reglas default y comentarios. De igual modo, actualizar una regla con `agregar` reinicia su `added_at`.
  3. En multi-repo (L565), `_ejecutar_comandos_guardrail(cfg, wt)` ejecuta **todos** los comandos de `guardrails.json` dentro de **cada** sub-repo sin soporte de filtro por `stack` o `repo` (p. ej. corre `npm run lint` en un repo Go).
  4. `_match_glob()` (L263-273) delega en `fnmatch`, por lo que patrones con `/**/` en medio (p. ej. `src/**/tests/*.py`) fallan con 0 directorios intermedios (`src/tests/a.py` -> `False`). Ya existe un conversor correcto en [`scripts/copias.py#L71-L83`](../scripts/copias.py#L71-L83).
- **Reproducción verificada:** `_base_de_subida()` en repo `main` devolvió `None`; `_match_glob("src/tests/a.py", ["src/**/tests/*.py"])` devolvió `False`.
- **Corrección propuesta:** Detectar fallback de rama base (`HEAD` remoto `refs/remotes/<remoto>/HEAD`, `main`, `master`, o árbol vacío `4b825dc...` para rama huérfana/primer push); preservar `--desde` al reinstalar el hook y `added_at` al editar reglas; soportar `stacks`/`repos` en `comandos`; reutilizar `copias.regex_glob`.

---

## 3. Hallazgos MEDIOS

### M-1. `feature_map.py`: triple defecto en validación de reproducción de bugs, falso rechazo por `<...>` y `verificar --feature` permisivo antes de `approve-spec`

- **Ubicación:** [`scripts/feature_map.py#L39-L50`](../scripts/feature_map.py#L39-L50), [`#L180-L217`](../scripts/feature_map.py#L180-L217), [`#L258`](../scripts/feature_map.py#L258), [`#L535-L557`](../scripts/feature_map.py#L535-L557)
- **Detalle verificado:**
  1. `_REPRO_ENCABEZADO_RE` usa `\*\*?reproducci[oó]n\*\*?`, exigiendo al menos un `*`. Una línea plana `Reproduccion: ...` (explícitamente prometida en el docstring L184 y el mensaje de error L208) es **rechazada**.
  2. Cuando sí matchea `- **Reproduccion**: pendiente`, el bucle `while` (L201) consume todas las líneas hasta el próximo `#`, absorbiendo la evidencia del `- AC-1:` siguiente como **falso verde**.
  3. `_EVIDENCIA_REPRO_RE` acepta cualquier backtick de >=3 caracteres (`` `bug` ``, `` `TBD` ``) como evidencia verificable.
  4. `_PLACEHOLDER_RE = re.compile(r"<[^>\n]{2,}>")` (también presente en [`scripts/evals.py#L38`](../scripts/evals.py#L38)) rechaza comandos/evidencias reales que contengan comparadores (`assert 1 < 2 and 3 > 1`), genéricos (`Result<User>`) o etiquetas HTML (`<div>`).
  5. En `cmd_verificar --feature <id>` (L539), si la feature aún no pasó `approve-spec` (`f.get("autocomprobacion")` ausente), `validar_feature` degrada todo a avisos y `verificar` sale con `exit 0` (`[ok]`).
- **Corrección propuesta:** Hacer opcionales los asteriscos (`(?:\*\*?)?`), cerrar bloques inline de lista al encontrar otro bullet de nivel raíz, endurecer `_PLACEHOLDER_RE` (p. ej. solo `<[a-z][a-z0-9 _-]{2,}>` sin espacios alrededor de operadores), y en `cmd_verificar --feature` informar explícitamente cuando la exigencia aún no está activa (o añadir flag `--estricto`).

---

### M-2. `comun.py`: inconsistencias de parseo Markdown, crash `IsADirectoryError` en `sig_fresh()` y `bitacora()` no atómica

- **Ubicación:** [`scripts/comun.py#L433-L440`](../scripts/comun.py#L433-L440), [`#L621-L648`](../scripts/comun.py#L621-L648), [`#L685-L724`](../scripts/comun.py#L685-L724), [`#L968-L1003`](../scripts/comun.py#L968-L1003), [`#L1047-L1052`](../scripts/comun.py#L1047-L1052)
- **Detalle verificado:**
  1. `sig_fresh()` (L435) comprueba `path.exists()` en vez de `path.is_file()`: si la ruta es un directorio, `path.read_bytes()` lanza `IsADirectoryError` (violando [`references/lecciones-del-arnes.md#L38`](../references/lecciones-del-arnes.md#L38)).
  2. `spec_acs()`, `spec_ac_lineas()`, `ac_comandos()` y `spec_huella()` no eliminan comentarios HTML (`<!-- ... -->`), a diferencia de `ac_costuras()` y `ac_negativos()`. Un bloque comentado `<!--\n- AC-99: ejemplo\n-->` es parseado como AC real (`spec_acs=['AC-99', 'AC-1']`).
  3. `cubre_acs()` (L996) y `ac_comandos()` (L716) no rastrean bloques fenced `` ``` ``: una línea `# comentario` dentro de un bloque bash/Python antes de la cita `archivo:linea` trunca la sección del AC y produce **falso rojo** (`faltan=['AC-1']`).
  4. `bitacora()` (L1047-1051) lee todo `history.md` y lo reescribe con `write_text()`, susceptible a pérdida de entradas/truncado si dos worktrees escriben en paralelo (usar apertura en modo `"a"` o reemplazo atómico).

---

### M-3. `comprobacion.py`: modo `--delegado` omite AC `[costura: manual]`, fuga de rutas absolutas locales en el backlog y `--por` sin sanitizar

- **Ubicación:** [`scripts/comprobacion.py#L81-L99`](../scripts/comprobacion.py#L81-L99), [`#L144-L170`](../scripts/comprobacion.py#L144-L170)
- **Detalle verificado:**
  1. `fallos_de_cierre()` solo busca AC manuales en `docs/tests-<id>.md`. En modo `--delegado`, donde `tests-<id>.md` no existe, los AC declarados explícitamente como `[costura: manual]` en el spec quedan sin exigencia de comprobación.
  2. `sign(ruta)` en L168 persiste la ruta absoluta del equipo (`/Users/...`) dentro de `harness/feature_list.json` (versionado en Git), filtrando rutas personales del desarrollador. Además acepta cualquier archivo no vacío del sistema (p. ej. `/etc/hosts`) sin validar que corresponda a evidencia generada o del proyecto.
  3. `--por` en L147 no valida saltos de línea ni caracteres de control (a diferencia de `gate.py:_firmante`), permitiendo inyectar líneas en `history.md`.

---

### M-4. `hallazgo.py`: hallazgos del proyecto nunca aparecen en repos simples, filtro `--feature #N` roto y caracteres U+2028/U+2029 literales sin escapar

- **Ubicación:** [`scripts/hallazgo.py#L77`](../scripts/hallazgo.py#L77), [`#L124`](../scripts/hallazgo.py#L124), [`#L185-L186`](../scripts/hallazgo.py#L185-L186)
- **Detalle verificado:**
  1. En `lineas_brief()` (L77): `sueltos = del_proyecto(data, micros) if micros else []`. En proyectos de un solo repo (`micros == []`), nunca muestra los hallazgos globales del proyecto en el brief, aunque `del_proyecto(data, [])` sí está diseñado para devolver hallazgos sin microservicio asignado.
  2. En `cmd_list()` (L186): compara `str(h.get("feature")) == str(args.feature)` sin normalizar `#` (`--feature #1` devuelve siempre `sin hallazgos`).
  3. L124 contiene bytes literales U+2028 y U+2029 dentro del string literal en lugar de secuencias `\u2028\u2029` (riesgo para editores/linters).

---

### M-5. `stack.py`: `--dast` con `error`/`skipped` devuelve exit 0, regex de `pom.xml` cruza `</parent>` y `repo.glob("**/*")` recorre `node_modules`

- **Ubicación:** [`scripts/stack.py#L105-L115`](../scripts/stack.py#L105-L115), [`#L1185-L1194`](../scripts/stack.py#L1185-L1194), [`#L1303-L1323`](../scripts/stack.py#L1303-L1323)
- **Detalle verificado:**
  1. Cuando el usuario solicita explícitamente `stack.py auditar --dast` y Docker no está disponible (`skipped`) o ZAP falla (`error`), solo agrega un `warning` y deja `estado = AUDITORIA_LIMPIA` (`exit 0`), contradiciendo la política `EXIT_AUDITORIA` (sin medir = `exit 2`).
  2. El regex de Spring Boot en `pom.xml` (`re.DOTALL`, L1189) cruza `</parent>` si el `<parent>` no declara `<version>` después de `<artifactId>`, capturando la versión propia del proyecto (`0.0.1`) y disparando falsos avisos.
  3. `evaluar_stack_manifest()` (L110) usa `list(repo.glob(f"**/{pattern}"))` materializando todos los archivos dentro de `node_modules/`, `.git/`, `vendor/`, `target/`, `venv/` (latencia grave en monorepos y falsas detecciones de stack por archivos de dependencias).

---

### M-6. `worktree.py`, `gate.py` (`git_merge`) y `sync_remoto.py`: estado huérfano y ramas sin restaurar tras fallos

- **Ubicación:** [`scripts/worktree.py#L214`](../scripts/worktree.py#L214), [`#L361-L363`](../scripts/worktree.py#L361-L363), [`scripts/gate.py#L1306-L1316`](../scripts/gate.py#L1306-L1316), [`scripts/sync_remoto.py#L838-L855`](../scripts/sync_remoto.py#L838-L855)
- **Detalle verificado:**
  1. `worktree.cmd_drop()` (L361) ignora el valor booleano devuelto por `_eliminar_worktree_local()` y borra igualmente `f["worktree"]` del backlog, dejando un worktree huérfano en disco que el arnés ya no puede gestionar.
  2. `worktree.py:214` (`p["root"] / args.repo`) no valida contención de ruta ni consulta `servicios_del_proyecto(p)` cuando el repo vive en una raíz externa declarada en `harness/grafos.json`.
  3. `gate.git_merge()` (L1307-1315) hace `git checkout destino` y, si `git merge --no-ff` falla, aborta el merge pero **no restaura la rama `actual` previa**.
  4. `sync_remoto._avanzar_base_local()` (L851) comprueba `git status --porcelain` **solo** sobre `rel_backlog` antes de ejecutar `git merge --ff-only`, pudiendo fallar por otros archivos sucios; además devuelve `False` cuando `local_sha == new_sha`, provocando reescrituras innecesarias del backlog en `worktree.py:264`.

---

### M-7. Parsing inconsistente de `HARNESS_SIN_*`, crashes con symlinks rotos en `contexto.py` y falta de `errors="replace"` en subprocesos

- **Ubicación:** [`scripts/contexto.py#L250`](../scripts/contexto.py#L250), [`#L333`](../scripts/contexto.py#L333), [`#L1417`](../scripts/contexto.py#L1417), [`scripts/vault.py#L538`](../scripts/vault.py#L538), [`scripts/gate.py#L1195`](../scripts/gate.py#L1195), [`scripts/guardrails.py#L490`](../scripts/guardrails.py#L490)
- **Detalle verificado:**
  1. `HARNESS_SIN_CONTEXTO=no` o `False` (mayúscula) apaga el contexto en `contexto.py:250`, `contexto.py:333` y `vault.py:538` (falta `.lower()` y `"no"`/`"off"`), pero lo mantiene activo en `contexto.py:981,1296` y `hub.py:37`.
  2. En `contexto.py:1417`, `sorted(_docs_humanos(p), key=lambda q: -q.stat().st_mtime)` crashea con `FileNotFoundError` si existe cualquier symlink roto `*.md` dentro de `docs/`.
  3. `gate.py:1195` (`cmd_verify`) y `guardrails.py:490` ejecutan comandos arbitrarios del proyecto con `text=True` sin `errors="replace"`, exponiendo `verify` y `guardrails` a `UnicodeDecodeError` si una suite imprime bytes no-UTF-8.

---

## 4. Hallazgos BAJOS y de Portabilidad

### B-1. `hub.py`: conexiones sin `try/finally` y comodines `LIKE` sin escapar

- **Ubicación:** [`scripts/hub.py#L117-L145`](../scripts/hub.py#L117-L145), [`#L175-L198`](../scripts/hub.py#L175-L198), [`#L230-L237`](../scripts/hub.py#L230-L237), [`#L248-L264`](../scripts/hub.py#L248-L264)
- `conn.close()` no está dentro de `with conn:` ni `try/finally` (fuga de conexión ante error SQL). En `cmd_consultar` (L232), `f"%{args.artefacto}%"` no escapa `%` ni `_` (en `cmd_derivar_graphify` L371 también sobre-consulta con `LIKE`, aunque la guarda `s in presentes` impide borrar datos de otro proyecto).

### B-2. Portabilidad Windows y rutas con espacios

- [`scripts/postmerge_terraform.py#L197-L199`](../scripts/postmerge_terraform.py#L197-L199): `os.path.normpath(...)` en Windows devuelve `..\\` en lugar de `../`, debilitando la guarda `not resuelto.startswith('../')` sobre symlinks del commit (usar `posixpath.normpath`).
- [`scripts/cbm_proyecto.py#L290-L311`](../scripts/cbm_proyecto.py#L290-L311): interpola rutas Windows con `\` crudas dentro de JSON y TOML sin `json.dumps()`.
- [`scripts/entorno.py#L160`](../scripts/entorno.py#L160): `_desde_launcher()` prohíbe espacios en rutas de Python (`[^"'\s]*?`), fallando en `C:\Program Files\...`.
- [`scripts/cbm_procesos.py#L62-L63`](../scripts/cbm_procesos.py#L62-L63): `cmd.split()` falla si `codebase-memory-mcp` está instalado en una ruta con espacios.

### B-3. Detalles de idempotencia, symlinks y saneamiento

- [`scripts/init.py#L66-L71`](../scripts/init.py#L66-L71): sobreescribe `harness/atlassian.json` existente rompiendo la idempotencia declarada.
- [`scripts/producto.py#L322-L326`](../scripts/producto.py#L322-L326), [`#L404`](../scripts/producto.py#L404), [`#L716`](../scripts/producto.py#L716): `validar()` verifica `# ` y `Estado:` antes de limpiar comentarios HTML; `componer()` añade una línea en blanco extra en cada ciclo `borrador -> aprobar`; `--por` no valida saltos de línea.
- [`scripts/grok_sesion.py#L57-L58`](../scripts/grok_sesion.py#L57-L58), [`#L183-L188`](../scripts/grok_sesion.py#L183-L188) y [`scripts/gemini_sesion.py#L243-L248`](../scripts/gemini_sesion.py#L243-L248): faltan chequeos `is_file() and not is_symlink()` antes de leer o eliminar archivos en `rules/`.
- [`scripts/guardrails.py#L706`](../scripts/guardrails.py#L706), [`#L713`](../scripts/guardrails.py#L713), [`#L952`](../scripts/guardrails.py#L952): `.pop(rid)` sensible a mayúsculas en `reglas_desactivadas`; `--por` sin `_sin_saltos`; `destino.exists()` ignora symlinks rotos en `instalar-hook`.
- [`scripts/comun.py#L210`](../scripts/comun.py#L210): `f.get("requiere") or ...` descarta el entero escalar `0` por ser falsy (funciona si viene como `[0]`, falla si viene como `0`).

---

## Plan de Remediación Sugerido

1. **Ola 1 — Cierre de falsos verdes y roturas críticas (`C-1` a `C-5`):**
   - Arreglar parser unified diff + `-c core.quotepath=false` + `errors="replace"` en `seguridad.py` y `guardrails.py` (incluyendo diff de cambios sin commitear y fail-closed en multi-repo/base inexistente).
   - Corregir `stack.py verificar` (`compliant` + parseo de advertencias) y los 3 validadores `check-architecture.py` (`nestjs-hexagonal`, `python-dataproduct`, `springboot-hexagonal`).
   - Corregir comparación de symlinks en `entorno.py:268` y el orden de imports en `tests/test_autonomia_decisiones.py`.
2. **Ola 2 — Integridad de gates, datos y YAML (`A-1` a `A-9`):**
   - Arreglar `atlassian.py` (`code == 0`, outbox, `spec_ac_lineas`), rollback de `arquitectura-base.json` en `cierre_local.py`, `.lstrip("./")` en `contexto.py`, `_parchear_skill()` + 19 `SKILL.md` YAML, path traversal `--stack`, `retiros.sin_cita()`, `evals.py`, `gate.py verify/close` y hook `pre-push` en `guardrails.py`.
3. **Ola 3 — Consistencia, ergonomía y portabilidad (`M-1` a `M-7`, `B-1` a `B-3`):**
   - Endurecer `feature_map.py`, `comun.py`, `comprobacion.py`, `hallazgo.py`, `stack.py` (DAST/pom/glob), `worktree.py`/`sync_remoto.py`, `hub.py` y compatibilidad Windows/symlinks, acompañando cada corrección con su test de regresión en `tests/`.
