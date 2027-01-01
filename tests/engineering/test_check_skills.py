"""Checks scripts/check-skills.py finds mismatches between a machine, the docs and the repository."""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/check-skills.py"
spec = importlib.util.spec_from_file_location("check_skills", SCRIPT)
check_skills = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_skills)

SETUP = """# Machine setup

## 3. Shared skills from other authors

| Skill (`name:`) | Folder | Origin | Notes |
| --- | --- | --- | --- |
| `tdd` | `tdd` | `mattpocock/skills` | |
| `code-review` | `code-review` | `mattpocock/skills` | Not linked in Claude Code (built-in `/code-review`) |
| `minimalist-ui` | `minimalist-skill` | `Leonxlnx/taste-skill` at `b9ca2fd` | |

## 4. Plugins

| `ponytail` | `ponytail` | x | y |
"""

MAP = """# Skill map

| Moment | Skill |
| --- | --- |
| Start | `start-project` |
| Test-first | `tdd` |
| Review | `ponytail:ponytail-review`; then `code-review` |
| Style | `minimalist-ui` |
| Plan | `openspec-propose` |
"""


def skill(folder, name):
    folder.mkdir(parents=True)
    (folder / "SKILL.md").write_text(f"---\nname: {name}\n---\n")


class CheckSkills(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name).resolve()
        self.home, self.repo = root / "home", root / "repo"
        (self.repo / "docs").mkdir(parents=True)
        (self.repo / "docs/setup.md").write_text(SETUP)
        (self.repo / "docs/skills.md").write_text(MAP)
        (self.repo / "global").mkdir()
        (self.repo / "global/AGENTS.md").write_text("rules")
        skill(self.repo / "skills/start-project", "start-project")
        skill(self.repo / "skills/minimalist-skill", "minimalist-ui")

        self.store, self.claude = self.home / ".agents/skills", self.home / ".claude/skills"
        for folder, name in [("tdd", "tdd"), ("code-review", "code-review"), ("minimalist-skill", "minimalist-ui")]:
            skill(self.store / folder, name)
        (self.store / "start-project").symlink_to(self.repo / "skills/start-project")
        self.claude.mkdir(parents=True)
        for name, folder in [("tdd", "tdd"), ("minimalist-ui", "minimalist-skill"), ("start-project", "start-project")]:
            (self.claude / name).symlink_to(self.store / folder)
        (self.home / ".codex").mkdir()
        (self.home / ".codex/AGENTS.md").symlink_to(self.repo / "global/AGENTS.md")

    def tearDown(self):
        self.tmp.cleanup()

    def problems(self):
        return check_skills.check(self.home, self.repo)

    def test_consistent_machine_has_no_problems(self):
        self.assertEqual(self.problems(), [])

    def test_codex_only_keeps_required_checks(self):
        shutil.rmtree(self.claude)
        self.assertEqual(self.problems(), [])
        self.assertFalse(self.claude.exists())
        (self.home / ".codex/AGENTS.md").unlink()
        (self.store / "start-project").unlink()
        problems = self.problems()
        self.assertIn("~/.codex/AGENTS.md is not a link to global/AGENTS.md", problems)
        self.assertIn("~/.agents/skills/start-project is not a link to this repository", problems)
        self.assertIn("in docs/skills.md but not installed: start-project", problems)

    def test_auto_reports_incomplete_and_dangling_claude_store(self):
        shutil.rmtree(self.claude)
        self.claude.mkdir()
        self.assertIn("~/.claude/skills/tdd does not point to ~/.agents/skills/tdd", self.problems())
        self.claude.rmdir()
        self.claude.symlink_to(self.home / "missing", target_is_directory=True)
        self.assertIn("~/.claude/skills is not a directory", self.problems())

    def test_profile_selection_from_cli(self):
        script = self.repo / "scripts" / SCRIPT.name
        script.parent.mkdir()
        shutil.copyfile(SCRIPT, script)

        def run(*args):
            return subprocess.run([sys.executable, str(script), *args], text=True, capture_output=True,
                                  env={**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)})

        self.assertEqual(run("--profile", "both").returncode, 0)
        (self.claude / "tdd").unlink()
        self.assertEqual(run().returncode, 1)
        self.assertEqual(run("--profile", "codex").returncode, 0)
        shutil.rmtree(self.claude)
        self.assertEqual(run().returncode, 0)
        required = run("--profile", "both")
        self.assertEqual(required.returncode, 1)
        self.assertIn("~/.claude/skills is not a directory", required.stdout)
        self.assertEqual(run("--profile", "typo").returncode, 2)

    def test_skill_installed_without_reference_or_map_entry(self):
        skill(self.store / "unslop", "unslop")
        (self.claude / "unslop").symlink_to(self.store / "unslop")
        self.assertEqual(self.problems(), ["installed but not in docs/setup.md: unslop",
                                           "installed but not in docs/skills.md: unslop"])

    def test_referenced_skill_missing_from_machine(self):
        (self.claude / "tdd").unlink()
        (self.store / "tdd/SKILL.md").unlink()
        (self.store / "tdd").rmdir()
        self.assertEqual(self.problems(), ["in docs/setup.md but not installed: tdd",
                                           "in docs/skills.md but not installed: tdd"])

    def test_copy_rules_follow_the_origin(self):
        skill(self.repo / "skills/tdd", "tdd")
        (self.repo / "skills/minimalist-skill/SKILL.md").unlink()
        (self.repo / "skills/minimalist-skill").rmdir()
        problems = self.problems()
        self.assertIn("copy in skills/ for a skill with a live origin: tdd", problems)
        self.assertIn("no live origin and no copy in skills/: minimalist-skill", problems)

    def test_links(self):
        (self.claude / "tdd").unlink()
        (self.claude / "ghost").symlink_to(self.store / "gone")
        (self.home / ".codex/AGENTS.md").unlink()
        self.assertEqual(self.problems(), ["~/.claude/skills/tdd does not point to ~/.agents/skills/tdd",
                                           "broken link: ~/.claude/skills/ghost",
                                           "~/.codex/AGENTS.md is not a link to global/AGENTS.md"])

    def test_authored_skill_copied_instead_of_linked(self):
        (self.store / "start-project").unlink()
        skill(self.store / "start-project", "start-project")
        self.assertIn("~/.agents/skills/start-project is not a link to this repository", self.problems())


if __name__ == "__main__":
    unittest.main()
