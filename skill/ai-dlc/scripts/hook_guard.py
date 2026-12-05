#!/usr/bin/env python3
"""Stop reminder and pre-write guard for AI-DLC hooks (stdlib only, best effort).

Subcommands (the hook payload arrives as JSON on stdin):
  stop        Claude Code: print the validate-state findings as a systemMessage (JSON). Never blocks.
  pre-write   Claude Code PreToolUse for Edit, Write or MultiEdit: deny a write outside aidlc/
              until the plan is approved. The denial is hook JSON on stdout with exit 0.

The project root is $CLAUDE_PROJECT_DIR when set, else the payload's cwd (best effort).
Always exits 0, whatever happens: with no active intent, an unreadable payload, an unknown
subcommand or an error inside aidlc, it does nothing. Only the deny JSON is a decision.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Iterable, List, Optional

REMINDER_LINES = 5
PLAN_APPROVAL_OFF = "off"
LEAN_SCOPE = "lean"


def _payload() -> dict:
    try:
        data = json.load(sys.stdin)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _root(payload: dict) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    value = payload.get("cwd")
    return Path(value) if isinstance(value, str) and value else Path(os.getcwd())


def stop(root: Path) -> None:
    import aidlc  # same folder as this script

    intent = aidlc.resolve_intent(root)
    state = aidlc.read_state(intent / "aidlc-state.md")
    stages = aidlc.load_stages(aidlc.DEFAULT_SKILL_DIR)
    findings = aidlc.validate_state(stages, state, intent / "audit.md")
    if not findings:
        return
    lines = [f"AI-DLC: the state has {len(findings)} finding(s). Run `aidlc.py validate-state` and fix them."]
    lines += [f"- {finding}" for finding in findings[:REMINDER_LINES]]
    print(json.dumps({"systemMessage": "\n".join(lines)}))


def _recorded(entries: Iterable, event: str, **wanted: str) -> bool:
    return any(
        entry.event == event and all(entry.fields.get(key) == value for key, value in wanted.items())
        for entry in entries
    )


def _plan_approval(skill_dir: Path, scope: str) -> Optional[str]:
    """The scope file's plan_approval value ('on' or 'off'), or None when it cannot be read."""
    from aidlc import parse_frontmatter  # same folder as this script

    path = Path(skill_dir) / "references" / "scopes" / f"{scope}.md"
    value = parse_frontmatter(path.read_text(encoding="utf-8")).get("plan_approval")
    return None if value is None else str(value)


def plan_gate_open(scope: Optional[str], entries: list, skill_dir: Path) -> bool:
    """True once writes outside aidlc/ are allowed. Any one of these opens the gate:

    - the plan-approval question was answered `approve` (any Unit of code-generation);
    - code-generation's gate was approved;
    - the scope has plan_approval off and code-generation has started (the plan is shown at the gate);
    - scope lean and the requirements-analysis gate was approved (lean has no plan question).
    """
    if _recorded(entries, "DECISION_RECORDED", stage="code-generation",
                 question_kind="plan-approval", decision="approve"):
        return True
    if _recorded(entries, "GATE_APPROVED", stage="code-generation"):
        return True
    if scope and _plan_approval(skill_dir, scope) == PLAN_APPROVAL_OFF and \
            _recorded(entries, "STAGE_STARTED", stage="code-generation"):
        return True
    if scope == LEAN_SCOPE and _recorded(entries, "GATE_APPROVED", stage="requirements-analysis"):
        return True
    return False


def pre_write(payload: dict, root: Path) -> None:
    import aidlc  # same folder as this script

    tool_input = payload.get("tool_input")
    file_value = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(file_value, str) or not file_value:
        return
    intent = aidlc.resolve_intent(root)
    aidlc_dir = (root / "aidlc").resolve()
    raw = Path(file_value)
    target = (raw if raw.is_absolute() else root / raw).resolve()
    if target == aidlc_dir or aidlc_dir in target.parents:
        return
    scope = aidlc.read_state(intent / "aidlc-state.md").scope
    entries = aidlc.read_audit(intent / "audit.md")
    if plan_gate_open(scope, entries, aidlc.DEFAULT_SKILL_DIR):
        return
    reason = (
        f"AI-DLC: {file_value} is outside aidlc/ and the plan is not approved yet. "
        "Write the plan under aidlc/ and wait for the person's approval first."
    )
    decision = {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}
    print(json.dumps(decision))


def main(argv: List[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("stop", "pre-write"):
        return 0
    try:
        payload = _payload()
        root = _root(payload)
        if argv[1] == "stop":
            stop(root)
        else:
            pre_write(payload, root)
    except BaseException:  # a hook must never fail the tool: SystemExit from aidlc included
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
