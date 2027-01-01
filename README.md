# Agent Home

My toolkit for building software with coding agents: how I prepare a machine once, and how every project is born and developed the same way, whichever agent does the work (Claude Code, Codex or another that reads `AGENTS.md`). Each project's repository stays the source of truth for its own code and instructions. My idea and project notes live in a separate private repository.

**[See it as a page →](https://c4rl0s04.github.io/agent-home/)** the architecture as an interactive building, the rule layers, a project's journey and the skill map.

## How a project is born

1. **Shape the idea** with `shape-idea`: a conversation that fills an idea note until it is "Ready to start".
2. **Start the project** with `start-project`: it turns the note into the project's `AGENTS.md`, brief, domain context and first decisions, and sets up CI and OpenSpec, following the [project standard](skills/start-project/references/standard.md).
3. **Build it**, guided by the project's `AGENTS.md` and the skills it names for each moment (interface, backend, tests, review), chosen from the [skill map](docs/skills.md). For complex changes, `orchestrate-change` lets Codex coordinate [isolated OpenCode workers](docs/setup.md#isolated-workers) with distinct implementation and review models.
4. **Keep the reasoning** with [`capture-knowledge`](skills/capture-knowledge/SKILL.md). The lead session updates the matching private note when a decision changes what to do next. [Enable this once per machine](docs/setup.md#private-notes) and [open a scoped notes session](docs/setup.md#project-notes-over-mcp). [Optional Git sync](docs/setup.md#sync-between-machines) refreshes the vault and offers the owner a review before publishing an addition.

## Where each rule lives

| Layer | Holds |
| --- | --- |
| Global [`AGENTS.md`](global/AGENTS.md) | How I work everywhere: language, approvals, merging, safety |
| Project `AGENTS.md` | Project facts and the short workflow: commands, S/M/L sizes, done means, which skill at which moment |
| Project docs (read on demand) | Brief, `CONTEXT.md`, ADRs, decisions, `DESIGN.md`, OpenSpec specs |
| Skills | How to do one kind of task |

## Contents

- [`skills/start-project/`](skills/start-project/SKILL.md), [`skills/shape-idea/`](skills/shape-idea/SKILL.md), [`skills/orchestrate-change/`](skills/orchestrate-change/SKILL.md) and [`skills/capture-knowledge/`](skills/capture-knowledge/SKILL.md) are authored here. The project standard and the project templates live inside `start-project`.
- [`global/AGENTS.md`](global/AGENTS.md): global instructions for every agent.
- [`docs/setup.md`](docs/setup.md): preparing a machine once: global instructions, linked skills, shared skills and their origins, plugins, CLIs and hooks.
- [Code context](docs/setup.md#code-context) explains optional CodeGraph sessions for Codex and OpenCode in complex projects.
- [`docs/skills.md`](docs/skills.md): which skill to use at each moment of the standard.
- [`docs/solo-architecture.md`](docs/solo-architecture.md): which engineering practices the standard adopts for one developer and which it skips, from the [Hardment catalog](references/engineering-capabilities.md) ([inventory](references/capabilities.yaml), [source](references/hardment.md)).
- [`docs/standard-history.md`](docs/standard-history.md): what changed in the standard and what each pilot taught.
- [`scripts/check-skills.py`](scripts/check-skills.py): checks that installed skills, `docs/setup.md`, `docs/skills.md` and `skills/` agree. [`scripts/skill-usage.py`](scripts/skill-usage.py): which skills the agents actually used, from local session logs.
- [`scripts/build-site.py`](scripts/build-site.py) and [`site-src/`](site-src/page.html): build the [public page](https://c4rl0s04.github.io/agent-home/) from these docs; GitHub Pages publishes it on every push to `main`.
- [`tests/engineering/`](tests/engineering/): tests for the scripts and the approved-tests hook (`python3 -m unittest discover tests/engineering`).
- `skills/` (other folders): copies of third-party skills their author removed upstream; see [THIRD_PARTY_NOTICES.md](skills/THIRD_PARTY_NOTICES.md).

Credentials, local agent configuration, plugin caches and session data are never stored here.

## License

[MIT](LICENSE), except the third-party skills and the anatomy kit code listed in [skills/THIRD_PARTY_NOTICES.md](skills/THIRD_PARTY_NOTICES.md).
