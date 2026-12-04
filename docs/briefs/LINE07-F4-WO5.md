# LINE07-F4-WO5 (W2, X08 table row 2, absorbing X08-WO1's records): `cubic.pr-v1`, the phase-model face, batching

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context; at the cap commit what is complete, write in `docs/F4_DECISIONS.md` where you stopped, end.
No push. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head c15a5a25, the X08
registration). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
**DECISION (orchestrator, 2026-12-04): all W2 work orders land on `wp/X08`** (one CI run, one merge card); commits name
their package (`F4-WO5: ...`), DECISIONs go to the package's file (`docs/F4_DECISIONS.md`).

## Task

1. **The phase-model face (new; no ADR fixes it).** Neither ADR 0063 nor 0064 defines what a composed method gives
   F5's C > 1 service; `src/openflowsheet/methods/` has no fugacity interface. Define it as one isolated commit with a
   DECISION entry: per phase model at (T, P, n): ln f_i (or ln φ_i), molar h, s, v, ρ, its derivatives in T, P, n, and
   for a FLUID model every real root with its character Π (VO, q* = 1; registration F1, F8) so F5 can hold or switch a
   root (Q5.A10). Shape it for ADR 0064 D1's residuals (`docs/adr/0064-F5-phase-equilibrium.md:15-47`: ln f_{p,i} −
   ln f_{1,i}; the β = 0 form ln W_i + ln φ_i(W) − d_i) and D7's vectorised N-point evaluation
   (`docs/adr/0063-F4-property-methods.md:136-148`). The next work order (F5-W1) implements a test-only Margules method
   against the same face, so keep it method-agnostic; state it in a module docstring.
2. **`methods/cubic_pr.py`, `cubic.pr-v1` (`single`, FLUID).** Registration §2 PR
   (`docs/derivations/X08-decanter-registration.md:39-73`): Ω_a 0.45724, Ω_b 0.07780, κ(1976) for every ω, vdW
   one-fluid with a_ij = (1 − k_ij)√(a_i a_j), b = Σ x_i b_i; ideal-gas c_p/R = Σ b_k (T/1000 K)^k (m01's form); anchor
   `ig` datum 0 for a record without formation data (findings F1, F2 defaults, accepted by the orchestrator). Legacy
   constants: `src/openflowsheet/thermo/pr_c1.py:203-206, 285`; mixture a_ij :618; h_ig :315, summed :520. Vectorised
   NumPy over N points, closed-form cubic roots, analytic derivatives. Register the descriptor as the other v2 methods
   are (`src/openflowsheet/registry/builtin/methods.json`, `scripts/registry_builtin.py --check`); a served digest that
   moves is registered in the same commit (`tests/test_t08_w2_surface_digest.py`'s `without_<pkg>` pattern).
3. **Records (X08-WO1, absorbed):** `benchmarks/x08/components.yaml` with W, H, HO (`synthetic: true`, schema
   `schemas/component-record.schema.json`, pattern `benchmarks/s05/components.yaml` and `benchmarks/m01/components.yaml`)
   and the k_ij set (W–H 0.5, W–HO 0.5, H–HO 0; storage form is your DECISION); a test that every value equals
   `benchmarks/x08/reference.json`'s `inputs.PR` (float equality).

## Acceptance (judged on these alone)

- **X08.A1, PR part** (registration §6): at PR-VLLE's T3, P and Ref compositions, |ln f_i^p − ln f_i^q| ≤ 1e-12 for
  every pair, ρ within 1e-12 relative, Π on the Ref side of 1. (MG's part goes to F5-W1.)
- **E-F4-1 (iii)** (`docs/adr/0063-F4-property-methods.md:170-175`): `cubic.pr-v1` against `pr-c1-v1` in the K04 R2
  comparison with a registered difference record, VAPOR/LIQUID mapped to FLUID with `character`; never claimed bitwise.
- **E-F4-3's cubic clause** (:181-183) on N2 and CH4 (M01 records), including the mutation.
- **E-F4-7** (:189-190): N = 300 PH points, values plus Jacobian, batched per point ≤ 0.1 × unbatched; median of 5;
  numbers in `docs/F4_DECISIONS.md`. Risk 4 (:233): if it fails, STOP and report (an architect question), do not tune
  the bar.
- Q9.A4 / Q9.A7 line note (:213-221): do it if a C = 1 v2-compiled run on `cubic.pr-v1` is admitted, else log the move.
- `tests/f4`, the new tests, the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`), `scripts/registry_builtin.py --check`, F0 `scripts/corpus_identity.py --check`
  PASS, ruff clean. Legacy `pr_c1` bytes never move.

## Report (200 to 300 words)

Commits; the face in five lines; A1's worst number; E-F4-7's ratio; E-F4-1 (iii)'s difference record; digests moved;
F0; DECISIONs taken; anything left for F5-W1.
