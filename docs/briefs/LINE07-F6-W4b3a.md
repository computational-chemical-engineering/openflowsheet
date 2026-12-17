# LINE07-F6-W4b3a (W2): dormant points (sheet C4), the no-read rule per opening, Q5.A8 at C > 1 (ADR 0065 D6)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def \|^    def '` gives the map). Do not read whole test files; read the one test you copy.

F6-W4b (X08 §12 row 6) runs in parts (DECISION LINE07-W4b-split). W4b1 (zero-flow forms), W4b2, W4b2b, W4b2c
(routing, compiled routed rows) are done on wp/X08 (head 75bf3ef8). W4b3 is split in two (DECISION
LINE07-W4b3-split, `docs/LINE07_DECISIONS.md` 2026-12-05). **This order, W4b3a, builds ADR 0065 D6 in full:**
(1) sheet C4 dormant points (not evaluated; outputs and derivatives the label `+0.0`), which today stop the v2 route
with `construct_unavailable(dormant_point:<point>, F6-WO4)` (finding F6-W4b1-F1, DECISION F6-W4b1-6);
(2) the no-read rule **per opening**, replacing the compile-time refusal `construct_unavailable(state_point_raw:<point>,
F6-WO4)` on discovered (`equilibrium`) points; (3) Q5.A8 at C > 1 (finding F5-W4b-F2). Not yours: W4b3b (reactivation
D8, Q1.A9 counter, E-F6-7, E-F6-9 on `std.feed`/`std.sink`/`std.turbine`), W5b (`std.flash`, finding F6-W4b2b-F1),
X08-WO2.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 75bf3ef8, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits in `src/openflowsheet/units_v2/` (`points.py`, `compile.py`, `types.py` as needed),
`src/openflowsheet/application/v2_compiled_run.py`, `src/openflowsheet/material/model.py` (only for C4 at the point
level), test-only probe units and manifests under `tests/f6/`, new tests under `tests/f6/`, and the expectation
updates named under C4. `src/openflowsheet/verify/`, the v1 orchestrator and every registered policy file are read
only.

## What is binding (read these lines only)

- ADR 0065 (`docs/adr/0065-F6-unit-model-framework.md`): **D6 (219-233)**; D7 (235-256) for "a raw read must be
  swapped by a form"; E-F6-8 (503).
- `docs/roadmap/foundation-rulings.md`: Q5.R7 (grep `Q5.R7`), **Q5.A8 (962-965)**, Q1.R4 (43-48).
- `docs/F6_DECISIONS.md`: finding F6-W4b1-F1 (717-724), DECISIONs F6-W4b1-6, -7 and finding -F2 (755-772).
- `docs/F5_DECISIONS.md:1247-1252` (finding F5-W4b-F2: why no C > 1 point reaches the seam today).

## Code anchors

- `units_v2/points.py`: `BoundPoint` 49 (`discovered` 62), `PointHandle` 106 (`_slot` 126, `amount` 131, the
  discovered branch 137, `amount_weighted` 153, `raw` 157), `INACTIVE_LABEL` 44, `record_raw_reads` 209,
  `opening_refusals` 226-242.
- `units_v2/compile.py`: `PointOpening` 145, `_bind_point` (discovered 312-330), the compile-time refusal
  **566-575** (`opening_refusals(recorded, inactive)` at compile; `state_point_raw:` on discovered points).
- `application/v2_compiled_run.py`: `_dormant_refusal` 626-632, `_start` 634, `V2Problem.open_forms` 446,
  `open_routing` 490 (per-opening installation pattern), `residual` 542, `jacobian` 568.
- `material/model.py`: `state_point` 285; signature and labels 560-625. The providers raise
  `dormant_state: composition undefined` at n = 0 (e.g. `thermo/iapws95.py:1002`): C4 means they are never called.
- Tests: `tests/f6/test_no_read.py` (C = 1 seam, monkeypatches `points.INACTIVE_LABEL`), `tests/f6/test_routed_compiled.py`
  and `tests/f6/routed_support.py` (compiled MG-LL drum, DECISION F6-W4b2c-1's test-only MG provider),
  `tests/f6/test_zero_flow_swap.py`, `tests/test_f8_v2_public.py` (S8 `dormant`, `test_sl18f_1_...`), `scripts/slice_e2e.py`
  (S-8): these assert `dormant_point:` today.

## Facts

- At 75bf3ef8 (W4b2c): battery 4648 passed, 28 skipped, 1 deselected, 3 strict xfailed (F5-W2a4-1, F5-W2d-F1,
  F5-W2d2-F2), 0 failed (`~/.cache/line07/x08-w4b2c.log`); slice_e2e 8/8; F0 PASS M1-M9.
- Measured by W4b1: `ProbeHeater` at n = 0 raises `dormant_state: composition undefined` from the material model.
  The public FB-04 dormant case is refused `construct_unavailable(dormant_point:feed#feed, F6-WO4)` at the start.
- Finding F6-W4b1-F2 (parked for the design lane): `F6-compiled-v1` has no residual tolerance for `specific_enthalpy`
  (the kind of a label row on `mat-v1`); `V2Problem.open_forms` raises `PolicyScalesError` there. The probes use
  `F6-W4b1-probe`. **Do not amend a registered policy.**
- A native C > 1 point compiles as `PointOpening(mode="equilibrium")` with every candidate slot active at compile
  (`compile.py` `PointOpening` 145), so the handle never reads the label at C > 1 (F5-W4b-F2). The opening signature (which slots
  are active) is known only per opening.
- Adding a catalogue code moved the catalogue digest in W4b2 (916efd85 -> c49e3974, fixtures re-pinned in
  `test_t07_w5e_application_results`). Register any such move the same way, in the same WO.

## Defaults (record each as DECISION F6-W4b3a-n in `docs/F6_DECISIONS.md`; one commit each where separable)

- (i) **C4 at the point level.** A point whose input amounts are all exactly `+0.0` after signed-zero normalisation
  (`zero_flow.port_dormant`) is not evaluated: no provider call; every output the label `+0.0` with derivative `+0.0`;
  `amount_weighted` `+0.0`; point-level outputs of a dormant point are labels too (D6 "of a point that is not dormant
  are readable" read as: of a dormant point they are not). The decision is taken per evaluation from the point's
  input amounts at x, so a trial that crosses dormancy is the W4b1 screen's and closure's business, not C4's.
  `_dormant_refusal` goes.
- (ii) **The no-read rule per opening.** The raw-read set is recorded at compile (as now); at every opening
  `opening_refusals` runs with the opening's inactive set: the inactive slots of the opened phase signature of every
  discovered point, plus every slot of a dormant point (C4), minus reads in rows an active zero-flow form swaps. A
  refusal is `inactive_phase_read(<row>, <phase>)` at that opening (an opening refusal the contract treats as it
  treats W4b1's, state which), not a compile refusal. The compile-time `state_point_raw:` refusal goes.
- (iii) **Q5.A8 at C > 1.** The seam is `points.INACTIVE_LABEL` (as at C = 1). The probe: the compiled MG-LL drum
  of `routed_support.py` (or a sibling test-only probe) at a state where one liquid candidate is inactive in the
  opened signature. Mutation control: a test-only probe row that raw-reads that inactive slot's water fraction, no
  form: refused `inactive_phase_read` at that opening (per opening; the same probe at a state where the slot is
  active opens).
- (iv) **Public route.** Once C4 is built, run the public FB-04 dormant case (`tests/test_f8_v2_public.py` S8) and
  S-8 of `scripts/slice_e2e.py`. Record what happens. If it stops at finding F6-W4b1-F2 (`specific_enthalpy` tolerance),
  the outcome must be a typed refusal, not an untyped exception (use an existing code; a new code needs its catalogue
  entry and the digest move registered); the policy stays unamended; the expectation in each test and in S-8 moves
  to the new typed outcome with one DECISION naming old and new strings. Never relax an assertion to pass.

## Task (one commit each, `F6-W4b3a: ...`)

0. Premise check (no code, at most ~10k tokens), DECISION F6-W4b3a-1: (a) where a point evaluation can be skipped
   for a dormant point on the face and native paths, and which outputs and derivatives the handle then sees;
   (b) where the opening signature of a discovered point is known in `V2Problem` (the contract's opening call) and how
   `opening_refusals` can run there; (c) whether the compiled MG-LL drum reaches a state with an inactive liquid
   candidate. A failed premise: record it, take the smallest consistent reading, carry on; stop only if the reading
   would move F0, a released hash, or a served digest without a registered move.
1. C4 (default (i)) with its tests; `_dormant_refusal` removed; the four `dormant_point:` expectations moved
   (default (iv)).
2. The no-read rule per opening (default (ii)); the `state_point_raw:` refusal removed.
3. Q5.A8 at C > 1 with the mutation control (default (iii)).

## Acceptance (judged on these alone)

- C1 (C4): on a test-only probe with a dormant inlet that a state point reads through `amount_weighted`, the run
  converges with zero provider calls at that point (counted, report the count), every output of the point `+0.0` with
  derivative `+0.0`, no `dormant_state` raised; a `raw` read of the dormant point with no form is refused
  `inactive_phase_read`, and with a swapping form opens. `grep -rn 'dormant_point:' src` is empty.
- C2 (no-read per opening): `grep -rn 'state_point_raw' src` returns docstrings only (none in a refusal); a discovered
  point's raw read of a slot inactive at the opening is refused at that opening and accepted at an opening where the
  slot is active (both on one probe, report the two openings' signatures).
- C3 (Q5.A8 at C > 1 = E-F6-8 at C > 1): every residual and Jacobian entry bitwise unchanged under `INACTIVE_LABEL`
  = 1.0 after signed-zero normalisation, all finite; outputs of the inactive slot null with `phase_inactive`; the
  mutation row refused `inactive_phase_read`. Report the state, the inactive slot and the number of entries compared.
- C4 (public): the FB-04 dormant case's outcome and S-8's, old and new strings (default (iv)).
- C5: unchanged where not in scope: `git diff 75bf3ef8 -- src/openflowsheet/verify/` empty; `tests/f6/test_no_read.py`
  (C = 1), `test_zero_flow_swap.py`, `test_routing_probes.py`, `test_routed_compiled.py` pass; no served digest moves
  unless registered (`tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` or catalogue digest is stated.
- C6: `ruff check .` and `ruff format --check .` clean (run them **before** the battery); then once, at the end, the
  battery through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b3a <cmd>` (read its usage
  line; copy `~/.cache/line07/x08-w4b2c.sh` to `x08-w4b3a.sh`): `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py
  tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites (`tests/test_t07_*.py
  tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the 3 strict xfails stay); `python
  scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check`, the message catalogue's check and `scripts/doc_pages.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS.

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6 battery counts; DECISIONs (flag defaults (i), (ii), (iv)) and findings; tokens
used. Next work order (not yours): F6-W4b3b (reactivation D8, Q1.A9 counter, E-F6-7, E-F6-9 on `std.feed`, `std.sink`,
`std.turbine` against sheet §4.10).
