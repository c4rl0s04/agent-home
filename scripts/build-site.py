#!/usr/bin/env python3
"""Build the public page (site/index.html) from the repository's docs.

Every word on the page comes from a doc: the building's floors and pieces from
docs/solo-architecture.md, the rule layers, work sizes, principles and repository layout from the
project standard, and the skill map from docs/skills.md. A heading or table the page relies on
that is renamed or removed makes the build fail. The building drawing is site-src/building.svg,
made by site-src/building.mjs with the anatomy skill; its floor count must match the doc.
Usage: python3 scripts/build-site.py [output_dir]
"""

import html
import json
import posixpath
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BLOB = "https://github.com/c4rl0s04/agent-home/blob/main/"
STANDARD = "skills/start-project/references/standard.md"
ARCH = "docs/solo-architecture.md"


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
    for part in re.split(r"(\[`[^`]+`\]\([^)\s]+\)|`[^`]+`)", text):
        if m := re.fullmatch(r"\[`([^`]+)`\]\(([^)\s]+)\)", part):
            target = html.escape(link(m.group(2), source))
            out.append(f'<a href="{target}"><code>{html.escape(m.group(1))}</code></a>')
            continue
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


def read(repo, source):
    return (repo / source).read_text()


def table(md):
    """Rows of the first Markdown table in md, header excluded, as lists of raw cells."""
    rows = [cells(line) for line in md.splitlines() if line.startswith("|")]
    if len(rows) < 3:
        raise SystemExit("expected a table")
    return rows[2:]


def floors(repo):
    """Ground floor, the nine floors and the team layer of the solo architecture's building."""
    text = read(repo, ARCH)
    building = section(text, "## The building")
    intro = building.split("\n\n")[0]
    fence = building[building.index("```"):]
    team = " ".join(re.sub(r"[│┌┐├┤└┘─]", "", line).strip() for line in fence.splitlines() if "│" in line)
    team = re.search(r"Team layer: (.+?)\s+Skip", team).group(1)
    out = [{"id": 0, "name": "Ground floor", "question": "Your application", "text": inline(intro, ARCH), "pieces": []}]
    for m in re.finditer(r"^### (\d+) · ([^:]+): (.+)$", text, re.M):
        n, name, question = int(m.group(1)), m.group(2).strip(), m.group(3).strip()
        gap = "(main gap)" in question
        question = question.replace("(main gap)", "").strip()
        pieces = []
        for piece, forus, where, cap, status in table(section(text, m.group(0))):
            pieces.append({"piece": inline(piece, ARCH), "forus": inline(forus, ARCH), "where": inline(where, ARCH),
                           "status": status, "have": status.startswith("Have")})
        out.append({"id": n, "name": name, "question": question, "gap": gap, "pieces": pieces})
    out.append({"id": len(out), "name": "Team layer", "question": "Skipped: built for teams and companies",
                "text": inline(team[0].upper() + team[1:] + ".", ARCH), "pieces": [], "skip": True})
    if [f["id"] for f in out] != list(range(len(out))):
        raise SystemExit("floors in docs/solo-architecture.md are not numbered 1..n")
    return out


def layers(repo):
    return [{"layer": inline(a, STANDARD), "loaded": inline(b, STANDARD), "holds": inline(c, STANDARD)}
            for a, b, c in table(read(repo, STANDARD).split("\n## ")[0])]


def sizes(repo):
    body = section(read(repo, STANDARD), "## Work sizes")
    out = []
    for size, typical, flow in table(body):
        out.append({"size": size.strip("*"), "typical": inline(typical, STANDARD),
                    "steps": [inline(s.strip(), STANDARD) for s in flow.split("→")]})
    notes = [render(p, STANDARD) for p in body.split("\n\n") if p and not p.startswith("|") and not p.startswith("Decide")]
    return out, notes


def principles(repo):
    out = []
    for line in section(read(repo, STANDARD), "## Principles").splitlines():
        if m := re.match(r"- \*\*(.+?)\*\* (.+)", line):
            out.append({"title": inline(m.group(1), STANDARD), "text": inline(m.group(2), STANDARD)})
    if not out:
        raise SystemExit("no principles found")
    return out


def layout(repo):
    body = section(read(repo, STANDARD), "## Repository layout")
    fence = re.search(r"```text\n(.+?)\n```", body, re.S).group(1)
    out = []
    for line in fence.splitlines():
        path, _, note = line.partition("#")
        out.append({"path": path.strip(), "note": inline(note.strip(), STANDARD), "dir": path.strip().endswith("/")})
    return out


def building_svg(repo, count):
    svg = read(repo, "site-src/building.svg")
    drawn = len(set(re.findall(r'data-floor="(\d+)"', svg)))
    if drawn != count:
        raise SystemExit(f"site-src/building.svg draws {drawn} floors but the doc has {count}: "
                         "update FLOORS in site-src/building.mjs and run it")
    return svg, read(repo, "site-src/building.js")


def build(repo=REPO):
    readme = read(repo, "README.md")
    intro = readme.split("\n## ")[0].split("\n", 1)[1].strip().split("\n\n")[0]  # first paragraph only
    born = section(readme, "## How a project is born")
    data = floors(repo)
    svg, kit = building_svg(repo, len(data))
    work, work_notes = sizes(repo)
    delegation = render(section(read(repo, STANDARD), "## Delegated changes"), STANDARD)
    skill_map = read(repo, "docs/skills.md")
    skill_intro = render(section(skill_map, "# Skill map").split("\n## ", 1)[0], "docs/skills.md")
    skills = "".join(f'<h3>{html.escape(h.lstrip("# "))}</h3>' + render(section(skill_map, h), "docs/skills.md")
                     for h in ("## Every project", "## Projects with an interface", "## Only when the context needs it"))
    claims = render(section(read(repo, ARCH), "## What this does not claim"), ARCH)
    have = sum(p["have"] for f in data for p in f["pieces"])
    skip = sum(not p["have"] for f in data for p in f["pieces"])

    layer_html = "".join(
        f'<li class="layer" style="--i:{i}"><div class="layer-name">{l["layer"]}</div>'
        f'<div class="layer-when">{l["loaded"]}</div><div class="layer-holds">{l["holds"]}</div></li>'
        for i, l in enumerate(layers(repo)))
    lanes = "".join(
        f'<div class="lane"><div class="lane-size" data-size="{w["size"]}">{w["size"]}</div>'
        f'<div class="lane-body"><div class="lane-typical">{w["typical"]}</div><ol class="steps">'
        + "".join(f"<li>{s}</li>" for s in w["steps"]) + "</ol></div></div>" for w in work)
    cards = "".join(f'<li class="card"><h3>{p["title"]}</h3><p>{p["text"]}</p></li>' for p in principles(repo))
    tree = "".join(f'<li class="{"dir" if e["dir"] else "file"}"><code>{html.escape(e["path"])}</code><span>{e["note"]}</span></li>'
                   for e in layout(repo))
    floor_buttons = "".join(
        f'<button type="button" data-goto="{f["id"]}" aria-pressed="false">'
        f'<span class="fb-n">{"G" if f["id"] == 0 else ("T" if f.get("skip") else f["id"])}</span>'
        f'<span class="fb-name">{html.escape(f["name"])}</span></button>' for f in reversed(data))
    src = lambda path: f'<p class="src">From <a href="{BLOB}{path}">{path}</a></p>'
    return fill(read(repo, "site-src/page.html"),
        isocss=read(repo, "site-src/iso.css"), intro=render(intro, "README.md"), born=render(born, "README.md"), svg=svg, kit=kit,
        floors=json.dumps(data), have=have, skip=skip, nfloors=len(data) - 2, floor_buttons=floor_buttons,
        layers=layer_html, lanes=lanes, work_notes="".join(work_notes), delegation=delegation,
        cards=cards, tree=tree, skills=skills, skill_intro=skill_intro,
        claims=claims, src_arch=src(ARCH), src_std=src(STANDARD), src_skills=src("docs/skills.md"), src_readme=src("README.md"),
        blob=BLOB)


def fill(template, **values):
    """Replace each @@name@@ in the template; a token without a value fails the build."""
    out = re.sub(r"@@(\w+)@@", lambda m: str(values[m.group(1)]), template)
    return out


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else REPO / "site")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(build())
    print(f"Wrote {out / 'index.html'}")
