# Project standard

How every project is developed, whichever agent does the work. The process scales with size and risk: a typo does not get a proposal, and a new product does not start from a prompt.

This is the design behind the `start-project` templates. Agents working in a project never read it: they follow the files below, so each rule is written once, in the layer where it acts.

| Layer | Loaded | Holds |
|---|---|---|
| Global `AGENTS.md` (agent-home `global/AGENTS.md`) | Every session, every project | Language, approvals and merging, no AI attribution, how to pick skills |
| Project `AGENTS.md` (template) | Every session in the project | Project facts, commands, boundaries, the S/M/L workflow, test and done rules, the skills for each moment |
| Folder `AGENTS.md` | When working in that folder | What the folder holds, its own rules, what not to touch |
| `openspec/config.yaml` (template) | When planning an M change | Rules for proposals, specs, design and tasks |
| `.github/pull_request_template.md` | When opening a PR | Verification, not verified, assumptions, owner steps |
| Project docs: brief, `CONTEXT.md`, ADRs, `docs/decisions.md`, `DESIGN.md`, specs | On demand | What and why |
| Skills | When used | How to do one kind of task (`tdd`, `impeccable`, …) |

A rule that lives only in this document reaches no agent. When a rule changes here, change the template that carries it.

## Principles

- **The repository is the source of truth.** Specs, decisions, commands and checks live in the repository, so a new session or a different agent can pick the work up.
- **Model the domain before designing the solution.** Use a shared, ubiquitous language within each bounded context. Keep it aligned across specs, public interfaces, code, tests and documentation; clarify ambiguous terms with the owner rather than inventing synonyms.
- **Test behavior first.** For new or changed observable behavior and reproducible bugs, work in small Red → Green → Refactor cycles at public interfaces. Justify exceptions and verify another way when test-first is not practical. Passing tests alone do not prove TDD was followed.
- **Every phase leaves an artifact.** A phase that produces nothing reviewable did not happen.
- **Rules that matter become checks.** An instruction in `AGENTS.md` guides the agent; a required, independently trusted check can enforce a rule at the integration boundary. Local hooks and agent-writable CI alone are not proof of enforcement. Add a rule only for a real problem.
- **Humans own the gates.** The owner approves M plans before implementation and authorizes each merge. Deployment needs separate approval. The details are in the global `AGENTS.md`.
- **Load only what the task needs.** Keep `AGENTS.md` short. The optional Claude Code entry point imports it. Briefs, decisions, ADRs and specs are read on demand, and only the parts a change touches.
- **Context lives next to what it explains.** A folder with rules of its own carries a short `AGENTS.md` (5 to 15 lines): what it holds, what must not change, where related things are. The root `AGENTS.md` lists those folders. Only where an agent would otherwise guess wrong, never in every folder.
- **Start each change in a fresh project session.** Use the repository’s specs, tasks and tests to resume work. Keep private notes in a separate solo session.

The [solo developer architecture](../../../docs/solo-architecture.md) explains which engineering practices this standard adopts for one developer and which it skips.

## Work sizes

Decide the size before starting. When unsure, pick the larger one.

| Size | Typical work | Flow |
|---|---|---|
| **S** | Bug fix, small tweak, dependency bump, copy change | Issue → branch → regression test first when applicable → implementation → checks → PR |
| **M** | A feature or behavior change | OpenSpec change (proposal, delta specs, design, tasks with test seams) → approval → approved acceptance tests when it touches critical logic → TDD implementation → checks → PR → authorized merge → archive |
| **L** | New project, architecture, data model or security change | Brief and domain model → architecture decisions → separately reviewable M changes |

Handle S and simple M changes directly. If a fix changes behavior people rely on, stop and propose an M change. Split L work before implementation. Use [CodeGraph](../../../docs/setup.md#code-context) when a change spans modules and the index helps trace callers.

## Delegated changes

For a complex or risky M change, the owner can authorize [`orchestrate-change`](../../orchestrate-change/SKILL.md) after approving the plan. Agree which excerpts may leave the project. If the change touches critical logic, get the failing acceptance tests approved and committed first.

1. **Codex sets up.** The lead checks the baseline, creates a separate worktree and selects the project excerpts the writer needs. Private notes stay outside this session.
2. **OpenCode drafts.** The writer proposes a patch from the selected text. Codex inspects the paths, applies the patch and runs the tests. Workers cannot commit or edit approved tests.
3. **A second model reviews.** The reviewer sees the contract, diff and test evidence. A missing review blocks completion. After corrections, require a fresh verdict and a final review of the whole branch.
4. **The owner decides.** Codex reports the checks and open risks. Only the owner can authorize merging the reviewed revision. After workers close, the lead can record a decision in a [solo notes session](../../../docs/setup.md#project-notes-over-mcp).

## Domain modeling (proportional DDD)

- **Lightweight:** identify meaningful domain terms, their definitions and relationships. When a project has a meaningful domain, keep a short `CONTEXT.md` at its root. A trivial technical tool with no distinct domain vocabulary can omit it.
- **Richer domain:** model entities with identity, value objects, invariants and domain operations where they clarify behavior. Keep business rules independent of UI and persistence where useful. Do not prescribe layers, repositories, aggregates, events or microservices without a concrete need.
- **Multiple bounded contexts:** when meanings or rules genuinely differ, introduce `CONTEXT-MAP.md` at the root, linking the relevant context-specific `CONTEXT.md` files and describing ownership, relationships and translation boundaries. Do not require a separate service per context. Use the context's vocabulary internally; translate explicitly at external boundaries and preserve external API compatibility.

The brief owns product intent; `CONTEXT.md` owns terms, relationships and essential domain meaning; OpenSpec owns detailed behavioral requirements and scenarios; ADRs own significant design decisions. Link instead of duplicating requirements. Evolve the model with the code: a proposed change to terminology or invariants belongs in the plan, and agreed context updates travel in the same PR. Do not silently rename existing public contracts or backfill the entire domain during adoption.

## Test-driven implementation

- Specify observable behavior and meaningful failure cases. For M changes, record the test seams (public interfaces), relevant scenarios and verification approach in OpenSpec design/tasks before owner approval; for S bugs use the issue or agreed task. Re-plan if the public contract or scope materially changes.
- Use `tdd` when available. Write one failing behavior or regression test, run it and confirm the intended failure (Red), implement the minimum behavior to pass (Green), then refactor locally while keeping tests green. Repeat in vertical slices. A broad architectural refactor is a separate planned change.
- Prefer independent expected results from the spec or worked examples, minimal mocking at genuine external boundaries, and tests at the cheapest meaningful level. Use integration, contract and end-to-end tests for risks that unit tests cannot demonstrate. Test critical invariants, boundary values and regressions, not private implementation details. For existing untested behavior, use characterization tests before risky refactors.
- Documentation, purely cosmetic changes, scaffolding or configuration may not benefit from test-first. State the reason and the alternative verification in the task or PR. For observable behavior, an inability to reproduce or automate a test is an exception, not permission to silently skip it.
- Capture representative Red and Green commands/results (or the exception), final checks and relevant acceptance evidence in the PR or orchestration report. Do not invent test results. No arbitrary coverage target or mandatory separate testing artifact.

## Approved tests

The tests that encode what the owner agreed are the contract; the agent must not be able to change the contract to make its own code pass.

- **Acceptance tests (M changes that touch critical logic).** Critical logic is what the project's `AGENTS.md` names (money, data synchronization, permissions, irreversible operations). Other M changes rely on the scenarios approved in the OpenSpec plan. After the plan is approved, the agent drafts one test per agreed scenario under the project's approved-tests path (`tests/acceptance/` unless `AGENTS.md` names another), runs them and shows the exact test code and the failing run before implementing. The owner approves those tests, or the plan and tests together when the tests are drafted with the plan. Drafts stay uncommitted until approved; committing them is what marks them approved, so commit them only after the owner's approval, before implementing.
- **Approved tests stay untouched.** If an approved test fails, fix the code. If the agent believes the test itself is wrong, it says why and waits for the owner's decision. Changing an approved test needs the owner's explicit approval of that change. Never weaken, skip or delete a test to get green.
- **Optional Claude Code hook.** In projects configured for Claude Code, the template's `PreToolUse` hook blocks `Edit`, `Write`, `MultiEdit` and `NotebookEdit` on files under the approved-tests path that are already committed; uncommitted drafts stay editable. The owner makes approved changes to committed tests. The hook does not cover shell commands or Codex. Compare the approved paths with the approved commit before integration and inspect the PR diff.
- **Engineering tests** (unit, regression and other tests the agent adds while implementing) stay agent-maintained, within the same never-weaken rule. Bug fixes still start with a regression test.
- **Mutants by risk.** For critical logic, break the code on purpose (change a condition, remove a guard), confirm the tests fail, then restore it.

## Honest reporting

- **Assumptions.** Anything the agent decides that the owner did not ask for is listed as an assumption in the OpenSpec proposal or the PR, so the owner can review it.
- **Not verified.** Every PR states what was not checked and why. A missing check is reported, never implied as passing.
- **Rule changes.** If a request contradicts `AGENTS.md` or this standard, the agent asks whether to update the rules before acting on it.
- **Delivery.** Use pull requests and require configured checks to pass. Confirm branch protection on the target repository before claiming it is active. Apply the same review to dependency updates.
- **Docs follow the change.** Before opening a PR, update only what the change affects: scope or users → `docs/product/brief.md` and an entry in `docs/decisions.md`; vocabulary → `CONTEXT.md`; architecture → an ADR. If none is affected, do not read them.
- **Scratch work.** Throwaway files go in `.scratch/` (git-ignored). Nothing outside it may depend on it; move anything that becomes necessary to its proper place first.

## Interface work

For projects with a user interface, in addition to the rest of the standard:

- **Direction before building.** Before the first screen, agree a `DESIGN.md` with `design-taste-frontend` or `stitch-design-taste` and one style skill for the project. Later UI changes follow it; changing it is a product decision (`docs/decisions.md`).
- **Build** with `impeccable`, choosing libraries with `pick-ui-library`.
- **Review before the PR** with `jury`, and with `review-animations` when motion changed. Put the result in the PR's verification section.

The [skill map](../../../docs/skills.md) lists the skill for each moment; each project's `AGENTS.md` names only the ones it uses.

## Phases and artifacts

| Phase | Artifact | Where | Skill or tool |
|---|---|---|---|
| Idea | Idea note with a complete "Ready to start" section | notes repository `ideas/<idea>.md` | `shape-idea` |
| Discovery (L) | Brief: problem, users, scope, out of scope, constraints | `docs/product/brief.md` | `start-project` (from the idea note) |
| Domain modeling (when relevant) | Agreed terminology, relationships and invariants; context map only if needed | `CONTEXT.md`, optionally `CONTEXT-MAP.md` | `shape-idea`, `start-project`, OpenSpec changes |
| Decisions (L, or any durable choice) | ADR | `docs/adr/NNNN-title.md` | template |
| Product decisions (any size) | One dated entry: decision, why, link | `docs/decisions.md` (append only) | template |
| Specification (M) | Proposal and delta specs with testable scenarios | `openspec/changes/<change>/` | `openspec-propose` |
| Visual direction (projects with an interface) | Style, typography, color and layout rules | `DESIGN.md` | `design-taste-frontend` or `stitch-design-taste`, plus the project's style skill |
| Design (M) | How the change will be built | `openspec/changes/<change>/design.md` | `openspec-propose`; `impeccable` for UI |
| Tasks (M) | Ordered, verifiable tasks with test seams and expected behavior | `openspec/changes/<change>/tasks.md`; GitHub issue when tracked | `openspec-propose` |
| Acceptance tests (M with critical logic) | One test per agreed scenario, shown failing and approved by the owner | approved-tests path (`tests/acceptance/` by default) | `tdd` |
| Implementation | Behavior tests and implementation commits on a feature branch | Git | `openspec-apply-change`, `tdd`; `orchestrate-change` for a complex M |
| Verification | Passing checks and evidence | CI, PR description | the project's check command |
| Review | Spec, domain consistency and test quality; pull request reviewed by the owner | GitHub | `ponytail:ponytail-review`, `code-review` |
| Integration | Owner-authorized merge of the reviewed candidate; production deployment separately authorized | GitHub, hosting | owner or authorized coordinating agent |
| Archive (M) | Main specs updated to the new behavior | `openspec/specs/` | `openspec-archive-change` |
| Learning | Updated `AGENTS.md`, skill, or project note | Repository, agent-home, notes repository | — |

## Integration authorization

Before merging, the coordinating agent must have explicit owner authorization for the identified PR and reviewed head revision, confirm the target branch and current head, inspect required check/review status and blocking findings, and use an expected head SHA where the platform supports it. Re-review material changes to the candidate or its integration context. Stop if authorization is unclear, the revision changed, checks are required but missing/pending/failing, the PR is not mergeable, or a protection would need bypassing. For repositories with no configured CI, disclose that fact and the available verification evidence before requesting authorization; do not claim that CI passed. Report the resulting merge commit and verify the outcome. Merge permission does not imply deployment permission, permission to alter policies, or standing authority over unrelated PRs.

## Verification baseline

Every project defines one command (or a short ordered list) in `AGENTS.md` that runs everything CI runs: format check, lint, type check, tests, build. CI runs the same commands. A change is done when those pass, the acceptance criteria are met, and the PR shows how it was verified (test output, representative test-first evidence or justified exceptions, screenshots for UI). Reviewers check that the tests would detect a real regression and use the domain language; CI enforces runnable checks, not the historical order in which code was written.

Projects with sensitive data or external access also add secret scanning and dependency auditing to CI.

## Repository layout

```text
AGENTS.md                 # project facts: purpose, stack, commands, structure, boundaries, done criteria
CLAUDE.md                 # optional Claude Code import of AGENTS.md
<folder>/AGENTS.md        # context for a folder with rules of its own, listed in the root AGENTS.md
CONTEXT.md                # domain terminology and meaning, when relevant
CONTEXT-MAP.md            # links bounded contexts, only when needed
README.md                 # what it is and how to run it, for people
docs/product/brief.md     # L projects: the product brief
docs/adr/                 # durable architecture decisions
docs/decisions.md         # product and business decision log, append only
openspec/specs/           # how the system behaves today
openspec/changes/         # planned changes; archive/ holds finished ones
DESIGN.md                 # visual direction, projects with an interface only
tests/acceptance/         # owner-approved acceptance tests (default approved-tests path)
.agents/skills/           # project-scoped OpenSpec workflows for Codex
.claude/skills/           # optional Claude Code links to the same workflows
.claude/settings.json     # optional Claude Code settings and approved-test hook registration
.claude/hooks/            # optional guard for selected Claude Code editing tools
.github/                  # CI, PR, issue and Dependabot templates
.scratch/                 # throwaway files, git-ignored
```

Not every project needs every file. Small tools can skip the brief and ADRs.

## Code context

Use ordinary search for a single tool, a small app or an empty scaffold. Suggest [CodeGraph](../../../docs/setup.md#code-context) when tracing changes regularly spans packages or several entry points share services. Decide per checkout. A large task alone does not justify an index.

On adoption, try one known symbol with a caller and a test. Check both against source before recording the launch hint. For duplicate names, scope impact by file. Search separately for dynamic references and run the relevant tests. Leave setup out if the graph adds little. Keep indexes, client settings and hooks out of the project.

## Adopting the standard in an existing project

Do not write specs for the whole system at once.

1. Make sure `AGENTS.md` lists the real commands, and that CI runs them. This gives the most value for the least effort.
   Add a folder `AGENTS.md` only where a change touches a folder with rules of its own.
2. Initialize OpenSpec for the configured clients. Preserve existing integrations and add `CLAUDE.md` only for Claude Code.
3. Write a spec for an area only when a change touches it: describe current behavior, then propose the change.
4. Record decisions as ADRs when they come up, not retroactively.
5. Recover domain terminology from existing code, specs and owner-confirmed meanings; add or evolve `CONTEXT.md` for areas touched. Do not silently change vocabulary or public contracts across the repository.
6. Establish a runnable test baseline; add characterization/regression tests around affected behavior instead of backfilling every test.

## Agent-home

Keep the project’s decisions and specs in its repository. When private notes are configured, use [`capture-knowledge`](../../capture-knowledge/SKILL.md) for a milestone or a decision that changes what to do next. Record improvements to this standard with a dated note of what was learned.

The history of this standard, with what each pilot taught, is in agent-home `docs/standard-history.md`.
