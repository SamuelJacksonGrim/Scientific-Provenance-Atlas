---
artifact: Types
status: partial
order: 5
fills: "domain vocabulary and closed sets"
depends_on: [Contracts]
filled_by: both
last_decision: D-007
---

# Types — shared language

`registry/vocabulary.json` is the executable definition of every closed set below. This page explains the names; the registry wins if they differ.

| Type | Meaning |
|---|---|
| Submission | Immutable contributor-supplied candidate and assertions; never itself verified evidence |
| PublicationIdentifier | DOI, arXiv ID, ISBN, PMID or allowlisted publisher page; normalized in `domain.identifier` |
| IdentityKey | Canonical scheme-specific identity used for exact matching; not fuzzy title similarity |
| PaperId | Stable `paper-<24 lowercase hex>`, derived from SHA-256 of current IdentityKey; collisions refuse, never overwrite |
| SubmissionId | Stable `submission-<24 lowercase hex>` for exception record; full SHA-256 is receipt key |
| PaperRecord | Canonical accepted record with audit; one physical drawer |
| ExceptionRecord | Preserved non-admitted candidate and reason; not evidence of fabrication |
| VerificationEvidence | Identity, provider, source access, bibliography basis and completeness, coverage, per-reference results |
| Reference | One entry in a publication's bibliography, with its status, method or reason, and the fields that agreed |
| Coverage | Separate counts over a bibliography: entries, printed identifiers, registry links, resolved, conflicting, ambiguous, not found, lookup failed, registry matching errors. Null when no bibliography is available |
| PendingNote | Attempts and reasons for a submission with no final outcome |
| SourceHealth | Per-provider field rates from healthy runs, plus recent drift alerts |
| Relation | Target identifier, RelationKind and explanation; provenance/evidence of assertion kept explicit |
| SubjectPath | Slash-separated canonical category slugs, current 1–4 segments; first subject is primary |
| MechanismTag | Canonical kebab-case concept tag, not a subject path |
| TaxonomyAlias | Exact equivalent of a mechanism tag. Broader, narrower and related labels are not implemented |
| Receipt | Full submission digest, input filename, outcome, canonical/exception path and ID |
| SearchHit | Proposed result with match kind, evidence/explanation, score/rank where applicable |
| BuildManifest | Proposed source revision, schema versions and artifact checksums |

## Closed vocabularies

- ProvenanceState: `verified`, `source-verified` (admitted); `unverified`, `broken-links`, `contaminated-references` (exceptions).
- ReceiptOutcome: ProvenanceState plus `duplicate`; duplicate is not a provenance state. Pending is not an outcome.
- ReferenceStatus: `resolved`, `unresolved`, `conflicting`.
- ReferenceMethod: `source-identifier` (printed by the source), `registry-link` (added by the registry's own matching), `contributor-identifier`, `publisher-index`, `registry-search`.
- ReferenceReason: `not-found`, `lookup-failed`, `ambiguous`, `title-mismatch`, `author-mismatch`, `year-mismatch`, `identifier-not-registered`, `identifier-conflict`, `malformed-entry`.
- ErrorOrigin: `source` (inherited from the publication), `submission`, `verification` (registry matching or the Atlas). ErrorLocation, for source errors: `citation`, `publisher-deposit`.
- Completeness: `established`, `unestablished`, `unavailable`. SourceAccess: `reached`, `access-refused`.
- RejectionReason and PendingReason: listed in the registry; unregistered codes raise an error.
- RelationKind: `citation`, `shared-method`, `related-finding`, `contradiction`, `proposed-analogy`.
- Proposed MatchKind: `exact-identifier`, `keyword`, `fuzzy`, `concept`, `association`. Match kind conveys why a result appeared, not scientific support.
- Proposed AliasKind: `exact`, `broader`, `narrower`, `related`; only exact aliases may normalize a label.
- Publication types are provider-native labels and are not a unified enum.

Use kebab-case for stored enum values and slugs; preserve Unicode display titles, author spelling, and original identifiers. Use snake_case for JSON keys/Python functions, PascalCase for conceptual types, UTC ISO-8601 for audit timestamps, Git-relative POSIX paths. Do not conflate task status, artifact status, provenance state and receipt outcome. A classifier labels an input using deterministic rules; a suggestion is not a verification decision.
