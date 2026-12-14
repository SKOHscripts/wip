# One pin per tool: a `wip` submodule

Status: accepted on 2026-12-09. Issue: #16.

Amends point 5 of [decision 0001](0001-suite-and-common-repository.md). Points 1 and 4 amended by
[decision 0005](0005-coherent-versions.md): at a tool's release, the pin is a wip release tag.

## Context

[Decision 0001](0001-suite-and-common-repository.md), point 5, brings the shared Kotlin code into each tool as a Git
submodule pinned to a commit, and copies the site assets at a pinned version, with a check in CI. It said nothing of
the Python generators (code map, documentation site), the issue and pull-request templates or the Claude Code skills,
which are the first pieces to move here (steps 1 and 2 of the [plan](../plan/README.md)).

Two mechanisms would mean two pins per tool, which can disagree, and two ways to update them.

## Decision

The owner's decision of 2026-12-09 (option A of #16):

1. **One submodule per tool.** HERMES and Kairos each hold this repository as a Git submodule at `wip/`, pinned to a
   commit of `main`. Everything they take from here comes through it: Kotlin modules (a Gradle included build), Python
   generators (run from `wip/tools/`), site assets, templates.
2. **Copies only where a tool needs the file in place**: the issue and pull-request templates under `.github/`, which
   GitHub reads there ([#9](https://github.com/SKOHscripts/wip/issues/9)), and the shared Claude Code skills under
   `.claude/skills/`, which Claude Code reads there (point 3). Each copy is checked in CI against the same file in the
   submodule; a copy that differs fails the check.
3. **Claude Code skills** are written once, here, and copied into `.claude/skills/` of each tool (the owner's choice of
   2026-12-09, [#10](https://github.com/SKOHscripts/wip/issues/10)). A copy is the only way that works in every kind of
   session: cloud sessions neither add a plugin marketplace declared by the repository nor initialise its submodules
   (Pitfalls). The copy is refreshed when the pin moves forward, in the same pull request.
4. **Moving the pin forward** is a pull request in the tool, never a silent update:
   - *who*: the pull request that needs something newer from wip moves the pin itself; otherwise the owner, or a
     contributor, when a CI notice says the pin is behind;
   - *when*: whenever it is needed, and at least before a Kairos release and before a HERMES phase is closed;
   - *how CI reports it*: each tool's checks compare the submodule's commit with the `main` of wip and print a notice,
     not a failure, when it is behind, so that a change in wip never breaks an unrelated pull request of a tool.
5. **Both tools still build alone**: the submodule is a build input fetched with the sources (`git clone
   --recurse-submodules`, `actions/checkout` with `submodules: true`), never a service at run time, as decision 0001
   says. F-Droid accepts submodules.

## Consequences

- Decision 0001, point 5, is read with this one: "site assets copied at a pinned version" becomes "site assets taken
  from the submodule"; a tool that must publish an asset at a fixed path copies it at build time, not in Git.
- The first issue that needs the submodule in a tool adds it, with its CI notice and the checkout setting: in Kairos,
  SKOHscripts/Kairos#313 (code map); in HERMES, SKOHscripts/hermes#35 (code map and site generators).
- The shared skills ([#10](https://github.com/SKOHscripts/wip/issues/10)) no longer need a plugin marketplace.
- The common templates ([#9](https://github.com/SKOHscripts/wip/issues/9)) and the generators
  ([#17](https://github.com/SKOHscripts/wip/issues/17), [#18](https://github.com/SKOHscripts/wip/issues/18)) are no
  longer blocked.

## Pitfalls

- **Cloning without the submodule** leaves `wip/` empty: the build and the checks must then fail with a message that
  says to run `git submodule update --init`, not with a missing-file error.
- **Cloud sessions of Claude Code do not initialise submodules** (checked on 2026-12-09 with a test branch of
  HERMES: `wip/` was empty and a skill linked into it did not load). Nor do they add the plugin marketplaces a
  repository declares in `.claude/settings.json` (checked the same day, and stated in the Claude Code documentation on
  cloud environments). A cloud session that needs the submodule runs `git submodule update --init` first, by hand or in
  the environment's setup script.
- **Reproducible Kairos builds**: the pinned commit is part of the source, so a release rebuilt from its tag takes the
  same wip.

## Rejected

- **Option B of #16, as decision 0001 said**: a submodule for Kotlin and pinned copies for the rest. Two pins per tool,
  two update paths, and copies of the generators that drift: what step 2 of the plan sets out to remove.
- **Skills from a plugin marketplace held here**, the first idea of #10: cloud sessions ignore it (checked on
  2026-12-09). The owner adding the marketplace to their own account would cover only their sessions.
- **Skills linked into the submodule** (symbolic links, plus a setup script that initialises the submodule in the
  cloud environment): it works only in the environments that have the script.
- **Publishing to a package registry**: GitHub Packages needs a token even to read, which F-Droid refuses, and Maven
  Central or PyPI would add a release process for code used by two repositories (decision 0001).
- **Failing the CI when the pin is behind**: any merge in wip would turn every open pull request of both tools red.
