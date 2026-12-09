"""Tests of tools/sync_skills.py and of the shared commit skill (docs/spec/shared-skills.md)."""
import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

import sync_skills

WIP = Path(__file__).resolve().parent.parent
COMMIT = WIP / ".claude" / "skills" / "commit" / "SKILL.md"


def run(argv: list[str], source: Path) -> tuple[int, str]:
    """Run main() and return its exit code and its standard output."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = sync_skills.main(argv, source=source)
    return code, out.getvalue()


class SyncSkillsTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.source = base / "wip" / ".claude" / "skills"
        (self.source / "commit" / "references").mkdir(parents=True)
        (self.source / "commit" / "SKILL.md").write_text("---\nname: commit\n---\nShared.\n", encoding="utf-8")
        (self.source / "commit" / "references" / "types.md").write_text("feat, fix\n", encoding="utf-8")
        (self.source / "notes").mkdir()  # no SKILL.md: not a skill
        self.root = base / "tool"
        self.root.mkdir()

    def copy(self) -> tuple[int, str]:
        return run(["--into", str(self.root)], self.source)

    def check(self) -> tuple[int, str]:
        return run(["--check", "--into", str(self.root)], self.source)

    def test_copy_is_identical(self):
        """shared-skills R1, R5: the copy holds the same files with the same bytes, and only the shared skills."""
        code, out = self.copy()
        self.assertEqual(code, 0)
        copy = self.root / ".claude" / "skills"
        self.assertEqual(sorted(p.name for p in copy.iterdir()), ["commit"])
        for name in ("SKILL.md", "references/types.md"):
            self.assertEqual((copy / "commit" / name).read_bytes(), (self.source / "commit" / name).read_bytes())
        self.assertIn("skills: 1 shared skill(s), 2 file(s) written, 0 deleted", out)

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
        """shared-skills R5: a skill of the tool that wip does not share is left untouched."""
        local = self.root / ".claude" / "skills" / "tool-spec" / "SKILL.md"
        local.parent.mkdir(parents=True)
        local.write_text("Local skill.\n", encoding="utf-8")
        self.copy()
        self.assertEqual(local.read_text(encoding="utf-8"), "Local skill.\n")
        self.assertEqual(self.check()[0], 0)

    def test_second_copy_writes_nothing(self):
        """shared-skills R5: the copy is deterministic; a second run writes nothing."""
        self.copy()
        code, out = self.copy()
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "skills: 1 shared skill(s), 0 file(s) written, 0 deleted")

    def test_check_passes_on_identical_copy(self):
        """shared-skills R6: no difference, exit 0 with the summary line."""
        self.copy()
        self.assertEqual(self.check(), (0, "skills check: 1 shared skill(s), 0 difference(s)\n"))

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
            "skills check: 1 shared skill(s), 3 difference(s)",
        ])
        self.assertEqual((copy / "SKILL.md").read_text(encoding="utf-8"), "Edited in place.\n")

    def test_missing_root_exits_2(self):
        """shared-skills R7: a root that is not a directory stops the command before anything is written."""
        missing = self.root / "nowhere"
        self.assertEqual(run(["--into", str(missing)], self.source)[0], 2)
        self.assertEqual(run(["--check", "--into", str(missing)], self.source)[0], 2)
        self.assertFalse(missing.exists())

    def test_source_is_own_checkout(self):
        """shared-skills R8: the source is the .claude/skills/ of the wip checkout holding the script, so checking wip
        against itself finds nothing."""
        self.assertEqual(sync_skills.SOURCE, WIP / ".claude" / "skills")
        self.assertIn("commit", sync_skills.shared_skills(sync_skills.SOURCE))
        self.assertEqual(run(["--check", "--into", str(WIP)], sync_skills.SOURCE)[0], 0)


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


if __name__ == "__main__":
    unittest.main()
