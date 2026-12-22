# LINE07-PC-B1: premise-check location tables for F6-WO3 and F4-WO4b (recon)

Rules: `docs/LINE07_RULES.md`. Read-only work. Do not spawn sub-agents yourself. Work on `main`
(`/home/eajfpeters/Code/OpenFlowsheet`, HEAD as found); do not edit or commit anything; write your two tables to
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/3c0ddde4-bb03-4fb8-8865-67e4758c08ec/scratchpad/PC-B1.md` and
return a report of at most 300 words (the tables stay in the file).

## Task

Two work orders were never built and are about to be briefed. For each, produce a location table: one row per premise
the ADR text makes about code on `main`, with columns `premise | where on main (file:line) | holds / differs / absent |
one-line note`. You locate, you do not judge design or numerics. "Absent" is a valid and expected answer for the new
modules themselves; what matters is the seams they plug into.

### A. F6-WO3 Expressions (ADR 0065 D12, lines 356-377; exit E-F6-12, line 547; WO table line 598)

Files to create (absent now): `src/openflowsheet/expressions/{grammar,canonical,compile,evaluate}.py`,
`schemas/expression.schema.json`. Locate the seams:
1. The `Algebra` that `EquationSpec.build` receives: where `EquationSpec` and `Algebra` are defined, what operations
   the Algebra exposes (add, mul, sub, div, pow, neg, exp, log, sqrt or their names), and how a hand-written row is
   written today in a v2 unit (`src/openflowsheet/std/*.py` or `units_v2/`): one concrete example with file:line.
2. How a row's value and Jacobian are evaluated at a state (the AD or dual-number path), and a test that compares two
   rows bitwise in value and Jacobian if one exists.
3. `DomainError` (expected `openflowsheet.compile.spec`) and where an evaluation domain violation (log of a negative,
   sqrt of a negative) becomes an invalid trial today.
4. ADR 0001 D1.2 dimension exponent vectors in code: the module that holds quantity kinds and dimension vectors
   (vocabulary of `quantity_kind`), and how a quantity kind resolves to a dimension.
5. ADR 0002 canonical float and the canonical JSON / SHA-256 helper used for document SHAs (`canonical` module).
6. The D6 accessor for a state-point output (`{q: <vocabulary item>, at: <point>, phase?, weighted?}`): where state
   points and their accessor live in `units_v2/` (`points.py`?), and how a std unit reads e.g. `h_mass` at a point.
7. Discrete regimes / coordinates (E01 D3; `zero_flow_form`, `controller_regime`): where a regime's discrete
   coordinate is registered and read.
8. The verifier's evaluators: where the verifier re-evaluates rows without the compiler (path), and whether a rule
   forbids verifier imports of the compiler (an import-linter contract or test).
9. `content_hash` of a revision and structure-v2 `sources`: where computed (file:line), so expression documents can
   enter them later.
10. Catalogue registration for a new refusal code (`expression_dimension_mismatch`): the catalogue file and its
    generator / check command; where `schemas/*.schema.json` are registered and round-trip tested.
11. Import boundaries: any import-linter or test restricting which packages `std/` may import (ADR 0065 D16 line 424
    names `openflowsheet.expressions` as allowed).

### B. F4-WO4b Method boundary (ADR 0063 D5 lines 116-124; E-F4-4, E-F4-6 lines 184-187; line note line 202)

File to create (absent now): `src/openflowsheet/material/boundary.py`. Assertions: foundation-rulings
(`docs/roadmap/foundation-rulings.md`) Q1.A6 (around line 182), Q2.A5 (line 391), Q2.A9 (line 400), and
`docs/LINE07_EXIT_HARVEST.md` lines 21, 23, 111. Locate:
1. `MaterialModel` (`material/model.py`) and how a unit side gets its method set; where two endpoint sides of one
   connection meet in the v2 compile path (`units_v2/compile.py`, `compile/structure_v2.py`).
2. Anchors and bridges in the consumer: `methods/convention.py` (F4-WO3), its public functions, the refusals
   `anchor_unavailable`, `convention_mismatch` and where they are raised today.
3. Q3.R5's integer C solving C A = A'Pi and `b' = C b` in `material/basis.py` (ADR 0062): the function names.
4. `species_basis_incompatible`: every occurrence (expected only `revision_v2/validate.py:361`) and catalogue entry.
5. `solid_candidate_dropped`, `species_dropped` reports: where defined or emitted.
6. Q2.A5 (pseudo-component without formation data, h = 0 at the reference) and Q2.A9 (a) (anchor stability): which
   halves are already tested (test file:line) and which "flowsheet half" is missing.
7. The F4 evidence manifest `evidence/F4/cc827962/manifest.json`: its `limitations` entries [2] and [3] verbatim.
8. Existing tests under `tests/f4/` that touch convention, anchors or boundaries (file names only).

## Report

Per work order: how many rows hold / differ / absent, each "differs" row in one line, and anything that would stop
a brief (a seam the ADR assumes that does not exist). At most 300 words.
