"""Start CodeGraph in one trusted source checkout without editing client settings."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def validate(root, env):
    if Path.home().resolve().is_relative_to(root) or root == root.parent:
        raise SystemExit("Select a project checkout.")
    private = env.get("AGENT_NOTES_DIR")
    if private:
        vault = Path(private).resolve()
        if root.is_relative_to(vault) or vault.is_relative_to(root):
            raise SystemExit("Keep the private notes outside the indexed project.")
    if (root / ".obsidian").exists() or all((root / p).is_dir() for p in ("me", "knowledge", "projects")):
        raise SystemExit("Code context is for source projects only.")
    if env.get("CODEGRAPH_DIR"):
        raise SystemExit("Unset CODEGRAPH_DIR to keep the index in this worktree.")


def refresh(root, binary, env):
    index = root / ".codegraph"
    database = index / "codegraph.db"
    if index.resolve() != index or database.resolve() != database:
        raise SystemExit("Refusing a redirected index.")
    if not index.exists():
        args = ["init", "--local-only", "--yes"]
    elif database.is_file():
        args = ["sync"]
    else:
        raise SystemExit("Incomplete .codegraph directory. Check it before rebuilding.")
    subprocess.run([binary, *args], cwd=root, env=env, check=True,
                   stdin=subprocess.DEVNULL, stdout=sys.stderr)


def client(name, root, binary, env):
    env.pop("AGENT_NOTES_DIR", None)
    env.pop("AGENT_NOTES_REPO", None)
    env["CODEGRAPH_TELEMETRY"] = "0"
    args = ["serve", "--mcp", "--no-telemetry", "--path", str(root)]
    if name == "sync":
        return []
    if name == "codex":
        command = json.dumps(binary, ensure_ascii=False)
        options = json.dumps(args, ensure_ascii=False)
        return [name, "-c", f"mcp_servers.codegraph={{command={command}, args={options}}}"]

    try:
        config = json.loads(env.get("OPENCODE_CONFIG_CONTENT", "{}"))
        servers = config.setdefault("mcp", {}).setdefault("servers", {})
        if not isinstance(servers, dict) or "codegraph" in servers:
            raise SystemExit("Resolve the existing OpenCode MCP settings before launching.")
        servers["codegraph"] = {"type": "local", "command": [binary, *args], "codemode": False}
    except (ValueError, AttributeError):
        raise SystemExit("Expected JSON object in OPENCODE_CONFIG_CONTENT.") from None
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps(config, ensure_ascii=False)
    return [name]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=["sync", "codex", "opencode"])
    parser.add_argument("args", nargs=argparse.REMAINDER)
    options = parser.parse_args()
    if options.client == "sync" and options.args:
        parser.error("sync takes no additional arguments")
    root = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"],
                                        text=True).strip()).resolve()
    env = os.environ.copy()
    validate(root, env)
    binary = shutil.which("codegraph")
    if not binary or (options.client != "sync" and not shutil.which(options.client)):
        raise SystemExit("Install CodeGraph and the selected client on a trusted PATH.")
    command = client(options.client, root, binary, env)
    refresh(root, binary, env)
    if command:
        return subprocess.call([*command, *options.args], cwd=root, env=env)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Code context unavailable ({type(error).__name__}). Start the ordinary client to continue.")
