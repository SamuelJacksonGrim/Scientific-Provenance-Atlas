"use strict";
// Pure functions first, so tests can run them in Node against the Python rules.
function fold(value) {
  return String(value).normalize("NFKD").replace(/\p{M}/gu, "").toLowerCase()
    .replace(/[łøđðæœı]/g, c => ({ "ł": "l", "ø": "o", "đ": "d", "ð": "d", "æ": "ae", "œ": "oe", "ı": "i" })[c]);
}
function terms(value) {
  return fold(value).split(/[^\p{L}\p{N}]+/u).filter(Boolean);
}
// Identity form of a DOI, arXiv ID, ISBN, PMID or publisher address, else null.
function exactIdentifier(value) {
  const s = value.trim();
  const doi = s.replace(/^(?:https?:\/\/(?:dx\.)?doi\.org\/|doi:\s*)/i, "");
  if (/^10\.\d{4,9}\/\S+$/.test(doi)) {
    const d = doi.toLowerCase(), viaDoi = d.match(/^10\.48550\/arxiv\.(\S+)$/);
    return viaDoi ? "arxiv:" + viaDoi[1].replace(/v\d+$/, "") : d;
  }
  const arxiv = s.replace(/^(?:https?:\/\/(?:www\.)?arxiv\.org\/(?:abs|pdf|html)\/|arxiv:\s*)/i, "").replace(/\.pdf$/i, "");
  if (/^(?:\d{4}\.\d{4,5}|[a-z][a-z.\-]+\/\d{7})(?:v\d+)?$/i.test(arxiv)) return "arxiv:" + arxiv.toLowerCase().replace(/v\d+$/, "");
  if (/^isbn:/i.test(s)) return "isbn:" + s.slice(5).replace(/[\s-]/g, "");
  if (/^pmid:\s*\d+$/i.test(s)) return "pmid:" + Number(s.replace(/\D/g, ""));
  if (/^https:\/\//i.test(s)) return "url:" + s.slice(8).replace("/paper_files/paper/", "/paper/");
  return null;
}
function identityOf(paper) {
  return paper.identifier.startsWith("arxiv:") ? paper.identifier.replace(/v\d+$/, "") : paper.identifier;
}
// Returns {papers, exact}. An identifier is looked up exactly and never searched as text.
function search(papers, query) {
  const text = query.q || "";
  const inside = (list, want) => !want || list.some(t => t === want || t.startsWith(want + "/"));
  const kept = papers.filter(p => (!query.state || p.state === query.state)
    && inside(p.subjects, query.subject) && inside(p.mechanisms, query.mechanism)
    && (!query.from || p.year >= Number(query.from)) && (!query.to || p.year <= Number(query.to)));
  const id = exactIdentifier(text);
  if (id) return { papers: kept.filter(p => identityOf(p) === id), exact: true };
  const wanted = terms(text);
  const found = kept.filter(p => {
    const hay = " " + terms([p.title, ...p.authors, p.year, ...p.subject_labels, ...p.mechanism_labels,
      p.contribution].join(" ")).join(" ");
    return wanted.every(t => hay.includes(" " + t));
  });
  const phrase = terms(text).join(" ");
  const inTitle = p => phrase && terms(p.title).join(" ").includes(phrase) ? 0 : 1;
  return { papers: found.sort((a, b) => inTitle(a) - inTitle(b)), exact: false };
}
if (typeof module !== "undefined") module.exports = { fold, terms, exactIdentifier, search };

if (typeof document !== "undefined") {
  const form = document.getElementById("search-form"), results = document.getElementById("results"),
    status = document.getElementById("status");
  const add = (parent, tag, text, cls) => {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    parent.append(el);
    return el;
  };
  const show = p => {
    const card = add(results, "article", "", "card"), link = add(add(card, "h3"), "a", p.title);
    link.href = "papers/" + p.id + ".html";
    const more = p.authors.length > 4 ? " and " + (p.authors.length - 4) + " more" : "";
    add(card, "p", p.authors.slice(0, 4).join(", ") + more + " · " + p.year, "meta");
    add(card, "p", p.contribution);
    const meta = add(card, "p", "", "meta");
    add(meta, "span", p.label, "badge " + p.state);
    meta.append(" " + p.coverage);
  };
  if (form) {
    const read = () => Object.fromEntries([...new FormData(form)].filter(([, v]) => v !== ""));
    const fill = () => {
      const params = new URLSearchParams(location.search);
      for (const el of form.elements) if (el.name) el.value = params.get(el.name) || "";
    };
    fetch("search-index.json").then(r => { if (!r.ok) throw Error("index unavailable"); return r.json(); }).then(data => {
      const render = () => {
        const found = search(data.papers, read()), n = found.papers.length;
        results.replaceChildren();
        status.textContent = n ? n + (n === 1 ? " paper" : " papers")
          : found.exact ? "No paper in the library has that identifier." : "No papers match. Try fewer words or clear a filter.";
        found.papers.forEach(show);
      };
      const update = () => {
        const params = new URLSearchParams(read()).toString();
        history.replaceState(null, "", params ? "?" + params : location.pathname);
        render();
      };
      form.addEventListener("input", update);
      form.addEventListener("submit", e => { e.preventDefault(); update(); });
      addEventListener("popstate", () => { fill(); render(); });
      fill();
      render();
    }).catch(() => { status.textContent = "Search is unavailable. Browse by subject or mechanism instead."; });
  }
}
