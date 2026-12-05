Load when: the reviewer checks one Unit of a per-unit stage, or a Unit checkpoint needs a re-check
# Reviewer pass for one Unit

A per-unit review checks one Unit's artifacts. It follows `references/protocol/reviewer.md`, with the
limits below added.

## What the reviewer reads

- The Unit's own artifacts for the stage, with their paths, and the Unit's questions file.
- The shared inception contracts that pin the boundaries between Units: `inception/domain-design/components.md`,
  `inception/contract-design/contract-summary.md` and `inception/units-generation/unit-of-work.md`. Pass their paths in the review brief.
- For a Construction stage that changes code, the Unit's `code-summary.md`, its `traceability.json`, and the files listed
  under the Unit's `## Files` section. Review those files, not the whole workspace.

## Read scope

The reviewer reads the current Unit only. It does not open another Unit's directory, and it does not search or glob across
sibling Unit paths (a pattern such as `construction/*/` is a read of every sibling). The one exception: when this Unit's
design names an integration point in a sibling Unit's file, the reviewer may open that single file. The brief names it,
and the file is resolved through the shared contracts, not by browsing the sibling's folder.

A claim in the Unit's artifacts about another Unit is checked against the shared contracts. When the contracts do not
settle it, the claim is a finding.

## Validation

Pass the review brief the exact test command recorded in the Unit's `unit-test-instructions.md`. The reviewer runs it and quotes
the result in the review. A command the reviewer cannot run is a finding for the person to weigh. A claim about test
results or a coverage floor with no run behind it is also a finding. Neither is, by itself, a reason for NOT-READY.

## Dispatch

When the host can run a reviewer as a separate sub-agent, dispatch it with the brief above. The brief lists the Unit, the
stage, the reviewer role, the artifacts, the contracts and the test command. Record the request with
`aidlc.py audit REVIEW_REQUESTED stage=<slug> unit=<unit>`, adding `allow=<path>` when the brief names a sibling file (the one
exception above). This skill does not depend on a host hook to keep the read scope; the brief is the limit, so the reviewer
must follow it. Where hooks are installed, the `review-scope` hook refuses other reads of sibling Units until the
`REVIEW_VERDICT` is recorded (`references/hooks.md`). A request from the person to read another Unit does not widen the scope:
say so and keep the review inside the Unit.

## Guard policy at a Unit

The scope's `guard_policy` applies to each Unit separately.

- `off`: a change to a Unit's reviewed artifacts after its review is noted in one line at the Unit's checkpoint,
  and the Unit's approval stands.
- `strict`: a Unit whose reviewed artifacts changed after the review gets one recovery review before its checkpoint. Every
  approval of that Unit gets a fresh review, so a Unit changed again later is checked again.

## Findings and dispositions

Findings and dispositions are recorded as in `references/protocol/reviewer.md`, in the Unit's review file
(`<intent>/reviews/<stage>-<unit>.md`). Record `REVIEW_REQUESTED` and `REVIEW_VERDICT` with `unit=<unit>`.
