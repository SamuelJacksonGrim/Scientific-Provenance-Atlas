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

- [ ] SPA-001 — Generate subject tree from actual cabinet directories, including empty categories and nested subcategories; verify empty and populated cabinets.
- [ ] SPA-002 — Expand/collapse each subject and display direct and descendant paper counts; verify mobile and desktop navigation.
- [ ] SPA-003 — Add breadcrumbs and direct subject/mechanism links on paper pages; verify all generated links and cross-disciplinary membership.
- [ ] SPA-004 — Make keyword search accessible site-wide; verify title, author, year, subject, mechanism and contribution matches.
- [ ] SPA-005 — Implement deterministic ranked search (BM25) with typo tolerance and partial matching; test exact-match priority, misspellings, empty queries and no-result behavior.
- [ ] SPA-006 — Add deterministic concept matching via curated synonyms and mechanism tags; test known related concepts and false-positive controls.
- [ ] SPA-007 — Add associative discovery through typed references, backlinks and related-paper edges; distinguish direct results from graph-expanded matches and proposed analogies.
- [ ] SPA-008 — Add subject/mechanism/author/year filters; verify intersection behavior and mobile usability.
- [ ] SPA-009 — Improve responsive visual styling, counts, theme and empty states while preserving a simple accessible layout; verify contrast, keyboard navigation and touch targets.

## 2. Automation and deployment

- [x] SPA-010 — Create cabinet placeholders, immutable submission template, provenance drawers and processing receipts; scaffold committed d185f3b88ce970fc761ec05d0fc0f405b3153f15.
- [x] SPA-011 — Implement initial deterministic metadata/bibliography verification, deduplication and quarantine; offline tests passed in Actions run 53008959487 (8 tests; 2026-12-31). Live source verification remains SPA-017.
- [x] SPA-012 — Generate cabinet indexes, static site and JSON catalog; validated build uploaded in run 53008959487 (2026-12-31). Empty-directory navigation remains SPA-001.
- [x] SPA-013 — Bounded clean rebuild retry, visible failure and prior local build preservation; offline injected-failure tests passed in run 53008959487 (2026-12-31). Live deployment failure behavior remains SPA-018.
- [x] SPA-014 — Initial Pages site accessible — user confirmed and supplied screenshot of live Subjects page, 2026-12-31. This does not establish subsequent automatic deployment success.
- [?] SPA-015 — Confirm post-enablement Actions deployment end to end — earlier observed run 53008959487 built successfully but Configure Pages failed; user subsequently enabled Pages. Need inspect a later successful deployment run.
- [ ] SPA-016 — Verify concurrent submissions, reruns, duplicate receipts and Git push contention; demonstrate no lost records, no force push and no stale deployment.
- [ ] SPA-017 — Exercise actual Crossref DOI and arXiv HTML submissions against live sources, including a confirmed mismatch and inaccessible reference; verify registry and bibliography evidence, canonical filing, exception routing and provenance labels without publishing fake test fixtures.
- [ ] SPA-018 — Verify live deployment recovery with a controlled failing build in an isolated test context; ensure no invalid artifact replaces the working site and workflow failure is visible.
- [ ] SPA-019 — Harden malformed metadata, timeouts, redirect safety, retry bounds and submission size limits; add focused offline regression tests.
- [ ] SPA-020 — Review bibliography coverage and evidence limitations; require fail-closed handling and accurate labels, never imply deposited metadata certifies complete full text.
- [ ] SPA-021 — Define and test explicit correction/supersession of accepted records and resubmission of rejected entries; preserve original evidence and history without silently changing provenance.
- [ ] SPA-022 — Review generated GitHub Markdown cross-links and stable IDs across drawer moves; ensure indexes, catalog and site remain consistent.
- [ ] SPA-023 — Establish practical submission throughput and large-library build/search benchmarks; optimize only where measured bottlenecks appear.

## 3. Parked and dropped decisions

- [~] SPA-024 — Add DataCite/OpenAlex or other registry support; revisit when verified source coverage is demonstrably limited by unsupported registries. Preserve fail-closed behavior.
- [~] SPA-025 — Interactive relationship graph; revisit after ordinary navigation and related-paper links work with a populated collection.
- [~] SPA-026 — Embedding-based semantic search; revisit only if deterministic ranked, concept and associative search prove inadequate and Samuel approves the dependency change.
- [-] SPA-027 — Scheduled monthly link audits — rejected; verify on submission only.
- [-] SPA-028 — AI inference service in the automation pipeline — rejected; use deterministic scripts, no hosted AI dependency.
- [-] SPA-029 — Separate maintained website database or duplicate paper records — rejected; canonical files are the single source of truth.

## Handoff

Next work: SPA-001 through SPA-004, followed by deterministic ranked and associative search. Verify current Pages workflow status before claiming deployment success. No research-paper ingestion tasks belong in this checklist. No item is marked in progress because this is a handoff, not a running development session.
