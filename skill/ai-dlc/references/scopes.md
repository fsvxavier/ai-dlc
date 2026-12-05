# Scopes

A scope decides which stages of the 33 run. Membership lives in each stage file's `scopes` list. The scope file in `references/scopes/<name>.md` holds the scope's frontmatter (the ceremony keys below) and the reasons for its stage set. Commands in this file run from the project root, as `python3 <skill>/scripts/aidlc.py` (`<skill>` is the folder that holds SKILL.md).

## Choosing a scope

1. Match the request with `python3 <skill>/scripts/aidlc.py scope-match "<request text>"`. A scope the request names explicitly (marked `(named)`) is the person's choice and needs no second confirmation.
2. Show the person the keyword matches and the alternatives, and ask them to choose. Never pick a scope silently.
3. No keyword match, or more than one: the conductor acts as the composer (see "Choosing a scope" in `conductor.md`). It scores the five factors with `aidlc.py ars`, and proposes one scope with its justification. Use the "when to use" list below to check the proposal.
4. Keyword matching only proposes candidates. The person always chooses the scope: naming a stock scope in the request counts as choosing it; a keyword match or a composer proposal does not until the person confirms it.
5. Record the scope when the intent is created: `aidlc.py init --scope <name>`.

`classic` has no keywords. It is the implicit default when the person names no scope.

## Whole-word triggers

- Matching is case-insensitive and works on whole words or phrases, so `debugger` does not match `bug`, and `a quick fix` matches `quick fix`.
- `scope-match` prints one scope name per line, sorted. It exits 0 even when nothing matches.
- The bare word `fix` belongs to `bugfix`. `lean` uses the phrase `quick fix`, so a request with "quick fix" matches both, and the person chooses.

| Scope | Keyword triggers |
|---|---|
| `bugfix` | fix, bug, broken, bugfix |
| `express` | express, lightweight |
| `infra` | infrastructure, deploy, infra |
| `lean` | typo, tweak, one-line, small change, quick fix |
| `mvp` | mvp, minimum viable |
| `poc` | proof of concept, prototype, poc, spike |
| `refactor` | refactor, clean up, simplify |
| `security-patch` | security, CVE, vulnerability, patch |
| `workshop` | workshop, lab, training |
| `classic`, `enterprise`, `feature` | none |

## Ceremony keys

Each scope file sets these keys. The conductor reads them from the scope file. `—` means the scope file omits the key, and the rules under the list below apply.

| Scope | depth | skeleton | existing_code | review_cap | guard_policy | sensors | learnings | summary_confirmation | plan_approval | collaborators |
|---|---|---|---|---|---|---|---|---|---|---|
| `bugfix` | Minimal | off | true | advisory | off | on | off | off | on | off |
| `classic` | Standard | off | — | advisory | off | on | on | off | on | off |
| `enterprise` | Comprehensive | on | — | — | strict | on | on | on | on | on |
| `express` | Minimal | off | — | none | off | off | off | off | off | off |
| `feature` | Standard | on | — | — | off | on | on | on | on | off |
| `infra` | Standard | on | — | — | off | on | on | on | on | off |
| `lean` | Minimal | off | true | off | off | advisory | off | off | on | off |
| `mvp` | Standard | on | — | — | off | on | on | on | on | off |
| `poc` | Minimal | on | — | advisory | off | on | on | on | off | off |
| `refactor` | Minimal | off | true | — | off | on | on | on | on | off |
| `security-patch` | Minimal | off | true | — | off | on | on | on | on | off |
| `workshop` | Standard | on | — | advisory | off | on | on | on | on | off |

What the keys mean:

- `depth`: how much ceremony the stage bodies apply (Minimal, Standard, Comprehensive).
- `skeleton`: whether the walking-skeleton ceremony runs. `bugfix`, `refactor`, `security-patch`, and `express` skip it, since they change a known codebase.
- `existing_code`: whether the scope expects a codebase that already exists, so reverse-engineering applies. An absent `existing_code` means it is detected by workspace-detection.
- `review_cap`: how far reviewers go. `advisory` is one pass whose findings reach the person at the gate. `none` and `off` turn the reviewer pass off.
- `guard_policy`: what happens when an input moves after approval. `off` records and announces the change. `strict` reopens the approval.
- `sensors`: `on` runs the document checks and stops on a finding. `advisory` reports findings without stopping. `off` runs no checks.
- `learnings`, `summary_confirmation`, `collaborators`: `on` or `off`. Collaborators are the support agents that join the lead agent.
- `plan_approval`: `on` asks the person to approve the code plan before code generation (in `lean`, the plan is approved at requirements-analysis instead). `off` shows one line naming the plan and lets the person ask to review it.

An absent `review_cap` means no cap: each stage keeps its own reviewer class (adversarial by default). `off` (lean) means no reviewer pass.

## When to use each scope

- `bugfix`: one specific bug in an existing codebase.
- `classic`: the default, for a project that wants v1-style ceremony through Inception and Construction.
- `enterprise`: regulated work that needs the full audit trail. Every stage runs.
- `express`: the lightest run from requirements to deploy, with no design pass and no reviewers.
- `feature`: a new feature with the full lifecycle at practical depth.
- `infra`: infrastructure or deployment changes. The run starts from the deployment topology.
- `lean`: a small change, such as a typo, a tweak, or a one-line fix. Three gates, no design.
- `mvp`: the core of a product, shipped fast. Operation is skipped.
- `poc`: a spike that answers whether something can work. Throwaway by design.
- `refactor`: restructuring code without changing its behaviour.
- `security-patch`: a CVE or vulnerability that must be fixed and deployed quickly.
- `workshop`: a facilitated group session with mandatory gates and a Minimal test floor.

## Assessment Risk Score (ARS)

The ARS measures how much ceremony a change needs. Score five components, each from 0 to 1, from cited evidence:

| Factor | Meaning |
|---|---|
| `iae` | Intent ambiguity: uncertainty in the meaning, scope, and acceptance criteria |
| `csu` | Codebase structural uncertainty: complexity and coupling of the affected code |
| `ve` | Verification entropy: how weak the evidence for correctness is (tests, coverage, contracts) |
| `r` | Risk: blast radius, such as customer-visible, money, compliance, security, or irreversible change |
| `ua` | Unresolved assumptions: implicit decisions the system would make silently without clarification |

The score is `round(100 × (0.20·iae + 0.30·csu + 0.25·ve + 0.15·r + 0.10·ua))`. Run the script rather than computing it by hand:

```
python3 <skill>/scripts/aidlc.py ars --iae 0.2 --csu 0.3 --ve 0.2 --r 0.1 --ua 0.4
```

It prints the score and the band, for example `24 focused`. It exits 2 when a factor is outside [0, 1].

| Score | Band |
|---|---|
| 0–20 | near-direct |
| 21–40 | focused |
| 41–60 | standard |
| 61–80 | comprehensive |
| 81–100 | full-ceremony |

The band is a hint for which scope to propose. The person still chooses the scope.

## Escalation

A change that grows past its scope (more files, a new behaviour, a design question) may need a scope that executes more stages. The conductor proposes the bigger scope and waits. It never changes the scope without the person's confirmation.

After the person confirms, record the change and update the Scope line in aidlc-state.md:

```
python3 <skill>/scripts/aidlc.py audit SCOPE_CHANGED from=<old-scope> to=<new-scope>
```

## Stage table

`references/stage-table.md` lists the 33 stages against the 12 scopes, with the EXECUTE marks (E) and the counts. It is generated. After a scope or stage file changes, regenerate it with `python3 <skill>/scripts/aidlc.py table --skill-dir <skill> > <skill>/references/stage-table.md` (a maintainer step, run from a checkout of the skill). `table --check` exits 1 when the committed table is out of date.
