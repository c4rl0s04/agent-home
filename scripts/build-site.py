#!/usr/bin/env python3
"""Build the public one-page overview (site/index.html) from the repository's docs.

The page copies nothing by hand: each section is a heading taken from a doc, so the page follows
the docs. A section whose heading is renamed or removed makes the build fail.
Usage: python3 scripts/build-site.py [output_dir]
"""

import html
import posixpath
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BLOB = "https://github.com/c4rl0s04/agent-home/blob/main/"

# (nav label, source file, heading to take, whether it starts folded[, title shown instead of the heading])
SECTIONS = [
    ("How a project is born", "README.md", "## How a project is born", False),
    ("Where rules live", "README.md", "## Where each rule lives", False),
    ("Principles", "skills/start-project/references/standard.md", "## Principles", False),
    ("Work sizes", "skills/start-project/references/standard.md", "## Work sizes", False),
    ("Skills", "docs/skills.md", "## Every project", False),
    ("", "docs/skills.md", "## Projects with an interface", False),
    ("", "docs/skills.md", "## Only when the context needs it", False),
    ("Practices", "docs/solo-architecture.md", "## The building", True, "Practices adopted and skipped"),
    ("", "docs/solo-architecture.md", "## What this does not claim", False),
]


def section(text, heading):
    """The heading's body, up to the next heading of the same or a higher level."""
    level = len(heading.split()[0])
    lines = text.splitlines()
    try:
        start = lines.index(heading)
    except ValueError:
        raise SystemExit(f"heading not found: {heading!r}")
    body = []
    for line in lines[start + 1:]:
        m = re.match(r"(#+) ", line)
        if m and len(m.group(1)) <= level:
            break
        body.append(line)
    return "\n".join(body).strip()


def link(target, source):
    if re.match(r"[a-z]+:", target) or target.startswith("#"):
        return target
    path, _, anchor = target.partition("#")
    resolved = posixpath.normpath(posixpath.join(posixpath.dirname(source), path))
    return BLOB + resolved + ("#" + anchor if anchor else "")


def inline(text, source):
    out = []
    for part in re.split(r"(`[^`]+`)", text):  # code spans are not formatted further
        if part.startswith("`") and part.endswith("`") and len(part) > 1:
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
            continue
        part = html.escape(part, quote=False)
        part = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)",
                      lambda m: f'<a href="{html.escape(link(m.group(2), source))}">{m.group(1)}</a>', part)
        part = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part)
        part = re.sub(r"(?<![\w*])\*([^*\s][^*]*?)\*(?![\w*])", r"<em>\1</em>", part)
        out.append(part)
    return "".join(out)


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def render(md, source):
    """Markdown subset used in these docs: headings, paragraphs, lists (two levels), tables, fences."""
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            end = next(j for j in range(i + 1, len(lines)) if lines[j].startswith("```"))
            out.append("<pre>" + html.escape("\n".join(lines[i + 1:end])) + "</pre>")
            i = end + 1
        elif m := re.match(r"(#{3,6}) (.*)", line):
            out.append(f"<h3>{inline(m.group(2), source)}</h3>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            head = "".join(f"<th>{inline(c, source)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c, source)}</td>" for c in r) + "</tr>" for r in rows[2:])
            out.append(f'<div class="table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        elif re.match(r"(- |\d+\. )", line):
            tag = "ol" if line[0].isdigit() else "ul"
            items = []
            while i < len(lines) and (re.match(r"(- |\d+\. )", lines[i]) or lines[i].startswith(" ")):
                if lines[i].startswith(" ") and items:  # nested item or continuation
                    items[-1][1].append(re.sub(r"^\s*(- |\d+\. )?", "", lines[i]))
                else:
                    items.append([re.sub(r"^(- |\d+\. )", "", lines[i]), []])
                i += 1
            lis = []
            for text, subs in items:
                sub = "".join(f"<li>{inline(s, source)}</li>" for s in subs if s.strip())
                lis.append(f"<li>{inline(text, source)}" + (f"<ul>{sub}</ul>" if sub else "") + "</li>")
            out.append(f"<{tag}>{''.join(lis)}</{tag}>")
        else:
            para = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||- |\d+\. |```)", lines[i]):
                para.append(lines[i])
                i += 1
            out.append(f"<p>{inline(' '.join(para), source)}</p>")
    return "\n".join(out)


def build(repo=REPO):
    readme = (repo / "README.md").read_text()
    intro = readme.split("\n## ")[0].split("\n", 1)[1].strip()
    nav, parts = [], []
    for label, source, heading, folded, *title in SECTIONS:
        anchor = re.sub(r"[^a-z0-9]+", "-", heading.lstrip("# ").lower()).strip("-")
        if label:
            nav.append(f'<a href="#{anchor}">{html.escape(label)}</a>')
        body = render(section((repo / source).read_text(), heading), source)
        title = html.escape(title[0] if title else heading.lstrip("# "))
        src = f'<p class="src">From <a href="{BLOB}{source}">{source}</a></p>'
        if folded:
            body = f"<details><summary>Show the full assessment</summary>{body}</details>"
        parts.append(f'<section id="{anchor}"><h2>{title}</h2>{body}{src}</section>')
    return TEMPLATE.format(intro=render(intro, "README.md"), nav="".join(nav), sections="\n".join(parts))


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent Home: building software with coding agents</title>
<meta name="description" content="A solo developer's toolkit for building software with coding agents: skills, project standard, templates and machine setup.">
<style>
:root {{ --bg:#fbfaf7; --fg:#1d1c1a; --muted:#6b6862; --line:#e4e1da; --soft:#f2efe8; --accent:#9a4a1c; }}
@media (prefers-color-scheme: dark) {{ :root {{ --bg:#151413; --fg:#ece9e3; --muted:#a29e96; --line:#2f2d2a; --soft:#1e1d1b; --accent:#e0915f; }} }}
* {{ box-sizing:border-box; }}
html {{ scroll-behavior:smooth; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:16px/1.65 ui-sans-serif,-apple-system,"Segoe UI",system-ui,sans-serif; }}
main, header, nav, footer {{ max-width:880px; margin:0 auto; padding:0 24px; }}
header {{ padding-top:72px; padding-bottom:16px; }}
h1 {{ font:600 clamp(2.2rem,6vw,3.4rem)/1.05 ui-serif,Georgia,serif; letter-spacing:-.02em; margin:0 0 20px; }}
header p {{ font-size:1.15rem; color:var(--muted); max-width:62ch; }}
nav {{ position:sticky; top:0; background:var(--bg); border-bottom:1px solid var(--line); display:flex; gap:18px; flex-wrap:wrap; padding-top:12px; padding-bottom:12px; font-size:.9rem; z-index:1; }}
nav a {{ color:var(--muted); text-decoration:none; }}
nav a:hover, nav a:focus-visible {{ color:var(--fg); }}
section {{ scroll-margin-top:56px; padding:48px 0 8px; border-bottom:1px solid var(--line); }}
h2 {{ font:600 1.6rem/1.2 ui-serif,Georgia,serif; margin:0 0 16px; }}
h3 {{ font-size:1rem; margin:32px 0 8px; }}
a {{ color:var(--accent); }}
a:focus-visible, summary:focus-visible {{ outline:2px solid var(--accent); outline-offset:2px; }}
code {{ font:.88em ui-monospace,SFMono-Regular,Menlo,monospace; background:var(--soft); padding:1px 5px; border-radius:4px; }}
pre {{ font:12px/1.35 ui-monospace,SFMono-Regular,Menlo,monospace; background:var(--soft); padding:16px; border-radius:8px; overflow-x:auto; }}
.table {{ overflow-x:auto; margin:16px 0; }}
table {{ border-collapse:collapse; width:100%; font-size:.92rem; }}
th, td {{ text-align:left; vertical-align:top; padding:8px 12px 8px 0; border-bottom:1px solid var(--line); }}
th {{ color:var(--muted); font-weight:500; font-size:.8rem; text-transform:uppercase; letter-spacing:.04em; }}
li {{ margin:6px 0; }}
summary {{ cursor:pointer; color:var(--accent); margin:8px 0; }}
.src {{ font-size:.8rem; color:var(--muted); margin-top:24px; }}
.src a {{ color:inherit; }}
footer {{ padding-top:32px; padding-bottom:64px; color:var(--muted); font-size:.85rem; }}
</style>
</head>
<body>
<header>
<h1>Agent Home</h1>
{intro}
<p><a href="https://github.com/c4rl0s04/agent-home">Source on GitHub</a></p>
</header>
<nav aria-label="Sections">{nav}</nav>
<main>
{sections}
</main>
<footer>Generated from the repository's docs. <a href="https://github.com/c4rl0s04/agent-home/blob/main/LICENSE">MIT license</a>, except third-party skills.</footer>
</body>
</html>
"""


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else REPO / "site")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(build())
    print(f"Wrote {out / 'index.html'}")
