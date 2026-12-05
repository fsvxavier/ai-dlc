#!/usr/bin/env python3
"""Record the person's reply as HUMAN_TURN in the active AI-DLC intent (stdlib only).

Run by a tool's user-prompt hook. Reads the hook's JSON payload from stdin, takes the prompt
text and the working directory, writes the prompt to <intent>/last-reply.md and runs
`aidlc.py human-turn` on it. Always exits 0: with no active intent, an unreadable payload or
an empty prompt it does nothing, so a hook can never block the tool.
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
            return 0
        cwd = _root(payload)
        import aidlc  # same folder as this script

        intent = aidlc.resolve_intent(cwd)
        reply = intent / "last-reply.md"
        reply.write_bytes(prompt.encode("utf-8"))
        aidlc.main(["human-turn", "--root", str(cwd), "--verbatim-file", str(reply)])
    except BaseException:  # a hook must never fail the tool: SystemExit from aidlc included
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
