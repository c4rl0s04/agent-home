"""Exercise private note lookup with disposable projects and no network."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/capture-knowledge/scripts/find_project.py"


class ProjectLookup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.vault = self.root / "private notes"
        self.notes = self.vault / "projects"
        self.notes.mkdir(parents=True)
        for directory in (self.notes, self.vault):
            (directory / "AGENTS.md").write_text("rules")
        self.repo = self.root / "checkout"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("remote", "add", "origin", "git@github.com:Example/Tool.git")
        self.note = self.notes / "different-name.md"
        self.note.write_text("---\ntype: project\nrepo: https://github.com/example/tool\n---\nPrivate body\n")

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True)

    def lookup(self, path=None):
        env = dict(os.environ, AGENT_NOTES_DIR=str(path or self.vault))
        return subprocess.run([sys.executable, str(SCRIPT)], cwd=self.repo, env=env,
                              capture_output=True, text=True)

    def test_exact_identity_across_ssh_https_and_local_names(self):
        (self.notes / "similar.md").write_text(self.note.read_text().replace("/tool", "/toolbox"))
        (self.notes / "other.md").write_text(self.note.read_text().replace("example/", "other/"))
        (self.notes / "README.md").write_text(self.note.read_text().split("---\n", 1)[1])
        before = self.note.read_bytes()
        for remote in ("git@github.com:Example/Tool.git", "https://github.com/example/tool/"):
            self.git("remote", "set-url", "origin", remote)
            result = self.lookup()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), "projects/different-name.md")
            self.assertEqual(self.note.read_bytes(), before)

    def test_missing_vault_or_wrong_directory(self):
        for path in (self.root / "absent", self.repo, "relative"):
            result = self.lookup(path)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
        self.assertFalse((self.root / "absent").exists())

    def test_no_guess_for_missing_or_duplicate_identity(self):
        duplicate = self.notes / "duplicate.md"
        duplicate.write_bytes(self.note.read_bytes())
        self.assertNotEqual(self.lookup().returncode, 0)
        duplicate.unlink()
        self.note.write_text("---\ntype: project\n---\nrepo: https://github.com/example/tool\n")
        self.assertNotEqual(self.lookup().returncode, 0)

    def test_never_echo_credentials_or_accept_another_host(self):
        for remote in ("https://user:secret@github.com/example/tool", "https://other.example/example/tool"):
            self.git("remote", "set-url", "origin", remote)
            result = self.lookup()
            self.assertNotEqual(result.returncode, 0)
            self.assertNotIn("secret", result.stdout + result.stderr)

    def test_symlink_cannot_redirect_capture(self):
        target = self.root / "outside.md"
        self.note.rename(target)
        try:
            self.note.symlink_to(target)
        except OSError:
            self.skipTest("Symlinks unavailable")
        self.assertNotEqual(self.lookup().returncode, 0)
