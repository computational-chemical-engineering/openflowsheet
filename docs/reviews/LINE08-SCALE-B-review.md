# LINE08-SCALE-B: independent review of the lockstep trials

Reviewer, 2026-12-27, brief `docs/briefs/LINE08-SCALE-B-REVIEW.md`, at 700443e43 against main 0066c7f9a. Faults were put into scratch copies only
(`~/.cache/line07/scaleb-rev/`). All runs are on TR09, one thread: Threadripper 2950X, AVX2, no AVX-512, numpy 2.2.4.

**Verdict.** The code is sound: no must-fix. I found no input on which a trial, a record, a count or an exception differs from main's. Three should-fix:
two gaps in the tests, and a registered rule (R-1423) that names the wrong switch. B1 has run on this one machine only; the four CI legs must be green before the merge.

## Must fix

None.

## Should fix

**S1. No test drives two phase models with different numbers (`tests/f5/test_lockstep.py:114` and `_exclusive`).**
B1 checks `face.phase_models[0]` alone. The one face with two models, `_exclusive`, answers both with FLUID's numbers. *Smallest case:* a face with models `FLUID` and `FLUID2`
of different acentric factors. Two planted faults passed all 94 tests of the battery below: the verifier's round evaluates every job on the first job's model (`tpd_search.py`,
`_together`, `asking`), and the solver's `prefetch` evaluates the first model and stores the answer under each model's key. The second is a wrong ln φ in the exact store.
Today's code is right (two-model cases of the fuzz below), and `CubicPR`, the one declaring class, has one model; the next declaring class may have two.
*Repair:* B1 loops over `face.phase_models`; one B3 case with a second model of other parameters, `single` for the solver and `split` for the verifier (which searches FLUID alone on
a `single` face). *Tried:* both cases pass at the head and each fault fails two of them (`m/tests/f5/test_rev_extra.py` in the scratch folder).

**S2. No test holds that a job 2 nobody asks for raises nothing (`phase/lockstep.py:101-105`).**
The docstring and SCALE-B-3 promise it. *Smallest case:* `UNSTABLE` of `test_lockstep.py` and a face that raises at W = exp(d) only: main skips job 2 and returns. With the fallback planted as
"run every job now" the flash raises `ArithmeticError`, and all 94 tests pass. Today's code is right. *Repair:* that case as a test, with `skip=False` as its control. *Tried,* same file: it passes at the head and catches the fault.

**S3. R-1423 and SCALE-B2-1 name the operating system as the switch; the property belongs to the processor and the numpy build (`docs/decision-register.md`, `docs/PERF_DECISIONS.md:1298`).**
numpy chooses its loops at run time by the processor's features. If B1 ever fails on a leg, it fails on the processor that leg drew that day (`PERF_DECISIONS.md:1096` records both SkylakeX and Haswell
runners), and `platform.system() != "Windows"` would leave the same processor wrong elsewhere. *Repair, text:* "if B1 fails, `batch_exact` is False everywhere until the operation is named;
then it is decided by that operation, not by the platform". Also say that a green B1 proves the processor it ran on.

## Notes

- **N1. A batch path that always fails is silent, but two tests notice it.** Planted: the solver's lockstep raises after each first round: only `test_perf2_ab.py::test_perf2_a_b_and_exact_counts_on_f5` fails (139 calls).
  The same in the verifier: only `test_vs1_tpd_search.py::test_the_drum_point_runs_twelve_jobs` fails, which counts minimisations for another reason. `test_lockstep.py` asks only for `max(sizes) > 1` and passes both.
  A line in each of the two tests saying that it guards this would keep them from being relaxed.
- **N2. B1 covers less than the log says at small batches.** The log has "1540 points each". Batches of 1, 2, 5 and 7 cover 385 or 386 of the 1540, and a batch of 7 meets two of the seven edge kinds (a zero and a negative zero). Batches of 13, 14 and 64 cover 1534 to 1540 and all kinds.
- **N3. B3 compares the two new drivers with each other, not with main.** A fault in what they share (`_distinct`, `_Ledger`, `_minimisation`) is left to older pins and to the scripts outside the repository. The fuzz below closes this for this head.
- **N4. "All coverage-matrix cases (131 rows)"** is 128 rows, two for each of 64 cases, and the three columns. 17 of the 64 cases call the PR face; the other 47 do not reach a lockstep driver.
- **N5. The case `x13pfr` ends `LINE_SEARCH_FAILED`, certificate `FAILED`, in both trees.** It is a good identity case (444 tests), but the log should say so. The converged reactors are in the coverage matrix.
- **N6. The timings were taken at a load of 8 to 9.5 on 16 cores.** Parent and head ran in turn, and the ratios agree with the call counts.
- **N7. Solver and verifier now share `PhaseModelValues.point` and the declaration `batch_exact`.** See answer 4.
- **N8. A speculative job 2 can emit a numpy `RuntimeWarning` that main did not.** By reading, not measured. As an error it is caught by the fallback, so it moves no result.

## The seven questions

1. **One arithmetic: yes.** Read step by step: caps, order, last point, refusal, merge, records and counts are the old code's. In the verifier the cap now ends the loop before the yield, where `_BudgetError` was raised before the call: the same last point and count.
   *Fuzz, main's source against the head's:* 420 random planes (C = 2, 3, 5, 8; one and two models, `single` and `split`; refusing, raising and NaN-Hessian faces; exclusions; given starts; both trial sets; reverse, skip, retain and root rule on and off; random caps of 1 to 11 evaluations),
   each through `run_trial_set` with and without the store and through `tpd_search`: **0 of 1260 outcomes differ**, by `repr`, exceptions and messages included (63 `ArithmeticError`, 6 `FlashError`, 3 `LinAlgError`; 200 refused ends; 198 searches with merged jobs).
2. **`batch_exact`: for a reason, but the reason is numpy's code, not its contract.** `_dot` adds components in a fixed order; +, −, ×, ÷, √, comparisons and the three-element sort are exact or order-free. What is left is `log`, `power`, `arccos`, `cbrt` and `cos`. In the source of numpy 2.2.4
   (`loops_exponent_log`, `loops_umath_fp`, `loops_trigonometric`) each runs one routine over the whole loop at any length: Intel's vector routine with a masked rest on Linux with AVX-512, the C library's scalar function elsewhere, `cos` always the latter. There is no vector body with a scalar rest.
   Memory layout is equal too: the strides of all fields of `point(k)` are a single call's (C = 2, 3, 10). With AVX, AVX2 and FMA switched off here, `test_lockstep.py` passes and 420 fuzz outcomes equal the AVX2 ones.
   *Not decided:* AVX-512, ARM, macOS and Windows are read, not run; whether Microsoft's compiler vectorises a scalar loop I could not see. B1 would catch it on the processor it runs on: it compares bits over thousands of points.
   *A user whose numpy or processor differs* gets differently rounded numbers, never a wrong one: each stored answer is still one consistent evaluation (value and derivatives from one call). What would be lost is that a result does not depend on what was asked before. `numpy==2.2.4` is pinned in `pyproject.toml`.
3. **Speculation: no result, record or count moves.** Job 2's end is read only under main's two conditions; its points stay in the store under their exact keys (26 605 -> 26 995 points evaluated at N = 10). A fault of ours in the batch path is hidden from the caller; see N1.
4. **Independence: it imports nothing of `phase/`** (`tpd_search.py` imports `methods/phase_model.py` and `verify/confined_exclusive.py`, which imports numpy alone). New in common is `point`: a wrong column there would mislead both sides alike, where before each made one-point calls. B1 and the prefetch test pin it. I would leave it so.
5. **The merge: nothing of main is missing.** `omits` acts before the jobs, `barred` and `excluded` are in `_job`, the scalar tests are jobs of one evaluation, X13 keeps the bare face (618 calls before and after). The repair of `_job` is complete: `face` is used there for `barred` and in `_end_class`. No caller of `_run_job`, `_held_points` or `_BudgetError` is left in `src`, `tests`, `scripts` or `benchmarks`.
6. **Planted faults,** each against 94 tests (`test_lockstep`, `test_exact_reuse`, `test_vs1_tpd_search`, `test_confined_exclusive_verifier`, `test_stability_cgt1`, and PERF-2's exact counts on F5):

| Fault | Caught by |
|---|---|
| `prefetch` stores another point's column | 17 tests, B3 first |
| Prefetched under a neighbour's key (one ulp) | `test_prefetch_stores_the_one_point_answers`, PERF-2's count |
| Solver's or verifier's batch path dies after round 1 | one test each (N1) |
| Verifier: every job on the first model | **nothing** (S1) |
| Solver: first model's answer stored under each model | **nothing** (S1) |
| The fallback runs a job 2 nobody asked for | **nothing** (S2) |
| Verifier's cap one evaluation too late | `test_e_vs1_6_8_caps` |
| `prefetch` does nothing | 12 tests |

7. **The pins and the claim: yes.** The forced hashes are main's files' own (8 of 8 recomputed). At 7a93f8dff, with the old pins: forced, 63 passed and the registry check is clean; not forced, 5 fail and the registry check fails. I ran `cmp.py` again on the stored dumps: `model_version` is the only path that differs, and with the hashes forced nothing differs.
   The timing table, the call counts and the three `x_sha256` of `series.json` follow from the stored files. The copy that was measured is the head's `src`.

## What was checked

Of about 70 statements in the two parts of the log I checked about 45; N2, N4 and N5 are the corrections. Not checked: the census numbers of SCALE-B-4; the 554 calls of SCALE-B-5; `_least_trial`, `_scalar_tests` and `entering.py` in the merge table beyond the equal dumps; the health figures (read in the author's log only); x 297dbed2.
Could not decide: B1 on the other CI legs. Not examined: the wide run (under way), F0, and the design's estimates.
