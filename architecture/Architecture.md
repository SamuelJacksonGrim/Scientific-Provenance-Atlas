---
artifact: Architecture
status: partial
order: 2
fills: "structural blueprint"
depends_on: []
filled_by: both
last_decision: D-010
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

## Elegant Einstein — the discovery subsystem (L2 → L3)

> The Atlas stores knowledge. Elegant Einstein connects it.

Elegant Einstein is the name of everything that helps a reader find and connect papers. It is part of this repository, not a separate service or a model: every result follows from a fixed rule and can be explained.

| Part | Where | Does |
|---|---|---|
| Concept vocabulary | `mechanisms` in `registry/vocabulary.json` | Names for one idea, kinds of it, and broader and related ideas, kept apart |
| Ranked search | `site/assets/search.js` | Identifier lookup, BM25 over weighted fields, spelling correction, concept matching |
| Associative discovery | `scripts/discovery.py` | One-step links between papers, each with its evidence and reason |
| Benchmarks | `tests/retrieval/`, `tests/measure_retrieval.py`, `tests/measure_discovery.py` | Show whether a change helps before it is adopted |

It reads canonical records and never writes them. It cannot admit a paper, change a provenance label, add a concept or state a scientific conclusion. A corpus-derived statistical association index is a separate, parked experiment (SPA-045). See [Flows](Flows.md#discovery-flow) and contracts C-08 to C-08c.

![Illustrative information-processing concept network](../assets/associative-discovery.svg)

The subject map is a filing taxonomy. This concept network illustrates navigation across mechanisms; it does not seed actual edges or verified relationships.
