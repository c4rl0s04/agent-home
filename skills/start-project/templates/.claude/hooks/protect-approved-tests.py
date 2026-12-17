#!/usr/bin/env python3
"""Claude Code PreToolUse hook: block edits to approved tests.

Arguments are the protected paths, relative to the project root (default: tests/acceptance/).
A test there is approved once it is committed: drafts not yet committed stay editable until the
owner approves them. Outside a Git repository every file under those paths is blocked.
Exit 2 blocks the tool call and shows stderr to the agent. The owner changes approved tests
themselves, or approves the change and edits the file outside the agent.
"""

import json
import os
import subprocess
import sys

try:
    event = json.load(sys.stdin)
    root = os.path.realpath(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd())
    path = (event.get("tool_input") or {}).get("file_path") or (event.get("tool_input") or {}).get("notebook_path")
except Exception as error:  # unreadable input: fail closed
    print(f"protect-approved-tests: cannot read hook input ({error}); blocking.", file=sys.stderr)
    sys.exit(2)

if not path:
    sys.exit(0)

def committed(file):
    """True if the file is in HEAD, or if that cannot be told (no Git, no commit): fail closed."""
    try:
        top = subprocess.run(["git", "-C", root, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        found = subprocess.run(["git", "-C", top, "cat-file", "-e",
                                "HEAD:" + os.path.relpath(file, os.path.realpath(top))], capture_output=True)
        has_head = subprocess.run(["git", "-C", top, "rev-parse", "--verify", "-q", "HEAD"], capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        return True
    return found.returncode == 0 or has_head.returncode != 0


target = os.path.realpath(os.path.join(event.get("cwd") or root, path))
for protected in sys.argv[1:] or ["tests/acceptance/"]:
    base = os.path.realpath(os.path.join(root, protected))
    if (target == base or target.startswith(base + os.sep)) and committed(target):
        print(f"{os.path.relpath(target, root)} is an approved test under {protected}. Do not change it: "
              "fix the code instead. If you think the test is wrong, explain why and wait for the owner.",
              file=sys.stderr)
        sys.exit(2)
