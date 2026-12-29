# TX-PROF: where the time of a run in time goes

At 7d8f36d59, SMM-TR09, one thread, CPU time, 2026-12-27. Scripts and raw numbers: `~/.cache/line07/txprof/`. Nothing in `src/` was changed.

**Cases.** TX-4 and TX-9B as `tests/tx/documents.py` builds them: one drum, two components, the *tests' own fluid*, written in Python. **PR5**: F7's drum on `cubic.pr-v1`, five components, 80 s (`tests/f7/cubic_drum.py`). `tests/tx` has no case with several vessels. Every run went through the route `dae-bdf` with a job's host in memory, so the job store and worker start are not in the numbers.

## 1. Totals (median of 3, s) and the split of the run (%)

| | TX-4 1e-6 | TX-4 1e-8 | TX-9B 1e-6 | TX-9B 1e-8 | PR5 1e-6 | PR5 1e-8 |
|---|---|---|---|---|---|---|
| run / certificate | 37.2 / 13.4 | 46.0 / 11.8 | 41.7 / 16.0 | 49.5 / 14.4 | 20.1 / 14.4 | 30.3 / 17.0 |
| accepted steps / solves | 335 / 377 | 609 / 667 | 384 / 433 | 669 / 732 | 104 / 115 | 177 / 189 |
| run per accepted step, ms | 111 | 76 | 108 | 74 | 193 | 171 |
| **regrouping (held solves)** | **75.5** | **65.8** | **73.2** | **64.1** | 19.1 | 14.6 |
| steps | 17.7 | 25.9 | 19.2 | 27.1 | **66.0** | **74.2** |
| opening | 0.4 | 0.3 | 0.9 | 0.7 | 4.1 | 2.8 |
| start steps | 2.3 | 3.0 | 2.1 | 2.7 | 1.0 | 0.8 |
| location of events | 1.4 | 1.1 | 1.9 | 1.3 | 9.0 | 6.8 |
| moving the openings (`anchor`) | 2.4 | 3.6 | 2.5 | 3.7 | 0.5 | 0.6 |
| error test and control; ledger; record and files | 0.2 | 0.4 | 0.2 | 0.4 | 0.2 | 0.2 |

The same run by activity (%); the rows do not overlap, and each has only its own code:

| | TX-9B 1e-6 | TX-9B 1e-8 | PR5 1e-6 | PR5 1e-8 | count, TX-9B 1e-6 / PR5 1e-6 |
|---|---|---|---|---|---|
| the method's `evaluate` | 60.5 | 58.1 | 85.4 | 85.5 | 127 110 of 0.21 ms / 8 758 of 2.0 ms |
| Python of the stability tests | 15.1 | 13.2 | 3.0 | 3.0 | 1 408 / 94 tests |
| Python of the flash | 10.1 | 9.0 | 1.0 | 0.8 | 32 / 6 flashes |
| Python of a point's solve | 6.7 | 8.8 | 5.2 | 5.1 | 2 020 / 562 solves |
| residual, Jacobian (assembly) | 3.1 | 4.5 | 2.0 | 2.2 | 1 326 and 476 / 347 and 132 |
| scaling, factorization, solve | 1.8 | 2.6 | 1.2 | 1.3 | 447 / 115 matrices |
| all else | 2.7 | 3.8 | 2.1 | 2.1 | |

**Certificate (%)**, TX-9B 1e-6 / PR5 1e-6: openings by the flash 77.9 / 81.0, rows 11.7 / 16.3, following the state 6.3 / 0.8, stability 3.7 / 1.8, other 0.4 / 0.1. Outside both: 1.1 to 1.3 s of binding.

**Trust.** The timers add 3 to 6 % on the TX cases and 1 to 2 % on PR5, and leave every byte of the trajectory equal. cProfile makes TX-9B 2.6 times slower, but agrees on the shares: regrouping 74 % (timers 73), `evaluate` 66 % (timers 61).

## 2. Why the events cost so much

TX-9B has five groups, and four held solves take three quarters of the run. In two of them the iterate is liquid with a vapour indicator iota just below 0. The contract's screen flags any iota < 0 and asks the kernel, a cold PH flash over the whole T box. The kernel answers "two phases", so the line search halves the step and asks again, until iota is within the kernel's own 1e-8:

`-2.3e-6, -1.2e-6, -5.8e-7, -2.9e-7, ... -1.8e-8` refused, `-9.1e-9` accepted: 9 flashes in one solve, 13 in the other.

Each takes 28 to 42 halvings of T and 0.9 to 1.5 s, together about 25 of the 41 s. FINDING F7-WO4-3 names this mechanism. PR5 meets it twice in a run.

## 3. Work done twice

| | TX-9B 1e-6 | PR5 1e-6 |
|---|---|---|
| `evaluate`, asked / distinct, run | 127 189 / 31 317 | 8 960 / 7 996 (12 846 asked of the exact store) |
| a point solved again at the same inputs, run | 571 of 2 020, 1.0 s | 154 of 562, 0.45 s |
| indicators at the same inputs (among them a constant feed) | 454 of 900, 0.5 s | 125 of 244, 0.06 s |
| Jacobians at the same state | 40 of 477 | 8 of 133 |
| steps whose Jacobian moved < 1e-3 / < 1e-2 of its row's largest entry | 125 / 249 of 384 | 37 / 68 of 104 |
| indicators in steps with iota above 0.1 (none defined) | 516 (223) of 764 | 131 (52) of 206 |
| flashes repeated inside the certificate | 4 of 21, 3.3 s | 0 of 12 |
| certificate's flashes that the run had made | 7, 2.5 s | 5, 4.0 s |

The tests' fluid does not declare `pure_evaluate`, so the exact store is off for it: that alone is why three of four evaluations are repeats. In PR5 the 52 undefined indicators are full stability searches (two phases, no third minimum to follow), 25 % of the run with the other tests in steps. The last row is no waste: the certificate must not read the run's answers.

## 4. Possible changes

| | Change | Worth | Bits | Touches | Size |
|---|---|---|---|---|---|
| 1 | Tests' fluid declares `pure_evaluate` | **measured**: TX-9B run 40.7 to 23.2, certificate 15.6 to 7.7. Users: nothing | equal | no text; `tests/tx` | S |
| 2 | **SCALE-B** (in work) | **measured** with 7a93f8dff: PR5 run 19.9 to 12.8 (-36 %), certificate 14.3 to 9.2. TX-9B after 1: 1 % | equal but for `model_version` | its own | in work |
| 3 | The held solve's screen flags iota below a band, not below 0 | **probe**, after 1: run 23.1 to 16.3 with 1e-7, to 10.5 with 1e-5; both VERIFIED, 384 steps. PR5: at most 3.3 of 19.9 s | **move** | ADR 0005 D3, ADR 0064 D5, R2's band; F7-WO4-3's second option | M |
| 4 | PH flash starts its T bracket at a known T (a stored row's, the opening's) | bound (all flashes replayed): certificate -73 % TX-9B, -70 % PR5; run -73 %, -17 %, shared with 3 | move, last digits | ADR 0064 D1; "the flash is a function of its inputs alone" (F5-W2a3 R2) | M |
| 5 | The certificate keeps its own flashes by exact key | 3.3 of 15.5 s TX-9B; PR5 0 | equal | none | S |
| 6 | **SCALE-C** (compiled PR) | bound: PR5 85 % of the run, 89 % of the certificate, less after 2. TX cases: 0 | last digits | ADR 0079, needs the user's card | L |
| 7 | Points and indicators kept for the last two states and a constant feed | at most 3.6 % TX-9B, 2.6 % PR5 | equal for points; indicators not shown | none | S |
| 8 | Keep a Jacobian over steps | at most 3.2 % TX-9B, 2.0 % PR5 | move | TX-design 2.3 | M |

Savings do not add: 1 and 3 share the flashes, 2 and 6 the evaluations.

**Order.** 1, 2 and 5 first: no bits move. Then 3, the largest for a run that crosses a phase boundary; a band of 1e-5 is far wider than R2's 1e-8, so its value, or another way to stop the halving, is a question for the design lane. Then 4, for the certificate. **Stop there and measure again**; 6 is decided by the user's card, and it is what remains for a real method. 7 and 8 are not worth it: assembly, Jacobian and linear algebra together are under 8 % of any run.

**What earlier figures hide.** SCALE-B's factor 3 (73 to 24 s) was for ten components in a steady column. With five in a drum it is 1.6. For the TX cases B and C are worth almost nothing, so these cases must not be used to judge them.

## 5. Not measured

- The error E and the event times of the runs of 3: only their status and step count.
- The compiled kernel on any case here, and the split after SCALE-B.
- Several vessels, more than five components, the job store and the worker's start, memory.
- Single runs, not medians: the split, and every "measured" or "probe" in section 4 (SCALE-B on PR5: two).

## 6. A defect met on the way

On PR5 the route fails after the run: `/certificate/items/5/value` of the result is a `np.float64`, and `canonical_json` raises `ValueError: invalid literal for int() with base 10: '-14)'`. All PR5 runs at 1e-4, 1e-6 and 1e-8 did so; the TX cases did not. Worse, without an exponent it does not raise: `canonical_json({"a": np.float64(0.5)})` gives `{"a":np.float64(0.5)}`, which is not JSON. The numbers above are with that one value converted in the harness.
