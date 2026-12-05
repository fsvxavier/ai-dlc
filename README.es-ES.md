# ai-dlc

[English](README.md) | [Português (Brasil)](README.pt-BR.md) | **Español (España)**

Una skill de agente independiente del proyecto que ejecuta el ciclo de vida de desarrollo dirigido por IA (AI-DLC) como un flujo de trabajo con gates.
El agente planifica, pregunta y registra; la persona decide. Cada stage escribe sus artefactos, plantea sus preguntas en un archivo
y se detiene en un gate hasta que la persona aprueba o pide cambios. Cada decisión, gate y revisión se añade a un
registro de auditoría mediante un script auxiliar determinista.

- 5 fases: inicialización, ideación, inception, construcción, operación.
- 33 stages en total; cada scope ejecuta un subconjunto de ellos (consulta [Scopes](#scopes)).
- 12 scopes, incluido `lean` para cambios pequeños.
- Gates de aprobación humana y un rastro de auditoría (`audit.md`), con un archivo de estado (`aidlc-state.md`) contrastado con él.

La skill es la definición del proceso. No contiene código de aplicación y no sustituye a tus tests ni a tu CI.

Para un recorrido del día a día, consulta [docs/usage-guide.es-ES.md](docs/usage-guide.es-ES.md).

## Instalar desde un marketplace

El repositorio es también un marketplace de plugins. `plugins/ai-dlc/` es un único plugin (skill, agente revisor de solo lectura y hooks)
para Claude Code, Codex, Cursor y Copilot, y la misma carpeta es un power de Kiro (su `plugin.json` de la raíz). Los marketplaces leen la
rama por defecto (`main`), así que estos comandos funcionan una vez que la versión se haya fusionado en ella; Codex puede fijar otra rama con `--ref`.

| Herramienta | Cómo instalar | Qué instala |
|---|---|---|
| Claude Code | `/plugin marketplace add fsvxavier/ai-dlc`, y después `/plugin install ai-dlc@ai-dlc` (o `claude plugin marketplace add ...` y `claude plugin install ai-dlc@ai-dlc` en una terminal) | skill, agente revisor, hooks |
| Codex | `codex plugin marketplace add fsvxavier/ai-dlc` (añade `--ref develop` para probar la rama de desarrollo), y después `/plugins` e instala `ai-dlc`. Codex te pide que confíes en los hooks; solo ejecuta los hooks de plugins instalados a mano en la aplicación de escritorio | skill, hooks |
| Copilot | CLI: `copilot plugin marketplace add fsvxavier/ai-dlc`, y después `copilot plugin install ai-dlc@ai-dlc`. VS Code: "Chat: Manage Plugin Marketplaces", añade `fsvxavier/ai-dlc` e instala `ai-dlc`. Agente en la nube: haz commit de `.github/copilot/settings.json` con `extraKnownMarketplaces` indicando este repositorio y `enabledPlugins: {"ai-dlc@ai-dlc": true}` | skill, agente revisor, hooks |
| Cursor | Marketplace de equipo: Dashboard, Plugins, Team marketplaces, New marketplace, Import from a repository (`fsvxavier/ai-dlc`), y después instala `ai-dlc` desde Customize. El marketplace público de Cursor requiere un envío previo | skill, agente revisor, hooks |
| Kiro | Panel Powers, Add Custom Power, Import power from a repository URL: `https://github.com/fsvxavier/ai-dlc/tree/main/plugins/ai-dlc` | skill (los powers no incluyen hooks ni agentes; usa `install.py --tools kiro --with-hooks` para ellos) |
| OpenCode | Sin marketplace. Usa `install.py --tools opencode` (más abajo) o un instalador de skills como `npx skills add fsvxavier/ai-dlc` | skill |
| Kilo Code | Su marketplace está curado (las entradas pasan por el repositorio del marketplace de Kilo), así que no hay ningún marketplace que añadir. Usa `install.py --tools kilo` (más abajo) | skill |

Los hooks de los plugins se instalan para tu usuario, de modo que se ejecutan en todos los proyectos; solo actúan donde hay un intent de AI-DLC activo
y permiten todo lo demás. La carpeta del plugin es la única copia de la skill: `install.py` también copia desde ella, de modo que un cambio
ahí llega a ambas vías de instalación. El plugin incluye además la carpeta `evals/`, que el agente nunca carga.
Los formatos de manifiesto y de hooks siguen la documentación de cada herramienta tal como se comprobó el 2026-12-05. La importación de subcarpeta de Kiro,
los hooks de plugin de Cursor y la variable de raíz del plugin de Copilot no se probaron con una copia instalada.

## Instalar desde un checkout

Ejecuta el instalador desde un checkout de este repositorio. Copia `plugins/ai-dlc/skills/ai-dlc/` en la carpeta de skills que lee cada herramienta
y añade un bloque idempotente `<!-- ai-dlc:start -->` ... `<!-- ai-dlc:end -->` al `AGENTS.md` del proyecto
(y a `CLAUDE.md` en el caso de Claude Code).

```bash
# Preview the plan without writing anything
python3 install.py --tools claude-code,codex --target /path/to/project --dry-run

# Project install: skill, instruction blocks, hooks and reviewer agents
python3 install.py --tools claude-code --target /path/to/project --with-hooks --with-reviewers

# Several tools at once, or every supported tool
python3 install.py --tools codex,cursor,kiro --target /path/to/project
python3 install.py --tools all --target /path/to/project

# User-level install: the skill folder only, in the home folder
python3 install.py --tools codex,claude-code --user
```

`--with-hooks` y `--with-reviewers` necesitan `--target`; `--user` instala solo la skill. `--force` sobrescribe los archivos
copiados que difieran. Ejecuta `python3 install.py --help` para ver la lista completa de opciones.

| Herramienta (`--tools`) | Carpeta de la skill (proyecto) | Archivo de instrucciones | Hooks (`--with-hooks`) | Agente revisor (`--with-reviewers`) |
|---|---|---|---|---|
| `claude-code` | `.claude/skills/ai-dlc/` | `AGENTS.md` más `CLAUDE.md` que lo importa | `.claude/settings.json`: registro de respuestas, los cinco guards, registro de artefactos, recordatorio de parada | `.claude/agents/` |
| `codex` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.codex/hooks.json`: registro de respuestas, los cinco guards (shell y parches), registro de artefactos, recordatorio de parada | `.codex/agents/` (TOML) |
| `cursor` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.cursor/hooks.json`: registro de respuestas, los cinco guards, registro de artefactos, recordatorio de parada | `.cursor/agents/` |
| `copilot` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.github/hooks/aidlc.json`: registro de respuestas, los cinco guards, registro de artefactos, recordatorio de parada (entradas bash) | `.github/agents/` (`.agent.md`) |
| `opencode` | `.agents/skills/ai-dlc/` | `AGENTS.md` | ninguno | `.opencode/agents/` |
| `kilo` | `.agents/skills/ai-dlc/` | `AGENTS.md` | ninguno | `.kilo/agents/` |
| `kiro` | `.kiro/skills/ai-dlc/` | `AGENTS.md` | `.kiro/hooks/aidlc.json`: registro de respuestas, los cinco guards (exit 2), registro de artefactos, recordatorio de parada | `.kiro/agents/` |

Qué recibe cada herramienta, en resumen:

- Con `--with-hooks`, Claude Code, Codex, Cursor, Copilot y Kiro registran cada respuesta mediante su hook de envío de prompt y
  ejecutan cinco guards antes de que se ejecute una herramienta: `write-guard` (no se escribe fuera de `aidlc/` antes de que se apruebe el plan), `audit-guard`
  (solo `aidlc.py` escribe `audit.md`), `artifact-freeze` (no se edita un artefacto `READY` hasta que `ARTIFACT_UPDATED` anula el
  veredicto), `review-scope` (una revisión por unidad abierta no puede acceder a la carpeta de otra Unit) e `install-guard` (nada de `sudo`, y
  ninguna instalación de paquetes del sistema que la persona no haya aprobado en el plan). Después de que se ejecute una herramienta,
  `artifact-record` registra `ARTIFACT_CREATED` o `ARTIFACT_UPDATED` (marcado `by=hook`) para cada archivo de artefacto que el agente cambió sin registrarlo.
  Un recordatorio de parada informa de los hallazgos sobre el estado, como máximo
  tres veces seguidas para los mismos hallazgos. `plugins/ai-dlc/skills/ai-dlc/references/hooks.md` describe cada uno.
- Cada hook se puede desactivar para un intent con `- <hook>: off` bajo `## Hooks` en `aidlc-state.md`.
- En todas las herramientas, con hooks o sin ellos, `aidlc.py` rechaza un `GATE_APPROVED` sin un `HUMAN_TURN` posterior a su `GATE_PRESENTED`.
- OpenCode y Kilo Code no tienen hooks; sus reglas se aplican solo a nivel de prompt, además de los rechazos del script.
- Los agentes revisores son de solo lectura únicamente donde el archivo del agente puede expresarlo: OpenCode y Kilo Code deniegan edición y shell, y
  Cursor establece `readonly`. El archivo TOML de Codex no puede hacer que el agente sea de solo lectura, así que allí la regla es una instrucción. Comprueba
  la versión instalada antes de fiarte de ello.

Los hooks se fusionan, no se reemplazan: solo se tocan las entradas que llaman a `hook_human_turn.py` o `hook_guard.py`, y las demás
claves y elementos se mantienen. Un launcher termina con código 2 solo cuando el guard de Kiro rechaza una llamada a propósito; un auxiliar ausente o roto
termina con 0, de modo que nunca bloquea la herramienta. Consulta
`adapters/README.md` y los README de cada herramienta en `adapters/` para conocer las salvedades.

## Inicio rápido

Una vez instalado, pide al agente lo que necesites con palabras normales. Nombrar un scope es el camino más rápido; sin él, el agente asocia la
petición a un scope y te pide que lo confirmes.

```text
Use AI-DLC to build a small task-tracker HTTP API.
/ai-dlc fix the login redirect bug
Run this through AI-DLC: add CSV export to the reports page.
Scope: feature. Add rate limiting to the public search endpoint.
Resume the AI-DLC intent in progress.
```

El primer turno de una ejecución:

1. El agente confirma el scope en una línea (un scope nombrado se toma como tu elección; una coincidencia por palabra clave o del composer espera a que
   lo confirmes o elijas otro).
2. Crea el intent (`aidlc.py init`) y ejecuta los tres stages de inicialización sin gate.
3. Trabaja stage a stage. Las preguntas van a un archivo de preguntas con una opción `X) Other` y una etiqueta `[Answer]:` en blanco,
   y el agente espera tu respuesta.

En un gate, el agente da un breve mensaje de finalización con la lista de artefactos y rutas, y termina su turno con dos respuestas posibles:

- `Approve and continue` registra `GATE_APPROVED` y pasa al siguiente stage.
- `Request changes` registra `GATE_REJECTED`, reabre el stage, lo revisa y vuelve a presentar el gate.

Cualquier otra respuesta se trata como una pregunta (se responde y el gate sigue abierto), como una respuesta de "sigue con lo recomendado" solo para las preguntas
de este stage, o como una respuesta poco clara (el agente pregunta una vez). Un gate nunca se aprueba por silencio.

Para reanudar, nombra el intent o di simplemente que quieres continuar. El agente lee los artefactos del stage, `memory.md`,
`audit.md` y `aidlc-state.md`, y después ejecuta `aidlc.py status` y `aidlc.py validate-state`, y reanuda en el primer
stage marcado como `[-]`, `[?]` o `[R]`.

## Scopes

Un scope elige qué stages se ejecutan. La pertenencia de cada stage está en su archivo de stage; los archivos de scope de
`plugins/ai-dlc/skills/ai-dlc/references/scopes/` contienen las claves de ceremonia. "Stages" cuenta todos los stages que ejecuta el scope, incluidos los
tres stages de inicialización. "Gates" cuenta los gates de aprobación, que son todos los stages posteriores a la inicialización (un stage
por unidad pasa un gate por cada Unit).

| Scope | Cuándo | Stages | Gates |
|---|---|---|---|
| `bugfix` | Un bug concreto en un código base existente | 9 | 6 |
| `classic` | Se usa cuando la persona se niega a elegir un scope; ceremonia al estilo v1 a lo largo de Inception y Construction | 18 | 15 |
| `enterprise` | Trabajo regulado que necesita el rastro de auditoría completo; se ejecutan todos los stages | 33 | 30 |
| `express` | La ejecución más ligera, de los requisitos al despliegue, sin pasada de diseño ni revisores | 10 | 7 |
| `feature` | Funcionalidad nueva con el ciclo de vida completo a una profundidad práctica | 33 | 30 |
| `infra` | Cambio de infraestructura o de despliegue, partiendo de la topología de despliegue | 15 | 12 |
| `lean` | Cambio pequeño: una errata, un ajuste, una corrección de una línea; tres gates, sin diseño | 6 | 3 |
| `mvp` | El núcleo de un producto, entregado rápido; se omite la operación | 23 | 20 |
| `poc` | Spike que responde si algo puede funcionar; desechable por diseño | 8 | 5 |
| `refactor` | Reestructurar código sin cambiar el comportamiento | 10 | 7 |
| `security-patch` | CVE o vulnerabilidad que debe corregirse y desplegarse rápidamente | 10 | 7 |
| `workshop` | Sesión de grupo facilitada con gates obligatorios y un suelo de tests Minimal | 26 | 23 |

Las palabras clave (palabras completas, sin distinguir mayúsculas de minúsculas) solo proponen candidatos. `scope-match` los lista:
`bugfix` (fix, bug, broken, bugfix), `express` (express, lightweight), `infra` (infrastructure, deploy, infra),
`lean` (typo, tweak, one-line, small change, quick fix), `mvp` (mvp, minimum viable), `poc` (proof of concept, prototype,
poc, spike), `refactor` (refactor, clean up, simplify), `security-patch` (security, CVE, vulnerability, patch),
`workshop` (workshop, lab, training). `classic`, `enterprise` y `feature` no tienen palabras clave.

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `plugins/ai-dlc/skills/ai-dlc/SKILL.md` | Punto de entrada de la skill: las reglas que siempre se aplican, el bucle, las esperas y los gates, y una tabla de carga bajo demanda |
| `plugins/ai-dlc/skills/ai-dlc/references/` | Detalle que se carga bajo demanda: `conductor.md`, `scopes.md`, `stage-table.md`, `stages/`, `protocol/`, `agents/`, `knowledge/`, `memory-seeds/`, `templates/`, `extensions/`, `companion/` |
| `plugins/ai-dlc/skills/ai-dlc/scripts/aidlc.py` | Auxiliar determinista (solo stdlib, Python 3.9+, sin red): estado, auditoría, gates, sensores, ARS, coincidencia de scope |
| `plugins/ai-dlc/skills/ai-dlc/scripts/hook_*.py` | Auxiliares de hooks opcionales (registro de respuestas, guard previo a la escritura, recordatorio de parada) |
| `plugins/ai-dlc/` | El plugin del marketplace y fuente única: skill, agentes revisores, archivos de hooks y manifiestos por herramienta |
| `install.py` | Instalador: copia la skill, los hooks y los agentes revisores desde `plugins/ai-dlc/` (y `adapters/`) a un proyecto o a la carpeta personal |
| `adapters/` | Archivos solo para el instalador: bloques de instrucciones en `shared/`, hooks de Kiro y agentes revisores para Codex, OpenCode, Kilo Code y Kiro |
| `tests/` | Suite de unittest, incluidas las comprobaciones del repositorio (escaneo de términos de proveedor, estructura de la skill) |
| `plugins/ai-dlc/skills/ai-dlc/evals/` | Escenarios de comportamiento, comprobador, runner local y resultados registrados |
| `docs/` | Guía de uso (`docs/usage-guide.es-ES.md`) y sus traducciones |
| `AGENTS.md` | Guía para los agentes que trabajan en este repositorio |

## Pruebas

Tests unitarios (`unittest` de la stdlib; nunca tocan la carpeta personal real):

```bash
python3 -m unittest discover -s tests -q
```

Ejecuta un solo módulo mientras iteras, por ejemplo `python3 -m unittest tests.test_install -q`.

Las evals comprueban si se obedece la prosa de la skill, no solo que los scripts funcionen:

- `plugins/ai-dlc/skills/ai-dlc/evals/SUBAGENT_PROTOCOL.md` describe el protocolo dentro de la sesión, en el que un orquestador hace de usuario y de agente
  con subagentes.
- `plugins/ai-dlc/skills/ai-dlc/evals/run.py` es un runner local para una CLI real (`claude` o `codex`): `python3 plugins/ai-dlc/skills/ai-dlc/evals/run.py --tool claude --scenario all --skill-path <installed skill folder>`.
  Sin `--skill-path` ejecuta la línea base RED. Las carpetas de ejecución van a la carpeta temporal del sistema, no al repositorio.
- `plugins/ai-dlc/skills/ai-dlc/evals/check.py` es el comprobador determinista que lee los archivos que deja una ejecución.

Resultados actuales (detalles en `plugins/ai-dlc/skills/ai-dlc/evals/results/`):

| Medida | Resultado | Registro |
|---|---|---|
| Escenarios de comportamiento (GREEN, última ejecución) | 26 de 27 superados, 1 sin completar, con una única ejecución cada uno (no se aplicó la regla de 3 ejecuciones del plan, por coste) | [`plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md) |
| Recall del disparador (positivos que seleccionan la skill) | 70 de 70 respuestas | [`plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md) |
| Falsa activación (negativos que seleccionan la skill) | 0 de 75 respuestas | [`plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md) |

Ejecuciones anteriores: [`red-baseline.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/red-baseline.md) (sin skill), [`green-1.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-1.md),
[`green-2.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-2.md), [`green-3.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-3.md), [`green-4.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-4.md) y
[`skill-md-microtests.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/skill-md-microtests.md).

## Limitaciones declaradas

- **Sin builds paralelos en worktrees.** Las Units se construyen de una en una en el árbol de trabajo. El protocolo de unidades en paralelo
  describe el orden; no ejecuta Units en worktrees separados.
- **Sin reclamación de Units entre varios equipos.** La skill no coordina qué equipo es propietario de una Unit ni bloquea Units entre
  personas.
- **La cobertura de hooks difiere según la herramienta.** Codex solo ve las lecturas de archivos a través del shell, así que `review-scope` comprueba allí los comandos,
  no sus propias lecturas de archivos. `artifact-record` ve una escritura solo después de que la herramienta se ejecute y al final del turno, así que
  una escritura que registra no la rechazó `artifact-freeze`; registrarla anula un veredicto `READY`, como debe ser. `beforeReadFile` de Cursor y el rechazo con exit 2 de `PreToolUse` de Kiro siguen la documentación de las herramientas
  tal como se comprobó el 2026-12-05 y no se ejecutaron con una copia instalada.
- **Los gates son barreras de protección, no un límite de seguridad.** Los hacen cumplir las reglas de la skill, las comprobaciones de estado y, donde
  se ejecutan hooks, los hooks. Los hooks fallan en abierto ante cualquier error y funcionan en la medida de lo posible. En las herramientas sin hooks (OpenCode, Kilo Code y
  Kiro para las respuestas), las reglas son solo a nivel de prompt, y un modelo que las ignore no se ve detenido. No confíes en los gates
  para proteger secretos ni sistemas de producción; usa tus propios controles de acceso.
- **Límites conocidos de las evals** (de `plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`, una ejecución cada una; no se aplicó la regla de 3 ejecuciones, 2 de 3, del plan, por coste):
  26 de 27 escenarios se superan en su última ejecución. `gate-recommended-option` no se completó en la última ejecución (el
  clasificador de permisos de la sesión detuvo al agente simulado a mitad de la ejecución); su fallo anterior, un `last-reply.md` obsoleto
  registrado dos veces, ahora lo rechaza el script. El protocolo de evals no ejecuta los hooks del host, así que los guards están cubiertos por
  tests unitarios (`tests/test_hook_guards.py`), no por los escenarios de comportamiento.
- El soporte de las herramientas sigue las notas de los adaptadores tal como se comprobó el 2026-12-05. Los nombres de eventos de hooks y las listas `tools` de los revisores de algunas
  herramientas no se han verificado con las versiones instaladas; vuelve a comprobarlos cuando se actualice una herramienta.

## Licencia

Apache License 2.0. Consulta [LICENSE](LICENSE).
