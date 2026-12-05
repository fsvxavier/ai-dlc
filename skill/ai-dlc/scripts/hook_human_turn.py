#!/usr/bin/env python3
"""Record the person's reply as HUMAN_TURN in the active AI-DLC intent (stdlib only).

Run by a tool's user-prompt hook. Reads the hook's JSON payload from stdin, takes the prompt
text and the working directory, masks credential-like values (rule 6 of SKILL.md), writes the
masked prompt to <intent>/last-reply.md and runs `aidlc.py human-turn` on it. Always exits 0:
with no active intent, an unreadable payload or an empty prompt it does nothing, so a hook can
never block the tool.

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
import re
import sys
from pathlib import Path

REDACTED = "[REDACTED]"

_PRIVATE_KEY_BLOCK = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)
_URL_PASSWORD = re.compile(r"(\b[A-Za-z][A-Za-z0-9+.-]*://[^\s:/@]+:)([^\s@/]+)(?=@)")
_KEY_VALUE = re.compile(
    r"(?i)((?<![A-Za-z0-9])(?:passwords?|passwd|pwd|passphrase|secrets?|tokens?|api[_ -]?keys?|access[_ -]?keys?|"
    r"secret[_ -]?keys?|private[_ -]?keys?|client[_ -]?secrets?|auth[_ -]?tokens?|credentials?)\s*[:=]\s*[\"'`]?)"
    r"([^\s\"'`,;]+)"
)
_KEY_PHRASE = re.compile(
    r"(?i)(\b(?:password|passwd|passphrase|secret|token|api key|access key|private key)\s+is\s+[\"'`]?)"
    r"([^\s\"'`,;!?]+)"
)
_BEARER = re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/=-]{16,}")
_TOKEN_SHAPE = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abposr]-[A-Za-z0-9-]{10,}|"
    r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,})"
)
_ACCOUNT = re.compile(
    r"(?i)(\b(?:card|account|acct|iban|routing)(?:\s+(?:number|no\.?|num))?\s*(?:is\s+|[:=#]\s*|\s+))"
    r"(\d(?:[ -]?\d){5,})(?!\d)"
)
_DIGIT_RUN = re.compile(r"\b\d(?:[ -]?\d){11,18}\b")


def _looks_secret(value: str) -> bool:
    return any(ch.isdigit() for ch in value) or len(value) >= 16


def _luhn_ok(digits: str) -> bool:
    total = 0
    for index, ch in enumerate(reversed(digits)):
        n = int(ch)
        if index % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _card_run(match: re.Match) -> str:
    digits = re.sub(r"\D", "", match.group(0))
    return REDACTED if 13 <= len(digits) <= 19 and _luhn_ok(digits) else match.group(0)


def _phrase(match: re.Match) -> str:
    return match.group(1) + (REDACTED if _looks_secret(match.group(2)) else match.group(2))


def redact(text: str) -> str:
    """Return the text with credential-like values replaced by [REDACTED]; other words stay as typed."""
    text = _PRIVATE_KEY_BLOCK.sub(REDACTED, text)
    text = _URL_PASSWORD.sub(lambda m: m.group(1) + REDACTED, text)
    text = _KEY_VALUE.sub(lambda m: m.group(1) + REDACTED, text)
    text = _KEY_PHRASE.sub(_phrase, text)
    text = _BEARER.sub(lambda m: m.group(1) + REDACTED, text)
    text = _TOKEN_SHAPE.sub(REDACTED, text)
    text = _ACCOUNT.sub(lambda m: m.group(1) + REDACTED, text)
    return _DIGIT_RUN.sub(_card_run, text)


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
        reply.write_bytes(redact(prompt).encode("utf-8"))
        aidlc.main(["human-turn", "--root", str(cwd), "--verbatim-file", str(reply)])
    except BaseException:  # a hook must never fail the tool: SystemExit from aidlc included
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
