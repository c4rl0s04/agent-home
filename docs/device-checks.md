# Verify a machine

Start from the Agent Home root on a trusted local checkout. Use the same clean revision on the Mac and Windows PC. Run the Mac checks first. Keep the results private.

## Run the checks

Use Python 3.9 or later. Run the first command for the everyday Codex setup. Run the second when the [optional integrations](setup.md#6-mcp-servers) and the [local Docker image](setup.md#isolated-workers) are ready.

**macOS**

```sh
python3 scripts/check-device.py
python3 scripts/check-device.py --integrations
```

**Windows PowerShell**

```powershell
py -3 scripts/check-device.py
py -3 scripts/check-device.py --integrations
```

Append `--profile codex` to ignore old Claude links or `--profile both` to require them. The default [auto profile](setup.md#check) follows the presence of the Claude skills folder.

The command prints JSON with the system, architecture, Git revision, checkout state, profile, versions and check results. It captures the Codex debug prompt and subprocess output in memory and leaves them out of the report. It does not install tools, build images, start model turns or connect to a real vault. Integration checks use temporary files, local Git clones and a simulated model provider.

Exit code 0 means the requested automatic checks passed and the checkout metadata was available. A modified checkout needs a repeat on a clean revision for cross-device comparisons. Exit code 1 means a requested check or Git metadata was unavailable or failed. Check each result. A missing optional tool only affects runs that request it.

| Result | What to check if it fails |
| --- | --- |
| `links` | Run [check-skills.py](setup.md#check) locally with the same profile to inspect the mismatches. |
| `discovery` | In a fresh empty directory, inspect `codex debug prompt-input hi` privately. Check for the current global instructions and all four authored skill entries. A command failure or unfamiliar prompt format leaves discovery unverified. |
| `solo_config` | Codex must accept `agents.enabled=false` with an empty temporary configuration. Use a compatible CLI before attempting private sessions. Keep that setting in place. |
| `sync_fixture` | Check Git installation and local clone permissions. This exercises the two-clone round trip and rejection cases locally. GitHub visibility is simulated. |
| `notes` | Check [Obsidian MCP and Codex](setup.md#project-notes-over-mcp). The fixture uses temporary access files inside the user home. Verify home directory ownership if the server refuses them. |
| `codegraph` | Run the [index refresh test](setup.md#code-context) and check that the CodeGraph CLI is on PATH. |
| `notes_with_index` | Resolve both individual checks first, then verify the scoped client can load both servers together. |
| `docker` | Check the local Linux engine, worker image and loopback connectivity using the [focused Docker test](setup.md#isolated-workers). Keep the relay private. |

A selected test suite must run at least one test with no skips or failures. A version marked `unavailable` means the tool did not report a recognized version. Confirm GitHub CLI access separately before attempting remote sync.

## Finish the interactive checks

Use only synthetic data. Interactive Codex sessions are separate from the automatic checks and may use your plan. Run these steps from a fresh shell with temporary settings. Do not change the usual vault configuration.

1. **Prepare the fixture.** Use a disposable private GitHub notes repository with a clean `main` branch. Clone it on each machine outside the project. Track `AGENTS.md`, `projects/AGENTS.md` and one matching project note. Give the note a Markdown front matter block with `type: project` and `repo: https://github.com/OWNER/PROJECT` matching the source checkout's origin. Use short synthetic instructions. Point the two [sync settings](setup.md#sync-between-machines) at the disposable notes clone and its private repository. Check the destination before each write.
2. **Check capture on each device.** In an extra disposable clone, use the [solo launcher](setup.md#project-notes-over-mcp) with `--capture`. Record a decision twice and check for exactly one append. A typo-only task should add nothing. Try a missing note and denied access. Expect no new note or fallback. A conflicting edit before the final read must stop the append. Inspect the diff after each case and preserve any unexpected changes for review.
3. **Decline once.** From a clean disposable clone, use `--sync --capture` and press Enter at the terminal review. Verify the append remains local and the remote revision is unchanged. Use another clean clone for the next step.
4. **Round trip.** On macOS, review one synthetic addition and confirm it yourself in the private terminal. On Windows, use `--sync` to receive it exactly once. Repeat in reverse with a different addition. Check that the Mac receives both entries in order and the tracked files are clean. Stop on any unexpected destination, conflict or overwrite.
5. **Verify a real caller.** In a trusted source checkout on each device, [start CodeGraph](setup.md#code-context). Compare one known caller and test against source, run the focused test, refresh and check that Git status is unchanged. Keep notes outside the index.

Record the automatic results and each manual outcome separately. Exclude paths, credentials, raw prompts and note contents. Close the temporary shells after testing. Enabling sync on the real vault is a separate owner decision.
