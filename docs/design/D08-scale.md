# D08-SCALE: long columns, the failing start and the cost of an iteration

Design lane (`architect`), 2026-12-22, brief `docs/briefs/LINE07-D08-SCALE.md`, code base ab7760b0f. For 0.8.
The case is E-F6-15's: `scripts/f6_scaling.py`, an adiabatic absorber of N flash stages, ten components, `cubic.pr-v1`,
every rising vapour a declared tear hinted with the gas feed (`docs/F6_DECISIONS.md`, F6-WO8b and F6-WO8c).

## 1. Problem, scope, answer

(a) An iteration at N = 70 costs 20 s, nearly all in interpreted Peng-Robinson (PR) calls. (b) N = 100 ends in STAGNATION.

- (b) is the **start**, not the globalization. One more pass of the existing start propagation cures N = 100 and 200.
- (a) is **one-point calls**. The trial jobs of a stability test are independent but run one after another. Running them in
  lockstep, one batched call per round, changes no bit and divides the whole run by 3. The compiled PR kernel then gives
  another factor 3.8.
- Three work orders: WO-A (start), WO-B (lockstep), WO-C (kernel). Then stop (§7).

Out of scope: the PH flash algorithm, a rate-based stage, threads, a native phase controller, any tolerance or trial set.

## 2. Evidence

**Established** means measured here. Prototypes are monkeypatches outside `src/`, in `~/.cache/line07/d08scale/` (not
committed): the pilot/K1P kernel through ctypes, the lockstep driver, the second start pass. One core, thread pins 1, CPU
time, busy host, single runs; F6-WO8b's repeats differ by about 15 %, so read ratios, not digits.

### 2.1 Where the time goes (N = 10, CPU s)

| variant | start | Newton (4 it.) | per iteration | closure at convergence | certificate | whole run | PR calls |
|---|---|---|---|---|---|---|---|
| today | 20.5 | 12.0 | 3.0 | 17.2 | 22.3 (`series.json`) | about 73 | 26 593 |
| lockstep (WO-B, solver trials only) | 5.6 | 3.4 | 0.86 | 4.7 | 9.0 | 24.1 | 6 552 |
| kernel only (WO-C alone) | 2.1 | 1.2 | 0.31 | 1.8 | 2.3 | 8.5 | 26 593 |
| both | 1.4 | 0.87 | 0.22 | 1.3 | 1.7 | 6.3 | 6 551 |

- Without the certificate, PR is 90 % (45.9 of 50.8 s) and the stability tests 87 %. In Newton the tests are 84 %.
- **The criterion's quantity, the iteration, is one sixth of the run.** Start, closure and certificate each cost more than
  Newton, by the same mechanism. A remedy that touches the residual only misses most of the wait.
- The count 26 593 was taken under the kernel; without the certificate the interpreted run makes 18 386 calls, 12 more
  than the kernel's.
- A test makes 88 one-point calls: 13 jobs of about 7 evaluations each. The longest job sets the number of rounds, 7.3.
- PR `evaluate` at C = 10, ms per call: batch 1: 2.48, 13: 2.81, 130: 4.9, 1300: 34.6. Kernel: 0.095, 0.122, 0.41, 5.2.
- Batch equals single **bitwise**: 2135 of 2135 points, every field, batches 2 to 64 (this host only).

### 2.2 Lockstep is a no-op

- Column, N = 10: x bitwise equal (`cd03f1cdefd0`, the value in `series.json`), all 203 trial reports equal.
- W3's VCM flowsheet (`benchmarks/w3/revision.json`; 302 tests, 65 with a witness): x, every trial report and the
  certificate document bitwise equal; PR calls 6927 -> 3181, CPU 19.4 -> 10.8 s.

This is the new evidence against the earlier rejection of batching (`docs/derivations/PERF-P2-design.md`: "batches of 2 to
6, at most about 3 x"). That estimate was made on F5's two-component search. The number of jobs grows with the components.

### 2.3 The screen's tests

ADR 0064 D5 follows a tracked minimum cheaply. A drum with vapour and liquid has **no** third minimum to track, so its slot
is `indicator_untracked` and every screened trial runs the full search, in every drum. None found a witness: 0 of 40 at
N = 10, 0 of 2200 at N = 100. Soundness never needs them: the closure searches in full at the converged state.

### 2.4 Mechanism of (b)

**Established.**
1. The start gives every stage *fresh* gas feed. That gas is below EDC saturation, so each stage strips 0.7 mol/s of EDC and
   the liquid thins linearly: 99.6 mol/s of EDC at stage 1, 28.7 at stage 100. At the solution it stays near 102 (N = 70).
2. The absorption factor of vinyl chloride (VC), A = liquid out / vapour out per stage, therefore falls from 1.23 at the top
   to 0.34 at the bottom. At the N = 70 solution it is 0.94 to 1.36. A > 1 above and A < 1 below traps VC in between.
3. The first Newton direction grows with N. For VC it is at most 5.5 mol/s at N = 70 and 82 mol/s at
   N = 100; in the liquid of stage 85 it is -40 mol/s, where x = 2.3. The full step takes 321 component flows below zero.
4. K03 §5.3 cuts the whole step at the first bound: alpha 0.058, by `l85@mixed~n[VC]`. The next steps start at alpha_max
   0.0017 to 0.00016, always bound by VC, and Armijo halves each three more times. Hence 23 evaluations and STAGNATION.
5. The onset is gradual: N = 70: 6 iterations, all full steps. N = 80: 7. N = 90: 12, first alpha_max 0.36, then 0.015.
   N = 100: fails.
6. A nearly dry start is not enough. Six to ten stages with 6 to 12 mol/s of EDC, down to 0.19 mol/s of liquid at the
   bottom, converge in 3 full steps. It takes a wrong A over many stages.
7. **Intervention.** Repeat the start once with each tear set to the vapour that the first pass computed and discarded:

| N | passes | liquid at the bottom, x0 | iterations / evaluations | outcome |
|---|---|---|---|---|
| 100 | 1 (today) | thins to about 30 % | 6 / 23 | STAGNATION |
| 100 | 2 | 112.3 mol/s | 6 / 9 | CONVERGED, VERIFIED |
| 100 | 3 | 112.3 mol/s | 7 / 13 | CONVERGED |
| 200 | 2 | 70.3 mol/s | 5 / 6 | CONVERGED, full steps |

**Refuted.** Globalization: clipping each component at 90 % of its own distance to the bound, with no uniform cut, ends
LINE_SEARCH_FAILED after one step (merit 6.55, alpha 0.004). A better cut does not repair this direction.

**Assumed.** That N = 263 (BOUND_BLOCKED) fails for the same reason: its hinted start dries out near stage 140. Not run.
The interpreted PR was not run at N = 100 with two passes; the kernel reproduced today's failure there (6 iterations, 22
screens, same rows), so the same is expected.

## 3. Constraints and invariants

- A run that converges today keeps every bit of x and of its certificate under WO-A and WO-B (ADR 0080 D2.1, D2.10).
- WO-C may move x in the last digits. Measured at N = 10: at most 3.3e-14 relative outside the zero duties, every trial end,
  iteration count and result equal. ADR 0080 D6.2 and D6.3 judge it.
- `phase/trials.py`, `phase/multiphase.py`, `phase/reuse.py` and `methods/cubic_pr.py` are in `COMPILER_MODULES`. WO-B moves
  `compiler_sha256` and `model_version`: a registered provenance move (D2.11, D7.12), not a numeric one.
- The verifier keeps its own search and imports nothing from `phase/` (`verify/tpd_search.py`).
- No trial set, tolerance, order of ties or record text changes. ADR 0064 D5 and ADR 0005 D3 stand.

## 4. Decisions

- **D08S-1: a second start after a failure, not a better first start.** Always sweeping would move every hinted flowsheet
  and saves a short column one iteration of three, for a second pass that costs more than that. After a failure there is nothing to
  preserve. Price: the failed attempt (22 evaluations at N = 100).
- **D08S-2: exactly one extra pass.** Two are no better at N = 100. The pass is direct substitution and moves news one stage
  at a time; it is meant to correct the local flows, not to converge the tears.
- **D08S-3: batch the jobs of one test, not the stages.** The start is sequential over stages, so batching over stages helps
  only the screen and the closure, and needs every drum's flash as a resumable task. After WO-C a batch of 13 costs
  0.12 ms, so nothing is left to win.
- **D08S-4: one arithmetic, two drivers.** The minimization becomes a generator that yields the amounts it wants evaluated.
  A method that does not declare batch independence is driven job by job, in today's order.
- **D08S-5: WO-B before WO-C.** It needs no build chain, serves every vectorized method, and still gives 1.35 x under the
  kernel. It is the caller that the parked batch interface was waiting for.

Rejected:

| Option | Why |
|---|---|
| Drop or thin the screen's full searches | Largest effect on the criterion (iteration -84 % today), small on the run: -14 % today, about -6 % after WO-B, -8 % after WO-C. It moves the path wherever a third phase would have been seen, and amends ADR 0064 D5 |
| Screen only trials that the merit accepts | Not a no-op: a trial refused by both changes from a phase wall to `armijo`, which feeds the wall patience and the restart choice |
| Coarse column first | Needs to know that the flowsheet is a uniform cascade; a general flowsheet is not |
| Homotopy | Exists on the legacy EO region only (`orchestrator/region.py`); wiring it into the compiled route costs more than one start pass |
| A scaled or different merit | The step is cut by the bound before the merit is read (§2.4, 4) |
| Tuning the hint in the benchmark | Hides the failure. A user's hint will be as crude |

## 5. Design

### 5.1 WO-A: the re-propagated start

In `run_v2_compiled`, after the first solve:

```
RETRY = {"STAGNATION", "LINE_SEARCH_FAILED", "BOUND_BLOCKED", "BUDGET_EXHAUSTED"}
first, discarded = attempt(problem, given=None)              # today's start, reactivate, solve
if first.outcome in RETRY and discarded:
    problem2 = V2Problem(compile on material.fresh(), ...)   # nothing survives from the failed solve
    second = attempt(problem2, given=discarded)              # _start with the tears' states given
    if second.converged: use (problem2, its model, its compiled, merged(first, second))
```

- `discarded`: tear connection -> `(n..., h, P)`, the outlet state that `_start_unit` computes and drops today
  (`v2_compiled_run.py:1724`). Collecting it changes no number.
- `_start(problem, given)`: with `given`, a tear's state is `given[c]` as it stands (no TP point, a dormant state included).
  A tear without an entry keeps its hint. Everything else, and the order of units, is today's.
- If the second start vector equals the first bitwise, skip the second solve.
- The second start or solve refused or failed in any way: **report the first result, byte for byte as today.**
- `merged`: the second result, with `attempts` = the first's followed by the second's renumbered from `len(first.attempts)`,
  the second's first record with `opening_source = "initializer_repropagated"`, `nearest.attempt` shifted equally, and
  counters and `flags` summed by field. `phase/contract.py` is unchanged; each solve has its own attempt budget.
- Problem, model, compiled units and provider switch together. Every later read in `run_v2_compiled` uses the chosen set.
- Put the trigger and `merged` in a new module `application/v2_repropagation.py`; `v2_compiled_run.py` is large already.
- `scripts/f6_scaling.py` must sum accepted iterations over **all** solves of a run. It keeps the last solve only, which would
  divide both solves' time by the second's iterations. The definition stays F6-WO8b-2's.
- Append a dated note to `docs/derivations/W3-cycle-start.md`, W4-D1: a hint sets the first start only.

### 5.2 WO-B: lockstep trial jobs

1. `CubicPR.batch_exact: Final = True`: batch N equals N single calls bitwise.
2. `ExactEvaluate.prefetch(phase, t, p, amounts)` (`phase/reuse.py`): for the distinct amounts whose one-point key is not
   stored, one `evaluate` at batch B with T and P repeated; each point stored under its **one-point key** as a frozen,
   C-contiguous copy of the shape a single call returns. It does nothing without `batch_exact` or for fewer than two missing
   points. If the batched call raises, it stores nothing, and the single calls raise as today.
3. `phase/trials.py`: the body of `_minimise` becomes a generator, `w -> yield -> ModelPoint`, every expression unchanged.
   `_minimise` stays as its driver for `indicators.track` and `flash.py`. `_run_job` becomes a generator likewise.
4. Driver, per round: collect the pending amounts in job order; `prefetch` them; then each job in job order makes its ordinary
   one-point `evaluate` (now a hit) and advances. `reverse` reverses the job order.
5. Job 2 (`ideal_vapour`) joins the same lockstep speculatively. Its result is used only where today's two conditions hold
   (at least two roots, no witness retained); otherwise it is dropped and the model listed in `skipped`, as today.
6. Exceptions are kept per job. When all jobs have ended, the first in job order is raised; a dropped job 2's is discarded.
7. Without a store or without `batch_exact`: each job runs to its end in today's order, job 2 after them, no speculation. So
   `exact_reuse_disabled()` and every delegating method keep today's call sequence.
8. `verify/tpd_search.py`: the same change inside that module, with its own driver, calling `face.evaluate` at batch B when
   `getattr(face, "batch_exact", False)`. Per-job evaluation counts and caps are unchanged. At N = 10 this search is 1513 of
   the 6552 remaining calls, 3.9 s.
9. Separate commit: `multiphase._slot_states` prefetches the slots' amounts when they share a model. Estimate: about 1000
   calls fewer at N = 10. Keep it only if it removes at least 500.

### 5.3 WO-C: the compiled PR kernel

As ADR 0079 (D1 to D3, D5, D6) with ADR 0080 D6. Start from `wp/K0` (f9d1396e1, green on four legs) and
`pilot/K1P:native/src/pr_evaluate.cpp`. Missing in the pilot against today's `cubic_pr.py`: `branch` (the density branch; a
lone root above (1 - B)/3 is branch 2) and the rule that the ideal-mixing entropy adds 0 to column j at n_j = +0.0. The
prototype did both in Python; they belong in the kernel. `batch_exact` holds by construction.

K1P's obstacle, Rachford-Rice at its 500-pass cap, did not appear here: evaluation counts agree within 12 of 18 386. K1P's
other finding is open: `test_f_b1_the_logged_reproducer_ends_on_the_carrier` ends differently under the kernel.

## 6. Work orders and gates

A gate that misses is recorded as a miss. CPU time on TR09, thread pins 1, before and after in one session. WO-A and WO-B are
independent; WO-C follows WO-B.

### WO-A, the re-propagated start (Opus)

Files: `application/v2_compiled_run.py`, `application/v2_repropagation.py` (new), `scripts/f6_scaling.py`,
`tests/f6/test_repropagated_start.py` (new), `docs/derivations/W3-cycle-start.md`.

| Gate | Criterion |
|---|---|
| A1 (CI) | 6 stages, EDC feed 6.0 mol/s, `max_iterations_per_attempt = 2`: CONVERGED in 2, records BUDGET_EXHAUSTED then CONVERGED, the second opened `initializer_repropagated` (the prototype confirms both outcomes) |
| A2 (CI) | The same with a limit of 1: both fail; outcome, message, x bytes and records are today's |
| A3 | N = 100: CONVERGED, VERIFIED; second solve at most 8 iterations and 12 evaluations (prototype 6 and 9) |
| A4 | N = 10, 20, 40, 70: `x_sha256` as in `benchmarks/f6/scaling/series.json`; `tests/f6/test_cycle_start.py` and `tests/w3/` unchanged; F0 passes |
| A5 | E-F6-15 rerun: iteration slope at most 1.3. **Predicted 1.23**, thin: 32 evaluations over 12 iterations at N = 100, from the slope 1.01 over N = 10 to 70 |

### WO-B, lockstep trial jobs (Opus)

Files: `phase/trials.py`, `phase/reuse.py`, `phase/multiphase.py`, `methods/cubic_pr.py`, `verify/tpd_search.py`, tests, the
pins that carry `compiler_sha256`, and the PERF cost counters.

| Gate | Criterion |
|---|---|
| B1 (CI, four legs) | At least 2000 points, C = 2 and 10, batches 2, 5, 7, 13, 14, 64: every field bitwise equal to single calls |
| B2 | N = 10, 20, 40: `x_sha256` as in `series.json`. VCM: x, the ordered trial reports and the certificate bitwise equal to the parent commit, but for the provenance hashes of §3 |
| B3 (CI) | Lockstep against job-by-job driving, on states with a witness, with a refused job and with job 2 skipped: equal `TrialRun` |
| B4 | N = 10 with certificate: at most 5300 PR calls (today 26 593) |
| B5 | N = 10: per iteration at most 0.35 of the parent (prototype 0.29); start + solve + certificate at most 0.36 (prototype 0.33) |

If B1 fails on a leg: STOP and report. Default until ruled: `batch_exact` is false on that platform; results are unchanged.

### WO-C, the compiled PR kernel (Opus; blocked on the user's card for ADR 0079)

Files: `native/` from `wp/K0` and `pilot/K1P`, `kernels.py`, `methods/cubic_pr.py`, CI and release as ADR 0079 lists.

| Gate | Criterion |
|---|---|
| C1 | ADR 0080 D6.2 (2^-40 per field, discrete results equal) and D6.3 (determinism) on every leg |
| C2 | N = 10 with certificate: at most 8 s CPU, at most 0.30 s per iteration (prototype 6.3 and 0.22) |
| C3 | N = 100 with WO-A: VERIFIED, at most 160 s CPU for the run. Prototype: 82 s with two passes from the outset; the failed first attempt adds about 45 s |
| C4 | N = 10: all trial ends and iteration counts equal to the interpreted path; x within 2^-40 relative, duties within their row tolerance |
| C5 | `test_f_b1_...` explained by the design lane before the kernel becomes the default |

## 7. Where returns diminish

After WO-A to WO-C an N = 10 run is 6.3 s, of which PR is 0.76 s (12 %). The rest is interpreted trial and flash code spread
over small numpy calls. A faster kernel, threads or batching over stages would act on that 12 % only. The next lever would be
fewer tests per PH flash (81 tests for 21 openings in the start) or a native trial minimization (ADR 0079 K3b). **Stop here**
unless a user's case is still too slow; then profile that case first.

## 8. Risks and open questions

| # | Question | Kind | Default |
|---|---|---|---|
| O-1 | Accept ADR 0079 so that WO-C can start? | the user's preference (card) | Do WO-A and WO-B; WO-C waits |
| O-2 | Give up on the first start sooner, when its first alpha_max is below 0.1? Saves about 21 evaluations at N = 100, but may move a run that converges today | fact: the first alpha_max of every hinted revision in the repository | No early exit. Take it up if A5 misses |
| O-3 | Does one pass help cycles other than cascades? | fact: the first other hinted flowsheet that fails | Keep it: it runs only after a failure and is used only if it converges |
| O-4 | Retry after ACTIVE_SET_CYCLING or ATTEMPTS_EXHAUSTED too? | fact: a case | No: those are phase decisions |
| O-5 | Does N = 263 converge with two passes? | fact: one run after WO-C | Not a gate; record it |
| O-6 | Memory of the exact store: about 22 000 points at N = 10, kept for the provider's lifetime as today | fact: peak memory at N = 100 in WO-B | Record it; no eviction |
