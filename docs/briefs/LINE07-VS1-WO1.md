# LINE07-VS1-WO1: the verifier's tangent-plane search (WO-VS1-1, opus-engineer, fast lane)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read the "Fast lane" rule: wall-clock time matters; no
design round, no re-check the card does not require). Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/vs1`,
branch `wp/VS1`, head e94c384f (= wp/STAB1 with STAB1-WO1 done). FL1-WO1 runs in parallel on wp/STAB1 in another
worktree (`phase/multiphase.py`); do not touch that file. wp/VS1 merges into wp/STAB1 afterwards. Commit named paths;
log DECISIONs in `docs/VS1_DECISIONS.md` (exists on main; create the branch copy if absent, append-only); do not push.
Budget about 150k context: at the cap commit what is complete, write where you stopped, end. Report 200-300 words
including your wall-clock time.
Local runs: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python`, `PYTHONPATH=src`. Long runs: log to a file, read the summary.

## The task

ADR 0081 (Accepted 2026-12-16, card `ofs-line07-vs1-accept` A, defaults VS1-Q1, Q7, Q11), work order **WO-VS1-1**
of its table (`docs/adr/0081-VS1-verifier-checks-claims.md` "## Work orders", line 498): `verify/tpd_search.py`
(D4.1: the superset of the solver's jobs, end classes and priority, reporting root, retention and the witness record,
the evaluation cap) and the C > 1 `stability` row; D4.2 in the `signature` row; the scan function (D6). STAB1's
solver-side rules are now in `phase/trials.py` on this base (F5-trials-v2); the verifier implements Amendment 5's
text on a superset of those jobs and stays independent of the solver code as D7 states (do not import the solver's
trial generator into the verifier unless D7 allows it; read D7 first). WO-VS1-2 (D1 capture and binding, D2 opening
at the claim, the certify speed-up) is the next order, not yours.

## Read (by section; `grep -n '^#'` first)

ADR 0081: Context; D4 (line 100), D6 (170), D7 (202); "Exit tests" entries E-VS1-6.2 to 6.8, E-VS1-8, E-VS1-9.4,
E-VS1-10.8; "Fix round (2026-12-16)" rows that touch them. Derivation `docs/derivations/VS1-certificate-checks.md`
only where cited. References: `docs/derivations/scripts/vs1_reference.py --check` (127 claims), `vs1_reference.json`
(`[vs1: <key>]`).

## Facts established

- F5 `certify` took 33.0 s of a 44.7 s profiled run (2.8 times the solve) by re-running discovery (ADR 0081 Context).
- STAB1-WO1 results on this base: WH-340 now `fail` with an `ideal_vapour` witness; A8 β_V 0.0068784804114; ties
  compared as exact floats (STAB1-WO1-4: at HO-z5-500 with S off, job 2 beats `wilson_vapour` by 2.2e-16).
- Pins already moved on the branch (do not re-pin; the branch does one re-take): `compiler_sha256`, descriptor count
  95, `test_q5_a4_pr_lle_state`, `test_native_method_flashes_bitwise_as_before`.

## Acceptance (judged on this alone)

- E-VS1-6.2 to 6.8 at verifier level (6.5 and 6.8 without the status), E-VS1-8, E-VS1-9.4, E-VS1-10.8 pass in a new
  `tests/f5/test_vs1_tpd_search.py`; the job count on a built drum point is 12.
- `tests/f5/test_phase_check*.py`, `tests/f5/test_stability_cgt1.py` and the F5 suite unchanged (any moved pin listed
  with cause in `docs/VS1_DECISIONS.md`, not re-pinned).
- `vs1_reference.py --check` PASS; F0 `--check` outcome listed; ruff and mypy clean on touched files.
