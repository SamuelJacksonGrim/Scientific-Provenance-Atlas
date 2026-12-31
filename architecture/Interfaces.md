---
artifact: Interfaces
status: partial
order: 7
fills: "module contracts and plug points"
depends_on: [Types, Contracts]
filled_by: both
last_decision: D-001
---

# Interfaces — plug points

Names below identify boundaries, not yet necessarily formal Python Protocols. Existing functions may be adapted in place.

| Interface | Inputs → outputs | Implements / consumer | Contract |
|---|---|---|---|
| ParseSubmission | raw bytes → normalized candidate or typed rejection | file_paper.parse_submission → filing | C-02, C-10, C-11 |
| ResolveIdentity | identifier → identity key + source URI | verify.identifier/identity_key/source_url → filing, search | C-01 |
| SourceProvider | canonical identifier → metadata/bibliography or failure | Verifier.metadata/bibliography → Verifier.verify | C-02, C-09 |
| Audit | candidate + provider evidence → audit or typed rejection | Verifier.verify → filing | C-02, C-05 |
| Classify | canonical tags + registry → validated labels or unresolved outcome | proposed taxonomy boundary → filing/index | C-04 |
| File | candidate + outcome → record and receipt | file_paper.process → repository | C-01–C-04 |
| Validate | repository/artifact → pass or nonzero failure | validate.validate/build_site.check_site → pipeline | C-06, C-07 |
| Project | validated canonical records → cabinet/index/catalog/graph | index.generate/build_site.build → site | C-05, C-06 |
| Search | query, filters, projection → typed hits | site/assets/search.js (basic today) → reader | C-08 |
| Publish | verified artifact + revision → deployment result | atlas.yml → GitHub Pages | C-07, C-12 |

Independent validation must not simply trust a generator's assertion that its own output is correct. Network calls are injectable for offline testing. Future provider adapters cannot authorize unrelated writes.
