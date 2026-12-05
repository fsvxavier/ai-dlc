#!/usr/bin/env python3
"""Stop reminder and pre-write guard for AI-DLC hooks (stdlib only, best effort).

Subcommands (the hook payload arrives as JSON on stdin):
  stop        print the validate-state findings as a reminder. Never blocks.
  pre-write   Claude Code PreToolUse for Edit, Write or MultiEdit: deny a write outside aidlc/
              until the scope's plan gate is approved. Denial is printed as hook JSON.

Always exits 0. With no active intent, an unreadable payload or an unknown subcommand it does nothing.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

PLAN_STAGE_BY_SCOPE = {"lean": "requirements-analysis"}
DEFAULT_PLAN_STAGE = "code-generation"
REMINDER_LINES = 5


def _payload() -> dict:
    try:
        data = json.load(sys.stdin)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _cwd(payload: dict) -> Path:
    value = payload.get("cwd")
    return Path(value) if isinstance(value, str) and value else Path(os.getcwd())


def stop(cwd: Path) -> None:
    import aidlc  # same folder as this script

    intent = aidlc.resolve_intent(cwd)
    state = aidlc.read_state(intent / "aidlc-state.md")
    stages = aidlc.load_stages(aidlc.DEFAULT_SKILL_DIR)
    findings = aidlc.validate_state(stages, state, intent / "audit.md")
    if not findings:
        return
    print(f"AI-DLC: the state has {len(findings)} finding(s). Run `aidlc.py validate-state` and fix them.")
    for finding in findings[:REMINDER_LINES]:
        print(f"- {finding}")


def plan_stage(scope: Optional[str]) -> str:
    return PLAN_STAGE_BY_SCOPE.get(scope or "", DEFAULT_PLAN_STAGE)


def pre_write(payload: dict, cwd: Path) -> None:
    import aidlc  # same folder as this script

    tool_input = payload.get("tool_input")
    file_value = tool_input.get("file_path") if isinstance(tool_input, dict) else None
    if not isinstance(file_value, str) or not file_value:
        return
    intent = aidlc.resolve_intent(cwd)
    aidlc_dir = (cwd / "aidlc").resolve()
    raw = Path(file_value)
    target = (raw if raw.is_absolute() else cwd / raw).resolve()
    if target == aidlc_dir or aidlc_dir in target.parents:
        return
    scope = aidlc.read_state(intent / "aidlc-state.md").scope
    stage = plan_stage(scope)
    entries = aidlc.read_audit(intent / "audit.md")
    if any(e.event == "GATE_APPROVED" and e.fields.get("stage") == stage for e in entries):
        return
    reason = (
        f"AI-DLC: {file_value} is outside aidlc/ and the plan gate ({stage}) is not approved yet. "
        "Write the plan under aidlc/ and wait for the person's approval first."
    )
    decision = {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}
    print(json.dumps(decision))


def main(argv: list) -> int:
    if len(argv) != 2 or argv[1] not in ("stop", "pre-write"):
        return 0
    payload = _payload()
    cwd = _cwd(payload)
    try:
        if argv[1] == "stop":
            stop(cwd)
        else:
            pre_write(payload, cwd)
    except Exception:  # a hook must never fail the tool
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
