"""Check the per-session Codex integration. The live test uses a disposable vault."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/capture-knowledge/scripts/notes_session.py"
spec = importlib.util.spec_from_file_location("notes_session", SCRIPT)
session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(session)


class NotesSession(unittest.TestCase):
    def test_read_only_default_and_no_destructive_tools(self):
        self.assertEqual(session.tools(False), ["vault_list", "note_read", "search_text"])
        self.assertEqual(session.tools(True), session.tools(False) + ["note_insert"])

    def test_no_vault_no_start(self):
        env = os.environ.copy()
        env.pop("AGENT_NOTES_DIR", None)
        result = subprocess.run([sys.executable, str(SCRIPT)], env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("AGENT_NOTES_DIR", result.stderr)

    def test_launcher_selects_by_origin_and_hides_location_variable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            project = root / "checkout"
            vault = root / "vault"
            project.mkdir()
            (vault / "projects").mkdir(parents=True)
            for path in (vault, vault / "projects"):
                (path / "AGENTS.md").write_text("Rules")
            (vault / "projects/alias.md").write_text(
                "---\ntype: project\nrepo: https://github.com/demo/app\n---\n")
            subprocess.run(["git", "init", "-q", str(project)], check=True)
            subprocess.run(["git", "-C", str(project), "remote", "add", "origin",
                            "git@github.com:demo/app.git"], check=True)
            original = Path.cwd()
            os.chdir(project)
            try:
                with patch.dict(os.environ, AGENT_NOTES_DIR=str(vault)), \
                     patch.object(sys, "argv", [str(SCRIPT), "--capture"]), \
                     patch.object(session.shutil, "which", side_effect=lambda name: name), \
                     patch.object(session, "configuration") as config, \
                     patch.object(session.subprocess, "call", return_value=0) as cli:
                    config.return_value.__enter__.return_value = ["-c", "example=true"]
                    self.assertEqual(session.main(), 0)
                    config.assert_called_once_with("obsidian-mcp", vault, "projects/alias.md", True)
                    self.assertNotIn("AGENT_NOTES_DIR", cli.call_args.kwargs["env"])
                    self.assertEqual(cli.call_args.args[0], ["codex", "-c", "example=true"])
                    with patch.object(sys, "argv", [str(SCRIPT), "--codegraph"]):
                        self.assertEqual(session.main(), 0)
                    config.assert_called_with("obsidian-mcp", vault, "projects/alias.md", False)
                    cmd = cli.call_args.args[0]
                    self.assertTrue(Path(cmd[1]).samefile(SCRIPT.parents[2] / "start-project/scripts/code_context.py"))
                    self.assertEqual(cmd[2:], ["codex", "-c", "example=true"])
                    self.assertNotIn("AGENT_NOTES_DIR", cli.call_args.kwargs["env"])
            finally:
                os.chdir(original)

    @unittest.skipUnless(os.environ.get("TEST_NOTES_MCP") == "1", "requires Codex and obsidian-mcp 6.0.1")
    def test_real_stdio_with_disposable_notes(self):
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            root = Path(temp)
            vault = root / "notes with spaces"
            (vault / "projects").mkdir(parents=True)
            (vault / "AGENTS.md").write_text("Root rules")
            (vault / "projects/AGENTS.md").write_text("Project rules")
            (vault / "projects/other.md").write_text("Forbidden content")
            target = "projects/example.md"
            (vault / target).write_text("# Example\n")
            for capture in (False, True):
                with session.configuration(shutil.which("obsidian-mcp"), vault, target, capture) as config:
                    # Ask the real CLI to parse our overrides without starting a model.
                    home = root / "codex"
                    home.mkdir(exist_ok=True)
                    result = subprocess.check_output(
                        [shutil.which("codex"), *config, "mcp", "get", "project_notes", "--json"],
                        env=dict(os.environ, CODEX_HOME=str(home)), cwd=root, text=True, timeout=15)
                    parsed = json.loads(result)
                    self.assertEqual(parsed["enabled_tools"], session.tools(capture))
                    self.assertIn("agents.enabled=false", config)
                    transport = parsed["transport"]
                    self.exercise(transport, target, capture)
                    expected = "# Example\n" + ("Decision\n" if capture else "")
                    self.assertEqual((vault / target).read_text(), expected)
                    self.assertEqual((vault / "projects/other.md").read_text(), "Forbidden content")
                    self.assertEqual((vault / "AGENTS.md").read_text(), "Root rules")
                    token = Path(transport["args"][3])
                self.assertFalse(token.exists())

    @unittest.skipUnless(os.environ.get("TEST_CODEGRAPH") == os.environ.get("TEST_NOTES_MCP") == "1",
                         "requires both local servers and Codex")
    def test_scoped_notes_and_source_together(self):
        launcher = SCRIPT.parents[2] / "start-project/scripts/code_context.py"
        with tempfile.TemporaryDirectory(dir=Path.home()) as temp:
            root = Path(temp).resolve()
            project, vault, home = root / "source", root / "notes", root / "codex"
            home.mkdir()
            subprocess.run(["git", "init", "-q", str(project)], check=True)
            (project / "example.ts").write_text("export function example() {}\n")
            (vault / "projects").mkdir(parents=True)
            for path in ("AGENTS.md", "projects/AGENTS.md", "projects/example.md"):
                (vault / path).write_text("# Example\n")
            with session.configuration(shutil.which("obsidian-mcp"), vault, "projects/example.md", False) as cfg:
                servers = {}
                for name in ("codegraph", "project_notes"):
                    result = subprocess.check_output(
                        [sys.executable, str(launcher), "codex", *cfg, "mcp", "get", name, "--json"],
                        cwd=project, env=dict(os.environ, CODEX_HOME=str(home), AGENT_NOTES_DIR=str(vault)),
                        text=True, timeout=90)
                    servers[name] = json.loads(result)
                self.assertEqual(servers["project_notes"]["enabled_tools"], session.tools(False))
                self.assertEqual(servers["codegraph"]["transport"]["args"][-1], str(project))
                self.assertFalse((vault / ".codegraph").exists())

    def exercise(self, transport, target, capture):
        requests = [
            ("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                            "clientInfo": {"name": "fixture", "version": "1"}}),
            ("notifications/initialized", {}),
            ("tools/list", {}),
        ]
        for name, path in [("note_read", target), ("note_read", "projects/other.md"),
                           ("note_insert", "AGENTS.md"), ("note_insert", target), ("note_read", target)]:
            args = {"path": path}
            if name == "note_insert":
                args["content"] = "Decision\n"
            requests.append(("tools/call", {"name": name, "arguments": args}))
        requests.append(("tools/call", {"name": "vault_list", "arguments": {"path": "projects"}}))
        lines = []
        for i, (method, params) in enumerate(requests):
            msg = {"jsonrpc": "2.0", "method": method, "params": params}
            if i != 1:
                msg["id"] = i
            lines.append(json.dumps(msg))
        result = subprocess.run([transport["command"], *transport["args"]],
                                env={**os.environ, **transport["env"]}, text=True,
                                input="\n".join(lines) + "\n", capture_output=True, timeout=25, check=True)
        replies = {item["id"]: item for item in map(json.loads, result.stdout.splitlines()) if "id" in item}
        self.assertEqual({t["name"] for t in replies[2]["result"]["tools"]}, set(session.tools(capture)))
        self.assertIn("Example", str(replies[3]["result"]))
        self.assertEqual(set(replies[8]["result"]["structuredContent"]["results"]),
                         {"projects/AGENTS.md", target})
        self.assertNotIn("Forbidden content", result.stdout)
        for i in [4, 5] + ([] if capture else [6]):
            self.assertTrue("error" in replies[i] or replies[i]["result"].get("isError"), replies[i])
        if capture:
            self.assertFalse(replies[6]["result"].get("isError"))
