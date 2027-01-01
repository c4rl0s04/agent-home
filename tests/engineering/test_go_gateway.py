"""Exercise the local Go relay with synthetic provider responses only."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/orchestrate-change/scripts"
with patch.object(sys, "path", [str(SCRIPTS), *sys.path]):
    import go_gateway as go
    import worker


class Reply(io.BytesIO):
    def __init__(self, data, status=200):
        super().__init__(data)
        self.status = status

    def getheader(self, name):
        return "text/event-stream"


class SimulatedGo(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, OPENCODE_GO_API_KEY="provider-canary")
        env.start()
        self.addCleanup(env.stop)
        fake = patch.object(go, "HTTPSConnection")
        self.connect = fake.start()
        self.addCleanup(fake.stop)
        self.replies = []
        self.upstream = self.connect.return_value
        self.upstream.getresponse.side_effect = lambda: self.replies.pop(0)
        self.model = "glm-5.3"

    def usage(self, percent=4):
        meters = {name: {"status": "ok", "percent": 1, "resetsAt": "2027-01-08T12:00:00Z"}
                  for name in ("rolling", "weekly", "monthly")}
        meters["weekly"]["percent"] = percent
        if percent == 100:
            meters["weekly"]["status"] = "rate-limited"
        return Reply(json.dumps({"usage": meters}).encode())

    def completion(self, model, reply, complete=True):
        frames = []
        for delta, reason in [({"role": "assistant", "content": reply}, None), ({}, "stop")]:
            choice = {"index": 0, "delta": delta, "finish_reason": reason}
            chunk = {"id": "test", "object": "chat.completion.chunk", "created": 1,
                     "model": model, "choices": [choice]}
            frames.append("data: " + json.dumps(chunk) + "\n\n")
        if complete:
            frames.append("data: [DONE]\n\n")
        return Reply("".join(frames).encode())


class Gateway(SimulatedGo):
    def send(self, relay, model=None, session="ses_test", token=None):
        client = HTTPConnection("127.0.0.1", relay.server_port, timeout=4)
        self.addCleanup(client.close)
        body = {"model": model or self.model, "messages": [{"role": "user", "content": "test"}],
                "stream": True, "max_tokens": 50000}
        client.request("POST", "/v1/chat/completions", json.dumps(body),
                       {"Authorization": "Bearer " + (token or relay.token),
                        "x-opencode-session": session, "User-Agent": "opencode/1.19.6"})
        response = client.getresponse()
        return response.status, response.read()

    def test_requires_credentials_and_explicit_go_selection(self):
        for args in (["--go"], ["--go", "--port", "1"], ["--go", "--models", "a", "b"], []):
            result = subprocess.run([sys.executable, str(SCRIPTS / "worker.py"), "review",
                                     "--runtime", "docker", *args], input="task", capture_output=True,
                                    text=True, timeout=5, env=dict(os.environ, OPENCODE_GO_API_KEY=""))
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)
            self.assertIn("OPENCODE_GO_API_KEY" if args == ["--go"] else "usage:", result.stderr)

    def test_pins_model_session_and_provider(self):
        stream = b'data: {"choices":[]}\n\ndata: [DONE]\n\n'
        self.replies.extend([self.usage(), Reply(stream)])
        with go.gateway(self.model, "ses_test") as relay:
            for changed in ({"token": "wrong"}, {"session": "other"}, {"model": "kimi-k3.1-pro"}):
                self.assertGreaterEqual(self.send(relay, **changed)[0], 400)
            self.connect.assert_not_called()
            self.assertEqual(self.send(relay), (200, stream))
            self.assertNotIn("provider-canary", repr(worker.launch("docker", self.model,
                             relay.server_port, "ses_test", relay.token)))
        self.assertEqual([call.args[0] for call in self.connect.call_args_list], ["opencode.ai"] * 2)
        usage, post = self.upstream.request.call_args_list
        self.assertEqual(usage.args[:2], ("GET", "/inference/go/v1/usage"))
        self.assertEqual(post.args[:2], ("POST", "/inference/go/openai/v1/chat/completions"))
        self.assertEqual(json.loads(post.kwargs["body"])["max_tokens"], 8192)
        headers = post.kwargs["headers"]
        self.assertEqual(headers["Authorization"], "Bearer provider-canary")
        self.assertEqual(headers["User-Agent"], "opencode/1.19.6")
        self.assertEqual(headers["x-opencode-session"], "ses_test")

    def test_exhaustion_or_bad_usage_blocks_inference(self):
        for reply, reason in [(self.usage(100), "weekly.*2027-01-08"), (Reply(b"{}"), "usage"),
                              (self.usage(101), "usage"), (Reply(b"private", 401), "401")]:
            self.replies.append(reply)
            with self.assertRaisesRegex(go.GoError, reason):
                with go.gateway(self.model, "ses_test") as relay:
                    self.assertGreaterEqual(self.send(relay)[0], 400)
        self.assertEqual(self.upstream.request.call_count, 4)

    def test_wait_for_last_exhausted_window(self):
        meters = json.loads(self.usage(100).read())["usage"]
        meters["rolling"] = {"status": "rate-limited", "percent": 100, "resetsAt": "2027-01-01T22:00:00Z"}
        meters["monthly"] = {"status": "ok", "percent": 100, "resetsAt": "2027-02-01T12:00:00Z"}
        with self.assertRaisesRegex(go.GoError, "monthly.*2027-02-01"):
            go.check_usage(Reply(json.dumps({"usage": meters}).encode()))

    def test_upstream_error_never_replays_or_exposes_error_body(self):
        for code in (302, 429, 503):
            self.replies.extend([self.usage(), Reply(b"private", code)])
            with self.assertRaisesRegex(go.GoError, str(code)):
                with go.gateway(self.model, "ses_test") as relay:
                    for _ in range(2):
                        status, data = self.send(relay)
                        self.assertGreaterEqual(status, 400)
                        self.assertNotIn(b"private", data)
        self.assertEqual(self.upstream.request.call_count, 6)

    def test_request_budget_and_malformed_stream(self):
        for _ in range(2):
            self.replies.extend([self.usage(), Reply(b"data: [DONE]\n\n")])
        with self.assertRaisesRegex(go.GoError, "budget"):
            with go.gateway(self.model, "ses_test") as relay:
                self.assertEqual(self.send(relay)[0], 200)
                self.assertEqual(self.send(relay)[0], 200)
                self.assertGreaterEqual(self.send(relay)[0], 400)
        self.assertEqual(self.upstream.request.call_count, 4)
        self.replies.extend([self.usage(), Reply(b'data: {"error":"private"}\n\ndata: [DONE]\n\n')])
        with self.assertRaisesRegex(go.GoError, "stream"):
            with go.gateway(self.model, "ses_test") as relay:
                self.assertNotIn(b"private", self.send(relay)[1])

    def test_docker_client_keeps_home_and_excludes_provider_secret(self):
        with patch.dict(os.environ, HOME="/host-profile"):
            with go.gateway(self.model, "ses_test") as relay:
                cmd, env = worker.launch("docker", self.model, relay.server_port, "ses_test", relay.token)
                self.assertEqual(env["HOME"], "/host-profile")
                self.assertIn("HOME=/tmp", cmd)
                self.assertNotIn(relay.token, repr(cmd))
                self.assertNotIn("OPENCODE_GO_API_KEY", env)
        with self.assertRaises(go.GoError):
            with go.gateway("unknown", "ses_test"):
                self.fail("unexpected model")

    def test_timeout_and_incomplete_stream_fail_closed(self):
        self.replies.extend([self.usage(), Reply(b'data: {"choices":[]}\n\n')])
        with self.assertRaisesRegex(go.GoError, "stream"):
            with go.gateway(self.model, "ses_test") as relay:
                self.send(relay)
        self.upstream.getresponse.side_effect = TimeoutError
        with self.assertRaisesRegex(go.GoError, "timeout"):
            with go.gateway(self.model, "ses_test") as relay:
                self.assertGreaterEqual(self.send(relay)[0], 400)

    def test_docker_prerequisites(self):
        linux = subprocess.CompletedProcess([], 0, stdout="linux\n")
        windows = subprocess.CompletedProcess([], 0, stdout="windows\n")
        failed = subprocess.CompletedProcess([], 1, stderr="private diagnostic")
        with patch.object(subprocess, "run", return_value=linux) as run:
            self.require_docker()
            self.assertEqual([call.args[0][1] for call in run.call_args_list], ["info", "image"])
            for call in run.call_args_list:
                self.assertNotIn("OPENCODE_GO_API_KEY", call.kwargs["env"])
        for responses, message in [([FileNotFoundError()], "Docker CLI"), ([failed], "Docker Desktop"),
                                   ([subprocess.TimeoutExpired("docker", 15)], "did not respond"),
                                   ([windows], "Linux containers"), ([linux, failed], "agent-home-worker:1.19.6")]:
            with self.subTest(message=message), patch.object(subprocess, "run", side_effect=responses):
                with self.assertRaisesRegex(AssertionError, message) as failure:
                    self.require_docker()
                self.assertNotIn("private diagnostic", str(failure.exception))

    def require_docker(self):
        image = "agent-home-worker:1.19.6"
        _, env = worker.launch("docker", self.model, 1234)

        def probe(*args):
            try:
                return subprocess.run(["docker", *args], env=env, capture_output=True, text=True, timeout=15)
            except OSError:
                self.fail("Docker CLI unavailable. Install Docker Desktop and check PATH.")
            except subprocess.TimeoutExpired:
                self.fail("Docker Desktop did not respond within 15 seconds.")

        engine = probe("info", "--format", "{{.OSType}}")
        self.assertEqual(engine.returncode, 0, "Start Docker Desktop and check the local context.")
        self.assertEqual(engine.stdout.strip(), "linux", "Switch Docker Desktop to Linux containers.")
        result = probe("image", "inspect", "--format", "{{.Os}}", image)
        self.assertTrue(result.returncode == 0 and result.stdout.strip() == "linux",
                        f"Build {image} locally from the worker Dockerfile before testing.")

    @unittest.skipUnless(os.getenv("TEST_DOCKER") == "1", "requires Docker Desktop and local worker image")
    def test_docker_desktop_relay(self):
        self.require_docker()
        self.exercise_cli("docker")

    @unittest.skipUnless(os.getenv("TEST_OPENCODE") == "1", "requires native OpenCode and bwrap")
    def test_cli_to_gateway_with_both_model_roles(self):
        self.exercise_cli("bwrap")

    def exercise_cli(self, runtime):
        # Only the upstream HTTPS transport is simulated. The worker uses the real loopback relay.
        sessions = set()
        gateway = go.gateway

        @contextmanager
        def observe(model, session):
            with gateway(model, session) as relay:
                self.assertEqual(relay.server_address[0], "127.0.0.1")
                self.assertNotIn(session, sessions)
                sessions.add(session)
                self.addCleanup(lambda: self.assertEqual(relay.fileno(), -1))
                try:
                    yield relay
                finally:
                    if runtime == "docker" and not relay.calls:
                        self.fail("No valid request reached the relay. Check the image and host.docker.internal "
                                  "access to host loopback. Keep the relay private.")

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            notes = root / "notes-canary"
            notes.mkdir()
            (notes / "project.md").write_text("private-note-canary")
            (root / "AGENTS.md").write_text("checkout-canary")
            previous = Path.cwd()
            try:
                os.chdir(root)
                with patch.dict(os.environ, AGENT_NOTES_DIR=str(notes), GH_TOKEN="credential-canary"), \
                        patch.object(go, "gateway", observe):
                    self.exercise_launches(runtime)
            finally:
                os.chdir(previous)

    def exercise_launches(self, runtime):
        def respond():
            method, _ = self.upstream.request.call_args.args
            if method == "GET":
                return self.usage(100 if scenario == "quota" else 4)
            payload = json.loads(self.upstream.request.call_args.kwargs["body"])
            reply = "VERDICT: PASS" if payload["model"] == "kimi-k3.1-pro" else "test patch"
            return self.completion(payload["model"], reply, complete=scenario != "truncated")

        self.upstream.getresponse.side_effect = respond
        for role, scenario in [("implement", "ok"), ("review", "ok"), ("implement", "quota"),
                               ("implement", "truncated"), ("review", "truncated")]:
            self.upstream.request.reset_mock()
            if scenario == "ok":
                result = worker.run(role, runtime, 0, "test the contract", use_go=True)
                self.assertEqual(result, "test patch" if role == "implement" else "VERDICT: PASS")
            else:
                reason = "weekly quota" if scenario == "quota" else "Incomplete Go stream"
                with self.assertRaisesRegex(go.GoError, reason):
                    worker.run(role, runtime, 0, "test the contract", use_go=True)

            calls = self.upstream.request.call_args_list
            methods = [call.args[0] for call in calls]
            if scenario == "quota":
                self.assertEqual(methods, ["GET"])
            elif scenario == "truncated":
                self.assertEqual(methods, ["GET", "POST"])
            else:
                self.assertIn(methods, [["GET", "POST"], ["GET", "POST"] * 2])
            self.assertEqual(len({call.kwargs["headers"]["x-opencode-session"] for call in calls}), 1)
            for call in calls[1::2]:
                body = call.kwargs["body"]
                self.assertEqual(json.loads(body)["model"], "glm-5.3" if role == "implement" else "kimi-k3.1-pro")
                self.assertFalse(b"canary" in body, "Host-only marker reached the model")
