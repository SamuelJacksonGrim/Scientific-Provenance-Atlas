# Retrieval benchmark

`golden.json` holds queries with the papers each should return, graded 2 (what the reader is looking for) or 1 (useful on the same topic). `measure_retrieval.py` runs the site's own `search.js` against them, using `submissions/` as the library, so results do not depend on the network or on which papers have been filed.

Rules:

- Judge a query by what a reader would want, not by what the search returns.
- Tune only on the `development` half. Report `held-out` as totals.
- Do not delete or reword a query because it scores badly. Correct a judgment only when it is wrong, and say so in the commit.
- When a paper is added, check whether existing queries should now include it.
- Neither age nor unusual findings may lower a paper's rank. That a paper has unresolved references is shown beside it and never changes its position.

The judgments, the submission summaries and the search code have the same author, so these numbers compare versions of the search. They do not estimate how well it serves readers in general. Queries from real readers would be stronger evidence.

## Results

### Baseline: every word must begin a word in the record, 61 papers, 2026-12-31

```text
                         n  first  recall@5  nDCG@10  precision
development             51  0.65   0.70      0.67     0.66
held-out                52  0.75   0.73      0.71     0.74
  identifier             6  1.00   1.00      1.00     1.00
  title                 10  1.00   1.00      0.96     1.00
  author                10  0.90   1.00      0.96     0.97
  typo                  10  0.00   0.00      0.00     0.00
  partial                8  0.88   1.00      0.95     0.92
  number                 6  1.00   1.00      0.91     0.92
  topic                 19  0.89   0.92      0.87     0.92
  question               8  0.00   0.00      0.00     0.00
  homonym                6  0.67   0.67      0.67     0.67
  synonym                8  0.25   0.17      0.17     0.21
  opposing               4  0.75   0.62      0.65     0.67
  none                   8  1.00   1.00      1.00     1.00
```
