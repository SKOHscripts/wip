"""The suite bar of [wip]: the markup each page carries and the files each site serves.

Spec: docs/spec/suite-bar.md. Standard library only: the portal (tools/make_portal.py) imports it, and so can the
documentation-site generator and the Kairos site's script, from the wip they pin.

    files = suite_bar.files()            # {"suite/suite.css": ..., "suite/suite.js": ...}, served at the site's root
    fonts = suite_bar.fonts()            # {"suite/fonts/...woff2": bytes, ...}, served at the site's root
    suite_bar.head("../")                # in <head>, before the site's own stylesheet
    suite_bar.bar("wip", "fr", "../")    # first in <body>
"""

import html
from pathlib import Path

SUITE_DIR = Path(__file__).resolve().parent / "suite"
ORIGIN = "https://skohscripts.github.io"
# suite-bar § Business rules: key, name and address of each site, in the bar's order. Pages paths keep the
# repository's case: /Kairos/, never /kairos/.
SITES = (("wip", "[wip]", f"{ORIGIN}/wip/"), ("hermes", "HERMES", f"{ORIGIN}/hermes/"),
         ("Kairos", "Kairos", f"{ORIGIN}/Kairos/"))
# suite-bar R14: a site's sub-site, the folder the documentation-site generator builds under its address, and the word
# that names its group ("Kairos · specifications") in each of the bar's languages.
SUBSITES = {"Kairos": ("docs/", {"en": "specifications", "fr": "spécifications", "de": "Spezifikationen",
                                 "es": "especificaciones", "it": "specifiche", "ru": "спецификации"})}
TEXT = {
    "en": {"suite": "[wip] suite", "search": "Search the suite", "results": "Search results", "one": "1 result",
           "many": "{n} results", "none": 'No result for "{q}"', "dark": "Dark theme"},
    "fr": {"suite": "Suite [wip]", "search": "Rechercher dans la suite", "results": "Résultats de la recherche",
           "one": "1 résultat", "many": "{n} résultats", "none": "Aucun résultat pour « {q} »",
           "dark": "Thème sombre"},
    # Words of the Kairos app and site for the same notions (theme_dark, filter_search), reviewed in #45. Russian has
    # three plural forms: its "several" puts the number after a colon, right for every n.
    "de": {"suite": "[wip]-Suite", "search": "In der Suite suchen", "results": "Suchergebnisse",
           "one": "1 Ergebnis", "many": "{n} Ergebnisse", "none": "Kein Ergebnis für „{q}“",
           "dark": "Dunkles Design"},
    "es": {"suite": "Suite [wip]", "search": "Buscar en la suite", "results": "Resultados de la búsqueda",
           "one": "1 resultado", "many": "{n} resultados", "none": "Ningún resultado para «{q}»",
           "dark": "Tema oscuro"},
    "it": {"suite": "Suite [wip]", "search": "Cerca nella suite", "results": "Risultati della ricerca",
           "one": "1 risultato", "many": "{n} risultati", "none": "Nessun risultato per «{q}»",
           "dark": "Tema scuro"},
    "ru": {"suite": "Набор [wip]", "search": "Искать в наборе", "results": "Результаты поиска",
           "one": "1 результат", "many": "Результатов: {n}", "none": "Нет результатов для «{q}»",
           "dark": "Темная тема"},
}
# suite-bar R13: applies a kept choice before the first paint; a refused storage leaves the system's theme.
THEME_LINE = ('<script>try{var t=localStorage.getItem("wip-theme");'
              'if(t==="light"||t==="dark")document.documentElement.dataset.theme=t}catch(e){}</script>')
MOON = ('<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"><path fill="currentColor" '
        'd="M20.5 14.6A8.5 8.5 0 0 1 9.4 3.5a8.5 8.5 0 1 0 11.1 11.1z"/></svg>')


def files():
    """suite-bar § Interfaces: the component's files, as {served path: text}, under suite/ at the site's root: the bar's
    script and stylesheet, and the theme's tokens and components (theme R7)."""
    return {f"suite/{p.name}": p.read_text(encoding="utf-8") for p in sorted(SUITE_DIR.iterdir()) if p.is_file()}


def fonts():
    """theme R8: the theme's fonts and their licence, as {served path: bytes}, under suite/fonts/ at the site's root,
    where tokens.css finds them. A site that serves only files() shows the system's monospace instead."""
    return {f"suite/fonts/{p.name}": p.read_bytes() for p in sorted((SUITE_DIR / "fonts").iterdir()) if p.is_file()}


def head(root):
    """suite-bar R13: the theme's tokens (theme R7), the bar's stylesheet, the line that applies a kept choice, and the
    deferred script. `root` is the relative address of the site's root from the page ("./", "../")."""
    root = html.escape(root)
    return (f'<link rel="stylesheet" href="{root}suite/tokens.css">\n<link rel="stylesheet" href="{root}suite/suite.css">\n'
            f'{THEME_LINE}\n'
            f'<script src="{root}suite/suite.js" defer></script>')


def bar(site, language, root, sub=False):
    """suite-bar R1, R2, R4, R5: the bar of a page of `site` ("wip", "hermes" or "Kairos") in `language` (its
    <html lang>); the field and the theme control stay hidden until the script runs. A language with no texts reads
    English and says so with lang="en" (R5). `sub`: the page is in the site's sub-site (R15)."""
    if sub and site not in SUBSITES:
        raise ValueError(f"{site} has no sub-site")
    text = TEXT.get(language, TEXT["en"])
    fallback = ' lang="en"' if language not in TEXT else ""
    e = html.escape
    links = []
    for key, name, url in SITES:
        if key == "wip" and language == "fr":
            url += "fr/"
        current = ' aria-current="true"' if key == site else ""
        if key in SUBSITES:  # R14: the folder and the group's name, for the pages of every site
            folder, words = SUBSITES[key]
            current += f' data-sub="{folder}" data-sub-label="{e(name)} · {e(words.get(language, words["en"]))}"'
        links.append(f'<a href="{url}" data-site="{key}"{current}>{e(name)}</a>')
    return f"""<div class="suite-bar"{fallback} data-site="{e(site)}" data-root="{e(root)}"{" data-in-sub" if sub else ""} data-one="{e(text['one'])}" \
data-many="{e(text['many'])}" data-none="{e(text['none'])}">
<nav aria-label="{e(text['suite'])}">{"".join(links)}</nav>
<button class="suite-theme" type="button" aria-pressed="false" hidden>{MOON}<span class="suite-hidden">\
{e(text['dark'])}</span></button>
<div class="suite-search" role="search" hidden>
<label class="suite-hidden" for="suite-search">{e(text['search'])}</label>
<input id="suite-search" type="search" placeholder="{e(text['search'])}" autocomplete="off" spellcheck="false" \
role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="suite-results">
<div id="suite-results" role="listbox" aria-label="{e(text['results'])}" hidden></div>
<p id="suite-status" class="suite-hidden" role="status" aria-live="polite"></p>
</div>
</div>"""
