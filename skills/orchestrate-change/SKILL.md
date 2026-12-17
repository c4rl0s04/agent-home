---
name: orchestrate-change
description: Run an approved OpenSpec change with two other agents - one model implements each group of tasks and a different model reviews it against the spec, with up to two fix rounds - while this session only coordinates, verifies and reports, ending in a pull request. Works from Claude Code or Codex, with Codex and Claude Code as workers. Use when the owner asks to orchestrate, delegate or run a change with implementer and reviewer agents, or to have Codex implement and Claude review (or the reverse).
---

# Orchestrate a change

This session is the orchestrator. It knows the project through the repository (`AGENTS.md`, relevant `CONTEXT.md` or context map, brief, ADRs, `openspec/specs/`, the change), splits the work, delegates, checks results and reports. It does not write the code itself. Workers start with a clean context and get only what their step needs.

Use it for an M change that is complex or risky. S tasks and simple M changes do not need it.

## Before starting

Check all of these, and stop with the reason if one fails:

- The change exists in `openspec/changes/<change>/` with proposal, specs, design and tasks, and `openspec validate <change> --strict` passes.
- **The owner has approved the plan.** The relevant domain terms, public test seams, critical scenarios and verification approach are in the change's design/tasks where applicable. Ask if approval is unclear or those decisions are materially missing.
- **Critical logic has approved tests.** If the change touches the critical logic named in `AGENTS.md`, its acceptance tests are drafted, shown failing, approved by the owner and committed before any delegation, as the project standard says. Otherwise do not seek individual test approval when the plan covers it.
- `AGENTS.md` names the check command, and it passes on the base branch.
- The working tree is clean, and `codex --version` and `claude --version` work.

Then tell the owner, in one message, and wait for the go-ahead:

- Roles: implementer and reviewer. Default: Codex implements, Claude reviews. They can swap, but must never be the same model.
- The task groups in the order they will run (the numbered sections of `tasks.md`), and the `Owner:` tasks, which are skipped and listed for the owner.
- That at the end the branch is pushed and a pull request is opened. Ask whether that is allowed; otherwise stop at a local branch.

## Setup

Create a branch and a worktree next to the repository so the owner's folder stays untouched:

```sh
git worktree add ../<repo>-worktrees/<change> -b change/<change>
```

Run every worker command from that worktree. Keep round outputs in `openspec/changes/<change>/orchestration/` inside the worktree (they are committed and archived with the change).

## Loop, for each task group

1. **Implement.** Write the prompt to a file and run the implementer (commands below). The prompt names: the change folder to read (proposal, specs, design), relevant domain docs and ADRs, and the task numbers of this group. Require the agreed vocabulary and invariants, TDD for behavioral slices at approved public seams (Red → Green → Refactor, one test at a time; use `tdd` if available), and any agreed context updates. Include "run the check command from AGENTS.md until it passes", "do not commit", "do not change committed tests under the approved-tests path; if one looks wrong, stop and say why", and "end with files changed, actual representative Red/Green commands/results or justified exceptions, and the final check result". Save the last message as `impl-<group>.md`.
2. **Verify yourself.** Run the check command. Do not trust the worker's report. If it fails, send the output back to the implementer once; if it still fails, stop and report.
3. **Review.** Run the reviewer in read-only mode with: the spec and design paths, the task numbers, "review the uncommitted changes against the spec; do not edit files" (earlier groups are already committed, so the uncommitted diff holds this group alone), the relevant domain docs and approved test seams, what to probe (edge cases, missing or tautological tests, regression sensitivity, any change to committed approved tests, domain vocabulary, invariants, context/contract consistency and evidence or exceptions), and this reply format:
   ```
   VERDICT: PASS or CHANGES
   - [blocking|minor] file:line - problem - evidence (an input and the wrong result)
   ```
   Spec violations, real bugs, broken domain invariants or contracts, material breaches of documented project rules (including missing required tests or verification evidence) are blocking when supported by evidence. Minor naming or design suggestions without material impact are not blocking. Save it as `review-<group>-<round>.md`.
4. **Fix.** If the verdict is CHANGES, send the review to the implementer: fix every blocking finding (first add a reproducing test for behavioral defects; use appropriate evidence for documentation or terminology findings), and answer each minor one (fixed, or why not). Then repeat steps 2 and 3. **At most two fix rounds.** If a blocking finding remains, stop and report it to the owner with both sides.
5. **Commit.** Mark the group's tasks done in `tasks.md` and commit the group in the worktree with a message that names the change and the group.

## Finish

1. Run the reviewer once more on the whole branch diff against all the change's specs.
2. Run the check command, and `openspec validate <change> --strict`.
3. If the owner allowed it, push the branch and open the pull request. Its description has: what was built per group, the verification evidence (including actual test-first results or exceptions), domain updates and contract compatibility, findings fixed, minor findings left open, and the `Owner:` steps still to do.
4. Report to the owner: the pull request (or branch), exact candidate revision, check results, open findings and owner steps. Await explicit authorization before merging. If authorized, verify the revision, required checks and merge conditions, execute the merge and report the resulting commit. Deployment requires separate authorization; archiving remains an owner-controlled step.

Remove the worktree only after the pull request is merged: `git worktree remove ../<repo>-worktrees/<change>`.

## Worker commands

Run them from Git Bash (on Windows, `bash` from PowerShell may start WSL). Pass prompts through files. Each call usually takes under a minute; run longer ones in the background and wait for them to finish.

Codex:

```sh
# implementer: writes in the worktree only
codex exec -s workspace-write --ephemeral --color never -o "$OUT" "$(cat "$PROMPT")" < /dev/null
# reviewer: read-only
codex exec -s read-only --ephemeral --color never -o "$OUT" "$(cat "$PROMPT")" < /dev/null
```

Claude Code:

```sh
# reviewer: read-only
claude -p --permission-mode plan \
  --allowedTools "Read,Grep,Glob,Bash(git diff:*),Bash(git status:*),Bash(<check command>:*)" \
  --disallowedTools "Edit,Write" < "$PROMPT" > "$OUT"
# implementer
claude -p --permission-mode acceptEdits --allowedTools "Read,Grep,Glob,Edit,Write,Bash(<check command>:*)" < "$PROMPT" > "$OUT"
```

Pitfalls found in testing:

- `codex exec` waits forever for input if stdin is left open: always add `< /dev/null`.
- In `claude -p`, `--allowedTools` and `--disallowedTools` take several values and swallow a prompt written after them: give each list as one comma-separated value and pass the prompt on stdin.
- Ask workers to reply in English in the fixed format; global instructions may make them answer in another language otherwise.

## Rules

- Workers never merge, deploy, archive or approve changes. The coordinating agent may merge only the specific revision explicitly authorized by the owner, with required checks passing and no bypass of protections. Stop on changed revision, missing authority or blocking checks; deployment requires separate authorization and archiving remains owner-controlled.
- Workers never get secrets, and the implementer only writes inside the worktree.
- Stop and ask the owner when a task needs an owner step, when the plan turns out wrong (update the change and get it approved again), or when a worker fails twice in a row.
