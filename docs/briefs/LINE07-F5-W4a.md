# LINE07-F5-W4a (W2): the verifier's `phase_check` at C > 1; X08.A13's verifier half (Q1.A7 on MG-NP)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; W2d2 190k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def '` gives the map). Do not read whole test files; read the one test you copy.

ADR 0064 WO4 is split (DECISION in `docs/LINE07_DECISIONS.md`, 2026-12-05): **W4a** (this) is D7's verifier at
C > 1; **W4b** (next, not yours) is D5's indicators at C > 1, Q5.A8, Q5.A9, E-F5-7. Verifier side only:
`src/openflowsheet/phase/` is not touched (`git diff 3a3af463 -- src/openflowsheet/phase/` empty).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 3a3af463, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read these lines only)

- ADR 0064 (`docs/adr/0064-F5-phase-equilibrium.md`) D7 (lines 90-98): the verifier's independent implementation
  (`verify/phase_check.py`, no import of `phase/`) re-checks equilibrium residuals, non-negative amounts, stability at
  its claim level and every witness with a fresh composition (Q5.A3).
- `docs/roadmap/foundation-rulings.md`: Q1.A7 (185-187); Q5.R3 (842-846: τ_tm = 1e-8, trivial trial, FLUID root rule);
  Q5.R4 (847-860: `pass` with claim `local` does not prevent `VERIFIED`; `fail` carries the witness); Q5.A3 (949-950).
- `docs/derivations/X08-decanter-registration.md` §6 X08.A13 (212-214); §12 row 5.
- `docs/F5_DECISIONS.md`: S3-4 (264-275, the six rows and the `spec` row's reason); DECISION F5-W2c-1 (C = 1
  `single`, roots); DECISION F5-W2c-2 (836-850: why X08.A13's verifier half is yours, what the stand-in test does).

## Code anchors

- `verify/phase_check.py` (380 lines): module docstring 1-41 (update it); `PhasePoint` 83-101; `phase_check` 114-;
  the C > 1 gate at 133-140 (`len(support) != 1` -> six `unsupported`); `_roots` 288, `_stability` 336 (claim must be
  `exact` at C = 1, line 350).
- `verify/tangent_plane.py`: `_ln_phi` 45 (face evaluation, minimum-Gibbs root when `root is None`), `recheck_witness`
  65 (Q5.A3, `TAU_RECHECK` 1e-12). This is the C > 1 tm* the verifier already owns: reuse it, do not re-derive.
- `methods/phase_model.py:75-90`: `PhaseModelValues` (`present`, `ln_phi`, `h`, `s`, ... as `Field`s at N points and
  R roots). The verifier reads a face through this protocol only.
- `verify/v2_certificate.py:391-405`: where a native run's `PhasePoint` is built (`evaluation.amounts` are totals per
  phase).
- `tests/f5/test_flash_specs_w2b.py:174-218` `test_x08_a13_near_pure_verifier_half`: strict xfail
  `not_yet_built(F5-W4)`; a `SimpleNamespace` provider stands in for MG (a face, no composition). Its input shape may
  change to carry per-phase compositions; its assertions (no `temperature_degenerate`; six rows `pass` on the solver's
  split, no substitution) do not.
- `tests/f5/x08_methods.py:470` `mg()`; `tests/f5/test_phase_check_fluid.py` (C = 1 `single` mutations, the pattern).

## Facts

- At 3a3af463: battery 4559 passed, 1 deselected, 4 xfailed (strict: F5-W2a4-1, F5-W2c-2, F5-W2d-F1, F5-W2d2-F2),
  0 failed (`~/.cache/line07/x08-w2d2.log`); slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff
  clean. The F5-W2c-2 xfail is the one this work order turns into a pass.
- `phase_check` today at MG-NP returns six `unsupported`, reason `phase_check: C = 2, split, labels ('VAPOR',
  'LIQUID')`, none `temperature_degenerate`.
- `PhasePoint.phases` carries totals only; at C > 1 the verifier needs each active phase's component amounts.
- Defaults (record each as a DECISION; none changes a registered number; each one commit):
  (i) `PhasePoint` gains `compositions: tuple[tuple[float, ...], ...] = ()` (each active phase's component amounts,
  signature order); absent at C > 1 -> the six rows `unsupported` with a reason naming it; C = 1 paths unchanged.
  (ii) `balance` per component (Σ_p n_p,i − n_i, the existing tolerance), `amounts` over every n_p,i.
  (iii) `equilibrium` at π ≥ 2: for each component in the support of two active phases, |ln x_i + ln φ_i| differences
  against the first active phase within 1e-10 (O-2), on each slot's root (`single`: `PhasePoint.roots`; `split`: the
  family's one root); value the worst.
  (iv) `spec`: Σ_p Σ_i n_p,i ĥ_p,i (or ŝ) from the face's `h`/`s` fields on the method's convention, minus the spec flow,
  the caller's tolerance, as at C = 1. If the face's `h` is not on the run's convention (shifts), say so and keep the
  row `unsupported` with a finding rather than invent a conversion.
  (v) `stability` at C > 1: a `fail` claim -> `recheck_witness` (Q5.A3). A `pass` claim at `local` -> the verifier
  runs no search of its own (a second minimiser is not D7's "at its claim level"); it checks every active phase's
  composition as a trial against the first active phase (trivial unless |tm*| > τ_tm, Q5.R3's root rule under FLUID)
  and passes with the limitation "local search; global stability not established" carried in the row's reason. A
  claim `exact` at C > 1 is accepted only where Q5.R4 says exact (composition-free K); anything else fails the row.
  Alternative to record: an independent trial search in `verify/`. This choice goes to the reviewer (flag it).

## Not this work order

D5's indicators at C > 1, Q5.A8, Q5.A9, E-F5-7 (W4b). Confined, pure-solid and adsorbed slots at C > 1 in
`phase_check` (rows `unsupported` with a reason naming the slot kind; a finding). Wiring per-phase compositions into
`v2_certificate.py` if `evaluation` does not already carry them (finding for X08-WO3; if it does carry them, wire it
and say so). Spec names, per-slot output names, any open record of `docs/F5_DECISIONS.md` (do not reopen).

## Task (one commit each, `F5-W4a: ...`, DECISIONs F5-W4a-n in `docs/F5_DECISIONS.md`)

0. Premise check (no code, at most ~10k tokens), F5-W4a-1: whether `PointEvaluation` / `evaluation` at
   `v2_certificate.py:391` carries per-phase component amounts; whether the MG face's `h` is on the convention the
   test's spec flow uses.
1. `PhasePoint.compositions` and the C > 1 rows (defaults i to iv) for `split` and `single` methods.
2. Stability at C > 1 (default v), with `recheck_witness` for a `fail` claim.
3. X08.A13: the strict xfail `test_x08_a13_near_pure_verifier_half` passes (remove the xfail marker; adapt its input
   to give compositions); T, β_V, x_A, y_A within 1e-8 relative of Ref are the solver half (already met; do not touch).
4. Mutations at a C = 2 point (MG-NP or an X08 VLLE fixture, your choice, recorded), each failing its one row and the
   control passing: a component amount moved between phases with totals kept (fails `equilibrium`); ×(1 + 1e-6) on one
   phase amount (fails `balance`); a negative amount with the balance kept (`amounts`); a stated witness whose one W
   component is perturbed so tm* > 0 (Q5.A3's recheck fails).
5. A 3-phase (π = 3) point from an X08 VLLE fixture through `phase_check`: six rows `pass` (or a recorded reason).
6. Module docstring; `grep -rn 'F5-WO4\|W4 part' src/openflowsheet/verify/` names nothing this WO built.

## Acceptance (judged on these alone)

- C1: X08.A13's verifier half passes, no xfail; the six rows' results and the equilibrium and spec residuals (numbers).
- C2: item 4's mutations, each failing exactly its row, the control passing (values in the report).
- C3: unchanged where not in scope: `git diff 3a3af463 -- src/openflowsheet/phase/` empty; the C = 1 tests
  (`tests/f5/test_phase_check_c1.py`, `test_phase_check_fluid.py`, `tests/f4/test_q9_route.py`) pass unchanged; F0's
  M3/M5 certificate test passes; no served digest moves unless registered (the `without_<pkg>` pattern in
  `tests/test_t08_w2_surface_digest.py`); a moved `compiler_sha256` is expected and stated; `grep -rn F5-W4a src`
  empty.
- C4: item 5's π = 3 point, or, if dropped at the cap, said so.
- C5: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the
  surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (strict xfails
  F5-W2a4-1, F5-W2d-F1, F5-W2d2-F2 stay; F5-W2c-2's is gone); `python scripts/slice_e2e.py` SUMMARY PASS 8/8;
  `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check` clean; F0
  `scripts/corpus_identity.py --check` PASS; `ruff check .` and `ruff format --check .` clean. Run the battery once,
  at the end, through `.claude/skills/line07/run.sh x08-w4a <cmd>` (read its usage line; copy
  `~/.cache/line07/x08-w2d2.sh` to `x08-w4a.sh`).

## Report (200 to 300 words)

Commits; C1 to C4 with the numbers; C5 battery counts; DECISIONs (flag default v) and findings; tokens used. Next work
order (not yours): F5-W4b (indicators at C > 1, Q5.A8, Q5.A9, E-F5-7).
