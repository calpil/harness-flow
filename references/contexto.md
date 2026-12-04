# Contexto: grafo, hub y vault

Detalle de `contexto.py`. El resumen y los comandos del dia a dia estan en
`SKILL.md`; aqui esta lo que se consulta cuando algo no cuadra.

El grafo y el Memory Hub son el ahorro de tokens del flujo: si estan frescos,
un implementer o un revisor arranca con un indice (el brief) en vez de leer el
repo a ciegas. Si estan viejos, mienten — y nadie los refrescaba solo. El vault
no entra en esa cuenta: es el panel de Obsidian para el humano y ningun rol lo
lee; se refresca para que no muestre estados viejos.

**Una raiz de grafo no alcanza cuando el proyecto vive en varios directorios.**
El arnes esta instalado en UNA raiz (p.ej. el front), pero los microservicios
pueden vivir en otro lado del disco. Con un solo `graphify-out`, `graphify
query "ms-foo ..."` devuelve nodos de la mitad equivocada o nada: el servicio
que preguntas ni siquiera esta en ese grafo. Se declaran en
`harness/grafos.json` (nunca autodetectado: barrer el disco mete repos ajenos
en tu grafo y en el hub):

```json
{
  "max_horas": 12,
  "raices": [
    {"nombre": "front",  "path": "."},
    {"nombre": "micros", "path": "~/GolandProjects/miproyecto"}
  ],
  "combinado": "graphify-out/merged-graph.json"
}
```

Con dos o mas raices, `comun.paths()["graph"]` apunta al **combinado**
(`graphify merge-graphs`), y ese es el grafo que ven `hub.py
derivar-graphify`, `vault.py` y el brief. Sin `grafos.json`, todo funciona
como antes contra `<raiz>/graphify-out/graph.json`.

```bash
$PY "$H/contexto.py" init-grafos         # crea harness/grafos.json en raiz multi-repo
$PY "$H/contexto.py" estado              # edad por raiz + combinado + vault + avisos
$PY "$H/contexto.py" refrescar           # update por raiz vencida, merge, hub, vault
$PY "$H/contexto.py" brief --feature <id>  # indice compacto para trabajar
```

**Raiz multi-repo sin `harness/grafos.json`:** cuando la raiz tiene sub-repos git
propios (p. ej. `front-admin-dashboard/`, `calpilingenieria/`, `ms-*-service/`) y
no existe `harness/grafos.json`, `estado.py` y `contexto.py estado` avisan y
sugieren `contexto.py init-grafos` (admite `--dry-run`, `--incluir-raiz`,
`--incluir-enlaces`, `--raiz NOMBRE=RUTA`). Sin ese archivo ocurren dos fallos
silenciosos: (1) si `.gitignore` de la raiz ignora los sub-repos, graphify y cbm
indexan 0 nodos de los servicios; (2) si hay carpetas `*-wt/`, graphify indexa
worktrees viejos. `_grafo_utilizable` ahora detecta y rechaza ambos casos (nodos
en `*-wt` y grafos multi-repo sin nodos de sus sub-repos) igual que `node_modules`.

`refrescar` solo toca lo vencido; `--forzar` reconstruye todo. Una raiz esta
vencida si su grafo no existe, si tiene mas de `max_horas` (12 por defecto) o si
**el codigo cambio**: el sello `graphify-out/.harness_verificado` guarda el HEAD
de cada repo que el grafo cubre (la raiz y sus repos hijos) y se compara con el
actual. Por eso el cierre de una feature actualiza el grafo de las raices que
integro aunque tengan cinco minutos, y un `git pull` o un merge hecho fuera del
arnes se ve en el `estado` y en el brief siguientes. Sin git no hay huella y
manda la edad. Un grafo hecho antes de este control, o a mano, no trae huella:
cuenta como vencido una vez. Sin graphify en el PATH reporta el fallo y salta grafo y hub,
pero regenera igual el vault: no depende del grafo. Nunca lanza excepcion:
devuelve un parte JSON y sale con exit≠0 si algo fallo, asi que **un refresco a
medias no se reporta como exito**.

`HARNESS_SIN_CONTEXTO=1` apaga el refresco **automatico** (los ganchos de
`start`/`close`), para CI y para los tests del propio arnes, que si no lanzarian
un `graphify update` real sobre el arbol y tardan minutos. **No** apaga
`contexto.py refrescar`: un comando explicito que devolviera un parte vacio y en
verde seria una mentira.

`HARNESS_SIN_HUB=1` impide toda conexion al Memory Hub; con `HARNESS_SIN_CONTEXTO=1`
el brief tampoco lo consulta. Detalle en `hub.md`.

Cuando se refresca solo:

- `worktree.py start` — antes de que el implementer toque nada: refresca si
  esta vencido e imprime el brief de la feature. Si solo el vault esta viejo
  (backlog, spec, evidencia o review mas nuevos que su `Indice.md`), regenera
  solo el vault, sin relanzar graphify ni el hub. `--sin-contexto` lo salta.
- `gate.py close --status done` — DESPUES del cierre (el arbol cambio, el grafo
  y el vault describen el codigo anterior). Fuera de la transaccion de
  rollback: si el refresco falla, avisa; no desarma un cierre ya hecho.
- `estado.py` reporta la edad por raiz y avisa si el contexto vencio.

**El brief reemplaza al `graphify query` crudo en el flujo.** Una consulta cruda
devuelve decenas de nodos planos y se trunca a mitad de camino; el brief agrega
por archivo, se queda con las relaciones de acoplamiento (`imports`, `calls`,
`references`, `implements`...; descarta `contains`/`method`, que son estructura
interna) y ordena por cuanto cruza el limite del archivo. Trae ademas los AC con
su comando, las reglas activas, las rutas protegidas, las lecciones instaladas y
el impacto cross-repo del hub. `revision.py --briefing` lo incrusta al principio
del paquete del revisor, con `--max-lineas-brief` para acotarlo.

**La norma del stack viaja en la salida del script, para cada rol.** Despues del
indice, y fuera del recorte de `--max-lineas`, el brief trae por cada stack que
la feature toca (front y backend, cada repo con el suyo) el texto completo de
sus reglas y el indice de sus skills: nombre, descripcion y la ruta del
`SKILL.md`. Se toma la copia del repo si esta instalada y, si no, la plantilla
de harness-flow: la ruta existe siempre, en cualquier host y aunque el repo
quede fuera del proyecto de la sesion. Lo reciben el leader y el implementer
(`contexto.py brief`), el revisor (`revision.py --briefing`) y el rol producto,
que no tiene feature: `producto.py borrador --doc sdd` imprime la de todos los
repos del proyecto, y `contexto.py stacks [--resumen]` la repite bajo demanda.

**El brief es el paquete completo de quien implementa.** Ademas del indice y de
la norma del stack trae:

- el **protocolo de implementacion** del modo registrado (TDD vertical y las 5
  paradas), tambien si la feature no tiene modo;
- el bloque **`NORMAS DE INGENIERIA`**, la misma lista que audita el revisor;
- junto a cada indice, el **comando que imprime el contenido**:
  `stack.py skill <nombre> --stack <id>` para una skill del stack y
  `normas.py --ref <id>` para una referencia. Van con el interprete y el script
  en ruta absoluta, asi que sirven en un subagente que no tiene `$PY`/`$H` ni
  permiso para abrir archivos fuera del proyecto.

Quien delega pega el brief entero y no anexa nada. Detalle en
[`normas-de-ingenieria.md`](normas-de-ingenieria.md).

**Documentos relacionados.** Al final, hasta 8 rutas de `docs/` (el vault de
Obsidian), sin contenido, para que el leader sepa que abrir antes de disenar:

| Tipo | Que es | Como se encuentra |
|---|---|---|
| `tuya` | nota tuya en `docs/vault/notas/` | enlaza `[[Feature-<id>]]` o nombra un servicio de la feature |
| `feature` | archivo o carpeta con el id en el nombre | `decisiones-137.md`, `review-144-pre-integral.md`, `artefactos-159/` |
| `decision` | `decision*`, `enmienda*`, `acta*`, `adr*`, `errata*` | su texto nombra `#<id>` o un servicio de la feature |
| `previa` | review (o spec) de una feature cerrada del mismo servicio | backlog, la mas reciente primero |

Buscar en `docs/` por nombre de servicio a secas no sirve: en un proyecto real
`ms-tenant-service` aparece en 539 archivos (~2,7M tokens). Por eso se recorren
nombres de archivo y solo se lee el texto de decisiones y notas; las notas
generadas del vault no entran (salen del mismo backlog que el brief). Cupo por
tipo en ese orden de prioridad; lo que no entra se cuenta en `(+N mas sin
listar)`. `--max-relacionados 0` quita la seccion, y el briefing del revisor la
quita siempre: el revisor juzga spec contra codigo, no la historia.

El brief es un INDICE, no evidencia: ningun AC se da por cumplido porque el
brief lo mencione. Si el contexto esta vencido, tanto el brief como el briefing
del revisor lo dicen en la primera linea en vez de fingir estar al dia.



## graphify-mcp (consulta de arquitectura, comunidades e impacto)

**El camino principal es la CLI con `--graph`.** El brief y `contexto.py estado`
imprimen la ruta del grafo del proyecto (el combinado si hay varias raices):
`graphify query|affected|path|explain|god-nodes --graph <ruta>`. Funciona igual
en cualquier host y en un subagente, sin registrar nada.

`graphify` incluye ademas el servidor MCP oficial `graphify-mcp` (`graphify/serve.py`).
Es **opcional** y complementa a `codebase-memory-mcp`:

| Necesidad al consultar codigo | Herramienta principal |
|---|---|
| Simbolos exactos, llamadas `inbound`/`outbound`, snippets y cobertura de indice | `codebase-memory-mcp` (`search_graph`, `trace_path`, `get_code_snippet`, `check_index_coverage`) |
| Arquitectura global, comunidades, hubs (`god_nodes`), caminos semanticos, impacto de PRs | `graphify-mcp` (`query_graph`, `get_node`, `get_neighbors`, `get_community`, `god_nodes`, `graph_stats`, `shortest_path`, `list_prs`, `get_pr_impact`, `triage_prs`) |
| Fallback sin MCP (subagentes o terminal) | `graphify query|affected|path|explain|god-nodes --graph <ruta>` y `codebase-memory-mcp cli --quiet <tool> '<json>' < /dev/null` |

`graphify-mcp` expone ademas 6 recursos de lectura (`graphify://report`, `graphify://stats`,
`graphify://god-nodes`, `graphify://surprises`, `graphify://audit`, `graphify://questions`),
recarga automaticamente el `graph.json` cuando cambia su `mtime` y soporta varios proyectos en
cache LRU (`GRAPHIFY_MAX_CONTEXTS=8`).

**Registro opcional del servidor MCP.** `graphify-mcp` abre el grafo que se le pasa
como argumento. **Sin argumentos abre `graphify-out/graph.json` de la carpeta
actual**, y el parametro `project_path` de sus tools resuelve tambien a
`<proyecto>/graphify-out/graph.json`: en un proyecto con varias raices ese es
solo el grafo de la raiz, no el combinado que usan el brief, el hub y el vault.
Registralo con la ruta del grafo del proyecto (ajusta la de `graphify-mcp` si
`which graphify-mcp` devuelve otra):

- **Claude Code (`.mcp.json` del proyecto, o `~/.claude.json` → `mcpServers`) / AGY / Gemini CLI (`mcpServers`):**
  ```json
  "graphify": {
    "command": "/Users/<usuario>/.local/bin/graphify-mcp",
    "args": ["/ruta/al/proyecto/graphify-out/merged-graph.json"]
  }
  ```
- **Codex (`~/.codex/config.toml`) / Grok (`~/.grok/config.toml`):**
  ```toml
  [mcp_servers.graphify]
  command = "/Users/<usuario>/.local/bin/graphify-mcp"
  args = ["/ruta/al/proyecto/graphify-out/merged-graph.json"]
  ```
- **Hermes (`~/.hermes/config.yaml` → `mcp_servers`):**
  ```yaml
  graphify:
    command: "/Users/<usuario>/.local/bin/graphify-mcp"
    args: ["/ruta/al/proyecto/graphify-out/merged-graph.json"]
  ```

Con una sola raiz la ruta es `<raiz>/graphify-out/graph.json`. Un registro global
sirve a un solo proyecto: con varios, va por proyecto. `estado.py` y `contexto.py
estado` avisan con una linea `[i]` cuando el binario esta instalado y el host no
lo tiene registrado; no es un fallo.

`agents/revisor.md` incluye `mcp__graphify__*` junto a `mcp__codebase-memory-mcp__*`. El brief
imprime siempre la ruta exacta `--graph <ruta>` del grafo activo para consultas puntuales.

## codebase-memory-mcp (consulta estructural, complementa a graphify)

[DeusData/codebase-memory-mcp](https://github.com/DeusData/codebase-memory-mcp):
servidor MCP local que indexa el codigo en un grafo persistente (funciones,
llamadas, rutas HTTP). Graphify sigue siendo la fuente del brief, el hub y el
vault; cbm se suma para **consultar** y se **reindexa** tras implementar.

**Instalacion** (una vez por maquina; configura solo los clientes detectados:
Claude Code, Codex, Hermes, Grok, Kimi, etc.):

```bash
curl -fsSL https://raw.githubusercontent.com/DeusData/codebase-memory-mcp/main/install.sh | bash
```

Reinicia el agente despues. Hermes lo registra en `mcp_servers` de
`~/.hermes/config.yaml`. Sin binario en el PATH el arnes lo omite y lo dice.

**Consultar** (antes de leer archivos a ciegas): `list_projects` /
`index_status`, `search_graph(name_pattern=...)`, `trace_path(function_name=...,
direction=inbound|outbound|both)`, `get_code_snippet`, `check_index_coverage`,
`detect_changes`. Niveles de evidencia: `Scout` (consulta rapida provisional),
`Verify` (por defecto: trazas + snippets + `check_index_coverage`) y `Auditor`
(cobertura completa y declaracion explicita de rangos omitidos). Antes de lanzar
un subagente que pueda no heredar MCP, consulta en el padre y pasa el paquete de
grafo y cobertura (proyecto, simbolos, rangos omitidos). Un agente sin MCP puede
usar la CLI **siempre con stdin cerrado** (`< /dev/null`):
`codebase-memory-mcp cli --quiet search_graph '{"project":"<p>","name_pattern":".*Foo.*"}' < /dev/null`.
El resultado es un indice, no evidencia: un AC no se da por cumplido por un nodo.

**Reindexar**: `contexto.py cbm` (o `refrescar`, o el `close --status done`)
llama `index_repository` por cada **repo**: una raiz de `harness/grafos.json` (o
la raiz del arnes) que es un repo se indexa entera; una raiz que es una carpeta
con un repo por servicio se indexa repo por repo, cada uno como su propio
proyecto de cbm, con su guarda de rama y su sello por HEAD. La primera vez sobre una raiz indexa el proyecto entero; despues es
incremental, que cubre la feature recien integrada. Exige `"status":"indexed"`,
no solo exit 0. Nunca bloquea el cierre; si falla, queda en el parte.
`HARNESS_SIN_CBM=1` lo apaga (CI y tests del arnes).

**El daemon es compartido y a veces no atiende.** Un solo daemon sirve a todas las
sesiones y agentes de la maquina (Claude, Hermes, Codex, Grok, Kimi...) y su
watcher reindexa por su cuenta cada cambio de git; con varias sesiones abiertas
puede tardar mas de 30 s en aceptar un cliente (`could not accept this client`,
`connection capacity reached`, `blocked by another mutation`). Eso es
transitorio, y el arnes lo trata asi en vez de dejarlo como un fallo que cada
agente resuelve a su manera:

| Situacion de una raiz | Que hace el arnes | Parte (`cbm.*`) |
|---|---|---|
| HEAD igual al ultimo indexado y arbol limpio | no llama al daemon | `al_dia` |
| indexa | sella HEAD (solo si el arbol estaba limpio) | `indexadas` |
| daemon ocupado/arrancando/parandose | 3 intentos con espera 5 s, 15 s; si sigue, **PENDIENTE** | `pendientes` (no es fallo) |
| ya fallo una raiz por esto | las demas quedan pendientes sin llamarlo (5 raices no pagan 5 esperas) | `pendientes` |
| daemon **vivo pero sin socket** o **sin `.sock.identity`** (`unverified`) | pendiente al instante, sin llamarlo ni esperar; **no se arregla solo** | `pendientes` (`causa: daemon_sin_socket` / `daemon_sin_identidad`) |
| build distinto, ruta no indexable, binario ausente | un solo intento, fallo visible con remediacion | `fallos` |
| error que no reconoce | un solo intento, fallo visible (no se difiere lo que no se entiende) | `fallos` |

Un pendiente queda en `graphify-out/.cbm_estado.json` (local, ignorado por git), se
muestra en `estado.py`, `contexto.py estado` y el brief, y **se reintenta solo** en el
siguiente `worktree start` o cierre, una vez y con 10 min de enfriamiento. No
cambia `fresco`/`vencidas` ni el exit code del cierre: el brief y el vault no
dependen de cbm. `contexto.py cbm` (comando explicito) si sale con 1 mientras haya
pendientes, y `--forzar` reindexa aunque HEAD no haya cambiado.

**Un agente que ve "cbm pendiente" no hace nada.** No reintenta en bucle y, sobre
todo, **no mata el daemon ni sus procesos a mano**. La unica excepcion es el aviso de
"daemon vivo sin socket" (siguiente seccion): ahi el agente avisa a la persona usuaria y
solo con su aprobacion corre `limpiar-cbm --reiniciar-daemon`. Lo que se verifico: `daemon stop`
ordenado se NIEGA mientras haya sesiones MCP conectadas ("NOT stopped -- N committed
client(s) still use it"), asi que no es el riesgo; el riesgo es matar el proceso
(`kill`, `pkill`): el daemon es de todas las sesiones, eso cancela el indexado en
curso y deja a cada sesion con su servidor MCP vivo pero sin daemon, que se cierra en
su siguiente consulta (la sesion se queda sin cbm hasta reconectar). En el log del
daemon aparece como `stop_requested` + un `connection_end` por sesion. Si hace falta
mirar, es solo lectura: `codebase-memory-mcp daemon status` y `contexto.py estado`.

**Procesos cbm sobrantes: `contexto.py limpiar-cbm [--solo-avisar]`.** Lista cada
proceso cbm como `EN USO` o `HUERFANO` y mata solo los huerfanos. Huerfano es lo
unico que se prueba: su padre murio y el sistema lo reasigno al init. Un servidor
MCP cuya sesion sigue viva es `EN USO` aunque este inactivo o tenga el enlace con el
daemon roto: no hay forma de saber si esa sesion lo va a necesitar, y matarlo la deja
con cbm caido. El daemon tampoco se toca nunca, salvo el caso probado de abajo. Seguridad: nunca mata a este mismo
comando ni a sus ancestros, vuelve a leer el comando justo antes del `kill` (si el
pid ya es otro programa, no lo toca) y usa SIGTERM antes de SIGKILL. Tambien borra los
`*.db.stage.*` del cache (~100 MB cada uno) con mas de 1 h, pero solo si no hay
daemon, worker ni cli de cbm vivos. No esta soportado en Windows (usa `ps`).

**Sesiones con cbm cortado.** `limpiar-cbm` marca ademas `| enlace al daemon CORTADO`
en las sesiones EN USO cuyo servidor MCP perdio su socket hacia el daemon (en `lsof` el
descriptor de datos, fd >= 3, dice `->(none)`; uno sano apunta a un peer). Se comprobo
tumbando a la fuerza un daemon de prueba aislado: el servidor sigue vivo y falla en su
siguiente consulta. **No se arregla desde fuera**: esa sesion tiene que reconectar el
MCP (en Claude Code, `/mcp` y Reconnect) o reiniciarse; matar su servidor solo adelanta el
fallo. Verificado en macOS; donde `lsof` no muestre `(none)` no detecta nada y no avisa de mas.

Lo que se probo para recuperarlas sin tocar la sesion (2026-10-29, con un daemon aislado) y
**no sirve**: (1) con un daemon nuevo YA disponible cuando llega la peticion, el servidor
cortado no reconecta: se cierra igual; (2) ninguna senal ayuda: SIGHUP lo mata y las demas
no hacen nada. Claude Code tampoco lo cubre: segun su documentacion (resumen de la pagina,
no el texto literal) un servidor MCP stdio que termina solo se reinicia a mano desde
`/mcp` -> Reconnect (o `/mcp reconnect all`, v2.1.284+); no hay comando de CLI, hook ni
variable para relanzarlo, y el reintento automatico es solo para servidores remotos
(HTTP/SSE). El Agent SDK tiene `reconnectMcpServer()`, pero solo sirve si el codigo
controla la sesion. En `claude -p` los servidores stdio se relanzan solos en la siguiente
llamada. Lo unico que `limpiar-cbm` puede hacer es decir **que terminal es cada sesion**:
cada fila de sesion EN USO trae la carpeta de su agente (`en ~/WebstormProjects/ADR`), y
`--reiniciar-daemon` la muestra tambien en la lista de sesiones que perderan cbm antes de
actuar. Un servidor intermedio que relance el hijo al cortarse seria la unica forma de que
no se repita, pero exige cambiar la configuracion MCP de cada agente y no es un patron
documentado: no esta instalado.

**Daemon vivo pero sin socket (visto el 2026-10-29).** Es la causa de un
"30 s sin aceptar cliente" que **no mejora esperando**. El proceso del daemon sigue
vivo y sostiene el lock, pero sus archivos `.sock`, `.anc` y `.sock.identity` ya no
existen en el directorio de coordinacion (`/private/tmp/cbm-daemon-<uid>/`; uno sano
los tiene). Sintomas, todos a la vez: `daemon status` dice `not running` (el hook de
augmentation avisa "no CBM daemon is running"), todo cliente nuevo falla tras 30 s con
`CBM daemon is active or starting but could not accept this client within 30000 ms`
(el mismo texto que un daemon ocupado) y el servidor MCP de una sesion nueva da
`CONNECT_TIMEOUT`. No se recupera solo: `daemon stop` no lo alcanza y ningun otro
daemon puede arrancar porque el lock es suyo; las sesiones que ya estaban conectadas
conservan su enlace abierto, las nuevas no pueden conectar. El arnes lo detecta antes de llamar al daemon (el
proceso tiene sockets unix abiertos y NINGUNA de sus rutas existe; sin datos de `lsof`
no acusa), deja la raiz pendiente en 0,1 s en vez de gastar 3 intentos de 30 s, y dice
el remedio. Se reevalua en cada refresco (es una lectura de `lsof`, no hay que enfriar), y
`estado`/`contexto.py estado` lo dicen **al arrancar la sesion** aunque ningun cierre haya
quedado pendiente: lo medido en ese momento manda sobre un pendiente viejo.

`contexto.py limpiar-cbm --reiniciar-daemon [--solo-avisar]` es lo unico que toca el
daemon: **solo si esta probado sin socket o sin `.sock.identity` (`unverified`)** (lo confirma dos veces con 1 s de pausa; un
daemon sano se rechaza y se remite a `daemon stop`). Antes de matar
lista las sesiones conectadas que perderan cbm hasta `/mcp` (las ya cortadas no), termina
al daemon y a sus workers (SIGTERM, luego SIGKILL; nunca sesiones) y comprueba que un
cliente nuevo conecta (`cli list_projects`, con stdin cerrado: **sin argumentos el `cli` lee
su JSON de stdin** y con un stdin heredado y abierto espera para siempre; con el JSON como
argumento, que es como lo llama el cierre, no pasa). No usa `daemon start`: deja un daemon
**permanente**; el primer cliente levanta uno efimero. `--solo-avisar` solo muestra a
quien afectaria. Cuando reiniciar lo decide la persona usuaria, no el agente.

**Aislamiento por proyecto fuera de `/tmp` (`scripts/cbm_proyecto.py`):** cuando trabajas
con varios proyectos en paralelo durante dias, compartir `/private/tmp/cbm-daemon-<uid>/`
hace que un reinicio o la desaparicion de `.sock.identity` corte a todos los proyectos a la
vez. `scripts/cbm_proyecto.py` actua como wrapper MCP y CLI sin procesos extra (`os.execvpe`)
que asigna un `CBM_RUNTIME_DIR` y `CBM_CACHE_DIR` deterministas por proyecto bajo
`~/.cbm/p/<hash12>/{r,c}` (fuera de `/tmp`, respetando el limite de 104 bytes de `sun_path`
en macOS). Agrupa todos los sub-repos y worktrees de un mismo proyecto en la raiz que declara
`harness/feature_list.json` (o la raiz git principal).

```bash
"$PY" "$H/cbm_proyecto.py" --harness-info          # muestra raiz, runtime y cache del proyecto
"$PY" "$H/cbm_proyecto.py" --harness-config-mcp    # snippets MCP para Claude, AGY, Gemini, Grok, Codex, Hermes
"$PY" "$H/cbm_proyecto.py" --harness-activar       # alinea contexto.py con el modo aislado (~/.cbm/modo-aislado)
"$PY" "$H/cbm_proyecto.py" --harness-desactivar    # vuelve al daemon global
```

Una vez activado (`--harness-activar` o `"cbm_aislado": true` en `harness/grafos.json`),
`contexto.py cbm`, `refrescar`, `estado` y `limpiar-cbm --reiniciar-daemon` operan solo sobre
el daemon del proyecto actual sin tocar los de otros proyectos. `HARNESS_CBM_GLOBAL=1` o
`HARNESS_CBM_AISLADO=0` fuerzan el daemon global puntualmente.

**Que borro el socket: no esta establecido, y se probo mucho.** Lo que SI se sabe de
la unica vez que se vio (2026-10-29): el daemon era efimero (`--cbm-daemon-internal`) y
arranco el 23-oct; sesiones que se conectaron el 27-oct por la tarde si lo lograron, asi
que el socket existia entonces. A las **00:49:24 del 28-oct** alguien **recreo**
`lifetime.lock` (inodo nuevo, mientras el daemon seguia sosteniendo el viejo) y los
`.sock`/`.anc`/`.sock.identity` desaparecieron: un proceso trato al daemon como muerto y
limpio su carpeta. El equipo estaba despierto y en uso; el binario no cambio (solo hay una
copia, sin tocar desde el 1-oct) y el log del daemon no registra nada de eso.

Descartado con pruebas contra un daemon de prueba aislado (`CBM_CACHE_DIR` y
`CBM_RUNTIME_DIR` propios, sin tocar el real):

| Hipotesis | Prueba | Resultado |
|---|---|---|
| un cliente que da timeout borra los sockets | daemon congelado con SIGSTOP + `cli` | espera 30 s, falla con `endpoint is held by pid N ... likely dead`; archivos intactos; al reanudar responde |
| el hook `hook-augment` (corre en cada Bash/Grep/Read) | idem, con comandos de busqueda reales | ni borra ni recrea nada (los inodos no cambian); congelado el daemon imprime "no CBM daemon is running" |
| saturacion real del socket | cola de conexiones llena (rechaza en la 32), clientes y hook | el `cli` da `active or starting but could not accept this client within 30000 ms` (el mismo texto que un socket perdido); archivos intactos |
| un `daemon stop` improvisado por un agente | sesion MCP conectada + `daemon stop` | se niega (`NOT stopped -- 1 committed client(s)`) y no toca nada |
| carrera de apagado de un daemon efimero | 40 rondas x 4 clientes con jitter, ~100 arranques/paradas | no reproducido (el detector nuevo vigilaba cada ronda) |
| el limpiador de `/tmp` de macOS | sockets de `/tmp` mas viejos siguen ahi | descartado |

Dos hallazgos laterales, ambos reales: (1) un arranque concurrente en un cache nuevo puede
fallar con `CBM daemon failed to start: reservation_validation failed` (2 de 4 clientes en
la primera ronda; despues, nunca): es transitorio y otra cosa que el socket perdido; (2) el
texto `could not accept this client` **no distingue** daemon saturado de socket perdido, por
eso el arnes mira los procesos en vez de fiarse del mensaje.

Como la causa no se reproduce, el arnes cubre el ESTADO: lo detecta, lo dice al arrancar la
sesion y en el cierre, lo repara con `--reiniciar-daemon`, y la proxima vez deja la **huella
forense** que aqui hubo que reconstruir a mano (`runtime_dir` en `.cbm_estado.json` y en el
`Al fallar:`): fecha del ultimo cambio de la carpeta del daemon e inodo/mtime de cada
archivo. Con eso, un nuevo caso dice a que hora se perdio y quien recreo `lifetime.lock`.

**Cuando el daemon no atiende, el arnes deja evidencia.** Un "30 s sin aceptar
cliente" tiene mas de una causa (ocupado, o vivo sin socket) y el texto del cliente es
el mismo; los disparadores de la saturacion no se pudieron reproducir (ni con un cierre
real de 5 raices ni con sondas concurrentes). Al quedar una raiz pendiente se guarda una
foto barata, sin tocar el daemon: carga, swap, procesos cbm por rol, sesiones cortadas,
pids de daemons sin socket y cuantos reindexados del watcher hay en la cola del log. Sale en `estado`/el cierre
como `Al fallar: ...` y las ultimas 20 quedan en `diagnosticos` de
`graphify-out/.cbm_estado.json`. Si el aviso reaparece, esos datos dicen si fue carga,
memoria, churn del watcher o sesiones cortadas, en vez de adivinar.

**La normativa instalada no entra al grafo.** `stack.py normalizar` deja en el
`.graphifyignore` de cada repo un bloque propio (entre las marcas `harness-flow`)
con las carpetas `rules/` y `skills/` de `.claude`, `.agents`, `.gemini` y `.grok`
y los validadores que instala. Sin el, `graphify update` las indexa como
documentos: cada skill, tres veces. Medido en proyectos reales eran entre el 2 % y
el 29 % de los nodos, y en un repo chico casi todo el grafo. graphify respeta el
`.graphifyignore` de un repo aunque el grafo se construya desde la carpeta que lo
contiene. Lo que el proyecto escribio fuera del bloque no se toca. La superficie
del brief descarta ademas esas rutas a cualquier profundidad (`ms-x/.claude/...`).

**`node_modules` no se indexa, ni en cbm ni en graphify.** Las dos herramientas lo
excluyen por diseno, a cualquier profundidad y con o sin `.gitignore`. Comprobado en
cbm 0.11.0 y graphify 0.9.73 con un repo de prueba con `node_modules` suelto y anidado
(`packages/web/node_modules`) y sin `.gitignore`; y en los 8 proyectos que cbm tenia
indexados (dos fronts incluidos) hay 0 nodos dentro de `node_modules`. cbm ni siquiera
deja re-incluirlo con `!node_modules/` en `.cbmignore`, y un `.graphifyignore` solo puede
excluir mas. Aun asi el arnes lo vigila, para que una version nueva que lo rompa no pase
en silencio y sin llamadas extra al daemon:

- graphify: `refrescar` da por fallido el update (y no sella la raiz) si `graph.json` trae
  nodos cuyo archivo cuelga de un `node_modules`.
- cbm: si la raiz tiene un `node_modules` (en sus 4 primeros niveles) y el `excluded` del
  propio resultado del indexado no lo lista, va a `fallos` con el remedio (`.cbmignore`).
  Con `excluded.dirs` truncada, o sin ese dato, no afirma nada: la ausencia no es prueba.

Otros directorios de dependencias o artefactos que un front puede tener **no** estan
cubiertos por igual. En un repo SIN `.gitignore` se colaron: en ambas herramientas
`.pnpm`, `jspm_packages`, `.nx`, `.vite`, `out`, `www`, `public`, `.output`, `.firebase`,
`playwright-report`, `test-results`; solo en graphify `bower_components`, `.pnpm-store`,
`.yarn/cache`, `.yarn/releases`, `vendor`, `coverage`, `tmp`, `deploy`, `.vercel`,
`.netlify`; solo en cbm `build` y `storybook-static`. Ambas respetan `.gitignore` (graphify
tiene `--no-gitignore`), que en un front normal ya los cubre. Si alguno estorba, se excluye
por proyecto con `.cbmignore` / `.graphifyignore` (sintaxis gitignore); el arnes no
modifica repos ajenos por su cuenta.

Variables: `HARNESS_CBM_INTENTOS` (3), `HARNESS_CBM_ESPERA_S` (5, base del
backoff), `HARNESS_CBM_ENFRIAMIENTO_S` (600).

**Una carpeta de repos no es un proyecto.** cbm exige probar la rama, y una
carpeta no tiene: antes una raiz como `{"nombre": "micros", "path":
"~/GolandProjects/miproyecto"}` se omitia entera con "no es un repo git" y el
backend no se reindexaba nunca (en un proyecto real el indice tenia dos meses y
cientos de commits de atraso). Ahora cada repo hijo es su unidad; los worktrees
(`*-wt`) y `docs/`, `harness/` no cuentan. Una carpeta sin repos sigue omitida,
con su motivo.

**Lo que no esta indexado se dice.** `estado.py` y `contexto.py estado` listan,
medido en el momento, cada repo que cbm no indexa y por que (rama de feature,
worktree, sin git) y los que todavia no se indexaron nunca. Antes eso era una
linea del refresco y nada mas.

**El brief nombra el proyecto.** Las tools de cbm piden `project`, y cada repo es
uno distinto (`Users-...-ms-payment-service`). El sello guarda el nombre que
devuelve `index_repository`; el brief y el briefing del revisor listan el de
cada repo de la feature en la linea `proyectos de codebase-memory`. No lo
busques en `list_projects`.

**El sello vale contra el daemon donde se indexo.** Guarda si fue el global o el
aislado del proyecto: al cambiar de modo el cache nuevo arranca vacio y la raiz
deja de contar como al dia.

**Los tests del arnes no indexan.** Un test que corre `worktree.py start` o
`gate.py close` sin `HARNESS_SIN_CONTEXTO`/`HARNESS_SIN_CBM` indexa su carpeta
temporal en el daemon compartido y la deja ahi: asi se juntaron decenas de
proyectos `tmp.../proyecto` que ya no existian.

**Solo ramas estables, nunca worktrees.** Se indexa un repo solo si esta parado
en `develop`, `main`, `master` o `release`/`release/*`/`release-*`. Un worktree de
feature se omite siempre, aunque su rama se llame `develop`: es trabajo en curso,
y indexarlo meteria codigo sin integrar bajo un proyecto que nadie limpia. Se
decide con git (`--git-common-dir` vs `--absolute-git-dir`), no por el nombre de
la carpeta. HEAD desacoplado o una carpeta sin git tambien se omiten. Lo omitido
queda en `cbm.ramas_omitidas` del parte con su motivo. Para cambiar la lista:
`"ramas_indexables": ["develop", "main"]` en `harness/grafos.json` (acepta globs).
Consecuencia: lo que cierra una feature se ve en cbm cuando el cierre integra y
la raiz queda en la rama estable; hasta entonces el indice no tiene su trabajo.
