# Scientific Provenance Atlas

A public, source-checked research library that makes scientific papers easier to find, navigate and connect across disciplines.

> Organize by subject. Connect by mechanism. Verify at the source.

**Status:** Working pipeline and website. Submissions are filed when they reach the main branch; [ATLAS.md](ATLAS.md) shows what has been admitted.

## Repository tree

```text
Scientific-Provenance-Atlas/
├── README.md                 # Overview, layout and navigation
├── ATLAS.md                  # Master index: subjects and common threads
├── AGENTS.md                 # Filing and verification rules for contributors and models
├── CLAUDE.md                 # Loads AGENTS.md for Claude Code
├── TODO.md                   # Shared dependency-ordered work ledger
├── architecture/             # Intent, contracts, vocabulary, module boundaries (design)
├── registry/                 # Machine-readable vocabulary, taxonomy and source providers
├── cabinet.tsv               # Stable paper ID → canonical file path and state
├── papers/                   # One canonical Markdown record per admitted paper
│   ├── mathematics/
│   ├── physics/
│   │   ├── thermodynamics/
│   │   └── quantum-mechanics/
│   ├── information-theory/
│   ├── computer-science/
│   │   ├── algorithms/
│   │   └── distributed-systems/
│   ├── machine-learning/
│   │   ├── architectures/
│   │   ├── training-and-optimization/
│   │   ├── representations-and-tokenization/
│   │   ├── memory-and-recurrence/
│   │   ├── reasoning-and-planning/
│   │   ├── distributed-intelligence/
│   │   ├── multi-agent-systems/
│   │   ├── emergent-behavior/
│   │   └── interpretability/
│   ├── neuroscience/
│   ├── biology/
│   │   ├── collective-behavior/
│   │   └── self-organization/
│   └── cognitive-science/
├── _indexes/                 # Generated subject and mechanism index cards
│   ├── subjects/
│   └── mechanisms/
├── submissions/              # Immutable incoming JSON submissions and template
├── receipts/                 # Content-hash processing ledger
├── pending/                  # Temporary failures awaiting retry, with reasons
├── diagnostics/              # Source health: detects changes in provider responses
├── contaminated-references/  # Submissions that introduced a wrong reference
├── unverified/               # Not enough evidence of identity or provenance
├── broken-links/             # Papers whose original source cannot be found
├── history/                  # Superseded versions and refused revisions, by paper ID
├── scripts/                  # Verification, filing, indexing, validation, site build
├── tests/                    # Offline deterministic tests and recorded fixtures
├── .github/workflows/        # Submission and Pages workflow; branch checks
├── assets/                   # Subject and associative discovery SVG diagrams
└── site/                     # Static website assets and template placeholders
```

The subjects are starting drawers, not an exhaustive taxonomy. Add or split drawers only when actual research warrants it. A paper has one physical home, but can appear in any number of subject and mechanism indexes.

## Overview

![Radial map of interconnected scientific disciplines](assets/interdisciplinary-map.svg)

*Machine learning shown as one research entry point among interconnected scientific disciplines.*

Scientific Provenance Atlas is a curated collection of existing research, with an initial emphasis on machine learning and the scientific disciplines that inform it. It is not a new journal, a ranking system, or an attempt to replace peer review.

Scientific knowledge is not divided as neatly as the folders used to store it. A paper on biological memory may inform neural architectures; a paper on distributed systems may illuminate multi-agent intelligence; mathematical or thermodynamic models may offer useful ways to study information processing.

We want to find original research, follow its references, check that the sources are real and reachable, and connect papers wherever a meaningful common thread exists. Older research matters just as much as recent breakthroughs. The aim is to make the existing body of knowledge more accessible, not to add unnecessary layers of material to it.

Machine learning is an initial research focus, not the center of all science. The Atlas is open to connections between any relevant disciplines. This diagram illustrates possible navigation, not claims of established causal relationships.

## Following a common thread

Rather than asking only which subject a paper belongs to, ask what mechanisms it studies and which other papers are relevant to those mechanisms.

![Information processing linked to neural plasticity, distributed intelligence, entropy and energy, and collective behavior](assets/associative-discovery.svg)

*Illustrative associative discovery: solid lines connect concepts to the central common thread; dashed lines represent possible cross-concept associations.*

This is an illustrative thread, not an assertion that these mechanisms are equivalent. Each real paper-to-paper connection must explain its relevance in a sentence. For example, a biological model and a machine-learning method may share an abstract mathematical structure without sharing a physical implementation.

An actual citation, a shared method, a contradiction, and a proposed analogy are different kinds of connections. A direct citation does not automatically demonstrate agreement. An analogy is never presented as proof of a shared mechanism.

### Elegant Einstein

> The Atlas stores knowledge. Elegant Einstein connects it.

Elegant Einstein is the Atlas's discovery subsystem. It ranks search results, recognizes other names for a concept and shows how papers connect. It uses fixed rules, not AI, and gives a reason for every link:

- **Observed:** one paper's bibliography lists the other.
- **Declared:** a contributor stated a relationship and explained it.
- **Suggested:** the papers share concepts or references. This is a prompt to look, not a finding.

It never changes a record or a provenance label. Search quality is [measured](tests/retrieval/README.md) on a fixed set of queries.

## The filing cabinet

The layout adapts the [Resonance Memory filing cabinet](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/guides/CABINET.md) and its [memory-system principles](https://github.com/SamuelJacksonGrim/resonance-memory/blob/main/docs/guides/MEMORY-SYSTEM.md): a stable surface, subject drawers, index cards, a filing map, and preserved history. It uses plain files rather than requiring a database or a running model.

```mermaid
flowchart TD
    R[README: orientation and purpose] --> A[ATLAS: master index]
    R --> G[AGENTS: standing rules]
    A --> S[Subject index cards]
    A --> M[Mechanism index cards]
    S --> P[Canonical paper record]
    M --> P
    M --> Q[Another paper record]
    P <-->|Explained relationship| Q
    P --> O[Original publication]
    Q --> X[Original publication]
    F[cabinet.tsv: stable IDs and paths] --> P
    F --> Q
```

- **Surface:** README, ATLAS and AGENTS remain easy to find; the rules are not buried in subject drawers.
- **Drawers:** Store each paper once. Cross-list it through indexes, never by copying the record into multiple folders.
- **Index cards:** A short description and link per paper, grouped by subject or mechanism. Generate these from records, not by maintaining multiple competing catalogs.
- **Filing map:** `cabinet.tsv` maps stable unique IDs to repository-relative paths. IDs survive a move or rename.
- **History:** A correction replaces the live record and keeps the old one unchanged in `history/`. Each paper's page shows what changed, when and why, and which proposals were refused.

Before any filing or bulk change, check for duplicates, preview moves, and refuse overwrites. Validate paths, IDs and internal links after changes. Git history provides an additional audit trail.

## A paper record

Each paper is one Markdown file: front matter for programs, then a readable page. The front matter is JSON, which is also valid YAML. Records are generated from submissions and never written by hand. This shortened template shows the shape; it is not a real publication.

```text
---
{
  "schema_version": 2,
  "id": "paper-<stable-id>",
  "state": "source-verified",
  "title": "<original title>",
  "authors": ["<author>"],
  "year": <publication-year>,
  "identifier": "<DOI, arXiv ID, ISBN, PMID or publisher page>",
  "source": "<original source URL>",
  "subjects": ["<subject>", "<another-subject>"],
  "mechanisms": ["<common-thread>"],
  "audit": {
    "checked": "<time>",
    "source_access": {"status": "reached"},
    "bibliography": {"completeness": "unestablished", "basis": "<where the list came from>"},
    "coverage": {"entries": 103, "resolved": 85, "unresolved": 17, "conflicting": 1},
    "references": ["<one result per entry: status, method, identifier, what agreed, or the reason>"]
  }
}
---
```

The page below it gives the contribution, the audit with every resolved and unresolved reference, and explained links to related research. [Schemas](architecture/Schemas.md) lists every field.

Stable IDs, sources and tags allow automated indexing, and ordinary relative links let people and models move between records. No speculative connection is described as a citation unless it is in the source.

## Verification and inclusion

```mermaid
flowchart TD
    A[Submission] --> C{Title, authors and year match the registry?}
    C -->|No or not found| U[unverified]
    C -->|Yes| D{Original source}
    D -->|Page not found| L[broken-links]
    D -->|Reached| R[Read the bibliography and resolve each entry]
    D -->|Refuses automated readers, DOI location confirmed| R
    R --> X{Did the submission add a wrong identifier?}
    X -->|Yes| K[contaminated-references]
    X -->|No| G{Full text, source reached, every entry resolved, no error in the source?}
    G -->|Yes| V[verified]
    G -->|No| S[source-verified]
    C -.->|Temporary failure at any step| P[pending: retried on the next run]
```

Two tiers are admitted. Both can be browsed and searched, each with its own label:

| Tier | What was confirmed |
|---|---|
| **Verified** | Title, authors, year and original source, plus every entry of the paper's full-text bibliography |
| **Source-verified** | Title, authors, year and original source. References that could not be resolved stay listed |

How the evidence is read:

1. **Missing evidence is not contradictory evidence.** An unresolved reference is listed with its reason and never counts as an error. Several equally good matches are listed, and none is chosen.
2. **A bibliography cannot prove its own completeness.** A list deposited with a registry may leave entries out, so it supports `source-verified` at most. When no list is available, coverage is shown as unknown.
3. **Separate measurements stay separate.** Having an identifier, being resolved, not being found and a failed lookup are four different counts.
4. **References without an identifier are looked up** in publisher indexes and registries. A match needs the full title, the lead author and a year within one. A known identifier is rejected if its lead author or year contradicts the citation, even when the title agrees.
5. **A citation error in a real paper is evidence, not a reason to exclude it.** The error stays as published, is named on the paper's page, and is linked to the correct work when that can be established independently. The Atlas never silently corrects a source.
6. **Every error records where it came from:** the original publication, the submission, or the verification process. Only a wrong identifier introduced by a submission is quarantined.
7. **A failure to check is not a finding.** If any lookup does not finish, the submission waits in `pending/`. A broken link, an access restriction or a missing DOI does not prove fabrication.

Supported sources: Crossref, DataCite, arXiv, PubMed, Open Library, Internet Archive, and paper pages from NeurIPS, PMLR, JMLR and ACL Anthology.

Verification runs only on submission. A retracted paper stays in the library, marked wherever it appears and linked to the official notice once the retraction is confirmed; search can leave retracted papers out. Its provenance label is separate, because a retracted paper can still have a fully traced bibliography. Notices come from Crossref, as of the date a paper was checked, so this is not a complete retraction service. Verification here means bibliographic authenticity and source traceability, not that every scientific conclusion has been independently replicated. We do not exclude a real paper merely because it challenges a prevailing theory.

## GitHub Pages: one library, two ways to navigate

The public site is `https://samueljacksongrim.github.io/Scientific-Provenance-Atlas/`.

```mermaid
flowchart LR
    P[Markdown paper records] --> B[Validate and build]
    T[cabinet.tsv] --> B
    B --> I[Generated index cards]
    B --> J[Machine-readable JSON catalog]
    B --> H[Static HTML pages]
    I --> H
    J --> H
    H --> W[GitHub Pages]
    J --> W
    P --> L[Local researchers and agents]
    T --> L
```

The site has a subject tree, a mechanism browser, search on every page with filters for tier, subject, mechanism and year, and a page per paper with its original source, reference evidence, related papers and backlinks. Searching for a DOI or arXiv ID goes straight to that paper. Exceptions and pending submissions have their own page and never appear in search. An interactive graph can be added if it becomes useful; ordinary links are the first priority.

The site is a generated view of the same Markdown records. A small build script validates IDs and links, turns records into HTML, generates indexes and exports `catalog.json` for machine use. GitHub Actions publishes the output to Pages; no server, reader account, paid database or duplicated content is needed.

## Initial research direction

Begin with the research already relevant to our investigations: Arthur Mensch's work on training and compute efficiency; IBM and other historical work on distributed intelligence; neural memory, learning and representation; mathematical foundations; and cross-disciplinary work on collective behavior, information processing and self-organization.

Follow the sources outward from these starting points, adding papers only after checking them. Grow through actual research instead of indiscriminate bulk ingestion.

## Guiding principle

**Make existing science easier to find, verify, navigate and connect.**

Research belongs in one shared library. Its connections should be discoverable without pretending that a plausible connection is an established result.

---

Scientific Provenance Atlas — initiated by Samuel Jackson Grim.

## Automated submission and publication

Add a uniquely named JSON file using [the submission template](submissions/template.json.example), and see [submissions](submissions/README.md) for each field and outcome. The verifier reads the bibliography from the source, so contributors do not have to type it. The original submission and a content-hash receipt are kept, and only new content is checked. A failed site rebuild retries once, then fails the workflow and leaves the live site as it was. No scheduled audits or AI inference.

Run the offline tests with `python -m unittest discover -s tests`; build without network checks using `python scripts/pipeline.py --build-only`. See [site setup](site/README.md).

## Development architecture

The [architecture reference](architecture/README.md) defines intended system boundaries, contracts, vocabulary and dependencies. The [shared checklist](TODO.md) tracks implementation and acceptance in dependency order. Initial design artifacts are partial; they do not certify that every intended invariant is implemented. These development documents are not published to Pages.
