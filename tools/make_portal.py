#!/usr/bin/env python3
"""Build the [wip] portal, the suite's site at https://skohscripts.github.io/wip/.

Spec: docs/spec/portal.md. Pages are written in Markdown: Home, Progress and Story in portal/en/ and portal/fr/, the
plan (docs/plan/README.md) and the decisions (docs/decisions/) in English only. Progress and the Gantt chart come from
the committed snapshot through tools/make_gantt.py, so the portal shows what the daily refresh committed.

    python3 tools/make_portal.py --out _site   # write the site into _site
    python3 tools/make_portal.py --check       # build in memory and report errors (CI)

Standard library only. The Markdown renderer covers the subset these pages use; the shared documentation generator
(issue #18) replaces it later.
"""

import argparse
import html
import json
import posixpath
import re
import sys
from pathlib import Path

import make_gantt

ROOT = Path(__file__).resolve().parent.parent
OWNER = "SKOHscripts"
GITHUB = f"https://github.com/{OWNER}/wip"
LANGUAGES = ("en", "fr")
# Pages written in both languages: portal/<language>/<source>.md, served at <prefix><page>/.
BILINGUAL = (("index", ""), ("progress", "progress"), ("story", "story"))
PREFIX = {"en": "", "fr": "fr/"}
PLAN = "docs/plan/README.md"
CHART = "docs/plan/gantt.md"
DECISIONS = "docs/decisions"
PLACEHOLDERS = ("progress", "gantt", "steps")
STATUS = re.compile(r"Status: (proposed|accepted|rejected|superseded by \d{4}) on (\d{4}-\d{2}-\d{2})\.")

TEXT = {
    "en": {
        "menu": [("", "Home"), ("progress", "Progress and roadmap"), ("story", "Story"), ("plan", "Plan"),
                 ("decisions", "Decisions")],
        "menu_label": "Portal", "other": "Français", "other_lang": "fr",
        "part": "Part", "progress": "Progress", "closed": "Closed issues", "step": "Suite step",
        "issue": "Issue", "wave": "Wave", "decision": "decision to take",
        "no_work": "There is no open work.", "no_progress": "No progress data yet.",
        "chart_note": "Each bar sits in its wave: wave 1 can start now, and an issue comes in the wave after its last "
                      "blocker. Highlighted rows are decisions to take. What each issue waits for, and the deferred "
                      "issues:",
        "register": ["Number", "Decision", "Status", "Date"],
        "footer": "[wip] is free software under the GNU AGPL v3.0 or later.", "source": "Source code",
    },
    "fr": {
        "menu": [("fr/", "Accueil"), ("fr/progress", "Avancement et feuille de route"), ("fr/story", "Histoire"),
                 ("plan", "Plan (en anglais)"), ("decisions", "Décisions (en anglais)")],
        "menu_label": "Portail", "other": "English", "other_lang": "en",
        "part": "Partie", "progress": "Avancement", "closed": "Issues fermées", "step": "Étape de la suite",
        "issue": "Issue", "wave": "Vague", "decision": "décision à prendre",
        "no_work": "Aucun travail ouvert.", "no_progress": "Pas encore de données d’avancement.",
        "chart_note": "Chaque barre est dans sa vague : la vague 1 peut commencer tout de suite, et une issue vient "
                      "dans la vague qui suit son dernier bloquant. Les lignes mises en avant sont des décisions à "
                      "prendre. Ce qu’attend chaque issue, et les issues reportées :",
        "register": ["Numéro", "Décision", "Statut", "Date"],
        "footer": "[wip] est un logiciel libre sous licence GNU AGPL v3.0 ou ultérieure.", "source": "Code source",
    },
}

STYLE = """/* Provisional theme of the [wip] portal (docs/decisions/0002-sites-first.md, point 4): the suite theme replaces it
   (issue #1). No font, script or stylesheet from another origin. */
:root { color-scheme: light dark; --fg: #1b1b1f; --muted: #5d5e66; --bg: #fbfbfe; --line: #d6d7de; --accent: #3557b7;
  --bar: #7d93d6; --decision: #c0466c; }
@media (prefers-color-scheme: dark) {
  :root { --fg: #e4e4ea; --muted: #a8a9b3; --bg: #16171b; --line: #3a3b43; --accent: #a8bcff; --bar: #5a70b3;
    --decision: #e07898; }
}
* { box-sizing: border-box; }
body { margin: 0; font: 16px/1.55 system-ui, sans-serif; color: var(--fg); background: var(--bg); }
header, main, footer { max-width: 60rem; margin: 0 auto; padding: 1rem; }
header { display: flex; flex-wrap: wrap; gap: .5rem 1.5rem; align-items: center; border-bottom: 1px solid var(--line); }
header nav ul { display: flex; flex-wrap: wrap; gap: .25rem 1rem; list-style: none; margin: 0; padding: 0; }
.brand { font-weight: 700; font-size: 1.2rem; }
a { color: var(--accent); }
a[aria-current="page"] { font-weight: 700; text-decoration: none; }
h1 { line-height: 1.2; }
table { border-collapse: collapse; margin: 1rem 0; display: block; max-width: 100%; overflow-x: auto; position: relative; }
th, td { border: 1px solid var(--line); padding: .3rem .5rem; text-align: left; vertical-align: top; }
pre { overflow-x: auto; padding: .75rem; border: 1px solid var(--line); }
code { font-family: ui-monospace, monospace; font-size: .9em; }
blockquote { margin: 1rem 0; padding-left: 1rem; border-left: 3px solid var(--line); color: var(--muted); }
.progress-bar { font-family: ui-monospace, monospace; white-space: nowrap; }
.gantt { font-size: .85rem; }
.gantt th[scope="row"] { font-weight: 400; min-width: 16rem; }
.gantt td { min-width: 1.6rem; padding: 0; }
.gantt td.bar { background: var(--bar); }
.gantt tr.decision td.bar { background: var(--decision); }
.gantt tr.section th { background: var(--line); }
.visually-hidden { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
footer { border-top: 1px solid var(--line); color: var(--muted); font-size: .9rem; }
"""


class BuildError(Exception):
    """One or more errors, each naming its file."""

    def __init__(self, errors):
        super().__init__("\n".join(errors))
        self.errors = errors


# --- Markdown subset ---------------------------------------------------------------------------------------------

LIST_ITEM = re.compile(r"( *)([-*]|\d+\.) +(.*)")
INLINE = re.compile(r"`([^`]+)`|!\[([^\]]*)\]\(([^)\s]+)\)|\[((?:[^\[\]]|\[[^\]]*\])+)\]\(([^)\s]+)\)|<(https?://[^>\s]+)>")


def slug(text):
    """GitHub-style heading anchor: lower case, punctuation removed, spaces as hyphens."""
    text = re.sub(r"<[^>]+>", "", text).lower()
    return re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE).strip().replace(" ", "-")


def emphasis(text):
    """Bold and italic on already escaped text."""
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    return re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", text)


def inline(text, href):
    """Render inline Markdown; `href(url)` rewrites each link target."""
    out, last = [], 0
    for m in INLINE.finditer(text):
        out.append(emphasis(html.escape(text[last:m.start()], quote=False)))
        code, alt, src, label, url, auto = m.groups()
        if code is not None:
            out.append(f"<code>{html.escape(code, quote=False)}</code>")
        elif src is not None:
            out.append(f'<img src="{html.escape(href(src))}" alt="{html.escape(alt)}">')
        elif url is not None:
            out.append(f'<a href="{html.escape(href(url))}">{inline(label, href)}</a>')
        else:
            out.append(f'<a href="{html.escape(auto)}">{html.escape(auto)}</a>')
        last = m.end()
    out.append(emphasis(html.escape(text[last:], quote=False)))
    return "".join(out)


def cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|") and not line.endswith("\\|"):
        line = line[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def starts_block(line):
    return bool(re.match(r"(#{1,6} |```|> ?|\|)", line)) or bool(LIST_ITEM.fullmatch(line)) or line.strip() == "---"


def render_list(lines, href):
    """A list whose first line is an item; items continue on lines indented past the marker."""
    indent = len(LIST_ITEM.fullmatch(lines[0]).group(1))
    ordered = LIST_ITEM.fullmatch(lines[0]).group(2)[0].isdigit()
    items, i = [], 0
    while i < len(lines):
        m = LIST_ITEM.fullmatch(lines[i])
        content = len(m.group(0)) - len(m.group(3))  # column where the item's text starts
        body = [m.group(3)]
        i += 1
        while i < len(lines):
            line = lines[i]
            item = LIST_ITEM.fullmatch(line)
            if item and len(item.group(1)) <= indent:
                break
            spaces = len(line) - len(line.lstrip(" "))
            body.append(line[min(spaces, content):])
            i += 1
        while body and not body[-1].strip():
            body.pop()
        inner = render_blocks(body, href)
        # A tight item (a single paragraph, maybe followed by a nested list) loses its <p>.
        if inner.startswith("<p>") and inner.count("<p>") == 1:
            inner = inner.replace("<p>", "", 1).replace("</p>", "", 1)
        items.append(f"<li>{inner}</li>")
    tag = "ol" if ordered else "ul"
    return f"<{tag}>\n" + "\n".join(items) + f"\n</{tag}>"


def render_blocks(lines, href):
    """Render Markdown lines into HTML blocks."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or re.fullmatch(r"\s*<!--.*-->\s*", line):
            i += 1
        elif line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            language = line[3:].strip()
            attr = f' class="language-{html.escape(language)}"' if language else ""
            out.append(f"<pre><code{attr}>" + html.escape("\n".join(lines[i + 1:j]), quote=False) + "</code></pre>")
            i = j + 1
        elif re.match(r"#{1,6} ", line):
            level = len(line.split(" ")[0])
            text = inline(line[level + 1:].strip(), href)
            out.append(f'<h{level} id="{slug(text)}">{text}</h{level}>')
            i += 1
        elif line.strip() == "---":
            out.append("<hr>")
            i += 1
        elif line.startswith(">"):
            j = i
            while j < len(lines) and lines[j].startswith(">"):
                j += 1
            quoted = [re.sub(r"^> ?", "", l) for l in lines[i:j]]
            out.append("<blockquote>\n" + render_blocks(quoted, href) + "\n</blockquote>")
            i = j
        elif line.startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\|?[\s:|-]+\|?", lines[i + 1].strip()):
            head = cells(line)
            j = i + 2
            rows = []
            while j < len(lines) and lines[j].startswith("|"):
                rows.append(cells(lines[j]))
                j += 1
            table = ["<table>", "<thead><tr>" + "".join(f"<th>{inline(c, href)}</th>" for c in head) + "</tr></thead>",
                     "<tbody>"]
            table += ["<tr>" + "".join(f"<td>{inline(c, href)}</td>" for c in row) + "</tr>" for row in rows]
            out.append("\n".join(table + ["</tbody>", "</table>"]))
            i = j
        elif LIST_ITEM.fullmatch(line):
            j = i + 1
            indent = len(LIST_ITEM.fullmatch(line).group(1))
            while j < len(lines):
                nxt = lines[j]
                if not nxt.strip():
                    # A blank line continues the list only when an indented line or another item follows.
                    k = j + 1
                    if k < len(lines) and (lines[k].startswith(" " * (indent + 2)) or LIST_ITEM.fullmatch(lines[k])):
                        j += 1
                        continue
                    break
                item = LIST_ITEM.fullmatch(nxt)
                if not (item or nxt.startswith(" ") or not starts_block(nxt)):
                    break
                if item and (len(item.group(1)) < indent or len(item.group(1)) == indent
                             and item.group(2)[0].isdigit() != LIST_ITEM.fullmatch(line).group(2)[0].isdigit()):
                    break  # a shallower item, or a list of the other kind, starts a new block
                j += 1
            out.append(render_list(lines[i:j], href))
            i = j
        else:
            j = i + 1
            while j < len(lines) and lines[j].strip() and not starts_block(lines[j]):
                j += 1
            out.append("<p>" + inline(" ".join(l.strip() for l in lines[i:j]), href) + "</p>")
            i = j
    return "\n".join(out)


def markdown(text, href=lambda url: url):
    return render_blocks(text.splitlines(), href)


# --- Pages and links ---------------------------------------------------------------------------------------------

def page_of_source(path):
    """The page (a folder of the site, "" for the home page) that a repository file is published as, or None."""
    for language in LANGUAGES:
        for source, page in BILINGUAL:
            if path == f"portal/{language}/{source}.md":
                return PREFIX[language] + page
    if path == PLAN:
        return "plan"
    if path == CHART:
        return "progress"
    if path in (DECISIONS, DECISIONS + "/"):
        return "decisions"
    if path.startswith(DECISIONS + "/") and path.endswith(".md"):
        return "decisions/" + Path(path).stem
    return None


def relative(from_page, to_page):
    """Relative URL between two pages, each served as <page>/index.html."""
    to_dir = to_page.strip("/")
    rel = posixpath.relpath(to_dir or ".", from_page.strip("/") or ".")
    return "./" if rel == "." else rel.rstrip("/") + "/"


def make_href(root, source, page, errors):
    """Link rewriter for a page built from `source`: repository paths become portal pages or GitHub links."""

    def href(url):
        if re.match(r"[a-z][a-z0-9+.-]*:", url) or url.startswith("#"):
            return url
        target, _, anchor = url.partition("#")
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
        if path.startswith("..") or not (root / path).exists():
            errors.append(f"{source}: broken link {url}")
            return url
        fragment = f"#{anchor}" if anchor else ""
        published = page_of_source(path)
        if published is not None:
            return relative(page, published) + fragment
        kind = "tree" if (root / path).is_dir() else "blob"
        return f"{GITHUB}/{kind}/main/{path}{fragment}"

    return href


def wrap(page, language, title, body, other_page):
    """The HTML page: menu, link to the other language, footer."""
    text = TEXT[language]
    section = "decisions" if page.startswith("decisions") else page.strip("/")
    items = []
    for target, label in text["menu"]:
        current = ' aria-current="page"' if target.strip("/") == section else ""
        items.append(f'<li><a href="{relative(page, target)}"{current}>{html.escape(label)}</a></li>')
    return f"""<!DOCTYPE html>
<html lang="{language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · [wip]</title>
<link rel="stylesheet" href="{relative(page, '')}style.css">
</head>
<body>
<header>
<a class="brand" href="{relative(page, PREFIX[language])}">[wip]</a>
<nav aria-label="{text['menu_label']}"><ul>
{chr(10).join(items)}
</ul></nav>
<a href="{relative(page, other_page)}" hreflang="{text['other_lang']}" lang="{text['other_lang']}">{text['other']}</a>
</header>
<main>
{body}
</main>
<footer>
<p>{html.escape(text['footer'])} <a href="{GITHUB}">{text['source']}</a></p>
</footer>
</body>
</html>
"""


def title_of(body_html, fallback):
    m = re.search(r"<h1[^>]*>(.*?)</h1>", body_html, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))) if m else fallback


# --- Generated blocks --------------------------------------------------------------------------------------------

def progress_html(snapshot, language):
    """portal R2: the progress table, from the snapshot's progress (gantt spec R10)."""
    text = TEXT[language]
    progress = snapshot.get("progress") or {}
    rows = []
    for s in progress.get("steps", []):
        rows.append((f"{GITHUB}/issues/{s['number']}", f"{text['step']} {s['step']} · {s['name']}", s))
    for m in progress.get("milestones", []):
        name = make_gantt.DISPLAY.get(m["repo"], m["repo"])
        rows.append((f"https://github.com/{OWNER}/{m['repo']}/milestone/{m['number']}", f"{name} · {m['title']}", m))
    if not rows:
        return f"<p>{text['no_progress']}</p>"
    out = ["<table>", f"<thead><tr><th>{text['part']}</th><th>{text['progress']}</th><th>{text['closed']}</th>"
                      "</tr></thead>", "<tbody>"]
    for url, label, part in rows:
        shown, counts = make_gantt.bar(part["done"], part["total"])
        out.append(f'<tr><td><a href="{html.escape(url)}">{html.escape(label)}</a></td>'
                   f'<td class="progress-bar">{html.escape(shown)}</td><td>{html.escape(counts)}</td></tr>')
    return "\n".join(out + ["</tbody>", "</table>"])


def gantt_html(snapshot, language):
    """portal R4: the Gantt chart as an HTML table, one row per issue in its wave, grouped by section, no script."""
    text = TEXT[language]
    plan = make_gantt.schedule(snapshot)
    waves = plan["waves"]
    if not waves:
        return f"<p>{text['no_work']}</p>"
    issues = {make_gantt.key(i): i for i in snapshot["issues"]}
    last = max(waves.values())
    sections = {}
    for k in waves:
        name, order = make_gantt.group_of(issues[k])
        sections.setdefault((order, name), []).append(k)
    out = ['<table class="gantt">', "<thead><tr>" + f'<th scope="col">{text["issue"]}</th>'
           + "".join(f'<th scope="col"><span class="visually-hidden">{text["wave"]} </span>{n}</th>'
                     for n in range(1, last + 1)) + "</tr></thead>", "<tbody>"]
    for (_, name), keys in sorted(sections.items()):
        out.append(f'<tr class="section"><th scope="rowgroup" colspan="{last + 1}">{html.escape(name)}</th></tr>')
        for k in sorted(keys, key=lambda k: (waves[k], make_gantt.sort_key(k))):
            repo, number = k.split("#")
            decision = "decision" in issues[k]["labels"]
            label = (f'<a href="https://github.com/{OWNER}/{repo}/issues/{number}">{html.escape(k)}</a> '
                     + html.escape(make_gantt.short(issues[k]["title"])))
            if decision:
                label += f' <span class="visually-hidden">({text["decision"]})</span>'
            row = [f'<tr{" class=" + chr(34) + "decision" + chr(34) if decision else ""}>',
                   f'<th scope="row">{label}</th>']
            for n in range(1, last + 1):
                row.append(f'<td class="bar"><span class="visually-hidden">{text["wave"]} {n}</span></td>'
                           if n == waves[k] else "<td></td>")
            out.append("".join(row) + "</tr>")
    out += ["</tbody>", "</table>", f'<p>{html.escape(text["chart_note"])} <a href="{GITHUB}/blob/main/{CHART}">{CHART}</a>.</p>']
    return "\n".join(out)


def steps_markdown(root):
    """portal R2: the "Steps" table of the plan."""
    section = (root / PLAN).read_text(encoding="utf-8").split("\n## Steps\n", 1)[1].split("\n## ", 1)[0]
    return "\n".join(line for line in section.splitlines() if line.startswith("|"))


# --- Build -------------------------------------------------------------------------------------------------------

def decision_files(root):
    return sorted(p for p in (root / DECISIONS).glob("[0-9][0-9][0-9][0-9]-*.md"))


def build(root=ROOT, snapshot=None):
    """Every page of the portal as {relative file path: content}; raises BuildError listing every error."""
    errors = []
    files = {"style.css": STYLE}
    if snapshot is None:
        snapshot = json.loads((root / make_gantt.SNAPSHOT.relative_to(make_gantt.ROOT)).read_text(encoding="utf-8"))

    def add(page, language, source, text, other_page, blocks=None):
        page = page.strip("/")
        href = make_href(root, source, page, errors)

        def fill(m):
            name = m.group(1)
            if name not in PLACEHOLDERS:
                errors.append(f"{source}: unknown placeholder {{{{{name}}}}}")
                return ""
            # Generated blocks are HTML: a marker paragraph is swapped after rendering.
            return f"\n\n@@{name}@@\n\n"

        body = markdown(re.sub(r"\{\{\s*([\w-]+)\s*\}\}", fill, text), href)
        for name in PLACEHOLDERS:
            if f"<p>@@{name}@@</p>" in body:
                body = body.replace(f"<p>@@{name}@@</p>", blocks[name](href) if blocks else "")
        files[(page + "/" if page else "") + "index.html"] = wrap(page, language, title_of(body, "[wip]"), body,
                                                                 other_page)

    for language in LANGUAGES:
        other = TEXT[language]["other_lang"]
        for source, page in BILINGUAL:
            path = f"portal/{language}/{source}.md"
            if not (root / path).exists():
                errors.append(f"{path}: missing (each page exists in English and French)")
                continue
            blocks = {
                "progress": lambda href, lang=language: progress_html(snapshot, lang),
                "gantt": lambda href, lang=language: gantt_html(snapshot, lang),
                "steps": lambda href: markdown(steps_markdown(root), href),
            }
            add(PREFIX[language] + page, language, path, (root / path).read_text(encoding="utf-8"),
                PREFIX[other] + page, blocks)

    add("plan", "en", PLAN, (root / PLAN).read_text(encoding="utf-8"), "fr/")

    register = []
    for path in decision_files(root):
        source = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = [l for l in text.splitlines() if l.strip()]
        status = STATUS.match(lines[1]) if len(lines) > 1 and lines[0].startswith("# ") else None
        if not status:
            errors.append(f"{source}: the first line under the title must be "
                          "'Status: <proposed | accepted | rejected | superseded by NNNN> on YYYY-MM-DD.'")
            continue
        page = "decisions/" + path.stem
        add(page, "en", source, text, "fr/")
        register.append((path.stem[:4], lines[0][2:].strip(), status.group(1), status.group(2), path.stem))
    rows = "\n".join(f"| {n} | [{title.replace('|', chr(92) + '|')}]({stem}.md) | {status} | {date} |"
                     for n, title, status, date, stem in register)
    index = (f"# Decisions\n\nThe decisions of the [wip] suite, one page each. Each tool records its own as well: "
             f"[HERMES](https://skohscripts.github.io/hermes/decisions/), Kairos in its specifications.\n\n"
             f"| {' | '.join(TEXT['en']['register'])} |\n|---|---|---|---|\n{rows}\n")
    # The register is built as if it were docs/decisions/README.md, so its links resolve next to the decision files.
    href = make_href(root, DECISIONS + "/README.md", "decisions", errors)
    body = markdown(index, href)
    files["decisions/index.html"] = wrap("decisions", "en", "Decisions", body, "fr/")

    if errors:
        raise BuildError(errors)
    return files


def main(argv=None, root=ROOT, snapshot=None):
    parser = argparse.ArgumentParser(description="Build the [wip] portal (docs/spec/portal.md).")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="write the site into this folder")
    mode.add_argument("--check", action="store_true", help="build in memory and report errors")
    args = parser.parse_args(argv)
    try:
        files = build(root, snapshot)
    except BuildError as error:
        for line in error.errors:
            print(line, file=sys.stderr)
        return 1
    if args.out:
        for name, content in files.items():
            target = args.out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8")
        print(f"{len(files)} files written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
