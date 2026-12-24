"""Tests of tools/make_theme.py (spec: docs/spec/theme.md)."""
import contextlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import make_theme
import suite_bar

ROOT = make_theme.ROOT
TOKENS = json.loads((ROOT / make_theme.TOKENS).read_text(encoding="utf-8"))

# theme R6: the foreground and background tokens the sites put together, as the spec's contrast table lists them.
TEXT_PAIRS = (("text", "page"), ("text", "card"), ("text", "raised"), ("text", "fill"), ("text", "veil-hover"),
              ("text", "veil-press"), ("text-2", "page"), ("text-2", "card"), ("text-2", "raised"), ("text-2", "fill"),
              ("text-2", "veil-hover"), ("accent", "page"), ("accent", "card"), ("accent", "veil-hover"),
              ("on-accent", "accent"), ("on-select", "select"), ("on-red-container", "red-container"),
              ("on-green-container", "green-container"), ("red", "card"), ("green", "card"))
OTHER_PAIRS = (("outline", "page"), ("outline", "card"), ("text-2", "card"), ("text", "card"), ("accent", "card"))


def luminance(colour):
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    high, low = sorted((luminance(a), luminance(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def run(argv, root):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = make_theme.main(argv, root)
    return code, out.getvalue() + err.getvalue()


class ThemeTest(unittest.TestCase):
    def copy(self, tmp):
        """A repository with the theme's files only."""
        root = Path(tmp)
        for name in (make_theme.TOKENS, make_theme.CSS, *make_theme.STYLESHEETS):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, root / name)
        shutil.copytree(ROOT / make_theme.FONTS, root / make_theme.FONTS)
        return root

    def test_tokens_are_valid(self):
        """theme R1: the repository's tokens hold every colour in light and dark, the fonts and their files, the
        values, with no name twice."""
        self.assertEqual([], make_theme.problems(TOKENS))
        for name in ("page", "card", "text", "text-2", "accent", "red", "green", "select"):
            self.assertIn(name, TOKENS["color"])
        for name in ("font-text", "font-mono", "radius-card", "space-4", "type-body-l", "line-body-l"):
            self.assertIn(name, TOKENS["value"])
        self.assertEqual(["JetBrainsMono-Bold.woff2", "JetBrainsMono-Regular.woff2", "OFL.txt"],
                         sorted(p.name for p in (ROOT / make_theme.FONTS).iterdir()))

    def test_print_font(self):
        """theme R10: the font of the printed documents is four TrueType faces of Noto Sans with their licence, and the
        sites serve none of them."""
        folder = ROOT / "theme" / "print"
        faces = ["NotoSans-Bold.ttf", "NotoSans-BoldItalic.ttf", "NotoSans-Italic.ttf", "NotoSans-Regular.ttf"]
        self.assertEqual(faces + ["OFL.txt"], sorted(p.name for p in folder.iterdir()))
        for face in faces:
            self.assertEqual(b"\x00\x01\x00\x00", (folder / face).read_bytes()[:4], face)
        licence = (folder / "OFL.txt").read_text(encoding="utf-8")
        self.assertIn("The Noto Project Authors", licence)
        self.assertIn("SIL OPEN FONT LICENSE Version 1.1", licence)
        self.assertEqual([], [path for path in suite_bar.fonts() if path.endswith(".ttf")])

    def test_problems(self):
        """theme R4: a malformed tokens file is refused with one sentence per problem."""
        self.assertEqual(['must be an object with "color" (object), "value" (object) and "font-face" (list)'],
                         make_theme.problems({"color": {}}))
        bad = {"color": {"Page": {"light": "#fff", "dark": "#000000"}, "card": {"light": "#ffffff", "dark": "#000000"}},
               "value": {"card": "1px", "gap": "1px; color: red", "ok-value": "4px"},
               "font-face": [{"family": "X", "weight": 400, "file": "missing.woff2"}, {"family": "X", "file": "x.ttf"}]}
        self.assertEqual([
            'color "Page": a name is lower case words joined by "-"',
            'color "Page": "light" and "dark" must each be #RRGGBB or #RRGGBBAA, in upper case',
            'color "card": "light" and "dark" must each be #RRGGBB or #RRGGBBAA, in upper case',
            'value "card": already a colour',
            'value "gap": must be a CSS value, without ";", "{" or "}"',
            "font-face missing.woff2: no such file in tools/suite/fonts/",
            "font-face {'family': 'X', 'file': 'x.ttf'}: needs a family, an integer weight and a .woff2 file name",
        ], make_theme.problems(bad))

    def test_css_of_the_tokens(self):
        """theme R2: the font faces, every value and the light colours on :root, and the same dark colours under the
        system's dark setting unless light is chosen and under a chosen dark; color-scheme follows the choice."""
        tokens = {"color": {"page": {"light": "#F2F2F7", "dark": "#000000"}, "text": {"light": "#000000", "dark": "#FFFFFF"}},
                  "value": {"space-1": "4px", "font-mono": '"JetBrains Mono", monospace'},
                  "font-face": [{"family": "JetBrains Mono", "weight": 700, "file": "JetBrainsMono-Bold.woff2"}]}
        css = make_theme.css(tokens)
        self.assertIn('@font-face { font-family: "JetBrains Mono"; font-style: normal; font-weight: 700; '
                      'font-display: swap; src: url("fonts/JetBrainsMono-Bold.woff2") format("woff2"); }', css)
        root = re.search(r"\n:root \{\n(.*?)\n\}", css, re.S).group(1)
        self.assertEqual(["  color-scheme: light dark;", "  --space-1: 4px;", '  --font-mono: "JetBrains Mono", monospace;',
                          "  --page: #F2F2F7;", "  --text: #000000;"], root.splitlines())
        system = re.search(r'@media \(prefers-color-scheme: dark\) \{\n  :root:not\(\[data-theme="light"\]\) \{\n(.*?)\n  \}\n\}',
                           css, re.S).group(1)
        chosen = re.search(r':root\[data-theme="dark"\] \{\n(.*?)\n\}', css, re.S).group(1)
        self.assertEqual(["--page: #000000;", "--text: #FFFFFF;"], [l.strip() for l in system.splitlines()])
        self.assertEqual(system.split(), chosen.split())
        self.assertIn(':root[data-theme="light"] { color-scheme: light; }', css)
        self.assertIn(':root[data-theme="dark"] { color-scheme: dark; }', css)
        self.assertNotIn("light-dark(", css)
        # The repository's file is the generator's output for the repository's tokens (R3 checks it in CI).
        self.assertEqual(make_theme.css(TOKENS), (ROOT / make_theme.CSS).read_text(encoding="utf-8"))

    def test_check_finds_a_file_behind(self):
        """theme R3, R4: --check passes on the repository and writes nothing; it exits 1 and names the file when the
        generated CSS is behind the tokens, and when the tokens are malformed; without --check the CSS is written."""
        code, out = run(["--check"], ROOT)
        self.assertEqual((0, "tools/suite/tokens.css is up to date; 4 stylesheets read only tokens\n"), (code, out))
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy(tmp)
            tokens = json.loads((root / make_theme.TOKENS).read_text(encoding="utf-8"))
            tokens["color"]["accent"]["light"] = "#1B63E2"
            (root / make_theme.TOKENS).write_text(json.dumps(tokens), encoding="utf-8")
            before = (root / make_theme.CSS).read_text(encoding="utf-8")
            code, out = run(["--check"], root)
            self.assertEqual(1, code)
            self.assertIn("tools/suite/tokens.css: behind theme/tokens.json; run python3 tools/make_theme.py", out)
            self.assertEqual(before, (root / make_theme.CSS).read_text(encoding="utf-8"))
            self.assertEqual((0, "tools/suite/tokens.css written\n"), run([], root))
            self.assertIn("--accent: #1B63E2;", (root / make_theme.CSS).read_text(encoding="utf-8"))
            self.assertEqual(0, run(["--check"], root)[0])
            tokens["color"]["accent"]["dark"] = "blue"
            (root / make_theme.TOKENS).write_text(json.dumps(tokens), encoding="utf-8")
            code, out = run([], root)
            self.assertEqual(1, code)
            self.assertIn('theme/tokens.json: color "accent": "light" and "dark" must each be', out)
            self.assertIn("--accent: #1B63E2;", (root / make_theme.CSS).read_text(encoding="utf-8"))
            (root / make_theme.TOKENS).write_text("{", encoding="utf-8")
            self.assertEqual(1, run(["--check"], root)[0])

    def test_literals(self):
        """theme R5: a colour, a length other than 0, a font name and a type value written in a stylesheet are found,
        with their line; tokens, 0, percentages, viewport units and the conditions of @media are not."""
        css = ("/* #fff 12px */\n.a { color: #fff; padding: 0 var(--space-2); }\n"
               ".b { margin: 12px; background: rgb(0 0 0 / .5); border-color: white; }\n"
               "@media (max-width: 40rem) { .c { width: calc(100vh - var(--bar, 0px)); flex-basis: 100%; } }\n"
               '.d { font-family: "Inter", sans-serif; font: 14px/1.4 var(--font-text); font-size: 0.9em; }\n'
               ".e { line-height: 1.5; font-weight: 600; font-weight: var(--weight-bold); color: var(--purple); }\n"
               "#c0ffee { font-family: var(--font-mono); font: inherit; letter-spacing: 0; opacity: .5; }\n")
        self.assertEqual([(2, "color: #fff"), (3, "margin: 12px"), (3, "background: rgb(0 0 0 / .5)"),
                          (3, "border-color: white"), (5, 'font-family: "Inter", sans-serif'),
                          (5, "font: 14px/1.4 var(--font-text)"), (5, "font-size: 0.9em"), (6, "line-height: 1.5"),
                          (6, "font-weight: 600")], make_theme.literals(css))

    def test_stylesheets_read_only_tokens(self):
        """theme R5, R7: the stylesheets of the portal, the documentation site and the suite bar write no value, and
        each reads tokens; --check fails and names the line when one does."""
        for name in make_theme.STYLESHEETS:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertEqual([], make_theme.literals(text), name)
            self.assertIn("var(--", text, name)
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy(tmp)
            with (root / "tools/site/style.css").open("a", encoding="utf-8") as f:
                f.write(".late { color: #336699; }\n")
            code, out = run(["--check"], root)
            self.assertEqual(1, code)
            lines = len((root / "tools/site/style.css").read_text(encoding="utf-8").splitlines())
            self.assertIn(f"tools/site/style.css:{lines}: color: #336699: use a token of theme/tokens.json", out)

    def test_contrast(self):
        """theme R6: in both themes, every text pair of the sites reaches 4.5:1 and every other pair 3:1."""
        colours = TOKENS["color"]
        for theme in ("light", "dark"):
            for pairs, needed in ((TEXT_PAIRS, 4.5), (OTHER_PAIRS, 3)):
                for fg, bg in pairs:
                    ratio = contrast(colours[fg][theme], colours[bg][theme])
                    self.assertGreaterEqual(ratio, needed, f"{fg} on {bg}, {theme}: {ratio:.2f}")

    def test_served_with_the_bar(self):
        """theme R7, R8: every site that takes the suite bar serves the tokens, the components and the fonts with their
        licence, and loads the tokens first; the fonts are the ones the tokens name, and nothing comes from another
        origin."""
        files = suite_bar.files()
        self.assertEqual((ROOT / make_theme.CSS).read_text(encoding="utf-8"), files["suite/tokens.css"])
        self.assertIn("suite/theme.css", files)
        head = suite_bar.head("../")
        self.assertTrue(head.startswith('<link rel="stylesheet" href="../suite/tokens.css">\n'
                                        '<link rel="stylesheet" href="../suite/suite.css">'))
        fonts = suite_bar.fonts()
        self.assertEqual(["suite/fonts/JetBrainsMono-Bold.woff2", "suite/fonts/JetBrainsMono-Regular.woff2",
                          "suite/fonts/OFL.txt"], sorted(fonts))
        self.assertTrue(all(isinstance(b, bytes) for b in fonts.values()))
        self.assertIn(b"SIL Open Font License", fonts["suite/fonts/OFL.txt"])
        urls = re.findall(r'url\("([^"]+)"\)', files["suite/tokens.css"])
        self.assertEqual(sorted(f"fonts/{f['file']}" for f in TOKENS["font-face"]), sorted(urls))
        self.assertTrue(all(f"suite/{u}" in fonts for u in urls))
        for name, text in files.items():
            self.assertNotRegex(text, r"url\(\s*[\"']?(https?:)?//|@import", name)
        # Non-functional: the theme's stylesheet and components weigh under 20 kB together.
        self.assertLess(len((files["suite/tokens.css"] + files["suite/theme.css"]).encode()), 20_000)

    def test_preview_reads_the_tokens(self):
        """theme R9: the preview keeps its README, its HERMES and Kairos screens and the three HERMES pages, which load
        the theme's real stylesheets; no page holds a token or a value of its own, and the three pages take the
        figures, the navigation on two rows and the folded panel from the components."""
        preview = ROOT / "docs" / "theme" / "preview"
        screens = ("hermes.html", "kairos.html")
        pages = ("hermes-milestones.html", "hermes-to-do.html", "hermes-work-items.html")
        self.assertEqual(sorted(("README.md", *screens, *pages)), sorted(p.name for p in preview.iterdir()))
        suite = "../../../tools/suite/"
        components = (ROOT / "tools/suite/theme.css").read_text(encoding="utf-8")
        for name in (*screens, *pages):
            text = (preview / name).read_text(encoding="utf-8")
            links = re.findall(r'<link rel="stylesheet" href="([^"]+)">', text)
            sheets = ["tokens.css", "suite.css", "theme.css"] if name in screens else ["tokens.css", "theme.css"]
            self.assertEqual([suite + sheet for sheet in sheets], links, name)
            self.assertNotRegex(text, r"--[\w-]+\s*:", name)
            layout = "\n".join(re.findall(r"<style>(.*?)</style>", text, re.S))
            self.assertEqual([], make_theme.literals(layout), name)
            if name in pages:
                self.assertNotRegex(layout, r"\.(figures|figure|tabs|subtabs|fold)\b(?!-)", name)
                for mark in ('<dl class="figures">', '<span class="figure">', '<nav class="tabs"',
                             '<nav class="subtabs"', '<details class="fold">'):
                    self.assertIn(mark, text, name)
        for selector in (".figures {", ".figure {", ".tabs ul", ".subtabs ul", ".fold {"):
            self.assertIn(selector, components)


if __name__ == "__main__":
    unittest.main()
