"""Copy the shared Claude Code skills of wip into a tool, or check that its copies are identical.

Spec: docs/spec/shared-skills.md. Run from the root of HERMES or Kairos, once its `wip` submodule is checked out:

    python3 wip/tools/sync_skills.py --into .            # copy
    python3 wip/tools/sync_skills.py --check --into .    # check, exit 1 on a difference

The source is the `.claude/skills/` of the wip checkout that holds this script, so a tool always copies from its
pinned submodule, never from the network. Standard library only.
"""
import argparse
import sys
from pathlib import Path

SKILLS = Path(".claude") / "skills"
# The checkout holding this script: tools/ is directly under the root of wip (R8).
SOURCE = Path(__file__).resolve().parent.parent / SKILLS


def shared_skills(source: Path) -> list[str]:
    """Names of the shared skills: every directory of `source` that holds a SKILL.md."""
    if not source.is_dir():
        return []
    return sorted(d.name for d in source.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())


def _files(directory: Path) -> set[Path]:
    """Every file under `directory`, relative to it."""
    if not directory.is_dir():
        return set()
    return {p.relative_to(directory) for p in directory.rglob("*") if p.is_file()}


def plan(source: Path, root: Path) -> list[tuple[str, str]]:
    """Compare the copies under `root` with `source`: (kind, path relative to `root`), kind being missing, differs or
    extra. Only the directories of the shared skills are compared; the other skills of `root` are not (R5)."""
    found = []
    for name in shared_skills(source):
        src, dst = source / name, root / SKILLS / name
        src_files, dst_files = _files(src), _files(dst)
        for rel in sorted(src_files | dst_files):
            shown = (SKILLS / name / rel).as_posix()
            if rel not in dst_files:
                found.append(("missing", shown))
            elif rel not in src_files:
                found.append(("extra", shown))
            elif (src / rel).read_bytes() != (dst / rel).read_bytes():
                found.append(("differs", shown))
    return found


def apply(source: Path, root: Path, found: list[tuple[str, str]]) -> None:
    """Write the missing and differing files, delete the extra ones and the directories they leave empty."""
    for kind, shown in found:
        target = root / shown
        if kind == "extra":
            target.unlink()
            parent = target.parent
            while parent != root / SKILLS and parent.is_dir() and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((source / Path(shown).relative_to(SKILLS)).read_bytes())


def main(argv: list[str] | None = None, source: Path = SOURCE) -> int:
    parser = argparse.ArgumentParser(description="Copy or check the shared Claude Code skills of wip "
                                                 "(docs/spec/shared-skills.md).")
    parser.add_argument("--into", default=".", help="root of the tool's checkout (default: current directory)")
    parser.add_argument("--check", action="store_true", help="report differences instead of copying; exit 1 if any")
    args = parser.parse_args(argv)
    root = Path(args.into)
    if not root.is_dir():
        print(f"sync_skills: {root} is not a directory", file=sys.stderr)
        return 2
    names = shared_skills(source)
    found = plan(source, root)
    if args.check:
        for kind, shown in found:
            print(f"{kind} {shown}")
        print(f"skills check: {len(names)} shared skill(s), {len(found)} difference(s)")
        return 1 if found else 0
    apply(source, root, found)
    for kind, shown in found:
        print(f"{'delete' if kind == 'extra' else 'write'} {shown}")
    deleted = sum(1 for kind, _ in found if kind == "extra")
    print(f"skills: {len(names)} shared skill(s), {len(found) - deleted} file(s) written, {deleted} deleted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
