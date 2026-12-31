# Scientific Provenance Atlas

A public, source-checked research library that makes scientific papers easier to find, navigate and connect across disciplines.

> Organize by subject. Connect by mechanism. Verify at the source.

**Status:** Initial filing cabinet and deterministic pipeline scaffold. No scientific papers have been admitted yet. Pages deployment requires one-time configuration and a successful workflow run.

## Repository tree

```text
Scientific-Provenance-Atlas/
├── README.md                 # Overview, layout and navigation
├── ATLAS.md                  # Master index: subjects and common threads
├── AGENTS.md                 # Filing and verification rules for contributors and models
├── TODO.md                   # Shared dependency-ordered work ledger
├── architecture/             # Intent, contracts, vocabulary, module boundaries (design)
├── cabinet.tsv               # Stable paper ID → canonical file path
├── papers/                   # One canonical Markdown record per verified paper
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
├── contaminated-references/  # Demonstrable citation/metadata mismatches
├── unverified/               # Unresolved identity, citations or provenance
├── broken-links/             # Known references whose source cannot be reached
├── history/                  # Dated corrections, withdrawals and superseded records
├── scripts/                  # Verification, filing, indexing, validation, site build
├── tests/                    # Offline deterministic tests
├── .github/workflows/        # Submission and Pages workflow
├── assets/                   # README diagrams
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

```mermaid
flowchart TD
    T((Distributed intelligence))
    T --- B[Biology: collective behavior]
    T --- N[Neuroscience: distributed processing]
    T --- C[Computer science: decentralized coordination]
    T --- M[Machine learning: distributed learning]
    T --- A[Mathematics: networks and dynamics]
    B --- S[Self-organization]
    N --- I[Information processing]
    C --- I
    M --- I
    A --- S
    S --- P[Physics: dynamics and energy]
```

This is an illustrative thread, not an assertion that these mechanisms are equivalent. Each real paper-to-paper connection must explain its relevance in a sentence. For example, a biological model and a machine-learning method may share an abstract mathematical structure without sharing a physical implementation.

An actual citation, a shared method, a contradiction, and a proposed analogy are different kinds of connections. A direct citation does not automatically demonstrate agreement. An analogy is never presented as proof of a shared mechanism.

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
- **History:** Correct the live record and preserve what changed, when and why. Do not silently erase a failed verification or a withdrawn source.

Before any filing or bulk change, check for duplicates, preview moves, and refuse overwrites. Validate paths, IDs and internal links after changes. Git history provides an additional audit trail.

## A paper record

One short Markdown file with YAML front matter gives humans a readable page and agents a predictable format. The following is a template only; placeholders are not a real publication or a verified record.

```yaml
---
id: paper-<stable-id>
title: "<original title>"
authors: ["<author>"]
year: <publication-year>
source: "<canonical publisher, DOI or repository URL>"
subjects: ["<subject>", "<another-subject>"]
mechanisms: ["<common-thread>"]
checked: "<YYYY-MM-DD>"
---
```

```markdown
## Contribution
<One or two sentences describing what the paper reports.>

## References
<Original bibliography or a short audit note; list unresolved citations explicitly.>

## Related research
- [Related paper title](relative/path.md) — Shared method: <explain relevance>.
- [Another paper title](relative/path.md) — Proposed analogy: <explain relevance>.
```

The stable ID, source and tags allow automated indexing. Ordinary relative Markdown links let people and models traverse between records. A future generator may extract related-paper IDs into a JSON index for backlinks and search; do not maintain duplicate JSON by hand. No speculative connection should be described as a citation unless it is actually present in the source.

## Verification and inclusion

```mermaid
flowchart TD
    A[Discover a paper] --> B[Find original source and match publication details]
    B --> C{Identity confirmed?}
    C -->|No| U[unverified]
    C -->|Yes| D{Source reachable?}
    D -->|No| E[Try DOI, publisher, archive or author copy]
    E -->|Recovered| F[Check cited references]
    E -->|Unresolved| L[broken-links]
    D -->|Yes| F
    F --> G{References verified?}
    G -->|Yes| V[Add to verified papers]
    G -->|No or incomplete| U
    U -->|New evidence| B
    L -->|Recovered source| B
    V --> I[Update indexes and related links]
```

1. Locate the original publication, not just a secondary summary or model-generated citation. Match title, authors and date; verify DOI or other identifier when available.
2. Open the source and check its bibliography against real publications. Resolve cited titles, authors and identifiers; a successful HTTP response alone is not enough. Note when a source or full bibliography cannot be inspected.
3. If the original URL fails, look for an authentic alternative. Record the failed URL and recovered source. A broken link, access restriction or missing DOI does not prove fabrication.
4. Keep papers with unresolved references or incomplete verification out of the verified collection until reviewed. Record the failure and evidence under `unverified/` or `broken-links/`, linking the affected paper where possible. Never invent a replacement citation.
5. Record verified source URLs, the check date and any exceptions. Verification runs only on submission; correct or resubmit when new evidence is supplied. Preserve earlier records in history or Git. Clearly mark preprints and retracted work; retracted records do not remain in the normal verified-paper index.

Verification here means bibliographic authenticity and source traceability, not that every scientific conclusion has been independently replicated. We do not exclude a real paper merely because it challenges a prevailing theory.

## GitHub Pages: one library, two ways to navigate

The proposed public project site is `https://samueljacksongrim.github.io/Scientific-Provenance-Atlas/` once Pages is enabled and a successful deployment exists. No separate user-site repository is required.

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

Start with a lightweight static site: a homepage, a subject browser, a mechanism browser, title/author/year search, individual paper pages with original-source links, and related papers with backlinks. Unverified and broken-link records get separate views, excluded from normal verified search by default. An interactive graph can be added if it becomes useful; ordinary links are the first priority.

The site is a generated view of the same Markdown records. A small build script can validate IDs and links, turn records into HTML, generate indexes and export `catalog.json` for client-side search and machine use. Use relative or project-base-aware URLs so navigation works under the repository path. GitHub Actions can publish the generated static output directly to Pages; no server, account for readers, paid database, or duplicated content is necessary.

GitHub's [Pages publishing guide](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) explains how to enable this workflow. Mermaid renders in the GitHub README; the website can render diagrams separately if needed. The static builder is implemented; Pages must be enabled once and the workflow must pass before the URL is live.

## Initial research direction

Begin with the research already relevant to our investigations: Arthur Mensch's work on training and compute efficiency; IBM and other historical work on distributed intelligence; neural memory, learning and representation; mathematical foundations; and cross-disciplinary work on collective behavior, information processing and self-organization.

Follow the sources outward from these starting points, adding papers only after checking them. No specific paper is claimed to have passed verification by this README. Grow through actual research instead of indiscriminate bulk ingestion.

## Guiding principle

**Make existing science easier to find, verify, navigate and connect.**

Research belongs in one shared library. Its connections should be discoverable without pretending that a plausible connection is an established result.

---

Scientific Provenance Atlas — initiated by Samuel Jackson Grim.

## Automated submission and publication

Add a uniquely named JSON file using [the submission template](submissions/template.json.example). The original submission and a content-hash receipt are retained. Only newly submitted content is externally checked. A source that cannot be verified is preserved outside the verified collection; confirmed citation mismatches have their own drawer. A failed site rebuild retries once from the canonical records, then fails the workflow and preserves the prior live deployment. No scheduled audits or AI inference.

The initial verifier supports Crossref DOI metadata and versioned arXiv HTML bibliographies. It checks original title, author list, year, source reachability and every supplied reference against the available source bibliography and registry metadata. Crossref only exposes publisher-deposited references, so that audit is explicitly labeled rather than claimed as a full-text certification; missing metadata, unsupported registries, unavailable HTML and unmatched references fail closed. Retraction indicators visible in provider metadata are flagged, but this is not a comprehensive retraction service. Relationship notes and submitted contributions are not scientific conclusions validated by the scripts.

Run the offline tests with `python -m unittest discover -s tests`; build without network checks using `python scripts/pipeline.py --build-only`. See [submissions](submissions/README.md) and [site setup](site/README.md).

## Development architecture

The [architecture reference](architecture/README.md) defines intended system boundaries, contracts, vocabulary and dependencies. The [shared checklist](TODO.md) tracks implementation and acceptance in dependency order. Initial design artifacts are partial; they do not certify that every intended invariant is implemented. These development documents are not published to Pages.
