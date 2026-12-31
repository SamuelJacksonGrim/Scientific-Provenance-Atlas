---
artifact: Flows
status: partial
order: 3
fills: "behavioral and failure flows"
depends_on: [Architecture]
filled_by: both
last_decision: D-006
---

# Flows

## Submission and execution
1. Qualifying push/manual run reads current committed main; enumerate immutable submissions lacking receipts.
2. Parse and normalize candidate; determine exact identity and validate controlled labels. Unknown labels are refused with a reason, so a typo cannot create a drawer.
3. Check duplicate identity. Compare title, authors and year with the registry record, reach the source page or confirm its registered location, then read the bibliography.
4. Resolve each reference separately (below). File an admitted record in one of two tiers, or an exception record. Write a receipt for a final outcome, or a pending note for a temporary failure. Preserve the submission either way.
5. Independently validate record/receipt consistency; generate cabinet, indexes, links, catalog and site from canonical inputs.
6. Check artifact, commit generated state without force-push and publish only validated output. Proposed: bind artifact to exact source revision, verify freshness before deploy.
7. Reader navigates subject/mechanism, exact identifier, ranked search or separately labeled related discoveries. No reader path mutates records.

## Reference resolution

```mermaid
flowchart TD
    E[Bibliography entry] --> I{Identifier known?}
    I -->|Printed, contributed or registry-linked| R[Registry record]
    R -->|Agrees with the citation| OK[resolved]
    R -->|Different title, nothing else agrees| C[conflicting]
    R -->|Disagrees| S
    I -->|No| S[Publisher index, then registry search]
    S -->|Full title, lead author and year within one| F{Did a printed identifier point elsewhere?}
    F -->|No| OK
    F -->|Yes| C
    S -->|Nothing agrees| U[unresolved, with reason]
    S -->|Lookup failed twice| L[unresolved: lookup-failed]
```

One `conflicting` reference quarantines the paper and keeps the whole audit. An identifier attached by the registry's own matching never causes a conflict. Exact-year matches win over adjacent years, so a preprint or later edition is not chosen over the cited version when both are found.

## Error flow
- Temporary failure (rate limit, outage, unrecognised response, spent budget): note the reason in `pending/`, write no receipt, retry on the next ordinary run. The final receipt carries the earlier attempts.
- Source page missing: broken-links. Source refuses automated readers: admitted as source-verified if the DOI system confirms its location. Contradiction: contaminated-references. Too little evidence: unverified. Do not call an access failure fabrication.
- Malformed submission: preserve input and reason, quarantine, continue with the queue. An unexpected error in one submission becomes a pending note and a workflow error annotation. A broken invariant in stored records fails the run.
- Provider drift: a response missing a required field is refused at once. After each run, field rates are compared with earlier healthy runs before the run is recorded; a drifted run raises an alert and is not recorded.
- Generated corruption: clean regenerate once, validate again; failure stops publication. Source corruption: do not infer a repair.
- Concurrent main changes: retry bounded against current main, never force-push. Stale publication refusal and crash-consistent record/receipt staging are still planned (SPA-016, SPA-034).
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
