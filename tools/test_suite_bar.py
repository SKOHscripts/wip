"""Tests of the suite bar and search (docs/spec/suite-bar.md).

The search and theme logic of tools/suite/suite.js runs in Node, which the CI runner has; without Node, those tests
are skipped.
"""

import html
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

import make_portal
import make_site
import suite_bar

SCRIPT = Path(__file__).resolve().parent / "suite" / "suite.js"
NODE = shutil.which("node")
needs_node = unittest.skipUnless(NODE, "node is not installed")
LINKS = [{"site": key, "label": name, "href": url, **({"sub": suite_bar.SUBSITES[key][0],
          "subLabel": f"{name} · specifications"} if key in suite_bar.SUBSITES else {})}
         for key, name, url in suite_bar.SITES]


def node(code, **data):
    """Run `code` in Node with `w` = wipSuite and each keyword as a constant; return what it prints, as JSON."""
    consts = "".join(f"const {name} = {json.dumps(value)};\n" for name, value in data.items())
    program = f"const w = require({json.dumps(str(SCRIPT))}).wipSuite;\n{consts}(async () => {{\n{code}\n}})();"
    done = subprocess.run([NODE, "-e", program], capture_output=True, text=True, timeout=30)
    if done.returncode:
        raise AssertionError(done.stderr)
    return json.loads(done.stdout)


def entry(u, h, x="", i=(), **more):
    return {"u": u, "p": "Page", "s": "Part", "h": h, "x": x, "i": list(i), **more}


class SuiteBarTest(unittest.TestCase):
    def test_bar_markup(self):
        """suite-bar R1, R2, R4, R5: name and links with the current site, hidden field and control, roles, texts."""
        en = suite_bar.bar("hermes", "en", "../../")
        self.assertIn('<a href="https://skohscripts.github.io/wip/" data-site="wip">[wip]</a>', en)
        self.assertIn('<a href="https://skohscripts.github.io/hermes/" data-site="hermes" aria-current="true">HERMES</a>',
                      en)
        self.assertIn('<a href="https://skohscripts.github.io/Kairos/" data-site="Kairos" data-sub="docs/" '
                      'data-sub-label="Kairos · specifications">Kairos</a>', en)
        self.assertEqual(1, en.count("aria-current"))
        self.assertIn('data-site="hermes" data-root="../../"', en)
        # R2: hidden until the script runs; R4: landmark, toggle, combobox, list box, live region, in Tab order.
        self.assertIn('<nav aria-label="[wip] suite">', en)
        self.assertIn('<button class="suite-theme" type="button" aria-pressed="false" hidden>', en)
        self.assertIn('<div class="suite-search" role="search" hidden>', en)
        self.assertIn('role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="suite-results"', en)
        self.assertIn('<div id="suite-results" role="listbox" aria-label="Search results" hidden>', en)
        self.assertIn('role="status" aria-live="polite"', en)
        self.assertLess(en.index("<nav"), en.index("<button"))
        self.assertLess(en.index("<button"), en.index('id="suite-search"'))
        self.assertIn('<label class="suite-hidden" for="suite-search">Search the suite</label>', en)
        self.assertIn('<span class="suite-hidden">Dark theme</span>', en)
        self.assertIn('data-one="1 result" data-many="{n} results" data-none="No result for &quot;{q}&quot;"', en)
        # R1, R5: in French, the portal's French home and French texts; another language reads English.
        fr = suite_bar.bar("wip", "fr", "./")
        self.assertIn('<a href="https://skohscripts.github.io/wip/fr/" data-site="wip" aria-current="true">[wip]</a>', fr)
        for text in ('<nav aria-label="Suite [wip]">', "Rechercher dans la suite", "Résultats de la recherche",
                     'data-one="1 résultat" data-many="{n} résultats" data-none="Aucun résultat pour « {q} »"',
                     "Thème sombre"):
            self.assertIn(text, fr)
        self.assertNotIn(" lang=", en + fr)
        pt = suite_bar.bar("Kairos", "pt", "../")
        self.assertIn('href="https://skohscripts.github.io/wip/" data-site="wip">', pt)
        self.assertIn("Search the suite", pt)

    def test_texts_in_six_languages(self):
        """suite-bar R5: each of the six languages shows its seven texts in the markup, with no lang attribute; every
        language has the English texts' keys and placeholders."""
        english = suite_bar.TEXT["en"]
        self.assertEqual(["en", "fr", "de", "es", "it", "ru"], list(suite_bar.TEXT))
        for language, text in suite_bar.TEXT.items():
            self.assertEqual(set(english), set(text), language)
            self.assertEqual(7, len(text), language)
            for key, value in text.items():
                self.assertTrue(value.strip(), (language, key))
                for placeholder in ("{n}", "{q}"):
                    self.assertEqual(placeholder in english[key], placeholder in value, (language, key))
            bar = suite_bar.bar("hermes", language, "./")
            self.assertNotIn(" lang=", bar, language)
            self.assertIn(f'<nav aria-label="{html.escape(text["suite"])}">', bar, language)
            for key in ("search", "results", "dark"):
                self.assertIn(html.escape(text[key]), bar, (language, key))
            for key, attribute in (("one", "data-one"), ("many", "data-many"), ("none", "data-none")):
                self.assertIn(f'{attribute}="{html.escape(text[key])}"', bar, (language, key))
        de = suite_bar.bar("Kairos", "de", "../")
        self.assertIn('data-none="Kein Ergebnis für „{q}“"', de)
        self.assertIn('<span class="suite-hidden">Dunkles Design</span>', de)
        self.assertIn('data-many="Результатов: {n}"', suite_bar.bar("Kairos", "ru", "../"))

    def test_fallback_carries_lang(self):
        """suite-bar R5: a language with no texts reads English and the bar carries lang="en"; a language it has
        carries none."""
        for language in ("pt", "de-AT", "", "zh"):
            bar = suite_bar.bar("Kairos", language, "../")
            self.assertEqual(1, bar.count(' lang="'), language)
            self.assertIn('<div class="suite-bar" lang="en" data-site="Kairos"', bar, language)
            self.assertIn('<nav aria-label="[wip] suite">', bar, language)
        for language in suite_bar.TEXT:
            self.assertNotIn(" lang=", suite_bar.bar("Kairos", language, "../"), language)

    def test_index_format(self):
        """suite-bar R6: the portal's index and wip's documentation-site index follow the format, under 1.5 MB."""
        portal = make_portal.build()["search-index.json"]
        docs = make_site.build(make_portal.ROOT, "0" * 40, "2026-12-17")[0]["search-index.json"].decode()
        for name, raw in (("portal", portal), ("docs site", docs)):
            index = json.loads(raw)
            self.assertIsInstance(index, list, name)
            self.assertTrue(index, name)
            self.assertLess(len(raw.encode()), 1_500_000, name)
            for e in index:
                self.assertLessEqual({"u", "p", "s", "h", "x", "i"}, set(e), e)
                self.assertLessEqual(set(e), {"u", "p", "s", "h", "x", "i", "l"}, e)
                self.assertTrue(all(isinstance(e[k], str) for k in "upshx"), e)
                self.assertTrue(all(isinstance(i, str) for i in e["i"]), e)
                self.assertNotRegex(e["u"], r"^([a-z][a-z0-9+.-]*:|/)", e)
        self.assertEqual({"en", "fr"}, {e["l"] for e in json.loads(portal)})
        self.assertFalse(any("l" in e for e in json.loads(docs)))  # the HERMES format, unchanged

    def test_stylesheet(self):
        """suite-bar R3, R12: the field alone on its line at phone width, results within the bar, hidden stays hidden;
        the bar's colours are the theme's tokens, whose stylesheet sets color-scheme for a kept choice."""
        files = suite_bar.files()
        css = files["suite/suite.css"]
        self.assertRegex(css, r"@media \(max-width: 40rem\) \{\s*\.suite-search \{ flex-basis: 100%; \}")
        self.assertIn("width: min(var(--results-width), 100%)", css)
        self.assertIn(".suite-bar [hidden] { display: none !important; }", css)
        for token in ("var(--card)", "var(--text)", "var(--accent)", "var(--raised)", "var(--font-mono)"):
            self.assertIn(token, css)
        self.assertNotRegex(css, r"#[0-9a-fA-F]{3,8}\b|--suite-")
        # Dark colours for a dark system unless "light" is kept, and for a kept "dark" (theme R2); no light-dark(),
        # which older browsers turn into unset colours.
        tokens = files["suite/tokens.css"]
        self.assertIn(':root[data-theme="light"] { color-scheme: light; }', tokens)
        self.assertIn(':root[data-theme="dark"] { color-scheme: dark; }', tokens)
        self.assertNotIn("light-dark(", css + tokens)

    @needs_node
    def test_sources_by_origin(self):
        """suite-bar R7, R8, R14, R15: on the suite's origin, the three indexes and the sub-site's, the current site's
        first from its own root; elsewhere, the current site's own and its sub-site's only, from a page of the site and
        from a page of the sub-site (its site's index above its root, the sub-site's group first)."""
        got = node("const O = 'https://skohscripts.github.io';"
                   "console.log(JSON.stringify([w.sources('hermes', '../../', links, O),"
                   " w.sources('Kairos', './', fr, O),"
                   " w.sources('wip', './', links, 'http://localhost:8000'),"
                   " w.sources('Kairos', './', links, 'http://localhost:8000', false),"
                   " w.sources('Kairos', '../../', links, 'http://localhost:8000', true),"
                   " w.sources('Kairos', '../', links, O, true)]));",
                   links=LINKS, fr=[{**LINKS[0], "href": LINKS[0]["href"] + "fr/"}] + LINKS[1:])
        suite, kairos_fr, local, kairos_local, docs_local, docs = got
        pairs = lambda sources: [(s["label"], s["base"]) for s in sources]  # noqa: E731
        self.assertEqual([("HERMES", "../../"), ("[wip]", "/wip/"), ("Kairos", "/Kairos/"),
                          ("Kairos · specifications", "/Kairos/docs/")], pairs(suite))
        self.assertEqual([("Kairos", "./"), ("Kairos · specifications", "./docs/"), ("[wip]", "/wip/"),
                          ("HERMES", "/hermes/")], pairs(kairos_fr))  # the French portal link, read from its root
        self.assertEqual([{"site": "wip", "label": "[wip]", "base": "./"}], local)
        # R8: off the origin, a page of Kairos reads Kairos's two indexes, and nothing of the other sites.
        self.assertEqual([("Kairos", "./"), ("Kairos · specifications", "./docs/")], pairs(kairos_local))
        # R15: a page of the sub-site (root "../../": two folders under the sub-site) finds its site above it.
        self.assertEqual([("Kairos · specifications", "../../"), ("Kairos", "../../../")], pairs(docs_local))
        self.assertEqual([("Kairos · specifications", "../"), ("Kairos", "../../"), ("[wip]", "/wip/"),
                          ("HERMES", "/hermes/")], pairs(docs))

    @needs_node
    def test_results_grouped_by_site(self):
        """suite-bar R9: results grouped by site in the sources' order, ranked, at most 8 per site, each with its
        site's base."""
        hermes = [entry(f"spec/s{n}/", f"Search {n}", "the search field") for n in range(10)]
        hermes.append(entry("spec/sync/#r3", "R3", "search state", ["R3", "sync R3"]))
        wip = [entry("", "[wip]", "a suite of two tools"), entry("progress/#steps", "Steps", "the search across sites")]
        kairos = [entry("download/", "Download", "Android, desktop")]
        got = node("""
            const loaded = [{site: 'wip', label: '[wip]', base: './', index: w.prepare(wip)}, null,
              {site: 'hermes', label: 'HERMES', base: '/hermes/', index: w.prepare(hermes)},
              {site: 'Kairos', label: 'Kairos', base: '/Kairos/', index: w.prepare(kairos)}];
            const groups = w.searchAll(loaded, 'search');
            const exact = w.searchAll(loaded, 'sync r3');
            console.log(JSON.stringify({groups: groups.map((g) => ({site: g.site, base: g.base, total: g.total,
              urls: g.hits.map((h) => h.e.u)})), exact: exact[0].hits[0].e.u,
              snippet: w.snippet('The search field', w.terms('search'))}));
            """, wip=wip, hermes=hermes, kairos=kairos)
        self.assertEqual(["wip", "hermes"], [g["site"] for g in got["groups"]])  # Kairos has no result
        self.assertEqual({"site": "wip", "base": "./", "total": 1, "urls": ["progress/#steps"]}, got["groups"][0])
        self.assertEqual(11, got["groups"][1]["total"])
        self.assertEqual(8, len(got["groups"][1]["urls"]))
        self.assertEqual("spec/s0/", got["groups"][1]["urls"][0])  # heading matches first, then the index's order
        self.assertEqual("spec/sync/#r3", got["exact"])  # an exact ID first
        self.assertEqual("The <mark>search</mark> field", got["snippet"])

    @needs_node
    def test_language_of_entries(self):
        """suite-bar R10: entries in the page's language, in English when the index has none in it, and entries
        without a language always."""
        index = [entry("", "Home", l="en"), entry("fr/", "Accueil", l="fr"), entry("plan/", "Plan")]
        got = node("console.log(JSON.stringify(['fr', 'en', 'de'].map((l) => "
                   "w.language(w.prepare(index), l).map((e) => e.u))));", index=index)
        self.assertEqual([["fr/", "plan/"], ["", "plan/"], ["", "plan/"]], got)

    @needs_node
    def test_failed_index_is_skipped(self):
        """suite-bar R11: a 404, a network error, invalid JSON and a JSON object give no index, and the others still
        answer; an entry that breaks the format is left out alone."""
        good = [entry("a/", "Alpha", "search me"), {"u": "b/", "p": "Bad"}, entry("javascript:alert(1)", "Evil"),
                entry("/abs/", "Absolute"), entry("c/", "Gamma", "search me too", i=[3])]
        got = node("""
            const answers = {
              '/wip/search-index.json': {ok: true, json: async () => good},
              '/hermes/search-index.json': {ok: false, json: async () => { throw new Error('404 page'); }},
              '/Kairos/search-index.json': null,
              '/a/search-index.json': {ok: true, json: async () => { throw new SyntaxError('not JSON'); }},
              '/b/search-index.json': {ok: true, json: async () => ({u: ''})},
            };
            const fetchIndex = async (url) => { if (!answers[url]) throw new TypeError('network'); return answers[url]; };
            const loaded = await Promise.all(['wip', 'hermes', 'Kairos', 'a', 'b'].map((site) =>
              w.load({site, label: site, base: `/${site}/`}, fetchIndex, 'en')));
            console.log(JSON.stringify({loaded: loaded.map((s) => s && s.index.map((e) => e.u)),
              groups: w.searchAll(loaded, 'search').map((g) => g.site), none: w.searchAll([null, null], 'x')}));
            """, good=good)
        self.assertEqual([["a/"], None, None, None, None], got["loaded"])
        self.assertEqual(["wip"], got["groups"])
        self.assertEqual([], got["none"])

    def test_subsite_markup(self):
        """suite-bar R14, R15: the Kairos link of every bar carries the sub-site's folder and its group's name in the
        bar's language (English for another); no other link does; data-in-sub only on a page of the sub-site."""
        words = {"en": "specifications", "fr": "spécifications", "de": "Spezifikationen", "es": "especificaciones",
                 "it": "specifiche", "ru": "спецификации", "pt": "specifications"}
        self.assertEqual(set(suite_bar.TEXT), set(suite_bar.SUBSITES["Kairos"][1]))
        for language, word in words.items():
            for site in ("wip", "hermes", "Kairos"):
                bar = suite_bar.bar(site, language, "../")
                self.assertEqual(1, bar.count("data-sub="), (site, language))
                self.assertIn(f' data-sub="docs/" data-sub-label="Kairos · {word}">Kairos</a>',
                              bar.replace(' aria-current="true"', ""), (site, language))
                self.assertNotIn("data-in-sub", bar)
        self.assertIn('<div class="suite-bar" data-site="Kairos" data-root="../" data-in-sub data-one=',
                      suite_bar.bar("Kairos", "en", "../", sub=True))
        with self.assertRaises(ValueError):
            suite_bar.bar("hermes", "en", "../", sub=True)

    @needs_node
    def test_subsite_groups(self):
        """suite-bar R9, R11, R14, R15: from the portal, a tool's site, a page of Kairos and a page of its sub-site,
        a query that matches both Kairos indexes shows two groups, each limited to 8, each opening its own folder; the
        sub-site's group comes first on its own pages; one index failing leaves the other group."""
        user = [entry(f"fr/p{n}/", f"Search {n}", "search the planner", l="fr") for n in range(10)]
        user += [entry(f"en/p{n}/", f"Search {n}", "search the planner", l="en") for n in range(10)]
        specs = [entry(f"spec/s{n}/", f"Spec {n}", "search engine") for n in range(12)]
        got = node("""
            const pages = {
              portal: ['https://skohscripts.github.io/wip/fr/progress/', 'wip', './../', false, 'fr'],
              hermes: ['https://skohscripts.github.io/hermes/spec/x/', 'hermes', '../../', false, 'en'],
              user: ['https://skohscripts.github.io/Kairos/en/story/', 'Kairos', '../../', false, 'en'],
              docs: ['https://skohscripts.github.io/Kairos/docs/spec/sync/', 'Kairos', '../../', true, 'en'],
              local: ['http://localhost:8000/Kairos/docs/spec/sync/', 'Kairos', '../../', true, 'en'],
            };
            const served = {'/Kairos/search-index.json': user, '/Kairos/docs/search-index.json': specs,
              '/wip/search-index.json': [], '/hermes/search-index.json': []};
            const out = {};
            for (const [name, [url, site, root, inSub, lang]] of Object.entries(pages)) {
              const asked = [];
              const fetchIndex = async (rel) => {
                const path = new URL(rel, url).pathname; asked.push(path);
                if (fail && fail === path || !served[path]) return {ok: false, json: async () => { throw 1; }};
                return {ok: true, json: async () => served[path]};
              };
              const origin = new URL(url).origin;
              const loaded = await Promise.all(w.sources(site, root, links, origin, inSub).map((s) => w.load(s, fetchIndex, lang)));
              out[name] = {asked, groups: w.searchAll(loaded, 'search').map((g) => ({label: g.label, total: g.total,
                shown: g.hits.length, first: new URL(g.base + g.hits[0].e.u, url).pathname}))};
            }
            console.log(JSON.stringify(out));
            """, links=LINKS, user=user, specs=specs, fail=None)
        k, ks = "Kairos", "Kairos · specifications"
        for name in ("portal", "hermes", "user"):
            self.assertEqual(["/Kairos/search-index.json", "/Kairos/docs/search-index.json"],
                             [a for a in got[name]["asked"] if "Kairos" in a], name)
        expected = {
            "portal": [(k, 10, 8, "/Kairos/fr/p0/"), (ks, 12, 8, "/Kairos/docs/spec/s0/")],  # page in French: its entries
            "hermes": [(k, 10, 8, "/Kairos/en/p0/"), (ks, 12, 8, "/Kairos/docs/spec/s0/")],
            "user": [(k, 10, 8, "/Kairos/en/p0/"), (ks, 12, 8, "/Kairos/docs/spec/s0/")],
            "docs": [(ks, 12, 8, "/Kairos/docs/spec/s0/"), (k, 10, 8, "/Kairos/en/p0/")],  # R15: the sub-site first
            "local": [(ks, 12, 8, "/Kairos/docs/spec/s0/"), (k, 10, 8, "/Kairos/en/p0/")],  # R8: off the origin too
        }
        for name, groups in expected.items():
            self.assertEqual(groups, [(g["label"], g["total"], g["shown"], g["first"]) for g in got[name]["groups"]], name)
        self.assertEqual(["/Kairos/docs/search-index.json", "/Kairos/search-index.json"], got["local"]["asked"])
        # R11: one index failing leaves the other group, on a page of each kind.
        for fail, left in (("/Kairos/docs/search-index.json", k), ("/Kairos/search-index.json", ks)):
            again = node("""
                const served = {'/Kairos/search-index.json': user, '/Kairos/docs/search-index.json': specs};
                const fetchIndex = async (rel) => { const path = new URL(rel, 'https://skohscripts.github.io/Kairos/docs/spec/a/').pathname;
                  if (path === fail || !served[path]) throw new TypeError('network');
                  return {ok: true, json: async () => served[path]}; };
                const loaded = await Promise.all(w.sources('Kairos', '../../', links, 'https://skohscripts.github.io', true)
                  .map((s) => w.load(s, fetchIndex, 'en')));
                console.log(JSON.stringify(w.searchAll(loaded, 'search').map((g) => g.label)));
                """, links=LINKS, user=user, specs=specs, fail=fail)
            self.assertEqual([left], again, fail)

    @needs_node
    def test_theme_choice(self):
        """suite-bar R12: a press keeps the other theme, or forgets the choice when the other theme is the system's."""
        got = node("console.log(JSON.stringify([[true, true], [false, false], [true, false], [false, true]]"
                   ".map(([dark, system]) => w.nextTheme(dark, system))));")
        self.assertEqual(["light", "dark", None, None], got)

    @needs_node
    def test_theme_before_first_paint(self):
        """suite-bar R13: the head line applies a kept "dark" or "light", ignores another value, and survives a storage
        that throws; it comes before the stylesheet and the script."""
        head = suite_bar.head("../")
        self.assertTrue(head.startswith('<link rel="stylesheet" href="../suite/tokens.css">\n'
                                        '<link rel="stylesheet" href="../suite/suite.css">\n<script>try{'))
        self.assertTrue(head.endswith('<script src="../suite/suite.js" defer></script>'))
        line = re.fullmatch(r"<script>(.*)</script>", suite_bar.THEME_LINE).group(1)
        got = node("""
            const vm = require('vm');
            const run = (stored) => {
              const root = {dataset: {}};
              const localStorage = {getItem: (key) => {
                if (stored === 'throw') throw new Error('storage disabled');
                return key === 'wip-theme' ? stored : null;
              }};
              vm.runInNewContext(line, {document: {documentElement: root}, localStorage});
              return root.dataset.theme || null;
            };
            console.log(JSON.stringify(['dark', 'light', 'blue', null, 'throw'].map(run)));
            """, line=line)
        self.assertEqual(["dark", "light", None, None, None], got)

    def test_no_third_party_resource(self):
        """suite-bar, non-functional: the bar's files and markup load nothing from another origin, fetch only
        search-index.json, and the bar's script and stylesheet weigh under 20 kB together; the theme's files come with
        them, its fonts from the site itself (theme R8)."""
        files = suite_bar.files()
        self.assertEqual(["suite/suite.css", "suite/suite.js", "suite/theme.css", "suite/tokens.css"], sorted(files))
        markup = suite_bar.head("./") + suite_bar.bar("wip", "en", "./")
        for name, content in [*files.items(), ("markup", markup)]:
            fonts = name == "suite/tokens.css"  # the theme's own fonts, at addresses relative to it
            for pattern in (r'<script[^>]+src="(https?:)?//', r'<link[^>]+href="(https?:)?//', r'<img[^>]+src="(https?:)?//',
                            r"url\(\s*[\"']?(https?:)?//" if fonts else r"url\(", r"@import",
                            r"@font-face[^}]*url\(\s*(?![\"']?fonts/)" if fonts else r"@font-face",
                            r"fetch\(\s*[\"'`]https?:"):
                self.assertIsNone(re.search(pattern, content), f"{name}: {pattern}")
        self.assertEqual(['fetch(url)'], re.findall(r"fetch\([^)]*\)", files["suite/suite.js"]))
        self.assertIn('fetchIndex(source.base + "search-index.json")', files["suite/suite.js"])
        self.assertLess(len((files["suite/suite.css"] + files["suite/suite.js"]).encode()), 20_000)


if __name__ == "__main__":
    unittest.main()
