# Skill map

Which skill to use at each moment of the [project standard](../skills/start-project/references/standard.md). This file is a reference: it is not loaded every session. Each project's `AGENTS.md` names only the few skills that apply to it, in its "Skills" section, which `start-project` fills from this map.

## Rules for this map

- It names only skills that Claude Code and Codex both load: the shared store `~/.agents/skills/` (linked from `~/.claude/skills/`), the Ponytail plugin installed in both, or the OpenSpec skills each project installs. Setting up the machine is in [setup.md](setup.md).
- Names are the `name:` in each `SKILL.md`, which is what both agents show. Some folders have a different name (for example the folder `taste-skill` holds `design-taste-frontend`).
- Where several installed skills share a job, the one named here wins. Claude Code plugins that repeat a job in this map are turned off (see [setup.md](setup.md#4-plugins)).
- *Explicit* marks skills whose authors turned off implicit use in Codex: there, call them by name (`$jury`). Claude Code can pick them on its own.

Check real use with `python3 scripts/skill-usage.py --days 30`.

## Every project

| Moment | Skill |
| --- | --- |
| Resume a project or save a lasting decision or lesson (global, lead session only) | `capture-knowledge` |
| Shape an idea | `shape-idea` |
| Start or adopt a project | `start-project` |
| Plan, apply and archive an M change | `openspec-propose`, `openspec-apply-change`, `openspec-archive-change`; `openspec-explore` to think before proposing (project skills) |
| Coordinate a complex approved M change with Codex and isolated OpenCode workers | `orchestrate-change` |
| Implement behavior test-first | `tdd` |
| Throwaway prototype to answer a design question | `prototype` |
| Hard bug or performance regression | `diagnosing-bugs` |
| Review a change before the PR | `ponytail:ponytail-review`; then `code-review` (see note) |
| Audit a whole repository | `ponytail:ponytail-audit` |
| Public API or module interface | `api-and-interface-design` |
| Input, auth, secrets or external services | `security-and-hardening` |
| Code that runs in production | `observability-and-instrumentation` |
| README or docs read by people | `unslop` |
| Visual map of a codebase, a stack or a concept | `floorplan`, `stack-diagram`, `anatomy` |

`code-review`: Codex uses the shared copy (standards and spec). Claude Code has a built-in `/code-review` (correctness bugs) with the same name, so the shared copy is not linked there and Claude Code uses its built-in one. `ponytail:ponytail-review` is the review both agents run the same way.

## Projects with an interface

| Moment | Skill |
| --- | --- |
| Visual direction, before building (writes `DESIGN.md`) | `design-taste-frontend` (*explicit*); `stitch-design-taste` for a DESIGN.md design system |
| Project style (pick one and name it in `AGENTS.md`) | `minimalist-ui`, `industrial-brutalist-ui` or `apple-design` (gesture and spring motion) |
| Concept images and brand | `imagegen-frontend-web`, `imagegen-frontend-mobile`, `image-to-code` (*explicit*), `brandkit` |
| Award-level marketing site from a short prompt | `awwwards` (*explicit*) |
| Build or polish the interface | `impeccable` |
| Choose a frontend library (charts, tables, toasts…) | `pick-ui-library` |
| Motion: create, find gaps, audit, review, name an effect | `animate`, `find-animation-opportunities`, `improve-animations`, `review-animations`, `animation-vocabulary` |
| Review the result before the PR | `jury` (*explicit*; screenshots, performance, accessibility); `review-animations` when motion changed |

## Only when the context needs it

| Context | Skill |
| --- | --- |
| Obsidian notes, such as the second brain | `obsidian-markdown` |
| Microsoft Foundry or Azure AI | `microsoft-foundry` |
| Looking for a new skill | `find-skills` |
