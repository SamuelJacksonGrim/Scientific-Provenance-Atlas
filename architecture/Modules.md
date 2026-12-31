---
artifact: Modules
status: partial
order: 8
fills: "ownership and implementation map"
depends_on: [Interfaces]
filled_by: both
last_decision: D-010
---

# Modules

| Component | Current implementation | Owns / proposed changes |
|---|---|---|
| Root domain | registry/*.json, scripts/domain.py | vocabulary, taxonomy, identifiers, comparison, submission parsing, record reading, text writing, coverage counts |
| Transport | scripts/transport.py | the only module that opens connections; pacing, retries, redirects, budgets |
| Source adapters | scripts/sources.py | one parser per provider, producing one record shape; no admission decisions |
| Drift diagnostics | scripts/drift.py, diagnostics/ | required fields, field-rate baseline, alerts |
| Verification | scripts/verify.py | comparison rules, per-reference results, tier decision |
| Revision | scripts/revise.py | order of revisions, stale checks, what a correction may change, tier rule; writes nothing |
| Filing | scripts/file_paper.py | deduplication, canonical records, superseded versions, receipts, pending notes; atomic staging still open |
| Status requests | scripts/request_status_check.py | contributor tool: writes status-check submissions from current records; contacts nothing |
| Projection | scripts/index.py | scan canonical records, cabinet and index cards, search documents, concept export |
| Elegant Einstein: discovery | scripts/discovery.py | observed, declared and suggested links between admitted papers; read-only |
| Integrity | scripts/validate.py and build_site.check_site | independent validation, input/output invariants, link checks |
| Renderer | scripts/build_site.py | escaped static HTML and JSON projection |
| Elegant Einstein: search | site/assets/search.js | ranking, spelling correction, concept matching, explanations; read-only |
| Presentation | site/assets/style.css | layout, themes |
| Coordinator | scripts/pipeline.py | order, clean retry, local output replacement |
| CI/deployment | .github/workflows/atlas.yml, check.yml | main: tests, audits, commit, upload, deploy. Branches: read-only tests and offline build |
| Evidence | tests/, including tests/fixtures/ and tests/retrieval/ | regression and acceptance evidence, not scientific records |

Keep the existing lightweight module layout unless a measured or contractual boundary requires extraction. No SQLite, C# port, AI engine, or server required.
