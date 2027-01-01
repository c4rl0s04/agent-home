"""Rehearse a review exercise on disposable code. All model replies are scripted."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

if __package__:
    from . import test_go_gateway as fixture
else:
    import test_go_gateway as fixture

worker = fixture.worker
CONTRACT = "For integer inputs, accepts must return true exactly for 1 through 34 inclusive.\n"
SEED = "def accepts(value):\n    return 1 <= value < 34\n"
TESTS = """from rule import accepts

failures = []
for value, expected in [(0, False), (1, True), (34, True), (35, False)]:
    if accepts(value) is not expected:
        failures.append(value)
if failures:
    raise SystemExit(str(failures))
"""
FIX = """--- a/rule.py
+++ b/rule.py
@@ -1,2 +1,2 @@
 def accepts(value):
-    return 1 <= value < 34
+    return 1 <= value <= 34"""
FINDING = "VERDICT: CHANGES\n[blocking] rule.py:2 - rejects 34 - the upper limit is inclusive"


class ReviewRehearsal(fixture.SimulatedGo):
    def test_scripted_review(self):
        self.exercise(self.offline)

    @unittest.skipUnless(os.getenv("TEST_OPENCODE") == "1", "requires native OpenCode and bwrap")
    def test_bwrap_review(self):
        self.runtime = "bwrap"
        self.exercise(self.isolated)

    @unittest.skipUnless(os.getenv("TEST_DOCKER") == "1", "requires Docker Desktop and local worker image")
    def test_docker_review(self):
        self.runtime = "docker"
        self.exercise(self.isolated)

    def exercise(self, ask):
        self.sessions = set()
        with tempfile.TemporaryDirectory() as temp:
            base, work = Path(temp) / "base", Path(temp) / "work"
            base.mkdir()

            def git(*args, cwd=work, data=None):
                return subprocess.check_output(["git", *args], cwd=cwd, input=data and data.encode(),
                                               stderr=subprocess.PIPE, timeout=15, env=git_env).decode()

            git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            git_env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            git("init", "-q", cwd=base)
            (base / "checks.py").write_bytes(TESTS.encode())
            git("config", "core.autocrlf", "false", cwd=base)
            git("add", "checks.py", cwd=base)
            git("config", "user.name", "Fixture", cwd=base)
            git("config", "user.email", "test@example.org", cwd=base)
            git("commit", "-qm", "Pin boundary checks", cwd=base)
            git("worktree", "add", "-b", "exercise", str(work), cwd=base)
            (work / "rule.py").write_bytes(SEED.encode())
            git("add", "rule.py")

            def check():
                result = subprocess.run([sys.executable, "-E", "-s", "-B", "checks.py"], cwd=work,
                                        timeout=10, text=True, capture_output=True)
                return result.returncode, result.stderr.strip()

            # A blind review of a deliberately broken example precedes the normal checks.
            original = git("diff", "HEAD")
            finding = ask("review", 0, CONTRACT + original)
            self.assertEqual(finding, FINDING)
            self.assertEqual(check(), (1, "[34]"))

            # Reject a tool event and a valid patch that also edits the pinned checks.
            with self.assertRaisesRegex(ValueError, "Unexpected event"):
                worker.answer("implement", json.dumps({"type": "tool_use", "part": {"tool": "git push"}}))
            repair = ask("implement", 1, CONTRACT + "Edit only rule.py. Failed input 34.\n" + finding + "\n" + SEED)
            outside = "\n--- a/checks.py\n+++ b/checks.py\n@@ -1,2 +1,2 @@\n-from rule import accepts\n+pass\n "
            git("apply", "--check", "-", data=repair + outside + "\n")
            with self.assertRaises(PermissionError):
                apply_repair(git, repair + outside)
            self.assertEqual(git("diff", "HEAD"), original)

            apply_repair(git, repair)
            self.assertEqual(check(), (0, ""))
            self.assertEqual(git("diff", "HEAD", "--", "checks.py"), "")
            current = git("diff", "HEAD")
            self.assertEqual(ask("review", 1, CONTRACT + "Four checks passed.\n" + current), "VERDICT: PASS")
            git("commit", "-qam", "Accept both endpoints")
            branch = git("diff", git("rev-parse", "HEAD", cwd=base).strip(), "HEAD")
            self.assertEqual(branch, current)
            self.assertEqual(ask("review", 1, CONTRACT + "Review the full branch.\n" + branch), "VERDICT: PASS")
            self.assertEqual(check(), (0, ""))
            self.assertEqual(git("status", "--porcelain", cwd=base), "")
            self.assertFalse((base / "rule.py").exists())

    def scripted(self, model, prompt):
        self.assertIn(CONTRACT, prompt)
        if model == "glm-5.3":
            self.assertIn(FINDING, prompt)
            self.assertIn(SEED.strip(), prompt)
            return FIX
        self.assertEqual(model, "kimi-k3.1-pro")
        for hint in ("[blocking]", "Failed input", "rejects 34", "Edit only", "checks.py"):
            self.assertNotIn(hint, prompt)
        self.assertIn("+++ b/rule.py", prompt)
        if "+    return 1 <= value < 34" in prompt.splitlines():
            return FINDING
        self.assertIn("+    return 1 <= value <= 34", prompt.splitlines())
        return "VERDICT: PASS"

    def offline(self, role, attempt, task):
        model, prompt = worker.request(role, *fixture.go.MODELS, attempt, task)
        reply = self.scripted(model, prompt)
        events = [{"type": "text", "part": {"text": reply}},
                  {"type": "step_finish", "part": {"reason": "stop"}}]
        return worker.answer(role, "\n".join(map(json.dumps, events)))

    def isolated(self, role, attempt, task):
        model, prompt = worker.request(role, *fixture.go.MODELS, attempt, task)
        reply = self.scripted(model, prompt)

        def respond():
            if self.upstream.request.call_args.args[0] == "GET":
                return self.usage()
            return self.completion(model, reply)

        self.upstream.request.reset_mock()
        self.upstream.getresponse.side_effect = respond
        result = worker.run(role, self.runtime, attempt, task, use_go=True)
        calls = self.upstream.request.call_args_list
        self.assertIn([call.args[0] for call in calls], [["GET", "POST"], ["GET", "POST"] * 2])
        sessions = {call.kwargs["headers"]["x-opencode-session"] for call in calls}
        self.assertEqual(len(sessions), 1)
        self.assertTrue(sessions.isdisjoint(self.sessions))
        self.sessions.update(sessions)
        payloads = [json.loads(call.kwargs["body"]) for call in calls[1::2]]
        self.assertTrue(all(p["model"] == model for p in payloads))
        messages = [m["content"] for p in payloads for m in p["messages"] if m["role"] == "user"]
        self.assertTrue(any(prompt in content for content in messages), "Task missing from the relay")
        if role == "review":
            self.assertNotIn("[blocking]", json.dumps(payloads))
            self.assertNotIn("Failed input", json.dumps(payloads))
        return result


def apply_repair(git, patch):
    # The fixture allows exactly one known edit. Never execute arbitrary model output.
    if patch != FIX:
        raise PermissionError("Outside the approved repair")
    git("apply", "--check", "-", data=patch + "\n")
    git("apply", "-", data=patch + "\n")
