# Design: skill `ai-dlc` agnóstica (AI-Driven Development Life Cycle)

Data: 2026-12-05 · Autor do design: Claude (Opus 5.5) com Fabricio · Status: rascunho para aprovação

## 1. Intenção e porquê

Fabricio quer uma única skill de AI-DLC para usar no dia a dia em qualquer projeto seu, em qualquer linguagem, nas sete ferramentas que usa: Claude Code, Kiro, Codex, Cursor, GitHub Copilot, OpenCode e Kilo Code. A skill conduz o ciclo "a IA planeja e pergunta, o humano decide": desde a captura da intenção até a operação, com aprovação humana explícita em cada etapa, rastro auditável e retomada entre sessões.

Ela precisa cobrir tudo o que as implementações de referência cobrem hoje (o método v2 com 5 fases e 33 stages, as regras v1 já testadas, o empacotamento como skill e as variações de rigor e domínio dos exemplos públicos), sem citar nenhum fornecedor de nuvem e sem depender de um motor executável próprio.

Sucesso: Fabricio digita "Usando AI-DLC, …" (ou `/ai-dlc`) em qualquer uma das sete ferramentas, a skill escolhe o tamanho certo de processo para a tarefa (de bugfix a sistema novo), propõe o plano, para em cada gate, e no fim existe um registro completo em arquivos que qualquer sessão futura retoma.

## 2. Objetivos, não-objetivos e anti-objetivos

**Objetivos**
- G1. Cobrir as 5 fases e os 33 stages, os 16 protocolos e o condutor, os 14 papéis (11 trabalhadores, 2 revisores, 1 compositor), os 11 scopes, os 6 sensores, a memória em camadas, o knowledge por papel, as extensões opt-in e os rituais de perguntas, gates, revisão, learnings, recuperação e loop-back.
- G2. Funcionar nas sete ferramentas com o mesmo núcleo, aproveitando hooks, subagentes e ferramenta de pergunta onde existirem.
- G3. Escolher o tamanho do processo pela tarefa (scope), com proposta e confirmação humana. Inclui um 12º scope `lean` para tarefas pequenas: 3 aprovações (plano, código, encerramento), stages intermediários agrupados sob o gate do plano, auditoria e state mantidos.
- G4. Ser verificável: testes estruturais, testes do script, evals de ativação e evals de comportamento RED→GREEN.

**Não-objetivos**
- Reproduzir o motor TypeScript, o CLI, build paralelo em worktrees, claims de unidade entre times, ledger de custo, attestation, instaladores de plugins de terceiros.
- Dashboards ou integração com ferramentas externas de visualização.

**Anti-objetivos (falha mesmo que "funcione")**
- Qualquer menção a fornecedor de nuvem específico dentro da skill, dos exemplos ou do repositório.
- A IA avançar um gate sem um turno humano explícito, ou inferir autonomia de um "vai com o recomendado".
- Obrigar um bugfix de uma linha a passar por dezenas de etapas.
- A IA fazer deploy ou mudar ambiente real sem opt-in explícito.
- A skill depender de hooks para estar correta (hooks só reforçam).

## 3. Restrições

- Formato Agent Skills: `SKILL.md` com frontmatter só `name` e `description` (≤1024 caracteres), sem sintaxe exclusiva de uma ferramenta no núcleo; `SKILL.md` ≤ 500 linhas; referências carregadas sob demanda com instrução explícita de *quando* carregar.
- Script auxiliar em Python 3, só biblioteca padrão, um arquivo, caminho relativo ao `SKILL.md`. Todas as sete ferramentas rodam shell.
- Sem rede, sem dependências instaladas, sem `sudo`.
- Git: trabalho na branch `develop` de `fsvxavier/ai-dlc`; nada é enviado sem validação de Fabricio.
- Modelos na construção: Haiku 5.5 escreve os arquivos, Sonnet 5.5 roda testes e evals, Opus 5.5 faz análise, design e revisão.

## 4. Abordagens consideradas

| | Abordagem | Troca | Decisão |
|---|---|---|---|
| A | Núcleo markdown + script portátil + adaptadores finos por ferramenta | Cobre quase todo o v2 sem motor; garantias fortes onde há hooks, só instrução onde não há | **Escolhida por Fabricio** |
| B | Só markdown | Simples, mas gates, auditoria e sensores dependem só da disciplina do modelo, que o próprio v2 registrou como insuficiente | Descartada |
| C | Motor/CLI próprio que gera adaptadores | Mais fiel ao v2, mas é um produto inteiro para manter | Descartada |

## 5. Arquitetura

### 5.1 Layout do repositório `fsvxavier/ai-dlc`

```
skill/ai-dlc/                    # fonte canônica (única cópia editada à mão)
  SKILL.md
  references/
    conductor.md                 # persona do condutor, laço local, regra de próximo stage
    protocol/                    # 16 módulos + v1: questions, summary, reviewer(+repair,+unit),
                                 # ensemble, collaborators, learnings, sensors, governance,
                                 # construction, checkpoint, loopback, wave, recovery, changes,
                                 # parallel-units (aproximação serial), errors, overconfidence,
                                 # content-validation, terminology, diagrams, depth-levels
    stage-table.md               # 33 stages × 12 scopes, gerado do frontmatter dos stages
    stages/{initialization,ideation,inception,construction,operation}/<slug>.md   # 33 arquivos
    scopes.md                    # 12 scopes (11 do método + lean) + gatilhos + chaves de cerimônia + escore de risco
    agents/<papel>.md            # 14 papéis, neutros de fornecedor
    knowledge/<papel>/…, knowledge/shared/…
    memory-seeds/                # org, team, project, phases/*
    templates/                   # state, audit, questions, review, contribution, summary,
                                 # traceability.schema.json, phase-check
    extensions/{security,resiliency,property-based-testing,_template}/  # par X.md + X.opt-in.md
    companion/                   # status, replay, outcomes-pack
  scripts/aidlc.py
adapters/                        # arquivos extras por ferramenta (opcionais)
  claude-code/ kiro/ codex/ cursor/ copilot/ opencode/ kilo/
install.py                       # copia skill + adaptadores para as ferramentas escolhidas
tests/                           # estrutural + script (unittest)
evals/                           # ativação + comportamento (fixtures, cenários, runner)
docs/                            # este design, plano, guia de uso
AGENTS.md  README.md  LICENSE (Apache 2.0, já existente)
```

### 5.2 Instalação e adaptadores

`install.py --tools claude-code,codex,… --target <projeto>|--user` copia (não faz symlink) a skill para os caminhos que cada ferramenta lê e grava só os caminhos das ferramentas escolhidas, para não duplicar a skill em ferramentas que leem mais de uma pasta.

| Ferramenta | Skill | Instruções | Opcional (adaptador) |
|---|---|---|---|
| Codex | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.codex/hooks.json`, revisor em `.codex/agents/` |
| Cursor | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.cursor/hooks.json` |
| OpenCode | `.agents/skills/ai-dlc/` | `AGENTS.md` | revisor read-only em `.opencode/agents/` |
| Kilo Code | `.agents/skills/ai-dlc/` | `AGENTS.md` | revisor read-only em `.kilo/agents/` |
| Claude Code | `.claude/skills/ai-dlc/` | `CLAUDE.md` com `@AGENTS.md` | hooks em `.claude/settings.json`, revisores em `.claude/agents/` |
| Kiro | `.kiro/skills/ai-dlc/` | `AGENTS.md` / steering | `.kiro/hooks/*.json`, revisor em `.kiro/agents/` |
| Copilot | `.github/skills/ai-dlc/` | `AGENTS.md` | `.github/hooks/*.json`, revisor em `.github/agents/` |

Antes de fechar os adaptadores, o plano inclui reconferir na documentação os pontos marcados como não verificados na pesquisa (hooks do Claude Code e do OpenCode, leitura de `.agents/skills` pelo Claude Code e pelo agente na nuvem do Copilot, e a possível mudança de nome e caminhos do Cursor).

### 5.3 Contrato de arquivos no projeto do usuário

Layout v2, sem modo legado:

```
aidlc/
  active-space            # cursor
  spaces/<space>/
    active-intent         # cursor
    memory/ org.md team.md project.md phases/*.md
    knowledge/
    codekb/<repo>/        # engenharia reversa de brownfield
    intents/<YYMMDD>-<label>/
      aidlc-state.md  audit.md  memory.md (diário)
      ideation/ inception/ construction/<unit>/ operation/ verification/
```

`aidlc-state.md` segue as seções do template v2 (Project Information, Scope Configuration, Runtime State, Phase Progress, Stage Progress, Unit Progress, Current Status, Session Resume Point), com checkboxes de seis estados `[ ] [-] [?] [R] [x] [S]` e uma tabela de extensões (`| Extension | Enabled | Decided At |`). `audit.md` é append-only, com timestamp ISO 8601 e a fala do usuário verbatim, usando um subconjunto fixo de eventos (WORKFLOW_*, PHASE_*, STAGE_*, GATE_APPROVED/REJECTED, DECISION_RECORDED, QUESTION_ANSWERED, SUMMARY_CONFIRMATION_RECORDED, HUMAN_TURN, REVIEW_*, ARTIFACT_*, SENSOR_*, RULE_LEARNED, ERROR_LOGGED, RECOVERY_COMPLETED). Código de aplicação nunca vai para `aidlc/`.

### 5.4 Laço do condutor (substitui o motor)

1. Ao ser invocada, ler os cursores. Com intent ativo: retomar pela ordem artefatos → diário → audit → state, e reabrir qualquer `[x]` sem `GATE_APPROVED` correspondente no audit. Sem intent: stages 0.1–0.3 (criar árvore, detectar greenfield/brownfield e stack, iniciar state), detectar o scope por palavras inteiras, propor a grade EXECUTE/SKIP (com escore de risco quando o usuário pedir composição) e pedir confirmação.
2. `python3 <skill>/scripts/aidlc.py next` devolve o próximo stage: o primeiro `[ ]` do scope cujos pré-requisitos estão `[x]` ou `[S]`.
3. Carregar a memória em camadas, a persona do papel líder, as dos papéis de apoio e o arquivo do stage.
4. Executar o ritual do stage: perguntas → resumo (se ligado) → artefatos → sensores → revisor (se declarado) → learnings → gate.
5. No gate: HARD STOP. Pergunta pela ferramenta nativa quando existir (AskUserQuestion, `question`), senão texto; termina o turno.
6. No turno seguinte: classificar a resposta (aprovar, pedir mudança, pergunta, "vai com o recomendado" só para este stage, outro assunto), gravar `GATE_APPROVED` no audit **antes** de marcar `[x]`.
7. Em fronteira de fase, gerar `verification/phase-check-<fase>.md` com rastreabilidade.

### 5.5 Script `aidlc.py` (garantias determinísticas)

Subcomandos: `now`, `init`, `audit <EVENT> [--verbatim-file]`, `human-turn`, `next`, `validate-state`, `sensor required-sections|upstream-coverage|traceability|claim-sources|unit-dag`, `ars <5 fatores>`, `codekb-diff`, `status`, `doctor`. Os dois sensores que embrulham linter e type-checker do projeto viram instrução: a skill descobre os comandos do projeto em Workspace Detection e os roda.

Quem chama: o modelo chama `audit`, `next`, `sensor` e `ars`; os hooks (onde existirem) chamam `human-turn`, `audit ARTIFACT_*`, `validate-state` e o lembrete de continuação no Stop.

### 5.6 Hooks opcionais (onde a ferramenta suportar)

Registro de turno humano; recusa de aprovação sem turno humano; bloqueio de escrita de código antes da aprovação do plano; congelamento de artefato depois do veredito do revisor; revisor de unidade sem acesso a outras unidades; bloqueio de instalação de sistema não pedida; lembrete de continuação no Stop com limite. Cada um desligável por flag no state. Sem hooks, as mesmas regras existem como texto e são cobertas por evals.

### 5.7 Neutralidade de fornecedor

- Stages de Operation (7) reescritos para qualquer nuvem, on-premise ou PaaS: a skill descobre ou pergunta a plataforma, o CI/CD e a observabilidade do projeto e trabalha com eles. Deploy e mudança de ambiente só com opt-in explícito registrado no state; sem opt-in, gera apenas documentação e configuração.
- O papel de plataforma é genérico (`platform-engineer`).
- Exemplos e fixtures usam projetos neutros; nenhum nome de serviço de fornecedor.
- Os relatórios de pesquisa ficam só na pasta do projeto, fora do repositório.

### 5.8 Decisões sobre inconsistências das referências

Seis estados de checkbox; 11+2+1 papéis; diário escrito pelo modelo; precedência de memória "a camada mais específica e não vazia vence por tópico, regras Mandated/Forbidden da organização sempre valem"; `produces` como mínimo obrigatório; `stage-table.md` gerado do frontmatter e conferido por teste; nomes de artefatos e caminhos de perguntas padronizados por stage; User Stories só fica completo depois da geração.

## 6. Testes e evals

1. **Estrutural (CI, sem modelo):** limites e frontmatter do `SKILL.md`; todo link resolve; 33 stages com frontmatter válido e `slug` = nome do arquivo; contagens por scope (enterprise 33, feature 33, workshop 26, mvp 23, classic 18, infra 15, refactor 10, security-patch 10, express 10, bugfix 9, poc 8, e `lean` com 6 stages e exatamente 3 gates); 11 stages ALWAYS; 5 `for_each`; todo `consumes` obrigatório tem produtor; `stage-table.md` igual ao recomputado; pares de extensão completos; nenhuma palavra de fornecedor (lista negra definida só dentro do próprio teste) em todo o repositório.
2. **Script (unittest):** audit nunca reescreve o prefixo; `next` respeita `[S]` e scope; ciclo no DAG falha; traceability acusa GAP e ORPHAN; claim-sources acusa parágrafo sem fonte; `ars` reproduz as faixas.
3. **Ativação:** prompts positivos e negativos (em português e inglês) medindo se a skill dispara; "debug" no texto não pode virar scope `bugfix` sozinho.
4. **Comportamento (RED→GREEN, subagentes Sonnet 5.5 nesta sessão, informativos e não bloqueantes; decidido por Fabricio):** cada cenário é executado por um subagente Sonnet que recebe o workspace fixture e o papel de agente de código, primeiro sem a skill e depois com ela; um avaliador separado confere as asserções nos arquivos. Os resultados vão num relatório. Cenários originais: os 22 cenários de pressão do relatório (gate, autonomia, contradição, overconfidence, plano antes de código, revisor, congelamento, learnings, mob, loop-back, express, bugfix, retomada, compactação, deploy sem opt-in, credencial, fronteira de fase, idioma, instalação de sistema, extensão de segurança), cada um primeiro sem a skill (deve falhar) e depois com ela (deve passar), com asserções sobre os arquivos gerados. Também entra um runner real (`evals/run.py`) para Claude Code headless e `codex exec` (OpenAI), que Fabricio roda no próprio computador quando quiser; ele não roda nesta sessão porque aqui não há login nessas ferramentas. Inclui cenários para o scope `lean`.

## 7. O que ficou decidido por Fabricio

- Uso diário pessoal, em projetos de qualquer tamanho.
- Sete ferramentas-alvo.
- Abordagem A.
- Sem referências a fornecedores de nuvem; agnóstica de fornecedor.
- Base estrutural: o `core/` do v2, com o texto testado das regras v1.
- Modelos por tarefa (Haiku cria, Sonnet testa, Opus analisa).
- Branch `develop`, validação antes de qualquer envio.
- Incluir o fumo de portabilidade no Codex (OpenAI), via runner local.
- Acrescentar o scope `lean` com 3 aprovações.
- Evals de comportamento rodam com subagentes e são informativos.

## 8. Chamadas minhas (corrija se discordar)

- Nome da skill e do comando: `ai-dlc`.
- Instruções da skill escritas em inglês (os modelos seguem melhor e as palavras-chave do protocolo, como `[Answer]:`, ficam estáveis); artefatos gerados no idioma do usuário.
- Sem modo legado `aidlc-docs/`.
- Sem crédito às fontes no repositório.
- Instalador copia arquivos e só para as ferramentas escolhidas.
- Fonte do texto: a construção adapta diretamente os arquivos de `core/` (v2.11.5, commit 44c7363) e das regras v1 (1.0.1), arquivo por arquivo, removendo referências a fornecedor. As duas fontes são MIT-0 (sem exigência de atribuição), o que permite adaptar sem crédito. O mapa origem→destino e o commit de origem ficam numa nota de sincronização na pasta do projeto, fora do repositório, para futuras atualizações.

## 9. Deixado para quem constrói

Redação exata de cada stage e protocolo dentro das regras acima; nomes internos de funções do script; formato dos fixtures; quais 5–8 cenários entram na fumaça do Codex.
