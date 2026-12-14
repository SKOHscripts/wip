# One specification format for HERMES and Kairos

Status: accepted on 2026-12-09. Issue: #13.

## Context

Both tools specify first and keep their specs bijective with the code, in two formats:

- **HERMES**, in English: a business need (problem, users and roles, numbered requirements `R1…`, business rules,
  errors and edge cases, non-functional requirements, success criteria naming their tests, out of scope), then a
  technical solution (design, data model, interfaces, traceability table, decisions and pitfalls, open questions,
  impacts on other specs). Checked by `make_code_map.py --check` and `make_site.py --check`.
- **Kairos**, in French: a business need (problem, expected behaviour, success criteria, out of scope), then a
  technical solution with "Fichiers couverts". About 66 specs.

Two formats would need two documentation-site generators and two traceability checks
([#17](https://github.com/SKOHscripts/wip/issues/17), [#18](https://github.com/SKOHscripts/wip/issues/18)), and two
spec skills ([#14](https://github.com/SKOHscripts/wip/issues/14)).

## Decision

The owner's decision of 2026-12-09:

1. **One format for the suite: the HERMES template**, the more complete of the two, in **English**. Its template is
   in HERMES `docs/spec/README.md` § Template, until the shared spec skill (#14) brings it here; "HERMES" in its
   requirement pattern reads as the name of the tool.
2. **The business need stays first and complete.** Writing it is where the questions about the content get asked,
   before any code: numbered requirements, rules, errors and success criteria leave less room for assumptions than
   prose.
3. **New specs use it**, in wip, HERMES and Kairos.
4. **Existing Kairos specs are left as they are**, in French and in their format, as long as nothing needs to change
   in them.
5. **A Kairos spec that must change is rewritten** in the common format, in English, in the same pull request as the
   change that needs it, and stays bijective with the code. A partial rewrite (one section in English) is not allowed:
   a spec is in one format.
6. **Exception for tooling and references** (owner's choice of 2026-12-14, SKOHscripts/Kairos#328): a change that
   only updates a reference (a renamed file, test or skill) or describes repository tooling (CI, workflows, scripts),
   with nothing changing for the user, is made in place in an older spec, in its language, without rewriting it.

## Consequences

- **Kairos**: its `CLAUDE.md` and its `kairos-spec` skill change: specs are now written or rewritten in English in the
  common format, while the code comments, the interface texts and the site keep their own languages. Its spec index
  (`docs/spec/README.md`) holds both formats during the transition. Tracked in SKOHscripts/Kairos#312 (adopting the
  suite foundations).
- **A Kairos test or tool that reads a spec** must accept the rewritten spec in the same pull request (for example the
  code map, which reads backticked file names, already does).
- **One spec skill** ([#14](https://github.com/SKOHscripts/wip/issues/14)): it carries the template and the workflow;
  `hermes-spec` and `kairos-spec` keep only what is local to each tool.
- **One traceability check and one site generator** become possible
  ([#17](https://github.com/SKOHscripts/wip/issues/17), [#18](https://github.com/SKOHscripts/wip/issues/18)). The Kairos
  specification site (SKOHscripts/Kairos#314) publishes both formats until the French specs are all rewritten.
- **wip** follows the template for its own specs; this repository's `CLAUDE.md` says so.

## Rejected

- **Two formats, one shared workflow** (option A of #13): two generators and two checks to maintain, and the Kairos
  format lacks numbered requirements and tests named per requirement, which the traceability check needs.
- **Rewriting every Kairos spec now**: about 66 specs rewritten without any code change, at the risk of breaking their
  bijectivity for no user benefit. They are rewritten when they change.
- **Keeping Kairos specs in French in the common format**: one language lets one reader, one skill and one check cover
  the suite, and the issues and pull requests of the suite are already in English.
