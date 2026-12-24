"""Tests of tools/versions.py (docs/spec/versions.md)."""
import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

import versions

ROOT = Path(__file__).resolve().parent.parent


def ls_remote(*tags: tuple[str, str]) -> str:
    """`git ls-remote --tags` output for (tag, commit) pairs; a commit given as "tagobj>commit" is an annotated tag."""
    lines = []
    for tag, commit in tags:
        if ">" in commit:
            obj, commit = commit.split(">")
            lines += [f"{obj}\trefs/tags/{tag}", f"{commit}\trefs/tags/{tag}^{{}}"]
        else:
            lines.append(f"{commit}\trefs/tags/{tag}")
    return "\n".join(lines) + "\n"


def changelog(*sections: tuple[str, str]) -> str:
    return "# Changelog\n\n" + "".join(f"## {v} (2026-12-14)\n\n{body}\n\n" for v, body in sections)


BREAKING = "### Breaking changes\n\n- The code map takes `code-map.json` only.\n\n### Added\n\n- Something."

LINK = "https://github.com/SKOHscripts/wip"


def generated(*sections: tuple[str, str]) -> str:
    """A changelog whose sections are headed as Release Please heads them, after the hand-written 1.0.0."""
    text = "# Changelog\n\nOne section per release.\n\n"
    for version, body in sections:
        text += f"## [{version}]({LINK}/compare/v1.0.0...v{version}) (2026-12-24)\n\n\n{body}\n\n"
    return text + "## 1.0.0 (2026-12-14)\n\n- First.\n"


FEATURE = f"### Features\n\n* **theme:** soften the black [[#64]({LINK}/issues/64)] ([abcdef0]({LINK}/commit/abcdef0))"
GENERATED_BREAKING = ("### \u26a0 BREAKING CHANGES\n\n* **codemap:** a tool lists its modules in `code-map.json`.\n\n"
                      + FEATURE)


class VersionsTest(unittest.TestCase):

    def fake_git(self, outputs: dict[str, str], fail: bool = False):
        """A `run` that answers `git ls-remote` per repository URL and `git rev-parse` with the pin."""
        def run(command, **kwargs):
            if fail:
                return subprocess.CompletedProcess(command, 128, "", "fatal: unable to access")
            if command[:2] == ["git", "ls-remote"]:
                return subprocess.CompletedProcess(command, 0, outputs[command[-1]], "")
            return subprocess.CompletedProcess(command, 0, outputs["pin"] + "\n", "")
        return run

    def tool_root(self, content) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        if content is not None:
            (root / "suite.json").write_text(content if isinstance(content, str) else json.dumps(content))
        return root

    def test_wip_release_rules(self):
        """versions R1, R3: form, greater than the last tag, and a CHANGELOG section."""
        tags = {(1, 0, 0): "a"}
        text = changelog(("1.1.0", "- Added."), ("1.0.0", "- First."))
        self.assertEqual(versions.wip_release_problems("1.1.0", tags, text), [])
        self.assertEqual(versions.wip_release_problems("v1.1.0", tags, text),
                         ["versions: v1.1.0: not a version X.Y.Z"])
        self.assertEqual(versions.wip_release_problems("1.0.0", tags, text),
                         ["versions: 1.0.0: not greater than the last release, 1.0.0"])
        self.assertEqual(versions.wip_release_problems("1.2.0", tags, text),
                         ["versions: CHANGELOG.md: no section for 1.2.0"])
        self.assertEqual(versions.wip_release_problems("1.0.0", {}, changelog(("1.0.0", "- First."))), [])

    def test_breaking_changes_match_the_kind(self):
        """versions R1, R3: a new major starts with its breaking changes; a minor or a patch has none."""
        tags = {(1, 2, 0): "a"}
        self.assertEqual(versions.wip_release_problems("2.0.0", tags, changelog(("2.0.0", BREAKING))), [])
        self.assertEqual(versions.wip_release_problems("2.0.0", tags, changelog(("2.0.0", "- Added."))),
                         ["versions: CHANGELOG.md: 2.0.0 is a new major: its section must start with "
                          "\"### \u26a0 BREAKING CHANGES\", which Release Please writes from a commit that carries a "
                          "\"BREAKING CHANGE:\" footer"])
        self.assertEqual(versions.wip_release_problems("1.3.0", tags, changelog(("1.3.0", BREAKING))),
                         ["versions: CHANGELOG.md: 1.3.0 is not a new major: \"### Breaking changes\" calls for "
                          "2.0.0"])
        self.assertEqual(versions.wip_release_problems("1.2.1", tags, changelog(("1.2.1", BREAKING)))[0][:40],
                         "versions: CHANGELOG.md: 1.2.1 is not a n")

    def test_repository_changelog_is_valid(self):
        """versions R1: the real CHANGELOG.md has dated sections, newest first, breaking changes where they belong."""
        self.assertEqual(versions.changelog_problems((ROOT / "CHANGELOG.md").read_text(encoding="utf-8")), [])
        self.assertEqual(versions.changelog_problems(changelog(("1.0.0", "- A."), ("1.1.0", "- B."))),
                         ["versions: CHANGELOG.md: 1.0.0 comes before 1.1.0: newest first"])
        self.assertEqual(versions.changelog_problems("# Changelog\n\n## 1.0.0\n\n- A.\n"),
                         ["versions: CHANGELOG.md: heading \"## 1.0.0\" is neither \"## [X.Y.Z](link) (YYYY-MM-DD)\" "
                          "nor \"## X.Y.Z (YYYY-MM-DD)\""])

    def test_reads_the_sections_release_please_writes(self):
        """versions R1: a section headed by Release Please is read like one written by hand, breaking changes too."""
        tags = {(1, 0, 0): "a"}
        text = generated(("1.1.0", FEATURE))
        self.assertEqual(versions.changelog_sections(text), ([("1.1.0", FEATURE), ("1.0.0", "- First.")], []))
        self.assertEqual(versions.changelog_problems(text), [])
        self.assertEqual(versions.wip_release_problems("1.1.0", tags, text), [])
        self.assertEqual(versions.wip_release_problems("2.0.0", tags, generated(("2.0.0", GENERATED_BREAKING))), [])
        self.assertEqual(versions.wip_release_problems("1.1.0", tags, generated(("1.1.0", GENERATED_BREAKING))),
                         ["versions: CHANGELOG.md: 1.1.0 is not a new major: \"### \u26a0 BREAKING CHANGES\" calls for "
                          "2.0.0"])
        self.assertEqual(versions.wip_release_problems("2.0.0", tags, generated(("2.0.0", FEATURE)))[0][:62],
                         "versions: CHANGELOG.md: 2.0.0 is a new major: its section must")
        # An older Release Please heads a patch with three hashes.
        patch = text.replace("## [1.1.0]", "### [1.0.1]").replace("v1.1.0", "v1.0.1")
        self.assertEqual([version for version, _ in versions.changelog_sections(patch)[0]], ["1.0.1", "1.0.0"])
        self.assertEqual(versions.changelog_problems(text.replace(" (2026-12-24)", "")),
                         [f"versions: CHANGELOG.md: heading \"## [1.1.0]({LINK}/compare/v1.0.0...v1.1.0)\" is neither "
                          "\"## [X.Y.Z](link) (YYYY-MM-DD)\" nor \"## X.Y.Z (YYYY-MM-DD)\""])

    def test_release_please_lists_what_a_tool_gets(self):
        """versions R8: Release Please tags nothing, reads the version from the commits, and hides wip's own types."""
        config = json.loads((ROOT / "release-please-config.json").read_text(encoding="utf-8"))
        self.assertIs(config["skip-github-release"], True)
        self.assertIs(config["include-component-in-tag"], False)
        self.assertEqual(config["release-type"], "simple")
        self.assertEqual(config["packages"], {".": {}})
        hidden = {section["type"] for section in config["changelog-sections"] if section.get("hidden")}
        listed = {section["type"] for section in config["changelog-sections"]} - hidden
        self.assertEqual(hidden, {"docs", "ci", "chore", "test", "style"})
        self.assertEqual(listed, {"feat", "fix", "perf", "revert", "refactor", "build", "deps"})

    def test_release_files_name_the_last_section(self):
        """versions R9: the first section of CHANGELOG.md, version.txt and the manifest name the same version."""
        self.assertEqual(versions.release_files_problems(ROOT), [])
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        (root / "CHANGELOG.md").write_text(changelog(("1.1.0", "- B."), ("1.0.0", "- A.")))
        (root / "version.txt").write_text("1.1.0\n")
        (root / ".release-please-manifest.json").write_text('{".": "1.1.0"}')
        self.assertEqual(versions.release_files_problems(root), [])
        (root / "CHANGELOG.md").write_text(changelog(("1.2.0", "- By hand."), ("1.1.0", "- B."), ("1.0.0", "- A.")))
        self.assertEqual(versions.release_files_problems(root),
                         ["versions: CHANGELOG.md: its first section is 1.2.0, but version.txt and "
                          ".release-please-manifest.json say 1.1.0: only the release pull request writes a section"])
        (root / "version.txt").write_text("1.2.0\n")
        self.assertEqual(versions.release_files_problems(root),
                         ["versions: version.txt says 1.2.0 and .release-please-manifest.json says 1.1.0: only the "
                          "release pull request writes them"])
        (root / ".release-please-manifest.json").unlink()
        self.assertEqual(versions.release_files_problems(root),
                         ["versions: .release-please-manifest.json: missing or not {\".\": \"X.Y.Z\"}"])

    def test_notes_print_the_section(self):
        """versions R4: `notes` prints the body of the section, without its heading."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = Path(tmp.name) / "CHANGELOG.md"
        path.write_text(changelog(("1.1.0", "- B."), ("1.0.0", "- A.")))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(versions.main(["notes", "1.0.0"], changelog_path=path), 0)
        self.assertEqual(out.getvalue(), "- A.\n")
        path.write_text(generated(("1.1.0", FEATURE)))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(versions.main(["notes", "1.1.0"], changelog_path=path), 0)
        self.assertEqual(out.getvalue(), FEATURE + "\n")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(versions.main(["notes", "3.0.0"], changelog_path=path), 1)

    def test_suite_file_rules(self):
        """versions R5: suite.json is exactly {"compatible": {"<other tool>": "<range>"}}."""
        self.assertEqual(versions.suite_problems(self.tool_root({"compatible": {"hermes": "*"}}), "kairos"), [])
        cases = [
            (None, "versions: suite.json: missing"),
            ("{", "versions: suite.json: not valid JSON"),
            ({"compatible": {"hermes": "*"}, "x": 1}, "versions: suite.json: must be exactly "
                                                       "{\"compatible\": {\"hermes\": \"<range>\"}}"),
            ({"compatible": {"kairos": "*"}}, "versions: suite.json: must be exactly "
                                              "{\"compatible\": {\"hermes\": \"<range>\"}}"),
            ({"compatible": {"hermes": "^4"}}, "versions: suite.json: invalid range \"^4\" for hermes"),
        ]
        for content, problem in cases:
            with self.subTest(content=content):
                self.assertEqual(versions.suite_problems(self.tool_root(content), "kairos"), [problem])
        with self.assertRaises(SystemExit):
            versions.main(["suite", "--tool", "wip"])

    def test_ranges(self):
        """versions R5: "*", or one or two comparators that make a non-empty range."""
        for good in ("*", ">=4.8.0", ">=4.8.0 <5.0.0", "<5.0.0 >4.8.0", "<=1.0.0"):
            with self.subTest(good=good):
                self.assertIsNotNone(versions.parse_range(good))
        for bad in ("", "4.8.0", "^4.8.0", ">=4.8", ">=4.8.0 >=4.9.0", ">=5.0.0 <4.0.0", ">=1.0.0 <1.0.0",
                    ">=1.0.0 <2.0.0 <3.0.0", "* >=1.0.0"):
            with self.subTest(bad=bad):
                self.assertIsNone(versions.parse_range(bad))
        self.assertTrue(versions.satisfies((4, 9, 1), versions.parse_range(">=4.8.0 <5.0.0")))
        self.assertFalse(versions.satisfies((5, 0, 0), versions.parse_range(">=4.8.0 <5.0.0")))
        self.assertTrue(versions.satisfies((0, 0, 1), versions.parse_range("*")))

    def run_release(self, wip, other, pin, suite=None, tool="kairos"):
        root = self.tool_root(suite or {"compatible": {"hermes": "*"}})
        outputs = {versions.url("wip"): wip, versions.url("hermes"): other, versions.url("kairos"): other,
                   "pin": pin}
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = versions.main(["release", "--tool", tool, "--root", str(root)], run=self.fake_git(outputs))
        return code, out.getvalue() + err.getvalue()

    def test_release_gate(self):
        """versions R6: the pin is a wip release tag, the latest of its major; annotated tags count."""
        wip = ls_remote(("v1.0.0", "c1"), ("v1.1.0", "t2>c2"), ("v1.1.0-rc.1", "c9"))
        self.assertEqual(self.run_release(wip, "", "c2")[0], 0)
        code, out = self.run_release(wip, "", "c1")
        self.assertEqual(code, 1)
        self.assertIn("versions: wip: pinned at 1.0.0, but 1.1.0 is out: move the pin", out)
        code, out = self.run_release(wip, "", "c3")
        self.assertEqual(code, 1)
        self.assertIn("versions: wip: the pin c3 is not a wip release", out)
        code, out = self.run_release("", "", "c3")
        self.assertIn("versions: wip: the pin c3 is not a wip release", out)
        code, out = self.run_release(ls_remote(("v1.0.0", "c1"), ("v1.0.1", "c1")), "", "c1")
        self.assertEqual(code, 0)
        code, out = self.run_release(wip, "", "c2", suite={"compatible": {"kairos": "*"}})
        self.assertEqual(code, 1)
        self.assertIn("versions: suite.json: must be exactly", out)

    def test_newer_major_is_a_notice(self):
        """versions R6: a greater major of wip prints a notice and does not fail."""
        code, out = self.run_release(ls_remote(("v1.1.0", "c1"), ("v2.0.0", "c2")), "", "c1")
        self.assertEqual(code, 0)
        self.assertIn("::notice::versions: wip: 2.0.0 is out, a new major", out)

    def test_range_needs_a_final_release(self):
        """versions R6: a range other than "*" must contain a final release of the other tool; betas never do."""
        wip = ls_remote(("v1.0.0", "c1"))
        other = ls_remote(("v4.8.0-beta.1", "k1"), ("v4.7.0", "k0"))
        suite = {"compatible": {"hermes": ">=4.8.0"}}
        code, out = self.run_release(wip, other, "c1", suite=suite)
        self.assertEqual(code, 1)
        self.assertIn("versions: suite.json: no final release of hermes in \">=4.8.0\"", out)
        self.assertEqual(self.run_release(wip, other + ls_remote(("v4.8.0", "k2")), "c1", suite=suite)[0], 0)

    def test_unreadable_tags_fail(self):
        """versions R7: when tags cannot be read, release and wip-release fail."""
        with self.assertRaises(versions.TagsUnreadable):
            versions.remote_tags("wip", run=self.fake_git({}, fail=True))
        with contextlib.redirect_stderr(io.StringIO()) as err:
            code = versions.main(["wip-release", "9.0.0"], run=self.fake_git({}, fail=True))
        self.assertEqual(code, 1)
        self.assertIn("versions: wip: cannot read the tags", err.getvalue())
        root = self.tool_root({"compatible": {"hermes": "*"}})
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            code = versions.main(["release", "--tool", "kairos", "--root", str(root)],
                                 run=self.fake_git({}, fail=True))
        self.assertEqual(code, 1)
        self.assertIn("versions: wip: cannot read the tags", err.getvalue())


if __name__ == "__main__":
    unittest.main()
