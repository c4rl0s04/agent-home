# Project standard history

What changed in the [project standard](../skills/start-project/references/standard.md) and why. Kept apart so `start-project` does not read it every time.

- **2026-12-10, homelab pilot** (adopt mode, then one M change, Cobalt, from proposal to archive):
  - The risk task tested the API alone and passed; the web client then failed on the same assumption. Risky assumptions are now tested end to end through the real client first.
  - Most of the work after merge was owner steps in app UIs behind logins (deploy, proxy hosts, monitor). Plans now name them early, and tasks list them as `Owner:` steps.
  - The generic `Done means` missed the state that lives outside Git; the `AGENTS.md` template now has a section for it.
  - Windows: `bash` from PowerShell can start WSL; project skills only load when the session starts in the repository root.

- **2026-12-10, personal-dashboard kickoff** (new project, L, setup only):
  - `create-next-app` writes its own `AGENTS.md` with blocks `next dev` re-adds; the skill now merges scaffolder files instead of replacing them.
  - `tsc --noEmit` failed on a clean Next.js 16 app until `next typegen` ran first; generated types are now part of the check command.

- **2026-12-10, idea shaping:** ideas are shaped before a kickoff with `product-brainstorming`, and the answers live in the agent-home idea note (`ideas/TEMPLATE.md`), which `start-project` reads. `superpowers:brainstorming` is left out of this flow: it writes its own design docs and plans, which OpenSpec already covers inside a project.

- **2026-12-11, own idea skill:** `product-brainstorming` is a Claude plugin, so Codex and a fresh machine did not have it. Ideas are now shaped with `shape-idea`, authored in agent-home next to `start-project` and installed with `scripts/install-skills.ps1`; it keeps the useful moves (problem before solution, alternatives, assumptions, devil's advocate) and writes the idea note directly.

- **2026-12-11, practice check:** compared with current Claude Code, Codex, Cursor and spec-tool guidance, the standard matched on plan-before-code, plans stored in the repository, proportional process, short `AGENTS.md` with runnable commands, and checks in CI. Added "one session per change"; local hooks that run the check before finishing are left for when an agent is seen skipping it.

- **2026-12-12, orchestrated changes:** added `orchestrate-change`, where the session plans and coordinates and other agents implement and review with different models. Tested on a throwaway repository in both directions (Codex implements and Claude reviews, and the reverse): about 30 seconds per call, and the cross-model review caught a real spec violation the implementer missed. `codex exec` hangs unless stdin is closed, and `claude -p` tool lists swallow a following prompt; both are documented in the skill. Not yet used on a real project.

- **2026-12-15, domain modeling and test-first standard:** added proportional DDD, ubiquitous language, test seams approved in OpenSpec or the task, Red → Green → Refactor for behavioral changes, and review/PR evidence. Kept the existing S/M/L flow and owner gates. Pilot validation is pending.

- **2026-12-15, integration delegation:** the owner requested that manual merging no longer be necessary. Human ratification and candidate-specific integration authorization remain mandatory; an authorized coordinating agent may execute and verify a merge without bypassing checks. Production deployment remains separately authorized.

- **2026-12-16, solo developer architecture (step 2):** adopted from the Hardment catalog the pieces that pay off for one developer: acceptance tests approved as code and left untouched, mutants by risk, written assumptions, an explicit not-verified list, a warning when a request changes the rules, and a `.scratch/` folder. The PR template gained Request, Decisions, Assumptions and Not verified sections. See [solo-architecture.md](solo-architecture.md). Pilot validation pending.

- **2026-12-17, skill map:** installed skills were rarely used because nothing in the flow named them. Added an interface-work section (`DESIGN.md` before building, `impeccable` to build, `jury` before the PR), a skill map in agent-home and a short "Skills" section in each project's `AGENTS.md`.

- **2026-12-17, decision log and context budget:** added `docs/decisions.md` for product and business decisions (the catalog's logbook, CAP 0092, limited to decisions), a rule mapping each kind of change to the document it must update, and the principle that only `AGENTS.md` and `CLAUDE.md` load every session.

- **2026-12-17, review:** `openspec init --scope project` verified in a throwaway repository: it writes only project files and leaves the global skill folders unchanged. Archiving a delta that creates a capability needs a substantive `## Purpose`, now a rule in the OpenSpec template.

- **2026-12-17, no AI attribution:** the owner confirmed that project commits and PRs carry no AI attribution. The template `.claude/settings.json` sets `attribution` to empty strings (and `includeCoAuthoredBy: false` for older Claude Code). The skill map names one `tdd` and one `code-review`, the copies in `~/.agents/skills/`.

- **2026-12-17, toolkit cleanup:** agent-home keeps only the register and the toolkit. Machine setup is one document (`docs/setup.md`), done once per machine and separate from projects; the authored skills and the global instructions are linked from the repository instead of copied, so there is no installer. The skill map names only skills every agent loads, by their `name:`.

- **2026-12-17, one layer per rule:** the standard became the design behind the templates, with a table of where each rule lives. Merging rules and the ban on AI attribution moved to the global `AGENTS.md`; the "how" of TDD stays in `tdd`; the project `AGENTS.md` keeps one line each for domain and test-first. Owner-approved acceptance tests apply only to M changes that touch critical logic; mutants shrank to one line and property tests were dropped. This history moved out of the standard.

- **2026-12-17, approved-tests cycle:** the hook blocked every edit under the approved-tests path, so the agent could not write the tests the owner was meant to approve. Drafts now stay uncommitted and editable; committing them after approval marks them approved, and only committed files are blocked. `orchestrate-change` no longer skips test approval for changes that touch critical logic.

- **2026-12-17, public toolkit:** agent-home became a public repository holding only the toolkit. Idea and project notes moved to the owner's private notes repository; the skills read them from the current folder or ask where they are.

- **2026-12-17, folder context:** following the folder-structure approach (Interpretable Context Methodology, arXiv 2603.16021), a folder with rules of its own carries a short `AGENTS.md`, listed in the root `AGENTS.md`. Named `AGENTS.md`, not `CONTEXT.md`, which already holds domain vocabulary. Claude Code loads a subfolder `AGENTS.md` when it reads a file there (if the folder has no `CLAUDE.md`); Codex loads only the files from the root to its working folder, so the root list tells it to read them. The template adds one for `tests/acceptance/`; agent-home has them in `skills/`, `site-src/` and `references/`.

- **2027-01-01, code navigation pilots:** Biwenger's round parser led to its service and tests. API Gateway's playground parser led to two routes. Two packages defined `validateProxyConfiguration`, so impact checks now use the defining file for ambiguous names. Start CodeGraph per checkout when those relationships are useful.

- **2027-01-01, project setup and delegation.** OpenSpec 2.3.0 created the project workflows in both disposable setups. Only the dual setup needed Claude links. New projects now default to Codex alone. The project instructions require a final independent verdict when work is delegated and explain how to check approved tests without a Claude hook.
