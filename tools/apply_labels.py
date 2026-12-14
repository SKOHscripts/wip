"""Apply the common labels of wip to a GitHub repository: create the missing ones, update colour and description of
the others, never delete a label (local labels are kept).

Spec: docs/spec/labels.md. Run by a workflow of each repository with its own GITHUB_TOKEN (in GH_TOKEN), from the
`wip` submodule in HERMES and Kairos:

    python3 wip/tools/apply_labels.py --repo "$GITHUB_REPOSITORY"            # apply
    python3 wip/tools/apply_labels.py --repo OWNER/NAME --dry-run           # print the gh commands only

The labels come from `.github/labels.json` of the wip checkout that holds this script. Standard library and the `gh`
command line only.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from check_labels import problems

LABELS = Path(__file__).resolve().parent.parent / ".github" / "labels.json"


def commands(labels: list[dict], repo: str) -> list[list[str]]:
    """One `gh label create --force` per label: it creates the label, or updates it when the name exists (R2, R3)."""
    return [["gh", "label", "create", label["name"], "--repo", repo, "--color", label["color"],
             "--description", label["description"], "--force"] for label in labels]


def main(argv: list[str] | None = None, path: Path = LABELS, run=subprocess.run) -> int:
    parser = argparse.ArgumentParser(description="Apply the common labels of wip to a repository "
                                                 "(docs/spec/labels.md).")
    parser.add_argument("--repo", required=True, help="OWNER/NAME of the repository to update")
    parser.add_argument("--dry-run", action="store_true", help="print the commands instead of running them")
    args = parser.parse_args(argv)
    labels = json.loads(path.read_text(encoding="utf-8"))
    found = problems(labels)
    if found:
        for line in found:
            print(f"{path}: {line}", file=sys.stderr)
        return 1
    failed = 0
    for command in commands(labels, args.repo):
        print(" ".join(command[:4]))
        if not args.dry_run and run(command).returncode != 0:
            failed += 1
    print(f"labels: {len(labels)} label(s) applied to {args.repo}, {failed} failure(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
