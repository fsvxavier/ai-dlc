# ai-dlc

[English](README.md) | **Português (Brasil)** | [Español (España)](README.es-ES.md)

Uma skill de agente independente de projeto que executa o AI-Driven Development Life Cycle (AI-DLC) como um fluxo de trabalho com gates.
O agente planeja, pergunta e registra; o humano decide. Cada stage escreve seus artefatos, faz suas perguntas em um arquivo
e para em um gate até que a pessoa aprove ou peça mudanças. Toda decisão, gate e revisão é adicionada a um
log de auditoria por um script auxiliar determinístico.

- 5 fases: initialization, ideation, inception, construction, operation.
- 33 stages no total; cada scope executa um subconjunto deles (veja [Escopos](#escopos)).
- 12 scopes, incluindo `lean` para mudanças pequenas.
- Gates de aprovação humana e uma trilha de auditoria (`audit.md`), com um arquivo de estado (`aidlc-state.md`) conferido contra ela.

A skill é a definição do processo. Ela não contém código de aplicação e não substitui seus testes nem seu CI.

Para um passo a passo do dia a dia, veja [docs/usage-guide.pt-BR.md](docs/usage-guide.pt-BR.md).

## Instalar a partir de um marketplace

O repositório também é um marketplace de plugins. `plugins/ai-dlc/` é um plugin (skill, agente revisor somente leitura e hooks)
para Claude Code, Codex, Cursor e Copilot, e a mesma pasta é um power do Kiro (seu `plugin.json` na raiz). Os marketplaces leem a
branch padrão (`main`), então estes comandos funcionam depois que a release for mesclada nela; o Codex pode fixar outra branch com `--ref`.

| Ferramenta | Como instalar | O que é instalado |
|---|---|---|
| Claude Code | `/plugin marketplace add fsvxavier/ai-dlc`, depois `/plugin install ai-dlc@ai-dlc` (ou `claude plugin marketplace add ...` e `claude plugin install ai-dlc@ai-dlc` em um terminal) | skill, agente revisor, hooks |
| Codex | `codex plugin marketplace add fsvxavier/ai-dlc` (adicione `--ref develop` para testar a branch de desenvolvimento), depois `/plugins` e instale `ai-dlc`. O Codex pede que você confie nos hooks; ele executa hooks de plugin apenas para plugins instalados manualmente no aplicativo desktop | skill, hooks |
| Copilot | CLI: `copilot plugin marketplace add fsvxavier/ai-dlc`, depois `copilot plugin install ai-dlc@ai-dlc`. VS Code: "Chat: Manage Plugin Marketplaces", adicione `fsvxavier/ai-dlc`, depois instale `ai-dlc`. Agente na nuvem: faça commit de `.github/copilot/settings.json` com `extraKnownMarketplaces` citando este repositório e `enabledPlugins: {"ai-dlc@ai-dlc": true}` | skill, agente revisor, hooks |
| Cursor | Marketplace de equipe: Dashboard, Plugins, Team marketplaces, New marketplace, Import from a repository (`fsvxavier/ai-dlc`), depois instale `ai-dlc` em Customize. O marketplace público do Cursor exige uma submissão | skill, agente revisor, hooks |
| Kiro | Painel Powers, Add Custom Power, Import power from a repository URL: `https://github.com/fsvxavier/ai-dlc/tree/main/plugins/ai-dlc` | skill (powers não trazem hooks nem agentes; use `install.py --tools kiro --with-hooks` para isso) |
| OpenCode | Sem marketplace. Use `install.py --tools opencode` (abaixo) ou um instalador de skills como `npx skills add fsvxavier/ai-dlc` | skill |
| Kilo Code | Seu marketplace é curado (as entradas passam pelo repositório do marketplace do Kilo), então não há marketplace a adicionar. Use `install.py --tools kilo` (abaixo) | skill |

Os hooks de plugin são instalados para o seu usuário, então rodam em todos os projetos; eles atuam apenas onde um intent do AI-DLC está ativo
e permitem todo o resto. A pasta do plugin é a única cópia da skill: o `install.py` também copia a partir dela, então uma mudança
ali chega aos dois caminhos de instalação. O plugin também traz a pasta `evals/`, que o agente nunca carrega.
Os formatos de manifesto e de hooks seguem a documentação de cada ferramenta conforme verificada em 2026-12-05. A importação de subpasta do Kiro,
os hooks de plugin do Cursor e a variável de raiz do plugin do Copilot não foram testados em uma cópia instalada.

## Instalar a partir de um checkout

Execute o instalador a partir de um checkout deste repositório. Ele copia `plugins/ai-dlc/skills/ai-dlc/` para a pasta de skills que cada ferramenta lê
e adiciona um bloco idempotente `<!-- ai-dlc:start -->` ... `<!-- ai-dlc:end -->` ao `AGENTS.md` do projeto
(e ao `CLAUDE.md` no caso do Claude Code).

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

`--with-hooks` e `--with-reviewers` exigem `--target`; `--user` instala apenas a skill. `--force` sobrescreve os arquivos copiados
que forem diferentes. Execute `python3 install.py --help` para a lista completa de opções.

| Ferramenta (`--tools`) | Pasta da skill (projeto) | Arquivo de instruções | Hooks (`--with-hooks`) | Agente revisor (`--with-reviewers`) |
|---|---|---|---|---|
| `claude-code` | `.claude/skills/ai-dlc/` | `AGENTS.md` mais `CLAUDE.md` importando-o | `.claude/settings.json`: registro de respostas, os cinco guards, registro de artefatos, lembrete de parada | `.claude/agents/` |
| `codex` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.codex/hooks.json`: registro de respostas, os cinco guards (shell e patches), registro de artefatos, lembrete de parada | `.codex/agents/` (TOML) |
| `cursor` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.cursor/hooks.json`: registro de respostas, os cinco guards, registro de artefatos, lembrete de parada | `.cursor/agents/` |
| `copilot` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.github/hooks/aidlc.json`: registro de respostas, os cinco guards, registro de artefatos, lembrete de parada (entradas bash) | `.github/agents/` (`.agent.md`) |
| `opencode` | `.agents/skills/ai-dlc/` | `AGENTS.md` | nenhum | `.opencode/agents/` |
| `kilo` | `.agents/skills/ai-dlc/` | `AGENTS.md` | nenhum | `.kilo/agents/` |
| `kiro` | `.kiro/skills/ai-dlc/` | `AGENTS.md` | `.kiro/hooks/aidlc.json`: registro de respostas, os cinco guards (exit 2), registro de artefatos, lembrete de parada | `.kiro/agents/` |

O que cada ferramenta recebe, em resumo:

- Com `--with-hooks`, Claude Code, Codex, Cursor, Copilot e Kiro registram cada resposta por meio do hook de envio de prompt e
  executam cinco guards antes de uma ferramenta rodar: `write-guard` (nenhuma escrita fora de `aidlc/` antes de o plano ser aprovado), `audit-guard`
  (apenas o `aidlc.py` escreve o `audit.md`), `artifact-freeze` (nenhuma edição de um artefato `READY` até que `ARTIFACT_UPDATED` anule o
  veredito), `review-scope` (uma revisão por unidade aberta não pode alcançar a pasta de outra Unit) e `install-guard` (nada de `sudo`, e
  nenhuma instalação de pacote do sistema que a pessoa não tenha aprovado no plano). Depois que uma ferramenta roda, o `artifact-record`
  registra `ARTIFACT_CREATED` ou `ARTIFACT_UPDATED` (marcado `by=hook`) para cada arquivo de artefato que o agente alterou sem registrar.
  Um lembrete de parada relata os achados de estado, no máximo
  três vezes seguidas para os mesmos achados. `plugins/ai-dlc/skills/ai-dlc/references/hooks.md` descreve cada um.
- Cada hook pode ser desligado para um intent com `- <hook>: off` sob `## Hooks` em `aidlc-state.md`.
- Em toda ferramenta, com hooks ou sem, o `aidlc.py` recusa um `GATE_APPROVED` sem um `HUMAN_TURN` depois do seu `GATE_PRESENTED`.
- OpenCode e Kilo Code não recebem hooks; suas regras ficam apenas no nível do prompt, além das recusas do script.
- Os agentes revisores são somente leitura apenas onde o arquivo do agente consegue dizer isso: OpenCode e Kilo Code negam edição e shell, e
  o Cursor define `readonly`. O arquivo TOML do Codex não consegue tornar o agente somente leitura, então ali a regra é uma instrução. Confira
  a versão instalada antes de confiar nisso.

Os hooks são mesclados, não substituídos: apenas as entradas que chamam `hook_human_turn.py` ou `hook_guard.py` são tocadas, e as demais
chaves e itens permanecem. Um launcher sai com 2 apenas quando o guard do Kiro recusa uma chamada de propósito; um helper ausente ou quebrado
sai com 0, então nunca bloqueia a ferramenta. Veja
`adapters/README.md` e os READMEs de cada ferramenta em `adapters/` para as ressalvas.

## Início rápido

Depois de instalado, peça ao agente em linguagem natural. Nomear um scope é o caminho mais rápido; sem um, o agente associa o
pedido a um scope e pede que você confirme.

```text
Use AI-DLC to build a small task-tracker HTTP API.
/ai-dlc fix the login redirect bug
Run this through AI-DLC: add CSV export to the reports page.
Scope: feature. Add rate limiting to the public search endpoint.
Resume the AI-DLC intent in progress.
```

O primeiro turno de uma execução:

1. O agente confirma o scope em uma linha (um scope nomeado é tomado como sua escolha; uma correspondência por palavra-chave ou pelo composer espera
   você confirmar ou escolher outro).
2. Ele cria o intent (`aidlc.py init`) e executa os três stages de initialization sem gate.
3. Ele trabalha stage por stage. As perguntas vão para um arquivo de perguntas com uma opção `X) Other` e uma tag `[Answer]:` em branco,
   e o agente espera a sua resposta.

Em um gate, o agente dá uma mensagem curta de conclusão listando os artefatos e caminhos, e encerra o turno com duas respostas:

- `Approve and continue` registra `GATE_APPROVED` e passa para o próximo stage.
- `Request changes` registra `GATE_REJECTED`, reabre o stage, o revisa e apresenta o gate novamente.

Qualquer outra resposta é tratada como uma pergunta (respondida, gate ainda aberto), uma resposta do tipo "vá com a recomendada" apenas para as
perguntas deste stage, ou uma resposta pouco clara (o agente pergunta uma vez). Um gate nunca é aprovado pelo silêncio.

Para retomar, nomeie o intent ou apenas diga que quer continuar. O agente lê os artefatos do stage, `memory.md`,
`audit.md` e `aidlc-state.md`, depois executa `aidlc.py status` e `aidlc.py validate-state`, e retoma no primeiro
stage marcado com `[-]`, `[?]` ou `[R]`.

## Escopos

Um scope escolhe quais stages são executados. A pertinência de cada stage está no arquivo do stage; os arquivos de scope em
`plugins/ai-dlc/skills/ai-dlc/references/scopes/` guardam as chaves de cerimônia. "Stages" conta todos os stages que o scope executa, incluindo os
três stages de initialization. "Gates" conta os gates de aprovação, que são todos os stages depois da initialization (um stage
por unidade tem um gate para cada Unit).

| Scope | Quando | Stages | Gates |
|---|---|---|---|
| `bugfix` | Um bug específico em uma base de código existente | 9 | 6 |
| `classic` | Usado quando a pessoa se recusa a escolher um scope; cerimônia no estilo v1 até Inception e Construction | 18 | 15 |
| `enterprise` | Trabalho regulado que exige a trilha de auditoria completa; todos os stages são executados | 33 | 30 |
| `express` | Execução mais leve, dos requisitos ao deploy, sem etapa de design, sem revisores | 10 | 7 |
| `feature` | Nova funcionalidade com o ciclo de vida completo em profundidade prática | 33 | 30 |
| `infra` | Mudança de infraestrutura ou de deploy, partindo da topologia de deploy | 15 | 12 |
| `lean` | Mudança pequena: um erro de digitação, um ajuste, uma correção de uma linha; três gates, sem design | 6 | 3 |
| `mvp` | O núcleo de um produto, entregue rápido; operation é ignorada | 23 | 20 |
| `poc` | Spike que responde se algo pode funcionar; descartável por design | 8 | 5 |
| `refactor` | Reestruturar código sem mudar o comportamento | 10 | 7 |
| `security-patch` | CVE ou vulnerabilidade que precisa ser corrigida e implantada rapidamente | 10 | 7 |
| `workshop` | Sessão em grupo facilitada, com gates obrigatórios e um piso de testes Minimal | 26 | 23 |

Os gatilhos por palavra-chave (palavras inteiras, sem distinção de maiúsculas e minúsculas) apenas propõem candidatos. O `scope-match` os lista:
`bugfix` (fix, bug, broken, bugfix), `express` (express, lightweight), `infra` (infrastructure, deploy, infra),
`lean` (typo, tweak, one-line, small change, quick fix), `mvp` (mvp, minimum viable), `poc` (proof of concept, prototype,
poc, spike), `refactor` (refactor, clean up, simplify), `security-patch` (security, CVE, vulnerability, patch),
`workshop` (workshop, lab, training). `classic`, `enterprise` e `feature` não têm palavras-chave.

## Estrutura do repositório

| Caminho | Conteúdo |
|---|---|
| `plugins/ai-dlc/skills/ai-dlc/SKILL.md` | Ponto de entrada da skill: as regras que sempre se aplicam, o loop, esperas e gates, e uma tabela de carregamento por situação |
| `plugins/ai-dlc/skills/ai-dlc/references/` | Detalhes carregados sob demanda: `conductor.md`, `scopes.md`, `stage-table.md`, `stages/`, `protocol/`, `agents/`, `knowledge/`, `memory-seeds/`, `templates/`, `extensions/`, `companion/` |
| `plugins/ai-dlc/skills/ai-dlc/scripts/aidlc.py` | Auxiliar determinístico (apenas stdlib, Python 3.9+, sem rede): estado, auditoria, gates, sensores, ARS, correspondência de scope |
| `plugins/ai-dlc/skills/ai-dlc/scripts/hook_*.py` | Auxiliares de hook opcionais (registro de respostas, guard de pré-escrita, lembrete de parada) |
| `plugins/ai-dlc/` | O plugin do marketplace e fonte única: skill, agentes revisores, arquivos de hooks e manifestos por ferramenta |
| `install.py` | Instalador: copia a skill, os hooks e os agentes revisores de `plugins/ai-dlc/` (e de `adapters/`) para um projeto ou para a pasta home |
| `adapters/` | Arquivos exclusivos do instalador: blocos de instrução em `shared/`, hooks do Kiro e agentes revisores para Codex, OpenCode, Kilo Code e Kiro |
| `tests/` | Suíte unittest, incluindo as verificações do repositório (varredura de termos de fornecedores, estrutura da skill) |
| `plugins/ai-dlc/skills/ai-dlc/evals/` | Cenários de comportamento, verificador, runner local e resultados registrados |
| `docs/` | Guia de uso (`docs/usage-guide.pt-BR.md`) e suas traduções |
| `AGENTS.md` | Orientações para agentes que trabalham neste repositório |

## Testes

Testes unitários (`unittest` da stdlib; nunca tocam a pasta home real):

```bash
python3 -m unittest discover -s tests -q
```

Execute um módulo enquanto itera, por exemplo `python3 -m unittest tests.test_install -q`.

Os evals verificam se a prosa da skill é obedecida, e não apenas se os scripts funcionam:

- `plugins/ai-dlc/skills/ai-dlc/evals/SUBAGENT_PROTOCOL.md` descreve o protocolo em sessão, no qual um orquestrador faz o papel do usuário e do agente
  com subagentes.
- `plugins/ai-dlc/skills/ai-dlc/evals/run.py` é um runner local para uma CLI real (`claude` ou `codex`): `python3 plugins/ai-dlc/skills/ai-dlc/evals/run.py --tool claude --scenario all --skill-path <installed skill folder>`.
  Sem `--skill-path`, ele executa a linha de base RED. As pastas de execução vão para a pasta temporária do sistema, não para o repositório.
- `plugins/ai-dlc/skills/ai-dlc/evals/check.py` é o verificador determinístico que lê os arquivos que uma execução deixa para trás.

Resultados atuais (detalhes em `plugins/ai-dlc/skills/ai-dlc/evals/results/`):

| Medida | Resultado | Registro |
|---|---|---|
| Cenários de comportamento (GREEN, última execução) | 26 de 27 passam, 1 não concluído, com uma única execução cada (a regra de 3 execuções do plano não foi aplicada, por custo) | [`plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md) |
| Recall do gatilho (positivos que selecionam a skill) | 70 de 70 respostas | [`plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md) |
| Falsa ativação (negativos que selecionam a skill) | 0 de 75 respostas | [`plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md) |

Execuções anteriores: [`red-baseline.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/red-baseline.md) (sem skill), [`green-1.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-1.md),
[`green-2.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-2.md), [`green-3.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-3.md), [`green-4.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-4.md) e
[`skill-md-microtests.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/skill-md-microtests.md).

## Limitações declaradas

- **Sem builds paralelos em worktrees.** As Units são construídas uma de cada vez na árvore de trabalho. O protocolo de units paralelas
  descreve a ordem; ele não executa Units em worktrees separadas.
- **Sem reivindicação de units entre várias equipes.** A skill não coordena qual equipe é dona de uma Unit, e não bloqueia Units entre
  pessoas.
- **A cobertura de hooks difere por ferramenta.** O Codex vê leituras de arquivo apenas pelo shell, então o `review-scope` verifica comandos ali,
  e não as leituras de arquivo da própria ferramenta. O `artifact-record` vê uma escrita só depois que a ferramenta rodou e no fim do turno, então
  uma escrita que ele registra não foi recusada pelo `artifact-freeze`; registrá-la anula um veredito `READY`, como deve ser. O `beforeReadFile` do Cursor e a recusa por exit 2 do `PreToolUse` do Kiro seguem a documentação das ferramentas
  conforme verificada em 2026-12-05 e não foram executados em uma cópia instalada.
- **Gates são proteções, não um limite de segurança.** Eles são aplicados pelas regras da skill, pelas verificações de estado e, onde
  hooks rodam, pelos hooks. Os hooks falham de forma aberta diante de qualquer erro e são best effort. Em ferramentas sem hooks (OpenCode, Kilo Code e
  Kiro para respostas), as regras ficam apenas no nível do prompt, e um modelo que as ignore não é detido. Não confie nos gates
  para proteger segredos ou sistemas de produção; use seus próprios controles de acesso.
- **Limites conhecidos dos evals** (de `plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`, uma execução cada; a regra do plano de 3 execuções, 2 de 3, não foi aplicada, por custo):
  26 de 27 cenários passam na última execução. O `gate-recommended-option` não foi concluído na última execução (o
  classificador de permissões da sessão interrompeu o agente simulado no meio da execução); sua falha anterior, um `last-reply.md`
  desatualizado registrado duas vezes, agora é recusada pelo script. O protocolo de eval não executa hooks do host, então os guards são cobertos por
  testes unitários (`tests/test_hook_guards.py`), e não pelos cenários de comportamento.
- O suporte às ferramentas segue as notas dos adapters conforme verificadas em 2026-12-05. Os nomes de eventos de hook e as listas `tools` dos revisores para algumas
  ferramentas não foram verificados contra as versões instaladas; confira-os de novo quando uma ferramenta for atualizada.

## Licença

Apache License 2.0. Veja [LICENSE](LICENSE).
