---
artifact: Schemas
status: partial
order: 6
fills: "conceptual and serialized ontology"
depends_on: [Types]
filled_by: both
last_decision: D-001
---

# Schemas — transformation ontology

Entity → State → Event → Evaluation → Decision → Action.

Publication candidate → submitted → qualifying Git push → boundary/identity/source audit → admitted or exception → record + receipt → derived projection → validated deployment.

## v0.1 serialization baseline
- Submission JSON: identifier, title, authors[], year, subjects[], mechanisms[], contribution, references[{identifier,title}], related[{identifier,kind,reason}]. Current parser rejects unknown top-level fields. Original submitted bytes retained.
- Markdown record: JSON object between frontmatter delimiters (JSON subset of YAML), followed by generated human-readable Markdown. Record adds id, state, reason, submission_sha256, submission; valid parsed candidates also carry source; accepted records require audit.
- Audit: checked, provider, bibliography_basis, publication_type, reference_count, references[{identifier,title,source,provider}], source. Scope describes available bibliography, not guaranteed full text.
- Receipt JSON: submission_sha256, submission, state, record, paper_id. Duplicate points to existing verified record.
- cabinet.tsv: id TAB path, verified canonical records only.
- catalog.json: current schema_version=1, verified[], exceptions[]; exceptions must not enter normal verified search.

## Planned schema discipline
One checked-in machine-readable schema/registry set, consumed by all relevant boundaries; version submission/record/receipt/catalog/edge formats deliberately rather than silently changing legacy v0.1. Store explicit evidence basis, audit reason codes and version relationships. Reject unsupported versions with actionable errors; migrate via preview, collision checks, independent validation, preserved history. No new storage format or taxonomy claim is already implemented merely by this document.

Existing code is dict-based and validates some fields; full structural/schema conformance, controlled taxonomy, exact alias resolution, revision support and integrity manifests remain open.
