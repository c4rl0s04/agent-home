"""Checks the public page builder: it follows the docs and renders their Markdown safely."""

import importlib.util
import re
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/build-site.py"
spec = importlib.util.spec_from_file_location("build_site", SCRIPT)
site = importlib.util.module_from_spec(spec)
spec.loader.exec_module(site)


class BuildSite(unittest.TestCase):
    def test_page_is_built_from_the_docs(self):
        page = site.build()
        self.assertNotRegex(page, r"@@\w+@@")
        self.assertIn("<code>shape-idea</code>", page)
        self.assertIn("How it is protected", page)
        self.assertIn('class="layer"', page)
        self.assertIn('class="lane"', page)
        self.assertIn('class="card"', page)
        self.assertIn('class="tree"', page)

    def test_floors_follow_the_architecture_doc(self):
        floors = site.floors(site.REPO)
        self.assertEqual([f["id"] for f in floors], list(range(11)))
        self.assertEqual(floors[0]["name"], "Ground floor")
        self.assertTrue(floors[-1]["skip"])
        self.assertTrue(all(f["pieces"] for f in floors[1:-1]))
        self.assertEqual(sum(f.get("gap", False) for f in floors), 1)

    def test_drawing_must_match_floor_count(self):
        with self.assertRaises(SystemExit):
            site.building_svg(site.REPO, 12)

    def test_principles_sizes_and_layout_are_parsed(self):
        self.assertGreaterEqual(len(site.principles(site.REPO)), 5)
        sizes, _ = site.sizes(site.REPO)
        self.assertEqual([s["size"] for s in sizes], ["S", "M", "L"])
        self.assertIn("AGENTS.md", [e["path"] for e in site.layout(site.REPO)])

    def test_missing_heading_fails(self):
        with self.assertRaises(SystemExit):
            site.section("# Doc\n\n## Other\n", "## Gone")

    def test_section_stops_at_same_level(self):
        text = "## A\none\n### A.1\ntwo\n## B\nthree"
        self.assertEqual(site.section(text, "## A"), "one\n### A.1\ntwo")

    def test_relative_links_point_to_github(self):
        out = site.render("See [setup](setup.md#4-plugins) and [web](https://x.y).", "docs/skills.md")
        self.assertIn(f'href="{site.BLOB}docs/setup.md#4-plugins"', out)
        self.assertIn('href="https://x.y"', out)

    def test_journey_links_to_the_workflow_and_solo_capture(self):
        page = site.build()
        self.assertIn('id="delegation"', page)
        self.assertIn(f'href="{site.BLOB}skills/orchestrate-change/SKILL.md"', page)
        self.assertIn(f'href="{site.BLOB}skills/capture-knowledge/SKILL.md"', page)
        self.assertIn(f'href="{site.BLOB}docs/setup.md#project-notes-over-mcp"', page)
        self.assertNotIn("Every skill here loads in both", page)
        self.assertNotIn("[<code>", page)

    def test_public_page_links_resolve_in_the_checkout(self):
        page = site.build()
        for href in re.findall(r'<a href="([^"]+)"', page):
            with self.subTest(href=href):
                if href.startswith("#"):
                    self.assertIn(f'id="{href[1:]}"', page)
                elif href.startswith(site.BLOB):
                    path, _, fragment = href[len(site.BLOB):].partition("#")
                    source = site.REPO / path
                    self.assertTrue(source.is_file())
                    if fragment:
                        headings = re.findall(r"^#+ (.+)$", source.read_text(), re.M)
                        self.assertIn(fragment, [re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                                                 for h in headings])

    def test_code_label_link_resolves_without_interpreting_code_examples(self):
        self.assertEqual(site.inline("[`a<b`](tool.md) and `[x](file)`", "docs/index.md"),
                         f'<a href="{site.BLOB}docs/tool.md"><code>a&lt;b</code></a> and <code>[x](file)</code>')

    def test_escapes_html_and_keeps_code_literal(self):
        out = site.render("A <b>tag</b> and `**not bold**`.", "x.md")
        self.assertIn("&lt;b&gt;tag&lt;/b&gt;", out)
        self.assertIn("<code>**not bold**</code>", out)

    def test_table_and_nested_list(self):
        out = site.render("| A | B |\n| --- | --- |\n| 1 | 2 |\n\n1. One\n   - sub", "x.md")
        self.assertIn("<th>A</th>", out)
        self.assertIn("<td>2</td>", out)
        self.assertIn("<ol><li>One<ul><li>sub</li></ul></li></ol>", out)


if __name__ == "__main__":
    unittest.main()
