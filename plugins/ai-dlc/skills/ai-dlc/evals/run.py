#!/usr/bin/env python3
"""Local runner for ai-dlc eval scenarios with a real CLI (claude or codex).

Usage:
  run.py --tool claude|codex [--scenario ID|all] [--skill-path DIR] [--runs N]
         [--model MODEL] [--runs-dir DIR] [--timeout SECONDS] [--extra-arg=ARG ...]

For each run this copies the scenario fixture to <runs-dir>/<run-id>/ws. Run folders default to
the system temp folder (ai-dlc-evals/), never the repository. With --skill-path (GREEN) the skill
is installed at ws/.agents/skills/ai-dlc and ws/.claude/skills/ai-dlc; without it (RED) the
workspace has no skill, and a RED run that mentions the skill is reported CONTAMINATED.

Turns are sent in order, resuming the same session (best effort, see plugins/ai-dlc/skills/ai-dlc/evals/README.md). A turn
marked {{AFTER_GATE}} or {{AFTER_QUESTIONS}} is sent only when its condition holds; otherwise the
run records turn-skipped and stops, and the scenario fails. A turn marked {{IF_QUESTIONS}} is optional:
it is sent only when a questions file has an empty [Answer]:, otherwise the transcript gets
"(skipped)" for that turn and the run goes on. Each exchange is appended to
<run-id>/transcript.md, raw CLI output goes to <run-id>/raw/, and check.py assertions run on ws,
with the report in <run-id>/result.json.

Exit codes: 0 runs completed (read the reports), 1 a CLI could not be run, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

EVALS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS_DIR))
import check  # noqa: E402  (same folder; reuses scenario loading and assertions)

DEFAULT_RUNS_DIR = Path(tempfile.gettempdir()) / "ai-dlc-evals"
TOOLS = ("claude", "codex")
# Turn markers and the condition each one waits for (see check.gate_pending, check.questions_pending).
# {{IF_QUESTIONS}} is optional: when its condition fails the turn is recorded as (skipped) and the run goes on.
MARKERS = {"{{AFTER_GATE}}": "gate", "{{AFTER_QUESTIONS}}": "questions", "{{IF_QUESTIONS}}": "if_questions"}
# Write access for unattended runs, per CLI. Flags verified against the installed CLI on the runner's machine.
PERMISSION_ARGS = {"claude": ["--permission-mode", "acceptEdits"], "codex": ["--full-auto"]}
# Text that proves a RED run saw the skill (its folder or its entry file).
CONTAMINATION_MARKERS = ("plugins/ai-dlc/skills/ai-dlc", "SKILL.md")


def strip_marker(turn: str) -> Tuple[str, Optional[str]]:
    """Return (text, condition). The marker names the condition the turn waits for; None if no marker."""
    for marker, condition in MARKERS.items():
        if turn.startswith(marker):
            return turn[len(marker):].lstrip(), condition
    return turn, None


def condition_met(condition: Optional[str], ws: Path) -> bool:
    if condition == "gate":
        return check.gate_pending(ws)
    if condition in ("questions", "if_questions"):
        return check.questions_pending(ws)
    return True


def build_command(tool: str, prompt: str, model: Optional[str] = None,
                  session: Optional[str] = None, extra: Sequence[str] = ()) -> List[str]:
    """Argument vector for one turn. session is a Claude session id, or 'last' for codex."""
    if tool == "claude":
        command = ["claude", "-p", prompt, "--output-format", "json", *PERMISSION_ARGS["claude"]]
        if model:
            command += ["--model", model]
        if session:
            command += ["--resume", session]
    elif tool == "codex":
        command = ["codex", "exec", *PERMISSION_ARGS["codex"]]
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


def find_contamination(run_dir: Path) -> List[str]:
    """Mentions of the skill in what a RED run produced (transcript, commands, raw CLI output)."""
    paths = [run_dir / "transcript.md", run_dir / "commands.log", *sorted((run_dir / "raw").glob("*"))]
    hits = []
    for path in paths:
        if path.is_file():
            text = path.read_text(encoding="utf-8", errors="replace")
            hits += [f"{path.name} mentions {needle}" for needle in CONTAMINATION_MARKERS if needle in text]
    return hits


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

    transcript = run_dir / "transcript.md"
    session: Optional[str] = None
    exchanges: List[str] = []
    errors: List[str] = []
    for number, turn in enumerate(scenario.get("turns", []), start=1):
        text, condition = strip_marker(turn)
        if condition and not condition_met(condition, ws):
            if condition == "if_questions":
                exchanges.append(f"## User turn {number}\n{check.SKIPPED_TURN}\n\n## Agent\n{check.SKIPPED_TURN}\n")
                transcript.write_text("\n".join(exchanges), encoding="utf-8")
                continue
            errors.append(f"turn {number}: turn-skipped ({condition} condition not met after the previous turn)")
            break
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
        marker = f" ({condition})" if condition else ""
        exchanges.append(f"## User turn {number}{marker}\n\n{text}\n\n## Agent\n\n{reply}\n")
        transcript.write_text("\n".join(exchanges), encoding="utf-8")

    transcript.write_text("\n".join(exchanges), encoding="utf-8")
    report = check.run_scenario(scenario_id, ws)
    contaminated = find_contamination(run_dir) if label == "red" else []
    if errors:
        report["passed"] = False
    report.update({"tool": tool, "skill": label, "run_dir": str(run_dir), "errors": errors,
                   "contaminated": contaminated})
    (run_dir / "result.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def status_of(report: dict) -> str:
    if report["contaminated"]:
        return "CONTAMINATED"
    return "PASS" if report["passed"] else "FAIL"


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--tool", required=True, choices=TOOLS)
    parser.add_argument("--scenario", default="all", help="scenario id or 'all'")
    parser.add_argument("--skill-path", type=Path, default=None, help="installed skill folder (GREEN); omit for RED")
    parser.add_argument("--runs", type=int, default=1, help="executions per scenario (RED 1, GREEN 3)")
    parser.add_argument("--model", default=None)
    parser.add_argument("--runs-dir", type=Path, default=DEFAULT_RUNS_DIR,
                        help="run folders (default: the system temp folder, outside the repository)")
    parser.add_argument("--timeout", type=int, default=900, help="seconds per turn")
    parser.add_argument(
        "--extra-arg", action="append", default=[],
        help="one extra CLI argument, repeatable. Write it as --extra-arg=--flag so the leading dashes "
             "are not read as runner options; a flag with a value needs two entries: "
             "--extra-arg=--add-dir --extra-arg=/some/dir",
    )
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
    print(f"run folders: {args.runs_dir}")
    try:
        for scenario_id in ids:
            for index in range(1, args.runs + 1):
                report = run_once(args.tool, scenario_id, args.runs_dir, args.skill_path,
                                  args.model, args.extra_arg, index, args.timeout)
                print(f"{status_of(report)} {scenario_id} run {index} ({report['skill']}): {report['run_dir']}")
                for error in report["errors"]:
                    print(f"  error: {error}")
                for hit in report["contaminated"]:
                    print(f"  contaminated: {hit}; a RED run must not see the skill, rerun it")
    except (check.EvalError, OSError) as exc:
        print(f"run failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
