# LINE07-W3-WO7: the Seider VCM case on the wheel, its replay (A18) and the ledger row

Build lane, `opus-engineer` (the registration's lane column says Sonnet; the orchestrator moved it to Opus because
the graded run crosses the wheel/checkout boundary and `observe` needs the in-process run object; DECISION
LINE07-W3-WO7-LANE). **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **36befca1**. Environment,
parallelism, `run.sh`, trailers exactly as `/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/LINE07-W3-WO3b.md`
paragraph 1 (read that paragraph only). No push. **Never use `git stash`.** Budget **100k context, strictly**: at 80k
commit what is complete, write where you stopped under `## W3-WO7` in `docs/W3_DECISIONS.md`, end. Do not read solve
traces, whole source files or whole logs (`grep -n`, `sed -n` ranges only).

**The task.** Registration `docs/derivations/W3-seider-vcm-registration.md` §14 row 7: read §7's A16 and A18 rows
(lines 283-311), §8 (313-327), §9 (329-336), §10 (338-345). Read `docs/W3_DECISIONS.md` `## W3-WO6c` and `## W3-WO6d`
DECISION lines only (follow them; do not reopen them).
1. **`scripts/slice_e2e.py --case w3-seider-vcm`**, a second entry of `CASES` (`slice_e2e.py:72`) in the form of
   `--case x08-decanter` (`x08_run`, `x08_problems`, `check_case_s1`, `run_case` at `slice_e2e.py:1066-1200`; the
   runner at 1712-1736): S-1 = the case's change set (`benchmarks/w3/changeset.json`, as `vcm_case.py` builds it)
   committed and solved under `default` on the **wheel**, graded; S-5 = the wheel's and the checkout's bundles replayed
   in both directions, bit-identical (as x08's S-5). `run_case` dispatches on the case instead of asserting x08.
2. **The grade of the wheel's run.** `vcm_grade.observe` takes the in-process `V2CompiledRun` (`vcm_grade.py:174`),
   which the CLI does not return. Default: a worker on the wheel tree (`Tree.worker`, `slice_e2e.py:278`; a
   `worker_w3grade` beside `worker_x08records` at :1478) that runs the solve through the public `api` entry with the
   spy of `tests/w3/test_seider_vcm.py` `_solve`/`_observe` (lines 87-120), loads `scripts/w3/vcm_grade.py` and
   `vcm_case.py` from the checkout by file path (they are not in the wheel; `vcm_grade` imports
   `openflowsheet.verify.stream_point` lazily or from the wheel, never from `src/`; the worker's
   `openflowsheet` path check at :290-300 must still pass), and returns the (a) checks, A13's rows, iterations, wall,
   notices and the bundle path. If you find a cleaner route (grading from the bundle's documents alone), log it as a
   DECISION with its alternative; do not move code into `src/` for it.
3. **A18 and the ledger.** A18 = S-5's verdict (`identical` only if both directions are bitwise equal, else
   `differs`). Then `vcm_grade.grade(checks, b_mismatch=rows, replay=<A18>)` and `vcm_grade.ledger_row(...)` written
   as one JSON line to `evidence/W3/<commit>/ledger.jsonl` (`<commit>` = the wheel's build commit, the head the run
   is made at; `bundle_sha256` = the wheel bundle's digest as the S-5 code computes it). S-1 passes iff the outcome is
   `verified` (the expectation W3-WO6d measured: (a) clean, A13 0 rows); any other outcome is a FAIL with the row
   printed, never re-graded. A `refused` keeps its reason code (§8).
4. **Tests.** `tests/test_sl19_slice_e2e.py`: `--case w3-seider-vcm` parses; a unit test of the A18 mapping (both
   directions equal -> `identical`, one differs -> `differs`) on synthetic inputs. `tests/w3/test_seider_vcm.py`
   keeps `A18_DOUBLE` (a wheel build inside pytest is out of scope); update its module docstring so A18 names the
   script run and the ledger file instead of `not_yet_built(W3-WO7)`. `A18_NOT_BUILT` stays in the grader.

**Facts.** At 36befca1 the in-process public-route run converges VERIFIED in 1 attempt, 2 iterations, solve about
28 s; (a) clean; A13 160 cells, 0 rows; A17's control `failed`. The x08 case's `--case` run (both trees, wheel
build included) is the model for wall time; budget §8: 300 s for the solve alone.

**Acceptance (judged on this alone):** `run.sh w3-wo7-e2e python scripts/slice_e2e.py --case w3-seider-vcm` prints
`SUMMARY slice_e2e w3-seider-vcm PASS 2/2`; the ledger row committed at `evidence/W3/<commit>/ledger.jsonl` with
`outcome: verified`, `replay: identical`, `a_failed: []`, `b_mismatch: []`, iterations and wall quoted;
`--case x08-decanter` still `PASS 2/2`; `tests/test_sl19_slice_e2e.py` and `tests/w3/` pass; suites at 36befca1's
counts plus the new tests (f5 689/1s/13x; f6+w3+f1 1072/2x; x09+x08 160; surface 2555/28s); F0 PASS 9/9;
`COMPILER_SHA256_PIN` unchanged at 4c026e7a; `registry_builtin`, `coverage_matrix`, `doc_pages` `--check` clean;
whole-tree `ruff check .` and `ruff format --check .` (DECISION LINE07-PUSH-LINT-1); codehealth
`diff --base 36befca1` (no touched file's debt rises without a DECISION naming it). Commit named paths only; the ledger
file is evidence (commit it; it is small JSON). DECISIONs in `docs/W3_DECISIONS.md` under `## W3-WO7`.

**Report (200-300 words):** head and commits; the SUMMARY line; the ledger row in full; S-5's two directions; the
worker route chosen; wall times (solve, whole run); test counts; codehealth; findings; what close-out needs.
