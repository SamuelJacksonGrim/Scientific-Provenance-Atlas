---
artifact: README
status: partial
order: 10
fills: "architecture front door"
depends_on: [Architecture, Flows, Contracts]
filled_by: both
last_decision: D-007
---

# Atlas architecture

Design reference for the existing repository, adapted independently from [Architecture Blueprints & Frameworks](https://github.com/SamuelJacksonGrim/Architecture-Blueprints-Frameworks/tree/cc430590b3e9c7648501d9ecefe603fcd859f3b7). The project README remains the public front door; this folder is not built into Pages.

| Artifact | Role | Status |
|---|---|---|
| [Intent](INTENT.md) | Owner intent, class/depth/exposure | partial |
| [Architecture](Architecture.md) | System map and layers | partial |
| [Flows](Flows.md) | Behavioral paths and failure recovery | partial |
| [Contracts](Contracts.md) | Constitution and authority | partial |
| [Types](Types.md) | Domain vocabulary and enums | partial |
| [Schemas](Schemas.md) | Serialized shapes and transformations | partial |
| [Interfaces](Interfaces.md) | Module boundaries | partial |
| [Modules](Modules.md) | Ownership map | partial |
| [Dependencies](Dependencies.md) | Allowed direction and coupling | partial |
| [DecisionLog](DecisionLog.md) | Consequential reasons | partial |
| README | Design front door | partial |

All ten blueprint artifacts exist as initial drafts, plus Intent. None is claimed depth-complete or fully enforced; the [work ledger](../TODO.md) records acceptance tasks. Read [AGENTS](../AGENTS.md) before changes. Review contracts first; change the smallest end-to-end slice, update documents with code, verify evidence before closing tasks.
