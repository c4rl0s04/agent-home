"""Check the local Agent Home profile without starting a model or syncing private notes."""

import argparse
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("capture-knowledge", "orchestrate-change", "shape-idea", "start-project")
# name, prerequisites, test file, method filter, opt-in flags
SUITES = (
    ("sync_fixture", ("git",), "test_sync_notes.py", "", ()),
    ("notes", ("git", "codex", "obsidian-mcp"), "test_notes_session.py",
     "test_real_stdio_with_disposable_notes", ("TEST_NOTES_MCP",)),
    ("codegraph", ("git", "codegraph"), "test_code_context.py",
     "test_real_index_refresh_and_git_exclusion", ("TEST_CODEGRAPH",)),
    ("notes_with_index", ("git", "codex", "obsidian-mcp", "codegraph"), "test_notes_session.py",
     "test_scoped_notes_and_source_together", ("TEST_NOTES_MCP", "TEST_CODEGRAPH")),
    ("docker", ("docker",), "test_go_gateway.py", "test_docker_desktop_relay", ("TEST_DOCKER",)),
)


def environment():
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("AGENT_NOTES_", "GIT_", "OPENCODE_", "TEST_"))
           and k not in {"CODEGRAPH_DIR", "GH_TOKEN", "GITHUB_TOKEN", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"}}
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", CODEGRAPH_TELEMETRY="0", GIT_TERMINAL_PROMPT="0")
    return env


def run(cmd, *, cwd=ROOT, flags=(), timeout=30, codex_home=None):
    env = environment()
    env.update({flag: "1" for flag in flags})
    if codex_home:
        env["CODEX_HOME"] = codex_home
    try:
        return subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return subprocess.CompletedProcess(cmd, 1, "", "")


def discovered(output):
    try:
        parts = [part["text"] for item in json.loads(output) for part in item["content"] if "text" in part]
        text = "\n".join(parts).replace("\r\n", "\n")
    except (ValueError, KeyError, TypeError):
        return False
    rules = (ROOT / "global/AGENTS.md").read_text(encoding="utf-8").strip()
    return rules in text and all(re.search(rf"(?m)^- {name}: .*SKILL\.md\)", text) for name in SKILLS)


def passed(result):
    # unittest exits zero even when a selector matches nothing or an opt-in test skips.
    return result.returncode == 0 and bool(re.search(
        r"(?m)^Ran [1-9]\d* tests? in [^\n]+\s+OK\s*\Z", result.stderr))


def version(name):
    result = run([shutil.which(name) or name, "--version"], timeout=10)
    match = re.search(r"\b\d+\.\d+(?:\.\d+){0,2}(?:-(?:alpha|beta|rc)[.\d]*)?\b", result.stdout)
    return match[0] if not result.returncode and match else "unavailable"


def diagnose(profile, integrations):
    checks = {}
    revision = run(["git", "rev-parse", "HEAD"]).stdout.strip()
    state = run(["git", "status", "--porcelain"])
    if profile == "auto":
        profile = "both" if os.path.lexists(Path.home() / ".claude/skills") else "codex"
    versions = {"python": platform.python_version(), "git": version("git"), "codex": version("codex")}
    setup = run([sys.executable, "scripts/check-skills.py", "--profile", profile])
    checks["links"] = "pass" if setup.returncode == 0 else "fail"
    # Avoid reading project instructions. Never put the prompt or raw process output in the report.
    with tempfile.TemporaryDirectory() as temp:
        codex = shutil.which("codex") or "codex"
        prompt = run([codex, "debug", "prompt-input", "hi"], cwd=temp)
        if prompt.returncode:
            checks["discovery"] = "prompt unavailable"
        else:
            checks["discovery"] = "pass" if discovered(prompt.stdout) else "instructions or skills missing"
        if integrations:
            solo = run([codex, "-c", "agents.enabled=false", "mcp", "list", "--json"],
                       cwd=temp, codex_home=temp)
            checks["solo_config"] = "pass" if solo.returncode == 0 else "fail"

    if integrations:
        for tool in ("gh", "obsidian-mcp", "codegraph", "docker"):
            versions[tool] = version(tool)
        for name, tools, filename, method, flags in SUITES:
            missing = [tool for tool in tools if not shutil.which(tool)]
            if missing:
                checks[name] = "missing " + ", ".join(missing)
                continue
            cmd = [sys.executable, "-m", "unittest", "discover", "-s", "tests/engineering", "-p", filename]
            if method:
                cmd.extend(["-k", method])
            result = run(cmd, flags=flags, timeout=360 if name != "docker" else 1650)
            checks[name] = "pass" if passed(result) else "fail"

    return {
        "os": {"Darwin": "macOS"}.get(platform.system(), platform.system()),
        "architecture": platform.machine(),
        "revision": revision if re.fullmatch(r"(?:[a-f0-9]{40}|[a-f0-9]{64})", revision) else "unknown",
        "checkout": "unknown" if state.returncode else ("modified" if state.stdout else "clean"),
        "profile": profile,
        "versions": versions,
        "checks": checks,
        "manual": ["interactive capture", "private GitHub round trip", "project caller and test"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("auto", "codex", "both"), default="auto")
    parser.add_argument("--integrations", action="store_true", help="Also run disposable Git, MCP, index and Docker tests")
    args = parser.parse_args()
    report = diagnose(args.profile, args.integrations)
    print(json.dumps(report, indent=2))
    return int(report["revision"] == "unknown" or report["checkout"] == "unknown"
               or any(status != "pass" for status in report["checks"].values()))


if __name__ == "__main__":
    sys.exit(main())
