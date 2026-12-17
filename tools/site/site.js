// Documentation site of the [wip] suite (docs/spec/docs-site.md): "On this page" highlight, sidebar menu at phone
// width, copy of heading links (R8), table filters (R9) and the code map graph (R7). The search and the theme control
// are the suite bar's (R12, R19). wipSuite (tools/suite/suite.js, docs/spec/suite-bar.md) is loaded before this
// script, for its `fold`. No dependency, no request.
(() => {
  "use strict";
  const ready = (fn) => document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", fn) : fn();
  const { fold } = window.wipSuite;  // tools/suite/suite.js

  // ---- Room under the suite bar -----------------------------------------------------------------------------------
  // The suite bar scrolls away above the sticky top bar: --bar is the part of it still on screen, which the sidebar and
  // the table of contents take off their height (R19).
  function setupBar() {
    const bar = document.querySelector(".suite-bar");
    if (!bar) return;
    const set = () => document.documentElement.style.setProperty("--bar", `${Math.max(0, bar.getBoundingClientRect().bottom)}px`);
    ["scroll", "resize"].forEach((e) => window.addEventListener(e, set, { passive: true }));
    set();
  }

  // ---- "On this page": the heading being read ----------------------------------------------------------------------
  function setupToc() {
    // At phone and tablet width, the table of contents starts folded above the page.
    const box = document.querySelector("details.toc");
    if (box && window.matchMedia("(max-width: 1100px)").matches) box.open = false;
    const links = [...document.querySelectorAll(".toc a")];
    if (!links.length || !("IntersectionObserver" in window)) return;
    const targets = links.map((a) => document.getElementById(decodeURIComponent(a.hash.slice(1)))).filter(Boolean);
    const visible = new Set();
    const update = () => {
      let current = targets.find((t) => visible.has(t));
      if (!current) current = [...targets].reverse().find((t) => t.getBoundingClientRect().top < 120) || targets[0];
      links.forEach((a) => {
        const on = a.hash.slice(1) === current.id;
        a.classList.toggle("active", on);
        if (on) a.setAttribute("aria-current", "location"); else a.removeAttribute("aria-current");
      });
    };
    const observer = new IntersectionObserver((entries) => {
      entries.forEach((e) => e.isIntersecting ? visible.add(e.target) : visible.delete(e.target));
      update();
    }, { rootMargin: "-60px 0px -60% 0px" });
    targets.forEach((t) => observer.observe(t));
  }

  // ---- Sidebar menu at phone width -----------------------------------------------------------------------------------
  function setupMenu() {
    const button = document.querySelector(".menu");
    const sidebar = document.getElementById("sidebar");
    if (!button || !sidebar) return;
    const set = (open) => {
      document.body.classList.toggle("menu-open", open);
      button.setAttribute("aria-expanded", String(open));
      if (open) (sidebar.querySelector("[aria-current=page]") || sidebar.querySelector("a, summary")).focus();
    };
    button.addEventListener("click", () => set(!document.body.classList.contains("menu-open")));
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && document.body.classList.contains("menu-open")) { set(false); button.focus(); }
    });
    document.addEventListener("click", (e) => {
      if (document.body.classList.contains("menu-open") && !sidebar.contains(e.target) && !button.contains(e.target)) set(false);
    });
  }

  // ---- Copy a heading's link -----------------------------------------------------------------------------------------
  function setupAnchors() {
    document.addEventListener("click", (e) => {
      const anchor = e.target.closest("a.anchor");
      if (!anchor || !navigator.clipboard) return;
      const url = new URL(anchor.getAttribute("href"), window.location.href).href;
      navigator.clipboard.writeText(url).then(() => {
        anchor.classList.add("copied");
        setTimeout(() => anchor.classList.remove("copied"), 1500);
      }).catch(() => {});
    });
  }

  // ---- Filters: decision register, code map list ---------------------------------------------------------------------
  function setupFilters() {
    document.querySelectorAll("input[data-filter]").forEach((input) => {
      const name = input.dataset.filter;
      const empty = document.querySelector(`[data-filter-empty="${name}"]`);
      input.addEventListener("input", () => {
        const q = fold(input.value.trim());
        let shown = 0;
        if (name === "register") {
          document.querySelectorAll("table.register tbody tr").forEach((tr) => {
            const hit = !q || fold(tr.dataset.text).includes(q);
            tr.hidden = !hit; shown += hit;
          });
        } else if (name === "modules") {
          const graph = document.getElementById("graph");
          document.querySelectorAll(".mod").forEach((d) => {
            const hit = !q || d.dataset.text.includes(q);
            d.hidden = !hit; shown += hit;
            const node = graph && graph.querySelector(`.node[data-id="${CSS.escape(d.dataset.id)}"]`);
            if (node) node.classList.toggle("hidden", !hit);
          });
        }
        if (empty) empty.hidden = shown > 0;
      });
    });
  }

  // ---- Code map graph ------------------------------------------------------------------------------------------------
  function setupGraph() {
    const graph = document.getElementById("graph");
    const data = document.getElementById("code-data");
    if (!graph || !data) return;
    const model = JSON.parse(data.textContent);
    const deps = new Map(model.modules.map((m) => [m.id, new Set(m.imports)]));
    const users = new Map(model.modules.map((m) => [m.id, new Set()]));
    model.modules.forEach((m) => m.imports.forEach((d) => users.get(d).add(m.id)));
    let current = null;
    function select(id) {
      current = current === id ? null : id;
      graph.classList.toggle("active", current !== null);
      graph.querySelectorAll(".node").forEach((n) => {
        const nid = n.dataset.id;
        n.classList.toggle("self", nid === current);
        n.classList.toggle("on", current !== null && (nid === current || deps.get(current).has(nid) || users.get(current).has(nid)));
        n.setAttribute("aria-pressed", String(nid === current));
      });
      graph.querySelectorAll(".edge").forEach((e) => {
        e.classList.toggle("on", current !== null && (e.dataset.from === current || e.dataset.to === current));
      });
      document.querySelectorAll(".mod").forEach((d) => d.classList.toggle("target", d.dataset.id === current));
      if (current) document.getElementById(current).open = true;
    }
    graph.querySelectorAll(".node").forEach((n) => {
      n.addEventListener("click", () => select(n.dataset.id));
      n.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") { e.preventDefault(); select(n.dataset.id); }
      });
    });
    const target = decodeURIComponent(window.location.hash.slice(1));
    if (target && deps.has(target)) { select(target); document.getElementById(target).scrollIntoView(); }
  }

  ready(() => { setupBar(); setupToc(); setupMenu(); setupAnchors(); setupFilters(); setupGraph(); });
})();
