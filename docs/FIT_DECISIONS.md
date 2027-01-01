# FIT decisions

## FIT-1 (2027-01-01)

- **Where.** `units_v2/binding.py` `_materials_unbuilt` and `_definition_unbuilt`, called by `_unbuilt`. A
  definition counts as used when a material connection names it. A group basis is `"groups" in conserved_basis`, as
  the layout reads it.
- **Pattern (F6).** One regular expression with the end anchor `(?![\s\S])`, not `$`: Python's `$` also matches before
  a trailing newline, which `PhaseId` refuses. ADR 0068 Amendment FIT-1, Proposed.
- **DECISION FIT-1-F6-table:** the second half of F6 ("a table of a run with an adsorbed phase is valid") is tested
  on the `phase_id` member only. Reversible by: a whole-table test once such a run ends.

## Open, for the design review

1. **No public run with an adsorbed phase ends.** The X08 records with the sorbent `S1` in the substream and the
   isotherm set (`tests/prisma/test_isotherm_admission.py`, the A27 equality case) are admitted as `compiled`.
   `run_v2_compiled_session` then ends untyped: `ValueError: feed#feed: the opening's candidates
   ('FLUID', 'SOLID(model=NE)') are not the method's`. Seen on feed-valve-sink and on the decanter sheet. So the FIT
   page's A4 and its first open question stay unrun, and this is a fourth fault of the kind of A1 to A3.
2. **A definition that no connection uses can still crash the compile.** `_material`
   (`application/v2_compiled_run.py`) builds the lock's substreams from all definitions. An unused definition that
   adds a substream id is admitted (F5) and `compile_v2` ends with the untyped `ValueError` at `_Material.fresh`,
   as before FIT-1. F1 to F5 do not cover it; changing `_material` was not in the work order.
