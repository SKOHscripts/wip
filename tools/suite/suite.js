// Suite bar and search of the [wip] suite (docs/spec/suite-bar.md): the search engine, shared by the bar and the
// documentation site (docs/spec/docs-site.md R12), the search across the three sites and the light or dark choice. No
// dependency, no build step, no request but the sites' search-index.json on the page's own origin. In the browser it
// defines the global wipSuite and sets up the page's .suite-bar, if any; in Node, the module's exports
// (tools/test_suite_bar.py).
((exports) => {
  "use strict";
  const fold = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
  const escapeHtml = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const terms = (query) => fold(query.trim()).split(/\s+/).filter(Boolean);

  // suite-bar § Search index: the required keys and their types. A `u` with a scheme or a leading "/" is refused: it is
  // put after a site's root in a link, where "javascript:" would run.
  const valid = (e) => e !== null && typeof e === "object" && ["u", "p", "s", "h", "x"].every((k) => typeof e[k] === "string")
    && Array.isArray(e.i) && e.i.every((id) => typeof id === "string") && !/^([a-z][a-z0-9+.-]*:|\/)/i.test(e.u);

  // suite-bar R11: the entries that follow the format, each with its folded text; null when the index is not an array.
  function prepare(data) {
    if (!Array.isArray(data)) return null;
    return data.filter(valid).map((e) => ({ ...e, hay: fold([e.p, e.h, e.x, e.i.join(" ")].join(" ")),
      head: fold(e.h + " " + e.p), ids: e.i.map(fold) }));
  }

  function snippet(text, terms) {
    const folded = fold(text);
    let at = -1;
    for (const t of terms) { const i = folded.indexOf(t); if (i >= 0 && (at < 0 || i < at)) at = i; }
    const start = Math.max(0, at - 60), end = Math.min(text.length, (at < 0 ? 0 : at) + 140);
    let out = (start > 0 ? "…" : "") + text.slice(start, end) + (end < text.length ? "…" : "");
    out = escapeHtml(out);
    const pattern = terms.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
    if (!pattern) return out;
    // Highlight on the folded text, so that accents do not hide a match.
    const raw = out, f = fold(raw), re = new RegExp(pattern, "g");
    let html = "", last = 0, m;
    while ((m = re.exec(f)) !== null) {
      if (!m[0]) { re.lastIndex++; continue; }
      html += raw.slice(last, m.index) + "<mark>" + raw.slice(m.index, m.index + m[0].length) + "</mark>";
      last = m.index + m[0].length;
    }
    return html + raw.slice(last);
  }

  // suite-bar § Ranking (docs-site R12): every word must match; an exact ID first, then headings.
  function search(index, query) {
    const q = fold(query.trim());
    const words = terms(query);
    if (!words.length) return [];
    const hits = [];
    index.forEach((e, n) => {
      if (!words.every((t) => e.hay.includes(t))) return;
      let score = 0;
      if (e.ids.includes(q)) score += 1000;  // exact ID or file name first
      else if (e.ids.some((id) => words.includes(id))) score += 400;
      for (const t of words) {
        if (e.head.includes(t)) score += 20;
        score += Math.min(5, e.hay.split(t).length - 1);
      }
      hits.push({ e, score, n });
    });
    hits.sort((a, b) => b.score - a.score || a.n - b.n);
    return hits;
  }

  // ---- Across the sites -----------------------------------------------------------------------------------------------
  const PER_SITE = 8;

  // suite-bar R7, R8, R14, R15: the current site's index from its own root, first; the bar's other sites only when they
  // share the page's origin, from their root (the first folder of their address: the French portal link is /wip/fr/).
  // A site's sub-site follows it, at the folder its link names; on a page of the sub-site (`inSub`), it comes first and
  // the site's index is above the page's root, one "../" per folder of the sub-site's.
  function sources(site, root, links, origin, inSub) {
    const list = [];
    for (const link of links) {
      const url = new URL(link.href);
      const here = link.site === site;
      if (!here && url.origin !== origin) continue;
      const up = link.sub && inSub && here ? "../".repeat(link.sub.split("/").length - 1) : "";
      const base = here ? root + up : `/${url.pathname.split("/")[1]}/`;
      const main = { site: link.site, label: link.label, base };
      const sub = link.sub && { site: link.site, label: link.subLabel, base: up ? root : base + link.sub };
      const group = sub ? (up ? [sub, main] : [main, sub]) : [main];
      if (here) list.unshift(...group); else list.push(...group);
    }
    return list;
  }

  // suite-bar R10: entries in the page's language, or in English when the index has none in it; entries without one.
  function language(index, lang) {
    const shown = index.some((e) => e.l === lang) ? lang : "en";
    return index.filter((e) => typeof e.l !== "string" || e.l === shown);
  }

  // suite-bar R11: the source with its index, or null when the index cannot be read. Never rejects.
  function load(source, fetchIndex, lang) {
    return Promise.resolve()
      .then(() => fetchIndex(source.base + "search-index.json"))
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        const index = prepare(data);
        return index ? { ...source, index: language(index, lang) } : null;
      })
      .catch(() => null);
  }

  // suite-bar R9: per loaded source, in order, its best results.
  function searchAll(loaded, query) {
    return loaded.filter(Boolean).map((s) => {
      const hits = search(s.index, query);
      return { site: s.site, label: s.label, base: s.base, hits: hits.slice(0, PER_SITE), total: hits.length };
    }).filter((group) => group.total > 0);
  }

  // suite-bar R12: the value to keep after a press, or null when the other theme is the system's.
  const nextTheme = (dark, systemDark) => (dark === systemDark ? (dark ? "light" : "dark") : null);

  // ---- The bar ---------------------------------------------------------------------------------------------------------
  const KEY = "wip-theme";

  function setupTheme(button) {
    const root = document.documentElement;
    const system = window.matchMedia("(prefers-color-scheme: dark)");
    const dark = () => (root.dataset.theme ? root.dataset.theme === "dark" : system.matches);
    const show = () => button.setAttribute("aria-pressed", String(dark()));
    button.addEventListener("click", () => {
      const keep = nextTheme(dark(), system.matches);
      if (keep) root.dataset.theme = keep; else delete root.dataset.theme;
      try {
        if (keep) localStorage.setItem(KEY, keep); else localStorage.removeItem(KEY);
      } catch (e) { /* storage refused (R13): the choice holds for this page only */ }
      show();
    });
    system.addEventListener("change", show);
    show();
    button.hidden = false;
  }

  function setupSearch(bar) {
    const box = bar.querySelector(".suite-search");
    const input = bar.querySelector("#suite-search");
    const list = bar.querySelector("#suite-results");
    const status = bar.querySelector("#suite-status");
    const links = [...bar.querySelectorAll("nav a[data-site]")].map((a) => ({ site: a.dataset.site, label: a.textContent, href: a.href, sub: a.dataset.sub, subLabel: a.dataset.subLabel }));
    const all = sources(bar.dataset.site, bar.dataset.root, links, window.location.origin, "inSub" in bar.dataset);
    const loaded = all.map(() => null);
    let started = false, settled = 0, options = [], active = -1;

    function start() {
      if (started) return;
      started = true;
      all.forEach((source, k) => load(source, (url) => fetch(url), document.documentElement.lang).then((got) => {
        loaded[k] = got; settled++;
        if (input.value.trim()) run();
      }));
    }

    function close() {
      list.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant");
      active = -1;
    }

    function move(to) {
      if (!options.length) return;
      if (active >= 0) options[active].setAttribute("aria-selected", "false");
      active = (to + options.length) % options.length;
      const option = options[active];
      option.setAttribute("aria-selected", "true");
      input.setAttribute("aria-activedescendant", option.id);
      option.scrollIntoView({ block: "nearest" });
    }

    function run() {
      const query = input.value;
      if (!query.trim()) { close(); list.innerHTML = ""; status.textContent = ""; return; }
      start();
      if (!loaded.some(Boolean) && settled < all.length) return;  // the first index is on its way
      const words = terms(query);
      const none = bar.dataset.none.replace("{q}", query.trim());
      let html = "", id = 0, total = 0;
      for (const group of searchAll(loaded, query)) {
        total += group.total;
        html += `<div role="group" aria-label="${escapeHtml(group.label)}"><p class="suite-group" aria-hidden="true">${escapeHtml(group.label)}</p>`;
        for (const { e } of group.hits) {
          const where = e.h === e.p ? escapeHtml(e.p) : `${escapeHtml(e.h)} <span>· ${escapeHtml(e.p)}</span>`;
          html += `<a role="option" id="suite-result-${id++}" aria-selected="false" href="${escapeHtml(group.base + e.u)}">` +
            `<span class="suite-where">${where}</span><span class="suite-snippet">${snippet(e.x, words)}</span></a>`;
        }
        html += "</div>";
      }
      list.innerHTML = total ? html : `<p class="suite-empty">${escapeHtml(none)}</p>`;
      options = [...list.querySelectorAll("[role=option]")];
      active = -1;
      list.hidden = false;
      input.setAttribute("aria-expanded", "true");
      status.textContent = !total ? none : total === 1 ? bar.dataset.one : bar.dataset.many.replace("{n}", String(total));
    }

    input.addEventListener("focus", start, { once: true });
    input.addEventListener("input", run);
    input.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") { e.preventDefault(); if (list.hidden) run(); move(active + 1); }
      else if (e.key === "ArrowUp") { e.preventDefault(); move(active - 1); }
      else if (e.key === "Enter") {
        const target = options[active >= 0 ? active : 0];
        if (target && !list.hidden) { e.preventDefault(); window.location.href = target.href; close(); }
      } else if (e.key === "Escape") { if (!list.hidden) { e.preventDefault(); close(); } else input.blur(); }
    });
    list.addEventListener("mousedown", (e) => e.preventDefault());  // keep the focus in the field while clicking
    list.addEventListener("click", () => close());
    input.addEventListener("blur", () => setTimeout(close, 100));
    document.addEventListener("keydown", (e) => {
      const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement.tagName) || document.activeElement.isContentEditable;
      if (e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) { e.preventDefault(); input.focus(); }
    });
    box.hidden = false;
  }

  if (typeof document !== "undefined") {
    const go = () => {
      const bar = document.querySelector(".suite-bar");
      if (bar) { setupTheme(bar.querySelector(".suite-theme")); setupSearch(bar); }
    };
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", go); else go();
  }

  exports.wipSuite = { fold, escapeHtml, terms, prepare, search, snippet, sources, language, load, searchAll, nextTheme };
})(typeof module === "object" ? module.exports : window);
