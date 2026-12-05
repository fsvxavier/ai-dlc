# AGENTS.md

Guidance for agents working on this repository: the source of the `ai-dlc` skill, its installer and its tests.

## Layout

- `skill/ai-dlc/`: the skill. `SKILL.md` is the entry point, `references/` holds the detail loaded on demand, `scripts/aidlc.py` is the deterministic helper, and `scripts/hook_*.py` are the optional hook helpers. This is the canonical copy.
- `build_plugins.py`: generates `plugins/` and the marketplace catalogs (`.claude-plugin/`, `.agents/plugins/`, `.cursor-plugin/`) from the skill and the adapters. Never edit those by hand; rerun it after changing `skill/ai-dlc/` or `adapters/`.
- `install.py`: copies the skill and the per-tool adapters into a project (`--target`) or the home folder (`--user`).
- `adapters/`: templates the installer copies. `adapters/shared/` holds the instruction blocks; `adapters/<tool>/` holds hook files and reviewer agents, each with a README.
- `tests/`: the unittest suite. `tests/test_repo.py` enforces the vocabulary rule below.
- `skill/ai-dlc/evals/`: evaluation scenarios, kept with the skill in the repository; `install.py` never copies them into a project. Run output goes to `<temp>/ai-dlc-evals/`, outside the repository.
- `docs/`: design notes.

## Commands

- Run the full suite before committing: `python3 -m unittest discover -s tests -q`.
- Rebuild the marketplace plugins after editing the skill or the adapters: `python3 build_plugins.py` (`tests/test_plugins.py` fails while they are out of sync).
- Run one module while iterating: `python3 -m unittest tests.test_install -q`.
- Preview an install without writing: `python3 install.py --tools codex --target /tmp/scratch --dry-run`.

## Conventions

- Everything in the repository is in English. Protocol keywords and event names are always English.
- Scripts are stdlib only, Python 3.9 or newer, and make no network calls. Exit codes: 0 ok, 1 check failed or refused, 2 usage error.
- No vendor names beyond the names of the supported tools. `tests/test_repo.py` holds the blocklist.
- `SKILL.md` stays at 500 lines or fewer. Its frontmatter has only `name` and `description`. Do not use tool-specific syntax in it.
- Tests come first for new behaviour. Tests never touch the real home folder: pass a temporary home.
- Commit messages follow Conventional Commits, for example `feat(install): per-tool adapters and installer`.
