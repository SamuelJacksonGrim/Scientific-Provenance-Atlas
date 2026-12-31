---
artifact: Intent
status: partial
order: 0
fills: "owner intent and class/depth decision"
depends_on: []
filled_by: both
last_decision: D-010
---

# Intent Card

- **Want:** A public library of authentic, traceable science organized by subject and connected by mechanism, with deterministic submission-time verification, filing, search and static publishing.
- **Must not:** Run AI inference, schedule recurring link audits, treat similarity as identity or provenance, or publish unsupported ideas as verified evidence.
- **Roles:** Maintainer decides policies and publication boundaries; contributors submit research through Git; the trusted main-branch workflow verifies and builds; readers browse read-only.
- **Runs where / exposed to:** GitHub repository, hosted Actions runner, public static GitHub Pages; public registry/publisher HTTPS queries.
- **Money:** No paid service required. No financial transactions.
- **Private data / secrets:** Public research metadata only; no private submissions. GitHub supplies scoped ephemeral workflow credentials, never part of content or the site.
- **Irreversible actions:** Main-branch publication and Git history are public. Existing owner authorization covers automatic publication of verified submissions; no new external publishing authority.
- **Done when:** One real submission traverses validation, audit, filing, index/build, integrity check and publication; failures are isolated and the previous deployment remains available. Cross-subject navigation and search obey the same contracts.
- **Stack:** Existing Python standard library, plain Markdown/JSON/TSV, HTML/CSS/JS, GitHub Actions/Pages. No database or service-side application.

| Named | Expected counterpart | Decision | Why |
|---|---|---|---|
| submit | correct/resubmit, preserve old evidence | include | provenance continuity |
| publish | withdraw/supersede, regenerate | include | no silent erasure; explicit policy required |
| browse | filter, follow references/backlinks | include | scientific navigation |
| classify | controlled aliases, unknown-tag handling | include | prevent terminology drift |
| search | exact, ranked, associative results | include | separate relevance from identity |
| public site | runtime account system or inference | exclude | static reader; unnecessary dependencies |
| verify on submission | scheduled external audits | exclude | owner explicitly rejected them |

## Selector decision (proposed)

```yaml
class: pipeline
depth: full
exposure: networked
asked: none
reasons:
  - public network boundary and privileged GitHub publication credentials
  - integrity requires explicit schemas and authority/import boundaries
  - multiple future contributors need a common domain language
escalate_if:
  - private data, accounts, paid services or additional publication targets are proposed
```

Full is a proposed documentation depth, not permission to expand the stack. Current artifacts are drafts; no claim of depth-completeness.
