---
artifact: Modules
status: partial
order: 8
fills: "ownership and implementation map"
depends_on: [Interfaces]
filled_by: both
last_decision: D-001
---

# Modules

| Component | Current implementation | Owns / proposed changes |
|---|---|---|
| Root domain | constants and helpers split across scripts/file_paper.py and scripts/verify.py | consolidate types, registry, identity/normalization, schema versions into a small shared domain boundary |
| Verification | scripts/verify.py | provider access, evidence, bounded network fetch, typed rejection |
| Filing | scripts/file_paper.py | parse, deduplication, canonical records, receipts; stage atomic pair |
| Projection | scripts/index.py | scan canonical records, cabinet and index cards; future graph/search index |
| Integrity | scripts/validate.py and build_site.check_site | independent validation, input/output invariants, link checks |
| Renderer | scripts/build_site.py | escaped static HTML and JSON projection |
| Reader | site/assets/search.js and style.css | read-only navigation, search and presentation |
| Coordinator | scripts/pipeline.py | order, clean retry, local output replacement |
| CI/deployment | .github/workflows/atlas.yml | triggers, trusted revision, tests, commit/upload/deploy |
| Evidence | tests/test_atlas.py and future test fixtures | regression and acceptance evidence, not scientific records |

Keep the existing lightweight module layout unless a measured or contractual boundary requires extraction. No SQLite, C# port, AI engine, or server required.
