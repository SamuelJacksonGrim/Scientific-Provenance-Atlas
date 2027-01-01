---
artifact: Contracts
status: partial
order: 4
fills: "guarantees and authority"
depends_on: [Architecture, Flows]
filled_by: both
last_decision: D-010
---

# Contracts — constitution

Normative design constraints. Existing gaps are tracked in TODO; documenting a rule does not prove enforcement.

| ID | Invariant and why |
|---|---|
| C-01 | One canonical record per established publication identity; ID independent of drawer. Similar titles, terms, or graph links do not prove identity. Prevent false merges. |
| C-02 | Only verifier evidence may admit a paper, in one of two tiers. `verified`: identity confirmed, source page reached, every entry of a full-text bibliography resolved. `source-verified`: identity and source confirmed, unresolved references listed. Identity evidence that is missing or ambiguous fails closed. Provenance is not scientific validity. |
| C-02a | A bibliography cannot prove its own completeness. Only full text establishes it; a registry deposit is `unestablished` however many entries resolve. Unknown coverage is stored as null and shown as unknown, never estimated. |
| C-02b | Missing evidence is not contradictory evidence. Inaccessible source, insufficient evidence and contradicted reference are separate states. Every error records where it entered: the source, the submission or the verification system. |
| C-02e | An error in a genuine paper's own bibliography is evidence, not a reason to exclude the paper. It is kept as stated, named, and linked to the correct work only when that work is independently established. The paper can be `source-verified`, never `verified`, and the source is never silently corrected. One conclusive identifier error introduced by a submission quarantines that submission. An error introduced during verification counts against neither. |
| C-02f | A matching title does not excuse a contradicting lead author or a year more than one apart. The identifier of a containing volume is not an error. Candidates with equally strong evidence are listed and none is chosen. |
| C-02c | A temporary failure decides nothing. It is recorded with its reason and never produces a receipt. This includes any reference left without a result because a lookup did not finish. A failed alternative lookup is tolerated only where stronger evidence already establishes the reference; Flows lists the two cases. |
| C-02d | A reference found by searching needs the full title, the lead author and a year within one. A subtitle may be missing if the year matches exactly. A similar title, title alone, or a shared co-author never resolves a reference. |
| C-03 | Original submissions and audit outcomes are immutable. Correct by explicit revisions/supersession, preserve prior evidence. A derived repair may never invent content or promote a record. |
| C-03a | A revision is a new submission that names the exact version it revises by content hash. One based on a version that is no longer current is refused. The replaced version is kept byte for byte, and the new one stores its hash. Paper IDs and receipts never change. |
| C-03b | A `correction` changes only what a contributor wrote and carries the stored evidence over untouched, so it cannot change provenance. Anything that depends on evidence needs a `reverification`, a complete fresh check. It may raise the tier on evidence; it lowers the tier only when the revision says so. |
| C-03c | A refused revision leaves the record as it is and stays visible on the paper's page with its reason and evidence. |
| C-03d | Identity is the hash of exact committed bytes, so no computer's settings may change them. `.gitattributes` keeps submitted, filed and generated files unconverted. Everything the Atlas writes is UTF-8 with LF, through `domain.text_write`. Committed files are never rewritten to suit a platform. A working copy whose bytes differ is refused, not repaired. |
| C-03e | Publication notices (retraction, withdrawal, removal, rescinded retraction, expression of concern, correction) are separate events, kept in order with who reported them and any disagreement. They never change a provenance tier, and a tier never hides them. A submission has no field for them. A retracted paper stays and carries its warning wherever it is listed. A missing date, issuer or reason is shown as unknown, never inferred. |
| C-03f | A registry assertion is evidence, not a verified fact. Each notice is confirmed, reported or contradicted, and only confirmed notices decide a paper's status. Confirmation needs one of: Retraction Watch lists it, the paper's own registered title names that same event ("WITHDRAWN:" does not confirm a retraction), or the notice's title names both the event and the paper. A marked title establishes its own event even when no notice does, with no date, notice or reason attached. That the paper and the notice link to each other confirms nothing, because Crossref derives one link from the other. Unconfirmed and contradicted entries are kept and shown as such. |
| C-03g | A confirmed notice stays confirmed. A later check adds notices and never clears one; if it no longer finds one, the record says when it was last confirmed. This includes notices found by a check whose revision was refused: they are shown, and the next accepted check carries them. Only a confirmed reinstatement dated after a retraction lifts that retraction, and nothing lifts a withdrawal or a removal. |
| C-03h | A `status-check` asks only the registry for publication notices. It repeats the current submission exactly and carries every other piece of evidence over, so it cannot change a tier. It is requested by submission, never scheduled. If the registered title now differs by more than a retraction mark, it is refused and a full check is needed. |
| C-04 | One primary subject drawer; other subject/mechanism memberships are links. Controlled canonical labels and aliases have one authority. Unknown or ambiguous labels require explicit resolution; no silent taxonomy mutation. |
| C-05 | Relations are typed, directional where appropriate, explained and traceable. Citation requires bibliography evidence; analogy, shared method, related finding and contradiction are not citation or agreement. |
| C-06 | Derived maps, indexes, graph, catalog and HTML are rebuildable and read-only to consumers. Verified search excludes exceptions, history and work ledger. Do not treat projection as authority. |
| C-07 | Validate independently before publication; nonzero failure, bounded clean retry and last-good deployment preservation. No stale-source overwrite, forced push or invalid artifact deployment. |
| C-08 | Exact identity and direct relevance remain separate from associative discovery and classification suggestions. No inference service, no popularity-driven provenance, no automatic scientific claims. |
| C-08a | Every search result can be explained. A spelling correction, a concept match and a word the library does not contain are shown to the reader. Exact identifiers are looked up, never searched or corrected; numbers are never corrected. |
| C-08b | Discovery evidence stays in three classes: observed (a bibliography), declared (a contributor's stated reason) and suggested (shared concepts or references). A suggestion is never shown as an established link. |
| C-08c | Age, provenance tier, coverage and unusual findings never lower a paper's rank. A ranking or discovery change is adopted only with its benchmark result, judged on held-out queries. |
| C-08d | A reader sees three separate kinds of result: direct matches, possible matches and connected papers. A possible match is never mixed into the direct ones or counted as one. It matches at least two of the reader's own words, says which words it matched and which it did not, and appears only when direct matches are few. A question the library cannot answer should still get nothing. |
| C-09 | Submission-only external verification; no scheduled audits. Retry, body, redirect, search expansion, queue and result limits must be explicit and tested. Retain original scientific provenance/history intentionally; Git/artifact retention separately documented. |
| C-10 | Boundary input validation, HTTPS-only public destinations with redirect/IP checks, escaped HTML, no private data/credentials in submitted content or logs, scoped workflow permissions, no untrusted code execution from submissions. Static reader has no write endpoint/accounts. |
| C-11 | Shared types, schemas, enums and taxonomy must be used at module boundaries. Unknown schema versions fail closed or use an explicit tested migration. No parallel definitions with incompatible meanings. |
| C-12 | Owner controls consequential policy changes. Code/docs/tests change together; no change may silently alter a contract or add publishing authority. |

## Authority hierarchy

| Decision | Sole authority | Others |
|---|---|---|
| Architecture/policy and vocabulary changes | Maintainer via versioned contracts/decisions | Contributors propose |
| Source identity and audit outcome | Verifier using provider evidence | Submission supplies claims |
| Canonical write and receipt | Filing coordinator after audit | Search/site read only |
| Classification registry | Versioned taxonomy | Submitters/suggesters supply candidate labels |
| Projection integrity | Independent validator | Generators produce outputs |
| Deployment | Trusted workflow after validation | Reader and renderer have no authority |

## Security and limits

Public static hosting is not a private data service. No accounts, payment, uploads through website, or mutation listener; those controls are inapplicable until scope changes. Use textContent/escaping and the static CSP that every page carries; no secret material in artifacts. GitHub credentials remain in scoped runner context. Network limits, per-host pacing and drift thresholds live in `registry/sources.json` and are enforced by `scripts/transport.py` and `scripts/drift.py`. Other limits: 1 MB submissions, 250 contributed references, 100 related entries, 30 tags per dimension (`scripts/domain.py`); 20 attempts kept per pending note (`scripts/file_paper.py`); 2 rebuild attempts; 3 push attempts; 55 and 10 minute build and deploy jobs. A run stops starting network work after 45 minutes so it can file what it has within the job limit. Retention of immutable evidence is intentional. CI artifact/cache limits and graph/search bounds remain work items.
