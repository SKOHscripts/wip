"""Tests of the documentation-site generator (docs/spec/docs-site.md):
python3 -m unittest discover -s tools -p 'test_*.py'.

Needs the pinned dependencies: pip install --require-hashes -r tools/requirements-site.txt."""
import contextlib
import io
import json
import pathlib
import re
import tempfile
import unittest
import unittest.mock

import make_site as ms
import suite_bar

ROOT = pathlib.Path(__file__).resolve().parents[1]
STAMP = "0123456789abcdef0123456789abcdef01234567"
# The configuration of a tool with every section (the HERMES one); the fixture below is invented.
CONFIG = {"name": "HERMES", "logo": "assets/logo.svg", "sections": ms.SECTIONS,
          "about": [["index", "What HERMES does"], ["story", "Story"], ["roadmap", "Roadmap"], ["use", "Using HERMES"]],
          "decision_issue": True, "site": "hermes"}
DATE = "2026-12-04"

SYNC_SPEC = """# Sync

_Role: keep work items in step. Files covered: `app/sync.py`. Tests: `tests/test_sync.py`._

Status: implemented on 2026-12-01. Ticket: #12.

## 1. Business need

### Problem and goal

Items drift. See the [plan](../plan/README.md) and the [guards](../inventory/guards.md#features).

### Requirements

- **R1.** When a sync runs, HERMES writes every changed item once (GRD-01).
- **R2.** HERMES never deletes an item. It follows R1 and `next.md` R1.
- **R3.** HERMES logs each run.

### Success criteria

- R1: `tests/test_sync.py::test_writes_once`.
- R2: `tests/test_sync.py::test_never_deletes`.

## 2. Technical solution

### Design

`app/sync.py::sync` calls `app/models.py`. Code blocks are never rewritten:

```
sync R1 GRD-01 #12 `app/sync.py`
```

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `app/sync.py::sync` | `tests/test_sync.py::test_writes_once` |

### Decisions and pitfalls

- **Writes are batched** (2026-11-20). One call per item would hit the rate limit.
- **No delete endpoint** (2026-12-02, #3). Recorded in decision 0001.
- **Undated rule**. Kept for history.
"""


class SiteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.write("docs-site.json", json.dumps(CONFIG))
        self.write("code-map.json", '{"repo": "https://github.com/SKOHscripts/hermes"}')
        self.write("README.md", '<p align="center"><img src="assets/logo.svg" alt=""></p>\n\n# HERMES\n\n'
                   "> [!WARNING]\n> **Early.** Nothing to install.\n\nHERMES steers IT products.\n\n"
                   "## Follow the work\n\n- [Specifications](docs/spec/README.md)\n")
        self.write("assets/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg"/>\n')
        self.write("docs/about/index.md", "# What HERMES does\n\nSee the [guards](../inventory/guards.md).\n")
        self.write("docs/about/story.md", "# Story\n\nSee [decision 0001](../decisions/0001-no-delete.md).\n")
        self.write("docs/about/roadmap.md", "# Roadmap\n\n## Where the work stands\n\n<!-- phases -->\n")
        self.write("docs/about/use.md", "# Using HERMES\n\nNothing to install yet.\n")
        self.write("docs/plan/README.md", "# Plan\n\nIssue: #1.\n\n## Phases\n\n| Phase | Status |\n|---|---|\n"
                   "| 0. Framing | in progress |\n\n### Phase 0\n\n- [Decision 0001](../decisions/0001-no-delete.md)\n")
        self.write("docs/inventory/guards.md", "# Guards (GRD)\n\nPrefix: GRD. Issue: #9.\n\n## Features\n\n"
                   "| ID | Feature | Reference source | Usage |\n|---|---|---|---|\n"
                   "| GRD-01 | Writes once | `app/clients/gitlab.py::update_issue` | ? |\n"
                   "| GRD-02 | Never deletes | `app/clients/gitlab.py` | ? |\n")
        self.write("docs/spec/README.md", "# Specifications\n\n## Index\n\n| Spec | Scope | Status |\n|---|---|---|\n"
                   "| [`sync.md`](sync.md) | Sync | implemented |\n")
        self.write("docs/spec/sync.md", SYNC_SPEC)
        self.write("docs/spec/next.md", "# Next\n\nStatus: specified on 2026-12-03, not implemented.\n\n"
                   "## 1. Business need\n\n### Requirements\n\n- **R1.** HERMES deletes nothing (GRD-02).\n\n"
                   "### Success criteria\n\n- R1: `tests/test_next.py::test_gone`.\n")
        self.write("docs/decisions/0001-no-delete.md", "# No delete\n\nStatus: accepted on 2026-12-03. Issue: #3.\n\n"
                   "## Context\n\nItems are precious.\n")
        self.write("CLAUDE.md", "# Workflow\n\n## Steps\n\nRead `sync.md` first.\n")
        self.write(".claude/skills/spec/SKILL.md", "---\nname: spec\ndescription: How to write a spec.\n"
                   "---\n\n# Writing specs\n\nNo level-2 heading here.\n")
        self.write("app/sync.py", "def sync():\n    return 0\n")
        self.write("app/models.py", "class Item:\n    pass\n")
        self.write("tests/test_sync.py", 'def test_writes_once():\n    """sync R1: one write per item."""\n\n\n'
                   "def test_never_deletes():\n    pass\n")

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, text):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def build(self):
        files, site = ms.build(self.root, STAMP, DATE)
        return {k: v.decode("utf-8") if not k.endswith(".woff2") else v for k, v in files.items()}, site

    def test_sections_order_and_home_counts(self):
        """docs-site R3, R4: sections in order, every source published, home with description, phases and counts."""
        files, site = self.build()
        self.assertEqual([], site.errors)
        nav = re.findall(r"<summary>([^<]+)</summary>|class=\"single\"><a [^>]*>([^<]+)</a>", files["index.html"])
        self.assertEqual(["Overview", "About", "Plan", "Inventory", "Specifications", "Decisions", "Traceability",
                          "Code map", "Contributor guide"], [a or b for a, b in nav])
        for page in ["plan/", "inventory/guards/", "spec/", "spec/sync/", "spec/next/", "decisions/",
                     "decisions/0001-no-delete/", "traceability/", "code/", "guide/", "guide/spec/"]:
            self.assertIn(page + "index.html", files)
        home = files["index.html"]
        self.assertIn("HERMES steers IT products.", home)
        self.assertIn('class="callout warning"', home)
        self.assertNotIn("Follow the work", home)
        self.assertIn("<td>0. Framing</td>", home)
        self.assertIn("2 specifications: <strong>1</strong> implemented, <strong>1</strong> specified", home)
        # A spec missing from the index is published last, with a warning.
        self.assertEqual(["docs/spec/next.md: missing from the index of docs/spec/README.md"], site.warnings)
        self.assertLess(files["index.html"].index("spec/sync/"), files["index.html"].index("spec/next/"))
        skill = files["guide/spec/index.html"]
        self.assertIn("<h1>spec</h1>", skill)
        self.assertIn('<p class="lead">How to write a spec.</p>', skill)
        self.assertNotIn("name: spec", skill)

    def test_about_section(self):
        """docs-site R3, R4: the configured About pages after Overview, in order, the roadmap with the phases, and the
        home page's links to them."""
        files, site = self.build()
        self.assertEqual([], site.errors)
        about = re.search(r"<summary>About</summary><ul>(.*?)</ul>", files["index.html"]).group(1)
        self.assertEqual([("about/", "What HERMES does"), ("about/story/", "Story"), ("about/roadmap/", "Roadmap"),
                          ("about/use/", "Using HERMES")], re.findall(r'<a href="([^"]+)"[^>]*>([^<]+)</a>', about))
        self.assertIn("<h1>What HERMES does</h1>", files["about/index.html"])
        self.assertIn('<a href="../inventory/guards/">guards</a>', files["about/index.html"])
        self.assertIn('<a href="../../decisions/0001-no-delete/">decision 0001</a>', files["about/story/index.html"])
        self.assertIn("<td>0. Framing</td>", files["about/roadmap/index.html"])
        self.assertNotIn("phases --", files["about/roadmap/index.html"])
        # The home page: the About pages right under the description, before the phases.
        home = files["index.html"]
        main = home[home.index('id="content"'):]
        for href in ("about/", "about/story/", "about/roadmap/", "about/use/"):
            self.assertIn(f'<a href="{href}">', main)
        self.assertLess(main.index("HERMES steers IT products."), main.index('<a href="about/">'))
        self.assertLess(main.index('<a href="about/use/">'), main.index('id="phases"'))

    def test_about_broken_link(self):
        """docs-site R16, R18: a broken link in an About page, or a configured About page that is missing, fails the
        build with its path."""
        self.write("docs/about/use.md", "# Using HERMES\n\nSee [gone](gone.md).\n")
        (self.root / "docs/about/story.md").unlink()
        _, site = self.build()
        self.assertIn("docs/about/use.md:3: link to gone.md: docs/about/gone.md does not exist", site.errors)
        self.assertIn("docs/about/story.md:1: missing: the About section of docs-site.json needs it", site.errors)

    def test_decision_status_badge(self):
        """docs-site R5: the status line becomes a badge on the decision page and in the register."""
        files, _ = self.build()
        page = files["decisions/0001-no-delete/index.html"]
        self.assertIn('<h1>No delete<span class="badge ok">accepted</span></h1>', page)
        self.assertNotIn("Status: accepted", page)
        self.assertIn('<span class="badge ok">accepted</span>', files["decisions/index.html"])
        self.assertIn('<span class="badge ok">implemented</span>', files["spec/sync/index.html"])
        self.assertIn('<span class="badge info">specified</span>', files["spec/next/index.html"])

    def test_page_layout_sidebar_toc_footer(self):
        """docs-site R6: top bar, sidebar with the current page, "On this page", footer with edit link and stamp."""
        files, _ = self.build()
        page = files["spec/sync/index.html"]
        self.assertIn('<a class="skip" href="#content">Skip to content</a>', page)
        self.assertIn('<a class="brand" href="../../">', page)
        self.assertNotIn('id="search"', page)  # the bar's field is the only one (R12)
        self.assertIn('<a class="repo" href="https://github.com/SKOHscripts/hermes">', page)
        self.assertIn('<details open><summary>Specifications</summary>', page)
        self.assertIn('<a href="../../spec/sync/" aria-current="page">Sync</a>', page)
        self.assertEqual(1, page.count('aria-current="page"'))
        self.assertIn('<li class="l2"><a href="#1-business-need">1. Business need</a></li>', page)
        self.assertIn('<li class="l3"><a href="#requirements">Requirements</a></li>', page)
        self.assertIn('<a href="https://github.com/SKOHscripts/hermes/edit/main/docs/spec/sync.md">Edit this page</a>',
                      page)
        self.assertIn('Generated from <a href="https://github.com/SKOHscripts/hermes/commit/' + STAMP
                      + '"><code>0123456</code></a> on 2026-12-04.', page)
        self.assertNotIn('class="toc"', files["guide/spec/index.html"])  # no level-2 heading
        self.assertIn('aria-controls="sidebar"', page)  # menu button at phone width

    def test_anchors_for_headings_requirements_and_features(self):
        """docs-site R8: heading anchors with a link, `rn` for requirements, one anchor per feature."""
        files, _ = self.build()
        page = files["spec/sync/index.html"]
        self.assertIn('<h3 id="problem-and-goal">Problem and goal<a class="anchor" href="#problem-and-goal" '
                      'aria-label="Link to this section"></a></h3>', page)
        for n in (1, 2, 3):
            self.assertIn(f'<li id="r{n}">', page)
        self.assertIn('<tr id="grd-01">', files["inventory/guards/index.html"])
        self.assertIn('<li id="decision-writes-are-batched">', page)

    def test_code_map_links_to_spec_pages(self):
        """docs-site R7: the code map is a page of the site and its spec links go to the site pages."""
        files, _ = self.build()
        page = files["code/index.html"]
        self.assertIn('<svg id="graph"', page)
        self.assertIn('<a href="../spec/sync/">Sync</a>', page)
        self.assertNotIn("blob/main/docs/spec/", page)
        self.assertIn(f'<a href="https://github.com/SKOHscripts/hermes/blob/{STAMP}/app/sync.py">', page)
        self.assertIn('<script type="application/json" id="code-data">', page)
        self.assertIn('<details open><summary>Specifications</summary>', files["spec/sync/index.html"])

    def test_decision_register_rows_and_order(self):
        """docs-site R9: decision files and "Decisions and pitfalls" entries, newest first, undated last."""
        files, _ = self.build()
        rows = re.findall(r'<tr data-text="[^"]*"><td class="num">([^<]+)</td><td><a href="([^"]+)">([^<]+)</a>',
                          files["decisions/index.html"])
        self.assertEqual([
            ("2026-12-03", "../decisions/0001-no-delete/", "0001 No delete"),
            ("2026-12-02", "../spec/sync/#decision-no-delete-endpoint", "No delete endpoint"),
            ("2026-11-20", "../spec/sync/#decision-writes-are-batched", "Writes are batched"),
            ("undated", "../spec/sync/#decision-undated-rule", "Undated rule"),
        ], rows)
        self.assertIn('data-filter="register"', files["decisions/index.html"])
        # An empty decisions folder still gives the section.
        (self.root / "docs/decisions/0001-no-delete.md").unlink()
        (self.root / "docs/plan/README.md").write_text("# Plan\n\n## Phases\n\nNone.\n", encoding="utf-8")
        files, _ = self.build()
        self.assertIn("<p>No decision yet.</p>", files["decisions/index.html"])

    def test_traceability_gaps(self):
        """docs-site R10: feature → requirement → test → code, gaps in words."""
        files, _ = self.build()
        page = files["traceability/index.html"]
        row = re.search(r'<tr><td class="num"><a href="../inventory/guards/#grd-01">GRD-01</a>.*?</tr>', page).group(0)
        self.assertIn('<a href="../spec/sync/#r1">sync R1</a>', row)
        self.assertIn("tests/test_sync.py::test_writes_once", row)
        self.assertIn(f"blob/{STAMP}/app/sync.py#L1", row)
        self.assertIn('<td class="ok">none</td>', row)
        row = re.search(r'<tr><td class="num"><a href="../inventory/guards/#grd-02">GRD-02</a>.*?</tr>', page).group(0)
        self.assertIn("next R1", row)
        self.assertIn("test not found", row)
        requirements = page[page.index('id="requirements"'):]
        r2 = re.search(r'sync R2</a>.*?</tr>', requirements).group(0)
        self.assertIn("test does not cite its requirement", r2)
        r3 = re.search(r'sync R3</a>.*?</tr>', requirements).group(0)
        self.assertIn("no test", r3)
        self.assertIn("not implemented yet", re.search(r'next R1</a>.*?</tr>', requirements).group(0))
        self.assertIn("<p>2 of 2 features are cited by a requirement.</p>", page)

    def test_links_documents_code_requirements_features_issues(self):
        """docs-site R11: documents, code citations, requirement references, feature IDs and issues become links."""
        files, _ = self.build()
        page = files["spec/sync/index.html"]
        self.assertIn('<a href="../../plan/">plan</a>', page)
        self.assertIn('<a href="../../inventory/guards/#features">guards</a>', page)
        self.assertIn(f'<a class="cite" href="https://github.com/SKOHscripts/hermes/blob/{STAMP}/app/sync.py#L1">'
                      "<code>app/sync.py::sync</code></a> "
                      '<a class="map" href="../../code/#app.sync" title="app.sync in the code map">map</a>', page)
        self.assertIn('<a href="../../inventory/guards/#grd-01">GRD-01</a>', page)
        self.assertIn('<a href="https://github.com/SKOHscripts/hermes/issues/12">#12</a>', page)
        self.assertIn('It follows <a href="#r1">R1</a> and <a href="../../spec/next/"><code>next.md</code></a> '
                      '<a href="../../spec/next/#r1">R1</a>.', page)
        self.assertIn("<pre><code>sync R1 GRD-01 #12 `app/sync.py`\n</code></pre>", page)  # code blocks untouched
        self.assertIn('Read <a href="../spec/sync/"><code>sync.md</code></a> first.', files["guide/index.html"])
        self.assertIn('<a href="../decisions/0001-no-delete/">Decision 0001</a>', files["plan/index.html"])
        # Inventories cite the reference implementation: shown as code, never linked.
        self.assertIn("<code>app/clients/gitlab.py::update_issue</code>", files["inventory/guards/index.html"])

    def test_search_index_content_and_size(self):
        """docs-site R12, R13: full-text index with IDs and file names, under budget, fetched from the site."""
        files, _ = self.build()
        index = json.loads(files["search-index.json"])
        by_url = {e["u"]: e for e in index}
        self.assertEqual(["R1", "sync R1"], by_url["spec/sync/#r1"]["i"])
        self.assertEqual(["GRD-01"], by_url["inventory/guards/#grd-01"]["i"])
        self.assertIn("sync.py", by_url["spec/sync/#design"]["i"])
        self.assertIn("Items drift.", by_url["spec/sync/#problem-and-goal"]["x"])
        self.assertEqual("Specifications", by_url["spec/sync/#r1"]["s"])
        # The engine and the search are the suite's (suite-bar spec), served by the site and loaded before site.js.
        self.assertNotIn("search-index", files["site.js"])
        self.assertIn("exports.wipSuite", files["suite/suite.js"])
        page = files["spec/sync/index.html"]
        self.assertEqual(1, page.count("suite/suite.js"))
        self.assertLess(page.index("suite/suite.js"), page.index("site.js"))
        # On the real repository: the index and every page stay under budget.
        real, _ = ms.build(ROOT, STAMP, DATE)
        self.assertLess(len(real["search-index.json"]), 1_500_000)
        for name, content in real.items():
            if name.endswith(".html"):
                self.assertLess(len(content), 200_000, name)

    def test_suite_bar_on_every_page(self):
        """docs-site R19: with a `site`, every page starts with that site's bar, written by the helper, above the top
        bar; the bar's head lines come before the stylesheet; the site serves the bar's files; one search field."""
        files, _ = self.build()
        pages = [name for name in files if name.endswith(".html")]
        self.assertIn("code/index.html", pages)
        for name in pages:
            page = files[name]
            root = "./" if name == "index.html" else "../" * name.count("/")
            body = page[page.index("<body"):]
            self.assertEqual(1, page.count('class="suite-bar"'), name)
            self.assertIn(suite_bar.bar("hermes", "en", root) + "\n", body, name)
            self.assertIn(suite_bar.head(root), page, name)
            self.assertLess(page.index("suite/suite.css"), page.index("style.css"), name)
            self.assertLess(body.index("suite-bar"), body.index('class="skip"'), name)
            self.assertLess(body.index('class="skip"'), body.index('class="topbar"'), name)
            self.assertEqual(1, page.count('role="search"'), name)
            self.assertEqual(1, page.count('role="combobox"'), name)
            self.assertEqual(1, page.count('aria-current="true"'), name)
            self.assertIn('data-site="hermes" aria-current="true"', page, name)
        for path, text in suite_bar.files().items():
            self.assertEqual(text, files[path], path)
        for key in ("wip", "Kairos"):
            self.write("docs-site.json", json.dumps({**CONFIG, "site": key}))
            self.assertIn(f'data-site="{key}" aria-current="true"', self.build()[0]["index.html"])

    def test_subsite_pages_tell_their_bar(self):
        """docs-site R19: with a `site` that has a sub-site (Kairos), every page's bar says the page is in the
        sub-site; with a `site` that has none (hermes, wip), none does."""
        self.write("docs-site.json", json.dumps({**CONFIG, "site": "Kairos"}))
        files, _ = self.build()
        pages = [name for name in files if name.endswith(".html")]
        for name in pages:
            root = "./" if name == "index.html" else "../" * name.count("/")
            self.assertIn(suite_bar.bar("Kairos", "en", root, True) + "\n", files[name], name)
            self.assertEqual(1, files[name].count("data-in-sub"), name)
        for key in ("hermes", "wip"):
            self.write("docs-site.json", json.dumps({**CONFIG, "site": key}))
            self.assertNotIn("data-in-sub", "".join(f for n, f in self.build()[0].items() if n.endswith(".html")))

    def test_no_bar_without_site(self):
        """docs-site R19: without a `site`, the pages show no bar, no search field and no theme control, and still
        load the engine's script for the filters; the index is still written; wip's own documents are such a site."""
        config = {k: v for k, v in CONFIG.items() if k != "site"}
        self.write("docs-site.json", json.dumps(config))
        files, site = self.build()
        self.assertEqual([], site.errors)
        for name, page in files.items():
            if name.endswith(".html"):
                for gone in ("class=\"suite-bar\"", "suite-search", "suite-theme", "suite/suite.css", "wip-theme", 'id="search"'):
                    self.assertNotIn(gone, page, name)
                self.assertEqual(1, page.count("suite/suite.js"), name)
        self.assertIn("search-index.json", files)
        real, _ = ms.build(ROOT, STAMP, DATE)
        self.assertNotIn(b"class=\"suite-bar\"", real["index.html"])

    def test_stylesheet_follows_choice(self):
        """docs-site R19, theme R7: every page loads the theme's tokens first, then the shared components, then the
        site's stylesheet, with or without a `site`; the dark colours, under the kept choice or the system's setting,
        are the tokens' (theme R2), and the site's stylesheet holds no colour of its own."""
        for config in (CONFIG, {k: v for k, v in CONFIG.items() if k != "site"}):
            self.write("docs-site.json", json.dumps(config))
            files, _ = self.build()
            for name, page in files.items():
                if name.endswith(".html"):
                    links = re.findall(r'<link rel="stylesheet" href="(?:\.\.?/)*(\S+?)">', page)
                    expected = ["suite/tokens.css", "suite/suite.css"] if "site" in config else ["suite/tokens.css"]
                    self.assertEqual(expected + ["suite/theme.css", "style.css"], links, name)
            self.assertEqual(suite_bar.files()["suite/tokens.css"], files["suite/tokens.css"])
        css = (ROOT / "tools" / "site" / "style.css").read_text(encoding="utf-8")
        self.assertNotRegex(css, r"#[0-9a-fA-F]{3,8}\b|rgba?\(|@font-face")
        self.assertIn("var(--card)", css)

    def test_room_under_the_bar(self):
        """docs-site R19: the sidebar, the table of contents and the phone-width sidebar leave out the part of the suite
        bar still on screen, which site.js measures (`--bar`) on load, scroll and resize."""
        css = (ROOT / "tools" / "site" / "style.css").read_text(encoding="utf-8")
        for selector in (r"\n\.sidebar \{", r"\n\.toc \{", r"\.js \.sidebar \{"):
            rule = re.search(selector + r"[^}]*\}", css).group(0)
            self.assertIn("var(--bar, 0px)", rule, selector)
        js = (ROOT / "tools" / "site" / "site.js").read_text(encoding="utf-8")
        self.assertIn('setProperty("--bar"', js)
        for event in ('"scroll"', '"resize"'):
            self.assertIn(event, js)

    def test_output_is_deterministic(self):
        """docs-site R15: same content and stamp, same bytes."""
        first, _ = ms.build(self.root, STAMP, DATE)
        again, _ = ms.build(self.root, STAMP, DATE)
        self.assertEqual(first, again)

    def test_build_errors_with_file_and_line(self):
        """docs-site R16: broken links, unknown references, duplicates and bad decision files, with file and line."""
        self.write("docs/spec/bad.md", "# Bad\n\nStatus: implemented.\n\n### Requirements\n\n"
                   "- **R1.** See [gone](gone.md) and [anchor](sync.md#nowhere).\n"
                   "- **R1.** Twice. sync R9 and GRD-99.\n\n"
                   "`app/ghost.py` and `app/sync.py::missing`.\n")
        self.write("docs/decisions/12-short.md", "# Short\n\nStatus: accepted on 2026-12-03. Issue: #3.\n")
        self.write("docs/decisions/0002-bad-status.md", "# Bad status\n\nStatus: maybe.\n")
        (self.root / "docs/plan/binary.md").write_bytes(b"\xff\xfe# not utf-8\n")
        _, site = self.build()
        self.assertEqual(sorted([
            "docs/plan/binary.md:1: not valid UTF-8",
            "docs/spec/bad.md:7: link to gone.md: docs/spec/gone.md does not exist",
            "docs/spec/bad.md:7: link to sync.md#nowhere: no anchor #nowhere in docs/spec/sync.md",
            "docs/spec/bad.md:8: R1 defined twice (first on line 7)",
            "docs/spec/bad.md:8: sync R9 does not exist",
            "docs/spec/bad.md:8: feature GRD-99 does not exist",
            "docs/spec/bad.md:10: `app/ghost.py` matches no file",
            "docs/spec/bad.md:10: `app/sync.py::missing` not found in app/sync.py",
            "docs/decisions/12-short.md:1: decision file name must be NNNN-<slug>.md",
            "docs/decisions/0002-bad-status.md:3: the first line under the title must be `Status: <proposed | accepted"
            " | rejected | superseded by NNNN> on YYYY-MM-DD. Issue: #<n>.`",
        ]), sorted(site.errors))

    def test_check_mode_writes_nothing(self):
        """docs-site R17: --check writes nothing, --out writes the site, an error writes nothing and exits 1."""
        out = self.root / "_out"
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(0, ms.main(["--root", str(self.root), "--check"]))
            self.assertFalse(out.exists())
            self.assertEqual(0, ms.main(["--root", str(self.root), "--out", str(out), "--stamp", STAMP]))
            self.assertTrue((out / "spec/sync/index.html").is_file())
            self.assertTrue((out / "suite/fonts/OFL.txt").is_file())
            self.assertIn("0123456", (out / "index.html").read_text(encoding="utf-8"))
            self.write("docs/spec/broken.md", "# Broken\n\n[x](nowhere.md)\n")
            other = self.root / "_other"
            self.assertEqual(1, ms.main(["--root", str(self.root), "--out", str(other)]))
            self.assertFalse(other.exists())

    def test_no_third_party_resource(self):
        """docs-site, non-functional: no script, stylesheet, font or image from another origin."""
        files, _ = self.build()
        for name, content in files.items():
            if not name.endswith((".html", ".css", ".js")):
                continue
            for pattern in (r'<script[^>]+src="(https?:)?//', r'<link[^>]+href="(https?:)?//', r'<img[^>]+src="(https?:)?//',
                            r"url\(\s*[\"']?(https?:)?//", r"@import", r"fetch\(\s*[\"']https?:"):
                self.assertIsNone(re.search(pattern, content), f"{name}: {pattern}")
        # theme R8: the theme's fonts, served by the site under suite/fonts/, where its tokens find them.
        self.assertIn('url("fonts/JetBrainsMono-Regular.woff2")', files["suite/tokens.css"])
        self.assertEqual(suite_bar.fonts()["suite/fonts/JetBrainsMono-Regular.woff2"],
                         files["suite/fonts/JetBrainsMono-Regular.woff2"])
        self.assertIn("SIL Open Font License", files["suite/fonts/OFL.txt"])

    def test_spec_without_status_line_has_no_badge_and_no_count(self):
        """docs-site R20, R4, R10: a spec with no `Status:` line has no badge, is in no count and has no gap
        "not implemented yet", and its code citations stay checked (R16); a status line of the suite format still gives
        its badge."""
        self.write("docs/spec/old.md", "# Old\n\n_Role: an older spec._\n\n"
                   "Statut : implémenté.\n\n## 1. Business need\n\n- **R1.** It works.\n")
        files, site = self.build()
        self.assertEqual([], site.errors)
        self.assertNotIn("badge", re.search(r"<h1>Old.*?</h1>", files["spec/old/index.html"]).group(0))
        self.assertIn('<h1>Sync<span class="badge ok">implemented</span></h1>', files["spec/sync/index.html"])
        self.assertIn("<strong>1</strong> specified, not implemented yet. <strong>1</strong> with no status line",
                      files["index.html"])
        row = re.search(r"<tr><td class=\"num\"><a [^>]*>old R1</a>.*?</tr>", files["traceability/index.html"]).group(0)
        self.assertNotIn("not implemented yet", row)
        self.assertIn("no test", row)
        self.write("docs/spec/old.md", "# Old\n\n_Role: an older spec. Files: `app/ghost.py`._\n")
        self.assertIn("docs/spec/old.md:3: `app/ghost.py` matches no file", self.build()[1].errors)

    def test_home_leaves_out_indented_html_and_foreign_images(self):
        """docs-site R21: the home description drops indented HTML lines and images from another origin (with the link
        that wraps only one, and the paragraph left empty); an image of the repository stays."""
        self.write("README.md", "# HERMES\n\n  <p align=\"center\">\n      <img src=\"x.svg\">\n  </p>\n\n"
                   "[![CI](https://img.example.org/ci.svg)](https://ci.example.org) "
                   "![Chat](//img.example.org/chat.svg)\n\nHERMES steers IT products.\n"
                   "![Logo](assets/logo.svg)\n\n## Follow the work\n")
        files, site = self.build()
        home = files["index.html"]
        self.assertEqual([], site.errors)
        self.assertNotIn("img.example.org", home)
        self.assertNotIn("ci.example.org", home)
        self.assertNotIn("&lt;", home)
        self.assertNotIn("<p></p>", home)
        self.assertIn("HERMES steers IT products.", home)
        self.assertIn('<img src="media/assets/logo.svg" alt="Logo" />', home)

    def test_readme_link_to_heading_below_the_description(self):
        """docs-site R22: a README link to one of its headings below the description goes to the README on the
        repository; a link to a heading it does not have is still an error."""
        self.write("README.md", "# HERMES\n\nSee [development](#development) and [the intro](#hermes).\n\n"
                   "## Follow the work\n\n## Development\n")
        files, site = self.build()
        self.assertEqual([], site.errors)
        self.assertIn(f'href="https://github.com/SKOHscripts/hermes/blob/{STAMP}/README.md#development"',
                      files["index.html"])
        self.assertIn('href="#hermes"', files["index.html"])
        self.write("README.md", "# HERMES\n\nSee [nothing](#nothing).\n\n## Development\n")
        self.assertEqual(["README.md:3: link to #nothing, which is not an anchor of this page"],
                         self.build()[1].errors)

    def test_image_from_another_origin_is_an_error(self):
        """docs-site R16: an image whose address is on another origin, in a spec, fails the build with its line;
        an image of the repository does not."""
        self.write("docs/spec/next.md", (self.root / "docs/spec/next.md").read_text(encoding="utf-8") + "\n![badge](https://img.example.org/b.svg)\n"
                   "![local](../../assets/logo.svg)\n")
        errors = self.build()[1].errors
        self.assertEqual(1, len(errors), errors)
        self.assertRegex(errors[0], r"^docs/spec/next\.md:\d+: image from another origin: https://img\.example\.org/b\.svg$")

    def test_images_of_the_repository_are_served(self):
        """docs-site R26: an image of the repository is copied and shown at every depth; a missing one fails the build."""
        self.write("docs/about/a view.png", "png")
        self.write("docs/about/story.md", "# Story\n\n![A page](a%20view.png) and ![](../../assets/logo.svg)\n")
        files, site = self.build()
        self.assertEqual([], site.errors)
        page = files["about/story/index.html"]
        self.assertIn('<img src="../../media/docs/about/a%20view.png" alt="A page" />', page)
        self.assertIn('<img src="../../media/assets/logo.svg" alt="" />', page)
        self.assertEqual("png", files["media/docs/about/a view.png"])
        # Only what a page shows is copied.
        self.assertEqual(["media/assets/logo.svg", "media/docs/about/a view.png"], [f for f in files if f.startswith("media/")])
        self.write("docs/about/story.md", "# Story\n\n![A page](gone.png)\n\n![Outside](../../../secret.png)\n")
        self.assertEqual(["docs/about/story.md:3: image gone.png: docs/about/gone.png does not exist",
                          "docs/about/story.md:5: image ../../../secret.png: ../secret.png does not exist"], self.build()[1].errors)

    def test_video_of_the_repository(self):
        """docs-site R26: an image whose address ends in .mp4 is a video with its controls and its picture, which loads
        and plays nothing by itself; without its text, its picture or its file, it fails the build."""
        self.write("docs/about/film.mp4", "mp4")
        self.write("docs/about/film.jpg", "jpg")
        self.write("docs/about/story.md", '# Story\n\n![The film, "one" minute](film.mp4)\n')
        files, site = self.build()
        self.assertEqual([], site.errors)
        page = files["about/story/index.html"]
        video = re.search(r"<video.*?</video>", page).group(0)
        self.assertEqual('<video controls playsinline preload="none" poster="../../media/docs/about/film.jpg" '
                         'aria-label="The film, &quot;one&quot; minute">'
                         '<source src="../../media/docs/about/film.mp4" type="video/mp4">'
                         '<a href="../../media/docs/about/film.mp4">The film, &quot;one&quot; minute</a></video>', video)
        self.assertNotIn("autoplay", page)
        self.assertEqual(("mp4", "jpg"), (files["media/docs/about/film.mp4"], files["media/docs/about/film.jpg"]))
        self.assertRegex(files["style.css"], r"\.doc video \{[^}]*aspect-ratio: 16 / 9")
        (self.root / "docs/about/film.jpg").unlink()
        self.write("docs/about/story.md", "# Story\n\n![](film.mp4)\n")
        self.assertEqual(["docs/about/story.md:3: video film.mp4: no text says what it shows",
                          "docs/about/story.md:3: image film.jpg: docs/about/film.jpg does not exist"], self.build()[1].errors)

    def test_configuration(self):
        """docs-site R18: name, logo, sections, About pages and decision issue come from docs-site.json, the repository
        URL from code-map.json; a missing or invalid configuration stops the build with exit 2."""
        files, site = self.build()
        page = files["spec/sync/index.html"]
        self.assertIn("<title>Sync · HERMES</title>", page)
        self.assertIn('<link rel="icon" href="../../logo.svg" type="image/svg+xml">', page)
        self.assertIn('<a class="brand" href="../../"><img src="../../logo.svg" alt="" width="28" height="28">'
                      "<span>HERMES</span></a>", page)
        self.assertEqual('<svg xmlns="http://www.w3.org/2000/svg"/>\n', files["logo.svg"])
        # A smaller site, as wip has: no logo, four sections, decisions without an issue.
        self.write("docs-site.json", json.dumps({"name": "[wip]", "sections": ["Plan", "Specifications", "Decisions",
                                                                                "Contributor guide"]}))
        self.write("docs/decisions/0002-no-issue.md", "# No issue\n\nStatus: proposed on 2026-12-05.\n")
        files, site = self.build()
        self.assertEqual([], site.errors)
        self.assertEqual([], [w for w in site.warnings if "next.md" not in w])
        nav = re.findall(r"<summary>([^<]+)</summary>|class=\"single\"><a [^>]*>([^<]+)</a>", files["index.html"])
        self.assertEqual(["Overview", "Plan", "Specifications", "Decisions", "Contributor guide"],
                         [a or b for a, b in nav])
        for gone in ("about/index.html", "inventory/guards/index.html", "traceability/index.html", "code/index.html",
                     "logo.svg"):
            self.assertNotIn(gone, files)
        page = files["decisions/0002-no-issue/index.html"]
        self.assertIn("<title>No issue · [wip]</title>", page)
        self.assertIn('<a class="brand" href="../../"><span>[wip]</span></a>', page)
        self.assertNotIn('rel="icon"', page)
        self.assertIn("<title>[wip] documentation · [wip]</title>", files["index.html"])
        # The issue is required when "decision_issue" is set; a configured logo must exist.
        self.write("docs-site.json", json.dumps({**CONFIG, "logo": "assets/gone.svg"}))
        _, site = self.build()
        self.assertIn("docs/decisions/0002-no-issue.md:3: the first line under the title must be `Status: <proposed |"
                      " accepted | rejected | superseded by NNNN> on YYYY-MM-DD. Issue: #<n>.`", site.errors)
        self.assertIn("docs-site.json:1: logo assets/gone.svg does not exist", site.errors)
        # `site` is one of the suite's, case included.
        self.write("docs-site.json", json.dumps({**CONFIG, "site": "kairos"}))
        with self.assertRaisesRegex(ms.ConfigError, 'unknown site "kairos"'):
            ms.build(self.root, STAMP, DATE)
        # Invalid configurations.
        for text, message in [
            ('{"name": "X", "sections": ["Blog"]}', 'unknown section "Blog"'),
            ('{"sections": ["Plan"]}', 'no "name"'),
            ("{", "not valid JSON"),
        ]:
            self.write("docs-site.json", text)
            with self.assertRaisesRegex(ms.ConfigError, re.escape(message)):
                ms.build(self.root, STAMP, DATE)
        self.write("docs-site.json", json.dumps(CONFIG))
        self.write("code-map.json", "{}")
        with self.assertRaisesRegex(ms.ConfigError, 'no "repo" in'):
            ms.build(self.root, STAMP, DATE)
        (self.root / "docs-site.json").unlink()
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(2, ms.main(["--root", str(self.root), "--check"]))
        self.assertIn("docs-site.json is missing", err.getvalue())

    def test_wip_checks_run_the_site_check(self):
        """docs-site R2: wip's checks install the pinned dependencies and run --check on wip, which builds without
        error; the former link check is gone."""
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        self.assertIn("pip install --require-hashes -r tools/requirements-site.txt", workflow)
        self.assertIn("python3 tools/make_site.py --check", workflow)
        self.assertNotIn("lychee", workflow)
        _, site = ms.build(ROOT, STAMP, DATE)
        self.assertEqual([], site.errors)


    def test_page_language(self):
        """docs-site R23: `lang` is the language of the documents; the generator's words stay English and carry their own
        `lang`; the bar follows the page when it has texts in its language; with `en`, nothing is added."""
        base, _ = self.build()
        self.assertTrue(all('<html lang="en"' in v for k, v in base.items() if k.endswith(".html")))
        self.assertNotIn('lang="fr"', "".join(v for k, v in base.items() if k.endswith(".html")))
        self.write("docs-site.json", json.dumps({**CONFIG, "lang": "fr"}))
        files, site = self.build()
        self.assertEqual([], site.errors)
        spec = files["spec/sync/index.html"]
        self.assertIn('<html lang="fr"', spec)
        for part in ('<a class="skip" lang="en"', '<header class="topbar" lang="en"', 'aria-label="Documentation" lang="en"',
                     '<details class="toc" open lang="en">', '<ul lang="fr">', '<footer class="foot" lang="en">',
                     '<a class="anchor" lang="en"', '<a class="map" lang="en"'):
            self.assertIn(part, spec)
        self.assertIn('<a href="../../spec/sync/" aria-current="page" lang="fr">', spec)
        self.assertIn('<a href="../../spec/">Index and template</a>', spec)  # the generator's label: English, no mark
        self.assertIn('class="badge ok" lang="en"', spec)
        self.assertIn('data-site="hermes"', spec)
        self.assertNotIn('<div lang="en"><div class="suite-bar"', spec)
        self.assertIn("Aucun résultat", spec)  # the bar's French texts
        # The home page: its description is in `lang`, what the generator adds is English.
        home = files["index.html"]
        self.assertIn('<html lang="fr"', home)
        self.assertIn('<header class="page-head" lang="en"><h1>HERMES documentation', home)
        self.assertIn('<h2 id="specifications" lang="en">', home)
        self.assertIn('<ul class="cards" lang="en">', home)
        self.assertIn('<strong lang="en">About HERMES:</strong>', home)
        self.assertIn('<h2 id="phases" lang="en">', home)
        # Generated pages and the shared skills are English pages.
        for page in ("traceability/", "decisions/", "code/", "guide/spec/"):
            self.assertIn('<html lang="en"', files[page + "index.html"])
        self.assertIn('<html lang="fr"', files["decisions/0001-no-delete/index.html"])
        # A language the bar has no texts in: English bar, in its own element.
        self.write("docs-site.json", json.dumps({**CONFIG, "lang": "pt-BR"}))
        files, _ = self.build()
        self.assertIn('<html lang="pt-BR"', files["spec/sync/index.html"])
        self.assertRegex(files["spec/sync/index.html"], r'<div lang="en"><div class="suite-bar"')
        # The entries carry no language, and a bad tag stops the build.
        self.assertFalse(any("l" in e for e in json.loads(files["search-index.json"])))
        self.write("docs-site.json", json.dumps({**CONFIG, "lang": "français"}))
        with self.assertRaisesRegex(ms.ConfigError, '"lang" is not a language tag'):
            ms.build(self.root, STAMP, DATE)

    def test_index_is_cut_to_the_budget(self):
        """docs-site R24: over the budget, every text is cut to the same, largest length that fits, with a warning;
        titles, headings and IDs stay; within the budget, the index is written whole."""
        files, site = self.build()
        whole = files["search-index.json"]
        self.assertEqual([], [w for w in site.warnings if "search-index" in w])
        self.write("docs/spec/sync.md", SYNC_SPEC + "\n## Long\n\n" + "word " * 400 + "\n")
        full, _ = self.build()
        size = len(full["search-index.json"].encode())
        budget = size - 700
        with unittest.mock.patch.object(ms, "INDEX_BUDGET", budget), unittest.mock.patch.object(ms, "TEXT_FLOOR", 0):
            files, site = self.build()
        cut = json.loads(files["search-index.json"])
        raw = files["search-index.json"].encode()
        self.assertLessEqual(len(raw), budget)
        warning = next(w for w in site.warnings if "search-index.json" in w)
        length = int(re.search(r"cut to (\d+) characters", warning).group(1))
        self.assertIn(f"{size} bytes, over the {budget} budget", warning)
        original = {e["u"]: e for e in json.loads(full["search-index.json"])}
        self.assertEqual(set(original), {e["u"] for e in cut})
        for e in cut:
            for key in "phsi":
                self.assertEqual(original[e["u"]][key], e[key])
            self.assertEqual(original[e["u"]]["x"][:length].rstrip(), e["x"])
        # The largest length: one character more does not fit.
        for e in cut:
            e["x"] = original[e["u"]]["x"][:length + 1].rstrip()
        self.assertGreater(len(json.dumps(cut, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()), budget)
        # No room even without any text: an error.
        with unittest.mock.patch.object(ms, "INDEX_BUDGET", 100):
            _, site = self.build()
        self.assertTrue(any("without any text" in e for e in site.errors))
        # HERMES-like index within the budget: the same bytes as without the rule.
        self.write("docs/spec/sync.md", SYNC_SPEC)
        again, _ = self.build()
        self.assertEqual(whole, again["search-index.json"])

    def test_index_cut_keeps_a_floor(self):
        """docs-site R24: no text is cut under 2,000 characters; an index that does not fit then stays over the budget,
        with a warning that says by how much."""
        self.assertEqual(2_000, ms.TEXT_FLOOR)
        self.write("docs/spec/sync.md", SYNC_SPEC + "\n## Long\n\n" + "word " * 1000 + "\n")
        full, _ = self.build()
        size = len(full["search-index.json"].encode())
        with unittest.mock.patch.object(ms, "INDEX_BUDGET", size - 4_000):
            files, site = self.build()
        raw = files["search-index.json"].encode()
        original = {e["u"]: e["x"] for e in json.loads(full["search-index.json"])}
        self.assertEqual({u: x[:2_000].rstrip() for u, x in original.items()},
                         {e["u"]: e["x"] for e in json.loads(raw)})
        warning = next(w for w in site.warnings if "search-index.json" in w)
        self.assertIn(f"cut to 2000 characters, the floor, and the index is still {len(raw) - size + 4_000} bytes over",
                      warning)
        self.assertEqual([], site.errors)

    def test_code_map_links_need_the_section(self):
        """docs-site R25: the "map" link of a citation exists only with the "Code map" section; the link to the file
        stays, and no page links to `code/` without it."""
        files, _ = self.build()
        self.assertIn('class="map"', files["spec/sync/index.html"])
        sections = [s for s in ms.SECTIONS if s != "Code map"]
        self.write("docs-site.json", json.dumps({**CONFIG, "sections": sections}))
        files, site = self.build()
        self.assertEqual([], site.errors)
        self.assertNotIn("code/index.html", files)
        pages = "".join(v for k, v in files.items() if k.endswith(".html"))
        self.assertNotIn('class="map"', pages)
        self.assertNotIn('href="../../code/', pages)
        self.assertNotIn('href="code/', pages)
        self.assertIn('class="cite" href="https://github.com/SKOHscripts/hermes/blob/', files["spec/sync/index.html"])


if __name__ == "__main__":
    unittest.main()
