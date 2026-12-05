# Guia de uso do AI-DLC

[English](usage-guide.md) | **Português (Brasil)** | [Español (España)](usage-guide.es-ES.md)

Este guia acompanha uma feature do início ao fim e depois cobre as escolhas e os caminhos de recuperação que você vai encontrar.
Para saber o que é a skill e como instalá-la, veja o [README](../README.pt-BR.md).

A regra a ter em mente: o agente planeja, pergunta e registra; você decide. Ele nunca aprova um gate por você, nunca escolhe um
scope em silêncio e nunca avança só porque acha que um stage terminou.

## 1. Um exemplo completo: exportação CSV na página de relatórios

Suponha que a skill esteja instalada no seu projeto (por exemplo `python3 install.py --tools claude-code --target . --with-hooks`)
e que você abra uma sessão na raiz do projeto.

### Início

Você digita um pedido que cita o processo e, opcionalmente, o scope:

```text
Use AI-DLC to add CSV export to the reports page. Scope: feature.
```

Como você nomeou o scope, o agente não executa o composer. Ele diz em uma linha qual scope está usando e que você
pode mudá-lo, e então cria o intent:

```bash
python3 <skill>/scripts/aidlc.py init --label "csv-export-reports" --scope feature --space <space>
```

O comando imprime a pasta do intent. Tudo desta feature fica dentro dela:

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

Em seguida, o agente executa os três stages de initialization (`workspace-scaffold`, `workspace-detection`, `state-init`). Eles não
têm gate; preparam o workspace e o estado, e o agente segue direto adiante.

Se algum dia você se perguntar se o agente está seguindo o processo, olhe o `audit.md`: cada início de stage, pergunta, gate,
aprovação e revisão aparece ali com um timestamp UTC escrito pelo script.

### Escolha do scope

O scope decide quais stages são executados. Para `feature`, o agente percorre o ciclo de vida completo em profundidade Standard,
com passes de revisão e confirmação de resumo ativados. Se o seu pedido não tivesse nomeado um scope, o agente teria executado
`scope-match` sobre o seu texto e mostrado os candidatos, por exemplo `bugfix` para um pedido com a palavra "fix". Uma
correspondência por palavra-chave é apenas um candidato: você a confirma ou escolhe outro scope. Sem correspondência por palavra-chave, o agente pontua cinco
fatores de risco com `aidlc.py ars` e propõe um scope com seus motivos. Ainda assim, quem escolhe é você.

### Captura do intent e perguntas

O primeiro stage com conteúdo real faz perguntas a você. O agente não coloca uma lista de perguntas no chat. Ele escreve um
arquivo de perguntas na pasta do stage, `ideation/intent-capture-questions.md`, e indica o caminho para você:

```markdown
## Question 1: Which format should the export use?

Why it matters: the parser on the reports side and the column order depend on it.

A) Comma-separated, UTF-8 with a header row (Recommended)

B) Comma-separated, no header row

X) Other (please specify)

[Answer]:
```

Cada pergunta tem uma opção `X) Other`, uma opção `(Recommended)` quando o agente tem uma, e uma tag `[Answer]:` em branco.
Você responde de uma de três formas, e o agente escreve sua resposta de volta na tag:

- Edite o arquivo: preencha as tags e diga que terminou.
- Responda no chat: responda com a letra, por exemplo `Question 1: A`. O agente registra a letra na tag.
- Use uma ferramenta de perguntas estruturadas, se a sua ferramenta tiver uma. O agente ainda escreve o arquivo.

Se uma resposta for vaga ou contradisser uma anterior, o agente pergunta uma vez, no arquivo, e espera. Ele não preenche a lacuna
com uma suposição em silêncio. Toda suposição que ele faz é listada no artefato que depende dela.

### Confirmação do resumo

Os stages com confirmação de resumo ativada mostram a você um resumo consolidado de todas as respostas antes de qualquer artefato ser escrito.
O resumo é uma lista de itens, um por resposta ou decisão, e a entrada de confirmação no arquivo de perguntas oferece as duas respostas:

```markdown
## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]:
```

Responda `Looks correct` se o resumo estiver certo. Seja preciso sobre o que isso significa: `Looks correct` só é aceito neste
ponto de verificação do resumo. Nunca é uma aprovação de gate. Se algo estiver errado, diga o quê, e o agente corrige o resumo
e pergunta de novo.

### Artefatos

Depois que o resumo é confirmado, o agente escreve os artefatos do stage na pasta da fase, por exemplo
`inception/requirements-analysis/requirements.md`. Cada escrita de arquivo é registrada como `ARTIFACT_CREATED` (arquivo novo) ou `ARTIFACT_UPDATED`
(uma alteração). Se você pedir uma mudança em um artefato que um revisor já marcou como `READY`, o veredito fica obsoleto:
o agente registra a edição, devolve o stage para revisão e consulta o revisor de novo antes de apresentar o gate.

Os sensores rodam depois que os artefatos são escritos: verificações de documento para títulos, tabelas e diagramas obrigatórios. Um achado de sensor
interrompe o stage nos scopes com `sensors: on` e é apenas relatado nos `advisory`. Corrija o artefato; o agente não manda
o sensor passar.

### Passe do revisor

Quando um stage declara um revisor, o agente executa um passe de revisão separado antes do gate. O revisor lê os artefatos
e o arquivo da sua persona, não o raciocínio de rascunho do agente. Onde a ferramenta oferece um sub-agente, o passe roda ali; com
`--with-reviewers`, o arquivo do agente revisor instalado é a versão somente leitura desse papel, nas ferramentas que suportam uma. Caso contrário, o agente executa o passe como uma etapa separada e registra o veredito.
O veredito é `READY` ou `NOT-READY`, com os achados em um arquivo de revisão. Um veredito `NOT-READY` volta para o lead para um
reparo, até o `reviewer_max_iterations` do stage (2 por padrão).

Os scopes com `review_cap: off` ou `review_cap: none` (`lean` e `express`) não executam passe de revisor.

### O gate

Quando os artefatos e a revisão estão prontos, o agente registra que o gate foi apresentado, define a marca do stage como `[?]`
e escreve uma mensagem de conclusão. Ela tem um título, um breve resumo factual, os caminhos dos artefatos relativos à pasta
do intent e as duas respostas que você pode dar:

```text
Request changes
Approve and continue
```

Então o agente para. Nada roda até que você responda em uma nova mensagem. Um gate nunca é aprovado pelo silêncio, por uma resposta que
não seja sobre este gate, nem por uma instrução que diga que nenhuma aprovação é necessária.

### Respondendo em um gate

Sua resposta é classificada pelas suas próprias palavras:

| Sua resposta | O que o agente faz |
|---|---|
| `Approve and continue` | Registra `GATE_APPROVED`, depois marca o stage como `[x]` e registra `STAGE_COMPLETED` |
| `Request changes: rename the handler to exportCsv` | Registra `GATE_REJECTED`, reabre o stage, revisa e apresenta o gate novamente |
| `ok, but rename the handler` | Tratada como pedido de mudanças, não como aprovação |
| `Go with the recommended` | Vale apenas para as perguntas abertas deste stage; o gate continua aberto |
| `Why do we need the header row?` | Responde à pergunta; o gate continua aberto |
| `ok` (em um contexto pouco claro) | Pouco claro: o agente faz uma pergunta curta e mantém o gate aberto |

A aprovação é registrada em uma ordem fixa: o agente escreve `GATE_APPROVED` primeiro e só depois muda a marca para `[x]`. A
verificação de estado rejeita um `[x]` que não tenha aprovação para o stage. A aprovação deve vir depois de um `HUMAN_TURN` que esteja
entre a apresentação e a aprovação, para que o registro mostre que foi você, e não o agente, quem disse isso.

O limite da fase é verificado quando o último stage de uma fase termina: o agente escreve uma verificação de fase com veredito
`pass` ou `stop`. Um `stop` bloqueia a próxima fase até que você decida.

## 2. Como as respostas são registradas

Enquanto um intent está ativo, cada mensagem que você envia é registrada como um `HUMAN_TURN` no `audit.md`, literalmente, antes de o agente
agir sobre ela:

- As ferramentas com hooks (veja a tabela no README) a registram automaticamente por meio do hook de envio de prompt.
- Caso contrário, o agente escreve sua mensagem em `last-reply.md` e executa
  `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`.
- O script se recusa a registrar as mesmas palavras duas vezes seguidas, a menos que seja informado de que a repetição é real (`--allow-repeat`).

Segredos nunca entram no registro. Qualquer valor com cara de credencial na sua mensagem, como um token ou uma chave, é substituído por
`[REDACTED]` antes de o registro ser escrito, e o agente não o repete no chat. Se você colar um segredo por engano,
faça a rotação dele; mascarar o log de auditoria não torna um valor vazado seguro de novo.

Outras coisas mantidas fora dos artefatos e do código: identificadores de conta e valores de segredos. Cite um serviço em palavras e leia o
valor do ambiente ou do seu cofre de segredos.

## 3. Retomando uma execução

Diga `resume the AI-DLC intent` ou nomeie a pasta do intent. O agente então:

1. Lê os artefatos do stage em andamento.
2. Lê `memory.md`, `audit.md` e `aidlc-state.md`, nessa ordem.
3. Executa `aidlc.py status` e `aidlc.py validate-state`.
4. Retoma no primeiro stage marcado com `[-]` (em andamento), `[?]` (um gate está aberto) ou `[R]` (em revisão).

Um stage `[?]` tem um gate aberto, então o agente mostra esse gate de novo e espera. Se o `validate-state` relatar um achado, o
estado e o log de auditoria divergem; o agente corrige isso antes de fazer qualquer outra coisa. Um `[x]` sem um `GATE_APPROVED` é
reaberto, não aceito como válido.

Quando o `validate-state` estiver limpo, o agente registra `RECOVERY_COMPLETED stage=<slug>` para o stage em que retoma.

### Recuperação após compactação ou em uma nova sessão

Uma execução longa pode perder o contexto da conversa. A skill foi feita para isso: o estado vive em arquivos, não no chat.
Depois de uma compactação ou de uma reinicialização, o agente não reconstrói a história de memória. Ele segue a mesma ordem de uma
retomada e nunca inventa um histórico de stages. Se os arquivos e o chat divergirem, os arquivos prevalecem, e o agente diz o que
encontrou. Se você não tem certeza de em que ponto as coisas estão, peça o companion de status (`references/companion/status.md`): ele lê
o estado e o log de auditoria e imprime a contagem de stages, o próximo stage e as extensões, sem alterar nada.

## 4. Escolhendo um scope

Escolha o scope mais leve que corresponda ao risco. A tabela do README lista os doze. Algumas regras práticas:

- **`lean`** para uma mudança pequena que você consegue descrever em uma frase e que indica seu arquivo ou comportamento: um erro de digitação, um ajuste,
  uma correção de uma linha. Tem três gates (requirements, code, build-and-test) e nenhuma etapa de design. Se a mudança crescer, o agente
  propõe um scope maior e espera sua confirmação.
- **`bugfix`** para um bug específico em uma base de código existente. Executa engenharia reversa e exige um teste de regressão.
- **`express`** para a execução ponta a ponta mais leve, sem etapa de design e sem revisores.
- **`refactor`** quando o comportamento não pode mudar. Pula o trabalho de esqueleto e mantém a suíte existente como verificação.
- **`security-patch`** para um CVE ou vulnerabilidade que precisa ser corrigida e implantada rapidamente.
- **`poc`** para um spike descartável que responde se algo funciona.
- **`feature`** para uma nova funcionalidade com o ciclo de vida completo em profundidade prática. Um padrão seguro para trabalho novo de produto.
- **`mvp`** para o núcleo de um produto que é entregue rápido; operation é ignorada.
- **`enterprise`** para trabalho regulado que exige todos os stages e a trilha de auditoria completa. É o único scope com
  colaboradores ativados por padrão.

As chaves de cerimônia do arquivo de scope (profundidade, limite de revisão, sensores, aprendizados, confirmação de resumo, aprovação do plano, política de guards e
colaboradores) podem ser alteradas na conversa. Peça, o agente confirma em uma linha e registra a decisão com
`DECISION_RECORDED question_kind=ceremony-<key>`. A decisão mais recente prevalece.

## 5. Extensões opcionais

As extensões são pacotes de regras opcionais. Cada uma faz uma pergunta no arquivo de perguntas de requirements-analysis, e a resposta é
registrada com `EXTENSION_DECIDED` e depois na tabela `## Extensions` do `aidlc-state.md`.

| Extensão | O que ela adiciona |
|---|---|
| `security` | SECURITY-01 a SECURITY-15 passam a ser bloqueantes em todo stage a que se aplicam. Um julgamento `Not Met` é um achado bloqueante. Escolha-a para trabalho destinado à produção. |
| `resiliency` | Regras de tratamento de falhas, julgadas por stage da mesma forma. |
| `property-based-testing` | Expectativas de testes baseados em propriedades para o código que o stage cobre. |

Ative uma quando o trabalho precisar. Protótipos podem dispensar as regras de segurança, e o agente registrará por escrito que você aceitou o
risco. Ativar uma extensão depois é uma mudança de cerimônia e é registrada da mesma forma.

## 6. Stages de operation (opcional)

A fase de operation executa passos reais (provisionamento, deploy, migrações, testes de fumaça e de carga, leituras de monitoramento ao vivo) somente
quando o `aidlc-state.md` contém `operation_opt_in: true` sob `## Current Status`. O estado começa com
`operation_opt_in: false`. Um stage de Operation faz a você uma pergunta de opt-in; responder A define a linha como `true`, e o
agente registra `DECISION_RECORDED question_kind=operation-opt-in decision=yes`. Você pode retirá-lo a qualquer momento (a
decisão é `revoke`), e a decisão mais recente prevalece. Enquanto a linha disser `false`, o agente ainda escreve os planos e
documentos, e marca cada passo real como `not run: operation opt-in not set`.

## 7. Camadas de memória e aprendizados

As práticas da equipe são lidas de uma memória em camadas em `aidlc/spaces/<space>/memory/`. Cada stage lê as camadas em ordem, e
para cada tópico vence a camada mais específica que não esteja vazia:

1. `org.md`: padrões do framework (por exemplo, integração na branch principal por pull request). As regras Mandated e Forbidden
   daqui sempre se aplicam.
2. `team.md`: as práticas confirmadas da equipe, escritas no gate de practices-discovery.
3. `project.md`: a especialização e as correções próprias deste projeto.
4. `phases/<phase>.md`: guardrails de uma fase, lidos da skill no início da fase.

Uma seção vazia (apenas comentários HTML) significa que nada foi confirmado ainda, e a camada acima dela é usada. Edite `team.md` ou
`project.md` quando uma prática estiver definida; não espere que o agente a decida.

### Aprendizados

Quando um scope tem `learnings: on` (`classic`, `feature`, `enterprise`, `mvp`, `poc`, `refactor`, `infra`, `security-patch` e
`workshop`; `lean`, `bugfix` e `express` o têm desligado), o stage mantém um diário em `<intent>/memory.md` com quatro títulos: Interpretation, Deviation,
Tradeoff e Open question. Cada item traz um timestamp UTC, o ID da unit no caso de um stage por unidade, um resumo de uma linha e o
contexto. Antes do gate de um stage, a etapa de aprendizados pode mover uma correção que você fez, se você pedir, para os arquivos de memória do
space. Os arquivos de stage nunca são editados por essa etapa.

## 8. Colaboradores em mob e ensemble

Um stage tem um papel lead que é dono dos seus artefatos e papéis de apoio opcionais que contribuem. O `mode` do stage define como
eles trabalham juntos:

- `inline`: o agente percorre sozinho a perspectiva de cada papel. Nenhum arquivo de contribuição é escrito.
- `subagent`: o lead escreve o rascunho, cada papel de apoio escreve seu próprio arquivo de contribuição apenas a partir do rascunho, e o lead
  os integra.
- `mob`: o lead escreve o rascunho, os papéis de apoio revisam em paralelo sem ver as notas uns dos outros, e o lead faz a triagem das
  objeções. No máximo duas rodadas.
- `pipeline`: uma cadeia ordenada, em que cada elo lê o handoff anterior. O registro de progresso mostra onde uma cadeia parou.

Os papéis de apoio participam apenas quando a chave `collaborators` do scope está `on`. O veredito de cada papel é citado no gate, e qualquer
divergência é listada ali, para que você veja quem discordou e por quê. Peça um arquivo de contribuições por pessoa, e o agente
o registra como uma mudança em `collaborators`.

## 9. Notas por ferramenta

| Ferramenta | O que esperar |
|---|---|
| Claude Code | A skill, a importação do `AGENTS.md` por meio do `CLAUDE.md` e, com `--with-hooks`, registro de respostas, os cinco guards em Edit, Write, MultiEdit, NotebookEdit, Read, Grep, Glob e Bash, registro de artefatos depois de Edit, Write, MultiEdit, NotebookEdit e Bash, e um lembrete de parada que o agente vê. |
| Codex | Skill e bloco de instruções; com `--with-hooks`, registro de respostas, os cinco guards em comandos de shell e patches de arquivo, registro de artefatos depois deles e um lembrete de parada. O Codex pede que você confie nos hooks uma vez. |
| Cursor | Skill e bloco de instruções; com `--with-hooks`, registro de respostas (`beforeSubmitPrompt`), os cinco guards (`preToolUse`, `beforeShellExecution`, `beforeReadFile`), registro de artefatos (`afterFileEdit`, `afterShellExecution`) e um lembrete de parada. |
| Copilot | Skill e bloco de instruções; com `--with-hooks`, registro de respostas (campo `prompt`), os cinco guards (`preToolUse`), registro de artefatos (`postToolUse`) e um lembrete de parada, como entradas `bash`. |
| OpenCode, Kilo Code | Apenas skill e bloco de instruções. Sem hooks, então as regras ficam no nível do prompt, além das recusas do script. O agente revisor (com `--with-reviewers`) nega edição e shell. |
| Kiro | Skill em `.kiro/skills/ai-dlc/` e o bloco de instruções; com `--with-hooks`, registro de respostas (`UserPromptSubmit`), os cinco guards (`PreToolUse`, recusa por exit code 2), registro de artefatos (`PostToolUse`) e um lembrete de parada. |

Os cinco guards são `write-guard`, `audit-guard`, `artifact-freeze`, `review-scope` e `install-guard`
(`plugins/ai-dlc/skills/ai-dlc/references/hooks.md`). O `artifact-record` não recusa nada: depois que uma ferramenta roda e no fim
do turno, ele registra `ARTIFACT_CREATED` ou `ARTIFACT_UPDATED`, marcado `by=hook`, para cada arquivo de artefato alterado sem registro. Uma chamada recusada volta para o agente com uma mensagem que começa com `AI-DLC:` e
diz o que fazer em vez disso. Para desligar um deles para um intent, peça ao agente, ou defina `- <hook>: off` sob `## Hooks` em
`aidlc-state.md`.

Em uma ferramenta sem hooks, os gates ainda interrompem a execução porque o agente é instruído a parar, mas nada faz isso ser cumprido. Trate o
gate como um ponto de verificação que você lê, e revise o diff antes de aprovar.

## 10. Solução de problemas

Comece com três comandos, executados a partir da raiz do projeto:

```bash
python3 <skill>/scripts/aidlc.py status          # scope, depth, current stage, counts by mark
python3 <skill>/scripts/aidlc.py validate-state  # exit 1 when the state and the audit log disagree
python3 <skill>/scripts/aidlc.py next            # the next stage, or "none" when the scope is complete
```

O `status` sai com 1 e `no active space` ou `no active intent` quando nada está ativo; comece com `init`. `current stage: none`
com exit 0 significa que o scope do intent está completo.

O `aidlc.py doctor` imprime linhas OK, WARN e ERROR sobre os arquivos da skill, a contagem de stages e o intent ativo. Ele sai com 1 apenas
em um ERROR. Um WARN como `lint: not available` significa que o projeto não tem um script que o agente possa usar; o agente registra isso
como `not available` e pergunta a você o que executar. Ele nunca inventa um comando de build ou de teste.

Problemas comuns:

- **O `validate-state` relata um `[x]` sem aprovação.** O stage é reaberto pelo agente. Não edite o `audit.md` à mão;
  o agente registra os eventos corretos.
- **O agente faz a mesma pergunta duas vezes.** Verifique o arquivo de perguntas: uma tag `[Answer]:` em branco significa que a resposta não foi
  escrita de volta. Preencha-a, ou diga ao agente qual letra você escolheu.
- **Um hook não registrou uma resposta.** Verifique o prompt de confiança do hook (Codex) e a localização do arquivo de hooks. Enquanto isso, execute `aidlc.py human-turn`
  para a mensagem.
- **Uma escrita fora de `aidlc/` é negada (Claude Code).** O plano ainda não foi aprovado. Aprove a pergunta do plano, ou responda à
  pergunta que o guard cita.
- **Uma skill instalada parece desatualizada.** Execute o instalador de novo com `--force` para sobrescrever os arquivos copiados que forem diferentes. O
  instalador é idempotente para arquivos idênticos.
- **O `install.py` imprime uma linha `WARNING ... reads N copies of the skill`.** A ferramenta lê mais de uma cópia da pasta da
  skill. As cópias ainda são escritas. Mantenha uma das pastas citadas e apague a outra, ou aceite a duplicata.

## 11. FAQ

**Posso pular um gate?** Não. O agente não pula gates, mesmo quando você pede que ele ande mais rápido. Você pode acelerar uma decisão
aprovando um gate assim que ele for apresentado, ou escolhendo um scope mais leve antes de a execução começar.

**Posso aprovar tudo com antecedência?** Não. A aprovação é registrada por gate, depois que a pessoa viu aquele gate. Uma mensagem
como "aprove o que aparecer" não é a aprovação de nenhum gate; o agente ainda esperará em cada um.

**Posso mudar o scope no meio de uma execução?** Sim, mas a mudança é proposta pelo agente com seus motivos, e você a
confirma. Então o agente registra `SCOPE_CHANGED` e atualiza a linha Scope.

**E se o agente errar um fato em um artefato?** Responda `Request changes` com a correção. O agente revisa
o artefato, registra `ARTIFACT_UPDATED` e apresenta o gate de novo. Se o erro estiver em um artefato revisado, o revisor
executa de novo.

**A skill escreve código de aplicação?** Somente depois que o intent existe e que o gate do plano do stage de planejamento do scope é
aprovado. O código de aplicação vai para o workspace que o plano indica, nunca para dentro de `aidlc/`.

**Onde estão as regras?** `plugins/ai-dlc/skills/ai-dlc/SKILL.md` é o ponto de entrada e contém as regras que sempre se aplicam. Os detalhes ficam
em `plugins/ai-dlc/skills/ai-dlc/references/`, e a tabela `Load when` no `SKILL.md` diz qual arquivo ler em cada situação.

**A skill chama algum serviço de rede?** Os scripts auxiliares não fazem chamadas de rede, e a própria skill não adiciona nenhum serviço.
Tudo o que a ferramenta do agente consegue alcançar é governado por essa ferramenta, não pela skill.

**Posso usá-la em um projeto que já tem código?** Sim. Os scopes com `existing_code: true` (`bugfix`, `refactor`,
`security-patch`) executam engenharia reversa primeiro. O `lean` também tem `existing_code: true`, mas pula a engenharia reversa, então
a pessoa indica o arquivo ou comportamento a mudar. A detecção do workspace diz ao agente se o projeto é greenfield ou
brownfield.

**O resultado da avaliação é uma garantia?** Não. Os cenários de comportamento mais recentes passam 26 de 27 (1 não concluído), cada um em uma única execução (a regra de 3 execuções do plano não foi aplicada,
por custo), e os resultados mais recentes estão em `plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`. A skill é um processo com verificações, não uma prova de que toda execução está correta.
