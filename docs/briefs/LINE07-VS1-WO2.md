# LINE07-VS1-WO2: certify checks the claim, no rediscovery (WO-VS1-2, opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read the "Fast lane" rule: wall-clock time matters).
Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1`, branch `wp/STAB1` (combined STAB1+FL1+VS1),
head bad82fdd (STAB1-WO1, FL1-WO1, WO-VS1-1 done and judged). Commit named paths; log DECISIONs in
`docs/VS1_DECISIONS.md` (append-only); do not push. Budget about 150k context: at the cap commit what is complete,
write where you stopped, end. Report 200-300 words including your wall-clock time.
Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src`. Long runs: log to a file, read the summary.

## The task

ADR 0081 (Accepted 2026-12-16), work order **WO-VS1-2** (`docs/adr/0081-VS1-verifier-checks-claims.md` "## Work
orders", line 498): D1 capture and D1.1 binding; `MaterialModel.open_claimed` and `discover` at the claim (D2, one
state); D3; check (5) on the claims (no `verify:` point opened); the claim-override seam; `_OneUlp` re-targeted; the
`compiler_sha256` move (D7.12). This is the speed-up: today `certify` re-runs discovery (re-flashes the drum's PH
point twice and each outlet from (P, h)); after it, `certify` opens the solver's claimed state once and checks it.
WO-VS1-3 (D5 stream points) and WO-VS1-4 (audit, manifest) are later orders, not yours.

## Read (by section; `grep -n '^#'` first)

ADR 0081: Context; D1, D1.1, D2, D3 (lines 39-99); D7 (202); D8 (229); Exit tests E-VS1-1.1, 1.2 (points), 1.7, 1.9;
E-VS1-2.1, 2.2; E-VS1-4; E-VS1-5; E-VS1-6.1 and the status parts of 6.5 and 6.8; E-VS1-9.1 to 9.3; E-VS1-11; the
"Fix round" rows touching them. Derivation `docs/derivations/VS1-certificate-checks.md` only where cited.
`vs1_reference.py --check` (127 claims). The verifier's search from WO-VS1-1: `src/openflowsheet/verify/tpd_search.py`.

## Facts established

- F5 `certify`: 33.0 s of a 44.7 s profiled run at f7952f53 (ADR 0081 Context). FL1-WO1 on this branch: F5 cold 16.9 s
  diagnostic (N=1, loaded host); drum TP flashes 44 -> 6.
- WO-VS1-1 on this branch: drum 12 jobs, 80 evaluations, `local` pass; WH-338 `tpd_unconverged(ideal_vapour)` graded
  UNVERIFIED; F0 PASS with M5 61/61. Rulings: a verifier witness beats a solver `within_tau_beta` (the row fails);
  pure solids at C > 1 stay out of the search.
- Pins already moved on the branch (do not re-pin; the branch's one re-take does): `compiler_sha256`, descriptor
  count 95, `test_q5_a4_pr_lle_state`, `test_native_method_flashes_bitwise_as_before`, two Q4.A8 tests in
  `test_fluid_labels.py`. Certificate digests that move because checks now run on the claim: list them with cause
  (expected: E-VS1-7.3, E-VS1-12.7 and E-VS1-9.3's seam only per the ADR); an (id, result) change outside those is a STOP.

## Acceptance (judged on this alone)

- The ADR exits named above pass in a new `tests/f5/test_vs1_certify_claim.py` (or the test files the ADR names).
- E-VS1-1.2 counts exact (0 `_bracketed`, `_spec_bracket`, `_tp`, unrestricted flash and 0 fixed-set solves at x's
  bits under `certify` at the points); PR `evaluate` calls under `certify` quoted against 1 500.
- `certify` wall time on F5 (median of 3, label the host load) and one F5 cold total (N=1), both quoted.
- The surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`, plus
  `tests/f5`, `tests/x08`: green except moved pins, each listed with cause, not re-pinned.
- F0 `--check` outcome listed; `vs1_reference.py --check` PASS; ruff, ruff format and mypy clean tree-wide.
