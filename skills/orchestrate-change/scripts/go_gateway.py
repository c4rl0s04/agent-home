"""One loopback relay per isolated OpenCode Go conversation. No persistent service."""

import json
import os
import secrets
import threading
from contextlib import closing, contextmanager
from datetime import datetime
from http.client import HTTPException, HTTPSConnection
from http.server import BaseHTTPRequestHandler, HTTPServer

MODELS = ("glm-5.3", "kimi-k3.1-pro")


class GoError(Exception):
    """Only locally generated, non-sensitive diagnostics."""


@contextmanager
def upstream(key, agent, session, body=None):
    headers = {"Authorization": "Bearer " + key, "User-Agent": agent, "x-opencode-session": session}
    if body is None:
        method, path = "GET", "/inference/go/v1/usage"
    else:
        method, path = "POST", "/inference/go/openai/v1/chat/completions"
        headers["Content-Type"] = "application/json"
    with closing(HTTPSConnection("opencode.ai", timeout=45)) as connection:
        connection.request(method, path, headers=headers, body=body)
        with connection.getresponse() as response:
            if response.status != 200:
                raise GoError(f"Go returned HTTP {response.status}. Check access and quota before resuming.")
            yield response


def check_usage(response):
    try:
        meters = json.loads(response.read(65536))["usage"]
        blocked = []
        for name in ("rolling", "weekly", "monthly"):
            meter = meters[name]
            percent = meter["percent"]
            if type(percent) is not int or not 0 <= percent <= 100:
                raise ValueError
            if meter["status"] == "rate-limited" or percent == 100:
                reset = datetime.fromisoformat(meter["resetsAt"].replace("Z", "+00:00"))
                if reset.tzinfo is None:
                    raise ValueError
                blocked.append((reset, name))
            elif meter["status"] != "ok":
                raise ValueError
        if blocked:
            reset, name = max(blocked)
            raise GoError(f"Go {name} quota exhausted. Resume after {reset.isoformat()}.")
    except (AttributeError, KeyError, TypeError, ValueError):
        raise GoError("Cannot verify Go usage. Check the console.") from None


class Handler(BaseHTTPRequestHandler):
    timeout = 5

    def log_message(self, *args):
        pass

    def do_POST(self):
        relay = self.server
        if (self.path != "/v1/chat/completions" or self.headers.get("x-opencode-session") != relay.session
                or self.headers.get("Authorization") != "Bearer " + relay.token):
            return self.send_error(403)
        if relay.failure:
            return self.send_error(400)
        agent = self.headers.get("User-Agent", "")
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 524288 or not agent.startswith("opencode/") or self.headers.get("Transfer-Encoding"):
                raise ValueError
            data = json.loads(self.rfile.read(size))
            if (data["model"] != relay.model or data["stream"] is not True
                    or not isinstance(data["messages"], list) or not data["messages"]):
                raise ValueError
            limit = data.get("max_tokens", 8192)
            if type(limit) is not int or limit < 1:
                raise ValueError
            body = json.dumps({"model": relay.model, "messages": data["messages"], "stream": True,
                               "stream_options": {"include_usage": True}, "max_tokens": min(limit, 8192)}).encode()
        except (KeyError, TypeError, ValueError, OSError):
            return self.send_error(400)

        started = False
        try:
            # HTTPServer processes requests serially. Include auxiliary calls in the budget.
            if relay.calls >= 2:
                raise GoError("Go request budget reached. Inspect this task before resuming.")
            relay.calls += 1
            with upstream(relay.key, agent, relay.session) as response:
                check_usage(response)
            with upstream(relay.key, agent, relay.session, body) as response:
                media = (response.getheader("Content-Type") or "").split(";")[0].strip()
                if media != "text/event-stream":
                    raise GoError("Expected a Go event stream.")
                started = True
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for line in response:
                    if line.strip() == b"data: [DONE]":
                        self.wfile.write(b"data: [DONE]\n\n")
                        return
                    if line.startswith(b"data:") and "error" in json.loads(line[5:]):
                        raise GoError("Go stream reported an error.")
                    self.wfile.write(line)
                raise GoError("Incomplete Go stream.")
        except GoError as error:
            relay.failure = str(error)
        except TimeoutError:
            relay.failure = "Go timeout. Check usage before resuming."
        except (OSError, HTTPException, ValueError, TypeError, AttributeError):
            relay.failure = "Go connection or stream failed. Check usage before resuming."
        if not started:
            self.send_error(400)


@contextmanager
def gateway(model, session):
    key = os.environ.get("OPENCODE_GO_API_KEY", "").strip()
    if not key or not key.isascii() or not key.isprintable():
        raise GoError("Set OPENCODE_GO_API_KEY on the host before using --go.")
    if model not in MODELS:
        raise GoError("Model outside the Go pilot.")
    with HTTPServer(("127.0.0.1", 0), Handler) as relay:
        relay.key, relay.model, relay.session = key, model, session
        relay.token = secrets.token_urlsafe(32)
        relay.calls, relay.failure = 0, None
        thread = threading.Thread(target=relay.serve_forever, args=(0.05,), daemon=True)
        thread.start()
        try:
            yield relay
        finally:
            relay.shutdown()
            thread.join()
            if relay.failure:
                raise GoError(relay.failure)
