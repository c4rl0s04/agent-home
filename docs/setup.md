# Machine setup

How to prepare a computer once, for every agent (Claude Code, Codex or another that reads `AGENTS.md` and `~/.agents/skills/`). It is independent of projects: `start-project` installs only a project's own skills (OpenSpec, with `--scope project`). Rechecked on macOS on 2026-12-17 (Claude Code 2.1.322, Codex CLI 0.163.0, OpenSpec 2.3.0). Windows is not verified.

Never copy `auth.json`, session logs, OAuth tokens, `~/.codex/config.toml`, plugin caches or hook trust state into this repository.

Start with Codex and the shared skills. Add the Claude Code steps only when using both clients. Private notes, CodeGraph and isolated OpenCode workers are optional for a solo Codex session.

## 1. Global instructions

Link the live files to this repository, so an edit here takes effect at once:

```sh
mkdir -p "$HOME/.codex"
ln -sfn "$PWD/global/AGENTS.md" "$HOME/.codex/AGENTS.md"
```

For the optional Claude Code setup, `~/.claude/CLAUDE.md` holds `@~/.codex/AGENTS.md`, plus a "Claude Code only" section for rules that apply to Claude Code alone.

## 2. Skills authored here

`start-project`, `shape-idea`, `orchestrate-change` and `capture-knowledge` are written in this repository. Link them, from the repository root; do not copy them:

```sh
mkdir -p "$HOME/.agents/skills"
for s in start-project shape-idea orchestrate-change capture-knowledge; do
  ln -sfn "$PWD/skills/$s" "$HOME/.agents/skills/$s"
done
```

Only for Claude Code, link the same skills by name.

```sh
mkdir -p "$HOME/.claude/skills"
for s in start-project shape-idea orchestrate-change capture-knowledge; do
  ln -sfn "$HOME/.agents/skills/$s" "$HOME/.claude/skills/$s"
done
```

For an existing Windows setup, add the new directory link from PowerShell in this repository. A junction is for local drives. Check existing links before replacing one.

```powershell
$skill = (Resolve-Path .\skills\capture-knowledge).Path
$clients = @('.agents')  # Add '.claude' to this list for both clients.
foreach ($client in $clients) {
    $store = Join-Path $HOME "$client\skills"
    New-Item -ItemType Directory -Force -Path $store | Out-Null
    $link = Join-Path $store 'capture-knowledge'
    if (!(Test-Path $link)) { New-Item -ItemType Junction -Path $link -Target $skill }
}
```

A `git pull` updates linked skills for each configured client. Codex discovery through these links was checked with `codex debug prompt-input`.

### Private notes

Update the toolkit and run the links above once on each machine, including existing installs. Keep the private Git checkout outside all project folders. Set `AGENT_NOTES_DIR` to its absolute path in your own shell profile, never in a project's configuration. Use the actual path on that machine. For example, choose the line for your shell.

```sh
export AGENT_NOTES_DIR="$HOME/work/private-notes"
```

```powershell
$env:AGENT_NOTES_DIR = Join-Path $HOME 'work\private-notes'
```

Start a fresh session from that shell. The variable locates the vault. File permissions still apply. Use the [scoped MCP launcher](#project-notes-over-mcp) for project capture. For direct Markdown work, open a separate authorized session in the private checkout. Avoid sharing the checkout with workers.

From a project with an existing note, check the match without editing anything.

```sh
python3 "$HOME/.agents/skills/capture-knowledge/scripts/find_project.py"
```

Expect one relative note path. The helper uses local Git metadata and Python 3.9+. On Windows you can use `py -3` in place of `python3`. To test end to end, use a disposable private copy. Discuss a decision and check the note diff, repeat the decision and check that the diff stays unchanged, then try a typo fix. Only the first pass should add text. With access removed, expect a brief notice for a missed decision and no new file.

Capture runs in a local lead session. After delegated work, close the workers and remove temporary prompts and replies. From the trusted project checkout, start a separate [solo notes session](#project-notes-over-mcp) with `--capture` for a verified decision. If access fails, report the pending capture privately and stop. [Optional Git sync](#sync-between-machines) handles a reviewed project append. Review other private edits separately before switching machines.

### Project notes over MCP

Install [obsidian-mcp 6.0.1](https://github.com/lstpsche/obsidian-mcp/releases/tag/v6.0.1) on the trusted user PATH alongside Codex CLI, Git and Python 3.9+. Use the matching macOS or Windows archive and verify its release checksum. No Obsidian plugin, HTTP listener or global MCP registration is needed.

After setup, open a trusted project checkout with a matching private note. Use the first command for reading. Use the second instead to permit the lead to append new decisions.

```sh
python3 "$HOME/.agents/skills/capture-knowledge/scripts/notes_session.py"
python3 "$HOME/.agents/skills/capture-knowledge/scripts/notes_session.py" --capture
```

```powershell
py -3 "$HOME/.agents/skills/capture-knowledge/scripts/notes_session.py"
py -3 "$HOME/.agents/skills/capture-knowledge/scripts/notes_session.py" --capture
```

The launcher resolves the project with the existing helper, creates a temporary [restricted stdio profile](https://github.com/lstpsche/obsidian-mcp/blob/v6.0.1/docs/access-control.md#restricted-stdio) under the user home and passes a per-run MCP configuration to Codex. Only the two instruction files and the one matched note are readable through this client. The writing mode adds `note_insert` on that note alone. List, lexical search and read work in both modes. The skill requires an existing note and checks for duplicates and conflicts. The server's insert can recreate a missing file, so keep a single writer. By default, review the diff in the vault after closing Codex and handle Git separately.

These permissions constrain MCP. A shell with direct access to the vault can still read it. Use only a trusted checkout, tools and account. The launcher requests `agents.enabled=false`, removes the lookup variable from the child environment and keeps the token out of command arguments. Never launch workers inside this session. A separate OS account or sandbox is needed for untrusted code. Normal exit cleans up the temporary profile. After a crash check for stale `.project-notes-*` directories in your home.

**Verify once per machine.** Run the live test from Agent Home with both CLIs installed. It exercises a temporary vault, parses the configuration with Codex and sends requests to a real local MCP process. It does not open a model session.

```sh
TEST_NOTES_MCP=1 python3 -m unittest discover tests/engineering -p test_notes_session.py
```

```powershell
$env:TEST_NOTES_MCP = '1'
try { py -3 -m unittest discover tests/engineering -p test_notes_session.py }
finally { Remove-Item Env:TEST_NOTES_MCP }
```

Then run the disposable decision and repeat check above in a new interactive session. If the server refuses access, close the session and fix its configuration. Do not grant the entire vault as a workaround.

### Sync between machines

For project sessions, opt in with `--sync` on each computer. Use a normal, clean clone on `main` and an authenticated GitHub CLI (`gh`) with read access to repository metadata. Git itself needs working credentials and a commit identity. Set `AGENT_NOTES_REPO` beside `AGENT_NOTES_DIR` in your own shell profile. Use the exact owner and repository name shown on GitHub in place of the example below. Keep both settings outside your projects.

```sh
export AGENT_NOTES_REPO="owner/private-notes"
python3 "$HOME/.agents/skills/capture-knowledge/scripts/notes_session.py" --sync --capture
```

```powershell
$env:AGENT_NOTES_REPO = 'owner/private-notes'
py -3 "$HOME/.agents/skills/capture-knowledge/scripts/notes_session.py" --sync --capture
```

| Flags | Before opening Codex | After a successful session |
| --- | --- | --- |
| Neither | Read the local version | No Git action |
| `--capture` | Allow additions locally | Leave the note unstaged |
| `--sync` | Fast-forward the vault, then read | No publication |
| `--sync --capture` | Fast-forward, then enable additions | Show the added text once for owner review |

1. The launcher checks the pinned repository name and private visibility on GitHub. Both URLs for `origin` must point to the same destination over standard GitHub HTTPS or SSH. It fetches the latest `main` and only moves forward. This updates the whole private checkout before matching the project note.
2. Use a single writer. Close the session before switching computers. When the only change is an unstaged append to the tracked note, inspect the destination and the full addition in your private terminal. Type `sync` to commit and push that addition. Press Enter to leave it local. Unchanged notes need no prompt. This is a foreground workflow with no timer.
3. On the other computer, start with `--sync` to receive the update. The two clones only exchange changes through the private remote.

MCP 6 can create an untracked `.obsidian-mcp/ignore` on first use. Sync leaves that file local. Tracked edits to it and other untracked files still block sync.

**If sync stops**, check `git status`, `git diff` and `git diff --cached` inside the private checkout. Resolve unrelated edits, a different branch or local commits yourself before retrying. If the other machine published first, preserve the local addition, fetch and inspect both histories. A failed push can leave a local commit. Check `git log --oneline origin/main..HEAD` after fetching and verify the remote before retrying. Never force a push or discard edits to make sync proceed. If offline, start without `--sync` and review any edits manually later.

## 3. Shared skills from other authors

Codex reads `~/.agents/skills/<folder>`. If enabled, Claude Code reads `~/.claude/skills/<name>`, a link to that folder named after the skill's `name:`. Do not install a skill under `~/.codex/skills/` too.

Install each skill from the origin below, with the tool its author documents. For a dual setup, add the Claude Code link unless the Notes column excludes it. The [skill map](skills.md) says when to use each.

Origins were confirmed on GitHub on 2026-12-17 by each skill's folder and `name:`; upstream may be newer than what a machine has. An origin at a commit means the author removed the skill from the default branch: install it from that commit. Skills removed upstream keep a copy in `skills/` in this repository (MIT, see [THIRD_PARTY_NOTICES.md](../skills/THIRD_PARTY_NOTICES.md)). A "private copy" has no known public origin or license, so it is kept outside this repository.

| Skill (`name:`) | Folder | Origin | Notes |
| --- | --- | --- | --- |
| `anatomy` | `anatomy` | `wheresryan22/anatomy` | |
| `animate` | `animate` | `emilkowalski/skills` | |
| `animation-vocabulary` | `animation-vocabulary` | `emilkowalski/skills` | |
| `api-and-interface-design` | `api-and-interface-design` | `addyosmani/agent-skills` | |
| `apple-design` | `apple-design` | `emilkowalski/skills` | |
| `awwwards` | `awwwards` | private copy | Explicit-only in Codex |
| `brandkit` | `brandkit` | `Leonxlnx/taste-skill` at `b9ca2fd` | |
| `code-review` | `code-review` | `mattpocock/skills` | Not linked in Claude Code (built-in `/code-review`) |
| `design-taste-frontend` | `taste-skill` | `Leonxlnx/taste-skill` | Explicit-only in Codex |
| `diagnosing-bugs` | `diagnosing-bugs` | `mattpocock/skills` | |
| `find-animation-opportunities` | `find-animation-opportunities` | `emilkowalski/skills` | |
| `find-skills` | `find-skills` | `vercel-labs/skills` | |
| `floorplan` | `floorplan` | `haydenschmitty/floorplan` | |
| `image-to-code` | `image-to-code-skill` | `Leonxlnx/taste-skill` at `b9ca2fd` | Explicit-only in Codex |
| `imagegen-frontend-mobile` | `imagegen-frontend-mobile` | `Leonxlnx/taste-skill` at `b9ca2fd` | |
| `imagegen-frontend-web` | `imagegen-frontend-web` | `Leonxlnx/taste-skill` at `b9ca2fd` | |
| `impeccable` | `impeccable` | `pbakaus/impeccable` | Has hooks, see below |
| `improve-animations` | `improve-animations` | `emilkowalski/skills` | |
| `industrial-brutalist-ui` | `brutalist-skill` | `Leonxlnx/taste-skill` at `b9ca2fd` | |
| `jury` | `jury` | private copy | Explicit-only in Codex |
| `microsoft-foundry` | `microsoft-foundry` | `microsoft/azure-skills` | |
| `minimalist-ui` | `minimalist-skill` | `Leonxlnx/taste-skill` at `b9ca2fd` | |
| `observability-and-instrumentation` | `observability-and-instrumentation` | `addyosmani/agent-skills` | |
| `obsidian-markdown` | `obsidian-markdown` | `kepano/obsidian-skills` | |
| `pick-ui-library` | `pick-ui-library` | `emilkowalski/skills` | |
| `prototype` | `prototype` | `emilkowalski/skills` | |
| `review-animations` | `review-animations` | `emilkowalski/skills` | |
| `security-and-hardening` | `security-and-hardening` | `addyosmani/agent-skills` | |
| `stack-diagram` | `stack-diagram` | `caru-ini/stack-diagram` | |
| `stitch-design-taste` | `stitch-skill` | `Leonxlnx/taste-skill` at `b9ca2fd` | |
| `tdd` | `tdd` | `mattpocock/skills` | |
| `unslop` | `unslop` | `theclaymethod/unslop` | |

"Explicit-only in Codex" means the skill's `agents/openai.yaml` sets `allow_implicit_invocation: false`: Codex uses it only when called by name.

## 4. Plugins

Codex plugins enabled on purpose. Check `codex plugin list` rather than copying cache paths; marketplace IDs can change between versions, and provider plugins need account sign-in.

| Marketplace | Plugins |
| --- | --- |
| `openai-primary-runtime` | `documents`, `spreadsheets`, `presentations`, `pdf`, `template-creator` |
| `openai-bundled` | `browser`, `visualize`, `computer-use`, `codex-app-tools`, `unified-computer-use`, `chrome` |
| `openai-curated` | `gmail`, `github`, `google-drive` |
| `ponytail` | `ponytail` |

Install Ponytail in each configured client. For Codex, run

```sh
codex plugin marketplace add https://github.com/DietrichGebert/ponytail.git
codex plugin add ponytail@ponytail
```

Claude Code plugins synced from claude.ai are turned on or off in the app (Customize → Plugins); `enabledPlugins` in `~/.claude/settings.json` only applies to the CLI. Turned off because they repeat a job in the [skill map](skills.md) or make Claude Code behave unlike Codex: `superpowers` (its start hook forces a skill before every reply), `mattpocock-skills` (same `tdd`, `code-review`, `diagnosing-bugs` as the shared store), `engineering`, `design`, `design-skills`, `design-superpowers`, `frontend-design`, `humanizer` (`unslop`), `obsidian-notes` (`obsidian-markdown`) and `supabase-expert` (`supabase`).

Kept: `ponytail`, `skill-creator`, `claude-security`, `pdf-viewer`, `supabase`, `vercel`. Others that repeat nothing (data, product management, productivity…) stay only while they are used: each one adds skill descriptions to every session.

## 5. CLIs

| CLI | Why | Setup |
| --- | --- | --- |
| `codegraph` | [Optional code context](#code-context) for cross-module changes | `npm install -g @colbymchenry/codegraph@1.6.7` on machines that need it. |
| `openspec` | Spec-driven changes in projects that follow the [project standard](../skills/start-project/references/standard.md). Always run `openspec init` with `--scope project`; without it, 2.3.0 installs its skills globally. | `npm install -g @fission-ai/openspec@2.3.0`, then `openspec config set telemetry.enabled false`. Bump the version on purpose and update `start-project` with it. |

## 6. MCP servers

| Server | Current setup | Reproduction |
| --- | --- | --- |
| `codegraph` | Local stdio for one Git checkout | [Start a code session](#code-context). No global registration. |
| `project_notes` | Local restricted stdio, lead only | [Start a scoped session](#project-notes-over-mcp). It only exists in that process. |
| `xcode` | `xcrun mcpbridge` | On a Mac with Xcode: `codex mcp add xcode -- xcrun mcpbridge`. |
| `openaiDeveloperDocs` | `https://developers.openai.com/mcp` | Only if Codex does not supply it: `codex mcp add openaiDeveloperDocs --url https://developers.openai.com/mcp`. |
| `node_repl`, `computer-use` | App-bundled | App-managed; do not recreate from copied paths. |
| `remote-mcp-spike` | Project-specific, OAuth | Reconnect only if that project needs it. |

A listed server is not proof that it works: run `codex mcp list` and test one harmless call.

### Code context

Use [CodeGraph](https://github.com/colbymchenry/codegraph) when several packages or entry points share code. For small projects, start the usual client. Use a trusted Git checkout with Python 3.9+, Git, CodeGraph and the selected client on PATH. Tested on Linux with CodeGraph 1.6.7 and OpenCode 1.19.6. Check each machine before relying on it.

From the project root, choose one command. Use `sync` alone to prepare or refresh the index without starting a client.

```sh
ctx="$HOME/.agents/skills/start-project/scripts/code_context.py"
python3 "$ctx" codex
python3 "$ctx" opencode
python3 "$ctx" sync
```

```powershell
$ctx = "$HOME/.agents/skills/start-project/scripts/code_context.py"
py -3 $ctx codex
py -3 $ctx opencode
py -3 $ctx sync
```

The [launcher](../skills/start-project/scripts/code_context.py) builds an ignored `.codegraph/` on first use and syncs it on later launches. The MCP server watches edits during the session. After a branch switch, refresh before trusting results. No install hooks, project instructions or persistent MCP settings are written. Avoid duplicate servers and keep the client in the same checkout.

- **Lead with notes.** Add `--codegraph` to the [solo notes command](#project-notes-over-mcp). Existing read and capture permissions still apply. Keep the notes checkout separate. Never index it or share the lead session with workers.
- **Source only.** The launcher removes the notes lookup variables and disables CodeGraph telemetry. This is not a sandbox. Review existing client permissions and servers. Source returned to an agent can enter its model context.
- **Verify.** Run `python3 "$ctx" codex mcp get codegraph --json` or `python3 "$ctx" opencode mcp list` (PowerShell uses `py -3 $ctx`). Check the root and ask for callers of a known symbol. Compare `codegraph callers SYMBOL --json` and `codegraph impact SYMBOL --file PATH --json` with source and a relevant test. Confirm `git status --short` has no new changes.
- **Fallback.** If startup fails, use the ordinary client and search the source. Inspect an incomplete index before rebuilding it. From Agent Home, `TEST_CODEGRAPH=1 python3 -m unittest discover tests/engineering -p test_code_context.py` checks creation and refresh on disposable code.

### Isolated workers

Handle S and simple M changes directly. For a complex or risky M, agree the plan and the scope of delegation first. Start [orchestrate-change](../skills/orchestrate-change/SKILL.md) from a project-only Codex session. Codex owns the worktree and checks. Workers receive only approved excerpts. Never start a worker from a notes session.

**Model endpoint.** Choose the optional [Go pilot](#opencode-go-pilot) or supply the port of an approved host service exposing OpenAI-compatible streaming chat completions at `/v1` and two distinct model IDs. The writer returns patches for tests, code or documentation. The critic receives a fresh review packet. The lead checks and applies changes in a sibling worktree. No worker runs project commands. Keep provider keys and spend limits behind the service. There is no default provider or paid account. If the endpoint is unavailable, delegation stays off.

**macOS and Windows.** Use a local Docker Desktop context running Linux containers and Python 3.9+. Run the following from the Agent Home root. The build sends only the Dockerfile and requires access to the base images and npm. Rebuild when the Dockerfile changes.

On macOS, run these commands in a POSIX shell.

```sh
docker build -t agent-home-worker:1.19.6 - < skills/orchestrate-change/scripts/Dockerfile &&
TEST_DOCKER=1 python3 -m unittest discover -s tests/engineering -p test_go_gateway.py -k test_docker_desktop_relay -v
```

On Windows, run these commands in PowerShell.

```powershell
Get-Content -Raw skills/orchestrate-change/scripts/Dockerfile | docker build -t agent-home-worker:1.19.6 -
if ($LASTEXITCODE -ne 0) { throw 'Worker image build failed' }
$previous = $env:TEST_DOCKER
try {
    $env:TEST_DOCKER = '1'
    py -3 -m unittest discover -s tests/engineering -p test_go_gateway.py -k test_docker_desktop_relay -v
    if ($LASTEXITCODE -ne 0) { throw 'Worker relay check failed' }
} finally {
    $env:TEST_DOCKER = $previous
}
```

**What to expect.** Look for `test_docker_desktop_relay` with `ok` and one test run. A skip or zero tests leaves the device unverified. This opt-in test checks the local image and runs OpenCode 1.19.6 inside five disposable containers. It exercises both roles, quota exhaustion and interrupted responses for both roles. It uses synthetic inputs and simulates the Go service in memory. No account, provider key, vault or real project is needed. The separate `TEST_OPENCODE` switch runs the Linux Bubblewrap checks.

Select `--runtime docker` for subsequent worker runs. Each run has an empty temporary working directory, a read-only image and no host mounts. If no request reaches the relay, check the image, the local Docker context and [host.docker.internal](https://docs.docker.com/desktop/features/networking/) connectivity to the host loopback interface. Keep the listener on `127.0.0.1` and stop delegation until the check passes. Repeat on each device.

**Linux.** Select `--runtime bwrap` on a merged-/usr system with [Bubblewrap](https://github.com/containers/bubblewrap) and a trusted native OpenCode 1.19.6 executable on PATH. The npm shim alone will not run inside this boundary. The client reaches the service at `127.0.0.1`. The launcher exposes system binaries, libraries, the native CLI and disposable storage. Check the actual isolation with a loopback fixture from Agent Home.

```sh
TEST_OPENCODE=1 python3 -m unittest discover tests/engineering -p test_worker.py
```

**Boundaries.** Both modes start a fresh OpenCode process with external plugins off and tool permissions denied. The launcher passes no host credentials or notes settings to OpenCode. Network access remains available. Use a trusted endpoint restricted to the intended client, and verify its data policy before sending source. Review stdin manually. The launcher cannot redact a secret pasted into the task or distinguish two aliases of one model. Keep the notes launcher separate. Never run returned text as a command.

### Rehearse a review

Run the [scripted exercise](../tests/engineering/test_review_rehearsal.py) before a live trial. Python and Git are enough for the first command. All three commands use synthetic replies and require no account or key.

```sh
python3 -m unittest discover tests/engineering -p test_review_rehearsal.py -k test_scripted_review -v
TEST_OPENCODE=1 python3 -m unittest discover tests/engineering -p test_review_rehearsal.py -k test_bwrap_review -v
TEST_DOCKER=1 python3 -m unittest discover tests/engineering -p test_review_rehearsal.py -k test_docker_review -v
```

Choose the isolated command for your runtime after the [worker checks](#isolated-workers). On Windows, use the PowerShell block above with `test_review_rehearsal.py` and `test_docker_review`. Each selected command should run one test and report `ok`.

The exercise pins four checks in a disposable repository. A separate worktree contains a deliberately faulty implementation. For this exercise only, the first review sees the contract and diff before the lead runs the checks. The scripted critic requests changes. Only 34 fails among 0, 1, 34 and 35. The lead rejects a tool event and a patch that edits the checks, applies the single allowed repair and reruns the checks. The corrected diff and the committed branch each get a fresh review. The original checkout stays clean.

The isolated runs use four OpenCode sessions with a simulated upstream. They verify the handoffs and session boundaries. To measure independent detection, repeat the exercise with the [authorized live pilot](#opencode-go-pilot). Give the critic only the contract and seeded diff, keeping this walkthrough and the expected finding out of its input. Record the finding, correction rounds, elapsed time and quota changes. Keep real project material out until the live trial succeeds.

### OpenCode Go pilot

Use `--go` only after the owner has authorized the provider and data scope. This option starts a [temporary host relay](../skills/orchestrate-change/scripts/go_gateway.py) on a random loopback port for one invocation. It closes on exit. The existing `--port` and `--models` mode still works with a separately approved endpoint. Never combine those flags with `--go`.

1. In [Go settings](https://opencode.ai/docs/console/go/), check the subscription and disable extra usage (Use balance) and automatic top-ups. The launcher cannot inspect or change billing preferences. Check the [model catalog](https://opencode.ai/inference/go/v1/models) for availability and data handling before sharing source.
2. Have the host's secret manager supply `OPENCODE_GO_API_KEY` to the launcher. Keep it out of prompts, files, shell history, arguments and workers. A worker receives only a temporary local token. The relay forwards the OpenCode user agent and [one stable session ID](https://opencode.ai/docs/console/gateways) per conversation. It uses only the Go chat endpoint on `opencode.ai`.
3. From an ordinary project session, use the [worker commands](../skills/orchestrate-change/SKILL.md#worker-commands) with a curated task. Start with disposable text. For Docker Desktop, verify that `host.docker.internal` reaches the host loopback relay. If unreachable, stop and check the local runtime. Never expose the relay on the LAN.
4. Confirm the writer can propose a patch, then check whether the critic flags a deliberately wrong result. Compare usage in the console before and after the task. Recheck both roles on each device before trusting them with a project.

| Role | Model ID | Output |
| --- | --- | --- |
| Implement | `glm-5.3` | Tests, code or documentation as a patch |
| Review | `kimi-k3.1-pro` | Independent verdict and findings |

The relay checks rolling, weekly and monthly usage before each inference. Each launch permits two requests including auxiliary work, up to 8,192 output tokens each. These are local safeguards. Concurrent clients can consume quota between a usage check and generation. Only account settings prevent paid overage. No automatic top-up, alternate model or provider retry is requested by the relay.

On exhaustion, record the latest reset among the blocked windows and wait. On a timeout, invalid stream or provider error, discard partial output and check usage before another authorized run. A failed review leaves the group unapproved. Keep the worktree and correction count intact.

The following Linux check uses the real CLI and an in-memory provider fixture. No subscription or provider key is needed.

```sh
TEST_OPENCODE=1 python3 -m unittest discover tests/engineering -p test_go_gateway.py
```

## 7. Hooks and local preferences

- `impeccable` has a global `PostToolUse` and a `Stop` hook in Codex that call `~/.agents/skills/impeccable/scripts/impeccable` by absolute path. Rebuild them for each machine; do not copy `~/.codex/hooks.json`.
- Ponytail hooks are plugin-managed.
- Claude Code has no global hooks. Projects configured for Claude Code can use the project `PreToolUse` hook for approved tests. It covers selected Claude editing tools only. Codex relies on the project rule, a diff against the approved commit and PR review.
- Model, approval, sandbox, notifications and connector permissions are local preferences and are not replicated here.

## Check

For a fresh Mac or Windows PC, follow the [device checks](device-checks.md). The default command checks skill links and Codex discovery. Add `--integrations` for disposable tests.

Run the read-only check from Agent Home after setup and whenever you add or remove a skill. It always compares the shared store with this guide, the skill map and the repository, and verifies the Codex instructions link.

| Command | Claude Code links |
| --- | --- |
| `python3 scripts/check-skills.py` | Check when `~/.claude/skills` exists. An empty directory or dangling link still counts. |
| `python3 scripts/check-skills.py --profile codex` | Skip even if an old Claude directory remains. |
| `python3 scripts/check-skills.py --profile both` | Require the directory and all expected links. Use this after setting up both clients. |

The checker reports mismatches and exits with status 1. It never installs or repairs links. Verify discovery separately in a fresh session of each configured client. For Codex, `codex debug prompt-input "hi"` lists the loaded skills without a model call. Look for all four authored skills.
