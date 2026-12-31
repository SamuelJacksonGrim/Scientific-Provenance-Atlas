---
artifact: Flows
status: partial
order: 3
fills: "behavioral and failure flows"
depends_on: [Architecture]
filled_by: both
last_decision: D-010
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
    R -->|Title, lead author and year do not contradict| OK[resolved]
    R -->|Contradicts the citation| S[Publisher index, then registry search]
    I -->|No| S
    S -->|One strongest match: full title, lead author, year within one| F{Did a known identifier lead to someone else's work?}
    F -->|No| OK
    F -->|Yes| O{Who introduced it?}
    S -->|Several equally strong| A[unresolved: ambiguous, candidates listed]
    S -->|Nothing agrees| U[unresolved, with reason]
    S -->|A lookup failed twice| P[submission stays pending]
    O -->|Source| C[conflicting: error kept, correct work linked]
    O -->|Registry matching| OK2[resolved, matching error noted]
    O -->|Submission| Q[submission quarantined]
```

A `conflicting` reference does not exclude the paper; it limits it to `source-verified`. A structured title that differs with nothing else agreeing is also conclusive, even when the cited work is not found; the correct reference is then shown as not established. Contributed identifiers may point out a source's misprint. A search stops at the first source that gives a full title, lead author and exact year, so "strongest" means among the candidates examined.

Two failed lookups are tolerated, because the reference is already established without them:

1. An identifier added by the registry's own matching could not be checked, but another identifier or a search established the work.
2. One search source did not answer, but another gave a single strongest match with the cited year exactly.

An identifier stated by the source or the contributor is never skipped: if it cannot be checked, the submission stays pending, because that identifier may be the wrong one. A match from an adjacent year is not enough either. The cost of case 2 is that an equally strong candidate at the silent source would go unnoticed. Tolerated failures are not recorded in the audit.

## Error flow
- Temporary failure (rate limit, outage, unrecognised response, spent budget): note the reason in `pending/`, write no receipt, retry on the next ordinary run. The final receipt carries the earlier attempts.
- Source page missing: broken-links. Source refuses automated readers: admitted as source-verified if the DOI system confirms its location. Error introduced by the submission: contaminated-references. Error in the source: admitted with the error shown. Too little evidence: unverified. Do not call an access failure fabrication.
- Malformed submission: preserve input and reason, quarantine, continue with the queue. An unexpected error in one submission becomes a pending note and a workflow error annotation. A broken invariant in stored records fails the run.
- Provider drift: a response missing a required field is refused at once. After each run, field rates are compared with earlier healthy runs before the run is recorded; a drifted run raises an alert and is not recorded.
- Generated corruption: clean regenerate once, validate again; failure stops publication. Source corruption: do not infer a repair.
- Concurrent main changes: retry bounded against current main, never force-push. Stale publication refusal and crash-consistent record/receipt staging are still planned (SPA-016, SPA-034).
- Corrections: see [Revision flow](#revision-flow). Never edit a record, a submission or a file in `history/`.

## Revision flow

```mermaid
flowchart TD
    S[New submission with revises] --> K{Kind?}
    K -->|resubmission| N[Names a refused entry, then ordinary admission]
    K -->|correction or reverification| C{Names the current version?}
    C -->|No| X[Refused as stale]
    C -->|Yes, correction| T{Only contributor text, tags or links changed?}
    T -->|No| X2[Refused, with the reason]
    T -->|Yes| A[New version, same evidence and tier]
    C -->|Yes, reverification| V[Complete fresh check]
    V -->|Same or more support| B[New version, new evidence]
    V -->|Less support, not declared| X2
    V -->|Temporary failure| P[Pending; the record stands]
    A --> H[Old version moved to history, linked by hash]
    B --> H
    X --> D[Record stands; refusal kept and shown]
    X2 --> D
```

Revisions of one paper submitted together are applied in the order they name each other, whatever their file names.

## Triggers
Research/build-input paths and manual dispatch only. TODO/AGENTS/root README/architecture documents do not trigger publication unless changed alongside actual build inputs. No recurring audit.

## Discovery flow

Handled by [Elegant Einstein](Architecture.md#elegant-einstein--the-discovery-subsystem-l2--l3).

```mermaid
flowchart TD
    Q[Reader query] --> X{An identifier?}
    X -->|Yes| E[That paper, or nothing]
    X -->|No| W[Words and named concepts]
    W -->|A word no paper uses| T[Nearest spelling, reported to the reader]
    W --> B[BM25 over title, authors, concepts, subjects, contribution]
    T --> B
    B --> G{Covers enough of the query?}
    G -->|No| N[No result; missing words named]
    G -->|Yes| D[Direct results, exact title first]
    D --> C[Connected papers, one step from the top three]
    P[Canonical records] --> O[Observed: bibliographies]
    P --> S[Declared: stated relations]
    P --> U[Suggested: shared concepts and references]
    O --> C
    S --> C
    U --> C
    P -.-> Z[Statistical association index — parked]
```

- A concept matches papers filed under it, papers that use another of its names, then papers under a narrower concept. A related concept never adds a result; it is offered as a link.
- Connected papers are a separate list. They never enter the direct results or change their order.
- Suggestions already covered by a bibliography or a stated relation are not repeated. At most five are shown per paper.
