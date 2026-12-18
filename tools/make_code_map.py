"""Code map of a repository of the [wip] suite (docs/spec/code-map.md in SKOHscripts/wip): modules, declarations,
imports and the specs that cite them, for Python and Kotlin sources.

One source, several outputs, run from the root of the repository (in HERMES and Kairos, from their `wip` submodule):

    python3 wip/tools/make_code_map.py --index [filter]       # compact Markdown index (standard output)
    python3 wip/tools/make_code_map.py --check                # spec/code bijectivity check (CI)
    python3 wip/tools/make_code_map.py --json map.json        # raw data
    python3 wip/tools/make_code_map.py --html out/code/index.html --stamp "$GITHUB_SHA"   # page, from a template

Each repository configures it in `code-map.json` at its root (CONFIG). A documentation site may render the page
itself from `data`, `svg` and `module_list`. Standard library only; Python sources are read with `ast`, Kotlin sources
with regular expressions (docs/spec/code-map.md § Decisions).
"""
from __future__ import annotations

import argparse
import ast
import html
import json
import pathlib
import re
import sys
from dataclasses import dataclass, field

# Per-repository settings, all optional (R6): "repo" (GitHub URL, for links), "src" (source directories, default the
# whole repository), "specs" (spec folder), "strip" (Kotlin package prefix left out of names), "graph" ("file": one box
# per module, one column per package; "package": one box per package, one column per source directory, in "src"
# order) and "template" (HTML page for --html).
CONFIG = "code-map.json"
DEFAULTS = {"repo": "", "src": ["."], "specs": "docs/spec", "strip": "", "graph": "file", "template": None}
# Directories never read, wherever they are (virtual environments, caches, build output, VCS, IDE).
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", "build", "dist", "_site", ".gradle", ".kotlin",
             ".idea"}
# The submodule a tool pins the suite with (decision 0003 of SKOHscripts/wip), skipped at the top only: its code is
# mapped in wip, and a deeper `wip` folder is code, such as the package com/skohscripts/wip/ of the shared modules.
SUBMODULE = "wip"
SOURCE_SUFFIXES = (".py", ".kt", ".kts")
# A backticked token ending in `.py`, `.kt` or `.kts`, optionally followed by `::name` (test or declaration), e.g.
# `app/sync.py`, `Sync.kt`, `tests/test_sync.py::test_idempotent`, `core/.../SyncTest.kt::mergesTwice`; the pytest form
# `tools/test_x.py::XTest::test_y` is read as `XTest.test_y`. A glob (`test_*.py`) or a bare extension is not a citation.
SPEC_TOKEN_RE = re.compile(r"`([^`\s*]*?\w\.(?:py|kts|kt))(?:::([\w.:]+))?`")
# Kotlin, read line by line (no parser in the standard library). A declaration: optional annotations on the same line,
# modifiers, then the kind and the name; a receiver (`fun Foo.bar`) or type parameters (`fun <T> baz`) are skipped.
KT_PACKAGE_RE = re.compile(r"^package\s+([\w.]+)")
KT_IMPORT_RE = re.compile(r"^import\s+([\w.]+(?:\.\*)?)")
KT_DECL_RE = re.compile(
    r"^(\s*)(?:@[\w.]+(?:\([^)]*\))?\s+)*"
    r"((?:(?:public|internal|private|protected|data|sealed|enum|abstract|open|value|inline|expect|actual|const|"
    r"annotation|operator|infix|suspend|tailrec|external|lateinit|override|fun)\s+)*)"
    r"(class|interface|object|fun|val|var|typealias)\s+"
    r"(?:<[^>]*>\s*)?(?:[\w.<>?, ]+\.)?([A-Za-z_]\w*)"
)
KT_LABEL_MODIFIERS = ("data", "sealed", "enum", "abstract", "value")
NOT_IMPLEMENTED_RE = re.compile(r"^Status:.*\bnot implemented\b", re.IGNORECASE | re.MULTILINE)


@dataclass
class Module:
    path: str  # relative to the repository, with "/"
    # Dotted name: app.clients.gitlab ("app.clients" for app/clients/__init__.py) in Python; package and file name in
    # Kotlin (org.hermes.core.Sync), with "@<source set>" when two source sets hold the same file (expect/actual).
    name: str
    package: str  # containing package, e.g. app.clients (the graph column)
    lines: int
    decls: list[str] = field(default_factory=list)  # "class GitLabClient", "def sync", "data class Task", "fun due"
    imports: list[str] = field(default_factory=list)  # project modules it imports, sorted
    specs: list[str] = field(default_factory=list)  # file names in the spec folder
    top: str = "."  # the source directory it was found under (the column in "package" graphs)


def is_test(path: pathlib.Path) -> bool:
    """Python: conftest.py, test_*.py, *_test.py, under tests/. Kotlin: a test source set (src/test, src/commonTest…)."""
    if path.suffix == ".py":
        return (path.name == "conftest.py" or path.name.startswith("test_") or path.stem.endswith("_test")
                or "tests" in path.parts)
    return any(part in ("test", "tests") or part.endswith("Test") for part in path.parts[:-1])


def source_files(base: pathlib.Path, suffixes: tuple[str, ...] = SOURCE_SUFFIXES) -> list[pathlib.Path]:
    """Every source file under [base] with one of [suffixes], sorted, outside SKIP_DIRS and the top SUBMODULE."""
    return sorted(p for p in base.rglob("*") if p.suffix in suffixes and p.is_file()
                  and not SKIP_DIRS.intersection(p.relative_to(base).parts[:-1])
                  and p.relative_to(base).parts[0] != SUBMODULE)


def py_files(base: pathlib.Path) -> list[pathlib.Path]:
    return source_files(base, (".py",))


def load_config(root: pathlib.Path) -> dict:
    """DEFAULTS, overridden by the repository's code-map.json when it exists (R6)."""
    path = root / CONFIG
    return {**DEFAULTS, **(json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {})}


def count_lines(text: str) -> int:
    return text.count("\n") + (0 if text.endswith("\n") or not text else 1)


def top_level_names(tree: ast.Module) -> dict[str, int]:
    """Top-level classes, functions and assigned names, plus each class member as `Class.method` and as `method` (a
    test method is often cited alone, as in Kotlin), for `::name` references, with their line. First occurrence wins."""
    names: dict[str, int] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.setdefault(target.id, node.lineno)
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            names.setdefault(node.name, node.lineno)
            if isinstance(node, ast.ClassDef):
                for n in node.body:
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        names.setdefault(f"{node.name}.{n.name}", n.lineno)
                        names.setdefault(n.name, n.lineno)
    return names


def kotlin_names(text: str) -> dict[str, int]:
    """Every declared name of a Kotlin file, at any depth (a test method is nested in its class), with its line; a
    name nested under a top-level class is also given as `Class.name`. First occurrence wins."""
    names: dict[str, int] = {}
    outer = None
    for number, line in enumerate(text.splitlines(), 1):
        if not (m := KT_DECL_RE.match(line)):
            if line[:1].strip() and not line.startswith(("@", "//", "/*", "*")):
                outer = None  # another top-level statement ends the class scope
            continue
        indent, kind, name = m.group(1), m.group(3), m.group(4)
        names.setdefault(name, number)
        if not indent:
            outer = name if kind in ("class", "interface", "object") else None
        elif outer:
            names.setdefault(f"{outer}.{name}", number)
    return names


def names_in(file: pathlib.Path) -> dict[str, int]:
    """Names a `::name` citation may point to in [file], with their line (none for a .kts script)."""
    text = file.read_text(encoding="utf-8")
    if file.suffix == ".py":
        return top_level_names(ast.parse(text))
    return kotlin_names(text) if file.suffix == ".kt" else {}


def read_kotlin(text: str) -> tuple[str, list[str], list[str]]:
    """(package, top-level declarations that are not private, imports) of a Kotlin file."""
    package, decls, imports = "", [], []
    for line in text.splitlines():
        if not package and (m := KT_PACKAGE_RE.match(line)):
            package = m.group(1)
        elif m := KT_IMPORT_RE.match(line):
            imports.append(m.group(1))
        elif (m := KT_DECL_RE.match(line)) and not m.group(1):
            modifiers = m.group(2).split()
            if "private" in modifiers:
                continue
            label = " ".join([w for w in modifiers if w in KT_LABEL_MODIFIERS] + [m.group(3), m.group(4)])
            if label not in decls:
                decls.append(label)
    return package, decls, imports


def declarations(tree: ast.Module) -> list[str]:
    """Public top-level declarations, in source order (a leading underscore means private)."""
    kinds = {ast.ClassDef: "class", ast.FunctionDef: "def", ast.AsyncFunctionDef: "async def"}
    return [f"{kinds[type(n)]} {n.name}" for n in tree.body if type(n) in kinds and not n.name.startswith("_")]


def raw_imports(tree: ast.Module, module: str, is_package: bool) -> set[tuple[str, str | None]]:
    """(name, fallback) for every import anywhere in the module (function-level imports included).

    `from pkg import name` imports either the module pkg.name or an attribute of pkg: (pkg.name, pkg)."""
    package = module.split(".") if is_package else module.split(".")[:-1]
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update((alias.name, None) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:  # relative: `from ..models import X` climbs level - 1 packages
                if node.level - 1 > len(package):
                    continue
                parts = package[:len(package) - (node.level - 1)]
                base = ".".join(parts + (node.module.split(".") if node.module else []))
            else:
                base = node.module or ""
            found.update((f"{base}.{alias.name}", base) if alias.name != "*" else (base, None) for alias in node.names)
    return found


def read_sources(root: pathlib.Path, src: list[str], strip: str = "") -> list[Module]:
    """Production modules (Python and Kotlin) under the [src] directories of [root], sorted by path; tests are left
    out."""
    return sorted(read_python(root, src) + read_kotlin_sources(root, src, strip), key=lambda m: m.path)


def read_kotlin_sources(root: pathlib.Path, src: list[str], strip: str = "") -> list[Module]:
    """Kotlin modules: one per `.kt` file, in the column of its package. An import `a.b.C` (or `a.b.C.member`) points
    to the files of the longest known package `a.b` that declare `C`; `a.b.*` points to every file of `a.b`."""
    found = []
    for top in src:
        base = root / top
        for kt in source_files(base, (".kt",)) if base.is_dir() else []:
            rel = kt.relative_to(root)
            if is_test(rel):
                continue
            text = kt.read_text(encoding="utf-8")
            package, decls, imports = read_kotlin(text)
            # [strip] shortens package names; imports lose the same prefix so that they still resolve.
            imports = [i[len(strip):] if strip and i.startswith(strip) else i for i in imports]
            package = package[len(strip):] if strip and package.startswith(strip) else package
            parts = rel.parts
            source_set = parts[parts.index("kotlin") - 1] if "kotlin" in parts[1:-1] else ""
            found.append((rel.as_posix(), package, kt.stem, source_set, count_lines(text), decls, imports, top))
    clashes = {(p, s) for p, s in [(f[1], f[2]) for f in found] if [(g[1], g[2]) for g in found].count((p, s)) > 1}
    modules, imported = [], {}
    for path, package, stem, source_set, lines, decls, imports, top in found:
        name = f"{package}.{stem}" if package else stem
        if (package, stem) in clashes:
            name += f"@{source_set}"
        modules.append(Module(path=path, name=name, package=package or "(default)", lines=lines, decls=decls, top=top))
        imported[name] = imports
    declared: dict[tuple[str, str], set[str]] = {}
    for m in modules:
        for decl in m.decls:
            declared.setdefault((m.package, decl.split()[-1]), set()).add(m.name)
    packages = sorted({m.package for m in modules}, key=len, reverse=True)
    for m in modules:
        resolved = set()
        for target in imported[m.name]:
            package = next((p for p in packages if target.startswith(p + ".")), None)
            if package is None:
                continue
            head = target[len(package) + 1:].split(".")[0]
            if head == "*":
                resolved |= {x.name for x in modules if x.package == package}
            else:
                resolved |= declared.get((package, head), set())
        m.imports = sorted(resolved - {m.name})
    return modules


def read_python(root: pathlib.Path, src: list[str]) -> list[Module]:
    """Python modules under the [src] directories."""
    modules: list[Module] = []
    imported: dict[str, set[str]] = {}
    for top in src:
        base = root / top
        if not base.is_dir():
            continue
        for py in py_files(base):
            if is_test(py.relative_to(root)):
                continue
            rel = py.relative_to(root)
            parts = list(rel.with_suffix("").parts)
            is_package = parts[-1] == "__init__"
            name = ".".join(parts[:-1] if is_package else parts)
            text = py.read_text(encoding="utf-8")
            tree = ast.parse(text, filename=str(rel))
            modules.append(Module(
                path=rel.as_posix(), name=name, package=name if is_package else ".".join(parts[:-1]),
                lines=count_lines(text), decls=declarations(tree), top=top,
            ))
            imported[name] = raw_imports(tree, name, is_package)
    known = sorted({m.name for m in modules}, key=len, reverse=True)
    for m in modules:
        resolved = set()
        for target, fallback in imported[m.name]:
            if target not in known and fallback is not None:
                target = fallback
            match = next((k for k in known if target == k or target.startswith(k + ".")), None)
            sibling = f"{m.package}.{target.split('.')[0]}"
            if match is None and m.package and sibling in known:
                # A script's directory is on sys.path: `import make_code_map` in tools/make_site.py is its sibling.
                full = f"{m.package}.{target}"
                match = next(k for k in known if k.startswith(sibling) and (full == k or full.startswith(k + ".")))
            if match is not None and match != m.name:
                resolved.add(match)
        m.imports = sorted(resolved)
    return modules


def spec_tokens(text: str) -> list[tuple[str, str | None]]:
    """(path token, `::name` or None) cited by a spec, in order, without duplicates; "..." abbreviations are cut."""
    tokens = []
    for path, name in SPEC_TOKEN_RE.findall(text):
        path = re.split(r"\.\.\.|…", path)[-1].lstrip("/")
        token = (path, name.replace("::", ".") or None)
        if path and token not in tokens:
            tokens.append(token)
    return tokens


def read_specs(root: pathlib.Path, folder: str = DEFAULTS["specs"]) -> dict[str, dict]:
    """<folder>/*.md → title, cited tokens, and whether the spec is still "not implemented"."""
    specs = {}
    spec_dir = root / folder
    for md in sorted(spec_dir.glob("*.md")) if spec_dir.is_dir() else []:
        text = md.read_text(encoding="utf-8")
        title = next((line[2:].strip() for line in text.splitlines() if line.startswith("# ")), md.stem)
        specs[md.name] = {"title": title, "tokens": spec_tokens(text), "implemented": not NOT_IMPLEMENTED_RE.search(text)}
    return specs


def matches(path: str, token: str) -> bool:
    """A token is a full path, a path tail (`clients/gitlab.py`) or a bare file name (`gitlab.py`)."""
    return path == token or path.endswith("/" + token)


def link_specs(modules: list[Module], specs: dict[str, dict]) -> None:
    for m in modules:
        m.specs = [name for name, spec in specs.items() if any(matches(m.path, t) for t, _ in spec["tokens"])]


def build(root: pathlib.Path, src: list[str] | None = None,
          config: dict | None = None) -> tuple[list[Module], dict[str, dict]]:
    config = config or load_config(root)
    modules = read_sources(root, src or config["src"], config["strip"])
    specs = read_specs(root, config["specs"])
    link_specs(modules, specs)
    return modules, specs


# ---- Bijectivity check ----------------------------------------------------------------------------------------------

def check(root: pathlib.Path, modules: list[Module], specs: dict[str, dict],
          folder: str = DEFAULTS["specs"]) -> tuple[list[str], list[str]]:
    """(errors, warnings). Error: an implemented spec cites a `.py`, `.kt` or `.kts` file, or a `::name` in it, that
    does not exist. Warning: a production module that no spec cites."""
    files = {p.relative_to(root).as_posix(): p for p in source_files(root)}
    names_cache: dict[str, dict[str, int]] = {}

    def names(path: str) -> dict[str, int]:
        if path not in names_cache:
            names_cache[path] = names_in(files[path])
        return names_cache[path]

    errors = []
    for spec_name, spec in specs.items():
        if not spec["implemented"]:
            continue  # cites code to come; checked once its Status says it is implemented
        for token, name in spec["tokens"]:
            hits = [p for p in files if matches(p, token)]
            if not hits:
                errors.append(f"{folder}/{spec_name}: `{token}` matches no file")
            elif name and not any(name in names(p) for p in hits):
                errors.append(f"{folder}/{spec_name}: `{token}::{name}` not found in {', '.join(hits)}")
    # An __init__.py that declares nothing only re-exports: it carries no behaviour to specify.
    warnings = [f"{m.path}: cited by no spec" for m in modules
                if not m.specs and (m.decls or not m.path.endswith("__init__.py"))]
    return errors, warnings


# ---- Markdown index --------------------------------------------------------------------------------------------------

def index(modules: list[Module], query: str | None = None) -> str:
    """Compact Markdown, one section per package; [query] filters on the dotted name or the path."""
    shown = [m for m in modules if not query or query in m.name or query in m.path]
    packages = sorted({m.package for m in shown})
    out = [f"# Code map ({len(packages)} packages, {len(shown)} modules)" + (f" · filter \"{query}\"" if query else "")]
    for package in packages:
        members = [m for m in shown if m.package == package]
        out += ["", f"## {package} · {len(members)} modules, {sum(m.lines for m in members)} lines"]
        for m in members:
            decls = ", ".join(m.decls[:8]) + (" …" if len(m.decls) > 8 else "")
            imports = f" · imports {', '.join(m.imports)}" if m.imports else ""
            spec = f" · specs {', '.join(m.specs)}" if m.specs else " · no spec"
            out.append(f"- `{m.path}` ({m.lines})" + (f" {decls}" if decls else "") + imports + spec)
    return "\n".join(out) + "\n"


# ---- Data and rendering ----------------------------------------------------------------------------------------------

def column(top: str) -> str:
    """The column of a source directory in a "package" graph: its last part (`kmp/core` → `core`)."""
    return pathlib.PurePosixPath(top).name or top


def data(modules: list[Module], specs: dict[str, dict], stamp: str | None, config: dict | None = None) -> dict:
    """The model of the graph and the list (R4). "file" graph: one node per module in the column of its package.
    "package" graph: one node per package and source directory, with its files, in the column of the directory, the
    columns in the order of "src"; a package imports what its files import."""
    config = {**DEFAULTS, **(config or {})}
    model = {"stamp": stamp, "repo": config["repo"], "spec_dir": config["specs"], "graph": config["graph"],
             "specs": {name: spec["title"] for name, spec in specs.items()}}
    if config["graph"] != "package":
        model["packages"] = sorted({m.package for m in modules})
        model["modules"] = [{"id": m.name, "label": short_label(m.name, m.package), "path": m.path,
                             "package": m.package, "lines": m.lines, "decls": m.decls, "imports": m.imports,
                             "specs": m.specs} for m in modules]
        return model
    node_of = {m.name: f"{column(m.top)}:{m.package}" for m in modules}
    groups: dict[str, list[Module]] = {}
    for m in modules:
        groups.setdefault(node_of[m.name], []).append(m)
    model["packages"] = [c for c in dict.fromkeys(column(top) for top in config["src"])
                         if any(m.top and column(m.top) == c for m in modules)]
    model["modules"] = [{
        "id": node, "label": node.split(":", 1)[1], "package": node.split(":", 1)[0],
        "lines": sum(m.lines for m in members), "decls": [],
        "imports": sorted({node_of[i] for m in members for i in m.imports} - {node}),
        "specs": sorted({s for m in members for s in m.specs}),
        "files": [{"path": m.path, "lines": m.lines, "decls": m.decls, "specs": m.specs} for m in members],
    } for node, members in sorted(groups.items(), key=lambda g: (model["packages"].index(g[0].split(":")[0]), g[0]))]
    return model


def short_label(name: str, package: str) -> str:
    """A module's name inside its column: `gitlab` in column app.clients, `__init__` for a package itself."""
    return name[len(package) + 1:] if name != package else "__init__"


BOX_W, BOX_H, GAP_Y, COL_W, PAD = 200, 26, 8, 260, 20


def layout(model: dict) -> tuple[dict[str, tuple[int, int]], int, int]:
    """Position (x, y) of each module: one column per package, modules sorted by name."""
    pos, height = {}, 0
    for c, package in enumerate(model["packages"]):
        column = sorted((m for m in model["modules"] if m["package"] == package), key=lambda m: m["id"])
        for r, m in enumerate(column):
            pos[m["id"]] = (PAD + c * COL_W, PAD + 30 + r * (BOX_H + GAP_Y))
        height = max(height, PAD + 30 + len(column) * (BOX_H + GAP_Y))
    width = PAD * 2 + max(len(model["packages"]) - 1, 0) * COL_W + BOX_W
    return pos, width, height + PAD


def label(module: dict) -> str:
    """The node's label, cut from the left to fit its box."""
    name = module["label"]
    return name if len(name) <= 26 else "…" + name[-25:]


def svg(model: dict) -> str:
    pos, width, height = layout(model)
    # A file node is read by its full module name, a package node by its package (its id carries the column).
    name = (lambda m: m["label"]) if model.get("graph") == "package" else (lambda m: m["id"])
    parts = [f'<svg id="graph" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" '
             f'aria-label="{"Package" if model.get("graph") == "package" else "Module"} dependency graph">']
    for c, package in enumerate(model["packages"]):
        parts.append(f'<text class="col" x="{PAD + c * COL_W}" y="{PAD + 12}">{html.escape(package)}</text>')
    for m in model["modules"]:
        x1, y1 = pos[m["id"]]
        for d in m["imports"]:
            x2, y2 = pos[d]
            a, b = y1 + BOX_H / 2, y2 + BOX_H / 2
            if x2 < x1:  # towards a column on the left: from the left edge of the source to the right edge of the target
                sx, ex = x1, x2 + BOX_W
                mid = (sx + ex) / 2
                path = f"M{sx},{a} C{mid},{a} {mid},{b} {ex},{b}"
            else:  # same column (or to the right): an arc on the right, bounded by the gap between two columns
                sx, ex = x1 + BOX_W, x2 + BOX_W
                bulge = max(sx, ex) + min(COL_W - BOX_W - 8, 16 + abs(b - a) / 12)
                path = f"M{sx},{a} C{bulge},{a} {bulge},{b} {ex},{b}"
            parts.append(f'<path class="edge" data-from="{m["id"]}" data-to="{d}" d="{path}"/>')
    for m in model["modules"]:
        x, y = pos[m["id"]]
        parts.append(
            f'<g class="node" data-id="{m["id"]}" tabindex="0" role="button" aria-label="{html.escape(name(m))}">'
            f'<rect x="{x}" y="{y}" width="{BOX_W}" height="{BOX_H}" rx="6"/>'
            f'<text x="{x + 10}" y="{y + 17}">{html.escape(label(m))}</text></g>'
        )
    parts.append("</svg>")
    return "".join(parts)


def _hrefs(model: dict, spec_href, file_href):
    """The links of the list: the site's own, or the files on GitHub at the commit of the model (R4)."""
    blob = f"{model.get('repo', '')}/blob/{model.get('stamp') or 'main'}/"
    return (spec_href or (lambda s: f"{blob}{model.get('spec_dir', DEFAULTS['specs'])}/{s}"),
            file_href or (lambda p: f"{blob}{p}"))


def module_list(model: dict, spec_href=None, file_href=None) -> str:
    """One folding block per module of a "file" graph: file, declarations, imports, specs. A site passes its links."""
    spec_href, file_href = _hrefs(model, spec_href, file_href)
    out = []
    for m in model["modules"]:
        specs = " ".join(f'<a href="{html.escape(spec_href(s))}">{html.escape(model["specs"].get(s, s))}</a>'
                         for s in m["specs"])
        imports = ", ".join(html.escape(i) for i in m["imports"])
        text = html.escape((m["id"] + " " + m["path"] + " " + " ".join(m["decls"])).lower())
        out.append(
            f'<details class="mod" id="{html.escape(m["id"])}" data-id="{html.escape(m["id"])}" data-text="{text}">'
            f'<summary><strong>{html.escape(m["id"])}</strong> <span class="meta">{m["lines"]} lines</span></summary>'
            f'<p class="row"><span class="k">File</span> <a href="{html.escape(file_href(m["path"]))}">{html.escape(m["path"])}</a></p>'
            + (f'<p class="row"><span class="k">Declares</span> {html.escape(", ".join(m["decls"]))}</p>' if m["decls"] else "")
            + (f'<p class="row"><span class="k">Imports</span> {imports}</p>' if imports else "")
            + f'<p class="row"><span class="k">Specs</span> {specs or "<span class=none>none</span>"}</p></details>'
        )
    return "".join(out)


def package_list(model: dict, spec_href=None, file_href=None) -> str:
    """One folding block per package of a "package" graph: its column, dependencies, specs, then each file with its
    declarations and specs."""
    spec_href, file_href = _hrefs(model, spec_href, file_href)
    out = []
    for p in model["modules"]:
        specs = " ".join(f'<a href="{html.escape(spec_href(s))}">{html.escape(model["specs"].get(s, s))}</a>'
                         for s in p["specs"])
        deps = ", ".join(html.escape(d.split(":", 1)[1]) for d in p["imports"])
        files = []
        for f in p["files"]:
            fspecs = ", ".join(f'<a href="{html.escape(spec_href(s))}">{html.escape(s)}</a>' for s in f["specs"]) \
                or '<span class="none">no spec</span>'
            files.append(
                f'<li data-text="{html.escape((f["path"] + " " + " ".join(f["decls"])).lower())}">'
                f'<a href="{html.escape(file_href(f["path"]))}">{html.escape(f["path"].rsplit("/", 1)[-1])}</a> '
                f'<span class="meta">{f["lines"]} lines</span><div class="decls">{html.escape(", ".join(f["decls"]))}'
                f'</div><div class="fspecs">{fspecs}</div></li>'
            )
        out.append(
            f'<details class="pkg" id="{html.escape(p["id"])}" data-id="{html.escape(p["id"])}" '
            f'data-text="{html.escape(p["label"].lower())}"><summary><strong>{html.escape(p["label"])}</strong> '
            f'<span class="meta">{html.escape(p["package"])} · {len(p["files"])} files · {p["lines"]} lines</span>'
            f'</summary>'
            + (f'<p class="row"><span class="k">Depends on</span> {deps}</p>' if deps else "")
            + f'<p class="row"><span class="k">Specs</span> {specs or "<span class=none>none</span>"}</p>'
            + f'<ul>{"".join(files)}</ul></details>'
        )
    return "".join(out)


def page(model: dict, template: str) -> str:
    """The repository's HTML template with its placeholders filled (R7): @@SVG@@ the graph, @@LIST@@ the list,
    @@STAMP@@ the commit, @@DATA@@ the links between nodes for the page's script. Anything else in the template, menu
    and style included, belongs to the repository."""
    stamp = f"Commit {html.escape(model['stamp'][:12])}." if model.get("stamp") else ""
    # `</` in the JSON would close the script element.
    links = {"modules": [{"id": m["id"], "imports": m["imports"]} for m in model["modules"]]}
    payload = json.dumps(links, ensure_ascii=False, sort_keys=True).replace("</", "<\\/")
    listing = package_list(model) if model.get("graph") == "package" else module_list(model)
    return (template.replace("@@SVG@@", svg(model)).replace("@@LIST@@", listing).replace("@@STAMP@@", stamp)
            .replace("@@DATA@@", payload))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=pathlib.Path, default=pathlib.Path("."),
                        help="root of the repository (default: current directory)")
    parser.add_argument("--src", nargs="+", help=f"source directories, relative to --root (default: {CONFIG})")
    parser.add_argument("--index", nargs="?", const="", metavar="FILTER", help="Markdown index, filtered by name or path")
    parser.add_argument("--check", action="store_true", help="fail when a spec cites code that does not exist")
    parser.add_argument("--json", type=pathlib.Path, help="write the data")
    parser.add_argument("--html", type=pathlib.Path, help=f"write the page, from the template named in {CONFIG}")
    parser.add_argument("--stamp", help="commit recorded in the data and the page")
    args = parser.parse_args(argv)
    config = load_config(args.root)
    if args.src:
        config["src"] = args.src
    if args.html and not config["template"]:
        print(f"make_code_map: --html needs a \"template\" in {args.root / CONFIG}", file=sys.stderr)
        return 2
    modules, specs = build(args.root, config=config)
    status = 0
    if args.index is not None:
        sys.stdout.write(index(modules, args.index or None))
    if args.check:
        errors, warnings = check(args.root, modules, specs, config["specs"])
        # shortcut: modules without a spec only warn; they become errors with a traceability check
        # (docs/spec/code-map.md § Decisions).
        for line in warnings:
            print(f"warning: {line}", file=sys.stderr)
        for line in errors:
            print(f"error: {line}", file=sys.stderr)
        print(f"code map check: {len(errors)} error(s), {len(warnings)} module(s) without spec", file=sys.stderr)
        status = 1 if errors else 0
    model = data(modules, specs, args.stamp, config)
    if args.json:
        args.json.write_text(json.dumps(model, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        template = (args.root / config["template"]).read_text(encoding="utf-8")
        args.html.write_text(page(model, template), encoding="utf-8")
    if args.index is None and not (args.check or args.json or args.html):
        parser.print_help()
    return status


if __name__ == "__main__":
    sys.exit(main())
