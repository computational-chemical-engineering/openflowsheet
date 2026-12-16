# LINE07-STAB1-CHK: independent check of the STAB1 derivation (derivation-checker)

**Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Read-only on code; you may write scratch scripts
under your own scratch directory and one file, `docs/reviews/STAB1-derivation-check.md`, committed on `main` (named path
only; others commit on main at the same time; do not push). Budget about 200k context; read by `grep -n`/`sed -n`.
Report 200-300 words.

## The claim to check

`docs/derivations/STAB1-trial-coverage.md` (ADR 0064 Amendment 5, proposed, `docs/adr/0064-F5-phase-equilibrium.md`
:462). Check each numbered result on its own, from first principles, and hunt for a counterexample:

1. Lemma 1 (§3): the middle root of a cubic EOS never has the least Gibbs energy at fixed (T, P, x).
2. Proposition 1 and Theorem 1 (§3): stability under the least-Gibbs root rule iff tpd >= 0 on both outer branches.
   Check the premises (where a branch does not exist; the simplex boundary; S >= 3).
3. Corollary 1: any present root's negative tpd is a valid witness. Check it against the verifier's rule that a witness
   is re-checked on the least-Gibbs root (`src/openflowsheet/verify/phase_check.py:610-640`).
4. Lemmas 2 and 3 and §4: why a local search does not cross the envelope's ridge; the WH-340 vapour basin
   x_W in (0.0133, 0.956) and v1's starts outside it.
5. §5's requirement and §6's generator set `F5-trials-v2`: does exp(d) on the largest root reach every deciding
   minimum the requirement names, and is the skip rule safe (can an envelope job converged on the largest root miss a
   deeper vapour minimum that exp(d) would find)? Construct a counterexample on a binary PR face if one exists.
6. §7: the claim `inconclusive` and `unsupported(trial_search_incomplete)` make a non-converged search UNVERIFIED and
   never a pass.
7. §6.5's cost (+1 043 evaluations on 14 634) and §1's new finding (12 tests in F5's decanter run certify single L1
   wrongly; attributed to the verifier's re-flash of the L outlet): reproduce or refute the attribution with the
   committed script `docs/derivations/scripts/stab1_f5_count.py`.

## Facts already established (two sources; do not re-measure them)

PR, z = (W 0.1, H 99.9) mol, 340 K, 1 atm: v1 certifies single L1 (tm_min 0.56282754); the vapour root gives
tm* = -0.043274496 at y_W 0.10070038 from exp(d); truth L1 + V at 339.998060949665 K (PH). Sources:
`docs/reviews/FL1-derivation-check.md:15-22`, `docs/derivations/STAB-1-codex.md`.

## Code and reference

Current numerics: `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr` (wp/RR f7952f53),
`src/openflowsheet/phase/trials.py`, `phase/stability.py`. The reference generator
`docs/derivations/scripts/stab1_reference.py --check` passes (100 claims) on X08's independent 50-digit PR model;
the cheapest falsifier is a dense two-root binary scan on a face the specifier did not register.

Local runs: export `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`; interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python` with `PYTHONPATH=src`.

## Output

`docs/reviews/STAB1-derivation-check.md`: per item, holds / fails / holds with a caveat, the evidence (derivation step
or number with its script), and any counterexample. Report: a verdict per item in one line each, must-fixes for a
fix round, and what the check does not establish.
