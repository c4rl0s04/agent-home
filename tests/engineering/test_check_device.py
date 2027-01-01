"""Portable diagnostics must distinguish unavailable checks from successful ones."""

import importlib.util
import json
import os
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/check-device.py"
spec = importlib.util.spec_from_file_location("device", SCRIPT)
device = importlib.util.module_from_spec(spec)
spec.loader.exec_module(device)


class DeviceTests(unittest.TestCase):
    def test_discovery_requires_instructions_and_each_skill_entry(self):
        names = ("capture-knowledge", "orchestrate-change", "shape-idea", "start-project")
        rules = (device.ROOT / "global/AGENTS.md").read_text(encoding="utf-8").strip()

        def prompt(selected, instructions=rules):
            skills = "\n".join(f"- {name}: description (file: /test/{name}/SKILL.md)" for name in selected)
            return json.dumps([{"content": [{"text": skills}, {"text": instructions}]}])

        self.assertTrue(device.discovered(prompt(names)))
        self.assertFalse(device.discovered(prompt(names, "# Global Engineering Instructions")))
        self.assertFalse(device.discovered(prompt(names[1:])))
        self.assertFalse(device.discovered("not JSON"))

    def test_disposable_checks_ignore_inherited_secrets_and_switches(self):
        with patch.dict(os.environ, AGENT_NOTES_DIR="/private", AGENT_NOTES_REPO="private/repo",
                        OPENCODE_GO_API_KEY="secret", TEST_DOCKER="1", GIT_DIR="/unrelated",
                        GIT_WORK_TREE="/original", CODEGRAPH_DIR="/private"):
            env = device.environment()
            for name in ("AGENT_NOTES_DIR", "AGENT_NOTES_REPO", "OPENCODE_GO_API_KEY", "TEST_DOCKER",
                         "GIT_DIR", "GIT_WORK_TREE", "CODEGRAPH_DIR"):
                self.assertNotIn(name, env)
            self.assertEqual(os.environ["TEST_DOCKER"], "1")

    def test_skipped_empty_and_failed_suites_never_pass(self):
        for output, code, passed in [("Ran 1 test in 1.0s\n\nOK", 0, True),
                                     ("Ran 15 tests in 0.1s\n\nOK", 0, True),
                                     ("Ran 0 tests in 0s\n\nOK", 0, False),
                                     ("Ran 1 test in 0s\n\nOK (skipped=1)", 0, False),
                                     ("Ran 1 test in 1s\n\nOK", 1, False), ("", 0, False)]:
            proc = subprocess.CompletedProcess([], code, stdout="", stderr=output)
            self.assertEqual(device.passed(proc), passed)

    def test_missing_and_hung_commands_are_reported_without_raw_output(self):
        for error in (FileNotFoundError("private"), subprocess.TimeoutExpired("private", 2)):
            with patch.object(subprocess, "run", side_effect=error):
                self.assertNotEqual(device.run(["tool"]).returncode, 0)

    def test_base_profile_does_not_run_optional_suites_or_echo_output(self):
        secret = "private-location-canary"
        failure = subprocess.CompletedProcess([], 1, stdout=secret, stderr=secret)
        with patch.object(device, "run", return_value=failure) as run:
            report = device.diagnose("codex", False)
        self.assertNotIn(secret, json.dumps(report))
        self.assertNotIn("unittest", str(run.call_args_list))
        self.assertNotIn("docker", str(run.call_args_list))
        self.assertIn("codex", str(run.call_args_list))
        self.assertIn("fail", report["checks"].values())

    def test_one_missing_dependency_does_not_hide_other_results(self):
        with patch.object(device, "run", return_value=subprocess.CompletedProcess([], 1, "", "")), \
                patch.object(device.shutil, "which", side_effect=lambda n: None if n == "docker" else n):
            report = device.diagnose("both", True)
        self.assertEqual(report["checks"]["docker"], "missing docker")
        self.assertEqual(report["checks"]["sync_fixture"], "fail")
        self.assertIn("notes", report["checks"])
        self.assertIn("codegraph", report["checks"])

    def test_solo_configuration_is_checked_in_a_disposable_codex_home(self):
        private = "private-session-canary"
        def fake(cmd, **kwargs):
            if "agents.enabled=false" in cmd:
                self.assertIn("mcp", cmd)
                self.assertNotEqual(kwargs["env"]["CODEX_HOME"], private)
                self.assertTrue(Path(kwargs["env"]["CODEX_HOME"]).is_dir())
                return subprocess.CompletedProcess(cmd, 1, "", private)
            return subprocess.CompletedProcess(cmd, 0, "0.163.0", "Ran 1 test in 1.0s\n\nOK")

        with patch.dict(os.environ, CODEX_HOME=private), patch.object(subprocess, "run", side_effect=fake):
            report = device.diagnose("codex", True)
        self.assertEqual(report["checks"]["solo_config"], "fail")
        self.assertNotIn(private, json.dumps(report))

    def test_prerelease_versions_stay_distinguishable(self):
        proc = subprocess.CompletedProcess([], 0, "codex-cli 0.172.0-alpha.2\nextra diagnostic", "")
        with patch.object(device, "run", return_value=proc):
            self.assertEqual(device.version("codex"), "0.172.0-alpha.2")
