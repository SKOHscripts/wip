"""Tests of the issue forms and pull-request template shared by the suite (docs/spec/templates.md)."""
import re
import unittest
from pathlib import Path

WIP = Path(__file__).resolve().parent.parent
GITHUB = WIP / ".github"
FORMS = GITHUB / "ISSUE_TEMPLATE"
PR = GITHUB / "pull_request_template.md"
HEADER = "Shared by the [wip] suite: maintained in SKOHscripts/wip, never edited in a copy"


class TemplatesTest(unittest.TestCase):

    def test_forms_and_fields(self):
        """templates R1: three forms, bug, planned work and decision, each with its required fields and labels."""
        expected = {
            "bug_report.yml": ('labels: ["bug"]', ["summary", "steps", "expected", "actual", "version", "platform"]),
            "planned_work.yml": ("", ["context", "need", "done"]),
            "decision.yml": ('labels: ["decision"]', ["context", "options", "done"]),
        }
        self.assertEqual(sorted(p.name for p in FORMS.iterdir()), sorted(expected))
        for name, (labels, ids) in expected.items():
            with self.subTest(form=name):
                text = (FORMS / name).read_text(encoding="utf-8")
                self.assertIn(labels, text)
                found = re.findall(r"^    id: (\S+)", text, re.M)
                self.assertEqual([i for i in found if i in ids], ids)

    def test_pr_template_sections_in_order(self):
        """templates R2: the PR template holds the sections of the suite, in order, and sends checks to CLAUDE.md."""
        text = PR.read_text(encoding="utf-8")
        position = -1
        for part in ("## Summary", "Closes #", "## Added", "## Changed", "## Removed", "## Decisions",
                     "## Spec and documentation", "## Verification", "The checks listed in `CLAUDE.md` pass",
                     "## Commits", "no AI attribution", "## Notes for the reviewer"):
            found = text.find(part, position + 1)
            self.assertGreater(found, position, f"{part!r} missing or out of order")
            position = found

    def test_name_no_tool_and_say_where_maintained(self):
        """templates R3: no template names a tool, and each says it is maintained in wip."""
        for path in [PR, *FORMS.iterdir()]:
            with self.subTest(path=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIsNone(re.search(r"(?i)hermes|kairos", text))
                self.assertIn(HEADER, text)


if __name__ == "__main__":
    unittest.main()
