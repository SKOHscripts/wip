"""Tests of tools/make_portal.py (spec: docs/spec/portal.md)."""
import base64
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import make_portal
import suite_bar

PLAN = """# [wip] plan

Founding decision: [0001](../decisions/0001-first.md). The [suite Gantt](gantt.md).

## Steps

| Step | Goal | Exit criterion | Epic |
|---|---|---|---|
| 1. Foundations | Work the same way | Nothing kept twice | [#2](https://github.com/SKOHscripts/wip/issues/2) |

Steps overlap.

## Dependencies

- None.
"""

DECISION = "# First decision\n\nStatus: accepted on 2026-12-04.\n\n## Context\n\nSee the [plan](../plan/README.md).\n"


def issue(repo, number, labels=(), milestone=None, blocked_by=(), title=None):
    return {"repo": repo, "number": number, "title": title or f"Issue {number}", "labels": sorted(labels),
            "milestone": milestone, "blocked_by": list(blocked_by)}


SNAPSHOT = {
    "repositories": ["wip", "hermes", "Kairos"],
    "issues": [issue("wip", 8, ["suite: 1 foundations"]),
               issue("wip", 13, ["decision", "suite: 1 foundations"], title="Decision: a <format>"),
               issue("wip", 20, ["suite: 3 portal"], blocked_by=["wip#8"])],
    "progress": {"steps": [{"step": 1, "name": "foundations", "number": 2, "done": 1, "total": 4}],
                 "milestones": [{"repo": "Kairos", "number": 17, "title": "4.7.0", "done": 0, "total": 0}]},
}


COMPATIBILITY = {
    "hermes": [],
    "kairos": [
        {"version": "4.10.0", "pin": "b" * 40, "wip": None, "compatible": "invalid"},
        {"version": "4.9.0", "pin": "a" * 40, "wip": "1.1.0", "compatible": ">=1.0.0 <2.0.0"},
        {"version": "4.8.0", "pin": "c" * 40, "wip": "1.0.0", "compatible": "*"},
        {"version": "4.7.0", "pin": "c" * 40, "wip": "1.0.0", "compatible": None},
        {"version": "4.6.1", "pin": None, "wip": None, "compatible": None},
        {"version": "4.6.0", "pin": None, "wip": None, "compatible": None},
        {"version": "3.0.0", "pin": None, "wip": None, "compatible": None},
    ],
}


def fixture(tmp):
    """A minimal repository: the eight page sources, the compatibility snapshot, the plan, the chart, one decision."""
    root = Path(tmp)
    pages = {
        "en/index.md": "# [wip]\n\nSee [progress](progress.md) and the [plan](../../docs/plan/README.md).\n",
        "en/progress.md": "# Progress and roadmap\n\n{{summary}}\n\n{{progress}}\n\n{{steps}}\n",
        "en/story.md": "# Story\n\nThe [first decision](../../docs/decisions/0001-first.md).\n",
        "fr/index.md": "# [wip]\n\nVoir l’[avancement](progress.md).\n",
        "fr/progress.md": "# Avancement et feuille de route\n\n{{progress}}\n",
        "fr/story.md": "# Histoire\n\nLe [README](../../README.md#licence).\n",
        "en/compatibility.md": "# Compatibility\n\n{{compatibility}}\n",
        "fr/compatibility.md": "# Compatibilité\n\n{{compatibility}}\n",
        "compatibility.json": json.dumps(COMPATIBILITY),
    }
    for name, text in pages.items():
        (root / "portal" / name).parent.mkdir(parents=True, exist_ok=True)
        (root / "portal" / name).write_text(text, encoding="utf-8")
    (root / "docs" / "plan").mkdir(parents=True)
    (root / "docs" / "plan" / "README.md").write_text(PLAN, encoding="utf-8")
    (root / "docs" / "plan" / "gantt.md").write_text("# Suite Gantt\n", encoding="utf-8")
    (root / "docs" / "decisions").mkdir(parents=True)
    (root / "docs" / "decisions" / "0001-first.md").write_text(DECISION, encoding="utf-8")
    (root / "README.md").write_text("# [wip]\n\n## Licence\n", encoding="utf-8")
    return root


def ls_remote(tags):
    """A stand-in for `git ls-remote --tags`: {repository URL suffix: {tag: commit}}, or None when it fails."""

    def run(command, **_):
        listed = tags.get(command[-1].rsplit("/", 1)[-1])
        if listed is None:
            return SimpleNamespace(returncode=128, stdout="", stderr="fatal: unable to access")
        return SimpleNamespace(returncode=0, stderr="",
                               stdout="".join(f"{commit}\trefs/tags/{tag}\n" for tag, commit in listed.items()))

    return run


def not_found(path):
    return subprocess.CalledProcessError(1, ["gh", "api", path], stderr="gh: Not Found (HTTP 404)")


def contents_api(answers):
    """A stand-in for `gh api`: {path: answer}; an absent path is a 404, an exception answer is raised."""

    def api(path):
        answer = answers.get(path)
        if answer is None:
            raise not_found(path)
        if isinstance(answer, Exception):
            raise answer
        return answer

    return api


def submodule(commit):
    return {"type": "submodule", "sha": commit}


def file(text):
    return {"type": "file", "content": base64.b64encode(text.encode()).decode()}


def menu(page_html):
    return re.findall(r'<li><a href="([^"]+)"[^>]*>([^<]+)</a></li>', page_html)


class PortalTest(unittest.TestCase):

    def test_workflow_triggers(self):
        """portal R1: the workflow builds on push to main, after the Gantt refresh and on demand, and deploys."""
        text = (make_portal.ROOT / ".github" / "workflows" / "portal.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"push:\n    branches: \[main\]")
        self.assertIn('workflow_run:\n    workflows: ["Suite Gantt refresh"]', text)
        self.assertIn("workflow_dispatch:", text)
        # portal R14: the build runs the documentation-site generator, with its pinned dependencies.
        self.assertLess(text.index("pip install --require-hashes -r tools/requirements-site.txt"),
                        text.index("python3 tools/make_portal.py --out _site"))
        self.assertIn("actions/deploy-pages@", text)
        gantt = (make_portal.ROOT / ".github" / "workflows" / "gantt.yml").read_text(encoding="utf-8")
        self.assertIn("name: Suite Gantt refresh", gantt)

    def test_pages_and_menu(self):
        """portal R2, R3, R7: every page in its languages, the menu on each, the plan and decisions in English only."""
        with tempfile.TemporaryDirectory() as tmp:
            files = make_portal.build(fixture(tmp), SNAPSHOT)
        self.assertEqual(sorted(files), [
            "compatibility/index.html", "decisions/0001-first/index.html", "decisions/index.html",
            "fr/compatibility/index.html", "fr/index.html", "fr/progress/index.html", "fr/story/index.html",
            "index.html", "plan/index.html", "progress/index.html", "search-index.json", "story/index.html", "style.css",
            "suite/fonts/Inter-Variable.woff2", "suite/fonts/JetBrainsMono-Bold.woff2",
            "suite/fonts/JetBrainsMono-Regular.woff2", "suite/fonts/OFL-Inter.txt", "suite/fonts/OFL.txt",
            "suite/suite.css", "suite/suite.js", "suite/theme.css", "suite/tokens.css"])
        self.assertEqual(menu(files["index.html"]), [
            ("./", "Home"), ("progress/", "Progress and roadmap"), ("compatibility/", "Compatibility"),
            ("story/", "Story"), ("plan/", "Plan"), ("decisions/", "Decisions")])
        self.assertEqual(menu(files["fr/progress/index.html"]), [
            ("../../fr/", "Accueil"), ("../../fr/progress/", "Avancement et feuille de route"),
            ("../../fr/compatibility/", "Compatibilité"), ("../../fr/story/", "Histoire"),
            ("../../plan/", "Plan (en anglais)"), ("../../decisions/", "Décisions (en anglais)")])
        # portal R7: the compatibility page in both languages, built from the snapshot.
        self.assertIn('<a class="lang" href="../../compatibility/" hreflang="en" lang="en">English</a>',
                      files["fr/compatibility/index.html"])
        self.assertIn("<td>avant les versions</td>", files["fr/compatibility/index.html"])
        self.assertIn("<td>any version</td>", files["compatibility/index.html"])
        # The link to the other language, and the current page marked.
        self.assertIn('<a class="lang" href="../../progress/" hreflang="en" lang="en">English</a>', files["fr/progress/index.html"])
        self.assertIn('<a class="lang" href="../fr/" hreflang="fr" lang="fr">Français</a>', files["plan/index.html"])
        self.assertIn('<a href="../../decisions/" aria-current="page">Decisions</a>',
                      files["decisions/0001-first/index.html"])
        self.assertIn('<html lang="fr">', files["fr/index.html"])
        self.assertIn("<title>Histoire · [wip]</title>", files["fr/story/index.html"])
        # Repository links become portal pages, or GitHub links for files the portal does not publish.
        self.assertIn('<a href="progress/">progress</a>', files["index.html"])
        self.assertIn('<a href="plan/">plan</a>', files["index.html"])
        self.assertIn('<a href="../decisions/0001-first/">0001</a>', files["plan/index.html"])
        self.assertIn('<a href="../progress/">suite Gantt</a>', files["plan/index.html"])
        self.assertIn('href="https://github.com/SKOHscripts/wip/blob/main/README.md#licence"', files["fr/story/index.html"])
        # The register: number, title, status and date of each decision.
        self.assertIn('<td>0001</td>\n<td><a href="../decisions/0001-first/">First decision</a></td>\n'
                      '<td>accepted</td>\n<td>2026-12-04</td>', files["decisions/index.html"])
        # The steps of the plan and the progress blocks on the Progress page.
        self.assertIn("<td>Work the same way</td>", files["progress/index.html"])
        self.assertIn('<details class="card tool-block" open><summary><h3>wip</h3>', files["fr/progress/index.html"])
        self.assertIn('<dl class="summary"><dt>In progress</dt>', files["progress/index.html"])
        for name, text in files.items():
            if name.endswith(".html"):
                self.assertNotRegex(text, r'(src|href)="//', name)

    def test_pages_carry_the_suite_bar(self):
        """portal R10: every page starts with the suite bar in its language, the portal marked current, and the
        portal serves the bar's files."""
        with tempfile.TemporaryDirectory() as tmp:
            files = make_portal.build(fixture(tmp), SNAPSHOT)
        pages = {name: text for name, text in files.items() if name.endswith(".html")}
        self.assertEqual(11, len(pages))
        for name, text in pages.items():
            root = "../" * name.count("/") or "./"
            language = re.search(r'<html lang="(\w+)">', text).group(1)
            # theme R7: the tokens and the bar's stylesheet, then the shared components, then the portal's layout.
            self.assertIn(suite_bar.head(root) + f'\n<link rel="stylesheet" href="{root}suite/theme.css">\n'
                          f'<link rel="stylesheet" href="{root}style.css">', text, name)
            self.assertIn("<body>\n" + suite_bar.bar("wip", language, root) + '\n<header class="site-header frame">',
                          text, name)
            self.assertNotIn('class="brand" href', text, name)  # the bar's [wip] is the page's one mark
            # The bar's head line and script are the page's only scripts (non-functional requirements).
            self.assertEqual(["<script>", f'<script src="{root}suite/suite.js" defer>'],
                             re.findall(r"<script[^>]*>", text), name)
        self.assertIn('data-root="../../"', pages["fr/progress/index.html"])
        self.assertIn('href="https://skohscripts.github.io/wip/fr/" data-site="wip" aria-current="true"',
                      pages["fr/story/index.html"])
        self.assertEqual(suite_bar.files()["suite/suite.js"], files["suite/suite.js"])
        self.assertEqual(suite_bar.files()["suite/suite.css"], files["suite/suite.css"])
        self.assertEqual(suite_bar.fonts()["suite/fonts/JetBrainsMono-Bold.woff2"],
                         files["suite/fonts/JetBrainsMono-Bold.woff2"])
        # The portal's colours, light and dark, are the theme's tokens (theme R2): its stylesheet holds none, and no
        # page carries a style of its own.
        self.assertEqual(make_portal.STYLESHEET.read_text(encoding="utf-8"), files["style.css"])
        self.assertNotRegex(files["style.css"], r"#[0-9a-fA-F]{3,8}\b|rgba?\(|prefers-color-scheme")
        for name, text in pages.items():
            self.assertNotRegex(text, r"<style|style=", name)

    def test_search_index(self):
        """portal R11: one entry per heading section of every page, in both languages, with its menu entry and its
        language, each pointing to a page and an anchor that exist."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            (root / "portal" / "en" / "story.md").write_text(
                "# Story\n\nWhy **[wip]** exists & more.\n\n## Two tools\n\n- HERMES\n- Kairos\n\n"
                "| A | B |\n|---|---|\n| one | two |\n", encoding="utf-8")
            files = make_portal.build(root, SNAPSHOT)
        index = json.loads(files["search-index.json"])
        by_url = {e["u"]: e for e in index}
        self.assertEqual({"u": "story/", "p": "Story", "s": "Story", "h": "Story", "x": "Why [wip] exists & more.",
                          "i": [], "l": "en"}, by_url["story/"])
        self.assertEqual("HERMES Kairos A B one two", by_url["story/#two-tools"]["x"])  # block tags become spaces
        self.assertEqual(("fr", "Avancement et feuille de route"),
                         (by_url["fr/progress/"]["l"], by_url["fr/progress/"]["s"]))
        self.assertEqual("Decisions", by_url["decisions/0001-first/#context"]["s"])
        self.assertEqual("Compatibilité", by_url["fr/compatibility/#hermes"]["s"])  # generated blocks are indexed
        self.assertIn("Aucune version publiée", by_url["fr/compatibility/#hermes"]["x"])
        self.assertIn("decisions/", by_url)
        for e in index:  # every entry points to a built page, at an anchor of that page
            page, _, anchor = e["u"].partition("#")
            self.assertIn(page + "index.html", files, e["u"])
            if anchor:
                self.assertIn(f'id="{anchor}"', files[page + "index.html"], e["u"])
        self.assertEqual(json.dumps(index, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
                         files["search-index.json"])

    def test_images_are_copied(self):
        """portal R14: an image that a page names is copied into the portal, and a missing one fails the build."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            story = root / "portal" / "en" / "story.md"
            (root / "portal" / "en" / "view.png").write_bytes(b"png")
            story.write_text("# Story\n\n![A page](view.png)\n", encoding="utf-8")
            files = make_portal.build(root, SNAPSHOT)
            self.assertIn('<img src="../media/portal/en/view.png" alt="A page" />', files["story/index.html"])
            self.assertEqual(b"png", files["media/portal/en/view.png"])
            story.write_text("# Story\n\n![A page](gone.png)\n", encoding="utf-8")
            with self.assertRaises(make_portal.BuildError) as caught:
                make_portal.build(root, SNAPSHOT)
        self.assertEqual(["portal/en/story.md:3: image gone.png: portal/en/gone.png does not exist"], caught.exception.errors)

    def test_pages_are_rendered_by_the_shared_generator(self):
        """portal R14: a page is rendered by the documentation-site generator: CommonMark and tables, its anchors, its
        links and its issue links; without the documentation site's heading links, and a decision's status in text."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            (root / "portal" / "en" / "story.md").write_text(
                "# Story of `wip`\n\nA *word*, **[a bold link](progress.md)**, `code <x>` and #12.\nA second line.\n\n"
                "## Two  tools\n\n- one\n  continued\n  - nested\n- two\n\n1. first\n2. second\n\n"
                "| A | B |\n|---|---|\n| `x \\| y` | [[wip]](https://example.org/wip) |\n\n```bash\na < b\n```\n\n"
                "> quoted\n\nSee [the tools](#two-tools) and the [Gantt](../../docs/plan/gantt.md).\n", encoding="utf-8")
            (root / "docs" / "decisions" / "0001-first.md").write_text(
                DECISION.replace("Status: accepted on 2026-12-04.", "Status: accepted on 2026-12-04. Issue: #7.")
                + "\nA page source may hold `{{summary}}`.\n", encoding="utf-8")
            files = make_portal.build(root, SNAPSHOT)
        story = files["story/index.html"]
        self.assertIn('<h1 id="story-of-wip">Story of <code>wip</code></h1>', story)
        self.assertIn("<title>Story of wip · [wip]</title>", story)
        self.assertIn('<p>A <em>word</em>, <strong><a href="../progress/">a bold link</a></strong>, '
                      '<code>code &lt;x&gt;</code> and <a href="https://github.com/SKOHscripts/wip/issues/12">#12</a>.\n'
                      "A second line.</p>", story)
        self.assertIn('<h2 id="two-tools">Two  tools</h2>', story)  # the generator's anchor, and no link in the heading
        self.assertIn("<ul>\n<li>one\ncontinued\n<ul>\n<li>nested</li>\n</ul>\n</li>\n<li>two</li>\n</ul>", story)
        self.assertIn("<ol>\n<li>first</li>\n<li>second</li>\n</ol>", story)
        self.assertIn('<div class="table-card"><table class="data">\n<thead>', story)  # the theme's card
        self.assertIn('<td><code>x | y</code></td>\n<td><a href="https://example.org/wip">[wip]</a></td>', story)
        self.assertIn('<pre><code class="language-bash">a &lt; b\n</code></pre>', story)
        self.assertIn("<blockquote>\n<p>quoted</p>\n</blockquote>", story)
        self.assertIn('<a href="#two-tools">the tools</a> and the <a href="../progress/">Gantt</a>', story)
        decision = files["decisions/0001-first/index.html"]
        self.assertIn('<h1 id="first-decision">First decision</h1>\n<p>Status: accepted on 2026-12-04. Issue: '
                      '<a href="https://github.com/SKOHscripts/wip/issues/7">#7</a>.</p>', decision)
        self.assertIn("<code>{{summary}}</code>", decision)  # only the page sources take placeholders
        for name, text in files.items():
            if name.endswith(".html"):  # nothing of the documentation site's layout
                self.assertNotRegex(text, r'class="(anchor|badge|sidebar|toc|topbar)\b', name)

    def test_fetch_needs_no_site_dependency(self):
        """portal R14: make_portal.py loads without the generator and its dependencies, as --fetch runs in the daily
        refresh; only the build imports them."""
        code = ("import sys; sys.modules['markdown_it'] = None; import make_portal; "
                "assert 'make_site' not in sys.modules; make_portal.fetch_compatibility")
        done = subprocess.run([sys.executable, "-c", code], cwd=Path(make_portal.__file__).parent,
                              capture_output=True, text=True)
        self.assertEqual(0, done.returncode, done.stderr)

    def test_gantt_html(self):
        """portal R4: one repository's open work, each issue in its wave, grouped by section, decisions marked by a
        chip, linked to GitHub; every chart on the same waves."""
        html_text = make_portal.gantt_html(SNAPSHOT, "en", "wip")
        self.assertIn('<tr class="group"><th scope="rowgroup" colspan="3"><span>Step 1 foundations</span></th></tr>',
                      html_text)
        row = re.search(r'<tr><th scope="row" title="Issue 20"><a class="mono" href="https://github.com/SKOHscripts/'
                        r'wip/issues/20">wip#20</a> <span class="title">Issue 20</span></th>(.*?)</tr>', html_text)
        self.assertEqual(re.findall(r"<td[^>]*>", row.group(1)), ["<td>", '<td class="bar">'])
        self.assertIn('<tr class="decision"><th scope="row" title="Decision: a &lt;format&gt;"><a class="mono" '
                      'href="https://github.com/SKOHscripts/wip/issues/13">wip#13</a> <span class="chip chip-strong">'
                      'decision</span> <span class="title">Decision: a &lt;format&gt;</span>', html_text)
        self.assertLess(html_text.index("Step 1 foundations"), html_text.index("Step 3 portal"))
        self.assertIn('<span class="chip chip-strong">décision</span>', make_portal.gantt_html(SNAPSHOT, "fr", "wip"))
        # A repository with no open work, and an empty snapshot.
        self.assertEqual("<p>There is no open work.</p>", make_portal.gantt_html(SNAPSHOT, "en", "hermes"))
        self.assertEqual("<p>Aucun travail ouvert.</p>", make_portal.gantt_html({"issues": []}, "fr", "wip"))
        # The waves of every chart run to the last wave of the suite.
        other = {**SNAPSHOT, "issues": SNAPSHOT["issues"] + [issue("Kairos", 5, blocked_by=["wip#20"])]}
        self.assertEqual(3, make_portal.gantt_html(other, "en", "wip").count('<th scope="col" class="num">'))

    def test_progress_blocks(self):
        """portal R2, R4: a legend, then one open block per repository with its total, its progress table in text bars
        and its chart; a repository without progress data says so."""
        text = make_portal.progress_html(SNAPSHOT, "en")
        self.assertLess(text.index('class="legend"'), text.index('class="blocks"'))
        blocks = re.findall(r'<details class="card tool-block" open><summary><h3>(\w+)</h3><span class="muted">([^<]*)'
                            r'</span><span class="num summary-figure">([^<]*)</span>', text)
        self.assertEqual([("wip", "Suite steps", "1 / 4 closed · 25 %"), ("HERMES", "Phases", ""),
                          ("Kairos", "Versions", "")], blocks)
        self.assertIn('<tr><th scope="row"><a href="https://github.com/SKOHscripts/wip/issues/2">Step 1 · foundations'
                      '</a></th><td><span class="progress-bar">██░░░░░░░░</span> <span class="num">25 %</span></td>'
                      '<td class="num">1 / 4</td></tr>', text)
        self.assertIn('<td><span class="progress-bar">—</span> <span class="num"></span></td><td class="num">0 / 0</td>',
                      text)
        self.assertIn("<p>No progress data yet.</p>", text)  # HERMES has no milestone in the snapshot
        self.assertTrue(text.endswith('<a href="https://github.com/SKOHscripts/wip/blob/main/docs/plan/gantt.md">'
                                      "docs/plan/gantt.md</a>.</p>"))
        fr = make_portal.progress_html(SNAPSHOT, "fr")
        self.assertIn("1 / 4 fermées · 25 %", fr)
        self.assertIn('<th scope="col">Étape de la suite</th><th scope="col">Avancement</th>', fr)

    def test_summary_html(self):
        """portal R12: per repository, its first unfinished part with its counts and the next one; the decisions
        awaited in the order of the waves; "None" for an empty line."""
        snapshot = {**SNAPSHOT, "progress": {
            "steps": [{"step": 1, "name": "foundations", "number": 2, "done": 4, "total": 4},
                      {"step": 2, "name": "tooling", "number": 3, "done": 1, "total": 5},
                      {"step": 3, "name": "portal", "number": 4, "done": 0, "total": 2}],
            "milestones": [{"repo": "Kairos", "number": 17, "title": "4.7.0", "done": 0, "total": 0},
                           {"repo": "Kairos", "number": 18, "title": "4.8.0", "done": 0, "total": 3}]}}
        lines = re.findall(r"<dt>([^<]*)</dt><dd>(.*?)</dd>", make_portal.summary_html(snapshot, "en"))
        self.assertEqual(["In progress", "Next", "Decisions awaited"], [term for term, _ in lines])
        self.assertEqual('<a href="https://github.com/SKOHscripts/wip/issues/3">wip · Step 2 · tooling</a> '
                         '(<span class="num">1/5</span>); <a href="https://github.com/SKOHscripts/Kairos/milestone/18">'
                         'Kairos · 4.8.0</a> (<span class="num">0/3</span>)', lines[0][1])
        self.assertEqual('<a href="https://github.com/SKOHscripts/wip/issues/4">wip · Step 3 · portal</a>', lines[1][1])
        self.assertEqual('<span class="num">1</span>: <a class="mono" href="https://github.com/SKOHscripts/wip/issues/13">'
                         "wip#13</a>", lines[2][1])
        empty = make_portal.summary_html({"issues": []}, "fr")
        self.assertEqual(["Aucune"] * 3, re.findall(r"<dd>(.*?)</dd>", empty))
        self.assertIn("<dt>En cours</dt>", empty)

    def test_home_cards(self):
        """portal R13: on Home, each level-3 section is a card in one grid, its title in the monospace; a tool's card
        carries its newest release or "No release yet"; other pages keep their level-3 headings."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            (root / "portal" / "en" / "index.md").write_text(
                "# [wip]\n\nTwo tools.\n\n## The two tools\n\n### HERMES\n\nSteers.\n\nNothing yet.\n\n"
                "[Read](https://skohscripts.github.io/hermes/)\n\n### Kairos\n\nPlans.\n\n## Why\n\nBecause.\n\n"
                "### Other\n\nText.\n", encoding="utf-8")
            files = make_portal.build(root, SNAPSHOT)
        home = files["index.html"]
        self.assertIn('<h1 class="brand" id="wip">[wip]</h1>', home)
        self.assertIn('<div class="tools"><article class="card tool"><header><h3 id="hermes">HERMES</h3> '
                      '<span class="chip">No release yet</span></header><p>Steers.</p>\n<p>Nothing yet.</p>\n'
                      '<p><a href="https://skohscripts.github.io/hermes/">Read</a></p></article>\n'
                      '<article class="card tool"><header><h3 id="kairos">Kairos</h3> <span class="chip chip-strong '
                      'mono">4.10.0</span></header><p>Plans.</p></article>\n</div>\n<h2 id="why">Why</h2>', home)
        self.assertIn('<div class="tools"><article class="card tool"><header><h3 id="other">Other</h3></header>', home)
        self.assertIn('<span class="chip">Aucune version publiée</span>', make_portal.cards(
            '<h3 id="hermes">HERMES</h3>\n<p>x</p>', COMPATIBILITY, "fr"))
        self.assertNotIn("chip", make_portal.cards('<h3 id="kairos">Kairos</h3>\n<p>x</p>', None, "en"))
        self.assertNotIn("card", files["story/index.html"])

    def test_compatibility_html(self):
        """portal R7: newest first, the releases before versions grouped, each version linked, every cell case,
        a tool without release and a missing snapshot, in English and French."""
        en = make_portal.compatibility_html(COMPATIBILITY, "en")
        self.assertIn('<h2 id="hermes">HERMES</h2>\n<p>No release yet.</p>', en)
        self.assertIn("<th>Kairos version</th><th>wip version</th><th>Compatible HERMES versions</th>", en)
        rows = re.findall(r"<tr><td>(.*?)</td></tr>", en)
        kairos = "https://github.com/SKOHscripts/Kairos/releases/tag/"
        wip = "https://github.com/SKOHscripts/wip/releases/tag/"
        self.assertEqual(rows, [
            f'<a href="{kairos}v4.10.0">4.10.0</a></td><td>not a release (bbbbbbb)</td><td>invalid suite.json',
            f'<a href="{kairos}v4.9.0">4.9.0</a></td><td><a href="{wip}v1.1.0">1.1.0</a></td><td>&gt;=1.0.0 &lt;2.0.0',
            f'<a href="{kairos}v4.8.0">4.8.0</a></td><td><a href="{wip}v1.0.0">1.0.0</a></td><td>any version',
            f'<a href="{kairos}v4.7.0">4.7.0</a></td><td><a href="{wip}v1.0.0">1.0.0</a></td><td>not declared',
            "3.0.0 to 4.6.1 (3 releases)</td><td>before versions</td><td>before versions",
        ])
        fr = make_portal.compatibility_html(COMPATIBILITY, "fr")
        self.assertIn("<p>Aucune version publiée pour l’instant.</p>", fr)
        self.assertIn("<th>Version de Kairos</th><th>Version de wip</th><th>Versions compatibles de HERMES</th>", fr)
        for cell in ("pas une version publiée (bbbbbbb)", "suite.json invalide", "toute version", "non déclaré",
                     "3.0.0 à 4.6.1 (3 versions)</td><td>avant les versions"):
            self.assertIn(cell, fr)
        # One release before versions is named alone; a later run of them makes a row of its own.
        single = make_portal.compatibility_html({"hermes": [
            {"version": "2.0.0", "pin": None, "wip": None, "compatible": None},
            {"version": "1.0.0", "pin": "c" * 40, "wip": "1.0.0", "compatible": "*"},
            {"version": "0.9.0", "pin": None, "wip": None, "compatible": None}]}, "en")
        self.assertIn("<tr><td>2.0.0</td><td>before versions</td>", single)
        self.assertIn("<tr><td>0.9.0</td><td>before versions</td>", single)
        self.assertIn("<p>No release yet.</p>", single.split('id="kairos"')[1])
        self.assertEqual(make_portal.compatibility_html(None, "fr"), "<p>Pas encore de données de compatibilité.</p>")
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            (root / "portal" / "compatibility.json").unlink()
            files = make_portal.build(root, SNAPSHOT)
        self.assertIn("<p>No compatibility data yet.</p>", files["compatibility/index.html"])

    def test_compatibility_is_fetched(self):
        """portal R8: final tags only, the pin and its wip release, suite.json read only where wip is pinned,
        judged by the versions check, and the same file from the same answers."""
        run = ls_remote({
            "wip": {"v1.0.0": "c" * 40, "v1.0.1": "d" * 40, "v1.1.0": "d" * 40},
            "hermes": {},
            "Kairos": {"v4.6.1": "1" * 40, "v4.7.0": "2" * 40, "v4.8.0-beta.1": "3" * 40, "v4.10.0": "4" * 40,
                       "v4.9.0": "5" * 40},
        })
        root = "repos/SKOHscripts/Kairos/contents/"
        api = contents_api({
            f"{root}wip?ref=v4.7.0": submodule("c" * 40),
            f"{root}wip?ref=v4.9.0": submodule("d" * 40),
            f"{root}suite.json?ref=v4.9.0": file('{"compatible": {"hermes": ">=1.0.0 <2.0.0"}}'),
            f"{root}wip?ref=v4.10.0": submodule("e" * 40),
            f"{root}suite.json?ref=v4.10.0": file('{"compatible": {"kairos": "*"}}'),
            f"{root}wip?ref=v4.8.0-beta.1": AssertionError("a pre-release is read"),
            f"{root}suite.json?ref=v4.6.1": AssertionError("suite.json is read without a pin"),
        })
        first = make_portal.fetch_compatibility(api, run)
        self.assertEqual(first, {"hermes": [], "kairos": [
            {"version": "4.10.0", "pin": "e" * 40, "wip": None, "compatible": "invalid"},
            {"version": "4.9.0", "pin": "d" * 40, "wip": "1.1.0", "compatible": ">=1.0.0 <2.0.0"},
            {"version": "4.7.0", "pin": "c" * 40, "wip": "1.0.0", "compatible": None},
            {"version": "4.6.1", "pin": None, "wip": None, "compatible": None},
        ]})
        with tempfile.TemporaryDirectory() as tmp:
            root_dir = fixture(tmp)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(make_portal.main(["--fetch"], root=root_dir, api=api, run=run), 0)
            written = (root_dir / "portal" / "compatibility.json").read_text(encoding="utf-8")
            with contextlib.redirect_stdout(out):
                make_portal.main(["--fetch"], root=root_dir, api=api, run=run)
            self.assertEqual((root_dir / "portal" / "compatibility.json").read_text(encoding="utf-8"), written)
        self.assertEqual(json.loads(written), first)

    def test_fetch_failure_writes_nothing(self):
        """portal R8: a rate limit, unreadable tags or gh missing exit with status 1, name it, and keep the file."""
        tags = {"wip": {"v1.0.0": "c" * 40}, "hermes": {}, "Kairos": {"v4.7.0": "2" * 40}}
        limited = contents_api({"repos/SKOHscripts/Kairos/contents/wip?ref=v4.7.0": subprocess.CalledProcessError(
            1, "gh", stderr="gh: API rate limit exceeded (HTTP 403)")})
        missing = contents_api({"repos/SKOHscripts/Kairos/contents/wip?ref=v4.7.0": FileNotFoundError(
            2, "No such file or directory", "gh")})
        cases = ((limited, ls_remote(tags), "rate limit"),
                 (contents_api({}), ls_remote({**tags, "Kairos": None}), "cannot read the tags"),
                 (missing, ls_remote(tags), "gh is not installed"))
        for api, run, message in cases:
            with self.subTest(message), tempfile.TemporaryDirectory() as tmp:
                root = fixture(tmp)
                before = (root / "portal" / "compatibility.json").read_text(encoding="utf-8")
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(make_portal.main(["--fetch"], root=root, api=api, run=run), 1)
                self.assertIn(message, err.getvalue())
                self.assertEqual((root / "portal" / "compatibility.json").read_text(encoding="utf-8"), before)

    def test_compatibility_refresh_workflow(self):
        """portal R9: the daily refresh fetches the compatibility with the built-in token and commits it on change."""
        text = (make_portal.ROOT / ".github" / "workflows" / "gantt.yml").read_text(encoding="utf-8")
        step = text.split("run: python3 tools/make_gantt.py --fetch", 1)[1]
        self.assertRegex(step, r"GH_TOKEN: \$\{\{ github.token \}\}\n\s+run: python3 tools/make_portal.py --fetch\n")
        self.assertIn("git add portal/compatibility.json\n", text)
        self.assertIn('git diff --cached --quiet || git commit -m "docs(portal): refresh the compatibility table '
                      '[#36]"', text)
        self.assertIn("contents: write", text)

    def test_check_reports_errors(self):
        """portal R5: a missing French page, a broken link and a missing anchor with their line, an unknown placeholder
        and a bad status are reported."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            self.assertEqual(make_portal.main(["--check"], root=root, snapshot=SNAPSHOT), 0)
            (root / "portal" / "fr" / "story.md").unlink()
            (root / "portal" / "en" / "story.md").write_text(
                "# Story\n\n[gone](nowhere.md) {{chart}}\n\n[no heading](progress.md#nowhere) [nor here](#gone)\n",
                encoding="utf-8")
            (root / "docs" / "decisions" / "0002-bad.md").write_text("# Bad\n\nAccepted.\n", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(make_portal.main(["--check"], root=root, snapshot=SNAPSHOT), 1)
            self.assertIn("portal/fr/story.md: missing", err.getvalue())
            self.assertIn("portal/en/story.md:3: link to nowhere.md: portal/en/nowhere.md does not exist", err.getvalue())
            self.assertIn("portal/en/story.md:5: link to progress.md#nowhere: no anchor #nowhere in "
                          "portal/en/progress.md", err.getvalue())
            self.assertIn("portal/en/story.md:5: link to #gone, which is not an anchor of this page", err.getvalue())
            self.assertIn("portal/en/story.md: unknown placeholder {{chart}}", err.getvalue())
            self.assertIn("docs/decisions/0002-bad.md: the first line under the title", err.getvalue())

    def test_out_writes_the_site(self):
        """portal R5: --out writes every page into the folder."""
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as out:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(make_portal.main(["--out", out], root=fixture(tmp), snapshot=SNAPSHOT), 0)
            self.assertTrue((Path(out) / "fr" / "progress" / "index.html").exists())
            self.assertTrue((Path(out) / "style.css").exists())

    def test_repository_portal_builds(self):
        """portal R5: the repository's own portal builds without error."""
        self.assertEqual(make_portal.main(["--check"]), 0)

    def test_site_links_keep_the_repository_case(self):
        """portal R2: links to the sites of the suite use the repository name as GitHub Pages serves it
        (case-sensitive: /Kairos/, not /kairos/, which is a 404)."""
        sites = {"wip", "hermes", "Kairos"}
        for path in [*(make_portal.ROOT / "portal").rglob("*.md"), *(make_portal.ROOT / "docs").rglob("*.md"),
                     make_portal.ROOT / "README.md"]:
            text = path.read_text(encoding="utf-8")
            for name in re.findall(r"https://skohscripts\.github\.io/([^/\s)]+)", text):
                self.assertIn(name, sites, f"{path.relative_to(make_portal.ROOT)}: /{name}/")

    def test_readme_points_to_portal(self):
        """portal R6: the README links to the portal and its progress page, and holds no generated section."""
        text = (make_portal.ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("(https://skohscripts.github.io/wip/)", text)
        self.assertIn("## Progress\n", text)
        self.assertIn("(https://skohscripts.github.io/wip/progress/)", text)
        self.assertIn("## Licence\n", text)
        self.assertNotIn("Planned content", text)
        self.assertNotIn("suite-progress", text)
        self.assertNotIn("```mermaid", text)


if __name__ == "__main__":
    unittest.main()
