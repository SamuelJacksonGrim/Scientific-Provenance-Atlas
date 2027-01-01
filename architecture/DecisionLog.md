---
artifact: DecisionLog
status: partial
order: 99
fills: "consequential architectural decisions"
depends_on: []
filled_by: both
last_decision: D-016
---

# DecisionLog

Append-only reasons, not a task journal. Supersede rather than rewrite. Dates below record codification of previously discussed decisions unless marked proposed.

### D-001 — What architecture class and construction order apply?
- **Date:** 2026-12-31
- **Decided by:** AI proposal, owner may revise
- **Status:** active (design proposal)
- **Decision:** Class pipeline, full design depth, networked exposure. Follow Architecture → Flows → Contracts → Types → Schemas → Interfaces → Modules → Dependencies, then verified implementation slices.
- **Alternatives:** UI-first or AI-agent skeleton; rejected because the main loop is deterministic ingestion, not an agent.
- **Reason:** Shared provenance and publication boundaries need explicit vocabulary and enforcement.
- **Affects:** Intent, all artifacts, TODO.

### D-002 — What is the source of truth?
- **Date:** 2026-12-31
- **Decided by:** both, prior discussion
- **Status:** active
- **Decision:** Canonical file cabinet with immutable submissions/evidence, separate exceptions and derived projections.
- **Alternatives:** duplicated catalogs or runtime database.
- **Reason:** One source of truth, accessible to people and machines.
- **Affects:** C-01–C-06, filing, projection.

### D-003 — When may the system verify and publish?
- **Date:** 2026-12-31
- **Decided by:** both, prior discussion
- **Status:** active
- **Decision:** Submission-triggered verification and qualifying Git changes/manual dispatch; validated static publication. No recurring audits, no runtime inference.
- **Alternatives:** scheduled audits, delayed batch rebuild, hosted AI.
- **Reason:** Fail early, avoid needless work and preserve the prior deployment.
- **Affects:** C-02, C-07–C-10, workflow.

### D-004 — Can search or classification determine scientific identity?
- **Date:** 2026-12-31
- **Decided by:** AI proposal consistent with prior owner intent
- **Status:** active (design proposal)
- **Decision:** Exact identity, provenance, topic classification, relevance and associative discovery are separate signals. A versioned vocabulary owns label normalization; suggestions do not authorize promotion or merging.
- **Alternatives:** one similarity score deciding everything.
- **Reason:** Prevent homonym collisions, hub bias and false evidence.
- **Affects:** C-01, C-04, C-05, C-08, C-11; Types, search, taxonomy.

### D-005 — When is a paper admitted if its bibliography cannot be fully resolved?
- **Date:** 2026-12-31
- **Decided by:** owner
- **Status:** active; replaces the v0.1 rule that every reference must match before admission
- **Decision:** Two admitted tiers. `source-verified` confirms identity and source and lists unresolved references. `verified` also requires a complete bibliography, which only full text can establish. One conclusive identifier mismatch quarantines. Temporary failures are recorded as pending, not as rejections.
- **Alternatives:** Keep the single strict gate; or redefine `verified` to mean identity only.
- **Reason:** 0 of 24 landmark papers tested could pass the v0.1 gate. The limit was in the method: *Deep learning* (2015) lists 103 references, 37 with a DOI in Crossref, yet most of the rest are identifiable at NeurIPS, arXiv, JMLR and elsewhere. Redefining `verified` would have hidden the difference between the two claims.
- **Affects:** C-02 to C-02d, vocabulary, record schema 2, catalog schema 2, site.

### D-006 — Which sources may confirm a publication, and how is a looked-up match trusted?
- **Date:** 2026-12-31
- **Decided by:** both; owner set the scope, matching rules proposed by AI from measured errors
- **Status:** active
- **Decision:** A versioned provider registry: Crossref, DataCite, arXiv, Open Library, Internet Archive, PubMed, and allowlisted NeurIPS, PMLR, JMLR and ACL Anthology pages. A match found by searching needs the full title, the lead author and a year within one. Identifiers printed by a source and identifiers attached by a registry are stored separately. A publisher that refuses automated readers does not block `source-verified` when the DOI system confirms the location.
- **Alternatives:** Match on title and any author; treat every identifier in a deposit as the publisher's own.
- **Reason:** The first live trial accepted journal reviews in place of the books they reviewed, and accepted a wrong arXiv ID because two papers shared an author named Bengio. All 37 DOIs in the *Deep learning* deposit were added by Crossref, not by the publisher.
- **Affects:** C-01, C-02b, C-02d, C-09, C-10, source adapters, SPA-024.

### D-007 — What happens to a genuine paper that contains a citation error?
- **Date:** 2026-12-31
- **Decided by:** owner
- **Status:** active; replaces the quarantine clause of D-005 for errors found in the source
- **Decision:** Admit the paper as `source-verified`. Keep the original error, identify it, and link the correct reference when it is independently established. Record whether an error came from the source, the submission or the verification system. Never silently correct the source. Quarantine applies only to errors a submission introduces.
- **Alternatives:** Quarantine every paper with a conclusive mismatch, as D-005 did.
- **Reason:** This is a provenance library, not a collection of flawless publications. Reference 102 of *Deep learning* (2015) prints the arXiv ID of reference 86, and the error is itself useful evidence. A first implementation also blamed a paper for printing the ISBN of the proceedings its cited work appeared in, so identifiers of containing volumes are never treated as errors.
- **Affects:** C-02b, C-02e, C-02f, vocabulary, reference results, coverage counts, validation, site.

### D-008 — What is the discovery subsystem called, and where does it live?
- **Date:** 2026-12-31
- **Decided by:** owner
- **Status:** active
- **Decision:** Search, concept matching and associative discovery together are named Elegant Einstein, inside this repository. The Atlas stores knowledge; Elegant Einstein connects it. It only reads.
- **Alternatives:** A separate repository.
- **Reason:** It works from the Atlas's canonical records and vocabulary. A second repository would need copies of both.
- **Affects:** Architecture, Flows, Contracts C-08 to C-08c, Modules, Interfaces, site wording.

### D-009 — In what order is discovery built, and what admits a ranking change?
- **Date:** 2026-12-31
- **Decided by:** owner (order: benchmark, corpus, ranked search, concepts, associative discovery); implementation details by the implementer
- **Status:** active
- **Decision:** The concept vocabulary precedes associative discovery. Mechanism entries separate names for the same idea, kinds, broader and related concepts. A change to ranking or discovery needs its benchmark result.
- **Alternatives:** One flat alias list, as before. It treated a mixture of experts as another name for sparse computation.
- **Reason:** Relationships between concepts cannot be weighed until each concept is defined. All tags accepted earlier are still accepted, except that narrower ones may now have their own entry.
- **Affects:** registry/vocabulary.json, domain, index, search.js, discovery, tests/retrieval.

### D-010 — How is a filed record corrected, upgraded or retried?
- **Date:** 2026-12-31
- **Decided by:** owner required a correction mechanism before the collection grows; the rules below were chosen by the implementer within SPA-021 and C-03
- **Status:** active
- **Decision:** A revision is a new submission naming the version it replaces by content hash. Corrections carry evidence over; reverifications gather it again; resubmissions retry a refused entry. Superseded versions are kept unchanged in `history/`, linked by hash. Refused revisions stay visible. Review happens where every other change is reviewed: in Git, before the submission reaches main.
- **Alternatives:** Edit records in place and rely on Git history (readers and the validator would not see it). Let the newest check always win (one blocked page would strip a tier that was properly earned). Store only differences (an old version could not be read or checked on its own).
- **Reason:** Provenance must not change silently in either direction, and an earlier finding is evidence too.
- **Affects:** C-03 to C-03c, submission schema 3, history/, receipts, validation, paper pages.
- **Not decided:** withdrawing a paper from the library, for example after a retraction. Until then a retraction notice is shown and the paper stays (SPA-060).

### D-011 — How do submissions and versions keep one identity on every computer?
- **Date:** 2026-12-31
- **Decided by:** owner and auditor (priority, and that committed bytes are authoritative); implementation details by the implementer
- **Status:** active
- **Decision:** `.gitattributes` turns conversion off for submitted, filed and generated files and gives code LF everywhere. One function writes all text, as UTF-8 with LF. Paths are ordered by exact name. The branch check runs on Linux and Windows with `core.autocrlf=true` and requires both to generate the same files.
- **Alternatives:** Ask contributors to change their Git settings (a guarantee cannot rest on that). Hash text after normalizing line endings (every existing ID would have to be recomputed). Convert existing records (rewrites history to suit a platform).
- **Reason:** With Git for Windows' usual setting, 0 of 65 submissions matched their receipts. The validator refused that copy, so nothing was filed wrongly, but nobody could build the Atlas from it.
- **Affects:** C-03d, .gitattributes, domain, all writers, check.yml, tests/test_bytes.py.

### D-012 — What happens to a paper that is retracted?
- **Date:** 2026-12-31
- **Decided by:** owner and auditor
- **Status:** active
- **Decision:** A retracted paper stays in the library and in search, with a prominent warning wherever it appears. Retraction status is its own dimension of the vocabulary, independent of the provenance tier: a retracted paper can still have a verified bibliography. The record gives the date, reason, issuing authority and original notice. Readers can include or exclude retracted papers. Citation links are kept, and suggestions identify retracted papers. Only an official notice establishes the status; a contributor may submit evidence but cannot declare it.
- **Alternatives:** Remove retracted papers (breaks links and hides part of the record). Treat retraction as a provenance state (confuses "can be traced" with "still stands").
- **Reason:** The Atlas documents the history of scientific knowledge, including where science got things wrong.
- **Implementation (by the implementer):** status is read only from Crossref `updated-by`, which includes Retraction Watch data. `update-to` says what a document does to others, so reading it marked notices as retracted. Crossref carries no reason, so the reason is always unknown for now. Other providers report no notices, which is recorded as unknown and not as none.
- **Affects:** vocabulary, verification, records, search, discovery, paper pages. Settles the point D-010 left open.
- **Not decided:** removal for legal, privacy or security reasons, which is a separate governance question (SPA-064).

### D-013 — When does a reported retraction count?
- **Date:** 2026-12-31
- **Decided by:** auditor (the evidence states, and that a false warning blocks the merge); the confirming evidence was chosen by the implementer from measurements
- **Status:** active
- **Decision:** C-03f and C-03g.
- **Alternatives:** Confirm by checking that the notice's `update-to` names the paper (proposed in the audit). Measured on 60 randomly sampled notices, the two links agreed 60 times, and they also agree for the wrong entry this rule has to catch, so it cannot tell them apart. Trust Retraction Watch only (18 of the 60 were reported by the publisher alone, and in each of those the title or the notice itself says so). A "confirmation pending" status on a filed record (a temporary failure would become part of a permanent record; the submission waits in `pending/` instead, as C-02c requires).
- **Reason:** The Lancet's metadata for 10.1016/s0140-6736(20)31180-6 lists a different retracted article as its notice. A false retraction warning is a serious provenance error.
- **Known limit:** titles are compared as registered, so a notice that shortens or rewords the paper's title leaves the retraction reported and not confirmed.
- **Affects:** C-03f, C-03g, vocabulary, domain, verify, revise, filing, validation, site.

### D-014 — How is publication status refreshed, and which word wins?
- **Date:** 2026-12-31
- **Decided by:** owner and auditor
- **Status:** active
- **Decision:** A status-only revision, by explicit submission (C-03h). "Retracted" and "withdrawn" stay separate events: a title marked "WITHDRAWN:" establishes a withdrawal, and a registry entry calling it a retraction is kept beside it as unconfirmed.
- **Alternatives:** Scheduled rechecks (AGENTS.md rules them out). Full reverification of every paper (contacts every reference to answer one question). Treating both words as one status (hides what each publisher said).
- **Reason:** The Atlas records what was stated and by whom. Status can change long after a bibliography was checked.
- **Affects:** C-03f, C-03h, vocabulary, domain, verify, revise, validation, site, `scripts/request_status_check.py`.

### D-015 — What does search do when it is not sure?
- **Date:** 2026-12-31
- **Decided by:** owner and auditor (separate channels); thresholds by the implementer, from measurement
- **Status:** active
- **Decision:** C-08d. Direct matches are unchanged. Up to five possible matches fill a list shorter than five, each matching two of the reader's words and 15% of the question's information.
- **Alternatives:** Remove the cutoffs (every unanswerable question then returns papers). Lower them for all results (weak matches would look as sure as strong ones). Accept one matching word (more found, but papers were offered for unanswerable questions).
- **Reason:** The first independent benchmark found 26 of 44 answerable questions with no result, while the right papers were ranked well and then withheld (SPA-062).
- **Affects:** C-08d, search.js, search page, tests/measure_channels.py.

### D-016 — How does the library grow to about 20,000 papers without lowering its standard?
- **Date:** 2026-12-31
- **Decided by:** owner (scale, free and public, stock local model for drafting) and auditor (stages, assurance, sample sizes)
- **Status:** accepted, not yet implemented (SPA-070 to SPA-074)
- **Decision:** Bulk ingestion, independent verification and publication are separate stages. Every record is validated deterministically. Independent live checks cover a random sample, chosen only after the batch is committed and hashed, and a targeted sample of higher-risk records: all 100 of the pilot, then 300 of each 1,000. A systematic defect halts the batch until it is corrected and revalidated; failed samples are not swapped out. Crossref's yearly file is another source adapter under the existing rules, and it cannot turn `source-verified` into `verified`. A local model drafts summaries and tags and never decides admission; two passes of one model are not independent evidence. Each paper's licence is recorded, and full text is hosted only where the licence allows it.
- **Alternatives:** Looking up every paper live (about 200 hours at today's pace). Trusting local results without rechecks. A random sample alone (it cannot clear unsampled records or reliably find errors concentrated in one publisher).
- **Reason:** 20,000 papers is an engineering milestone, not a different evidentiary standard.
- **Affects:** every layer.
