# Session handoff

Where work on agent-home stopped. Overwrite it when work resumes; history lives in Git.

**Updated:** 2026-12-17 · **State:** public toolkit split from the owner's private notes repository.

## Goal agreed with the owner

Agent Home is the source of two things: how a machine is prepared (once) and how a project is born (`shape-idea` → `start-project`). Each project then stands on its own `AGENTS.md` and docs. Every rule lives in one layer:

| Layer | Holds |
| --- | --- |
| Global `AGENTS.md` | How the owner works everywhere: language, approvals, safety |
| Project `AGENTS.md` | Project facts and the short workflow: commands, S/M/L, done means, which skill at which moment |
| Project docs (read on demand) | Brief, `CONTEXT.md`, ADRs, `docs/decisions.md`, `DESIGN.md`, OpenSpec |
| Skills | How to do one kind of task |

## Done

- Removed the Agent Home 2.0 roadmap, its designs, the contract verifier with its tests, `docs/baseline.md`, the Windows installer and the plugin snapshot.
- `start-project`, `shape-idea`, `orchestrate-change` and `global/AGENTS.md` are linked from the repository on this Mac; Codex discovery checked with `codex debug prompt-input`.
- Claude Code now links every shared skill except `code-review`; `floorplan` and `stack-diagram` moved into `~/.agents/skills/`.
- `docs/setup.md` replaces `environment.md`; `docs/skills.md` uses the skills' `name:` and marks the ones Codex runs only when called by name.

- Rules reviewed one by one: each lives in one layer (table in the standard). Global `AGENTS.md` ~350 words, project template ~560. Owner-approved acceptance tests only for M changes touching critical logic; mutants in one line; no property tests; no AI attribution anywhere (global rule and `~/.claude/settings.json`). The standard's revision log moved to `docs/standard-history.md`.

- Approved-tests cycle: drafts under the approved-tests path stay editable; committing them after the owner's approval makes them approved, and the hook blocks only committed files there. `orchestrate-change` requires those tests before delegating a change that touches critical logic. `docs/solo-architecture.md` no longer lists property tests.

- Split: this repository became the public toolkit with a fresh history; idea and project notes, the history before the split and the private skill copies (`awwwards`, `jury`) moved to the owner's private notes repository. `shape-idea` and `start-project` read notes from there (current folder, or ask). The idea template moved to `skills/shape-idea/templates/idea.md`.

- Folder context: short `AGENTS.md` files in folders with rules of their own, in the standard, the project template (`tests/acceptance/`) and agent-home (`skills/`, `site-src/`, `references/`).

## Next

1. Try the new template on the next project or adoption and note what was missing.
2. Give the private notes repository the same folder structure: a root `AGENTS.md` as a map, folders such as `me/`, `ideas/`, `projects/` and `knowledge/`, each with its own short `AGENTS.md`.
3. Describe the local layout (notes repository beside the projects), how a project session reads the notes (`--add-dir`, read-only by default) and when it updates its project note.
4. Re-run `python3 scripts/skill-usage.py --days 30` around 2027-01-17.

## Notes

- The approved-tests hook is not wired into Codex; left out on purpose, together with CI for agent-home and Windows checks, until a project needs them.
- Windows is not verified: links there need Developer Mode or `mklink /D`.
