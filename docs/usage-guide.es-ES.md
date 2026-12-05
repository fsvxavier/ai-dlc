# Guía de uso de AI-DLC

[English](usage-guide.md) | [Português (Brasil)](usage-guide.pt-BR.md) | **Español (España)**

Esta guía recorre una funcionalidad de principio a fin y después cubre las decisiones y las vías de recuperación que te encontrarás.
Para saber qué es la skill y cómo instalarla, consulta el [README](../README.es-ES.md).

La regla que debes tener presente: el agente planifica, pregunta y registra; tú decides. Nunca aprueba un gate por ti, nunca elige un
scope en silencio y nunca avanza porque crea que un stage ha terminado.

## 1. Un ejemplo práctico: exportación a CSV en la página de informes

Supón que la skill está instalada en tu proyecto (por ejemplo `python3 install.py --tools claude-code --target . --with-hooks`)
y abres una sesión en la raíz del proyecto.

### Inicio

Escribes una petición que nombra el proceso y, opcionalmente, el scope:

```text
Use AI-DLC to add CSV export to the reports page. Scope: feature.
```

Como has nombrado el scope, el agente no ejecuta el composer. Dice en una línea qué scope está usando y que puedes
cambiarlo, y después crea el intent:

```bash
python3 <skill>/scripts/aidlc.py init --label "csv-export-reports" --scope feature --space <space>
```

El comando imprime la carpeta del intent. Todo lo de esta funcionalidad vive bajo ella:

```text
aidlc/
  active-space                      # the name of the active space
  spaces/<space>/
    active-intent                   # the path of the active intent
    memory/                         # org, team and project rules; phase guardrails come from the skill
    intents/<YYMMDD>-csv-export-reports/
      aidlc-state.md                # scope, depth, stage marks, extensions, operation opt-in
      project-description.json      # the request text, verbatim (state-init writes it)
      audit.md                      # append-only event log; only the script writes it
      memory.md                     # the learnings diary, when the scope keeps one
      last-reply.md                 # your latest message, masked; rewritten each turn
      ideation/  inception/  construction/  operation/  verification/
```

A continuación el agente ejecuta los tres stages de inicialización (`workspace-scaffold`, `workspace-detection`, `state-init`). No tienen
gate; preparan el espacio de trabajo y el estado, y el agente sigue adelante directamente.

Si alguna vez te preguntas si el agente está siguiendo el proceso, mira `audit.md`: cada inicio de stage, pregunta, gate,
aprobación y revisión aparece allí con una marca de tiempo UTC que escribió el script.

### Elección del scope

El scope decide qué stages se ejecutan. Con `feature`, el agente recorre el ciclo de vida completo con profundidad Standard,
con pasadas de revisión y confirmación de resumen activadas. Si tu petición no hubiera nombrado un scope, el agente habría ejecutado
`scope-match` sobre tu texto y te habría mostrado los candidatos, por ejemplo `bugfix` para una petición con la palabra "fix". Una
coincidencia por palabra clave es solo un candidato: tú lo confirmas o eliges otro scope. Sin coincidencia por palabra clave, el agente puntúa cinco
factores de riesgo con `aidlc.py ars` y propone un scope con sus razones. Aun así, eliges tú.

### Captura del intent y preguntas

El primer stage con contenido real te hace preguntas. El agente no pone una lista de preguntas en el chat. Escribe un
archivo de preguntas en la carpeta del stage, `ideation/intent-capture-questions.md`, y te remite a él:

```markdown
## Question 1: Which format should the export use?

Why it matters: the parser on the reports side and the column order depend on it.

A) Comma-separated, UTF-8 with a header row (Recommended)

B) Comma-separated, no header row

X) Other (please specify)

[Answer]:
```

Cada pregunta tiene una opción `X) Other`, una opción `(Recommended)` cuando el agente tiene una, y una etiqueta `[Answer]:` en blanco.
Puedes responder de tres maneras, y el agente escribe tu respuesta de vuelta en la etiqueta:

- Editar el archivo: rellena las etiquetas y después di que has terminado.
- Responder en el chat: contesta con la letra, por ejemplo `Question 1: A`. El agente registra la letra en la etiqueta.
- Usar una herramienta de preguntas estructuradas, si tu herramienta la tiene. El agente sigue escribiendo el archivo.

Si una respuesta es vaga o contradice una anterior, el agente pregunta una vez, en el archivo, y espera. No rellena el hueco
con una suposición en silencio. Toda suposición que sí hace queda listada en el artefacto que depende de ella.

### Confirmación del resumen

Los stages con confirmación de resumen activada te muestran un resumen consolidado de todas las respuestas antes de escribir ningún artefacto.
El resumen es una lista con viñetas, una por respuesta o decisión, y la entrada de confirmación del archivo de preguntas ofrece las dos respuestas:

```markdown
## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]:
```

Responde `Looks correct` si el resumen es correcto. Ten claro lo que significa: `Looks correct` solo se acepta en este
punto de control del resumen. Nunca es la aprobación de un gate. Si algo está mal, di qué, y el agente corrige el resumen
y vuelve a preguntar.

### Artefactos

Una vez confirmado el resumen, el agente escribe los artefactos del stage bajo la carpeta de la fase, por ejemplo
`inception/requirements-analysis/requirements.md`. Cada escritura de archivo se registra como `ARTIFACT_CREATED` (archivo nuevo) o `ARTIFACT_UPDATED`
(un cambio). Si pides un cambio en un artefacto que un revisor ya ha marcado como `READY`, el veredicto queda obsoleto:
el agente registra la edición, devuelve el stage a revisión y vuelve a consultar al revisor antes de presentar el gate.

Los sensores se ejecutan después de escribir los artefactos: comprobaciones de documento de encabezados, tablas y diagramas obligatorios. Un hallazgo de un sensor
detiene el stage en los scopes con `sensors: on` y solo se informa en los `advisory`. Corrige el artefacto; el agente no le dice
al sensor que pase.

### Pasada del revisor

Cuando un stage declara un revisor, el agente ejecuta una pasada de revisión independiente antes del gate. El revisor lee los artefactos
y su archivo de persona, no el razonamiento en borrador del agente. Donde la herramienta ofrece un subagente, la pasada se ejecuta allí; con
`--with-reviewers`, el archivo del agente revisor instalado es la versión de solo lectura de ese rol cuando la herramienta la admite. En caso contrario, el agente ejecuta la pasada como un paso independiente y registra el veredicto.
El veredicto es `READY` o `NOT-READY`, con los hallazgos en un archivo de revisión. Un veredicto `NOT-READY` vuelve al responsable (lead) para una
reparación, hasta el `reviewer_max_iterations` del stage (2 por defecto).

Los scopes con `review_cap: off` o `review_cap: none` (`lean` y `express`) no ejecutan ninguna pasada de revisión.

### El gate

Cuando los artefactos y la revisión están listos, el agente registra que el gate se ha presentado, pone la marca del stage en `[?]`
y escribe un mensaje de finalización. Tiene un encabezado, un breve resumen factual, las rutas de los artefactos relativas a la carpeta
del intent y las dos respuestas que puedes dar:

```text
Request changes
Approve and continue
```

Después el agente se detiene. No se ejecuta nada hasta que respondas en un mensaje nuevo. Un gate nunca se aprueba por silencio, por una respuesta que
no trate de este gate, ni por una instrucción que diga que no hace falta aprobación.

### Responder en un gate

Tu respuesta se clasifica según sus propias palabras:

| Tu respuesta | Qué hace el agente |
|---|---|
| `Approve and continue` | Registra `GATE_APPROVED`, después marca el stage como `[x]` y registra `STAGE_COMPLETED` |
| `Request changes: rename the handler to exportCsv` | Registra `GATE_REJECTED`, reabre el stage, lo revisa y vuelve a presentar el gate |
| `ok, but rename the handler` | Se trata como una petición de cambios, no como aprobación |
| `Go with the recommended` | Se aplica solo a las preguntas abiertas de este stage; el gate sigue abierto |
| `Why do we need the header row?` | Responde a la pregunta; el gate sigue abierto |
| `ok` (en un contexto poco claro) | Poco claro: el agente hace una pregunta breve y mantiene el gate abierto |

La aprobación se registra en un orden fijo: el agente escribe primero `GATE_APPROVED` y solo después cambia la marca a `[x]`. La
comprobación de estado rechaza un `[x]` que no tenga aprobación para el stage. La aprobación debe llegar después de un `HUMAN_TURN` que esté
entre la presentación y la aprobación, de modo que el registro muestre que lo dijiste tú, no el agente.

El límite de fase se comprueba cuando se completa el último stage de una fase: el agente escribe una comprobación de fase con un veredicto de
`pass` o `stop`. Un `stop` bloquea la siguiente fase hasta que decidas.

## 2. Cómo se registran las respuestas

Mientras hay un intent activo, cada mensaje que envías se registra como un `HUMAN_TURN` en `audit.md`, literalmente, antes de que el agente
actúe sobre él:

- Las herramientas con hooks (consulta la tabla del README) lo registran automáticamente mediante el hook de envío de prompt.
- En caso contrario, el agente escribe tu mensaje en `last-reply.md` y ejecuta
  `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`.
- El script rechaza registrar las mismas palabras dos veces seguidas, salvo que se le indique que la repetición es real (`--allow-repeat`).

Los secretos nunca entran en el registro. Cualquier valor que parezca una credencial en tu mensaje, como un token o una clave, se sustituye por
`[REDACTED]` antes de escribir el registro, y el agente no lo repite en el chat. Si pegas un secreto por accidente,
rótalo; enmascarar el registro de auditoría no vuelve a hacer seguro un valor filtrado.

Otras cosas que se mantienen fuera de los artefactos y del código: identificadores de cuenta y valores secretos. Nombra un servicio con palabras y lee el
valor del entorno o de tu almacén de secretos.

## 3. Reanudar una ejecución

Di `resume the AI-DLC intent` o nombra la carpeta del intent. Entonces el agente:

1. Lee los artefactos del stage en curso.
2. Lee `memory.md`, `audit.md` y `aidlc-state.md`, en ese orden.
3. Ejecuta `aidlc.py status` y `aidlc.py validate-state`.
4. Reanuda en el primer stage marcado como `[-]` (en curso), `[?]` (un gate abierto) o `[R]` (en revisión).

Un stage `[?]` tiene un gate abierto, así que el agente vuelve a mostrar ese gate y espera. Si `validate-state` informa de un hallazgo, el
estado y el registro de auditoría no coinciden; el agente lo corrige antes de hacer nada más. Un `[x]` sin un `GATE_APPROVED` se
reabre, no se da por bueno.

Una vez que `validate-state` está limpio, el agente registra `RECOVERY_COMPLETED stage=<slug>` para el stage en el que reanuda.

### Recuperación tras una compactación o en una sesión nueva

Una ejecución larga puede perder el contexto de la conversación. La skill está pensada para eso: el estado vive en archivos, no en el chat.
Tras una compactación o un reinicio, el agente no reconstruye la historia de memoria. Sigue el mismo orden que en una
reanudación y nunca inventa un historial de stages. Si los archivos y el chat no coinciden, mandan los archivos, y el agente dice lo que
ha encontrado. Si no estás seguro de en qué punto estáis, pide el companion de estado (`references/companion/status.md`): lee
el estado y el registro de auditoría e imprime los recuentos de stages, el siguiente stage y las extensiones, sin cambiar nada.

## 4. Elegir un scope

Elige el scope más ligero que se ajuste al riesgo. La tabla del README lista los doce. Algunas reglas prácticas:

- **`lean`** para un cambio pequeño que puedas describir en una frase y que nombre su archivo o comportamiento: una errata, un ajuste,
  una corrección de una línea. Tiene tres gates (requisitos, código, build y test) y ninguna pasada de diseño. Si el cambio crece, el agente
  propone un scope mayor y espera tu confirmación.
- **`bugfix`** para un bug concreto en un código base existente. Ejecuta ingeniería inversa y exige un test de regresión.
- **`express`** para la ejecución de extremo a extremo más ligera, sin pasada de diseño ni revisores.
- **`refactor`** cuando el comportamiento no debe cambiar. Omite el trabajo de esqueleto y mantiene la suite existente como comprobación.
- **`security-patch`** para un CVE o vulnerabilidad que debe corregirse y desplegarse rápidamente.
- **`poc`** para un spike desechable que responde si algo funciona.
- **`feature`** para una funcionalidad nueva con el ciclo de vida completo a una profundidad práctica. Una opción por defecto segura para trabajo de producto nuevo.
- **`mvp`** para el núcleo de un producto que se entrega rápido; se omite la operación.
- **`enterprise`** para trabajo regulado que necesita todos los stages y el rastro de auditoría completo. Es el único scope con
  collaborators activados por defecto.

Las claves de ceremonia del archivo de scope (depth, review cap, sensors, learnings, summary confirmation, plan approval, guard policy y
collaborators) se pueden cambiar conversando. Lo pides, el agente lo confirma en una línea y registra la decisión con
`DECISION_RECORDED question_kind=ceremony-<key>`. Prevalece la última decisión.

## 5. Extensiones opcionales

Las extensiones son paquetes de reglas opcionales. Cada una hace una pregunta en el archivo de preguntas de requirements-analysis, y la respuesta se
registra con `EXTENSION_DECIDED` y después en la tabla `## Extensions` de `aidlc-state.md`.

| Extensión | Qué añade |
|---|---|
| `security` | SECURITY-01 a SECURITY-15 pasan a ser bloqueantes en todos los stages a los que se aplican. Un juicio `Not Met` es un hallazgo bloqueante. Elígela para trabajo destinado a producción. |
| `resiliency` | Reglas de gestión de fallos, juzgadas por stage del mismo modo. |
| `property-based-testing` | Expectativas de tests basados en propiedades para el código que cubre el stage. |

Actívala cuando el trabajo lo necesite. Los prototipos pueden omitir las reglas de seguridad, y el agente dejará por escrito que has aceptado el
riesgo. Activar una extensión más tarde es un cambio de ceremonia y se registra del mismo modo.

## 6. Stages de operación (opcionales)

La fase de operación ejecuta pasos en vivo (aprovisionamiento, despliegue, migraciones, smoke tests y tests de carga, lecturas de monitorización en vivo) solo
cuando `aidlc-state.md` contiene `operation_opt_in: true` bajo `## Current Status`. El estado empieza con
`operation_opt_in: false`. Un stage de Operation te hace una pregunta de opt-in; responder A pone la línea en `true`, y el
agente registra `DECISION_RECORDED question_kind=operation-opt-in decision=yes`. Puedes retirarlo en cualquier momento (la
decisión es `revoke`), y prevalece la última decisión. Mientras la línea diga `false`, el agente sigue escribiendo los planes y
los documentos, y marca cada paso en vivo como `not run: operation opt-in not set`.

## 7. Capas de memoria y learnings

Las prácticas del equipo se leen de una memoria por capas bajo `aidlc/spaces/<space>/memory/`. Cada stage lee las capas en orden, y
para cada tema gana la capa más específica que no esté vacía:

1. `org.md`: valores por defecto del framework (por ejemplo, integración en la rama principal mediante pull request). Las reglas Mandated y Forbidden
   de aquí siempre se aplican.
2. `team.md`: las prácticas ratificadas del equipo, escritas en el gate de descubrimiento de prácticas.
3. `project.md`: la especialización y las correcciones propias de este proyecto.
4. `phases/<phase>.md`: guardrails de una fase, leídos de la skill al inicio de la fase.

Una sección vacía (solo comentarios HTML) significa que todavía no se ha ratificado nada, y se usa la capa superior. Edita `team.md` o
`project.md` cuando una práctica esté asentada; no esperes que el agente la decida.

### Learnings

Cuando un scope tiene `learnings: on` (`classic`, `feature`, `enterprise`, `mvp`, `poc`, `refactor`, `infra`, `security-patch` y
`workshop`; `lean`, `bugfix` y `express` lo tienen desactivado), el stage mantiene un diario en `<intent>/memory.md` con cuatro encabezados: Interpretation, Deviation,
Tradeoff y Open question. Cada viñeta es una marca de tiempo UTC, el ID de la unidad en un stage por unidad, un resumen de una línea y el
contexto. Antes del gate de un stage, el paso de learnings puede trasladar una corrección que hayas hecho, si lo indicas, a los archivos de
memoria del space. Este paso nunca edita los archivos de stage.

## 8. Collaborators en mob y ensemble

Un stage tiene un rol principal (lead) que es responsable de sus artefactos, y roles de apoyo opcionales que contribuyen. El `mode` del stage establece cómo
trabajan juntos:

- `inline`: el agente recorre por sí mismo la perspectiva de cada rol. No se escriben archivos de contribución.
- `subagent`: el lead redacta, cada rol de apoyo escribe su propio archivo de contribución solo a partir del borrador, y el lead
  los integra.
- `mob`: el lead redacta, los roles de apoyo revisan en paralelo sin ver las notas de los demás, y el lead clasifica las
  objeciones. Dos rondas como máximo.
- `pipeline`: una cadena ordenada, en la que cada eslabón lee el traspaso anterior. El registro de progreso muestra dónde se detuvo una cadena.

Los roles de apoyo participan solo cuando la clave `collaborators` del scope está en `on`. El veredicto de cada rol se cita en el gate, y cualquier
disenso se lista allí, de modo que puedes ver quién discrepó y por qué. Pide un archivo de contribuciones por persona, y el agente
lo registra como un cambio de `collaborators`.

## 9. Notas por herramienta

| Herramienta | Qué esperar |
|---|---|
| Claude Code | La skill, la importación de `AGENTS.md` a través de `CLAUDE.md` y, con `--with-hooks`, registro de respuestas, los cinco guards sobre Edit, Write, MultiEdit, NotebookEdit, Read, Grep, Glob y Bash, registro de artefactos después de Edit, Write, MultiEdit, NotebookEdit y Bash, y un recordatorio de parada que ve el agente. |
| Codex | Skill y bloque de instrucciones; con `--with-hooks`, registro de respuestas, los cinco guards sobre comandos de shell y parches de archivos, registro de artefactos después de ellos y un recordatorio de parada. Codex te pide una vez que confíes en los hooks. |
| Cursor | Skill y bloque de instrucciones; con `--with-hooks`, registro de respuestas (`beforeSubmitPrompt`), los cinco guards (`preToolUse`, `beforeShellExecution`, `beforeReadFile`), registro de artefactos (`afterFileEdit`, `afterShellExecution`) y un recordatorio de parada. |
| Copilot | Skill y bloque de instrucciones; con `--with-hooks`, registro de respuestas (campo `prompt`), los cinco guards (`preToolUse`), registro de artefactos (`postToolUse`) y un recordatorio de parada, como entradas `bash`. |
| OpenCode, Kilo Code | Solo skill y bloque de instrucciones. Sin hooks, así que las reglas son a nivel de prompt, además de los rechazos del script. El agente revisor (con `--with-reviewers`) deniega edición y shell. |
| Kiro | Skill en `.kiro/skills/ai-dlc/` y el bloque de instrucciones; con `--with-hooks`, registro de respuestas (`UserPromptSubmit`), los cinco guards (`PreToolUse`, rechazo mediante código de salida 2), registro de artefactos (`PostToolUse`) y un recordatorio de parada. |

Los cinco guards son `write-guard`, `audit-guard`, `artifact-freeze`, `review-scope` e `install-guard`
(`plugins/ai-dlc/skills/ai-dlc/references/hooks.md`). `artifact-record` no rechaza nada: después de que se ejecute una herramienta y al final
del turno, registra `ARTIFACT_CREATED` o `ARTIFACT_UPDATED`, marcado `by=hook`, para cada archivo de artefacto cambiado sin registro. Una llamada rechazada vuelve al agente con un mensaje que empieza por `AI-DLC:` y
dice qué hacer en su lugar. Para desactivar uno en un intent, pídeselo al agente o escribe `- <hook>: off` bajo `## Hooks` en
`aidlc-state.md`.

En una herramienta sin hooks, los gates siguen deteniendo la ejecución porque al agente se le indica que se detenga, pero nada lo hace cumplir. Trata el
gate como un punto de control que lees, y revisa el diff antes de aprobar.

## 10. Resolución de problemas

Empieza con tres comandos, ejecutados desde la raíz del proyecto:

```bash
python3 <skill>/scripts/aidlc.py status          # scope, depth, current stage, counts by mark
python3 <skill>/scripts/aidlc.py validate-state  # exit 1 when the state and the audit log disagree
python3 <skill>/scripts/aidlc.py next            # the next stage, or "none" when the scope is complete
```

`status` termina con 1 y `no active space` o `no active intent` cuando no hay nada activo; empieza con `init`. `current stage: none`
con código de salida 0 significa que el scope del intent está completo.

`aidlc.py doctor` imprime líneas OK, WARN y ERROR sobre los archivos de la skill, el recuento de stages y el intent activo. Termina con 1 solo
ante un ERROR. Un WARN como `lint: not available` significa que el proyecto no tiene ningún script que el agente pueda usar; el agente lo registra
como `not available` y te pregunta qué ejecutar. Nunca se inventa un comando de build o de test.

Problemas habituales:

- **`validate-state` informa de un `[x]` sin aprobación.** El agente reabre el stage. No edites `audit.md` a mano;
  el agente registra los eventos correctos.
- **El agente hace la misma pregunta dos veces.** Revisa el archivo de preguntas: una etiqueta `[Answer]:` en blanco significa que la respuesta no se
  escribió de vuelta. Rellénala o dile al agente qué letra elegiste.
- **Un hook no registró una respuesta.** Comprueba el aviso de confianza del hook (Codex) y la ubicación del archivo de hooks. Mientras tanto, ejecuta `aidlc.py human-turn`
  para el mensaje.
- **Se deniega una escritura fuera de `aidlc/` (Claude Code).** El plan aún no está aprobado. Aprueba la pregunta del plan o responde a la
  pregunta que nombra el guard.
- **Una skill instalada parece desactualizada.** Vuelve a ejecutar el instalador con `--force` para sobrescribir los archivos copiados que difieran. El
  instalador es idempotente para archivos idénticos.
- **`install.py` imprime una línea `WARNING ... reads N copies of the skill`.** La herramienta lee más de una copia de la carpeta de la
  skill. Las copias se escriben igualmente. Conserva una de las carpetas indicadas y borra la otra, o acepta el duplicado.

## 11. Preguntas frecuentes

**¿Puedo saltarme un gate?** No. El agente no se salta los gates, ni siquiera cuando le pides ir más rápido. Puedes agilizar una decisión
aprobando un gate en cuanto se presenta, o eligiendo un scope más ligero antes de que empiece la ejecución.

**¿Puedo aprobarlo todo por adelantado?** No. La aprobación se registra por gate, después de que la persona haya visto ese gate. Un mensaje
como "aprueba lo que salga" no es la aprobación de ningún gate; el agente seguirá esperando en cada uno.

**¿Puedo cambiar el scope a mitad de una ejecución?** Sí, pero el cambio lo propone el agente con sus razones, y tú
lo confirmas. Entonces el agente registra `SCOPE_CHANGED` y actualiza la línea Scope.

**¿Y si el agente se equivoca en un dato de un artefacto?** Responde `Request changes` con la corrección. El agente revisa
el artefacto, registra `ARTIFACT_UPDATED` y vuelve a presentar el gate. Si el error está en un artefacto revisado, el revisor
se ejecuta de nuevo.

**¿Escribe la skill código de aplicación?** Solo después de que exista el intent y se apruebe el gate del plan del stage de planificación del scope.
El código de aplicación va al espacio de trabajo que nombra el plan, nunca bajo `aidlc/`.

**¿Dónde están las reglas?** `plugins/ai-dlc/skills/ai-dlc/SKILL.md` es el punto de entrada y contiene las reglas que siempre se aplican. El detalle está
bajo `plugins/ai-dlc/skills/ai-dlc/references/`, y la tabla `Load when` de `SKILL.md` dice qué archivo leer en cada situación.

**¿Llama la skill a algún servicio de red?** Los scripts auxiliares no hacen llamadas de red, y la propia skill no añade ningún servicio.
Todo lo que la herramienta del agente pueda alcanzar lo gobierna esa herramienta, no la skill.

**¿Puedo usarla en un proyecto que ya tiene código?** Sí. Los scopes con `existing_code: true` (`bugfix`, `refactor`,
`security-patch`) ejecutan primero la ingeniería inversa. `lean` también tiene `existing_code: true`, pero omite la ingeniería inversa, de modo que
la persona nombra el archivo o el comportamiento que hay que cambiar. La detección del espacio de trabajo le dice al agente si el proyecto es greenfield o
brownfield.

**¿Es el resultado de la evaluación una garantía?** No. Los últimos escenarios de comportamiento superan 26 de 27 (1 sin completar), cada uno con una única ejecución (no se aplicó la regla de 3 ejecuciones del plan,
por coste), y los últimos resultados están en `plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`. La skill es un proceso con comprobaciones, no una prueba de que cada ejecución sea correcta.
