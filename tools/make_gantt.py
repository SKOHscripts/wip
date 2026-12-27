#!/usr/bin/env python3
"""Order the open work of the three [wip] repositories in waves and render it as a Gantt chart.

Spec: docs/spec/gantt.md. The axis counts waves, not dates: wave 1 holds what can start now, and an issue sits in the
wave after its last blocker. Blockers are the "blocked by" links and the order of the milestones (HERMES phases,
Kairos versions).

It also renders the overall progress (share of closed issues per suite step, HERMES phase and open Kairos version)
into the chart page, which a daily workflow keeps up to date (.github/workflows/gantt.yml). The portal
(tools/make_portal.py) shows the same progress and schedule to users.

    python3 tools/make_gantt.py --fetch   # refresh docs/plan/issues.json from GitHub (gh), then regenerate
    python3 tools/make_gantt.py           # regenerate docs/plan/gantt.md from the snapshot
    python3 tools/make_gantt.py --check   # fail if the chart is stale (CI)
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

OWNER = "SKOHscripts"
REPOSITORIES = ("wip", "hermes", "Kairos")
DISPLAY = {"wip": "wip", "hermes": "HERMES", "Kairos": "Kairos"}
ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = ROOT / "docs" / "plan" / "issues.json"
CHART = ROOT / "docs" / "plan" / "gantt.md"
BAR = 10
TITLE_MAX = 60
PAGE = 100
# Mermaid has no dateless axis: wave n is second n of an arbitrary minute, shown by `%-S`, so 59 waves at most.
# `dateFormat X` (epoch seconds) was tried first: Mermaid ignores its start dates and draws every bar from 0.
MAX_WAVES = 59


class CycleError(Exception):
    """The blocking graph has a cycle; `issues` lists it in order, first issue repeated at the end."""

    def __init__(self, issues):
        super().__init__(" -> ".join(issues))
        self.issues = issues


class TooManyWaves(Exception):
    """More waves than the chart's axis can show (MAX_WAVES)."""


def key(issue):
    return f"{issue['repo']}#{issue['number']}"


def gh_api(path):
    """One `gh api` call, parsed. Raises subprocess.CalledProcessError when gh fails."""
    out = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True).stdout
    return json.loads(out)


def issues_of(api, repo, query):
    """The issues of a repository that a query keeps, page after page, pull requests excluded."""
    page = 1
    while True:
        batch = api(f"repos/{OWNER}/{repo}/issues?{query}&per_page={PAGE}&page={page}")
        yield from (item for item in batch if "pull_request" not in item)
        if len(batch) < PAGE:
            return
        page += 1


def fetch(api=gh_api):
    """R1: the open issues of the three repositories, pull requests excluded, with their open blockers, sorted."""
    issues = []
    for repo in REPOSITORIES:
        for item in issues_of(api, repo, "state=open"):
            blockers = api(f"repos/{OWNER}/{repo}/issues/{item['number']}/dependencies/blocked_by?per_page={PAGE}")
            issues.append({
                "repo": repo,
                "number": item["number"],
                "title": item["title"],
                "labels": sorted(label["name"] for label in item["labels"]),
                "milestone": (item.get("milestone") or {}).get("title"),
                "blocked_by": sorted(
                    (f"{b['repository_url'].rsplit('/', 1)[-1]}#{b['number']}"
                     for b in blockers if b.get("state") == "open"),
                    key=sort_key),
            })
    issues.sort(key=lambda i: (REPOSITORIES.index(i["repo"]), i["number"]))
    return {"repositories": list(REPOSITORIES), "issues": issues, "progress": fetch_progress(api)}


def fetch_progress(api=gh_api):
    """R10: done and total per suite step (the sub-issues of its epic), HERMES phase and open Kairos version."""
    steps = []
    for item in api(f"repos/{OWNER}/wip/issues?labels=epic&state=all&per_page={PAGE}"):
        labels = [label["name"] for label in item["labels"]]
        step = next((m for m in map(re.compile(r"suite: (\d+) (.+)").fullmatch, labels) if m), None)
        summary = item.get("sub_issues_summary") or {}
        if step and "pull_request" not in item:
            steps.append({"step": int(step.group(1)), "name": step.group(2), "number": item["number"],
                          "done": summary.get("completed", 0), "total": summary.get("total", 0)})
    milestones = []
    for repo, states in (("hermes", ("open", "closed")), ("Kairos", ("open",))):
        for item in api(f"repos/{OWNER}/{repo}/milestones?state=all&per_page={PAGE}"):
            if milestone_order(item["title"]) is None or item["state"] not in states:
                continue
            # The counters of a milestone stay wrong after an issue has moved: its issues are counted.
            counted = [i["state"] for i in issues_of(api, repo, f"milestone={item['number']}&state=all")]
            milestones.append({"repo": repo, "number": item["number"], "title": item["title"],
                               "done": counted.count("closed"), "total": len(counted)})
    steps.sort(key=lambda s: (s["step"], s["number"]))
    milestones.sort(key=lambda m: (REPOSITORIES.index(m["repo"]), milestone_order(m["title"])))
    return {"steps": steps, "milestones": milestones}


def sort_key(k):
    repo, number = k.split("#")
    return (REPOSITORIES.index(repo) if repo in REPOSITORIES else len(REPOSITORIES), repo, int(number))


def milestone_order(title):
    """R3: the sort key of an ordered milestone (`Phase N - …` or `X.Y.Z`), None for `Backlog` and the rest."""
    if not title:
        return None
    phase = re.match(r"Phase (\d+)\b", title)
    if phase:
        return (int(phase.group(1)),)
    version = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", title)
    if version:
        return tuple(int(part) for part in version.groups())
    return None


def schedule(snapshot):
    """R2 to R5, R8: waves of the scheduled issues, and the deferred issues with what holds them.

    Returns {"waves": {key: wave}, "deferred": {key: [holders]}, "blockers": {key: [link blockers]}}.
    """
    issues = {key(i): i for i in snapshot["issues"]}
    rows = {k: i for k, i in issues.items() if "epic" not in i["labels"]}
    links = {k: [b for b in i["blocked_by"] if b in rows] for k, i in rows.items()}

    # R5: deferred issues, and those that wait on one through links (fixpoint, safe on cycles).
    deferred = {k: ["deferred"] for k, i in rows.items() if "deferred" in i["labels"]}
    changed = True
    while changed:
        changed = False
        for k in rows:
            if k in deferred:
                continue
            held = [b for b in links[k] if b in deferred]
            if held:
                deferred[k] = held
                changed = True
    scheduled = [k for k in rows if k not in deferred]

    # R3: each ordered milestone comes after the nearest earlier one that has a scheduled issue.
    blockers = {k: set(links[k]) for k in scheduled}
    for repo in REPOSITORIES:
        groups = {}
        for k in scheduled:
            order = milestone_order(rows[k]["milestone"])
            if rows[k]["repo"] == repo and order is not None:
                groups.setdefault(order, []).append(k)
        ordered = sorted(groups)
        for earlier, later in zip(ordered, ordered[1:]):
            for k in groups[later]:
                blockers[k].update(groups[earlier])

    # R2, R8: longest path from the issues nothing blocks, by depth-first search with cycle detection.
    waves, path = {}, []

    def wave(k):
        if k in waves:
            return waves[k]
        if k in path:
            raise CycleError(path[path.index(k):] + [k])
        path.append(k)
        waves[k] = 1 + max((wave(b) for b in sorted(blockers[k], key=sort_key)), default=0)
        path.pop()
        return waves[k]

    for k in sorted(scheduled, key=sort_key):
        wave(k)
    return {"waves": waves, "deferred": deferred, "blockers": {k: links[k] for k in rows}}


def group_of(issue):
    """R6: the section of an issue, and its sort key among the sections."""
    repo, name = issue["repo"], DISPLAY.get(issue["repo"], issue["repo"])
    rank = REPOSITORIES.index(repo) if repo in REPOSITORIES else len(REPOSITORIES)
    if repo == "wip":
        for label in issue["labels"]:
            step = re.fullmatch(r"suite: (\d+) (.+)", label)
            if step:
                return f"{name} · step {step.group(1)} {step.group(2)}", (rank, 0, (int(step.group(1)),), "")
        return f"{name} · outside the steps", (rank, 2, (), "")
    milestone = issue["milestone"]
    order = milestone_order(milestone)
    if order is not None:
        return f"{name} · {milestone}", (rank, 0, order, "")
    if milestone:
        return f"{name} · {milestone}", (rank, 1, (), milestone)
    return f"{name} · no milestone", (rank, 2, (), "")


def chart_text(text):
    """Mermaid reads `:` as its data separator, `;` as a line end and `#` as an entity start: replace them."""
    return text.replace(":", " -").replace(";", ",").replace("#", "№").strip()


def short(title):
    return title if len(title) <= TITLE_MAX else title[:TITLE_MAX - 1].rstrip() + "…"


def at(second):
    return f"2000-01-01 00:00:{second:02d}"


def link(k):
    repo, number = k.split("#")
    return f"[{k}](https://github.com/{OWNER}/{repo}/issues/{number})"


def cell(text):
    return text.replace("|", "\\|")


def bar(done, total):
    """R10: a text progress bar, a percentage rounded down (100 % only when all is done) and the counts."""
    if not total:
        return "—", "0 / 0"
    filled = done * BAR // total
    return f"{'█' * filled}{'░' * (BAR - filled)} {done * 100 // total} %", f"{done} / {total}"


def render_progress(snapshot):
    """R10: the progress table, empty when the snapshot has no progress data."""
    progress = snapshot.get("progress") or {}
    rows = []
    for s in progress.get("steps", []):
        rows.append((f"[Suite step {s['step']} · {s['name']}](https://github.com/{OWNER}/wip/issues/{s['number']})",
                     *bar(s["done"], s["total"])))
    for m in progress.get("milestones", []):
        name = DISPLAY.get(m["repo"], m["repo"])
        rows.append((f"[{name} · {m['title']}](https://github.com/{OWNER}/{m['repo']}/milestone/{m['number']})",
                     *bar(m["done"], m["total"])))
    if not rows:
        return []
    out = ["| Part | Progress | Closed issues |", "|---|---|---|"]
    out += [f"| {cell(part)} | {progress_bar} | {counts} |" for part, progress_bar, counts in rows]
    return out + [""]


def render_chart(snapshot, plan):
    """R6, R7: the Mermaid chart, empty when nothing is scheduled."""
    issues = {key(i): i for i in snapshot["issues"]}
    waves = plan["waves"]
    if max(waves.values(), default=0) > MAX_WAVES:
        raise TooManyWaves(max(waves.values()))
    if not waves:
        return []
    sections = {}
    for k in waves:
        name, order = group_of(issues[k])
        sections.setdefault((order, name), []).append(k)
    out = ["```mermaid", "gantt", "    title [wip] suite: open work in waves",
           "    dateFormat YYYY-MM-DD HH:mm:ss", "    axisFormat %-S", "    tickInterval 1second"]
    for (order, name), keys in sorted(sections.items()):
        out.append(f"    section {chart_text(name)}")
        keys.sort(key=lambda k: (waves[k], sort_key(k)))
        for k in keys:
            tag = "crit, " if "decision" in issues[k]["labels"] else ""
            ident = re.sub(r"\W", "_", k)
            label = chart_text(f"{k} {short(issues[k]['title'])}")
            out.append(f"    {label} :{tag}{ident}, {at(waves[k])}, {at(waves[k] + 1)}")
        milestone = issues[keys[0]]["milestone"]
        if issues[keys[0]]["repo"] == "Kairos" and milestone_order(milestone) and len(milestone_order(milestone)) == 3:
            end = max(waves[k] for k in keys) + 1
            ident = "release_" + re.sub(r"\W", "_", milestone)
            out.append(f"    Kairos {milestone} :milestone, {ident}, {at(end)}, 0s")
    return out + ["```", ""]


def render(snapshot, plan):
    """R6, R7, R10: the Markdown of docs/plan/gantt.md."""
    issues = {key(i): i for i in snapshot["issues"]}
    waves, deferred = plan["waves"], plan["deferred"]
    out = [
        "<!-- Generated by tools/make_gantt.py from docs/plan/issues.json: do not edit. -->",
        "# Suite Gantt",
        "",
        "The open work of wip, HERMES and Kairos in **waves**, without dates: wave 1 holds what can start now, and an",
        "issue sits in the wave after its last blocker. Blockers are the \"blocked by\" links and the order of the",
        "milestones (HERMES phases, Kairos versions). Decisions to take are highlighted; deferred issues are listed apart.",
        "How it is built: [`docs/spec/gantt.md`](../spec/gantt.md). Refresh after a planning change:",
        "`python3 tools/make_gantt.py --fetch` (a workflow does it every day).",
        "",
    ]
    out += render_progress(snapshot)
    if not waves and not deferred:
        out.append("There is no open work.")
        return "\n".join(out) + "\n"
    out += render_chart(snapshot, plan)

    for n in range(1, max(waves.values(), default=0) + 1):
        keys = sorted((k for k in waves if waves[k] == n), key=sort_key)
        out += [f"## Wave {n}", "", "| Issue | Title | Group | Blocked by |", "|---|---|---|---|"]
        for k in keys:
            blocked = ", ".join(plan["blockers"][k]) or "—"
            out.append(f"| {link(k)} | {cell(issues[k]['title'])} | {group_of(issues[k])[0]} | {blocked} |")
        out.append("")

    if deferred:
        out += ["## Deferred", "", "| Issue | Title | Group | Held by |", "|---|---|---|---|"]
        for k in sorted(deferred, key=sort_key):
            out.append(f"| {link(k)} | {cell(issues[k]['title'])} | {group_of(issues[k])[0]} | "
                       f"{', '.join(deferred[k])} |")
        out.append("")
    return "\n".join(out)


def dump(snapshot):
    return json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n"


def main(argv=None, api=gh_api, snapshot_path=SNAPSHOT, chart_path=CHART):
    parser = argparse.ArgumentParser(description="Order the open work of the [wip] suite in waves (docs/spec/gantt.md).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--fetch", action="store_true", help="refresh the snapshot from GitHub with gh, then regenerate")
    mode.add_argument("--check", action="store_true", help="fail if the chart is stale")
    args = parser.parse_args(argv)

    if args.fetch:
        try:
            snapshot = fetch(api)
        except subprocess.CalledProcessError as error:
            print(f"gh failed: {error.stderr or error}", file=sys.stderr)
            return 1
        except FileNotFoundError:
            print("gh is not installed: https://cli.github.com/", file=sys.stderr)
            return 1
    else:
        snapshot = json.loads(Path(snapshot_path).read_text(encoding="utf-8"))
    try:
        plan = schedule(snapshot)
        text = render(snapshot, plan)
    except CycleError as cycle:
        print(f"Cycle in the blocking graph: {' -> '.join(cycle.issues)}", file=sys.stderr)
        return 1
    except TooManyWaves as error:
        print(f"{error} waves: the chart shows {MAX_WAVES} at most (docs/spec/gantt.md)", file=sys.stderr)
        return 1

    if args.check:
        current = Path(chart_path).read_text(encoding="utf-8") if Path(chart_path).exists() else ""
        if current != text:
            print(f"{chart_path} stale: run python3 tools/make_gantt.py", file=sys.stderr)
            return 1
        return 0
    if args.fetch:
        Path(snapshot_path).write_text(dump(snapshot), encoding="utf-8")
    Path(chart_path).write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
