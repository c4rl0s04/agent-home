"""Checks the start-project protected-tests hook: committed tests are approved and blocked, drafts are not."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[2] / "skills/start-project/templates/.claude/hooks/protect-approved-tests.py"


def git(project, *args):
    subprocess.run(["git", "-C", str(project), *args], check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
                            GIT_COMMITTER_EMAIL="t@t"))


def commit(project, *paths):
    for path in paths:
        target = project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("x\n")
    git(project, "add", *paths)
    git(project, "commit", "-qm", "approve")


def run_hook(project, tool, file_path, *protected):
    payload = {"hook_event_name": "PreToolUse", "tool_name": tool,
               "tool_input": {"file_path": str(file_path)}, "cwd": str(project)}
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project))
    return subprocess.run([sys.executable, str(HOOK), *protected], input=json.dumps(payload),
                          capture_output=True, text=True, env=env)


class ProtectApprovedTestsHook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.project = Path(self.tmp.name).resolve()
        (self.project / "tests/acceptance").mkdir(parents=True)
        (self.project / "src").mkdir()
        git(self.project, "init", "-q")
        commit(self.project, "tests/acceptance/test_x.py")

    def tearDown(self):
        self.tmp.cleanup()

    def test_blocks_edit_and_write_inside_default_path(self):
        for tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"):
            result = run_hook(self.project, tool, self.project / "tests/acceptance/test_x.py")
            self.assertEqual(result.returncode, 2, tool)
            self.assertIn("approved test", result.stderr)

    def test_blocks_relative_and_dotdot_paths(self):
        for path in ("tests/acceptance/test_x.py", "src/../tests/acceptance/test_x.py"):
            self.assertEqual(run_hook(self.project, "Write", path).returncode, 2, path)

    def test_allows_files_outside_protected_paths(self):
        for path in ("src/app.py", "tests/unit/test_y.py", "tests/acceptance-notes.md"):
            self.assertEqual(run_hook(self.project, "Edit", self.project / path).returncode, 0, path)

    def test_allows_drafts_not_yet_committed(self):
        (self.project / "tests/acceptance/test_draft.py").write_text("draft\n")
        for path in ("tests/acceptance/test_draft.py", "tests/acceptance/test_new.py"):
            self.assertEqual(run_hook(self.project, "Write", self.project / path).returncode, 0, path)
        git(self.project, "add", "tests/acceptance/test_draft.py")  # staged is still a draft
        self.assertEqual(run_hook(self.project, "Edit", "tests/acceptance/test_draft.py").returncode, 0)

    def test_blocks_draft_once_committed(self):
        commit(self.project, "tests/acceptance/test_draft.py")
        self.assertEqual(run_hook(self.project, "Edit", "tests/acceptance/test_draft.py").returncode, 2)

    def test_blocks_everything_outside_git(self):
        with tempfile.TemporaryDirectory() as plain:
            plain = Path(plain).resolve()
            result = run_hook(plain, "Write", plain / "tests/acceptance/test_new.py")
            self.assertEqual(result.returncode, 2)

    def test_uses_paths_given_as_arguments(self):
        commit(self.project, "e2e/a.spec.ts")
        self.assertEqual(run_hook(self.project, "Edit", self.project / "e2e/a.spec.ts", "e2e/").returncode, 2)
        self.assertEqual(run_hook(self.project, "Edit", self.project / "tests/acceptance/t.py", "e2e/").returncode, 0)

    def test_ignores_tools_without_a_file_path(self):
        payload = {"tool_name": "Bash", "tool_input": {"command": "ls"}, "cwd": str(self.project)}
        result = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload),
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)

    def test_blocks_on_unreadable_input(self):
        result = subprocess.run([sys.executable, str(HOOK)], input="not json", capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
