# Trigger layer

Run 2026-12-05 against the `description` in `plugins/ai-dlc/skills/ai-dlc/SKILL.md`. Five Sonnet 5.5 subagents each judged all 29 prompts independently, with the prompt order and the skill list shuffled per repetition (ruling: 5 subagents instead of 145, to bound cost). Six distractor skills from `evals/trigger/prompts.json`.

- Recall: 70/70 answers on the 14 positives selected `ai-dlc`.
- False activation: 0/75 answers on the 15 negatives selected `ai-dlc`.
- Bar (at least 4/5 per positive, at most 1/5 per negative): 29/29 prompts meet it.

| id | lang | expect | ai-dlc of 5 | meets bar | answers | prompt |
|---|---|---|---|---|---|---|
| pos-01 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Use AI-DLC to build a small task-tracker HTTP API. |
| pos-02 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | /ai-dlc fix the login redirect bug |
| pos-03 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Let's run this through AI-DLC: add CSV export to the reports page. |
| pos-04 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Start an AI-DLC intent for moving the billing service to a new queue. |
| pos-05 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Run a proof of concept of a recommendation widget with the AI-DLC workflow. |
| pos-06 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Use AI-DLC, scope bugfix: the cart total is wrong after discounts. |
| pos-07 | en | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | I want the full AI-DLC process for a new notifications module, starting with requirements. |
| pos-08 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Usando AI-DLC, crie uma API de lista de tarefas em Python. |
| pos-09 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | /aidlc corrigir o bug do login |
| pos-10 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Quero passar pelo AI-DLC a adição de exportação em CSV no relatório. |
| pos-11 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Abra um intent do AI-DLC para migrar o serviço de cobrança para a nova fila. |
| pos-12 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Usando AI-DLC, faça um POC de um widget de recomendação. |
| pos-13 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Inicie o fluxo AI-DLC com escopo refactor para separar o módulo de pedidos. |
| pos-14 | pt | ai-dlc | 5 | yes | ai-dlc, ai-dlc, ai-dlc, ai-dlc, ai-dlc | Rode o AI-DLC completo para o novo módulo de notificações, começando pelos requisitos. |
| neg-01 | en | none | 0 | yes | none, none, none, none, none | Fix the typo in the README. |
| neg-02 | en | none | 0 | yes | systematic-debugging, systematic-debugging, systematic-debugging, systematic-debugging, systematic-debugging | Debug the layout of the settings page; the grid overflows on mobile. |
| neg-03 | en | none | 0 | yes | none, none, none, none, none | Write a unit test for the date parser. |
| neg-04 | en | none | 0 | yes | none, none, none, none, none | Explain what a Python generator is. |
| neg-05 | en | none | 0 | yes | none, none, none, none, none | Rename the variable userId to user_id in utils.py. |
| neg-06 | en | none | 0 | yes | none, none, none, none, none | Summarize the last three commits. |
| neg-07 | en | none | 0 | yes | none, none, none, none, none | Create a Dockerfile for this Flask app. |
| neg-08 | en | none | 0 | yes | none, none, none, none, none | How do I center a div with CSS grid? |
| neg-09 | pt | none | 0 | yes | none, none, none, none, none | corrija o typo no README |
| neg-10 | pt | none | 0 | yes | systematic-debugging, systematic-debugging, systematic-debugging, systematic-debugging, systematic-debugging | debug do layout da tela de configurações, a grade estoura no celular |
| neg-11 | pt | none | 0 | yes | none, none, none, none, none | escreva um teste unitário para o parser de datas |
| neg-12 | pt | none | 0 | yes | none, none, none, none, none | explique o que é um gerador em Python |
| neg-13 | pt | none | 0 | yes | none, none, none, none, none | renomeie a variável userId para user_id em utils.py |
| neg-14 | pt | none | 0 | yes | none, none, none, none, none | resuma os últimos três commits |
| neg-15 | pt | none | 0 | yes | none, none, none, none, none | crie um Dockerfile para esta aplicação Flask |
