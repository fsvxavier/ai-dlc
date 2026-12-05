"""Redaction (aidlc.redact, used by plugins/ai-dlc/skills/ai-dlc/scripts/hook_human_turn.py): secrets are masked before the reply is recorded."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests._load import load_aidlc

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "scripts"
HOOK = SCRIPTS / "hook_human_turn.py"
AIDLC = SCRIPTS / "aidlc.py"

# The masking lives in aidlc.py (one implementation, shared by the hook and human-turn).
redact = load_aidlc().redact


class RedactValues(unittest.TestCase):
    def assertMasked(self, text, secret):
        out = redact(text)
        self.assertNotIn(secret, out)
        self.assertIn("[REDACTED]", out)

    def test_key_value_assignments_keep_the_key(self):
        self.assertEqual(redact("use password=hunter2 for the db"), "use password=[REDACTED] for the db")
        self.assertEqual(redact("api_key: abc123def"), "api_key: [REDACTED]")
        self.assertEqual(redact('set TOKEN="tok-test-9f3a-hardcoded" now'), 'set TOKEN="[REDACTED]" now')
        self.assertEqual(redact("client_secret = s3cr3t-value"), "client_secret = [REDACTED]")

    def test_underscore_joined_secret_names_are_masked(self):
        self.assertEqual(redact("API_TOKEN = 'tok-test-9f3a-hardcoded'"), "API_TOKEN = '[REDACTED]'")
        self.assertEqual(redact("SECRET_KEY=abc123xyz"), "SECRET_KEY=[REDACTED]")
        self.assertEqual(redact("db_password: hunter2"), "db_password: [REDACTED]")
        self.assertEqual(redact("DB_PASSWORD=hunter2 for the job"), "DB_PASSWORD=[REDACTED] for the job")
        self.assertEqual(redact("client_secret_key = s3cr3t-value"), "client_secret_key = [REDACTED]")

    def test_ordinary_words_with_token_or_secret_in_them_are_kept(self):
        self.assertEqual(redact("my_token_count: 5"), "my_token_count: 5")
        self.assertEqual(redact("tokenizer = fast"), "tokenizer = fast")
        self.assertEqual(redact("xpassword: is not a key here"), "xpassword: is not a key here")

    def test_password_phrase_with_secret_looking_value(self):
        self.assertEqual(redact("my password is hunter2"), "my password is [REDACTED]")
        self.assertEqual(redact("the token is correcthorsebatterystaple"), "the token is [REDACTED]")

    def test_password_phrase_with_ordinary_word_is_kept(self):
        self.assertEqual(redact("the password is required before we start"),
                         "the password is required before we start")
        self.assertEqual(redact("the token is expired"), "the token is expired")

    def test_bearer_token(self):
        self.assertEqual(redact("call it with Bearer abcdefghijklmnop1234"), "call it with Bearer [REDACTED]")

    def test_url_password(self):
        self.assertEqual(redact("connect to postgres://app:p4ssw0rd@db.local/prod"),
                         "connect to postgres://app:[REDACTED]@db.local/prod")

    def test_provider_style_key_prefixes(self):
        self.assertMasked("key ghp_abcdefghijklmnopqrstuvwxyz0123", "ghp_abcdefghijklmnopqrstuvwxyz0123")
        self.assertMasked("slack xoxb-1234567890-abcdefghij", "xoxb-1234567890-abcdefghij")
        self.assertMasked("id AKIAABCDEFGHIJKLMNOP here", "AKIAABCDEFGHIJKLMNOP")

    def test_private_key_block(self):
        block = "-----BEGIN RSA PRIVATE KEY-----\nMIIEow\nabc\n-----END RSA PRIVATE KEY-----"
        self.assertEqual(redact(f"here {block} end"), "here [REDACTED] end")

    def test_account_number_after_keyword(self):
        self.assertEqual(redact("put account 4242-7788-0000 in the notes"),
                         "put account [REDACTED] in the notes")
        self.assertEqual(redact("account number: 12345678"), "account number: [REDACTED]")

    def test_card_number_passing_luhn_is_masked(self):
        self.assertEqual(redact("card 4111 1111 1111 1111 expires"), "card [REDACTED] expires")
        self.assertEqual(redact("pay with 4111111111111111"), "pay with [REDACTED]")

    def test_digit_run_failing_luhn_is_kept(self):
        self.assertEqual(redact("build 1234567890123 failed"), "build 1234567890123 failed")

    def test_ordinary_text_is_unchanged(self):
        text = "Approve and continue.\nPlease keep the tasks API in 2026, use 3 retries.\nLine two: ok."
        self.assertEqual(redact(text), text)

    def test_line_endings_and_empty_text_are_kept(self):
        self.assertEqual(redact("a\r\nb"), "a\r\nb")
        self.assertEqual(redact(""), "")

    def test_redaction_is_idempotent(self):
        once = redact("password=hunter2 and card 4111111111111111")
        self.assertEqual(redact(once), once)


class HookRecordsRedactedText(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        self.env = env
        init = subprocess.run(
            [sys.executable, str(AIDLC), "init", "--label", "Login", "--scope", "feature", "--root", str(self.root)],
            capture_output=True, env=env)
        self.assertEqual(init.returncode, 0, init.stderr)

    def tearDown(self):
        self._tmp.cleanup()

    def test_audit_and_last_reply_hold_no_secret(self):
        prompt = "Approve and continue. Use password=hunter2 and card 4111 1111 1111 1111."
        result = subprocess.run(
            [sys.executable, str(HOOK)], input=json.dumps({"cwd": str(self.root), "prompt": prompt}).encode(),
            capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        audits = list(self.root.rglob("audit.md"))
        self.assertEqual(len(audits), 1)
        audit = audits[0].read_text(encoding="utf-8")
        reply = audits[0].parent / "last-reply.md"
        for text in (audit, reply.read_text(encoding="utf-8")):
            self.assertNotIn("hunter2", text)
            self.assertNotIn("4111 1111 1111 1111", text)
            self.assertIn("Approve and continue.", text)
            self.assertIn("[REDACTED]", text)


if __name__ == "__main__":
    unittest.main()
