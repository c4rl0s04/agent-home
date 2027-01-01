# Agent Home Repository

The owner's toolkit for starting and developing projects: the authored skills, the project standard, the global instructions and how to set up a machine. Each project's own repository stays the source of truth for its code and instructions. `README.md` explains the repository for people; this file is the map for agents.

## Where things are

| Path | Holds | Notes |
| --- | --- | --- |
| `skills/start-project/`, `skills/shape-idea/`, `skills/orchestrate-change/`, `skills/capture-knowledge/` | Skills authored here, linked into `~/.agents/skills/` | The project standard is `skills/start-project/references/standard.md`; templates in `skills/start-project/templates/` |
| `skills/` (other folders) | Copies of third-party skills removed upstream (MIT, `skills/THIRD_PARTY_NOTICES.md`) | Other shared skills are references in `docs/setup.md` |
| `global/AGENTS.md` | Global instructions, linked from `~/.codex/AGENTS.md` | Edits here are live on this machine |
| `docs/setup.md` | One-time machine setup: links, shared skills and origins, plugins, CLIs, MCP, hooks | |
| `docs/skills.md` | Which skill to use at each moment of the standard | `start-project` copies the relevant lines into each project's `AGENTS.md` |
| `docs/solo-architecture.md` | Why the standard adopts or skips each practice | Reference |
| `references/` | The Hardment catalog source, its 348 assessed capabilities and their summary | Research behind the standard; not operational |
| `docs/handoff.md` | Where work on agent-home stopped | Read before continuing it |
| `scripts/skill-usage.py` | Read-only report of skill use from local session logs | Tested by `tests/engineering/test_skill_usage.py` |
| `scripts/check-device.py` | Cross-platform profile and optional integration checks with sanitized JSON | [Device checks](docs/device-checks.md), tested by `tests/engineering/test_check_device.py` |
| `scripts/check-skills.py` | Read-only check that installed skills, `docs/setup.md`, `docs/skills.md` and `skills/` agree | Tested by `tests/engineering/test_check_skills.py` |
| `scripts/build-site.py`, `site-src/` | Builds the public page (`site/index.html`) from the docs and `site-src/page.html`; `.github/workflows/pages.yml` publishes it to GitHub Pages on every push to `main` | Renaming a heading or table the page reads fails the build. The building drawing is `site-src/building.svg`: after changing the number of floors, run `node site-src/building.mjs` (needs the `anatomy` skill) |
| `tests/engineering/` | Tests for the scripts and the `start-project` approved-tests hook | Run with `python3 -m unittest discover tests/engineering` |

`skills/`, `site-src/` and `references/` have their own `AGENTS.md`: read it before working in that folder.

## Rules

- Edit the authored skills and `global/AGENTS.md` here. On a machine set up with `docs/setup.md` they are linked, so there is nothing to sync.
- When installing or removing a skill, update its row in `docs/setup.md` and the map in `docs/skills.md` in the same change, then run `python3 scripts/check-skills.py`.
- A skill named in `docs/skills.md` or a template must be loadable by every agent: in `~/.agents/skills/`, a plugin installed in both agents, or a project skill. Use the skill's `name:`, not its folder name.
- Idea and project notes live in the owner's private notes repository, not here; `shape-idea` and `start-project` read them from there. The idea template is `skills/shape-idea/templates/idea.md`.
- Preserve complete skill directories, including scripts, references, assets and activation metadata. Before changing a skill, inspect its `SKILL.md` and relevant supporting files.
- This repository is public. Before publishing, check the diff for credentials, personal data, machine-specific paths and generated files. Never copy Codex authentication, sessions, plugin caches or the entire `~/.codex/config.toml` into this repository.
- Financial, travel, gift and employer records do not belong here.
