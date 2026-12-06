# [wip]

*Work in progress*: a suite of two tools that work together, each usable on its own. The tools are always being
improved, and the name is a nod to software development.

## The two tools

- **[HERMES](https://skohscripts.github.io/hermes/)** steers a team's IT products from its issue trackers: it keeps the
  backlog in sync across trackers, shares prioritisation between stakeholders, resolves dependencies between tickets
  and forecasts delivery dates probabilistically. It is being rebuilt in Kotlin Multiplatform, specification first:
  there is nothing to install yet.
- **[Kairos](https://skohscripts.github.io/kairos/)** plans your day: you capture your tasks, Kairos decides what comes
  first and fits it into the free time of your calendar. Its Team space plans a team's load. It runs on Android, on
  the desktop (Windows, Linux, macOS) and in the browser, with no account.

## Why together

HERMES looks at a team's products; Kairos at each person's day and a team's load. They meet where a team's work becomes
someone's day, and they share needs: forecasting and machine learning, public holidays and working days, design and
documentation tooling. The suite gives them one place for what they share, without making either depend on the other:
each tool works on its own, and neither reads the other's data.

## Where the suite stands

The suite is planned in five steps, from shared foundations to shared code. The [progress and roadmap](progress.md)
page shows the share of closed issues per step, HERMES phase and Kairos version, and the open work in waves. The
[story](story.md) tells where each tool comes from; the [plan](../../docs/plan/README.md) and the
[decisions](../../docs/decisions/) say how the suite is run.
