---
name: start-project
description: Start a new project or bring an existing one up to the owner's project standard - AGENTS.md, optional Claude Code support, domain context when relevant, product brief, ADRs, CI, PR and issue templates, and OpenSpec for spec-driven changes, with Codex as the default client. Use when the user wants to start, scaffold, bootstrap or set up a new project or repository, or to adopt, apply or align an existing project with "the standard", "the template" or OpenSpec.
---

# Start a project

Set up a repository so any agent can work on it with the owner's standard: read [references/standard.md](references/standard.md) first, then follow these steps. The files to adapt are in [templates/](templates/).

Two modes:

- **New**: an empty folder or a project that does not exist yet.
- **Adopt**: an existing repository with code. Never overwrite its files; propose changes and merge content into what is there.

## 1. Understand the project

- **Adopt:** read the README, any existing `AGENTS.md`/`CLAUDE.md`, the package or build files, CI workflows and the folder structure before asking anything. Find the real install, dev and check commands.
- **New:** use an idea note when the owner has selected a private notes workflow. Otherwise start from the supplied brief and ask only about gaps. Ideas live in the owner's notes repository (a folder with `ideas/` and `projects/`, kept private): use only an authorized folder and skip lookup when unavailable. If the session runs in the notes repository, ask for the project folder and create or adopt the project there. Pick the note in this order: the idea the owner named; else `ideas/<folder-name>.md` matching the project folder; else list the ideas marked "Ready to start" in `ideas/README.md` and ask which one, or whether there is none. Confirm the note you picked before using it. If its "Ready to start" section is complete, use it as the source for the brief, the ADRs (architecture and technology decisions) and `docs/decisions.md` (product decisions), and ask only about gaps. If it is missing or has blocking open questions, say so and offer to shape the idea first with `shape-idea`, which saves the answers in that note (template: `shape-idea`'s `templates/idea.md`). Without a note, ask only what you cannot decide sensibly yourself, in one short round:
  - What it is and who uses it (personal or university project).
  - The first useful version, and what is out of scope.
  - Constraints: hosting, data, required or excluded technologies.
  - The stack, if the owner has a preference. Otherwise propose one and say why.

## 2. Model the domain and show the plan before writing

- Identify the domain concepts, relationships and invariants needed for the first useful version from the idea note or the existing repository. Reuse existing terminology and domain docs; confirm ambiguities and any proposed vocabulary changes with the owner. Never guess business rules.
- Use a single root `CONTEXT.md` for a meaningful domain. If distinct bounded contexts already justify separate vocabularies, use a root `CONTEXT-MAP.md` pointing to context-local `CONTEXT.md` files; document ownership and translations. Do not force DDD patterns or a separate domain layer on a small tool.
- For new and adopted projects, apply the [code context rule](references/standard.md#code-context). Include a launch hint only for projects that benefit. Skip setup on an empty scaffold.
- Choose the smallest testing setup that fits the stack and risk: reuse existing test tooling, or propose a runnable behavior-test command for new projects with testable logic. Identify important public seams and verification expectations. No new dependency without explaining the need.

Use Codex alone by default for a new repository. Include Claude Code support when requested or already in use. Preserve existing client files during adoption. OpenCode workers, a paid plan and a private vault are optional.

List the files you will create or change, the stack (new), the commands, and anything you will not set up. Name any step only the owner can do (a sign-in, a dashboard setting, a secret) so it is not discovered halfway. For adopt, show what changes in each existing file. Wait for the owner's go-ahead.

## 3. Write the base files

Copy from `templates/` and replace every `{{...}}` placeholder with real project facts. Delete sections that do not apply instead of leaving placeholders; never leave a `{{` in the result.

| File | New | Adopt |
|---|---|---|
| `AGENTS.md` | Always | Merge: keep the project's facts, add missing Commands, Boundaries, State outside the repository, Domain (if relevant), Development, Workflow, Done means |
| `CLAUDE.md` | Only with Claude Code (`@AGENTS.md`) | Only for Claude Code, add if missing. If it has its own content, move project facts into `AGENTS.md` and keep the import |
| `CONTEXT.md` | When there is a meaningful domain; use template | Keep existing context docs and add agreed terms incrementally for areas touched; never invent or mass rename |
| `CONTEXT-MAP.md` | Only if multiple bounded contexts need it | Only if needed; link context-specific documents |
| Folder `AGENTS.md` | Only for folders with rules of their own (always `tests/acceptance/` when critical logic is named); list them in the root `AGENTS.md` Structure | Only for folders a change touches |
| `README.md` | Always | Leave it unless it lacks run instructions |
| `docs/product/brief.md` | L projects (from the idea note when there is one) | Only if the owner wants one now |
| `docs/adr/0000-template.md` | Copy; write `0001-...` for the stack choice | Only when a decision comes up |
| `docs/decisions.md` | Copy; add the first entries from the idea note's decisions | Add if missing |
| `.github/workflows/ci.yml` | Adapt to the real check commands | Only if there is no CI; otherwise make sure CI runs the check commands |
| `.github/pull_request_template.md`, `.github/ISSUE_TEMPLATE/task.md` | Copy | Add if missing |
| `.github/dependabot.yml` | Set the project's package ecosystem | Add if missing; keep an existing one |
| `.gitignore` | Include `.scratch/` | Add `.scratch/` if missing |
| `.claude/settings.json`, `.claude/hooks/protect-approved-tests.py` | Only with Claude Code, set the approved-tests path in the hook command | Only for Claude Code, merge the `PreToolUse` hook and the `attribution` settings into an existing `.claude/settings.json`; never overwrite it |

For a project without critical logic, omit the approved-tests paragraph and folder. Keep the delegation rule conditional and leave private note locations out of the repository.

Fill the `AGENTS.md` "Critical logic" line with the owner (it decides when owner-approved acceptance tests apply), and the "Skills" section from agent-home `docs/skills.md` with only the skills this project needs. For a project with an interface, ask the owner which style skill fits and offer to write `DESIGN.md` before the first screen, as the standard's "Interface work" section says.

The project `AGENTS.md` holds project facts and the short project-standard workflow rules, not copies of the owner's other global instructions. Delete the Domain section if there is no domain vocabulary. If using a context map, replace the single-context reference with the actual paths. `CONTEXT.md` records meaning, not a duplicate of the brief, ADRs or detailed OpenSpec requirements.

In a new project, scaffold the app first (for example `create-next-app`) and write these files after it: some scaffolders write their own `AGENTS.md` or `README.md`. Merge their content into the template instead of discarding it, and keep any block the tool re-adds on its own.

## 4. Set up OpenSpec

The OpenSpec skills need the `openspec` command on PATH. Check with `openspec --version`. If it is missing, ask the owner before installing it with `npm install -g @fission-ai/openspec@2.3.0` and turning telemetry off with `openspec config set telemetry.enabled false`. Use version 2.3.0 unless the owner has moved to a newer one on purpose.

Run one command from the project root. For Codex alone use

```sh
openspec init --tools codex --scope project --no-animation
```

For a project that also supports Claude Code use

```sh
openspec init --tools "claude,codex" --scope project --no-animation
```

Keep the quotes around the two clients in PowerShell. Project scope installs workflows in `.agents/skills/` and adds relative links in `.claude/skills/` only for the dual setup. On Windows, check that Git preserved the links before relying on them. Review changes to existing integrations and commit the project workflows. Fill in the template for `openspec/config.yaml`, preserving existing project rules during adoption.

Run `openspec validate --all` to confirm the setup is readable.

Project skills load from the folder the agent session starts in. Start sessions for this project in the repository root, or the OpenSpec skills may not appear.

## 5. Verify

- New: install dependencies, configure the agreed testing tools if needed, and run every check command once. A project with testable logic should have a runnable behavior-test command; do not create a meaningless passing test just to satisfy setup. CI must run the same commands.
- Adopt: run the existing check commands and report missing test infrastructure or anything already failing; do not fix unrelated failures without asking.
- Search the result for leftover placeholders: no `{{` may remain.
- On Windows, run shell scripts from Git Bash: in PowerShell, `bash` can start WSL instead. If a check command is a shell script, say so in `AGENTS.md`.
- If the type check depends on generated types (Next.js route types need `next typegen` before `tsc`), make generating them part of the check command so it passes on a clean clone and in CI.

## 6. First step and register

- **New:** offer to plan the first milestone as an OpenSpec change with `openspec-propose`. That workflow only plans; name observable scenarios, relevant test seams and verification in design/tasks, and wait for the owner's approval. If the milestone touches the critical logic named in `AGENTS.md`, then draft the acceptance tests, show them failing, wait for their approval and commit them before implementation. Behavioral changes are built test-first.
- **Protect `main`** once the repository is on GitHub and CI has run once: offer the owner this step, and run it only on their approval. Require a pull request and the CI check before merging into `main`; the check name is the CI job name (`check` in the template). Example: `gh api -X PUT repos/<owner>/<repo>/branches/main/protection --input protection.json`, with `required_status_checks` set to that check, `enforce_admins` false so the owner can still fix a broken `main`, and `required_pull_request_reviews` null (a solo owner cannot approve their own PR). Also suggest enabling Dependabot security alerts in the repository settings.
- **Adopt:** do not write specs for the whole system. Specs are added for an area when a change touches it.
- Offer to move the idea note from the notes repository's `ideas/` to `projects/<name>.md` (or add one there), updated with status, repository and next step, and to move its row from `ideas/README.md` to `projects/README.md`. Ask first; the notes repository may not be on this machine.

## Rules

- Do not create a remote repository, push, merge or deploy without the owner asking for it.
- Do not overwrite existing files in adopt mode; show the change first.
- Write all repository content (code, docs, specs, commits) in English. The optional template `.claude/settings.json` turns Claude Code's default AI attribution off; the global instructions forbid it for every agent.
- Keep it proportional: start a small tool with `AGENTS.md`, CI and OpenSpec. Add a brief or an ADR when it serves a specific decision.
