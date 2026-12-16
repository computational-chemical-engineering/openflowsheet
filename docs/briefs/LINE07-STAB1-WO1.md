# LINE07-STAB1-WO1: trial set F5-trials-v2 (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (main's tree,
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`). Work in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/stab1` (branch `wp/STAB1`, head ba5c69e7 = wp/RR f7952f53 plus
the accepted design docs copied byte-identical from main). Commit named paths there; log DECISIONs in a new
`docs/STAB1_DECISIONS.md` (append-only); do not push. Budget about 150k context: at the cap commit what is complete,
write where you stopped in `docs/STAB1_DECISIONS.md`, and end. Report 200-300 words.
Local runs: export `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`; interpreter
`/home/eajfpeters/Code/OpenFlowsheet/.venv/bin/python` with `PYTHONPATH=src`. Long runs: log to a file, read only the
summary line; on failure `grep`/`tail` it.

## The task

Implement ADR 0064 Amendment 5 (Accepted 2026-12-16, card `ofs-line07-stab1-accept` A, defaults STAB1-Q4..Q8) as work
order 1 of its table: the stability trial set `F5-trials-v2` (the v1 jobs unchanged plus job 2, an exp(d) start held on
the largest root for a single-model method with two or more roots, skipped by the skip rule S), merging, end classes
and their priority, the reporting root, retention and the witness record, payload and ids (`phase/trials.py`); 64-m
with coverage, 64-n and `CLAIM_INCONCLUSIVE` (`phase/stability.py`); the two new reasons `trial_search_incomplete` and
`trial_search_refused` (`verify/phase_report.py`); the registry by `scripts/registry_builtin.py --write`
(`registry/builtin/phase.json`); and `tests/f5/test_stab1_coverage.py` with the seams and the face doubles.
Work order 2 (F5 end to end, cost count, census script, F0 re-pin, manifest) is NOT yours.

## Read (by section; `grep -n '^#'` first)

- `docs/adr/0064-F5-phase-equilibrium.md` "## Amendment 5" (line 605 to the end of that amendment): Decisions 64-l,
  64-m, 64-n; "Exit test E-F5-12" (assertions STAB1.A0 to A18, tolerances above them); "Work orders" (line 829);
  "Findings for the orchestrator" (not yours to act on).
- `docs/derivations/STAB1-trial-coverage.md` §5 to §8 (coverage requirement; generator set incl. §6.4 the skip rule S;
  the claim, rules 1 to 5; the panel and its oracle) and §12 (the defaults now accepted).
- References: `docs/derivations/scripts/stab1_reference.json` (keys cited `[stab1: <key>]` in the ADR), generator
  `stab1_reference.py --check` (111 claims, PASS on this branch at ba5c69e7). Measurement scripts
  `stab1_f5_count.py`, `stab1_panel_probe.py` (measured at f7952f53, this base).
- ADR 0080 (pre-1.0 numerics policy) D2.1 (determinism) and D4.6.3 (a registered move) only.

## Facts established

- Defect STAB-1 (two sources): W/H, n = (0.1, 99.9) mol, 340 K, 101 325 Pa: v1 passes single L1 (`pass`, `local`,
  tm_min 0.5628); truth L1 + V at 339.99806 K.
- The accepted defaults: Q4 an all-refused candidate is `unsupported(trial_search_refused)`, claim `inconclusive`,
  never a pass; Q5 `inconclusive` makes a run UNVERIFIED (as `near_critical` in `verify/verdict.py` `grade`); Q6 the
  code's behaviour stands; Q7 skip rule S (not S0, S0x); Q8 cost band 15 %.
- Predicted cost on F5's case: S +1 490 evaluations (+10.2 %); F5's case had 0 of 560 capped/nonfinite/all-refused jobs
  (Q1), so no registered VERIFIED run is expected to turn UNVERIFIED. A non-zero count at a VERIFIED run is a STOP.
- VS1 (ADR 0081) is not on this base: STAB1.A10 is `blocked`; say so, do not build VS1.

## Acceptance (judged on this alone; a miss is a miss)

- STAB1.A0 to A9, A13 (a) to (c), A15 to A18 pass in `tests/f5/test_stab1_coverage.py` (plus seams it needs); A10
  reported `blocked`.
- `tests/f5`, `tests/x08`, `tests/test_t03_phase*` green except working pins that move: list each moved pin (test id,
  old, new, which named row of the amendment explains it) in `docs/STAB1_DECISIONS.md`. Do NOT re-pin them (WO2 does).
  A pin that moves outside the amendment's named rows is a STOP.
- `scripts/registry_builtin.py --check` (or the script's own check mode) PASS after `--write`; `stab1_reference.py
  --check` PASS; `scripts/corpus_identity.py --check` run once, its outcome and the differing rows listed (not re-pinned).
- ruff and mypy clean on touched files. No change to `F5-trials-v1`'s behaviour (it stays registered).

## Report

200-300 words: commits, the assertion table (pass/blocked per id), moved pins with their cause, the measured job-2
evaluation count on whatever case you ran, F0's outcome, any DECISION made, any STOP.
