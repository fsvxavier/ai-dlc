# AGENTS.md

Guidance for agents working on this repository: the source of the `ai-dlc` skill, its installer and its tests.

## Layout

- `plugins/ai-dlc/`: the marketplace plugin and the single source of everything the tools load. `skills/ai-dlc/` is the skill (`SKILL.md` entry point, `references/` loaded on demand, `scripts/aidlc.py` deterministic helper, `scripts/hook_*.py` hook helpers, `evals/`). `agents/`, `hooks/hooks.json`, `cursor/` and `com.github.copilot/` hold the reviewer agents and hook files that both the plugin and `install.py` use. Manifests: `plugin.json` (Kiro, Copilot, Codex), `.claude-plugin/plugin.json`, `.cursor-plugin/plugin.json`. There is no second copy of any of these files.
- `.claude-plugin/marketplace.json`, `.agents/plugins/marketplace.json`, `.cursor-plugin/marketplace.json`: the marketplace catalogs; keep their version equal to the plugin manifests.
- `install.py`: copies the skill and the per-tool adapters into a project (`--target`) or the home folder (`--user`).
- `adapters/`: what only the installer needs: `adapters/shared/` instruction blocks, and per-tool files the plugin does not carry (Kiro hooks, Codex/OpenCode/Kilo/Kiro reviewer agents), each folder with a README.
- `tests/`: the unittest suite. `tests/test_repo.py` enforces the vocabulary rule below.
- `plugins/ai-dlc/skills/ai-dlc/evals/`: evaluation scenarios, kept with the skill in the repository; `install.py` never copies them into a project. Run output goes to `<temp>/ai-dlc-evals/`, outside the repository.
- `docs/`: design notes.

## Commands

- Run the full suite before committing: `python3 -m unittest discover -s tests -q`.
- Bump `version` in the three plugin manifests and the catalogs together when releasing (`tests/test_plugins.py` checks they agree).
- Run one module while iterating: `python3 -m unittest tests.test_install -q`.
- Preview an install without writing: `python3 install.py --tools codex --target /tmp/scratch --dry-run`.

## Conventions

- Everything in the repository is in English. Protocol keywords and event names are always English. The only exceptions are the translations `README.pt-BR.md`, `README.es-ES.md`, `docs/usage-guide.pt-BR.md` and `docs/usage-guide.es-ES.md`; English stays the source, so update the translations whenever `README.md` or `docs/usage-guide.md` change.
- Scripts are stdlib only, Python 3.9 or newer, and make no network calls. Exit codes: 0 ok, 1 check failed or refused, 2 usage error.
- No vendor names beyond the names of the supported tools. `tests/test_repo.py` holds the blocklist.
- `SKILL.md` stays at 500 lines or fewer. Its frontmatter has only `name` and `description`. Do not use tool-specific syntax in it.
- Tests come first for new behaviour. Tests never touch the real home folder: pass a temporary home.
- Commit messages follow Conventional Commits, for example `feat(install): per-tool adapters and installer`.
