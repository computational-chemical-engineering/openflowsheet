# X28F: decisions and findings (the cold route on a flash with a recycle)

Work order `docs/briefs/X28F-COLD.md`, branch `wp/X28F` from `main` (fd624feea). Case: `tests/f6/probe_cold_recycle.py` (feed VC 5, EDC 5 mol/s, 300 K, 5 bar; mixer; `std.flash` at a fixed duty; half of the
liquid back), `cubic.pr-v1`, the public entry `run_v2_compiled`, no optimiser. Tests: `tests/f6/test_cold_recycle.py`. SMM-TR09, one core.

**Versions.** `src/` of this branch's base equals tag v0.8.0's (`git diff v0.8.0 HEAD -- src` is empty), so 0.8.0 has all three. v0.7.1's tree, run on the same script, gives the same three outcomes at 375 kW, 900 kW
and 35554.664 W. v0.6.0 has no `phase/contract.py`: not affected by these seats.

| Fault | Duty | Before | Now |
|---|---|---|---|
| F1 | 340, 360, 375, 400, 450, 500 kW (320 and 520 kW solve) | `BOUND_BLOCKED`/FAILED | `CONVERGED`/VERIFIED (WO2) |
| F2 | 35554.6637 and 35554.664 W (35554.6635 and 35554.665 W converge) | `V2RunRefusedError`, `reactivation_seed_unavailable(v)` | `CONVERGED`/UNVERIFIED (WO4) |
| F3 | 800, 900 kW (700 kW solves) | `DomainError` out of the entry | `EVALUATION_ERROR`/FAILED, `closure: drum#drum: the spec is outside the T box ...` |

## X28-F3: repaired

**Cause.** Newton converges with the drum above 800 K, the upper end of the method's T box: evaluating a held set does not test the box. The closure then asks the routing (`phase/contract.py` `_routing_closure`), whose
`V2Problem.phase_routing` (`application/v2_compiled_run.py:1304`) runs a flash, and the flash refuses outside the box. Nothing between it and the entry caught the `DomainError`.

**DECISION X28F-1: a `DomainError` anywhere in the closure ends the solve `EVALUATION_ERROR`, message `closure: <point>: <reason>`.** The form is the first opening's (`opening: ...`); W3-R1-2 ruled that a material
`DomainError` never leaves the contract. `CHECKPOINT_INCOMPATIBLE` (W3-R1-2-2) is not taken: no restart is refused here. The guard is on the whole closure (`_Run.converged`), since the stability test and the amounts can
refuse too. The closure's two terminal ends are now one decision, `_Run.ending`; `zero_flow_conflict` has the same outcome, text and observation as before. A public job that was refused `unsupported` is now a failed run.

**Other callers of `phase_routing`** (read, not run): `_open_routing` at the first opening and at a restart (caught: `EVALUATION_ERROR`, `CHECKPOINT_INCOMPATIBLE`); `units_v2/reactivation.py:375` (caught in
`_own_seed`); `dynamic/regroup.py`, `dynamic/reopening.py`, `dynamic/trials.py` (around `reader.read`), `application/v2_time_start.py:69`, `verify/trajectory_state.py` (each catches it). `dynamic/run_state.py:289` asks only
after a converged solve, at the state whose closure just asked the same flash. No further gap found there.

## X28-F1: for the design lane

**Cause: two rules that each do what their text says.**
1. K03 section 5.3, `numerics/newton.py:423`. First step at 375 kW: `l@mixed~n[VC]` = 1.892 mol/s, direction -6.184 (3.3 times its own size); the step is cut to alpha = 0.306 and the flow lands on exactly 0. Next direction
   -0.578, out of the bound: `BOUND_BLOCKED`. At 450 kW: 1.134, -5.502 (4.9 times), alpha 0.206, then -1.565. EDC in the same stream is still 3.51 and 1.89 mol/s.
2. The case for a vanishing phase, W3 rulings section 8 step 3 (`phase/contract.py` `_restart_point`), does not fire. It sets the vanished outlet `l` to zero in the full step, and returns `None` if any other bounded variable is below
   its bound. The streams that the splitter makes from `l` are: `r` and `b` both reach -0.289 (VC) and -1.170 (EDC) at 375 kW; at 450 kW `m` (EDC) too, -0.057. So a vanishing liquid that is recycled is never read as vanishing.

The true answer is one vapour phase (the feed's own flash: 437 K at 375 kW, 522 K at 450 kW), so the bound is where the flow belongs. The second start (`v2_repropagation`) is blocked too at 340, 375, 400 and 450 kW; at 500 kW it ends `STAGNATION`.

**Against X27-DC2 H4** (the coordinator's lead): the same mechanism, confirmed at both duties: a step larger than the flow, a cut, a landing on 0, an outward direction. The difference is the cause of the large step and the cure: here a whole
phase leaves, the root is at the bound, and a restart rule exists that the recycle defeats; in H4 a reactant falls steeply. Seen in passing, not examined: `std.conversion_reactor` with the key reactant short ends
`BOUND_BLOCKED` at Cl2 = 0 (`docs/W3_DECISIONS.md`, W3-RV2-M1); `std.cstr`, whose later starts list that outcome (ADR 0082 1-4); any unit with routed phase outlets in a loop.

**Options** (each tried as a patch outside the tree):

| Option | Measured | Cost |
|---|---|---|
| A. Third start from empty tears (`_refilled`) for every flowsheet with a declared tear, not only with a `std.cstr` (`run_v2_compiled`, one condition) | 340, 375, 400, 450, 500 kW all VERIFIED, vapour 10 mol/s, third solve 0 iterations | changes X13-rulings 12 and ADR 0065 Amendment 12 item 4 (the second start); only runs that fail today can move, at the price of one more solve |
| B. Section 8 step 3: put every variable below its bound at its bound, instead of `None` | 340 kW VERIFIED; 450 and 500 kW still blocked; 360 and 375 kW not finished in 40 s, inside a flash | not enough alone |
| C. Another bound rule in Newton (hold the blocked component, go on) | not tried | changes the globalisation of every solve |

Recommended: A. Until then a user gets past it with a hint that has little recycle: 0.01 mol/s of each gives VERIFIED at 340, 375, 450 and 500 kW.

## X28-F2: for the design lane

**Cause: the held set and the routing's flash disagree inside the flash's own tolerance.** At 35554.664 W the restart opens the drum at two phases (V = 8.6e-8 mol/s). The first trial of that attempt takes the vapour out of the
liquid's amounts, which moves the drum's inputs by 4e-8 mol/s, and the trial's state is the next restart's opening (`flash_outlet_vapor` present -> absent). The point stays held at `FLUID+FLUID.2` and evaluates there
(vapour 4.3e-8 mol/s), but the re-seed of `v~h` (`units_v2/reactivation.py:375`) routes by a new flash, which finds one phase with tm = -9.58e-9, above the witness limit -tau_tm = -1e-8 (flagged `near_threshold`). The `vapor` port gets no phase, so there is no seed, and the
run is refused.

ADR 0065's two sentences pull apart here: W4b3b ruling R1 (a seed reads a point at the contract's opening) and D9 (every opening routes by the flash at x). The reading by R1 alone is not a repair:

| Option | Measured at 35554.664 W |
|---|---|
| A. The re-seed alone routes by the held set | CONVERGED, certificate FAILED, vapour 0: `_open_routing` then sends no phase to `vapor` and the trace is lost. Worse than the refusal |
| B. `phase_routing` keeps the open assignment wherever its flash finds another set than the held one | CONVERGED, UNVERIFIED, vapour 4.31e-8; also at 35554.6637 (3.03e-8) and 35554.6645 (6.43e-8). As 35554.665 W ends today |
| C. At such a state restart in the flash's set (one phase) | not tried |

B changes D9 at openings and at closure, which is the phase controller's contract. Recommended: B, with the set's own disagreement left to the stability test, which the closure asks first.

## Found on the way, not touched

- **X28F-F4** (repaired, WO1 below). A certificate of a state that the verifier's residual cannot evaluate has `target_state_sha256` "" and `certificate_id` `cert-v2-` (`verify/v2_certificate.py:814-833` returns before it takes the hash, which the result has). The
  job's bundle is then called tampered (`certificate_state_mismatch`) and does not replay. X28-F3's runs now reach it. The repair is to take the hash before the status is tested; it changes the identity of certificates of failed runs, so it is the
  design lane's. Held by a strict xfail.
- **X28F-F5** (repaired, WO1 below). A drum whose start is above the T box (3 MW) still raises `DomainError` out of `run_v2_compiled`, from `_flash_start`; a job ends `unsupported`. DECISION W3-RV3-1 guarded the units' own starts and named `_flash_start` as
  not touched.
- The patch of F1's option B shows a flash (`phase/multiphase.py` `_fallbacks`) that does not end within 40 s at some states.

## Gates (at 122dbba9e)

- `wide.sh x28f-wide`: tests/f4, f5, f6, f7, tx, w3, x08, x09, x13, prisma, the top-level files that import the contract or the route, and the surface suites (`test_t07_*`, `test_t08_w2_*`, `test_m07a_*`):
  `PASS files=403 F0 rc=0: F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (log /home/eajfpeters/.cache/line07/tmp/x28f-wide/corpus-identity.log) | 2077 passed, 2 skipped, 13 xfailed, 15 warnings in 3329.87s (0:55:29);2168 passed, 3 skipped, 13 xfailed, 16 warnings in 3302.09s (0:55:02);2129 passed, 2 skipped, 3 xfailed, 98 warnings in 3956.38s (1:05:56);2437 passed, 28 skipped, 2 xfailed, 20 warnings in 3649.50s (1:00:49);`
- `codehealth diff --base fd624feea --head HEAD`: DIFF PASS, 1 touched file, debt 4.00 -> 4.00. `ruff check .` and `ruff format --check .` clean.

## WO1: F4 and F5, built (`docs/design/X28F-bound.md` section 5; R-1473)

- **F4.** `verify/v2_certificate.py`, `compiled_checks`: `state_sha256` is taken directly after the residual call. **F5.** `application/v2_compiled_run.py`: `_own_start` takes the start rule as its first
  argument, and `_outlet_states` gives it `_flash_start` too. The unit, terms and declaration go in as the one `item` that `_outlet_states` has: with nine arguments the debt rose by 1.00, so it falls by 1.00.
- **Measured** (`tests/f6/test_cold_recycle.py`):

| Duty | Outcome, message | Attempts | Certificate | `target_state_sha256` |
|---|---|---|---|---|
| 800 kW | `EVALUATION_ERROR`, `closure: drum#drum: ...`, the same text as at the base | 1 | `FAILED`, `cert-v2-36ad4ffacb2c` (before `cert-v2-`) | the state's |
| 900 kW | the same | 1 | `FAILED`, `cert-v2-9a1b6d785b00` (before `cert-v2-`) | the state's |
| 3 MW | `EVALUATION_ERROR`, `start: drum: drum#drum: the spec is outside the T box ...` (before: `DomainError`) | 0 | `FAILED`, `cert-v2-63cfba1cf44a` | the state's |

  900 kW and 3 MW through the session: `exact_replay`, `MATCH`, nothing tampered. The strict xfail is a plain test.
- **The dynamic route** calls `_start_unit` too (`v2_time_start.start_guess`). It catches `DomainError`, of which `_StartFailedError` is one, and reports the outcome only: unchanged.
- Register numbers R-1473 and R-1474 are taken past R-1466 to R-1468, which `docs/LINE08_STATE.md` gives to other branches; check them at the merge.

## WO2: the third start for every declared tear, built (`docs/design/X28F-bound.md` sections 4.1 step 4 and 4.3; R-1474)

- **Change.** `application/v2_compiled_run.py`, `run_v2_compiled`: `refilled` is `_refilled if problem.discarded or settles else None`, `settles` being "the flowsheet has a `std.cstr`". `v2_repropagation.py`: text only.
  Its guard (`not (discarded or refilled)`) stays: step 5 of section 4.1, for which it would go, is WO3.
- **Measured.** "Starts" is the number of starts made, "iterations" those of each attempt.

| Duty, liquid recycled | 320 | 340 | 360 | 375 | 400 | 450 | 500 | 520 | 700 kW |
|---|---|---|---|---|---|---|---|---|---|
| Vapour, mol/s | 9.475064366807675 | 10 - 2e-15 | 10 - 2e-15 | 10 - 2e-15 | 10 + 2e-15 | 10 | 10 + 2e-15 | 10 | 10 - 4e-15 |
| Starts; iterations | 2; 1, 4 | 3; 1, 1, 0 | 3; 1, 1, 0 | 3; 1, 1, 0 | 3; 1, 1, 0 | 3; 1, 3, 0 | 3; 1, 7, 0 | 2; 6, 2 | 1; 1 |

  All nine `VERIFIED`. Vapour recycled, gas feed at 450 K: -50 to -300 kW `VERIFIED` at the first start; -350 kW (liquid 9.990793607476103 mol/s, a trace of vapour stays) and -400 kW (10 mol/s) at the third, both failed before.
- **`test_a2_...`** now expects three outcomes: the third start ends `BOUND_BLOCKED` within the one iteration that its policy allows, and the run reports the first result, as before.
- **Cost.** A failed run with a tear makes one compile and one solve more. A converged one makes none: `test_f1_the_empty_tears_come_last` counts them (0, 1 and 2 later starts at 700, 320 and 375 kW).

## Gates of WO1 and WO2 (base 48c03cce7, WO1 ba7d844ae, WO2 d73672d73)

- **G2, ledger** (`ledger.sh`, tests/f4 f5 f6 w3 x08 x09 x13 tx, 263 files at each commit, none failed): 936 runs at the base, 945 at the head, 933 in both.
  - **791 converged at the base: 790 have the same bytes. One moved, by F4 (WO1), not by a start:** `tests/f5/test_exact_reuse.py::test_poison_the_solver_store_...`, `CONVERGED` with certificate `FAILED`, because the test
    poisons the store. Its `certificate_id` and `target_state_sha256` go from empty to the state's hash; state, attempts, counters, flags and every check are equal. Section 5 of the note allows this move; its words "certificates of failed runs" are too
    narrow: a converged solve whose certificate `FAILED` can have one too. For the design review.
  - **142 failed in both: 129 the same bytes.** Eight move by F4 only, as above (two of `test_f3_a_routing_...`, `test_s5_...`, `test_the_pre_step_1_...`, four of `test_note_14_2_...`). Five are exceptions that tests raise, whose text has an object's address.
  - The runs in one file only are the tests that WO1 and WO2 add or rename; the two of `test_a2_...`, compared by hand, have the same bytes.
- **Failed runs that now converge**, all `BOUND_BLOCKED` before and `VERIFIED` now: liquid recycled, 340, 360, 375, 400, 450 and 500 kW; vapour recycled, -350 and -400 kW. No other run of the ledger.
  The ledger does not see `probe_cold_recycle.cold` (imported before the plugin patches the route), so these 17 duties were compared with the same digest in a script: 9 converged at the base, 0 moved.
  Nor does it see a run in a process that a test starts.
- **Control: would a third start that acts on a run that converges today be seen?** With the empty start put before the second one, the ledger over `test_cold_recycle` and `test_repropagated_start` shows 6 of 7 converged runs moved, and 9 tests fail.
- **G1:** after WO1 `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`. After WO2 `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`.
- **Generator checks** (`--affected 48c03cce7`): 30 of 31 PASS in a clone; `wo_ledger` needs a local branch `main`, which the clone did not have, and passes in the worktree. `ruff`, `mypy` (718 files) clean.
  `codehealth diff --base 48c03cce7`: DIFF PASS, debt 44.30 -> 43.30.
- **Wide run** at d73672d73: `x28fb-wide rc=0 | PASS files=443 F0 rc=0: F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (log /home/eajfpeters/.cache/line07/tmp/x28fb-wide/corpus-identity.log) | 4777 passed, 34 skipped, 3 deselected, 20 xfailed, 59 warnings in 6951.48s (1:55:51);5406 passed, 2 skipped, 1 deselected, 8 xfailed, 91 warnings in 8177.81s (2:16:17); | log /home/eajfpeters/.cache/line07/x28fb-wide.log`

## WO2b: a result found from empty recycles says so (2fd97f2e3; ADR 0065 Amendment 15, R-1474)

- **Change.** `application/v2_run_report.py`, `start_notices`: `empty_start_used` where the reported problem is the third start's (`V2Problem.refilling`; a run reports such a problem only when it converged) and no unit is a `std.cstr`. It is appended to the run's notices.
  WO3 can add its code in the same function. `CSTR` moved to `v2_repropagation.py`, beside `SPLITTER`. `start_source` and the attempt records are as they were.
- DECISION X28F-WO2b-1: no parameter. Parameters of a notice are strings; the list of recycle streams would need another form. Reversible by the catalogue entry and one line.
- DECISION X28F-WO2b-2: the text says that the *flows* given as starting values were not used, not every value: `emptied` keeps h and P of the state that the first start found, and a mixer takes its P from its first inlet.
- **Measured.** 340, 360, 375, 400, 450, 500 kW and the vapour recycled at -350 and -400 kW have the notice; 320, 520, 700 kW, 375 kW from a near hint, `test_a2_...` (all three starts fail) and the tank of `test_a50_the_recycle_fills_from_empty` (third start) do not.
- **Ledger** against `x28fb-ledger-head`: 263 files, none failed; 945 runs in both; 796 converged, 0 moved; 149 failed, 144 the same bytes, five exceptions whose text has an object's address, as before. Three runs have the notice, all of `test_cold_recycle.py`.
  The digest does not hold the notices, and the old file has none: that no other notice moved follows from the code (one is appended), not from the ledger. `ledger.py` writes them from now on.
- **Gates.** `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`. `tests/test_msg_*`, `test_generator_checks`, `test_generated_paths`, `test_t08_w2_inventory`: 268 passed, 3 xfailed.
  `test_cold_recycle`, `test_repropagated_start`, `test_x13_recycle`, `test_x13_second_start`: 85 passed, 1 xfailed. `ruff`, `mypy` (718 files) clean. `codehealth diff --base 8cf95ba8a`: DIFF PASS, debt 37.30 -> 37.30.

## WO3: the last start with held blockers, built (K03 5.3 (f), (g); `docs/design/X28F-bound.md` 4.1 step 5 and 4.2; R-1475; card `ofs-09-solver-core` A)

- **Core** (`numerics/newton.py`). `Problem.hold_blocked`, default `None`. The step of an iterate is formed in one method (`_bounded_step`), so a state that (g) refuses goes on without a second factorization. `phase/contract.py` passes the option on.
- **Route.** `repropagated` takes one composition callable, `composed(last=True)` for the last start's problem (`V2Compilation.again`); `V2Problem.hold_blocked` is `None` unless `last_start`. The caught refusal and `phase_routing` are not touched (WO4).
- **Notice** `last_start_used`: every converged result of the last start, and no other.

| Choice, each to be reverted by itself | Reason |
|---|---|
| (f)'s "nonzero outside B" is read on the step taken, after the release | The roundoff on `Z*` alone is no step: its trial is `x` itself. The end is `BOUND_BLOCKED` either way |
| At a state that (g) judges, B's entries are 0 also where nothing else moves | The text of (g). A first version judged the raw `d` there and refused a right state; `test_what_a_held_flow_asks_below_its_bound_is_not_judged` holds it |
| `_released` moved to `numerics/released_set.py`, unchanged | `newton.py` passed the code-health size limit; the old names stay in `newton` and `dynamic/corrector` |
| Message of a held step that no trial follows: "no trial was accepted with it held there" | It tells the two blocked ends apart in the attempt record |

**Measured with the built core** (`docs/design/prototypes/x28f/built.py`):

| Case | Result |
|---|---|
| Steep (3, +30), (10, +10), (20, +10) | `CONVERGED`, α [0.56, 1, 1], [0.5, 1, 1], [0.25, 1]; off: `BOUND_BLOCKED` |
| 400 random steps | 400 converge, balance open by at most 2.61e-8 mol/s; 104 states judged, 22 went on |
| 400 rough starts of X27 | 273 without the rule; new 84 and 229; 125 fail, seeds and outcomes of `rough_seeds.json` |
| Purge 1e-3 and 1e-2 | 9.0522771568218e-7 and 3.8146145742022e-5 mol/s, α [0.2033, 1, 1] and [0.224, 0.0, 1, 1] |
| 3000 loops each of `loop`, `before`, `fed` | all converge; 0 with a flow at 0 and the loop's flow wrong (114, 114, 116 after a full step, as today) |
| `nested`, `heat`, `pair`, `sink` (2000 each, seed 5) | 0 wrong after a held step, 0 after a refusal |
| Nine duties, the last start as the only later one | 340 to 400 kW `VERIFIED` by it, 10 mol/s; 320 kW too; 450 and 500 kW fail; 520 kW fails (its first solve ends `STAGNATION`, so it gets none); 700 kW at the first |
| 64 reactor runs | 27 `VERIFIED`, 14 by the last start; 37 fail; what leaves agrees with the reactor without the loop to 6.2e-14 mol/s beyond the water's own excess |

**Wrong versions of the rule**, each seen by a test of `tests/test_x28f_hold_blocked.py`: flows judged only (`far_temperature`), the Jacobian from before the held step (`closing_loop`), B judged too (`a_wish_below_the_bound`), a refused state's successor not judged (`sink`: 22 wrong), (g) off (both purge cases at 0), held flows judged only (`fed`: 320 wrong), the merit test off (`ascent`: merit 50.5), d_B not set to 0 (steep).
On the route: tolerances 0 (the stoichiometric reactor fails), the gate removed (320 kW moves).

**G2, ledger** (`x28fc-ledger2`, at 7b0fb20a9, against `x28fb-ledger-head`): 945 runs in both, 796 converged before, **0 moved**, iterations included. 149 failed before: 144 the same bytes, 5 are the exceptions whose text has an object's address. No run of the old ledger newly converges; the ones that do are in the new tests, and their independent answer is the reactor without the loop (1.05 mol/s of CO2 and H2).
A first run of this ledger is void: it was started twice into one directory. The second had one failed test, `tests/tx/test_with_f7.py::test_without_the_released_set_some_trace_is_refused`: the move of `_released` had taken away a name that the test patches. The name is back (the commit after 7b0fb20a9); no numerics changed.

**G4.** A converged run composes no further problem (`test_f1_the_empty_tears_come_last`). The seconds of a failed run with the last start were not measured.

**Gates of WO3** (base 16ff5066e).
- **Wide run** `x28fc-wide` at 2e6136274, the 443 files of WO1 and WO2's run and 45 more that import the Newton core or the catalogue: `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`; 11435 passed, 50 skipped, 31 xfailed, **1 failed**:
  `test_t07_w5e_application_results.py::test_the_fixtures_are_what_real_responses_emit_today`. Cause: the two `message_entry` fixtures hold the catalogue's digest, which a new code moves. Taken again (the digest only, as in 93d3b7436 and 08cd21a77), and the file passes; the wide run was not repeated.
  WO2b moved the digest too and did not take them again, so `wp/X28F` by itself fails this test.
- `generator_checks.py --affected 16ff5066e`: 31 of 31 PASS. `tests/test_generator_checks.py`: 43 passed. `ruff`, `mypy` (719 files) clean. `codehealth diff`: DIFF PASS, debt 82.10 -> 81.80.

## WO4: the routing of the held set, built (ADR 0065 D9; `docs/design/X28F-bound.md` 4.4 and 4.1 step 5; R-1476; card `ofs-09-solver-core` A)

- **The rule.** `application/v2_compiled_run.py`: `_held_set_stands` has the conditions, `V2Problem.phase_routing` asks it only with `last_start`, `V2Problem.within` holds the flash's tm. `_phase_report` reads `within` (`_within_the_flash`).
- **The caught refusal.** `_first_solve` catches a first solve whose refusals are all `reactivation_seed_unavailable`; `v2_repropagation.after_refusal` makes the last start. Otherwise the first exception object is raised again.
- The closure, the contract, the certificate and the Newton core are not touched.

| Choice, each to be reverted by itself | Reason |
|---|---|
| The refused first solve leaves no attempt, count or flag in the result | The exception carries none. The result's first attempt has the source `initializer_repropagated`, as 4.1 asks |
| The notice `last_start_used` has a new text, which names the second cause too (6f21989b7) | The old one said that a flow had reached zero, which is not so after a refusal. The code, its use and its parameters do not change; the catalogue's digest moves, so the two `message_entry` fixtures were taken again (the digest only) |
| The guide also says in one sentence that the last start follows here | The sentence of the note alone would have left the notice without its second cause |

**Measured** (`docs/design/prototypes/x28f/near.py`; digest as in the ledger):

| Duty, W | Before (02738d131) | Now |
|---|---|---|
| 35554.6635, .6645, .665, 35555, 35560 | digests ea84f011, 50587f92, d93d5956, 3f3c9f04, 1ef2fb75 | the same five |
| 35554.6637 | refused | `CONVERGED`/`UNVERIFIED`, vapour 3.0308970e-8 mol/s (line 3.0308317e-8), `near_threshold` at -6.74678e-9 |
| 35554.664 | refused | `CONVERGED`/`UNVERIFIED`, vapour 4.3057659e-8 mol/s (line 4.3057345e-8), `near_threshold` at -9.58470e-9 |

- 340, 360, 375 and 400 kW by the last start alone: `VERIFIED`, `within` empty; the flash had dropped a phase on the way in each, and the rule stood in none.
- **Wrong versions of the rule**, eleven, each fails at least one case of `tests/f6/test_held_set_routing.py`: Revision 1's (every disagreement); never; without the open assignment's set; the flash's set equal to, any other than, or only smaller than the held one; without the tolerance; without the sign; tm below 0 without the margin; at the margin too; either sign. The rule written again fails none.
- **WO3's harness again** (`built.py`, X27's directory read only): the 3 steep cases, α as in WO3; 400 of 400 random steps, balance open by at most 2.61e-8 mol/s; 273 rough starts today, new 84 and 229, 125 fail, the seeds and outcomes of `rough_seeds.json`; both purge cases; no loop with a flow at 0 and the loop's flow wrong; 64 reactor runs, 27 `VERIFIED`, 14 by the last start.

**G4, seconds of a failed run** (`times.py`, process time, the least of three, one core with two other jobs beside it):

| Run | Without the last start | With it |
|---|---|---|
| Reactor with too little water in a loop, three cases | 1.1, 1.1, 1.1 | 1.4, 1.3, 1.4 |
| Drum, 450 and 500 kW, the start from empty tears taken out so that they fail | 8.0, 13.9 | 13.1, 20.4 |
| Drum, 35554.664 W, the rule taken out so that the last start is refused too | 4.9 | 9.2 |

A converged run composes no further problem, as in WO3. So a failed run costs one compile and one solve more: 0.2 to 6.5 s here.

**The known limitation** (changelog, `docs-site/guide/limitations.md`). Its sizes are those of the second check (`docs/derivations/X28F-check.md`, Revision 2, 5). What a user can do was not measured before: `trace_again.py`, seeds 11 and 12, 80 runs with main flows that start too low. 37 traces are off by more than 3.1e-8 mol/s, all `VERIFIED`; solved again with their own result as the recycle's hint, all 37 are within 1e-12.
A balance over the plant does not find the error: it closes to 3e-19 mol/s in the wrong results too. Without a reaction of the trace the 18 runs of `check/trace_today.py opening` and `reuse` are right.

**Found by the generator checks.** `case_census` (new on main) names rows of `docs/derivations/X13-spec.md` by line, and WO2's added line had moved them by one: 49 errors. That line is now joined to the one above it; no word changes, and the check passes.

**Gates of WO4** (base 02738d131; last commit in `src` e764f0148).
- **G2, ledger** (`x28fd-ledger3`, at 92550eb71, against WO3's `x28fc-ledger2`): 265 files, none failed; 953 runs in both, 801 converged before, **0 moved**, iterations included. 152 failed before: 147 the same bytes, 5 are the exceptions whose text has an object's address. The 14 runs in one file only are of the new and renamed tests.
  Main's merge moved no run. Two earlier starts of this ledger were stopped by hand, because `src` changed (the notice's text, code health); they are not used.
- **Newly converged:** 35554.6637 and 35554.664 W, compared with the line through the duties above (table above).
- **Wide run** `x28fd-wide` (WO3's 488 files and three more), started at 28cbdb667: `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42`; 11536 passed, 49 skipped, 30 xfailed, none failed. It has the message fixtures.
- `generator_checks.py --affected` main's merge base: 31 of 32 PASS, then `case_census` repaired (above) and run alone: PASS. `ruff`, `mypy` (719 files) clean. `codehealth diff` against main's merge base: DIFF PASS, debt 92.10 -> 90.80.

## X28F-FIX2: the repairs of the review (`docs/reviews/X28F-review.md`, brief `docs/briefs/X28F-FIX2.md`)

- **M1.** The changelog's link to the limitations page is the published URL. The site was not built here: `mkdocs` is not in the environment. CI's job Site decides.
- **M2.** The sizes of the known limitation are the review's in the changelog, the guide (57 cases in which the second solve was right) and the design note's row. The note's row keeps the 8 % as that of the check's sample, beside the review's +2841 %, as the review words it; the two public texts have no 8 %.
- **S3, S4, survivor 2.** A test of `V2Problem.hold_blocked` on the v2 route; `> 0` for the two exact counts; one assertion on the recorded norm of a held step. Wrong versions (flows only; the record keeps the held entries) each fail their test.
- **N1, N2** in the design note. **N3:** the notice `last_start_used` says "from its usual start or starts"; the message page and the two `message_entry` fixtures (the digest only) follow.
- **S1 and S2 are open, for the user.** They are not built: they change the rule that the signed card names. S1: judge every state that passes 5.2 in the last start (`newton.py` `_judged_step`); the review measured it. S2: the judgement does not pass from one attempt to the next; no case was met.
- **CI run 53267943226 (401984afc), job default-install, two failed tests, repaired in the tests (the product was right):** no literal digest of a computed state in `test_cold_recycle`; the stoichiometric loop is asserted in the user's order with the notice of whichever start won, and by the last start alone; the exact iteration counts of the duties above the bubble point are gone.
- 2027-01-02, after FIX2: the macOS leg of CI run 53267943226 (401984afc) failed in two more tests of this branch, both too strict on the processor's rounding. `test_a2_three_failures_report_the_first_unchanged` asked how the third start ends within its one iteration: it now asks that none of the three converges. `test_control_tolerances_of_0_refuse_it` asked that the run fails: on macOS an earlier start solves the case, so it now asks that the last start gives no result; there the control is empty, and it bites on the other processors. Windows, arm and Ubuntu failed only in the tests that FIX2 had repaired.
