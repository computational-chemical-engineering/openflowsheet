# LINE07-F5-W2a5 (W2): Q4.A10, the confined `FLUID(water)` slot chain

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k; F5-W2a4 217k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head f247c45d, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.

## What is binding (read in full)

`docs/roadmap/foundation-rulings.md`: Q4.R8 (confined phases, about line 620), Q4.A10 (about line 747), Q5.R2 (the
scalar pure-phase test, `grep -n 'Q5.R2'`). ADR 0064 `### D6` (lines 81-88) for context only: D6's both-ways test
(E-F5-8) and `confined_exclusive` are W5, **not this work order**.

Q4.A10 in short: a synthetic `single` method, ideal gas as its fluid model (FLUID) plus a confined pure-water liquid
`FLUID(water)` with f_w = P_sat(T), ln P_sat = ln 101 325 − (40 650/R)(1/T − 1/373.15), R = 8.314 462 618; feed water
0.1, N2 0.9 at 1e5 Pa. The water phase renders `FLUID(water)`, never FLUID.k; its N2 amount is exactly `+0.0`; its test
is tm_w = ln P_sat(T) − ln(z_w P), claim `exact`; tm_w(T_d ∓ 0.01 K) = ∓4.862e-4; {FLUID, FLUID(water)} below T_d and
{FLUID} above; T_d = 317.103 397 758 K (1/T_d = 1/373.15 − (R/40 650) ln(1e4/101 325)) found within 1e-9 K.

## Facts

- At f247c45d: battery 3946 passed, 28 skipped, 1 xfailed (F5-W2a4-1, strict), 0 failed (`~/.cache/line07/x08-w2a4.log`);
  slice_e2e 8/8; F0 PASS; registry, records index, coverage matrix, ruff clean.
- `methods/description.py:31-36`: `PhaseModel(phase, support)` already carries Q4.R8's support.
- `phase/labels.py` `candidates_of` (about line 47-61) refuses any phase model outside `FLUID_FAMILIES` with
  `construct_unavailable(phase_model:<phase>, F5-W2b)`: the confined chain is not built. That refusal is what you
  replace for a confined FLUID model (support a proper subset of the unconfined model's; qualified by the component id
  when the support is one component). Solid models keep their refusal unless the change is free.
- Pattern for a test-only method: `tests/f5/x08_methods.py` (`ActivityMethod`; `PureSolidMethod` with
  `SOLID(<component>)` and its scalar test for SL / Q5.A2, `ln_x_sat`). Put the Q4.A10 method there or beside it,
  test-only.
- `phase/fixed_set.py:139-142` already zeroes amounts outside a support; `phase/multiphase.py` is the native flash
  (`_newton`, `_test`, `tangent_plane`, `run_trials`); `phase/stability.py` the scalar test (F5-W1-4: C = 1 roots).
- Open records (do not reopen): F5-W1-4, F5-W2a3 R1/R2 (settle), F5-W2a3-3 (n = z at π = 1), F5-W2a4-1 (parked for
  the design lane: no route for a root switch at an unchanged rendering).

## Task (one commit each, `F5-W2a5: ...`, DECISIONs F5-W2a5-n in `docs/F5_DECISIONS.md`)

1. The confined slot chain: label `FLUID(water)` (render, parse, order after the unconfined chain per Q4.R3; state the
   order you use and why), amounts outside the support structurally `+0.0` (never trial variables), its scalar test
   per Q5.R2 with its own μ, claim `exact`, indicator tm.
2. The Q4.A10 test method and test: labels, `+0.0` N2 bitwise, tm_w at T_d ∓ 0.01 K within 1e-12 of the closed form,
   the signature below and above, T_d by bisection or Newton on the flash's phase count within 1e-9 K.
3. Mutation control: the same water model declared unconfined (support {water, N2}) does not render `FLUID(water)`.

## Acceptance (judged on these alone)

- C1: Q4.A10 passes as stated with its numbers, or a recorded finding (X08 registration §8) for the part that cannot run.
- C2: `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the one strict xfail stays);
  `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`,
  `records_legacy_index.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS; ruff check and format clean.
  Run the battery once, at the end, through `.claude/skills/line07/run.sh x08-w2a5 <cmd>`.
- C3: the five X08 fixtures' flash results byte-identical before and after (state the check); `git diff f247c45d --
  src/openflowsheet/verify/` empty; no served digest moves (a moved `compiler_sha256` is expected and stated).

## Report (200 to 300 words)

Commits; C1 with the numbers (tm_w errors, T_d error, the label order chosen); C2 battery counts; C3's check; findings.
Next work order (not yours): F5-W2b.
