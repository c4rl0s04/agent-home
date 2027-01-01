"""Print the one matching project note relative to the configured private vault."""

import os
import re
import subprocess
from pathlib import Path


def identity(url):
    match = re.fullmatch(r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
                         r"([\w.-]+/[\w.-]+)/?", url, re.ASCII | re.I)
    return match[1].lower().removesuffix(".git") if match else None


def project_note(path, origin):
    # The vault uses one plain repo URL in the top-level Markdown properties.
    if path.is_symlink() or not path.is_file():
        return False
    with path.open(encoding="utf-8") as note:
        if note.readline().strip() != "---":
            return False
        repos = []
        project = False
        for line in note:
            if line.rstrip() == "---":
                return project and repos == [origin]
            if line.rstrip() == "type: project":
                project = True
            if line.startswith("repo:"):
                repos.append(identity(line[5:].strip().strip("'\"")))
    return False


def main():
    root = Path(os.environ.get("AGENT_NOTES_DIR", ""))
    folder = root / "projects"
    if (not root.is_absolute() or folder.is_symlink()
            or folder.resolve().parent != root.resolve()
            or not all((p / "AGENTS.md").is_file() for p in (root, folder))):
        raise SystemExit("Private notes unavailable or incomplete.")
    remote = subprocess.run(["git", "config", "--local", "--get-all", "remote.origin.url"],
                            capture_output=True, text=True)
    origin = identity(remote.stdout.strip())
    if remote.returncode or not origin:
        raise SystemExit("Expected one GitHub origin without credentials.")
    matches = [p for p in folder.iterdir() if p.suffix == ".md" and project_note(p, origin)]
    if len(matches) != 1:
        raise SystemExit("No unique project note. Leave the vault unchanged.")
    print(matches[0].relative_to(root).as_posix())


if __name__ == "__main__":
    try:
        main()
    except (OSError, UnicodeError, RuntimeError):
        raise SystemExit("Could not verify the project note.") from None
