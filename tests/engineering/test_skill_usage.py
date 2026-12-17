"""Checks scripts/skill-usage.py counts real skill use in Claude Code and Codex logs."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/skill-usage.py"
spec = importlib.util.spec_from_file_location("skill_usage", SCRIPT)
usage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(usage)


def write_jsonl(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n")


class SkillUsage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def claude(self, name, *blocks, ts="2026-12-10T10:00:00Z", user=None):
        entries = [{"type": "assistant", "timestamp": ts, "message": {"content": list(blocks)}}]
        if user:
            entries.append({"type": "user", "timestamp": ts, "message": {"content": user}})
        write_jsonl(self.home / ".claude/projects/p" / f"{name}.jsonl", entries)

    def codex(self, name, command, ts="2026-12-12T10:00:00Z"):
        call = {"type": "function_call", "name": "exec_command", "arguments": json.dumps({"cmd": command})}
        listing = {"type": "message", "content": "skills/never-read/SKILL.md is available"}
        write_jsonl(self.home / ".codex/sessions/2026/12/12" / f"{name}.jsonl",
                    [{"timestamp": ts, "type": "response_item", "payload": listing},
                     {"timestamp": ts, "type": "response_item", "payload": call}])

    def test_counts_sessions_per_skill_and_tool(self):
        skill = {"type": "tool_use", "name": "Skill", "input": {"skill": "tdd"}}
        read = {"type": "tool_use", "name": "Read", "input": {"file_path": "/x/.claude/skills/shape-idea/SKILL.md"}}
        self.claude("a", skill, skill, read)  # two calls in one session count once
        self.claude("b", skill, ts="2026-12-14T09:00:00Z", user="<command-name>/start-project</command-name>")
        self.codex("c", "sed -n 1,80p ~/.agents/skills/tdd/SKILL.md")
        exec_call = {"type": "custom_tool_call", "name": "exec", "input": "cat ~/.agents/skills/unslop/SKILL.md"}
        write_jsonl(self.home / ".codex/sessions/2026/12/13/d.jsonl",
                    [{"timestamp": "2026-12-13T10:00:00Z", "type": "response_item", "payload": exec_call}])
        rows = usage.collect(self.home, since=None)
        self.assertEqual(rows["tdd"]["claude"], 2)
        self.assertEqual(rows["tdd"]["codex"], 1)
        self.assertEqual(rows["tdd"]["last"], "2026-12-14")
        self.assertEqual(rows["unslop"]["codex"], 1)
        self.assertEqual(rows["shape-idea"]["claude"], 1)
        self.assertEqual(rows["start-project"]["claude"], 1)
        self.assertNotIn("never-read", rows)  # Codex lists every skill; only reads count

    def test_since_filters_old_sessions(self):
        self.claude("old", {"type": "tool_use", "name": "Skill", "input": {"skill": "tdd"}}, ts="2026-01-01T00:00:00Z")
        self.assertEqual(usage.collect(self.home, since="2026-06-01"), {})

    def test_lists_installed_skills_never_used(self):
        for d in (".agents/skills/tdd", ".agents/skills/unused-one", ".claude/skills/unused-two"):
            (self.home / d).mkdir(parents=True)
            (self.home / d / "SKILL.md").write_text(f"---\nname: {Path(d).name}\n---\n")
        self.claude("a", {"type": "tool_use", "name": "Skill", "input": {"skill": "tdd"}})
        self.assertEqual(usage.unused(self.home, usage.collect(self.home, since=None)), ["unused-one", "unused-two"])

    def test_linked_skill_with_other_folder_name_counts_once(self):
        folder = self.home / ".agents/skills/minimal-skill"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("---\nname: minimal-ui\n---\n")
        (self.home / ".claude/skills").mkdir(parents=True)
        (self.home / ".claude/skills/minimal-ui").symlink_to(folder)
        self.assertEqual(usage.unused(self.home, {}), ["minimal-ui"])
        self.assertEqual(usage.unused(self.home, {"minimal-skill": {}}), [])  # Codex logs the folder name


if __name__ == "__main__":
    unittest.main()
