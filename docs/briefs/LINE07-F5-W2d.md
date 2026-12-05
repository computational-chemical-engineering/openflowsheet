# LINE07-F5-W2d (W2): the pure-solid chain; Q8.A3 (ice-water) and Q8.A5 (X08.A15, salt disappearance)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W2c2 197k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`);
`phase/multiphase.py` is 1348 lines and `phase/contract.py` 634: read by function (`grep -n '^def '` gives the map).

Solver side only. `src/openflowsheet/verify/` is not touched (`git diff 5bdfa971 -- src/openflowsheet/verify/` empty).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 5bdfa971, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read these sections only)

- `docs/roadmap/foundation-rulings.md` Q8 (lines 1126-1179): Q8.R1, R4, the "Argument and limiting cases" paragraph
  (a salt at saturation leaves through `BOUND_BLOCKED` on the watched phase amount, with an exact indicator tm_S),
  Q8.A3, Q8.A5.
- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) D1 (lines 15-47), D2 line 53 (pure-solid candidates take the
  scalar test, claim `exact`), D3 (58-67, the attempt contract), D5 line 78 (closed-form indicators for pure solids).
- `docs/derivations/X08-decanter-registration.md` §2 SL (lines 57-59), §3 SL (100-102, the numbers), §6 X08.A14,
  A15 (217-220), §9 finding F6 (297-298: Q8.A5's "1e-8 relative in T" read as relative in the path parameter n_SW).

## Code anchors

- `phase/labels.py:83-110` `candidates_of`: refuses any model outside the fluid families with
  `construct_unavailable(phase_model:<model>, F5-W2d)` (line 99).
- `phase/multiphase.py` `_check_heads` (224, skips non-fluid models), `_carries` (215), `flash_face` (967),
  `_tp` (861), `_newton` (419, `_VanishedError` 411), `_lever` (1248, PH at π = C + 1), `implicit_rows` (629).
- `phase/stability.py:14` and `:238-270`: the scalar test tm_S for `SOLID(<k>)` already exists (F5-W1, Q5.A2).
- `tests/f5/x08_methods.py:205-260`: SL's face (`split`, LIQUID ideal and `SOLID(S)`); `SL_COMPONENTS`, `SL_DH_FUS`,
  `SL_TM`. `tests/f5/test_stability_cgt1.py:168-215`: Q5.A2 on SL and `VALUES["SL_DILUTION"]`.
- Attempt boundary: `phase/contract.py` `solve` (542) and its module docstring (attempt, screen, closure);
  `orchestrator/phase_contract.py:356` (§4.6: a disappearance when the core ended `BOUND_BLOCKED` on a watched
  variable) and `:416-443`. A one-point toy compiled problem solved through `contract.solve`:
  `tests/f5/test_fluid_roots.py` (`RootToy`, `CONTRACT_POLICY`, `_model`), used again in
  `tests/f5/test_family_scan.py:146-160`.

## Facts

- At 5bdfa971: battery 3973 passed, 28 skipped, 2 xfailed (strict: F5-W2a4-1, F5-W2c-2), 0 failed
  (`~/.cache/line07/x08-w2c2.log`); slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean.
- C3 references (F5-W2c2-1): the five X08 fixtures' `repr(FaceFlash)` sha256 dc6291a9…1e2962 (35 894 bytes); the six
  `FaceRows` dumps sha256 0ca1d674…82f8 (672 bytes); dump script `~/.cache/line07/x08-w2c2-c3_dump.py` (run from the
  worktree root, argument an output prefix).
- SL registered (§3): T = 300 K, 1e5 Pa, n_S = 1 mol/s; x_S,sat = 0.31808043103273077; the solid vanishes at
  n_SW* = 2.143858918806291085 mol/s; solid amount at n_SW = 1.5 is 0.300327093895149693 mol/s; tm_S(one liquid)
  = −0.22916026853275968 at 1.5 and +0.24084336071297587 at 3.0.
- Q8.A3 has no registered numbers ("no number added here", §6): the synthetic fusion model's T_m, Δh_fus and liquid
  enthalpy are yours to choose; record them as a DECISION and put them in `tests/f5/x08_methods.py`.
- No phase code names `BOUND_BLOCKED` today; `numerics/newton.py` and `orchestrator/phase_contract.py` do.
- Open records (do not reopen): F5-W2a3 R1/R2, F5-W2a4-1, F5-W2a5-5, F5-W2b-F1, F5-W2b-F2, F5-W2c-1, F5-W2c-2,
  F5-W2c2-F1 to F3.

## Not this work order (orchestrator, LINE07_DECISIONS 2026-12-05)

Q8.A7 (adsorption: a `SOLID.<isotherm>` model with a confined sorbent, dormancy, `solid_role_conflict`, the kinetic
heater) is **F5-W2d2**: retarget the refusal for a non-pure-solid model (`SOLID.<model>`, or any other family) to
`F5-W2d2`. Solid solutions, several solids of one component, `phase_check` at C > 1 (F5-W4), spec names (F5-W2b-F1),
per-slot output names. Do not change `SPECS`, `SPEC_KINDS` or compiled output names. Record a gap as a finding.

## Task (one commit each, `F5-W2d: ...`, DECISIONs F5-W2d-n in `docs/F5_DECISIONS.md`)

0. Premise check (no code, at most ~15k tokens): what `flash_face` does today with SL's face at n_SW = 1.5 and 3.0
   (TP). Record the result as F5-W2d-1. If it already handles the `SOLID(S)` slot, say so and skip to what is missing.
1. The pure-solid chain. `candidates_of` admits a pure-solid model `SOLID(<k>)` (one component, the head of its own
   chain; how it orders among the fluid heads follows Q4.R3 / `phase/order.py`'s family order). `flash_face` carries a
   `SOLID(<k>)` slot at TP and PH (its amount on component k only, its fugacity from the face; trial by the scalar
   test, not a trial set), and `implicit_rows` covers it. Test on SL at TP: n_SW = 1.5, solid amount within 1e-8
   relative of 0.300327093895149693 and x_S within 1e-8 relative of x_S,sat; n_SW = 3.0, one liquid, tm_S within
   1e-8 relative of +0.24084336071297587; `implicit_rows` with the solid slot against central differences of
   `flash_face` in z (the `test_flash_c1.py:206` pattern).
2. Q8.A3: a synthetic ice-water face (LIQUID and `SOLID(W)`, h_ice = h_L − Δh_fus at T_m) in `x08_methods.py`; PH at
   fixed P with ĥ = ĥ_L(T_m) − f Δĥ_fus, f ∈ {0.25, 0.75}: T = T_m within 1e-9 K, ice mass fraction f within 1e-10
   (C = 1, π = 2: degenerate in T, `_lever`'s case).
3. Q8.A5 = X08.A15 on SL: on n_SW from 1.5 to 3.0 mol/s the SOLID(S) amount reaches `+0.0` at an attempt boundary
   with cause `BOUND_BLOCKED`; tm_S changes sign inside the bracket; the bracket contains n_SW* within 1e-8 relative
   (F6's reading); at 1.5 the solid amount within 1e-8 relative, claim `exact`. Build the path as a test-only compiled
   problem through `contract.solve` (the `RootToy` pattern), with the solid amount the watched variable and n_SW the
   path parameter. Read §4.6 first. Record how "the bracket" is defined (which two parameter values, from which record)
   as a DECISION. **If this needs a scientific choice beyond F6's default** (what the bracket is, or a contract change
   the ADR does not state), do not choose: record a finding with the two readings, mark the test strict-xfail naming
   it, and finish items 1, 2 and 4.
4. Retarget the remaining `phase_model:<model>` refusal as above.

## Acceptance (judged on these alone)

- C1: `phase_model:SOLID(<k>)` no longer refused; item 1's three checks pass (numbers in the report).
- C2: Q8.A3 at f = 0.25 and 0.75: |T − T_m| and |f̂ − f| (numbers).
- C3: X08.A15 passes (the boundary's cause, the solid amount bits, the bracket ends, tm_S at its ends, distance to
  n_SW*), or a strict xfail with a recorded finding (stop rule above).
- C4: unchanged where not in scope: the five fixtures' sha256 and the six `FaceRows` dumps `cmp` identical to 5bdfa971
  (dump script above); `verify/` diff empty; no served digest moves unless registered (the `without_<pkg>` pattern in
  `tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is expected and stated.
- C5: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (both strict xfails stay);
  `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; `ruff check .` and
  `ruff format --check .` clean. Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w2d <cmd>`
  (read its usage line; `~/.cache/line07/x08-w2c2.sh` is the last battery script, copy and rename it).

## Report (200 to 300 words)

Commits; C1 to C3 with the numbers; C4's checks; C5 battery counts; findings. Next work order (not yours): F5-W2d2
(Q8.A7, adsorption; the rest of X08.A14).
