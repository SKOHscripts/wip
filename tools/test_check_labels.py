"""Tests of tools/check_labels.py."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_labels

GOOD = {"name": "bug", "color": "d73a4a", "description": "Something isn't working"}


class ProblemsTest(unittest.TestCase):

    def test_repository_file_is_valid(self):
        """The labels file of the repository has no problem."""
        path = Path(__file__).resolve().parent.parent / ".github" / "labels.json"
        self.assertEqual(check_labels.problems(json.loads(path.read_text(encoding="utf-8"))), [])

    def test_empty_or_not_a_list(self):
        """An empty file or an object is refused."""
        self.assertTrue(check_labels.problems([]))
        self.assertTrue(check_labels.problems({"name": "bug"}))

    def test_duplicate_name_ignores_case(self):
        """Two labels whose names differ only by case are a duplicate, as on GitHub."""
        found = check_labels.problems([GOOD, dict(GOOD, name="BUG")])
        self.assertEqual(len(found), 1)
        self.assertIn("duplicate", found[0])

    def test_bad_fields(self):
        """Wrong keys, colour, name and description lengths are each reported."""
        self.assertTrue(check_labels.problems([dict(GOOD, extra=1)]))
        self.assertTrue(check_labels.problems([dict(GOOD, color="#d73a4a")]))
        self.assertTrue(check_labels.problems([dict(GOOD, color="D73A4A")]))
        self.assertTrue(check_labels.problems([dict(GOOD, name=" ")]))
        self.assertTrue(check_labels.problems([dict(GOOD, description="x" * 101)]))

    def test_main_exit_code(self):
        """main() returns 1 on an unreadable or invalid file, 0 on a valid one."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "labels.json"
            path.write_text(json.dumps([GOOD]), encoding="utf-8")
            with mock.patch("sys.argv", ["check_labels.py", str(path)]), mock.patch("builtins.print"):
                self.assertEqual(check_labels.main(), 0)
                path.write_text("[", encoding="utf-8")
                self.assertEqual(check_labels.main(), 1)


if __name__ == "__main__":
    unittest.main()
