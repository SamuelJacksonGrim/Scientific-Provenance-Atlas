---
artifact: Interfaces
status: partial
order: 7
fills: "module contracts and plug points"
depends_on: [Types, Contracts]
filled_by: both
last_decision: D-010
---

# Interfaces — plug points

Names below identify boundaries, not yet necessarily formal Python Protocols. Existing functions may be adapted in place.

| Interface | Inputs → outputs | Implements / consumer | Contract |
|---|---|---|---|
| ParseSubmission | raw bytes → normalized candidate or typed rejection | domain.parse_submission → filing, validation | C-02, C-10, C-11 |
| ResolveIdentity | identifier → identity key + source URI | domain.identifier/identity_key/source_url → all layers; exactIdentifier in search.js mirrors it | C-01 |
| Fetch | URL → bytes, NotFound, AccessRefused, Rejected or Pending | transport.Fetcher → adapters | C-09, C-10 |
| SourceProvider | identifiers or citation → plain records | sources.Sources.lookup/index/search_* → Verifier | C-02, C-09 |
| Observe | response fields → accepted or Pending; run → alerts | drift.Monitor → adapters, filing | C-02c, C-09 |
| Audit | candidate → (state, audit), Rejected or Pending | Verifier.verify → filing | C-02–C-02d, C-05 |
| Classify | tags + registry → validated labels or refusal | domain.parse_submission; aliases applied by index.groups | C-04 |
| Revise | current record + revision → (state, audit) or Rejected | revise.revise → filing | C-03a–C-03c |
| File | candidate + outcome → record and receipt, or pending note | file_paper.process → repository | C-01–C-04 |
| Validate | repository/artifact → pass or nonzero failure | validate.validate/build_site.check_site → pipeline | C-06, C-07 |
| Project | validated canonical records → cabinet/index/catalog/graph | index.generate/build_site.build → site | C-05, C-06 |
| Search | query, filters, search-index.json → ranked papers, corrections, unknown words, matched concepts | search in search.js → reader | C-08, C-08a |
| Connect | canonical records → explained links per paper | discovery.connections → build_site, connections.json | C-05, C-08b |
| Expand | top direct results + connections.json → connected papers, kept separate | connected in search.js → reader | C-08b |
| Publish | verified artifact + revision → deployment result | atlas.yml → GitHub Pages | C-07, C-12 |

Independent validation must not simply trust a generator's assertion that its own output is correct. Network calls are injectable for offline testing. Future provider adapters cannot authorize unrelated writes.
