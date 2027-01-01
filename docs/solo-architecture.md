# Solo developer architecture

**Status:** Approved by the owner 2026-12-16 (PR #33). Target architecture for how the owner builds projects with coding agents. It replaced the Agent Home 2.0 roadmap, which was removed on 2026-12-17 and remains in the Git history. Progress: complete in agent-home (steps 1–4). Applying it to each project happens in that project.

## Why this document

The [project standard](../skills/start-project/references/standard.md) (OpenSpec, `shape-idea`, `start-project`, S/M/L sizes, test-first) works well in practice. Biwenger Stats archived 11 OpenSpec changes in three days with CI, worktrees and checked module boundaries.

The Hardment catalog, from Roberto Canales' book on spec-driven agentic development, adds a broader view: 348 capabilities on 14 floors, plus a team layer for sharing assets across a company. Its [public repository](https://github.com/rcanalescoder/conocimiento-agentico) (edition 1.0.7) also ships a **starter request for one person** that covers only 25 of those capabilities. The Agent Home 2.0 roadmap tried to adopt the whole catalog, including the enterprise trust model. For one developer that cost more than it gave.

This document keeps the existing standard and adds only the pieces from the catalog that pay off for a solo developer. The rule for choosing is simple: **adopt a piece when it prevents a mistake an agent actually makes, and costs a rule, a template or a small script.**

## The building

Same metaphor as the catalog: the ground floor is the application an agent builds, which works and therefore looks finished. Each floor above answers a question about what you cannot see. The foundations are reference knowledge, not tasks.

Legend: **Have**: in the standard or the `start-project` templates (the pieces added by the plan below are marked Have since 2026-12-16). **Skip**: designed for teams or companies.

```text
 ┌──────────────────────────────────────────────────────────────┐
 │ Team layer: shared catalog, MCP, proposal inbox,             │  Skip
 │ company ADRs with lock, role permissions                     │
 ├──────────────────────────────────────────────────────────────┤
 │ 9 Cost and learning      lessons in the standard             │
 │ 8 How the agent works    rules each session, project skills  │
 │ 7 Integrate and deliver  CI, spec+code together, protected   │
 │ 6 How it changes         OpenSpec deltas, size, checklist    │
 │ 5 Security               secrets out, ask before delete      │
 │ 4 How it is protected    approved tests stay untouched  ◀────│  main gap
 │ 3 How it is checked      test-first, expected values, mutants│
 │ 2 How it is organized    folders, ADRs, boundaries, scratch  │
 │ 1 What is asked          ask first, scenarios, vocabulary    │
 ├──────────────────────────────────────────────────────────────┤
 │ Ground floor: your application                               │
 ├──────────────────────────────────────────────────────────────┤
 │ Foundations: vocabulary, tools, method variants, knowledge   │  Reference
 └──────────────────────────────────────────────────────────────┘
```

The catalog's floors 9 ("How the agent works") and 10 ("Cost and learning") are kept. Its floor 8 ("Use and maintain") moves into each project: services, migrations and observability are decided when a project needs them. The CAP column cites the catalog IDs.

### 1 · What is asked: does the agent know what to build, and do you?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Ask before building | Shape the idea, then approve the plan before code | `shape-idea`, OpenSpec proposal | 0002 | Have |
| Testable scenarios | Each requirement has concrete scenarios | OpenSpec delta specs | — | Have |
| Common vocabulary | One word per concept, in a file | `CONTEXT.md` | 0007 | Have |
| Small changes | S/M/L sizing | standard | — | Have |
| Written assumptions | What the agent decided on its own, listed for review | OpenSpec proposal and PR description, "Assumptions" section | 0006 | Have |

### 2 · How it is organized: is it clear why the code is the way it is?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Folder structure | Known layout, entry points in `AGENTS.md` | templates | 0018 | Have |
| Architecture decisions | ADRs for durable choices | `docs/adr/` | — | Have |
| Module boundaries | Checked by a script where the project has layers | project check command | — | Have |
| Scratch folder | Throwaway files go in `.scratch/` (ignored); nothing may depend on it | template `.gitignore`, `AGENTS.md` rule | 0015 | Have |

### 3 · How it is checked: does it do what was agreed, and is nothing broken?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Test before code | Red → Green → Refactor for behavior | standard, `tdd` | — | Have |
| Independent expected values | The test expects what the spec says, even if the code returns something else | standard | 0030 | Have |
| Regression and edge cases | Reproducer first; boundaries and invalid input | standard | 0078 | Have |
| Smoke test | Quick check after deploy | per project | — | Have |
| What is not checked | Every PR lists what was not verified and why | PR template | 0032 | Have |
| Mutants by risk | Break the code on purpose to prove the tests catch it; only for critical logic (money, data sync, permissions) | standard + a mutation tool per stack when used | — | Have |

### 4 · How it is protected: what stops the agent from changing what you approved? (main gap)

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| You approve the plan | Owner approves OpenSpec plan and authorizes merge | standard | — | Have |
| Tests you approve | For M changes that touch critical logic, the agent shows the exact test code and its failing run before you approve it, not only the test seams; other M changes rely on the scenarios in the approved plan | standard, M workflow | 0080 | Have |
| Approved tests stay untouched | A failing approved test means fix the code. If the agent thinks the test is wrong, it says so and waits for your decision | `AGENTS.md` rule | 0079 | Have |
| Block with a hook | The optional Claude Code hook blocks selected tools from editing committed acceptance tests. Drafts remain editable. | template `.claude/settings.json` + hook script | — | Have |
| Warn when rules change | If a request contradicts `AGENTS.md`, the agent asks whether to update the rules | `AGENTS.md` rule | 0075 | Have |
| Signed approvals | Cryptographic receipts and verifiers | prototype, removed 2026-12-17 (Git history) | — | Skip (frozen) |
| Role permissions | Separate agent and owner identities | — | — | Skip |

### 5 · Security: what is inside your application, and what do you trust?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Secrets out of code | `.env` ignored, example config without values | templates, `AGENTS.md` | 0101 | Have |
| Ask before deleting, installing or publishing | Global instruction | global `AGENTS.md` | 0105 | Have |
| Dependencies and vulnerabilities | Dependabot for updates and security alerts | template `.github/dependabot.yml` | 0102, 0107 | Have |

### 6 · How it changes: can you ask for a change without the rest getting out of hand?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Changes as deltas | OpenSpec changes, archived after merge | OpenSpec | — | Have |
| Saved plan | Proposal, design and tasks in the repository | OpenSpec | — | Have |
| Point-by-point review | Before finishing: done, missing, not verified | global instructions, PR | 0095 | Have |
| Lightweight log | Requests and agent decisions in the OpenSpec proposal or the PR. Product and business decisions in `docs/decisions.md`, append only (added 2026-12-17) | PR template, `docs/decisions.md` | 0092 | Have |
| Docs follow the change | Each kind of change updates only its document: brief, decisions, `CONTEXT.md` or ADR | `AGENTS.md` "Done means" | — | Have |

### 7 · Integrate and deliver: is every change checked before it is accepted?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Continuous integration | CI runs the same check command as `AGENTS.md` | template `ci.yml` | — | Have |
| Spec and code together | Spec, code and tests change in the same PR | standard | — | Have |
| PR template | How it was verified | template | — | Have |
| Protected main | Required CI check, no direct push to `main` | GitHub setting (owner step) | — | Have |
| Signed repeatable verdict | Composed verifier for Gate C | — | — | Skip |

### 8 · How the agent works: does it remember the rules tomorrow, and who reviews its work?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Rules each session | Short `AGENTS.md` with an optional Claude Code import | templates | 0137 | Have |
| Folder context | A short `AGENTS.md` in folders with rules of their own, listed in the root `AGENTS.md`; Claude Code loads it when reading files there, Codex through the root list | templates, standard (added 2026-12-17) | — | Have |
| Project skills | OpenSpec skills committed with the project | `openspec init` | 0138 | Have |
| Explain each option | Global instruction | — | 0136 | Have |
| Review by another model | For delegated M changes, require an independent review of the full branch | `orchestrate-change` | — | Have |

### 9 · Cost and learning: what does it cost, and do you learn from each round?

| Piece | For us | Where it lives | CAP | Status |
| --- | --- | --- | --- | --- |
| Lessons into the standard | Dated revision notes after a pilot | `docs/standard-history.md` | — | Have |
| Quota check, cheapest model, which model did what | Not worth formalizing for one developer | — | 0199–0201 | Skip |

## Summary

| Status | Pieces |
| --- | ---: |
| Have | 37 (12 added by the plan, 1 optional) |
| Skip | 4, plus the team layer |

The additions are almost all rules and templates. The only code is one hook script and its test.

## Plan to reach it

Each step was small and ended in a PR (#34–#37). Steps 1 to 4 changed agent-home and are done.

1. **Freeze the roadmap.** *(done 2026-12-16)*
   - Mark the roadmap and its design documents as archived reference, and point to this document (all removed on 2026-12-17).
   - Keep the contract verifier and its tests as a frozen prototype (removed on 2026-12-17).
   - Update the map in `AGENTS.md`.
2. **Standard rules (floors 1, 3, 4, 6).** *(done 2026-12-16)* Add to `standard.md` and the `AGENTS.md` template:
   - tests are shown as code and approved;
   - approved tests stay untouched (fix the code or ask);
   - warn when a request changes the rules;
   - written assumptions;
   - what is not checked;
   - mutants by risk;
   - the `.scratch/` folder.

   Update the PR template with the sections Request, Decisions, Assumptions and Not verified.
3. **Protected-tests hook (floor 4).** *(done 2026-12-16; Codex: hooks are a stable feature with a Claude-compatible `hooks.json`, but wiring this hook into Codex is not verified, so Codex relies on the rule plus PR review for now)*
   - Add a small Claude Code `PreToolUse` hook to the `start-project` templates. It reads a list of approved test paths (for example `tests/acceptance/`) and blocks `Edit`/`Write` on them unless the owner allows it.
   - Add a test that proves it blocks.
   - Check what Codex offers for the same purpose and document it; if nothing equivalent exists, rely on the rule plus PR review.
4. **Delivery templates (floors 5, 7).** *(done 2026-12-16)*
   - Add `.github/dependabot.yml` to the templates.
   - Add an owner step to `start-project` for protecting `main` with the required CI check.
   - Sync the installed skills with `main` (done on macOS 2026-12-16).
## Applying it to projects

Outside agent-home, and decided per project; Biwenger Stats is set aside for now.

- **Existing project:** run `start-project` in adopt mode. It merges the new `AGENTS.md` rules, the PR template, the protected-tests hook and Dependabot, and offers to protect `main`.
- **New project:** run `start-project`; the first M change that touches critical logic follows the approved-tests flow.
- After the first real M change with approved tests, record what worked in `docs/standard-history.md`.

## What this does not claim

- The approved-test hook runs only in Claude Code and covers selected editing tools. Codex and shell commands have no such guard here. Compare approved tests with the original commit and review the PR before authorizing a merge.
- Mutants are applied by judgment, only to critical logic, not by a coverage target.
- The skipped pieces stay documented in the catalog, and the roadmap in the Git history, if a project later becomes critical or gains collaborators.
