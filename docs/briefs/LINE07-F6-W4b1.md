# LINE07-F6-W4b1 (W2): zero-flow forms `present`: the swap, the labels, the closure test, E-F6-9 on probes

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def '` gives the map). Do not read whole test files; read the one test you copy.

F6-W4b (X08 §12 row 6) is split in three (DECISION LINE07-W4b-split, `docs/LINE07_DECISIONS.md` 2026-12-05):
**W4b1** (this) the zero-flow swap; W4b2 port routing of phases (D9, `phase_routing`, E-F6-10 (b to d, f, g), X08.A16,
A18, A19); W4b3 reactivation (D8), the no-read rule per opening (`state_point_raw`) and Q5.A8 at C > 1
(finding F5-W4b-F2). Do none of W4b2's or W4b3's work here.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 504df764, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits in `src/openflowsheet/units_v2/` (`forms.py`, `compile.py`), `src/openflowsheet/application/v2_compiled_run.py`,
`src/openflowsheet/phase/contract.py` (closure half only), a coverage generator (new, e.g.
`src/openflowsheet/units_v2/coverage.py` or `scripts/`; your choice, recorded), tests under `tests/f6/`, and the
test expectations named under Facts. `src/openflowsheet/verify/` (the v1 route's zero-flow check) is not touched.

## What is binding (read these lines only)

- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): D7 (235-256); D3 (131-174) for "a label row never moves
  `model_version`"; E-F6-9 (502-504); Work orders line note (560) and row 4 (567).
- `docs/derivations/F6-std-seed.md` §3 (54-97): C3 (specifications on derived intensives, a dormant point's derived
  value `+0.0`), **C5 (one label per dormant ĥ)**, (B) bitwise. §4.10 (231-244) is W5b's table: read it only to see
  the shape the generator will reproduce later.
- `docs/roadmap/foundation-rulings.md` Q1.R4 (43-50): dormancy exactly `+0.0` after signed-zero normalisation.
- `docs/derivations/LINE07-slice.md` D-S4 (around 90-100): the coordinate carried since the slice; `present` refused.
- ADR 0064 D3 (contract: screen = dormancy agreement per trial; closure = agreement both ways + ADR 0012 D4(c)'s
  swapped-row test); `grep -n '^### D3' docs/adr/0064-F5-phase-equilibrium.md` and read that section only.

## Code anchors

- `units_v2/forms.py` (110 lines): `port_dormant` 49, `selected` 61, `coordinate_values` 77, `signature_entries` 90,
  `present_refusals` 100 (the I4 refusal this WO removes), `SWAP_FOUNDATION`.
- `units_v2/compile.py`: `compile_units` 369, the refusal at 469 (`zero_flow.present_refusals(values)`), `_checked`
  359, `_specification_row` 324, `_lowered` 307. `units_v2/types.py`: `ZeroFlowFormInstance`.
- `application/v2_compiled_run.py`: module doc 31, `zero_flow_form` 384-396 (the coordinate per x), the refusal
  446-453.
- `phase/contract.py`: `adjacent` 175, the candidate choice 187-192; the screen (~330-350).
- Probe pattern: `tests/f6/probe_units.py` (`ProbeHeater` 87, `binding` 190, `wiring` 203).
- The v1 precedent (read only, do not edit): `verify/zero_flow.py`, `orchestrator/executor.py:479-510`
  (`_zero_flow_forms`), ADR 0012 D4(c).

## Facts

- At 504df764: battery 4578 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2),
  0 failed (`~/.cache/line07/x08-w4b.log`); slice_e2e 8/8; F0 PASS; generators and ruff clean.
- Tests that assert today's refusal `construct_unavailable(zero_flow_form:present, F6-WO4)`:
  `tests/test_f8_v2_public.py:305` and `:538` (a public-route "dormant" case), `tests/f5/test_contract_v2.py:358`,
  `tests/f6/test_compile.py:181`. Each becomes a test of the built swap (the dormant case now runs, or refuses with
  a code D7 names), recorded as a DECISION with old and new expectation. If the public case's change moves a served
  digest, register it the `without_<pkg>` way (`tests/test_t08_w2_surface_digest.py`) and say so; a moved
  `compiler_sha256` is expected and stated.
- Defaults (record each as a DECISION F6-W4b1-n in `docs/F6_DECISIONS.md`; each one commit):
  (i) The swap happens in `compile_units` per opening: the selected forms' `swap` rows leave the compiled row set,
  label rows `<field>_out − <field>_label = 0` enter with ids outside the declaration (a stated id scheme, e.g.
  `<instance>:label:<row>`); the declaration and `model_version` do not change (test: the declaration digest is
  bitwise the same with and without the form selected).
  (ii) `<field>_label`: `h` on `mat-v1`, `T` on `nTP-v1`, of the unit's first material inlet in the revision's
  `connections` order, read as a value (a constant in the row, not a variable the Jacobian differentiates through),
  or `+0.0` for `"zero"`. State which: if the label must follow the inlet across Newton steps, it is a variable and
  the row is `h_out − h_in = 0`; D7's "bitwise the inlet's h" at closure is the test either way.
  (iii) C5: when a dormant point is read by a specification row (C3), that row leaves for the label row and is
  reported `not_applicable(zero_flow)` (not tested); else the unit's declared swap row leaves and must hold at
  closure, else the attempt closes `zero_flow_conflict(<row>)`.
  (iv) Closure (contract): the `zero_flow_form` coordinate is recomputed at the converged x; a difference in either
  direction closes the attempt and the controller opens the adjacent signature (absent <-> present) as for
  `phase_set`; the swapped-row test is (iii).
  (v) E-F6-9's generator: for each unit in a given list (here the probe units, and any `std.*` unit already declaring
  forms; report which), every dormancy pattern of its material ports (2^k, k ≤ 6) × each specification set in its
  `coverage.specifications` (or the probe's single set): forms selected exactly, the unit block with the swap
  structurally regular (DM matching, the repo's existing routine if one exists: `grep -rn 'dulmage\|maximum_matching'
  src`) and numerically regular at the probe state; dormant `h` bitwise its label. A failure names
  `zero_flow_form_missing(<unit>, <row>)`. CI wiring (a `--check` beside `coverage_matrix.py`) is W5b's when §4.10's
  table exists; here a test runs the generator on the probes.

## Not this work order

Routing (`phase_routing`, D9; W4b2). Reactivation (D8), `state_point_raw`, Q5.A8 at C > 1 (W4b3). `std.flash`,
the sheet method, §4.10's table (W5b). `zero_holdup_forms` mechanics (ADR 0066). `verify/`. Any open record of
`docs/F5_DECISIONS.md` or `docs/F6_DECISIONS.md` (do not reopen).

## Task (one commit each, `F6-W4b1: ...`, DECISIONs F6-W4b1-n in `docs/F6_DECISIONS.md`)

0. Premise check (no code, at most ~10k tokens), F6-W4b1-1: (a) where in a v2-compiled run the opening fixes the
   compiled row set (so a swap per opening is possible without recompiling the declaration); (b) whether a probe
   unit can declare a form with a port trigger and one with a `phase_inactive` trigger today (manifest grammar
   validates them); (c) how the existing contract closes on a `phase_set` difference, to reuse for `zero_flow_form`;
   (d) whether a DM matching routine exists. A premise that fails: record it, take the smallest consistent reading,
   carry on; stop only if D7 cannot be built without a design ruling (then write the question and end).
1. The swap and labels (defaults i, ii) in `units_v2/compile.py` + `forms.py`; remove `present_refusals` and
   `SWAP_FOUNDATION`'s refusal path; update the module docs.
2. C5 (default iii) and the closure (default iv).
3. Probe units (in `tests/f6/probe_units.py` or a sibling): a two-inlet mixer-like probe (port trigger, label
   `first_inlet`), a source-like probe with label `zero`, and a probe with a `phase_inactive` trigger if (b) allows.
4. The four tests named under Facts updated (DECISION each).
5. E-F6-9 generator (default v) and its test on the probes, with a mutation control.

## Acceptance (judged on these alone)

- C1: a port-triggered probe run with a dormant inlet converges with the form `present`; the swapped row is absent
  and the label row present in the compiled set; the outlet `h` is bitwise the first inlet's `h` (and `+0.0` on the
  `"zero"` probe); the declaration digest and `model_version` are bitwise those without the swap.
- C2: C5: a specification row on a dormant point is reported `not_applicable(zero_flow)`; a probe whose swap row
  cannot hold closes `zero_flow_conflict(<row>)` (a test); a closure-time coordinate difference opens the adjacent
  signature (a test that drives an inlet to `+0.0` between two specifications, or the reason none can, recorded).
- C3: E-F6-9 on the probes: every pattern × specification set passes; a mutation (a swap removed) fails naming
  `zero_flow_form_missing(<unit>, <row>)`. Report the pattern count.
- C4: `grep -rn 'zero_flow_form:present\|present_refusals' src tests` empty, or each remaining hit justified.
- C5: unchanged where not in scope: `git diff 504df764 -- src/openflowsheet/verify/` empty; `tests/f6/test_no_read.py`
  and `tests/f6/test_compile.py`'s `fixed`-opening entries pass bitwise; no served digest moves unless registered; a
  moved `compiler_sha256` is stated.
- C6: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the
  surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (strict xfails
  F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2 stay); `python scripts/slice_e2e.py` SUMMARY PASS 8/8;
  `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS; `ruff check .` and `ruff format --check .` clean (run ruff **before** the
  battery). Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w4b1 <cmd>` (read its usage
  line; copy `~/.cache/line07/x08-w4b.sh` to `x08-w4b1.sh`).

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6 battery counts; DECISIONs (flag defaults ii and iv) and findings; tokens used.
Next work orders (not yours): F6-W4b2 (routing), F6-W4b3 (reactivation, per-opening no-read, Q5.A8 at C > 1).
