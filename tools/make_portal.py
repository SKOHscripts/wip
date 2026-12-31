#!/usr/bin/env python3
"""Build the [wip] portal, the suite's site at https://skohscripts.github.io/wip/.

Spec: docs/spec/portal.md. Pages are written in Markdown: Home, Progress, Compatibility and Story in portal/en/ and
portal/fr/, the plan (docs/plan/README.md) and the decisions (docs/decisions/) in English only. Progress and the Gantt
chart come from the committed snapshot through tools/make_gantt.py, the compatibility table from
portal/compatibility.json, so the portal shows what the daily refresh committed.

    python3 tools/make_portal.py --out _site   # write the site into _site
    python3 tools/make_portal.py --check       # build in memory and report errors (CI)
    python3 tools/make_portal.py --fetch       # refresh portal/compatibility.json from the tools' tags (gh, git)

Every page carries the suite bar (docs/spec/suite-bar.md) and the suite theme (docs/spec/theme.md), and the build
writes the portal's search-index.json in the suite's format.

The pages are rendered by the suite's documentation-site generator, tools/make_site.py (portal R14), so --out and
--check need its pinned dependencies (tools/requirements-site.txt); --fetch runs on the standard library alone.
"""

import argparse
import base64
import html
import itertools
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import make_gantt
import suite_bar
import versions

ROOT = Path(__file__).resolve().parent.parent
OWNER = "SKOHscripts"
GITHUB = f"https://github.com/{OWNER}/wip"
LANGUAGES = ("en", "fr")
# Pages written in both languages: portal/<language>/<source>.md, served at <prefix><page>.
BILINGUAL = (("index", ""), ("progress", "progress/"), ("compatibility", "compatibility/"), ("story", "story/"))
PREFIX = {"en": "", "fr": "fr/"}
PLAN = "docs/plan/README.md"
CHART = "docs/plan/gantt.md"
DECISIONS = "docs/decisions"
COMPATIBILITY = "portal/compatibility.json"
TOOLS = {"hermes": "HERMES", "kairos": "Kairos"}
PLACEHOLDERS = ("summary", "progress", "steps", "compatibility")
# portal R2: the portal's own layout, on the suite theme's tokens and components (theme R7).
STYLESHEET = Path(__file__).resolve().parent / "portal" / "style.css"

TEXT = {
    "en": {
        "menu": [("", "Home"), ("progress/", "Progress and roadmap"), ("compatibility/", "Compatibility"),
                 ("story/", "Story"), ("plan/", "Plan"), ("decisions/", "Decisions")],
        "menu_label": "Portal", "other": "Français", "other_lang": "fr",
        "progress": "Progress", "closed": "Closed issues", "step": "Step",
        "kinds": {"wip": "Suite steps", "hermes": "Phases", "Kairos": "Versions"},
        "column": {"wip": "Suite step", "hermes": "Phase", "Kairos": "Version"},
        "figure": "{done} / {total} closed · {percent} %", "waves": "Open work in waves",
        "issue": "Issue", "wave": "Wave", "decision": "decision",
        "lines": ["In progress", "Next", "Decisions awaited"], "none": "None",
        "legend": "Legend", "legend_work": "Open work, filled, in its wave",
        "legend_decision": "Decision to take, hollow, also marked",
        "no_work": "There is no open work.", "no_progress": "No progress data yet.",
        "chart_note": "Each bar sits in its wave: wave 1 can start now, and an issue comes in the wave after its last "
                      "blocker. What each issue waits for, and the deferred issues:",
        "register": ["Number", "Decision", "Status", "Date"],
        "compat_head": ["{tool} version", "wip version", "Compatible {other} versions"],
        "no_release": "No release yet.", "no_compatibility": "No compatibility data yet.", "unreleased": "No release yet",
        "span": "{low} to {high} ({n} releases)", "before": "before versions",
        "not_release": "not a release ({commit})", "any": "any version", "undeclared": "not declared",
        "invalid": "invalid suite.json",
        "footer": "[wip] is free software under the GNU AGPL v3.0 or later.", "source": "Source code",
    },
    "fr": {
        "menu": [("fr/", "Accueil"), ("fr/progress/", "Avancement et feuille de route"),
                 ("fr/compatibility/", "Compatibilité"), ("fr/story/", "Histoire"), ("plan/", "Plan (en anglais)"),
                 ("decisions/", "Décisions (en anglais)")],
        "menu_label": "Portail", "other": "English", "other_lang": "en",
        "progress": "Avancement", "closed": "Issues fermées", "step": "Étape",
        "kinds": {"wip": "Étapes de la suite", "hermes": "Phases", "Kairos": "Versions"},
        "column": {"wip": "Étape de la suite", "hermes": "Phase", "Kairos": "Version"},
        "figure": "{done} / {total} fermées · {percent} %", "waves": "Travail ouvert en vagues",
        "issue": "Issue", "wave": "Vague", "decision": "décision",
        "lines": ["En cours", "Ensuite", "Décisions attendues"], "none": "Aucune",
        "legend": "Légende", "legend_work": "Travail ouvert, plein, dans sa vague",
        "legend_decision": "Décision à prendre, creuse, aussi marquée",
        "no_work": "Aucun travail ouvert.", "no_progress": "Pas encore de données d’avancement.",
        "chart_note": "Chaque barre est dans sa vague : la vague 1 peut commencer tout de suite, et une issue vient "
                      "dans la vague qui suit son dernier bloquant. Ce qu’attend chaque issue, et les issues "
                      "reportées :",
        "register": ["Numéro", "Décision", "Statut", "Date"],
        "compat_head": ["Version de {tool}", "Version de wip", "Versions compatibles de {other}"],
        "no_release": "Aucune version publiée pour l’instant.",
        "no_compatibility": "Pas encore de données de compatibilité.", "unreleased": "Aucune version publiée",
        "span": "{low} à {high} ({n} versions)", "before": "avant les versions",
        "not_release": "pas une version publiée ({commit})", "any": "toute version", "undeclared": "non déclaré",
        "invalid": "suite.json invalide",
        "footer": "[wip] est un logiciel libre sous licence GNU AGPL v3.0 ou ultérieure.", "source": "Code source",
    },
}

class BuildError(Exception):
    """One or more errors, each naming its file."""

    def __init__(self, errors):
        super().__init__("\n".join(errors))
        self.errors = errors


# --- Pages --------------------------------------------------------------------------------------------------------

def section_of(page):
    """The menu entry a page belongs to: its own address, or the register's for a decision."""
    return "decisions/" if page.startswith("decisions/") else page


def wrap(page, language, title, body, other_page, rel):
    """The HTML page: suite bar, menu, link to the other language, footer, on the suite theme (portal R10). `rel` is
    the generator's relative link between two pages."""
    text = TEXT[language]
    section = section_of(page)
    root = rel(page, "")
    items = []
    for target, label in text["menu"]:
        current = ' aria-current="page"' if target == section else ""
        items.append(f'<li><a href="{rel(page, target)}"{current}>{html.escape(label)}</a></li>')
    return f"""<!DOCTYPE html>
<html lang="{language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · [wip]</title>
{suite_bar.head(root)}
<link rel="stylesheet" href="{root}suite/theme.css">
<link rel="stylesheet" href="{root}style.css">
</head>
<body>
{suite_bar.bar("wip", language, root)}
<header class="site-header frame">
<nav aria-label="{text['menu_label']}"><ul>
{chr(10).join(items)}
</ul></nav>
<a class="lang" href="{rel(page, other_page)}" hreflang="{text['other_lang']}" lang="{text['other_lang']}">{text['other']}</a>
</header>
<main class="frame">
{body}
</main>
<footer class="site-footer frame">
<p>{html.escape(text['footer'])} <a href="{GITHUB}">{text['source']}</a></p>
</footer>
</body>
</html>
"""


HEADING = re.compile(r'<h([1-6]) id="([^"]*)">(.*?)</h\1>', flags=re.S)
BLOCK_TAG = re.compile(r"</?(?:p|li|ul|ol|table|thead|tbody|tr|th|td|blockquote|pre|hr|br)\b[^>]*>")


def plain(fragment):
    """The text of rendered HTML: block tags become spaces, other tags go, entities are decoded, spaces collapsed."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", BLOCK_TAG.sub(" ", fragment))).split())


def search_entries(page, language, title, body):
    """portal R11: one entry per heading section of a rendered page, in the suite's format (suite-bar R6). The page's
    own headings give the anchors, so the index and the page cannot disagree."""
    label = next(label for target, label in TEXT[language]["menu"] if target == section_of(page))
    sections, anchor, heading, start = [], "", title, 0
    for m in HEADING.finditer(body):
        sections.append((anchor, heading, body[start:m.start()]))
        anchor, heading, start = ("" if m.group(1) == "1" else m.group(2)), plain(m.group(3)), m.end()
    sections.append((anchor, heading, body[start:]))
    return [{"u": page + (f"#{anchor}" if anchor else ""), "p": title, "s": label, "h": heading, "x": plain(text),
             "i": [], "l": language} for anchor, heading, text in sections if anchor or plain(text)]


# --- Generated blocks --------------------------------------------------------------------------------------------

def parts(snapshot, language):
    """The progress of each repository, in the suite's order: {repo: [(label, url, done, total)]}, from the snapshot's
    progress (gantt spec R10)."""
    text = TEXT[language]
    progress = snapshot.get("progress") or {}
    out = {repo: [] for repo in make_gantt.REPOSITORIES}
    for s in progress.get("steps", []):
        out["wip"].append((f"{text['step']} {s['step']} · {s['name']}", f"{GITHUB}/issues/{s['number']}",
                           s["done"], s["total"]))
    for m in progress.get("milestones", []):
        out.setdefault(m["repo"], []).append(
            (m["title"], f"https://github.com/{OWNER}/{m['repo']}/milestone/{m['number']}", m["done"], m["total"]))
    return out


def issue_link(k):
    repo, number = k.split("#")
    return f'<a class="mono" href="https://github.com/{OWNER}/{repo}/issues/{number}">{html.escape(k)}</a>'


def summary_html(snapshot, language):
    """portal R12: where the suite stands, in three lines: per repository, its first unfinished part with its counts,
    then the unfinished part after it; then the decisions awaited, in the order of the waves."""
    text = TEXT[language]
    now, after = [], []
    for repo, rows in parts(snapshot, language).items():
        name = make_gantt.DISPLAY.get(repo, repo)
        unfinished = [row for row in rows if row[2] < row[3]]
        if unfinished:
            label, url, done, total = unfinished[0]
            now.append(f'<a href="{html.escape(url)}">{html.escape(name)} · {html.escape(label)}</a> '
                       f'(<span class="num">{done}/{total}</span>)')
        if len(unfinished) > 1:
            label, url, _, _ = unfinished[1]
            after.append(f'<a href="{html.escape(url)}">{html.escape(name)} · {html.escape(label)}</a>')
    waves = make_gantt.schedule(snapshot)["waves"]
    issues = {make_gantt.key(i): i for i in snapshot["issues"]}
    waiting = sorted((k for k in waves if "decision" in issues[k]["labels"]),
                     key=lambda k: (waves[k], make_gantt.sort_key(k)))
    decisions = f'<span class="num">{len(waiting)}</span>: ' + ", ".join(map(issue_link, waiting)) if waiting else ""
    lines = ["; ".join(now), "; ".join(after), decisions]
    return ('<div class="card prose"><dl class="summary">'
            + "".join(f"<dt>{term}</dt><dd>{line or text['none']}</dd>" for term, line in zip(text["lines"], lines))
            + "</dl></div>")


def progress_html(snapshot, language):
    """portal R2, R4: a legend, then one foldable block per repository, open, with its total in its summary line: the
    progress of its steps, phases or versions (text bars), then its open work in waves; the chart note last."""
    text = TEXT[language]
    out = [f'<div class="legend" role="group" aria-label="{text["legend"]}">'
           f'<span><i class="swatch swatch-work" aria-hidden="true"></i>{text["legend_work"]}</span>'
           f'<span><i class="swatch swatch-decision" aria-hidden="true"></i>{text["legend_decision"]} '
           f'<span class="chip chip-strong">{text["decision"]}</span></span></div>', '<div class="blocks">']
    for repo, rows in parts(snapshot, language).items():
        done, total = sum(row[2] for row in rows), sum(row[3] for row in rows)
        figure = text["figure"].format(done=done, total=total, percent=done * 100 // total) if total else ""
        out.append(f'<details class="card tool-block" open><summary><h3>{make_gantt.DISPLAY.get(repo, repo)}</h3>'
                   f'<span class="muted">{text["kinds"].get(repo, "")}</span>'
                   f'<span class="num summary-figure">{figure}</span></summary><div class="block-body">'
                   f'<h4>{text["progress"]}</h4>')
        if rows:
            out += ['<div class="scroll"><table class="data parts">',
                    f'<thead><tr><th scope="col">{text["column"].get(repo, "")}</th><th scope="col">'
                    f'{text["progress"]}</th><th scope="col" class="num">{text["closed"]}</th></tr></thead>', "<tbody>"]
            for label, url, part_done, part_total in rows:
                shown, counts = make_gantt.bar(part_done, part_total)
                blocks, _, percent = shown.partition(" ")
                out.append(f'<tr><th scope="row"><a href="{html.escape(url)}">{html.escape(label)}</a></th>'
                           f'<td><span class="progress-bar">{blocks}</span> <span class="num">{percent}</span></td>'
                           f'<td class="num">{counts}</td></tr>')
            out.append("</tbody></table></div>")
        else:
            out.append(f"<p>{text['no_progress']}</p>")
        out += [f'<h4>{text["waves"]}</h4>', gantt_html(snapshot, language, repo), "</div></details>"]
    out += ["</div>", f'<p>{html.escape(text["chart_note"])} <a href="{GITHUB}/blob/main/{CHART}">{CHART}</a>.</p>']
    return "\n".join(out)


def gantt_html(snapshot, language, repo):
    """portal R4: the open work of one repository as an HTML table: one row per issue in its wave, grouped by section,
    a decision marked by a chip, every chart of the page on the same waves; no script."""
    text = TEXT[language]
    waves = make_gantt.schedule(snapshot)["waves"]
    issues = {make_gantt.key(i): i for i in snapshot["issues"]}
    keys = [k for k in waves if issues[k]["repo"] == repo]
    if not keys:
        return f"<p>{text['no_work']}</p>"
    last = max(waves.values())
    sections = {}
    for k in keys:
        name, order = make_gantt.group_of(issues[k])
        sections.setdefault((order, name), []).append(k)
    out = ['<div class="scroll"><table class="data gantt">',
           f'<thead><tr><th scope="col" class="corner">{text["issue"]}</th>'
           + "".join(f'<th scope="col" class="num"><span class="visually-hidden">{text["wave"]} </span>{n}</th>'
                     for n in range(1, last + 1)) + "</tr></thead>", "<tbody>"]
    for (_, name), section in sorted(sections.items()):
        name = name.split(" · ", 1)[-1]  # the block already names the repository
        out.append(f'<tr class="group"><th scope="rowgroup" colspan="{last + 1}"><span>'
                   f'{html.escape(name[:1].upper() + name[1:])}</span></th></tr>')
        for k in sorted(section, key=lambda k: (waves[k], make_gantt.sort_key(k))):
            decision = "decision" in issues[k]["labels"]
            title = issues[k]["title"]
            chip = f' <span class="chip chip-strong">{text["decision"]}</span>' if decision else ""
            row = [f'<tr{" class=" + chr(34) + "decision" + chr(34) if decision else ""}>',
                   f'<th scope="row" title="{html.escape(title)}">{issue_link(k)}{chip} '
                   f'<span class="title">{html.escape(make_gantt.short(title))}</span></th>']
            for n in range(1, last + 1):
                row.append(f'<td class="bar"><span class="visually-hidden">{text["wave"]} {n}</span></td>'
                           if n == waves[k] else "<td></td>")
            out.append("".join(row) + "</tr>")
    return "\n".join(out + ["</tbody></table></div>"])


CARD = re.compile(r'(<h3 id="[^"]*">(.*?)</h3>)(.*?)(?=<h[1-3][ >]|\Z)', re.S)


def cards(body, compatibility, language):
    """portal R13: on Home, each level-3 section is a card and the cards in a row form a grid; a card named after a
    tool carries its newest release, or "No release yet" when it has none."""
    releases = {name: (compatibility or {}).get(tool) for tool, name in TOOLS.items()}

    def card(m):
        rows = releases.get(plain(m.group(2)))
        chip = ("" if rows is None else f' <span class="chip chip-strong mono">{html.escape(rows[0]["version"])}</span>'
                if rows else f' <span class="chip">{TEXT[language]["unreleased"]}</span>')
        return f'<article class="card tool"><header>{m.group(1)}{chip}</header>{m.group(3).strip()}</article>\n'

    body = CARD.sub(card, body)
    return re.sub(r'(?:<article class="card tool">.*?</article>\n)+', lambda m: f'<div class="tools">{m.group(0)}</div>\n',
                  body, flags=re.S)


def steps_markdown(root):
    """portal R2: the "Steps" table of the plan."""
    section = (root / PLAN).read_text(encoding="utf-8").split("\n## Steps\n", 1)[1].split("\n## ", 1)[0]
    return "\n".join(line for line in section.splitlines() if line.startswith("|"))


def compatibility_html(data, language):
    """portal R7: per tool, its final releases newest first, with the wip of their pin and their declared range."""
    text = TEXT[language]
    if data is None:
        return f"<p>{text['no_compatibility']}</p>"
    out = []
    for tool, name in TOOLS.items():
        out.append(f'<h2 id="{tool}">{name}</h2>')
        rows = data.get(tool) or []
        if not rows:
            out.append(f"<p>{text['no_release']}</p>")
            continue
        head = (h.format(tool=name, other=TOOLS[versions.OTHER[tool]]) for h in text["compat_head"])
        out += ['<div class="table-card"><table class="data">',
                "<thead><tr>" + "".join(f"<th>{html.escape(h)}</th>" for h in head) + "</tr></thead>", "<tbody>"]
        # Consecutive releases without a wip pin predate decision 0005: one row for the run, not one each.
        for before, run in itertools.groupby(rows, key=lambda r: r["pin"] is None):
            run = list(run)
            if before:
                low, high = run[-1]["version"], run[0]["version"]
                span = low if len(run) == 1 else text["span"].format(low=low, high=high, n=len(run))
                out.append(f"<tr><td>{span}</td><td>{text['before']}</td><td>{text['before']}</td></tr>")
                continue
            for r in run:
                tool_cell = f'<a href="{versions.url(tool)}/releases/tag/v{r["version"]}">{r["version"]}</a>'
                wip_cell = (f'<a href="{versions.url("wip")}/releases/tag/v{r["wip"]}">{r["wip"]}</a>' if r["wip"]
                            else text["not_release"].format(commit=r["pin"][:7]))
                compatible = r["compatible"]
                range_cell = {None: text["undeclared"], "invalid": text["invalid"], "*": text["any"]}.get(
                    compatible, html.escape(compatible or ""))
                out.append(f"<tr><td>{tool_cell}</td><td>{wip_cell}</td><td>{range_cell}</td></tr>")
        out += ["</tbody>", "</table></div>"]
    return "\n".join(out)


# --- Compatibility snapshot --------------------------------------------------------------------------------------

def contents(api, tool, path, tag):
    """portal R8: a file of a tool at a tag (contents API), None when absent; any error but a 404 is raised."""
    try:
        return api(f"repos/{versions.REPOS[tool]}/contents/{path}?ref={tag}")
    except subprocess.CalledProcessError as error:
        # gh fails alike on a 404 and on a rate limit: only a 404 means absent, or a failure reads "before versions".
        if "HTTP 404" in (error.stderr or ""):
            return None
        raise


def suite_range(raw, tool):
    """The range a tool's suite.json declares for the other tool, or "invalid" when the versions check refuses it."""
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "suite.json").write_bytes(raw)
        if versions.suite_problems(Path(tmp), tool):
            return "invalid"
    return json.loads(raw)["compatible"][versions.OTHER[tool]]


def fetch_compatibility(api=make_gantt.gh_api, run=subprocess.run):
    """portal R8: per tool, each final release newest first, with its wip pin, the wip version on it, and its range."""
    # Sorted ascending, so the greatest wip tag wins when several point to the same commit.
    wip = {commit: version for version, commit in sorted(versions.remote_tags("wip", run).items())}
    data = {}
    for tool in TOOLS:
        rows = []
        for version in sorted(versions.remote_tags(tool, run), reverse=True):
            tag = "v" + versions.show(version)
            item = contents(api, tool, "wip", tag)
            pin = item["sha"] if item and item.get("type") == "submodule" else None
            compatible = None
            if pin:
                suite = contents(api, tool, "suite.json", tag)
                if suite is not None:
                    compatible = suite_range(base64.b64decode(suite["content"]), tool)
            rows.append({"version": versions.show(version), "pin": pin,
                         "wip": versions.show(wip[pin]) if pin in wip else None, "compatible": compatible})
        data[tool] = rows
    return data


# --- Build -------------------------------------------------------------------------------------------------------

def decision_files(root):
    return sorted(p for p in (root / DECISIONS).glob("[0-9][0-9][0-9][0-9]-*.md"))


def build(root=ROOT, snapshot=None):
    """Every page of the portal as {relative file path: content}; raises BuildError listing every error."""
    # Here, not at the top: --fetch runs in the daily refresh without the generator's dependencies (portal R14).
    import make_site as ms

    errors = []
    files = {"style.css": STYLESHEET.read_text(encoding="utf-8"), **suite_bar.files(), **suite_bar.fonts()}
    if snapshot is None:
        snapshot = json.loads((root / make_gantt.SNAPSHOT.relative_to(make_gantt.ROOT)).read_text(encoding="utf-8"))
    compatibility_path = root / COMPATIBILITY
    compatibility = (json.loads(compatibility_path.read_text(encoding="utf-8")) if compatibility_path.exists()
                     else None)

    # portal R14: the generator's passes over the portal's own pages. No source file is listed, so a code citation
    # stays plain code; the tables take the theme's card.
    site = ms.Site(root=root, ref="main", config={"repo": GITHUB, "sections": []})
    md = ms.markdown()
    md.add_render_rule("table_open", lambda *_: '<div class="table-card"><table class="data">\n')
    pages = []  # (doc, language, the page of the other language, whether it takes placeholders)

    def add(source, page, language, other_page, text, placeholders=False):
        doc = ms.Doc(source, page, section_of(page), ms.first_title(text, "[wip]"), "page", text=text)
        site.docs.append(doc)
        pages.append((doc, language, other_page, placeholders))

    def fill(source):
        def replace(m):
            name = m.group(1)
            if name not in PLACEHOLDERS:
                errors.append(f"{source}: unknown placeholder {{{{{name}}}}}")
                return ""
            # The steps are Markdown, rendered with the page; the other blocks are HTML, swapped in afterwards.
            return f"\n\n{steps_markdown(root)}\n\n" if name == "steps" else f"\n\n{{{{{name}}}}}\n\n"
        return replace

    for language in LANGUAGES:
        other = TEXT[language]["other_lang"]
        for source, page in BILINGUAL:
            path = f"portal/{language}/{source}.md"
            if not (root / path).exists():
                errors.append(f"{path}: missing (each page exists in English and French)")
                continue
            text = re.sub(r"\{\{\s*([\w-]+)\s*\}\}", fill(path), (root / path).read_text(encoding="utf-8"))
            add(path, PREFIX[language] + page, language, PREFIX[other] + page, text, placeholders=True)

    add(PLAN, "plan/", "en", "fr/", (root / PLAN).read_text(encoding="utf-8"))
    # A link to the chart leads to the Progress page, which shows it: a document without text is not a page.
    site.docs.append(ms.Doc(CHART, "progress/", "", "", "alias"))

    register = []
    for path in decision_files(root):
        source = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        lines = [l for l in text.splitlines() if l.strip()]
        status = ms.DECISION_STATUS_RE.match(lines[1]) if len(lines) > 1 and lines[0].startswith("# ") else None
        if not status:
            errors.append(f"{source}: the first line under the title must be "
                          "'Status: <proposed | accepted | rejected | superseded by NNNN> on YYYY-MM-DD.'")
            continue
        add(source, f"decisions/{path.stem}/", "en", "fr/", text)
        register.append((path.stem[:4], lines[0][2:].strip(), status.group(1), status.group(3), path.stem))
    rows = "\n".join(f"| {n} | [{title.replace('|', chr(92) + '|')}](decisions/{stem}.md) | {status} | {date} |"
                     for n, title, status, date, stem in register)
    index = (f"# Decisions\n\nThe decisions of the [wip] suite, one page each. Each tool records its own as well: "
             f"[HERMES](https://skohscripts.github.io/hermes/decisions/), Kairos in its specifications.\n\n"
             f"| {' | '.join(TEXT['en']['register'])} |\n|---|---|---|---|\n{rows}\n")
    # The register's source is the folder, as in the generator: a link to docs/decisions/ leads to it.
    add(DECISIONS, "decisions/", "en", "fr/", index)

    ms.parse(site, md)
    renderer = ms.Renderer(site, md)
    blocks = {"summary": summary_html, "progress": progress_html,
              "compatibility": lambda _, language: compatibility_html(compatibility, language)}
    entries = []  # the search index (portal R11)
    for doc, language, other_page, placeholders in pages:
        renderer.rewrite(doc)
        home = placeholders and doc.url in PREFIX.values()
        # The generator leaves the title to the page template. portal R13: Home's is in the monospace.
        heading, brand = md.renderInline(doc.title), ' class="brand"' if home else ""
        body = (f'<h1{brand} id="{ms.slug(doc.title)}">{heading}</h1>\n'
                + md.renderer.render(doc.tokens, md.options, {}))
        for name, block in blocks.items() if placeholders else ():
            if f"<p>{{{{{name}}}}}</p>" in body:
                body = body.replace(f"<p>{{{{{name}}}}}</p>", block(snapshot, language))
        if home:  # portal R13: its tools as cards
            body = cards(body, compatibility, language)
        files[doc.url + "index.html"] = wrap(doc.url, language, plain(heading), body, other_page, ms.rel)
        entries.extend(search_entries(doc.url, language, plain(heading), body))
    files["search-index.json"] = json.dumps(entries, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    files.update({path: file.read_bytes() for path, file in site.media.items()})  # portal R14, docs-site R26

    if errors or site.errors:
        raise BuildError(errors + site.errors)
    return files


def main(argv=None, root=ROOT, snapshot=None, api=make_gantt.gh_api, run=subprocess.run):
    parser = argparse.ArgumentParser(description="Build the [wip] portal (docs/spec/portal.md).")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", type=Path, help="write the site into this folder")
    mode.add_argument("--check", action="store_true", help="build in memory and report errors")
    mode.add_argument("--fetch", action="store_true", help=f"refresh {COMPATIBILITY} from the tools' tags (gh, git)")
    args = parser.parse_args(argv)
    if args.fetch:
        try:
            data = fetch_compatibility(api, run)
        except subprocess.CalledProcessError as error:
            print(f"gh failed: {error.stderr or error}", file=sys.stderr)
            return 1
        except FileNotFoundError as error:
            print(f"{error.filename} is not installed", file=sys.stderr)
            return 1
        except versions.TagsUnreadable as error:
            print(error, file=sys.stderr)
            return 1
        (root / COMPATIBILITY).write_text(make_gantt.dump(data), encoding="utf-8")
        print(f"{COMPATIBILITY} written")
        return 0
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
            if isinstance(content, bytes):  # the theme's fonts
                target.write_bytes(content)
            else:
                target.write_text(content, encoding="utf-8")
        print(f"{len(files)} files written to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
