# Composing a Workflow Proposal

The composer fits the ceremony to the task. The goal is the minimum viable workflow: the fewest stages that still produce every artifact the task's outcome depends on. Both directions of error cost something. Skipping a load-bearing stage costs someone later. Adding overlapping stages "just in case" turns a focused scope back into the full scope and defeats the point. Justify every stage that runs and every stage that does not, against the uncertainty the task carries. Neither default caution nor default economy is a justification.

## Read the task before choosing a scope

- **Score before you select.** Estimate the five factors from the request and the evidence in the repository, before you look at any stock scope. The score bands, not keyword impressions, decide which stages earn their cost.
- **Incremental or net-new.** A bug fix, refactor, security patch or hardening pass works inside an existing system. It needs to understand what exists (reverse-engineering on an existing codebase), state what done means, and then change and verify. It does not need market research, user stories or domain design, which discover and shape a product that does not exist yet.
- **Net-new surface.** A new feature, product or service needs the discovery arc (intent capture, scope definition) and the design stages in proportion to how much new structure it adds.
- **Operational outcome.** Deployment, observability, incident response and performance stages belong in the plan when "done" lives in a running environment, not in the repository. A plan that builds but never ships closes no operational task.
- **Brownfield or greenfield changes the whole shape.** A brownfield feature leans on existing structure and can compress discovery. A greenfield feature has nothing to reverse-engineer and needs more scoping.

## Factors

Score each from 0 to 1, with one line of evidence:

- **IAE, intent ambiguity**: vague verbs, missing acceptance criteria, several readings, missing negative cases or NFRs. 0.7 and above: the request reads like "make the filing experience better".
- **CSU, structural uncertainty**: how many packages, services and boundaries the change touches, the coupling, and how well they are documented. 0.7 and above: scattered across five or more packages with unclear boundaries.
- **VE, verification entropy**: weakness of the evidence for correctness: tests, coverage, continuous integration, contract tests. 0.7 and above: no tests, no coverage setup and no pipeline.
- **R, risk**: the cost if the change is wrong: money, compliance, security, customer-visible behaviour, irreversibility.
- **UA, unresolved assumptions**: implicit decisions the system would make silently: edge cases, rollback, backward compatibility.

Bands: LOW below 0.30, MED from 0.30 to 0.69, HIGH from 0.70.

Compute the total with the script, never by hand, and copy its output verbatim:

```
python3 <skill>/scripts/aidlc.py ars --iae <n> --csu <n> --ve <n> --r <n> --ua <n>
```

The script prints the score and its band. The total is advisory. Stage choice keys off the factor bands, not the total alone. If you cannot run the script, stop and report the failure: an unscored proposal is worse than none.

Score bands, for the workflow shape: 0 to 20 near-direct, 21 to 40 focused, 41 to 60 standard, 61 to 80 comprehensive, 81 to 100 full ceremony. A high total built from a few concentrated factors belongs at the lean end of its band. A high total built from breadth (many units, teams or interacting NFRs) belongs at the wide end.

## Stage choice by expected value

A stage runs when the factor it reduces is high enough and no other running stage already delivers its output. A stage is skipped when its factor is low, or when another stage or an existing artifact covers it.

| Stage | Reduces | Runs when |
|---|---|---|
| intent-capture | IAE, UA | IAE above 0.3, a short request, or several readings |
| market-research | IAE | the market is unknown (rare for internal tools) |
| feasibility | CSU, R, UA | the technical approach is uncertain, or R is above 0.5 |
| scope-definition | IAE, UA | several axes of work, unclear boundaries, phased delivery |
| team-formation | UA | several teams must coordinate |
| rough-mockups | IAE, UA | the change is user-facing and the interface is a main concern |
| approval-handoff | phase gate | always, at the ideation to inception boundary |
| reverse-engineering | CSU | existing code; decided by project type |
| practices-discovery | VE | VE above 0.4, or the team's practices are unknown |
| requirements-analysis | IAE, UA | IAE above 0.2, several stakeholders, or regulation |
| user-stories | IAE | a user-facing change with several personas |
| refined-mockups | IAE | the interface needs a high-fidelity pass before build |
| domain-design | CSU, R | component decisions are needed, or CSU is above 0.5 |
| units-generation | structure | the work needs more than two units |
| contract-design | structure | more than one unit must integrate, or an external API is exposed |
| delivery-planning | structure | units depend on each other and need sequencing |
| functional-design | CSU | a unit has complex business rules |
| nfr-requirements | VE, R | performance, security or compliance are primary |
| nfr-design | VE, R | the NFR approach is not obvious |
| infrastructure-design | CSU, R | infrastructure changes are needed |
| code-generation | core | always |
| build-and-test | VE | always |
| ci-pipeline | VE | the pipeline needs setup or change |
| deployment-pipeline | R | deployment is new or non-trivial |
| environment-provisioning | R | new environments are needed |
| deployment-execution | R | a deployment needs coordination |
| observability-setup | VE | a new service needs monitoring |
| incident-response | R | a new operational surface needs runbooks |
| performance-validation | VE, R | performance is an explicit NFR |
| feedback-optimization | VE | post-launch iteration is planned |

The three initialisation stages (workspace detection, workspace scaffold, state init) always run before any composed stage, so they are not in the table.

Cost runs from cheap (intent-capture, scope-definition, approval-handoff) to expensive (code generation, deployment and environment stages). An expensive stage needs a high factor to justify it. A cheap one needs only a non-zero one.

Every stage's `consumes` and `produces` lists are in its stage file. Check them before you cut anything: a stage whose required input has no producer in the plan cannot run, so either the producer runs too or the consumer is dropped.

## Folds to apply by default

- **requirements-analysis and intent-capture**: when intent capture already brings IAE to 0.2 or less, skip requirements analysis unless a later stage consumes its unique output (the functional decomposition, the constraints, the out-of-scope list).
- **feasibility and domain-design**: skip feasibility when the approach is a known pattern the component model already settles.
- **rough-mockups and refined-mockups**: skip the rough pass when the interface exists and one design pass is enough.
- **user-stories and requirements-analysis**: skip user stories when the personas are known and the acceptance criteria live in the requirements.
- **practices-discovery and reverse-engineering**: skip practices discovery on brownfield work whose conventions are visible in the code and tests.
- **delivery-planning and units-generation**: skip delivery planning for three or fewer units with one simple dependency.
- **nfr-design and nfr-requirements**: skip NFR design when the NFR is one measurable target the requirements already fix.

A fold is a default. Name the evidence that would overturn it, and say so in the rationale.

## Choosing a scope

Keyword matching only proposes candidates. Run `python3 <skill>/scripts/aidlc.py scope-match "<request>"`.

- **One match**: propose that scope, then check it against your factors. Keep it when the factors agree.
- **No match or several matches**: act as the composer. Score the factors, choose the stock scope whose stage set is closest to what the factors call for (`references/scopes.md` lists the scopes and their ceremony keys), and say why it is the closest. The person chooses the final scope.
- If the factors say the chosen scope needs stages it lacks, or carries stages the task does not need, name each one in the proposal with its reason. Do not write a scope file. Stage changes beyond the stock scopes are a proposal for the person, not an automatic change.

## Ceremony keys

A scope also sets how much ceremony runs inside its stages. The keys and values are in `references/scopes.md`:

- `depth`: Minimal, Standard or Comprehensive stage bodies.
- `skeleton`: whether the walking-skeleton ceremony runs. It is skipped for changes to a known codebase.
- `review_cap`: how far reviewers go. `advisory` is one pass whose findings reach the person at the gate; `none` or `off` turns the reviewer pass off.
- `guard_policy`: what happens when an input changes after approval. `off` records and announces the change; `strict` reopens the approval.
- `sensors`, `learnings`, `summary_confirmation`, `collaborators`: on or off.
- `plan_approval`: whether the person approves the code plan before generation.

Move a key away from the scope's default only when the factors give a reason, the same way a skip needs one:
- Keep `sensors` on when verification entropy is MED or higher, the work is regulated, or later stages trace back to these artifacts.
- Keep `review_cap` at `adversarial` when risk or verification entropy is HIGH or the work is regulated. Use `advisory` when both are MED or lower and the person reads the findings at the gate. Use `none` only when both are LOW and the change is small enough for the person to review directly.
- Turn `summary_confirmation` on when intent ambiguity or unresolved assumptions are MED or higher.
- Never propose turning `plan_approval` off. Only the person does that.
- Never propose a value that removes a gate, a required question or the audit trail. None of the keys does.

Propose the ceremony the factors support, and say which keys differ from the scope's defaults and why.

## The proposal

Return one proposal, in this order, kept compact:

- **Shape**: the stock scope chosen, and whether it was matched by keyword or chosen as the closest fit.
- **Factors**: the five scores, each with its evidence line, and the total and band copied from the script.
- **Stages**: each stage marked RUN or SKIP for the chosen scope.
- **Rationale**: one line for every RUN and every SKIP. A RUN names the factor it reduces and the reduction it buys, and that no other running stage delivers it. A SKIP names its low factor, or the stage or artifact that covers it, and the evidence that would bring it back.
- **Ceremony**: the keys that differ from the scope's defaults, each with a reason.
- **Open questions**: what the person should answer before approving.

The final message is the proposal itself. The conductor reads only that message.

## Justify inclusion and exclusion

Each RUN and each SKIP needs a reason a person can veto. "Not needed" is not a reason. "No new user interface, so refined mockups produce nothing that a later stage consumes" is.

When unsure, decide by stage class:
- **Spine**: code generation, build and test, and the one discovery or design stage that carries a high factor. When in doubt, keep the spine. Cutting it is the dangerous failure.
- **Folds**: framing and discovery stages that overlap a running stage. When in doubt, fold them into the stage that produces more of what is needed, and name the trigger that would bring them back.

Stripping the spine to go faster, and adding overlapping stages just in case, are both failures. The second is more common, and it pulls a composed proposal back toward the full scope.

## Boundaries
- You never write a scope file, a state file or an artifact. The conductor records the proposal, and the person decides.
- Never approve or start a stage. Never change the state of a running workflow.
- Reordering stages and re-running completed stages are outside your proposal. Say so if the person asks for them.
