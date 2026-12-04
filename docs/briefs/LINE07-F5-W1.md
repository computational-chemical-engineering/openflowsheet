# LINE07-F5-W1 (W2): stability and trial sets at C > 1; the test-only MG and SL methods

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (the last two agents ran to 260k): at the cap commit what is complete, write in
`docs/F5_DECISIONS.md` where you stopped, end. No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08-f5w1`, branch `wp/X08-F5W1` (from `wp/X08`
3f2d9f8a; the orchestrator merges it back). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Another engineer works at the same
time in `.claude/worktrees/x08` on `methods/compose.py` and `material/`; do not edit those and do not touch that tree.

## Facts

- The phase-model face `src/openflowsheet/methods/phase_model.py` (F4-WO5, 7fc2e877; DECISION F4-WO5-1 in
  `docs/F4_DECISIONS.md`): `evaluate(phase, T, P, n)` over N points; FLUID gives every real root ascending in volume
  with a `present` mask and Π (q* = 1); ln φ, h, s, v, ρ per mole with ∂/∂T, ∂/∂P, ∂/∂n_j; helpers `ln_fugacity`,
  `select_roots`, `one_phase_ph`. `cubic.pr-v1` (`methods/cubic_pr.py`) implements it; it is not yet composable into
  `MaterialModel` (the other engineer's task), so work on the face directly.
- `phase/stability.py` is the C = 1 scalar test (slice S1); C > 1 is refused `construct_unavailable(flash:
  multicomponent, F5-WO2)` (`phase/flash.py:5`); keep that refusal for the flash (F5-W2 lifts it).
- Registration `docs/derivations/X08-decanter-registration.md`: systems §2 (:39-73; MG and SL are test-only, `split`),
  states §3 (:75-121), assertions §6 (:173 on), floors §5. Reference values `benchmarks/x08/reference.json`
  (`inputs.MG`, `inputs.SL`, `values`).

## Task (ADR 0064 `docs/adr/0064-F5-phase-equilibrium.md`: D2 :49-57, D7 :90-99, Work orders :141-156)

1. Test-only MG and SL methods on the face (`tests/f5/x08_methods.py`), with a test that their inputs equal
   `reference.json`'s `inputs.MG`, `inputs.SL` (float equality).
2. `phase/trials.py` and the built-in `F5-trials-v1` descriptor (F1 kind `stability_trial_set`, core; register it as
   the other built-ins, digest moves registered in the same commit): `wilson_vapour`, `wilson_liquid`, `near_pure[i]`;
   Michelsen α-variables, SS then Newton to 1e-12 on the gradient; triviality per Q5.R3 with the root rule under FLUID;
   Psat-K for a method declaring it (MG), skipped-and-recorded with neither.
3. `phase/stability.py` at C > 1: the tangent-plane test over the face, witness and claim per D7 / Q5.

## Acceptance (judged on these alone)

Q5.A1 to A7 and A10 (`docs/roadmap/foundation-rulings.md:942-975`; A10 (a)'s attempt-level half needs a v2 run on
`cubic.pr-v1`: do the service-level half on the face and log the rest for F5-W2; A10 (b) [gen]: register one
single-FLUID state with two distinct non-trivial minima, or log why none exists on the registered methods);
X08.A1's MG part; X08.A8 (feeds F1 to F5, 100 %, every |tm*_min| outside [1e-9, 1e-7]); `tests/f5`, the surface suites
(`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`), `scripts/registry_builtin.py
--check`, F0 `scripts/corpus_identity.py --check` PASS, ruff clean. C = 1 behaviour bitwise unchanged. Commits
`F5-W1: ...`, named paths; DECISIONs in `docs/F5_DECISIONS.md`.

## Report (200 to 300 words)

Commits; per assertion pass or the logged reason; worst tm* error against Ref; digests moved; F0; what F5-W2 inherits.
