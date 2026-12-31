# Atlas filing and verification rules

Read README.md and ATLAS.md before adding research. Subjects are entry points, not boundaries. File one canonical record per identity; use subject and mechanism indexes and explicit related-paper links to cross disciplines.

Submit a new JSON file using submissions/template.json.example. Supply the real title, author list, year, identifier, bibliography and explained relationships. Do not guess, substitute a plausible citation, or label speculation as a demonstrated mechanism. Use relationship kinds citation, shared-method, related-finding, contradiction, or proposed-analogy. Citation relationships should actually occur in the bibliography; use other kinds otherwise.

Do not manually manufacture verified records, receipts, cabinet.tsv or generated indexes. Keep submissions immutable and retain failed evidence. Never elevate a rejected paper by editing its state. Correct by resubmitting; substantive changes to accepted records require a reviewed correction mechanism (not automated in v0.1).

A source audit checks metadata, accessibility and available bibliography, not truth, replication or novelty. Crossref deposited references can omit items from the published text; label that limitation. arXiv verification uses versioned HTML where available. If the source or its references cannot be matched, exclude the record from verified search. An idea may still be worth investigating.

Run `python -m unittest discover -s tests` and `python scripts/pipeline.py --build-only` before changes to scripts or site. The pipeline regenerates derived files; never auto-repair original data by inventing information. No scheduled audits, AI services, or database.

## Local automation work ledger

`TODO.md` at the repository root is the single local work queue for automation, website navigation, search, verification, testing and deployment. It is deliberately Git-ignored and must not be committed, force-added, published, or included in the generated site/catalog. Keep research submissions and scientific findings out of this ledger. The README and implementation remain authoritative for design and behavior; the ledger owns task scope, status and acceptance.

Use one Markdown line per task, with a stable ID (e.g. SPA-001), a specific outcome and a short acceptance condition or evidence note. Within a section, top items take priority. Use this exact status key:

- `[ ]` Open — queued, not started.
- `[/]` In Progress — actively being worked on.
- `[?]` Blocked / Pending — name the missing dependency, decision or verification.
- `[~]` Parked — intentional deferral; name the condition for revisiting.
- `[x]` Complete — implementation finished and relevant acceptance checks passed; include test/run/commit evidence and date.
- `[-]` Dropped — intentionally abandoned; retain the reason so it is not rediscovered.

### Session discipline

1. Before changing automation or the website, read `TODO.md`, inspect the actual code and latest relevant CI evidence, and reconcile stale statuses. If the local file does not exist, initialize it from current evidence; do not invent completion or overwrite an existing ledger. If working through a remote-only connector without access to the local file, explicitly report that limitation and provide a status delta for the user to apply locally.
2. Choose the highest-priority unblocked item within the user's requested scope; mark it `[/]` before starting. Do not start unrelated work merely because it is listed.
3. Record newly discovered work in the ledger first, then return to the active task unless it is a genuine blocker. Avoid duplicate IDs and duplicate tasks. Split partially verified work into independently testable items rather than marking a whole feature complete prematurely.
4. Update the ledger as work changes state and before handing off or ending a session. Record concrete blockers, next actions and evidence. Do not leave `[/]` on idle work: return it to `[ ]` with a progress note or mark `[?]` with its dependency.
5. Mark `[x]` only after the actual acceptance check succeeds. A commit, written test, queued CI run or generated artifact alone does not establish deployed behavior. Distinguish offline tests, live-source verification and live Pages checks. If a regression invalidates completion, reopen the item with the reason and preserve the previous evidence.
6. Keep `[~]` and `[-]` entries rather than deleting them. Do not reopen them without a documented trigger or a user decision. Keep one-line context; avoid a second competing task tracker.
7. Before any commit, verify that `TODO.md` is ignored (e.g. `git check-ignore TODO.md`) and not staged. Never weaken the provenance gate or falsify a test to close an item.

This adapts the scope/acceptance discipline from Resonance Memory's backlog and the anti-sidetrack and closure discipline from RFE-Core2, with the six status marks above. The ledger is local work state, not part of the public research library. No scheduled audits or AI inference are introduced.
