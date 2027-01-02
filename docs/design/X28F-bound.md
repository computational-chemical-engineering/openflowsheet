# X28F-BOUND: flows that reach zero in a Newton step

**Status: Accepted, Revision 3, 2027-01-02** (Decision Desk `ofs-09-solver-core`, option A; built and reviewed, `docs/reviews/X28F-review.md`) (design lane, `architect`; briefs `docs/briefs/X28F-BOUND.md`, `X28F-FIX1.md`). Branch `wp/X28F`. The user approves WO3 and WO4 before they are built: they touch the Newton core
and the phase controller's contract. Findings and causes: `docs/X28F_DECISIONS.md`. [M] = measured here; the scripts are in `docs/design/prototypes/x28f/`.

**Revision 3 [R3]** (orchestrator) takes the corrections of the second check (`docs/derivations/X28F-check.md`, "Revision 2", 365832467): a state after a refused one is judged too; the bound has its conditions; the temperature is named as not judged; the D9 rule asks tm < -1e-12; WO3 has two more tests. No rule is new. It also adds one notice, so that a result says when it came from the last start.
**Revision 2** follows the independent check of Revision 1 (40eeb11b3): `docs/derivations/X28F-check.md`, "the check" below. Its changes are marked **[R2]**: a converged state that a held step reached is judged
once more (4.2 step 6, K03 (g)); the held set's routing stands in fewer cases, and the result says so (4.4); five texts are corrected; WO3 and WO4 have more acceptance cases. WO1 and WO2 are as they were.

## 1. Problem and scope

K03 5.3 cuts a step that passes a bound; the variable lands on 0. When the next direction points out of the bound, the solve ends `BOUND_BLOCKED`. Three causes, all in the steady v2 route
(`run_v2_compiled`): (1) a phase leaves in a recycle, the answer is 0; (2) a reactant falls steeply, the answer is above 0; (3) near a phase boundary the held phase set and the routing's flash
disagree inside the flash's tolerance, and the run is refused. Also F4 and F5 of the decisions file.

**Out of scope:** the v1 routes, the PTC and Anderson cores, the dynamic route, the optimiser. They keep their rules and their bytes.

## 2. Constraints

- I1. **A solve that succeeds today keeps every byte** (state, attempts, counters, certificate). A run that fails today may move only by converging; else it reports the same first result.
- I2. No tolerance and no certificate check changes, and no acceptance test gets weaker. **[R2]** One gets stricter, in the last start only (4.2 step 6). No bound is crossed. An infeasible specification still fails.
- I3. Residual and Jacobian describe the same function (nothing here edits a row).

## 3. Decision

**One rule does not serve all three.** One *gate* does: everything new runs only after every start of today has failed. Behind it each cause has its own rule.

| Cause | Rule | Where | Core or controller |
| --- | --- | --- | --- |
| 1 | The start from empty tears (R-1252) for every flowsheet with a declared tear, not only with a `std.cstr` | `run_v2_compiled`, one condition | no |
| 2 | A *last start*: the first start's state again, in which a blocked step goes on with the blockers **held** at their bound. **[R2]** A converged state that a held step reached is accepted only when the Newton step from it is small | `solve_newton`, off by default | **Newton core** |
| 3 | In the last start the routing of the held set stands where its flash finds a part of that set and is itself within its tolerance. **[R2]** The point's stability entry says so | `V2Problem.phase_routing`, off by default | **ADR 0065 D9** |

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
| **[R2]** Trace at 0: always one more full step after a held last step | the stoichiometric reactor of section 6, whose flows are 0, ends `LINE_SEARCH_FAILED`: its next step is rounding (-1.6e-9 in an enthalpy flow) and no trial lowers the merit [M] |
| **[R2]** Trace at 0: judge only the flows that were held | 320 of 326 wrong states stay when the loop has a feed of its own: the held flow is within its tolerance, the loop's flow is not [M, `fed`] |
| **[R2]** Trace at 0: ADR 0018's terminal refinement as it is | where its step is abandoned it returns the first state `CONVERGED` (D4): that is the acceptance to be prevented. Its estimate uses the factorization from before the held step |
| **[R2]** Trace at 0: only tell the user | nothing in the result shows which 0 is a small number; the repair costs one Jacobian |
| **[R2]** Cause 3: the held set stands at every disagreement (Revision 1) | with the last start alone, at 340 to 400 kW, it also stood where the flash is sure of one phase (tm +0.11 to +0.22) [M]; with one phase against another one the whole stream would change its port |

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

**[R2]** `Problem.hold_blocked: Mapping[str, float] | None = None`; `None` is off. On, it gives the tolerance of step 6 by variable id. `V2Problem.hold_blocked` is `None` unless `last_start`; then it holds every variable whose
kind is in `models.lifted_tolerance.KIND_TOLERANCE` (flow 3.1e-8 mol/s, temperature 1e-6 K, heat rate 1.01e-3 W, pressure 1e-2 Pa), at that value. No new constant. `contract._Run.attempt_problem` passes it with `getattr(..., None)`, as it does `exact_columns`.
At the one place where α_max = 0 ends the attempt:

1. B = {i : x_i == lo_i and d_i < 0}, d the direction as taken after the release and 5.3 (c) to (e).
2. Flag off, or d = 0 outside B: `BOUND_BLOCKED`, as today.
3. d' = d with d'_B := +0.0; the step record's entries of B := 0. α_max and the landing are `_bound_aware_step(x, d', ...)`. **[R2]** If α_max is still 0 the attempt ends `BOUND_BLOCKED`. That happens only from a start below its bound; the v2 route has none, since `_check`
   refuses such an opening. **[R2]** 5.3 (c) and (d) apply to d' as they are, for another reason than in K03: d'_j = 0 is not the exact step of a held flow, but the flow does stay at 0 in this step, so a row that reads only x_k and flows that stay at 0 closes at x_k = 0. Such a flow lands on 0
   with the first trial, also at α_max < 1, where x + α d' is not 0 (`tie` of the check: α_max = 0.1, two outlets land). This is a chosen trial, not a Newton step. 5.4 judges it, and the halved trials lie on x + α d'.
4. The line search and its merit test are unchanged. The accepted event's `message` is `held(<ids of B>)`.
5. No trial accepted: the attempt ends `BOUND_BLOCKED` at the same x. `blocked_by` is of d; **[R2]** `blocked_direction` is `_blocked_direction(d)`, today's record with +0.0 on Z*, and not the raw d, since the contract's `_exact_blockers` reads those zeros. The contract's restarts (`blocked`, `kernel_disagrees`)
   then read it as today. **[R2]** One restart is not asked: where all trials of a held step meet a phase wall, the end is `BOUND_BLOCKED` and not `LINE_SEARCH_FAILED`, so the restart at a phase wall after a stall does not act. That is meant: at this x the core of today is blocked too. Every other end is unchanged.
6. **[R2] The state after a held step.** When every row passes (5.2) at an iterate that a held step reached, the attempt does not close yet. J and the direction are formed at that iterate, and B and d' as in steps 1 and 3 (B may be empty).
   If |d'_j| <= τ_j for every variable j of `hold_blocked`, the attempt closes `CONVERGED` there. Else the iteration goes on: first the budget and the stagnation test of this iterate, then the step d' by 5.3 and 5.4, without a second factorization.
   **[R3]** Once a state was refused here, every later iterate of the attempt that passes 5.2 is judged in the same way, whatever step reached it. Before that, an iterate that a step without a hold reached closes by 5.2 alone, as today; so does the opening.

**Why it is right when the flow belongs above 0.** The blocked row is f - g(T) = 0 at f = 0. The direction points out because g is linearised at a T that has gone only a part of its way. With f held, T takes its full step; then the same row gives d_f = +g(T) > 0 and f leaves the bound.
**When the flow belongs at 0** it stays there: the row must close with f = 0, by the unchanged convergence test.
**When no state exists [R2]:** the last start fails, and the run reports its first result (4.1 step 6). The merit can fall all the same: with F = (a + 1, exp(b) - 1) from (0, 3) the rule takes five held steps to b = 0.005 and is then blocked, where today's core is blocked at b = 3. Nor is d' always a
direction in which the merit falls: with F = (a + 1, 10 a + b + 1) at (0, 0) its slope is +9. There the merit test refuses every trial, and the end is today's (`nothing` and `ascent` of the check).

**Why step 6 [R2].** A held step leaves the rows that read B open by up to their tolerance r, and a loop that returns all but a part p of a flow makes r/p of it. With r = 1e-9 mol/s and p = 1e-3 the core of Revision 1 accepted the trace at 0, where it is 9.1e-7 mol/s; the certificate has the same row tolerance and passes it.
d at the accepted state is the distance to the solution to first order, with the gain of every loop in it. **[R3]** So |d'_j| <= τ_j bounds the error of that state by 2 τ_j for every judged variable, *if* a solution inside the bounds lies near enough for the linearisation and J is regular (derived in the second check, 1). τ_j is the number by which ADR 0018 D2 judges the same quantity. Every variable with a τ is judged, not only the held ones, because the loop behind a held flow can carry the error.
**[R3] Not judged: the temperature of a stream on the v2 route.** A stream there carries its enthalpy, and `specific_enthalpy` has no entry in `KIND_TOLERANCE`. In the judged reactor states that entry of d is at most 1e-7 J/kg [M, the check]; no wrong answer was found, and the rows keep their tolerance.
**[R3] Why the state after a refusal is judged too:** where a row is not linear in the trace, one full step from 0 can land far off and still pass the rows: 22 of 98 refused states of the check's form `sink`, worst 2.7e-4 mol/s. With it: 0 of 22. Measured with `last.py` [`after`]: the three forms, the 400 random steps, G21, the 64 reactor runs and the duties end as with Revision 2, and the 400 rough starts with the same seeds.
*A flow whose answer is 0* has d_f = 0 or a rounding step far below τ: 1e-32 to 1e-15 mol/s in the reactors with H2O = CO [M]. *It does not look at* an entry d_i < 0 on a bound: the rows ask for a flow below 0 by less than their tolerance, and no state inside the bounds is nearer: true where the row's slope has the sign of a loss; for a self-accelerating rate the state is within the row tolerance and the root can be elsewhere. Such a wish can move another variable by more than its τ;
then the step goes on, may find no trial, and the run reports its first result. Not met in 64 reactor runs with H2O short by up to 1e-7 or over by up to 1e-8 mol/s.

| [M] `last_cases.py`, `second.py` | Without step 6 | With step 6 |
| --- | --- | --- |
| Purge 1e-3, row 1e-9; purge 1e-2, row 4e-7 mol/s | 0 for 9.05e-7; 0 for 3.81e-5 | 9.05e-7; 3.81e-5, one step more |
| 3000 random loops of each of three forms: converged; states with a flow held at 0 and the loop's flow off by more than 3.1e-8 mol/s | 3000 each; 177, 177, 326 (worst 3.1e-3) | 3000 each; 0, 0, 0 |
| 400 random steps of T: converged; balance open | 400; 3.8e-7 | 400, 82 judged, 22 went on; 2.6e-8 |
| G21, three cases; 400 rough starts of X27 | 3; 275 | 3, same α; 275, the same starts |
| Nine duties of section 6, both orders of starts | 9; 7 with the last start alone | the same: 9; 7. No state is judged: no last step is held |
| Stoichiometric reactor; the same returning 0.5 to 0.999 (64 runs) | `VERIFIED`; 27 `VERIFIED` (14 by the last start), 37 fail | the same ends; 12 judged, none went on; largest ratio abs(d'_j)/τ_j 4.6e-5 |

*Not touched:* a state reached by a full Newton step can have the same error (114 to 116 of the same 3000, no flow at 0). That is every solve of today (section 11).

**Termination.** Every accepted step, held or not, lowers the merit by the factor of 5.4, so no state returns. The iteration budget, the stagnation rule, the attempt budget and the list of used signatures count as in any solve; **[R2]** each time step 6 goes on it uses one iteration. One last start per run.
**[R2]** One condition: a flash has no such budget. A flash that does not end is outside every budget of the solve (section 7).

**When it must not act:** with the flag off; at α_max > 0; on a component the release has set to 0.

**What it costs the balances.** A held step is no Newton step on B, so linear rows that read B open by -J_B d_B until the next full step. X27's law B_new = (1 - α) B does not hold over a held step. **[R2]** When the held step is the last, step 6 leaves the balance open by 2.6e-8 mol/s at most in 400 random steps
(3.8e-7 without it), below X27's limit of 3.1e-8. X27's closing rule (5.3) stays: step 6 bounds each flow and not their sum.

### 4.3 Empty tears for every tear (cause 1)

**Why it is right.** When the phase that is recycled leaves, the recycle's answer is 0 and the empty start is the answer: the third solve takes 0 iterations at 340 to 500 kW. When the recycle belongs above 0, the empty start is one more start, judged by the same solve and certificate.
**When it must not act:** before the second start has failed, and without a discarded tear state. **Termination:** one propagation, one compile and one solve per run.
**What it drops:** the hint. With several steady states it may find another one than the hint meant. This is possible only for runs that fail today.
**[R2] When that can happen** (the check, 7): a loop that returns a part of one outlet of a flash or of an equilibrium unit has the states of that unit on the feed alone, one state at a given duty and pressure. So cause 1's cases are safe, and that unit on the feed alone is their independent answer (section 10).
Several states need a rate law: `std.cstr` has the empty start today, `std.pfr` gets it new. For a `std.pfr` with three steady states the check found no case where the new start opens and leads to another one. The result has the notice `steady_state_not_unique_checked` when a unit has a rate law; that the hint was dropped is told by the notice `empty_start_used` (WO2b), not for a flowsheet with a `std.cstr`, which had this start in 0.8.0.

### 4.4 Routing of the held set (cause 3; `V2Problem.phase_routing`)

**[R2]** With `last_start` set, the answer is `Routed` with the open assignment and the routing's own `near_threshold` when all of these hold; else it is the flash's routing, as today:

- the open assignment assigns exactly the phases of the held set (`set(assignment.order) == set(model.signature(point))`);
- the flash's phases are a proper part of the held set: the flash has dropped a phase that the point holds;
- the flash's own answer is within its tolerance on the wrong side: `result.stability.near_threshold` (|tm| <= 1e-8) and `tm_min < -1e-12` **[R3]**: nearer to 0 its sign is rounding (5 of 114 comparisons near a critical point, tm -2e-16 to -4e-16, where the flash was the nearer one).

It acts at every use of `phase_routing`: re-seed, opening, closure. Each call first removes the point from `V2Problem.within` (a dict, empty at the start) and, when the rule acts, writes `within[point] = result.stability.tm_min`. The closure's call is the last one, so after a converged solve `within` has the points where the flash still disagrees.

**Why it is right.** D9's routing says which phase goes to which port. For a phase that the point holds and the flash does not report, only the open assignment says so. Whether the set is right is not the routing's question: the closure asks that first and is unchanged: no phase outside the set may have tm < -1e-8, and no amount may be below 0.
**[R2]** Revision 1 gave -9.58e-9 as the closure's tm. It is the tm of the flash's *one-phase* answer; the closure's report of the held set has none, since no phase is left to try. That number is the reason for the rule: tm < 0 says that the one phase is not stable and the second phase belongs there; the flash leaves it out because it is within its tolerance.
So the held set, with both amounts above 0 and its equilibrium solved, is the better answer and the flash's the one within tolerance. **[R3]** It is as exact as its own solve, which near a critical point can be off by 2e-3 mol/s [M, the check].
**When it must not act:** with the flag off; when the sets agree; after the set changed (the open assignment is then of another set); **[R2]** when the flash is sure, or its tm is not below 0 (tm is +0.11 to +0.22 at 340 to 400 kW in the last start alone; the flash's routing gives the same `VERIFIED` ends there [M]); **[R2]** when it is one phase against another one. **Termination:** it only removes restarts.

**[R2] What the result says.** In Revision 1 nothing told that the flash finds another set. `_phase_report` now reads `within`: the point's `phase_stability` entry takes `tm_min` = the flash's value and `near_threshold` = true. The certificate then lists the limitation that exists for this (ADR 0007 D2.4):
`near_threshold`, check `phase_admissibility.<point>.stability`, value -9.58e-9, threshold 1e-8 [M]. No new field, code or check. Every other run has `within` empty and keeps its bytes.

**[R2] Ruling: such a result can be `VERIFIED`, always with that limitation.**
- The state passes every row, the closure's test and the verifier's own stability and routing checks, as any other. By the sign of tm it is the better one of the two answers.
- The state next to it is treated so today: at 35554.6635 W the one-phase answer is `VERIFIED` with the same limitation, value -9.71e-9 [M]. One quantity in one band gets one word.
- D2.4 gives the flag its meaning: it lowers no status, and the same verdict on another machine is promised only where no quantity is flagged. That is the case here: the number of phases is decided within the tolerance.
In the cases measured the word is `UNVERIFIED`, from the rank test (`ILL_CONDITIONED`) alone.

## 5. F4 and F5

- **F4, ruling: repair.** In `verify/v2_certificate.py::compiled_checks` the line `self.state_sha256 = residual.state_sha256` moves to directly after the residual call, above the status test. Every residual answer has the hash (`casadi_backend._identity`), and K04 assertion A02 asks for it, so no
  specification changes. *Identity:* only certificates of a state whose residual the verifier cannot evaluate move: `certificate_id` from `cert-v2-` to `cert-v2-<12 hex>` and `target_state_sha256` from empty to the hash, hence their content hash. Status and checks do not move. These are not only certificates of failed runs: a converged solve whose certificate is `FAILED` because the verifier's residual refuses its state moves too (found by WO1's ledger: a test that poisons the store). No file under `tests`,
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
| X27, 400 rough starts | 273 (101 blocked) | **275 (99 blocked): see section 7**; new: seeds 84 and 229. **[R2]** All seeds that fail: `rough_seeds.json` |
| X28-F2: 35554.6637, 35554.664, 35554.6645 W | refused, refused, `CONVERGED`/`UNVERIFIED` | all `CONVERGED`/`UNVERIFIED`, vapour 3.03e-8, 4.31e-8, 6.43e-8 mol/s; **[R2]** the first two with the limitation `near_threshold` |
| `std.conversion_reactor`, X = 1, half recycled, H2O = CO exactly (2 hints) | 0 of 2, `BOUND_BLOCKED` | 2 of 2, by the last start; empty tears do not help |
| The same with too little H2O: no state without a negative flow (4 runs) | `BOUND_BLOCKED` | `BOUND_BLOCKED`, the first result |
| `std.cstr`, steep laws, alone and in a recycle (36 runs) | 36 converge, 17 after a blocked first solve | 36, by the same starts |

### The no-op proof
*By construction.* The flag is off in every problem of today's starts, and each new branch stands behind `if problem.hold_blocked`, `if self.last_start`, a later start that has failed, or an exception that today ends the run. `newton.py`, `contract.py` and the route are in no identity hash
(not in F0's M9 list, not in `COMPILER_MODULES`).
*Shown on the prototypes* (`ledger.py`: one digest per run over state, attempts, iterations, counters, flags and certificate, with and without the new starts): `tests/f6` `test_repropagated_start` and `test_cycle_start`, `tests/x13` `test_x13_second_start` and `test_x13_recycle`, `tests/w3` `test_w3_start_rules`,
`test_w3_conversion_state` and `test_conversion_reactor`, and the first 290 s of `tests/f5/test_boundary_diagnostics`, `tests/f6` `test_route_derived`, `test_controllers_interacting` and `test_coverage_cases`: 208 runs, **164 converged today, 0 moved**; 44 failed today, all end
with the same bytes. One test fails, and must: `test_a2_two_failures_report_the_first_unchanged` counts two solves, now there are three.
*Not behind a gate:* F3 (`phase/contract.py`, the guard of the closure) acts in every solve. In the base a `DomainError` in the closure of the second start of a tank was dropped without that start's attempts; now its failed result is merged. A tank that converges by its third start after that keeps its state and certificate and reports other attempts [R, the review; no such case was built].
*Not shown here:* F0 and the full v2 suites on the built code (gates G1 and G2).
**[R2]** The 208 runs were not repeated for Revision 2. Its new rules stand behind the same flag and only refuse or narrow what Revision 1 accepted there, so the 164 converged runs cannot move by them; G2 measures it.

## 7. What is not solved

- **[R3]** One component with a trace of another (1e-6 mol/s of VC in 10 of EDC), a vapour of 3e-8 to 1e-6 mol/s: `ACTIVE_SET_CYCLING` today and with the rules [M, the check].
- **[R2] The 125 rough starts of X27 that still fail.** All 125 have one steady state only, with a CO inlet of 2.2 to 100 times the feed's (the check, 6); all 75 starts with a steady state near the feed converge. Revision 1 said that they are "not a fault of the bound". For 61 of the 125 that is not shown:
  another step rule reaches the steady state from the same start or from the failed end (44 without lower bounds, 23 with least-squares steps that keep every bound and only lower the merit, 61 by one or both). For the other **64** no evidence against it was found. Revision 1's "a method that only lowers the merit cannot leave it" is wrong for the 23.
  This changes no rule: 275 is the result of this one, and `least` of 3.1 gives 283. G21's three cases are closed; "400 of 400" is the wrong gate.
- A phase that leaves in a recycle where the rest of the recycle stays: the empty start is then only another start. Not tried: a heater, a second flash or a reactor in the loop.
- A run with several steady states may end at another one than the hint (4.3). No case is known.
- Near a phase boundary (cause 3) the result stays `UNVERIFIED`, as the duties beside it.
- The flash that did not end in 40 s (`phase/multiphase.py::_fallbacks`, decisions file) is not met by these rules in any run here; its fault stays. **[R2]** No budget of the solve ends it, and the new starts bring new states to the flash.
- `std.pfr` and the equilibrium reactors were not tried. **[R2]** The check tried one adiabatic `std.pfr` in a loop with the empty start: it did not open or was blocked.
- **[R2]** A trace in a nearly closed loop after a full Newton step (4.2, "not touched"; section 11).

## 8. Texts to amend

1. **[R2] K03 5.3, new paragraphs (f) and (g):**
   "**(f) Held blockers.** A problem may give `hold_blocked`, a tolerance by variable id (default none: the core without (f) and (g), bit for bit). Where α_max = 0 after the release and (c) to (e), let B be the components with x_i == lo_i and d_i < 0. If d has a nonzero entry outside B, the step taken is d with d_B := +0.0, its
   record's entries with it, and α_max and the landing set are those of this step. (c) and (d) apply to it: there an entry 0 of a component of B means that it stays at its bound in this step, not that its exact step is 0, so a landing by (c) or (d) is a chosen trial and not the exact Newton step. If α_max is 0 again, the attempt ends
   `BOUND_BLOCKED`. 5.4 judges the trials unchanged. Where no trial is accepted the attempt ends `BOUND_BLOCKED` with the blockers of d and the direction that a blocked attempt records today (d with +0.0 on Z*). No bound is crossed and no tolerance moves.
   **(g) The state after a held step.** An iterate that a step of (f) reached and that passes 5.2 closes the attempt only if the step d from it, formed by this section with its components B at +0.0, has |d_j| <= τ_j for every j of `hold_blocked`. Otherwise the iteration goes on with that step, **[R3]** and every later iterate of the attempt that passes 5.2 is judged in the same way. Every other iterate closes by 5.2 alone. (g) comes before ADR 0018's refinement.
   *Scope of both:* the Newton core's. The v2 route sets `hold_blocked` in its last start only (ADR 0065 Amendment 15), at the values of `KIND_TOLERANCE`."
2. **ADR 0065, Amendment 15** (WO2 writes its first sentence, WO3 and WO4 add the rest): "*Item 4 of Amendment 12 continues:* When the second start gave no converged result and the first start discarded the state of a tear, a third start follows, with the tears empty (X13-rulings 12), for every flowsheet. When the first solve ended `BOUND_BLOCKED` and no start converged, or when it was refused
   `reactivation_seed_unavailable`, one last start follows: the first start's state on a fresh compile, with K03 5.3 (f) and (g) and the next rule. A result is used only when it converged, and then it has the notice `last_start_used`; else the run reports the first, or its refusal, unchanged. *D9:* **[R2]** in the last start the open assignment stands where it is of the held set, the flash of the routed point finds a proper part
   of that set, and the flash's least tm is below -1e-12 and within its tolerance. The stability test at closure judges the set. Where this is so at the end, the point's stability entry takes the flash's tm and `near_threshold`, so the certificate has that limitation; its status does not change."
3. **X13-rulings 12 rule 1, X13-spec 3.2, ADR 0082 Amendment 1-8:** "the flowsheet has a `std.cstr`" goes, with a pointer to Amendment 15.
4. **Decision register:** one entry for the third start (amends R-1252), one for the last start with (f), **[R2]** (g) and the D9 rule (the ruling of 4.4 on `VERIFIED` included), one for F4 and F5 (extends DECISION W3-RV3-1). Each with the rejected options of 3.1.
5. **X27 design:** F9 and G21 point here; 5.3 gets the last paragraph of 4.1; the law of claim 4 gets the exception of 4.2, **[R2]** with (g)'s bound per flow. That text is X27's to edit.
6. **Guide** (`docs-site/guide/generic-units.md`, recycle paragraph): the empty start holds for every recycle. **[R2]** With WO4, one sentence: "`near_threshold` on a point's stability check means that the number of phases there is decided within the tolerance: the flash alone may find one phase less."

## 9. Work orders (in this order)

| WO | Scope | Acceptance, fixed before the run |
| --- | --- | --- |
| **WO1** (F4, F5; before the branch merges; no approval needed) | `verify/v2_certificate.py`, `v2_compiled_run.py::_own_start`, tests | The strict xfail of `test_f3_the_session_writes_a_failed_run_that_replays` passes: `exact_replay`, `MATCH`. 3 MW: `EVALUATION_ERROR`, `start: drum: ...`, 0 attempts, `FAILED`, `target_state_sha256` equal to the state's. 800 and 900 kW: outcome and message as at 122dbba9e |
| **WO2** (cause 1; no core, no controller) | the condition of 4.1 step 4; amendment texts 2 (third start) and 3; guide | Nine duties `VERIFIED`: vapour 9.475064366807675 mol/s at 320 kW, 10 within 1e-8 at the others. The two xfails of F1 pass. Vapour recycled, -350 and -400 kW: `VERIFIED`. `test_a2_two_failures...` expects three outcomes. A converging second start composes no third problem |
| **WO3** (cause 2; **Newton core: the user approves first**) **[R2]** | `newton.py`, one line in `contract.py`, 4.1 step 5, K03 (f) and (g), register, **[R3]** the notice `last_start_used` (catalogue entry, run report, generated message pages) | **[R3]** *Notice:* every converged result of the last start has `last_start_used`, whether or not a step was held; no other result has it. *Steep:* three-variable problem of `fix2.heated`, off: blocked at (3, +30), (10, +10), (20, +10); on: `CONVERGED`, accepted α [0.56, 1, 1], [0.5, 1, 1], [0.25, 1]. 400 of 400 random steps, balance open by at most 3.1e-8. *(g):* the two purge cases of 4.2: 9.0523e-7 and 3.8146e-5 within 1e-12 mol/s, α [0.2033, 1, 1] and [0.224, 0.0, 1, 1]; the 3000 `fed` loops: none with a flow at 0 and the loop's flow off by more than 3.1e-8. **[R3]** `sink` of `check/last_loops.py` (2000 draws, seed 5): 0 wrong states after a held step or after a refusal (without the last sentence of (g): 22). A case where only a temperature is off: refused.<br>*Must not converge:* BND-02 (R = x + 1), on: the result of off. `ascent` (F = (a + 1, 10 a + b + 1), a >= 0, from (0, 0)): `BOUND_BLOCKED`, no accepted step, merit 1. H2O 0.9: today's first result, same bytes. *v2:* the stoichiometric reactor of section 6: `VERIFIED`, its flows against the same reactor without the loop within 1e-8 mol/s. <br>*Seeds:* `last_cases.py` with the built core and X27's harness (branch `wp/X27`): new 84 and 229, and every seed of `rough_seeds.json` fails with the same outcome. Controls: G3 |
| **WO4** (cause 3; **phase controller's contract, D9: the user approves first**; after WO3) **[R2]** | `phase_routing`, `within`, `_phase_report`, the caught refusal, Amendment 15's D9 text, guide | 35554.6637 and 35554.664 W: `CONVERGED`/`UNVERIFIED`, vapour within 1e-11 mol/s of the line through today's 35554.6645 and 35554.665 W (3.0308e-8 and 4.3057e-8), and the limitation `near_threshold` on `phase_admissibility.drum#drum.stability` with -6.747e-9 and -9.585e-9. 35554.6635, .6645, .665, 35555, 35560 W: same bytes as today. 340 to 400 kW, the first start's state solved on a problem with `last_start` set: `VERIFIED`, `within` empty.<br>A last start that fails raises the first refusal, same text. A test of the rule by itself: with the flash's set larger, different, or tm >= -1e-12, the answer is today's |
| **WO5** (X27's branch, after WO3) | `last_start` from the first start with an external unit | G21: 3 of 3. The 400 rough starts: 275, **[R2]** by the seed list. Closing rule met after a held last step |

WO1 and WO2 can merge without WO3 and WO4. Without approval of WO3, G21 stays open and the stoichiometric recycle stays failed; without WO4 the refusal of cause 3 stays.

## 10. Gates

- **G1, F0:** `scripts/corpus_identity.py --check` PASS with today's counts (M1 50, M2 to M5 61, M6 85, M7 52, M8 105, M9 42) after every WO.
- **G2, ledger:** the digest of `ledger.py` taken at the branch's base and at the WO's head over `tests/f4 f5 f6 w3 x08 x09 x13 tx`: **0 converged runs moved**, iterations included; each failed run has the same bytes or now converges, and each of the latter is listed. In WO1 only the certificates of section 5 may move. A moved digit is a stop, not a re-pin.
  **[R2]** *Each newly converged run is compared with an independent answer*, flows within 1e-8 mol/s: a loop around one flash or equilibrium unit, with that unit on the feed alone (`second.py alone`: 340 to 500 kW give 10 mol/s and no liquid; the vapour recycled at -350 kW gives 9.99079360747610 and 0.00920639252390 mol/s, the loop the same to 1e-13);
  a reactor of given conversion, with the same reactor without the loop (the stoichiometric one: 1.05 mol/s of CO2 and of H2 leave, CO and H2O 0, in both); cause 3, with the line through the duties that converge today; X27's seeds, with the roots of the CO balance (`check/rough_roots.py`, 2e-4). A run that fits none of these gets a hand balance; until it has one the WO is not accepted.
- **G3, controls:** with the gate removed (flag on from the first start), 320 kW moves: the ledger sees it. With d'_B not set to 0, WO3's steep test fails. **[R2]** With 5.4's merit test off for held steps, `ascent` takes a step and ends at merit 50.5: its test fails (the cases of Revision 1 all pass, so this is the test of that guard) [M, `check/mutants.py`].
  With (g) off, the purge cases end at 0: fails. With (g) on the held flows only, 320 `fed` loops are wrong: fails. With (g)'s tolerances at 0, the stoichiometric reactor fails. **[R3]** Each of the second check's four wrong versions (flows only; the Jacobian from before the held step; B judged too; a refused state's successor not judged) fails at least one test. With Revision 1's D9 rule, the test of the larger tm fails.
- **G4, time:** a converged run costs nothing more (no extra compile). **[R2]** (g) costs one Jacobian and one factorization per judged state, in the last start only. A failed run costs at most two more solves; today's six failing duties take 6.5 to 13.9 s, and 5.8 to 13.1 s when they converge.

## 11. Risks and open questions

| Question | Kind | Default |
| --- | --- | --- |
| A long cascade that fails now fails later: two more solves (`benchmarks/f6/scaling/probe.json`: 1058 s for one failed solve of 10 020 variables) | preference | accept; the work bound is fixed. Alternative: no last start above a size |
| **[R2]** The same error after a full Newton step in a nearly closed loop (4.2): every solve of today can end so. **[R3]** On the public route, `VERIFIED` today: a trace off by up to 1.7e-7 mol/s at purge 1e-3 and 2.6e-6 at 1e-4 [M, the review], at most 8 % of itself in the check's sample, +2841 % in the review's. ADR 0018's `newton_refined` is the means that exists; the v2 route does not use it | preference (scope): it moves the bytes of runs that succeed | not in X28F; a card of its own. Until then the row tolerance stays the criterion |
| **[R2]** Should (g) also look at a state that passes at the opening of a later attempt? | fact: a case | no: K03 5.2, a root passed in needs no step |
| Should the result tell which start was used? Amendment 12 item 4 says no bundle member does | preference | **[R3]** for the last start: yes, by the notice `last_start_used` (WO3; Amendment 15 says so). It is only on results of runs that fail today, so no present result changes. For the third start, which drops the hint: yes too, by the notice `empty_start_used` (WO2b), where the flowsheet has no `std.cstr`. One with a tank has had this start since 0.8.0 and the notice `steady_state_not_unique_checked`; its bytes stay |
| Does `RETRY` of the last start need `STAGNATION` or the second start's `BOUND_BLOCKED` too? | fact: a case that fails so | no: only the first solve's `BOUND_BLOCKED` |
| Steady states far from the start (section 7) | preference (scope) | not in X28F; a package of its own (continuation in the recycle) if G12 of X27 meets one |
