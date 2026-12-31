# Submissions

Copy `template.json.example` to a new, uniquely named `.json` file in this folder and fill it in.

| Field | What to supply |
|---|---|
| `identifier` | DOI, arXiv ID, `isbn:…`, `pmid:…`, or a paper page on NeurIPS, PMLR, JMLR or ACL Anthology |
| `title`, `authors`, `year` | Exactly as the registry or publisher records them, with authors in order |
| `subjects` | One or more from `registry/vocabulary.json`. The first is the paper's drawer |
| `mechanisms` | One or more from the same file. Listed aliases and kinds are accepted. If the idea has no entry, propose one in the same change |
| `contribution` | A sentence or two on what the paper reports |
| `references` | Optional. The verifier reads the bibliography from the source. Add an entry to supply an identifier the source leaves out, such as an ISBN for a cited book |
| `related` | Optional. Each connection needs a kind and a reason |

Need a subject or mechanism that is not listed? Add it to `registry/vocabulary.json` in the same change.

## What happens next

A file merged to main starts the pipeline. The outcome is one of:

| Outcome | Meaning |
|---|---|
| `verified` | Identity confirmed, source page reached, full-text bibliography completely resolved |
| `source-verified` | Identity and source confirmed. Unresolved references and errors in the original are shown |
| `unverified` | Not enough evidence. The reason is recorded |
| `broken-links` | The original source could not be found |
| `contaminated-references` | A reference you supplied contradicts the evidence |
| `duplicate` | The paper is already in the library |
| pending | A temporary failure, such as a rate limit. Nothing is decided, and the next run tries again |

Submissions are permanent: never edit or remove one. To change something already processed, add a new file as described below.

`references` entries must match the source. An identifier that contradicts the source or its own registered title quarantines the submission. The exception is a misprint in the source itself: supplying the correct identifier for that entry is welcome.

## Correcting a paper

Copy the paper's current submission to a new file, make your changes, set `schema_version` to 3 and add `revises`:

```json
"revises": {
  "submission_sha256": "<current version ID, shown at the end of the paper's page>",
  "kind": "correction",
  "reason": "<what was wrong or missing>"
}
```

| Kind | Use it to | What happens |
|---|---|---|
| `correction` | Change the contribution, subjects, mechanisms or related papers | The evidence and tier carry over. No source is contacted |
| `reverification` | Check the paper again, supply references, or raise it to `verified` | A complete fresh check. If it finds less support, the record stands, unless you add `"lowers_tier": true` |
| `status-check` | Look for a retraction or another notice, and nothing else. `python scripts/request_status_check.py PAPER_ID` writes the file | Only the publication status is refreshed. Everything else must repeat the current submission |
| `resubmission` | Retry an entry that was not admitted. Use the version ID of the refused submission | Ordinary admission. The old entry stays on record |

The replaced version is kept in `history/`. If someone revised the paper first, yours is refused as stale: start again from the new current version. A refused proposal does not change the paper, and it is shown on the paper's page with its reason.
