# LINE07-F5-W2c2 (W2): `implicit_rows` for confined slots and for TV, PBETA, TBETA; owners of the open refusals

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W2c 173k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`);
`phase/multiphase.py` is 1276 lines: read by function (`grep -n '^def ' ` gives the map).

Solver side only. `src/openflowsheet/verify/` is not touched (`git diff 7e5b4f8c -- src/openflowsheet/verify/` empty).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 7e5b4f8c, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read these sections only)

- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) D1 (lines 15-47: unknowns and residuals per spec, the β = 0
  incipient form, "derivatives to the outer problem come from the implicit-function theorem on the converged augmented
  Jacobian"), D6 (line 81, confined phases), E-F5-10 (line 132).
- `docs/derivations/X08-decanter-registration.md` §3 MG-PBETA, MG-TBETA, MG-TV (lines 82-84), §5 tolerances.
- `docs/F5_DECISIONS.md`: F5-W2b-2 to F5-W2b-4 (lines about 770-790: how TV, PBETA, TBETA and the incipient slot are
  solved, what they refuse), F5-W2a5-2 (line 706: the unknowns over per-slot supports).

## Code anchors

- `phase/multiphase.py` `implicit_rows` (line 618): refuses `implicit_rows:<form>` (line 635-641, foundation F5-W2c)
  and `implicit_rows:confined` (642-647, F5-W2b). `_carries` (204) gives a slot's support. `FaceRows` (148).
  `_spec_flash` (948), `_spec_bracket` (1002), `_closure` (1219): the TV/PBETA/TBETA solve whose rows you differentiate.
- Callers: `phase/flash.py:206` and `material/model.py:672`. Both refuse TV/PBETA/TBETA spec pairs before they get
  there (`SPECS` unchanged, F5-W2b-3), so for those forms `implicit_rows` is reached from `flash_face` level only.
  Find out (and record) whether a confined slot reaches `implicit_rows` through `MaterialModel` today.
- Existing pattern: `tests/f5/test_flash_c1.py:206` `test_ift_derivatives_against_central_differences`.
  Confined fixture: `tests/f5/test_confined.py` (Q4.A10, the confined `FLUID(water)` chain, F5-W2a5).
  MG fixtures: `tests/f5/x08_methods.py`, `tests/f5/test_flash_specs_w2b.py`.
- Remaining refusals naming F5-W2b or F5-W2c: `phase/labels.py:79` (`confined_support:<family>:several`), `:99`
  (`phase_model:<model>`, a solid model), `phase/flash.py:192` (`flash_candidates:subset`), `phase/multiphase.py:979`
  (`flash_face:warm:<form>`), `:1079` (`flash_face:<form>:set_change`).

## Facts

- At 7e5b4f8c: battery 3968 passed, 28 skipped, 2 xfailed (strict: F5-W2a4-1, F5-W2c-2), 0 failed
  (`~/.cache/line07/x08-w2c.log`); slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean.
- Five X08 fixtures (MG-LL, MG-VLLE third and two-thirds, PR-LL, PR-VLLE), forward and reversed, `repr(FaceFlash)`:
  sha256 dc6291a92344db8c9061f3c8df68b07de6eadf657526dbd58c3853802f2e1962, 35 894 bytes (F5-W2b evidence).
- PBETA and TBETA converge in 1 Newton step from the collapsed boundary; at β* = 0 (1) the incipient slot is solved in
  ln W form (rows ln W_i + ln φ_i(W) − ln f_{r,i}, Σ W_i − 1 in the spec row's place, no balance contribution).
- Open records (do not reopen): F5-W2a3 R1/R2, F5-W2a4-1, F5-W2a5-5, F5-W2b-F1, F5-W2b-F2, F5-W2c-1, F5-W2c-2.

## Not this work order (decided by the orchestrator, LINE07_DECISIONS 2026-12-05)

Per-slot output names (F5-W2a2-3: a compiled-interface change, ruling needed) and F5-W2b-F1 (spec names and quantity
kinds for V and β, ADR 0062 D2's kinds) are design-lane rulings, parked for the package's ruling round. Do not add
spec names, do not change `SPECS`, `SPEC_KINDS` or compiled output names. `phase_check` at C > 1 (F5-W4); X08.A14,
A15 and solid or sorbent chains (F5-W2d). Record a gap as a finding, not a workaround.

## Task (one commit each, `F5-W2c2: ...`, DECISIONs F5-W2c2-n in `docs/F5_DECISIONS.md`)

1. `implicit_rows` over a confined slot's support (rows and unknowns only over the components the slot carries). Test on
   Q4.A10's confined state against central differences of `flash_face` in z and in the spec value.
2. `implicit_rows` for TV (free P, row V − V*), PBETA and TBETA (free T resp. P, row n_<phase> − β n_tot), including the
   incipient ln W slot at β* = 0 and 1. Extend the `implicit_rows` signature only as far as needed; TP, PH and PS
   must take the same operations as today. Test at MG-TV, MG-PBETA (β = 0), MG-TBETA (β = 1) against central
   differences of `flash_face` in z and in the spec value (V*, or the fixed T resp. P). One mutation (a coupling term
   of the free variable dropped) must fail the check.
3. Each remaining refusal above gets an owner: retarget its `foundation` to the work order that builds it (F5-W2d,
   F5-W4, a named X08 WO) or to `design-lane` with a finding when no WO owns it; or keep it with the reason. If a
   refusal's text is part of a served digest or catalogue, do not move it unregistered (see C3).

## Acceptance (judged on these alone)

- C1: `implicit_rows:confined` no longer raised; the confined FD test passes (state max relative error and the FD
  step); whether `MaterialModel` reaches it, recorded.
- C2: `implicit_rows:<form>` no longer raised for TV, PBETA, TBETA; FD agreement at the three MG states (state max
  relative error per state); the mutation fails.
- C3: unchanged where not in scope. The five fixtures' `repr(FaceFlash)` sha256 as above. TP/PH/PS rows bitwise:
  record `FaceRows` bytes at 7e5b4f8c on `test_flash_c1.py:206`'s states and on one PH point at π = C + 1, compare
  after each commit (`cmp`). `verify/` diff empty. No served digest moves unless registered (the `without_<pkg>`
  pattern in `tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is expected and stated.
- C4: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (both strict xfails stay);
  `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; `ruff check .` and
  `ruff format --check .` clean. Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w2c2 <cmd>`
  (read its usage line; the W2c gate commit c5ee0aee shows how it was called).

## Report (200 to 300 words)

Commits; C1 and C2 with the numbers; C3's checks; C4 battery counts; each refusal's owner; findings.
Next work order (not yours): F5-W2d (Q8; X08.A14, A15).
