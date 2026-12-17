#!/usr/bin/env python3
"""Report which skills Claude Code and Codex actually used, from their local session logs.

Read-only. A skill counts once per session when the agent invoked it (Claude `Skill` tool or
a /slash command) or opened its SKILL.md. Codex lists every skill in each session, so only
commands that read a SKILL.md count there.

Usage: python3 scripts/skill-usage.py [--days 30]
"""

import argparse
import collections
import datetime
import json
import re
from pathlib import Path

SKILL_FILE = re.compile(r"skills/([\w.:-]+)/SKILL\.md")
CODEX_READ = re.compile(r"(?:cat|sed|head|tail|nl|less|bat|Get-Content|type)\b[^\n]{0,200}?skills/([\w.:-]+)/SKILL\.md")
SLASH = re.compile(r"<command-name>/?([\w.:-]+)</command-name>")
BUILTIN_COMMANDS = {"compact", "autocompact", "clear", "model", "config", "permissions", "help", "init", "mcp", "resume"}


def entries(path):
    for line in path.open(errors="ignore"):
        try:
            yield line, json.loads(line)
        except ValueError:
            continue


def claude_skills(entry):
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return {s for s in SLASH.findall(content) if s not in BUILTIN_COMMANDS}
    found = set()
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        args = block.get("input") or {}
        if block.get("name") == "Skill" and args.get("skill"):
            found.add(args["skill"])
        elif block.get("name") == "Read":
            found.update(SKILL_FILE.findall(args.get("file_path", "")))
    return found


def codex_skills(line, entry):
    payload = entry.get("payload") or {}
    if payload.get("type") not in ("function_call", "custom_tool_call", "local_shell_call"):
        return set()
    command = payload.get("arguments") or payload.get("input") or payload.get("action") or ""
    return set(CODEX_READ.findall(command if isinstance(command, str) else json.dumps(command)))


def collect(home, since):
    """Map skill -> {"claude": sessions, "codex": sessions, "last": YYYY-MM-DD}."""
    rows = collections.defaultdict(lambda: {"claude": 0, "codex": 0, "last": ""})
    sources = [("claude", home / ".claude/projects", claude_skills),
               ("codex", home / ".codex/sessions", codex_skills)]
    for tool, root, extract in sources:
        for path in root.rglob("*.jsonl") if root.is_dir() else []:
            used = {}
            for line, entry in entries(path):
                day = str(entry.get("timestamp", ""))[:10]
                if since and day and day < since:
                    continue
                skills = extract(entry) if tool == "claude" else extract(line, entry)
                for skill in skills:
                    used[skill] = max(used.get(skill, ""), day)
            for skill, day in used.items():
                rows[skill][tool] += 1
                rows[skill]["last"] = max(rows[skill]["last"], day)
    return dict(rows)


def unused(home, rows):
    # One entry per real folder, so a link under another name is not counted twice.
    skills = {}  # real folder -> (display name, every name it may be logged under)
    for root in (home / ".agents/skills", home / ".claude/skills"):
        if root.is_dir():
            for md in root.glob("*/SKILL.md"):
                folder = md.resolve().parent
                title = re.search(r"^name:\s*(\S+)", md.read_text(errors="ignore"), re.M)
                display, names = skills.get(folder, (title.group(1) if title else folder.name, set()))
                names.update({md.parent.name, folder.name, display})
                skills[folder] = (display, names)
    used = {name.split(":")[-1] for name in rows}
    return sorted(display for display, names in skills.values() if not names & used)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--days", type=int, default=30, help="look back this many days (0 = all logs)")
    args = parser.parse_args()
    home = Path.home()
    since = None if args.days == 0 else (datetime.date.today() - datetime.timedelta(days=args.days)).isoformat()
    rows = collect(home, since)
    print(f"Skill use since {since or 'the oldest log'} (sessions per tool)\n")
    print(f"{'skill':40} {'claude':>6} {'codex':>6}  last used")
    for name, row in sorted(rows.items(), key=lambda kv: -(kv[1]["claude"] + kv[1]["codex"])):
        print(f"{name:40} {row['claude']:>6} {row['codex']:>6}  {row['last']}")
    never = unused(home, rows)
    print(f"\nInstalled in ~/.agents/skills or ~/.claude/skills and not used ({len(never)}):")
    print(", ".join(never) or "none")
    print("\nPlugin skills are not listed as unused; logs only cover what this machine still keeps.")


if __name__ == "__main__":
    main()
