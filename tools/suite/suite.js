// Suite bar and search of the [wip] suite (docs/spec/suite-bar.md): the search engine, shared by the bar and the
// documentation site (docs/spec/docs-site.md R12). No dependency, no build step. In the browser it defines the global
// wipSuite; in Node, the module's exports (tools/test_suite_bar.py).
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

  exports.wipSuite = { fold, escapeHtml, terms, prepare, search, snippet };
})(typeof module === "object" ? module.exports : window);
