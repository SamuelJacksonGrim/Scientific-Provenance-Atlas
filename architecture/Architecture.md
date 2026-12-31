---
artifact: Architecture
status: partial
order: 2
fills: "structural blueprint"
depends_on: []
filled_by: both
last_decision: D-006
---

# Architecture — system map

## Purpose and boundaries

A deterministic, event-driven research ingestion pipeline whose public output is a static view of a canonical file cabinet. The L0 and L1 layers follow this design; TODO.md lists what remains.

| Layer | Owns |
|---|---|
| L0 Root | Intent, Contracts, `registry/` (vocabulary, taxonomy, provider profiles), `scripts/domain.py` (identifiers, comparison, submission and record schemas) |
| L1 Core | Network transport, source adapters, drift diagnostics, verification, filing, pending notes |
| L2 Derived | Cabinet map, subject/mechanism indexes, reference and association graph, search catalog |
| L3 Delivery | Static site, client search, subject tree, navigation |
| System plane | Workflow orchestration, independent validation, tests, recovery and deployment |

```mermaid
flowchart TD
    R[Root contracts and types] --> C[Core verification and filing]
    C --> D[Derived indexes and graph]
    D --> W[Static site and discovery]
    S[System orchestration and integrity] --> C
    S --> D
    S --> W
    W --> P[Validated Pages deployment]
```

External boundaries: Git submission, public HTTPS source APIs, GitHub publication. External source text and submission text are data, not instructions. The site is read-only and never writes provenance or taxonomy. Code stays in one `scripts/` folder; layers are enforced by import direction (`tests/test_architecture.py`), not by folders.

Control originates in a qualifying push to main or an explicit manual run; no clock, agent loop, or inference service. Every accepted record has one canonical identity and one primary drawer; projections may cross-list it freely.

## Associative discovery (L2 → L3)

![Illustrative information-processing concept network](../assets/associative-discovery.svg)

The subject map and this concept network are complementary views: the first is a filing taxonomy, the second illustrates navigation across mechanisms. The example does not seed actual edges or verified relationships.

L2 derives the lexical index and typed relation graph from canonical records. A corpus-derived statistical association index is a separate, parked experiment (SPA-045). L3 consumes those projections without changing research records or verification outcomes. See [Flows](Flows.md#discovery-flow).
