# LINE07-F5-W2d2 (W2): the adsorbed phase `SOLID.<isotherm>`; Q8.A7 (the rest of X08.A14)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W2d 192k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); `phase/multiphase.py` is 1352
lines: read by function (`grep -n '^def '` gives the map). Do not read whole test files; read the one class you copy.

Solver side and validation only. `src/openflowsheet/verify/` is not touched (`git diff 28e02927 -- src/openflowsheet/verify/` empty).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 28e02927, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read these lines only)

- `docs/roadmap/foundation-rulings.md`: Q8.R2 (1133-1135), Q8.R7 (1144-1149), Q8.A1, A2 (1167-1171), **Q8.A7
  (1179-1182)**; Q4.R1 (581-588: `SOLID` qualified by a model id for an adsorbed phase); Q4.R8 (620-627, ends
  "Q8.R7's sorbent is a component outside the support of every phase but one"); Q1.R4 (line 43, dormancy).
- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) line 7 (Q8.R7, Q8.A7 in scope), E-F5-5 (line 126).
- `docs/derivations/X08-decanter-registration.md` §6 X08.A14 (217: "as the rulings register them, no number added").

## Code anchors

- `phase/labels.py:115-145` `candidates_of`: a `SOLID` model with one-component support heads `SOLID(<k>)` (F5-W2d);
  any other non-fluid model raises `construct_unavailable(phase_model:<phase>, F5-W2d2)` (line 137).
- `phase/multiphase.py`: `flash_face`, `_tp`, `_newton`, `_carries`, `_check_heads`, `implicit_rows`; the pure-solid
  slot from F5-W2d (commit 6a7fa9bb, `git show --stat 6a7fa9bb` for where it went) is the pattern for a non-fluid slot.
  W2c2's confined supports (22b1bcaf) are the pattern for a component with zero amount outside one model.
- `methods/description.py:36` (`support`); `methods/phase_model.py:60-100` (`PhaseModelValues`, evaluator protocol).
- `tests/f5/x08_methods.py`: `PureSolidMethod` (210), `IceWaterMethod` (276), `ConfinedWaterMethod` (306); factory
  functions at 375-410. Add the Langmuir method here.
- Validation: `revision_v2/validate.py:97-107` (`ValidationContext.confined`, `solid_candidates`), `:258-262` (a
  confined component in a solid substream -> `solid_role_conflict`), `:302-322`. Existing fixture
  `tests/fixtures/schemas/v2/refusals/solid_role_conflict_confined.yaml` and `tests/test_f2_revision_v2.py:425-440`
  pass `confined` by hand. `application/validation.py:600-621` builds the production context and does **not** fill
  `confined` or `solid_candidates` (no method in `src/` declares a confined component).

## Facts

- At 28e02927: battery 3982 passed, 28 skipped, 3 xfailed (strict: F5-W2a4-1, F5-W2c-2, F5-W2d-F1), 0 failed
  (`~/.cache/line07/x08-w2d.log`); slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean.
- C4 references: the five X08 fixtures' `repr(FaceFlash)` sha256 dc6291a9…1e2962 (35 894 bytes); the six `FaceRows`
  dumps sha256 0ca1d674…82f8 (672 bytes); dump script `~/.cache/line07/x08-w2c2-c3_dump.py` (run from the worktree
  root, argument an output prefix).
- Q8.A7's numbers (closed form; `p` = the gas phase's CO2 partial pressure, the gas pure CO2 because the sorbent is
  confined): q = q_max K p/(1 + K p), q_max = 5 mol/kg, K = 1e-5 Pa⁻¹, 2 kg sorbent, 10 mol CO2 total. P = 1e5 Pa:
  q = 2.5 mol/kg, 5 mol adsorbed, 5 mol in the gas. P = 1e4 Pa: q = 0.4545454545454545 mol/kg (0.909… mol adsorbed).
  Tolerance 1e-12 relative. T is not registered (the isotherm has no T dependence): pick one, record it.
- Engineer's choices to record as DECISIONs (the rulings leave them open, none changes a registered number): the
  sorbent's molar mass (it is a `mixed` component, molar), the gas model (ideal gas is enough), T, and how the
  isotherm enters the slot. Default for the last: the adsorbate's fugacity in the adsorbed phase from the inverted
  Langmuir form, f = θ/(K(1 − θ)) with θ = n_CO2,ads/(m_sorbent q_max), so the existing equal-fugacity rows close it and
  the sorbent (confined) has no equality row and its whole amount in the slot. If that default does not fit the
  evaluator protocol without changing `PhaseModelValues`, stop and record a finding (a protocol change is design-lane).
- Rendering: Q4.R1 gives `SOLID.<model id>` style for an adsorbed phase; F2's spelling in `phase/labels.py` decides.
- Open records (do not reopen): F5-W2a3 R1/R2, F5-W2a4-1, F5-W2a5-5, F5-W2b-F1, F5-W2b-F2, F5-W2c-1, F5-W2c-2,
  F5-W2c2-F1 to F3, F5-W2d-F1.

## Not this work order

PH, PS, TV, PBETA, TBETA with an adsorbed slot (no adsorbed-phase enthalpy is ruled): refuse
`construct_unavailable(flash_face:<spec>:adsorbed, design-lane)` and record a finding. Solid solutions and any other
several-component `SOLID` model stay refused (owner `design-lane`, finding). Filling `confined` in the production
`ValidationContext` from a method (item 3 says what to do instead). F5-W2d-F1, `phase_check` at C > 1 (F5-W4), spec
names, per-slot output names. Do not change `SPECS`, `SPEC_KINDS` or compiled output names.

## Task (one commit each, `F5-W2d2: ...`, DECISIONs F5-W2d2-n in `docs/F5_DECISIONS.md`)

0. Premise check (no code, at most ~15k tokens), recorded as F5-W2d2-1: (a) where a several-component `SOLID` model is
   refused today and what a confined component costs in `_tp`/`_newton`; (b) whether any v2 unit on the F6 route (a
   heater from `std/machines.py` or `units_v2`) carries a `solid` substream through a solve today, for item 4.
1. The adsorbed slot at TP. `candidates_of` admits a `SOLID` model whose support has a component confined to it (in no
   other model's support) as an adsorbed head `SOLID.<model>` (rendering per Q4.R1/F2); its activity is no stability
   decision: active iff the sorbent's amount in z is `!= 0.0`, no trial, no tm. Test on the Langmuir method
   (`x08_methods.py`, synthetic, labelled so): Q8.A7's two pressures, q and the adsorbed amount within 1e-12 relative
   of the closed forms above (numbers in the report).
2. Dormancy: the same face with sorbent amount `+0.0`: the adsorbed phase inactive, no stability decision recorded for
   it, the gas holds all 10 mol bitwise; no tm computed for the slot (assert on what the result records).
3. Role conflict: a test naming Q8.A7 that builds `ValidationContext.confined` from the Langmuir method's description
   through one pure helper (in `phase/labels.py` or beside `mixed_solid_candidates`, your choice, recorded), then
   validates the existing `solid_role_conflict_confined.yaml` patch with the sorbent id and gets
   `solid_role_conflict(sorbent)`. Production wiring of that helper into `application/validation.py` is a finding, not
   this work order.
4. Kinetic heater (Q8.A7's last clause, Q8.R7 kinetic role): sorbent and adsorbed CO2 as `solid`-substream components
   through a heater without rate rows: their amounts bitwise kept. If premise (b) found no v2 unit that carries a
   `solid` substream through a solve, do not build one: record a finding and a strict xfail naming it.
5. `implicit_rows` with the adsorbed slot at TP against central differences of `flash_face` in z (the
   `test_flash_c1.py:206` pattern), worst relative error in the report.
6. Refusals: other specs with an adsorbed slot and other several-component `SOLID` models to `design-lane` as above;
   `phase/labels.py` docstring and the refusal catalogue entry updated; no refusal names F5-W2d2 afterwards.

## Acceptance (judged on these alone)

- C1: Q8.A7 at 1e5 and 1e4 Pa: relative errors of q and the adsorbed amount, both ≤ 1e-12 (numbers).
- C2: the dormant case as item 2 (what is asserted).
- C3: `solid_role_conflict(sorbent)` from a context derived from the method (item 3).
- C4: item 4 passes, or a strict xfail with a recorded finding (premise (b)).
- C5: item 5's worst error ≤ 1e-6 (the W2c2 tolerance), or, if dropped at the cap, said so.
- C6: unchanged where not in scope: the five fixtures' sha256 and the six `FaceRows` dumps `cmp` identical to
  28e02927; `verify/` diff empty; no served digest moves unless registered (the `without_<pkg>` pattern in
  `tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is expected and stated; `grep -rn F5-W2d2 src`
  empty.
- C7: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the
  surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the three strict
  xfails stay, new ones named); `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`,
  `coverage_matrix.py`, `records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS;
  `ruff check .` and `ruff format --check .` clean. Run the battery once, at the end, through
  `.claude/skills/line07/run.sh x08-w2d2 <cmd>` (read its usage line; copy `~/.cache/line07/x08-w2d.sh` to
  `x08-w2d2.sh` and add `tests/test_f2_*.py`).

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6's checks; C7 battery counts; DECISIONs and findings; tokens used. Next work
order (not yours): F5-W4 (with X08.A13's verifier half).
