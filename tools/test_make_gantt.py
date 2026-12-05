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


README_TEXT = f"# [wip]\n\n## Progress\n\n{make_gantt.README_START}\nold\n{make_gantt.README_END}\n\n## Licence\n"


def files(tmp, snap):
    """Snapshot, chart and README paths in `tmp`, with the snapshot written and a README holding the markers."""
    paths = Path(tmp, "issues.json"), Path(tmp, "gantt.md"), Path(tmp, "README.md")
    paths[0].write_text(json.dumps(snap), encoding="utf-8")
    paths[2].write_text(README_TEXT, encoding="utf-8")
    return dict(snapshot_path=paths[0], chart_path=paths[1], readme_path=paths[2])


def fake_api(issues_by_repo, blockers, epics=(), milestones=None):
    """A stand-in for `gh api`: pages of issues per repository, blockers per `repo#number`, epics and milestones."""

    def api(path):
        parts = path.split("?")[0].split("/")
        repo = parts[2]
        if "labels=epic" in path:
            return list(epics)
        if parts[-1] == "milestones":
            return (milestones or {}).get(repo, [])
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


    def test_progress_is_fetched(self):
        """gantt R10: steps from the epics' sub-issues, HERMES phases in any state, open Kairos versions only."""
        epic = {"number": 2, "labels": [{"name": "epic"}, {"name": "suite: 1 foundations"}],
                "sub_issues_summary": {"completed": 3, "total": 14}}
        stray = {"number": 9, "labels": [{"name": "epic"}], "sub_issues_summary": {"completed": 0, "total": 1}}
        milestone = lambda n, title, state, closed, opened: {"number": n, "title": title, "state": state,
                                                            "closed_issues": closed, "open_issues": opened}
        api = fake_api({}, {}, epics=[epic, stray], milestones={
            "hermes": [milestone(2, "Phase 1 - Inventory", "open", 0, 16),
                       milestone(1, "Phase 0 - Framing", "closed", 7, 0)],
            "Kairos": [milestone(17, "4.7.0", "open", 1, 1), milestone(15, "4.6.0", "closed", 6, 0),
                       milestone(3, "Backlog", "open", 5, 13)]})
        progress = make_gantt.fetch(api)["progress"]
        self.assertEqual(progress["steps"], [{"step": 1, "name": "foundations", "number": 2, "done": 3, "total": 14}])
        self.assertEqual([(m["repo"], m["title"], m["done"], m["total"]) for m in progress["milestones"]],
                         [("hermes", "Phase 0 - Framing", 7, 7), ("hermes", "Phase 1 - Inventory", 0, 16),
                          ("Kairos", "4.7.0", 1, 2)])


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
            paths = files(tmp, snapshot(issue("wip", 1, blocked_by=["wip#2"]), issue("wip", 2, blocked_by=["wip#1"])))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                status = make_gantt.main([], **paths)
            self.assertEqual(status, 1)
            self.assertIn("wip#1 -> wip#2 -> wip#1", err.getvalue())
            self.assertFalse(paths["chart_path"].exists())
            self.assertEqual(paths["readme_path"].read_text(encoding="utf-8"), README_TEXT)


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
            paths = files(tmp, snapshot(*chain))
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(make_gantt.main([], **paths), 1)
            self.assertIn("61 waves", err.getvalue())
            self.assertFalse(paths["chart_path"].exists())

    def test_empty_snapshot(self):
        """gantt R6: no open work gives a sentence and no chart."""
        text = make_gantt.render(snapshot(), make_gantt.schedule(snapshot()))
        self.assertIn("There is no open work.", text)
        self.assertNotIn("mermaid", text)

    def test_check_detects_stale_chart(self):
        """gantt R9: --check passes on a fresh chart and README, and fails when either is stale."""
        for edited in ("chart_path", "readme_path"):
            with tempfile.TemporaryDirectory() as tmp:
                paths = files(tmp, snapshot(issue("wip", 1)))
                self.assertEqual(make_gantt.main([], **paths), 0)
                self.assertEqual(make_gantt.main(["--check"], **paths), 0)
                text = paths[edited].read_text(encoding="utf-8")
                # Inside the generated part: for the README, right after its start marker.
                text = text.replace(make_gantt.README_START, make_gantt.README_START + "\nedited") \
                    if edited == "readme_path" else text + "edited\n"
                paths[edited].write_text(text, encoding="utf-8")
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    self.assertEqual(make_gantt.main(["--check"], **paths), 1)
                self.assertIn(str(paths[edited]), err.getvalue())

    def test_progress_table(self):
        """gantt R10: bars and percentages rounded down, links to the epics and milestones, 0 / 0 shown as a dash."""
        snap = snapshot()
        snap["progress"] = {
            "steps": [{"step": 1, "name": "foundations", "number": 2, "done": 3, "total": 14}],
            "milestones": [{"repo": "hermes", "number": 8, "title": "Phase 7 - Second provider", "done": 0, "total": 0},
                           {"repo": "Kairos", "number": 17, "title": "4.7.0", "done": 2, "total": 2}]}
        lines = make_gantt.render_progress(snap)
        self.assertEqual(lines[2], "| [Suite step 1 · foundations](https://github.com/SKOHscripts/wip/issues/2) "
                                   "| ██░░░░░░░░ 21 % | 3 / 14 |")
        self.assertEqual(lines[3], "| [HERMES · Phase 7 - Second provider](https://github.com/SKOHscripts/hermes/"
                                   "milestone/8) | — | 0 / 0 |")
        self.assertIn("██████████ 100 % | 2 / 2 |", lines[4])
        self.assertEqual(make_gantt.render_progress(snapshot()), [])

    def test_readme_section(self):
        """gantt R11: only the text between the markers changes, and rendering twice gives the same README."""
        snap = snapshot(issue("wip", 1, labels=["suite: 1 foundations"]))
        snap["progress"] = {"steps": [{"step": 1, "name": "foundations", "number": 2, "done": 0, "total": 1}],
                            "milestones": []}
        plan = make_gantt.schedule(snap)
        once = make_gantt.render_readme(README_TEXT, snap, plan)
        self.assertTrue(once.startswith("# [wip]\n\n## Progress\n\n" + make_gantt.README_START))
        self.assertTrue(once.endswith(make_gantt.README_END + "\n\n## Licence\n"))
        self.assertNotIn("old", once)
        self.assertIn("| [Suite step 1 · foundations]", once)
        self.assertIn("    wip№1 Issue 1 :wip_1,", once)
        self.assertIn("[docs/plan/gantt.md](docs/plan/gantt.md)", once)
        self.assertEqual(make_gantt.render_readme(once, snap, plan), once)

    def test_readme_without_markers(self):
        """gantt R11: a README without its markers exits with status 1 and nothing is written."""
        with tempfile.TemporaryDirectory() as tmp:
            paths = files(tmp, snapshot(issue("wip", 1)))
            paths["readme_path"].write_text("# [wip]\n", encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(make_gantt.main([], **paths), 1)
            self.assertIn("suite-progress:start", err.getvalue())
            self.assertFalse(paths["chart_path"].exists())

    def test_refresh_workflow(self):
        """gantt R12: the workflow runs every day and on demand, fetches, and commits to main only on change."""
        text = (make_gantt.ROOT / ".github" / "workflows" / "gantt.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"cron: \"\d+ \d+ \* \* \*\"")
        self.assertIn("workflow_dispatch:", text)
        self.assertIn("contents: write", text)
        self.assertIn("python3 tools/make_gantt.py --fetch", text)
        self.assertIn("git diff --quiet", text)
        self.assertIn("git add docs/plan/issues.json docs/plan/gantt.md README.md", text)

    def test_repository_chart_is_fresh(self):
        """gantt R9: the committed chart matches the committed snapshot."""
        self.assertEqual(make_gantt.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
