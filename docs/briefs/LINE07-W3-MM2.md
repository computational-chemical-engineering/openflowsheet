# LINE07-W3-MM2: finish the main-into-wp/W3 merge (diagnose STAB1 A2, mypy, f6, log the resolutions)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Budget about 150k context; at the cap commit what is complete,
write where you stopped in `docs/W3_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200
to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary;
**run each long suite in the foreground of one command with a timeout, not as a background job you wait on** (the
previous engineer was stopped while waiting on background jobs).

## Where and what happened

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **5597418b**: the merge of main
9561e431 into wp/W3 (old head 0f52eaac). The previous engineer (W3-MM, brief `docs/briefs/LINE07-W3-MM.md`, read it:
its task, STOP rule and acceptance still hold) resolved the conflicts but was stopped before reporting; the orchestrator
committed the resolution unjudged. Its measurements at the merge (logs under
`/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/f8a149e5-f9f5-4897-b13e-4bdd23df629d/scratchpad/{m1,mref}/` and
`~/.cache/line07/w3mm-*.log`): F0 PASS; tests/w3 130 passed 1 xfailed; tests/f5 687 passed **1 failed**; mypy 3 errors;
tests/f6 not completed; no DECISION W3-MM entries written.

## Task

1. **Log the resolutions.** `git show --remerge-diff 5597418b` (or `git diff 0f52eaac 5597418b` and `git diff 9561e431
   5597418b` per conflicted file) shows what was chosen. For each non-trivial resolution in `src/` write DECISION
   W3-MM-<n> in `docs/W3_DECISIONS.md` (file, the two sides, what was kept, why). If a resolution looks wrong, fix it
   in a separate commit and say so.
2. **Diagnose `tests/f5/test_stab1_coverage.py::test_stab1_a2_stable_side_and_the_vanishing_state`** (passes on main
   9561e431, fails at 5597418b: `near_threshold` True where A2 asserts False; report shows `tm_min` about -1.1e-15,
   `lambda_min` 0.9975). Find which code path sets `near_threshold` at that state on the merged tree: suspect W3-R1-5's
   C > 1 near band (`phase/stability.py` around the old :399; `docs/derivations/W3-round1-rulings.md` §4 and §14.3
   D3-3) meeting STAB1's trial set and skip rule (ADR 0064 Amendment 5, `docs/derivations/STAB1-trial-coverage.md`;
   claim A2). Facts only: the line, the values, what each ruling says the result at this state must be.
   - If a resolution error causes it (one side's rule dropped in the merge), fix it, show A2 and W3's
     `tests/w3/test_row5_hr.py` near-threshold clauses both pass, and log it.
   - If both rulings are applied as written and still disagree at this state, **STOP**: do not change either rule or
     either test; report both rules' text, the state, the values, and the smallest example. That is a design-lane
     ruling.
3. **mypy:** fix the 3 errors (`benchmarks/perf/fixtures.py:71` two, `application/v2_compiled_run.py:553` one) without
   behaviour change; report the count against main's.
4. **Finish the runs** of the W3-MM brief's item 5 (tests/f6, tests/x08, the surface suites, F1 identity, e_f3_11,
   registry check, t07 fixtures check, F0, slice_e2e 8/8, ruff, mypy) at the final head; counts per suite.

## Acceptance (judged on this alone)

DECISION entries for the resolutions; A2 either fixed by a shown resolution error with both A2 and W3's near clauses
passing, or a STOP with the facts; mypy no worse than main; every item-4 command passes or each failure is shown
pre-existing on main or a carried strict xfail; F0 PASS.
