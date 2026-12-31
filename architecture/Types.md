---
artifact: Types
status: partial
order: 5
fills: "domain vocabulary and closed sets"
depends_on: [Contracts]
filled_by: both
last_decision: D-010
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
| Revision | A submission with `revises`: the version ID it replaces, a RevisionKind and a reason |
| VersionId | SHA-256 of the submission a version was filed from. Shown on the paper's page |
| PendingNote | Attempts and reasons for a submission with no final outcome |
| SourceHealth | Per-provider field rates from healthy runs, plus recent drift alerts |
| Relation | Target identifier, RelationKind and explanation; provenance/evidence of assertion kept explicit |
| SubjectPath | Slash-separated canonical category slugs, current 1–4 segments; first subject is primary |
| MechanismTag | Canonical kebab-case tag for one concept, not a subject path |
| ConceptName | Another name for exactly the same idea: `aliases` (also accepted as tags) and `names` (such as abbreviations) |
| ConceptKind | A narrower idea without its own entry. Accepted as a tag and filed under its concept, but not another name for it |
| ConceptRelation | `broader` (narrower is derived) or `related` (applies in both directions). Cycles, unknown concepts and shared names are refused |
| Connection | One link between two papers: DiscoveryBasis and one or more reasons, each with a kind and a sentence |
| Receipt | Full submission digest, input filename, outcome, canonical/exception path and ID |
| SearchHit | One paper in ranked order, with the concept that matched it when its own words did not |
| BuildManifest | Proposed source revision, schema versions and artifact checksums |

## Closed vocabularies

- ProvenanceState: `verified`, `source-verified` (admitted); `unverified`, `broken-links`, `contaminated-references` (exceptions).
- ReceiptOutcome: ProvenanceState plus `duplicate` and `revision-refused`, which are not provenance states. Pending is not an outcome.
- RevisionKind: `correction`, `reverification`, `resubmission`. RevisionRefusal: listed in the registry.
- ReferenceStatus: `resolved`, `unresolved`, `conflicting`.
- ReferenceMethod: `source-identifier` (printed by the source), `registry-link` (added by the registry's own matching), `contributor-identifier`, `publisher-index`, `registry-search`.
- ReferenceReason: `not-found`, `lookup-failed`, `ambiguous`, `title-mismatch`, `author-mismatch`, `year-mismatch`, `identifier-not-registered`, `identifier-conflict`, `malformed-entry`.
- ErrorOrigin: `source` (inherited from the publication), `submission`, `verification` (registry matching or the Atlas). ErrorLocation, for source errors: `citation`, `publisher-deposit`.
- Completeness: `established`, `unestablished`, `unavailable`. SourceAccess: `reached`, `access-refused`.
- RejectionReason and PendingReason: listed in the registry; unregistered codes raise an error.
- RelationKind: `citation`, `shared-method`, `related-finding`, `contradiction`, `proposed-analogy`.
- DiscoveryBasis: `observed`, `declared`, `suggested`.
- DiscoveryReason: RelationKind plus `cites`, `cited-by`, `shared-concept`, `related-concept`, `shared-works`. A reason says why a link appeared, not that a claim is supported.
- Publication types are provider-native labels and are not a unified enum.

Use kebab-case for stored enum values and slugs; preserve Unicode display titles, author spelling, and original identifiers. Use snake_case for JSON keys/Python functions, PascalCase for conceptual types, UTC ISO-8601 for audit timestamps, Git-relative POSIX paths. Do not conflate task status, artifact status, provenance state and receipt outcome. A classifier labels an input using deterministic rules; a suggestion is not a verification decision.
