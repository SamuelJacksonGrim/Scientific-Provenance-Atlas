---
artifact: Flows
status: partial
order: 3
fills: "behavioral and failure flows"
depends_on: [Architecture]
filled_by: both
last_decision: D-001
---

# Flows

## Submission and execution
1. Qualifying push/manual run reads current committed main; enumerate immutable submissions lacking receipts.
2. Parse and normalize candidate; determine exact identity and validate controlled labels. Unknown/ambiguous classifications must not silently create divergent drawers.
3. Check duplicate identity; independently audit source metadata and accessible bibliography; record the basis and limitations.
4. Classify audit outcome; create a canonical record only on verification success, otherwise an exception record. Preserve original submission and outcome receipt.
5. Independently validate record/receipt consistency; generate cabinet, indexes, links, catalog and site from canonical inputs.
6. Check artifact, commit generated state without force-push and publish only validated output. Proposed: bind artifact to exact source revision, verify freshness before deploy.
7. Reader navigates subject/mechanism, exact identifier, ranked search or separately labeled related discoveries. No reader path mutates records.

## Error flow
- Transient source failures: bounded retry, then unverified; hard missing source: broken-links; demonstrated mismatch: contaminated-references. Do not call access failure fabrication.
- Malformed submission: preserve input and reason, quarantine. Unexpected invariant violation: fail loudly.
- Generated corruption: clean regenerate once, validate again; failure stops publication. Source corruption: do not infer a repair.
- Concurrent main changes: retry bounded against current main, never force-push. Stale publication refusal and crash-consistent record/receipt staging are still planned.
- Corrections: new immutable evidence and explicit revision/supersession path (planned). Do not overwrite accepted content ad hoc.

## Triggers
Research/build-input paths and manual dispatch only. TODO/AGENTS/root README/architecture documents do not trigger publication unless changed alongside actual build inputs. No recurring audit.

## Discovery flow

```mermaid
flowchart LR
    P[Canonical verified records] --> L[Lexical index]
    P --> R[Typed references and relationships]
    P -.-> S[Statistical association index — planned]
    Q[Reader query] --> L
    L --> D[Direct search results]
    D --> R
    D -.-> S
    R --> A[Explained related results]
    S -.-> A
    D --> V[Read-only discovery view]
    A --> V
```

Direct matches and graph-expanded candidates are presented distinctly. Statistical associations remain proposed until benchmarked; they do not establish citations, identity, or scientific mechanisms. The [information-processing example](../assets/associative-discovery.svg) illustrates the desired concept navigation, not populated research data.
