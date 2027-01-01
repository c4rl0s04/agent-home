"""Exercise the opt-in code index without configuring the user's agents."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "skills/start-project/scripts/code_context.py"
spec = importlib.util.spec_from_file_location("code_context", SCRIPT)
context = importlib.util.module_from_spec(spec)
spec.loader.exec_module(context)


class CodeContext(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "two words"
        self.root.mkdir()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.env = {"PATH": os.environ["PATH"], "AGENT_NOTES_DIR": str(self.root.parent / "notes"),
                    "AGENT_NOTES_REPO": "private/notes"}

    def test_first_build_then_incremental_sync(self):
        with patch.object(subprocess, "run") as run:
            context.refresh(self.root, "codegraph", self.env)
            self.assertEqual(run.call_args.args[0], ["codegraph", "init", "--local-only", "--yes"])
            self.assertEqual(run.call_args.kwargs["cwd"], self.root)
            (self.root / ".codegraph").mkdir()
            (self.root / ".codegraph/codegraph.db").touch()
            context.refresh(self.root, "codegraph", self.env)
            self.assertEqual(run.call_args.args[0], ["codegraph", "sync"])

    def test_refuse_vault_override_and_incomplete_index(self):
        for env in ({"AGENT_NOTES_DIR": str(self.root)}, {"CODEGRAPH_DIR": "shared"}):
            with self.assertRaises(SystemExit):
                context.validate(self.root, env)
        (self.root / ".codegraph").mkdir()
        with self.assertRaises(SystemExit):
            context.refresh(self.root, "codegraph", self.env)

    def test_reject_redirected_index(self):
        target = self.root.parent / "other"
        target.mkdir()
        try:
            (self.root / ".codegraph").symlink_to(target, target_is_directory=True)
        except OSError:
            self.skipTest("directory symlinks unavailable")
        with self.assertRaises(SystemExit):
            context.refresh(self.root, "codegraph", self.env)

    def test_clients_have_same_root_without_private_settings(self):
        for name in ("codex", "opencode"):
            env = dict(self.env)
            cmd = context.client(name, self.root, "codegraph", env)
            self.assertNotIn("AGENT_NOTES_DIR", env)
            self.assertNotIn("AGENT_NOTES_REPO", env)
            self.assertEqual(env["CODEGRAPH_TELEMETRY"], "0")
            if name == "codex":
                self.assertIn("mcp_servers.codegraph=", cmd[2])
                self.assertIn(json.dumps(str(self.root), ensure_ascii=False), cmd[2])
                self.assertIn("--no-telemetry", cmd[2])
            else:
                server = json.loads(env["OPENCODE_CONFIG_CONTENT"])["mcp"]["servers"]["codegraph"]
                self.assertEqual(server["command"], ["codegraph", "serve", "--mcp", "--no-telemetry",
                                                     "--path", str(self.root)])

    def test_existing_inline_config_kept_and_conflicts_refused(self):
        env = {"OPENCODE_CONFIG_CONTENT": '{"model":"fixture","mcp":{"servers":{"other":{}}}}'}
        context.client("opencode", self.root, "codegraph", env)
        parsed = json.loads(env["OPENCODE_CONFIG_CONTENT"])
        self.assertIn("other", parsed["mcp"]["servers"])
        self.assertEqual(parsed["model"], "fixture")
        with self.assertRaises(SystemExit):
            context.client("opencode", self.root, "codegraph", env)

    @unittest.skipUnless(os.environ.get("TEST_CODEGRAPH") == "1", "requires CodeGraph CLI")
    def test_real_index_refresh_and_git_exclusion(self):
        src = self.root / "example.ts"
        for name in ["firstExample", "secondExample"]:
            src.write_text(f"export function {name}() {{ return 1 }}\n")
            subprocess.run([sys.executable, str(SCRIPT), "sync"], cwd=self.root, check=True,
                           timeout=90, capture_output=True)
            out = subprocess.check_output([shutil.which("codegraph"), "query", name, "--json"], cwd=self.root,
                                          env=dict(os.environ, CODEGRAPH_TELEMETRY="0"), timeout=30)
            self.assertIn(name, out.decode())
        status = subprocess.check_output(["git", "status", "--porcelain"], cwd=self.root, text=True)
        self.assertEqual(status.strip(), "?? example.ts")
