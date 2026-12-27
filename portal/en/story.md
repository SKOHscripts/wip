# Story

## Kairos: a list that sorts itself

Kairos began as a Python script in a Linux terminal that ranked its author's tasks with the WSJF score, and nothing
else. A local interface followed, and with it the idea that made the tool: fitting tasks into the gaps of the calendar.
Seeing that others had the same need, the author rebuilt everything in Kotlin Multiplatform to run on Android, the
desktop and the web, with no account. Its machine learning stays on the device: no generative AI, no cloud. The whole
story is on [Kairos's site](https://skohscripts.github.io/Kairos/en/story/).

## HERMES: from a tool in production to free software

HERMES started as a Python web application that steers IT products in production: backlog synchronised across issue
trackers, shared priorities, dependencies, probabilistic forecasts. It was rebuilt in the open, in Kotlin Multiplatform:
its behaviour was inventoried, specified, then rewritten domain by domain, and never copied. Version 1.0.0 took over on
27 December 2026. Its [documentation site](https://skohscripts.github.io/hermes/) follows the work.

## Why a suite

The two tools have the same author and meet where a team's work becomes each person's day. They kept needing the same
things: forecasts, holidays and working days, a design, documentation tooling. In December 2026 they became a suite,
[wip], with a common repository for what they share
([decision 0001](../../docs/decisions/0001-suite-and-common-repository.md)): code moves there when a second tool needs
it, and each tool stays usable on its own. The same month, the owner decided that users read the sites and the GitHub
pages point to them ([decision 0002](../../docs/decisions/0002-sites-first.md)): this portal is the first result.

The name reads *work in progress*: the tools are always being improved, and the brackets are a nod to software
development, where the tag marks what is not finished yet.
