---
artifact: Dependencies
status: partial
order: 9
fills: "dependency hierarchy and import rules"
depends_on: [Modules, Interfaces]
filled_by: both
last_decision: D-001
---

# Dependencies

## Target hierarchy (allowed direction: consumer → dependency)
- L0 domain types, identity primitives, taxonomy and schema readers: standard library only; no verification, filing, site or workflow imports.
- L1 source adapter/verifier → L0; filing → L0 + verification interfaces. Provider cannot import filing or write records.
- L2 canonical readers/projections → L0 + read-only record interface. No source fetch, no verification promotion.
- L3 renderer/reader → derived projection and domain vocabulary. Browser does not import Python, mutate Git or call source verification APIs.
- System coordinator → L1/L2/L3 and integrity checks; integrity → domain contracts and canonical readers, not a generator's claimed success.
- Tests may consume modules; production modules never depend on test fixtures.

## Existing deviations to resolve
Currently file_paper imports identity helpers and Verifier from verify; index imports file_paper; validate imports file_paper and index.scan; renderer imports index.groups and file_paper.paper_id. These are acceptable scaffold dependencies, not target clean boundaries. Extract only shared primitives/readers that remove coupling; no circular imports. Verify actual import directions and browser/Python vocabulary parity mechanically in SPA-040/041.

A root contract change affects every dependent layer. Review impact, update schema/fixtures, log consequential decision, then rebuild and verify affected slices. New modules must name their interface, authority, allowed dependencies, and acceptance evidence.
