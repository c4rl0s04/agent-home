# Session handoff

Where work on agent-home stopped. Overwrite it when work resumes; history lives in Git.

**Updated:** 2027-01-01 · **State:** The setup checker supports Codex alone or both clients. The [review rehearsal](setup.md#rehearse-a-review) covers a blocking finding, one repair and fresh reviews with scripted replies. The project templates and public guide now distinguish solo work, delegation and private capture. Native device checks remain open.

## Goal agreed with the owner

Agent Home covers machine setup, project creation (`shape-idea` → `start-project`) and shared workflows such as `capture-knowledge`. Each project then stands on its own `AGENTS.md` and docs. Every rule lives in one layer:

| Layer | Holds |
| --- | --- |
| Global `AGENTS.md` | How the owner works everywhere: language, approvals, safety |
| Project `AGENTS.md` | Project facts and the short workflow: commands, S/M/L, done means, which skill at which moment |
| Project docs (read on demand) | Brief, `CONTEXT.md`, ADRs, `docs/decisions.md`, `DESIGN.md`, OpenSpec |
| Skills | How to do one kind of task |

## Done

- Removed the Agent Home 2.0 roadmap, its designs, the contract verifier with its tests, `docs/baseline.md`, the Windows installer and the plugin snapshot.
- `start-project`, `shape-idea`, `orchestrate-change` and `global/AGENTS.md` are linked from the repository on the previously checked Mac. Codex discovery was checked with `codex debug prompt-input`.
- Claude Code now links every shared skill except `code-review`; `floorplan` and `stack-diagram` moved into `~/.agents/skills/`.
- `docs/setup.md` replaces `environment.md`; `docs/skills.md` uses the skills' `name:` and marks the ones Codex runs only when called by name.

- Rules reviewed one by one: each lives in one layer (table in the standard). Owner-approved acceptance tests only for M changes touching critical logic; mutants in one line; no property tests; no AI attribution anywhere (global rule and `~/.claude/settings.json`). The standard's revision log moved to `docs/standard-history.md`.

- Approved-tests cycle: drafts under the approved-tests path stay editable; committing them after the owner's approval makes them approved, and the hook blocks only committed files there. `orchestrate-change` requires those tests before delegating a change that touches critical logic. `docs/solo-architecture.md` no longer lists property tests.

- Split: this repository became the public toolkit with a fresh history; idea and project notes, the history before the split and the private skill copies (`awwwards`, `jury`) moved to the owner's private notes repository. `shape-idea` and `start-project` read notes from there (current folder, or ask). The idea template moved to `skills/shape-idea/templates/idea.md`.

- Folder context: short `AGENTS.md` files in folders with rules of their own, in the standard, the project template (`tests/acceptance/`) and agent-home (`skills/`, `site-src/`, `references/`).

- [Code context](setup.md#code-context) works per checkout. Codex parsed the server config, OpenCode connected and direct MCP queries found known callers in both pilot projects. The lead can add it to a private notes session.

- [Isolated workers](setup.md#isolated-workers) use one scoped text packet per call. Codex owns the worktree and checks. A loopback fixture exercised a rejected patch and correction with real OpenCode under Bubblewrap. Distinct live models, Docker Desktop and interactive approvals remain unverified.

- The [Go pilot](setup.md#opencode-go-pilot) uses a per-conversation relay and distinct writer and critic models. No real account, billing changes or provider calls were needed for the fixture.

## Next

1. Run [device checks](device-checks.md) on macOS, then Windows. Keep separate results for automated fixtures and interactive checks. The published journey and skill map matched the local build after integration.
2. Follow [private notes setup](setup.md#private-notes), run the [live MCP test](setup.md#project-notes-over-mcp) and check the first capture with a disposable copy on each machine. Then try [Git sync](setup.md#sync-between-machines) in both directions.
3. Check CodeGraph on both machines with a known caller and test. Run the [Docker Desktop relay check](setup.md#isolated-workers) on each device. Run the Docker review rehearsal. Once the owner authorizes a live pilot, check billing controls and quota, then verify independent detection and repair on synthetic code before using real project excerpts. Verify the owner gates and solo capture.
4. Re-run `python3 scripts/skill-usage.py --days 30` around 2027-01-17.

## Notes

- The optional approved-tests hook is specific to Claude Code. Check the diff against the approved commit in Codex. The Pages workflow runs after integration. Agent Home has no PR test workflow.
- Windows is not verified: links there need Developer Mode or `mklink /D`.
