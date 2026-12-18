# Coherent versions of wip, HERMES and Kairos

Status: accepted on 2026-12-14. Issue: #34.

Amends points 1 and 4 of [decision 0003](0003-one-pin-per-tool.md).

## Context

HERMES and Kairos will depend on each other, through wip and later directly (a file format, an export, an API).
Today each tool pins wip at any commit of `main` (decision 0003), wip has no version number, and nothing says which
version of a tool goes with which version of the other. Decision 0003 also made a pin behind wip `main` a notice,
never a failure, so that a merge in wip never turns the open pull requests of both tools red.

The owner's answers of 2026-12-14 (#34):

- wip gets version numbers, since the tools will depend on it.
- HERMES and Kairos get compatible versions, planned **now**, before any dependency exists.
- Each tool keeps its own versions and evolves on its own, and the compatibilities are **announced in a table**.
- The checks run in CI, because nobody will think of them by hand.

And the same day, on the mechanism proposed below: the first version of wip is **1.0.0**; the release gate of Kairos
starts with **4.8.0**, so that 4.7.0, already in betas, is released as planned; the compatibility table is **derived**
from the tools' tags.

Later the same day, once wip 1.0.0 was out, the owner asked that everything be available for Kairos 4.7.0: the release
gate of Kairos starts with **4.7.0**, its pin moved to wip 1.0.0 beforehand.

On 2026-12-15, Kairos 4.7.0 was out without the gate: SKOHscripts/Kairos#329 was not ready at its tag. The gate of
Kairos starts during the betas of 4.8.0, with the first tag after **4.8.0-beta.1**, betas included (owner's decision of
2026-12-15); 4.8.0-beta.1, pinned at wip 1.0.0, met the rule without being checked.

## Decision

1. **wip versions.** wip is released as semantic versions, tags `vX.Y.Z` on `main`, cut by a "wip release" workflow
   started from the Actions tab. That workflow runs the checks of wip, then refuses a version that is not greater than
   the last tag or that has no section in `CHANGELOG.md`.
   - **Major**: a change that forces a tool to change something to keep building or passing its checks with the new
     pin, such as a generator's options or `code-map.json` keys, a template placeholder, the path or required sections
     of a shared file, and later the API of a shared Kotlin module.
   - **Minor**: an addition that a tool may ignore. **Patch**: a fix, or a change of documentation.
   - The first version is `v1.0.0`, so that a major means a breaking change from the start.
2. **Pins.**
   - Between releases, a tool's pull requests may pin any commit of wip `main`, and a pin behind `main` stays a notice
     (decision 0003, point 4).
   - **At a tool's release**, the pin must be a wip release tag, and the latest release of its major version: a release
     built on an old wip fails. A newer major of wip is a notice, since moving to it may need work.
3. **Each tool declares** which versions of the other it works with, in a `suite.json` file at its root, read at each
   of its release tags.
   - `{"compatible": {"kairos": "*"}}` in HERMES, and `{"compatible": {"hermes": "*"}}` in Kairos: `*` means "no
     dependency, any version".
   - When a dependency appears, the pull request that adds it replaces `*` with a range of released versions,
     `">=X.Y.Z <A.0.0"`, and adds a contract test that runs against the lowest and the highest released versions in
     that range.
4. **The compatibility table is derived, never kept by hand.**
   - The portal build reads, for each release tag of each tool, the `wip` submodule commit at that tag (public GitHub
     API, no token beyond the workflow's own), the wip tag it matches, and `suite.json`.
   - The portal shows the table in English and French: tool version, wip version, compatible versions of the other
     tool. Releases made before this decision show "before versions".
5. **CI checks**, so that nothing relies on memory:
   - **In every pull request of a tool**: `suite.json` exists and its ranges are valid, a failure otherwise; the pin
     notice is unchanged.
   - **At a tool's release** (Kairos: the "Kairos tag" workflow, from the first tag after 4.8.0-beta.1; HERMES: its
     release workflow, SKOHscripts/hermes#27): the pin is a wip release tag, the latest of its major, and each range of
     `suite.json` contains at least one released version of the other tool. Any failure stops the release.
   - **At a wip release**: the checks of wip, a greater version, and a `CHANGELOG.md` section.
   - **When a dependency exists**: the contract test of point 3, in the pull requests of the tool that depends.
6. **The shared scripts** (the pin and `suite.json` checks) live in `tools/` of wip, like the other shared tooling,
   and each tool runs them from its submodule.

## Consequences

- Decision 0003, point 1, now reads "pinned to a commit of `main` between releases, and to a wip release tag at a
  tool's release"; its point 4 gains the release gate of point 2 above.
- The portal spec (`docs/spec/portal.md`) gains the compatibility page; a new spec describes the release workflow of
  wip and the shared checks.
- Kairos `docs/spec/distribution.md` and the future release spec of HERMES point to this decision.

## Pitfalls

- **Tags pushed by a workflow's own token do not start other workflows**; the wip release workflow must do its own
  checks rather than rely on a tag-triggered run.
- **The pin is read at the tool's tag**, not on `main`: the GitHub contents API returns the submodule commit for a
  given ref (`type: submodule`, checked on 2026-12-14 with SKOHscripts/hermes).

## Rejected

- **"Suite" releases bundling one version of each tool**: the owner wants each tool to evolve on its own.
- **wip 0.x first**: under 0.x any change may break, and the "latest of its major" gate could not tell a breaking
  change from a fix.
- **The Kairos gate from 4.8.0 only**: first chosen, then dropped the same day once wip 1.0.0 existed, so that 4.7.0
  ships with everything (owner's request, SKOHscripts/Kairos#330). 4.7.0 was tagged before SKOHscripts/Kairos#329
  was merged, so the gate starts during the betas of 4.8.0 after all (2026-12-15).
- **A compatibility table written by hand in wip**: a tool's release token cannot write to wip, and a hand-kept table
  is forgotten, as the owner said.
- **Failing every pull request when the pin is behind**: rejected by decision 0003 for the reasons it gives; the gate
  is at release time only.
