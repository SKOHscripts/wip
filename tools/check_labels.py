"""Check .github/labels.json, the source of the labels shared by the three repositories of the [wip] suite.

Standard library only. Exit 1 with one line per problem.
"""
import json
import re
import sys
from pathlib import Path

COLOR_RE = re.compile(r"^[0-9a-f]{6}$")


def problems(labels: object) -> list[str]:
    """Return the problems of a parsed labels file (empty when it is valid)."""
    if not isinstance(labels, list) or not labels:
        return ["the file must hold a non-empty list of labels"]
    found, seen = [], set()
    for i, label in enumerate(labels):
        where = f"label {i + 1}"
        if not isinstance(label, dict) or set(label) != {"name", "color", "description"}:
            found.append(f"{where}: needs exactly the keys name, color, description")
            continue
        name, color, description = label["name"], label["color"], label["description"]
        if not isinstance(name, str) or not name.strip() or len(name) > 50:
            found.append(f"{where}: name must be 1 to 50 characters")
        elif name.lower() in seen:
            found.append(f"{where}: duplicate name {name!r}")
        else:
            seen.add(name.lower())
        if not isinstance(color, str) or not COLOR_RE.match(color):
            found.append(f"{where}: color must be six lowercase hex digits")
        if not isinstance(description, str) or not description or len(description) > 100:
            found.append(f"{where}: description must be 1 to 100 characters")
    return found


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else ".github/labels.json")
    try:
        labels = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"{path}: {error}")
        return 1
    found = problems(labels)
    for line in found:
        print(f"{path}: {line}")
    print(f"labels check: {len(labels) if isinstance(labels, list) else 0} label(s), {len(found)} problem(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
