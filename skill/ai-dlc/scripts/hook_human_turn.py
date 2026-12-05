#!/usr/bin/env python3
"""Record the person's reply as HUMAN_TURN in the active AI-DLC intent (stdlib only).

Run by a tool's user-prompt hook. Reads the hook's JSON payload from stdin, takes the prompt
text (the payload's `prompt`, else the USER_PROMPT environment variable) and the working directory, masks credential-like values with `aidlc.redact` (rule 6 of SKILL.md),
writes the masked prompt to <intent>/last-reply.md and runs `aidlc.py human-turn` on it. Always exits 0:
with no active intent, an unreadable payload or an empty prompt it does nothing, so a hook can
never block the tool. A `- human-turn: off` line under `## Hooks` in aidlc-state.md turns it off.

Masking is conservative. It replaces only the secret part with `[REDACTED]` and keeps the words
around it: the value of an explicit `password=`, `token:`, `api_key=` style assignment, the value
after "password is" when it looks like a secret (has a digit or is 16+ characters), a Bearer
token, the password in a URL, a key block, a provider-style key prefix, an account or card number
after its keyword, and a 13-19 digit run that passes the Luhn check. It cannot find every secret:
a bare random string with no keyword or known shape is written as typed.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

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


def main() -> int:
    try:
        payload = _payload()
        prompt = payload.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            prompt = os.environ.get("USER_PROMPT")  # Kiro passes the prompt in the environment
        if not isinstance(prompt, str) or not prompt.strip():
            return 0
        cwd = _root(payload)
        import aidlc  # same folder as this script

        intent = aidlc.resolve_intent(cwd)
        from hook_guard import guard_enabled  # same folder as this script

        if not guard_enabled(intent, "human-turn"):
            return 0
        reply = intent / "last-reply.md"
        reply.write_bytes(aidlc.redact(prompt).encode("utf-8"))
        # --allow-repeat: the host sends each real prompt once, so a repeat of the last words is a new message.
        aidlc.main(["human-turn", "--root", str(cwd), "--verbatim-file", str(reply), "--allow-repeat"])
    except BaseException:  # a hook must never fail the tool: SystemExit from aidlc included
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
