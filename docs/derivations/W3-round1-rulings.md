# W3-round1-rulings: the panel's defects, one ruling each (W3 design round 1, architect)

Design lane (`architect`), brief `docs/briefs/LINE07-W3-R1.md`, at `wp/W3` 59c1747d. Rules: `docs/LINE07_RULES.md`.
Findings are the entries of `docs/W3_DECISIONS.md` named per item. Probes (scripts under 200 lines, diagnostics only,
**not gate evidence**) are in `~/.cache/line07/w3r1-probes/`, logs `~/.cache/line07/w3r1-p{1,1b,2,3}.log`; run as
`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:. python <probe> ...` from the worktree. "Inferred" marks a statement not
run. Nothing here changes a registration (HR, PB, VCM) or a tolerance.

## 0. Summary

Three defects explain items 1 to 4; the rest are independent.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| 1 | A **start-rule defect**, not the bound policy and not the seed: the drum whose ĥ is pinned by a derived T target opens adiabatically (Q0 = 0), 2.599e6 W off its own X-form row. Start it at its target. HR registration unchanged. A 0-iteration stop is not a Q7 result. | R1-1, R1-2 |
| 2 | Different mechanism from 1: a phase vanishing inside a two-phase attempt, its amounts landing on the bound one at a time while the kernel at x still sees two phases. Re-measure after R1-3 (the drum opened at 379.64 K, a symptom of item 3's defect); build the vanishing-slot conversion only if the block remains. | R1-3, then R1-4 (conditional) |
| 3 | Keep the PH bisection; the defect is the **TP flash at 380.0 K** (z = F9, P ≈ 1.09e6 Pa) raising `root_absent` from the unrestricted path. `root_absent` from a bisection midpoint is never a valid outcome of the requested state. | R1-3 |
| 4 | Same root cause as 3 (measured): every trial past the boundary has the indicator flagged, the kernel's PH flash raises that `root_absent`, the screen reads it as a refused (invalid) trial, so no wall candidate is ever recorded and Newton stalls at P*. | R1-3 |
| 5 | The carrier exists; the C > 1 near band's **lower edge** (1e-9) drops PB-C's 4.5e-11. Near at C > 1 := \|tm_min\| ≤ 1e-7. | R1-5 |
| 6 | The **map** is wrong, the note is right: on a converged run `indicator_untracked` means ambiguous only where the closure did not answer for that point. | R1-6 |
| 7 | Fix in the method: at n_j = +0.0 exactly, the ideal-mixing term contributes 0 to ∂s/∂n_j in `cubic.pr-v1`. No dormancy layer, no machine-row change. | R1-7 |
| 8 | Type it: a `CompileRefusedError` after admission is the run's typed refusal; re-pin the two tests. Not blocking W3. | R1-8 |
| 9 | Accept W3-WO5-1, W3-WO5-F3 (to WO7), W3-WO4-F1 (as built); W3-WO5-F2: A13 reads the drum's routed vapour outlet. | none |

## 1. Item 1: HR `BOUND_BLOCKED` at 0 iterations (W3-WO13-F2, W3-WO9-F2)

**Mechanism (measured).** `_flash_start` (`application/v2_compiled_run.py:1233-1290`) sets Q = `fixed.get(duty, 0.0)`
and ĥ_D = ĥ_1 when Q = 0: the HR drum (T mode through sheet C3's `{derived: T}`, no duty specification) opens at the
adiabatic mixing state. Its X-form row `t_drum#xform` = ṁ_D ĥ_D − Ḣ^TP(n_D, 330 K, P_D) (`units_v2/compile.py:22-35`)
is then 2.599196e6 W at x0. The probe's patched start (p1) computes exactly that gap: Q0 = −2.599196e6 W (h_in
−3.696087e4, h(T_D) −3.024106e5 J/kg). The first Newton direction from this inconsistent x0 linearizes the drum's
split across a latent-heat-sized enthalpy change, and its h5 entries for VC and HCl come out negative (−160.6, −14.0
at φ = 0.1) where they sit on their bound 0, so `newton.py:369` ends the attempt before a step.

**Not the seed, not the bound policy.** With the drum started at its target (probe p1, same hint, same bounds, same
policy) the first direction at h5 is positive at every φ: (HCl, VC) = (+180, +450) at 0.1, (+1980, +4950) at 0.01,
(+1.998e4, +4.995e4) at 0.001; no `BOUND_BLOCKED`. φ = 0.1 then converges **VERIFIED, 3 attempts, 6 iterations,
38.0 s**, h5's VC 120.349567 against the closed form 120.349567 (relative 4.1e-9), largest molar-flow row 2.8e-13.
A positive seed for VC and HCl would only turn the 0-iteration block into an iteration-1 landing (the NC run already
does that); changing the bound policy (projection) was rejected in ADR 0015 for moving K03 trajectories and is not
needed.

**Second defect, exposed by the fix (measured).** At φ = 0.01 and 0.001 the run then ends job `unsupported` with a
material `DomainError` text: `t_drum#xp: removed FLUID.2: amount fraction 4.04e-14 (the set changed)` (φ = 0.01, at
the trial landing h5's EDC on 0, iteration 3) and `the spec is outside the T box (240.0, 800.0)` (φ = 0.001). A
`DomainError` is a trial that cannot be evaluated (`compile/spec.py:103-109`, K03 §5.5: the step halves), and a set
change at an iterate is a phase event for the contract; neither is ever a run-level `unsupported`. Where it escapes
was not traced (the backend returns `invalid_trial_state` for a recognised domain error and `error` otherwise,
`compile/casadi_backend.py:455-462, 512-520`; candidates: a status `error` closing as `EVALUATION_ERROR`, or the
Jacobian at an accepted iterate re-solving the XP point with a different set test than the residual did).

**Ruling.** (a) The route starts a routed drum whose ĥ is pinned by a derived specification at that target (R1-1).
(b) A material `DomainError` at a trial or iterate on the v2 route ends as a typed contract result, never `unsupported`
(R1-2). (c) The HR registration does not change: panel §4 already states the x0 this start produces (drum two-phase at
T_D, β0 = 0.3514). (d) A 0-iteration stop from an inconsistent start is a start-rule defect (cycle-start §6's P1
class), not a Q7 result. Q7 reads only a run that starts consistent and ends in a typed core outcome after at least
one iteration; if φ = 0.01 or 0.001 still fails after R1-1 and R1-2, that failure is the Q7 result and is recorded
`failed`, never re-registered.

**Identity.** Only revisions with a derived target on a routed drum start differently; those exist only on `wp/W3`
since W3-WO13 (inferred; F0 decides). `v2_compiled_run.py` is not in `COMPILER_MODULES`: no `model_version` moves.
`tests/f6/test_route_derived.py` C1 compares the route with the hand assembly from the route's own `_start`, so it
stays bitwise; its bounded comparison with `run_t` must stay within its existing bound.

## 2. Item 2: PB-B hint `BOUND_BLOCKED` at iteration 1 (W3-WO8-F3)

**Measured (p2).** The blocked variable (index 18) is at 0.0 with direction −1.34e-3; `phase_amounts` maps it to
`D#drum`'s FLUID slot, which still holds 0.1201 mol/s; the kernel at x1 reports FLUID+FLUID.2 (it agrees with the
frozen set), so `kernel_disagrees` gives nothing and the attempt is terminal.

**Different mechanism from item 1.** Item 1's blockers are stream amounts on their bound *at x0* from an inconsistent
start. Here a phase is vanishing (the solution is one-phase liquid, 1198 τ_tm inside): the bound-aware α_max < 1 is set
by the first of the vapour slot's components to reach 0, which also shortens the linear valve rows, so the drum's
inputs stop short of the boundary and the kernel still finds two phases. The screen's `amount` test (any amount < 0,
`phase/contract.py` screen) can never fire because bounds land amounts exactly on 0, and the v2 path's `blocked` hook
returns `None` by design (`phase/contract.py:661-664`). The legacy contract read such a block as a disappearance
(`docs/derivations/S02-spec.md:469`; ADR 0044 context); the v2 path has no equivalent.

**But first item 3.** F3 records that this drum *opened at 379.64 K* from a hint at 277.27 K, at the same mixture and
pressure range where item 3's flash fails near 380 K. Inferred: x0 itself is a flash artefact. **Ruling:** re-measure
PB-B hint after R1-3. Only if it still ends terminal `BOUND_BLOCKED` with an `amount:<point>:<label>` observation and
kernel agreement, build R1-4's vanishing-slot conversion (§8). Until then R5.A3 and A10[PB-B hint] stay strict xfails,
re-pointed at R1-3.

## 3. Items 3 and 4: the flash at 380.0 K (W3-WO8-F4, W3-WO13-F3; W3-WO8-F2)

**Measured (p2, p3), PB-D prop.** Over its 23 iterations the drum's indicator flagged 80 trials, all at P < P*. At
each, the kernel (`MaterialModel.discover`, the unrestricted PH flash) raised `root_absent: FLUID root 2 is absent at
T = 380.0 K, P = <trial P>` (23 at P = 1094850.0, the rest at the halved trials between 1094857.7 and 1094865.30 Pa);
3 discover calls succeeded (one FLUID, on the stable side). The screen turns a kernel failure into `refused`, the line
search records each as `invalid_trial` (80 of 80; none `phase_update_required`), so the wall never gets a candidate,
`stalled_at_the_wall` is false, the trials halve back to the stable side and P converges onto P* (STAGNATION,
residual 15.32 Pa). **Why the screen does not fire:** it does fire; its kernel cannot answer. PB-D hint's
`unsupported` is the same exception (same text, P = 1094850.0) reaching the route outside a trial.

**Ruling on item 3.** The PH flash's bisection over the method's T box (`phase/multiphase.py:1525-1564`, D1) stays: it
is correct whenever the TP flash it calls is total on the box. The defect is that the unrestricted TP flash at
(z = F9, T = 380.0 K, P ≈ 1.09e6 Pa) raises `root_absent` (`multiphase.py:230-238`) instead of returning the stable
set there; `at(mid)` is right not to hide that. A warm bracket from the inlet's T would change every PH opening's bits
and only move the defect elsewhere: rejected. `root_absent` raised from a bisection midpoint describes an internal
probe, not the requested state: it is never a correct outcome of the run. (With a *given* opening, a frozen set whose
root is absent at a trial stays an invalid trial, as now.) Invariant R1-3 must establish: **the unrestricted TP flash
of `cubic.pr-v1` returns a phase set at every T of the method box for z > 0 and P in its domain**; `root_absent` may
leave it only when no slot of any composition can be formed. The likely seat (inferred) is root labelling: with R = 3
ascending roots and absent slots NaN, a slot whose rule names "root 2" at a composition with one real root finds NaN;
if the fix needs a root-labelling ruling (an F5 decision), R1-3 stops and reports the numbers.

## 4. Item 5: `near_threshold` at C > 1 (W3-WO8-F1, panel F5, Q3)

The carrier exists: `phase/stability.py:399` sets `near` for C > 1, `TangentPlaneReport.near_threshold` ->
`native_report` (`phase/flash.py:349-366`) -> `StabilityReport.near_threshold` -> the phase report. It is false at PB-C
because `NEAR_BAND = (1e-9, 1e-7)` (`stability.py:147`, Q5.R3 reading ADR 0007 D2.4's q/τ ∈ [1/10, 10]) has a lower
edge. D2.4's ratio band is for a quantity compared with a threshold τ; tm_min's decision is its **sign** (threshold 0,
τ_tm the tolerance), so the band must contain 0: the region below 1e-9 is the most ambiguous, not the least. Trivial
minima are already excluded by composition (`found` keeps only trials with `reached is None`, `stability.py:370`), so
the edge is not needed to suppress them. **Ruling:** near at C > 1 := `tm_min is not None and abs(tm_min) <= 1e-7`
(D2.4's upper edge, 10 τ_tm). C = 1 keeps |tm| ≤ τ_tm (`stability.py:125`); unifying the two upper edges is not needed
for any assertion and would move C = 1 flags (open question Q-3). **Identity:** a registered C > 1 run with a
non-trivial |tm_min| < 1e-9 would gain the flag and a limitation: R1-5 stops on any such flip (U-1).

## 5. Item 6: the class map (W3-WO8-F5)

`indicator_untracked(P, L)` is a true record: the screen could not track slot L's indicator (for a `single` FLUID
model, an inactive FLUID.2 has no tracked indicator until a trial finds a second composition). On a converged run the
closure's tangent-plane test at P has answered stability independently (PB-A tm* = +0.0889, PB-B +1.198e-5).
**Ruling:** the map (`tests/f5/test_boundary_diagnostics.py:381-406`, test code, no served byte) is wrong. On a
`CONVERGED` result a note `indicator_untracked(P, L)` reads `ambiguous` only when the closure's stability report for P
has `tm_min is None` (reason `no_inactive_candidate_answered`); otherwise it is skipped and the run is `none` unless a
closure report carries `near_threshold` (then `ambiguous`). On a failed run the note keeps its current place in
`BEFORE_FAILURE`. Expected then: PB-A, PB-B prop `none`; PB-C `ambiguous` (after R1-5).

## 6. Item 7: S at an exact zero on `cubic.pr-v1` (W3-WO5-F1)

∂(n s)/∂n_j contains −R ln x_j, which is +inf on the face x_j = 0: S is continuous there and not differentiable. The
code makes it explicit: `mix_n = -R * (ln_x - Σ x ln x) / n_tot` (`methods/cubic_pr.py:362-366`). On that face the
exact Newton step has dn_j = 0 whenever the rows pin the zero (every W3 zero is structural: feeds at `+0.0`, R-064's
released set), and then any finite entry in column j of the S row gives the same step, while +inf poisons the
factorization (`casadi_backend.py:542`, `non-finite Jacobian entry`). **Ruling:** in `cubic.pr-v1`, where n_j = +0.0
exactly, `mix_n[:, j] = 0` (the ideal-mixing term contributes nothing to that column; the ideal-gas and residual parts
of the column are unchanged; the value s itself is unchanged, 0 ln 0 = 0). Rejected: component dormancy in the point
layer (rewrites every method's zero columns, which are finite today, so it moves VERIFIED trajectories); a machine S
row written as a difference at fixed n (changes `std.*` rows under ADR 0065 D17's legacy freeze). Step 0 of R1-7: if
`native`'s ideal mixing already defines a finite value at x_j = 0, PR adopts that value instead (logged DECISION).
**Identity:** only entries that are ±inf or NaN today change; no VERIFIED run can contain one. F0 decides.

## 7. Items 8 and 9

**Item 8 (W3-WO13-F1).** An admitted revision that the compiler then refuses is a refusal with codes, so it must reach
the caller typed (CLAUDE.md: unimplemented capabilities return explicit unsupported results). `run_v2_compiled`
converts `CompileRefusedError` into `V2RunRefusedError` carrying the same `Coded` refusals, so `_refused_typed` reports
it as it reports an opening refusal. `tests/f6/test_modes_refused.py:103` and `tests/f4/test_q9_route.py:84` pin the
untyped behaviour today and are re-pinned to the typed outcome in the same WO (a public outcome of a failure path
changes; no VERIFIED run, no served digest). Not needed by W3's cases: batch later.

**Item 9.**
- W3-WO5-1 (provenance classes): **accept** the engineer's classes and the 10 pinned `fit_inputs_unhashed` findings; the
  W3 records are unreleased, so this sets their SHAs, it moves none.
- W3-WO5-F2 (β on an all-FLUID model): **accept** W3-WO5-4 for one-phase streams (A11). For WO6's A13 (vapour fraction
  against the book) at a drum outlet, read β as the drum's routed vapour-port amount over the drum's amount (the
  routing's assignment decides which FLUID is vapour). The stream table's vf = 0 for a FLUID vapour (`VAPOUR_GROUP` =
  {VAPOR}) is a served-output defect for `single` models; not changed in W3 (it would move X08's PR tables): finding
  for X10's gap list.
- W3-WO5-F3 (records file not packaged): **accept**: WO7 adds `benchmarks/w3/components.yaml` to `resources.PACKAGED`.
- W3-WO4-F1 (dormant seed's ĥ not in `labelled_at`): **accept as built** (no union): the rows settle the label (the
  loop converges in 2 iterations); the strict xfail stays as the record.

## 8. Design of R1-1 and R1-4 (the two new route rules)

**R1-1, the derived-target drum start.** In `_flash_start`, before opening the drum point, when (i) the drum's duty is
not a fixed specification, (ii) its inlet is not dormant, and (iii) exactly one derived specification's routed point is
this drum's (`compiled.derived` / the C5 pin on ĥ_D; X any kind in `_XP_SPECS`):
1. n_D = the inlet amounts, P_D = P_1 − ΔP, X* = the specification's value.
2. Ḣ* = the mixture `enthalpy_flow` of an XP point at (n_D, X*, P_D) with the derived point's spec, the method's
   equilibrium candidates, registered and opened on the problem model's `detached()` sibling (as `_TearSeeding`,
   `v2_compiled_run.py:1202-1230`; never compiled, never touching the problem's openings).
3. ĥ_D := Ḣ* / ṁ_D; Q := Ḣ* − ṁ_D ĥ_1 (in that order, so the X-form row is zero to rounding at x0); write both into
   `values`; open the drum's PH point at (n_D, ĥ_D, P_D) as today.
4. A `StatePointRefusedError` at step 2 is the run's typed refusal (`V2RunRefusedError`), as at any opening.
Any other drum starts bitwise as today. Docstring and module docstring "Start" paragraph updated.

**R1-4 (conditional), the vanishing-slot conversion** in the v2 contract's `blocked(result)` hook, which `_proposal`
calls for a lifted `BOUND_BLOCKED` before `kernel_disagrees` (`orchestrator/phase_contract.py:443-459`):
1. Return `None` unless every id in `result.blocked_by` maps through `phase_amounts` to the same single (P, L) and P's
   frozen set has at least two slots.
2. Return `None` if the kernel at `result.x` disagrees anywhere (then `kernel_disagrees` acts exactly as today).
3. x̂ := `result.x` + d, d the blocked Newton direction (new `NewtonResult` field, set only on `BOUND_BLOCKED`, out of
   every render, hash and serialization); set every carried amount of the outlet port that routes slot L, and only
   L, to `+0.0` (if that port routes another slot too, return `None`); if any other bounded variable of x̂ is below its
   bound, return `None`.
4. Kernel at P's inputs at x̂: if its set has exactly one slot fewer than P's frozen set and the multiset of families
   equals the frozen one minus L's family, return `Conversion(signature = remember(the kernel's signature at x̂),
   opening = x̂, source = "closure_projection", cause = "vanishing_slot(<P>, <L>)")`; else `None`.
The restart gate (budget, cycling, ADR 0005 D6 opening check) applies unchanged. `vanishing_slot` gets a catalogue
entry (MSG-G3 clean). Only runs that end terminal `BOUND_BLOCKED` with kernel agreement today can change.

**ADR text.** Both rules are route semantics under ADR 0065: they join the W3-WO4 amendment text of
`docs/derivations/W3-cycle-start.md` §8 (one card, U-2) as two sentences: "A routed drum whose ĥ is pinned by a derived
specification starts at that specification's state: ĥ_D from the XP point at (n_D, X*, P_D) on the detached sibling,
Q from the drum's energy balance." and (if R1-4 is built) "On the lifted path, a terminal `BOUND_BLOCKED` whose
blockers are one slot's amounts at a point the kernel still holds is read as that slot's disappearance when the kernel
at the blocked direction's full step, with that slot's outlet set to zero, drops exactly that slot."

## 9. Work orders

Each acceptance also includes the LINE07 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
`tests/test_m07a_surface_chain.py`) and F0 (`scripts/corpus_identity.py --check`) PASS, and: no VERIFIED byte moves
(a moved digit is a STOP, reported with the run and the value, never re-pinned). Strict xfails that start passing are
unmarked in the same WO; the rest are re-pointed at the WO's finding. One WO per engineer, about 150k context.

| Id | Scope, files | Acceptance (numbers) | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-R1-1 | Derived-target drum start (§8): `application/v2_compiled_run.py` (`_flash_start`, docstrings); `tests/w3/test_row5_hr.py` (x0 check, un-xfail what passes) | At x0: \|r(`t_drum#xform`)\| ≤ 1e-9·\|Ḣ*\| (was 2.599e6 W); Q0 = −2.599196e6 W ± 1 W. No `BOUND_BLOCKED` at iteration 0 at any φ; first direction at h5 VC > 0 at each φ. φ = 0.1: VERIFIED, R5.A11 to A15 [0.1] pass, wall ≤ 60 s (probe: 38.0 s, 3 attempts, 6 iterations). `tests/f6/test_route_derived.py` C1 bitwise (0 of 18 ids differ); `tests/f6` all pass. | Opus | 1; before WO6 |
| W3-R1-2 | Material `DomainError` at a trial or iterate never ends the v2 run `unsupported`: locate the escape (start from `~/.cache/line07/w3r1-probes/p1_hr_drum_start.py` on top of R1-1), then a trial error is an invalid trial and a set change at an iterate a contract conversion; residual and Jacobian apply the same set test | HR φ = 0.01 and 0.001 end in a typed contract outcome after ≥ 1 iteration (VERIFIED, or FAILED with a core outcome and attempt records), never job `unsupported`. If FAILED: record as the **Q7 result** (A16 failed, cycle-start §6), assertions stay strict xfails re-pointed. `tests/f6`, `tests/x08`, `tests/f5` unchanged. | Opus | 2; before WO6 |
| W3-R1-3 | TP flash totality (§3): `phase/multiphase.py` (and `methods/cubic_pr.py` if the seat is root labelling). Step 1: unit reproduction at z = F9, T = 380.0 K, P ∈ {1013250, 1094850, 1094880}; reference phase state from the panel generator's 50-digit PR. STOP if a root-labelling ruling is needed. | New unit test: the unrestricted TP flash at those three states returns the reference set and β within 1e-8 abs; PH at (z, ĥ_9, 1094850) gives T = 279.639175527421 K within 1e-8 rel and β 2.8101e-6 within 1e-8 abs. PB-D prop: 0 `invalid_trial` rejections from `root_absent` at `D#drum`; a restart to two phases; R5.A5 passes (class wrong regime, `tm_min:D#drum` < −τ_tm observed). PB-D hint: no `unsupported`; R5.A6 passes. PB-B hint: drum's opening T at x0 = 277.27 K within 1e-6 K (F3's 379.64 K gone; if not, report). `tests/f5`, `tests/x08` (every PR case) unchanged. | Opus | 1 (parallel with R1-1); before WO3's PR tests and WO6 |
| W3-R1-4 | Conditional on R1-3's PB-B hint result: vanishing-slot conversion (§8): `phase/contract.py` (`blocked`), `numerics/newton.py` (`NewtonResult` field), message catalogue entry | PB-B hint VERIFIED; R5.A3 passes (final state as A2, class zero flow); R5.A10[PB-B hint] ĥ_10 = ĥ_9 within 1e-12 rel. Every existing test asserting a v2 `BOUND_BLOCKED` outcome unchanged (list them in the WO log; any flip is a STOP). `msg_catalogue.py check` PASS. | Opus | after R1-3; batch later (panel only) |
| W3-R1-5 | C > 1 near band (§4): `phase/stability.py:399` (and the Q5.R3 comment at 146-147) | PB-C: `phase_report` `near_threshold` true at `D#drum` and the verdict carries `near_threshold` (or is not VERIFIED): R5.A4 passes. PB-A, PB-B prop: false. Any registered C > 1 run whose flag flips: STOP with its tm_min (U-1). If `StabilityReport` is true but the verdict is not: STOP (carrier gap, hand to Opus). | Sonnet | batch later |
| W3-R1-6 | Class map (§5): `tests/f5/test_boundary_diagnostics.py` `classify` | `tests/f5/test_boundary_diagnostics.py`: same counts as before (pass, xfail). PB-A, PB-B prop class `none`; PB-C `ambiguous` once R1-5 is in. If `ContractResult` carries no per-point closure report: STOP. | Sonnet | after R1-5; batch later |
| W3-R1-7 | PR entropy face column (§6): `methods/cubic_pr.py:362-366`; step 0 reads `native`'s convention | `pump#in` Jacobian finite on stream 4; `test_x01_the_pump_on_the_five_component_definition` passes (unmark): T5 and work equal W3-WO5-3's EDC-only 364.0027783706898 K and 72740.27045027913 W within 1e-12 rel. Every Jacobian entry finite before is bitwise unchanged (compare the PR states of `tests/w3/test_w3_pr_states.py` and `tests/x08`). | Opus | 1 (parallel); before WO6 |
| W3-R1-8 | Typed compile refusal after admission (§7): `application/v2_compiled_run.py` or `revision_run._refused_typed`; re-pin `tests/f6/test_modes_refused.py:103`, `tests/f4/test_q9_route.py:84` | Both tests assert the typed refusal with its codes (`derived_stream:<S>`, `mode_unsupported(dynamic)`); `msg_catalogue.py check` PASS; tool-list digests unchanged. | Sonnet | batch later |

Before WO6 (its step 1 is the Q7 probe): R1-1, R1-2, R1-3, R1-7. WO2 (reactor) and WO3 (separator) may proceed in
parallel; WO3's PR-method tests run after R1-3. Batch later: R1-4 (conditional), R1-5, R1-6, R1-8.

## 10. Verification gates (judged by the orchestrator)

| Gate | Criterion | Configuration |
| --- | --- | --- |
| G1 start | x0 X-form residual ≤ 1e-9·\|Ḣ*\|; h5 first direction positive at 3 of 3 φ | HR φ 0.1, 0.01, 0.001 |
| G2 HR | φ = 0.1 VERIFIED, A11 to A15 [0.1] pass; 0.01, 0.001 typed outcome after ≥ 1 iteration | after R1-1, R1-2 |
| G3 flash | unit TP/PH at the three 380 K states within 1e-8; 0 `root_absent` kernel failures in PB-D prop | after R1-3 |
| G4 PB | A5, A6 pass; A3 pass or R1-4 triggered by a measured block | after R1-3 (R1-4) |
| G5 identity | F0 PASS; surface suites, `tests/f5`, `tests/f6`, `tests/x08` unchanged (no re-pin) | every WO |
| G6 pump | five-component P-100 equals EDC-only within 1e-12 rel | after R1-7 |

## 11. Risks and open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-1 | After R1-1/R1-2, do φ = 0.01 and 0.001 converge? | fact (the R1-2 run) | If not: Q7 result, recorded `failed`; one design-lane question (cycle-start §6) |
| Q-2 | Is item 2's block still there after R1-3? | fact (PB-B hint rerun) | Build R1-4 only if it is |
| Q-3 | Unify C = 1 (τ_tm) and C > 1 (10 τ_tm) near edges? | user preference (consistency vs identity) | No: leave C = 1 as is |
| Q-4 | R1-3's seat is root labelling (an F5 rule)? | fact (R1-3 step 1) | STOP and file for the design lane with the root table |
| Q-5 | Does F0 contain a derived-target drum run? | fact (F0 in R1-1) | Inferred no; a move is a STOP |
| U-1 | R1-5 flips a released C > 1 run's flag. Options: (a) accept the move as a correctness fix, recorded by an ADR 0064 amendment card naming each run, action "accept the near_threshold flag on <runs> as a registered change"; (b) keep the lower edge for released runs, action "restrict R1-5 to unreleased runs" (rejected: a silent ambiguity stays) | user | (a), only if a flip occurs |
| U-2 | Card for the ADR 0065 amendment. Options: (a) fold §8's sentences into the pending W3-WO4 amendment card, action "accept the W3 ADR 0065 amendment (tear seeds, derived-target drum start, vanishing-slot conversion if built)"; (b) a separate card, action "accept the derived-target start amendment to ADR 0065" | user | (a) |

Not decided here: the nested-EO tear versus globalization question (only if Q-1 fails); the stream table's vf for
`single` models (X10).

## 12. Q-4 ruling: a held root is a density branch (closes §11 Q-4; W3-R1-3-F1, F2)

Design lane (`architect`), brief `docs/briefs/LINE07-W3-Q4.md`, at `wp/W3-R1-3` 78bcfab9. Check script
`~/.cache/line07/w3r1-probes/q4_branch_check.py`, log `~/.cache/line07/w3q4-branch.log` (diagnostic, not gate
evidence; it spies the face's own A and B).

**Rule.**
1. *Branches.* A FLUID slot's held root `r` names a density branch, not a storage index. For `cubic.pr-v1`, at a state
   with three roots Z > B (ascending) the branches are the indices: 0 bottom, 1 middle, 2 top. At a state with one root
   the lone root continues the **top** branch if Z > (1 − B)/3 (the cubic's inflection, −c2/3; strict), otherwise the
   **bottom** branch; the middle branch never survives alone. The method declares this per root and point in a new
   field `PhaseModelValues.branch`, (R, N) int8: the branch of each present root, −1 where absent. `None` (the default,
   every other face) means branch = index.
2. *Read.* Wherever a held root is read against a face evaluation, the slot reads `held_root(values, r)`: `r` itself
   when `present[r]`; otherwise the one present root whose declared branch is `r`; otherwise none. None is
   `root_absent`, raised and noted exactly as now (same message, same integer `r`).
3. *Hold.* The integer never changes at an iterate (Q4.R6). At closure the switch test compares the least-Gibbs
   present root with the root the slot reads (`held_root`), not with its integer. A switch stores the least-Gibbs index
   and records `root_switch` as now.
4. *The lone root on the other branch.* A held 2 whose lone root is on the bottom branch (past the vapour spinodal,
   roots 1 and 2 merged), and a held 1 at any one-root state, read nothing: the branch has vanished, `root_absent`, the
   solve steps back (notice text unchanged).
5. *Held 0, unchanged.* `present[0]` holds whenever any root does (ascending, NaN last), so a held 0 reads index 0 as
   today, whatever the lone root's branch. This is the one place where the integer does not fix the branch: a slot
   opened at a one-root state (`_opening`, a witness) holds 0 on either branch. Not changed here (Q-6).

**Justification.**
- Q4.R6 already says "the root (density branch)". The face's index is its storage order. At the liquid spinodal the
  bottom pair (0, 1) merges at the local maximum of f(Z) and the top root's index drops from 2 to 0, while the top root
  itself is a simple root there, analytic in (T, P, n) through the change: ln φ, h, s, v and their derivatives on the
  held branch are one smooth function across it, so the flash's residual and Jacobian stay one function. Reading index
  2 (NaN) there is a storage artefact: that is F1. At the vapour spinodal (1 and 2 merge at the local minimum) the top
  branch ends in a fold, there is no continuation, and `root_absent` is right.
- The inflection test is exact wherever the count changes. f(Z) = Z³ + c2 Z² + c1 Z + c0 is monic. With distinct
  extrema Z_a < Z_i = −c2/3 < Z_b, one real root means either f(Z_a) < 0 (f < 0 on (−∞, Z_b], the root lies above Z_b:
  the top root survived) or f(Z_b) > 0 (the root lies below Z_a: the bottom root survived). The decision Z > Z_i
  therefore has a margin of at least Z_b − Z_i = √(c2² − 3 c1)/3 > 0 at every one-root state with a three-root
  neighbour across a spinodal. A root cannot cross B (f(B) = −2B² < 0), so the count of roots Z > B is 1 or 3 and the
  rule's cases are complete. Without extrema (c2² ≤ 3 c1) the branches are not distinct; the test then flips where the
  lone root crosses Z_i (a pseudo-critical line, no count change) and a held 2 reads nothing there: the "near a critical
  point" case the notice already names. The test is stateless and comes from the evaluation the residual uses.
- Check (script above). The root table's one-root vapours (380 K; 1094850 and 1094880 Pa): Z 0.91196 against
  Z_i 0.32843 (B 0.01471, 0.01472), top. Along six paths (F1's successive-substitution move from x at three roots to
  x at one root; y_V, x_L and z in P at 380 K; z and y_V in T over 240 to 800 K at 1094850 Pa), roots followed by
  nearest Z across every 3 ↔ 1 change: 8 changes (4 top and 4 bottom survivors, both directions; x_L loses its top
  branch at 1559524.6 Pa), 0 disagreements with the test.
- Rejected. **Π (O-11):** Q4.R6 keeps character out of identity, and Π is not tied to the cubic's topology: near the
  critical region a top-branch root can be liquid-like and a bottom-branch root vapour-like, so Π would refuse a
  continuing branch or move a slot onto the other one without a record. **Candidate (a)**, the lone root at every
  index: it changes `PhaseModelValues` at every one-root point (each supercritical gas), gives a held 1 a value where
  the middle branch has vanished, duplicates the root in every enumeration (`trials.enumerate_roots`,
  `_least_gibbs_root`, the verifier's `root[k]` candidates), and its argmin tie goes to index 0, which is F2's hazard.
  **Full branch encoding** (the opening, witnesses and switches store the declared branch, so a lone top root opens as
  2): right for Q-6 too, but it changes the stored integer at every one-root top opening, and every consumer that
  indexes by the integer must then resolve or read NaN on paths that run today; one missed consumer moves ordinary
  bytes. The rule chosen changes only calls that raise today: a missed consumer can only leave a new path broken, which
  the acceptance below catches.

**F2's hazard and its removal.** With (a), the closure at a one-root vapour finds the least-Gibbs root at index 0 (a
tie), records `root_switch` and stores 0, so a warm start into a three-root state reads the liquid root. Under rule 3
the slot at a one-root point reads index 0, which is the least-Gibbs index: no switch, the slot keeps 2, and a warm
start into a three-root state reads index 2, the vapour. A switch at a one-root state cannot occur: the only present
root is the one the slot reads, or `solve_set` has already raised.

**The orchestrator's observation (held 0).** The path exists. (i) A slot opened on index 0 at three roots whose
iterate crosses the liquid spinodal reads the lone top root (v about 30-fold larger at 380 K, a jump in the residual)
without a raise. (ii) A slot opened at a one-root top state (held 0) and carried into a three-root state reads the
bottom root. Both are silent branch changes against Q4.R6, both exist today, neither causes F1 to F3. Covering (i) by
a raise would turn a path that now recovers (the slot merges with the vapour, the stability test decides) into a
failing successive substitution, a loss of totality; covering (ii) needs the full encoding. The rule leaves them as
they are (rule 5); Q-6 measures whether any run reaches them.

**Identity.** `held_root` returns `r` whenever `present[r]`, so every call that does not raise today reads the same
index and gives the same bits. The closure test equals today's whenever the held root is present at the closure; it
can be absent there today without a raise only through `_merge` (a merged composition within τ_comp of a spinodal;
none known). `branch` is read only on the absent path. A run moves only if it raises `root_absent` today. Expected
moves, all unreleased W3 panel runs: PB-D prop (80 refused trials), PB-D hint (`unsupported`), PB-B hint (iteration 1
`BOUND_BLOCKED`). Any other moved byte (F0, matrix, slice, `tests/f5`, `tests/x08`, `tests/f6`) is a STOP, reported
with the run and whether its attempt records carry a `root_absent` note at 78bcfab9. Not affected: F5-W2a4-1 (no new
`root_switch` arises), the notice catalogue (same code, message and args), the PH bisection (§3).

### 12.1 Work order W3-R1-3b (replaces the rest of row W3-R1-3)

| Id | Scope, files | Acceptance (numbers) | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-R1-3b | Held root read on its density branch (§12): `methods/phase_model.py`, `methods/cubic_pr.py`, `phase/multiphase.py`, `phase/trials.py`, `methods/native.py`, `verify/phase_check.py` (docstrings also `material/model.py:275-276`); tests `tests/w3/test_w3_flash_totality.py`, `tests/w3/test_row5_pb.py` | T1: the three strict xfails pass, β_V and PH T against the 50-digit references within 1e-12 (abs; T rel), the 1013250 Pa case too. T2: no `root_switch` in the closures at 1094850, 1094880; the vapour slot holds 2. T3: warm start from the 1094850 closure into 1013250 Pa returns β_V within 1e-12, no `root_switch`. T4: 228 of 228 TP states return a set. T5: `branch` and `held_root` as step 5. PB-D prop: 0 `invalid_trial` from `root_absent` at `D#drum`, a restart to two phases, R5.A5 passes. PB-D hint: no `unsupported`, R5.A6 passes. PB-B hint: outcome recorded (Q-2). F0 PASS 9/9; `coverage_matrix --check` 132 triples, 50 VERIFIED; `slice_e2e` 8/8; `tests/f5`, `tests/x08`, `tests/f6` and the surface suites same counts as at 78bcfab9, no re-pin. A moved byte outside the three named PB runs: STOP | Opus | next; before WO3's PR tests and WO6 |

Steps (one engineer, about 150k context; commits: steps 1 to 4 with T5; T1 to T4; step 6; step 9):
1. `methods/phase_model.py`: `branch: NDArray[np.int8] | None = None` as the last field of `PhaseModelValues`;
   `held_root(values, root, k=0) -> int | None` (rule 2: `0 <= root < R and present[root, k]` gives `root`; else, if
   `branch` is not None and exactly one root is present at k and its branch equals `root`, that index; else None);
   `select_roots` carries `branch` (`_take`) when it is not None; export it. The module docstring's **Roots** paragraph
   states rules 1, 2 and 5.
2. `methods/cubic_pr.py` `CubicPR.evaluate`: `branch = where(present, arange(3)[:, None], -1)` as int8; where exactly
   one root is present and `roots[0] > (1.0 - big_b.v) / 3.0` (the polished roots and `big_b.v` the face already
   uses), `branch[0] = 2`; pass it. No other field changes. The module docstring names the rule.
3. Consumers through `held_root`, every field read at the returned index: `phase/multiphase.py` `_at` (229-256) and
   `implicit_rows` (871-878); the closure switch (1185-1190): switch iff `resolved is None or least != resolved`,
   `resolved` from the evaluation `_least_gibbs_root` makes (give it an optional `held` argument that also returns the
   resolved index); `phase/trials.py` `evaluate_point` with a given root (173-182): `ModelPoint.root` stays the held
   integer, ln φ, d_n and ln v come from the resolved index, None with `answered` raises `TrialUnansweredError` as
   now, None without it reads `root` as now; `methods/native.py` `evaluate_root` (181-185, refusal text unchanged);
   `verify/phase_check.py` 476 and `answer`/`trials` (727-735: the skip set and the held ln v list use the resolved
   indices). After this step `grep -n "present\[" src/openflowsheet/{phase,methods,verify}` shows reads by a held root
   only inside `held_root`; the rest are enumerations (`multiphase.py:360`, `trials.py:382`, `tangent_plane.py:57`,
   `native.py:162`, `phase_check.py:716, 775`, `delegated_face.py:188`).
4. Docstrings: `multiphase.py` module docstring (the `root_switch` sentence: "the root the slot reads, `held_root`");
   `phase_check.py` 31-35 and `material/model.py:275-276` ("the face's root index" becomes "the held root, read on its
   branch by `held_root`").
5. Tests, `tests/w3/test_w3_flash_totality.py`. T1: unmark the three strict xfails, `TOL` 1e-12 for every TP and PH
   assertion. T2: at 1094850 and 1094880 Pa the closure's records hold no `root_switch` and the slot of larger v holds
   root 2. T3: `flash_face(..., warm=<the 1094850 closure's slots>)`, TP at (z, 380 K, 1013250 Pa): two slots, β_V
   equal to the 1013250 reference within 1e-12, no `root_switch`. T4: TP at z = F9, T = 240 + 10k K (k = 0..56), P in
   {1013250, 1093524.3882805204, 1094850, 1094880} Pa: a set at each of the 228 states, no `FlashError`. T5 (face):
   `branch` is (0, 1, 2) at the root table's three-root rows and (2) at its two one-root vapour rows; at the 1094850
   row's x_L composition, 380 K and 2.0e6 Pa (one root, bottom branch) it is (0); `held_root` there: held 2 gives 0 at
   the vapour rows and None at x_L; held 1 gives None at all three; held 0 gives 0 at all three.
6. PB: `tests/w3/test_row5_pb.py`: count PB-D prop's `invalid_trial` records from `root_absent` at `D#drum` (0), its
   restart to two phases, R5.A5; R5.A8[PB-D] by its outcome; PB-D hint R5.A6 and R5.A10[PB-D hint]; PB-B hint's
   outcome (Q-2: R1-4 only if `BOUND_BLOCKED` remains with an `amount:<point>:<label>` observation). Unmark each strict
   xfail that passes; re-point the rest at a W3-R1-3b finding.
7. Probe, not a test: T4 at 1 K steps (2244 states); failures and wall time in the WO entry.
8. Identity, as the row says; `pytest -q tests/w3` counts.
9. `docs/W3_DECISIONS.md` `## W3-R1-3b` with every number, and `DECISION W3-R1-3b-1: a held root is read on its
   density branch (rulings §12)`.

Gate G3b (orchestrator): T1 at 3 of 3 TP states and PH within 1e-12; T2, T3 pass; T4 228/228; PB-D prop 0
`root_absent` invalid trials; R5.A5, R5.A6 pass; F0, matrix and slice unchanged.

### 12.2 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-6 | Does any run reach a held-0 silent branch change, (i) or (ii) above? | fact: a probe that records, per slot within one flash call, the declared branch of the root `held_root` reads (`values.branch`) at the opening and at each `solve_set` exit; an event is a slot whose read branch changes. Over `tests/f5`, `tests/x08`, `tests/w3` and F0's PR runs | Nothing built in 0.7. Count 0: record the latent gap in `docs/W3_DECISIONS.md` and close. Count > 0: a conditional WO (full branch encoding, rule 5 removed, each moved run named; a released byte that moves goes to a card) |
| Q-7 | Is §12 an ADR 0064 amendment? | user preference (record form) | No: it is Q4.R6's own reading ("density branch") and moves no existing byte; DECISION in `docs/W3_DECISIONS.md`, register entry at W3's close. If the W3 reviewer judges it an amendment, one sentence joins the pending W3 amendment card (U-2 (a)) |
| Q-8 | T4 or the probe finds a held 2 meeting a bottom lone root inside the successive substitution (a real vanishing; totality still lost there)? | fact (T4, step 7) | STOP that item; file (T, P, slot composition, roots) for a design ruling on a step back in the successive substitution; the rest of R1-3b's acceptance stands; nothing built |
| Q-2 | (unchanged) Is item 2's block still there after R1-3b? | fact (step 6) | R1-4 only if it is |

## 13. Design round 2

Design lane (`architect`), brief `docs/briefs/LINE07-W3-D2.md`, at `wp/W3` 8f0224d9. Probes (diagnostics, **not gate
evidence**) in `~/.cache/line07/w3d2/`: `p1.py` (SS and Rachford-Rice instrumented), `p2.py` (the staged slot on
either root, SS or Newton only, against the 50-digit reference), `p3.py` (witnesses born on their declared branch, a
patch of `_test`), `p4b.py`/`p4c.py` (HR with that patch; logs `p4-fix.log`, `p4b-fix.log`, `p4c-fix.log`), `p5.py`
(roots along the vapour slot's path). Run from the worktree with `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.`.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| D2-1 | Not successive substitution and not τ_β: the staged vapour slot is **born on the wrong density branch** (§12 rule 5 path (ii), on a witness). A witness's slot holds the branch its root has at W. `within_tau_beta` gets no tm bound; its missing premise (the staged slot stays its witness's phase) is what the fix supplies. | W3-D2-1 |
| D2-2 | The W3-R1-2 runs are **not a Q7 result** (inconsistent start, P1 class): the `failed` record is withdrawn. Re-measured with D2-1 (probe): consistent start, φ 0.1 VERIFIED, 0.01 and 0.001 still FAILED; they become the Q7 result after the WO's own re-measure, φ 0.001 subject to R1-4's trigger. | in W3-D2-1 |
| D2-3 | DECISION W3-R1-2-2 **confirmed**. | none |
| D2-4 | Keep rule 5 as the read rule; close Q-6 with the gap recorded in the words of §13.4. The Q-6 count mixed three classes; D2-1 removes the one that gives wrong answers on a witness. Undivided-root and opening-birth encodings are designed here and built only on a measured trigger. | conditional |

### 13.1 D2-1: the staged vapour slot is born on the wrong branch (W3-R1-1-F1)

**Measured (p1, p2, p5; z = (C2H4, Cl2, EDC, VC, HCl) = (0, 0, 60, 50, 20) mol/s, 330 K, 486360 Pa).**
- Opening: FLUID, root 0, at z three roots (v 7.21e-5, 4.48e-4, 5.07e-3 m³/mol), the liquid.
- Witness `wilson_vapour`: tm* −1.6060715371106427, W (EDC, VC, HCl) = (0.0445405893, 0.6998232177, 1.8617077301),
  ΣW = 2.60607 = 1 − tm*, stationary (z_i φ_i(z)/φ_i(W) equals W to 10 digits). At W the cubic has **one** root, v
  5.4549e-3 m³/mol (Z ≈ 0.97), declared branch 2 (top). The trial reports the storage index 0, and `_tp` stages the
  slot holding 0.
- SS step 1, Rachford-Rice from the staged rows: β = (FLUID.2 44.3714942804, FLUID 85.6285057196) mol/s, β_V 0.34132
  against the reference 0.35141; y′ = (0.0644, 0.5469, 0.3887), x′ = (0.6673, 0.3005, 0.0321). This step is right.
- SS step 2: at y′ the cubic has three roots (v 6.61e-5, 1.85e-4, 5.35e-3) and held 0 reads index 0, **the bottom
  root**: ln φ (−2.2261, 0.5017, 2.3682) beside the liquid slot's (−2.4772, 0.5679, 2.5086). Two liquid rows; the RR
  minimiser holds FLUID.2 at β = 0.0; `removed FLUID.2: beta 0.0 (SS)`. The test returns the same witness on {FLUID}
  and ruling 2 closes `stable_within_tau_beta`.
- Controls (p2). The staged slot holding 2: 5 SS + 1 Newton, two slots, |Δβ| 7.8e-16, max |Δx|, |Δy| 5.6e-16 against
  the 50-digit reference, residual 4.9e-15, the test passes; Newton only (successive 0): 5 iterations, |Δβ| 2.8e-16.
  Holding 0 with Newton only: dropped as well (amount fraction 5.13e-13). So "a Newton set solve without SS" does not
  fix it, and re-staging repeats it.
- The converged vapour y is itself a three-root state (p5: v 6.62e-5, 1.87e-4, 5.35e-3): a vapour slot holding 0
  reads the liquid root at the solution, in the flash and in the route (`PhasePoint.roots`, `evaluate_root`).

**Ruling.**
(a) *Cause.* §12 rule 5 path (ii) on a witness: a slot born at a one-root top state holds the storage index 0 and is
carried into a three-root state, where 0 names the bottom branch. Successive substitution, the RR minimiser and τ_β
did what they are specified to do. This corrects W3-R1-1-F1's reading ("not the root-labelling cause").
(b) *Admission.* A bound on |tm*| is refuted by ruling 2's own evidence (tm* −8.2e22 at 8.1e-17 mol/s; |tm*| 0.1 to
1 in the window just above τ_β) and was rejected there; adding one would refuse X08's cases. What `within_tau_beta`
lacks is its **premise**: the staged slot stays the witness's phase, on its density branch, through the solve. A drop
after a branch change is a collapse onto the other phase, not an amount below τ_β. With the slot born on its declared
branch, a held 2 cannot read a bottom root (rule 4: `root_absent`, a step back in Newton, a `FlashError` in SS,
counted by D2-Q1), so the premise holds for every top-born witness. The residual case (a bottom-born witness reading a lone top root, rule 5 path (i)) is
counted by D2-Q4. No threshold, no new tolerance.
(c) *What the flash does.* A witness's slot is born holding the density branch its root has at W:
`values.branch[root]` where the face declares branches (`cubic.pr-v1`), else the index. No re-stage, no change to SS,
RR, τ_β, the report or the records. Openings are unchanged (§13.4).
(d) *X08-ruling amendment* (round 3 ruling 2, reported as such): "stage its slot once (`_next` label, n = W, its
root)" and check "(3) the witness has the same model and root" read "its root's declared branch at W (W3 rulings
§13.1)". ADR 0064's 64-c sentence "(same model and root, W within τ_comp)" takes the same words on the W3 amendment
card (U-2 (a)). X08's merge is not held: its cases must not move (acceptance below; a move is a STOP).

**Design (normative for W3-D2-1).**
- `phase/multiphase.py`, new `_born(face, model, t, p, w, root) -> int`: one `face.evaluate(model, [t], [p], w[None])`;
  return `root` when `values.branch` is None or `values.branch[root, 0] < 0`, else `int(values.branch[root, 0])`.
- `_tp` (1199-1217): with a witness, `born = _born(face, witness.model, t, p, W, witness.root)` once. `_within_tau_beta`
  takes `born` and compares it with `staged.root` (replacing `witness.root != staged.root`); `_Staged(..., born, ...)`
  and `Slot(label, witness.model, born, W)`.
- `_closure_within_tau_beta` (1132): `Slot(label, witness.model, _born(...), W)`.
- Unchanged: `Witness` and `TangentPlaneReport` (the report keeps the face index; no record carries a root),
  `_opening`, the closure's root switch (it fires only at three-root states, where index = branch, §12), `_over_limit`,
  warm slots, the `opening=` path.
- Docstrings: multiphase module "Removal and merging" ("same model and declared branch") and "Unrestricted TP" ("a
  witness adds a slot of its model seeded from W, holding its root's declared branch at W"); `_Staged`,
  `_within_tau_beta`; `methods/phase_model.py` Roots paragraph, rule 5's sentence becomes "a slot opened at a one-root
  state (`_opening`) holds 0 on either branch; a witness's slot holds its declared branch (W3 rulings §13.1)".
- Cost: one face evaluation per staged witness.

**Identity.** Only `cubic.pr-v1` declares `branch`; every other face is bitwise unchanged by construction. On
`cubic.pr-v1` a witness born on a lone top root (a) stores 2 instead of 0, numbers bitwise wherever its slot stays at
one-root states (p3: z = (0, 0, 60, 5, 20) at the same T, P: β 0.225925641531 before and after, vapour slot 0 → 2),
and (b) moves numbers only where its slot reaches a three-root state, where today it reads the bottom root. The method
is unreleased; F0 holds no `cubic.pr-v1` run (Q-6: F0 0 events). Provenance hashes that move by construction
(`model_version`, `compiler_sha256`) are re-pinned in one commit and named (precedent DECISION W3-R1-3b-mv).

### 13.2 D2-2: the Q7 reading

**Ruling.** The W3-R1-2 runs are not a Q7 result. Rulings §1 (d) reads Q7 only from a run that *starts consistent*;
panel §4's x0 has the drum two-phase (β0 0.3514), and both runs opened it one-phase at x0: cycle-start §6's P1 class
("every opened point's phase signature equals the converged run's"), a start defect, here in the flash. The `failed`
record (W3_DECISIONS `## W3-R1-2` C1, LINE07-W3-R1-2-judged) is withdrawn, not amended; A16 [0.01, 0.001] and A12 are
re-pointed at W3-D2-1. Re-measure before the §6 question is asked (the brief's default, confirmed).

**Re-measured with the D2-1 patch (p4b, p4c; probe, not the WO's evidence).** Attempt 0 opens D#drum and t_drum#xp
FLUID+FLUID.2 at every φ (P1's signature condition met).
- φ 0.1: CONVERGED VERIFIED, 1 attempt, 7 iterations, 30.4 s (at 8f0224d9: 3 attempts, 6 iterations, 38 to 42 s).
- φ 0.01: FAILED `CHECKPOINT_INCOMPATIBLE`, 2 attempts, 4 iterations, 53 s. Attempt 0 (2 it.) `phase_wall(patience,
  phase_set:D#drum:FLUID+FLUID.2->FLUID)`: at the wall trial D#drum's PH flash closes at ≈ 380 K (T_D is 330 K) on one
  vapour slot, three roots, held 2, no witness, so the flash is right and the trial is far off the path. Attempt 1
  (2 it., from the rejected trial) walls on `zero_flow_form:D:flash_outlet_vapor:absent->present`; the reopen refuses
  D#drum, terminal `checkpoint_incompatible(active_set, D#drum)`.
- φ 0.001: FAILED `BOUND_BLOCKED`, 3 attempts, 6 iterations, 99 s: walls two → one → two phases at D#drum, attempt 2
  blocked at iteration 1.
- One-slot D#drum closures (p4c, φ 0.01): only at the PH box ends (240 K, 800 K; the 800 K end is a one-root top
  opening, held 0, used for the bracket sign only) and at the ≈ 380 K trials (three roots, root 2). No rule 5 path
  (ii) event at an opening.

**Reading after W3-D2-1 lands (decision rule; the orchestrator judges).** From the WO's own run: φ 0.01 is the Q7
result, `failed` (consistent start, a typed contract outcome after ≥ 1 iteration, walls caused by full Newton steps
that move the drum's ĥ about 50 K off T_D), and the cycle-start §6 question (nested-EO tear against globalization) is
asked with its attempt trace, the restart-from-rejected-trial opening included. φ 0.001 is read the same way unless its
`BOUND_BLOCKED` carries an `amount:<point>:<label>` observation, which is R1-4's trigger (rulings §2, §8): then R1-4
first, φ 0.001 re-run, and only φ 0.01 goes into the question (D2-Q2). If the WO's run differs from the probe in
outcome class, the orchestrator reads it by the same rule.

### 13.3 D2-3: DECISION W3-R1-2-2 confirmed

A restart's opening is computed in `_reopen`; `opening_check` only asks the kernel for points whose set changes, at
the conversion state. A point that cannot be opened at the restart state (its flash outside the T box, a set it cannot
hold) is the fact ADR 0005 D6 / T03 §5.1 turn into the `active_set` refusal; refusing where that fact becomes known,
with the existing terminal `CHECKPOINT_INCOMPATIBLE` and `checkpoint_incompatible(active_set, <point>)`, adds no outcome
and no catalogue entry, and it keeps a `DomainError` from leaving the contract. The rejected alternative would flash
every routing at the pre-reseed state, which is not the state the reopen uses (the re-seed moves routed enthalpies,
as at φ 0.01), so it could pass where the reopen refuses; it also adds flashes and attempt-record bytes on every
restart of every run. One check is left to the W3 reviewer (D2-Q5): on this terminal path the partial reopen's
openings stay in the model, and nothing after the terminal may evaluate or certify through them.

### 13.4 D2-4: Q-6, keep rule 5 and close with the gap recorded

**The 207 events are three classes**, separated by birth and by whether the root count changed:
(i) a held 0 born on the bottom branch reads the lone top root after the liquid spinodal (3 → 1, top survivor): a
real branch change, kept by §12 as the recovery path (the slot merges with the vapour, the test decides);
(ii) a slot born on a lone top root holds 0 and reads the bottom root at a three-root state: a wrong read. On a
witness it is D2-1's defect, removed by D2-1; on an opening it is latent (ii-o), not seen at the HR drum (§13.2);
(iii) a lone root crossing the inflection where the cubic has no distinct extrema (c2² ≤ 3c1; for PR c2 = −(1 − B),
c1 = A − 3B² − 2B): no count change and no branch in the topological sense (§12's justification already names the
inflection test's flip there). The f5 events (one-component PH near 19.86 MPa) are of this class; rule 5 reads them
correctly.

**Ruling.** Rule 5 stays as the read rule (held 0 reads index 0 at any one-root state). Removing it (full encoding)
turns (iii) into `root_absent` for any held 2 below the inflection and drops (i)'s recovery. The brief's narrower
encoding ("a branch change only where no two-root region separates the states") is not stateless: the face sees one
state. Its closest stateless form is W3-D2-4c below (a lone root without distinct extrema is read by held 0 and held
2), which still refuses a path that goes around a critical point into a definite bottom state; it is designed here and
built only if D2-1 creates a `root_absent` (D2-Q1). Opening births stay the index (W3-D2-4o is built only if (ii-o)
is counted, D2-Q3).

**Words recorded at Q-6's close** (`docs/W3_DECISIONS.md`, and the register entry at W3's close): "Latent (rulings §12
rule 5, §13.4): a slot opened by `_opening` on a lone top root holds 0; carried within one attempt into a three-root
state it reads the bottom root without a record. A witness's slot is born on its declared branch (§13.1) and does not
have this gap. A held 0 reading a lone top root after the liquid spinodal is kept as a recovery path. Inflection
crossings without distinct extrema are not branch changes. Counts after W3-D2-1: (ii-o) <n> with a count change,
<m> without, in tests/f5, tests/x08, tests/w3, F0."

**Conditional designs (pinned so that nobody invents them).**
- *W3-D2-4c, undivided lone root.* `methods/phase_model.py`: `BRANCH_UNDIVIDED: Final = 3` (int8), documented as "a
  lone root that continues both outer branches". `methods/cubic_pr.py` `evaluate`: at a one-root state with c2² − 3c1
  ≤ 0 (the polished A and B the face already uses) declare `branch[0] = BRANCH_UNDIVIDED`, else the inflection test as
  now. `held_root`: the lone root is read by held r when its branch is r, or when it is `BRANCH_UNDIVIDED` and r ∈ {0,
  2}; held 1 reads nothing at one root, as now. Only calls that raise today change. T5's one-root rows report their
  c2² − 3c1 sign; an assertion moves only on a row with sign ≤ 0, named.
- *W3-D2-4o, opening births at C ≥ 2.* `_opening` stores `_born(...)` of its least-Gibbs index when the feed's support
  has two or more components; a one-component opening keeps the index (class (iii) untouched). Needs W3-D2-4c first.

### 13.5 Work orders

Each acceptance also includes the surface suites and F0 as §9 states. One engineer, about 150k context.

| Id | Scope, files | Acceptance (numbers) | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-D2-1 | Witness slots born on their declared branch (§13.1 design): `phase/multiphase.py` (`_born`, `_tp`, `_within_tau_beta`, `_closure_within_tau_beta`, `_Staged`, docstrings), `methods/phase_model.py` (docstring only); tests `tests/w3/test_w3_flash_totality.py` (new HR-state test), `tests/w3/test_row5_hr.py` (unmark, re-point); probe: the Q-6 probe re-run with classes | **U1** TP at (EDC 60, VC 50, HCl 20 mol/s, 330 K, 486360 Pa): two FLUID slots; β_V, x, y within 1e-8 abs of the 50-digit reference (β 0.351408505705; x EDC 0.67646006, VC 0.29297819, HCl 0.030561754; y 0.064859619, 0.55374933, 0.38139105; probe 7.8e-16, 5.6e-16); no `stable_within_tau_beta` record; the vapour slot holds 2. **X08 cases unchanged, bitwise** (`tests/f5/test_within_tau_beta.py`): the report conversion; c2-ii TP 200 K at n_H 8.124624488318845e-17 and 3e-11 one FLUID `within_tau_beta`, n = z bitwise, record text equal, tm_min −8.20401129984443e+22; c2-ii 1e-10 two FLUID; c2-i repro SETTLED, \|T − 335.1677757530086\| ≤ 1e-6 K; c2-iii 13 points (1e-18, 1e-17, 8.12e-17 `stable`; 1e-16 to 3e-11, 7 points, `within_tau_beta`; 1e-10, 1e-8, 1e-6 two FLUID); also `tests/f5/test_rachford_rice.py` (the 200 K box end) and `tests/f6/test_phase_enthalpies.py` (digest 276e03ae). **§12 tests** T1 to T5 unchanged, T4 228/228. **HR**: A15 [0.1] passes (unmark); φ 0.1 VERIFIED (probe 1 attempt, 7 iterations, 30.4 s), A11 to A14, A16 [0.1] pass; φ 0.01, 0.001: per attempt core outcome, iterations, D#drum and t_drum#xp signatures, cause, the drum's PH-flash T at each wall trial, the reopen's `DomainError` text, `BOUND_BLOCKED`'s blockers, all in the WO log; A16 [0.01, 0.001], A12 strict xfails re-pointed at the §13.2 reading. **Q-6 re-run**: events per suite by class (i), (ii-w), (ii-o) with and without a count change, (iii). **Identity**: F0 PASS 9/9; `coverage_matrix --check` 132 triples, 50 VERIFIED; `slice_e2e` 8/8; `tests/f5`, `tests/x08`, `tests/f6`, `tests/w3` and the surface suites at 8f0224d9's counts, every moved case named with class (a) or (b) of §13.1's identity; a case passing at 8f0224d9 that now raises `root_absent` or `FlashError`: STOP (D2-Q1). `docs/W3_DECISIONS.md` `## W3-D2-1`: every number, DECISION W3-D2-1-1 (witness slots born on their declared branch), the X08-ruling amendment entry, the Q-6 close in §13.4's words | Opus | next; before WO6 and the Q7 reading |
| W3-D2-4c | Undivided lone root (§13.4): `methods/phase_model.py`, `methods/cubic_pr.py`, tests `tests/w3/test_w3_flash_totality.py` (T5 rows' sign, the D2-Q1 case) | The D2-Q1 case returns a set; T1 to T4 unchanged; every call that does not raise at the W3-D2-1 head gives the same bits (the §12.1 identity standard); identity as W3-D2-1 | Opus | only on D2-Q1 |
| W3-D2-4o | Opening births at C ≥ 2 (§13.4): `phase/multiphase.py` `_opening` | Each (ii-o) event counted by D2-Q3 gone; the f5 class (iii) events and outcomes unchanged; identity as W3-D2-1 | Opus | only on D2-Q3, after W3-D2-4c |

### 13.6 Verification gates (judged by the orchestrator)

| Gate | Criterion | Configuration |
| --- | --- | --- |
| G-D2a flash | U1 within 1e-8 (β, x, y); no `stable_within_tau_beta` at the HR state | after W3-D2-1 |
| G-D2b X08 | the X08 cases listed in W3-D2-1, bitwise | after W3-D2-1 |
| G-D2c HR | φ 0.1 VERIFIED with D#drum FLUID+FLUID.2 at attempt 0 (A15 [0.1]); φ 0.01, 0.001 traces logged and read by §13.2's rule | after W3-D2-1 |
| G-D2d identity | F0 PASS; matrix 132/50; slice 8/8; suites at 8f0224d9's counts or each move named; no new `root_absent` | after W3-D2-1 |

### 13.7 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| D2-Q1 | Does a witness slot born holding 2 now meet `root_absent` (a lone root declared 0) in a case that passes at 8f0224d9? | fact (W3-D2-1's suites) | STOP that item, file (T, P, slot composition, roots, c2² − 3c1); build W3-D2-4c; the rest of W3-D2-1 stands |
| D2-Q2 | Does φ 0.001's `BOUND_BLOCKED` carry an `amount:<point>:<label>` observation? | fact (W3-D2-1's HR log) | If yes: R1-4 before φ 0.001 is read; φ 0.01 is read alone as the Q7 result. If no: both are |
| D2-Q3 | Any (ii-o) event with a count change in tests/w3, tests/x08 or F0 after W3-D2-1? | fact (the classified Q-6 re-run) | 0: close Q-6 in §13.4's words. More: W3-D2-4c, then W3-D2-4o |
| D2-Q4 | Any `stable_within_tau_beta` closure whose staged slot (held 0) read a lone root declared 2 between staging and its drop (rule 5 path (i) under ruling 2)? | fact (one counter in the Q-6 re-run) | 0: recorded with the Q-6 close. More: STOP for a design ruling on that admission |
| D2-Q5 | After the terminal `CHECKPOINT_INCOMPATIBLE` of a partial reopen, does anything evaluate or certify through the reopened points? | fact (code read) | The W3 reviewer checks; if yes, restore the frozen openings before returning (one commit, Opus) |
| D2-Q6 | Is the ruling-2 amendment (born branch) ADR 0064 text? | user preference (record form) | Yes: one sentence on the W3 amendment card (U-2 (a)); X08's merge is not held for it |

## 14. Design round 3

Design lane (`architect`), brief `docs/briefs/LINE07-W3-D3.md`, at `wp/W3` 494b857a; W3-R1-4 probed on `wp/W3-R1-4`
d607dc2e. Probes (diagnostics, **not gate evidence**) in `~/.cache/line07/w3d3/`: `f1_feed_trace.py` (F9#feed's face
and TP flash with a Cl2 trace), `f1_raw.py` (PB-B hint with the raw blocked direction, with the traceback),
`d31_cells.py`, `d31_one.py` (the zero-flow cells and F-B1's reproducer under R1-4), `d32_pbd.py` (PB-D hint's closure
trials), `d32_near.py` (the drum placed near the boundary); logs `<name>.log` beside them. Run from the worktree with
`PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.`. The cycle-start §6 question is not in this round.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| D3-1 | The seven flips are the moves §8 intends; §8 stands. §9's "any flip is a STOP" is narrowed to flips outside §8's domain. The restart record keeps the blocked amounts, item (r) reads the restart's set. DECISIONS W3-R1-4-2 and -3 confirmed. F1 is not a branch defect: the set solve starts from ln 0 for a component of z that no slot holds; fixed by a seed. | W3-R1-4 (continued), W3-D3-1b |
| D3-2 | "The closure answered at P" is the report's reason (`stable`, `witness`, `within_tau_beta`), not `tm_min`; at C > 1, `stable` with tm_min None (every answered trial reached an active phase) reads `none`. The four `track` cells become `none` cells; X08's ambiguous class on a converged run is a closure near its threshold. | W3-R1-6 (revised) |
| D3-3 | F1: fix. A stability row's `near_threshold` limitation carries the claimed tm_min and τ_tm (a `CheckResult` field outside the document); ADR 0025 D3 takes one sentence. F2: accepted with words. | W3-R1-5c |
| D3-4 | Errata to §13.2 (the wall trials are cold liquid, 244 to 290 K) and §13.4 (the f5 events are (ii-o) with a count change; W3-D2-4o keeps its scope, not its reason). | none (text) |

### 14.1 D3-1: the vanishing-slot moves are §8's (W3-R1-4 STOP)

**Measured** (`d31_cells`, `d31_one` on d607dc2e; zero-flow cells: the feed on the two-phase side, the drum's duty for
`at.one`, so the drum belongs 2 K (PR) or 1 K (MG) inside the one-phase side).

| Cell | Attempt 0: blocker; the slot's amount at x | Restart cause | Attempts [it.] | Final drum | Closure at drum |
| --- | --- | --- | --- | --- | --- |
| PR-LB | `BOUND_BLOCKED` at it. 1: `O_heavy@mixed~n[H]`; FLUID.2 2.511e-24 | `vanishing_slot(drum#drum, FLUID.2)` | [1, 2] | FLUID | tm_min 0.08329, `stable` |
| MG-VB | `BOUND_BLOCKED` at it. 1: `O_vapor@mixed~n[HO]`; VAPOR 2.185e-4 | `vanishing_slot(drum#drum, VAPOR)` | [1, 2] | LIQUID | 0.02919, `stable` |
| MG-VB' | `BOUND_BLOCKED` at it. 1: `O_vapor@mixed~n[HO]`; VAPOR 2.071e-4 | `vanishing_slot(drum#drum, VAPOR)` | [1, 2] | LIQUID | 0.02764, `stable` |
| PR-LB' (control, no `BOUND_BLOCKED`) | `PHASE_UPDATE_REQUIRED`, `amount:drum#drum:FLUID.2` 6.253e-14 on the record | `phase_wall(patience, phase_set:drum#drum:FLUID+FLUID.2->FLUID)`, then `phase_wall(patience, zero_flow_form:drum:flash_outlet_heavy:absent->present)` | [2, 2, 1] | FLUID | 0.07535, `stable` |

F-B1's reproducer (PR-LB, feed at T_bd − 1 K): CONVERGED, attempt 0 `BOUND_BLOCKED` restarting on
`vanishing_slot(drum#drum, FLUID.2)`, [1, 2], drum FLUID, tm_min 0.08329. The same at `max_attempts = 1`:
`ATTEMPTS_EXHAUSTED`, attempt 0 `BOUND_BLOCKED`, decision terminal, cause `vanishing_slot(drum#drum, FLUID.2)`,
observations `amount:drum#drum:FLUID.2` 5.415e-25 and `residual_norm`; class zero flow.

**Ruling.**
(a) *These are the moves §8 intends; §8 is not narrowed.* §8's domain is a terminal `BOUND_BLOCKED` whose blockers are
the amounts of one slot of one point, with the kernel agreeing at x. The three cells are in it and are §2's mechanism
(a phase vanishing inside a two-phase attempt, its outlet on the bound while the kernel at x still holds two phases).
Each now ends where its sibling PR-LB' already ended before R1-4 by another route: the drum one-phase on its one-phase
side, the vanished outlet at zero, the closure stable with margin (tm_min ≥ 0.0276), class zero flow.
Narrowing §8 to keep them failing would keep a known-correct answer out of reach to preserve a test's old outcome.
§9's acceptance clause for R1-4 ("every existing test asserting a v2 `BOUND_BLOCKED` outcome unchanged ... any flip is
a STOP") was written wider than §8's own last sentence. It now reads: *a flip of a run inside §8's domain is
re-pointed by the rules below and listed; a flip of any other run is a STOP.* PB-B hint and the seven ids are inside.
(b) *What X08's zero-flow diagnostic keeps and loses.* Kept: the class (cause `vanishing_slot` -> zero flow), item (s)
(the decisive record is attempt 0, drum two-phase), item (n) (converged). Lost, and restored:
- (v) *the decisive value.* `_Run.observations` (`phase/contract.py:479-483` on d607dc2e) writes `amount:<P>:<L>` only on a
  terminal decision, so the restart record carries `residual_norm` alone. A `phase_wall` restart already carries its
  amount (PR-LB' above); the vanishing-slot restart must too. Rule: the `amount:` loop runs when
  `result.outcome == "BOUND_BLOCKED"` and the decision is terminal **or** its conversion's cause starts with
  `vanishing_slot(`; keys, values (`phase_amounts(vid, result.x)`) and `setdefault` order as today. Item (v)'s assertion
  is then unchanged.
- (r) *the attempted restart.* `_moves` yields the cause's own word (`vanishing_slot`, P, L), not a signature
  coordinate, so "the move is in the next signature" cannot hold. Rule (test only): for a record whose cause starts with
  `vanishing_slot(`, item (r) asserts the next record's `opening_source == "closure_projection"` and its `phase_set` at
  `drum#drum` equals the path's one-phase set (`SETS[...][0]`); other causes as today. `_moves` is unchanged (`classify`
  reads it).
- *DECISION LINE07-X08-WO4-Q4's terminal branch* (`BLOCKED` in `classify`) loses its live cells: no X08 cell ends
  terminal `BOUND_BLOCKED` without a cause any more (at `max_attempts = 1` the terminal record keeps the refused
  conversion's cause, so `CAUSES` decides first). The branch stays, for blocks outside §8's domain, pinned by a
  derived-record test (below).
(c) *Decisions.* **W3-R1-4-2 confirmed.** x̂ is "the blocked Newton direction's full step". On Z* the exact Newton step
is zero (§5.3 as amended: the rows closed on Z* number |Z*| and J is nonsingular), so 1.592e-17 on
`s9@mixed~n[Cl2]`, `s10@mixed~n[Cl2]` is round-off of an exact zero, and `_bound_aware_step` already zeroes Z* whenever
α_max = 0 (`numerics/newton.py` `_bound_aware_step`'s docstring). The decision is the definition, not a work-around; it stays after W3-D3-1b.
**W3-R1-4-3 confirmed.** The cause names a slot that disappears at a point whose frozen set holds it: X08's zero flow
(an outlet vanishes). Read as `phase_set` it would be wrong regime, whose meaning is the opposite (the frozen set lacks
a phase the state has).
(d) *F1: not a branch defect, a support defect of the set solve's start.* Measured (`f1_feed_trace`): at F9#feed's
state (z = F9 with Cl2 ∈ {0, 1.592e-17, 1e-12, 1e-8} mol/s, 279.15 K, 2634450 Pa) the cubic has one root, declared
branch 0, and the unrestricted TP flash returns one FLUID slot, root 0, n = z, no record. The raise (`f1_raw`,
traceback) is in the set-restricted solve the kernel runs for an open point (`material/model.py:857` `solve_set` ->
`phase/multiphase.py` `_newton` -> `system` -> `_at`), started from the frozen slot's amounts, whose Cl2 is exactly
0.0 while z's is not: `multiphase.py:648` takes ln 0 = −inf in the only slot holding Cl2, `feasible` (663-664) forms
−inf + inf = NaN, the face is evaluated at a NaN composition, every root is absent, and the error says `root_absent`.
§12/§13.1 concern which root a held slot names; here no root question arises. It is reachable without R1-4 (inferred,
counted by D3-Q1): an accepted step with α_max > 0 applies its direction unreleased, so a positive round-off entry on an
absent component enters x. **Fix it** (W3-D3-1b), design below; the raw direction then becomes a falsifier of the fix.

**Design W3-D3-1b (normative).** In `multiphase._newton`'s start (every caller; `solve_set` is the kernel's), before `u`
is formed (`multiphase.py:648`), on a copy of the slots' amounts: for each component j with z_j > 0 such that **every** slot p carrying j (`carry[p, j]`)
holds n_{p,j} == 0.0, set n_{p,j} := (z_j / Σ_k z_k) · S_p for each such p, with S_p = Σ_k n_{p,k} the slot's own
total as given (for an incipient slot, its W total). Then `u`, `feasible` and Newton as today (`feasible` puts each
component on its balance in the fixed-T/P forms). If every carrying slot has S_p == 0.0 the call proceeds as today.
Nothing else changes: a component held by at least one slot keeps its zeros in the others. **Identity by
construction:** the seed acts only where every carrying slot holds 0.0 of a component of z, where today's call cannot
return a result (TP: NaN amounts and `root_absent`, measured; free-T/P forms: that component's unknowns are −inf and its
balance cannot close, inferred). Every call that returns today returns the same bits.

### 14.2 D3-2: what "the closure answered" means (W3-R1-6 STOP)

**Measured** (`d32_pbd`, `d32_near` on 494b857a). PB-D hint's final closure: at F9#feed and at D#drum the
tangent-plane test ran 5 trials, answered 5, kept 0 (every trial reached active phase 0 or 1), result `pass`, reason
`stable`, claim `local`, tm_min None; the run's earlier closures found witnesses (tm_min −7.18e-6, −1.57e-6), which
made its restarts. The four `track` cells: CONVERGED in one attempt, the closure at drum#drum `stable` with tm_min
0.05768 (MG-VB), 0.05466 (MG-VB'), 0.15871 (PR-LB), 0.14423 (PR-LB'). The same paths with the feed at `at.one`, the
drum's duty for T = boundary + side·δ (inside the one-phase side) and no double, each CONVERGED in one attempt, drum
one-phase, reason `stable`:

| Path | tm_min at δ = 1e-6 K (`near_threshold`) | 1e-5 K | 1e-4 K |
| --- | --- | --- | --- |
| MG-VB | 2.9537e-8 (true) | 2.9540e-7 (false) | 2.9540e-6 (false) |
| MG-VB' | 2.7949e-8 (true) | 2.7950e-7 | 2.7950e-6 |
| PR-LB | 4.3766e-8 (true) | 4.3767e-7 | 4.3767e-6 |
| PR-LB' | 3.9413e-8 (true) | 3.9410e-7 | 3.9410e-6 |

tm_min is linear in δ to 4 digits over two decades, so the paths' boundary T (bisected to 1e-12 relative) is the
closure's tm_min = 0 well within 1e-6 K. The band |tm_min| ≤ 1e-7 (§4) holds for δ up to 2.3e-6 K (PR-LB) to 3.6e-6 K
(MG-VB'); δ = 1e-6 K sits a factor 2.3 to 3.6 inside it and 2.8 to 4.4 τ_tm above zero (no witness).

**Ruling.**
(a) *Answered is a reason, not a number.* §5's "tm_min is None (reason `no_inactive_candidate_answered`)" read one
field for two facts. At C = 1, tm_min None means no inactive candidate was answered. At C > 1 the test keeps only
trials that stay off the active phases (`phase/stability.py:370`), so tm_min None with reason `stable` means every
answered trial converged onto an active phase: the local search answered and found no other stationary point (PB-D
hint: 5 of 5). **Rule** (replaces §5's predicate): the closure answered at P iff `result.closure` has a report for P
whose `reason` is in ANSWERED = (`stable`, `witness`, `within_tau_beta`); any other reason (`no_inactive_candidate_
answered`, `near_critical`, `near_spinodal`, an unsupported reason) or no report for P is unanswered. On a CONVERGED
result: a note `indicator_untracked(P, L)` reads `ambiguous` only where the closure did not answer at P, else it is
skipped; then any closure report with `near_threshold` makes the run `ambiguous`; else `none`. `root_absent` notes and
failed runs keep their places (DECISION X08-WO4-C-2). PB-D hint then reads `none` and R5.A6 passes. A hole is recorded
(D3-Q4): a C > 1 call with no answered trial and no solid also reports `pass`/`stable`/tm_min None
(`stability.py:370-411`), and this rule would read it as answered.
(b) *The four `track` cells are `none`, and that is right.* The double blinds the screen; the closure, an independent
test, decides each drum with margin (tm_min 0.055 to 0.159). A blinded screen on a run whose result is decided with
margin is not an ambiguous result; reading it so was the map's defect that §5 named. On a converged run X08's ambiguous
class is carried by the closure: a report near its threshold, or one that did not answer. **Re-expression:** the four
`track` cells become kind `none`, variant `untracked` (ids `{path}-none-untracked`; they pin the skip on the carrier);
four new `ambiguous` cells (ids `{path}-ambiguous`, variant "") put the drum at δ = 1e-6 K inside the one-phase side,
the feed at `at.one`, no double, where the closure sets its own flag. The ambiguous class keeps a live cell on every
path, MG included (the MG `root` cells stay not producible, strict xfail). What the X08 cell was built to show, that
the carrier tells a run whose phase decision is not settled, survives on a real state instead of a double; what
changes is that an untracked screen alone no longer means it.

**Item tests of the re-expressed cells** (`test_each_diagnostic_item_with_its_value`):
- `none`/`untracked`: (v) the decisive (last) record's notes contain `indicator_untracked(drum#drum, ` and the closure's
  report at drum#drum has reason `stable` and tm_min > 1e-7; (s) the drum's set is the one-phase set; (r) no restart,
  cause ""; (n) `converged_attempt`.
- `ambiguous` (near): (v) the closure's report at drum#drum has `near_threshold` true and 1e-8 < tm_min ≤ 1e-7; (s) the
  one-phase set; (r), (n) as converged.

### 14.3 D3-3: the near limitation names the claimed quantity (W3-R1-5b-F1, F2)

**F1: fix.** ADR 0025 D3 defines a `near_threshold` entry as a copy of one `CheckResult`, `{check, value:
check.value, threshold: check.tolerance}`, its value floored at the sibling threshold in a cross-platform comparison.
On a stability row flagged from the claim (`verify/phase_check.py` `_near`) both halves are wrong: `value` is the
verifier's trivial tm* (−1.1102230246251565e-16 at PB-A, B and C, round-off of 0, which a comparison with a null
threshold compares relatively, so it compares noise) and `threshold` is null. The quantity the flag is about is the
claim's tm_min (PB-C 4.5166315132405543e-11) against τ_tm = 1e-8 (the witness rule tm < −τ_tm; the C > 1 band
|tm_min| ≤ 10 τ_tm, §4). Rejected: the claim's tm_min as the row's `value` (the row is the verifier's own
measurement; ADR 0007 D2.2's audit triple would mix sources); a separate check row for the claim's margin (a solver
claim is not a check, and `evaluated` would judge |tm_min| ≤ τ_tm as `pass`, the opposite sense); a `source` key in
the entry (a new shape, not needed once D3 states the rule).

**Design W3-R1-5c (normative).**
- `verify/__init__.py` `CheckResult`: new last field `margin: tuple[float, float] | None = None`, documented "(quantity,
  threshold) of a `near_threshold` flag whose quantity is not this row's `value` (W3 rulings §14.3); not in
  `as_document`". `as_document` unchanged.
- `verify/verdict.py` `grade`: the entry is `{"check": check.id, "value": q, "threshold": τ}` with (q, τ) =
  `check.margin` when it is set, else (`check.value`, `check.tolerance`); key order as today.
- `verify/phase_check.py` `_near`: `replace(check, near_threshold=True, margin=(entry.phase_stability.tm_min,
  TAU_TM))`, `TAU_TM` from `phase.stability` (1e-8). The claim's flag implies a tm_min at both C
  (`phase/stability.py:125`, `:399`); a flag with tm_min None is a `ValueError` (it cannot occur). Docstrings: `_near`
  and the module paragraph at 78-79 say the entry names the claimed tm_min and τ_tm.
- ADR 0025 D3's first sentence, on the W3 amendment card (U-2 (a)): "..., except that for a stability row flagged from
  the phase report's claim (ADR 0007 D2.4; W3 rulings §14.3) the entry's `value` is the claimed tm_min and its
  `threshold` τ_tm."
- **Identity:** only entries of rows `_near` flags change, and no check document changes (the field is not serialized).
  W3-R1-5b measured that no registered run carries such an entry (F0 M1-M9 identical), so F0 cannot move.

**F2: accepted, with words.** At C = 1 the verifier's own tm_min and the claim's are the same quantity, the least tm*
over the inactive candidates on the same face at the same converged state (inferred from `phase/stability.py:82-132`
and `verify/phase_check.py:814-857`, not run): its own flag would differ from the claim's only where round-off
straddles τ_tm. The flag only adds a limitation, so reading it from the claim can add a caution and never remove
one, and after F1 the entry states the claimed number. A second source would put released C = 1 runs at risk of a flag
flip (an F0 move) for no information. Words for the W3 decisions log: "At C = 1 the stability row's near flag is the
claim's, as at C > 1; the verifier's own tm_min is the same quantity at the same state (W3 rulings §14.3, F2
accepted)."

### 14.4 D3-4: errata to §13.2 and §13.4 (§13 is not edited)

**§13.2, the φ 0.01 bullet**, for "at the wall trial D#drum's PH flash closes at ≈ 380 K (T_D is 330 K) on one vapour
slot, three roots, held 2, no witness, so the flash is right and the trial is far off the path" read: "at the wall
trials D#drum's PH flash closes on one liquid slot (FLUID, held 0, three roots, branch 0) at 260.225 K and 244.34 K,
70 to 86 K below T_D = 330 K, no witness; the flash is right and the trials are off the path (W3-D2-1-F1)". The same
for φ 0.001 (not stated in §13.2): one liquid slot at 272.787 K and 289.892 K, 40 to 57 K below T_D.
**§13.2, the p4c bullet**, for "and at the ≈ 380 K trials (three roots, root 2)" read: "and at 380 K, which is not a
trial: it is the TP flash at the PH bracket's second bisection midpoint (240, 800 -> 520 -> 380 K), three roots,
root 2". **§13.2's reading**, for "walls caused by full Newton steps that move the drum's ĥ about 50 K off T_D" read:
"walls caused by full Newton steps that move the drum's ĥ 40 to 86 K below T_D, into cold one-phase liquid". The
outcome classes, attempts, iterations and the reading's rule are unchanged.

**§13.4, class (iii)**, for "The f5 events (one-component PH near 19.86 MPa) are of this class; rule 5 reads them
correctly." read: "No f5 event is of this class by its own test. The f5 events are (ii-o) at one component
(one-component PH at 75000, 101325 and 19857600 Pa): at each of the 55 exit sightings the root count changes (1 -> 3)
and the cubic has distinct extrema at both states (c2² − 3c1 > 0); of the entry sightings 100 change the count and 3
do not, one of those 3 with c2² − 3c1 ≤ 0 (W3-D2-1-F2). tests/f5 passes with them at W3-D2-1's head." **§13.4, W3-D2-4o**,
for "a one-component opening keeps the index (class (iii) untouched)" read: "a one-component opening keeps the index".
The withdrawn reason was wrong (one-component openings do have (ii-o) events); the scope stands because D2-Q3's
trigger counts tests/w3, tests/x08 and F0 only (0 at exits, so Q-6 closed by D2-Q3's default with W3-D2-1's counts),
and a one-component extension is designed only on a measured wrong result (D3-Q5).

### 14.5 Work orders

Each acceptance also includes the surface suites and F0 as §9 states, and no VERIFIED byte of F0 or the coverage matrix
moves (a moved digit is a STOP, never re-pinned). One engineer per row, about 150k context.

| Id | Scope, files | Acceptance (numbers) | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-R1-4 (continued) | On `wp/W3-R1-4` from d607dc2e. `phase/contract.py` `_Run.observations`: `amount:` also on a `vanishing_slot` conversion (§14.1 (b) v). `tests/f5/test_boundary_diagnostics.py`: item (r) for a `vanishing_slot` cause (§14.1 (b) r); `test_f_b1_the_logged_reproducer_ends_on_the_carrier` re-pointed (docstring: "now converges through the vanishing-slot restart, W3 rulings §8, §14.1"); new `test_f_b1_under_one_attempt_keeps_the_class` (`max_attempts = 1`); new `test_a_terminal_amount_block_without_a_cause_is_zero_flow` (the one-attempt result with attempt 0's cause replaced by "" via `dataclasses.replace`: `zero_flow`; with its `amount:` key also removed: `numerical`); the module docstring's zero-flow line. `docs/W3_DECISIONS.md`: STOP resolved by §14.1, the seven re-pointed ids, decisions -2 and -3 confirmed | F-B1: CONVERGED; attempt 0 `BOUND_BLOCKED`, restart, cause `vanishing_slot(drum#drum, FLUID.2)`, `amount:drum#drum:FLUID.2` present; final drum `FLUID`; closure at drum `stable`, tm_min 0.08329349063657743 within 1e-9 rel; class zero flow. One attempt: `ATTEMPTS_EXHAUSTED`, 1 record, terminal, same cause, `amount:drum#drum:FLUID.2` (probe 5.415e-25), class zero flow. MG-VB, MG-VB', PR-LB zero-flow cells: items v, s, r, n pass; final drum one-phase; every amount of the vanished outlet exactly 0.0 at `result.x`; closure tm_min 0.029189164059606032, 0.027637208753260367, 0.08329349063657743 within 1e-9 rel. PR-LB' zero-flow cell bitwise unchanged (attempts [2, 2, 1]). PB-B hint VERIFIED as C1, attempt 0 now with `amount:D#drum:FLUID`. tests/f5: 373 passed, 0 failed, 13 xfailed (R1-4: 364/7/13); tests/w3 94/12; tests/x08 18; tests/f6 555/2/2; `msg_catalogue.py check` PASS; matrix 132/50 | Opus | 1 |
| W3-D3-1b | Set-solve start covers z's support (§14.1 design): `phase/multiphase.py` (`_newton`'s start, its docstring); new unit test in `tests/w3/test_w3_flash_totality.py`; branch `wp/W3-D3-1b` from `wp/W3` | Unit: `solve_set(face, (Slot(PhaseId("FLUID", None, 1), "FLUID", 0, n = F9 with Cl2 0.0),), z = F9 with Cl2 1.592282737759279e-17, 2634450.0, 279.15, "TP")` returns one FLUID slot, root 0, every n_j = z_j within 1e-15 rel (Cl2 within 1e-30 abs); at the base the same call raises `FlashError` `root_absent` (WO log). With R1-4 and this row, PB-B hint under `~/.cache/line07/w3d3/f1_raw.py` (raw direction): not `unsupported`; CONVERGED VERIFIED, every variable equal to decision -2's run within 1e-9 rel, Cl2 entries ≤ 1e-15 abs (if not: report the outcome and the first raise; the unit test decides the row). Counter of seed firings over tests/f5, tests/x08, tests/w3 recorded (D3-Q1). Suites at base counts, F0 M1-M9 identical | Opus | parallel with row 1 |
| W3-R1-6 (revised) | Class map and cells (§14.2): `tests/f5/test_boundary_diagnostics.py` (`classify` with ANSWERED; `Cell` kinds incl. `none`/`untracked`; `run` for the near cells with δ = 1e-6 K as a named constant; item tests; module docstring); `tests/w3/test_row5_pb.py` (unmark R5.A6, drop `F4`). Start from `~/.cache/line07/r16-uncommitted.diff`, with its `tm_min is not None` predicate replaced by the reason rule | The four near cells `ambiguous`, drum tm_min within 1e-3 rel of 2.9537e-8, 2.7949e-8, 4.3766e-8, 3.9413e-8 (else report); the four `untracked` cells `none` (tm_min 0.05768, 0.05466, 0.15871, 0.14423). tests/f5: 20 more passing ids (4 cells × (1 + 4 items)), 0 failed, xfails unchanged. PB-A, PB-B prop `none`; PB-C `ambiguous`; PB-D hint `none` (R5.A6 passes); PB-B hint `zero_flow`. D3-Q4's counter (`d32_pbd.py`'s wrapper of `multiphase.tangent_plane`, C > 1 calls with 0 answered trials and no solid that `pass`) over tests/f5, tests/x08, tests/w3: count recorded. Any other classify move: STOP | Sonnet | after row 1 merges into `wp/W3` |
| W3-R1-5c | Near limitation's quantity (§14.3 design): `verify/__init__.py`, `verify/verdict.py`, `verify/phase_check.py` (`_near`, docstrings) | PB-C prop VERIFIED with exactly one entry `{"check": "phase_admissibility.D#drum.stability", "kind": "near_threshold", "value": 4.5166315132405543e-11, "threshold": 1e-08}`, `value` bitwise the phase report's `phase_stability.tm_min` at D#drum; PB-A, PB-B prop: no entry. Every check document bitwise unchanged (all PB runs' `checks[]`). F0 M1-M9 identical; tests/w3, tests/f5, tests/f6, tests/x08 at base counts | Sonnet | any time; with row 3 |

Merge order on `wp/W3`: row 1, then row 3; rows 2 and 4 independently. The W3 reviewer pass covers all four (rows 1, 2
touch phase logic; row 4 the certificate).

### 14.6 Verification gates (judged by the orchestrator)

| Gate | Criterion | Configuration |
| --- | --- | --- |
| G-D3a moves | the three converted cells and F-B1 end one-phase on the one-phase side, closure `stable` with tm_min > 1e-7, vanished outlet 0.0; their restart records carry `amount:`; tests/f5 0 failed | after row 1 |
| G-D3b totality | the unit set solve returns n = z with the trace; the raw-direction PB-B hint is not `unsupported` | after row 2 |
| G-D3c class map | 4 near cells `ambiguous` with τ_tm < tm_min ≤ 10 τ_tm; 4 `untracked` cells `none`; PB-A, PB-B prop `none`, PB-C `ambiguous`, PB-D hint `none`, PB-B hint `zero_flow` | after row 3 |
| G-D3d limitation | PB-C's entry names 4.5166315132405543e-11 and 1e-08; no check document moves | after row 4 |
| G-D3e identity | F0 PASS (M1-M9 identical); matrix 132 triples, 50 VERIFIED; surface suites; suite counts as stated, each move named | every row |

### 14.7 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| D3-Q1 | Does an accepted step (α_max > 0) put a positive round-off trace on an absent component outside R1-4? | fact (row 2's seed counter) | Record the count; Newton unchanged (§5.3 stands); row 2 removes the consequence either way |
| D3-Q2 | `tests/f5/test_boundary_diagnostics.py` came from X08 (unreleased); rows 1 and 3 re-point its cells on `wp/W3` | user preference (ownership) | W3 edits it on `wp/W3`; each change named in `docs/W3_DECISIONS.md` and in X08's reviewer brief; where `wp/X08` and `wp/W3` both change a hunk, W3's version is taken at W3's merge |
| D3-Q3 | Is §14.3's ADR 0025 D3 sentence on the W3 amendment card? | user preference (record form) | Yes, one sentence on the U-2 (a) card |
| D3-Q4 | Is a C > 1 `pass` with no answered trial and no solid reachable in tests/f5, tests/x08, tests/w3 or F0? | fact (row 3's counter) | 0: recorded, the rule stands. More: STOP for a design ruling (candidate: `unsupported`, reason `no_inactive_candidate_answered`, which moves report words) |
| D3-Q5 | Should W3-D2-4o, if triggered, extend to one-component openings? | fact (a wrong result at C = 1 traced to an (ii-o) read) | No: C ≥ 2 as designed until such a result is measured |
| D3-Q6 | Does δ = 1e-6 K keep the near cells inside the band on all four CI legs? | fact (CI) | Yes (tm_min ∝ δ, the band holds to δ ≈ 2.3e-6 K, the boundary is bisected to 1e-12 rel); a leg that differs is reported with its tm_min, the band is not widened |

## 15. Design round 4: the cycle-start §6 question

Design lane (`architect`), brief `docs/briefs/LINE07-W3-D4.md`, at `wp/W3` 4258f70a (worktree `w3-d4`). Probes
(diagnostics, **not gate evidence**) in `~/.cache/line07/w3d4/`: `h1.py` (W3-D2-1's trace, rerun), `hpath.py` (per-trial
trace; mode `base` is the head's path), `hpath3.py` (**the falsifier**: the path of §15.3 patched into
`newton._trial_point`, nothing else changed); logs `~/.cache/line07/w3d4-{hr001,hr0001,base,hpath6}.log`. Run from the
worktree with `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.`.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| D4-1 | Neither option as posed. The Newton *direction* is right; the *trial path* x + αd in mass-specific enthalpy is what walls. Third option: the **enthalpy-flow trial path** (Newton in (n, Ḣ, P) coordinates along the same direction), for v2 problems with a cycle. D-S2 stands; Q7 is closed for HR φ 0.1 and 0.01. | W3-D4-1, W3-D4-2 |
| D4-2 | HR φ 0.001 converges on that path but is `UNVERIFIED` by K04's regularity screen (rcond_1 3.76e-10 < `TAU_ILL` 1e-8): a verifier conditioning result, not Q7. It stays a recorded `failed`. | W3-D4-1 (re-point) |
| D4-3 | Scope for 0.7 (the user's, on a card): recommended default (a) land the path in W3; W3 exits with φ 0.1, 0.01 `VERIFIED` and φ 0.001 recorded `failed` (conditioning) with the negative control. | card |

### 15.1 Confirmation at 4258f70a (R1-4 and D3-1b merged)

`h1.py`: φ 0.01 FAILED `CHECKPOINT_INCOMPATIBLE`, 2 attempts [2, 2], 53.3 s, walls `phase_set:D#drum:FLUID+FLUID.2->FLUID`
then `zero_flow_form:D:flash_outlet_vapor:absent->present`, wall trials one liquid slot at 260.225 K and 244.34 K, the
reopen raises the T-box `DomainError`. φ 0.001 FAILED `BOUND_BLOCKED`, 3 attempts [3, 2, 1], 99.5 s, walls 2 -> 1 -> 2
phases, blocker `h5@mixed~n[EDC]`. Outcome classes, attempts and iterations equal W3-D2-1's: neither R1-4 nor D3-1b
moved them.

### 15.2 The mechanism, measured and derived

Every energy row is bilinear in (ṁ, ĥ) (`mix_energy`: Σ ṁ_k ĥ_k − ṁ_O ĥ_O; `fls_energy`; the X-form row
ṁ_D ĥ_D − Ḣ^TP). A Newton step satisfies ṁ0 δĥ + ĥ0 δṁ = δḢ, so along x + αd

    ĥ(α) − ĥ0 = α (δḢ − ĥ0 δṁ) / ṁ0,   while the enthalpy flow the step intends gives   α (δḢ − ĥ0 δṁ) / (ṁ0 + α δṁ).

The linear path overshoots by the factor **1 + α δṁ/ṁ0**. At HR's start the drum feed is 9791.6 g/s and the step asks
for about 33 times more (the recycle 30 -> 3843.67 mol/s at φ 0.01; about 355 times at φ 0.001).

Measured (`base`, φ 0.01, attempt 0, iteration 0): the full step's recycle is Σ h5 = 3843.67 mol/s against the closed form
4032.57 (4.7 % short: **the direction is good**), but ĥ_D = −2.99977e6 J/kg against ĥ_D0 = −2.22588e5 and the converged
−3.02403e5. Against the enthalpy-flow path's first trial (ĥ_D −302886, §15.3) the linear move is 34.6 times too long; the factor 1 + δṁ/ṁ0 estimated from the masses is 34.2. ĥ_h2 = −9.47454e6 against the converged −2.97910e5.
Halving divides the overshoot only down to 1 + 33α: at α = 1/16 the drum's PH flash closes at 260.225 K, the first
accepted trial is α = 1/128 (Σ h5 59.79); iteration 1 meets 244.34 K at α = 1/8 and patience 2 ends the attempt. At φ
0.001 the factor at α = 1/128 is still about 3.8 (W3-D2-1's wall trial (2, 7, 0.0078125)). These are rulings §14.4's
cold-liquid trials: not a phase the path crosses, a point the linear path invents.

### 15.3 Ruling D4-1: the enthalpy-flow trial path (third option)

**The path.** Same Jacobian, factorization, direction d, α_max, landing, merit and Armijo test. Only the trial point
changes: each mass-specific enthalpy with a mass carrier moves along its enthalpy flow,

    ĥ_trial = (ṁ0 ĥ0 + α (ṁ0 δĥ + ĥ0 δṁ)) / ṁ_trial,

with ṁ0, δṁ, ṁ_trial the carrier's mass at x, along d, and at the trial's amounts. This is Newton's method on F∘Φ,
Φ(n, Ḣ, P) = (n, Ḣ/ṁ(n), P): the direction in those coordinates is DΦ⁻¹d, the merit's initial slope is unchanged (so the
Armijo test keeps its meaning), and the path differs from x + αd by O(α² δṁ δĥ / ṁ), so the quadratic phase is kept.
Every row written ṁĥ becomes linear along the path; for δṁ > 0, ĥ_trial is the mass-weighted mean of ĥ0 and the step's
own δḢ/δṁ and cannot overshoot past it.

**Why not the nested-EO tear iteration (Anderson on the tear).** It treats the loop's conditioning (κ 2247), which is not
what fails: with the path fixed, φ 0.01 converges in one attempt and 5 iterations, the panel's reduced-Newton prediction
being 4. It reopens D-S2 and needs a cut problem, an inner contract per pass, a tear closure, safeguards and a pass
count that is not measured, against a 60 s budget where one monolithic iteration costs 4 to 17 s (head: 30.5 s for 7 at φ 0.1, 99.5 s for 6 at φ 0.001). Each inner solve
would meet the same bilinear overshoot whenever the accelerator extrapolates the recycle by a large factor.

**Why not a generic globalization change** (step cap, trust region, more wall patience). Along x + αd a trial stays
physical only for α ≲ ṁ0/δṁ, so any such rule is a geometric crawl of about log2(δṁ/ṁ0) wall-prone iterations (5 at
φ 0.01, 9 at φ 0.001), and more patience changes ADR 0005's wall semantics for every problem. It treats the symptom.
Changing the layout to an enthalpy-flow variable (`H` instead of `h_mass`) would move every compiled id and F0: rejected.

**The falsifier, run** (`hpath3.py`, the path plus §15.4's copy pairs patched into `_trial_point`; base = the head):

| φ | Head: outcome, attempts [it.], wall | Path: outcome, attempts [it.], wall | Verification | rcond_1 (K04) | Σ h5 (closed form (1 − φ)/φ · ΣL_F) |
| --- | --- | --- | --- | --- | --- |
| 0.1 | CONVERGED VERIFIED, 1 [7], 30.5 s | CONVERGED, 1 [4], 28.0 s | VERIFIED | 3.067e-6 | 366.597 (366.5974) |
| 0.01 | CHECKPOINT_INCOMPATIBLE, 2 [2, 2], 53.3 s | CONVERGED, 1 [5], 29.7 s | **VERIFIED** | 3.670e-8 | 4032.57 (4032.571) |
| 0.001 | BOUND_BLOCKED, 3 [3, 2, 1], 99.5 s | CONVERGED, 1 [8], 40.6 s | UNVERIFIED (`ILL_CONDITIONED`) | 3.765e-10 | 40692.3 (40692.31) |

The vapour product is V_F at every φ (h3: HCl 18.9503, VC 36.6278, EDC 3.68880 mol/s). At φ 0.01 the first trial is
ĥ_D −302886 (converged −302403) where the head's was −2.99977e6. **Falsifier of the copy pairs** (the same path without
them, `hpath.py hpath`): the splitter's ĥ copy rows drift, the route's `settle` (`phase/contract.py:1025-1027`) snaps
ĥ_h5 := ĥ_h4 after convergence, and the certificate catches it: φ 0.01 FAILED, `residual.M.mix_energy` 1.107e-5 > 1e-6,
`false_success_detected` true; φ 0.1 FAILED at 1.039e-6. The copy pairs are therefore part of the design, not a tidy-up.

### 15.4 Design W3-D4-1 (normative)

- **Core hook** (`numerics/newton.py`): `Problem.trial_map: Callable[[x, d, α, trial, landed], ndarray] | None = None`.
  In `_NewtonRun._line_search`, after `point = _trial_point(...)`: if `problem.trial_map is not None`, `point =
  problem.trial_map(self.x, step.direction, alpha, point, landed)` with `landed = step.landing if halving == 0 else ()`.
  With None the code path is today's, bit for bit. PTC and Anderson cores untouched.
- **Carriers** (`application/v2_compiled_run.py`, built once per compiled problem, in variable order): a variable of
  kind `specific_enthalpy` that is a connection's `h` slot has that connection's amount slots; one that is a point's `h`
  input (an owned ĥ, e.g. `D~x[h]`) has that point's amounts input (`h2@mixed~n[*]`); any other has none. Molar masses
  and summation as `_mass` (`v2_compiled_run.py:1447`, fsum of M_k v_k in carried order), applied to x, to d and to the
  trial's amounts.
- **The map**, per carrier entry i in variable order, i not in `landed`: m0 = mass(x), dm = mass(d), mt = mass(trial).
  If m0 > 0.0, mt > 0.0 and dm != 0.0: trial[i] = (m0·x[i] + α·(m0·d[i] + x[i]·dm)) / mt, evaluated in that order, then
  `normalize_zero`. Otherwise trial[i] stays as `_trial_point` gave it. Then **copy pairs**: for each (target, source) of
  the problem's `_settles()` with a source, in its order, trial[target] = trial[source]. Pairs with no source (`+0.0`
  labels) are not touched. The map changes no amount, pressure, temperature, duty, other owned variable or landed index.
- **Gate:** the route passes the map only when the problem's material connection graph (units as nodes, connections as
  edges) has a directed cycle; such a problem starts only through a declared tear (W4-D4). Acyclic problems get
  `trial_map = None`: identity by construction for F0, the coverage matrix, PB and X08. The gate is an identity device,
  not physics (D4-Q3).
- **Records:** none added; trial and accepted events digest the mapped point as they digest any point. The path is a
  function of the revision, so replay reproduces it (I6).
- **Conversion state** (R1-4, `_Run.blocked`; D5 item 2, W3 review S1): when the problem has a `trial_map`, the full
  blocked step is built as a full trial is: x̂ = x + d with every amount of L's outlet set to `+0.0`, then
  x̂ := `trial_map(x, d, 1.0, x̂, Z)` with `Z` those amounts' positions in ascending order, before the bound check and
  P's kernel read x̂. Without a map, x̂ is unchanged.
- **X08 overlap (named):** X08-CID ruling 2 (K03 §5.3 exact-target landing, waiting on the user) changes
  `_trial_point`/`_bound_aware_step`, the hunk next to this hook. They compose: the map acts after the landing and skips
  landed indices, and no bounded variable is a carrier entry. Whichever merges second rebases; no number moves from the
  composition.

### 15.5 Ruling D4-2: φ 0.001 is a conditioning result

K04's regularity screen (`verify/regularity.py:62`, `TAU_ILL` 1e-8) reads rcond_1 3.765e-10 at the converged state
(scales: `SolvePolicy.scales` kind nominals), so the verdict is `UNVERIFIED` with `rank_limitation ILL_CONDITIONED`
(`verify/verdict.py` precedence). rcond_1 scales as φ² (3.067e-6, 3.670e-8, 3.765e-10), crossing 1e-8 near φ = 0.0052.
Under K04-check-policy-v1 no solver can verify φ 0.001. Panel F7's default applies: conditioning evidence, never a
tolerance change. Recorded `failed` with that class; A16 [0.001] stays a strict xfail re-pointed at this reading.

### 15.6 Scope recommendation for 0.7 (D4-3, the user's card)

Options, action text for each:
- **(a, recommended default)** "Land the enthalpy-flow trial path in W3 (W3-D4-1, W3-D4-2). W3 exits with HR φ 0.1 and
  0.01 VERIFIED and φ 0.001 recorded failed (UNVERIFIED, ill-conditioned under K04) with the negative control; the K04
  regularity question goes to 0.8." Cost: one Opus and one Sonnet work order; no ADR beyond one K03 sentence on the W3
  card.
- (b) "Keep HR φ 0.01 and 0.001 recorded failed (Q7) with the negative control for W3's exit; the trial path lands in
  0.8." Cost now: none; Q7 stays open.
- (c) "Land the path and add a K04 regularity ADR to 0.7 so that φ 0.001 can verify." Outside LINE07's scope list.

Until the card is signed, W3-D4-1 may be built on its branch (it is reversible and touches only cyclic problems); it
merges into `wp/W3` only under (a) or (c).

### 15.7 Work orders

Each acceptance also includes the surface suites and F0 as §9 states, and no VERIFIED byte of F0 or the coverage matrix
moves (a moved digit is a STOP, never re-pinned). One engineer per row, about 150k context.

| Id | Scope, files | Acceptance (numbers) | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-D4-1 | §15.4: `numerics/newton.py` (`Problem.trial_map`, `_line_search`, docstrings), `phase/contract.py` (`attempt_problem` passes the compiled problem's map), `application/v2_compiled_run.py` (carriers, map, gate); new `tests/w3/test_w3_trial_path.py`; `tests/w3/test_row5_hr.py` (φ 0.01 xfails removed; φ 0.001 A16 reason re-pointed at §15.5; `Q7` constant rewritten). Branch `wp/W3-D4-1` from `wp/W3` | Unit (hand vectors): mapped entries equal the formula bitwise; copy targets equal sources bitwise; landed and dm == 0.0 entries equal `_trial_point`'s bitwise; mt == 0.0 unchanged. Gate: HR and VCM get a map, PB, X08 cells and every F0/matrix problem get None (counter over tests/f5, f6, x08, w3). HR: φ 0.1 VERIFIED, 1 attempt, ≤ 7 it., ≤ 60 s; φ 0.01 VERIFIED, 1 attempt, ≤ 7 it., ≤ 60 s, A11 to A16 [0.01] pass; φ 0.001 CONVERGED, 1 attempt, `UNVERIFIED` with exactly one limitation `rank_limitation` `ILL_CONDITIONED`, rcond_1 within 1e-2 rel of 3.765e-10, A11 to A14 [0.001] and A12 reported as measured; A17 passes; probe iterations 4/5/8 logged beside the run's. VCM C10 VERIFIED with every C10 number; its iterations logged (a byte move of W3's own case is registered, not a STOP). PB runs, X08 cells, matrix 132/50 and F0 M1-M9 bitwise. tests/w3, f5, f6, x08: base counts plus the named moves only | Opus | 1 |
| W3-D4-2 | Records: `docs/W3_DECISIONS.md` (D4 entries, the falsifier table of §15.3, the moved xfails); LINE07-slice Q7 row answered (EO with the trial path, HR φ 0.1/0.01; D-S2 unchanged); the K03 §5.4 sentence (§15.8) and D4-3's options on the W3 amendment card text | Text matches §15.3 to §15.8 numbers; `msg_catalogue.py check` PASS if touched; no code | Sonnet | after row 1 |

### 15.8 Verification gates and ADR

| Gate | Criterion | Configuration |
| --- | --- | --- |
| G-D4a path | the unit test's bitwise clauses; `trial_map is None` on every acyclic problem | row 1 |
| G-D4b HR | φ 0.1, 0.01 VERIFIED in one attempt within 60 s; φ 0.001 CONVERGED, UNVERIFIED by `ILL_CONDITIONED` only | row 1, local and the W3 CI run |
| G-D4c VCM | C10 holds on the path | row 1 |
| G-D4d identity | F0 PASS; matrix 132/50; PB and X08 bitwise; surface suites | row 1 |
| G-D4e control | NC-HR graded failed (A17) | row 1 |

**ADR.** D-S2 is not reopened: the run stays one EO solve driven by `phase/contract.py`, and Q7's own condition ("only
if Seider VCM's recycle fails as one EO solve") is answered no for HR φ 0.1 and 0.01. K03 §5.4 takes one sentence on the
W3 amendment card (ADR 0065's U-2 card, with §14.3's): "A problem may supply a trial map; the trial point is then the
map's image of §5.3's landed x + αd. A v2 compiled problem with a cycle uses the enthalpy-flow path (W3 rulings §15.4)."
No new ADR.

### 15.9 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| D4-Q1 | Does any test or corpus run a cyclic v2 problem besides HR and VCM? | fact (row 1's gate counter) | Record the count; any VERIFIED run among them that moves is listed and judged by its own assertions, never re-pinned |
| D4-Q2 | Is φ 0.001's `ILL_CONDITIONED` an artefact of kind-nominal scales (flows span 1.05 to 40692 mol/s)? | fact (the screen at the converged state with equilibrated scales, a probe) | K04 unchanged in 0.7; the probe and any K04 change go to 0.8 |
| D4-Q3 | Use the path for every v2 problem (remove the gate)? | user preference (moves released bytes) | No in 0.7; reconsider at a release that re-pins |
| D4-Q4 | Record the path in the run record? | user preference (record form) | No new field in 0.7; it is a function of the revision |
| D4-Q5 | φ 0.01's regularity margin is 3.7× (rcond_1 3.670e-8 against 1e-8): stable on all four CI legs? | fact (CI) | Yes (a property of the converged state); a leg that differs is reported, the threshold is not touched |
| D4-Q6 | Could the composition mode (eigenvalue 0.9945, β* 0.00145 at φ 0.001) still wall from another start? | fact (a later registration) | Not designed now: the registered start converges in one attempt; a measured wall from another registered start comes back to the design lane |

## 16. HR1 ruling: which label a one-root slot holds (W3-MM4-3)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-HR1.md`, at `wp/W3` cf8664c7. The brief names "§14"; §14 and §15
exist, so this is §16 (DECISION W3-HR1-2). Probes (diagnostics, **not gate evidence**) in `~/.cache/line07/w3hr1/`:
`p1_labels.py` (route and core labels), `test_p2_cert.py`, `test_p3_core.py` (certificate rows), `test_p4_bundles.py` with
`p5_diff.py` (artifact leaf diff, `p5_diff.log`), `p6_c2.py` (the core at C = 2 and `tpd_search`), `p7_iii.py` (class
(iii)), `p8_margin.py` (Z against the inflection), `p9_boxend.py` (the core's box ends); the uncommitted variants are
`variant_V1.txt` (the route on the declared branch, the engineer's tried variant) and `variant_C1_gamma.diff` (the claim
check through `held_root` and the read-branch (γ)). Run from the worktree with `PATH=<main>/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, thread pins 1. Authorities read: §12 rules 1 to 5, §13.1, §13.4, §14.4 (none is edited
here), ADR 0064 Amendment 7 (64-o, 64-q), ADR 0081 D1, D1.1, D6, the X09 review M1/S1, FL1 §8.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| HR1-1 | No label changes on any path. `_opening` and the route's one-phase leg are openings and hold the index (rule 5); a witness holds its declared branch (§13.1); a carried slot keeps its integer (rule 3). A one-root slot's stored integer is therefore path-dependent, by design. The engineer's default (declared branch everywhere) is rejected. | none |
| HR1-2 | (γ)'s root clause, and every equality of roots between two separately produced answers, compares the **read branch**: the declared branch of the root `held_root` reads at that answer's own (T, P, x). Not the stored integer, not the raw read index. | W3-HR1-WO part A |
| HR1-3 | Finding: three verifier paths read a held root as a storage index (§12 rule 2 not applied): ADR 0081's claim check (D1.1 test 6), the C > 1 stability phases handed to `tpd_search`, and D6's root matching. On `wp/W3` they turn a held 2 at a lone top root into `claim_unbound(root)` or `unsupported`. Fixed through `held_root` and HR1-2. ADR 0081 takes one sentence (§16.4). | W3-HR1-WO part B |
| HR1-4 | (3): no artifact leaf, certificate field, record or served digest carries the label (measured); it appears only in refusal text on raise paths. Under HR1-1 no label moves, and the WO edits no compiler module, so no F0 item, pin or `model_version` moves. | none |

### 16.1 Measured

**The eight registered states** (`tests/x09/test_x09_out_of_box.py`: five `BELOW_THE_BOX`, three S1; M01 face, box
(150, 1500) K; p1, p8, p9). "Held" is the stored integer, "read" the declared branch of the root `held_root` reads at
the answer, Z the lone root's (largest root's at three roots), Z_i = (1 − B)/3 the inflection of §12 rule 1.

| State | Roots at the answer | Route held | Core held | Core's path (p9) | Read branch, both | Z | Z_i |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CH4 PH 1e5 Pa | 1 | 0 | 2 | 150 K end: 3 roots, held 2, carried | 2 | 0.99783 | 0.33298 |
| CH4 PH 5e5 Pa | 1 | 0 | 2 | same | 2 | 0.98921 | 0.33154 |
| CH4 PH 1e6 Pa | 1 | 0 | 2 | same | 2 | 0.97860 | 0.32975 |
| CH4 PS 2e6 -> 5e5 Pa (212.19966933 K) | 1 | 0 | 2 | same | 2 | 0.96891 | 0.33080 |
| NH3 PH 10 Pa | 3 | 2 | 2 | 150 K end: 3 roots, held 2 | 2 | 1.00000 | 0.33333 |
| N2 PH 1e6 Pa | 1 | 0 | 0 | both ends 1 root, held 0 | 2 | 0.99600 | 0.33012 |
| Ar PH 4e6 Pa | 1 | 0 | 0 | same | 2 | 0.96828 | 0.32262 |
| NH3 PH 1.5e7 Pa | 1 | 0 | 0 | same (150 K: liquid) | 0 | 0.18633 | 0.28706 |

- **The core's 2 is a carried opening, not a witness.** At the 150 K box end CH4 has three roots and `_opening`'s
  least-Gibbs root is index 2; the in-set PH (PS) solve from that end (`bracket [150.0, 1500.0] K, one set`, no `stage:`
  record) carries the integer to the one-root answer (rule 3), where `held_root(values, 2)` reads index 0, branch 2.
  N2 and Ar have one root at both box ends, so `_opening` stores 0 (rule 5). The core's label at one converged state
  thus depends on whether the bracket's start had three roots: rules 3 and 5 together, as written.
- **The tried variant V1** (route holds the declared branch): the four CH4 cases pass, `test_x09_s1_no_saturation_exits_early`
  N2 1e6 Pa and Ar 4e6 Pa fail on the stored integers (route 2, core 0), and `test_x09_a12_valve_and_compressor[compressor-PS1]`
  ends CONVERGED FAILED: `state_point.compressor#isen` fail `claim_unbound(root)` (ADR 0081 D1.1 test 6 reads
  `present[2]` at a one-root state) and, as its consequence, `residual.all` unsupported `fresh residual:
  invalid_trial_state` (the fresh model refuses the unbound point: "compressor#isen: not opened"). 3 failed, 19 passed.
  V1 with the claim check read through `held_root` (C1): all four X09 public cases VERIFIED.
- **The same verifier defect is reachable on the core today, without X09's route** (p6). Equimolar CH4 + Ar on the M01
  face, PH at 1e5 and 1e6 Pa to the largest root's h at 300 K: the core holds 2 at a one-root state (read index 0,
  branch 2). `tpd_search` on that claim gives `unsupported` with root 2 and `pass` with root 0. At 3e6 Pa, and for
  CH4 + N2, CH4 + NH3, N2 + Ar at all three pressures, the core holds 0.
- **The read-branch (γ) at the existing call sites** (`variant_C1_gamma.diff`: C1 and §16.3's clause, face chosen by
  component count; log `x09fl1_readbranch.log`): `tests/x09` and `tests/f5/test_fl1_early_union.py` 174 passed (115 +
  59) in 559 s. Of 26 (γ) calls, the 18 FL1 ones see b equal to the stored integers on both sides; the 8 X09 ones are
  the table above.
- **Class (iii) exists on the route's domain** (p7, 0.5 K scan, 150 to 600 K). CH4 at 6e6 Pa (P > P_c): one root
  throughout, declared branch 0 below 197.5 K and 2 from 197.5 K on. At 1e7 Pa, CH4 and N2: branch 2 throughout.

### 16.2 Ruling HR1-1: the label a one-root slot holds

| Path | Label of a slot whose state has one root | Source | Changed here |
| --- | --- | --- | --- |
| Core `_opening` | the index, 0, on either branch | §12 rule 5; §13.4; §14.4 | no |
| Core witness slot | its root's declared branch at W | §13.1 | no |
| Core slot carried by a solve | the integer it was opened or born with | §12 rule 3 | no |
| X09 route, one-phase leg (`_one_phase`) | the index, 0, on either branch | rule 5: the leg opens the point at C = 1 | no |
| X09 route, two branches; PBETA/TBETA bulk and incipient | 0 and 2 at a three-root saturation state, where index = branch | §12 rule 1 | no |

**Reasons.**
1. *The route's one-phase slot is an opening.* It is the point's first and only slot, chosen as the root stable over
   the region, at the feed's own composition, exactly what `_opening` does by least Gibbs energy. A witness is an
   incipient phase found by a stability test at a composition W other than z; §13.1 gave witnesses the declared branch
   because of a measured wrong answer at the HR drum. §14.4 keeps one-component openings on the index and reserves an
   extension for a measured wrong result (D3-Q5). Nothing here measures one.
2. *The declared branch on the route alone buys a totality loss.* With no distinct extrema the declared branch flips
   without a root-count change (class (iii), §13.4). Measured on the route's domain: a pure CH4 stream at 6e6 Pa born
   on branch 2 above 197.5 K and carried by an EO iterate below it reads nothing (rule 4: `root_absent`), where held 0
   reads the continuing root. W3-D2-4c removes that, and it is not built (D2-Q1's trigger has not fired).
3. *No label assignment makes the stored integer path-independent.* Rule 3 carries integers (the CH4 states), and class
   (i) keeps a bottom-born held 0 reading a lone top root (§13.4). Equality of stored integers between two separately
   produced answers is therefore not a well-posed requirement after §12; HR1-2 replaces it.

**The engineer's default** (the declared branch everywhere, `_opening` included, the verifier checked for
compressor-PS1) is **rejected**, with one part kept. Rejected: (a) it is §12's rejected "full branch encoding" and
§13.4's conditional W3-D2-4o, whose trigger has not fired; (b) without W3-D2-4c it turns class (iii) states into
`root_absent` (reason 2); (c) it changes the stored integer of every one-root top opening on `cubic.pr-v1` (every
supercritical-gas TP flash), and §12's warning ("one missed consumer moves ordinary bytes") is borne out: the three
missed verifier reads of §16.4 turn VERIFIED into FAILED; (d) it would still not make the integer path-independent
(reason 3). Kept: the verifier must read a held root on its branch. That is HR1-3, needed under any labelling.

**Latent-gap words**, added to §13.4's (which stand): "A slot opened by the saturation route's one-phase leg (X09 §4)
on a lone top root also holds 0 (rulings §16); carried into a three-root state it reads the bottom root without a
record. Same trigger: D3-Q5."

### 16.3 Ruling HR1-2: what (γ)'s root clause compares

For a slot s of an answer at (T, P), with x = n_s/Σn_s and `values` the face's evaluation of s's model at (T, P, x):

    b(s) = branch[h]   if the face declares branches (values.branch is not None),
    b(s) = h           otherwise,          where h = held_root(values, s.root); b(s) = None if h is None.

(γ) with every discrete field equal asserts, slot by slot in canonical order: equal phase labels, equal models,
**b(new) = b(base) with neither None**, equal signature, stability result and claim level, and its numeric parts
unchanged (|ΔT|/T ≤ 1e-10, |Δ ln x| ≤ 1e-8 on the support, the slot-total bound; ADR 0080 D4.2(d), floor there). The
stored-integer equality is removed. The same comparison is the root equality of ADR 0081 D6's matching
(`audit.rediscovery`, `audit.stream_point`): each side's b at its own state.

**Reasons.** §12 rule 1 makes a held root a density branch; the stored integer names it only up to rule 5's
exception and rule 3's history (measured: 0 against 2 at the four CH4 states, the same root read, Z 0.969 to 0.998
against Z_i about 0.33). The raw read index is storage order: across a root-count change between two answers within
(γ) the same branch has index 0 on one side and 2 on the other, and the declared branch is the label §12 made for that
case. b is computed from the evaluation each answer already implies, so it is stateless and needs no new tolerance.
Where both sides read a present index at three roots, b is the stored integer and the clause is the old one. It
differs only where a side has one root: it passes 0 against 2 reading the same lone root (rule 5 against rule 3), and
it fails 0 against 0 when one side reads the bottom root at three roots and the other a lone top root, a branch change
the old clause passed. FL1 §8 and Amendment 7's 64-q say "every
discrete field equal" without naming the stored integer; their text needs no change (HR1-Q4).

### 16.4 Finding HR1-3: verifier reads of the held integer

§12 rule 2 ("wherever a held root is read against a face evaluation, the slot reads `held_root(values, r)`") is not
applied at three verifier paths (not in §12.1 step 3's list):
1. `verify/v2_certificate.py` claim check, cause 6 `root` (475-476): `present[slot.root, 0]`.
2. `verify/phase_check.py` `_many`: the `phases` list (591-596) carries `point.roots`, the stored integers, into
   `_stability_many`'s reference (`recheck_witness`), `_closed_forms` and the `ClaimedPhase`s that `tpd_search` indexes
   (`tpd_search.py` 260, 460, 661, 674); `_claimed` (969-1012, the audit's stability) the same.
3. `verify/audit.py` `_same` (71): stored-integer equality between the rediscovered or re-flashed state and the claim.

A W3 defect: before §12 a held integer absent as an index raised `root_absent` in the flash, so no claim reached the
verifier holding 2 at a lone root; since §12 the core produces one (§16.1, p6), and paths 1 and 2 grade it false
(`claim_unbound(root)`, then FAILED; `unsupported`). Path 3 is the same class (a claim carried from a three-root
opening against a cold rediscovery that opens at one root), inferred, not run. **ADR 0081 needs one sentence**
(Accepted text: D1 "held root (a `single` method's root index ...)", D1.1 test 6 "the slot's root index is one the
fresh face reports present", D6 "match ... by model, root and composition"). Proposed for the W3 amendment card
(U-2 (a)), not written here: "Under `single` a held root names a density branch (ADR 0064 Q4.R6, W3 rulings §12):
test 6 holds iff the held root reads a present root at the slot's (T, P, x_j) (`held_root`), and D6's matching compares
the branch each slot reads at its own state (W3 rulings §16)." No number, schema, certificate field or frozen interface
changes; a check outcome changes only where a held integer is absent as an index and read on its branch.

### 16.5 Answer to (3): does the label reach an identity, a certificate or a digest

- *Code read.* `Slot.root` flows to `FaceFlash.slots`, the contract's openings, the EO slots, `PointEvaluation.roots`,
  `ClaimedSlot.root`, `PhasePoint.roots` and the verifier's reads. It is serialized nowhere. It appears as text only in
  refusals (`root_absent: ... root <r> ...`; the attempt note `root_absent(<point>, <label>, <r>)`), that is on raise
  paths. Stability trial names `root[<k>]` enumerate unread roots by index, not the held label.
- *Measured* (p4, p5): the four X09 public bundles solved at cf8664c7 and with V1 + C1 (the route's label moved: V1
  alone fails `compressor#isen` on it). 9756 JSON leaves, 28 differ, all provenance or time: per case `model_version`
  in the run manifest and in the certificate, the run manifest's `structural_sha256`, `manifest_sha256` and its entry
  for `solution-certificate.json` (each over `model_version`), `elapsed_seconds`, `started_at`. `model_version` moved
  because V1 edits `phase/multiphase.py`, a `COMPILER_MODULES` file (by construction for any edit there), not because
  of the label. No check row, solution-state value, `phase_report` entry, record or digest moved.
- *F0 and served digests.* Q-6's probe counted 0 `cubic.pr-v1` events in F0 (§13.1); the corpus's `pr-c1-v1` items are
  a legacy FSR1 run and a provider sample. The surface suites name `pr-c1-v1` only in inventory text.

**Answer.** The label is carried by no replay identity, certificate field or served digest. Under HR1-1 no label
moves; the WO edits only `verify/` files and tests (none in `COMPILER_MODULES`), so `model_version`,
`COMPILER_SHA256_PIN`, the PERF pins and F0 do not move. Had the route's label moved (V1), only `model_version` and the
hashes over it would have moved, a registered re-pin under the pre-1.0 policy, and F0 not at all.

### 16.6 Work order W3-HR1-WO

| Id | Scope, files | Acceptance (numbers) | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-HR1-WO | Part A, (γ) on read branches: `verify/audit.py` (`read_branch`), `tests/f5/test_fl1_early_union.py` (`_gamma`, its 6 call sites), `tests/x09/test_x09_out_of_box.py`, `tests/x09/test_x09_route.py`. Part B, the verifier's reads: `verify/v2_certificate.py`, `verify/phase_check.py`, `verify/audit.py` (`on_branches`); new `tests/w3/test_w3_hr1_reads.py`. No file under `phase/`, `methods/`, `material/` | HR1.A1 to A8 below. `tests/x09` 118 passed (115 + 3 new); `tests/w3` + `tests/f6` 855 passed, 3 xfailed (851 + 4 new); `tests/f5` 689 passed, 1 skipped, 13 xfailed; `tests/x08` at cf8664c7's counts; surface suites 2555 passed, 28 skipped; F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `COMPILER_SHA256_PIN` and every pinned digest unmoved; `ruff check .`, `ruff format --check .` clean; `codehealth diff` reported. A moved byte, pin or digest, or an existing test whose outcome changes: STOP | Opus | next on `wp/W3`; before W3's reviewer pass |

Steps (one engineer, about 100k context; two commits, A then B, each with its tests):
1. `verify/audit.py`: `read_branch(values: PhaseModelValues, root: int, k: int = 0) -> int | None`, §16.3's b on a
   given evaluation (`held_root`, then `values.branch[h, k]` where declared); `on_branches(face, state: ClaimedState)
   -> ClaimedState`: each slot whose root is not None gets b at (state.temperature, state.pressure, n/Σn) on its model,
   −1 where b is None; `face` None returns `state` unchanged. Exported. Module docstring: matching compares read
   branches (W3 rulings §16).
2. `tests/f5/test_fl1_early_union.py` `_gamma(new, base, face)`, `face` required: the root clause is §16.3's b (through
   `read_branch` on `face.evaluate` at each answer's own T, P and slot composition); the `(model, root)` list becomes
   the model list. Call sites pass `W1` where the test flashes `"W"` and `WH` where it flashes `"WH"` (A13: by `which`).
   `tests/x09/test_x09_out_of_box.py`: `_gamma(route, core, face)` in both tests, then HR1.A2; HR1.A3. Commit A.
3. `verify/v2_certificate.py` cause 6: the slot's evaluation as now, `held_root(values, slot.root) is None` gives
   `root`. In `audit()`: `rediscovery_check(point, on_branches(face, claim), found)` with `found` mapped by
   `on_branches` when it is a `ClaimedState`, `face = model.phase_face(point)`; for `stream_check` the parent claim and
   `state_found` mapped with `model.phase_face(source.point)` before members and siblings are sliced.
4. `verify/phase_check.py` `_many`: build `phases` with `active[j][1]` (the index `held_root` returned) in place of
   `roots[j]`; the absent path is unchanged (it returns at 515-520, before stability). `_claimed`: per phase one face evaluation at
   (family, T, P, w), the root is `held_root`'s index; None returns `root_absent: no root <r> at T=<T!r>, P=<P!r>` (the
   text of line 855), which `audit_checks` already reports as `unsupported`.
5. After steps 3 and 4, every index read of a held root in `verify/` goes through `held_root` or uses an index it
   returned; list the remaining `[<x>.root` reads with one line each in the WO log (enumerations and returned indices).
6. Tests HR1.A4 to A7; the identity runs; `docs/W3_DECISIONS.md` `## W3-HR1-WO` with every number and the pre-fix
   controls. Commit B. Docstrings only in the files touched; `material/model.py`'s `ClaimedSlot` docstring ("a face's
   root index") is left (a compiler module; recorded for the next WO that edits it).

**Assertions** (each exact unless stated; "pre-fix" is cf8664c7, measured by the engineer and logged).

| Id | Test | Assertion | Why it cannot pass by accident |
| --- | --- | --- | --- |
| HR1.A1 | the 8 `_gamma` call sites (FL1: A2, A9 ×2, A10, A13, A16; X09: the two tests) | pass with §16.3's clause and the face given (pre-validated, §16.1: 174 passed) | A3 shows the clause fails on a wrong branch |
| HR1.A2 | the two X09 out-of-box tests, all 8 states | route held, core held, root count and both read branches equal §16.1's table; at the four CH4 states the stored integers differ (route 0, core 2) | registers the states *because* the stored integers differ there, and N2, Ar, NH3 where they agree; a later change to the core's path fails here and comes back to the design lane as a registered move (the message says so), never edited |
| HR1.A3 | 2 new cases in `test_x09_out_of_box.py` | NH3 PH 10 Pa (three roots), the core's slot replaced by root 0: `_gamma` raises (b 0 against 2); CH4 PH 1e5 Pa (one root), the core's slot replaced by root 1: raises (b None) | mutation controls: the clause is not vacuous at a three-root and a one-root state |
| HR1.A4 | new `test_x09_hr1_compressor_on_declared_branches` in `test_x09_route.py` | the compressor case solved with `multiphase._one_phase` wrapped to return its root's declared branch at the returned T (a test seam, V1): ("completed", "CONVERGED", "VERIFIED"); the wrapper mapped at least one one-root result 0 -> 2; outlet T within `REL` of `PS1`, signature ("FLUID",), amounts [1.0] | pre-fix: CONVERGED FAILED, `state_point.compressor#isen` `claim_unbound(root)` (measured) |
| HR1.A5 | 2 cases (1e5, 1e6 Pa) in `tests/w3/test_w3_hr1_reads.py` | equimolar CH4 + Ar, M01 face, PH to the largest root's h at 300 K: the core holds 2 with one root at the answer (asserted first); `phase_check` at C > 1 (state built as `tests/f5/test_phase_check_cgt1.py` builds one) gives a `stability` row with roots (2,) equal to the row with roots (0,) in result, reason and value (bitwise), result `pass` | pre-fix: (2,) not equal to (0,) (`tpd_search` `unsupported` against `pass`, measured) |
| HR1.A6 | 1 case (1e5 Pa), same file | `audit_checks`' `audit.stability` row with roots (2,) equal to (0,), result `pass` | pre-fix expected `unsupported` against `pass` (p6 calls `tpd_search` on this claim directly); if the engineer measures them equal, A6 does not test the fix: reported, kept as a regression check |
| HR1.A7 | 1 case, same file | at the A5 1e5 Pa state, `match` after `on_branches`: a claim slot held 2 pairs with a found slot held 0 (one pair, nothing unmatched); a claim slot held 1 is unmatched; at NH3 300 K, 10 Pa (three roots) slots held 0 and 2 of one composition are unmatched | covers equal, absent and different branches |
| HR1.A8 | identity | the counts and checks of the WO row | a move is a STOP, not a re-pin |

### 16.7 What this does not establish

- That a one-root slot's stored integer is path-independent. It is not (rules 3 and 5); nothing here changes that.
- That a held 0 on a lone top root is safe under a warm start or an EO iterate into a three-root state (the (ii-o) gap,
  now including the route's one-phase leg; D3-Q5, HR1-Q3).
- That b is continuous across a class (iii) inflection crossing: two answers within (γ) on either side of one would
  differ in b without a physical difference. No registered state is near one (Z − Z_i ≥ 0.64 at the vapour states,
  0.10 at NH3 1.5e7 Pa).
- Anything about the core's own stored-integer comparisons between slots of different provenance (`_bracketed`'s union,
  `_spec_bracket`'s incipient, `phase_check._not_canonical`'s fallback; HR1-Q2).
- Validation of X09's states. (γ) is a differential between two algorithms; the anchors stay `benchmarks/x09/
  reference.json`. The artifact measurement of §16.5 covers the four X09 public cases and a code read; it does not
  cover a run that raises `root_absent` with a moved label, where the refusal text carries the integer.

### 16.8 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| HR1-Q1 | Does ADR 0081's sentence (§16.4) go on the W3 amendment card? | user preference (record form) | Yes, one sentence on U-2 (a) beside §13.1's and §14.3's; the WO is built on `wp/W3` before the card (reversible); W3 merges only after the card, as it already must |
| HR1-Q2 | Do the core's stored-integer comparisons between slots of different provenance (`multiphase.py` union and incipient `extra`, `phase_check.py:641`) ever see integers that differ while the branches read agree? | fact: a counter probe over `tests/f5`, `tests/x08`, `tests/w3`, `tests/x09` at the WO's head | Nothing built in 0.7 (`multiphase.py` is a compiler module); count 0 recorded with the WO; a count > 0 with a wrong result comes back to the design lane |
| HR1-Q3 | Does any registered EO run carry a route-held 0 from a one-root state into a three-root state? | fact: the Q-6 probe (read branch per slot at opening and at each `solve_set` exit) over `tests/x09`'s public cases and `tests/w3`'s reactor cases | Not measured in this WO; recorded with the latent-gap words; a wrong result triggers W3-D2-4c, then a one-component opening and route encoding |
| HR1-Q4 | Is HR1-2 an ADR 0064 amendment (64-q's "every discrete field equal")? | user preference (record form) | No: 64-q does not name the stored integer; DECISION W3-HR1-1 and the register entry at W3's close. If the W3 reviewer judges otherwise, one sentence joins U-2 (a) |

## 17. WO3a-S1 ruling: what β names at a βP point (single face, split face, the β = 0/1 edge)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-WO3a-S1.md`, at `wp/W3` 2bb3f34b, on STOP W3-WO3a-S1
(`docs/W3_DECISIONS.md`, `## W3-WO3a`). Probes (diagnostics, **not gate evidence**) in `~/.cache/line07/w3s1/`, each with
its `.log`: `pa_bracket.py` (the edge bracket with β counted by character, streams 12 and 7), `pb_split.py` (the split
face at C_active = 1, interior β by union and lever; the split edges), `pc_xform_column.py` (the β column of Σ_p n_p h_p
with and without the incipient term against one-sided differences), `pd_tpd.py` (the verifier's own search on the edge
claims), `pe_cols_tbeta.py` (z and P columns against central differences; TBETA controls), `pf_pure_edges.py` (VCM.A6's
C_active = 1 edges through X09's route). The engineer's probes are `docs/briefs/LINE07-W3-WO3a-S1-probes/` (main tree).
Run from the worktree with `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, thread pins 1. Authorities read: ADR
0065 Amendment 9 (9-7, row 3, row 5), ADR 0064 Amendments 6 and 7, §12, §13.1, §16 here, X09 registration decision 4,
`docs/F5_DECISIONS.md` F5-W2c2-2, -3, -F3, `tests/f5/test_implicit_rows_w2c2.py`. None is edited here.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| S1-a | On a `single` face β counts the slots whose closure character is `vapour_like` (engineer's default **accepted**), built at β* ∈ {0, 1} only at C_active > 1 (interior refused as today: **narrowed**); the incipient's root and seed are the bracket's own two-phase side, **not** Wilson K and not a fixed 2/0 rule (**rejected**: measured unnecessary) | W3-WO3a-R |
| S1-b | On a `split` face an interior β at C_active = 1 is the collapsed bracket's union with the β lever and one fixed-set solve (**accepted**, narrowed to C_active = 1, one slot per side); elsewhere `set_change` stays refused | W3-WO3a-R |
| S1-c | `vapor_fraction` maps to `VAPOR` on a face with a VAPOR model and to `vapour_like` on a `single` face (**accepted**). The incipient's one-sided β column is reported where its family is active, i.e. on a `single` face, as a zero-amount member of FLUID's rows with the bulk's values (**accepted, specified**); on a `split` face the incipient's family is inactive and Q5.R7 labels it, so the column cannot be reported: split edges and single-face interior β are refused typed at the material layer (**amended**). `implicit_rows`' incipient sign comes from the boundary, not from the model | W3-WO3a-R |
| S1-d | X09-WO2-1 is **extended**, not superseded. Measured: no existing number, served digest, frozen interface or F0 item moves; `compiler_sha256` and `model_version` move by construction (registered re-pin). **Finding S1-F1:** the certificate would read a βP point as a TP point (`phase_admissibility.<point>.spec` `not_applicable(TP_POINT)`, nothing checks β or the saturation): an honest `unsupported` in W3-WO3a-R, the checks in new W3-WO3c before WO3b. ADR text: ADR 0064 Amendment 6 (Proposed, W3's) takes S1-a, S1-b, S1-c's refusals and the β rows; ADR 0065 Amendment 9 row 3 and row 5's order read §17 (erratum on the W3 card) | W3-WO3a-R, W3-WO3c |

### 17.1 Measured

| What | Number | Probe |
| --- | --- | --- |
| Stream 12, β* = 0, 1215900 Pa, β by character, edge bracket | T 366.72242697504487 K (rel 1.55e-16 vs VCM.A7); W_VC 0.9366982808165513 (rel 0.0); 43 TP flashes, 1 Newton step, 7.3-7.8 s | `pa` |
| Stream 7, β* = 1, 2634450 Pa | T 428.8392621517436 K (rel 0.0 at print precision vs `Tdew_z7_26atm`); 43 TP flashes, 1 Newton step, 8.1-8.6 s | `pa` |
| The bracket's extra slot and the bulk (root, Π) | stream 12: extra (2, 0.5203) vapour_like, bulk (0, 8.1285); stream 7: extra (0, 7.532) liquid_like, bulk (0, 0.4125); W at stream 7 has one root, declared branch 0 | `pa` |
| TBETA at the reference T, same rule | stream 12 β 0: P 1215900.0000000012 Pa (rel 9.6e-16); stream 7 β 1: P 2634450.000000005 Pa (rel 1.9e-15) | `pe` |
| `implicit_rows` dT/dβ at stream 12, `phase="vapour_like"` | today's sign rule (`incipient.model == phase`): −27.638174419971186 K; sign by the boundary: +27.638174419971186; one-sided FD (h = 1e-4): 27.638173945661038 (rel 1.7e-8). At stream 7 both rules give −1 (the right sign, by accident) | `pc` |
| β column of Σ_p n_p h_p (the X-form row's point part), one-sided second-order FD into the two-phase side | stream 12: FD 6.940062e6 W; with the incipient term rel 3.39e-9 (|h| 2e-4: 1.35e-8, 5e-5: 8.4e-10, O(h²)); **without it rel 1.35e-1** (term 9.34e5 W). Stream 7: with 6.86e-12; **without 5.36e-1** (term 7.60e6 W) | `pc` |
| z and P columns at both edge points (T, bulk amounts, W), Richardson central, relative step 1e-6 | worst 3.97e-9 (stream 12), 1.49e-8 (stream 7) | `pe` |
| Split face (sheet), pure B, 1e5 Pa, β* = 0.25 | collapse [359.9999999998545, 360.0000000000364] K, sides {LIQUID} / {VAPOR}, 44 TP flashes; union + lever + one solve: T 360.0, amounts VAPOR 0.25, LIQUID 0.75, 1 Newton step, test witness None; rows: dT/dβ −0.0, dn_V/dβ (0, 1, 0), dT/dP 3.5798478510422e-4 K/Pa | `pb` |
| Split face, β* = 0 and 1 (today's flash) | T 360.0 both; incipient VAPOR (β 0) and LIQUID (β 1), out of the signature | `pb` |
| Verifier's own search (`verify/tpd_search`) on the bulk claim | at the reference T: tm* 0.0 (stream 12, end on root 2, Π 0.520), 6.52e-16 (stream 7, root 0, Π 7.532), result `pass`. T moved 1e-6 K into the one-phase side: +1.55e-8, +1.34e-8 (`pass`); into the two-phase side: −1.55e-8, −1.34e-8 (`fail`, TAU_TM 1e-8); 1e-3 K: ±1.55e-5, ±1.34e-5 | `pd` |
| VCM.A6's C_active = 1 edges through X09's route | stream 11 (HCl, β 1, 1215900 Pa): rel 2.3e-16; 14 (VC, β 1, 486360 Pa): 8.2e-15; 15 (EDC, β 0, 486360 Pa): 7.2e-15; incipient on the other root (0 for β 1, 2 for β 0) | `pf` |

### 17.2 Ruling S1-a: β on a `single` face at C_active > 1

1. *What β counts.* β = Σ_p n_p / n over the slots whose character is `vapour_like`: Π ≤ `LIQUID_LIKE_ABOVE` at the
   slot's own (T, P, x_p) on the root `held_root` reads, the expression `_closure` writes into `FaceFlash.characters`.
   In `_spec_bracket` each bracket point's TP flash is counted this way. On a face with a VAPOR model (and wherever
   `phase` is a model name) the count stays `s.model == phase`, operation for operation. Reasons: it is the quantity
   the point reports as vapour (`FaceFlash.characters`, `PhaseOutlet.character`, X09-WO2-1's token), so a spec and the
   stream table read one definition; a held integer is path-dependent (§16.2) and the declared branch flips without a
   count change at class (iii) states (§13.4), neither of which is a phase name. The near-critical limitation of Π
   (both slots one character) is the same limitation the reported characters already carry; at the registered states
   the nearest Π to the threshold is 0.520 (`pa`).
2. *Where.* At C_active > 1 on a `single` face only β* ∈ {0, 1} is built. An interior β* keeps today's refusal,
   `construct_unavailable(flash_face:<form>:<token>, design-lane)` (same code and params). Reason: an interior
   fixed-set solve needs the counted set held through Newton while Π moves with the iterate (a character is a state
   function with a threshold, not a held label); no registered state or reference exists; neither row 3 nor WO3b needs
   it (VCM.A6, A7 and the dew point are edges).
3. *The edge path is today's.* The bracket collapses onto the boundary; the bulk is the side where the counted phase is
   absent (β* = 0) or alone (β* = 1); the one extra slot of the other side is the incipient seed, its root and
   composition as that TP flash holds them (a witness born on its declared branch, §13.1). The extra-slot test
   `(extra.model == model) != (target == 0)` reads, under a character token, "the extra slot's character is the
   token's at β* = 0 and not the token's at β* = 1", else the existing `FlashError` (same text).
4. *The engineer's Wilson-K seed and the fixed roots (vapour 2, liquid 0) are rejected.* Measured: the bracket's seed
   converges in one Newton step to the references (`pa`); the trivial solution of STOP S1 came from seeding W = z by
   hand, outside the bracket. A second seed path would need its own triviality guard and root choice for no measured
   gain. The roots the bracket produced (2 and 0) agree with the engineer's rule here; as a rule it would override
   §13.1's declared-branch birth elsewhere.
5. *Stability.* As on `split` faces: `_test` on the bulk at the converged T (existing). The verifier's independent
   search on the same claims gives tm* 0.0 and 6.52e-16 (`pd`).
6. *TBETA.* The same rule (the bracket is shared; free P). Measured as a control (`pe`); not wired to the material
   layer (no {beta, T} spec).
7. *`implicit_rows`.* The incipient slot enters the balance as β n W at β_b = 0 and (1 − β) n W at β_b = 1, so its β
   column is **+n W_i when `target == 0.0` and −n W_i when `target == 1.0`**; this replaces
   `1.0 if incipient.model == phase else -1.0`. Every existing call is bitwise unchanged: the only caller with an incipient
   (`tests/f5/test_implicit_rows_w2c2.py`) passes target 0.0 with a VAPOR incipient (sign +1 both ways) and 1.0 with
   a LIQUID incipient (−1 both ways). Under a character token the old rule is wrong at β_b = 0 (`pc`: −27.638 against
   +27.638). The PBETA/TBETA spec row without an incipient keeps `s.model == phase` (split faces only reach it).

### 17.3 Ruling S1-b: an interior β at C_active = 1 on a `split` face

At C_active = 1, π = 2 = C + 1 makes T independent of β at fixed P: β(T) jumps from 0 to 1 at T_sat and the bracket
collapses onto that jump (F5-W2c2-F3's "set change at an interior spec"). Built: when the collapsed bracket's sides
differ, the feed has one component of positive amount, and the two sides hold one slot each, exactly one of them counted
(`s.model == phase`), `_spec_bracket` takes their union (PH's union rule: a side's slot joins unless the same model,
root and composition within TAU_COMP is already there; the joining slot takes `_next`'s label), sets the counted slot's
amounts to β* z and the other's to (1 − β*) z (exact at C_active = 1, PH's `_lever` is not used), solves once with
`solve_set(face, union, z, p, t_mid, form, β*, model=phase)` from the midpoint, records
`set change at [<lo>, <hi>]: union of 2 slots`, runs `_test`, and applies `_closure_within_tau_beta` as `_bracketed`'s
union does. Any other collapse at an interior spec (C_active ≥ 2, or other side shapes) keeps
`construct_unavailable(flash_face:<form>:set_change, design-lane)`. The fixed-set Jacobian is regular there: at
C_active = 1 the equality row has only its T entry (ln φ is degree 0 in n), and with the balance and the β row
det J_u = −n_V n_L ∂(ln φ_V − ln φ_L)/∂T ≠ 0 off the critical point (`pb`: dT/dβ −0.0, dn_V/dβ (0, 1, 0)). The general
union at C_active ≥ 2 is the same code but has no registered state; it waits for one.

### 17.4 Ruling S1-c: what the material layer reports

1. *Names.* `material/model.py` `SPECS` gains {beta, P} → `PBETA` and `SPEC_KINDS["beta"]` = {`dimensionless`};
   `phase/types.py` `SPECS` the same (the `Literal` widened). `phase/flash.py` gains `beta_phase(face) -> str | None`:
   `"VAPOR"` when `"VAPOR"` is one of `face.phase_models`; `"vapour_like"` when `face.fluid_model == "single"` and
   `face.phase_models == ("FLUID",)`; else None. `native_flash` passes `phase=beta_phase(face)` for PBETA.
   `units_v2/compile.py`: `_XP_SPECS["vapor_fraction"] = ("beta", "molar")` and `_spec_entry("beta", "molar")` →
   `("beta", "dimensionless")` (any other kind for beta refused as today, `state_point_spec:beta/<kind>`).
2. *What is served, by face and β\* (else refused typed, `StatePointRefusedError`, foundation `design-lane`).*

| Face | β* ∈ {0, 1} | 0 < β* < 1 |
| --- | --- | --- |
| `single`, C_active = 1 | served (X09's `_pure_beta`, incipient on the other root) | refused `state_point:PBETA:single_interior` |
| `single`, C_active > 1 | served (S1-a) | refused `state_point:PBETA:single_interior` |
| with a VAPOR model (`split`) | refused `state_point:PBETA:split_edge` | served (in-set bracket, or S1-b at C_active = 1) |
| `beta_phase` None, or the provider not a `NativeProvider` | refused at registration `state_point_spec:beta/P` | same |

   The two value-dependent refusals are raised in `MaterialModel._flash` before the flash, from the inputs' β, so
   `open`, `discover` and `settle` raise them alike. Reasons: single-face interior β needs a counted set through
   `_newton` and `implicit_rows` that no `phase` model name supplies (the solver counts `s.model == phase`; with
   `vapour_like` it counts nothing and J_u is singular); a split edge needs the incipient's one-sided column in an
   **inactive** family, whose outputs Q5.R7 labels +0.0 with +0.0 rows, so the X-form row's β column would miss
   n h_inc (13.5 % and 53.6 % of the column at the two cubic edges, `pc`; the split case is the same algebra) and
   neither D6 nor Q5.R7 is amended here.
3. *The incipient at a served edge (`single` face).* `_evaluate_face` passes `model=phase`, and at β* = β_b the
   opened point's incipient (`FaceFlash.incipient`) as `solve_set(..., incipient=)` and `implicit_rows(...,
   phase=, incipient=)`. The incipient stays out of the signature and out of every per-slot field of
   `PointEvaluation` (`amounts`, `roots`, `phase_amounts`, `phase_amount_rows`, `phase_enthalpies`,
   `phase_enthalpy_rows`, `phase_models`; DECISION F5-W2b-2). It enters the FLUID family's outputs as follows.
   **Values:** exactly the bulk-only point's (it adds +0.0 to every amount and extensive sum, and a family's
   intensive output is the bulk slot's own value, not a pooled quotient). **Rows,** added to the bulk-only rows, in
   the β column only (`s` = +1 at β_b = 0, −1 at β_b = 1, n = Σ z): `FLUID.n` += s n; an intensive per-phase output
   o (h, s, v, Z, cp) += s n (o_inc − o_b) / n_b, o_inc the incipient's value at (T, P, W, its root) on the
   convention; a mixture output (`enthalpy_flow`, `entropy_flow`) += s n y_inc(W), y_inc its molar value on the
   convention. These are the pooled rows of a member with amount +0.0 and amount row s n W (`_pooled`'s algebra with
   n_k = 0), so `amount_weighted("h", "FLUID")` has the β column d(n_b h_b)/dβ + s n h_inc, the one-sided
   derivative (`pc`). The incipient's own intensive rows never enter (each is multiplied by its +0.0 amount).
4. *A served edge point at another β.* At inputs whose β is not β_b, the opened set does not apply: `_evaluate_face`
   raises `SetChangedError` (the incipient would be a bulk slot), as for a removed slot. β is pinned by the
   specification row, so a converged run reaches only β_b. *Erratum (§22.5, W3-S4-WO, 2026-12-19): read "β is
   pinned by the specification row, and K03 §5.3 (e) keeps it at β_b bitwise at every trial and iterate of a Newton
   attempt that opens there, so a run reaches only β_b".*
5. *The certificate in the meantime (S1-F1, §17.5).* `verify/v2_certificate.py` gives a point whose first spec
   quantity is `beta` its spec as `("beta", β from x)` with no tolerance, and `verify/phase_check.py` writes that
   point's `phase_admissibility.<point>.spec` as `unsupported`, reason exactly
   `phase_check: beta spec not built (W3-WO3c)`, requesting no `beta` item from the phase outputs. Never
   `not_applicable(TP_POINT)`.

### 17.5 Ruling S1-d: X09-WO2-1, identity, certificate, ADR

- **X09-WO2-1 extended.** The character token stays the name of β's phase on a `single` face. It was built at
  C_active = 1 (every β, X09's route, unchanged); it is now built at C_active > 1 for β* ∈ {0, 1}. The refusal for an
  interior β at C_active > 1 keeps its code and params. Nothing of X09's route changes.
- **Identity (measured on the tree at 2bb3f34b).** (i) No existing flash or rows call changes bits: the character
  count runs only under a token on a non-pure `single` face, which raises today; the sign rule is bitwise on the only
  incipient caller (§17.2 item 7); the C_active = 1 union runs only where `set_change` raises today. (ii) No test pins
  `set_change` or a token refusal at C > 1 (`grep` over `tests/`: none); the refusal `state_point_spec:vapor_fraction/P`
  is pinned only by the three tests named in the brief. (iii) No served surface names it: `grep` of `schemas/`,
  `benchmarks/t08/`, `src/openflowsheet/messages` and the surface suites (`tests/test_t07_*`, `tests/test_t08_w2_*`,
  `tests/test_m07a_surface_chain.py`) finds no `vapor_fraction/P`, `PBETA` or `set_change`; the support envelope's
  four "strict xfail, F6-W5b2b-F1" notes are text of existing manifests, which no WO here rewrites.
  (iv) `docs/interfaces-frozen.md` names no spec table, `FaceFlash`, `FaceRows` or `implicit_rows`; their fields and
  signatures do not change. (v) `phase/multiphase.py`, `phase/flash.py`, `phase/types.py` and `material/model.py` are
  in `COMPILER_MODULES`: `compiler_sha256` and every `model_version` move by construction, a registered re-pin of
  `COMPILER_SHA256_PIN` in the WO's commit (precedent DECISION W3-R1-3b-mv); `units_v2/` and `verify/` are not. F0
  holds no v2 `cubic.pr-v1` run (§13.1, §16.5): F0 is expected to pass unchanged, and a move is a STOP.
- **Finding S1-F1 (certificate).** `v2_certificate.point_checks` builds a spec flow only for `h` and `s`; any other
  first quantity gets `flow = None`, and `phase_check` then writes `phase_admissibility.<point>.spec` as
  `not_applicable(TP_POINT)`. A βP point would be certified with nothing checking β, and at an edge nothing fixes T:
  a subcooled liquid at any T below the bubble point has β = 0, one phase (equilibrium vacuous) and passes stability.
  S1-c item 5 makes it `unsupported` in W3-WO3a-R; W3-WO3c builds the rows (§17.7).
- **ADR text (findings; not written here).** ADR 0064 Amendment 6 (Proposed, W3's, rides the W3 card U-2 (a)) takes:
  S1-a items 1 to 3 and 7 (β's phase on a `single` face at C_active > 1; the incipient sign), S1-b, the table of S1-c
  item 2, and §17.7's two rows (they extend Amendment 1 D7's phase_check spec row). ADR 0065 Amendment 9 (Accepted)
  takes an erratum on the same card: row 3 reads W3-WO3a-R and W3-WO3c (§17.6, §17.7), row 5's order gains WO3c, and
  9-7's "built by W3-WO3a" reads "by W3-WO3a-R (W3 rulings §17)". Row 3's acceptance (3) as written asks for central
  differences in every column; at β* ∈ {0, 1} the β column has no other side, so it is one-sided (this document
  amends that clause; F5-W2c2-2 already measured it one-sided).

### 17.6 Work order W3-WO3a-R (replaces ADR 0065 Amendment 9 row 3)

| Id | Scope, files | Acceptance | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-WO3a-R the βP state point | `phase/multiphase.py` (`_spec_flash`: the token refusal only for an interior β; `_spec_bracket`: the count of S1-a item 1, the extra-slot test of item 3, S1-b's union; `implicit_rows`' sign, item 7; docstrings of the module's PBETA paragraph, `flash_face`, `solve_set`, `_spec_bracket`, `implicit_rows`); `phase/flash.py` (`beta_phase`, `native_flash`, `_equilibrium` passing `phase` and `incipient`); `phase/types.py`; `material/model.py` (`SPECS`, `SPEC_KINDS`, the registration refusal, `_flash`'s two refusals, `point_scales` and the scaled residual for PBETA (Q-S1-3), `_evaluate_face` per S1-c items 3 and 4); `units_v2/compile.py` (`_XP_SPECS`, `_spec_entry`, the module docstring's refusal sentence); `units_v2/binding.py` (docstrings only: `derived_targets` admits β through `_XP_SPECS`); `verify/v2_certificate.py`, `verify/phase_check.py` (S1-c item 5 only); tests below | W3S1.A1 to A12; `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no new failures and no changed outcome except the three pinned tests (A12); F0 PASS; surface suites; `COMPILER_SHA256_PIN` re-pinned (the only pin that moves), named in the commit; `ruff check .`, `ruff format --check .`; `codehealth diff` reported (`_spec_bracket` will grow: split S1-b into a helper) | now | Opus; `reviewer` (phase logic, derivatives) |

Steps: (1) flash layer and its tests (A1 to A5), one commit; (2) material layer, compile, the interim verifier rows and
their tests (A6 to A12), one commit; (3) the decisions log `## W3-WO3a-R` with every number quoted below and the
re-pin. What may not move: any existing `FaceFlash`, `FaceRows`, `tests/f5` printed number (MG-PBETA 2.81e-9, MG-TBETA
6.75e-9 and the one-sided β lines of `test_implicit_rows_w2c2.py -s` bitwise), X09's outputs, F0, served digests. A
move is a STOP, not a re-pin.

**Assertions** (new file `tests/w3/test_w3s1_beta_point.py` unless stated; `pa`…`pf` are §17.1's measurements).

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3S1.A1 | `flash_face(..., "PBETA", 1215900.0, 0.0, phase="vapour_like")` at stream 12's amounts: T within 1e-8 rel of 366.72242697504479 K (VCM.A7); signature ("FLUID",), characters ("liquid_like",); incipient `vapour_like` at (T, P, W, its root); W_VC within 1e-8 rel of 0.93669828081655125. Stream 7, 2634450.0 Pa, β 1: T within 1e-8 rel of 428.83926215174357 K; characters ("vapour_like",); incipient `liquid_like` | VCM.A7's registered 1e-8; measured 1.55e-16 and 0.0 (`pa`), margin > 1e7; the next physical error (a wrong phase counted, a trivial W, bubble for dew) moves T by kelvins | today's code refuses both (`construct_unavailable` / outside the box); the incipient's character is asserted, so a count by model or a swapped extra-slot test fails |
| W3S1.A2 | TBETA controls: T 366.72242697504479 K, β 0, stream 12: P within 1e-8 rel of 1215900 Pa; T 428.83926215174357 K, β 1, stream 7: P within 1e-8 rel of 2634450 Pa | measured 9.6e-16, 1.9e-15 (`pe`); the reference T carries ≈ 1e-16 relative, dlnP/dlnT ≈ 10 | independent anchor: the registered inputs P, reached through the inverse function |
| W3S1.A3 | interior refusals unchanged: stream 12 β 0.5 `phase="vapour_like"`: `FlashRefusedError`, coded `construct_unavailable` {construct `flash_face:PBETA:vapour_like`, foundation `design-lane`} | exact | registers the boundary of S1-a item 2 |
| W3S1.A4 | split face (`tests/f6/sheet_method.fresh()`), pure B (0, 1, 0), 1e5 Pa, `phase="VAPOR"`, β 0.25: T within 1e-12 rel of 360.0 K; slots (VAPOR, LIQUID) with amounts within 1e-12 of (0.25, 0.75); `stability.witness` None; a record `set change at [...]: union of 2 slots`. β 0.25 on a two-component sheet feed whose bracket collapses is not registered (none known) | sheet T_sat 360 K by construction; measured 360.0 and (0.25, 0.75) exactly, 1 Newton step (`pb`) | today refuses `set_change`; amounts swapped (β on LIQUID) give (0.75, 0.25) |
| W3S1.A5 | `implicit_rows(..., "PBETA", 0.0, phase="vapour_like", incipient=)` at A1's stream 12 point: dT/dβ within 1e-5 rel of the one-sided second-order difference (−3f(0) + 4f(h) − f(2h))/2h, h = 1e-4, the displaced points solved by the fixed-set seam of `pc` (a face exposing FLUID twice so the incipient is counted by model); and the four existing incipient lines of `test_implicit_rows_w2c2.py -s` print bitwise as at 2bb3f34b | F5-W2c2's 1e-5; measured 1.7e-8 (`pc`), O(h²) | today's sign rule gives −27.638 against +27.638: relative error 2.0 |
| W3S1.A6 | the XP point as the compile registers it (spec (("beta", "dimensionless"), ("P", "pressure")), outputs per phase (h, n), candidates "method"), opened at A1's two states: T within 1e-8 rel of the two references; signature ("FLUID",); `FLUID.n` and `FLUID.h` values bitwise the bulk-only values (Σ z in component order from +0.0; the face's h at the bulk slot's (T, P, z, root) on the convention) | as A1; bitwise for the values because S1-c item 3 adds nothing to them | a pooled quotient (n_b h_b)/n_b can differ by an ulp; a dropped bulk changes everything |
| W3S1.A7 | the A6 point's rows: z (support) and P columns of T, `FLUID.n`, `FLUID.h` and the product n·h against Richardson central differences of the point re-opened at displaced inputs (relative step 1e-6, steps h and 2h): worst ≤ 1e-6, quoted; β column of T and of n·h against the one-sided difference of A5 (Σ_p n_p h_p on the convention): ≤ 1e-5 | flash-level floors measured 3.97e-9, 1.49e-8 (z, P) and 1.7e-8, 3.39e-9, 6.86e-12 (β) (`pc`, `pe`); a worst above 1e-7 (central) or 1e-6 (one-sided) is reported before the margin is relied on | A8's mutations |
| W3S1.A8 | mutations on A7: (i) the incipient's rows of S1-c item 3 omitted: the β column of n·h off by > 1e-2 relative (measured 1.35e-1, 5.36e-1); (ii) `_Dropped` (component A's ln φ d_t entry zeroed): worst > 1e-3; (iii) the old sign rule under `vapour_like`: dT/dβ off by > 1 relative at stream 12 | the gaps are ≥ 1e3 × the bounds | they are the three defects S1-c and S1-a item 7 remove |
| W3S1.A9 | VCM.A6 at the material layer (C_active = 1 edges, X09's route): streams 11 (β 1, 1215900 Pa), 14 (β 1, 486360 Pa), 15 (β 0, 486360 Pa): T within 1e-8 rel of 246.71306226037426, 305.38521528149495, 416.39543335266112 K; signature ("FLUID",); the β column of n·h equals s n (h_inc − h_b) from the face's own h at the two roots within 1e-10 rel, |dT/dβ| ≤ 1e-12 T | flash-level measured 2.3e-16, 8.2e-15, 7.2e-15 (`pf`); at C_active = 1 dT/dβ = 0 and the column is the latent heat in closed form, floor roundoff (≈ 1e-15); quoted, a worst above 1e-12 reported | a missing incipient gives −n h_b, the sign of the latent term flips with s |
| W3S1.A10 | material-layer refusals (`StatePointRefusedError`, `construct_unavailable`, foundation `design-lane`): sheet pure B β 0 and β 1: `state_point:PBETA:split_edge`; stream 12 β 0.5 and stream 14 β 0.5: `state_point:PBETA:single_interior`; `{beta, P}` on `tests/f6/probe_units.material()` (`composed.iapws95-v1`, a `ComposedProvider`): `state_point_spec:beta/P` at registration | exact | the table of S1-c item 2, both sides of each line (A4, A6, A9 are the served cells) |
| W3S1.A11 | interim certificate rows: a `PhasePoint` with spec ("beta", 0.25) through `phase_check` (built as `tests/f5/test_phase_check_cgt1.py` builds one): `phase_admissibility.<point>.spec` result `unsupported`, reason `phase_check: beta spec not built (W3-WO3c)`, no exception | exact | today the row reads `not_applicable(TP_POINT)` |
| W3S1.A12 | the three pinned tests. `tests/f6/test_std_heater_modes.py`: `test_f6s_a4_quality_b25` passes with its strict xfail removed (ĥ_O within its 1e-12 of H_B25); `test_f6s_a4_quality_mode_is_refused_typed` is replaced by `test_f6s_a4_quality_edge_is_refused_typed` (pure B, quality 0.0, the A10 split-edge refusal at the XP point's opening); the module docstring's quality bullet says so. `tests/f6/test_specifications.py:316`: the β line asserts `["construct_unavailable(state_point_spec:beta/P, design-lane)"]` (the probe material is a `ComposedProvider`, measured), the docstring updated. `tests/w3/test_row5_hr.py:533`: the `vapor_fraction` case expects no refusal (READY at validation) with value 1.0; the docstring's "β: no XP point" removed | as each test's own | each states the new boundary, not a deletion |

### 17.7 Work order W3-WO3c: the β rows of the certificate (S1-F1)

| Id | Scope, files | Acceptance | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-WO3c | `verify/v2_certificate.py` (a `beta` point's spec ("beta", β from x), tolerance `KIND_TOLERANCE["molar_flow"]`); `verify/phase_check.py` (the rows below at C = 1 and C > 1; module docstring); `tests/w3/test_w3s1_beta_rows.py`; `tests/f6/test_std_heater_modes.py` (F6S.A4's quality case certified) | W3S1.V1 to V4; `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no new failures; F0; surface suites; no pin moves (no compiler module) | after W3-WO3a-R; before WO3b | Opus; `reviewer` with WO3a-R's (certificates) |

Rows at a point whose spec is ("beta", β*):
- `phase_admissibility.<point>.spec`: value β* n − Σ_counted n_p (mol/s) over the claim's phases, n the point's amounts
  summed from +0.0 in component order; counted: phases of model VAPOR on a face with a VAPOR model, phases whose
  character at the fresh evaluation (the claim's T, P, x_p, the root `held_root` reads) is `vapour_like` on a
  `single` face; tolerance `KIND_TOLERANCE["molar_flow"]` (material_balance's).
- at β* ∈ {0.0, 1.0} also `phase_admissibility.<point>.saturation`: value tm*, passing iff tm* ≤ `TAU_TM` (1e-8, the
  stability row's own threshold, so the two rows together bound |tm*| ≤ TAU_TM) and the trial attaining it has the
  incipient's character (`vapour_like` at 0, `liquid_like` at 1). C > 1: tm* is the stability search's least
  non-trivial tm* (`SearchResult.value`; the row reuses the stability row's search, it does not run a second one) and
  its end's root at W. C = 1: tm* = ln φ(other root) − ln φ(claimed root) at the claim's (T, P), the other root the
  face's largest (β* = 0) or smallest (β* = 1), D2's scalar test. A stability row that is `unsupported` makes this row
  `unsupported` with the same reason.

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3S1.V1 | F6S.A4's quality case (pure B, β 0.25) solved and certified: VERIFIED; its spec row value within `KIND_TOLERANCE["molar_flow"]`; the claim's VAPOR amount moved by 10 × that tolerance (`claim_override`): the spec row fails | the run's own spec row converges to ≤ 1e-12 relative | the mutation |
| W3S1.V2 | `phase_check` on stream 12 (β 0) and stream 7 (β 1) claims at the reference T, one FLUID phase: spec row passes; saturation passes with value ≤ 1e-8, quoted (measured 0.0 and 6.52e-16, `pd`); T moved 1e-6 K into the one-phase side (−1e-6 for 12, +1e-6 for 7): stability `pass`, saturation `fail` (measured +1.55e-8, +1.34e-8); moved the other way: stability `fail` (−1.55e-8, −1.34e-8) | TAU_TM is D4.1's; with a slope of 1.55e-2 and 1.34e-2 per K the pair resolves a T error of 6.5e-7 K and 7.5e-7 K (1.8e-9 relative), finer than A1's 1e-8 | the moved claims are the subcooled-liquid and superheated-vapour states S1-F1 names |
| W3S1.V3 | the same at C = 1 on VCM.A6's three states (streams 11, 14, 15 at their reference T): saturation passes, value quoted (expected ≤ 1e-12: X09 converges |ln φ^L − ln φ^V| to 1e-12 and the reference T agrees with X09's to ≤ 8.2e-15 relative, `pf`); T moved 1e-6 K into the one-phase side: saturation fails | as V2 | as V2 |
| W3S1.V4 | the A11 interim reason is gone: no row anywhere reads `phase_check: beta spec not built (W3-WO3c)` (`grep` over `src/`) | exact | the interim cannot survive WO3c |

### 17.8 What this does not establish

- An interior β on a `single` face at any C_active at the material layer, or at C_active > 1 at the flash layer; the
  edges at C_active > 1 on a `split` face at the material layer; the union at C_active ≥ 2. Each is refused typed.
- That Π separates the phases near a critical point. The registered states sit at Π 0.41 to 0.52 and 7.5 to 8.1; a
  near-critical edge may find two slots of one character (then the bracket refuses with its existing `FlashError`).
- The speed of the edge bracket: 43 TP flashes and 7.3 to 8.6 s per opening (`pa`), as PH's bisection. Not optimised
  here (Q-S1-2).
- Validation of anything: A1, A2, A9 compare with the W3 registration's independent 50-digit references
  (`docs/derivations/scripts/w3_vcm_reference.py`); A4 with the sheet's closed form; the derivative assertions are
  differentials of the implementation against its own displaced solves. Probes are diagnostics, not gate evidence.
- Whether a certified run with a βP point is VERIFIED before W3-WO3c lands: it is not (A11), by design.

### 17.9 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-S1-1 | Do §17.5's ADR texts go on the W3 amendment card (U-2 (a)) beside §13.1's, §14.3's and §16.4's? | user preference (record form) | Yes; the WOs are built on `wp/W3` before the card (reversible), and W3 merges only after it |
| Q-S1-2 | Should the edge bisection stop early (the extra slot present and below some fraction, then the incipient solve) to save about 30 TP flashes per opening? | fact: WO3b's measured wall clock for the VCM case with βP points | No change in WO3a-R (the bracket is shared with `split` faces and pinned by `tests/f5`); a PERF item if WO3b's opening time is a measurable share |
| Q-S1-3 | PBETA's `point_scales` row and `PointEvaluation`'s scaled residual (`FaceRows.residual` is n_V − β n in mol at an interior β, Σ W − 1 at an edge; `EnergyScales` has no amount scale) | fact: which consumer reads a point's scaled residual and at what threshold | The scaled residual is dimensionless: the interior row divided by n (Σ z, as `_newton` scales it), the edge row as it is; `point_scales` returns row 1.0 for PBETA; logged as a DECISION in the WO; a moved existing number is a STOP |
| Q-S1-4 | Does `_spec_entry`'s `beta` admit a unit declaration's {beta, P} point (D2's grammar)? | user preference (scope) | It becomes bindable through the same code; no seed unit declares one, so no triple's admission changes; recorded for ADR 0065's next amendment, not built further |
| Q-S1-5 | Is a split face's edge needed in 0.7 (quality 0 or 1 on a sheet or other split method)? | user preference (scope) | No; refused typed (S1-c); building it amends D6 or Q5.R7 for an incipient slot and the claim (ADR 0081) to carry W |

---

## 18. W3-R5 ruling: a `dimensionless` nominal and row tolerance in `F6-compiled-v1` (DECISION W3-WO3a-R-5)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-R5.md`, at `wp/W3` 62c68f7a, on DECISION W3-WO3a-R-5
(`docs/W3_DECISIONS.md`, `## W3-WO3a-R`). Measured in a detached scratch worktree at 62c68f7a carrying exactly the
amendment of R5-a and the fixture removal of R5-c, and again at W3-WO3c's head 666b6083 (diff `~/.cache/line07/w3r5/amendment.diff`); probe
`~/.cache/line07/w3r5/r5_probe.py` with its two logs (diagnostics, **not gate evidence**); suite logs
`~/.cache/line07/r5-{surface,f6w3,rest}.log`. Authorities read: `orchestrator/compiled_policy.py`, the X08 batch
ruling 4 (`docs/derivations/F6-X08-batch-rulings.md` §4, the in-place precedent) and its record (`docs/F6_DECISIONS.md`
`## X08-R3`), R-536 (`docs/decision-register.md`; S02 spec §17 item 1), F6 DECISION S3-7, ADR 0065 Amendment 10 part 2,
`application/revision_replay.py` (`_recorded_policies`, the v2 rerun), `schemas/solve-policy.schema.json`. None is edited
here.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| R5-a | `dimensionless`: nominal **1.0** (R-536's registered pure-number nominal), row tolerance **1e-9 absolute, relative 0, scale 1.0** (the policy's own rule, "otherwise 1e-9", which X08 ruling 4 left only where it fell below the floor; here it is ≥ 4.5e6 × the floor) | W3-R5-WO |
| R5-b | **Amend `F6-compiled-v1` in place** (X08 ruling 4's precedent: on `main`, in no release); a new version `F6-compiled-v2` is **rejected**. Replay of existing bundles is unaffected: a v2 bundle reruns under its own recorded policy document | W3-R5-WO |
| R5-c | The two heater quality tests' local patch (`beta_policy`) is **removed**: under R5-a the sheet's run policy is bitwise the patched one (digest measured equal), so the fixture is a no-op that hides the policy under test | W3-R5-WO |
| R5-d | Identity: only the policy document's digest and what records it move (§18.1); no number, model or compiler identity, served digest or F0 item. **ADR text: none** (ADR 0065 names the policy, not its values); one line joins §17.5's erratum to ADR 0065 Amendment 9 row 5 on the W3 card | folds into W3-WO3b, step 0 |

### 18.1 Measured

| What | Number | Where |
| --- | --- | --- |
| `policy_sha256(F6_COMPILED_V1)` | before bff135dba1f525023db8e89c9010fdb7ee3211c7031f1dd5a05ed03f270dd033 (d4's pin); after 21cc1f669b5a9c95f065744df6de55ac6a8aa8e0ff2db7c45330fb6adc739e18; the same with the two entries inserted in reverse-sorted order (the digest is of canonical JSON); the amended document with the two entries removed: bff135db… exactly | probe |
| `policy_sha256(sheet_method.RUN_POLICY)` | 126166a0f4bba1db2a00abbd8ea0048fe20076d968e897b0d77df5dd58d5ce7b with the `beta_policy` patch on the old policy and without it on the amended one: the run policy is the same document | probe |
| Pin row `<S>#spec` = x[β] − β* at convergence, pure B, β* = 0.25, sheet, one attempt each | starts x[β] 0.25, 0.30, 0.20, 0.50: residual **0.0** each (x[β] bitwise 0.25); ĥ_O −163149.99999999997 (rel 5.49e-18 vs H_B25) from 0.25 and 0.30, −163150.00000000003 (rel 3.62e-16) from 0.20 and 0.50; identical with the patch on the old policy and without it on the amended one | probe |
| Release carriage | `git grep F6-compiled-v1 v0.6.0 -- src/` finds nothing; no later tag | git |
| `compiled_policy.py` in `COMPILER_MODULES` (`compile/structure_v2.py`) | no: `compiler_sha256` and `model_version` cannot move | grep |
| Suites on the amended tree at 62c68f7a, `beta_policy` removed | `tests/f6` + `tests/w3` 879 passed, 2 xfailed (W3-WO3a-R's gate: the same); surface suites 2554 passed, 28 skipped, **1 failed** (MV4) against the gate's 2555/28; the policy set (`tests/test_f8_*.py`, `test_x06_solve_policies`, `test_vr1_replay_manifest`, `test_v03_semantic_roles`, `test_perf5_property_cache`, `test_t05b_literal`, `tests/f5/test_{exact_reuse,delegated_verifier,family_scan}.py`, `tests/f4`, `test_f1_builtin_identity`) 660 passed, **9 failed** (MV1 to MV3); F0 `corpus_identity --check` PASS (M1 50/50, M2 to M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `coverage_matrix --check` clean (144 triples, 53 admitted, 53 VERIFIED, 91 refused); `t07_schema_fixtures` 2 `differs` (MV4) | `r5-surface.log`, `r5-f6w3.log`, `r5-rest.log`, `w3r5/schema_fixtures.log` |
| The same two lines at W3-WO3c's head 666b6083 (its third `beta_policy` use, the certified quality case W3S1.V1, removed too) | `tests/f6/test_std_heater_modes.py` + `tests/w3/test_w3s1_beta_rows.py` 25 passed; quality 0.25 ĥ_O −163149.99999999997; V1 `VERIFIED`, spec row 0.0, the moved claim fails as before | `w3r5/wo3c_head.log` |

### 18.2 Ruling R5-a: the values

**Where the kind appears on the route.** `units_v2.compile` lowers `{derived: vapor_fraction, stream: S}` to the column
`<S>~x[vapor_fraction]` of X's kind (`dimensionless`, the vocabulary's) and the pin row `<S>#spec` = x[β] − `<S>~p`
(D4, Amendment 6: a unit coefficient on one column, no flow in it); the X-form row `<S>#xform` is `heat_rate`. `V2Problem`
takes every column and row nominal from `scales[kind]` and every row tolerance from `residual_tolerances[kind]` (F6
DECISION S3-7: a kind the policy lacks is refused, never defaulted), so the column needs the nominal and the pin row the
tolerance; the certificate's `residual.<S>#spec` judges the same row at the same tolerance (`v2_certificate` check (1)),
and the regularity estimate divides it by the same nominal. Q-S1-3's rows (n_V − β n in mol at an interior β, Σ W − 1 at
an edge) are the XP point's own inner rows, scaled by `MaterialModel.point_scales` (PBETA 1.0, ADR 0063 D6's point
scales, Q-S1-3's default as W3-WO3a-R took it); they are not compiled rows and read no policy kind. This ruling does not
couple them: doing so would put a new constant into D6's `energy_scales` (an ADR 0063 amendment) for a number that is
1.0 either way.

**Nominal 1.0.** R-536 (S02 spec §17 item 1) registered `dimensionless: 1.0` in `REGISTERED_NOMINALS`, the SYN-001
table from which the policy's other nominals descend ("a pure number's unit is 1"). β ∈ [0, 1], so one unit of scaled
column is the whole range. Rejected: 0.5 or another centre (a nominal is a kind's scale, not a midpoint, and R-536 has
the kind's value already).

**Row tolerance 1e-9 absolute, relative 0, scale 1.0.** The table was registered by rule (`compiled_policy.py`: "Pa, W
and J/kg 1e-6, otherwise 1e-9", F6 DECISION S3-7's SL-15 numbers); X08 ruling 4 departed from the rule for J/kg only
because 1e-9 J/kg falls below one ulp of |ĥ| on formation conventions. The same test here: the pin row is linear with a
unit coefficient, so a Newton step solves it to the linear solve's roundoff in one component; its floor is at most one
ulp of β* (2.2e-16 at β* = 1) and measured **0.0** from four starts (§18.1). 1e-9 is ≥ 4.5e6 times the floor, so the
rule stands. Upper side: the error worth catching on a specification row is a wrong β, which a defect makes O(1e-2) or
larger and which no user states finer than about 1e-6; 1e-9 sits 3 decades under that. Read as a flow, β n is the vapour
amount: at n = 1 mol/s the bound is 1e-9 mol/s, the policy's `molar_flow` tolerance, and at the flow nominal 3 mol/s it
is 3e-9 mol/s, 10 times under the verifier's `KIND_TOLERANCE["molar_flow"]` (3.1e-8 mol/s) that W3-WO3c's spec row
applies to β* n − Σ n_p. Relative 0 keeps the table uniform (X08 ruling 4). The patch W3-WO3a-R ran under carries the
same three numbers, so A12's measured outcome stands without a re-measure (§18.1).

Rejected: **1e-11** (the 1e-11 relative class of T, P and Q̇): the floor is 0, so a tighter bound changes no accepted
state and departs from the table's rule without a measured need. **A linear form in a physical kind** (the S11 B4 and
splitter precedent on the legacy route, a pin β* n − n_V in `molar_flow`): it changes D4's uniform pin (target − p) and
its unit coefficient, multiplies the column by a flow, so at a dormant S (n = 0) the row vanishes identically and the
β column of the Jacobian is empty (C5's dormant forms then need a new swap), all to avoid two table entries.
**A code default** for an absent kind: refused by ADR 0063 D6 and F6 DECISION S3-7. R-536 is **not** reversed: it
governs `Scaling.from_kinds` and K04's `KIND_TOLERANCE` on the legacy route, neither of which changes; the v2 route's
tolerances are the policy's.

### 18.3 Ruling R5-b: amend v1 in place

- **In place**, as X08 ruling 4 amended `F6-compiled-v1` for `specific_enthalpy` (F6-W4b1-F2; d4's comment records
  that move). The policy is on `main` and `wp/W3` and in no release (§18.1). The pre-1.0 policy (card
  `ofs-line07-pre10-policy` A) re-pins a working pin with its reason in the same commit.
- **Identity.** `policy_sha256` hashes the document's values, not its name (S1, `run/manifest.py`), so a run under the
  amended policy records 21cc1f66… and its manifest's structural identity moves through that member; nothing it
  computes moves (§18.1: the only run that reads the entries could not run before).
- **Replay of existing bundles: unchanged.** A v2 bundle carries `solve-policy.json`; `revision_replay._recorded_policies`
  rebuilds the `SolvePolicy` from that document, requires it to recompute to the manifest's `policy_sha256`, and the
  rerun (`run_v2_compiled_session(..., policy=policy)`) uses that recorded document, never the registry's. A bundle
  written under bff135db… replays under bff135db…; a run with a `vapor_fraction` target under the old document still
  reproduces its typed refusal.
- **Rejected: `F6-compiled-v2`.** It needs `APPLICATION_POLICIES`, `V2_COMPILED_POLICIES` and `ROUTE_DEFAULT_POLICY`
  edits, ADR 0065 Amendment 10 part 2's text ("Its registered policy is `F6-compiled-v1`"), d1's table, and moves the
  served R4-G3 responses that list the offered policies (Amendment 10 part 2 registers them), with every test that names
  `F6_COMPILED_V1` to touch; and v1 would stay offered with the gap. All of that buys a second name for a document whose
  only change admits runs that were refused.
- **Unsupported stays a result.** A policy without the entries (a project policy, ADR 0078, or the old document in a
  bundle) is still refused before the solve: `PolicyScalesError` at `V2Problem`, `policy_unsupported_on_route(<id>,
  v2_compiled)` with the missing kind in the detail on the route (DECISION F8-SL18e-6). W3R5.A4 keeps that checkable.

### 18.4 Ruling R5-c: the local patches go

Remove the `beta_policy` fixture and its three `usefixtures` marks from `tests/f6/test_std_heater_modes.py` (two from
W3-WO3a-R, one from W3-WO3c's W3S1.V1; `dataclasses` stays imported, WO3c uses it elsewhere). Under R5-a the run policy's digest is the patched one's (§18.1), so the
two tests and their numbers are bitwise as before; kept, the fixture would make the tests pass under a policy that is
not the registered one, and a later regression of the registered entry would not show.

### 18.5 Ruling R5-d: identity and ADR

Measured on the amended tree (§18.1's last row); each is a registered re-pin in W3-R5-WO's commit, with this section as
its cause. Nothing else moves.

| # | What moves | Why | The re-pin |
| --- | --- | --- | --- |
| MV1 | `tests/test_f8_route_policy.py` `F6_COMPILED_V1_SHA256` (d4; d5 reads it through the project summary's `("builtin", sha)`): 2 tests | the policy's digest | bff135db… → 21cc1f669b5a9c95f065744df6de55ac6a8aa8e0ff2db7c45330fb6adc739e18; the old value and "W3-R5 (W3 rulings §18)" join the comment beside X08-R3's |
| MV2 | `tests/test_f8_fr2.py` (5 tests: `test_f7_…_differing_member_with_no_job[derivative_path, initializer_chain, max_property_calls, recycle]`, `…_equal_in_the_five_members`) and `tests/test_f8_v2_public.py` (`test_f8_1_2_…`): `ApplicationError` "not one the solver reads as written: /policy/residual_tolerances/dimensionless" | the "registrable" project-policy copy deletes the v2 kinds the v1 registries refuse (F8 decision SL18d-7); both new entries are refused there (measured: `solve_policy_problems` on a copy of the amended policy) | `("residual_tolerances", "dimensionless")` and `("scales", "dimensionless")` join `V2_KIND_MEMBERS` in both files, X08-R3's pattern |
| MV3 | `tests/test_x06_solve_policies.py::test_e_x06_11c_every_open_member_is_checked_against_its_registry`: the pinned list of the copy's problems | the same refusal, pinned "so a change to either side shows here" | the list becomes, in this order: `/residual_tolerances/dimensionless`, `/residual_tolerances/entropy_flow`, `/residual_tolerances/specific_enthalpy`, `/scales/dimensionless`, `/scales/entropy_flow`, `/scales/power`, `/scales/specific_enthalpy` (each `solve_policy_invalid`; measured) |
| MV4 | `tests/fixtures/schemas/application_results/project_summary/{valid/two_revisions_one_job,invalid/missing_capability_id}.json` (`scripts/t07_schema_fixtures.py` reports exactly these two `differs`) | each carries `F6-compiled-v1`'s `policy_sha256`, emitted by a real response | `scripts/t07_schema_fixtures.py --write`; the diff is the two sha lines only (X08-R3's precedent) |

Not moved (measured): `tests/test_f8_v2_route.py`'s FB-04 structural strings (its restore already maps the current
`policy_sha256(F6_COMPILED_V1)` to the pre-X08-R3 value, so it absorbs any policy move without an edit); F0;
the coverage matrix (144 triples, 53 admitted and VERIFIED, 91 refused, unchanged: no admitted triple carries another
`dimensionless` column); every served digest (`tests/test_t08_w2_*`, `tests/test_m07a_surface_chain.py` pass); `COMPILER_SHA256_PIN` and every `model_version` (the module is not a compiler
module); `evidence/PERF/7dc6a820992a/reconstruct/pack-listing.json` records bff135db… as what that run used and is
history, not a pin (no test reads it against the registry).

ADR text: none for the values (X08 ruling 4's finding: ADR 0065 names the policy, not its values; the solve-policy
schema's `scales` and `residual_tolerances` are open maps; `docs/interfaces-frozen.md` names no policy value). One line
joins §17.5's erratum to ADR 0065 Amendment 9 on the W3 card: "row 5 (W3-WO3b) carries W3-R5-WO (W3 rulings §18) as
its step 0, before its `{derived: vapor_fraction}` solves."

### 18.6 Work order W3-R5-WO (folds into W3-WO3b as its step 0)

Folded, not a separate agent: W3-WO3b is its only consumer and already runs F0, the surface suites and the pins; the
step is two table entries and registered moves. It is still **one isolated commit** before any WO3b code, named
"W3-R5-WO", so a reviewer can attribute every moved pin to it. It runs after W3-WO3c lands (WO3c edits the same test
module).

| Id | Scope, files | Acceptance | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-R5-WO | `src/openflowsheet/orchestrator/compiled_policy.py` (`_NOMINALS["dimensionless"] = 1.0`, `_ROW_TOLERANCES["dimensionless"] = 1e-9`, comments citing W3 rulings §18 and R-536); `tests/test_f8_route_policy.py` (d4 re-pin, old value and cause in its comment; W3R5.A1); `tests/f6/test_std_heater_modes.py` (R5-c; W3R5.A4, A5); the registered moves of §18.5 | W3R5.A1 to A6; `codehealth diff` reported (no function changes) | WO3b step 0, after W3-WO3c | Opus (WO3b's engineer); `reviewer` with WO3b's |

**Assertions.**

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3R5.A1 | `F6_COMPILED_V1.scales["dimensionless"] == 1.0`; `F6_COMPILED_V1.residual_tolerances["dimensionless"] == {"absolute": 1e-9, "relative": 0.0, "scale": 1.0}`; `policy_sha256` of the document with exactly those two entries removed equals bff135dba1f525023db8e89c9010fdb7ee3211c7031f1dd5a05ed03f270dd033 | exact | a change to any other entry moves the stripped digest; a wrong value fails the equalities |
| W3R5.A2 | d4: `policy_sha256(F6_COMPILED_V1)` == 21cc1f669b5a9c95f065744df6de55ac6a8aa8e0ff2db7c45330fb6adc739e18, bff135db… in the comment with "W3-R5 (W3 rulings §18)" | exact (a hash) | the digest of A1's document |
| W3R5.A3 | without `beta_policy`: `test_f6s_a4_quality_b25` passes, ĥ_O within its 1e-12 relative of H_B25 (FLS-B25, the registered closed form) and printed −163149.99999999997 (bitwise W3-WO3a-R A12's); `test_f6s_a4_quality_edge_is_refused_typed` and W3-WO3c's certified quality case (W3S1.V1, `VERIFIED`) pass unchanged; no `beta_policy` or `RUN_POLICY` patch left in `tests/` (`grep`) | as each test's own; the bitwise print because the run policy's document is the patched one (§18.1) | a policy missing the entry raises (A4) |
| W3R5.A4 | the refusal stays a result: `mode_sheet(PURE_B, "vapor_fraction", 0.25).problem()` with `sheet_method.RUN_POLICY` minus the two `dimensionless` entries (monkeypatched in this one test) raises `PolicyScalesError` whose message names kind `'dimensionless'` | exact (type and kind in the message) | with the entries it does not raise (A3) |
| W3R5.A5 | the pin row's floor: the A3 case from starts x[β] 0.20 and 0.30 (otherwise A3's start): `CONVERGED`, and |x[β] − 0.25| ≤ 2.2e-16 at the solution, quoted (measured 0.0, §18.1) | one ulp of 1.0; the policy's 1e-9 is ≥ 4.5e6 × it, the margin R5-a relies on | an off-pin start makes the residual 0.05 before the first step |
| W3R5.A6 | identity: MV1 to MV4 of §18.5 re-pinned and no other move: `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08`, §18.1's policy set no new failure; surface suites; F0 (`scripts/corpus_identity.py --check`) PASS; `scripts/coverage_matrix.py --check` clean; `scripts/t07_schema_fixtures.py` no `differs` after `--write`; `COMPILER_SHA256_PIN` unchanged; `ruff check .`, `ruff format --check .` | exact | a move not on §18.5's list is a STOP, not a re-pin |

### 18.7 What this does not establish

- That the policy's absolute tolerances close energy at large flows: with ṅ Δh ≈ 5e6 W per unit β (T-100's duty
  scale), a pin residual at the 1e-9 bound would be 5e-3 W of energy, above `heat_rate`'s 1e-6 W; the same holds today
  for `molar_flow`'s 1e-9 mol/s against |h| ≈ 1e5 J/mol. The accepted states sit at the measured floor (0.0), not at the
  bound; a flow-relative policy is not ruled here.
- Any compiled run with another `dimensionless` column (a split fraction, a conversion, an efficiency freed as a
  variable): the entry would scale it at 1.0 and tolerate its pin at 1e-9, but no such case exists or is tested
  (§18.1's matrix check).
- W3-WO3c's certificate rows (§17.7) or the scaling of the XP point's inner β rows (Q-S1-3, unchanged).
- Validation of anything: A3's reference is FLS-B25's closed form; A1, A2 and A5 are identity and floor checks of the
  implementation.

### 18.8 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-R5-1 | Amend `F6-compiled-v1` in place, or register `F6-compiled-v2`? | user preference (record form) | In place (R5-b; X08 ruling 4's precedent). Reversible by one commit that registers v2 with this document and restores v1's two entries |
| Q-R5-2 | At β* ∈ {0, 1} on a `single` face (WO3b's T-100/T-101 tops and bottoms), does every Newton iterate keep x[β] bitwise β*? An iterate at 1e-20 instead of 0 opens the XP point as an interior β and is refused `state_point:PBETA:single_interior`, whatever the tolerance | fact: WO3b's x[β] at every iterate of the four edge targets (the route starts x[β] at β*, `_start`) | WO3b asserts x[β] == β* bitwise at each solution and reports any iterate that differs; a miss is a STOP to the design lane, never a clamp or a looser tolerance (measured here: bitwise at an interior β on the sheet from four starts) |

---

## 19. W3-F1 ruling: the C = 1 stability row at a β edge (finding W3-WO3c-F1)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-F1.md`, at `wp/W3` 3e41fe8c, on finding W3-WO3c-F1
(`docs/W3_DECISIONS.md`, `## W3-WO3c`). Probes (diagnostics, **not gate evidence**) in `~/.cache/line07/w3f1/`, each
with its `.log`: `f1_probe.py` (the verifier's rows at VCM.A6's three C = 1 edges at T_ref, T_ref ± 1e-7 K and
± 1e-6 K, the Gibbs-Helmholtz prediction of tm*, and the rows at the solver's own T), `f1_band.py` (the solver's
one-component report on the face at the same moves), `f1_root15.py` (the roots each edge holds), `f1_stored_scan.py`
(every tracked artifact naming `phase_admissibility`), `f1_middle.py` (the middle root's tm*). The identity runs used a detached scratch tree at 3e41fe8c
carrying exactly F1-a's one line (`w3f1/patch.diff`), logs `w3f1/{f5,f6w3,x,f0,surface}.log`. Run from the worktree
with `PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, thread pins 1. Authorities read: ADR 0064 D2, D7 and
Amendments 6 and 7; §4, §14.3 and §17 here; F5 DECISION F5-W4a-3; FL1 §2.4 (the τ_tm gap of the shipped test). ADR
0025 D3, named in the brief, fixes how a `near_threshold` limitation's value is compared across platforms; it says
nothing about the row's threshold. None is edited here.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| F1-a | The verifier's scalar test at C = 1 (`verify/phase_check.py` `_stability`) takes Q5.R3's witness rule: a witness iff the least tm* of the answered inactive candidates is **< −τ_tm** (1e-8), at **every** C = 1 point, not only at a β edge. The solver's one-component test on a face already reads it so; the verifier's 0.0 was stricter than any rule the solver or the ADR states. With `saturation` (tm* ≤ τ_tm) a C = 1 edge is bounded \|tm*\| ≤ τ_tm, as §17.7 states | W3-F1-WO |
| F1-b | An evaluated C = 1 `stability` pass whose own value is < 0.0 carries `near_threshold`, `margin` (value, τ_tm), where the claim did not flag it: the band F1-a admits is never silent | W3-F1-WO |
| F1-c | Unchanged: the solver's scalar test for a method without a phase-model face (`phase/stability.py:144`, tm* < 0.0), the C > 1 rows, τ_tm, `saturation`, the near bands (Q-3). **Finding W3-F1-F1:** ADR 0064 Amendment 6's "C = 1 keeps \|tm\| ≤ τ_tm" holds for that faceless path only; on a face the one-component report flags at 1e-7 (measured) | card text |
| F1-d | Identity: nothing moves (measured: stored rows, suites, F0, surface suites). W3-F1-WO **folds into W3-WO3b as its step 0b**, one isolated commit after W3-R5-WO (step 0). ADR: two sentences for Amendment 6 and one for Amendment 9's erratum, on the W3 card | WO3b step 0b |

### 19.1 Measured

| What | Number | Probe |
| --- | --- | --- |
| Where the C = 1 witness rule sits | verifier `phase_check.py:1166` `tm_min < 0.0` (all three trial sources: a `single` face's roots, a `split` face's models, `evaluate_phase`); solver without a face `phase/stability.py:144` `tm < 0.0`; solver on a face at one component `tangent_plane` → `enumerate_roots` → `_claim_v1`, `tm < -TAU_TM` (`:506`); verifier at C > 1 (`phase_check.py:996`) and the audit rows: `< -TAU_TM`. A β edge is served on a face only (X09's route, the closure the core's, 64-o); its report reads `trial_set` `scalar-c1`, claim `exact` | code at 3e41fe8c; `f1_probe` |
| The three C = 1 edges at T_ref (`benchmarks/w3/reference.json`): the verifier's rows on a one-slot claim on the face's top (β 1) or bottom (β 0) present root, claim `exact` | tm* +5.273559366969494e-16 (11), **−4.163336342344337e-17 (14)**, +2.3592239273284576e-16 (15); stability today pass, **fail** (witness root[0]), pass; under −τ_tm pass ×3; saturation pass ×3 | `f1_probe` |
| The same at the **solver's own T** (`flash_face` PBETA, `phase="vapour_like"`, X09's route, records `pure_saturation(point, 4 \| 3 \| 3, 0)`) | T 246.71306226037422, 305.38521528149244, 416.39543335265813 K (rel 2.30e-16, 8.19e-15, 7.24e-15 to T_ref); bulk root 2, 2, 0, incipient root 0, 0, 2; solver report `pass` `exact`, tm_min 4.440892098500626e-16, **−6.417089082333405e-14**, 5.906386491005833e-14, near True, no witness; verifier tm* 4.996003610813204e-16, **−6.415701303552623e-14**, 5.906386491005833e-14: stability today pass, **fail**, pass; saturation pass ×3 | `f1_probe`, `f1_root15` |
| Gibbs-Helmholtz slope d(ln φ_L − ln φ_V)/dT at fixed P = (h_V − h_L)/(R T²), h from the face at (T_ref, P, n) on the top and bottom roots, R 8.31446261815324 | h_V − h_L 13776.884885900101, 19778.764837934035, 28644.282951570793 J/mol; slope 0.0272227852251565, 0.02550756292348482, 0.019869724896611526 1/K | `f1_probe` |
| The verifier's tm* at T_ref moved d into the **two-phase** side (−d at β 1, +d at β 0) | d 1e-7: −2.722276515321198e-09, −2.5507577161576478e-09, −1.986974348944237e-09 (relative to −slope · d: 6.78e-7, 3.33e-7, 7.11e-7): stability today **fail** ×3, under −τ_tm pass ×3; saturation pass. d 1e-6: −2.7222783610669765e-08, −2.5507562229076797e-08, −1.9869723769105896e-08 (5.68e-8, 2.47e-8, 5.42e-8; 2.72, 2.55, 1.99 τ_tm): stability fail under both rules (witness root[0], root[0], root[2]); saturation pass | `f1_probe` |
| The same into the **one-phase** side | d 1e-7: +2.7222801790571793e-09, +2.5507566336901988e-09, +1.9869731832100612e-09 (6.68e-7, 9.10e-8, 1.24e-7): stability pass, saturation pass. d 1e-6: +2.722278635847175e-08, +2.5507561174364923e-08, +1.986972436585077e-08 (4.42e-8, 6.60e-8, 2.42e-8): stability pass, saturation fail (V3's) | `f1_probe` |
| The solver's one-component report on the face (`multiphase.test_set` on the edge's slots at its T moved d) | two-phase 1e-7: `pass` `exact`, tm_min −2.722278180655735e-09, −2.550821109892354e-09, −1.9869130785110656e-09, no witness; two-phase 1e-6: `fail`, witness root[0], root[0], root[2] at −2.72e-8, −2.55e-8, −1.99e-8; near True at every move, one-phase 1e-6 included (tm_min 2.72e-8, 2.55e-8, 1.99e-8 > τ_tm: the face path's band is 1e-7) | `f1_band` |
| Stored artifacts | 304 tracked files under `benchmarks/`, `evidence/`, `tests/fixtures/`, `schemas/` and `docs/` name `phase_admissibility`; C = 1 witness-fail reasons (`witness <trial> (tm* = <v>); reported <r>`): **0** at any tm*, so 0 in [−1e-8, 0) | `f1_stored_scan` |
| The scratch tree with F1-a's one line, at 3e41fe8c | `tests/x09` + `tests/x08` 160 passed (W3-WO3c's gate: 160); F0 `corpus_identity --check` PASS (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `tests/f5` 689 passed, 1 skipped, 13 xfailed; `tests/f6` + `tests/w3` 886 passed, 2 xfailed (both as W3-WO3c's gate); surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) 2555 passed, 28 skipped (as W3-WO3c's gate) | `w3f1/*.log` |

### 19.2 Ruling F1-a: the C = 1 witness rule is Q5.R3's, at every C = 1 point

1. *What the row decides.* The scalar test's decision is the sign of tm* (threshold 0); τ_tm is its tolerance (§4;
   Amendment 6, "Why"). With a threshold of exactly 0.0 the row has no tolerance, and at a β edge tm* = 0 by
   construction, so its verdict there is the sign of whatever residual the state carries. Measured: one of the three
   registered edges fails at T_ref (roundoff, −4.2e-17) and one fails at the solver's own T (−6.4e-14). At the solved
   T the residual is not roundoff but X09's convergence of |ln φ^L − ln φ^V| (1e-12, V3's bound), so a 0.0 test fails
   a correctly solved edge about half the time. A verdict decided by that sign carries no information.
2. *The solver already states −τ_tm.* At a C = 1 edge the solver's report is `tangent_plane`'s (one component on a
   face: `enumerate_roots`, then `_claim_v1`'s `tm < −τ_tm`). It claims `pass` at −6.42e-14, and at −2.55e-9, 1e-7 K
   into the two-phase side (`f1_band`). The verifier then judges the claim by a rule stricter than any the solver or
   the ADR states, so the defect is the verifier's. Q5.R3's witness rule (tm* < −τ_tm; Amendment 6 decision 1: "τ_tm,
   the witness rule (tm* < −τ_tm) and the result words do not change") has no C = 1 exception. D2's "scalar test, claim
   `exact`" says the test is exhaustive (there is no trial composition to search), not that it has no tolerance. The
   0.0 is code and docstring ("is ≥ 0") with no ADR sentence or DECISION behind it; the F5 decisions name −τ_tm
   (F5-W4a-3).
3. *Every C = 1 point, not the β edge only.* The disagreement of item 2 arises at every C = 1 point on a face whose
   tm* lies in [−τ_tm, 0): a TBETA edge, a PH or PS target at a saturated enthalpy or entropy, a TP point at T_sat.
   The β edge is only where it is certain. A threshold keyed on the spec kind is a rule keyed on a state (Amendment 6,
   rejected (b)). The threshold sits in one function, `_stability`, shared by the three trial sources.
4. *What the rule admits.* A one-phase claim metastable by less than τ_tm: |T − T_sat| ≤ τ_tm / slope = 3.7e-7,
   3.9e-7 and 5.0e-7 K at streams 11, 14 and 15 (relative 1.5e-9, 1.3e-9, 1.2e-9), below VCM.A6's registered 1e-8
   relative in T. It is the gap FL1 §2.4 records for the shipped test ("a set metastable by less than τ_tm passes"),
   the one C > 1 has always had. At a β edge `saturation` (tm* ≤ τ_tm) closes the other side, so §17.7's sentence "the
   two rows together bound |tm*| ≤ τ_tm" now holds at both C.
5. *Resolution.* At d = 1e-6 K into the two-phase side the edges still fail (|tm*| 1.99 to 2.72 τ_tm); at 1e-7 K they
   pass (0.20 to 0.27 τ_tm). With `saturation` the pair resolves T to about ±5e-7 K on both sides, as at C > 1
   (1.34 to 1.55 τ_tm at 1e-6 K, §17.7 V2).

**The rule (normative).** In `phase_check._stability`: `witness = trial if tm_min is not None and tm_min < -TAU_TM
else None`. Nothing else in `_stability` changes: a reported witness still fails the row (Q5.R4, F5-W4a-3), a claim
level other than `exact` still fails, an unanswered candidate is no witness, and the fail reason and the pass value and
reason keep their form. The module docstring's `stability` bullet reads "... is ≥ −τ_tm (Q5.R3's witness rule, W3
rulings §19)", and `_stability`'s docstring names the rule.

*Rejected.* (a) **−τ_tm at a β edge only** (W3-WO3c's suggestion): item 3; the same claim would pass at β* = 1 and
fail as a TP point at the same (T, P). (b) **Keep 0.0 and bias the solver** (stop the route on the one-phase side, or
snap T until tm* ≥ 0): it moves registered numbers (VCM.A6's T, W3S1.A9) to hide a verifier rule, and a T biased by
design is wrong by design. (c) **Fold `stability` into `saturation` at an edge** (`stability` not applicable there,
`saturation` judging |tm*| ≤ τ_tm): the stability row's sweep over every other present root, the middle root
included, would be lost exactly where the set is decided, and an edge point's rows change shape. (d) **A C = 1
threshold of −1e-12** (X09's convergence): a second constant with no registration, coupled to a solver setting that
may change; its margin at stream 14's solved T is 15×, against 1.6e5× under τ_tm. (e) **Let `near_threshold` soften
the fail:** a flag never turns a fail into a pass.

### 19.3 Ruling F1-b: the band is never silent

After `_near`, on the C = 1 path: an evaluated `stability` row with result `pass`, a value < 0.0 and `near_threshold`
False gets `near_threshold` True and `margin` (value, `TAU_TM`). Reason: F1-a admits passes the old rule failed, and
such a pass must show as a limitation, never as silence. The claim normally flags it already (the solver's band is
1e-7 on a face and τ_tm without one; `f1_band`: near True at every move), so F1-b binds only a claim whose tm_min is
absent or differs from the verifier's: a synthetic claim, as in the tests, or a foreign one. No existing row moves:
today a C = 1 pass with a negative value cannot exist. Not at C > 1 (Q-F1-3). *Rejected:* rely on the claim's flag
alone (a verifier that relaxes a check on the claim's word is not independent).

### 19.4 Unchanged (F1-c), and finding W3-F1-F1

- *The solver's scalar test without a face* (`phase/stability.py:144`: witness at tm* < 0.0, flag |tm_min| ≤ τ_tm).
  It is phase logic on the legacy and composed path, which never reaches a β edge (S1-c item 2 refuses `split` edges;
  64-o's route needs a face). After F1-a the verifier is looser there than the solver by τ_tm. A solver witness in
  [−τ_tm, 0) is still a stated witness and fails the row (Q5.R4), so no certificate there changes, except a claim whose
  fresh tm* differs in sign from the solver's by roundoff, which now passes, flagged (F1-b). Q-F1-2.
- *C > 1* (`_stability_many`, `_saturation_many`), τ_tm, `saturation` at both C, `NEAR_BAND`, Q-3: unchanged.
- **Finding W3-F1-F1 (ADR text).** Amendment 6 decision 1 says "C = 1 keeps |tm| ≤ τ_tm". That is `phase.stability`'s
  flag, on the faceless path only. On a face the one-component report is `tangent_plane`'s, whose flag is
  |tm_min| ≤ `NEAR_BAND[1]` = 1e-7 at any C (`phase/stability.py:433`; measured: near True at tm_min 2.72e-8, 2.55e-8
  and 1.99e-8, `f1_band`). The code is not changed here; the sentence is corrected on the card (§19.5).

### 19.5 Identity and ADR (F1-d)

| What | Moves? | Evidence |
| --- | --- | --- |
| `compiler_sha256`, `model_version`, `COMPILER_SHA256_PIN` | no | `verify/` is not in `COMPILER_MODULES` (§17.5 (v)) |
| Stored certificates and served documents | no | `f1_stored_scan`: no C = 1 witness-fail row is stored, at any tm*; surface suites on the patched tree 2555 passed, 28 skipped, as W3-WO3c's gate (served digests unchanged) |
| Test outcomes (`tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08`) | no | patched tree: f5 689 passed / 1 skipped / 13 xfailed, f6 + w3 886 / 2 xfailed, x09 + x08 160, all as W3-WO3c's gate: f5 689 passed / 1 skipped / 13 xfailed, f6 + w3 886 / 2 xfailed, x09 + x08 160 |
| F0 | no | PASS on the patched tree (§19.1) |
| Rows that change | only C = 1 `stability` rows with tm_min in [−1e-8, 0): `fail` becomes `pass` (value tm_min, reason `stable`, flagged by F1-b); none exists in the repository | as above |

ADR text for the W3 card batch (not written here; default: on the W3 amendment card, U-2 (a), beside §17.5's texts):

- **ADR 0064 Amendment 6 (Proposed, W3's), new item:** "At C = 1 the verifier's scalar test takes Q5.R3's witness
  rule, as the solver's one-component test on a phase-model face does: a witness iff tm* < −τ_tm. An evaluated
  `stability` pass with tm_min < 0 carries `near_threshold` (W3 rulings §19, F1-a, F1-b)."
- **Amendment 6 decision 1, correction (W3-F1-F1):** "C = 1 keeps |tm| ≤ τ_tm" reads "C = 1 keeps |tm| ≤ τ_tm on a
  method without a phase-model face (`phase.stability`); on a face the one-component report is `tangent_plane`'s and
  is flagged at |tm_min| ≤ 1e-7, as at C > 1."
- **ADR 0065 Amendment 9's erratum (beside §18.5's line):** "row 5 (W3-WO3b) carries W3-R5-WO and W3-F1-WO (W3
  rulings §18, §19) as its steps 0 and 0b, before its `{derived: vapor_fraction}` solves."

### 19.6 Work order W3-F1-WO (folds into W3-WO3b as its step 0b)

Folded, not a separate agent: W3-WO3b is its only consumer (its VCM case certifies the three C = 1 edges, and stream
14 fails today at its solved T), it already runs the suites, F0 and the surface chain, and the step is one line, a
flag and tests. It is **one isolated commit** named "W3-F1-WO", after W3-R5-WO's commit and before any WO3b code, so a
reviewer can attribute it. It edits `tests/w3/test_w3s1_beta_rows.py` (W3-WO3c's); W3-R5-WO edits other files.

| Id | Scope, files | Acceptance | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-F1-WO | `src/openflowsheet/verify/phase_check.py` (`_stability`: F1-a's rule; F1-b's flag after `_near` on the C = 1 path; the module docstring's `stability` bullet and `_stability`'s docstring); `tests/w3/test_w3s1_beta_rows.py` (W3F1.A1 to A6; V3 gains A1's stability clause; the module docstring) | W3F1.A1 to A7; the three mutations below each caught, reported in the decisions log, not committed | WO3b step 0b, after W3-R5-WO | Opus (WO3b's engineer); `reviewer` with WO3b's (certificates) |

**States.** VCM.A6's three C = 1 edges (`PURE_EDGES` of `tests/w3/test_w3s1_beta_point.py`): stream 11 (HCl, β 1,
1215900 Pa, 246.71306226037426 K), 14 (VC, β 1, 486360 Pa, 305.38521528149495 K) and 15 (EDC, β 0, 486360 Pa,
416.39543335266112 K). They are the only registered C = 1 edges and the ones WO3b certifies. Two are dew points and one
is a bubble point, so the two-phase side (−d at β 1, +d at β 0) and the witness root (root[0] at β 1, root[2] at β 0)
differ between them: a permuted side or root fails a stream. Stream 14 is the registered instance of the defect; 11 and
15 pass under both rules and are the controls. The claim is `rows(...)` of `test_w3s1_beta_rows.py`: one FLUID slot on
the face's top (β 1) or bottom (β 0) present root at T_ref, the synthetic `exact` entry with `near_threshold` False and
no witness. Moves: T_ref + σ d, σ toward the two-phase or the one-phase side, d ∈ {1e-7, 1e-6} K. The prediction is
±slope · d with slope = (h_V − h_L)/(R T_ref²), h the face's `h` at (T_ref, P, n) on the top and bottom present roots,
R = `multiphase.R` (8.31446261815324), the sign − on the two-phase side. tm* is ln φ(other) − ln φ(claimed) from
`face.evaluate` at the moved T, computed in the test.

The ladder each stream must show, as (stability, saturation): two-phase 1e-6 (fail, pass); two-phase 1e-7 (pass,
pass); T_ref (pass, pass); one-phase 1e-7 (pass, pass); one-phase 1e-6 (pass, fail).

**Assertions** (in `tests/w3/test_w3s1_beta_rows.py`).

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3F1.A1 | At T_ref, streams 11, 14, 15: `stability` pass; its value equal (bitwise) to the `saturation` row's value; \|value\| ≤ 1e-12; quoted (measured +5.27e-16, −4.16e-17, +2.36e-16). V3 gains this clause. The sign of stream 14's value is not asserted | 1e-12 is X09's convergence of the same quantity (V3's bound); measured ≤ 5.3e-16 (margin 1.9e3). Bitwise: both rows read ln φ from `face.evaluate` with identical arguments | today stream 14 fails (witness root[0], measured); the equality catches a stability row reading another root (the middle root's tm* is 0.517, 0.790, 0.767, `f1_middle`) |
| W3F1.A2 | T_ref moved 1e-7 K into the two-phase side: tm* within 1e-4 relative of −slope · 1e-7 and < −1e-9; `stability` pass with value tm* (bitwise), `near_threshold` True, `margin` (tm*, 1e-8); `saturation` pass | relative floor measured ≤ 7.11e-7 (T_ref ± d is represented to ulp(416 K) = 5.7e-14 K, 5.7e-7 of d; tm* roundoff about 5e-16 of 2e-9; T_ref's own offset ≤ 5.3e-16; curvature about 1e-9): 1e-4 is ≥ 140× above it and 4 decades below a sign, root or factor-2 error. \|tm*\| = 0.20 to 0.27 τ_tm, 7 decades above roundoff | today all three fail (measured); without F1-b the flag is False (the synthetic entry flags nothing); a wrong sign or root misses the prediction |
| W3F1.A3 | 1e-6 K into the two-phase side: tm* within 1e-4 relative of −slope · 1e-6 and < −τ_tm; `stability` fail, its reason containing `witness root[0]` (β 1) or `witness root[2]` (β 0) and `tm* = <repr(tm*)>`; `saturation` pass | floor measured ≤ 5.68e-8; \|tm*\| = 1.99 to 2.72 τ_tm, the nearest 9.9e-9 beyond the threshold, 7 decades above roundoff | a rule looser than 1.99 τ_tm (e.g. 10 τ_tm), or a dropped test, passes it |
| W3F1.A4 | Into the one-phase side: at 1e-7 K, tm* within 1e-4 relative of +slope · 1e-7, `stability` pass, `near_threshold` False, `saturation` pass; at 1e-6 K, tm* within 1e-4 relative of +slope · 1e-6, `stability` pass, `near_threshold` False, `saturation` fail | as A2 and A3 (measured ≤ 6.68e-7, ≤ 6.60e-8) | a sign error in the rule (fail at tm* > τ_tm) fails the 1e-6 K line; a flag stuck on fails both |
| W3F1.A5 | Beyond the edge: A2's stream 14 claim with no spec (`PhasePoint(..., spec None, spec_tolerance None, ...)`, a TP point): `stability` pass, value bitwise A2's, `near_threshold` True; no `saturation` row | as A2 | a rule keyed on the β edge fails it |
| W3F1.A6 | At the solver's T: `flash_face(face, feed(s), "PBETA", P, β, face.molar_masses, t_box=_box(), phase="vapour_like")` for the three: the solver's report `pass`, `exact`, no witness, \|tm_min\| ≤ 1e-12; the verifier's rows on (its T, its slot's root): `spec`, `stability` and `saturation` pass, `stability`'s value bitwise `saturation`'s, \|value\| ≤ 1e-12; quoted (measured 5.0e-16, −6.42e-14, 5.91e-14) | as A1; measured ≤ 6.42e-14 (margin 15 to X09's 1e-12) | today stream 14 fails at its solved T (measured): the condition WO3b's certificate meets |
| W3F1.A7 | Identity: `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no changed outcome besides the new tests (W3-WO3c's gate counts plus the additions); surface suites as their baseline; F0 PASS; `COMPILER_SHA256_PIN` unchanged; V2 unchanged; `ruff check .`, `ruff format --check .`; `codehealth diff` reported | exact | a move is a STOP, not a re-pin (§19.5 measured none) |

**Mutations** (each run once, reported under `## W3-F1-WO` in the decisions log with the failing assertions, not
committed): (i) the rule back to `tm_min < 0.0`: A2 ×3, A5 and A6 (stream 14) fail, and A1 (stream 14) on this
platform; (ii) the rule at −10 τ_tm: A3 fails ×3; (iii) F1-b removed: A2's and A5's flag clauses fail.

### 19.7 What this does not establish

- That a C = 1 one-phase claim within τ_tm / slope (≤ 5.0e-7 K here) of saturation lies on its stable side: the row
  admits it, flagged, as C > 1 has always admitted the same band.
- Anything about the faceless solver's rule (Q-F1-2), C > 1 (Q-F1-3), or one near band for C = 1 and C > 1 (Q-3).
- That WO3b's VCM case is VERIFIED. F1-a removes one measured cause of FAILED at its C = 1 edges; its other rows are
  WO3b's.
- That stream 14's sign at T_ref (−4.16e-17, roundoff) reproduces on another platform: no assertion reads it.
- Validation of anything: the expectations are the Gibbs-Helmholtz identity on the method's own h, the registered
  reference T (W3's 50-digit references, `docs/derivations/scripts/w3_vcm_reference.py`) and X09's tolerance. The
  probes are diagnostics.

### 19.8 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-F1-1 | Which card carries §19.5's three sentences? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's; W3-F1-WO is built on `wp/W3` before it (reversible: one commit) |
| Q-F1-2 | Should the solver's faceless scalar test (`phase/stability.py:144`) take −τ_tm too, for one rule at C = 1? | fact: F0 and `tests/f5` with that line changed (a moved flag, witness or registered run) | No: it is phase logic on a path no β edge reaches, and the verifier fails its stated witnesses either way. Revisit if a faceless C = 1 claim is FAILED by a sign disagreement |
| Q-F1-3 | Should F1-b's flag also apply to a C > 1 `stability` pass with a negative value? | fact: whether any C > 1 verifier pass row carries a value < 0 without the claim's flag (the claim flags at 1e-7) | No; C > 1 rows unchanged |

## 20. W3-S2 ruling: the claimed opening at a β edge (STOP W3-WO3b-S1)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-S2.md`, at `wp/W3` 2f248180, on STOP W3-WO3b-S1
(`docs/W3_DECISIONS.md`, `## W3-WO3b`). Probes (diagnostics, **not gate evidence**) in `~/.cache/line07/w3s2/`, each
with its `.log`: `s2_repro.py` (the failure), `s2_complete.py` (S2-a and S2-b prototyped by replacing
`material.model.claimed_flash` in the process, then `certify` on the evidence with claim overrides), `s2_material.py`
(the completed claimed opening against the solver's opening at the material layer), `s2_identity.sh` with
`s2_plugin.py` (the suites with and without the prototype). Run from the worktree with `PATH=<main>/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`, thread pins 1. Authorities read: ADR 0081 D1, D1.1, D2, D7 and D8; ADR 0065 Amendment 9 row
5; §17 (S1-a item 7, S1-c items 3 and 4) and §19 here; ADR 0064 D2 (the incipient phase and the Wilson generators).
None is edited here.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| S2-a | At a PBETA point on a `single` face with β* ∈ {0, 1}, the claimed opening **completes** the claim with the incipient slot, a function of the claim that is not part of it: at C_active = 1 in closed form (no iteration), at C_active > 1 the tangent-plane stationary point at the claim's (T, P) against the claimed slot. No claimed float moves; nothing but W is solved. This is the engineer's (b), narrowed | W3-S2-WO |
| S2-b | A completion that finds no stationary point, lands on the claimed slot, or leaves the implicit-function rows singular **refuses the fresh evaluation, typed**: `state_point.<point>` fails `fresh evaluation refused: …claimed_incipient(<point>: unsolved \| trivial)` or `…claimed_rows(<point>: singular)`. No `LinAlgError` leaves `certify` from a claimed opening, at any form | W3-S2-WO |
| S2-c | Scope: β edges only (S2-a); the singular guard (S2-b) on every claimed opening. Every other claimed opening, the solver path and the audit are unchanged | — |
| S2-d | Identity: `COMPILER_SHA256_PIN` moves (one compiler module, `phase/flash.py`); no certificate row, pinned test outcome, served digest or F0 row moves (measured with the prototype, §20.1). D2.3 kept: no check id is added or removed; the two new reason texts occur only on refused openings | W3-S2-WO |
| S2-e | W3-S2-WO **folds into W3-WO3b as its step 1b**, one isolated commit before items (2), (3) and E-F6-4's VERIFIED rows. ADR 0081 D2 gains one paragraph and ADR 0065 Amendment 9's erratum one line, as text for the W3 card batch (§20.6) | WO3b step 1b |

### 20.1 Measured

| What | Number | Probe |
| --- | --- | --- |
| The failure, cheapest case (T-101, both edges C_active = 1) | `certify` raises `LinAlgError: Singular matrix` after 1.16 s: `v2_certificate.py:548` `compiled_checks` → `material/model.py:747` `open_claimed` → `phase/flash.py:383` `claimed_flash` → `flash.py:309` `_equilibrium` → `multiphase.py:1132` `implicit_rows` (`np.linalg.solve`) | `s2_repro` |
| Why singular | `claimed_face` returns `FaceFlash.incipient` None, so `implicit_rows` takes its PBETA branch without an incipient: the spec row counts slots with `s.model == phase`; under the token `vapour_like` no slot's model is a token, so that row of J_u is zero. The solver's opening of the same point has the incipient (X09's `_pure_beta` at C_active = 1, `_spec_bracket` at C_active > 1) and builds regular rows | code at 2f248180 |
| Which checks read the rows | (i) `specification.<S>` of a `{derived: vapor_fraction}` spec: the actual is x[β] − r/J, J the fresh Jacobian entry of `<S>#xform` in column `<S>~x[vapor_fraction]` (`verify/specification_check.py:10-12`, `v2_certificate.py:740-773`), the β column of the point's h rows, which S1-c item 3 builds from the incipient; (ii) check (8), the regularity screen of the fresh Jacobian at x (`v2_certificate.py:698-737`), every column of the point's rows: at an edge T(z, P) is the bubble, dew or saturation temperature, defined only with the incipient's equations, so every column (amounts, β, P) needs W, not only β's. Check (1)'s residual rows, check (5) (`phase_check`, the claim's floats and its own face evaluations) and D5's stream rows read values only | code at 2f248180 |
| The β column at the five served edges (solver's opening; outputs T, FLUID.h, FLUID.n) | stream 12 (C_active 2, β 0): (27.63817442, 20655.29304245, 0.0); stream 7 (3, β 1): (83.94434547, 26404.83845438, 0.0); streams 11, 14 (1, β 1): (0.0, 13776.8848859, 0.0), (0.0, 19778.76483793, 0.0); stream 15 (1, β 0): (−0.0, 28644.28295157, 0.0). At C_active = 1 the h entry is h_V − h_L of §19.1 (13776.884885900101, 19778.764837934035, 28644.282951570793 J/mol) | `s2_material` |
| The completion against the solver's incipient (S2-a prototyped) | C_active = 1 (11, 14, 15): W, root and every row entry **bitwise** the solver's; values bitwise. Stream 12: 5 substitutions + 1 Newton step, gradient 1.61e-16, tm* −1.11e-15, ΣW − 1 9.0e-16 before normalising, max\|W − W_solver\| 1.39e-17, rows max relative 5.68e-14 (an absolute −5.68e-14 against the solver's 0.0 in the n entry); stream 7: 5 + 1, gradient 2.06e-13, ΣW − 1 2.42e-13, rows max relative 4.41e-13; values bitwise at both | `s2_material` |
| Cost of the claimed opening | 0.019 s at C_active > 1 (12, 7), 0.005 s at C_active = 1; the solver's opening of the same points 5.71 s, 6.58 s (12, 7; 43 TP flashes each, Q-S1-2), 0.013 to 0.015 s (C_active = 1) | `s2_material` |
| Certificates with the prototype | T-101: **VERIFIED**, 1.40 s, regularity `NO_RANK_LOSS_DETECTED`; stability = saturation −6.415701303552623e-14 (`S_top#xp`) and 5.906386491005833e-14 (`S_bottom#xp`), §19.1's verifier values at the solver's T. T-100: **VERIFIED**, 13.49 s; 4.996003610813204e-16 (top, C_active 1) and −1.2212453270876722e-15 (bottom, C_active 2). T-100 in duty mode (Q 5581743.4465950364 W, VCM.A12) with `S_bottom` alone: **VERIFIED**, 13.48 s, bottom −1.2212453270876722e-15 | `s2_complete` |
| Perturbed claims (`claim_override` on the run's own evidence, one point at a time), T-100 and T-101 | all **FAILED**. T moved 1e-6 K into the two-phase side (−d at β 1, +d at β 0): `stability` fail (witness root[0] at the dew points 11, 14; root[2] at 15; `wilson_vapour[FLUID]` at 12) with tm* −2.7223e-8 (11), −2.5508e-8 (14), −1.9870e-8 (15), −1.5511e-8 (12); 1e-6 K into the one-phase side: `saturation` fail, +2.7223e-8, +2.5507e-8, +1.9870e-8, +1.5511e-8; both directions also fail `residual.<S>#xform` and `specification.<S>`. At 1e-7 K, both directions: `stability` and `saturation` pass (\|tm*\| 0.16 to 0.27 τ_tm) and `residual.<S>#xform` fails, \|r\| 6.94e-4 W (11), 1.16e-3 W (14), 1.95e-3 W (15), 4.03e-3 W (12). The claimed slot on the other edge's root (the claim states β = 1 − β*): `state_point.<p>` fail `fresh evaluation refused: <p>: claimed_incipient(<p>: trivial)` at all four, `phase_admissibility.<p>.spec` fail (201.59660888888888, −134.39773925925925, 201.59660888888888, −335.99434814814816 mol/s at 11, 15, 14, 12) and `residual.all` `unsupported` (regularity `INCONCLUSIVE`). Without the trivial test the same C_active = 1 claim raised `LinAlgError` (measured on the first prototype) | `s2_complete` |
| Identity with the prototype | §20.5: the same outcomes with and without it | `s2_identity` |

### 20.2 Ruling S2-a: the completion

1. *What the claim lacks.* At a β edge the solver's fixed set has, besides the claim's unknowns (the bulk slots' ln n and
   T), the incipient's ln W (§17.2 item 3, DECISION F5-W2c2-2). The claim carries the former, never W (D1: the slots,
   T, P; the incipient is outside every per-slot field of `PointEvaluation`, S1-c item 3). The rows need W in every
   column. W is not an answer under test: it adds nothing to any value (S1-c item 3, measured bitwise), and at a
   correct claim it is determined by the claim. So the opening computes it from the claim, as it computes ln φ and h
   there; D2's "no Newton step at x" governs the claim's floats, which do not move.
2. *C_active = 1.* W = z/Σz (the one component), model the face's FLUID, root **2 at β\* = 0 and 0 at β\* = 1**, the
   phase `_next` of the closure's slots: exactly `_pure_beta`'s incipient (`multiphase.py:2244-2248`). No iteration.
3. *C_active > 1.* With the claimed slot b (one slot: an edge has one) at the claim's (T, P): the plane
   d_i = ln x_b,i + ln φ_i(x_b, root_b) over the support; the start **x_b·K at β\* = 0, x_b/K at β\* = 1** with K the
   face's Wilson K (`trials.k_values` at the claim's T, P), ADR 0064 D2's generators and D4.1's `wilson_vapour[j]` /
   `wilson_liquid[j]` starts for this base; the minimiser `trials._minimise` (5 substitutions, then Newton,
   gradient ≤ `TAU_GRADIENT` 1e-12, at most 60 steps) with every evaluation **held on the root of item 2** (`at` =
   `evaluate_point(face, model, T, P, w, root, answered=True)`, as `phase/indicators.py` imports `_minimise`); W the
   returned w divided by its sum (Σ W = 1, `FaceFlash.incipient`'s contract). Not from x_b: that start is the trivial
   solution (§17.2 item 4).
4. *Where.* `phase/flash.py`: `claimed_flash`, after `claimed_face`, when the form is PBETA, x's β is exactly 0.0 or 1.0
   and `beta_phase(face)` is `vapour_like`; `found = replace(found, incipient=…)` before `_equilibrium`. The opened
   `FaceFlash` stored by `open_claimed` then carries it, so `_evaluate_face` at the claimed bits builds the same rows
   (its `found.incipient`, `material/model.py:1133`). The root rule keys on β\*, not on the claim, so a claim on the
   wrong root is not paired with a complementary incipient: it meets S2-b's `trivial`.
5. *What it judges.* Nothing new: the completion is the rows' input. The claim is judged as before by `spec`,
   `stability` and `saturation` (§17.7, §19), the residual rows and `specification.<S>`; the measured perturbations
   (§20.1) fail with the completion in place.

### 20.3 Ruling S2-b: refusals are typed

In `claimed_flash` (FlashError; `open_claimed` turns it into `DomainError` with the point's prefix, and
`compiled_checks` writes `state_point.<point>` `fail`, reason `fresh evaluation refused: <point>: <message>`, today's
path):
- `claimed_incipient(<point>: unsolved)`: K unavailable (`k_values` returns None), an iterate the held root does not
  answer (`TrialUnansweredError`), or `_minimise` not converged;
- `claimed_incipient(<point>: trivial)`: the incipient's root is the claimed slot's and, at C_active > 1, the
  normalised W lies within `TAU_COMP` (max norm) of x_b;
- `claimed_rows(<point>: singular)`: `np.linalg.LinAlgError` from `_equilibrium` (the rows), at any form.
The run is then FAILED (the row fails) and the regularity screen `INCONCLUSIVE` (`residual.all` `unsupported`,
measured). Reason: a refusal is a result (rule 5); before this, the same claim crashed `certify`. The singular guard
is not limited to edges because any claimed opening can reach a singular J_u (a near-critical claim, a claim with two
identical slots), and silence there is a crash, never a pass.

### 20.4 Alternatives rejected

- **(a) The claim carries W.** W enters only the derivative rows, and D1's claim carries no derivative and serves no
  value the verifier computes; the solver keeps the incipient out of `PointEvaluation` on purpose (S1-c item 3), so a
  capture channel, a `ClaimedState` field, D1.1 binding tests for W and a judgement of W would all be new, and the
  judgement needs a check id (D2.3 forbids one in default mode). At C_active = 1, W is closed form: (a) buys nothing.
- **(c) No implicit rows at an edge.** Two checks read them (§20.1): `specification.<S>`'s r/J and check (8). Without W
  every column of the point is wrong, not only β's.
- **The full fixed set with T free from the claim** (`solve_set(..., incipient=)` at x): D2's withdrawn draft; it
  moves T and certifies a neighbour.
- **The verifier's own search supplies W** (`tpd_search`, the `saturation` row's end): the openings precede
  `point_checks`, and `phase/` would read `verify/` (D7's direction reversed); a larger change in files CH07 will
  restructure.
- **Rediscovery at an edge** (the bracket in default mode): 43 TP flashes per C_active > 1 opening, the cost ADR 0081
  removed, and it judges a rediscovered state.
- **Key the incipient root on the claim** (the other root than the claimed slot's): a wrong-root claim would open with
  rows built for a set it does not have; it still fails `spec`, but the opening would be silent about it.

### 20.5 Identity (S2-d)

| What | Moves? | Evidence |
| --- | --- | --- |
| `compiler_sha256`, every v2 `model_version`, `COMPILER_SHA256_PIN` | yes, by construction (`phase/flash.py` is in `COMPILER_MODULES`); re-pinned in the WO's commit (precedents W3-WO3a-R, DECISION W3-R1-3b-mv) | `compile/structure_v2.py:86-142` |
| Stored certificates, registered runs | no: no stored or registered run certifies a β-edge X-form spec (W3-WO3b-S1); every other opening takes the unchanged path | STOP facts; S2-c |
| Test outcomes `tests/w3`, `tests/x09`, `tests/x08` | no: with the prototype installed (`-p s2_plugin`) and without it, both 396 passed, 1 xfailed, 1 failed, the same one (`test_w3s1_grammar.py::test_every_std_manifest_and_both_probes_are_valid`, the `len(std) == 12` pin of the 10 WO3b pins waiting for the coverage step); 9 min 22 s each. No existing test reaches a β-edge claimed opening, so the result says the change is inert elsewhere, not that it is right (that is A1 to A6) | `s2_identity`, logs `base.txt`, `patched.txt` |
| F0 | no: F0 holds no v2 `cubic.pr-v1` run (§17.5 (v)); `compiler_sha256` moved in WO3a-R with F0 PASS. A move is a STOP | W3-WO3a-R gate |
| Served digests, schemas, frozen interfaces | no: no schema, catalogue or served document changes; `FaceFlash`, `ClaimedState`, `implicit_rows` keep their fields and signatures | — |

### 20.6 ADR text for the W3 card batch (not written here; default: the W3 amendment card, U-2 (a), beside §17.5's and §19.5's)

- **ADR 0081 D2, new paragraph:** "At a βP point on a `single` face at β\* ∈ {0, 1} (W3 rulings §17), the opening
  completes the claim with the incipient slot, which the claim does not carry and which adds nothing to any value: at
  one component the feed's composition on root 2 (β\* = 0) or 0 (β\* = 1); at more, the tangent-plane stationary point
  at the claim's (T, P) against the claimed slot, from the Wilson start of the incipient's side and held on that root.
  No claimed float moves and nothing else is solved; the incipient enters only the implicit-function rows. A completion
  that finds no stationary point or lands on the claimed slot, and any claimed opening whose rows are singular, refuses
  the fresh evaluation (`state_point.<point>`: `claimed_incipient(<point>: unsolved | trivial)`,
  `claimed_rows(<point>: singular)`) (W3 rulings §20)."
- **ADR 0065 Amendment 9's erratum (beside §18.5's and §19.5's lines):** "row 5 (W3-WO3b) carries W3-S2-WO (W3
  rulings §20) as its step 1b, before its VERIFIED items."

### 20.7 Work order W3-S2-WO (folds into W3-WO3b as its step 1b)

Folded, not a separate agent: W3-WO3b is its only consumer, its engineer already runs the suites, F0 and the surface
chain, and the step is one helper in one module with its tests. It is **one isolated commit** named "W3-S2-WO" on the
current WO3b head, before items (2) and (3), so a reviewer can attribute it. `reviewer` with WO3b's (certificates,
phase logic).

| Id | Scope, files | Acceptance | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-S2-WO | `src/openflowsheet/phase/flash.py` (`claimed_flash`: S2-a's completion in a small helper, S2-b's three refusals; the docstrings of `claimed_flash` and the module's claimed-path sentence); `tests/w3/test_w3s2_claimed_edge.py` (new: W3S2.A1, A5, A6 at the material layer and on the runs); `tests/w3/test_component_separator.py` (W3S2.A2 to A4 become row 5 item (2)'s VERIFIED tests); `tests/f6/test_structure_v2.py` (`COMPILER_SHA256_PIN`) | W3S2.A1 to A7; the four mutations below each caught, reported in the decisions log, not committed | WO3b step 1b | Opus (WO3b's engineer); `reviewer` with WO3b's |

**States and why each is in the list.** The five served edges of §17 (`tests/w3/test_w3s1_beta_point.py` `EDGES` and
`PURE_EDGES`): stream 12 (C_active 2, β 0, bubble) and stream 7 (C_active 3, β 1, dew) are the only C_active > 1
edges, one per side, so a swapped start (K against 1/K) or root fails one of them; streams 11, 14 (C_active 1, β 1)
and 15 (β 0) are the closed-form cases and the VCM's own. On the runs: T-101 (both edges C_active 1, the cheapest),
T-100 (C_active 1 top and the C_active 2 bubble bottom), T-100 in duty mode with `S_bottom` alone (the brief's case:
the C_active 2 edge without a C_active 1 sibling).

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3S2.A1 | Material layer: at each of the five edges, a solver model opened at the inputs (`open`), its claim built as `_Verifier.capture` builds it, and a fresh model `open_claimed` at the same inputs: no exception; the fresh `evaluate`'s values bitwise the solver's; C_active = 1 (11, 14, 15): the opened `FaceFlash.incipient` (model, root, n) and every row entry bitwise the solver's, and the β column of `FLUID.h` within 1e-10 relative of h_V − h_L from the face's h at the two roots (§19.1's closed form; \|dT/dβ\| ≤ 1e-12 T); C_active > 1 (12, 7): the incipient's root equal to the solver's (2 at 12, 0 at 7), max\|W − W_solver\| ≤ 1e-12, and per column k, max_i \|J[i,k] − J_solver[i,k]\| ≤ 1e-10 · max_i \|J_solver[i,k]\|; all quoted | C_active = 1 is the same arithmetic on the same floats (measured bitwise); the closed form's floor is roundoff (A9's 1e-10). C_active > 1: the floor is the two W's convergence (solver: T free; here: T fixed; gradients ≤ 1e-12), measured ΔW 1.39e-17 and rows 5.68e-14, 4.41e-13 relative; 1e-10 is 227× above the worst and five decades below W3S1.A7's one-sided 1e-5, which validates the solver's rows these are tied to | today `open_claimed` raises `LinAlgError` at all five (measured at T-101); a wrong root or the trivial W changes the β column of h by h_inc − h_b (≈ 2e4 J/mol) or its sign |
| W3S2.A2 | T-101 (`separator_revision("T-101")`): **VERIFIED**; regularity `NO_RANK_LOSS_DETECTED`; no `state_point` row fails; at both edge points `stability` value bitwise `saturation`'s, \|value\| ≤ 1e-12, quoted (measured −6.415701303552623e-14, 5.906386491005833e-14); T14, T15 within 1e-8 relative of VCM.A6; the duty within 1e-8 relative + τ_E of 3697145.1844835822 W (row 5 item (2)) | 1e-12 is X09's convergence (§19 A6, margin 15); VCM's registered 1e-8 | today `certify` raises (measured) |
| W3S2.A3 | T-100: **VERIFIED**; regularity as A2; T11 within 1e-8 relative of VCM.A6, T12 of 366.72242697504479 K (VCM.A7); the duty within 1e-8 relative + τ_E of 5581743.4465950364 W; the edge rows as A2, quoted (measured 4.996003610813204e-16, −1.2212453270876722e-15) | as A2 | today `certify` raises; the bottom is the C_active 2 completion |
| W3S2.A4 | T-100 in duty mode (`Q` 5581743.4465950364 W) with `S_bottom` alone: **VERIFIED**; T12 as A3; the bottom's rows as A3 | as A2 | the brief's case: it fails today without a C_active 1 edge in the run |
| W3S2.A5 | Perturbed claims (`certify(evidence, claim_override=…)` on A2's and A3's evidence, one edge point at a time, the four of T-100 and T-101): (i) T moved 1e-6 K into the two-phase side: FAILED, `stability` fail with a witness, tm* < −τ_tm; (ii) 1e-6 K into the one-phase side: FAILED, `saturation` fail, tm* > τ_tm; (iii) 1e-7 K either way: FAILED, `residual.<S>#xform` fail, `stability` and `saturation` pass; (iv) the claimed slot on the other root (2 − root): FAILED, `state_point.<p>` reason containing `claimed_incipient(<p>: trivial)`, `phase_admissibility.<p>.spec` fail. No exception in any. Values quoted against §20.1's | tm* at 1e-6 K is 1.55 to 2.72 τ_tm (§19's ladder; Gibbs-Helmholtz slope times d); the xform row's own tolerance decides (iii) (\|r\| 6.94e-4 to 4.03e-3 W measured), quoted with it | they are the wrong-T and wrong-β claims the completion must not repair: S2-a keys nothing on the claim's correctness |
| W3S2.A6 | The singular guard: a claimed opening whose completion is suppressed (a test seam replacing the helper by one returning no incipient) at T-101's `S_top#xp`: FAILED, `state_point.S_top#xp` reason containing `claimed_rows(S_top#xp: singular)`, no exception | exact | it is today's failure, now a typed row |
| W3S2.A7 | Identity: `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` no changed outcome besides the tests this step adds or turns from blocked to passing; surface suites as baseline; F0 PASS; `COMPILER_SHA256_PIN` re-pinned (old → new in the commit), no other pin moves; `ruff check .`, `ruff format --check .`; `codehealth diff` reported | exact | §20.5; any other move is a STOP, not a re-pin |

**Mutations** (each run once, reported under the step in the decisions log with the failing assertions, not committed):
(i) the completion removed, guard kept: A1 ×5, A2, A3, A4 fail (A6's reason appears in their rows); (ii) the C_active > 1
start x_b (no K): A1 (12, 7), A3, A4 fail (`trivial`); (iii) the root rule keyed on the claim (the other root than the
claimed slot's): A5 (iv)'s `state_point` clause fails at the C_active = 1 points; (iv) the guard removed with (i): A6
raises `LinAlgError`.

### 20.8 What this does not establish

- That W is right beyond a differential with the solver's incipient (the same minimiser family from a different
  solve) and the C_active = 1 closed form. No default-mode row judges W at a converged claim: `specification.<S>`'s
  r/J has r at roundoff, so a wrong J barely moves it. The rows are validated at the material layer by W3S1.A5, A7 and
  A9 (one-sided differences, the latent-heat closed form), and A1 ties the claimed opening's rows to them.
- Interior β on a `single` face, `split`-face edges (refused typed, §17.4), a near-critical edge where Π may not
  separate the phases (§17.8).
- A C_active > 1 dew edge inside a certified flowsheet: stream 7 is measured at the material layer only; no WO3b case
  has one (Q-S2-2).
- The solver's edge cost (43 TP flashes per opening, twice per T-100 run, Q-S1-2): unchanged.
- That the VCM flowsheet (W3-WO6) certifies; validation of anything (the expectations are VCM's registered references,
  §19.1's closed form and the solver's own path as a differential).

### 20.9 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-S2-1 | Which card carries §20.6's two texts? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's and §19.5's; W3-S2-WO is built on `wp/W3` before it (reversible: one commit) |
| Q-S2-2 | Does a C_active > 1 dew edge (β\* = 1) certify inside a flowsheet? | fact: the first run with one (W3-WO6, or a T-100 variant with a C_active > 1 top) | A1 at stream 7 stands for it; a refusal or FAILED there is a finding to the design lane, not a re-pin |
| Q-S2-3 | Should the completion also test the incipient's character at W (Π), as the solver's extra-slot test does? | user preference (scope) | No: the `saturation` row judges the character from the verifier's own search (§17.7); a second test in the opening would duplicate it |

## 21. W3-S3 ruling: the separator's PBETA points on the delegating methods (STOP W3-WO3b-S2, X10G Q1)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-S3.md`, at `wp/W3` 2cdd8a8c, on STOP W3-WO3b-S2
(`docs/W3_DECISIONS.md`, `## W3-WO3b`). Probes (diagnostics, **not gate evidence**) ran in a detached scratch worktree
of 2cdd8a8c, since removed: `probe_t_mode.py` (the separator's D16 case on the five v2 methods as registered and with
its two outlet specifications replaced by `{derived: T}` at r times the method's feed T, through the generator's
`run_case`), and a prototype of S3-a/S3-b (the four edits of §21.7's first commit) followed by `registry_builtin.py
--write`, `coverage_matrix.py --write` and `--check`, F0 and the touched suites (`run.sh` job `w3s3-probe-a`, log
`~/.cache/line07/w3s3-probe-a.log`). Thread pins 1. Authorities read: ADR 0060 D4 and D5; ADR 0062 D2 (Accepted
2026-11-27); X10G registration §2.2, §2.5, §5, §6, §7, §9 and §11 Q1; ADR 0065 Amendment 9 row 5; §17.4 here. None is
edited here.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| S3-a | The separator's four delegating rows move `built` → `limitation` one for one under X10G §6's move rule, refused at admission step 2 `capability_missing(std.component_separator, <M>, flash:PBETA)`, each with its own entry in `benchmarks/f6/coverage-limitations.yaml`. Counts at 0.7.0: built 54, not_meaningful 5, limitation 19, built_as 52, internal 26 of 156; built + limitation 73; 54 admitted, 54 VERIFIED. This is the engineer's (a), with S3-b's correction | W3-S3-WO |
| S3-b | The token is `flash:PBETA`, **already in an existing space**: ADR 0062 D2 (Accepted) fixes the static `flash` table as `TP, PH, PS, TV, PBETA, TBETA`, and ADR 0060 D4 gives that table to ADR-F2/F5. `registry/tokens.py`'s `FLASHES = {"TP"}` predates F2 (F1-WO1, 3aa5fbe5) and was never brought to D2: the build implements D2's six names. **No ADR 0060 D4 amendment.** A property method provides `flash:PBETA` iff the material layer registers a βP state point on its face (§17.4 item 2: a `NativeProvider` whose `beta_phase(face)` is not None): today `cubic.pr-v1` only. The unit `std.component_separator` requires `[[conn:mat-v1], [flash:PBETA]]`. The equivalence is a test (W3S3.A4), not a list | W3-S3-WO |
| S3-c | A delegated method can provide it later, and only by building the foundation (b) is: βP registration on the delegated face **and** the β edge on a `split` face (§17.4's `split_edge`, an inactive family's one-sided column, ADR 0064 D6 and Q5.R7). The four rows then move back `limitation` → `built` one for one, their table entries removed in the same commit (C7 calls a kept one stale) | — (remedy) |
| S3-d | Identity: the `methods` and `std` table digests, `registry_sha256` (`tests/fixtures/registry/builtin-sha256.txt`) and `COMPILER_SHA256_PIN` move, re-pinned in the WO's commit with the reason (pre-1.0 policy); F0, every served digest, every other descriptor and every other matrix row hold (measured, §21.5). Any other move is a STOP | W3-S3-WO |
| S3-e | ADR text (§21.6): one ADR 0062 D2 sentence (who provides a non-TP `flash` token), one ADR 0060 D4 table erratum (the stale "`TP` today"), one ADR 0065 Amendment 9 row 5 erratum (item (6)) and one Amendment 8 / X10G erratum (the 0.7.0 counts), for the W3 card batch (U-2 (a)) | card |
| S3-f | FINDING W3-WO3b-F1 (`KeyError: 's'` at `material/model.py:1418`) does **not** block this ruling: it is on the native `cubic.pr-v1` face at a dormant-outlet βP point, a path S3-a to S3-c neither enter nor change; it stays a build-lane item | — |

### 21.1 Measured

**The refusal, where.** The separator's D16 case (`coverage.specifications`: `{derived: vapor_fraction}` 1 on `O1`, 0
on `O2`) on the four delegating methods: `run_case` → `refused`, `construct_unavailable`, `params.construct`
`state_point_spec:beta/P`, `params.foundation` `design-lane` (coolprop 3.67 s, iapws95 0.47 s, pr-c1 0.53 s,
wilson 0.50 s), raised at point registration by `material/model.py` `_beta_admitted` (lines 1664-1675: the provider
is a `ComposedProvider`, not a `NativeProvider`). On `cubic.pr-v1`: VERIFIED, CONVERGED, 1 attempt, 13.33 s. This is
§17.4 item 2's last table row, as ruled; nothing refuses untyped.

**Why the delegated face fails twice.** Every delegating method's payload declares `phase_models` LIQUID and VAPOR, so
were its registration admitted, `beta_phase(face)` would be `"VAPOR"`, a `split` face, where β\* ∈ {0, 1} is refused
`state_point:PBETA:split_edge` (§17.4 item 2). The separator's case is edges only (dew 1 on top, bubble 0 on the
bottom). Lifting the registration alone would change the refusal's text, not the row.

**The token space.** ADR 0062 D2 (Accepted, line 90-91): "The static `flash` token space (ADR 0060 D4) is `TP, PH, PS,
TV, PBETA, TBETA`; only `TP` is a provider capability." ADR 0062's header lists "ADR 0060 D1/D4: ... the static
`flash` space table (D2)" among what it amends. ADR 0060 D4's table row: "a static table owned by ADR-F2/F5 (`TP`
today)". The code: `FLASHES: Final = frozenset({"TP"})` (`registry/tokens.py:49`), unchanged since F1-WO1 (3aa5fbe5,
before F2). No built-in descriptor provides or requires any `flash:` token (none in the eight tables). So `flash:PBETA`
is a name of an existing space by an Accepted ADR, absent from its static source by a build lag: X10G Q1's default is
satisfiable as written.

**The T mode (for alternative (c)).** The same case with both outlets `{derived: T}` at r·T_feed (tolerance 1e-9 K):

| method | T_feed (K) | r = 1.0 | r = 1.05 |
| --- | --- | --- | --- |
| `composed.coolprop-heos-v1` | 300 | VERIFIED, 0.54 s | VERIFIED, 0.57 s |
| `composed.iapws95-v1` | 450 | VERIFIED, 0.52 s | VERIFIED, 0.57 s |
| `composed.pr-c1-v1` | 300 | UNVERIFIED, CONVERGED: `phase_admissibility.t_top#xp.stability` `unsupported` (`trial_search_refused`), no check fails | UNVERIFIED, the same |
| `composed.wilson-ig-v2` | 360 | `error` (untyped): `DomainError: separator_start:O2: LIQUID: unknown_property: ['v']` (`material/model.py:913` via `v2_compiled_run._separator_start`) | `error`: the same with `VAPOR` |
| `cubic.pr-v1` | 700 | VERIFIED, 1.58 s | VERIFIED, 1.55 s |

**The prototype of S3-a/S3-b** (`FLASHES` six names; `cubic.pr-v1` provides `flash:PBETA`; `std.descriptor` gains a
`requires` keyword and the separator passes `(("conn:mat-v1",), ("flash:PBETA",))`; four table entries):
`registry_builtin --check` before `--write`: `methods.json differs at 1 pointer(s): /4/provides/7`; after `--write`:
clean, 97 descriptors; the `methods` (9341e364… → 382c4147…) and `std` (af5bbad5… → 2b645c81…) table digests and
`registry_sha256` (eb5b3805… → c598e6c5…) moved, nothing else (§21.5). `coverage_matrix
--write`: 156 triples, 54 admitted, 54 VERIFIED, 102 refused, classes 54 / 5 / 19 / 52 / 26; the table's diff is the
four separator rows only (`admitted` true → false, `class` built → limitation, `refusal` null →
`capability_missing(... flash:PBETA)`, `case` the refused case → null); every other of the 156 rows is byte-equal.
At the prototype, per v2 method, `units_v2.binding.admit` on the separator's case and its compile with admission
bypassed (rc10's route): the four delegating methods `[capability_missing, flash:PBETA]` and `V2RunRefusedError
construct_unavailable(state_point_spec:beta/P, design-lane)`; `cubic.pr-v1` no refusal and 3 compiled points (W3S3.A4
measured). `coverage_matrix --check`: clean, the same summary. F0: PASS, M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5
61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. Touched suites: not judged at the prototype (its pins are not re-taken there; W3S3.A6 to A8 are the WO's evidence). `x10g_reference.py --check`: refuses
at "base rows 156 = 11 x 12 = 132", at 2cdd8a8c as at the prototype (FINDING W3-S3-F2).

### 21.2 Ruling S3-a: the four rows are `limitation` on `flash:PBETA`

X10G §2.2 sorts a row that is not built into physics (`not_meaningful`), implementation (`limitation`: "a property or
route the model could have but does not") or interface (`built_as`, `internal`). A separator on an ammonia-loop gas,
a methanol-ethanol-water vapour or water is physically meaningful (MP-1, MP-2 hold), and what is missing is a route the
model could have: the βP state point on the delegated face. So the class is `limitation`, the refusal the one X10G §2.2
names for it, `capability_missing(U, M, <clause>)` at admission step 2 (ADR 0060 D5), and C4 agrees because the rule's
`predict` and admission read the same `requires` clause. The move is X10G §6's: four projected rows `built` →
`limitation`, one for one, in one commit, each with a table entry (C7 requires exactly one per (method, capability):
four entries, one per delegating method). No other count moves: built 58 → 54, limitation 15 → 19, the sum 73 holds;
not_meaningful 5, built_as 52, internal 26; 54 admitted, all 54 VERIFIED (the base 50, the reactor's 3, the separator on
`cubic.pr-v1`).

The token is required by the **unit**, not by its case, because admission reads three descriptors and nothing a
revision supplies (ADR 0060 D5). The cost, stated in each entry's reason: the separator's T mode (both outlets
`{derived: T}`, W3 registration §2.2) is refused with it on the four methods although it needs no βP point. Measured
(§21.1), that mode certifies on the two single-component methods only, where a component separator is degenerate
(one component, a split and a heater); on `composed.pr-c1-v1` it is UNVERIFIED and on `composed.wilson-ig-v2` it
raises untyped (FINDING W3-S3-F1). The refusal is typed and catalogued; nothing that certifies today in a registered
flowsheet is lost (no registered run puts the separator on a delegating method).

### 21.3 Ruling S3-b: the token, its space, who provides it

1. *Space.* `flash`, static. Its source is ADR 0062 D2's six names; `registry/tokens.py` `FLASHES` becomes
   `frozenset({"TP", "PH", "PS", "TV", "PBETA", "TBETA"})` with its comment citing ADR 0062 D2. All six, not PBETA alone:
   D2 states the table, and a partial source would be a second departure from it. Names no descriptor uses change no
   admission; they only stop being `capability_unknown`.
2. *Meaning.* A property method's `provides` holds `flash:<spec>` for a specification other than TP when the material
   layer serves that specification's state points on the method's face (ADR-F5's service over the method), not when the
   provider answers it itself; that is how ADR 0062 D2's "only `TP` is a provider capability" reads with it (the
   provider answers TP evaluations; the service solves the rest). Value-dependent refusals at a served specification
   (§17.4's `single_interior`, `split_edge`) stay typed run refusals: admission does not check what a revision supplies
   (ADR 0060 D5). A unit whose case would hit one is caught by X10G.C6 (a `built` row not VERIFIED), never silently.
3. *Who provides `flash:PBETA`.* Exactly the v2 methods on which a βP point registers (§17.4 item 2): `cubic.pr-v1`
   (`NativeProvider`, `single` face, `beta_phase` `"vapour_like"`). The generator writes it from `NATIVE`'s entry
   (`scripts/registry_builtin.py`); W3S3.A4 holds the token and the registration equal on every registered v2 method,
   both ways, so neither can move alone.
4. *Who requires it.* `std.component_separator`: `requires [[conn:mat-v1], [flash:PBETA]]`, through a `requires`
   keyword of `std.descriptor` (default `(("conn:mat-v1",),)`, so the other twelve `std` descriptors are byte-equal).
   No other unit: the reactor's outlet is `{derived: T}` or a duty (W3 registration §2.1), the heaters' T mode is a TP
   point, and no other `std` coverage case names `vapor_fraction` (measured over the 13 coverage blocks).
5. *Not provided:* `flash:TP` and the other four names by any method. Nothing requires them; adding them would move
   every method's digest for no admission. A later unit that requires one brings its own equivalence test.

### 21.4 Alternatives rejected

- **(b) PBETA on the delegated face now.** Two foundations, not one (§21.1): the registration on a `ComposedProvider`
  face, and the β edge on a `split` face, which §17.4 refused because the incipient's family is inactive and Q5.R7
  labels its outputs +0.0 (13.5 % and 53.6 % of the β column missing at the cubic edges); that is an ADR 0064 D6 / Q5.R7
  amendment with its own derivation, outside W3's 0.7 scope and touching `material/model.py` before CH07. It is the
  limitation's remedy (S3-c).
- **(c) Re-specify the separator's D16 case in T mode** (X10G §2.5's precedent: the pump's case is isentropic and its
  incompressible mode a pinned typed refusal, C15). Measured: not VERIFIED on two of the four (pr-c1 UNVERIFIED, Wilson
  an untyped error), so it would need two further limitation rows under a different capability or two more rulings; it
  needs a D16 grammar extension (a specification value relative to the feed T, which `coverage_matrix._instantiated`
  does not have: only `of: feed.P` parameters); and it drops the edge βP points, including the C_active = 1 bubble on
  `cubic.pr-v1`, from E-F6-4. Its one merit (the T mode not refused at admission) is worth two single-component rows.
- **An ADR 0060 D4 amendment adding `PBETA`** (the engineer's wording of (a)): not needed, D4 gives the table to
  ADR-F2/F5 and ADR 0062 D2 already holds PBETA. Only D4's parenthesis "`TP` today" is stale (erratum, §21.6).
- **A new token space or name** (`flash:PBETA_edge`, a level for edges): a new name in a static table is an ADR
  amendment, and an edge/interior split is not an order (levels satisfy L′ ≥ L). The value-dependent refusals are
  typed already.
- **A sixth class** ("admitted, case refused typed"): changes X10G's five classes and the 0.7.0 counts beyond the move
  rule, a STOP by the brief; and it would let a built unit stand unverified.
- **Keeping the four as strict xfails** (`built`, not VERIFIED): `coverage_matrix --check` fails C6, so E-F6-4's
  "complete" is never reached.

### 21.5 Identity (S3-d)

| What | Moves? | Evidence |
| --- | --- | --- |
| `methods` table digest (`tables.sha256`) | yes: `cubic.pr-v1`'s `provides` gains `flash:PBETA` (`methods.json` `/4/provides/7`) | prototype |
| `std` table digest | yes: the separator's `requires` gains one clause (3 lines of `std.json`); the other 12 `std` descriptors byte-equal | prototype |
| `registry_sha256`, `tests/fixtures/registry/builtin-sha256.txt` | yes: eb5b3805… → c598e6c5… at the prototype (the WO re-measures at its own head) | prototype |
| `COMPILER_SHA256_PIN`, every v2 `model_version` | yes: `registry/tokens.py` is in `COMPILER_MODULES` (`compile/structure_v2.py`) | prototype: `compiler_sha256` 9facce4f7d918647… → dfaf133dea760a6d…; `std/*.py` are not in the set |
| The separator's `self_sha256` and `descriptor_sha256` | yes (its module and descriptor change); no stored run holds them | — |
| Every other descriptor, the `legacy`, `core`, `records`, `material`, `phase`, `units` tables | no | prototype: `--write` moved two table digests only |
| Coverage matrix rows | the four separator rows only (S3-a); 152 byte-equal | prototype diff |
| F0 | no: PASS at the prototype with 2cdd8a8c's rows (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); F0 holds no v2 separator run | prototype |
| Served digests, schemas, catalogue, frozen interfaces | no: no schema or catalogue entry changes (`capability_missing` exists); `FLASHES` is a static source, not a served document | — |

### 21.6 ADR text for the W3 card batch (not written here; default: the W3 amendment card, U-2 (a), beside §17.5's, §19.5's and §20.6's)

- **ADR 0062 D2, appended after "only `TP` is a provider capability.":** "A property method's descriptor provides
  `flash:<spec>` for a specification other than TP when the material layer serves that specification's state points on
  the method's face (ADR-F5's service over the method, not the provider's own flash); value-dependent refusals at such a
  point stay typed run refusals. Today `flash:PBETA` is provided by `cubic.pr-v1` and required by
  `std.component_separator` (W3 rulings §21)."
- **ADR 0060 D4, erratum to the `flash` row:** "a static table owned by ADR-F2/F5 (ADR 0062 D2: `TP, PH, PS, TV, PBETA,
  TBETA`)" in place of "(`TP` today)".
- **ADR 0065 Amendment 9's erratum (beside §18.5's, §19.5's and §20.6's lines):** "row 5 item (6): E-F6-4 rows `built`
  on `cubic.pr-v1` and `limitation` (`capability_missing(flash:PBETA)`, X10G §6's move rule) on the four delegating v2
  methods (W3 rulings §21)."
- **ADR 0065 Amendment 8 (proposed) and X10G registration §6, erratum:** "0.7.0 counts 54 / 5 / 19 / 52 / 26 of 156
  after the move rule (W3 rulings §21: the separator's four delegating rows on `flash:PBETA`); the projection 58 / 5 /
  15 / 52 / 26 stays X10G's." The registration's §5.4 and Q1 get a one-line pointer to §21 (this commit).

### 21.7 Work order W3-S3-WO

On `wp/W3` at 2cdd8a8c or later. Two isolated commits named "W3-S3-WO", so a reviewer can attribute each; `reviewer`
with W3-WO3b's (admission is public: the four triples of S3-a change verdict, no other of the 156; list them in the
report).

| Id | Scope, files | Acceptance | Lane | Order |
| --- | --- | --- | --- | --- |
| W3-S3-WO step 1 | `src/openflowsheet/registry/tokens.py` (`FLASHES`, ADR 0062 D2's six, comment); `scripts/registry_builtin.py` (`NATIVE`'s `cubic.pr-v1` gains `flash:PBETA` in `provides`, from the entry, not a special case in `native()`; docstring); `src/openflowsheet/std/__init__.py` (`descriptor(..., requires=(("conn:mat-v1",),))`); `src/openflowsheet/std/component_separator.py` (passes `(("conn:mat-v1",), ("flash:PBETA",))`; the coverage comment names §21); `registry/builtin/*.json`, `tables.sha256`, `tests/fixtures/registry/builtin-sha256.txt` (`registry_builtin.py --write`); `benchmarks/f6/coverage-limitations.yaml` (four entries, A3); `benchmarks/f6/coverage-matrix.json` (`coverage_matrix.py --write`); tests: `tests/w3/test_component_separator.py`, `tests/f6/test_coverage_ci.py`, `tests/f6/test_coverage_cases.py`, `tests/f6/test_vr2_reconciliation.py`, `tests/f6/test_vr3_specification_check.py` (docstring), `tests/f6/test_structure_v2.py` (`COMPILER_SHA256_PIN`), the `FLASHES` test (A5) beside `tests/test_f1_registry_core.py`'s token tests; `docs/decision-register.md` (one entry, A3) | W3S3.A1 to A8 | Opus (or Sonnet: every value is stated) | first |
| W3-S3-WO step 2 | `docs/derivations/scripts/x10g_reference.py` and its `.json` (FINDING W3-S3-F2) | W3S3.A9 | same engineer | after step 1 |

**States and why each is in the list.** The five registered v2 methods, because they are the whole of the
separator's meaningful rows and split 1 + 4 on the property that decides (`NativeProvider` or not). Among the four:
two single-component (`composed.iapws95-v1`, `composed.coolprop-heos-v1`: the bottom dormant under `split_top` 1, so
only the top's βP point is reached) and two multicomponent (`composed.pr-c1-v1`, `composed.wilson-ig-v2`: both
outlets' points), so a refusal raised only for one outlet, or only at C_active > 1, fails one pair. `cubic.pr-v1` is in
the list *because* it is the one row that does not move: the token's presence there is asserted as hard as its absence
elsewhere.

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3S3.A1 | `scripts/coverage_matrix.py --check` exits 0 with the summary `156 triples (...; 54 admitted, 54 cases VERIFIED; 102 refused; classes built 54, not_meaningful 5, limitation 19, built_as 52, internal 26)` and no problem line | exact (integers) | today: FAIL, 1 problem (the four), 58 admitted (measured); the prototype gives exactly this line |
| W3S3.A2 | The committed table: the four rows (`std.component_separator`, M, `mat-v1`), M the delegating four: `class` `limitation`, `admitted` false, `case` null, `refusal` `{code: capability_missing, params: {unit: std.component_separator, method: M, capability: flash:PBETA}}`; (separator, `cubic.pr-v1`) `built`, case VERIFIED; the other 152 rows byte-equal to 2cdd8a8c's (compare as canonical JSON per triple) | exact | a dropped clause leaves the four `built` (C6 fails); a token on the wrong method moves a fifth row; any unintended row change breaks the 152 |
| W3S3.A3 | `benchmarks/f6/coverage-limitations.yaml` gains exactly four entries, `capability: flash:PBETA`, one per delegating method; `reason` names the missing βP route on the delegated face **and** that the separator's T mode is refused with it at admission; `remedy` names both foundations of S3-c (delegated-face βP registration; the β edge on a `split` face, ADR 0064 D6 / Q5.R7); `owner` "a later ADR 0064 amendment (not 0.7 scope)"; `register` the new decision-register entry (the next free R- id over `main` and `wp/W3` at the commit; R-1122 if free), whose text states S3-a and S3-b in three sentences | exact; C7 judges the match | C7 counts matches per (method, capability): a missing entry is "matched by 0", a fifth (e.g. on `cubic.pr-v1`) is "stale" |
| W3S3.A4 | The equivalence, on every registered v2 property method (iterated from the registry: `conn:mat-v1` provided, no `legacy:` token; today the five): build the separator's case (`cm.case_revision`) and (i) `units_v2.binding.admit(parse(case))` is empty iff `flash:PBETA` ∈ `provides(M)`, else exactly one refusal, `capability_missing`, `params.capability` `flash:PBETA`; (ii) compile it **with admission bypassed** (rc10's `_compiled_points` route without its `admit` assertion): it compiles iff `flash:PBETA` ∈ `provides(M)`, else it raises the typed refusal `construct_unavailable` with `params.construct` `state_point_spec:beta/P` and `params.foundation` `design-lane`. Replaces the four strict xfails `test_6_the_delegating_rows_are_verified` (removed) as `test_6_the_delegating_rows_are_refused_typed`, parametrized over the methods | exact (codes and strings) | (ii) is the material layer's own verdict, independent of the token: the token added to a delegating method fails (ii)'s "iff", the token dropped from `cubic.pr-v1` fails it the other way, and a partial (b) that lifts the registration changes the refusal (to `split_edge`) and fails it |
| W3S3.A5 | `STATIC_SPACES["flash"] == {"TP", "PH", "PS", "TV", "PBETA", "TBETA"}`; validating a descriptor whose `requires` names `flash:PH` gives no `capability_unknown`; `flash:PQ` gives `capability_unknown(flash:PQ)` | exact | an absent name or a misspelt one (`PBeta`) changes the set |
| W3S3.A6 | The three waiting tests pass: `tests/f6/test_coverage_ci.py::test_coverage_matrix_check_on_the_builtin_registry`, `tests/f6/test_coverage_cases.py::test_e_f6_4_every_admitted_case_is_verified` (MISSES empty), `tests/f6/test_vr2_reconciliation.py::test_rc10_every_compiled_point_id_carries_a_hash` | exact | each fails today (measured, W3-WO3b-3) |
| W3S3.A7 | The STOP-noted pins, re-taken by these rules and no other: `len(ADMITTED)` 58 → **54** (= 50 base + 3 reactor + 1 separator on `cubic.pr-v1`); rc10's `len(cases)` 53 → **54** (it counts the admitted set; the separator's `cubic.pr-v1` case joins it); `SEPARATOR_COUNTS` built 5 → **1**, limitation 1 → **5** and C13's total `{built 54, not_meaningful 5, limitation 19, built_as 52, internal 26}`, 156 rows; X10G-M3's "9 admitted cases not VERIFIED" → "**5**" (the four leave the admitted set; the mutation's own five stay); SC-20's 54 VERIFIED unchanged (docstring: "its four delegating rows `limitation` on `flash:PBETA`, W3 rulings §21"); `test_6_the_separator_rows_of_the_matrix`: `cubic.pr-v1` `("built", "VERIFIED")`, the four `limitation`. Each re-taken line's comment cites §21; the STOP comments go | exact | a number other than the derived one is a STOP to the design lane, not a re-pin (rule 6) |
| W3S3.A8 | Identity: `registry_builtin.py --check` clean, 97 descriptors, only the `methods` and `std` table digests and `registry_sha256` moved (old → new in the commit message); `tests/test_f1_builtin_identity.py` passes on the new constant; `COMPILER_SHA256_PIN` re-pinned (old → new; the prototype's 9facce4f… → dfaf133d…); F0 PASS with 2cdd8a8c's rows (M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `tests/test_f1_legacy_builtins.py` unchanged; `tests/f5`, `tests/f6`, `tests/w3`, `tests/x09`, `tests/x08` and the surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) with no changed outcome besides the tests A4, A6 and A7 name; `zero_flow_coverage --check`, `doc_pages --check`; `ruff check .`, `ruff format --check .`; `codehealth diff --base main --head HEAD` reported | exact | §21.5; any other move is a STOP |
| W3S3.A9 | `python docs/derivations/scripts/x10g_reference.py --check` PASS after step 2, which: (1) takes the base units from the registry **minus** the ids in `PROJECTED_UNITS`, so the base claims (132 rows, 50 / 3 / 13 / 44 / 22) hold as written; (2) restricts the C4 restatement to the committed table's rows of base units (132) and claims the committed triples are exactly the 156 of the 0.7.0 set; (3) keeps the projection's claim 58 / 5 / 15 / 52 / 26; (4) adds the move rule as a claim: every projected row's committed class equals its projection, or the projection is `built`, the committed row `limitation`, and the limitations table has exactly one entry for its (method, capability); the committed counts equal the projection minus m `built` plus m `limitation`; emits `counts.committed` and the sorted `moved` triples with their capability (today m = 4, `flash:PBETA`); (5) re-emits the `.json` | exact; the generator refuses to emit when a claim fails | today `--check` refuses at "base rows 156 = 11 x 12 = 132" (measured at 2cdd8a8c and at the prototype); a fifth moved row, or one without its entry, refuses |

**Mutations** (each run once, reported under the WO in the decisions log with the failing assertions, not committed):
(i) `flash:PBETA` added to `composed.pr-c1-v1`'s `provides`: A4 (ii) fails at pr-c1 and A1 fails C6 at (separator,
pr-c1); (ii) the token dropped from `cubic.pr-v1`: A4 (i) and (ii) fail at `cubic.pr-v1`, A1 fails C7 (an unmatched
fifth `limitation` row); (iii) the separator's `requires` without the flash clause: A1 fails C6 four times (today's
problem); (iv) one table entry removed: A1 fails C7 "matched by 0 entries" and A9 (4) refuses.

### 21.8 What this does not establish

- That the βP point on `cubic.pr-v1` is right: that is W3-WO3a's, §17, §19 and §20's evidence. A4 shows only that the
  token and the material layer's registration agree on the five registered methods; an extension method's
  `flash:PBETA` is judged by its own coverage case (C6), nothing else.
- That any method serves `flash:PH`, `PS`, `TV` or `TBETA`: they become valid names, provided by none.
- The delegated-face βP point and the `split`-face edge (S3-c's remedy), and the separator's T mode on any method: the
  §21.1 T-mode table is a diagnostic probe, not a registered case; its pr-c1 and Wilson outcomes are findings, not
  rulings.
- Validation of anything: a VERIFIED coverage case is one self-consistent run at one state (X10G §12).
- That X10G's projection was wrong: §6's 58 / 5 / 15 / 52 / 26 stays its projection; the committed counts after the
  registered move are 54 / 5 / 19 / 52 / 26, and A9 makes the difference executable.

### 21.9 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-S3-1 | Which card carries §21.6's four texts? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's, §19.5's and §20.6's; W3-S3-WO is built on `wp/W3` before it (reversible: two commits) |
| Q-S3-2 | Accept that the separator's T mode is refused at admission on the four delegating methods in 0.7 (the price of a unit-level token)? | user preference (scope) | Yes: it certifies there only on the two single-component methods (§21.1), where the unit is degenerate; revisit with S3-c's foundation |
| Q-S3-3 | Is FINDING W3-S3-F1's untyped `DomainError` also reached by `std.heater`'s T mode on `composed.wilson-ig-v2`? | fact: the heater's coverage case with `{derived: T}` on that method through `run_case` | A build-lane item, not in W3-S3-WO: the TP point's unknown-property failure becomes the typed `construct_unavailable(property:v:composed.wilson-ig-v2, F4-WO4)` that X10G.C15 already pins for the pump |

### 21.10 Findings (each with a default; nothing here amends an ADR)

- **W3-S3-F1** (build lane): on `composed.wilson-ig-v2` a TP X-form state point whose candidates include LIQUID (or
  VAPOR) raises `DomainError: <point>: LIQUID: unknown_property: ['v']` from `material/model.py:913`, untyped
  (`run_case` `status: error`), measured through the separator's T-mode start. Unreachable through the separator after
  S3-a. *Default:* Q-S3-3.
- **W3-S3-F2** (design lane, repaired by step 2): `x10g_reference.py --check` refuses to emit at 2cdd8a8c ("base rows
  156 = 11 x 12 = 132"): it reads the live registry, where W3's two units are now registered and also projected, so its
  base and its C4 restatement have been stale since W3-WO2b. *Default:* W3S3.A9.
- **W3-S3-F3** (information): on `composed.pr-c1-v1` the separator's T-mode top point (C_active 4, TP) is UNVERIFIED
  with `phase_admissibility.t_top#xp.stability` `unsupported` (`trial_search_refused`): typed, not silent; no action.

---

## 22. W3-S4 ruling: the βP edge's exactness under a rounding-level Newton step (FINDING W3-WO6b-F1)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-S4.md`, at `wp/W3` a9708a3f, on FINDING W3-WO6b-F1
(`docs/W3_DECISIONS.md`, `## W3-WO6b`). Authorities read, none edited: §17.4 (items 3, 4), §18.8 (Q-R5-2), §20.9
(Q-S2-2), §15.4 (the trial map), `docs/derivations/K03-solver-spec.md` §5.3 with its amendments (R-064, R-782,
R-1085, R-1086), `material/model.py` `_edge_solve`, `numerics/newton.py` `solve_newton`, `_line_search`,
`_rejection`, `_bound_aware_step`, `_released`, `_exact_targets`, `units_v2/compile.py`'s docstring (the `<S>#spec`
row). The falsifier is a throwaway patch of `numerics/newton.py` in a scratch copy of `src/` (scratchpad, never
committed), run from a mirror of the worktree with `PYTHONPATH=<scratch>/src:<mirror>:<mirror>/scripts`, thread pins
1, through `run.sh` (`w3-s4-probe`, `w3-s4-sd-patched`, `w3-s4-sd-base`; logs `~/.cache/line07/w3-s4-*.log`). Its
numbers are diagnostics, **not gate evidence**; W3-S4-WO's are.

| # | Ruling (one line) | WO |
| --- | --- | --- |
| S4-a | The engineer's (a), as a Newton-core rule: K03 §5.3 **(e) pinned components**. A row whose only nonzero Jacobian entry is `J_rk` and whose residual is exactly `0.0` fixes the exact Newton step on `k` at `0.0`; the factorization's rounding there is discarded, with its record. Generic, exact, no tolerance, no new interface | W3-S4-WO |
| S4-b | (b) a rounding band in `_edge_solve` and (c) the X input out of the unknowns are **rejected**; so are "hold the input fixed" (a reduced factorization), the `−F_r/J_rk` extension for `F_r ≠ 0`, and an opt-in column list (kept only as the pre-ruled fallback S4-a′) | — |
| S4-c | Identity: measured, 54/54 start digests bitwise unchanged under the rule; the VCM case moves FAILED → VERIFIED (intended); `COMPILER_SHA256_PIN` and `model_version` cannot move (`numerics/` is outside `COMPILER_MODULES`). The rest is the WO's census and gates | W3-S4-WO |
| S4-d | No ADR amendment. The normative text is a K03 §5.3 (e) amendment and one register row, for the W3 card batch; §17.4 item 4 and Q-R5-2 are closed here | W3-S4-WO |

### 22.1 Measured

| What | Number | Source |
| --- | --- | --- |
| The failing path | `numerics/newton.py` `_line_search` → `_rejection` (`status != "ok"` → `invalid_trial`), not `anderson.py` (its `_search` is the twin, not on this path); 21 trials, `step_halvings_max + 1` | code read; WO6b trace |
| The spec row's shape | `<S>#spec` is `target − <S>~p` (`units_v2/compile.py` docstring): one nonzero entry, `J = 1.0`, in column `<S>~x[X]`; at the start `F = 0.0` exactly (C3: the X input starts at the spec's value) | code read; WO6b P1 |
| β\* at the four points | beta_11 1.0, beta_12 0.0, beta_14 1.0, beta_15 0.0 (§17.1 `pf`; WO6b's messages "edge 1.0", "edge 0.0") | §17.1 |
| The LU's entries on closed singleton rows, VCM iteration 0 (scratch counter) | 41 such rows, 7 nonzero entries: beta_11 −1.543940671868855e-16, beta_12 −7.802565477547003e-19, beta_14 3.857520550453737e-17, T_7 2.713908812560754e-17 K, T_8 −1.2292062179324282e-16 K, T_9 −1.5860931534915357e-17 K, `S12~P` (row `T-100.sep_p_bot`) 4.7730882230700156e-12 Pa. Of these, beta_11's changes the trials at α = 1 and 0.5 (1 − 1.54e-16 and 1 − 0.77e-16 round to 0.9999999999999999, WO6b's message) and beta_12's every trial (0 + α d ≠ 0); the others are below half an ulp of their component | `w3-s4-probe`, pin log |
| Iteration 1 | 43 rows, 4 nonzero entries, all ≤ 3.2e-25 in magnitude (beta_11 −1.85e-31, beta_12 7.96e-32, beta_14 −2.53e-30, `S12~P` −3.16e-25) | same |
| **The falsifier: the VCM probe with (e)** | `SUMMARY q7_probe P1 PASS P2 PASS P3 PASS P4 met \| CONVERGED VERIFIED, attempts 1, iterations [2], wall 24.8 s \| Q7 closed: EO suffices, D-S2 stands, WO6 continues`; walls solve 14.3 s, certify 3.6 s; n_EDC at 7, 15, 16 = 134.39773925925928 each (reference 134.39773925925926, worst abs 2.842170943040401e-14); no failing check; at beta_12 (C_active 2) every row passes, `saturation` −1.22e-15 against 1e-8 | `w3-s4-probe`, `<scratch>/q7-s4.json` |
| Without (e) (WO6b, de043117) | LINE_SEARCH_FAILED, 0 iterations, 21 `invalid_trial` | WO6b |
| Identity, start digests (54 admitted cases; x0, x, status, refusals) | **54/54 bitwise equal** between the scratch patch and the unpatched a9708a3f (`sd-patched.json` vs `sd-base.json`). The rule fired in that run on 2 of 21 Newton iterations, 5 entries, all on feed-amount spec rows `n_F1_<c>#spec` (`F1@mixed~n[CH3OH]` −1.1317725574150785e-18, `[H2O]` 4.96e-20, `[C2H5OH]`), none of which changed a trial point | `w3-s4-sd-*` |
| Cost | 76 µs per call (n = 136, nnz 1626, one CSR pass and two `bincount`s) against about 7 s per VCM Newton iteration | timeit, offline |

### 22.2 Ruling S4-a: K03 §5.3 (e), pinned components

1. *The rule.* After the scaled step is solved and unscaled, and **before** `_bound_aware_step`: for every row `r`
   whose row of `J` (the unscaled matrix the core assembled, duplicate entries summed) has exactly one nonzero entry
   `J_rk`, with `F_r(x) == 0.0` bitwise, if `d_k != 0.0` then `d_k := +0.0` and the scaled step's entry `k := +0.0`.
   Every comparison is exact.
2. *Why it is the exact step.* The factorization just succeeded, so `J` is nonsingular (R-064's premise), and row `r`
   of `J d = −F` reads `J_rk d_k = −F_r = 0`. No other row enters: `d_k = 0` exactly, whatever the rest of `J`. The rule
   discards only the factorization's rounding, as R-064 does on `Z*` and R-1085 on an exact `+0.0` target.
3. *What it guarantees.* A component that starts an attempt on a closed singleton row stays bitwise at its value at
   every trial and every iterate of that attempt: `x_k + α·(+0.0) = x_k`, `normalize_zero` keeps it, the §15.4 trial
   map moves only `specific_enthalpy` carriers, the terminal refinement (ADR 0018) takes its extra step through the
   same loop, and `F_r` stays `0.0` because `x_k` does. So §17.4 item 4's "β is pinned by the specification row" holds
   at every evaluate of a Newton attempt, not only at a converged one; Q-R5-2's property becomes a property of the
   core instead of an accident of one LU.
4. *Interaction with §5.3.* α_max, the landing set, the release (R-064, R-782), (c) and (d) all read the pinned
   direction; a pinned `k` has `d_k = 0`, so it is never a crossing, a landing or a target candidate. `solve_newton`'s
   `targeted` test compares against the pinned direction, so (c)'s record logic is unchanged. A pinned component on
   a bound is also in `Z*` when `Z*` applies; both give `+0.0`.
5. *Where it lives.* `numerics/newton.py`, one helper `_pinned_components(direction, residual, jacobian) ->
   tuple[int, ...]` (the indices to zero, ascending) called in `solve_newton`'s loop. The core stays ignorant of
   thermodynamics: the criterion is the matrix's and the residual's bits. `material/model.py` is not touched:
   `_edge_solve` keeps its bitwise test and its `SetChangedError`, which stays the typed refusal for any path that
   moves β (§22.6 Q-S4-1).
6. *Generalization.* It applies to every closed singleton row of every problem the core solves: the v2 compiler's
   `<S>#spec` rows (`{variable}` and `{derived}` targets alike), unit rows of the same shape (`T-100.sep_p_bot`
   measured), the legacy problems' spec rows. This is the generalization the brief asks about, and it is wanted: the
   discarded entries are rounding wherever they occur.

### 22.3 K03 §5.3 (e), text for the W3 card batch (the WO writes it into K03 §5.3 as Proposed; not written here)

> *Amended 2026-12-19 (Proposed; design lane, W3 rulings §22; register R-<next>; W3 card batch).* **(e) Pinned
> components (R-<next>).** After the step is solved and unscaled, and before α_max is computed, every component `k`
> for which some row `r` has exactly one nonzero Jacobian entry, `J_rk` (the unscaled `J`, duplicate entries summed),
> and `F_r(x) == 0.0` bitwise, takes `d_k := +0.0` when `d_k ≠ 0.0`, and the step record's entry `+0.0` with it.
> `J` is nonsingular (its factorization just succeeded), so row `r` alone fixes the exact Newton step on `k` at zero;
> only the factorization's rounding is discarded, as R-064 discards it on `Z*`. No tolerance: a row with `F_r ≠ 0.0`
> or a second nonzero entry is untouched. α_max, the landing, the release, (c) and (d) read the direction so taken. A
> component that opens an attempt on such a row therefore stays bitwise at its value at every trial and iterate of
> the attempt unless the problem's `trial_map` moves it.

### 22.4 Alternatives rejected

- **(b) A rounding band in `_edge_solve`, evaluated at the edge.** The point would be evaluated at a β other than
  x's: inside the band the residual is flat in β while the Jacobian carries the one-sided β column (§17.4 item 3),
  so `J` is not the derivative of `F` there (CLAUDE.md: the same function at the same state). It is a tolerance
  where an exact criterion exists (R-1085's rejected (iv)), Q-R5-2's default forbids it ("never a clamp or a looser
  tolerance"), the band's width has no derivation (1 ulp at β\* = 1 is not 1 ulp at β\* = 0, where 7.8e-19 arrived),
  a replay would have to reproduce the band, and it moves `COMPILER_SHA256_PIN` (`material/model.py` is a compiler
  module).
- **(c) The X input out of the unknowns.** It changes variable ids, row ids and the problem's shape for every case
  with a derived β spec (the separator's coverage case among them), so its digests and replay bundles move; it
  rewrites sheet C3 and the specification check's `x[<S>~x[X]] − r/J` reading (ADR 0065 D3, D4, Amendment 6): an
  ADR-level change for a defect that is rounding.
- **Hold the input fixed inside the factorization** (eliminate the pinned rows and columns before the solve). The
  same step in exact arithmetic, but a different matrix: the LU, its record (`nnz_l`, `nnz_u`, the U diagonal) and the
  other components' rounding move in every case with a spec row, whether or not the rule would have fired.
- **`d_k := −F_r/J_rk` for `F_r ≠ 0.0`.** Also exact, but not needed (every derived X input starts on its spec, C3)
  and its footprint is unmeasured: it would change trajectories wherever a variable spec opens off its target.
- **An opt-in list of exact columns on `Problem`.** A new field and a v2 wiring for a rule that is exact everywhere and
  measured neutral on 54 cases. Kept as the fallback S4-a′ (§22.5) only.

### 22.5 Identity (S4-c)

- *Cannot move:* `COMPILER_SHA256_PIN` (4c026e7a…), `model_version`, `registry_sha256`, every table digest: no file in
  `COMPILER_MODULES` or the registry is touched. No frozen interface (`docs/interfaces-frozen.md`) and no trace or
  manifest schema changes; `Problem` gains no field.
- *Moves by design:* the VCM case (W3 registration §8), FAILED → VERIFIED. It pins nothing yet (WO6b recorded the run
  `failed`).
- *May move, and where:* a run's bits change only where an entry the rule zeroes would have changed a trial point
  (`x_k + α d_k ≠ x_k`) or was the maximum of the step record (`step_inf_scaled`). Measured: neither happened in the 54
  start digests (§22.1). Everything else is W3-S4-WO's gates and census (W3S4.A4 to A9).
- *Pre-ruled fallback S4-a′:* if a gate shows a moved pinned number, digest or outcome that the census attributes to
  the rule, the engineer restricts (e) to the components the problem lists in a new `Problem.exact_columns:
  frozenset[str] = frozenset()` (empty: today's path, bit for bit), the v2 compiled problem listing its derived
  `vapor_fraction` X inputs, reruns the gates and logs the moved item, its cause and the switch as a DECISION. That
  is not a STOP. A move that persists under S4-a′ is a STOP to the design lane.
- *ADR (S4-d):* none. The normative text is §22.3 (K03 §5.3, as R-1085 and R-1086 were) and one register row, for the
  W3 card batch beside §17.5's, §19.5's, §20.6's and §21.6's. Erratum here: §17.4 item 4's last sentence reads "β is
  pinned by the specification row, and K03 §5.3 (e) keeps it at β_b bitwise at every trial and iterate of a Newton
  attempt that opens there, so a run reaches only β_b". Q-R5-2 is answered: no, not in a 16-stream LU (WO6b); the
  remedy is (e), not a clamp. No ADR text carries §17.4 item 4 (searched `docs/adr/`).

### 22.6 Q-S2-2

The default stands; no variant is needed for W3. This case has no C_active > 1 dew edge (stream 7 is T-specified).
With (e) it certifies a C_active = 2 bubble edge inside a flowsheet (beta_12, every row `pass`) and two C_active = 1
dew edges (beta_11, beta_14), so S1-a's incipient rows at both signs `s = ±1` are exercised in the flowsheet; what
stays untested in one is the extra-slot character test at β\* = 1 with C_active > 1, for which §17.1's stream-7 unit
check (A1) stands. Q-S2-2 stays open with its default.

### 22.7 Work order W3-S4-WO

On `wp/W3` at a9708a3f or later. Opus (Newton core). One code commit "W3-S4-WO: K03 §5.3 (e) pinned components", one
docs commit (K03 §5.3 (e) as Proposed from §22.3 verbatim, the register row R-<next>, the log), then the probe rerun.
`reviewer` with W3's pass. Run as the brief's environment; long runs through `run.sh`.

| Id | Scope, files | Acceptance | Order |
| --- | --- | --- | --- |
| step 1 | `src/openflowsheet/numerics/newton.py`: `_pinned_components` and its call in `solve_newton` between `unscale_state` and `_bound_aware_step` (zeroing `newton_direction` and `step_scaled` entries on copies); docstring citing K03 §5.3 (e). `tests/test_k03_pinned_step.py` (new) | A1, A8, A10, A11 | first |
| step 2 | `docs/derivations/K03-solver-spec.md` §5.3 (e) (Proposed), `docs/decision-register.md` (R-<next>, Proposed), `docs/W3_DECISIONS.md` | A12 | after step 1 |
| step 3 | gates and census, then the Q7 probe rerun (`scripts/w3/q7_probe.py` unchanged) | A2 to A7, A9 | last |

**States and why each is in the list.** The synthetic problem (A1) because it isolates the core from thermodynamics
and makes the LU's rounding a controlled input: β\* = 0.0 with δ = −7.802565477547003e-19 (beta_12's measured entry:
any nonzero moves a zero) and β\* = 1.0 with δ = −1.543940671868855e-16 (beta_11's: above half an ulp below 1.0), and
δ = +1.0e-18 at β\* = 1.0 *because* it does not change the trial point, so the rule's firing and a trial's change are
told apart. The VCM case (A2, A3) because it is the case that failed. The 54 admitted coverage cases, F0 and the
suites (A4 to A7) because they are every existing trajectory the generic rule can reach.

| Id | Assertion | Tolerance and why | Why it cannot pass by accident |
| --- | --- | --- | --- |
| W3S4.A1 | `tests/test_k03_pinned_step.py`, a 3-variable `Problem` (rows `x0 − c`; two coupled rows with a unique root), whose evaluator returns a non-ok status for any `x0 != c` bitwise (`_edge_solve`'s contract), x0's state scale 1.0 (scaled and unscaled entries agree), `solve_linear` monkeypatched to add δ to entry 0 of the step: (i) with (e), for (c, δ) ∈ {(0.0, −7.802565477547003e-19), (1.0, −1.543940671868855e-16), (1.0, +1.0e-18)}: `CONVERGED`, every evaluated `x0` bitwise `c` (count ≥ 2), every `trial`/`step_accepted` event's `step_inf_scaled` equal to the run without δ, and the helper names index 0 at the first iteration; (ii) the helper patched to return `()`: for the first two (c, δ), `LINE_SEARCH_FAILED` with `step_halvings_max + 1` `invalid_trial` events (WO6b's failure); for (1.0, +1.0e-18) `CONVERGED` (the trial point is unchanged: the firing and a trial's change are distinct); (iii) `_pinned_components` direct: `F_r = 5e-324` → not named; a second nonzero `1e-300` in row `r` → not named; an explicit stored `0.0` in row `r` → named; duplicates `+a`, `−a` at another column → named; `d_k = −0.0` → not named; `J_rk = 2.5` → named | exact (bits, counts) | (i) fails without the rule (ii is the proof), (iii)'s controls fail a tolerance, a missing `sum_duplicates`, a `!= 0` on stored entries replaced by a structural count, a sign test |
| W3S4.A2 | The Q7 probe at the WO's head: `SUMMARY q7_probe P1 PASS P2 PASS P3 PASS P4 met \| CONVERGED VERIFIED, attempts 1, iterations [2]`, no failing check, n_EDC at 7, 15, 16 within P3's registered tolerance of 134.39773925925926 (§6) | P1 to P4 as the registration's §6 judges them (the probe's code, unchanged) | today: P2, P3 FAIL (WO6b). The scratch run's values (134.39773925925928 at all three, worst 2.842170943040401e-14, iterations [2]) are a regression expectation only: a bitwise difference is reported with its cause, not judged |
| W3S4.A3 | In the probe's solve, every evaluation's `beta_11~x[vapor_fraction]`, `beta_14~…` equal 1.0 and `beta_12~…`, `beta_15~…` equal `+0.0`, bitwise (a wrapper on the problem's residual, in the probe's log only; count reported, misses 0) | exact | Q-R5-2's property, now required; one rounding entry through makes a miss |
| W3S4.A4 | `scripts/w3/start_digests.py`: 54 cases, each of the 4 fields equal to a base run at a9708a3f (detached worktree) | bitwise | measured 54/54 with the scratch patch; a trial-changing firing moves `x` |
| W3S4.A5 | F0 `scripts/corpus_identity.py --check` PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 | exact | F0 pins replay and result bytes |
| W3S4.A6 | `scripts/coverage_matrix.py --check` clean: 156 triples, 54 admitted, 54 VERIFIED, classes 54/5/19/52/26 | exact | an outcome change shows |
| W3S4.A7 | Suites at a9708a3f's counts, plus A1's tests: tests/f5 689 passed, 1 skipped, 13 xfailed; tests/f6 + tests/w3 + f1 identity/legacy/registry_core 1043 passed, 2 xfailed; tests/x09 + tests/x08 160 passed; surface (t07, t08_w2, m07a_surface_chain) 2555 passed, 28 skipped; every Newton test (files naming `solve_newton`, `_bound_aware_step` or `BOUND_BLOCKED`) passes | exact counts | pinned trajectories and records |
| W3S4.A8 | `scripts/registry_builtin.py --check` clean (97); `COMPILER_SHA256_PIN` unchanged (4c026e7a51e12134ae3d4c4592a0e93416e16e32ae8ad1d7c66edfdf465b654b); `tests/test_f1_builtin_identity.py` passes; whole-tree `ruff check`, `ruff format --check` clean | exact | a stray edit to a compiler module moves the pin |
| W3S4.A9 | Census (a temporary counter, removed before the commit, as X08-CID-2 item (6)): over A4 to A7, per suite, the iterations where (e) fired, the entries, and how many changed a trial point; logged in `docs/W3_DECISIONS.md`. A trial-changing firing outside the VCM case, with every gate green, is reported, not a failure; a gate miss it explains invokes S4-a′ (§22.5) | counts | makes "changes no converged number" a measurement |
| W3S4.A10 | Cost: time inside `_pinned_components` over the probe's solve ≤ 1 % of the solve wall | 1 %: offline 76 µs per call against about 7 s per iteration (1e-5); the bound leaves two orders for a larger problem | a quadratic implementation (a Python loop over rows) shows on a larger case first; reported, not tuned |
| W3S4.A11 | `codehealth diff --base main --head HEAD`: summary line; `numerics/newton.py`'s rise only the new helper's, logged as a DECISION if any | as LINE07-CH-1 | — |
| W3S4.A12 | K03 §5.3 (e) is §22.3's text verbatim, marked Proposed; the register row names this section, the falsifier, A2 and A4 | exact text | — |

**Mutations** (once each, reported under the WO, not committed): (i) the helper returns `()`: A1 (i) fails and A2
reverts to WO6b's LINE_SEARCH_FAILED with 21 `invalid_trial`; (ii) `F_r == 0.0` replaced by `abs(F_r) <= 1e-300`: A1
(iii)'s subnormal control fails; (iii) the call moved after `_bound_aware_step`: A1 (i) still passes (report it: the
order is ruled for α_max's sake, §22.2 item 4, and no registered state separates the two).

### 22.8 What this does not establish

- Validation of the VCM numbers: A2's P3 compares against the registration's reference; that comparison is W3
  registration §6's evidence, not this ruling's. One start, one platform (local x86-64, one OpenBLAS kernel); the
  iteration count 2 is not claimed robust.
- That PTC (`numerics/ptc.py`), Anderson or any core other than K03's Newton keeps a pinned input exact: they are
  not amended (Q-S4-1). A trial they take off a βP edge is refused typed (`SetChangedError` → `invalid_trial`), never
  served.
- That the rule is neutral on suites, kernels or platforms beyond the census: §22.1 measures 54 start digests only.
- A C_active > 1 dew edge inside a flowsheet (§22.6).
- Anything about `F_r ≠ 0.0` rows or rows with more than one nonzero entry.

### 22.9 Open questions (each with a default)

| Id | Question | Needs | Default |
| --- | --- | --- | --- |
| Q-S4-1 | Extend (e) to PTC and Anderson? | fact: a registered case whose attempt ladder reaches PTC or Anderson with a βP edge or another exact-valued input | No; their refusal at an edge stays typed. Revisit with that case |
| Q-S4-2 | Extend (e) to `d_k := −F_r/J_rk` when `F_r ≠ 0.0`? | fact: a case whose pinned input opens off its spec, and the census of A9 rerun with the extension | No (§22.4) |
| Q-S4-3 | Which card carries §22.3 and the register row? | user preference (record form) | The W3 amendment card (U-2 (a)) beside §17.5's, §19.5's, §20.6's, §21.6's; W3-S4-WO is built on `wp/W3` before it (reversible: revert the code commit) |

## 23. Open questions closed at their defaults (2026-12-19, card `ofs-line07-w3-accept` A)

Closed at the recorded default by the signed card (batch item 2, `docs/derivations/W3-card-batch.md`): Q-R5-1 (amend
`F6-compiled-v1` in place), Q-R5-2 (x[β] bitwise β\* at each solution, a miss is a STOP to the design lane), Q-F1-1,
Q-F1-2, Q-F1-3, Q-S1-1, Q-S1-5, Q-S2-1, Q-S2-2 (stays open with its default, batch item 6), Q-S2-3, Q-S3-1, Q-S3-2 and
Q-S3-3. Each stays reversible as its row states.

## 24. W3-CI1-S ruling: three outcomes that depend on the BLAS kernel (STOPs E, F2, F3 of W3-CI1)

Design lane (`specifier`), brief `docs/briefs/LINE07-W3-CI1-S.md`, at `wp/W3` 3e103665, on the three STOPs of W3-CI1
(`docs/W3_DECISIONS.md` `## W3-CI1`, rows E, F2, F3; CI run 50457875463). Authorities read, none edited:
`docs/derivations/W3-row5-panel.md` §3 (expected outcome per run) and §6 (R5.A3, R5.A10 and the tolerance floors), §2,
§8 (R1-4) and §15.5 (D4-2) of this document, R-064 (`docs/derivations/K03-solver-spec.md` §5.3), ADR 0065's R1-4
sentence, DECISION W3-CI1-D (F0's reference-platform pattern), and in `docs/LINE07_RULES.md` the pre-1.0 policy and the
user's bit-equality reading. Probes (diagnostics, **not gate evidence**) are in `~/.cache/line07/w3ci1s-probes/`
(`probe_pb.py`, `probe_pb_fix.py`; logs `pb_<core>.log`, `pbfix_<core>.log`, `e_<core>.log`, `hr_<core>.log`), run from
the worktree as `OPENBLAS_CORETYPE=<core> OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
PATH=<main>/.venv/bin:$PATH PYTHONPATH=src:. python <probe>`. This section changes no code and no test; §24.5's work
order does.

**Terms.** *Every host*: every CI leg and every local run. *Reference platform*: `ensemble.machine_class() ==
ensemble.REFERENCE_CLASS` (`ref-x86-64`, as W3-CI1-D). *Kernel sweep*: on `ref-x86-64` with `GITHUB_ACTIONS=true` (off
the reference class, as W3-CI1-D's evidence) and the thread pins above, `OPENBLAS_CORETYPE` each of Haswell (this host's
default), Prescott, Sandybridge, Nehalem. Prescott reproduces the macOS leg's six F2 check ids and its F3 run (W3-CI1).

### 24.1 Summary

| Item | Ruling (one line) | Every host | Reference platform only | Code WO |
| --- | --- | --- | --- | --- |
| E | Test defect: the 1e-15 bound sits below the gap's own rounding floor (measured up to 3.26e-15) | route vs `run_t` within **1e-12** relative | nothing | no |
| F2 | Test defect: a count of rows whose rounding lands in the near band was pinned | UNVERIFIED by conditioning only; every other limitation a passing `residual.` near entry; no count | nothing | no |
| F3 | **Solver defect**: the R1-4 hook reads blockers whose only reason to block is the sign of the factorization's rounding on R-064's released set | R5.A3 and R5.A10 as registered | nothing | yes, W3-CI1-F3 (§24.5) |

### 24.2 Item E: C1 route vs `run_t` (`tests/f6/test_route_derived.py:178`)

**Measured** (largest relative gap over the 18 shared ids; ε = 2.220446e-16):

| Kernel or leg | ids differing | Largest gap | In ε |
| --- | --- | --- | --- |
| Haswell, `ref-x86-64`, W3-WO13's head (W3-WO13-2) | 8 | 6.26e-16 (`flash~Q[duty]`) | 2.8 |
| Haswell, `ref-x86-64`, 3e103665 | 9 | 8.885e-16 (`V@mixed~n[H]`) | 4.0 |
| Nehalem | 9 | 1.418e-15 (`V@mixed~n[HO]`) | 6.4 |
| SkylakeX (CI ubuntu-latest, default-install) | - | 1.843e-15 (`V@mixed~n[HO]`) | 8.3 |
| Sandybridge, Prescott | 11, 10 | 3.261e-15 (`V@mixed~n[HO]`) | 14.7 |

**Ruling.** The two runs solve one problem from two starts (the route from `_start`; `run_t` with its inlet ĥ pinned at
the closed form and the outlets from 0). Each ends at the rounding floor of the same root, and the last correction of
each is rounded differently, so the gap is a few ε whose count follows the factorization's operation order: it moved
2.8 -> 4.0 ε on this host between two commits, and to 14.7 ε with another kernel. The 1e-15 bound came from one
measurement with a 1.6x margin. No solver defect; a test defect.

C1 against `run_t` is there to show that the route's FLS-1 is the hand-assembled FLS-1 (same feed, same T target and
stream, same pressure) at the same root (W3-WO13-2). Bit-level identity of the route is the other C1 test's job
(`test_c1_fls_1_t_through_the_route_is_the_hand_assembly`: route = hand assembly from the route's start, 0 of 18 ids
differ, on every host, green on every CI leg); it stays as it is.

**Assertion E-1 (every host).** Both runs `CONVERGED`; every id of the hand problem is shared; the largest relative gap
≤ **1e-12**. *Floor*: 3.26e-15 worst over five kernels, a margin of 307x above it; a
BLAS kernel moves the iterates by rounding only, so it cannot move the gap by decades. *Smallest error worth catching*:
each defect C1 targets moves some shared value by ≥ 6e-8 relative (a wrong derived target or stream: ≥ 1e-3 in T; the
feed's ĥ off its closed form by a reference-state or unit error: ≥ 1e-6; a gas constant from another CODATA set: 3e-7;
a single-precision path: ~6e-8), so the bound sits ≥ 6e4 below. *Caveat*: the policy's row tolerances (`molar_flow`
1e-9 mol/s absolute on amounts of order 1 mol/s; `heat_rate` 1e-6 W on |Q| = 23237.85 W) would let a converged run stop
above the floor; 1e-12 holds because both runs reach the floor, as every measured run does. A gap above 1e-12 on any host
is therefore reported (both runs' attempts, iterations and final residual norms, in the decisions log) and this section
amended; the bound is never widened in the test alone.

**Reference platform: nothing extra.** A 1e-15 or ulp-count pin there would be a regression fixture of operation
order that a harmless commit already moved (6.26e-16 -> 8.88e-16); under the user's bit-equality reading and the
pre-1.0 policy it adds nothing the bitwise hand-assembly test does not.

**Rejected.** 16 ε = 3.55e-15 on every host (1.09x over the measured worst); 1e-15 judged only on `ref-x86-64` (1.13x
there, and moved by commits); per-kernel expected gaps (no reference host for the CI legs, as W3-CI1-D).

### 24.3 Item F2: HR φ 0.001 near flags (`tests/w3/test_row5_hr.py::test_d4_2_phi_0001_is_unverified_by_conditioning_only`)

**Measured** (near entries `check: value`, threshold 1e-6 except `route_vapor_*` 1e-9; q = 2^-23 = 1.1920929e-07):

| Kernel or leg | Near entries | Count | Worst \|value\|/threshold |
| --- | --- | --- | --- |
| Haswell (`ref-x86-64`) | M.mix_energy −1q; D.fls_h_vapor 3.212e-7; D.fls_h_liquid −6q; D.route_vapor_3 1.749e-10; t_drum#xform +5q | 5 | 0.715 |
| Prescott | M.mix_energy +2q; D.fls_energy −2q; D.fls_h_vapor 3.343e-7; D.fls_h_liquid −7q; D.route_vapor_3 1.821e-10; t_drum#xform −5q | 6 | **0.834** |
| Sandybridge | M.mix_energy −1q; D.fls_energy +1q; D.fls_h_vapor 3.931e-7; D.fls_h_liquid +1q; D.route_vapor_3 2.142e-10; D.route_vapor_4 1.106e-10; t_drum#xform −3q | 7 | 0.393 |
| macOS leg (W3-CI1) | M.mix_energy −1q; D.fls_energy −1q; D.fls_h_vapor 3.48e-7; D.fls_h_liquid 4.77e-7; D.route_vapor_3 1.90e-10; t_drum#xform −1q | 6 | 0.477 |

rcond_1 3.7648297031261877e-10, ...358114e-10, ...27241e-10 on the three local kernels (11 digits agree; 4.5e-5
relative from the pinned 3.765e-10); verdict UNVERIFIED with one `ILL_CONDITIONED` everywhere.

**Ruling.** The near flag (ADR 0007 D2.4: a passing check within 10x of its threshold) is honest at every one of these
rows: at φ 0.001's converged state (rcond_1 3.76e-10; recycle (1 − φ)/φ·L_F ≈ 4.07e4 mol/s) the energy-form rows'
rounding is an integer number of quanta q (1 to 7, inferred: the ulp of terms of order 5e8 to 1e9) and the threshold is
8.39 q. Which rows land in [τ/10, τ] is rounding; the count is not a property of the case. No solver or verifier
defect; a test defect.

The test is for review S2's "only": nothing but conditioning makes the verdict UNVERIFIED. **Assertions (every host)**:
- **F2-1** outcome `CONVERGED`, one attempt (unchanged).
- **F2-2** `verification_status == "UNVERIFIED"`, so no check failed and the verdict is not VERIFIED (unchanged).
- **F2-3** the rank limitations' statuses are exactly `["ILL_CONDITIONED"]`; |rcond_1 − 3.765e-10| ≤ 1e-2·3.765e-10
  (unchanged; measured 4.5e-5 relative on three kernels, a 220x margin).
- **F2-4** every other limitation's kind is `near_threshold` (replaces `== ["near_threshold"] * 5`). An empty list
  passes: a host on which no rounding lands in the band is correct, and F2-3 already fails a run whose limitations are
  lost.
- **F2-5** each near entry names a `residual.` check and has `abs(value) <= threshold` (the passing side of the band;
  a near flag on a stability check at this clearly two-phase drum would be a different finding).

The entries stay printed (`-s`). **Reference platform: nothing extra**: the count is not an identity object (no digest,
no replay; same-fingerprint determinism is F0's and the replay tests'), and a pin would move with operation order as
E's gap did. *Finding for the record (Q24-2)*: the worst measured row (Prescott, `D.fls_h_liquid`, 7 q) is 1.2x below
its threshold; a host with 9 q on one such row fails the check and F2-2 then fails. That is correct reporting: it is the
row-tolerance policy at φ 0.001 (absolute 1e-6, relative 0.0, in `F6-compiled-v1`), not a test to relax.

### 24.4 Item F3: PB-B hint ends `BOUND_BLOCKED` on some kernels (R5.A3, R5.A10[PB-B-hint])

**The registration requires the outcome on every host.** W3-row5-panel §3 registers PB-B hint as `verified`, class
**zero flow** ("opened two-phase, the vapour outlet vanishes"); §6 R5.A3 "final state as A2; class zero flow on the
attempt record", class exact, miss -> failure; R5.A10 "at every PB run". No row is qualified by platform, and the case
is registered for the route's recovery from a vanishing phase (§2, §8 R1-4, W3-R1-4 C1). A recovery that depends on
the sign of a factorization's rounding is not the registered behaviour, so the flip is a defect, not a test to narrow.

**Measured cause** (`pb_<core>.log`; attempt 0 ends at iteration 1 with α_max = 0 on every kernel):

| Kernel | `blocked_by` | Hook | Run |
| --- | --- | --- | --- |
| Haswell, Sandybridge, Nehalem | `s10v@mixed~n[HCl]` (x 0.0, d −1.3423746e-3, slot `D#drum` FLUID 0.1201 mol/s) | `vanishing_slot(D#drum, FLUID)` | CONVERGED [1, 2], VERIFIED |
| Prescott (= macOS leg) | `s9@mixed~n[Cl2]`, `s10@mixed~n[Cl2]`, `s10v@mixed~n[HCl]` | `None` | BOUND_BLOCKED [1], FAILED |

The chain: (1) Cl2 is absent (F9's Cl2 is `+0.0`), so `s9@mixed~n[Cl2]` and `s10@mixed~n[Cl2]` sit on their bound at
the opening and at x and are on R-064's released set Z* (exact Newton step zero); the factorization leaves ±1.6e-17
there (W3-R1-4-2 measured +1.592e-17 on Haswell), negative on Prescott (both ids are in its landing set, which at
α_max = 0 needs a raw entry `< 0.0`). (2) HCl's vapour outlet amount blocks on every
kernel, so in `_release_step`'s α_max = 0 branch the Z*-zeroed direction still has α = 0, and R-064's clause ("nothing
is released and the blockers are the original direction's") returns the raw landing set, which on Prescott includes
the two Cl2 ids. (3) `_Run.blocked` (§8 step 1) requires every id of `blocked_by` to map through `phase_amounts` to one
slot; the Cl2 stream amounts map to none, so it returns `None` and the attempt is terminal. (4) `blocked_direction`
already holds `+0.0` on Z* on every kernel (DECISION W3-R1-4-2), so the hook has the kernel-independent answer at hand.

**Ruling: §8 step 1 is amended** (a defect of this document's design, which read R-064's raw blocker list):

> 1. Let B be the ids of `result.blocked_by`, in its order, whose `result.blocked_direction` entry is `< 0.0` (the
>    blockers of the exact direction; an entry on Z* is `+0.0` there). Return `None` if B is empty. Return `None` unless
>    every id in B maps through `phase_amounts` to the same single (P, L) and P's frozen set has at least two slots.

The observation loop at the hook's end (`amount:<P>:<L>`) reads B too. Steps 2 to 4, the restart gate and every other
consumer of `blocked_by` are unchanged. The comparison is exact (no tolerance): every blocker at α_max = 0 has a raw
entry `< 0.0` (`_bound_aware_alpha`), and `blocked_direction` differs from the raw direction only on Z*, so B is
`blocked_by` minus Z*. On a run whose `blocked_by` holds no Z* id, B equals `blocked_by` and the hook is bitwise as
today. Newton's `blocked_by` keeps R-064's clause (legacy consumers untouched; Q24-1). ADR 0065's sentence ("a terminal
`BOUND_BLOCKED` whose blockers are one slot's amounts") is read with *blockers* as the components blocking the exact
direction, on which a Z* component's step is zero (R-064's premise); no ADR text changes. If the reviewer reads the ADR
otherwise, that is a finding for an ADR amendment, not for this work order.

**Measured with the amendment patched in** (`pbfix_<core>.log`): on all four kernels CONVERGED, iterations [1, 2],
attempt 0 cause `vanishing_slot(D#drum, FLUID)`, VERIFIED, class zero flow, no A3 miss, T_drum 279.63960418435903 K
(6.81e-16 from the reference), tm_min 1.198276034009016e-05, Q 0 W, ĥ_10 = ĥ_9 (A10 rel 0.0). Prescott's blockers
reduce to `s10v@mixed~n[HCl]`, as the other kernels'.

**Assertions (every host).** R5.A3 and R5.A10[PB-B-hint] exactly as the test states them today (class `zero_flow`,
VERIFIED, final state as A2 within §6's tolerances, tm_min within 1e-9; |Q| ≤ τ_E, ĥ relative 1e-12). Two new tests,
each a separate PB-B hint run (about 8 s), host-independent because they inject the Prescott blocker set themselves:
- **F3-N1** (*the falsifier*): wrap `phase.contract._Run.blocked` so its first call receives the result with
  `blocked_by` := the union of its own ids and `s9@mixed~n[Cl2]`, `s10@mixed~n[Cl2]`, sorted by variable index (Newton's
  order). Before injecting, assert for each injected id that `x == 0.0`, its lower bound is `0.0` and its
  `blocked_direction` entry `== 0.0` (it is on Z*, so the injection is a released blocker, not a made-up one). Then the
  run passes R5.A3's assertions and attempt 0's cause is `vanishing_slot(D#drum, FLUID)`. At 3e103665's
  `phase/contract.py` this test must fail (BOUND_BLOCKED, FAILED), which proves it exercises the defect.
- **F3-N2** (*the control*): the same injection with the injected ids' `blocked_direction` entries set to −1e-3 on a
  copy (genuine blockers with no slot). The hook returns `None` and the run ends `BOUND_BLOCKED`, one attempt, FAILED,
  class zero flow. A filter by name or by `phase_amounts` instead of by the exact direction fails this test.

**Reference platform: nothing extra.** The attempt structure ([1, 2]) is not registered; A3's class and outcome are.

### 24.5 Work order W3-CI1-F3 (build lane, Opus; one work order with E's and F2's test edits)

| # | File | Change |
| --- | --- | --- |
| 1 | `src/openflowsheet/phase/contract.py` `_Run.blocked` | §24.4's step 1: `position` built first; B as defined; `if not B: return None`; step 1's checks and the observation loop read B. Docstring and the module docstring's *Blocked* paragraph gain: "blockers of the exact direction: an id of `blocked_by` whose `blocked_direction` entry is `+0.0` is on R-064's Z* and is not one (W3 rulings §24.4)". No other src change; `numerics/newton.py` untouched |
| 2 | `tests/w3/test_row5_pb.py` | F3-N1 and F3-N2 (§24.4); A3, A10 unchanged |
| 3 | `tests/f6/test_route_derived.py` | E-1: `assert worst[1] <= 1e-12`, comment citing §24.2 (floor 3.26e-15 over five kernels; a breach is reported, not widened); docstring sentence |
| 4 | `tests/w3/test_row5_hr.py` | F2-4, F2-5 replace the count; the comment "the log has five near flags" becomes "which rows are near is rounding (§24.3)"; docstring |
| 5 | `docs/W3_DECISIONS.md` | entry W3-CI1-F3 with the numbers of AC-1 to AC-4 |

**Acceptance** (each number goes into the decisions log):
- **AC-1** Kernel sweep (all four kernels): E-1, D4-2 (F2-1 to F2-5), R5.A3, R5.A10[PB-B-hint], F3-N1 and F3-N2 pass;
  per kernel record the E gap, the near entries and PB-B hint's outcome, attempts, iterations.
- **AC-2** Falsifier: F3-N1 fails with item 1 reverted (3e103665's `phase/contract.py`, the new tests in place); F3-N2
  passes there.
- **AC-3** Domain, default kernel, reference class: `tests/w3`, `tests/f5`, `tests/x08`, `tests/f6` give the same
  pass/fail/xfail/skip ids as at 3e103665 (base run in its own detached worktree) plus the new tests. Any moved
  id is a **STOP**: a reference-host run has a Z* id among its blockers and §8's domain moved; report the run, its
  `blocked_by` and which ids are on Z*.
- **AC-4** Report only (the fact for Q24-1): `tests/w3`, `tests/f5/test_boundary_diagnostics.py`, `tests/x08` with
  `OPENBLAS_CORETYPE=Prescott GITHUB_ACTIONS=true`; list every failure and whether its record's `blocked_by` holds a Z*
  id. Not fixed in this work order.
- **AC-5** The standing set: surface suites, F0 PASS (no move expected: the hook is v2-only and bitwise unchanged
  without a Z* blocker; a move is a STOP), `tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`,
  `coverage_matrix --check`, whole-tree `ruff check .` and `ruff format --check .`, mypy on the touched src file (no
  new error), `codehealth diff` (no rise without a logged DECISION).

**Size**: small: about 10 src lines and 100 test lines; AC-3 dominates the wall time (about 1.5 h through `run.sh`). Then
wp/W3's CI re-run is the orchestrator's call. The package's single `reviewer` pass covers item 1.

### 24.6 What this does not establish

The kernel sweep is four OpenBLAS cores on one x86-64 host plus the numbers the CI legs recorded; it does not establish
the three outcomes on the windows or arm legs or on any other BLAS until CI runs at the work order's head. E-1's 1e-12
is a floor-with-margin bound, not the solver's contract: the row tolerances permit larger gaps for a run that stops above
the floor (§24.2 caveat). The F3 amendment removes one rounding-dependent discrete path, a released component in the
hook's blockers; it does not establish that PB-B hint or any other v2 run is free of others (α ties, a kernel near a
phase boundary, W3-R1-4-F1's flash at an absent component's 1.6e-17), and it leaves Newton's `blocked_by`, read by
`_Run.observations` and by the legacy `region_problem.py:626` and `region_attempts.py:315`, as kernel-dependent as R-064
makes it (Q24-1). F2's assertions do not establish that φ 0.001's residual checks pass on every host: the measured
margin is 1.2x (Q24-2). The probes are diagnostics on a patched copy in memory; the work order's runs are the evidence.
Nothing here is validation against an independent anchor beyond what the registered tests already compare (A3 and A10
against W3-row5-panel's generated reference, C1 against `run_t`).

### 24.7 Open questions (each with a default)

| Id | Question | Kind | Default | Settled by |
| --- | --- | --- | --- | --- |
| Q24-1 | Should Newton's `blocked_by` drop Z* ids at the source (an R-064 amendment), so that `_Run.observations` and the legacy watched-variable readings stop depending on a rounding sign too? | needs a fact | No change in W3; R-064 stands; revisit in 0.8 with a register entry if the fact shows a registered result flipping | AC-4's list, plus F0 under `OPENBLAS_CORETYPE=Prescott` |
| Q24-2 | φ 0.001's energy-form rows: threshold 1e-6 absolute is 8.39 q, worst measured 7 q. Add a relative component to the row tolerance for large flows? | needs a fact, then the K04 policy question already sent to 0.8 (card `ofs-line07-w3-d4-scope`) | No tolerance change in W3 (panel F7's default: conditioning evidence, never a tolerance change); a FAILED verdict on a CI leg is recorded as this finding | the near entries of every CI leg at the work order's head |
| Q24-3 | Make the kernel sweep a standing check (for example a Prescott run of `tests/w3` before each merge)? | needs the user's preference (CI and wall-clock cost) | No: a work-order acceptance tool only, used when a CI leg disagrees with `ref-x86-64` | the user |
