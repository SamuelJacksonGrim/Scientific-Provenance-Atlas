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

Submissions are permanent: never edit or remove one. To correct a submission that was not admitted, add a new file. Changing a paper that was already admitted, including raising it to `verified`, is not automated yet (SPA-021).

`references` entries must match the source. An identifier that contradicts the source or its own registered title quarantines the submission. The exception is a misprint in the source itself: supplying the correct identifier for that entry is welcome.
