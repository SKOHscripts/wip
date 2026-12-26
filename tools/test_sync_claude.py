"""Tests of tools/sync_claude.py and of the shared Claude Code files (docs/spec/shared-skills.md)."""
import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

import sync_claude

WIP = Path(__file__).resolve().parent.parent
COMMIT = WIP / ".claude" / "skills" / "commit" / "SKILL.md"
SPEC = WIP / ".claude" / "skills" / "spec"
SUITE = WIP / ".claude" / "suite.md"
MONTE_CARLO = WIP / ".claude" / "skills" / "monte-carlo" / "SKILL.md"


def run(argv: list[str], source: Path) -> tuple[int, str]:
    """Run main() and return its exit code and its standard output."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = sync_claude.main(argv, source=source)
    return code, out.getvalue()


class SyncClaudeTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.source = base / "wip"
        self.skills = self.source / ".claude" / "skills"
        (self.skills / "commit" / "references").mkdir(parents=True)
        (self.skills / "commit" / "SKILL.md").write_text("---\nname: commit\n---\nShared.\n", encoding="utf-8")
        (self.skills / "commit" / "references" / "types.md").write_text("feat, fix\n", encoding="utf-8")
        (self.skills / "notes").mkdir()  # no SKILL.md: not a skill
        (self.source / ".claude" / "suite.md").write_text("# Rules of the suite\n", encoding="utf-8")
        (self.source / ".claude" / "settings.json").write_text("{}\n", encoding="utf-8")  # not shared
        self.root = base / "tool"
        self.root.mkdir()

    def copy(self) -> tuple[int, str]:
        return run(["--into", str(self.root)], self.source)

    def check(self) -> tuple[int, str]:
        return run(["--check", "--into", str(self.root)], self.source)

    def test_copy_is_identical(self):
        """shared-skills R1, R5: the copy holds the same files with the same bytes, and only the shared ones."""
        code, out = self.copy()
        self.assertEqual(code, 0)
        copy = self.root / ".claude"
        self.assertEqual(sorted(p.name for p in copy.iterdir()), ["skills", "suite.md"])
        self.assertEqual(sorted(p.name for p in (copy / "skills").iterdir()), ["commit"])
        for name in ("SKILL.md", "references/types.md"):
            self.assertEqual((copy / "skills" / "commit" / name).read_bytes(),
                             (self.skills / "commit" / name).read_bytes())
        self.assertIn("claude: 1 shared skill(s), the suite rules and the templates, 3 file(s) written, 0 deleted", out)

    def test_copy_deletes_extra_files(self):
        """shared-skills R5: over a stale copy, a changed file is rewritten and a file wip lacks is deleted."""
        old = self.root / ".claude" / "skills" / "commit"
        (old / "old").mkdir(parents=True)
        (old / "SKILL.md").write_text("Local edit.\n", encoding="utf-8")
        (old / "old" / "gone.md").write_text("Removed in wip.\n", encoding="utf-8")
        code, out = self.copy()
        self.assertEqual(code, 0)
        self.assertEqual((old / "SKILL.md").read_text(encoding="utf-8"), "---\nname: commit\n---\nShared.\n")
        self.assertFalse((old / "old").exists())
        self.assertIn("delete .claude/skills/commit/old/gone.md", out)
        self.assertEqual(self.check()[0], 0)

    def test_copy_keeps_local_skills(self):
        """shared-skills R5: a skill or a file of the tool that wip does not share is left untouched."""
        local = self.root / ".claude" / "skills" / "tool-spec" / "SKILL.md"
        local.parent.mkdir(parents=True)
        local.write_text("Local skill.\n", encoding="utf-8")
        settings = self.root / ".claude" / "settings.json"
        settings.write_text('{"local": true}\n', encoding="utf-8")
        self.copy()
        self.assertEqual(local.read_text(encoding="utf-8"), "Local skill.\n")
        self.assertEqual(settings.read_text(encoding="utf-8"), '{"local": true}\n')
        self.assertEqual(self.check()[0], 0)

    def test_second_copy_writes_nothing(self):
        """shared-skills R5: the copy is deterministic; a second run writes nothing."""
        self.copy()
        code, out = self.copy()
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "claude: 1 shared skill(s), the suite rules and the templates, 0 file(s) written, 0 deleted")

    def test_check_passes_on_identical_copy(self):
        """shared-skills R6: no difference, exit 0 with the summary line."""
        self.copy()
        self.assertEqual(self.check(),
                         (0, "claude check: 1 shared skill(s), the suite rules and the templates, 0 difference(s)\n"))

    def test_check_reports_each_difference(self):
        """shared-skills R6: a modified, a missing and an extra file are each listed, nothing is written, exit 1."""
        self.copy()
        copy = self.root / ".claude" / "skills" / "commit"
        (copy / "SKILL.md").write_text("Edited in place.\n", encoding="utf-8")
        (copy / "references" / "types.md").unlink()
        (copy / "extra.md").write_text("Not in wip.\n", encoding="utf-8")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines(), [
            "differs .claude/skills/commit/SKILL.md",
            "extra .claude/skills/commit/extra.md",
            "missing .claude/skills/commit/references/types.md",
            "claude check: 1 shared skill(s), the suite rules and the templates, 3 difference(s)",
        ])
        self.assertEqual((copy / "SKILL.md").read_text(encoding="utf-8"), "Edited in place.\n")

    def test_suite_rules_are_copied_and_checked(self):
        """shared-skills R15: the suite rules are copied next to the skills; a missing or edited copy is reported."""
        self.assertEqual(self.check()[1].splitlines()[-2], "missing .claude/suite.md")
        self.copy()
        rules = self.root / ".claude" / "suite.md"
        self.assertEqual(rules.read_text(encoding="utf-8"), "# Rules of the suite\n")
        rules.write_text("# Edited in place\n", encoding="utf-8")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("differs .claude/suite.md", out)

    def test_templates_are_copied_and_checked(self):
        """templates R4, R5: the PR template and each form of wip are copied and checked; a form of the tool that wip
        does not have is left untouched and not reported."""
        github = self.source / ".github"
        (github / "ISSUE_TEMPLATE").mkdir(parents=True)
        (github / "pull_request_template.md").write_text("## Summary\n", encoding="utf-8")
        (github / "ISSUE_TEMPLATE" / "bug_report.yml").write_text("name: Bug report\n", encoding="utf-8")
        local = self.root / ".github" / "ISSUE_TEMPLATE" / "feedback.yml"
        local.parent.mkdir(parents=True)
        local.write_text("name: Feedback\n", encoding="utf-8")
        self.assertEqual(self.check()[1].splitlines()[-3:-1], ["missing .github/ISSUE_TEMPLATE/bug_report.yml",
                                                                "missing .github/pull_request_template.md"])
        self.copy()
        self.assertEqual((self.root / ".github" / "pull_request_template.md").read_text(encoding="utf-8"),
                         "## Summary\n")
        self.assertEqual(local.read_text(encoding="utf-8"), "name: Feedback\n")
        self.assertEqual(self.check()[0], 0)
        (self.root / ".github" / "ISSUE_TEMPLATE" / "bug_report.yml").write_text("Edited.\n", encoding="utf-8")
        self.assertEqual(self.check(), (1, "differs .github/ISSUE_TEMPLATE/bug_report.yml\n"
                                           "claude check: 1 shared skill(s), the suite rules and the templates, "
                                           "1 difference(s)\n"))

    def test_missing_root_exits_2(self):
        """shared-skills R7: a root that is not a directory stops the command before anything is written."""
        missing = self.root / "nowhere"
        self.assertEqual(run(["--into", str(missing)], self.source)[0], 2)
        self.assertEqual(run(["--check", "--into", str(missing)], self.source)[0], 2)
        self.assertFalse(missing.exists())

    def test_source_is_own_checkout(self):
        """shared-skills R8: the source is the wip checkout holding the script, so checking wip against
        itself finds nothing."""
        self.assertEqual(sync_claude.SOURCE, WIP)
        self.assertIn("commit", sync_claude.shared_skills(sync_claude.SOURCE))
        self.assertIn(Path(".claude/suite.md"), sync_claude.shared_files(sync_claude.SOURCE))
        self.assertEqual(run(["--check", "--into", str(WIP)], sync_claude.SOURCE)[0], 0)


class CommitSkillTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = COMMIT.read_text(encoding="utf-8")

    def test_states_common_rules(self):
        """shared-skills R2: the shared commit skill states each rule common to the suite."""
        for rule in ("Commit messages are in English", "[#<number>]", "Imperative mood", "72 char limit",
                     "One logical change per commit", "git update-index --cacheinfo", "No AI attribution",
                     "No emojis", "No secrets", "SKOHscripts/<repository>#n"):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.text)

    def test_names_no_tool(self):
        """shared-skills R3: the skill names no single tool and sends to the repository's CLAUDE.md."""
        self.assertIsNone(re.search(r"(?i)hermes|kairos", self.text))
        self.assertIn("CLAUDE.md", self.text)
        self.assertRegex(self.text, r"(?s)scopes.*CLAUDE\.md.*git log")

    def test_says_where_it_is_maintained(self):
        """shared-skills R4: the skill says it is maintained in wip and that a copy is never edited in place."""
        self.assertIn("maintained in SKOHscripts/wip", self.text)
        self.assertIn("Never edit a copy in\nplace", self.text)


class SpecSkillTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = (SPEC / "SKILL.md").read_text(encoding="utf-8")
        cls.template = (SPEC / "template.md").read_text(encoding="utf-8")

    def assertInOrder(self, text: str, parts: list[str]) -> None:
        """Each part appears in `text`, after the previous one."""
        position = -1
        for part in parts:
            found = text.find(part, position + 1)
            self.assertGreater(found, position, f"{part!r} missing or out of order")
            position = found

    def test_states_steps_in_order(self):
        """shared-skills R9: the spec skill states the steps of the workflow, in order."""
        self.assertInOrder(self.text, ["## 0. Search before designing", "## 1. Frame the need with the user",
                                       "recommended answer", "## 2. Write the spec", "### Self-review",
                                       "## 3. Get approval", "## 4. Implement", "tests named in the success criteria first",
                                       "## 5. Trace in the spec", "## 6. User documentation: only for a feature"])

    def test_says_where_it_is_maintained(self):
        """shared-skills R9: the spec skill is shared, maintained in wip, never edited in a copy."""
        self.assertIn("maintained in SKOHscripts/wip", self.text)
        self.assertIn("Never edit a copy in\nplace", self.text)

    def test_template_sections_in_order(self):
        """shared-skills R10: the template holds the business need then the technical solution, sections in order."""
        self.assertIn("`template.md`", self.text)
        self.assertInOrder(self.template, [
            "## 1. Business need", "### Problem and goal", "### Users and roles", "### Requirements",
            "### Business rules and data", "### Errors and edge cases", "### Non-functional requirements",
            "### Success criteria", "### Out of scope / deferred", "## 2. Technical solution", "### Design",
            "### Data model and migrations", "### Interfaces", "### Traceability", "### Decisions and pitfalls",
            "### Open questions", "### Impacts on existing specs"])

    def test_names_no_tool(self):
        """shared-skills R11: neither the skill nor the template names a tool; CLAUDE.md wins."""
        for text in (self.text, self.template):
            self.assertIsNone(re.search(r"(?i)hermes|kairos", text))
        self.assertIn("`CLAUDE.md`, which always wins over this skill", self.text)
        for topic in ("locate code", "test paths", "cites its requirement", "checks", "user documentation",
                      "older spec format"):
            with self.subTest(topic=topic):
                self.assertIn(topic, self.text)

    def test_states_suite_rules(self):
        """shared-skills R12, R13, R14: approval before code, tests citing their requirement, older formats rewritten."""
        # Line breaks of the Markdown source do not matter: compare on single spaces.
        flat = " ".join(self.text.split())
        self.assertIn("**wait for approval** before writing production code", flat)
        self.assertIn("A new spec cannot.", flat)
        self.assertIn("starts its doc comment with the spec's domain and the requirement (`sync R3: …`)", flat)
        self.assertIn("it is **rewritten whole** in this format, in English, in the same pull request", flat)


class MonteCarloSkillTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = MONTE_CARLO.read_text(encoding="utf-8")

    def test_states_common_method(self):
        """shared-skills R19: the Monte Carlo skill states the common method and says where it is maintained."""
        self.assertIn("maintained in SKOHscripts/wip", self.text)
        self.assertIn("Never edit a copy in\nplace", self.text)
        for rule in ("`kotlin.random.Random(seed)`", "Common random numbers", "SplitMix64", "One scheduling engine",
                     "P50 · P85", "`ceil(p × n)`", "zero weeks included", "beyond horizon", "Fixed seed everywhere",
                     "√(p(1−p)/n)", "Measure before optimising", "never by hue alone"):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.text)

    def test_names_no_tool(self):
        """shared-skills R20: the skill names no single tool and sends what is local to CLAUDE.md and the spec."""
        self.assertIsNone(re.search(r"(?i)hermes|kairos", self.text))
        self.assertRegex(self.text, r"(?s)`CLAUDE\.md`.*forecasting spec.*always win over")


class SuiteRulesTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.text = SUITE.read_text(encoding="utf-8")
        cls.flat = " ".join(cls.text.split())

    def test_states_shared_rules(self):
        """shared-skills R16: the suite rules hold each rule the three repositories share."""
        for heading in ("## The suite", "## The four steps", "## Traceability", "## Language",
                        "## Public repositories", "## Commits and pull requests", "## Planning",
                        "## Questions to the owner", "## Licence"):
            with self.subTest(heading=heading):
                self.assertIn(heading, self.text)
        for rule in ("Specify first.", "exhaustive and bijective", "Never re-decide", "Never commit customer",
                     "Every change reaches `main` through a pull request",
                     "Changelogs are written by Release Please", "Every action is an issue",
                     "https://github.com/SKOHscripts/dotfiles/issues/76", "Affero General Public License"):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.flat)

    def test_asks_for_suggestions(self):
        """shared-skills R21: the suite rules ask for figures and suggestions, few, and decided by the owner."""
        self.assertIn("## Seeing what the owner does not see", self.text)
        for rule in ("show the person who steers what they do not see", "on one tracker or on several",
                     "beat a simple count", "as you go and without being asked",
                     "the fact with its figure and its source, what it changes, what to do, and what it costs or risks",
                     "three at most in an answer", "never carried out before their agreement"):
            with self.subTest(rule=rule):
                self.assertIn(rule, self.flat)

    def test_local_rules_win(self):
        """shared-skills R17: the suite rules say that a repository's CLAUDE.md wins, and where they are maintained."""
        self.assertIn("When the repository's `CLAUDE.md` says otherwise, it wins.", self.flat)
        self.assertIn("maintained in SKOHscripts/wip", self.flat)
        self.assertIn("Never edit a copy in place", self.flat)

    def test_wip_imports_the_rules(self):
        """shared-skills R18: wip's CLAUDE.md imports the suite rules on a line of its own and does not repeat them."""
        claude = (WIP / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertIn("\n@.claude/suite.md\n", claude)
        for repeated in ("dotfiles/issues/76", "Never commit customer", "Every action is an issue"):
            with self.subTest(repeated=repeated):
                self.assertNotIn(repeated, claude)


if __name__ == "__main__":
    unittest.main()
