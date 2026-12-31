# Retrieval benchmark

`golden.json` holds queries with the papers each should return, graded 2 (what the reader is looking for) or 1 (useful on the same topic). `measure_retrieval.py` runs the site's own `search.js` against them, using the submissions listed under `library`, so results do not depend on the network, on which papers have been filed, or on papers submitted later.

Rules:

- Judge a query by what a reader would want, not by what the search returns.
- Tune only on the `development` half. Report `held-out` as totals.
- Do not delete or reword a query because it scores badly. Correct a judgment only when it is wrong, and say so in the commit.
- New submissions do not join the benchmark by themselves, so they cannot fail the tests. To add papers, extend `library` and review every query against them, then record a new baseline.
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

### Ranked search with concept matching, same papers and queries, 2026-12-31

```text
                         n  first  recall@5  nDCG@10  precision
development             51  0.94   0.93      0.93     0.94
held-out                52  0.94   0.96      0.94     0.91
  identifier             6  1.00   1.00      1.00     1.00
  title                 10  1.00   1.00      0.99     0.90
  author                10  0.90   1.00      0.96     0.97
```

nDCG@10 by step, development / held-out: baseline 0.67 / 0.71, ranked search 0.87 / 0.90, concepts and word endings 0.93 / 0.94. The coverage thresholds were compared over 30 settings on the development half; the score barely moved, so the original values stayed.

Still missed: everyday paraphrases whose words no record contains. "How do birds flock together" returns nothing because no record says "birds"; the page names the missing word.

## Discovery

`measure_discovery.py` compares Elegant Einstein's suggestions with links the library already knows but did not use to make them.

All 61 papers, live trial, 2026-12-31:

```text
All known links
  papers             61
  linked pairs       68
  found              0.53
  found by chance    0.07
  recall@5           0.46
  suggestions        243
  precision@5        0.26
  papers with none   2
  most repeated      11
  by                 Hopfield Networks is All You Need
Citations only
  papers             61
  linked pairs       60
  found              0.49
  found by chance    0.07
  recall@5           0.42
  suggestions        243
  precision@5        0.21
  papers with none   2
  most repeated      11
  by                 Hopfield Networks is All You Need
```

"Found" divides by at most five links per paper, because a list holds five. It is not conventional recall, which is reported below it (owner audit). Citations only is the fairer half. Showing up to 8 or 10 suggestions was tried on 58 papers and did not raise it. The misses are mostly citations of general tools, such as an optimizer, between papers that share no concept.
