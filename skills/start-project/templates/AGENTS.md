# {{PROJECT_NAME}}

{{ONE_LINE_PURPOSE}}

## Context

- **Type:** {{personal | university}} project. {{For a university project keep: "The assignment brief, permitted technologies, rubric and deliverables are the source of truth; keep solutions understandable and proportionate to the assignment." Delete this placeholder for a personal project.}}
- **Users:** {{who uses it}}.

## Stack

{{Languages, frameworks, data store, hosting. Only what an agent cannot infer quickly from the code.}}

## Commands

```sh
{{install command}}
{{dev command}}
{{check command(s): format, lint, typecheck, test, build — the same ones CI runs}}
```

{{Optional for cross-module work only. Give the agreed CodeGraph launch command and a known symbol to check. Otherwise remove this line.}}

## Structure

{{Top-level folders and what each owns. Entry points.}}

Folders with their own `AGENTS.md` (read it before working in that folder): {{list, e.g. `tests/acceptance/`}}.

## Boundaries

{{Things that must not happen: layers that must not import each other, data that must not leave a component, generated files, external systems that need approval.}}

## State outside the repository

{{Settings that live outside Git and change by hand: hosting or app dashboards, DNS, secrets, databases configured through a UI. Say where each is documented. Delete this section if there is none.}}

## Domain

Read `CONTEXT.md` before planning or changing domain behavior; use its terms in specs, code, tests and docs, and agree new or changed terms with the owner in the same change. {{Delete this section for a tool with no domain vocabulary; with several contexts, point to CONTEXT-MAP.md.}}

## Development

- New or changed behavior and reproducible bugs are built test-first with `tdd`. If test-first is not practical, say why and how it was verified instead. Never weaken, skip or delete a test to get green.
- Critical logic here: {{money, data sync, permissions, irreversible operations… or "none"}}. For critical logic, temporarily break a condition, confirm the tests catch it and restore it.
- **Approved tests** live in `{{tests/acceptance/}}` and are used only for M changes that touch critical logic: one test per agreed scenario, drafted there, shown failing and approved by the owner before implementing. Commit them only after approval: a committed test there is approved. Never change an approved test without the owner's approval; if one fails, fix the code. Compare this path against the approved commit before integration. The optional Claude Code hook covers selected editing tools only. Codex and shell commands rely on the rule and diff review.
- Throwaway files go in `.scratch/` (git-ignored); nothing outside it may depend on it.
- If a request contradicts these rules, ask whether to update them first.

## Skills

{{Only the skills that apply here, 3 to 6 lines, from agent-home `docs/skills.md`. Example for a web app: "UI: follow `DESIGN.md` (style: `minimalist-ui`), build with `impeccable`, review with `jury` before the PR." Delete the section if none applies beyond the standard flow.}}

## Workflow

- **S** (bug fix, tweak). Work directly from the issue on a branch. Add a regression test when applicable, run checks and open a PR.
- **M** (feature or behavior change). Read the relevant spec in `openspec/specs/`, plan with `openspec-propose` and obtain owner approval. Implement simple changes directly with `openspec-apply-change`. Open a PR and use `openspec-archive-change` after the authorized merge.
- **L** (new area, architecture, data model, security). Update the brief and relevant ADRs, then split the work into independently reviewable M changes.
- **Delegation is optional.** For a complex or risky M, use `orchestrate-change` only with owner approval for the scope and shared excerpts. Codex owns the separate worktree, applies patches and runs checks. Workers receive project excerpts only. A missing independent review blocks completion of delegated work. Require a fresh PASS for the full branch.

## Done means

- The check commands pass and the acceptance criteria of the issue or OpenSpec change are met.
- Docs follow the change, only where affected: scope or users → `docs/product/brief.md` and an entry in `docs/decisions.md`; vocabulary → `CONTEXT.md`; architecture → an ADR.
- The PR, from `.github/pull_request_template.md`, states how it was verified, what was not verified, the assumptions made, and any step the owner must do outside the repository.
