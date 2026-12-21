# Work order W3-RV2: the second W3 review's M1, S1, S2 (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
code-health rule and the pre-push lint rule apply). Report 200-300 words. Context cap about 150k.

## Task

The second W3 review (`docs/reviews/W3-review-2.md` on main, c56c7c51) found one must-fix and two should-fixes on
`wp/W3` at 484c0374. Work in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (branch wp/W3, clean at
484c0374). Commit named paths only, one commit per item; log DECISIONs under a new heading
`## W3-RV2 (...; Opus; brief docs/briefs/LINE07-W3-RV2.md), 2026-12-19` at the end of `docs/W3_DECISIONS.md`. Do not push.

**M1 (test only, no change to the grading).** ADR 0065 Amendment 9-5 (`docs/adr/0065-F6-unit-model-framework.md`
887-889) says a check (7) miss (`bounds_and_domain.<unit>.outlet_amounts`) grades the run UNVERIFIED; the code grades
it FAILED (`verify/v2_certificate.py:1500` `outlet_checks`, called at `:1597`; `bounds_and_domain` is in
`FAILING_CATEGORIES`, `verify/__init__.py:73-80`; `verify/verdict.py:233`). Orchestrator DECISION LINE07-W3-RV2-M1
(main `docs/LINE07_DECISIONS.md`): keep FAILED (the turbine's `bounds_and_domain` rows are the precedent), an erratum
to 9-5 goes on the W3 card. Your part: one test that forces a check (7) miss on a reacting unit of a CONVERGED run and
asserts the run grade FAILED with `false_success_detected`, and that the row id is
`bounds_and_domain.<unit>.outlet_amounts` with value = max(0, −min outlet amount). Look at
`tests/w3/test_w3s1_certificate.py` (lines 218, 270 read this row) and
`tests/w3/test_seider_vcm.py::test_the_checks_say_no_on_a_perturbed_run` (line 405) for the perturbation pattern.
The test must fail if `bounds_and_domain` is removed from `FAILING_CATEGORIES` (run that mutation once, revert, log it).
Do not touch `src/`. If no CONVERGED reacting run can produce a negative outlet amount without editing `src/`,
STOP and report why.

**S1.** Q-S2-2's premise (no dew edge with C_active > 1 in the case) is measured only in `scripts/w3/q7_probe.py:203,227`.
Add one assertion to `tests/w3/test_seider_vcm.py` (on the `public_case` fixture, no new solve) that the case's βP
points are exactly beta_11 (β* 1, C_active 1), beta_12 (β* 0, C_active 2), beta_14 (1, 1), beta_15 (0, 1). Take the
reading from the probe's code path; if the result object does not expose it, STOP that item and report what it does expose.

**S2 (docs only).** `phase/contract.py` adds +28.5 code-health debt on wp/W3 with no logged DECISION; and DECISION
W3-WO3b-2 (`docs/W3_DECISIONS.md` ~1902-1906) names a paydown into `application/v2_start.py`, which does not exist.
Log one DECISION W3-RV2-S2 stating contract.py's debt (measure: `codehealth diff --base a4c82ef6 --head <your head>`,
per file), its cause from the commits that added it (`git log a4c82ef6..484c0374 -- src/openflowsheet/phase/contract.py`),
and the paydown as a CH07 candidate; correct W3-WO3b-2's pointer by an appended note (append-only log, do not edit the old entry).

## Acceptance (the orchestrator judges on this alone)

1. The M1 test passes; the mutation makes it fail (logged); `src/` unchanged (`git diff 484c0374 --stat -- src` empty).
2. The S1 assertion passes on the existing fixture.
3. `tests/w3` and `tests/f6` with thread pins (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`,
   `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`): pass counts = 484c0374's plus the new
   tests, 0 failed. Write the log to a file, quote the summary line.
4. Whole-tree `ruff check .` and `ruff format --check .` clean; `mypy` on the touched test files clean.
5. F0 untouched (no `src/` change); W3_DECISIONS entry with commits.
