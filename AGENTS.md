# Atlas filing and verification rules

Read README.md and ATLAS.md before adding research. Subjects are entry points, not boundaries. File one canonical record per identity; use subject and mechanism indexes and explicit related-paper links to cross disciplines.

Submit a new JSON file using submissions/template.json.example. Supply the real title, author list, year, identifier, bibliography and explained relationships. Do not guess, substitute a plausible citation, or label speculation as a demonstrated mechanism. Use relationship kinds citation, shared-method, related-finding, contradiction, or proposed-analogy. Citation relationships should actually occur in the bibliography; use other kinds otherwise.

Do not manually manufacture verified records, receipts, cabinet.tsv or generated indexes. Keep submissions immutable and retain failed evidence. Never elevate a rejected paper by editing its state. Correct by resubmitting; substantive changes to accepted records require a reviewed correction mechanism (not automated in v0.1).

A source audit checks metadata, accessibility and available bibliography, not truth, replication or novelty. Crossref deposited references can omit items from the published text; label that limitation. arXiv verification uses versioned HTML where available. If the source or its references cannot be matched, exclude the record from verified search. An idea may still be worth investigating.

Run `python -m unittest discover -s tests` and `python scripts/pipeline.py --build-only` before changes to scripts or site. The pipeline regenerates derived files; never auto-repair original data by inventing information. No scheduled audits, AI services, or database.
