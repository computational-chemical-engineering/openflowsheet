# FIT decisions

## FIT-1 (2027-01-01)

- **Where.** `units_v2/binding.py` `_materials_unbuilt` and `_definition_unbuilt`, called by `_unbuilt`. A
  definition counts as used when a material connection names it. A group basis is `"groups" in conserved_basis`, as
  the layout reads it.
- **Pattern (F6).** One regular expression with the end anchor `(?![\s\S])`, not `$`: Python's `$` also matches before
  a trailing newline, which `PhaseId` refuses. ADR 0068 Amendment FIT-1, Proposed.
- **DECISION FIT-1-F6-table:** the second half of F6 ("a table of a run with an adsorbed phase is valid") is tested
  on the `phase_id` member only. Reversible by: a whole-table test once such a run ends.

- **One expectation changed.** `tests/w3/test_w3s1_grammar.py::test_two_substreams_are_construct_unavailable`: its
  S7 uses a two-substream definition, so F1 refuses it at admission (`substreams:vcm2, X19`) before the compiler is
  reached. `parameter_index:R.split` is still asserted, on the compiler below admission.
- **Runs (at `cefdf929e`).** `wide.sh` over f4 to f7, prisma, x13, x17, w3, tx, the ST, F2, F8, T07, T08-W2, surface
  chain, V03 and schema tests: 9081 passed, 2 failed (the w3 test above, and item 3), F0 PASS with 0 rows moved.

## Open, for the design review (1 and 2 closed by FIT-2, below)

1. **No public run with an adsorbed phase ends.** The X08 records with the sorbent `S1` in the substream and the
   isotherm set (`tests/prisma/test_isotherm_admission.py`, the A27 equality case) are admitted as `compiled`.
   `run_v2_compiled_session` then ends untyped: `ValueError: feed#feed: the opening's candidates
   ('FLUID', 'SOLID(model=NE)') are not the method's`. Seen on feed-valve-sink and on the decanter sheet. So the FIT
   page's A4 and its first open question stay unrun, and this is a fourth fault of the kind of A1 to A3.
2. **A definition that no connection uses can still crash the compile.** `_material`
   (`application/v2_compiled_run.py`) builds the lock's substreams from all definitions. An unused definition that
   adds a substream id is admitted (F5) and `compile_v2` ends with the untyped `ValueError` at `_Material.fresh`,
   as before FIT-1. F1 to F5 do not cover it; changing `_material` was not in the work order.
3. **The branch was already red in one test.** `tests/test_v03_semantic_roles.py::test_a29_no_corpus_document_fails_
   the_schema` fails on `docs/design/prototypes/fit/solids.json` (kinds `length` and `velocity`, which the FIT page
   itself says the schema refuses). The file is from `ef44876fd` and FIT-1 did not change it. It would turn CI red at a
   merge. Not fixed here: excluding the prototypes from the corpus relaxes a check, and changing the document's kinds
   changes what it shows.

## After FIT-1 (orchestrator, 2027-01-01)

- **Item 3, settled.** `test_a29_no_corpus_document_fails_the_schema` now names `solids.json` and demands exactly its two errors (`velocity`, `length`); every other document must have none, as before. Rejected: to leave the prototypes out of the corpus, and to change the document. When X19 adds the two kinds, the test fails and the entry goes.
- **Items 1 and 2** go to the design pass for R1 to R4: a typed end for an adsorbed phase that the method does not know, and for an unused definition that adds a substream.

## FIT-2 (2027-01-02): the repairs of the review

- **Built** (`docs/reviews/FIT-review.md` section 2): A (`used_definitions`; the rules on kind, ids and scope in
  `units_v2/binding.py`), B (`_material` reads the used definitions only), C and S1
  (`application/confinement.py` `confined_ids` and `adsorbed_refusals`, called by `compiled_findings` and
  `_admitted_revision`). No file is in `COMPILER_MODULES`.
- **Open item 1 closed:** an adsorbed phase is refused `adsorbed_phase:<component>`. The run that would compute it is
  the adsorption package's; `material/model.py` is not changed.
- **Open item 2 closed:** an unused definition is ignored, without a notice.
- **DECISION FIT-2-ids:** `substream_ids:` lists each distinct id once. Alternative: one per definition. Reversible by:
  the one line in `_materials_unbuilt`.
- **One expectation changed:** the A27 equality case of `tests/prisma/test_isotherm_admission.py` is now `refused`
  with `adsorbed_phase:S1` only; its `confined` equality stays. That document never ran.
- **Texts:** ADR 0062 Amendment FIT-A1 (Proposed), the rulings R1 to R4 on the FIT page (**R1 (2) waits for the
  user**), `CHANGELOG.md` and `docs-site/guide/limitations.md`.
- **Tests seen to fail before the repair** (new tests over the tree at `8de598fc4`): 10, being the review's tests 1,
  2, 3 (three of four), 4, 5 and 7. Its controls and test 6 pass before and after.
- **DECISION FIT-2-home:** `used_definitions` is defined in `revision_v2/definitions.py`, not in
  `units_v2/binding.py` as the review's A says; `binding` imports it. In `binding`, `confinement`'s import of it made
  two new import-cycle edges, which CI's `codehealth diff` fails. Reversible by: moving the function back.
- **`fit.py` output re-taken:** the polymer sheet is now also refused `amount_basis:PS:segment_mol` (S1's rule; two
  strings in `docs/design/prototypes/fit/output.json`).

