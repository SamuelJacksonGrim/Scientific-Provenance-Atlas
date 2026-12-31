# Scientific Provenance Atlas — automation checklist

Updated: 2026-12-31. Shared GitHub work ledger; exclude from Pages. Read AGENTS.md and [architecture](architecture/README.md) first.

## Status key

- `[ ]` Open — queued, not started.
- `[/]` In Progress — active work.
- `[?]` Blocked / Pending — dependency or missing verification.
- `[~]` Parked — intentionally deferred; specify revisit trigger.
- `[x]` Complete — scoped acceptance passed; retain evidence.
- `[-]` Dropped — intentionally rejected; retain reason.

## Dependency order

Stable SPA IDs identify tasks, not priority. Layers express ownership and prerequisites. Within an active layer, work highest-priority unblocked items in order; `requires` lists additional gates. Drafting a dependent design is allowed while upstream work is open; do not promote it to accepted implementation if a required root contract or gate is missing. Completed scaffold evidence stays complete for its original scope, not for newly defined contracts. System checks span every layer; no need to wait until the end to test.

```
L0 Root: intent → architecture/flows → contracts → vocabulary/schemas → interfaces/modules/dependencies
L1 Core: identity → source verification → classification → canonical filing
L2 Derived: integrity → indexes/graph → search projections
L3 Delivery: navigation → retrieval → presentation
SYS: validation, CI, publication and recovery (cross-cutting)
```

## L0 — Root contracts and domain language (next)

- [ ] SPA-038 — Reconcile the draft blueprint artifacts against current implementation and owner intent; review full-depth scope, authority, invariants, bounds and known gaps. Run upstream architecture validator when available; only then promote artifact status. Draft files exist.
- [ ] SPA-039 — Establish one versioned, machine-readable domain vocabulary and controlled classifier registry: provenance states, receipt outcomes, relation kinds, subject paths, mechanism tags, alias kinds, provider/publication-type mappings and failure reasons. Seed from existing names/directories; test unknowns, collisions, synonyms and cross-language parity. Apply resonance-journal-blind's single-owner, versioned normalization discipline; preserve scientific numbers, symbols, acronyms, negation and multiword terms (do not inherit its journal stopword/plural rules verbatim). requires: SPA-038.
- [ ] SPA-040 — Define executable shared schemas and boundary types for submissions, records, evidence, receipts, catalog and relations; normalize identifiers/paths in one domain boundary, add schema-version compatibility and negative fixtures. Version tokenization/normalization separately; rebuild derived indexes on incompatible changes and report canonical alias collisions without silently merging. requires: SPA-038, SPA-039.
- [ ] SPA-041 — Enforce module authority, allowed import directions and contract conformance in CI; independent validators and fixture-based checks catch unauthorized provenance promotion, schema drift and forbidden dependencies. Update architecture and code in the same change. requires: SPA-040.
- [ ] SPA-042 — Reconcile README, submission template and actual JSON-frontmatter record format; verify contributor instructions use canonical vocabulary and distinguish proposed behavior from implemented behavior. requires: SPA-039, SPA-040.

## SYS — Cross-cutting integrity, automation and publication

- [x] SPA-014 — Initial Pages site accessible — user confirmed and supplied screenshot of live Subjects page, 2026-12-31. This does not establish subsequent automatic deployment success.
- [x] SPA-015 — Confirm post-enablement Actions deployment end to end — workflow run 53014132188 completed successfully (2026-12-31). This confirms deployment workflow, not the live-source submission path (SPA-017).
- [x] SPA-035 — Restrict rebuilds to research/build inputs; commit 39501896e11ae8ee7862f17e8b3ba76553d0f73f ran successfully (53014132188); checklist-only commit 3b14965b3bedd5eb721eadc311c62099b05448d4 had no push workflow run when rechecked 2026-12-31. Manual dispatch retained.
- [ ] SPA-016 — Verify concurrent submissions, reruns, duplicate receipts and Git push contention; demonstrate no lost records, no force push and no stale deployment. Bind validation and deploy artifact to the exact committed source revision; test stale-revision refusal (TorqueLedger version-aware writes).
- [ ] SPA-018 — Verify live deployment recovery with a controlled failing build in an isolated test context; ensure no invalid artifact replaces the working site and workflow failure is visible.
- [ ] SPA-032 — Add schema-versioned, content-hashed derived indexes and build manifests; verify artifact checksums, safe rebuild on corruption, and no generated/private/exception records in verified search. Reuse unchanged derived data only if profiling warrants it (RM recall cache; TorqueLedger verified backup).
- [ ] SPA-034 — Make source-record and receipt creation crash-consistent for local reruns as well as CI; stage and validate the pair, safely recover interrupted derived writes, refuse ambiguous source changes (TorqueLedger transaction and upgrade-marker patterns).
- [ ] SPA-043 — Verify the contract suite on every relevant push, including changes to machine-readable root contracts/registries and tests; architecture/TODO-only prose edits must not rebuild Pages. Add explicit future build-input paths to the allowlist when introduced. requires: SPA-041.
- [ ] SPA-044 — End-to-end acceptance gate: prove real submission, exception routing, generated navigation, revision-bound publication, and failed-build preservation on isolated fixtures and authorized live sources; record exact evidence rather than treating a green build as proof of every contract. requires: SPA-017, SPA-018, SPA-041.

## L1 — Core ingestion, identity and filing

- [x] SPA-010 — Create cabinet placeholders, immutable submission template, provenance drawers and processing receipts; scaffold committed d185f3b88ce970fc761ec05d0fc0f405b3153f15.
- [x] SPA-011 — Implement initial deterministic metadata/bibliography verification, deduplication and quarantine; offline tests passed in Actions run 53008959487 (8 tests; 2026-12-31). Live source verification remains SPA-017.
- [ ] SPA-019 — Harden malformed metadata, timeouts, redirect safety, retry bounds and submission size limits; add focused offline regression tests. Respect provider Retry-After/rate limits within a total request budget, distinguish permanent/transient failures, and retain existing public-HTTPS/TLS protections (scraper-framework retry/backoff pattern).
- [ ] SPA-020 — Review bibliography coverage and evidence limitations; require fail-closed handling and accurate labels, never imply deposited metadata certifies complete full text. Capture source-specific extraction evidence and field origin (registry field, bibliography entry, structured HTML context); prohibit loose title/context parsing from silently supplying missing bibliographic identity.
- [ ] SPA-046 — Define versioned source-adapter profiles (supported provider, expected metadata structure, parser version, required fields, request budget, evidence basis) under one registry; add recorded/synthetic response fixtures for malformed JSON/XML, HTML selector/layout changes, missing versus empty bibliography, duplicate links and conflicting fields. Detect extraction drift on actual submissions only using bounded provider/parser-specific diagnostics; compare against prior healthy observations before recording the current sample, make failures visible, and quarantine unresolved results instead of guessing replacement selectors. requires: SPA-039, SPA-040.
- [ ] SPA-031 — Resolve DOI/arXiv and publication-version aliases conservatively using explicit registry evidence; flag collisions, never merge on title similarity alone, retain distinct preprint/published versions and source IDs (TorqueLedger IdentifierReindex and RM entity identity). Consolidate repeated observations of the same exact identifier without discarding contradictory evidence; prefer explicitly sourced complete metadata, not higher relevance score.
- [ ] SPA-017 — Exercise actual Crossref DOI and arXiv HTML submissions against live sources, including a confirmed mismatch and inaccessible reference; verify registry and bibliography evidence, canonical filing, exception routing and provenance labels without publishing fake test fixtures.
- [ ] SPA-021 — Define and test explicit correction/supersession of accepted records and resubmission of rejected entries; preserve original evidence and history without silently changing provenance. Use immutable evidence and explicit revision/supersession links; reject stale updates and preserve unresolved disagreements (TorqueLedger append-only and RM temporal rules).

New/changed core implementation must conform to SPA-039–041. SPA-017 live-source acceptance can expose deficiencies before those gates close; do not equate a successful metadata request with full bibliographic verification.

## L2 — Derived structure and discovery foundations

- [x] SPA-012 — Generate cabinet indexes, static site and JSON catalog; validated build uploaded in run 53008959487 (2026-12-31). Empty-directory navigation remains SPA-001.
- [x] SPA-013 — Bounded clean rebuild retry, visible failure and prior local build preservation; offline injected-failure tests passed in run 53008959487 (2026-12-31). Live deployment failure behavior remains SPA-018.
- [ ] SPA-022 — Review generated GitHub Markdown cross-links and stable IDs across drawer moves; ensure indexes, catalog and site remain consistent. Plan/dry-run moves, refuse overwrites, verify unchanged record content, regenerate links from IDs and verify all destinations (RM cabinet).
- [ ] SPA-030 — Build a golden retrieval regression corpus with known relevant/irrelevant results, exact IDs, homonyms, numerical distinctions, synonyms, typos, competing findings and hub-heavy graphs. Report precision/recall at k and no-result behavior; compare changes with the baseline before promotion (Resonance Memory golden/eval discipline). Keep relevance, evidence completeness and anomaly flags as separate fields; test that unusual or older research is not penalized merely for being unusual or old (scraper-framework scoring/flag separation). Add independent count/postings conservation, rebuild equivalence, rollback and tokenizer migration checks where applicable, following resonance-journal-blind's test ledger pattern.
- [ ] SPA-001 — Generate subject tree from actual cabinet directories, including empty categories and nested subcategories; verify empty and populated cabinets. Use a deterministic taxonomy/alias registry with stable slugs (TorqueLedger service catalog pattern).
- [ ] SPA-006 — Add deterministic concept matching via curated synonyms and mechanism tags; test known related concepts and false-positive controls. Distinguish exact aliases from narrower/broader/related concepts, retain original spelling and reject alias collisions; never make a synonym match establish bibliographic identity.
- [ ] SPA-007 — Add associative discovery through typed references, backlinks and related-paper edges; distinguish direct results from graph-expanded matches and proposed analogies. Start with bounded one-hop expansion, show the path/reason, avoid hub pollution and keep graph candidates separate from primary ranking until a measured improvement (RM activation/H4 findings). Adapt resonance-journal-blind's typed explainable path pattern; distinguish observed bibliographic edges, declared conceptual edges and statistical suggestions. Reference visual: [associative discovery SVG](assets/associative-discovery.svg) and [discovery flow](architecture/Flows.md#discovery-flow). Static illustration does not complete this task.
- [ ] SPA-023 — Establish practical submission throughput and large-library build/search benchmarks; optimize only where measured bottlenecks appear. Use reproducible synthetic data and measure first/search/deep/next/previous/return navigation and build size/time (TorqueLedger FindSpeedTests).

SPA-001 taxonomy projection requires SPA-039/040; SPA-006 and SPA-007 require typed aliases/relations and SPA-030 retrieval fixtures before promotion. Direct search and graph expansion remain separate.

## L3 — Reader navigation and search

- [ ] SPA-002 — Expand/collapse each subject and display direct and descendant paper counts; verify mobile and desktop navigation.
- [ ] SPA-003 — Add breadcrumbs and direct subject/mechanism links on paper pages; verify all generated links and cross-disciplinary membership.
- [ ] SPA-004 — Make keyword search accessible site-wide; verify title, author, year, subject, mechanism and contribution matches. Route DOI/arXiv identifiers to exact lookup before general text search; share normalization across indexes and query paths (TorqueLedger Find/NameWords).
- [ ] SPA-005 — Implement deterministic ranked search (BM25) with typo tolerance and partial matching; test exact-match priority, misspellings, empty queries and no-result behavior. Use one document per canonical paper, weighted title/metadata, deduplicated terms and corpus statistics; do not transplant Resonance Memory's recall-specific thresholds without Atlas measurements.
- [ ] SPA-008 — Add subject/mechanism/author/year filters; verify intersection behavior and mobile usability.
- [ ] SPA-033 — Add bounded paged results and stable search/sort/filter navigation state; verify return-to-record, stale cursors or equivalent static-page behavior, and counts before pagination (TorqueLedger FindRecords).
- [ ] SPA-009 — Improve responsive visual styling, counts, theme and empty states while preserving a simple accessible layout; verify contrast, keyboard navigation and touch targets.

SPA-002/003 require SPA-001; SPA-004 requires shared query vocabulary and exact identity normalization (SPA-039/040); SPA-005 requires SPA-004/030; SPA-008/033 use the same query/filter contract. Visual polish follows working navigation; test responsive behavior throughout.

## Parked and dropped decisions

- [~] SPA-024 — Add DataCite/OpenAlex or other registry support; revisit when verified source coverage is demonstrably limited by unsupported registries. Preserve fail-closed behavior.
- [~] SPA-025 — Interactive relationship graph; revisit after ordinary navigation and related-paper links work with a populated collection.
- [~] SPA-026 — Embedding-based semantic search; revisit only if deterministic ranked, concept and associative search prove inadequate and Samuel approves the dependency change.
- [~] SPA-036 — Deterministic classification suggestions from catalog aliases and TF-IDF/BM25 similarity to accepted records; revisit after there is a representative corpus and labeled acceptance fixtures. Suggestions only: no automatic provenance promotion or inferred scientific claims.
- [~] SPA-045 — Evaluate corpus-derived statistical term associations using resonance-journal-blind's distance-weighted co-occurrence, normalized PMI and confidence damping as a candidate discovery layer. Requires representative verified corpus, SPA-030 retrieval fixtures and versioned scientific tokenization (SPA-039/040); compare against BM25/declared relations, cap fanout and postings work, show source/path/evidence, never infer citations or validated scientific mechanisms. Rebuild from canonical records, not a second source of truth. No model or runtime database required.
- [~] SPA-047 — Evaluate an explicit, bounded, user-triggered candidate discovery/import tool over supported public scholarly APIs, adapting scraper-framework fetch → parse → deduplicate → rank → export. Revisit after SPA-017 and SPA-046 pass and owner approves discovery scope. Return candidate metadata with source/evidence/why and unresolved fields; never auto-admit, auto-crawl references recursively, schedule audits or bypass provider access policies. Use existing submission-time verification for admission.
- [~] SPA-037 — Inspect the local TorqueLedger checkout on Samuel's PC for additional ML-inspired filing or automation concepts absent from the remote default branch. Revisit when the computer is available; compare local branches, uncommitted files and notes before claiming anything is implemented.
- [-] SPA-027 — Scheduled monthly link audits — rejected; verify on submission only.
- [-] SPA-028 — AI inference service in the automation pipeline — rejected; use deterministic scripts, no hosted AI dependency.
- [-] SPA-029 — Separate maintained website database or duplicate paper records — rejected; canonical files are the single source of truth.

Review sources: [TorqueLedger search](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/src/TorqueLedger.Application/ShopService.Find.cs), [catalog generator](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/scripts/generate_service_catalog.py), [identifier reindex](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/src/TorqueLedger.Data/Migrations/IdentifierReindex.cs), [upgrade marker](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/src/TorqueLedger.Data/Upgrade/UpgradeMarker.cs), [search benchmark](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/tests/TorqueLedger.Tests/Application/FindSpeedTests.cs), [RM lexical ranking](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/hooks/memory-system/lexical.js), [RM cabinet](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/guides/CABINET.md), [RM activation verdict](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/research/lanes/activation-in-rank-verdict.md), [RM H4](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/research/lanes/h4-related-discovery.md). Adapt concepts independently; check licenses before copying code. No runtime AI or scheduled audits.

Additional review: [resonance-journal-blind](https://github.com/SamuelJacksonGrim/resonance-journal-blind/tree/ef3501eae32b10fdedca817cf5fcddec1d4b9058) — [text normalization](https://github.com/SamuelJacksonGrim/resonance-journal-blind/blob/master/resonance/text.py), [edge weighting](https://github.com/SamuelJacksonGrim/resonance-journal-blind/blob/master/resonance/weights.py), [recall paths](https://github.com/SamuelJacksonGrim/resonance-journal-blind/blob/master/resonance/recall.py), [invariants](https://github.com/SamuelJacksonGrim/resonance-journal-blind/blob/master/architecture/Contracts.md), [tests](https://github.com/SamuelJacksonGrim/resonance-journal-blind/blob/master/tests/test_resonance.py). Inspection only: tests not executed; source tokenizer is v2 while Types still states v1. Do not adopt exact weights, lossy token rules, SQLite/MCP or graph traversal bounds without Atlas-specific validation. Reuse concepts independently, respecting licensing.

Additional review: [scraper-framework](https://github.com/SamuelJacksonGrim/scraper-framework/tree/eee5885153148a8c3b84eecf4cd7eb6f4a3b7c7a) — [config](https://github.com/SamuelJacksonGrim/scraper-framework/blob/main/config.py), [fetch](https://github.com/SamuelJacksonGrim/scraper-framework/blob/main/fetch.py), [parser and drift](https://github.com/SamuelJacksonGrim/scraper-framework/blob/main/parse.py), [scoring](https://github.com/SamuelJacksonGrim/scraper-framework/blob/main/scoring.py). Inspection only, no tests executed. Adapt provider profiles, contextual extraction, drift diagnostics, typed anomaly flags and duplicate observations. Do not copy generic retry-all behavior, silent history failures, uncalibrated confidence, domain-specific exclusion/size heuristics or external dependencies. The parser records the current observation before evaluating drift and mixes selector histories; confidence is a secondary sort key despite documentation calling it display-only. Atlas must explicitly test these distinctions; no scheduled scraping or neural dependency.

Architecture source: [Blueprint Schema](https://github.com/SamuelJacksonGrim/Architecture-Blueprints-Frameworks/blob/main/SCHEMA.md), [Pipeline](https://github.com/SamuelJacksonGrim/Architecture-Blueprints-Frameworks/blob/main/PIPELINE.md), [Quality Bar](https://github.com/SamuelJacksonGrim/Architecture-Blueprints-Frameworks/blob/main/QUALITY-BAR.md), [Selector](https://github.com/SamuelJacksonGrim/Architecture-Blueprints-Frameworks/blob/main/SELECTOR.md). This project uses ordinary pipeline templates, not an agent-loop skeleton.

## Handoff

Next: SPA-038 → SPA-039 → SPA-040 → SPA-041/042, then core and projection slices. Preserve and extend existing working code; do not rebuild the system merely to match a diagram. System-plane checks run throughout. SPA-037 remains parked until the PC is available. No task is actively running.
