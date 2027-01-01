# X28F: decisions and findings (the cold route on a flash with a recycle)

Work order `docs/briefs/X28F-COLD.md`, branch `wp/X28F` from `main` (fd624feea). Case: `tests/f6/probe_cold_recycle.py` (feed VC 5, EDC 5 mol/s, 300 K, 5 bar; mixer; `std.flash` at a fixed duty; half of the
liquid back), `cubic.pr-v1`, the public entry `run_v2_compiled`, no optimiser. Tests: `tests/f6/test_cold_recycle.py`. SMM-TR09, one core.

**Versions.** `src/` of this branch's base equals tag v0.8.0's (`git diff v0.8.0 HEAD -- src` is empty), so 0.8.0 has all three. v0.7.1's tree, run on the same script, gives the same three outcomes at 375 kW, 900 kW
and 35554.664 W. v0.6.0 has no `phase/contract.py`: not affected by these seats.

| Fault | Duty | Before | Now |
|---|---|---|---|
| F1 | 340, 360, 375, 400, 450, 500 kW (320 and 520 kW solve) | `BOUND_BLOCKED`/FAILED | `CONVERGED`/VERIFIED (WO2) |
| F2 | 35554.6637 and 35554.664 W (35554.6635 and 35554.665 W converge) | `V2RunRefusedError`, `reactivation_seed_unavailable(v)` | unchanged, design lane |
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

## WO1: F4 and F5, built (`docs/design/X28F-bound.md` section 5; R-1469)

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
- Register numbers R-1469 and R-1470 are taken past R-1466 to R-1468, which `docs/LINE08_STATE.md` gives to other branches; check them at the merge.

## WO2: the third start for every declared tear, built (`docs/design/X28F-bound.md` sections 4.1 step 4 and 4.3; R-1470)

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
