# LINE07-STAB1F: the STAB1 review's should-fixes (opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` ("Fast lane", "Before any push", "Identity"). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1f`, branch `wp/STAB1F` from wp/STAB1 4b97a0b4 (wp/STAB1
itself merges into main on its green CI; this branch follows it). Commit named paths; log DECISIONs in
`docs/VS1_DECISIONS.md` / `docs/STAB1_DECISIONS.md`; do not push. **Never use `git stash`.** Budget about 150k
context. Report 200-300 words with wall-clock time. Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
MKL_NUM_THREADS=1`, interpreter `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src`. Targeted
tests first; wide suites once at the end.

## Read first

`docs/reviews/STAB1-review.md` (the review; its should-fix items 1-4, the VS1-WO1-Q1 note, the A12 decision), then the
code it cites. ADR 0081 D4.1, D7; ADR 0064 Amendment 5 "Exit test E-F5-12" STAB1.A12.

## Task (each with a test that fails before and passes after)

1. Pure solids at C > 1 in the verifier: one scalar `pure_phase` job per SOLID model in the support in
   `verify/tpd_search.py` `_candidates` (review item 1), so D7's "every job of the solver's final test" holds. Test: a
   binary claim missing a precipitating solid fails (face double).
2. A face-less point: compare the claim bitwise against the fresh evaluation in `state_point` so checks (1), (5), (8)
   judge one state (review item 2). Test: a perturbed claim at a face-less point fails.
3. `open_claimed` applies `open`'s saturation refusal (`material/model.py` near :593, `_degenerate`) (review item 3).
   Test: a pure fluid claimed exactly at saturation is refused as `open` refuses it.
4. E-VS1-10.7 re-registered: a reference shift that puts the condensate at tm <= -10 τ_tm; remove the strict xfail
   (review item 4; VS1-WO4-Q1 reversed). Record the new shift and its tm in `docs/VS1_DECISIONS.md`.
5. VS1-WO1-Q1: when the solver reports `stable` with `within_tau_beta` and the verifier retains a witness, the row is
   `unsupported(within_tau_beta)`, not `fail` (never a pass). Test with a face double.
6. STAB1.A12 criterion as decided by the review: (i) zero tests run job 2 after an earlier witness; (ii) job 2 costs at
   most 10 face evaluations per run; the old 15 % stays recorded as missed. Update the census/test and add a one-line
   note under Amendment 5's exit test in `docs/adr/0064-F5-phase-equilibrium.md` citing the review.

## Acceptance (judged on this alone)

Items 1-6 each with a fail-before/pass-after test; F5 cold, c1, c2 still VERIFIED with the same 46 (id, result); F5
certify median quoted (about 0.33 s; no regression beyond noise); `tests/f5`, `tests/f6`, `tests/x08`, the surface
suites, `tests/test_perf*.py` green; any pin that moves listed with cause and guarded (PINNED_ON) where on a BLAS path;
F0 `--check` PASS; `registry_builtin.py --check`; ruff, format, mypy clean.
