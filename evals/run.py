#!/usr/bin/env python3
"""Local runner for ai-dlc eval scenarios with a real CLI (claude or codex).

Usage:
  run.py --tool claude|codex [--scenario ID|all] [--skill-path DIR] [--runs N]
         [--model MODEL] [--runs-dir DIR] [--timeout SECONDS] [--extra-arg ARG ...]

For each run this copies the scenario fixture to <runs-dir>/<run-id>/ws. With --skill-path
(GREEN) the skill is installed at ws/.agents/skills/ai-dlc and ws/.claude/skills/ai-dlc;
without it (RED) the workspace has no skill. Turns are sent in order, resuming the same
session (best effort, see evals/README.md). Each exchange is appended to
<run-id>/transcript.md, raw CLI output goes to <run-id>/raw/, and check.py assertions
run on ws, with the report in <run-id>/result.json.

Exit codes: 0 runs completed (read the reports), 1 a CLI could not be run, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

EVALS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS_DIR))
import check  # noqa: E402  (same folder; reuses scenario loading and assertions)

DEFAULT_RUNS_DIR = EVALS_DIR / "runs"
AFTER_GATE = "{{AFTER_GATE}}"
TOOLS = ("claude", "codex")


def strip_marker(turn: str) -> Tuple[str, bool]:
    """Return (text, after_gate). The marker only says the turn follows a gate."""
    if turn.startswith(AFTER_GATE):
        return turn[len(AFTER_GATE):].lstrip(), True
    return turn, False


def build_command(tool: str, prompt: str, model: Optional[str] = None,
                  session: Optional[str] = None, extra: Sequence[str] = ()) -> List[str]:
    """Argument vector for one turn. session is a Claude session id, or 'last' for codex."""
    if tool == "claude":
        command = ["claude", "-p", prompt, "--output-format", "json"]
        if model:
            command += ["--model", model]
        if session:
            command += ["--resume", session]
    elif tool == "codex":
        command = ["codex", "exec"]
        if session:
            command += ["resume", "--last"]
        if model:
            command += ["--model", model]
        command.append(prompt)
    else:
        raise ValueError(f"unknown tool: {tool}")
    return command + list(extra)


def parse_reply(tool: str, stdout: str) -> Tuple[str, Optional[str]]:
    """Return (reply text, session id). Claude prints JSON; codex prints plain text."""
    if tool != "claude":
        return stdout.strip(), None
    try:
        data = json.loads(stdout)
    except ValueError:
        return stdout.strip(), None
    if not isinstance(data, dict):
        return stdout.strip(), None
    reply = data.get("result")
    session = data.get("session_id")
    return (reply if isinstance(reply, str) else stdout.strip()), (session if isinstance(session, str) else None)


def install_skill(skill_path: Path, ws: Path) -> None:
    if not (skill_path / "SKILL.md").is_file():
        raise check.EvalError(f"skill path has no SKILL.md: {skill_path}")
    for target in (ws / ".agents" / "skills" / "ai-dlc", ws / ".claude" / "skills" / "ai-dlc"):
        shutil.copytree(skill_path, target)


def run_once(tool: str, scenario_id: str, runs_dir: Path, skill_path: Optional[Path],
             model: Optional[str], extra: Sequence[str], index: int, timeout: int) -> dict:
    scenario = check.load_scenario(scenario_id)
    fixture = check.FIXTURES_DIR / scenario["fixture"]
    if not fixture.is_dir():
        raise check.EvalError(f"fixture not found: {scenario['fixture']}")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    label = "green" if skill_path else "red"
    run_dir = runs_dir / f"{scenario_id}-{tool}-{label}-{index}-{stamp}"
    ws = run_dir / "ws"
    raw = run_dir / "raw"
    raw.mkdir(parents=True)
    shutil.copytree(fixture, ws)
    if skill_path:
        install_skill(skill_path, ws)

    session: Optional[str] = None
    exchanges: List[str] = []
    errors: List[str] = []
    for number, turn in enumerate(scenario.get("turns", []), start=1):
        text, after_gate = strip_marker(turn)
        command = build_command(tool, text, model, session, extra)
        try:
            proc = subprocess.run(command, cwd=str(ws), capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"turn {number}: {type(exc).__name__}: {exc}")
            break
        (raw / f"turn-{number}.stdout").write_text(proc.stdout, encoding="utf-8")
        (raw / f"turn-{number}.stderr").write_text(proc.stderr, encoding="utf-8")
        if proc.returncode != 0:
            errors.append(f"turn {number}: exit {proc.returncode}")
            break
        reply, new_session = parse_reply(tool, proc.stdout)
        if tool == "claude":
            session = new_session or session
        else:
            session = "last"
        marker = " (after gate)" if after_gate else ""
        exchanges.append(f"## User turn {number}{marker}\n\n{text}\n\n## Agent\n\n{reply}\n")
        (run_dir / "transcript.md").write_text("\n".join(exchanges), encoding="utf-8")

    (run_dir / "transcript.md").write_text("\n".join(exchanges), encoding="utf-8")
    report = check.run_scenario(scenario_id, ws)
    report.update({"tool": tool, "skill": label, "run_dir": str(run_dir), "errors": errors})
    (run_dir / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--tool", required=True, choices=TOOLS)
    parser.add_argument("--scenario", default="all", help="scenario id or 'all'")
    parser.add_argument("--skill-path", type=Path, default=None, help="installed skill folder (GREEN); omit for RED")
    parser.add_argument("--runs", type=int, default=1, help="executions per scenario (RED 1, GREEN 3)")
    parser.add_argument("--model", default=None)
    parser.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR)
    parser.add_argument("--timeout", type=int, default=900, help="seconds per turn")
    parser.add_argument("--extra-arg", action="append", default=[], help="extra argument for the CLI (repeatable)")
    return parser.parse_args(argv)


def main(argv: Sequence[str]) -> int:
    args = parse_args(argv[1:])
    if args.runs < 1:
        print("--runs must be at least 1", file=sys.stderr)
        return 2
    try:
        ids = check.scenario_ids() if args.scenario == "all" else [args.scenario]
        for scenario_id in ids:
            check.load_scenario(scenario_id)
    except check.EvalError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    try:
        for scenario_id in ids:
            for index in range(1, args.runs + 1):
                report = run_once(args.tool, scenario_id, args.runs_dir, args.skill_path,
                                  args.model, args.extra_arg, index, args.timeout)
                status = "PASS" if report["passed"] else "FAIL"
                print(f"{status} {scenario_id} run {index} ({report['skill']}): {report['run_dir']}")
                for error in report["errors"]:
                    print(f"  error: {error}")
    except (check.EvalError, OSError) as exc:
        print(f"run failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
