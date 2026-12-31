---
artifact: Contracts
status: partial
order: 4
fills: "guarantees and authority"
depends_on: [Architecture, Flows]
filled_by: both
last_decision: D-001
---

# Contracts — constitution

Normative design constraints. Existing gaps are tracked in TODO; documenting a rule does not prove enforcement.

| ID | Invariant and why |
|---|---|
| C-01 | One canonical record per established publication identity; ID independent of drawer. Similar titles, terms, or graph links do not prove identity. Prevent false merges. |
| C-02 | Only verifier evidence may authorize verified admission. Missing or ambiguous evidence fails closed; source reachability alone is insufficient. Preserve stated audit scope; provenance is not scientific validity. |
| C-03 | Original submissions and audit outcomes are immutable. Correct by explicit revisions/supersession, preserve prior evidence. A derived repair may never invent content or promote a record. |
| C-04 | One primary subject drawer; other subject/mechanism memberships are links. Controlled canonical labels and aliases have one authority. Unknown or ambiguous labels require explicit resolution; no silent taxonomy mutation. |
| C-05 | Relations are typed, directional where appropriate, explained and traceable. Citation requires bibliography evidence; analogy, shared method, related finding and contradiction are not citation or agreement. |
| C-06 | Derived maps, indexes, graph, catalog and HTML are rebuildable and read-only to consumers. Verified search excludes exceptions, history and work ledger. Do not treat projection as authority. |
| C-07 | Validate independently before publication; nonzero failure, bounded clean retry and last-good deployment preservation. No stale-source overwrite, forced push or invalid artifact deployment. |
| C-08 | Exact identity and direct relevance remain separate from associative discovery and classification suggestions. No inference service, no popularity-driven provenance, no automatic scientific claims. |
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

Public static hosting is not a private data service. No accounts, payment, uploads through website, or mutation listener; those controls are inapplicable until scope changes. Use textContent/escaping and a restrictive static CSP where supported (planned); no secret material in artifacts. GitHub credentials remain in scoped runner context. Current limits include 1 MB submissions, 250 reference entries, 100 related entries, 30 tags per dimension, 8 s network timeout, at most 3 attempts per hop and 6 redirect iterations, 12 MB body, 2 rebuild attempts, 3 push attempts and 55/10 minute build/deploy job limits; test and centralize rather than silently changing them. Retention of immutable evidence is intentional. CI artifact/cache limits and graph/search bounds remain work items.
