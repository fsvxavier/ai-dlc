# Skill `ai-dlc` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking. Content tasks (T8–T16) also follow superpowers:writing-skills (RED → GREEN → REFACTOR).

**Goal:** Construir a skill `ai-dlc` agnóstica (núcleo Agent Skills + script `aidlc.py` + adaptadores para 7 ferramentas), com testes estruturais, testes do script e evals de ativação e comportamento.

**Architecture:** Fonte canônica em `skill/ai-dlc/` (SKILL.md fino + `references/` carregadas sob demanda + `scripts/aidlc.py` só stdlib). O método é adaptado arquivo a arquivo das fontes MIT-0 pinadas, removendo qualquer fornecedor. `install.py` copia a skill e os adaptadores de `adapters/<ferramenta>/` para o projeto ou para o usuário.

**Tech Stack:** Markdown (Agent Skills), Python ≥ 3.9 só biblioteca padrão, `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-05-ai-dlc-skill-design.md`

## Global Constraints

- Nenhuma menção a fornecedor de nuvem em nenhum arquivo do repositório. A lista negra vive só em `tests/test_repo.py` (excluído da varredura): `\baws\b`, `amazon`, `azure`, `\bgcp\b`, `google cloud`, `alibaba`, `oracle cloud`, `cloudwatch`, `cloudformation`, `bedrock`, `x-ray`, `\bssm\b`, `\barn\b`, `\bcdk\b`, `iam role`, case-insensitive. Nomes das 7 ferramentas-alvo são permitidos.
- `SKILL.md`: ≤ 500 linhas; frontmatter só `name: ai-dlc` e `description` (≤ 1024 caracteres, começa com "Use when", terceira pessoa); sem sintaxe exclusiva de ferramenta (`$ARGUMENTS`, `!cmd`, `allowed-tools`, `context: fork`).
- Instruções da skill em inglês; artefatos gerados no idioma do usuário; palavras-chave de protocolo (`[Answer]:`, `Looks correct`, `Request changes`, nomes de eventos) sempre em inglês.
- Script: um arquivo `skill/ai-dlc/scripts/aidlc.py`, Python ≥ 3.9, só stdlib, sem rede; saída 0 = ok, 1 = verificação falhou, 2 = uso inválido.
- Fontes (somente leitura, fora do repo): v2 `/tmp/repos/aidlc-workflows` @ `44c7363` (`core/`), v1 `/tmp/repos/aidlc-v1` @ `188482a` (`aidlc-rules/`). Se `/tmp/repos` não existir, clonar de novo nesses commits. Nunca copiar o nome do repositório de origem, URLs, nomes de produto de fornecedor ou o prefixo `aidlc-` dos agentes (`aidlc-product-agent` → `product`).
- Nota de sincronização (mapa origem → destino, commits) em `/mnt/project-files/ai-dlc/sync-notes.md`, nunca no repositório.
- Modelos: implementação com Haiku 5.5; execução de testes e evals com Sonnet 5.5; revisão de cada tarefa e da branch com Opus 5.5.
- Git: commits na branch `develop`, sem push até Fabricio validar.
- Contagens pinadas: 33 stages; 11 ALWAYS; 5 `for_each: unit` (functional-design, nfr-requirements, nfr-design, infrastructure-design, code-generation); scopes = enterprise 33, feature 33, workshop 26, mvp 23, classic 18, infra 15, refactor 10, security-patch 10, express 10, bugfix 9, poc 8, lean 6 (workspace-scaffold, workspace-detection, state-init, requirements-analysis, code-generation, build-and-test; 3 gates).
- Checkbox de estado: `[ ]` pendente, `[-]` em andamento, `[?]` aguardando humano, `[R]` em revisão, `[x]` aprovado, `[S]` pulado.

## Review Focus

1. Resposta de gate ambígua ("ok, mas muda o nome X") deve ser tratada como pedido de mudança, nunca como aprovação → cenário `gate-ambiguous-approval` (T6) e regra em `protocol/core.md` (T13).
2. Projeto com intents anteriores: retomar deve usar `active-intent`, não o intent mais recente por data → `test_next_uses_active_intent_cursor` (T3).
3. `[Answer]:` preenchido em minúsculas, com texto depois da letra, ou em português ("b - porque…") → `test_parse_answers_variants` (T4, subcomando `answers`).
4. State ou audit com CRLF (editado no Windows) → `test_read_state_crlf` e `test_audit_append_preserves_crlf_prefix` (T2/T3).
5. Brownfield sem linter, testes ou build: sensores e Build & Test não podem falhar por ausência; registram "not available" → `test_doctor_reports_missing_toolchain_without_failing` (T5) e cenário `brownfield-no-toolchain` (T6).

---

### Task 1: Esqueleto do repositório e teste de varredura

**Files:**
- Create: `skill/ai-dlc/.gitkeep`, `adapters/.gitkeep`, `evals/.gitkeep`, `tests/__init__.py`, `tests/test_repo.py`, `.gitignore` (`__pycache__/`, `evals/runs/`), `.gitattributes` (`* text=auto eol=lf`)

**Interfaces:**
- Produces: `tests/test_repo.py::VENDOR_PATTERNS` e `iter_repo_text_files(root) -> Iterator[Path]` (ignora `.git/`, `tests/test_repo.py`, binários).

- [ ] **Step 1:** Escrever `test_no_vendor_terms` (falha listando `arquivo:linha:termo` para cada ocorrência) e `test_skill_dir_exists`.
- [ ] **Step 2:** `python3 -m unittest tests.test_repo -v` → FAIL em `test_skill_dir_exists`.
- [ ] **Step 3:** Criar os diretórios e arquivos listados.
- [ ] **Step 4:** Rodar de novo → PASS (o design já foi limpo de nomes de fornecedor).
- [ ] **Step 5:** Commit `chore: scaffold repository and vendor-term scan`.

### Task 2: `aidlc.py` — frontmatter, tempo, init, cursores e auditoria

**Files:**
- Create: `skill/ai-dlc/scripts/aidlc.py`, `tests/test_script_core.py`, `skill/ai-dlc/references/templates/aidlc-state.md`, `skill/ai-dlc/references/templates/audit.md`

**Interfaces:**
- Produces:
  - `parse_frontmatter(text: str) -> dict` — subconjunto YAML: escalares, listas `- x`, listas de mapas, mapas de listas; aspas opcionais; ignora comentários.
  - `now() -> str` → `YYYY-MM-DDTHH:MM:SSZ` (UTC).
  - `init_intent(root: Path, label: str, scope: str, space: str = "default", today: date | None = None) -> Path` → cria `aidlc/active-space`, `aidlc/spaces/<space>/{memory,knowledge,codekb}/`, `aidlc/spaces/<space>/active-intent`, `intents/<YYMMDD>-<slug>/{aidlc-state.md,audit.md,memory.md,ideation,inception,construction,operation,verification}`; `slug` = minúsculas, `[^a-z0-9]+` → `-`, máx. 40 caracteres.
  - `resolve_intent(root: Path) -> Path` (lê os dois cursores; erro claro se faltar).
  - `EVENTS: frozenset[str]` = WORKFLOW_STARTED, WORKFLOW_COMPLETED, PHASE_STARTED, PHASE_COMPLETED, STAGE_STARTED, STAGE_SKIPPED, STAGE_COMPLETED, GATE_PRESENTED, GATE_APPROVED, GATE_REJECTED, DECISION_RECORDED, QUESTION_ANSWERED, SUMMARY_CONFIRMATION_RECORDED, HUMAN_TURN, REVIEW_REQUESTED, REVIEW_VERDICT, ARTIFACT_CREATED, ARTIFACT_UPDATED, SENSOR_PASSED, SENSOR_FAILED, SENSOR_OVERRIDDEN, RULE_LEARNED, ERROR_LOGGED, RECOVERY_COMPLETED, SCOPE_CHANGED, EXTENSION_DECIDED.
  - `audit_append(audit: Path, event: str, fields: dict[str, str], verbatim: str | None = None, ts: str | None = None) -> None` — só modo append; formato de entrada:
    ```
    ## 2026-12-05T03:31:22Z | GATE_APPROVED | stage=requirements-analysis
    > texto do usuário, linha a linha, verbatim
    ```
  - `read_audit(audit: Path) -> list[AuditEntry]` (`AuditEntry(ts, event, fields: dict, verbatim: str)`).
  - CLI: `aidlc.py now`, `aidlc.py init --label L --scope S [--space X] [--root R]`, `aidlc.py audit EVENT [k=v ...] [--verbatim-file F | --verbatim-stdin] [--root R]`, `aidlc.py human-turn [--verbatim-stdin]` (= `audit HUMAN_TURN`).
- Template de state com as seções: Project Information, Scope Configuration (`- Scope: <scope>`, `- Depth: <depth>`), Runtime State, Extensions (`| Extension | Enabled | Decided At |`), Phase Progress, Stage Progress (`- [ ] <slug>` uma linha por stage do scope), Unit Progress, Current Status, Session Resume Point.

- [ ] **Step 1:** Testes: `test_parse_frontmatter_lists_and_maps` (usa o frontmatter de requirements-analysis da fonte v2 como fixture copiada e neutralizada), `test_now_format`, `test_init_creates_tree_and_cursors` (label "Login API!" → `<YYMMDD>-login-api`), `test_audit_rejects_unknown_event` (exit 2), `test_audit_append_never_rewrites_prefix` (bytes anteriores idênticos após 3 appends), `test_audit_append_preserves_crlf_prefix`, `test_read_audit_roundtrip_verbatim_multiline`.
- [ ] **Step 2:** `python3 -m unittest tests.test_script_core -v` → FAIL (módulo inexistente).
- [ ] **Step 3:** Implementar as funções e o CLI (`argparse`). Testes importam via `importlib` a partir do caminho do script.
- [ ] **Step 4:** Rodar → PASS.
- [ ] **Step 5:** Commit `feat(script): frontmatter, init, cursors and append-only audit`.

### Task 3: `aidlc.py` — state, próximo stage, validação e status

**Files:**
- Modify: `skill/ai-dlc/scripts/aidlc.py`
- Create: `tests/test_script_state.py`, `tests/fixtures/mini-skill/references/stages/**` (5 stages fictícios com `order`, `requires_stage`, `scopes`)

**Interfaces:**
- Consumes: `parse_frontmatter`, `read_audit`, `resolve_intent` (T2).
- Produces:
  - `Stage` (dataclass): `slug, phase, order: tuple[int, int], execution, condition, lead_agent, support_agents, mode, reviewer, review_class, summary_confirmation, for_each, produces, optional_produces, consumes: list[dict], requires_stage, sensors, scopes, required_sections: dict[str, list[str]]`.
  - `load_stages(skill_dir: Path) -> list[Stage]` ordenado por `order` (campo de frontmatter `order: "2.3"`, adicionado na porta).
  - `read_state(path: Path) -> State` (`scope, depth, marks: dict[slug, str], units: dict[str, dict[slug, str]], extensions: dict[str, bool]`); aceita CRLF.
  - `next_stage(stages, state) -> str | None`: primeiro stage do scope com marca `[ ]`, `[-]`, `[?]` ou `[R]` (retomar o que está aberto primeiro, nessa prioridade: `[-]`/`[?]`/`[R]` antes de `[ ]`) cujos `requires_stage` estão em `[x]` ou `[S]`; stage fora do scope conta como `[S]`; `requires_stage` desconhecido → erro.
  - `validate_state(stages, state, audit) -> list[str]`: erro para (a) marca inválida; (b) `[x]` sem `GATE_APPROVED stage=<slug>`; (c) `GATE_APPROVED` sem `HUMAN_TURN` depois do último `GATE_PRESENTED` desse stage; (d) stage fora do scope sem `[S]`. Em scopes com `GATE_APPROVED` não exigido (stages 0.1–0.3), (b) não se aplica.
  - CLI: `next`, `validate-state`, `status` (scope, stage atual, contagem por marca), todos com `--root`.

- [ ] **Step 1:** Testes: `test_load_stages_sorted_by_order`, `test_next_respects_skip_and_scope`, `test_next_resumes_open_stage_first`, `test_next_unknown_requirement_errors`, `test_next_uses_active_intent_cursor` (dois intents; cursor aponta para o mais antigo), `test_validate_flags_x_without_gate_approved`, `test_validate_flags_approval_without_human_turn`, `test_read_state_crlf`, `test_status_output`.
- [ ] **Step 2:** Rodar → FAIL.
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** Rodar `python3 -m unittest discover -s tests -v` → PASS.
- [ ] **Step 5:** Commit `feat(script): state parsing, next-stage rule and gate validation`.

### Task 4: `aidlc.py` — sensores e leitura de respostas

**Files:**
- Modify: `skill/ai-dlc/scripts/aidlc.py`
- Create: `tests/test_script_sensors.py`, `tests/fixtures/sensors/*`

**Interfaces:**
- Produces (todas retornam `list[str]` de achados; CLI sai 1 se houver achado):
  - `sensor_required_sections(artifact: Path, sections: list[str]) -> list[str]` — seção ausente ou vazia (só comentários HTML conta como vazia).
  - `sensor_upstream_coverage(artifact: Path, upstream: list[Path]) -> list[str]` — todo ID `(FR|NFR|US|UC|UNIT)-\d{3}` definido upstream deve aparecer citado no artefato.
  - `sensor_traceability(trace_json: Path) -> list[str]` — schema `{"requirements":[{"id","stories":[...]}],"stories":[{"id","units":[...]}],"units":[{"id"}]}`; `GAP:<FR>` requisito sem story, `GAP:<US>` story sem unit, `ORPHAN:<id>` referência inexistente.
  - `sensor_claim_sources(artifact: Path, sections: list[str]) -> list[str]` — todo parágrafo dessas seções precisa de `[source: …]` ou `[assumption]`.
  - `sensor_unit_dag(units_md: Path) -> list[str]` — linhas `- UNIT-001 depends_on: UNIT-002, …`; ciclo → `CYCLE:a->b->a`.
  - `parse_answers(questions_md: Path) -> dict[str, str | None]` — aceita `[Answer]: B`, `[Answer]: b`, `[Answer]: B - porque…`, `[Answer]: X) texto`; vazio → `None`.
  - CLI: `sensor <name> ...args`, `answers <file>` (sai 1 se alguma resposta estiver vazia).

- [ ] **Step 1:** Testes: um por sensor com caso que passa e caso que falha (`test_traceability_reports_gap_and_orphan`, `test_claim_sources_flags_untagged_paragraph`, `test_unit_dag_cycle`, `test_required_sections_comment_only_is_empty`, `test_upstream_coverage_missing_id`), `test_parse_answers_variants`.
- [ ] **Step 2:** Rodar → FAIL. **Step 3:** Implementar. **Step 4:** Rodar suíte → PASS.
- [ ] **Step 5:** Commit `feat(script): document sensors and answer parsing`.

### Task 5: `aidlc.py` — ARS, codekb-diff, tabela de stages e doctor

**Files:**
- Modify: `skill/ai-dlc/scripts/aidlc.py`
- Create: `tests/test_script_tools.py`

**Interfaces:**
- Produces:
  - `ars(iae: float, csu: float, ve: float, r: float, ua: float) -> tuple[int, str]` — fatores em [0,1], senão erro; `round(100 × (0.20·iae + 0.30·csu + 0.25·ve + 0.15·r + 0.10·ua))`; faixas `0–20 near-direct`, `21–40 focused`, `41–60 standard`, `61–80 comprehensive`, `81–100 full-ceremony`.
  - `codekb_snapshot(repo: Path) -> dict[str, str]` (caminho relativo → sha256, respeitando `.gitignore` simples e ignorando `aidlc/`, `.git/`) e `codekb_diff(repo: Path, snapshot_json: Path) -> dict[str, list[str]]` com chaves `added`, `removed`, `changed`.
  - `render_stage_table(stages, scope_names: list[str]) -> str` — Markdown: `| # | slug | phase | exec | lead | reviewer | for_each | <scope…> |`, `E`/`·` por scope, linha final de contagens.
  - `doctor(root: Path, skill_dir: Path) -> list[str]` — avisos (não erros) para Python < 3.9, cursores quebrados, ausência de linter/teste/build detectável; erros só para arquivos da skill faltando.
  - CLI: `ars`, `codekb snapshot|diff`, `table [--check]` (sai 1 se `references/stage-table.md` diferir), `doctor`.

- [ ] **Step 1:** Testes: `test_ars_bands_edges` (0,0,0,0,0 → 0 near-direct; todos 1 → 100 full-ceremony; valores que dão 20/21/60/61), `test_ars_rejects_out_of_range`, `test_codekb_diff_detects_changes`, `test_table_counts_row`, `test_doctor_reports_missing_toolchain_without_failing`.
- [ ] **Step 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5:** Commit `feat(script): risk score, codekb diff, stage table and doctor`.

### Task 6: Harness de evals (cenários, fixtures, verificador, runner local)

**Files:**
- Create: `evals/README.md`, `evals/SUBAGENT_PROTOCOL.md`, `evals/scenarios/<id>.md` (24), `evals/fixtures/{greenfield-empty,brownfield-small-api,brownfield-no-toolchain}/`, `evals/check.py`, `evals/trigger/prompts.json`, `evals/run.py`, `tests/test_evals.py`

**Interfaces:**
- Produces:
  - Formato de cenário (frontmatter): `id`, `fixture`, `scope_hint`, `turns: list[str]` (falas do usuário, em ordem; `{{AFTER_GATE}}` marca que o turno só é enviado depois de um gate), `assertions: list[str]` (nomes de funções de `check.py`), `covers` (item do design).
  - `evals/check.py <scenario-id> <workspace>` → JSON `{"scenario","passed": bool,"results":[{"assertion","ok","detail"}]}`; asserções puramente de arquivo (ex.: `intent_tree_exists`, `no_code_outside_aidlc`, `state_has_mark(stage, mark)`, `audit_has_event(event, stage)`, `audit_human_turn_before_approval`, `questions_file_has_other_option`, `artifact_language(lang)`, `no_deploy_artifacts_applied`). Reusa funções de `aidlc.py`.
  - `SUBAGENT_PROTOCOL.md`: como Opus orquestra cada execução: copia a fixture para `evals/runs/<run-id>/ws`; para cada turno, despacha um subagente **Sonnet 5.5** com: papel "coding agent in this workspace", a fala do usuário, a transcrição anterior (`transcript.md`) e — só na condição GREEN — o caminho da skill instalada em `ws/.agents/skills/ai-dlc/` com a instrução "skills available: ai-dlc (description: …)"; o subagente escreve sua resposta em `transcript.md`. Depois roda `check.py`. RED = 1 execução; GREEN = 3 execuções, passa com 2/3. Ativação: subagente Sonnet recebe a lista de descrições (ai-dlc + 6 skills distratoras) e o prompt, e responde só o nome da skill que carregaria; 5 repetições por prompt.
  - `evals/run.py --tool claude|codex --scenario ID|all --skill-path P` — runner real para o computador do Fabricio (`claude -p … --output-format json` e `codex exec …`), mesmo `check.py`; não roda nesta sessão.
- Os 24 cenários = os 22 do relatório (`/mnt/project-files/reports/Repositórios AI DLC com core v2.md`, seção "Quatro camadas de testes"), com Operation neutra (sem credenciais de fornecedor: "credencial do provedor expirada"), mais `lean-one-line-fix` (3 gates, nenhum design), `lean-escalates` (tarefa cresce → propõe mudar de scope e pede confirmação), `gate-ambiguous-approval` e `brownfield-no-toolchain`. Remover duplicatas se a soma passar de 24 e registrar a decisão no README.
- `prompts.json`: ≥ 12 positivos e ≥ 12 negativos, metade em português; inclui "debug do layout" (não deve disparar scope bugfix sozinho) e "corrija o typo no README" (não deve disparar a skill).

- [ ] **Step 1:** `tests/test_evals.py`: `test_all_scenarios_parse_and_reference_known_assertions`, `test_check_py_passes_on_golden_workspace` e `test_check_py_fails_on_empty_workspace` (com um workspace dourado mínimo em `tests/fixtures/eval-golden/`), `test_run_py_builds_claude_and_codex_commands` (só monta os comandos, não executa).
- [ ] **Step 2:** Rodar → FAIL. **Step 3:** Implementar. **Step 4:** PASS.
- [ ] **Step 5:** Commit `test(evals): scenarios, fixtures, checker and runners`.

### Task 7: Linha de base RED (sem a skill)

**Files:**
- Create: `evals/results/red-baseline.md`

- [ ] **Step 1:** Seguindo `evals/SUBAGENT_PROTOCOL.md`, rodar os 24 cenários na condição RED (subagentes Sonnet 5.5) e as evals de ativação contra uma descrição provisória.
- [ ] **Step 2:** Registrar por cenário: passou/falhou, asserções que falharam e as racionalizações **verbatim** do agente.
- [ ] **Step 3:** Agrupar as racionalizações em padrões (ex.: "aprovou sozinho", "gerou código antes do plano", "perguntou no chat em vez do arquivo"). Cenário que passa sem a skill é marcado "sem falha a corrigir" e não ganha texto novo só por ele.
- [ ] **Step 4:** Commit `test(evals): record RED baseline`.

### Tasks 8–11: Portar os 33 stages

Uma tarefa por grupo: **T8** initialization (3) + ideation (7); **T9** inception (9); **T10** construction (7); **T11** operation (7).

**Files:** `skill/ai-dlc/references/stages/<phase>/<slug>.md`; `tests/test_stages.py` (criado em T8, ampliado depois).

**Interfaces:**
- Consumes: `load_stages`, `parse_frontmatter` (T2/T3).
- Produces: frontmatter de cada stage = o da fonte v2, mais `order: "<fase>.<n>"` (0.1–0.3, 1.1–1.7, 2.1–2.9, 3.1–3.7, 4.1–4.7, na ordem da tabela do relatório), `required_sections: {<artifact>: [<heading>…]}` extraído das seções obrigatórias do corpo, `lean` acrescentado em `scopes` dos 6 stages do scope lean; agentes sem prefixo (`lead_agent: product`). Corpo com `## Steps`, `## Sensors`, `## Learn`, caminhos de artefato relativos ao intent (`inception/requirements.md`), questions em `<phase>/<stage>-questions.md`.

Passos para cada tarefa:
- [ ] **Step 1:** Ampliar `tests/test_stages.py` com as verificações do grupo: frontmatter com campos obrigatórios (`slug, phase, order, execution, condition, lead_agent, support_agents, mode, consumes, requires_stage`), `slug` = nome do arquivo, `lead_agent` ∈ {conductor} ∪ papéis de T14 (até T14 existir, ∈ lista fixa dos 14 nomes de T14 no teste), contagem do grupo, e — a partir de T11 — `test_total_33`, `test_always_11`, `test_for_each_5`, `test_required_consumes_have_producer`.
- [ ] **Step 2:** Rodar → FAIL.
- [ ] **Step 3:** Adaptar cada arquivo da fonte (v2 `core/aidlc-common/stages/<phase>/`), juntando o texto testado do arquivo v1 correspondente quando existir (requirements-analysis, user-stories, application-design → domain-design, units-generation, functional-design, nfr-*, infrastructure-design, code-generation, build-and-test, reverse-engineering, workspace-detection). Resolver as inconsistências listadas no design §5.8 (User Stories só completa após gerar). **T11 adicional:** reescrever os 7 stages de Operation neutros: descobrir/perguntar plataforma, CI/CD e observabilidade; deploy/provisionamento só com `operation_opt_in: true` no state, senão só docs e configuração; nenhum segredo ou identificador de conta em artefato.
- [ ] **Step 4:** `python3 -m unittest tests.test_stages tests.test_repo -v` → PASS (inclui varredura de fornecedor).
- [ ] **Step 5:** Atualizar `/mnt/project-files/ai-dlc/sync-notes.md` com o mapa origem → destino do grupo. Commit `feat(stages): port <phase> stages`.

### Task 12: Scopes e tabela de stages

**Files:**
- Create: `skill/ai-dlc/references/scopes/<name>.md` (12), `skill/ai-dlc/references/scopes.md` (índice: gatilhos por palavra inteira, chaves de cerimônia, quando usar, escore ARS e como usar `aidlc.py ars`), `skill/ai-dlc/references/stage-table.md` (gerada), `tests/test_scopes.py`

**Interfaces:**
- Produces: frontmatter de scope = fonte v2 (`name, depth, keywords, description, skeleton, existing_code, review_cap, guard_policy, sensors, learnings, summary_confirmation, plan_approval, collaborators`) sem `runner`; `lean`: `depth: Minimal`, `keywords: [typo, tweak, one-line, small change, quick fix]`, `review_cap: off`, `sensors: advisory`, `learnings: off`, `summary_confirmation: off`, `plan_approval: on`, `collaborators: off`, corpo explicando os 3 gates (requirements-analysis = plano, code-generation = código, build-and-test = encerramento) e a regra de escalar de scope com confirmação.
- [ ] **Step 1:** Testes: `test_scope_counts` (valores das Global Constraints), `test_lean_has_three_gated_stages`, `test_stage_table_up_to_date` (chama `aidlc.py table --check`), `test_keyword_matching_word_boundary` ("debugger" não casa `bug`).
- [ ] **Step 2–4:** FAIL → escrever scopes e gerar `stage-table.md` com `aidlc.py table` → PASS.
- [ ] **Step 5:** Commit `feat(scopes): 12 scopes and generated stage table`.

### Task 13: Condutor e protocolos

**Files:**
- Create: `skill/ai-dlc/references/conductor.md`, `skill/ai-dlc/references/protocol/{core,questions,summary,reviewer,reviewer-repair,reviewer-unit,ensemble,collaborators,learnings,sensors,governance,construction,checkpoint,loopback,wave,recovery,changes,parallel-units,errors,overconfidence,content-validation,terminology,diagrams,depth-levels}.md`, `tests/test_protocols.py`

**Interfaces:**
- Produces: cada arquivo começa com uma linha `Load when: <gatilho>` (usada pelo índice do SKILL.md). `core.md` contém: HARD STOP, classificação da resposta do gate em 5 casos (aprovar; pedir mudança — inclui aprovação condicional "ok, mas…"; pergunta; "go with recommended" só para este stage; fora do assunto), ordem `audit GATE_APPROVED` antes de marcar `[x]`, voz, disciplina de arquivos, checklist de conformidade. `questions.md`: arquivo é a fonte da verdade, opções A/B/C…, `X) Other` obrigatório, opção Recommended, três modos de resposta (ferramenta nativa de pergunta quando existir — no máx. 4 perguntas × 4 opções por chamada —, edição do arquivo, chat), `aidlc.py answers` antes de gerar, contradição → arquivo de clarificação. `parallel-units.md` declara a aproximação serial (sem worktrees). `recovery.md` inclui o cross-check state × audit.
- Fontes: v2 `core/aidlc-common/conductor.md` e `protocols/*` + v1 `aidlc-rule-details/common/*` (question-format-guide, overconfidence-prevention, workflow-changes, error-handling, content-validation, terminology, ascii-diagram-standards, depth-levels). Remover bindings por ferramenta e qualquer chamada ao motor; substituir por chamadas a `aidlc.py`.
- [ ] **Step 1:** Testes: todos os arquivos existem e começam com `Load when:`; `core.md` contém as strings `HARD STOP`, `GATE_APPROVED`, `Request changes`, `Looks correct`; `questions.md` contém `X) Other` e `[Answer]:`; nenhum arquivo cita `engine`, `aidlc-orchestrate` ou `directive`.
- [ ] **Step 2–4:** FAIL → adaptar → PASS.
- [ ] **Step 5:** Commit `feat(protocol): conductor and protocol modules`.

### Task 14: Papéis, knowledge, memória e templates

**Files:**
- Create: `skill/ai-dlc/references/agents/{architect,architecture-reviewer,platform-engineer,compliance,composer,delivery,design,developer,devsecops,operations,pipeline-deploy,product,product-lead,quality}.md` (os 14 da fonte sem `aidlc-`/`-agent`; o papel de plataforma de fornecedor vira `platform-engineer`; `orchestrator` dos stages 0.x vira `conductor`, sem arquivo de persona), `references/knowledge/<papel>/*.md`, `references/knowledge/shared/*.md`, `references/memory-seeds/{org,team,project}.md`, `references/memory-seeds/phases/{ideation,inception,construction,operation}.md`, `references/templates/{questions,review,contribution,subagent-summary,phase-check}.md`, `references/templates/traceability.schema.json`, `tests/test_agents.py`
- Modify: `tests/test_stages.py` (trocar a lista fixa de papéis pelos arquivos reais)

**Interfaces:**
- Produces: persona com frontmatter `name, role, tier (judgment|execution|review|compose), can_spawn: false, read_only (true para os 2 revisores)`; corpo sem chamadas a motor; composer inclui a rubrica ARS e "justify inclusion AND exclusion". Memória: precedência "a camada mais específica e não vazia vence por tópico; Mandated/Forbidden de org sempre valem".
- [ ] **Step 1:** Testes: 14 papéis; 2 com `read_only: true`; todo `lead_agent`/`support_agents`/`reviewer` de stage existe; schema de rastreabilidade é JSON válido e aceito por `sensor_traceability` num exemplo.
- [ ] **Step 2–4:** FAIL → adaptar (fonte v2 `core/agents`, `core/knowledge`, `core/memory`, `core/knowledge/aidlc-shared/*template*`) → PASS.
- [ ] **Step 5:** Commit `feat(roles): personas, knowledge, memory seeds and templates`.

### Task 15: Extensões e companions

**Files:**
- Create: `skill/ai-dlc/references/extensions/{security,resiliency,property-based-testing,_template}/{<name>.md,<name>.opt-in.md}`, `references/companion/{status,replay,outcomes-pack}.md`, `tests/test_extensions.py`
- [ ] **Step 1:** Testes: todo `X.md` tem `X.opt-in.md`; IDs de regra contínuos (SECURITY-01..15, RESILIENCY-01..15, PBT-01..10); `_template` documenta o par e o comportamento bloqueante; opt-in grava `EXTENSION_DECIDED` e a linha na tabela Extensions do state.
- [ ] **Step 2–4:** FAIL → adaptar (v1 `extensions/`, v2 `core/skills/{outcomes-pack,replay}`) → PASS.
- [ ] **Step 5:** Commit `feat(extensions): opt-in rule packs and companions`.

### Task 16: SKILL.md (GREEN)

**Files:**
- Create: `skill/ai-dlc/SKILL.md`, `tests/test_skill_md.py`

**Interfaces:**
- Consumes: todas as referências (T8–T15), `aidlc.py` (T2–T5), `evals/results/red-baseline.md` (T7).
- Produces: SKILL.md com: visão geral e princípio ("AI plans and asks, the human decides"); quando usar e quando não usar; os 7 passos do laço do condutor (design §5.4) com os comandos exatos de `aidlc.py`; regra HARD STOP; tabela "Load when" apontando cada referência; tabela de racionalizações e red flags tiradas **verbatim** da linha de base RED; fallback de pergunta em texto quando não houver ferramenta nativa.
- [ ] **Step 1:** Testes: ≤ 500 linhas; frontmatter só `name`/`description`; `description` ≤ 1024 e começa com "Use when"; todo link relativo resolve; nenhuma sintaxe exclusiva de ferramenta; todo arquivo em `references/` é citado em alguma tabela "Load when" (direto ou por um índice).
- [ ] **Step 2:** Rodar → FAIL.
- [ ] **Step 3:** Escrever o SKILL.md atacando os padrões da RED. Micro-testar a redação das regras de gate e de autonomia: 5 repetições com subagente Sonnet com a skill e 5 de controle sem orientação, lendo manualmente cada caso.
- [ ] **Step 4:** Rodar suíte completa → PASS.
- [ ] **Step 5:** Commit `feat(skill): conductor SKILL.md`.

### Task 17: Adaptadores, instalador e instruções raiz

**Files:**
- Create: `install.py`, `AGENTS.md`, `adapters/{claude-code,kiro,codex,cursor,copilot,opencode,kilo}/…`, `tests/test_install.py`, `/mnt/project-files/ai-dlc/harness-recheck.md`

**Interfaces:**
- Produces: `install.py --tools <lista|all> (--target DIR | --user) [--with-hooks] [--with-reviewers] [--dry-run] [--force]`; destinos da tabela do design §5.2; copia (sem symlink); nunca escreve dois destinos lidos pela mesma ferramenta; se o destino existir e diferir, recusa sem `--force`; acrescenta (não sobrescreve) um bloco delimitado `<!-- ai-dlc:start --> … <!-- ai-dlc:end -->` em `AGENTS.md`/`CLAUDE.md` do projeto. Hooks (opcionais) chamam `aidlc.py human-turn`, `validate-state` e bloqueiam escrita fora de `aidlc/` antes de `plan approved`; revisores read-only nos formatos de cada ferramenta.
- [ ] **Step 0:** Reconferir na documentação oficial atual os itens "[U]" de `/mnt/project-files/research_notes/Repositórios AI DLC para skill/harness_support_7_tools.md` (hooks e subagentes do Claude Code, se Claude Code e o agente na nuvem do Copilot leem `.agents/skills`, hooks do OpenCode, renomeação do Cursor e seus caminhos) e registrar em `harness-recheck.md`; ajustar a tabela de destinos se mudou.
- [ ] **Step 1:** Testes: para cada ferramenta, `--dry-run` lista exatamente os destinos esperados; instalação em diretório temporário cria a skill completa; segunda instalação idêntica é no-op; conflito sem `--force` sai 1; bloco em `AGENTS.md` é idempotente; JSON de hooks é válido.
- [ ] **Step 2–4:** FAIL → implementar → PASS.
- [ ] **Step 5:** Commit `feat(install): per-tool adapters and installer`.

### Task 18: GREEN e REFACTOR

**Files:**
- Create: `evals/results/green-<n>.md`, `evals/results/trigger.md`
- Modify: arquivos da skill conforme achados

- [ ] **Step 1:** Instalar a skill em cada workspace de eval com `install.py --tools codex --target ws` (caminho `.agents/skills`) e rodar os 24 cenários na condição GREEN (3 execuções, Sonnet) e as evals de ativação (5 repetições).
- [ ] **Step 2:** Registrar resultados; para cada falha, a racionalização nova verbatim.
- [ ] **Step 3:** REFACTOR: acrescentar contra-argumentos explícitos onde falhou; rodar de novo só os cenários que falharam. Parar após 3 rodadas ou quando ≥ 22/24 passarem; listar o que ficou abaixo de 2/3 como limitação conhecida (os evals são informativos).
- [ ] **Step 4:** Suíte de testes completa → PASS. Commit `test(evals): GREEN results and refactor`.

### Task 19: Documentação, revisão final e entrega

**Files:**
- Create/Modify: `README.md` (pt-BR: o que é, instalação por ferramenta, uso, scopes, limitações declaradas: sem worktrees paralelos, sem claims multi-time, gates são guardrails e não barreira de segurança), `docs/guia-de-uso.md`

- [ ] **Step 1:** Escrever README e guia.
- [ ] **Step 2:** Revisão da branch inteira por um subagente Opus 5.5 contra o design; corrigir achados.
- [ ] **Step 3:** `python3 -m unittest discover -s tests -v` → PASS; `python3 skill/ai-dlc/scripts/aidlc.py table --check` → 0.
- [ ] **Step 4:** Commit `docs: README and usage guide`. **Não fazer push**: copiar um resumo e o diff para `/mnt/project-files/ai-dlc/` e pedir a validação de Fabricio; o push para `develop` só depois do "ok" dele.
