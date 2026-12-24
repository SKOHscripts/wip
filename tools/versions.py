"""Versions of the suite: wip releases, and the checks that keep a tool's release coherent with wip and with the other
tool (decision 0005, spec docs/spec/versions.md).

    python3 tools/versions.py wip-release X.Y.Z                # in wip: may X.Y.Z be released? (R3)
    python3 tools/versions.py notes X.Y.Z                      # in wip: the CHANGELOG.md section of X.Y.Z (R4)
    python3 wip/tools/versions.py suite --tool kairos          # in a tool: is suite.json valid? (R5)
    python3 wip/tools/versions.py release --tool kairos        # in a tool: may it be released? (R5, R6)
    python3 wip/tools/versions.py shared-build --gradle kmp    # in a tool: the versions of the shared Kotlin build
                                                               # (docs/spec/shared-kotlin.md R7)

Tags are read with `git ls-remote` over HTTPS: the repositories are public, so no token is needed. Standard library
and git only.
"""
import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

WIP_ROOT = Path(__file__).resolve().parent.parent
CHANGELOG = WIP_ROOT / "CHANGELOG.md"
REPOS = {"wip": "SKOHscripts/wip", "hermes": "SKOHscripts/hermes", "kairos": "SKOHscripts/Kairos"}
OTHER = {"hermes": "kairos", "kairos": "hermes"}
# What a tool must change at a major: Release Please writes it from a "BREAKING CHANGE:" footer; by hand up to 1.6.0.
BREAKING = ("### \u26a0 BREAKING CHANGES", "### Breaking changes")

VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
TAG = re.compile(r"refs/tags/v(\d+)\.(\d+)\.(\d+)(\^\{\})?")
HEADING = re.compile(r"## (\d+\.\d+\.\d+) \((\d{4}-\d{2}-\d{2})\)")
# Release Please's heading; an older one heads a patch with three hashes.
GENERATED = re.compile(r"###? \[(\d+\.\d+\.\d+)\]\([^)\s]+\) \((\d{4}-\d{2}-\d{2})\)")
COMPARATOR = re.compile(r"(>=|>|<=|<)(\d+\.\d+\.\d+)")
LOWER, UPPER = (">=", ">"), ("<=", "<")


class TagsUnreadable(Exception):
    """`git ls-remote` failed: a release is never let through unchecked (R7)."""


def parse_version(text: str) -> tuple[int, int, int] | None:
    match = VERSION.fullmatch(text)
    return tuple(int(n) for n in match.groups()) if match else None


def show(version: tuple[int, int, int]) -> str:
    return ".".join(map(str, version))


def satisfies(version: tuple[int, int, int], comparators: list[tuple[str, tuple]]) -> bool:
    checks = {">=": lambda b: version >= b, ">": lambda b: version > b, "<=": lambda b: version <= b,
              "<": lambda b: version < b}
    return all(checks[op](bound) for op, bound in comparators)


def parse_range(text: str) -> list[tuple[str, tuple]] | None:
    """"*" gives [] (any version); one or two comparators give their list; anything else, or an empty range, None."""
    if text == "*":
        return []
    parts = text.split(" ")
    if not 1 <= len(parts) <= 2:
        return None
    comparators = []
    for part in parts:
        match = COMPARATOR.fullmatch(part)
        if not match:
            return None
        comparators.append((match[1], parse_version(match[2])))
    if len(comparators) == 2:
        kinds = {op in LOWER for op, _ in comparators}
        if kinds != {True, False}:
            return None
        (low_op, low), (high_op, high) = sorted(comparators, key=lambda c: c[0] not in LOWER)
        if low > high or (low == high and (low_op, high_op) != (">=", "<=")):
            return None
    return comparators


def url(name: str) -> str:
    return f"https://github.com/{REPOS[name]}"


def remote_tags(name: str, run=subprocess.run) -> dict[tuple, str]:
    """The final `vX.Y.Z` tags of a repository, version -> commit; an annotated tag's `^{}` line gives its commit."""
    result = run(["git", "ls-remote", "--tags", url(name)], capture_output=True, text=True)
    if result.returncode != 0:
        raise TagsUnreadable(f"versions: {name}: cannot read the tags of {url(name)}: {result.stderr.strip()}")
    tags = {}
    for line in result.stdout.splitlines():
        commit, _, ref = line.partition("\t")
        match = TAG.fullmatch(ref)
        if match:
            version = tuple(int(n) for n in match.groups()[:3])
            if match[4] or version not in tags:
                tags[version] = commit
    return tags


def changelog_sections(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    """The (version, body) sections of CHANGELOG.md in file order, and the problems of their headings."""
    sections, problems, current = [], [], None
    for line in text.splitlines():
        match = GENERATED.fullmatch(line) or HEADING.fullmatch(line)
        if match or line.startswith("## "):
            if not match:
                problems.append(f"versions: CHANGELOG.md: heading \"{line}\" is neither "
                                "\"## [X.Y.Z](link) (YYYY-MM-DD)\" nor \"## X.Y.Z (YYYY-MM-DD)\"")
                current = None
                continue
            current = [match[1], []]
            sections.append(current)
        elif current is not None:
            current[1].append(line)
    return [(v, "\n".join(body).strip()) for v, body in sections], problems


def kind_problem(version: tuple, previous: tuple | None, body: str) -> str | None:
    """A new major starts with its breaking changes; a minor or a patch has none; the first release is free (R1, R3)."""
    if previous is None:
        return None
    if version[0] > previous[0]:
        if not body.startswith(BREAKING):
            return (f"versions: CHANGELOG.md: {show(version)} is a new major: its section must start with "
                    f"\"{BREAKING[0]}\", which Release Please writes from a commit that carries a "
                    "\"BREAKING CHANGE:\" footer")
    else:
        found = next((line for line in body.splitlines() if line in BREAKING), None)
        if found:
            return (f"versions: CHANGELOG.md: {show(version)} is not a new major: \"{found}\" calls for "
                    f"{version[0] + 1}.0.0")
    return None


def changelog_problems(text: str) -> list[str]:
    """R1 on the whole file: valid headings, newest first, and breaking changes where a major begins."""
    sections, problems = changelog_sections(text)
    found = [(parse_version(v), body) for v, body in sections]
    for (newer, body), (older, _) in zip(found, found[1:]):
        if newer <= older:
            problems.append(f"versions: CHANGELOG.md: {show(newer)} comes before {show(older)}: newest first")
        else:
            problems += filter(None, [kind_problem(newer, older, body)])
    return problems


def release_files_problems(root: Path) -> list[str]:
    """R9: the release pull request alone writes a section, so CHANGELOG.md, version.txt and the manifest agree."""
    try:
        manifest = json.loads((root / ".release-please-manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = None
    if not isinstance(manifest, dict) or list(manifest) != ["."] or parse_version(str(manifest["."])) is None:
        return ["versions: .release-please-manifest.json: missing or not {\".\": \"X.Y.Z\"}"]
    try:
        written = (root / "version.txt").read_text(encoding="utf-8").strip()
        sections = changelog_sections((root / "CHANGELOG.md").read_text(encoding="utf-8"))[0]
    except OSError as error:
        return [f"versions: {Path(error.filename).name}: missing"]
    if written != manifest["."]:
        return [f"versions: version.txt says {written} and .release-please-manifest.json says {manifest['.']}: only "
                "the release pull request writes them"]
    first = sections[0][0] if sections else "missing"
    if first != written:
        return [f"versions: CHANGELOG.md: its first section is {first}, but version.txt and "
                f".release-please-manifest.json say {written}: only the release pull request writes a section"]
    return []


def wip_release_problems(text: str, tags: dict[tuple, str], changelog: str) -> list[str]:
    """R3: may wip release `text`, given its current tags and its CHANGELOG.md?"""
    version = parse_version(text)
    if version is None:
        return [f"versions: {text}: not a version X.Y.Z"]
    last = max(tags, default=None)
    if last is not None and version <= last:
        return [f"versions: {text}: not greater than the last release, {show(last)}"]
    body = dict(changelog_sections(changelog)[0]).get(text)
    if body is None:
        return [f"versions: CHANGELOG.md: no section for {text}"]
    return list(filter(None, [kind_problem(version, last, body)]))


def suite_problems(root: Path, tool: str) -> list[str]:
    """R5: suite.json is exactly {"compatible": {"<other tool>": "<range>"}} with a valid range."""
    path = root / "suite.json"
    if not path.is_file():
        return ["versions: suite.json: missing"]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return ["versions: suite.json: not valid JSON"]
    other = OTHER[tool]
    if not (isinstance(data, dict) and list(data) == ["compatible"] and isinstance(data["compatible"], dict)
            and list(data["compatible"]) == [other] and isinstance(data["compatible"][other], str)):
        return [f"versions: suite.json: must be exactly {{\"compatible\": {{\"{other}\": \"<range>\"}}}}"]
    text = data["compatible"][other]
    if parse_range(text) is None:
        return [f"versions: suite.json: invalid range \"{text}\" for {other}"]
    return []


def release_problems(root: Path, tool: str, pin: str, run=subprocess.run) -> tuple[list[str], list[str]]:
    """R6: problems and notices of a tool's release, the pin being the commit of the wip checkout."""
    problems = suite_problems(root, tool)
    if problems:
        return problems, []
    notices = []
    wip = remote_tags("wip", run)
    pinned = max((v for v, commit in wip.items() if commit == pin), default=None)
    if pinned is None:
        problems.append(f"versions: wip: the pin {pin[:12]} is not a wip release: pin a vX.Y.Z tag of wip")
    else:
        same_major = max(v for v in wip if v[0] == pinned[0])
        if same_major > pinned:
            problems.append(f"versions: wip: pinned at {show(pinned)}, but {show(same_major)} is out: move the pin")
        newest = max(wip)
        if newest[0] > pinned[0]:
            notices.append(f"::notice::versions: wip: {show(newest)} is out, a new major: move the pin when ready")
    other = OTHER[tool]
    text = json.loads((root / "suite.json").read_text(encoding="utf-8"))["compatible"][other]
    comparators = parse_range(text)
    if comparators and not any(satisfies(v, comparators) for v in remote_tags(other, run)):
        problems.append(f"versions: suite.json: no final release of {other} in \"{text}\"")
    return problems, notices


def shared_build_problems(gradle: Path, shared: Path = WIP_ROOT / "kotlin") -> list[str]:
    """The versions of the shared catalog that the tool's catalog lacks or holds at another value, and a different
    Gradle wrapper (shared-kotlin R7, decision 0006, point 2.5)."""
    catalog, wrapper = Path("gradle") / "libs.versions.toml", Path("gradle") / "wrapper" / "gradle-wrapper.properties"
    missing = [f"versions: {gradle / name}: missing" for name in (catalog, wrapper) if not (gradle / name).is_file()]
    if missing:
        return missing
    theirs = tomllib.loads((gradle / catalog).read_text(encoding="utf-8")).get("versions", {})
    ours = tomllib.loads((shared / catalog).read_text(encoding="utf-8"))["versions"]
    problems = [f"versions: {gradle / catalog}: {key} is {theirs.get(key, 'missing')}, the shared build has {value}"
                for key, value in ours.items() if theirs.get(key) != value]

    def distribution(root: Path) -> str:
        found = re.search(r"^distributionUrl=(.+)$", (root / wrapper).read_text(encoding="utf-8"), re.M)
        return found.group(1) if found else "missing"
    if distribution(gradle) != distribution(shared):
        problems.append(f"versions: {gradle / wrapper}: Gradle is {distribution(gradle)}, the shared build has "
                        f"{distribution(shared)}")
    return problems


def main(argv: list[str] | None = None, run=subprocess.run, changelog_path: Path = CHANGELOG) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("wip-release", "notes"):
        commands.add_parser(name).add_argument("version")
    for name in ("suite", "release"):
        sub = commands.add_parser(name)
        sub.add_argument("--tool", required=True, choices=sorted(OTHER))
        sub.add_argument("--root", type=Path, default=Path("."))
    commands.add_parser("shared-build").add_argument("--gradle", type=Path, default=Path("."))
    args = parser.parse_args(argv)

    notices = []
    try:
        if args.command == "notes":
            body = dict(changelog_sections(changelog_path.read_text(encoding="utf-8"))[0]).get(args.version)
            if body is None:
                print(f"versions: CHANGELOG.md: no section for {args.version}", file=sys.stderr)
                return 1
            print(body)
            return 0
        if args.command == "wip-release":
            problems = wip_release_problems(args.version, remote_tags("wip", run),
                                            changelog_path.read_text(encoding="utf-8"))
        elif args.command == "suite":
            problems = suite_problems(args.root, args.tool)
        elif args.command == "shared-build":
            problems = shared_build_problems(args.gradle)
        else:
            pin = run(["git", "-C", str(WIP_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True)
            problems, notices = release_problems(args.root, args.tool, pin.stdout.strip(), run)
    except TagsUnreadable as error:
        problems = [str(error)]
    for line in notices:
        print(line)
    for line in problems:
        print(line, file=sys.stderr)
    if not problems:
        print(f"versions: {args.command}: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
