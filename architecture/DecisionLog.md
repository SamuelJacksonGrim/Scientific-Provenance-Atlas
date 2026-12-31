---
artifact: DecisionLog
status: partial
order: 99
fills: "consequential architectural decisions"
depends_on: []
filled_by: both
last_decision: D-001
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
