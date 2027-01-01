# Atlas filing and verification rules

## Commands

```sh
python -m unittest discover -s tests          # offline tests, about a second
python scripts/pipeline.py --build-only       # offline build into _site/, no network
python scripts/pipeline.py                    # verifies pending submissions over the network
python -m http.server -d _site                # view the built site
python scripts/request_status_check.py ID     # ask for a fresh retraction check of one paper; never on a schedule
```

Python standard library only; Node is needed only for the browser-search tests, which skip without it. The full pipeline contacts public registries at a limited pace and normally runs in the main-branch workflow. Do not commit records or receipts from a local run. Write files only through `domain.text_write` or `json_write`: identity is the hash of exact bytes (C-03d). A Windows checkout made before `.gitattributes` existed can still hold converted files, which the validator refuses: make a fresh clone.

| To change | Edit |
|---|---|
| A label, subject, mechanism, alias or reason code | `registry/vocabulary.json` (a new subject also needs its `papers/` folder) |
| A provider, host, limit or venue volume | `registry/sources.json` |
| Identifier or title comparison rules | `scripts/domain.py`, and `site/assets/search.js` for the browser copy |
| What counts as evidence | `scripts/verify.py` |
| What a revision may change | `scripts/revise.py` |
| Search ranking | `site/assets/search.js`; run `python tests/measure_retrieval.py` before and after |
| Links between papers | `scripts/discovery.py`; run `python tests/measure_discovery.py` before and after. `tests/pairwise.py` is the answer key for the scores: change both together, or neither |
| A parser for one provider | `scripts/sources.py`; raise its `parser_version` in the registry |

## Filing

Read README.md and ATLAS.md before adding research. For automation changes, start with [architecture/README.md](architecture/README.md), the relevant [Contracts](architecture/Contracts.md) and [Types](architecture/Types.md), then TODO.md. Subjects are entry points, not boundaries. File one canonical record per identity; use subject and mechanism indexes and explicit related-paper links to cross disciplines.

Submit a new JSON file using submissions/template.json.example. Supply the real title, author list and year as the registry gives them, the identifier, a contribution and explained relationships. The verifier reads the bibliography from the source, so `references` is optional: use it to supply an identifier the source omits. Do not guess, substitute a plausible citation, or label speculation as a demonstrated mechanism. Use relationship kinds citation, shared-method, related-finding, contradiction, or proposed-analogy. Citation relationships should actually occur in the bibliography; use other kinds otherwise.

Do not manually manufacture records, receipts, pending notes, `history/`, `diagnostics/`, cabinet.tsv or generated indexes. Keep submissions immutable and retain failed evidence. Never elevate a rejected paper by editing its state. To correct, reverify or retry anything already processed, add a new submission with `revises` ([how](submissions/README.md#correcting-a-paper)); never edit a record, a submission or `history/`.

A source audit checks metadata, accessibility and available bibliography, not truth, replication or novelty. Crossref deposited references can omit items from the published text; label that limitation. arXiv verification uses versioned HTML where available. An idea may still be worth investigating when its source cannot be confirmed.

Two tiers are admitted and both are searchable. `verified` needs confirmed identity, a reached source page and every entry of a full-text bibliography resolved. `source-verified` needs confirmed identity and source; unresolved references stay listed. A registry deposit never proves its own completeness, so it cannot support `verified`.

Keep these apart in code, data and prose:

- Missing evidence is not contradictory evidence. An unresolved reference is never reported as an error.
- Keep the origin of every error: source, submission or verification. A genuine paper with its own citation error is admitted with that error shown as published. Never silently correct a source. Only an error introduced by a submission quarantines it.
- Before reporting an error in a real paper, check that it is one. An ISBN of the containing volume, for example, is not.
- "Has an identifier", "resolved", "not found" and "lookup failed" are four measurements. Never report one as another.
- Unknown coverage stays unknown. Do not estimate it.
- A temporary failure goes to `pending/` with its reason and never produces a receipt.
- A hard paper is a test case. Fix the method or record the reason; do not swap in an easier paper.

Run `python -m unittest discover -s tests` and `python scripts/pipeline.py --build-only` before changes to scripts or site. The pipeline regenerates derived files; never auto-repair original data by inventing information. No scheduled audits, AI services, or database.

## Shared automation work ledger

`TODO.md` at the repository root is the single shared work queue for automation, website navigation, search, verification, testing and deployment. It is tracked in GitHub so all contributors and agents share the same state. It must never be copied into the generated Pages site or research catalog. Keep research submissions and scientific findings out of this ledger. The architecture artifacts own intended design and vocabulary; implementation and tests establish current behavior; README is orientation; the ledger owns task scope, status and acceptance. If they disagree, expose the gap rather than assuming intended behavior exists.

Use one Markdown line per task, with a stable ID (e.g. SPA-001), a specific outcome and a short acceptance condition or evidence note. Within an active layer, top unblocked items take priority; stable SPA IDs are not priority numbers. Honor explicit prerequisites and root contracts before promoting downstream work. Use this exact status key:

- `[ ]` Open — queued, not started.
- `[/]` In Progress — actively being worked on.
- `[?]` Blocked / Pending — name the missing dependency, decision or verification.
- `[~]` Parked — intentional deferral; name the condition for revisiting.
- `[x]` Complete — implementation finished and relevant acceptance checks passed; include test/run/commit evidence and date.
- `[-]` Dropped — intentionally abandoned; retain the reason so it is not rediscovered.

### Session discipline

1. Before changing automation or the website, read `TODO.md`, inspect the actual code and latest relevant CI evidence, and reconcile stale statuses. Read the current tracked file before editing and preserve concurrent changes. If it is unexpectedly missing, report that rather than inventing completion.
2. Choose the highest-priority unblocked item within the user's requested scope; mark it `[/]` before starting. Do not start unrelated work merely because it is listed.
3. Record newly discovered work in the ledger first, then return to the active task unless it is a genuine blocker. Avoid duplicate IDs and duplicate tasks. Split partially verified work into independently testable items rather than marking a whole feature complete prematurely.
4. Update the ledger as work changes state and before handing off or ending a session. Record concrete blockers, next actions and evidence. Do not leave `[/]` on idle work: return it to `[ ]` with a progress note or mark `[?]` with its dependency.
5. Mark `[x]` only after the actual acceptance check succeeds. A commit, written test, queued CI run or generated artifact alone does not establish deployed behavior. Distinguish offline tests, live-source verification and live Pages checks. If a regression invalidates completion, reopen the item with the reason and preserve the previous evidence.
6. Keep `[~]` and `[-]` entries rather than deleting them. Do not reopen them without a documented trigger or a user decision. Keep one-line context; avoid a second competing task tracker.
7. Commit task-state updates with the relevant work when possible. Verify that `TODO.md` and `AGENTS.md` are absent from the generated website and research catalog; never copy the repository root wholesale into the site. Never weaken the provenance gate or falsify a test to close an item.

This adapts the scope/acceptance discipline from Resonance Memory's backlog and the anti-sidetrack and closure discipline from RFE-Core2, with the six status marks above. The ledger is shared repository work state, not part of the published research library. No scheduled audits or AI inference are introduced.

## Architecture compliance

Follow the existing Blueprint construction language: Architecture → Flows → Contracts → Types → Schemas → Interfaces → Modules → Dependencies → implementation → verification. Read [architecture/README.md](architecture/README.md). The artifacts begin as partial drafts; the root acceptance tasks reconcile and enforce them. No need to pause between artifacts or refactor the whole system for visual conformity.

For each new module or material change: identify its layer, interface, sole authority, contracts and dependencies; reuse the canonical domain vocabulary rather than creating local enums/label meanings. New classifications and aliases must be explicitly mapped in the shared registry once implemented. Do not let retrieval similarity authorize identity, taxonomy mutation, provenance admission or scientific conclusions. Do not import downstream modules into the domain layer or allow read-only projections to write canonical records. Changes to system boundaries, authority, schemas, privacy/security, persistence or consequential dependencies require an append-only DecisionLog entry; ordinary fixes do not. Update relevant docs and tests with behavior changes.

Architectural intent is not acceptance evidence. Run contract and regression tests, inspect real workflow outcomes, and leave unimplemented or unverified rules open in TODO. When a new machine-readable root contract or taxonomy becomes a runtime input, update the workflow path allowlist; documentation-only changes stay excluded from Pages builds.
