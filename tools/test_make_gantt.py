"""Tests of tools/make_gantt.py (spec: docs/spec/gantt.md)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import make_gantt


def issue(repo, number, labels=(), milestone=None, blocked_by=(), title=None):
    return {"repo": repo, "number": number, "title": title or f"Issue {number}", "labels": sorted(labels),
            "milestone": milestone, "blocked_by": list(blocked_by)}


def snapshot(*issues):
    return {"repositories": list(make_gantt.REPOSITORIES), "issues": list(issues)}


def waves(*issues):
    return make_gantt.schedule(snapshot(*issues))["waves"]


def fake_api(issues_by_repo, blockers):
    """A stand-in for `gh api`: pages of issues per repository, and blockers per `repo#number`."""

    def api(path):
        parts = path.split("?")[0].split("/")
        repo = parts[2]
        if path.endswith("per_page=100") and "dependencies" in path:
            return blockers.get(f"{repo}#{parts[4]}", [])
        page = int(path.rsplit("page=", 1)[1])
        return issues_by_repo.get(repo, []) if page == 1 else []

    return api


def api_issue(number, title, labels=(), milestone=None, pull=False):
    item = {"number": number, "title": title, "labels": [{"name": n} for n in labels],
            "milestone": {"title": milestone} if milestone else None}
    if pull:
        item["pull_request"] = {}
    return item


def api_blocker(repo, number, state="open"):
    return {"repository_url": f"https://api.github.com/repos/SKOHscripts/{repo}", "number": number, "state": state}


class FetchTest(unittest.TestCase):

    def test_snapshot_is_sorted_and_stable(self):
        """gantt R1: issues sorted by repository then number, pull requests and closed blockers left out, stable."""
        api = fake_api(
            {"Kairos": [api_issue(5, "K5", ["b", "a"], "4.7.0")],
             "wip": [api_issue(9, "W9"), api_issue(3, "W3"), api_issue(4, "PR", pull=True)]},
            {"wip#9": [api_blocker("wip", 3), api_blocker("hermes", 1, "closed")],
             "Kairos#5": [api_blocker("wip", 9), api_blocker("wip", 3)]})
        first, second = make_gantt.fetch(api), make_gantt.fetch(api)
        self.assertEqual(make_gantt.dump(first), make_gantt.dump(second))
        self.assertEqual([make_gantt.key(i) for i in first["issues"]], ["wip#3", "wip#9", "Kairos#5"])
        self.assertEqual(first["issues"][1]["blocked_by"], ["wip#3"])
        self.assertEqual(first["issues"][2]["blocked_by"], ["wip#3", "wip#9"])
        self.assertEqual(first["issues"][2]["labels"], ["a", "b"])
        self.assertEqual(first["issues"][2]["milestone"], "4.7.0")


class ScheduleTest(unittest.TestCase):

    def test_waves_follow_blockers(self):
        """gantt R2: a chain gets waves 1, 2, 3; a closed or unknown blocker leaves wave 1."""
        found = waves(issue("wip", 1), issue("wip", 2, blocked_by=["wip#1"]),
                      issue("hermes", 3, blocked_by=["wip#2"]), issue("Kairos", 4, blocked_by=["wip#99", "other#1"]))
        self.assertEqual(found, {"wip#1": 1, "wip#2": 2, "hermes#3": 3, "Kairos#4": 1})

    def test_milestones_are_ordered(self):
        """gantt R3: a phase comes after the previous non-empty phase; versions are ordered; Backlog is not."""
        found = waves(
            issue("hermes", 1, milestone="Phase 1 - Inventory"),
            issue("hermes", 2, milestone="Phase 1 - Inventory", blocked_by=["hermes#1"]),
            issue("hermes", 3, milestone="Phase 3 - Specifications"),
            issue("hermes", 4, milestone="Phase 10 - Later"),
            issue("Kairos", 5, milestone="4.10.0"),
            issue("Kairos", 6, milestone="4.9.0"),
            issue("Kairos", 7, milestone="Backlog"),
        )
        self.assertEqual(found["hermes#3"], 3)
        self.assertEqual(found["hermes#4"], 4)
        self.assertEqual(found["Kairos#6"], 1)
        self.assertEqual(found["Kairos#5"], 2)
        self.assertEqual(found["Kairos#7"], 1)

    def test_epics_are_not_rows(self):
        """gantt R4: an epic gets no wave, and blocking by an epic is ignored."""
        found = waves(issue("wip", 1, labels=["epic"]), issue("wip", 2, blocked_by=["wip#1"]))
        self.assertEqual(found, {"wip#2": 1})

    def test_deferred_issues_have_no_wave(self):
        """gantt R5: a deferred issue and the issues it blocks, directly or not, are held apart."""
        plan = make_gantt.schedule(snapshot(
            issue("wip", 1, labels=["deferred"]), issue("wip", 2, blocked_by=["wip#1"]),
            issue("wip", 3, blocked_by=["wip#2"]), issue("wip", 4)))
        self.assertEqual(plan["waves"], {"wip#4": 1})
        self.assertEqual(plan["deferred"], {"wip#1": ["deferred"], "wip#2": ["wip#1"], "wip#3": ["wip#2"]})

    def test_cycle_is_reported(self):
        """gantt R8: a cycle exits with status 1, names its issues and writes nothing."""
        with tempfile.TemporaryDirectory() as tmp:
            snap, chart = Path(tmp, "issues.json"), Path(tmp, "gantt.md")
            snap.write_text(json.dumps(snapshot(issue("wip", 1, blocked_by=["wip#2"]),
                                                issue("wip", 2, blocked_by=["wip#1"]))), encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                status = make_gantt.main([], snapshot_path=snap, chart_path=chart)
            self.assertEqual(status, 1)
            self.assertIn("wip#1 -> wip#2 -> wip#1", err.getvalue())
            self.assertFalse(chart.exists())


class RenderTest(unittest.TestCase):

    def test_render_markdown(self):
        """gantt R6, R7: sections in order, escaped rows, decisions highlighted, version markers, tables."""
        snap = snapshot(
            issue("wip", 13, labels=["decision", "suite: 1 foundations"], title="Decision: one format; or two"),
            issue("wip", 8, labels=["suite: 1 foundations"]),
            issue("wip", 20, labels=["suite: 3 portal"], blocked_by=["wip#8"]),
            issue("wip", 15, labels=["deferred", "suite: 1 foundations"]),
            issue("hermes", 4, milestone="Phase 0 - Framing"),
            issue("Kairos", 312, milestone="4.7.0", blocked_by=["wip#20"], title="A | B " + "x" * 80),
            issue("Kairos", 119, milestone="Backlog"),
        )
        text = make_gantt.render(snap, make_gantt.schedule(snap))
        sections = [line for line in text.splitlines() if line.startswith("    section")]
        self.assertEqual(sections, ["    section wip · step 1 foundations", "    section wip · step 3 portal",
                                    "    section HERMES · Phase 0 - Framing", "    section Kairos · 4.7.0",
                                    "    section Kairos · Backlog"])
        self.assertIn("    wip№13 Decision - one format, or two :crit, wip_13, 2000-01-01 00:00:01, 2000-01-01 00:00:02",
                      text)
        self.assertIn("    wip№8 Issue 8 :wip_8, 2000-01-01 00:00:01, 2000-01-01 00:00:02", text)
        self.assertIn("    Kairos 4.7.0 :milestone, release_4_7_0, 2000-01-01 00:00:04, 0s", text)
        self.assertIn("…", text)
        self.assertIn("## Wave 3", text)
        self.assertIn("| [Kairos#312](https://github.com/SKOHscripts/Kairos/issues/312) | A \\| B", text)
        self.assertIn("| [wip#15](https://github.com/SKOHscripts/wip/issues/15) | Issue 15 | wip · step 1 foundations "
                      "| deferred |", text)
        self.assertNotIn("wip_15", text)

    def test_too_many_waves(self):
        """gantt R6: more waves than the axis shows exits with status 1 and writes nothing."""
        chain = [issue("wip", n, blocked_by=[f"wip#{n - 1}"] if n > 1 else []) for n in range(1, 62)]
        with tempfile.TemporaryDirectory() as tmp:
            snap, chart = Path(tmp, "issues.json"), Path(tmp, "gantt.md")
            snap.write_text(json.dumps(snapshot(*chain)), encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(make_gantt.main([], snapshot_path=snap, chart_path=chart), 1)
            self.assertIn("61 waves", err.getvalue())
            self.assertFalse(chart.exists())

    def test_empty_snapshot(self):
        """gantt R6: no open work gives a sentence and no chart."""
        text = make_gantt.render(snapshot(), make_gantt.schedule(snapshot()))
        self.assertIn("There is no open work.", text)
        self.assertNotIn("mermaid", text)

    def test_check_detects_stale_chart(self):
        """gantt R9: --check passes on a fresh chart and fails on a stale one."""
        with tempfile.TemporaryDirectory() as tmp:
            snap, chart = Path(tmp, "issues.json"), Path(tmp, "gantt.md")
            snap.write_text(json.dumps(snapshot(issue("wip", 1))), encoding="utf-8")
            self.assertEqual(make_gantt.main([], snapshot_path=snap, chart_path=chart), 0)
            self.assertEqual(make_gantt.main(["--check"], snapshot_path=snap, chart_path=chart), 0)
            chart.write_text(chart.read_text(encoding="utf-8") + "edited\n", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(make_gantt.main(["--check"], snapshot_path=snap, chart_path=chart), 1)

    def test_repository_chart_is_fresh(self):
        """gantt R9: the committed chart matches the committed snapshot."""
        self.assertEqual(make_gantt.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
