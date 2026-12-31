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
development             51  0.94   0.93      0.93     0.93
held-out                52  0.94   0.96      0.94     0.92
  identifier             6  1.00   1.00      1.00     1.00
  title                 10  1.00   1.00      0.99     0.95
  author                10  0.90   1.00      0.96     0.97
  typo                  10  1.00   1.00      0.98     0.90
  partial                8  0.75   0.91      0.90     0.99
  number                 6  1.00   1.00      0.91     1.00
  topic                 19  1.00   0.97      0.96     0.96
  question               8  0.75   0.62      0.65     0.75
  homonym                6  1.00   1.00      0.97     0.81
  synonym                8  0.88   0.88      0.86     0.77
  opposing               4  1.00   0.88      0.90     0.88
  none                   8  1.00   1.00      1.00     1.00
```

nDCG@10 by step, development / held-out: baseline 0.67 / 0.71, ranked search 0.87 / 0.90, concepts and word endings 0.93 / 0.94. The coverage thresholds were compared over 30 settings on the development half; the score barely moved, so the original values stayed.

Still missed: everyday paraphrases whose words no record contains. "How do birds flock together" returns nothing because no record says "birds"; the page names the missing word.

## Discovery

`measure_discovery.py` compares Elegant Einstein's suggestions with links the library already knows but did not use to make them.

Interim, on the 50 papers filed so far in a live trial, 2026-12-31:

```text
All known links
  papers             50
  linked pairs       47
  found              0.52
  found by chance    0.09
  suggestions        188
  already linked     0.24
  papers with none   1
  most repeated      10
  by                 BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding
Citations only
  papers             50
  linked pairs       39
  found              0.44
  found by chance    0.08
  suggestions        188
  already linked     0.17
  papers with none   1
  most repeated      10
  by                 BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding
```
