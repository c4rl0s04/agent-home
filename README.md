# Agent Home

I use Codex to plan changes, run checks and review what goes into each project. Most work stays in one session. For complex changes I can bring in isolated OpenCode workers to propose patches and review them independently. The project keeps its own rules and tests. Private notes live separately.

**[See it as a page →](https://c4rl0s04.github.io/agent-home/)** the architecture as an interactive building, the rule layers, a project's journey and the skill map.

## How a project is born

1. **Define the first useful version.** Start from the project brief or use [`shape-idea`](skills/shape-idea/SKILL.md) to work through the open questions.
2. **Set up the repository.** [`start-project`](skills/start-project/SKILL.md) records the commands, domain rules and checks. It adds OpenSpec for behavior changes. Start with [Codex](docs/setup.md) and add Claude Code only if the project uses it.
3. **Choose the scope.** Follow the [project standard](skills/start-project/references/standard.md) and [skill map](docs/skills.md). For cross-module work, [CodeGraph](docs/setup.md#code-context) can help trace callers. Check the source and tests before relying on the result.
4. **Keep the reasoning.** Record decisions in the project. For a lasting lesson, the lead can use [`capture-knowledge`](skills/capture-knowledge/SKILL.md) in a [separate solo session](docs/setup.md#project-notes-over-mcp). [Optional Git sync](docs/setup.md#sync-between-machines) lets the owner review additions before publishing.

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
- [Verify a Mac or Windows PC](docs/device-checks.md) with `scripts/check-device.py`. Check the local profile first and run disposable integration tests when ready.
- [`scripts/check-skills.py`](scripts/check-skills.py): checks shared skills and Codex links, with [optional Claude checks](docs/setup.md#check). [`scripts/skill-usage.py`](scripts/skill-usage.py): which skills the agents actually used, from local session logs.
- [`scripts/build-site.py`](scripts/build-site.py) and [`site-src/`](site-src/page.html): build the [public page](https://c4rl0s04.github.io/agent-home/) from these docs; GitHub Pages publishes it on every push to `main`.
- [`tests/engineering/`](tests/engineering/): tests for the scripts and the approved-tests hook (`python3 -m unittest discover tests/engineering`).
- `skills/` (other folders): copies of third-party skills their author removed upstream; see [THIRD_PARTY_NOTICES.md](skills/THIRD_PARTY_NOTICES.md).

Credentials, local agent configuration, plugin caches and session data are never stored here.

## License

[MIT](LICENSE), except the third-party skills and the anatomy kit code listed in [skills/THIRD_PARTY_NOTICES.md](skills/THIRD_PARTY_NOTICES.md).
