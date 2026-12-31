# Scientific Provenance Atlas — automation checklist

Updated: 2026-12-31. Shared GitHub work ledger; exclude from the public Pages build. Read AGENTS.md first.

## Status key

- `[ ]` Open — queued, not started.
- `[/]` In Progress — active work.
- `[?]` Blocked / Pending — dependency or missing verification.
- `[~]` Parked — intentionally deferred; specify revisit trigger.
- `[x]` Complete — scoped acceptance passed; retain evidence.
- `[-]` Dropped — intentionally rejected; retain reason.

## 1. Next — website navigation and discovery

- [ ] SPA-001 — Generate subject tree from actual cabinet directories, including empty categories and nested subcategories; verify empty and populated cabinets. Use a deterministic taxonomy/alias registry with stable slugs (TorqueLedger service catalog pattern).
- [ ] SPA-002 — Expand/collapse each subject and display direct and descendant paper counts; verify mobile and desktop navigation.
- [ ] SPA-003 — Add breadcrumbs and direct subject/mechanism links on paper pages; verify all generated links and cross-disciplinary membership.
- [ ] SPA-004 — Make keyword search accessible site-wide; verify title, author, year, subject, mechanism and contribution matches. Route DOI/arXiv identifiers to exact lookup before general text search; share normalization across indexes and query paths (TorqueLedger Find/NameWords).
- [ ] SPA-005 — Implement deterministic ranked search (BM25) with typo tolerance and partial matching; test exact-match priority, misspellings, empty queries and no-result behavior. Use one document per canonical paper, weighted title/metadata, deduplicated terms and corpus statistics; do not transplant Resonance Memory's recall-specific thresholds without Atlas measurements.
- [ ] SPA-006 — Add deterministic concept matching via curated synonyms and mechanism tags; test known related concepts and false-positive controls. Distinguish exact aliases from narrower/broader/related concepts, retain original spelling and reject alias collisions; never make a synonym match establish bibliographic identity.
- [ ] SPA-007 — Add associative discovery through typed references, backlinks and related-paper edges; distinguish direct results from graph-expanded matches and proposed analogies. Start with bounded one-hop expansion, show the path/reason, avoid hub pollution and keep graph candidates separate from primary ranking until a measured improvement (RM activation/H4 findings).
- [ ] SPA-008 — Add subject/mechanism/author/year filters; verify intersection behavior and mobile usability.
- [ ] SPA-009 — Improve responsive visual styling, counts, theme and empty states while preserving a simple accessible layout; verify contrast, keyboard navigation and touch targets.

## 2. Automation and deployment

- [x] SPA-010 — Create cabinet placeholders, immutable submission template, provenance drawers and processing receipts; scaffold committed d185f3b88ce970fc761ec05d0fc0f405b3153f15.
- [x] SPA-011 — Implement initial deterministic metadata/bibliography verification, deduplication and quarantine; offline tests passed in Actions run 53008959487 (8 tests; 2026-12-31). Live source verification remains SPA-017.
- [x] SPA-012 — Generate cabinet indexes, static site and JSON catalog; validated build uploaded in run 53008959487 (2026-12-31). Empty-directory navigation remains SPA-001.
- [x] SPA-013 — Bounded clean rebuild retry, visible failure and prior local build preservation; offline injected-failure tests passed in run 53008959487 (2026-12-31). Live deployment failure behavior remains SPA-018.
- [x] SPA-014 — Initial Pages site accessible — user confirmed and supplied screenshot of live Subjects page, 2026-12-31. This does not establish subsequent automatic deployment success.
- [?] SPA-015 — Confirm post-enablement Actions deployment end to end — earlier observed run 53008959487 built successfully but Configure Pages failed; user subsequently enabled Pages. Need inspect a later successful deployment run.
- [ ] SPA-016 — Verify concurrent submissions, reruns, duplicate receipts and Git push contention; demonstrate no lost records, no force push and no stale deployment. Bind validation and deploy artifact to the exact committed source revision; test stale-revision refusal (TorqueLedger version-aware writes).
- [ ] SPA-017 — Exercise actual Crossref DOI and arXiv HTML submissions against live sources, including a confirmed mismatch and inaccessible reference; verify registry and bibliography evidence, canonical filing, exception routing and provenance labels without publishing fake test fixtures.
- [ ] SPA-018 — Verify live deployment recovery with a controlled failing build in an isolated test context; ensure no invalid artifact replaces the working site and workflow failure is visible.
- [ ] SPA-019 — Harden malformed metadata, timeouts, redirect safety, retry bounds and submission size limits; add focused offline regression tests.
- [ ] SPA-020 — Review bibliography coverage and evidence limitations; require fail-closed handling and accurate labels, never imply deposited metadata certifies complete full text.
- [ ] SPA-021 — Define and test explicit correction/supersession of accepted records and resubmission of rejected entries; preserve original evidence and history without silently changing provenance. Use immutable evidence and explicit revision/supersession links; reject stale updates and preserve unresolved disagreements (TorqueLedger append-only and RM temporal rules).
- [ ] SPA-022 — Review generated GitHub Markdown cross-links and stable IDs across drawer moves; ensure indexes, catalog and site remain consistent. Plan/dry-run moves, refuse overwrites, verify unchanged record content, regenerate links from IDs and verify all destinations (RM cabinet).
- [ ] SPA-023 — Establish practical submission throughput and large-library build/search benchmarks; optimize only where measured bottlenecks appear. Use reproducible synthetic data and measure first/search/deep/next/previous/return navigation and build size/time (TorqueLedger FindSpeedTests).

## 3. Cross-repository hardening (review 2026-12-31)

- [ ] SPA-030 — Build a golden retrieval regression corpus with known relevant/irrelevant results, exact IDs, homonyms, numerical distinctions, synonyms, typos, competing findings and hub-heavy graphs. Report precision/recall at k and no-result behavior; compare changes with the baseline before promotion (Resonance Memory golden/eval discipline).
- [ ] SPA-031 — Resolve DOI/arXiv and publication-version aliases conservatively using explicit registry evidence; flag collisions, never merge on title similarity alone, retain distinct preprint/published versions and source IDs (TorqueLedger IdentifierReindex and RM entity identity).
- [ ] SPA-032 — Add schema-versioned, content-hashed derived indexes and build manifests; verify artifact checksums, safe rebuild on corruption, and no generated/private/exception records in verified search. Reuse unchanged derived data only if profiling warrants it (RM recall cache; TorqueLedger verified backup).
- [ ] SPA-033 — Add bounded paged results and stable search/sort/filter navigation state; verify return-to-record, stale cursors or equivalent static-page behavior, and counts before pagination (TorqueLedger FindRecords).
- [ ] SPA-034 — Make source-record and receipt creation crash-consistent for local reruns as well as CI; stage and validate the pair, safely recover interrupted derived writes, refuse ambiguous source changes (TorqueLedger transaction and upgrade-marker patterns).
- [?] SPA-035 — Restrict automatic rebuild triggers to research/build inputs. Implemented in 39501896e11ae8ee7862f17e8b3ba76553d0f73f: explicit input path allowlist and manual workflow_dispatch retained. Workflow-changing push queued run 53014132188; confirm successful run and that a checklist-only commit does not trigger Actions before closing. Keep allowlist aligned with future build inputs.
- [~] SPA-036 — Deterministic classification suggestions from catalog aliases and TF-IDF/BM25 similarity to accepted records; revisit after there is a representative corpus and labeled acceptance fixtures. Suggestions only: no automatic provenance promotion or inferred scientific claims.

- [~] SPA-037 — Inspect the local TorqueLedger checkout on Samuel's PC for additional ML-inspired filing or automation concepts absent from the remote default branch. Revisit when the computer is available; compare local branches, uncommitted files and notes before claiming anything is implemented.

Review sources: [TorqueLedger search](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/src/TorqueLedger.Application/ShopService.Find.cs), [catalog generator](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/scripts/generate_service_catalog.py), [identifier reindex](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/src/TorqueLedger.Data/Migrations/IdentifierReindex.cs), [upgrade marker](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/src/TorqueLedger.Data/Upgrade/UpgradeMarker.cs), [search benchmark](https://github.com/SamuelJacksonGrim/TorqueLedger/blob/main/tests/TorqueLedger.Tests/Application/FindSpeedTests.cs), [RM lexical ranking](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/hooks/memory-system/lexical.js), [RM cabinet](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/guides/CABINET.md), [RM activation verdict](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/research/lanes/activation-in-rank-verdict.md), [RM H4](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/research/lanes/h4-related-discovery.md). Adapt concepts independently; check licenses before copying code. No runtime AI or scheduled audits.

## 4. Parked and dropped decisions

- [~] SPA-024 — Add DataCite/OpenAlex or other registry support; revisit when verified source coverage is demonstrably limited by unsupported registries. Preserve fail-closed behavior.
- [~] SPA-025 — Interactive relationship graph; revisit after ordinary navigation and related-paper links work with a populated collection.
- [~] SPA-026 — Embedding-based semantic search; revisit only if deterministic ranked, concept and associative search prove inadequate and Samuel approves the dependency change.
- [-] SPA-027 — Scheduled monthly link audits — rejected; verify on submission only.
- [-] SPA-028 — AI inference service in the automation pipeline — rejected; use deterministic scripts, no hosted AI dependency.
- [-] SPA-029 — Separate maintained website database or duplicate paper records — rejected; canonical files are the single source of truth.

## Handoff

Next work: SPA-001 through SPA-004, followed by deterministic ranked and associative search. Verify current Pages workflow status before claiming deployment success. No research-paper ingestion tasks belong in this checklist. SPA-035 implementation is committed; pending live trigger verification. SPA-037 is parked until the PC is available.
