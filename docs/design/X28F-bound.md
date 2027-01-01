# X28F-BOUND: flows that reach zero in a Newton step

**Status: Proposed, 2027-01-01** (design lane, `architect`; brief `docs/briefs/X28F-BOUND.md`). Branch `wp/X28F`. The user approves WO3 and WO4 before they are built: they touch the Newton core
and the phase controller's contract. Findings and causes: `docs/X28F_DECISIONS.md`. [M] = measured here; the scripts are in `docs/design/prototypes/x28f/`.

## 1. Problem and scope

K03 5.3 cuts a step that passes a bound; the variable lands on 0. When the next direction points out of the bound, the solve ends `BOUND_BLOCKED`. Three causes, all in the steady v2 route
(`run_v2_compiled`): (1) a phase leaves in a recycle, the answer is 0; (2) a reactant falls steeply, the answer is above 0; (3) near a phase boundary the held phase set and the routing's flash
disagree inside the flash's tolerance, and the run is refused. Also F4 and F5 of the decisions file.

**Out of scope:** the v1 routes, the PTC and Anderson cores, the dynamic route, the optimiser. They keep their rules and their bytes.

## 2. Constraints

- I1. **A solve that succeeds today keeps every byte** (state, attempts, counters, certificate). A run that fails today may move only by converging; else it reports the same first result.
- I2. No tolerance, no acceptance test and no certificate check changes. No bound is crossed. An infeasible specification still fails.
- I3. Residual and Jacobian describe the same function (nothing here edits a row).

## 3. Decision

**One rule does not serve all three.** One *gate* does: everything new runs only after every start of today has failed. Behind it each cause has its own rule.

| Cause | Rule | Where | Core or controller |
| --- | --- | --- | --- |
| 1 | The start from empty tears (R-1252) for every flowsheet with a declared tear, not only with a `std.cstr` | `run_v2_compiled`, one condition | no |
| 2 | A *last start*: the first start's state again, in which a blocked step goes on with the blockers **held** at their bound | `solve_newton`, off by default | **Newton core** |
| 3 | In the last start the routing of the held set stands where its flash finds another set | `V2Problem.phase_routing`, off by default | **ADR 0065 D9** |

**Why a gate and not the rule in place.** Blocked solves are ordinary inside runs that succeed: the hold rule in every solve moves 320 kW (today `VERIFIED` by the second start, then by the first) [M],
and 17 of 36 runs of `std.cstr` are blocked first and then converge at a later start [M]. In place, I1 is broken.

### 3.1 Rejected

| Option | Why |
| --- | --- |
| Hold rule alone for cause 1 | 340, 360, 375, 400 kW `VERIFIED`; 450 and 500 kW end `STAGNATION` [M]: two phases are held although no state with two phases exists |
| Every variable below its bound to its bound in W3 rulings section 8 step 3 | decisions file, option B: not enough alone, and a flash that does not end |
| Stop at a tenth of the crossing flow (interior point style) | the steep cases 2 of 3, the random steps 218 of 400 against 400 [M]; a flow whose answer is 0 is never reached |
| Least-squares step of the free components | the same 400 of 400; needs a dense or a transposed solve; its 8 extra rough starts (283 against 275) are cases of section 7 |
| Clip every flow on its own | every balance row breaks in every cut step, not only in a blocked one |
| Logarithms of flows | an exact zero, on which the zero-flow forms rest, has none |
| Restart from the blocked state with the outlets recomputed | T goes only a part of its way per restart, so it takes an unknown number of starts |
| Cause 3: only the re-seed reads the held set | `FAILED`, vapour 0 (decisions file, option A) |
| Cause 3: restart in the flash's set | not run. That is the set of the first attempt, so the restart is a recurrence (`ACTIVE_SET_CYCLING` unless it shows progress) |

## 4. Design

### 4.1 Order of the starts (`application/v2_repropagation.py::repropagated`)

1. First start. Converged: end, as today.
2. Outcome not in `RETRY`: end, as today.
3. Second start, when a tear's state was discarded or a `std.cstr` settles: as today.
4. Third start, from empty tears, when a tear's state was discarded. **New: also without a `std.cstr`.** In `run_v2_compiled` the argument `refilled` becomes
   `_refilled if problem.discarded or any(terms.model_id == CSTR ...) else None`. Nothing else changes.
5. **New: last start**, when nothing converged and the *first* solve's outcome is `BOUND_BLOCKED`. A fresh problem from `compilation.again(settling, last=True)`, which sets `V2Problem.last_start = True`
   (default False); no propagation; the state is the first start's `x0`, a copy. The set of starts already tried is not asked, since x0 is in it. Its attempts are merged as those of any later start.
6. Nothing converged: `None`, and the run reports its first result, unchanged.

The guard at the top (`not (discarded or refilled)`) goes, since step 5 also serves a flowsheet without a tear; steps 3 and 4 get their own conditions.

**A first solve that is refused** (cause 3). `run_v2_compiled` catches `V2RunRefusedError` around `_solved_from(problem, start)` only when every refusal's code is `reactivation_seed_unavailable`. It then runs step 5 alone,
without steps 3 and 4. Converged: that result, its first attempt opened by `REPROPAGATED`. Otherwise it raises the first exception again.

**An external unit (X27).** No released flowsheet has one, so I1 binds nothing. X27 sets `last_start = True` from the first start when the revision has an external unit: a reactant that runs out is ordinary there, and three failed
starts of an expensive model are not. The opening rule of X27 5.3 stays the last act before every solve, this one included.

### 4.2 Hold rule (`numerics/newton.py::solve_newton`)

`Problem.hold_blocked: bool = False`. `V2Problem.hold_blocked` returns `last_start`; `contract._Run.attempt_problem` passes it with `getattr(..., False)`, as it does `exact_columns`. At the one place where α_max = 0 ends the attempt:

1. B = {i : x_i == lo_i and d_i < 0}, d the direction as taken after the release and 5.3 (c) to (e).
2. Flag off, or d = 0 outside B: `BOUND_BLOCKED`, as today.
3. d' = d with d'_B := +0.0; the step record's entries of B := 0. α_max and the landing are `_bound_aware_step(x, d', ...)`. α_max > 0, because no component on its bound points out any more.
4. The line search and its merit test are unchanged. The accepted event's `message` is `held(<ids of B>)`.
5. No trial accepted: the attempt ends `BOUND_BLOCKED` at the same x, with `blocked_by` and `blocked_direction` of d. The contract's restarts (`blocked`, `kernel_disagrees`) then read it as today. Every other end (an error, the observer, a stagnation) is unchanged.

**Why it is right when the flow belongs above 0.** The blocked row is f - g(T) = 0 at f = 0. The direction points out because g is linearised at a T that has gone only a part of its way. With f held, T takes its full step; then the same row gives d_f = +g(T) > 0 and f leaves the bound.
**When the flow belongs at 0** it stays there: the row must close with f = 0, by the unchanged convergence test.
**When no state exists** the merit cannot fall: with r = F + J d' = -J_B d_B, every trial near such a state fails the test, and the end is today's.

**Termination.** Every held step lowers the merit by the factor of 5.4. The iteration budget, the stagnation rule, the attempt budget and the list of used signatures count as in any solve. One last start per run.

**When it must not act:** with the flag off; at α_max > 0; on a component the release has set to 0.

**What it costs the balances.** A held step is no Newton step on B, so linear rows that read B open by -J_B d_B until the next full step. X27's law B_new = (1 - α) B does not hold over a held step. When the held step is the last, the state passes the row tolerance
with f exactly 0 and the balance open by up to that tolerance: 3.8e-7 in 400 random steps, tolerance 4e-7 [M]. X27's closing rule (5.3, limit 3.1e-8) covers this; X27 must keep it.

### 4.3 Empty tears for every tear (cause 1)

**Why it is right.** When the phase that is recycled leaves, the recycle's answer is 0 and the empty start is the answer: the third solve takes 0 iterations at 340 to 500 kW. When the recycle belongs above 0, the empty start is one more start, judged by the same solve and certificate.
**When it must not act:** before the second start has failed, and without a discarded tear state. **Termination:** one propagation, one compile and one solve per run.
**What it drops:** the hint. With several steady states it may find another one than the hint meant. This is possible only for runs that fail today.

### 4.4 Routing of the held set (cause 3; `V2Problem.phase_routing`)

With `last_start` set: when the flash's phases are not the set the point holds, and the open assignment assigns exactly the phases of the held set (`set(assignment.order) == set(model.signature(point))`), the answer is `Routed` with the open assignment and the flash's `near_threshold`.
It acts at every use of `phase_routing`: re-seed, opening, closure.

**Why it is right.** D9's routing says which phase goes to which port. For a phase that the point holds and the flash does not report, only the open assignment says so. Whether the set is right is not the routing's question: the closure's stability test asks it first and is unchanged
(tm = -9.58e-9 here, limit -1e-8). **When it must not act:** with the flag off; when the sets agree; after the set changed (the open assignment is then of another set). **Termination:** it only removes restarts.

## 5. F4 and F5

- **F4, ruling: repair.** In `verify/v2_certificate.py::compiled_checks` the line `self.state_sha256 = residual.state_sha256` moves to directly after the residual call, above the status test. Every residual answer has the hash (`casadi_backend._identity`), and K04 assertion A02 asks for it, so no
  specification changes. *Identity:* only certificates of a state whose residual the verifier cannot evaluate move: `certificate_id` from `cert-v2-` to `cert-v2-<12 hex>` and `target_state_sha256` from empty to the hash, hence their content hash. Status and checks do not move. No file under `tests`,
  `benchmarks`, `docs`, `examples` or `evidence` has the id `cert-v2-` (searched); the empty hashes in V17-T09's exports are of certificates with another id, which this does not touch. A bundle that 0.8.0 wrote with one stays `tampered`.
- **F5, ruling: repair, as DECISION W3-RV3-1.** `_outlet_states` runs `_flash_start` through the guard of `_own_start` (the guard takes the start function as an argument). The run ends `EVALUATION_ERROR`, message `start: <unit>: <reason>`, no attempt; a job that was `unsupported` becomes a failed run with a bundle. A new
  certificate, no old one moves. Not in `RETRY`: no later start. The starts of feeds and of the other units are not guarded and were not examined.
- [M] Both together: 900 kW `cert-v2-9a1b6d785b00`, 3 MW `EVALUATION_ERROR`, `cert-v2-63cfba1cf44a`; both hashes equal the state document's.

## 6. Measured, before and after [M]

| Cases | Today | With sections 4.1 to 4.4 |
| --- | --- | --- |
| X28-F1, nine duties (320, 340, 360, 375, 400, 450, 500, 520, 700 kW) | 3 `VERIFIED`, 6 `BOUND_BLOCKED` | 9 `VERIFIED`; 320, 520 and 700 kW as today |
| The same, last start only (no empty tears) | 3 | 7; 450 and 500 kW fail |
| Split 0.2 and 0.8, 250 to 550 kW (13 runs) | 7 | 13 |
| The vapour recycled, gas feed, -50 to -400 kW (8 runs) | 6 | 8 |
| X27 `steep`, the 3 cases of G21 | 0 | 3 |
| One reactant, 400 random slips and steps of T | 205 | 400 |
| X27, 400 rough starts | 273 (101 blocked) | **275 (99 blocked): see section 7** |
| X28-F2: 35554.6637, 35554.664, 35554.6645 W | refused, refused, `CONVERGED`/`UNVERIFIED` | all `CONVERGED`/`UNVERIFIED`, vapour 3.03e-8, 4.31e-8, 6.43e-8 mol/s |
| `std.conversion_reactor`, X = 1, half recycled, H2O = CO exactly (2 hints) | 0 of 2, `BOUND_BLOCKED` | 2 of 2, by the last start; empty tears do not help |
| The same with too little H2O: no state without a negative flow (4 runs) | `BOUND_BLOCKED` | `BOUND_BLOCKED`, the first result |
| `std.cstr`, steep laws, alone and in a recycle (36 runs) | 36 converge, 17 after a blocked first solve | 36, by the same starts |

### The no-op proof
*By construction.* The flag is off in every problem of today's starts, and each new branch stands behind `if problem.hold_blocked`, `if self.last_start`, a later start that has failed, or an exception that today ends the run. `newton.py`, `contract.py` and the route are in no identity hash
(not in F0's M9 list, not in `COMPILER_MODULES`).
*Shown on the prototypes* (`ledger.py`: one digest per run over state, attempts, iterations, counters, flags and certificate, with and without the new starts): `tests/f6` `test_repropagated_start` and `test_cycle_start`, `tests/x13` `test_x13_second_start` and `test_x13_recycle`, `tests/w3` `test_w3_start_rules`,
`test_w3_conversion_state` and `test_conversion_reactor`, and the first 290 s of `tests/f5/test_boundary_diagnostics`, `tests/f6` `test_route_derived`, `test_controllers_interacting` and `test_coverage_cases`: 208 runs, **164 converged today, 0 moved**; 44 failed today, all end
with the same bytes. One test fails, and must: `test_a2_two_failures_report_the_first_unchanged` counts two solves, now there are three.
*Not shown here:* F0 and the full v2 suites on the built code (gates G1 and G2).

## 7. What is not solved

- **The 125 rough starts of X27 that still fail are not a fault of the bound.** A scan of the CO balance shows one steady state in all 125, with a CO inlet above 1.5 times the feed's (2 to 44 times in the six traced ones). In the six traced
  cases Newton goes to a point near the start where the merit is 7e-12 to 3e-9 and does not fall further. A method that only lowers the merit cannot leave it. All 75 starts with a steady state near the feed converge. G21's three cases are closed; "400 of 400" is the wrong gate.
- A phase that leaves in a recycle where the rest of the recycle stays: the empty start is then only another start. Not tried: a heater, a second flash or a reactor in the loop.
- A run with several steady states may end at another one than the hint (4.3).
- Near a phase boundary (cause 3) the result stays `UNVERIFIED`, as the duties beside it.
- The flash that did not end in 40 s (`phase/multiphase.py::_fallbacks`, decisions file) is not met by these rules in any run here; its fault stays.
- `std.pfr` and the equilibrium reactors were not tried.

## 8. Texts to amend

1. **K03 5.3, new paragraph (f):** "**(f) Held blockers.** A problem may set `hold_blocked` (default false: the core without (f), bit for bit). Where α_max = 0 after the release and (c) to (e), let B be the components with x_i == lo_i and d_i < 0. If d has a nonzero entry outside B, the step taken is d with d_B := +0.0, its
   record's entries with it, and α_max and the landing set are those of this step. 5.4 judges its trials unchanged. Where no trial is accepted the attempt ends `BOUND_BLOCKED` with the blockers and the direction of d. No bound is crossed and no tolerance moves. *Scope:* the Newton core's. The v2 route sets it in its last start only (ADR 0065 Amendment 15)."
2. **ADR 0065, new Amendment 15:** "*Item 4 of Amendment 12 continues:* When the second start gave no converged result and the first start discarded the state of a tear, a third start follows, with the tears empty (X13-rulings 12), for every flowsheet. When the first solve ended `BOUND_BLOCKED` and no start converged, or when it was refused
   `reactivation_seed_unavailable`, one last start follows: the first start's state on a fresh compile, with K03 5.3 (f) and the next rule. A result is used only when it converged; else the run reports the first, or its refusal, unchanged. *D9:* in the last start, where the flash of a routed point finds another phase set than the point holds,
   and the open assignment is of the held set, the open assignment stands. The stability test at closure judges the set."
3. **X13-rulings 12 rule 1, X13-spec 3.2, ADR 0082 Amendment 1-8:** "the flowsheet has a `std.cstr`" goes, with a pointer to Amendment 15.
4. **Decision register:** one entry for the third start (amends R-1252), one for the last start with (f) and the D9 rule, one for F4 and F5 (extends DECISION W3-RV3-1). Each with the rejected options of 3.1.
5. **X27 design:** F9 and G21 point here; 5.3 gets the last paragraph of 4.1; the law of claim 4 gets the exception of 4.2. That text is X27's to edit.
6. **Guide** (`docs-site/guide/generic-units.md`, recycle paragraph): the empty start holds for every recycle.

## 9. Work orders (in this order)

| WO | Scope | Acceptance, fixed before the run |
| --- | --- | --- |
| **WO1** (F4, F5; before the branch merges; no approval needed) | `verify/v2_certificate.py`, `v2_compiled_run.py::_own_start`, tests | The strict xfail of `test_f3_the_session_writes_a_failed_run_that_replays` passes: `exact_replay`, `MATCH`. 3 MW: `EVALUATION_ERROR`, `start: drum: ...`, 0 attempts, `FAILED`, `target_state_sha256` equal to the state's. 800 and 900 kW: outcome and message as at 122dbba9e |
| **WO2** (cause 1; no core, no controller) | the condition of 4.1 step 4; amendment texts 2 (third start) and 3; guide | Nine duties `VERIFIED`: vapour 9.475064366807675 mol/s at 320 kW, 10 within 1e-8 at the others. The two xfails of F1 pass. Vapour recycled, -350 and -400 kW: `VERIFIED`. `test_a2_two_failures...` expects three outcomes. A converging second start composes no third problem |
| **WO3** (cause 2; **Newton core: the user approves first**) | `newton.py`, one line in `contract.py`, 4.1 step 5, K03 (f) | Three-variable problem of `fix2.heated`, flag off: blocked at (3, +30), (10, +10), (20, +10); flag on: `CONVERGED`, accepted α [0.56, 1, 1], [0.5, 1, 1], [0.25, 1]. 400 of 400 random steps. BND-02 (R = x + 1), flag on: the result of flag off. Stoichiometric conversion reactor of section 6: `VERIFIED`. With H2O 0.9: today's first result, same bytes |
| **WO4** (cause 3; **phase controller's contract, D9: the user approves first**; after WO3) | `phase_routing`, the caught refusal, Amendment 15's D9 text | 35554.6637 and 35554.664 W: `CONVERGED`/`UNVERIFIED`, vapour 3.03e-8 and 4.31e-8 within 1e-10 mol/s. 35554.6635, .6645, .665, 35555, 35560 W: same bytes as today. A last start that fails raises the first refusal, same text |
| **WO5** (X27's branch, after WO3) | `last_start` from the first start with an external unit | G21: 3 of 3. The 400 rough starts: 275, listed as in section 7. Closing rule met after a held last step |

WO1 and WO2 can merge without WO3 and WO4. Without approval of WO3, G21 stays open and the stoichiometric recycle stays failed; without WO4 the refusal of cause 3 stays.

## 10. Gates

- **G1, F0:** `scripts/corpus_identity.py --check` PASS with today's counts (M1 50, M2 to M5 61, M6 85, M7 52, M8 105, M9 42) after every WO.
- **G2, ledger:** the digest of `ledger.py` taken at the branch's base and at the WO's head over `tests/f4 f5 f6 w3 x08 x09 x13 tx`: **0 converged runs moved**, iterations included; each failed run has the same bytes or now converges, and each of the latter is listed. In WO1 only the certificates of section 5 may move. A moved digit is a stop, not a re-pin.
- **G3, controls:** with the gate removed (flag on from the first start), 320 kW moves: the ledger sees it. With d'_B not set to 0, WO3's steep test fails.
- **G4, time:** a converged run costs nothing more (no extra compile). A failed run costs at most two more solves; today's six failing duties take 6.5 to 13.9 s, and 5.8 to 13.1 s when they converge.

## 11. Risks and open questions

| Question | Kind | Default |
| --- | --- | --- |
| A long cascade that fails now fails later: two more solves (`benchmarks/f6/scaling/probe.json`: 1058 s for one failed solve of 10 020 variables) | preference | accept; the work bound is fixed. Alternative: no last start above a size |
| One more Newton step after a held last step, so that the last step is a full one (4.2) | fact: a model where 1e-7 mol/s in a balance matters | no; the row tolerance is today's criterion and X27 has its closing rule |
| Should the result tell which start was used? Amendment 12 item 4 says no bundle member does | preference | no change; it matters more now, since a start may drop the hint |
| Does `RETRY` of the last start need `STAGNATION` or the second start's `BOUND_BLOCKED` too? | fact: a case that fails so | no: only the first solve's `BOUND_BLOCKED` |
| Steady states far from the start (section 7) | preference (scope) | not in X28F; a package of its own (continuation in the recycle) if G12 of X27 meets one |
