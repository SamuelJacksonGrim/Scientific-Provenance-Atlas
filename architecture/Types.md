---
artifact: Types
status: partial
order: 5
fills: "domain vocabulary and closed sets"
depends_on: [Contracts]
filled_by: both
last_decision: D-001
---

# Types — shared language

Current v0.1 names are the baseline. Proposed additions must be versioned and tested before use. Names here describe the domain; executable definitions are a pending root-level task.

| Type | Meaning |
|---|---|
| Submission | Immutable contributor-supplied candidate and assertions; never itself verified evidence |
| PublicationIdentifier | DOI or arXiv identifier; normalized under explicit scheme rules |
| IdentityKey | Canonical scheme-specific identity used for exact matching; not fuzzy title similarity |
| PaperId | Stable `paper-<24 lowercase hex>`, derived from SHA-256 of current IdentityKey; collisions refuse, never overwrite |
| SubmissionId | Stable `submission-<24 lowercase hex>` for exception record; full SHA-256 is receipt key |
| PaperRecord | Canonical accepted record with audit; one physical drawer |
| ExceptionRecord | Preserved non-admitted candidate and reason; not evidence of fabrication |
| VerificationEvidence | Source identity, provider, date, audit basis, checked references |
| Reference | Bibliographic entry claimed by a publication; distinct from topical relation |
| Relation | Target identifier, RelationKind and explanation; provenance/evidence of assertion kept explicit |
| SubjectPath | Slash-separated canonical category slugs, current 1–4 segments; first subject is primary |
| MechanismTag | Canonical kebab-case concept tag, not a subject path |
| TaxonomyAlias | Proposed registry entry: exact equivalent or explicitly related/broader/narrower label; never bibliographic identity |
| Receipt | Full submission digest, input filename, outcome, canonical/exception path and ID |
| SearchHit | Proposed result with match kind, evidence/explanation, score/rank where applicable |
| BuildManifest | Proposed source revision, schema versions and artifact checksums |

## Closed vocabularies

- ProvenanceState (existing): `verified`, `unverified`, `broken-links`, `contaminated-references`.
- ReceiptOutcome (existing): ProvenanceState plus `duplicate`; duplicate is not a provenance state.
- RelationKind (existing): `citation`, `shared-method`, `related-finding`, `contradiction`, `proposed-analogy`.
- Proposed MatchKind: `exact-identifier`, `keyword`, `fuzzy`, `concept`, `association`. Match kind conveys why a result appeared, not scientific support.
- Proposed AliasKind: `exact`, `broader`, `narrower`, `related`; only exact aliases may normalize a label.
- Subject, mechanism, publication type, source-provider and reason-code registries: formalize in root task SPA-039; provider-native labels currently vary and must not be presented as unified enums until mapped.

Use kebab-case for stored enum values and slugs; preserve Unicode display titles, author spelling, and original identifiers. Use snake_case for JSON keys/Python functions, PascalCase for conceptual types, UTC ISO-8601 for audit timestamps, Git-relative POSIX paths. Do not conflate task status, artifact status, provenance state and receipt outcome. A classifier labels an input using deterministic rules; a suggestion is not a verification decision.
