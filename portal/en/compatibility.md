# Compatibility

Which wip, and which versions of the other tool, each release of HERMES and Kairos goes with. HERMES and Kairos keep
their own versions; each release pins one version of wip, and declares the versions of the other tool it works with
([decision 0005](../../docs/decisions/0005-coherent-versions.md)).

This table is read from the release tags of both tools every day, never written by hand: the wip version is the one
the tool's `wip` pin points to, and the compatible versions are those its `suite.json` file declares at that tag.
"Any version" means the tools do not depend on each other yet. Releases made before the suite had versions read
"before versions". Only final releases are listed, not betas.

{{compatibility}}

The data: [`portal/compatibility.json`](../compatibility.json).
