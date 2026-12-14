"""Tests of tools/apply_labels.py (docs/spec/labels.md)."""
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import apply_labels

LABEL = {"name": "bug", "color": "d73a4a", "description": "Something isn't working"}


class ApplyLabelsTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "labels.json"
        self.calls = []

    def run_main(self, labels, *argv, code=0):
        self.path.write_text(json.dumps(labels), encoding="utf-8")

        def fake(command):
            self.calls.append(command)
            return subprocess.CompletedProcess(command, code)

        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            result = apply_labels.main(["--repo", "o/r", *argv], path=self.path, run=fake)
        return result, out.getvalue()

    def test_upserts_each_label_and_never_deletes(self):
        """labels R2, R3: one create-or-update per label of the file, and no delete command."""
        code, out = self.run_main([LABEL])
        self.assertEqual(code, 0)
        self.assertEqual(self.calls, [["gh", "label", "create", "bug", "--repo", "o/r", "--color", "d73a4a",
                                       "--description", "Something isn't working", "--force"]])
        self.assertNotIn("delete", " ".join(sum(self.calls, [])))
        self.assertIn("labels: 1 label(s) applied to o/r, 0 failure(s)", out)

    def test_dry_run_runs_nothing(self):
        """labels R4: --dry-run prints the commands and runs none."""
        self.assertEqual(self.run_main([LABEL], "--dry-run")[0], 0)
        self.assertEqual(self.calls, [])

    def test_invalid_file_applies_nothing(self):
        """labels R5: an invalid labels file stops the command before any call."""
        self.assertEqual(self.run_main([{"name": "bug"}])[0], 1)
        self.assertEqual(self.calls, [])

    def test_failed_call_exits_1(self):
        """labels R5: a failed gh call is counted and the command exits with 1, after trying every label."""
        code, out = self.run_main([LABEL, {**LABEL, "name": "epic"}], code=1)
        self.assertEqual((code, len(self.calls)), (1, 2))
        self.assertIn("2 failure(s)", out)

    def test_source_is_own_checkout(self):
        """labels R1: the labels come from the .github/labels.json of the wip checkout holding the script."""
        self.assertEqual(apply_labels.LABELS, Path(__file__).resolve().parent.parent / ".github" / "labels.json")


if __name__ == "__main__":
    unittest.main()
