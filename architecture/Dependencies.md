---
artifact: Dependencies
status: partial
order: 9
fills: "dependency hierarchy and import rules"
depends_on: [Modules, Interfaces]
filled_by: both
last_decision: D-010
---

# Dependencies

## Target hierarchy (allowed direction: consumer → dependency)
- L0 domain types, identity primitives, taxonomy and schema readers: standard library only; no verification, filing, site or workflow imports.
- L1 source adapter/verifier → L0; filing → L0 + verification interfaces. Provider cannot import filing or write records.
- L2 canonical readers/projections → L0 + read-only record interface. No source fetch, no verification promotion.
- L3 renderer/reader → derived projection and domain vocabulary. Browser does not import Python, mutate Git or call source verification APIs.
- System coordinator → L1/L2/L3 and integrity checks; integrity → domain contracts and canonical readers, not a generator's claimed success.
- Tests may consume modules; production modules never depend on test fixtures.

## Actual directions

| Module | May import |
|---|---|
| domain | nothing local |
| transport, drift | domain |
| sources | domain, transport, drift |
| verify | domain, sources, transport |
| revise | domain |
| file_paper | domain, revise, verify |
| index, validate | domain |
| discovery | domain, index |
| build_site | domain, discovery, index |
| pipeline | domain, file_paper, index, validate, build_site |

`tests/test_architecture.py` enforces this table, standard-library-only imports, and that only `transport` opens connections. `validate` shares definitions with the modules it checks but none of their logic. `search.js` repeats the identifier and comparison rules because a browser cannot run Python; `tests/test_site.py` runs both and compares them.

A root contract change affects every dependent layer. Review impact, update schema/fixtures, log consequential decision, then rebuild and verify affected slices. New modules must name their interface, authority, allowed dependencies, and acceptance evidence.
