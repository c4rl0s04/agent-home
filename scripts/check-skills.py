#!/usr/bin/env python3
"""Check that installed skills, docs/setup.md, docs/skills.md and this repository agree.

Read-only; prints each mismatch and exits 1 if there is any. Run after installing or
removing a skill. It does not check Codex discovery or Claude Code app plugins.

Usage: python3 scripts/check-skills.py [--profile {auto,codex,both}]
"""

import argparse
import os
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
ROW = re.compile(r"^\| `([^`]+)` \| `([^`]+)` \| ([^|]*)\| ([^|]*)\|", re.M)
NAME = re.compile(r"^name:\s*(\S+)", re.M)


def installed(store):
    """Map skill name -> folder for every real (non-linked) skill in the shared store."""
    found = {}
    for skill_md in store.glob("*/SKILL.md"):
        match = NAME.search(skill_md.read_text(errors="ignore"))
        if match:
            found[match.group(1)] = skill_md.parent.name
    return found


def setup_rows(repo):
    """Rows of the shared-skills table in docs/setup.md: name -> (folder, origin, notes)."""
    text = (repo / "docs/setup.md").read_text()
    section = text.split("## 3.", 1)[1].split("\n## ", 1)[0]
    return {n: (f, o.strip(), notes.strip()) for n, f, o, notes in ROW.findall(section)}


def map_names(repo):
    """Skills the map names in the skill column of its tables, minus plugin and project skills."""
    names = set()
    for line in (repo / "docs/skills.md").read_text().splitlines():
        cells = line.split("|")
        if len(cells) > 3 and not set(cells[2].strip()) <= set("- "):
            names.update(n for n in re.findall(r"`([a-z0-9:-]+)`", cells[2])
                         if ":" not in n and not n.startswith("openspec-"))
    return names


def claude_problems(claude, store, have, rows):
    if not claude.is_dir():
        return ["~/.claude/skills is not a directory"]
    problems = []
    unlinked = {n for n, (_, _, notes) in rows.items() if "Not linked in Claude Code" in notes}
    for n, f in sorted(have.items()):
        if n in unlinked:
            continue
        if Path(os.path.realpath(claude / n)) != Path(os.path.realpath(store / f)):
            problems.append(f"~/.claude/skills/{n} does not point to ~/.agents/skills/{f}")
    for link in sorted(claude.iterdir()):
        if link.is_symlink() and not link.exists():
            problems.append(f"broken link: ~/.claude/skills/{link.name}")
    return problems


def check(home, repo=REPO, *, profile="auto"):
    problems = []
    store, claude = home / ".agents/skills", home / ".claude/skills"
    have = installed(store)
    rows = setup_rows(repo)
    authored = {p.name for p in (repo / "skills").iterdir() if p.is_dir()} - {f for f, _, _ in rows.values()}

    shared = {n: f for n, f in have.items() if f not in authored}
    for n in sorted(set(shared) - set(rows)):
        problems.append(f"installed but not in docs/setup.md: {n}")
    for n in sorted(set(rows) - set(shared)):
        problems.append(f"in docs/setup.md but not installed: {n}")
    for n in sorted(set(rows) & set(shared)):
        if rows[n][0] != shared[n]:
            problems.append(f"{n}: docs/setup.md says folder {rows[n][0]}, installed in {shared[n]}")

    named = map_names(repo)
    for n in sorted(set(have) - named):
        problems.append(f"installed but not in docs/skills.md: {n}")
    for n in sorted(named - set(have)):
        problems.append(f"in docs/skills.md but not installed: {n}")

    # A copy stays in skills/ only when the origin is pinned to a commit the author removed.
    copies = {p.name for p in (repo / "skills").iterdir() if p.is_dir()} - authored
    needed = {f for f, origin, _ in rows.values() if " at " in origin}
    for f in sorted(needed - copies):
        problems.append(f"no live origin and no copy in skills/: {f}")
    for f in sorted(copies - needed):
        problems.append(f"copy in skills/ for a skill with a live origin: {f}")

    for s in sorted(authored):
        if Path(os.path.realpath(store / s)) != repo / "skills" / s:
            problems.append(f"~/.agents/skills/{s} is not a link to this repository")
    # A dangling link is a broken installation, not an absent optional integration.
    if profile == "both" or (profile == "auto" and os.path.lexists(claude)):
        problems.extend(claude_problems(claude, store, have, rows))

    if Path(os.path.realpath(home / ".codex/AGENTS.md")) != repo / "global/AGENTS.md":
        problems.append("~/.codex/AGENTS.md is not a link to global/AGENTS.md")
    return problems


def main():
    parser = argparse.ArgumentParser(description="Check shared skills, documentation and Codex links.")
    parser.add_argument("--profile", choices=("auto", "codex", "both"), default="auto",
                        help="Check Claude links when ~/.claude/skills exists (auto), never (codex), or always (both).")
    problems = check(Path.home(), profile=parser.parse_args().profile)
    for p in problems:
        print(p)
    print(f"{len(problems)} problem(s)" if problems else "Skills, docs and repository agree.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
