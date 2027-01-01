"""Exercise the local Go relay with synthetic provider responses only."""

import io
import json
import os
import subprocess
import sys
import unittest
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


class Gateway(unittest.TestCase):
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

    @unittest.skipUnless(os.getenv("TEST_OPENCODE") == "1", "requires native OpenCode and bwrap")
    def test_cli_to_gateway_with_both_model_roles(self):
        def respond():
            method, _ = self.upstream.request.call_args.args
            if method == "GET":
                return self.usage()
            payload = json.loads(self.upstream.request.call_args.kwargs["body"])
            models.add(payload["model"])
            reply = "VERDICT: PASS" if payload["model"] == "kimi-k3.1-pro" else "test patch"
            frames = []
            for delta, reason in [({"role": "assistant", "content": reply}, None), ({}, "stop")]:
                chunk = {"id": "test", "object": "chat.completion.chunk", "created": 1,
                         "model": payload["model"], "choices": [{"index": 0, "delta": delta,
                                                                  "finish_reason": reason}]}
                frames.append("data: " + json.dumps(chunk) + "\n\n")
            return Reply(("".join(frames) + "data: [DONE]\n\n").encode())

        self.upstream.getresponse.side_effect = respond
        for role, expected in [("implement", "glm-5.3"), ("review", "kimi-k3.1-pro")]:
            models = set()
            result = worker.run(role, "bwrap", 0, "test the contract", use_go=True)
            self.assertEqual(models, {expected})
            self.assertEqual(result, "test patch" if role == "implement" else "VERDICT: PASS")
