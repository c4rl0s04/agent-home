"""Launch a solo Codex session with a temporary, project-scoped Obsidian MCP client."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path


def tools(capture):
    return ["vault_list", "note_read", "search_text"] + (["note_insert"] if capture else [])


@contextmanager
def configuration(server, vault, note, capture):
    # The access profile and credential must be outside the vault and project.
    with tempfile.TemporaryDirectory(prefix=".project-notes-", dir=Path.home()) as private:
        policy = str(Path(private) / "access.json")
        token = str(Path(private) / "lead.token")

        def access(*args):
            subprocess.run([server, "access", *args, "--access-file", policy],
                           check=True, stdout=subprocess.DEVNULL, timeout=20)

        access("init", str(vault))
        access("client", "add", "lead", "--role", "reader", "--file", "AGENTS.md",
               "--file", "projects/AGENTS.md", "--token-out", token)
        access("grant", "lead", "--role", "editor" if capture else "reader", "--file", note)
        names = tools(capture)
        args = ["--access-file", policy, "--access-token-file", token, str(vault)]
        env = {"OBSIDIAN_TOOLS": ",".join(names), "OBSIDIAN_EMBEDDINGS": "false",
               "OBSIDIAN_SEMANTIC_MODE": "local"}
        # TOML inline tables need quoted string values, including Windows paths.
        def quote(value):
            return json.dumps(value, ensure_ascii=False)

        variables = ", ".join(f"{key}={quote(value)}" for key, value in env.items())
        override = ("mcp_servers.project_notes={"
                    f"command={quote(server)}, args={quote(args)}, env={{{variables}}}, "
                    f"enabled_tools={quote(names)}, required=true" + "}")
        yield ["-c", "agents.enabled=false", "-c", override]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true", help="allow appending to the matched note")
    parser.add_argument("--sync", action="store_true", help="refresh private main and review any new append on exit")
    parser.add_argument("--codegraph", action="store_true", help="also index the source checkout for this lead")
    options = parser.parse_args()
    root = Path(os.environ.get("AGENT_NOTES_DIR", ""))
    if not root.is_absolute():
        raise SystemExit("Set AGENT_NOTES_DIR to the absolute path of your private checkout.")
    vault = root.resolve(strict=True)
    checkout = Path(subprocess.check_output(
        ["git", "rev-parse", "--show-toplevel"], text=True).strip()).resolve()
    home = Path.home().resolve()
    if (vault.is_relative_to(checkout) or checkout.is_relative_to(vault)
            or home.is_relative_to(vault) or home.is_relative_to(checkout)):
        raise SystemExit("Use separate project and notes checkouts outside the profile directory.")
    sync = None
    if options.sync:
        from sync_notes import NotesSync

        sync = NotesSync(vault)
        sync.refresh()
    helper = Path(__file__).with_name("find_project.py")
    match = subprocess.run([sys.executable, str(helper)], capture_output=True, text=True, check=True)
    note = match.stdout.rstrip("\r\n")
    target = vault / note
    if (target.parent != vault / "projects" or target.resolve() != target
            or target.name in {"README.md", "AGENTS.md"} or not target.is_file()):
        raise SystemExit("Cannot verify the project note.")
    server, codex = shutil.which("obsidian-mcp"), shutil.which("codex")
    if not server or not codex:
        raise SystemExit("Install obsidian-mcp and codex on your trusted PATH.")
    if sync and options.capture:
        sync.watch(note)
    with configuration(server, vault, note, options.capture) as config:
        env = os.environ.copy()
        env.pop("AGENT_NOTES_DIR", None)
        env.pop("AGENT_NOTES_REPO", None)
        command = [codex]
        if options.codegraph:
            launcher = Path(__file__).resolve().parents[2] / "start-project/scripts/code_context.py"
            command = [sys.executable, str(launcher), "codex"]
        status = subprocess.call([*command, *config], env=env)
    if status == 0 and sync and options.capture:
        sync.finish()
    return status


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError, UnicodeError):
        sys.exit("Cannot start private capture. Check the checkout, unique note and MCP setup.")
