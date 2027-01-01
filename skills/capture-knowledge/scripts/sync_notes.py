"""Opt-in fast-forward and owner-reviewed publication for one captured project note."""

import os
import re
import subprocess
from pathlib import Path


def verify_private(url):
    """Pin the destination independently of the checkout and recheck visibility."""
    repo = os.environ.get("AGENT_NOTES_REPO", "")
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo, re.ASCII) or repo.split("/")[1] in (".", ".."):
        raise SystemExit("Set AGENT_NOTES_REPO to the private GitHub owner/repository.")
    allowed = {prefix + repo + suffix for prefix in
               ("https://github.com/", "git@github.com:", "ssh://git@github.com/")
               for suffix in ("", ".git")}
    if url not in allowed:
        raise SystemExit("The notes origin does not match AGENT_NOTES_REPO.")
    try:
        result = subprocess.run(["gh", "api", "--hostname", "github.com", "repos/" + repo,
                                 "--jq", '[.full_name, .visibility] | @tsv'],
                                capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        raise SystemExit("Install and authenticate GitHub CLI before syncing.") from None
    if result.returncode or result.stdout.strip() != repo + "\tprivate":
        raise SystemExit("Could not confirm the private notes destination. Check GitHub CLI access.")
    return repo


class NotesSync:
    def __init__(self, vault):
        self.vault = vault

    def git(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_TERMINAL_PROMPT"] = "0"
        result = subprocess.run(["git", "--literal-pathspecs", *args], cwd=self.vault,
                                env=env, capture_output=True, timeout=60)
        if result.returncode:
            raise SystemExit(f"Notes sync stopped at git {args[0]}. Inspect the private checkout before retrying.")
        return result.stdout.decode("utf-8").rstrip("\n")

    def check(self):
        if (Path(self.git("rev-parse", "--show-toplevel")).resolve() != self.vault
                or self.git("branch", "--show-current") != "main"):
            raise SystemExit("Use the root of the notes repository on main.")
        state = Path(self.git("rev-parse", "--absolute-git-dir"))
        if any((state / name).exists() for name in
               ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply", "rebase-merge", "sequencer")):
            raise SystemExit("Finish the pending Git operation in the vault first.")
        url = self.git("remote", "get-url", "--all", "origin")
        if "\n" in url or self.git("remote", "get-url", "--push", "--all", "origin") != url:
            raise SystemExit("Use one matching fetch and push URL for the private notes origin.")
        return verify_private(url)

    def changes(self):
        status = self.git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none")
        # MCP 6 initializes this file during the first read. Keep tracked edits visible.
        return "\0".join(item for item in status.split("\0") if item != "?? .obsidian-mcp/ignore")

    def refresh(self):
        self.repo = self.check()
        if self.changes():
            raise SystemExit("Notes have local changes. Review them before syncing.")
        tracking = "refs/remotes/origin/main"
        self.git("fetch", "--no-tags", "--no-recurse-submodules", "origin", "refs/heads/main:" + tracking)
        self.base = self.git("rev-parse", tracking)
        if self.git("merge-base", "HEAD", self.base) != self.git("rev-parse", "HEAD"):
            raise SystemExit("Local main has unpublished commits or diverged. Reconcile manually.")
        if self.changes() or self.git("branch", "--show-current") != "main":
            raise SystemExit("Notes changed during fetch. Review the checkout.")
        self.git("merge", "--ff-only", "--no-autostash", "--no-overwrite-ignore", self.base)
        if self.git("rev-parse", "HEAD") != self.base or self.changes():
            raise SystemExit("Could not confirm a clean sync. Check the vault.")

    def watch(self, note):
        self.note = note
        self.path = self.vault / note
        if (self.path.parent != self.vault / "projects" or self.path.resolve() != self.path
                or self.path.suffix != ".md" or not self.path.is_file()):
            raise SystemExit("Expected an existing project note.")
        self.git("ls-files", "--error-unmatch", "--", note)
        self.before = self.path.read_bytes()
        if self.changes() or self.git("rev-parse", "HEAD") != self.base:
            raise SystemExit("The vault changed before capture. Review it first.")

    def pending(self):
        if (self.path.resolve() != self.path or not self.path.is_file()
                or self.git("branch", "--show-current") != "main"
                or self.git("rev-parse", "HEAD") != self.base
                or self.changes() != f" M {self.note}\0"):
            raise SystemExit("Expected only the unstaged project note. Review local changes.")
        current = self.path.read_bytes()
        if not current.startswith(self.before) or current == self.before:
            raise SystemExit("Expected a new append only. Review the note locally.")
        return current

    def finish(self, confirm=input):
        if not self.changes():
            return
        current = self.pending()
        addition = current[len(self.before):].decode("utf-8")
        # Escape control characters before displaying untrusted note text.
        preview = "\n".join("".join(c if c.isprintable() else ascii(c)[1:-1] for c in line)
                            for line in addition.splitlines())
        print(f"\n{self.repo} · {self.note!r}\n{preview}")
        try:
            if confirm("Type sync to commit this addition and push to private main: ") != "sync":
                return
        except EOFError:
            return

        if self.check() != self.repo:
            raise SystemExit("Destination changed. Capture remains local.")
        remote = self.git("ls-remote", "--exit-code", "origin", "refs/heads/main")
        if remote.split()[:1] != [self.base]:
            raise SystemExit("The destination changed. Capture remains local. Reconcile before publishing.")
        if self.git("diff", "--summary", "HEAD", "--", self.note):
            raise SystemExit("Unexpected file metadata change. Review the checkout.")
        blob = self.git("hash-object", "--", self.note)
        if self.pending() != current:
            raise SystemExit("Note changed during review. Capture remains local.")
        self.git("commit", "--only", "-m", "Record project decision", "--", self.note)
        commit = self.git("rev-parse", "HEAD")
        if (self.git("diff", "--summary", self.base, commit)
                or self.git("rev-list", "--parents", "-1", commit) != f"{commit} {self.base}"
                or self.git("diff", "--name-only", "-z", self.base, commit) != self.note + "\0"
                or self.git("rev-parse", f"{commit}:{self.note}") != blob):
            raise SystemExit("Local commit differs from the review. Nothing pushed.")
        if self.check() != self.repo:
            raise SystemExit("Destination changed after commit. Nothing pushed.")
        self.git("push", "--no-follow-tags", "--recurse-submodules=no", "origin",
                 f"{commit}:refs/heads/main")
        print("Published the reviewed project note.")
