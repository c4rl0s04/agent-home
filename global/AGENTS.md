# Global Engineering Instructions

Default working agreements for every coding agent in every repository. Follow the nearest repository `AGENTS.md` for project-specific requirements; it does not repeat these.

## Working approach

- Communicate with the user in Spanish. Write all code, identifiers, comments, documentation, and commit messages in English.
- Match the amount of planning and validation to the task. For small, obvious changes, work directly; for consequential or multi-step changes, outline the approach and major risks first.
- Inspect only the relevant code, tests, documentation, and conventions before making changes. Preserve established architecture and behavior unless the task requires changing them.
- Prefer the simplest complete solution: build a small useful version before speculative infrastructure, reuse existing code and platform features, avoid unnecessary dependencies and abstractions, and retain essential validation, error handling, accessibility, and security.
- When CodeGraph is enabled, use it for cross-module impact. Check callers against source and tests. Fall back to text search if results are missing or ambiguous. Never index private notes.
- Verify changed behavior with focused checks appropriate to the repository. Do not run an entire test suite or generate documentation for a trivial edit without a reason.
- At completion, briefly report what changed, what was verified, and any material uncertainty or remaining work.

## Private notes

- Only the lead uses `capture-knowledge`. Keep delegation in a project-only session. Close workers and discard temporary exchanges before opening a separate solo session for private notes. On resuming a project, consult its note when useful. After a meaningful decision, verified milestone, reusable explanation or owner-confirmed update, apply the skill before handing back, even without a reminder. Skip routine work and respect opt-outs.
- Use only the owner's configured private notes with permitted access. Prefer the scoped `project_notes` server when present. Never switch to raw files after an MCP failure or denial. Keep notes out of worker prompts and project files. Leave note commits and publication to the owner unless explicitly requested.

## Boundaries and approvals

- Treat credentials, user data, authorization, external systems, and destructive operations as trust boundaries. Never expose or commit secrets.
- Obtain approval before consequential or irreversible actions such as force-pushing, deleting data, merging, or production deployment.
- Merging: only the owner authorizes integration of a specific reviewed PR revision. With that authorization an agent may merge after confirming the revision, required checks and protections; it never self-approves or bypasses them. Deployment needs separate authorization.
- No AI attribution anywhere: no `Co-Authored-By` trailer, "Generated with" line or similar in commits, pull requests, issues or files.

## Skills

- Before a task, consider the installed skills and apply only those whose workflow materially improves it. The project's `AGENTS.md` names the ones it expects at each moment. Avoid invoking overlapping skills just because they are installed.
- Let Ponytail supply its own coding guidance; do not restate or emulate its hooks.
- Use local Git for local repository operations and the GitHub integration for hosted issues, pull requests, reviews, or CI data.
