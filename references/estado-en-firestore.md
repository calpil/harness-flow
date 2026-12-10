# El estado del arnés en Firestore

Un proyecto puede guardar todo lo que vivía en `harness/` en Firestore en vez de en la carpeta de desarrollo. El código es `scripts/almacen.py`. La migración y las consultas están en `scripts/estado_remoto.py`.

## Decisiones del usuario (2026-12-10)

- **Alcance:** todo lo de `harness/` va a Firestore, JSON y markdown. Eso incluye el backlog, la configuración (grafos, feature-map, guardrails, atlassian, arquitectura-base), los registros, el log de consultas, el outbox de Jira y Confluence, las mediciones archivadas, la bitácora y las notas de progreso.
- **Marcador:** en la carpeta queda solo `harness/proyecto.toml`. Viaja con git, así los worktrees y los clones de otros desarrolladores encuentran el proyecto solos.
- **Sin conexión:** los gates fallan con un mensaje claro. No hay caché que responda por Firestore: un gate que no puede leer el estado no devuelve verde.
- **Historial:** cada escritura deja una entrada.

## Dónde vive cada cosa

```
harness-flow/{proyecto}                    versión, backlog sin features, quién y cuándo
harness-flow/{proyecto}/features/{id}      una ficha por feature: id, nombre, estado, tipo, rev y su JSON
harness-flow/{proyecto}/archivos/{ruta}    cada archivo de harness/ (ruta codificada: progress%2Fhistory.md)
harness-flow/{proyecto}/trozos/{clave~n}   lo que pasa de ~900 KB, comprimido y partido
harness-flow/{proyecto}/historial/{...}    cada escritura: quién, cuándo, comando y qué campos cambiaron
```

La base es `(default)` del proyecto de Firebase que dice el marcador (hoy, `calpil`). Un documento de Firestore admite 1 MiB. Hay features de 1,2 MB y mediciones de 1,5 MB: van comprimidas con gzip y partidas en documentos `trozos`, con su sha256. Al leerlas se comprueba el sha256.

Cada ficha guarda el JSON exacto de la feature (`datos_json`): así vuelve igual, con su orden de campos. Los campos `id`, `nombre`, `estado` y `tipo` se repiten aparte para buscar y filtrar en la consola.

## El marcador

```toml
# harness-flow: el estado de este proyecto vive en Firestore, no en esta carpeta.
proyecto = "ADR"
firebase = "calpil"
```

- `comun.find_root` reconoce la raíz por el marcador o por `harness/feature_list.json`, como antes.
- **Worktree creado antes de migrar:** su rama no trae el marcador y conserva un `feature_list.json` viejo. `find_root` sigue entonces al marcador de la raíz principal del repo y nunca lee ese backlog viejo.
- **Sin marcador nada cambia:** el estado sigue en `harness/` en disco. Así conviven proyectos migrados y no migrados, y los tests siguen usando archivos.

## Cómo lo usa el resto del arnés

El resto del código no sabe dónde vive el estado:
- `comun.paths()` entrega, para un proyecto con marcador, rutas `RutaRemota` en `harness`, `backlog`, `progress`, `grafos`, `feature_map`, `guardrails`, `evals` y `atlassian`. Se comportan como `pathlib.Path` en todo lo que el arnés usa: leer, escribir, agregar con `open("a")`, crear con `open("x")`, `glob`, `iterdir`, mover, borrar y `stat`.
- `comun.load_backlog` y `save_backlog` pasan por `EstadoProyecto`.
- `docs/` (specs, PRD, SDD, impl, review) sigue en la carpeta: es documentación del proyecto, no estado del arnés.

Lo que `RutaRemota` no imita falla en voz alta. `Path(ruta)`, `open(ruta)` y `os.replace` con una ruta remota levantan `TypeError`, en vez de escribir un archivo local que nadie leería.

## Concurrencia

- **Revisiones:** cada feature tiene su revisión (`rev`). `save_backlog` escribe solo lo que cambió, en una transacción, y exige que cada feature que cambia siga en la revisión que tenía cuando ese backlog se leyó.
- **Conflictos:** si otro proceso cambió la misma feature en el medio, no se escribe nada y el comando falla diciendo quién y cuándo (`ErrorConflicto`). Un cambio en otra feature no choca.
- **Base por objeto:** la revisión leída va con cada objeto de backlog. Guardar una copia vieja choca aunque el mismo proceso haya leído después.
- **Sin push a git:** `sync_remoto.py` ya no publica el reclamo de una feature en `origin` (el `desarrollando`): todos ven el mismo backlog, y dos que toman la misma feature chocan en la transacción.

Antes, con un archivo, ganaba el último en escribir.

## Acceso

- **Credenciales:** las de la máquina (gcloud ADC). Si la sesión venció:

  ```bash
  gcloud auth application-default login
  ```

- **Fallo rápido:** las credenciales se refrescan al crear el cliente. Una sesión vencida falla en menos de un segundo, con el comando para reconectar. Antes, el cliente reintentaba durante 5 minutos.
- **Tiempo por llamada:** máximo 30 segundos.
- **Librería:** `google-cloud-firestore`. La instala `entorno.py --instalar-deps` en el venv neutro, y `entorno.py` dice si falta.
- **Errores como salida:** `ErrorAlmacen` es una salida del programa (`SystemExit`), no una excepción común. Un `except Exception` del camino no la traga, y si nadie la atrapa el script termina con exit 1 y el mensaje, sin Traceback.

## Proyecto nuevo

`init.py --project <nombre>` crea el proyecto en Firestore, en `harness-flow/<nombre>` del Firebase por defecto:
- **Firebase por defecto:** `HARNESS_FIREBASE`, si no `[firestore] firebase` de `~/.harness-flow/config.toml`, y si no `calpil`.
- **En la carpeta:** queda solo `harness/proyecto.toml`. Se commitea para que los clones y los worktrees encuentren el proyecto.
- **Anotaciones:** se anotan el remoto git y el commit, que son la base de las fusiones futuras.

| Situación | Qué hace `init.py` |
| --- | --- |
| No hay acceso a Firestore | Falla con el motivo y no deja marcador. `--local` lo crea en disco |
| Ya existe un proyecto con ese nombre y el mismo remoto git (un clon nuevo del mismo repo, sin el marcador commiteado) | Solo escribe el marcador |
| Ya existe con ese nombre y otro remoto, o sin remoto | Se niega, para no mezclar dos proyectos: hay que elegir otro `--project` |
| `harness/` ya tiene archivos sueltos (por ejemplo `atlassian.json`) | Suben tal cual, mandan sobre los generados, se verifican y salen de la carpeta |
| `harness/feature_list.json` local | Se niega: eso se lleva con `estado_remoto.py migrar` |
| La carpeta está en el directorio temporal del sistema, sin `--firebase` explícito ni Firestore falso | Se niega. Es donde corren los tests, y un test que olvide `--local` no debe crear un proyecto en la base real |

`--local`, o `HARNESS_SIN_FIRESTORE=1`, deja el estado en `harness/` como antes.

## Comandos

```bash
# Proyecto nuevo: por defecto queda en Firestore (harness-flow/<proyecto> del Firebase por defecto)
"$PY" "$H/init.py" --project ADR
"$PY" "$H/init.py" --project ADR --firebase otro    # otro proyecto de Firebase
"$PY" "$H/init.py" --project ADR --local            # solo si se quiere el estado en disco

# Llevar lo local de esta máquina a un proyecto que ya vive en Firestore
"$PY" "$H/estado_remoto.py" subir --raiz <carpeta>

# Migrar uno que ya existe (decisión del usuario: --yes --por)
"$PY" "$H/estado_remoto.py" migrar --raiz ~/WebstormProjects/ADR --firebase calpil --yes --por <nombre>

# Consultar
"$PY" "$H/estado_remoto.py" estado
"$PY" "$H/estado_remoto.py" historial -n 20 [--feature 12]
"$PY" "$H/estado_remoto.py" exportar --a /tmp/copia
"$PY" "$H/estado_remoto.py" proyectos --firebase calpil

# Copias
"$PY" "$H/estado_remoto.py" copia --firebase calpil --en-firestore     # en la misma base
"$PY" "$H/estado_remoto.py" copia --firebase calpil                    # en ~/.harness-flow/copias/
```

`migrar` sigue estos pasos:
1. Sube todo lo de `harness/`, salvo la basura del sistema (`.DS_Store`).
2. Lo vuelve a leer con un cliente nuevo.
3. Compara cada archivo byte a byte y el backlog campo a campo.
4. Si todo coincide, escribe el marcador y mueve los archivos locales a `~/.harness-flow/respaldos/migracion-<proyecto>-<fecha>/`.

Si la verificación falla, no toca nada local. Tampoco commitea: si la carpeta es un repo git, quitar `harness/` y agregar el marcador queda para que el usuario lo revise y lo commitee. No pisa un proyecto que ya existe en Firestore, salvo con `--reemplazar`.

## Tests

- `tests/test_almacen.py` cubre:
  - backlog: fidelidad, una ficha por feature, trozos;
  - concurrencia: solo lo que cambió y conflictos;
  - historial;
  - `RutaRemota`;
  - marcador y worktree viejo;
  - migración: verificación y respaldo;
  - los scripts reales en subprocesos;
  - el fallo sin acceso.
- `tests/test_cierre_firestore.py` corre los 20 tests del cierre histórico de Go con el proyecto migrado. Cada cierre rechazado deja igual también lo que hay en Firestore.

Los dos usan el Firestore falso en archivo (`HARNESS_FIRESTORE_FALSO=<ruta>`), que implementa el mismo puerto (`almacen.Docs`) que el adaptador real. Con `HARNESS_FIRESTORE_FALSO=sin-acceso` simula una sesión vencida.

## Otra máquina con archivos locales

Decisión del usuario (2026-12-10): si una máquina tiene archivos de `harness/` de un proyecto que ya vive en Firestore (por ejemplo, una VM Windows con un clon viejo de DEREC), el arnés los detecta y los sube. Hay dos caminos.

| Cuándo | Qué lo detecta |
| --- | --- |
| El marcador llegó por git y en `harness/` quedaron archivos: un `git pull` que choca, o archivos que git no sigue | Cualquier comando, en `comun.paths()` (`_subir_restos_una_vez`) |
| La carpeta no tiene marcador, pero Firestore tiene un proyecto con el **mismo nombre y el mismo remoto git** | `estado.py`, al abrir sesión (`almacen.buscar_por_nombre`) |

- **El remoto como prueba:** el remoto git confirma que es el mismo proyecto. `migrar` guarda en Firestore la URL de `origin` en forma normalizada (`gitlab.com/calpil/.../derec`). Una carpeta sin remoto de red nunca se busca: los fixtures de los tests se llaman igual que proyectos reales (DEREC, Online-Invoice), pero su remoto es una carpeta local.
- **Desactivar la búsqueda:** `HARNESS_SIN_FIRESTORE=1`.
- **Proyecto de Firebase donde se busca:** `HARNESS_FIREBASE`, o `[firestore] firebase` en `~/.harness-flow/config.toml`, o `calpil`.

Para una carpeta sin remoto (Online-Invoice, dte y calpil-ingenieria no son repos), el mismo proceso se corre a mano: `estado_remoto.py subir --raiz <carpeta>`.

### La fusión no pierde nada

"Tener más campos" no es "ser más nueva": una copia vieja puede traer campos que alguien quitó después. En realestate pasó con `requiere: [0]`, una dependencia de la feature #0 que se había quitado. Por eso la misma feature se fusiona **en tres vías**, contra la versión de la que partieron las dos, que se saca de git:

- **Con un merge en curso:** `harness/feature_list.json` en la base común de `HEAD` y `MERGE_HEAD`.
- **Sin merge:** la base común de `HEAD` y `git_commit`, el commit del que viene lo que hay en Firestore. Lo guardan `migrar` y cada fusión que viene de un merge. Si ese commit no está en la máquina, se hace un `git fetch` y se intenta otra vez.

| Lo local frente a Firestore | Qué queda |
| --- | --- |
| Feature que solo está en local | Se agrega |
| Misma feature, igual | Nada |
| Con base: un campo que cambió solo un lado | El de ese lado. Uno que un lado quitó y el otro no tocó queda quitado |
| Con base: un campo que cambiaron los dos | La feature de fecha más reciente (el mayor `*_at`; Firestore si empatan). La otra versión queda entera en `fusiones/<sello>-<máquina>/` |
| Sin base | Lo local gana solo si su fecha es estrictamente más reciente. Si no, manda Firestore y lo local queda guardado en `fusiones/` |
| Mismo id con otro nombre | Es otra feature: queda la de Firestore, la local va a `fusiones/` y el resumen la marca como colisión |
| Configuración del backlog (todo lo que no es `features`) | Tres vías por dentro de los mapas: gana lo que cambió un solo lado. Un registro con fecha (`*_at`, como `documentos.prd`) va entero y, si cambiaron los dos, gana el más reciente. Otro valor que cambiaron los dos: manda Firestore. Sin base, se agrega lo que falte y lo distinto se decide igual. Lo que no quede va entero a `fusiones/` como `config-local.json` o `config-firestore.json` |
| `progress/history.md` y `*.jsonl` | Se unen línea a línea |
| Un `.json` que contiene al otro (comparando adentro de mapas y listas) | El más completo, por ejemplo un feature-map que ganó entradas |
| Otro archivo distinto | Se sube aparte como `<ruta>.local-<máquina>-<sello>` |

El resumen dice la base que usó (`git <sha> (tres vías)`, o "sin base").

### Después de fusionar

1. `verificar_fusion` comprueba que cada feature y cada archivo local esté en Firestore: igual, contenido, guardado, unido o aparte.
2. Solo entonces se borra lo local y se escribe el marcador si faltaba. Si falta algo, no se borra nada y se dice qué.
3. Un candado (`harness/.subiendo`) evita que dos procesos suban la misma carpeta a la vez.

### Qué necesita la otra máquina

1. La versión de harness-flow con `almacen.py`.
2. `entorno.py --instalar-deps`, que instala `google-cloud-firestore`.
3. `gcloud auth application-default login` con una cuenta que tenga `roles/datastore.user` en el proyecto `calpil`.

### Primera vez: DEREC

La copia de esta máquina subió a Firestore. `origin/develop` traía 28 commits de otra máquina que cambiaban `harness/`. El merge chocó (modify/delete), git dejó en `harness/` la versión del remoto y la subida la fusionó:
- 3 features nuevas;
- 4 donde ganó la versión del remoto, una de ellas con la versión anterior guardada en `fusiones/`;
- la bitácora unida;
- el feature-map de 92 entradas.

### La VM de DEREC

La VM corrió `estado_remoto.py subir` a las 17:49Z. Las features se fusionaron bien, pero la configuración seguía la regla "manda Firestore y se agregan las claves que falten":
- perdió la re-aprobación del PRD y del SDD de la VM (`documentos`);
- perdió las features nuevas de `arquitectura`;
- la verificación no revisaba la configuración, así que la copia local se borró igual.

La sesión de la VM lo notó y restauró las dos claves desde su respaldo a las 17:54Z; lo restaurado contiene todo lo que había en Firestore. Desde entonces la configuración se fusiona en tres vías y la verificación la exige.

### realestate

`origin/develop` traía un reclamo de la #271 del 3 de diciembre, de la sincronización vieja por git. La primera regla ("la versión que contiene a la otra gana") tomó la copia vieja en 26 features y les devolvió `requiere: [0]`.

Se restauraron desde la copia previa, ya que el historial mostraba que nada más había escrito en el medio, y se repitió la fusión con la regla de tres vías:
- el backlog quedó idéntico al de antes;
- el reclamo, ya superado por el cierre del 4 de diciembre, quedó en `fusiones/`.

## Copias y backups

| Qué | Dónde | Cómo |
| --- | --- | --- |
| Colección copia, foto del momento | La misma base, al lado de `harness-flow` (por ejemplo `harness-flow-copia-20261210`) | `estado_remoto.py copia --firebase calpil --en-firestore [--coleccion <nombre>]`. Copia cada documento y lo compara con el original. No pisa una colección que ya tiene documentos. El arnés no la lee. |
| Copia local, exacta y legible | `~/.harness-flow/copias/firestore-<fecha>/` | `estado_remoto.py copia --firebase calpil [--proyecto X]`. `documentos.jsonl` sirve para restaurar; `<proyecto>/harness/` para leer; `manifiesto.json` trae los sha256. |
| Backups administrados por Google | La base `(default)` de `calpil` | Programación diaria con retención de 14 semanas, creada el 2026-12-10. Cubre la base entera. Se restaura a una base nueva desde la consola (Firestore → Backups). |

La recuperación a un punto en el tiempo (PITR) de Firestore está desactivada en la base.

## Lo que no cubre

- La consola de Firebase muestra el JSON de cada feature como texto. Editarlo a mano ahí funciona, pero se salta las revisiones del arnés.
- Las reglas de seguridad de Firestore no aplican: el acceso es con credenciales de IAM (servidor), no con el SDK de cliente.
- El Memory Hub (Postgres) sigue siendo un espejo aparte.
