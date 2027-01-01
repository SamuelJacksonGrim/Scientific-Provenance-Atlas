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
// --- Ranked search (BM25 over weighted fields) ----------------------------------------------
const FIELDS = { title: 3, authors: 2, concepts: 2, subjects: 1, contribution: 1 };
const K1 = 1.2, B = 0.75;
// How much a match counts when it is not the reader's exact word.
const PLURAL = 0.95, STEM = 0.8, PREFIX = 0.7, TYPO = 0.6;
// The reader named a concept. The paper is filed under it, or uses another of its names; is filed under a
// narrower concept; or is filed only under the broader one.
const CONCEPT = 0.8, NARROWER = 0.7, BROADER = 0.5;
// A paper must match this share of the query's information, and this share of the best paper's share.
const MIN_COVERAGE = 0.45, MIN_RELATIVE = 0.65;
// Short of that, a paper is only a possible match: shown apart, and only to fill a short list. It must still match this
// many of the reader's words as written, and this share of the query's information.
const SHORT_LIST = 5, POSSIBLE_WORDS = 2, POSSIBLE_COVERAGE = 0.15;
// Words that ask rather than describe a subject. "not" and "no" stay: they change what a title means.
const COMMON = new Set(("a an the and or of in on for to with by as at from is are was were be been do does did can could "
  + "how what when where which who why it its this that these those there some any i we you they "
  + "about into between together than then more most much many other each need needs needed get gets make makes made use uses "
  + "used using happen happens").split(" "));

const singular = t => t.length > 3 && /[^aiosu]s$/.test(t) ? t.slice(0, -1) : t;
// Shared root of erase, erased, erasing and erasure. Too short a root is no evidence, so it is left alone.
const root = t => { const r = t.replace(/(?:ings?|ions?|ures?|ages?|ers?|ed|es|e|s)$/, ""); return r.length > 3 ? r : t; };

// Edits needed to turn one word into the other, counting a swap of neighbours as one. Stops above `most`.
function edits(a, b, most) {
  if (Math.abs(a.length - b.length) > most) return most + 1;
  let before = [], last = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const now = [i];
    for (let j = 1; j <= b.length; j++) {
      now[j] = Math.min(last[j] + 1, now[j - 1] + 1, last[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) now[j] = Math.min(now[j], before[j - 2] + 1);
    }
    if (Math.min(...now) > most) return most + 1;
    [before, last] = [last, now];
  }
  return last[b.length];
}

const built = new WeakMap();
function indexOf(papers, concepts) {
  if (built.has(papers)) return built.get(papers);
  const docs = papers.map(p => ({ title: [p.title], authors: [...p.authors, p.year], concepts: p.concept_names,
    subjects: p.subject_labels, contribution: [p.contribution] }));
  const average = {}, postings = new Map();
  for (const f in FIELDS) {
    docs.forEach(d => { d[f] = terms(d[f].join(" ")); });
    average[f] = docs.reduce((n, d) => n + d[f].length, 0) / (docs.length || 1) || 1;
  }
  docs.forEach((d, i) => {
    for (const f in FIELDS) for (const t of d[f]) {
      if (!postings.has(t)) postings.set(t, new Map());
      const at = postings.get(t);
      at.set(i, (at.get(i) || 0) + FIELDS[f] / (1 - B + B * d[f].length / average[f]));
    }
  });
  const named = new Map(), text = docs.map(d => " " + [...d.title, "|", ...d.contribution].map(singular).join(" ") + " ");
  const key = name => terms(name).map(singular).join(" ");
  for (const c of concepts) {
    const worth = new Map(), names = c.names.map(key);
    papers.forEach((p, i) => {
      if (p.concepts.includes(c.tag) || names.some(n => text[i].includes(" " + n + " "))) worth.set(i, CONCEPT);
      else if (p.mechanisms.includes(c.tag)) worth.set(i, NARROWER);
      else if (p.concepts.some(t => c.broader.includes(t))) worth.set(i, BROADER);
    });
    for (const n of names) named.set(n, { concept: c, worth });
    for (const kind of c.kinds) {
      const n = key(kind);
      named.set(n, { concept: c, kind, worth: new Map(papers.flatMap((p, i) =>
        text[i].includes(" " + n + " ") ? [[i, CONCEPT]] : p.concepts.includes(c.tag) ? [[i, BROADER]] : [])) });
    }
  }
  const index = { postings, named, size: papers.length };
  built.set(papers, index);
  return index;
}

// Index words that a reader's word may stand for, with how much each counts.
function meanings(word, index) {
  const found = new Map();
  for (const t of index.postings.keys()) {
    if (t === word) found.set(t, 1);
    else if (singular(t) === singular(word)) found.set(t, PLURAL);
    else if (word.length > 4 && root(t) === root(word)) found.set(t, STEM);
    else if (word.length > 2 && !/\d/.test(word) && t.startsWith(word)) found.set(t, PREFIX);
  }
  if (found.size || word.length < 5 || /\d/.test(word)) return { found };
  // Only a word that matches nothing is treated as a misspelling, and only the nearest words are used.
  let most = word.length < 8 ? 1 : 2, near = [];
  for (const t of index.postings.keys()) {
    if (t.length < 4 || /\d/.test(t)) continue;
    const n = edits(word, t, most);
    if (n < most) { most = n; near = []; }
    if (n === most) near.push(t);
  }
  near.forEach(t => found.set(t, TYPO));
  return { found, corrected: near };
}

// Concepts the reader named, longest name first, so "short-term memory" is not read inside "long short-term memory".
function namedConcepts(words, index) {
  const found = [], stems = words.map(singular);
  for (let i = 0; i < words.length; i++) {
    for (let j = Math.min(words.length, i + 6); j > i; j--) {
      const hit = index.named.get(stems.slice(i, j).join(" "));
      if (hit) { found.push({ ...hit, words: words.slice(i, j) }); i = j - 1; break; }
    }
  }
  return found;
}

function rank(papers, text, concepts) {
  const index = indexOf(papers, concepts), named = namedConcepts(terms(text), index), via = new Map();
  const all = [...new Set(terms(text))], wanted = all.filter(t => !COMMON.has(t));
  const words = wanted.length ? wanted : all, scores = new Map(), corrections = [], unknown = [];
  let total = 0;
  for (const word of words) {
    const idea = named.filter(c => c.words.includes(word));
    const { found, corrected } = idea.length && !index.postings.has(word) ? { found: new Map() } : meanings(word, index), hits = new Map();
    if (corrected && corrected.length) corrections.push({ from: word, to: corrected.sort() });
    for (const [t, worth] of found) for (const [i, weight] of index.postings.get(t)) {
      const h = hits.get(i) || { weight: 0, worth: 0 };
      hits.set(i, { weight: Math.max(h.weight, weight * worth), worth: Math.max(h.worth, worth) });
    }
    for (const c of idea) for (const [i, worth] of c.worth) {
      const h = hits.get(i) || { weight: 0, worth: 0 };
      if (worth > h.worth) via.set(papers[i], c.kind || c.concept.label);
      hits.set(i, { weight: Math.max(h.weight, FIELDS.concepts * worth), worth: Math.max(h.worth, worth) });
    }
    if (!hits.size) unknown.push(word);
    const idf = Math.log(1 + (index.size - hits.size + 0.5) / (hits.size + 0.5));
    total += idf;
    for (const [i, h] of hits) {
      const s = scores.get(i) || { score: 0, coverage: 0, matched: [] };
      if (!corrected) s.matched.push(word);  // a guessed spelling is not a word the reader used
      scores.set(i, { score: s.score + idf * h.weight * (K1 + 1) / (h.weight + K1), coverage: s.coverage + idf * h.worth, matched: s.matched });
    }
  }
  const best = Math.max(0, ...[...scores.values()].map(s => s.coverage));
  const phrase = terms(text).join(" ");
  const place = p => {  // the exact title first, then titles that contain the whole phrase
    const title = terms(p.title).join(" ");
    return title === phrase ? 2 : words.length > 1 && (" " + title + " ").includes(" " + phrase + " ") ? 1 : 0;
  };
  const direct = s => s.coverage / total >= MIN_COVERAGE && s.coverage >= MIN_RELATIVE * best;
  const different = matched => new Set(matched.map(w => root(singular(w)))).size;  // "learn" and "learned" are one word
  const partly = s => !direct(s) && different(s.matched) >= POSSIBLE_WORDS && s.coverage / total >= POSSIBLE_COVERAGE;
  const ordered = fits => [...scores].filter(([, s]) => fits(s)).map(([i, s]) => ({ i, score: s.score, place: place(papers[i]), matched: s.matched }))
    .sort((a, b) => b.place - a.place || b.score - a.score || a.i - b.i);
  return { corrections, unknown, words: words.length, via, named, papers: ordered(direct).map(x => papers[x.i]),
    possible: ordered(partly).map(x => ({ paper: papers[x.i], matched: x.matched, missing: words.filter(w => !x.matched.includes(w)) })) };
}

function identityOf(paper) {
  return paper.identifier.startsWith("arxiv:") ? paper.identifier.replace(/v\d+$/, "") : paper.identifier;
}
// Returns {papers, possible, exact}. `papers` are direct matches; `possible` are weaker and never mixed in. An identifier is looked up exactly and never searched as text.
// Retracted papers are included unless the reader says otherwise. `stands` is false once a paper was retracted, withdrawn or removed.
function visible(paper, retracted) {
  return !retracted || (retracted === "exclude" ? paper.stands !== false : paper.stands === false);
}
function search(papers, query, concepts = []) {
  const text = query.q || "";
  const inside = (list, want) => !want || list.some(t => t === want || t.startsWith(want + "/"));
  const kept = papers.filter(p => (!query.state || p.state === query.state)
    && inside(p.subjects, query.subject) && inside(p.mechanisms, query.mechanism)
    && visible(p, query.retracted)
    && (!query.from || p.year >= Number(query.from)) && (!query.to || p.year <= Number(query.to)));
  const id = exactIdentifier(text);
  if (id) return { papers: kept.filter(p => identityOf(p) === id), exact: true, corrections: [], possible: [] };
  if (!terms(text).length) return { papers: text.trim() ? [] : kept, exact: false, corrections: [], possible: [] };
  // Rank against the whole library, then filter, so a filter never changes what a word is worth.
  const allowed = new Set(kept), { papers: all, possible, ...more } = rank(papers, text, concepts);
  const found = all.filter(p => allowed.has(p));
  return { papers: found, possible: possible.filter(x => allowed.has(x.paper)).slice(0, Math.max(0, SHORT_LIST - found.length)), exact: false, ...more };
}
// Papers one step from the best direct results, each with its reason. Never merged into the results themselves.
const SEEDS = 3, MAX_CONNECTED = 5;
function connected(found, graph, papers) {
  const shown = new Set(found.map(p => p.id)), byId = new Map(papers.map(p => [p.id, p])), out = new Map();
  for (const basis of ["declared", "observed", "suggested"]) for (const seed of found.slice(0, SEEDS)) {
    for (const link of graph[seed.id] || []) {
      if (link.basis === basis && !shown.has(link.paper) && !out.has(link.paper) && byId.has(link.paper)) {
        out.set(link.paper, { paper: byId.get(link.paper), from: seed, basis, reason: link.reasons.find(r => r.basis === basis) });
      }
    }
  }
  return [...out.values()].slice(0, MAX_CONNECTED);
}
// Written from the connected paper's side, since that is the card the reader is looking at.
function whyConnected(link, labels) {
  const from = "“" + link.from.title + "”", kind = link.reason.kind;
  if (kind === "cites") return "Cited by " + from + ".";
  if (kind === "cited-by") return "Cites " + from + ".";
  return (kind === "citation" ? "Citation link" : labels[kind]) + " with " + from + ": " + link.reason.text;
}
const quoted = words => words.map(w => "“" + w + "”").join(", ");
function whyPossible(x) {
  return "Matches " + quoted(x.matched) + (x.missing.length ? ". Nothing here for " + quoted(x.missing) : "") + ".";
}
if (typeof module !== "undefined") module.exports = { fold, terms, edits, exactIdentifier, visible, search, connected, whyConnected, whyPossible };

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
  const linked = document.getElementById("connected"), maybe = document.getElementById("possible"), notes = document.getElementById("notes");
  const show = (p, note, where = results) => {
    const card = add(where, "article", "", "card"), link = add(add(card, "h3"), "a", p.title);
    link.href = "papers/" + p.id + ".html";
    const more = p.authors.length > 4 ? " and " + (p.authors.length - 4) + " more" : "";
    add(card, "p", p.authors.slice(0, 4).join(", ") + more + " · " + p.year, "meta");
    add(card, "p", p.contribution);
    const meta = add(card, "p", "", "meta");
    if (p.warning) { add(meta, "strong", p.warning, "alert"); meta.append(" "); }
    add(meta, "span", p.label, "badge " + p.state);
    meta.append(" " + p.coverage);
    if (note) add(card, "p", note, "meta");
  };
  // How the query was read, so a correction or a concept match is never silent.
  const explain = (found, data) => {
    notes.replaceChildren();
    for (const c of found.corrections) add(notes, "p", "No paper uses “" + c.from + "”. Showing " + c.to.map(t => "“" + t + "”").join(" and ") + " instead.");
    if (found.unknown && found.unknown.length) add(notes, "p", "No paper uses " + found.unknown.map(t => "“" + t + "”").join(" or ") + (found.papers.length || found.unknown.length === found.words ? "." : ". Try without it."));
    const concepts = [...new Set((found.named || []).map(n => n.concept))], byTag = new Map(data.concepts.map(c => [c.tag, c]));
    const used = new Set(data.papers.flatMap(p => p.mechanisms));
    for (const c of concepts) {
      const near = [...new Set([...c.broader, ...data.concepts.filter(o => o.broader.includes(c.tag)).map(o => o.tag), ...c.related])].filter(t => used.has(t));
      const line = add(notes, "p", "Concept: "), go = t => { add(line, "a", byTag.get(t).label).href = "mechanisms/" + t + ".html"; };
      if (used.has(c.tag)) go(c.tag); else line.append(c.label + " (no papers yet)");
      near.forEach((t, i) => { line.append(i ? ", " : ". Nearby: "); go(t); });
    }
  };
  if (form) {
    const read = () => Object.fromEntries([...new FormData(form)].filter(([, v]) => v !== ""));
    const fill = () => {
      const params = new URLSearchParams(location.search);
      for (const el of form.elements) if (el.name) el.value = params.get(el.name) || "";
    };
    const load = name => fetch(name).then(r => { if (!r.ok) throw Error(name + " unavailable"); return r.json(); });
    // Connections are an extra: search still works if they cannot be loaded.
    Promise.all([load("search-index.json"), load("connections.json").catch(() => ({ labels: {}, papers: {} }))]).then(([data, graph]) => {
      const render = () => {
        const found = search(data.papers, read(), data.concepts), n = found.papers.length;
        results.replaceChildren();
        const near = found.possible.length, some = near + (near === 1 ? " possible match" : " possible matches");
        status.textContent = n ? n + (n === 1 ? " paper" : " papers") + (near ? ", and " + some + " below" : "")
          : near ? "No direct matches. " + some + " below."
          : found.exact ? "No paper in the library has that identifier." : "No papers match. Try fewer words or clear a filter.";
        explain(found, data);
        found.papers.forEach(p => show(p, found.via && found.via.has(p) ? "Matched through the concept “" + found.via.get(p) + "”." : ""));
        maybe.replaceChildren();
        if (near) {
          add(maybe, "h2", "Possible matches");
          add(maybe, "p", "These match only part of what you asked, so they may be about something else.", "meta");
          for (const x of found.possible) show(x.paper, whyPossible(x), maybe);
        }
        linked.replaceChildren();
        const query = read(), above = new Set(found.possible.map(x => x.paper)),
          shown = data.papers.filter(p => visible(p, query.retracted) && !above.has(p));
        const links = query.q ? connected(found.papers, graph.papers, shown) : [];
        if (links.length) {
          add(linked, "h2", "Connected to these results");
          add(linked, "p", "Found by Elegant Einstein, one step from the top results. These do not match your search themselves.", "meta");
          for (const l of links) show(l.paper, whyConnected(l, graph.labels), linked);
        }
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
