# LINE07-F5-W4b (W2): D5's tracked indicators at C > 1; Q5.A9 (a) to (d) = E-F5-7; Q5.A8 at C > 1

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def '` gives the map). Do not read whole test files; read the one test you copy.

ADR 0064 WO4 is split (DECISION in `docs/LINE07_DECISIONS.md`, 2026-12-05). W4a (done, wp/X08 fe5006be) built the
verifier at C > 1. **W4b** (this) is D5's indicators at C > 1, Q5.A8, Q5.A9, E-F5-7. Solver side only:
`src/openflowsheet/verify/` is not touched (`git diff fe5006be -- src/openflowsheet/verify/` empty).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head fe5006be, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits allowed in `src/openflowsheet/phase/` and, for the wiring only, `material/model.py` (`indicators` 493,
`_at_solved_state` ~504, `_native_test` ~731). Tests under `tests/f5/` (and `tests/f6/` for item 5).

## What is binding (read these lines only)

- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) D5 (75-79); E-F5-7 (128).
- `docs/roadmap/foundation-rulings.md`: Q5.R7 (867-872), Q5.R8 (873-880); Q5.R3 (842-846, τ_tm, τ_comp, FLUID root
  rule); Q5.A8 (962-965), Q5.A9 (966-969); Q5.A2 (946), Q5.A6 (955-958, NC: A = 2, z1 = 0.501, λ_min 4.0e-6).
- `docs/derivations/X08-decanter-registration.md`: paths MG-VB (95), PR-LB (111-112); X08.A9 (200-201); §11 E-F5-3
  row (263: "Q5.A8 (W4b)"); §12 row 5 (334).

## Code anchors

- `phase/indicators.py` (83 lines): C = 1 closed form `indicators(...)` -> `Indicators(T, P, iota, unanswered)`,
  `flagged`. Keep the C = 1 path bit-identical.
- `phase/types.py:89` `StabilityReport` (no W_p, no ι_p today; Q5.R7 says the incipient composition is kept in the
  stability record).
- `phase/trials.py`: `run_trials` 252 (`F5-trials-v1` generators, `TrialOutcome` with `w`, `tm`, `reached`,
  `root`, `ln_v`), `_minimise` 202, `tm_star` 160, `TAU_COMP`. `phase/stability.py`: `stability_matrix` 202 (Q5.R4's
  λ_min of B at n = z), `tangent_plane` 257.
- `material/model.py:731-752` `_native_test`: **today the C > 1 screen is the closure's full trial search each call**
  (`test_set` -> `native_report`), returned as `Indicators` with the least tm* at the witness id. That is not D5:
  nothing is tracked, no `indicator_untracked`.
- `phase/contract.py:330-350`: the screen. It reads `indicators(...).flagged` only when the slot's set has one phase;
  at π ≥ 2 it flags negative amounts only. A flag leads to `discover` (re-opening), not to step refinement.
- **No controller step refinement exists** (`grep -rn 'unbracketed\|refine' src/openflowsheet/phase/` empty): Q5.R8's
  "undefined -> negative is an unbracketed event (the step is refined)" has no mechanism to hook into. See default (v).
- Fixtures: `tests/f5/x08_methods.py` (`mg()` 470, MG's Q5.A6 liquid 476, SL 503, PR); patterns in
  `tests/f5/test_stability_cgt1.py` (`test_q5_a1_ideal_closed_form` 136, `test_q5_a2_pure_solid` 177,
  `test_q5_a6_classification` 346). Q5.A8's C = 1 pattern: `tests/f6/test_no_read.py` (SL-11, 168 entries, seam
  `units_v2.points.INACTIVE_LABEL`).

## Facts

- At fe5006be: battery 4569 passed, 28 skipped, 1 deselected, 3 xfailed (strict F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2),
  0 failed (`~/.cache/line07/x08-w4a.log`); slice_e2e 8/8; F0 PASS; generators and ruff clean.
- Registered references: MG-VB boundary T = MG-PBETA's T (X08 §5); PR-LB T_bd = 319.99011095045775 K; MG feed F1
  tm*_min 0.70482155636195984 (liquid trials trivial); Q5.A6 NC λ_min = 4.000 000e-6, trials trivial.
- Defaults (record each as a DECISION F5-W4b-n; none changes a registered number; each one commit):
  (i) Where W_p lives: a per-point tracking record beside `_solved` in `material/model.py` (keyed by point id,
  holding each tracked W, its model, root and ι), filled at the opening (and when a phase leaves the active set) from
  `run_trials`' lowest-tm* non-trivial stationary points (ties by trial id), continued at each later evaluation by one
  local Newton solve of the tm stationarity from the previous W (reuse `_minimise`'s Newton step, one solve, no new
  search). `StabilityReport` and `Indicators` gain the tracked W_p and ι_p (optional fields, defaults keep C = 1
  values and their digests unchanged). Flag for the reviewer: ι depends on the evaluation history (continuation is
  path-dependent by Q5.R8's own wording); state whether replay re-derives it identically from the run's order.
  (ii) Defined iff max_i |w_i − x_i| > τ_comp against every active phase of the same model **and** λ_min of the
  stability matrix at W_p > 0; otherwise the entry is `indicator_untracked(<point>, <p>)` (a typed value, never a
  number, never read as a sign).
  (iii) Closed forms, defined everywhere: pure-solid slot ι = tm_S; composition-free K (SYN-001) ι_V = 1 − Σ z_i K_i,
  ι_L = 1 − Σ z_i/K_i. FLUID (`single` method): one W per distinct non-trivial minimum the opening trials reach
  (vapour- and liquid-like alike), each recorded; ι of the next FLUID slot is their minimum over the defined ones.
  (iv) The next inactive slot per family and qualifier (Q4.R2) only; at π = C + 1 or no inactive candidate, no ι.
  (v) The screen (`contract.py`): read the tracked ι at every `phase_set` slot with an inactive candidate (π ≥ 1, not
  only π = 1); flag when a defined ι < 0 **or** any entry is `indicator_untracked` (it then falls to the existing
  closure, the full trial search). The "step is refined" half of Q5.R8 is not built: a finding (F5-W4b-F*) for the
  design lane, not code here.
  (vi) Q5.A9 (c) / X08.A9 "the bracket the controller refines": with no refining controller, test it on ι itself: ι
  defined at both path ends with opposite signs, continued along a T grid on the path (record the step), and the
  bisection of ι's sign change on the tracked continuation contains Ref's boundary T within 1e-8 relative. Record
  the reading as a DECISION and flag it for the reviewer.

## Not this work order

`verify/` (W4a). Controller step refinement (finding only). Confined and adsorbed slots' indicators at C > 1 beyond
the pure-solid closed form (finding, joins F5-W4a-F2). Spec names, per-slot output names, any open record of
`docs/F5_DECISIONS.md` (do not reopen). F6-W4b's forms and swaps.

## Task (one commit each, `F5-W4b: ...`, DECISIONs F5-W4b-n in `docs/F5_DECISIONS.md`)

0. Premise check (no code, at most ~10k tokens), F5-W4b-1: (a) whether `run_trials`' outcomes give what default (i)
   needs (W, tm, root, convergence, reached) and whether `_minimise` can be called for a single continuation solve;
   (b) whether `stability_matrix` evaluates at a trial W (not only at n = z); (c) which evaluation sequence a native
   point sees during an attempt (so continuation has a "previous evaluation"); (d) whether `units_v2.points`' seam
   is component-count agnostic (item 5). A premise that fails: record it, choose the smallest consistent reading,
   carry on; stop only if D5 cannot be built without a design ruling (then write the question and end).
1. Tracked indicators at C > 1 (defaults i to iv) in `phase/indicators.py` (+ `types.py`), wired through
   `material/model.py`'s native screen. C = 1 path untouched.
2. Q5.A9 (a) SYN-001 T sweep at fixed (z, P) across the bubble point: ι_V = 1 − Σ z_i K_i within 1e-13, sign change
   within 1e-8 relative of the closed-form bubble point; (b) Q5.A2's fixture (SL): ι = tm_S; (d) Q5.A6's NC
   (MG's liquid, A = 2, z1 = 0.501): `indicator_untracked`; plus MG feed F1 (300 K, z_A 0.1): ι defined and equal to
   0.70482155636195984 within 1e-10 at the opening.
3. Q5.A9 (c) = E-F5-7 = X08.A9 on MG-VB and PR-LB (default vi).
4. The screen at π ≥ 1 (default v); the existing contract tests pass unchanged.
5. Q5.A8 at C > 1: at the X08 procedural points with an inactive candidate (choose them from X08 §5, record), the
   seam (labels to 1.0) leaves every residual and Jacobian entry bitwise unchanged after signed-zero normalisation,
   all finite, outputs null `phase_inactive`; mutation control as in `tests/f6/test_no_read.py`. If the seam does not
   reach a C > 1 point without F6-W4b's swaps, say so and leave it to F6-W4b (finding).
6. Docstrings (`indicators.py`'s "at C = 1" text, `contract.py`'s screen); `grep -rn 'F5-WO4\|W4 part\|F5-W4b' src`
   names nothing this WO built.

## Acceptance (judged on these alone)

- C1: Q5.A9 (a), (b), (d) and F1 pass, with the numbers (worst |ι − closed form|, the sign-change T against the
  closed-form bubble T, ι_S against tm_S, the NC entry's reason, F1's ι).
- C2: E-F5-7 = X08.A9 on MG-VB and PR-LB: ι at both ends (values, both defined, opposite signs); the bracket's T
  against Ref's boundary T (relative error ≤ 1e-8).
- C3: the screen reads ι at π ≥ 1; `indicator_untracked` is never read as a sign (a test that an untracked entry
  flags and goes to the closure).
- C4: Q5.A8 at C > 1 (entry counts, mutation refused), or the recorded reason it waits for F6-W4b.
- C5: unchanged where not in scope: `git diff fe5006be -- src/openflowsheet/verify/` empty; C = 1 indicator tests
  and `tests/f6/test_no_read.py` pass unchanged; no served digest moves unless registered (the `without_<pkg>`
  pattern in `tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is expected and stated.
- C6: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the
  surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (strict xfails
  F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2 stay); `python scripts/slice_e2e.py` SUMMARY PASS 8/8;
  `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS; `ruff check .` and `ruff format --check .` clean (run ruff **before** the
  battery). Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w4b <cmd>` (read its usage
  line; copy `~/.cache/line07/x08-w4a.sh` to `x08-w4b.sh`).

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6 battery counts; DECISIONs (flag defaults i, v, vi) and findings; tokens used.
Next work orders (not yours): F6-W4b, F6-W5b, X08-WO2 (`std.decanter`).
