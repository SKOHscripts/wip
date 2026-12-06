"""Tests of tools/make_portal.py (spec: docs/spec/portal.md)."""
import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

import make_portal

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


def fixture(tmp):
    """A minimal repository: the six page sources, the plan, the chart and one decision."""
    root = Path(tmp)
    pages = {
        "en/index.md": "# [wip]\n\nSee [progress](progress.md) and the [plan](../../docs/plan/README.md).\n",
        "en/progress.md": "# Progress and roadmap\n\n{{progress}}\n\n{{gantt}}\n\n{{steps}}\n",
        "en/story.md": "# Story\n\nThe [first decision](../../docs/decisions/0001-first.md).\n",
        "fr/index.md": "# [wip]\n\nVoir l’[avancement](progress.md).\n",
        "fr/progress.md": "# Avancement et feuille de route\n\n{{progress}}\n\n{{gantt}}\n",
        "fr/story.md": "# Histoire\n\nLe [README](../../README.md#licence).\n",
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


def menu(page_html):
    return re.findall(r'<li><a href="([^"]+)"[^>]*>([^<]+)</a></li>', page_html)


class PortalTest(unittest.TestCase):

    def test_workflow_triggers(self):
        """portal R1: the workflow builds on push to main, after the Gantt refresh and on demand, and deploys."""
        text = (make_portal.ROOT / ".github" / "workflows" / "portal.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"push:\n    branches: \[main\]")
        self.assertIn('workflow_run:\n    workflows: ["Suite Gantt refresh"]', text)
        self.assertIn("workflow_dispatch:", text)
        self.assertIn("python3 tools/make_portal.py --out _site", text)
        self.assertIn("actions/deploy-pages@", text)
        gantt = (make_portal.ROOT / ".github" / "workflows" / "gantt.yml").read_text(encoding="utf-8")
        self.assertIn("name: Suite Gantt refresh", gantt)

    def test_pages_and_menu(self):
        """portal R2, R3: every page in its languages, the menu on each, the plan and decisions in English only."""
        with tempfile.TemporaryDirectory() as tmp:
            files = make_portal.build(fixture(tmp), SNAPSHOT)
        self.assertEqual(sorted(files), [
            "decisions/0001-first/index.html", "decisions/index.html", "fr/index.html", "fr/progress/index.html",
            "fr/story/index.html", "index.html", "plan/index.html", "progress/index.html", "story/index.html",
            "style.css"])
        self.assertEqual(menu(files["index.html"]), [
            ("./", "Home"), ("progress/", "Progress and roadmap"), ("story/", "Story"), ("plan/", "Plan"),
            ("decisions/", "Decisions")])
        self.assertEqual(menu(files["fr/progress/index.html"]), [
            ("../", "Accueil"), ("./", "Avancement et feuille de route"), ("../story/", "Histoire"),
            ("../../plan/", "Plan (en anglais)"), ("../../decisions/", "Décisions (en anglais)")])
        # The link to the other language, and the current page marked.
        self.assertIn('<a href="../../progress/" hreflang="en" lang="en">English</a>', files["fr/progress/index.html"])
        self.assertIn('<a href="../fr/" hreflang="fr" lang="fr">Français</a>', files["plan/index.html"])
        self.assertIn('<a href="../" aria-current="page">Decisions</a>', files["decisions/0001-first/index.html"])
        self.assertIn('<html lang="fr">', files["fr/index.html"])
        self.assertIn("<title>Histoire · [wip]</title>", files["fr/story/index.html"])
        # Repository links become portal pages, or GitHub links for files the portal does not publish.
        self.assertIn('<a href="progress/">progress</a>', files["index.html"])
        self.assertIn('<a href="plan/">plan</a>', files["index.html"])
        self.assertIn('<a href="../decisions/0001-first/">0001</a>', files["plan/index.html"])
        self.assertIn('<a href="../progress/">suite Gantt</a>', files["plan/index.html"])
        self.assertIn('href="https://github.com/SKOHscripts/wip/blob/main/README.md#licence"', files["fr/story/index.html"])
        # The register: number, title, status and date of each decision.
        self.assertIn('<td>0001</td><td><a href="0001-first/">First decision</a></td><td>accepted</td>'
                      '<td>2026-12-04</td>', files["decisions/index.html"])
        # The steps of the plan and the progress table on the Progress page.
        self.assertIn("<td>Work the same way</td>", files["progress/index.html"])
        self.assertIn("<th>Partie</th><th>Avancement</th><th>Issues fermées</th>", files["fr/progress/index.html"])
        self.assertIn("Étape de la suite 1 · foundations</a></td><td class=\"progress-bar\">██░░░░░░░░ 25 %</td>"
                      "<td>1 / 4</td>", files["fr/progress/index.html"])
        self.assertIn("Kairos · 4.7.0</a></td><td class=\"progress-bar\">—</td><td>0 / 0</td>",
                      files["progress/index.html"])
        for name, text in files.items():
            if name.endswith(".html"):
                self.assertNotIn("<script", text, name)
                self.assertNotRegex(text, r'(src|href)="//', name)

    def test_markdown_subset(self):
        """portal R2: headings, paragraphs, nested lists, tables, emphasis, code and links render without loss."""
        text = ("# Title\n\nA *word*, a **strong** one, `code <x>` and a [link](https://example.org).\n"
                "A second line.\n\n- one\n  continued\n  - nested\n- two\n\n1. first\n2. second\n\n"
                "| A | B |\n|---|---|\n| `x \\| y` | [[wip]](https://example.org/wip) |\n\n```bash\na < b\n```\n\n"
                "> quoted\n")
        out = make_portal.markdown(text)
        self.assertIn('<h1 id="title">Title</h1>', out)
        self.assertIn("<p>A <em>word</em>, a <strong>strong</strong> one, <code>code &lt;x&gt;</code> and a "
                      '<a href="https://example.org">link</a>. A second line.</p>', out)
        self.assertIn("<ul>\n<li>one continued<ul>\n<li>nested</li>\n</ul></li>\n<li>two</li>\n</ul>",
                      out.replace("continued\n<ul>", "continued<ul>"))
        self.assertIn("<ol>\n<li>first</li>\n<li>second</li>\n</ol>", out)
        self.assertIn('<td><code>x | y</code></td><td><a href="https://example.org/wip">[wip]</a></td>', out)
        self.assertIn('<pre><code class="language-bash">a &lt; b</code></pre>', out)
        self.assertIn("<blockquote>\n<p>quoted</p>\n</blockquote>", out)

    def test_gantt_html(self):
        """portal R4: each issue in its wave, grouped by section, decisions marked, linked to GitHub."""
        html_text = make_portal.gantt_html(SNAPSHOT, "en")
        self.assertIn('<tr class="section"><th scope="rowgroup" colspan="3">wip · step 1 foundations</th></tr>',
                      html_text)
        row = re.search(r"<tr><th scope=\"row\"><a href=\"https://github.com/SKOHscripts/wip/issues/20\">wip#20</a>"
                        r" Issue 20</th>(.*?)</tr>", html_text)
        self.assertEqual(re.findall(r"<td[^>]*>", row.group(1)), ["<td>", '<td class="bar">'])
        self.assertIn('<tr class="decision"><th scope="row"><a href="https://github.com/SKOHscripts/wip/issues/13">'
                      "wip#13</a> Decision: a &lt;format&gt;", html_text)
        self.assertLess(html_text.index("step 1 foundations"), html_text.index("step 3 portal"))
        self.assertIn("Aucun travail ouvert.", make_portal.gantt_html({"issues": []}, "fr"))

    def test_check_reports_errors(self):
        """portal R5: a missing French page, a broken link, an unknown placeholder and a bad status are reported."""
        with tempfile.TemporaryDirectory() as tmp:
            root = fixture(tmp)
            self.assertEqual(make_portal.main(["--check"], root=root, snapshot=SNAPSHOT), 0)
            (root / "portal" / "fr" / "story.md").unlink()
            (root / "portal" / "en" / "story.md").write_text("# Story\n\n[gone](nowhere.md) {{chart}}\n",
                                                            encoding="utf-8")
            (root / "docs" / "decisions" / "0002-bad.md").write_text("# Bad\n\nAccepted.\n", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(make_portal.main(["--check"], root=root, snapshot=SNAPSHOT), 1)
            self.assertIn("portal/fr/story.md: missing", err.getvalue())
            self.assertIn("portal/en/story.md: broken link nowhere.md", err.getvalue())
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
