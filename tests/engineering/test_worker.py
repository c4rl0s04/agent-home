"""Offline worker contract. Optional live run uses a loopback fixture, never a paid model."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "skills/orchestrate-change/scripts/worker.py"
spec = importlib.util.spec_from_file_location("worker", SCRIPT)
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)


class WorkerTests(unittest.TestCase):
    def test_require_distinct_models_and_bound_corrections(self):
        for models, attempt in [(("a", "A"), 0), (("a", "b"), -1), (("a", "b"), 3),
                                (("a", "{env:SECRET}"), 0)]:
            with self.assertRaises(ValueError):
                worker.request("review", *models, attempt, "task")
        self.assertEqual(worker.request("review", "one", "two", 2, "task")[0], "two")
        self.assertEqual(worker.request("implement", "one", "two", 0, "task")[0], "one")

    def test_fresh_session_per_launch_and_no_key_in_docker_arguments(self):
        sessions = set()
        for _ in range(2):
            cmd, env = worker.launch("docker", "writer", 1234)
            self.assertNotIn("apiKey", " ".join(cmd))
            config = json.loads(env["OPENCODE_CONFIG_CONTENT"])
            sessions.add(config["provider"]["worker"]["options"]["headers"]["x-opencode-session"])
        self.assertEqual(len(sessions), 2)

    def test_sandbox_or_stop(self):
        with patch.dict(os.environ, {"AGENT_NOTES_DIR": "/private", "GH_TOKEN": "fixture",
                                     "OPENCODE_CONFIG_CONTENT": "private-config"}):
            cmd, env = worker.launch("docker", "writer", 1234)
            self.assertFalse({"--mount", "-v", "--privileged", "--env-file"} & set(cmd))
            self.assertIn("--read-only", cmd)
            self.assertIn("--pure", cmd)
            self.assertNotIn("fixture", repr((cmd, env)))
            self.assertNotIn("private-config", repr((cmd, env)))
            self.assertNotIn("/private", repr((cmd, env)))
            with patch("shutil.which", return_value=None), self.assertRaises(ValueError):
                worker.launch("bwrap", "writer", 1234)

    def test_reject_incomplete_failed_or_tool_responses(self):
        text = {"type": "text", "part": {"text": "VERDICT: PASS"}}
        stop = {"type": "step_finish", "part": {"reason": "stop"}}
        for events in ([text], [stop], [text, {"type": "error"}, stop],
                       [text, {"type": "tool_use"}, stop],
                       [text, {"type": "step_finish", "part": {"reason": "length"}}]):
            with self.assertRaises(ValueError):
                worker.answer("review", "\n".join(map(json.dumps, events)))
        output = "\n".join(map(json.dumps, [text, stop]))
        self.assertEqual(worker.answer("review", output), "VERDICT: PASS")
        self.assertEqual(worker.answer("implement", output.replace("VERDICT: PASS", "+value  ")), "+value  ")
        with self.assertRaises(ValueError):
            worker.answer("review", output.replace("PASS", "MAYBE"))

    @unittest.skipUnless(os.getenv("TEST_OPENCODE") == "1", "requires Linux, bwrap and native OpenCode")
    def test_real_opencode_without_host_access(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "notes"
            path.write_text("vault-canary")
            command, env = worker.launch("bwrap", "writer", 1234)
            # Same filesystem boundary, probe from inside without asking a model.
            probe = command[:command.index("--")] + ["--", "/usr/bin/test", "!", "-e", str(path)]
            subprocess.run(probe, env=env, check=True, timeout=10)
            requests = []
            sessions = []
            patches = ["--- a/label\n+++ b/label\n@@ -1 +1 @@\n-old\n+" + value + "\n"
                       for value in ("wrong", "fixed")]

            class Fixture(BaseHTTPRequestHandler):
                def do_POST(self):
                    body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                    requests.append(body)
                    sessions.append(self.headers.get("x-opencode-session"))
                    task = str(body["messages"][-1])
                    if body["model"] == "critic":
                        reply = ("VERDICT: CHANGES\n[blocking] label:1 expected fixed" if "+wrong" in task
                                 else "VERDICT: PASS")
                    else:
                        reply = patches[int("retry" in task)]
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    for delta, reason in [({"role": "assistant", "content": reply}, None), ({}, "stop")]:
                        choice = {"index": 0, "delta": delta, "finish_reason": reason}
                        chunk = {"id": "test", "object": "chat.completion.chunk", "created": 1,
                                 "model": body["model"], "choices": [choice]}
                        self.wfile.write(("data: " + json.dumps(chunk) + "\n\n").encode())
                    self.wfile.write(b"data: [DONE]\n\n")

                def log_message(self, *args):
                    pass

            with ThreadingHTTPServer(("127.0.0.1", 0), Fixture) as server:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    def ask(role, task, attempt=0):
                        start = len(sessions)
                        result = subprocess.run(
                            [sys.executable, str(SCRIPT), role, "--runtime", "bwrap", "--round", str(attempt),
                             "--port", str(server.server_port), "--models", "writer", "critic"],
                            env=dict(os.environ, AGENT_NOTES_DIR=temp, GH_TOKEN="token-canary"),
                            input=task, text=True, capture_output=True, timeout=90, cwd=work)
                        self.assertEqual(result.returncode, 0, result.stderr)
                        self.assertEqual(len(set(sessions[start:])), 1)
                        self.assertTrue(sessions[start])
                        self.assertNotIn(sessions[start], sessions[:start])
                        return result.stdout

                    source, work = Path(temp) / "source", Path(temp) / "review"

                    def git(*args, cwd=source, data=None):
                        return subprocess.check_output(["git", *args], cwd=cwd, input=data, text=True,
                                                       stderr=subprocess.PIPE, timeout=15)

                    source.mkdir()
                    git("init", "-q")
                    (source / "label").write_text("old\n")
                    git("add", "label")
                    git("-c", "user.name=Fixture", "-c", "user.email=test@example.com",
                        "-c", "commit.gpgsign=false", "commit", "-qm", "base")
                    git("worktree", "add", "--detach", str(work))
                    for attempt, value in enumerate(("wrong", "fixed")):
                        proposal = ask("implement", "public-task " + ("retry" if attempt else "initial"), attempt)
                        self.assertEqual(proposal, patches[attempt])
                        self.assertEqual(git("diff", cwd=work), "")
                        git("apply", "--check", "-", cwd=work, data=proposal)
                        git("apply", "-", cwd=work, data=proposal)
                        self.assertEqual((work / "label").read_text(), value + "\n")
                        review = ask("review", "Expected fixed\n" + git("diff", cwd=work), attempt)
                        if attempt == 0:
                            self.assertTrue(review.startswith("VERDICT: CHANGES"))
                            git("restore", "label", cwd=work)
                        else:
                            self.assertEqual(review.strip(), "VERDICT: PASS")
                    self.assertEqual((source / "label").read_text(), "old\n")
                    self.assertEqual(git("status", "--porcelain"), "")
                    self.assertEqual(git("rev-parse", "HEAD"), git("rev-parse", "HEAD", cwd=work))
                finally:
                    server.shutdown()
                    thread.join()
            self.assertEqual({q["model"] for q in requests}, {"writer", "critic"})
            self.assertTrue(all(not q.get("tools") for q in requests))
            self.assertIn("public-task", str(requests))
            self.assertNotIn("public-task", str([q for q in requests if q["model"] == "critic"]))
            for value in (temp, "vault-canary", "token-canary"):
                self.assertNotIn(value, str(requests))
