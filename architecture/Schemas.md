---
artifact: Schemas
status: partial
order: 6
fills: "conceptual and serialized ontology"
depends_on: [Types]
filled_by: both
last_decision: D-010
---

# Schemas — transformation ontology

Entity → State → Event → Evaluation → Decision → Action.

Publication candidate → submitted → qualifying Git push → boundary/identity/source audit → admitted, exception or pending → record + receipt, or pending note → derived projection → validated deployment.

## Serialized formats

| Format | Version | Shape and rules |
|---|---|---|
| Submission JSON | 1, 2 or 3; absent means 1 | identifier, title, authors[], year, subjects[], mechanisms[], contribution, optional references[{identifier,title}] and related[{identifier,kind,reason}]. Version 3 adds optional revises{submission_sha256, kind, reason, lowers_tier}. Unknown fields and versions are refused. Submitted bytes are retained |
| Markdown record | 2 | JSON front matter (a subset of YAML), then generated Markdown. Adds id, state, reason, reason_code, error_origin when quarantined, submission, submission_sha256, source, and audit when one completed |
| Audit | within record | checked, provider, publication_type, identity, publication_events[] or null, source, source_access, bibliography{basis, completeness, declared_entries}, coverage or null, references[] or null, unlisted_contributor_references, and status_check{at, registered_title} after a status check |
| Reference result | within audit | index, citation, source_identifier, registry_link, status. Resolved: method, identifier, title, source, provider, agreed[], optional other_versions. optional weaker_candidates. Otherwise: reason; candidates[] when ambiguous; cited_work when a conflicting entry's correct work is established. Any status: errors[{origin, identifier, belongs_to, stated_in for source errors}] and unconfirmed_identifiers[] |
| Publication event | within audit | kind, notice (DOI or null), notice_title, issued_by, reason (null: no source gives one yet), reported[{by, date, registered_type}], evidence, basis, and last_confirmed when a later check did not repeat it. The list is null when the provider reports no notices, and absent on records checked before 2026-12-31 |
| Receipt JSON | 2 | submission, submission_sha256, state, record, paper_id, reason_code, and earlier_attempts if it was pending. A duplicate points to the existing record |
| Revised record | within record | revises, as submitted, and revision{number, supersedes_record_sha256, at}. Absent on a first version |
| history/<paper ID>/<version ID>.md | 2 | A superseded record, byte for byte |
| history/<paper ID>/refused-<submission sha256>.json | 1 | paper_id, submission, submission_sha256, revises, reason_code, reason, audit or null, at, and registered_title with publication_events[] when the check reached the registry |
| Pending note | 1 | submission, submission_sha256, title, attempt_count, last 20 attempts[{at, reason_code, reason}] |
| diagnostics/source-health.json | 1 | providers{parser_version, samples, fields}, last 50 alerts |
| cabinet.tsv | — | id, path, state; admitted records only. `state` was added at the end so readers of the first two columns still work |
| catalog.json | 2 | verified[], source_verified[], exceptions[], pending[]. `verified` keeps its strict meaning |
| search-index.json | 2 | concepts[{tag, label, names, kinds, broader, related}] and papers[] (admitted only, without audits). `warning` is the label a reader sees and `stands` is false once a paper was retracted, withdrawn or removed. A paper's `concepts` are its own tags; `mechanisms` adds broader ones for filtering |
| connections.json | 1 | labels{}, papers{id: [{paper, basis, reasons[{basis, kind, text}]}]} |
| tests/retrieval/golden.json | 1 | grades, kinds, library[], queries[{split, kind, query, relevant{submission: grade}}] |

No v0.1 record or receipt was ever created, so none needed migration. A future version change must preview, check collisions, validate independently and preserve history.

## Validation

`scripts/domain.py` parses submissions. `scripts/validate.py` recomputes state and coverage from the stored references and refuses a record whose state its evidence does not support, a source error recorded as resolved, and an admitted record with an unfinished lookup. It also walks each paper's versions back to the first, and refuses a changed, missing, reordered or unlinked one, and a correction that altered evidence. Still open: build manifests with checksums (SPA-032).
