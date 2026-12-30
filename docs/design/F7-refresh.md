# F7 refresh: ADR 0066 against what 0.7 built, the amendment text, the forced decisions and the work orders

**Status:** design note, 2026-12-22 (LINE07-D08-F7, design lane `architect`), corrected after its independent review
(`docs/reviews/F7-refresh-review.md`) by LINE07-D08-F7-R2; §8 lists the changes. Not an ADR: §2 is the text to put into ADR
0066 before its acceptance card (`docs/briefs/F7-ADR-card.md`). **Code read:** `wp/F6-WO7` at ab7760b0f (F4, F5 and the F6
base are on `main`; the F6 head is not). All `file:line` anchors are at that commit, under `src/openflowsheet/` unless a
path is given. **Reader:** an engineer who has seen neither the brief nor the conversation. ADR 0066 stays the authority for
everything this note does not name.

## 0. Problem, scope, invariants

**Problem.** ADR 0066 (F7: dynamic problems, run kinds, job resume) was written on 2026-11-05, before F4 (property
methods), F5 (phase-attempt contract) and F6 (`units_v2`, `std.*`) existed. 0.8 opens with F7, and TX (the transient
package) builds on it. This note says which premises fell, gives the replacement text, takes the decisions the code now
forces, and orders the work.

**In scope:** the problem layer for dynamics, a step loop written for order 1 to 5 and run at fixed order 1, events,
re-initialisation, ledger, run kinds, `submit_run`, trajectory and checkpoint artifacts, job resume, and the document form of a
drum with a level loop. **Out of scope (TX):** the integrator users run (order and step-size control up to order 5), the
registered dynamic `std.*` units, co-simulation, `forced_replay`, the public `transient` route, dead time. **Out of scope
(X26, by default U-1):** dormancy of an emptied volume, wall and rotor holdups.

**Invariants no work order may break.**

- I1. `G(x, x') = F(x) - M x'`, M a constant 0/1 selection, one row and one column per differential state. Balance rows are
  written inflow minus outflow (ADR 0008 D3.3), so `x'_c = F_r(x)` for each pair (r, c). The dynamic problem is therefore a
  *semi-explicit* DAE: `x_d' = F_D(x)`, `0 = F_A(x)`.
- I2. A steady run takes no new code path: no wrapper, no changed default, no extra evaluation.
- I3. Same inputs, build and platform give the same bits (ADR 0080 D2). A resumed run gives the bytes of the uninterrupted
  run.
- I4. No state point is evaluated for a label or for an empty holdup.
- I5. Time never enters `EvaluationContext`, a unit or a property call.

**Established / assumed.** Established by reading the code: every row of §1. Established by a run: the PI result in §3.3 and
the IDAS result in §5 (`~/.cache/line07/d08f7/`); the boundary table and the event rule of §3.2, the schema and structure checks
of §3.7 (`~/.cache/line07/d08f7b/`, and the review's probes in `d08f7r/`). The first version assumed that a two-phase point
evaluated beyond disappearance returns negative amounts; that is false, it raises (§3.2). *Assumed:* the numbers of §3.7's
example (never solved), the thresholds of Q-4 and Q-8, and that points without a phase-model face behave at an event as the
cubic method does.

## 1. Premises of ADR 0066 against the code

S = the ADR stands. E = edit (§2). D = a new decision (§3).

| # | ADR 0066 premise | What exists | Verdict |
| --- | --- | --- | --- |
| 1 | D1, D4: the integrator uses the frozen `CompiledProblem.residual`/`jacobian` and the map | For a v2-compiled problem that function is only the *declared* rows. The solved function is `V2Problem`'s (`application/v2_compiled_run.py:1055`): label rows, saturated-controller rows and routed rows replace declared rows per opening | **E, D** (§3.1) |
| 2 | "every steady `model_version` unchanged" | True for v1. False for v2-compiled: structure document v2 hashes a `compiler` source over `COMPILER_MODULES` (`compile/structure_v2.py:86`), which lists `compiled.py`, `compile/spec.py`, `material/model.py`, `units_v2/compile.py`, `registry/*`. F7 edits these | **E** (A-1) |
| 3 | D3: `state_rate` is added | Already in `schemas/model-manifest-v2.schema.json:1406` and the `r` field in `material/vid.py`. Not in `RowAccumulation` (`compiled.py:35`) or the metadata schema | S, half built |
| 4 | D3: `holdup_kind` is the 23rd registry kind | 22 kinds are registered; `SEEDED_HOLDUP_KINDS` (`units_v2/manifest.py:93`) stands in for it | S |
| 5 | D4: `HoldupDecl` from the manifest's `control_volumes` | The grammar and validation are built. No unit declares a volume. A state point cannot read a holdup: its amounts are `{port}` or `{rows}`, and `rows` is refused (`units_v2/compile.py:327`) | **D** (§3.1) |
| 6 | D4: a steady unit's `holdup_balance` row is refused `holdup_column_missing` unless `quasi_steady` | The refusal can never fire: every `std.*` row is `algebraic` (`algebraic_row`, `units_v2/types.py:245`). A steady `std.heater` in a dynamic run would be quasi-steady in silence | **E** (A-3) |
| 7 | ADR 0065 D1's dynamic members of `ContributionV2`; per-run mode | Absent (`units_v2/types.py:285`). `mode` is per binding, but `contribute` is called with the literal `"steady"` (`units_v2/compile.py:835`) and any other mode is refused (`:894`) | **E** (A-3) |
| 8 | D5: integer discrete states are F1 `discrete_state` coordinates of the attempt signature | The built coordinates are `phase_set`, `zero_flow_form`, `phase_routing`, `controller_regime`. Their values are sets or strings, the *kernel* decides them, and any other coordinate raises (`phase/contract.py:1055`) | **D** (§3.2) |
| 9 | D6: re-initialisation runs "under the attempt contract, openings as in a steady solve" | The contract opens every point by an unrestricted flash (`phase/contract.py:1035`) and every controller at `tracking` (`:160`). At a located phase event the flash is on the boundary and may return either set; a saturated controller would be reset | **D** (§3.2) |
| 10 | D6: dormancy uses the zero-holdup form of ADR 0065 D7 | Grammar only. Label fields are `h` and `T`; an evacuated rigid vessel also loses its pressure (`V - sum n v = 0` has no solution at N = 0). The valid fixture `tests/f6/fixtures/manifest-v2/valid/drum-holdup-dynamic.json` swaps `u_hold`, a *differential* row | **E** (A-5) |
| 11 | D7: matching on "the declared Jacobian pattern"; tau_ill | `graph/matching.py:158` and `verify/regularity.py:62` (1e-8, `onenormest`) exist. The pattern must be the opening's (`V2Problem.pattern()`), not the metadata's | S, E (A-6) |
| 12 | D2 (b): a PI row is `F = sp - pv`, bitwise the steady row | True of `std.pid`'s tracking row (`std/pid.py`). But `law` is a structural choice, `gain` is `dimensionless` and unused, there is no integral time and no bias, and the saturated rows are swapped by the steady rest-point test | **D** (§3.3) |
| 13 | D5: time inputs go through the parametric twin, no recompile | The twin exists (`compile/casadi_backend.py`), but `V2Problem` compiles with pinned constants (`v2_compiled_run.py:1071`) | **E** (A-4) |
| 14 | D9: E01 programs are one producer of functional programs | Also built since: expression documents (`expressions/compile.py:58`). Expression *uses* are preview into 0.8 | S, E (A-4) |
| 15 | D10: routes `steady-eo`, `steady-legacy`, `steady-coupled`; `job_operation: solve or run`; `optimization` implemented iff OPT is on `main` | OPT is on `main` with its own operation `optimize` (`application/jobs/model.py:30`); a fourth solve path `v2_compiled` exists | **E** (A-7) |
| 16 | D11: Amendment 11 of ADR 0019; closed job operations | Amendment 11 is still unused (the ADR runs to 20). The comment at `jobs/model.py:26` announces `solve_resume`, which D14 replaces | S |
| 17 | D12: artifact kinds, progress members | None of the seven kinds exists; `decision_record` and `exchange_record` (F8) do | S |
| 18 | ADR 0067: `run_kind` and `documents` in the run manifest | Built and optional (`run/manifest_v2.py:117`); `forced_replay` refused `construct_unavailable(forced_replay, TX)` | S |
| 19 | D14: resume is a consumer's (X06's) follow-up | ADR 0078 Q1 (signed card) moved job resume into F7; roadmap 0.8 says so | **D** (§3.4) |
| 20 | D4: `metadata_to_document` is an explicit map; the key is conditional | True (`serialize.py:43`, `:106`); no `asdict` of the metadata exists | S |
| 21 | (silent) scales of holdup columns | `F6_COMPILED_V1` has nominals for eight kinds; `amount`, `energy` and `volume` are not among them, and a missing nominal is refused (`PolicyScalesError`) | **D** (§3.5) |
| 22 | D16: a test-only reference integrator; TX writes the real one | The event, re-initialisation, ledger and checkpoint logic does not depend on the BDF order, so it would be written and verified twice | **D** (§3.6) |
| 23 | "Core frozen at the end of W1", "F0 PASS" as the identity rule | ADR 0080 replaced freezes before 0.9 and gave the re-pin rule | E (A-1) |
| 23b | D5: "one steady revision keeps one `content_hash` across every disturbance study" | True for a steady flowsheet studied in time. A level loop has no steady revision: no volume can be written (no quantity kind), no level can be measured, `std.valve` has only `p_spec` | **E, D** (A-3b, §3.7) |
| 24 | D8 `transfers`, D13 trajectory, D15 ledger | Nothing built. D15 asks for `net_inflow` and `sources` apart, but a compiled row gives only their sum | S, E (A-8) |

## 2. Amendment text (to insert in ADR 0066 as "Amendment 1")

> **Amendment 1 (Proposed 2026-12-22): ADR 0066 on F4, F5, F6 and F8 as built.** Read "0.7" as "0.8" throughout. Design
> note: `docs/design/F7-refresh.md`; its review: `docs/reviews/F7-refresh-review.md`.
>
> **A-1. Identity (header, D4, Migration proof, D17, E-F7-12).** v1 problems: every metadata document, structure document
> v1 and `model_version` is byte-identical, `differential_map` absent. v2-compiled steady problems: the structure document
> v2 is identical except its `compiler` source, whose self-hash covers modules F7 edits, with every state, certificate
> verdict and discrete result equal. A commit that moves a pinned digest (the compiler self-hash, the registry snapshot, the
> served surface) re-takes that pin in the same commit (ADR 0080 D7.12). "Frozen" reads as ADR 0080 has it until the 0.9
> rehearsal.
>
> **A-2. The function an integrator uses (D1, D4, D6).** For a v2-compiled problem, F at an opening is the residual of
> `phase.contract.CompiledProblem` (declared rows with the opening's label, regime and routed rows in place), and the
> Jacobian and pattern are its. Three square operators over that one object, with the same rows, columns and column scales:
> *steady*, the object itself; *held*, each differential row r replaced by `x_c - x*_c`; *step*, each differential row
> replaced by `F_r(x) - (a x_c + psi_r)`. Here `x'_c = a x_c + psi_r` is the integrator's difference formula: `a > 0` is a
> scalar of the step and `psi_r` a fixed linear combination of values of column c that the integrator keeps. This is every
> BDF of order 1 to 5 and every stage of a diagonally implicit one-step method. The steady solve and every
> (re-)initialisation run the attempt contract; the step corrector does not.
>
> **A-3. Holdups in the compiler (D2, D4, ADR 0065 D1, D2).** A dynamic unit is a separate manifest (`variant_of`, `modes:
> ["dynamic"]`) whose holdups are owned variables `~N[..]`, `~A[..]`, `~U`, `~K[..]`, `~r[..]`. Mode is per instance.
> `state_points[].amounts` gains `{holdup: <cv>}`: the volume's `~N` columns in carried order; extensive outputs of such a
> point are contents (J, m3), not flows. `ContributionV2` gains `differential_pairs`, `discrete_states`, `event_functionals`,
> `transfers`, all default `()`. D4's `holdup_column_missing` rule is replaced: the binder takes the dynamic variant of every
> instance that has one, unless the scenario names it in `quasi_steady`; every instance with a material inlet and a material
> outlet that stays steady, named or without a variant, is reported (`quasi_steady_unit(<instance>)`, notice).
>
> **A-3b. Dynamic documents (D5).** A revision is closed under the models it names: every parameter and every signal end in
> it is declared by the named model. A revision may name a dynamic unit directly; the binder then takes it as it is, and a
> steady run of that revision is refused `mode_unsupported(steady, <instance>)` before anything is compiled. A control loop
> that exists only in time (a level loop) is written so. To run a *steady* revision in time, the scenario's `variants` names
> or selects the variant and its new member `variant_parameters: {<instance>: {<name>: <parameter value>}}` gives the
> parameters the variant has and the steady model has not (same value forms as an instance parameter). A missing one is
> `parameter_missing`, an undeclared one or one the steady model already has is `parameter_unknown(<instance>, <name>)`; a
> steady parameter the variant lacks is reported `variant_parameter_unused(<instance>, <name>)` (notice). Quantity kinds
> added: `volume` (m3), `time` (s), `amount` (mol), `energy` (J). The kind of a rate state is rendered `integral(<kind>)`; it
> is not a quantity kind. Note §3.7 has the units, the rows and a complete example.
>
> **A-4. Discrete coordinates, events, time inputs, start (D5, D9).** Two classes of coordinate. *Assigned* states (a mode, a
> valve, a recipe segment) are integers changed only by event actions; they are the F1 coordinate `discrete_state`, adjacency
> declared by the owner. *Implied* coordinates are F5's and F6's (`phase_set`, `zero_flow_form`, `phase_routing`,
> `controller_regime`): the contract decides them at an opening, and between openings each is held and watched by a
> *generated event* `implied:<coordinate>:<subject>`, assignment `{from, to}` in the coordinate's rendering. Both classes
> are R0. An event with an empty action list is *record-only*: it is located and recorded, and neither ends the step nor
> restarts the integrator. An event function is an expression document or a built-in program. A dynamic problem is evaluated
> by the parametric twin; a time input writes the twin's parameter vector. A `piecewise_constant` trajectory has one value
> more than it has times; the first value holds from t0. Every breakpoint lies strictly inside (t0, t_end)
> (`time_input_at_start(<target>)` otherwise), so `steady_at_t0` is the steady state at the first values. The initial
> condition `specified` gains `fills: [{instance, cv, T, P, composition}]`: the contents are the unrestricted flash of that
> composition at (T, P), scaled to fill the volume (at one component a two-phase (T, P) is refused `fill_undetermined`).
>
> **A-5. Dormancy (D6; ADR 0065 D7): moved to X26, its first user** *(the user's to change at the card)*. F7 generates the
> drain event and ends the run at it, `holdup_dormancy_unsupported(<unit>)`, keeping the trajectory. The `empty` action,
> zero-holdup forms, leaving dormancy, wall and rotor holdups (`~K`) and `transfers` are declared in the types and refused
> `construct_unavailable(<construct>, X26)`. E-F7-5 keeps Q1.A11 (b) up to the drain event; Q1.A11 (a), (c) and E-F7-6 are X26's.
>
> **A-6. Index and start (D5, D7).** The matching uses the opening's pattern. `steady_at_t0` whose F has no perfect matching,
> or rcond1 below tau_idx, is refused `initial_state_undetermined(<columns>)` (a level nobody controls), never regularised.
>
> **A-7. Run kinds (D10, D11).** `job_operation: "solve" | "optimize" | "run"`. `simulation` routes: `steady-eo`,
> `steady-legacy`, `steady-coupled`, `steady-compiled` (solve path `v2_compiled`). `optimization`: implemented,
> `job_operation: optimize`; `submit_run(optimization)` creates the job `submit_job` creates. `transient` is `declared`, and
> refused, until TX's integrator of order 1 to 5 passes TX's registration.
>
> **A-8. Ledger (D15).** The booked integral of a row obeys the same recurrence as its column. Per holdup column the
> integrator carries two quadratures, `net_inflow` (the signed sum of the volume's connection amounts, for the energy holdup
> of `m h`) and `sources` (the rest of the row). For each, with f its part of the row, `q_new = (f(x_new) - psi^q) / a`,
> where `psi^q` combines the past values of q with the column's own weights. The accepted holdup is taken from its own row,
> `x_c := (F_r(x_new) - psi_r) / a`. The two integrals then add up to the change of the column to roundoff, at every order
> and at every corrector tolerance. At order 1 the booking is `h F_r(x_new)`; at higher order that expression is wrong.
>
> **A-9. Checkpoints and resume (D14; ADR 0078 Q1).** Note §3.4: a checkpoint holds canonical inputs, never caches; the
> running job re-opens at each checkpoint, so a resumed run and an uninterrupted one agree bitwise. A checkpoint closes its
> trajectory chunk. F7 builds resume for `transient` (internal until TX) and `optimization`. `resume_from` on `simulation`
> is refused `checkpoint_unsupported(simulation)`.
>
> **A-10. The step loop (D13, D16).** The test-only integrator is replaced by `src/openflowsheet/dynamic/stepper.py`: events,
> ledger, checkpoints and records written for order 1 to 5, run at order 1 (integrator id `bdf.fixed1`), not reachable from
> any public route. It is a harness, not the 0.8 integrator. Event location: an event ends a step, and the step that ends at
> it is solved again at the trial length (note §3.2); D16's "linear interpolant" is withdrawn. A function that is zero, within
> its band, at an opening: `docs/derivations/F7-rulings.md` R2; its event is where it leaves the band. Two clauses of Q1.R10 and
> Q1.A13 (e) are amended with the texts of that document's section 4. A trajectory row has the
> fields `t, order, x` (`xdot` optional); `order` is 0 for an initial or re-initialised state.
>
> **A-11. PI controllers (D2 (b)).** `docs/derivations/F7-rulings.md` R1. §9.6 of the target architecture ("integration
> frozen while saturated") is replaced by back-calculation with tracking time tau_t, default tau_i; Q5.R9 is
> amended with the texts of its section 4.
>
> **A-12. New codes:** `quasi_steady_unit`, `variant_parameter_unused` (notices), `parameter_unknown`, `time_input_at_start`,
> `fill_undetermined`, `initial_state_undetermined`, `event_location_failed`, `outlet_flow_reversal`,
> `checkpoint_unsupported`, `holdup_kind_builtin_only`. Withdrawn: `holdup_column_missing`.
>
> **A-13. Work orders** are those of note §4.

## 3. Decisions the code forces

### 3.1 Where a holdup's state lives

| Option | Verdict |
| --- | --- |
| **A. Owned variables of a separate dynamic unit, in the one compiled problem** | **Chosen** |
| B. The steady unit unchanged; holdups in an integrator-side vector, `M(x) = d(holdup)/dx` over stream variables | Rejected: conserves only to truncation error, thermodynamics enters M (ADR 0008 U-H.4) |
| C. The compiler adds holdup columns to every balance row of a steady unit | Rejected: which state the contents have (well mixed, two outlets, a wall) is unit knowledge. The closure rows cannot be generated, and `std.*` rows do not even say which are balances (row 6) |

**What the compiler must do** (rigid vessel V, one substream, well mixed; the pattern for all material volumes):

| Row | Residual | Accumulation | Pairs with |
| --- | --- | --- | --- |
| `n_hold[i]` | `sum_in n_i - sum_out n_i` | `holdup_balance`, kind `amount` | `U#cv~N[i]` |
| `u_hold` | `sum_in H - sum_out H + Q + W` | `holdup_balance`, kind `internal_energy` | `U#cv~U` |
| `energy_state` | `U - sum_p n_p h_p + P V` | `algebraic` | |
| `volume_state` | `V - sum_p n_p v_p` | `algebraic` | |

`n_p`, `h_p`, `v_p` come from the PH point `cv` with `amounts: {holdup: cv}` and inputs `x[h]`, `x[p]` (owned `x`
variables), read `amount_weighted` only, so no row divides by an amount. `V` is a parameter. `U = H - PV` uses the
revision's enthalpy convention, so no second datum exists. The mode loop, the declaration check, raw-read recording and the
zero-flow labels are reused. This table closes one well-mixed volume; the outlets of a separating drum are in §3.7. `v_p` by
slot, with its derivatives, is a new member of `PointEvaluation` beside `phase_amounts` and `phase_enthalpies` (WO4).

**The map** is built from the contributions in `equation_ids` order, stored in the metadata and in the structure document,
and validated as D4 says. The type `DifferentialPair` lives in `compiled.py` (the metadata may not import `dynamic/`).

**What it can break.** (i) `compile_units` is the most-edited module of F6 (1053 lines): the dynamic branch goes in a new
`units_v2/holdups.py`. (ii) `_lower_bounds` covers connection amounts only; `~N` columns get bound 0 too. (iii) A point's
acceptance scales assume flows (§3.5).
**Steady bit-identity:** the new contribution members are `()`, the new amounts source is unused, and the map is `None`,
not empty. Proof: A-1's comparison on the compiled corpus cases.

### 3.2 The phase-attempt contract and the time step

An active-set change inside a solve is an iteration artefact. A phase change in time is a physical event with an instant.

| Option | Verdict |
| --- | --- |
| **A. One signature per step; a change of any implied coordinate is a located event; the contract runs only at (re-)initialisations** | **Chosen.** R0 event order, a smooth F inside a step (so orders above 1 are valid), no restart loop per step |
| B. Each step is solved by the contract, which may change the set inside the step | Rejected as the rule: simple and conservative, but no event instant, a step solution that jumps with the set (outlets switch at `phase_routing`), and history across a kink |
| C. Smoothed switching | Rejected: changes the model and removes the certificate's meaning |

**What a point does at a boundary** (measured on `cubic.pr-v1`, C = 3, 5 and C = 1, and on `std.flash`; review M1 and the
prototype):

| Situation | Result |
| --- | --- |
| Two-phase set, evaluated past the disappearance of a phase | raises `SetChangedError` below a phase fraction of 1e-12 (`TAU_BETA`); never a negative amount |
| One-phase set, evaluated past the appearance of a phase | C > 1: evaluates (a metastable state); the tracked indicator iota is defined and changes sign. C = 1 with a face: evaluates, but no trial phase is tracked, so the stability test's yes/no answer is bisected. A method that answers stable states only: refuses, and "the step can be solved" is bisected |
| A claim with the new phase at amount 0 or fraction 1e-14 | refused, or accepted and then refused at every other input |
| A claim with the new phase at fraction 1e-12 to 1e-6, solved at t* itself | fails: its exact amount there is 0 and the unknowns are ln n |
| The same claim, solved at the end of the next step | works, 2 Newton iterations, from a step of 1e-9 s on |
| A claim of the bulk alone after a phase left | works, 0 iterations; no tracked trial phase, so no iota |

**Anchor.** A point is evaluated by a solve that starts from its opening. In a long segment the state drifts away from it,
and the solve then fails with no phase boundary near: in the prototype trials were refused while 0.17 of the 11.5 mol of
liquid was still there, so the locator never reached the boundary. So every accepted step makes its solution the point's
opening, by a claim (no flash, no Newton step), and the tracked trial phases are kept: new method
`MaterialModel.anchor(point, inputs)`. The anchor moves only at accepted steps, so residual and Jacobian inside a step are
one function. A resumed run is unaffected: a checkpoint re-opens every point.

**Inside a step** the corrector evaluates the step operator at the held opening. The contract's screen is off. An *iterate* that a method
refuses (not a removed slot) is halved towards the last one that evaluated, at most 8 times (**not built**, R-1270: more than three times the property evaluations): near a boundary an iterate can pass it although
the solution does not (`F7-rulings-R3.md` section 6).

**After the corrector converges**, evaluate the watch functions at the new state. One that is past its band (`F7-rulings.md` R2: g < -delta)
and did not begin the step so means that the step holds an event.

| Coordinate | Function g (admissible: g >= 0) | Location |
| --- | --- | --- |
| `phase_set`, slot appears | the tracked indicator iota_p (F5) | two-sided |
| `phase_set`, slot leaves | the slot's total amount | one-sided |
| `phase_set`, slot `indicator_untracked` | the stability test's yes/no answer at the accepted state | bisection |
| `phase_routing` | equality of the recomputed and the held assignment | bisection |
| `controller_regime` | §3.3's unclamped output against the limit | two-sided |
| held mass (`empty`, D5) | sum of M_c N_c | one-sided |
| an event program | its value, in its direction | two-sided |

**Location.** Every *trial* solves the step again from the same accepted state and history, at the same order, with a length
c in (0, h). So every watch function is read at a state that satisfies all rows, at every order, and the step that ends at
the event is an ordinary step for the ledger. Nothing is interpolated. (The alternative, interpolated holdups plus an
algebraic solve, costs the same per trial and cannot reach a one-sided event, whose far side has no solution.)

- *Tolerance:* tau_loc = c_loc (|t| + |h|); c_loc = 1e-14 for a function that reads only t and differential columns (Q1.R10,
  Q1.A13), 1e-10 for every other one. tau_ev = 10 times the larger tau_loc of the two events compared.
- *Two-sided:* Illinois between (0, g(0)) and (h, g(h)), a trial kept at least tau_loc/4 from either end; stop when the bracket is
  <= tau_loc; the event is at the *inadmissible* end, so the crossing has happened. For a function that was in its band at the
  opening, the same on g + delta: the event is where it leaves the band. After 12 trials bisection takes over, so a location
  ends within 12 + 34 trials (12 + 47 at c_loc = 1e-14). A refused trial counts as admissible, and the next one is the middle of the bracket.
- *One-sided:* halve from h until a trial is valid. With the two longest valid trials c1 < c0 (the accepted state counts as
  c = 0), hs = c0 - g0 (c0 - c1)/(g0 - g1). If hs > h, there is no event: the trial c0 is an accepted step. Otherwise try
  hs - 0.01 (hs - c0); an invalid trial is replaced once by hs - 0.1 (hs - c0) (R-1210; if that is refused too, c0 is accepted and the anchor moves, R-1191). Stop when g0 is at most 1e-10 of the point's (or the
  volume's) total; the event is at c0.
- *Which one runs:* a function past its band at h, the two-sided one. A corrector refused at h, the one-sided one, for the slot that
  `SetChangedError.removed` names. Refused with no slot named (`DomainError`): bisection on "the step can be solved"; its event
  asks the kernel for the set at the last valid state.
- *Bisection* between the last admissible and the first inadmissible length, to tau_loc (at most 34 solves).
- *Limit (`F7-rulings-R3.md` section 3):* at most 12 + ceil(log2(h / tau_loc)) solves for every function, the full step counted.
- *Reverse flow:* the signed flow of an outlet amount (its value less what `held_back` says its row still asks for, scaled) is located two-sided; the step to it is accepted and the run ends `outlet_flow_reversal` (same file, section 4).
- Cap 60 solves, then `event_location_failed(<event>)`. A record-only event is located the same way; its trial state is
  recorded and the full step stands.

**At the event** (one group, Q1.R10):

1. The step that ends at t* is accepted like any other: rows, ledger, trajectory. Then the actions apply.
2. A group that holds only located appearances of phases keeps the step's end state and goes to 3 (`F7-rulings-R3.md` section 5). Else the *held* operator is solved by `phase.contract.solve` at a **prescribed signature**. New argument `opening:
   Mapping[(coordinate, subject), value] | None = None`; `None` is today's code path, statement for statement. For `phase_set` it
   calls the new `MaterialModel.open_at(point, inputs, signature)`:
   - *slot leaves:* the claim (ADR 0081) of the last evaluation without that slot, its amount added to the largest slot. Tracking
     restarts from the phase that left: its composition and root become its tracked trial phase, with iota 0; the other
     tracked phases are kept. No flash is needed;
   - *slot appears:* the **pre-event** set. Both sets have the same state at t*, and only this one can be solved there.
3. The record at t* carries `{from, to}` with the new set, and a trajectory row of order 0. The history becomes that one row.
4. *Slot appears:* the new set opens as the start of the next step, by a claim with the new phase at a fraction of 1e-9 of the
   total, the indicator's trial composition and root, and the bulk less that amount. If the step is refused because that slot
   is below 1e-12 at its end, the step is made 10 times longer, up to the normal step; if it is still refused there, the
   old set is kept, the function counts as in its band (R2, rule 1), so it fires again in the next step, and each firing counts for the slide guard.
5. Whether the prescribed set is right is decided by the closure's stability test at the end of the first step in the new
   set, never by a claim being accepted: a claim of one phase inside the envelope is accepted. A witness makes the kernel's
   set a further group at t*; a second one ends the run `event_chattering(<event>)`.

`used` and `visited` (cycle detection) belong to one `contract.solve` call, so a set may recur later in a run.

**Slide guard.** Q1.R10's chattering rule sees two firings at one t* only. A mode that slides fires at t*, at t* plus a tiny
step, and so on. Five firings in a row of one (coordinate, subject), each within 3 accepted steps of the one before, end the
run `event_chattering(<event>)`, trajectory kept. A further group at an opening counts as well.

**A new-born watch function.** After a group, functions appear that had no value before it (iota of the slot that left).
Q1.R10 defines only "exactly zero is masked" and "crossed relative to its pre-group value". *Ruled
(SQ-F7-3, `docs/derivations/F7-rulings.md` R2):* a function within its band of zero (|g| <= delta) neither fires nor is masked. If a step
ends with it past the band, the event is where it left the band: never early, and late by the time g needs from 0 to -delta. This is
right for a function that stays past its band once it is past it, to the end of the step; one that comes back and leaves again may be
found at a later exit. Past the band at t*, a state condition makes a further group at t*, and so does a declared crossing that was not
past it before the group; a crossing that has fired, or that began past its band, waits until it has been above the band again.
That memory is part of a checkpoint. R2 also has the band's width, grazing contacts and two events in one step.

**Prototype** (`~/.cache/line07/d08f7b/proto.py`, `study.py`; outside `src/`). An open rigid vessel, `cubic.pr-v1`, 5
components, 100 mol at 450 K and 26 bar; feed 2 mol/s, vapour outlet through a linear valve; duty -14 kW to t = 40 s, then
+10 kW, to t = 80 s. Liquid appears near 11.08 s, grows to 11.5 mol, and leaves near 62.29 s.

| Order, h | appears at (solves) | leaves at (solves) | error of the two instants | ledger closure, amounts and energy | the same with `h F` booking |
| --- | --- | --- | --- | --- | --- |
| 1, 2 s | 11.35218 (6) | 62.15253 (9) | +0.270, -0.135 s | 1.9e-16, 1.0e-16 | 2.0e-16, 2.1e-17 |
| 1, 1 s | 11.22145 (6) | 62.21799 (8) | +0.139, -0.070 s | 1.7e-16, 6.2e-17 | 1.8e-16, 4.1e-17 |
| 1, 0.5 s | 11.15250 (6) | 62.25271 (5) | +0.070, -0.035 s | 3.5e-16, 0 | 3.4e-16, 2.2e-16 |
| 2, 2 s | 11.15192 (6) | 62.24489 (9) | +0.0698, -0.0431 s | 2.2e-16, 1.4e-16 | 9.7e-4, 2.5e-3 |
| 2, 1 s | 11.09910 (6) | 62.27744 (7) | +0.0170, -0.0106 s | 6.9e-16, 2.3e-16 | 5.0e-4, 1.2e-3 |
| 2, 0.5 s | 11.08630 (6) | 62.28537 (6) | +0.0042, -0.0026 s | 3.3e-16, 8.3e-17 | 2.6e-4, 6.1e-4 |
| 2, 0.25 s | 11.08314 (6) | 62.28734 (7) | +0.0011, -0.0007 s | 9.3e-16, 4.8e-16 | 1.3e-4, 3.1e-4 |

The solves include the first full step. Errors are against the extrapolation of the last two rows (11.08208 s, 62.28799 s): they
fall by 1.9 to 2.0 per halving at order 1 and by 4.0 to 4.1 at order 2, with one order-1 step after every restart. Closure is
relative to 100 mol and to the energy throughput. Further results:

- *Appearance:* iota at the event is between -7e-12 and -1e-15; the seeded set solves the next step in 2 iterations for step
  lengths of 1e-9, 1e-7, 1e-5, 1e-3 and 0.1 s (liquid fraction 4e-12 to 4e-4). Seeds of 1e-11, 1e-9 and 1e-6 give the
  same run to all printed digits.
- *Removal:* fraction left 1.3e-12 to 2.9e-11; scaled residual of the algebraic rows without the phase 9e-13 to 2e-11; the
  restarted indicator is -1.3e-12 to -3.1e-11, inside its band, and positive after. No stability witness at the end of any
  run.
- *Corrector tolerance 1e-6 (order 2, 1 s):* closure 7.5e-16 and 4.1e-17 with the holdup from its own row, 6.5e-9 and
  5.8e-8 without.
- *Order 3 (0.25 s):* closure 9.7e-15 and 2.9e-15; same events.
- *Without the anchor:* `event_location_failed` after 60 trials, at order 1 and 2 (`study.log`, `p2.log`): the first
  valid trials still held 0.35 and 0.18 mol of liquid, and longer ones were refused. Halving a refused Newton update changed nothing once points are anchored, so it is not
  part of the design.

**What it can break.** The contract is shared with every compiled steady solve, so the edit is one argument and one branch
at `_open`; `open_at` and `anchor` are new methods no steady path calls. **Steady bit-identity:** `opening=None` everywhere;
F0, the compiled pins and the `tests/f5`, `tests/f6` contract suites unchanged, with equal Newton and flash call counts.

### 3.3 The integral state of a PI controller

Today `std.pid` has structural `law: p | pi`, a dimensionless unused `gain`, limits and `action` (sigma = +1 reverse, -1
direct). The dynamic variant (built by TX, tested as a probe in F7) keeps every parameter and adds `tau_i` (s, > 0),
`tau_t` (s, > 0, default `tau_i`), `pv_span` (pv's kind, > 0) and `out_bias` (out's kind). Signed gain `K = sigma * gain * (out_max - out_min) / pv_span`
(the span form: `gain` stays dimensionless, as F6 declared it; `gain > 0`).

- State `~r[integral]`, kind pv x time, a `state_rate` column. It is not conserved and never in the ledger.
- Unclamped output `u = out_bias + K (e + r / tau_i)`, `e = sp - pv`.
- Regime `tracking`: rows `r' = sp - pv` and `out - u = 0`.
- Regime `saturated_*`, with u_lim the limit: rows `r' = sp - pv + (tau_i/tau_t)(u_lim - u)/K` and `out - u_lim = 0`. At the
  default tau_t the first is `(u_lim - out_bias)/K - r/tau_i`. `out_min >= out_max` is refused (K = 0).
- `law: p` has no state: `out - out_bias - K e = 0`, clamped the same way.

**Why back-calculation and not a frozen integral.** The saturated rate is `e + (u_lim - u)/K` with u inserted.

1. At `u = u_lim` both regimes give `r' = e`, so u' is continuous and a crossing persists while u' is not zero. With a frozen integral u' jumps
   by -K e / tau_i at the limit, and for `0 < -e' < e/tau_i` both vector fields point at the limit: the run slides and
   events pile up. Measured on the scalar probe (tau_i = 10 s, 5 s of run, dt 1e-3): frozen 2107, 4246 and 116 regime
   switches for e' = -0.02, -0.05, -0.09 against 1, 1 and 2.
2. A frozen integral gives the row 0 = 0 at steady state, so a saturated `steady_at_t0` is singular. Here
   `r = tau_i (u_lim - out_bias)/K`.
3. At rest `u = u_lim + K e`, so `u >= out_max` iff `sigma e >= 0`: the rest points are exactly those of `std.pid`'s steady
   regimes (Q5.R9), and the tracking rate row is the steady row bitwise.

**Regime closure.** At a steady solve: the built normal-cone test. At a re-initialisation r is held, so the test is on u:
`tracking` iff out_min <= u <= out_max, `saturated_high` iff u >= out_max, `saturated_low` iff u <= out_min.
`controller.Reading` gains `unclamped: float | None = None`; `None` is today's test.

*Rejected:* the velocity form (needs pv'); `out` itself as the state (loses the proportional part); one regime with a smooth
clamp. *Can break:* nothing steady; `std.pid`'s manifest is untouched. *Price:* in the review's closed-loop probe an
overshoot of 0.02 to 0.03 on a step of 2, against 0.00 to 0.01 with a frozen integral; each saturation entered and left
once. *Simpler form, rejected by the ruling:* `r' = (out - out_bias)/K - r/tau_i` is one row in every regime (it equals `sp -
pv` when tracking), so no differential row is swapped; it loses the bitwise equality with the steady row (D2 (b)), so it is
not used. **Ruled:** SQ-F7-4, `docs/derivations/F7-rulings.md` R1 (existence and uniqueness of the regime, start, registered
states, amended Q5.R9); it needs the user's signature (card, default 7).

### 3.4 What a checkpoint holds

| Option | Verdict |
| --- | --- |
| A. Serialise the solver's state (point faces, tracked trial phases, warm starts, LU factors) | Rejected: private Python objects, large, tied to the build, no canonical form |
| **B. Canonical inputs only; the running job re-opens at every checkpoint** | **Chosen** |
| C. Canonical inputs, resumed run equal only to a tolerance | Rejected: loses the one cheap falsifier of resume |

**Why B works.** `MaterialModel.open` is documented as a cold flash and clears the point's caches (`material/model.py:692`,
`:726`), so its result is a function of its inputs; WO8's byte comparison is the test of that. If the running job calls it at
the checkpoint state, drops its LU factors and re-forms its difference table from the stored history rows, both continuations
start from the same state.

*Write rule.* At the first accepted step at which a checkpoint is due: save the openings (`openings`), re-open every point.
If a signature differs from the held one (a state near a boundary), `restore_openings`, write nothing and try again after the
next accepted step. Otherwise close the current trajectory chunk, write the checkpoint, go on from the re-opened points.
Closing the chunk is what makes "chunks byte-equal" true: a resumed run starts a new chunk where the uninterrupted one did.
*When due:* every `checkpoint_every` accepted steps (a run input, default 100, recorded in the run documents because
re-opening moves the last digits of what follows), and after an event group that restarts the integrator. Directly after a
phase event the state is on the boundary, so that second checkpoint normally lands one or two steps later.
*Of a run with a co-simulated unit (2026-12-28, R-1448):* an exchange is not an event group in this sense, and its restart
makes no checkpoint due. Due are `checkpoint_every` accepted steps and the restart of an event or a breakpoint, and the
checkpoint is then taken at the next exchange.

**`transient` body** (preview; every float vector is `ieee754-be-v1`, base64 in the JSON):

| Member | Content |
| --- | --- |
| `integrator` | `{id, version, order, h_next, ints: {<name>: int}, floats: {<name>: float}}`; the names are registered by the integrator id. `bdf.fixed1` has none; TX's has its step and order counters, its error history and its corrector rate |
| `history` | 1 to 7 rows, newest first: `{t, x, q}`. `x` is every column in the problem's variable order (TX may predict or test algebraic columns too); `q` the two ledger quadratures per holdup column. One row after a restart; order k needs at most k + 2 rows |
| `signature`, `assigned` | the full rendered signature (implied coordinates) and the assigned states |
| `events` | the state of every watch function (`armed`, `in_band`, `below`) with its re-arm level (`F7-rulings.md` R2), the slide counters of §3.2, the group counter |
| `inputs` | the segment index of each time input |
| `ledger` | initial contents and removals per holdup column (the running integrals are `history[0].q`) |
| `counters` | accepted steps, corrector solves |

7 rows of 1e4 columns are 0.75 MB in base64 and 1e3 columns 75 kB; at the default cadence that is below the trajectory's own
size. No scenario inside: the envelope pins it by SHA. **`optimization` body:** `{completed: [{start, bundle_sha256}],
next_start}`; completed starts are reused after their bundles' hashes are checked. **`simulation`:** none (§6 Q-1).

**Resume** is a new job (J6). `resume_from` names a `run_checkpoint` artifact *of the same project*; its path is resolved
through the store and contained in the project root (ADR 0020 D7). Any differing envelope field refuses
`checkpoint_incompatible(<field>)`, `compiler` self-hash included. *Can break:* the `optimize` request gains one nullable
member, absent from the canonical bytes when null, so stored requests and idempotency keys do not move.

### 3.5 Scales of the holdup columns

Kinds `amount`, `energy`, `volume` and the rate-state kinds need nominals, tolerances and D2.2 floors. **Decision:** a
separate policy document `F7-dynamic-v1`: `F6_COMPILED_V1`'s entries unchanged, plus `amount` = molar_flow nominal x theta,
`energy` = heat_rate nominal x theta, with one registered `theta = 100 s`; `volume` = 1 m3; `time` = theta; a rate state
`integral(<kind>)` = that kind's nominal x theta. The document also holds the locator's numbers of §3.2 (Q-8). *Rejected:*
scales from the initial state (identity would depend on it); adding kinds to `F6_COMPILED_V1` (its hash is in steady runs).
theta is a fact to check: WO6b logs rcond1 of the scaled algebraic block at theta = 1, 100, 1e4 s.

### 3.6 One step loop, written for order 1 to 5

**Decision:** write the loop once, in `src/openflowsheet/dynamic/stepper.py`. F7 runs it at order 1; the order never appears as
an assumption. *Why once:* events, held solves, ledger and checkpoints are the hard part and are order-free. *Why order 1:* it
needs no error control, and the review measured what it cannot do: a drum with boiling onset at a global error of 1e-4 needs
5 000 steps at order 1 and 78 at order 1 to 5. So `transient` stays `declared` (refused `run_kind_unavailable`) until TX.

**What F7 fixes and what it leaves open,** so that order 1 to 5 changes no schema:

| Subject | Fixed by F7 (type or schema) | Left to TX (registered by integrator id, or internal) |
| --- | --- | --- |
| Difference formula | `StepFormula(order, h, a, w)`: `x'_c = a x_c + sum_j w_j x_c(history row j)`, `a + sum w_j = 0`; `psi_r` is that sum | the family (fixed leading coefficient), the number of rows it uses (at most 7), its error constant |
| History | rows `(t, x, q)`, newest first; one row after a restart | how it is kept in memory (divided differences), if it is re-formed from the rows at a checkpoint |
| Ledger | A-8: the same `a`, `w` for the quadratures; `x_c` from its own row | nothing |
| Events | an event ends a step; the step is solved again at the trial length, at its order and from its history; then one row, order 1 | the first step size after a restart |
| Output rows | `every_step`: accepted states. `interval_s`: differential columns from the polynomial through the new state and the rows of the step formula, algebraic columns by the held solve at them; steps are never cut for output | nothing |
| Records | trajectory fields `t, order, x`; checkpoint §3.4 | the names in `ints` and `floats` |
| Policy | `integrator: {id, version, options}`; `bdf.fixed1` has `{h}` | the options of its id (relative and absolute tolerance per kind, maximum order) |
| Corrector | the step operator; the watch and refusal rules of §3.2 | its tolerance, predictor, Jacobian reuse, error weights, step and order selection |

At order 1: `a = 1/h`, `w_1 = -1/h`. The fixed-leading-coefficient and the variable-coefficient families agree there, so F7
decides nothing between them. TX therefore replaces the predictor, the formula's coefficients, the error test and the
selection of h and order; it does not touch `watch.py`, `ledger.py`, `checkpoint.py` or `trajectory.py`.

*Corrector in F7:* start from the extrapolated last states, then once more from the last state if that fails; Newton with a
fresh Jacobian and SuperLU (ADR 0004 options);
stop when `max|dx/s| <= 1e-13 (1 + max|x/s|)`, or when the scaled residual is <= 1e-12 and dx no longer falls; cap 10, then
halve h. These are harness settings: A-8 makes the ledger independent of the tolerance, so TX may loosen it and reuse
Jacobians without losing conservation.

*Test of "order-free" in F7:* the unit tests of ledger and locator run with a test-only `StepFormula` of order 2 and 3
(variable-coefficient weights, 15 lines), as the prototype does.

### 3.7 SQ-F7-6: a drum with a level loop as a document

**Where dynamic data live.**

| Option | Verdict |
| --- | --- |
| **A. The revision names dynamic units; their parameters are instance parameters. The scenario holds only time: horizon, record, start, inputs, events** | **Chosen** for a loop that exists only in time |
| B. The revision stays steady; volumes, openings, controller settings and the level probe bind "under the scenario" (the review's sketch) | Rejected as the only form: a revision would hold signal ends and parameters no model in it declares, so it could not be validated alone, and one `content_hash` would mean different plants |
| C. `variant_parameters` in the scenario | **Kept** as A-3b's small addition, for one steady flowsheet studied in time (a drum without a level loop) |

**What is needed, and nothing else.** Two dynamic units (`std.flash.dynamic`, `std.pid.dynamic`; rule: a variant's id is
`<steady id>.dynamic`), quantity kinds `volume` and `time` in documents (`amount` and `energy` only for the columns `~N`,
`~U`), one scenario member, three refusals. Not needed: a valve unit (the outlet valves are the drum's, so no
pressure-flow network and no dormant valve), an `area`, a level quantity in the registry, a new probe form: the level is an
owned column, and `{probe: {variable: "drum~x[level]"}}` is today's grammar.

**`std.flash.dynamic`** (`variant_of: std.flash`; the ports of `std.flash`; one volume `cv`, side `main`; `phase_routing` as
`std.flash`, of its point `contents`; a volume and a point never share an id).

| Parameter | Kind | Meaning |
| --- | --- | --- |
| `volume` | `volume`, > 0 | V |
| `shape` | choice `vertical` | the level is the liquid's volume fraction, which is the height fraction of a vertical vessel of constant section. `horizontal` is not a value yet: d(volume)/d(height) = 0 at both ends makes the level row singular there |
| `inlet_pressure` | choice `upstream`, `vessel` | `upstream`: the feed keeps its own P and enters through an isenthalpic inlet. `vessel` adds the row `P_in - P = 0`, for an inlet whose source leaves P open (the second of two tanks) |
| `vapor_outlet`, `liquid_outlet` | choice `valve`, `valve_void`, `pump` | factor f below |
| `vapor_capacity`, `liquid_capacity` | `molar_flow`, >= 0 | c_q: flow at opening 1 and nominal drop |
| `vapor_opening`, `liquid_opening` | `dimensionless`, 0 to 1, manipulable | u_q |
| `dp_nominal` | `pressure`, > 0 | dp |

Owned columns: `~N[..]`, `~U` (volume `cv`); `x[h]`, `x[p]` (contents); `x[level]`; `x[flow_vapor]`, `x[flow_liquid]`
(mol/s); `Q[duty]`. Point `contents` = PH(n = `~N`, `x[h]`, `x[p]`). Below, R_q is the set of phases routed to port q at the
opening; `n_p,i`, `h_p`, `v_p` are the point's phase amounts, molar enthalpies and molar volumes, read by slot. **The route writes
`level_state`, `flow_<q>`, `route_<q>[i]` and `h_<q>` at each opening**, from the manifest's `separated_contents` (`F7-rulings-R3.md` section 2); a
unit cannot, since it does not know which phase has a slot.

| Row | Residual | Kind |
| --- | --- | --- |
| `n_hold[i]`, `u_hold`, `energy_state`, `volume_state` | §3.1 | two balances, two closures |
| `level_state` | `x[level] - (sum over R_liquid of n_p v_p) / V` | closure |
| `flow_<q>` | `F_q - u_q c_q f_q`; f = `(P - P_q)/dp` for `valve`, `(V_q/V)(P - P_q)/dp` for `valve_void`, 1 for `pump`; V_q = the volume of R_q. R_q empty: `F_q` alone | valve law |
| `route_<q>[i]` | `n_q,i - F_q X_q,i`, X_q,i = `sum n_p,i / sum n_p` over R_q. R_q empty: `n_q,i` alone | C rows, full rank |
| `h_<q>` | `h_q - (sum n_p h_p)/(sum n_p M)` over R_q. R_q empty: the label row of `std.flash`'s form `flash_outlet_<q>` | outlet enthalpy |
| `p_inlet` | `P_in - P` | only with `inlet_pressure: vessel` |

- **Rank.** Taking the total flow F_q as a column gives C independent rows per outlet at every C; the ratio form of the steady
  unit has C - 1 (the review's point). The compositions are ratios of one slot's own amounts, which the kernel solves in
  ln n, so they stay accurate down to the leaving fraction. `F_q / (phase amount)` would be the wrong column: it is only
  known to about 1e-16 divided by the phase fraction, and the corrector's test on it would never pass.
- **An absent phase.** Its port carries exactly `+0.0`, assigned after the corrector as for a closed valve (`F7-rulings.md` 3.1), and its enthalpy is a label. No divide, no read of an absent slot, no
  extra coordinate: `phase_routing` and `zero_flow_form` of the steady unit already carry it. The level is then exactly 0
  (or the liquid fraction of a full drum).
- **`valve_void`** makes an outlet flow go to zero with its phase, so nothing jumps when the phase appears or leaves. With `valve`
  a phase that forms more slowly than its open valve drains it slides along the boundary; the guard of §3.2 ends that run.
  Measured (`F7-rulings.md` 3.2): liquid in a dry drum does so when the valve draws more than condenses (-1.84 mol/s fully open); vapour in a flooded drum does not, but the drum then
  cycles slowly. A level loop avoids the slide because at rest its valve is closed at every level below the setpoint; off rest it needs
  gain x sp >= pv_span (same place), which the example below just meets.
- **Reverse flow** (`F_q < 0`; a closed valve below its back pressure is no reversal): the run ends at the located reversal,
  or at the event that causes it, `outlet_flow_reversal(<unit>, <port>)`, trajectory kept. A check valve is X26's.
- **`std.pid.dynamic`** (`variant_of: std.pid`): §3.3's parameters, columns and regimes. `out` sinks into
  `{instance: drum, parameter: liquid_opening}`; the value written there is only the start value, as for every bound parameter.

**The example, complete.** A steam drum on water: 100 mol/s of feed, 1.7 MW, vapour to 5 bar through a half-open valve,
the liquid valve moved by a level controller, and at t = 60 s a step of the feed to 120 mol/s. Any other method changes only
the first eight members.

Revision (48 lines, 5.9 kB):

```json
{
 "schema_version": 2,
 "revision_id": "level-drum-r1",
 "parent_revision": null,
 "convention": "ELEMENTAL-ref-v1",
 "component_set": {"components": [{"id": "H2O", "record": "5cfda8d64d7a089ef9288f56ab310964d2c32a7518c92ae54f126e90c6117f86"}], "parameter_sets": []},
 "materials": {"thermal_coordinate": "h_mass", "definitions": [{"id": "water", "template": "mat-v1", "thermal_coordinate": "h_mass", "substreams": [{"id": "mixed", "kind": "mixed", "components": ["H2O"], "conserved_basis": {"preset": "true"}, "grids": [], "attributes": []}]}]},
 "reaction_sets": [],
 "property_methods": {"default": "composed.iapws95-v1", "overrides": []},
 "instances": [
  {"id": "feed", "model": {"id": "std.feed", "version": "1.0.0", "artifact_ref": null}, "semantic_role": "feed", "parameters": {"t_spec": {"kind": "temperature", "unit": "K", "value": 420.0, "dimension": [0, 0, 0, 1, 0, 0, 0], "meaning": "feed temperature", "role": "fixed"}, "p_spec": {"kind": "pressure", "unit": "Pa", "value": 2000000.0, "dimension": [-1, 1, -2, 0, 0, 0, 0], "meaning": "feed pressure", "role": "fixed"}}, "policy": {"fidelity": "nominal", "validity": "declared"}},
  {"id": "drum", "model": {"id": "std.flash.dynamic", "version": "1.0.0", "artifact_ref": null}, "semantic_role": "flash", "policy": {"fidelity": "nominal", "validity": "declared"}, "parameters": {
   "volume": {"kind": "volume", "unit": "m3", "value": 2.0, "dimension": [3, 0, 0, 0, 0, 0, 0], "meaning": "inner volume", "role": "fixed"},
   "shape": "vertical",
   "inlet_pressure": "upstream",
   "vapor_outlet": "valve",
   "vapor_capacity": {"kind": "molar_flow", "unit": "mol/s", "value": 80.0, "dimension": [0, 0, -1, 0, 1, 0, 0], "meaning": "flow at opening 1 and dp_nominal", "role": "fixed"},
   "vapor_opening": {"kind": "dimensionless", "unit": "1", "value": 0.5, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "vapour valve", "role": "fixed"},
   "liquid_outlet": "valve",
   "liquid_capacity": {"kind": "molar_flow", "unit": "mol/s", "value": 120.0, "dimension": [0, 0, -1, 0, 1, 0, 0], "meaning": "flow at opening 1 and dp_nominal", "role": "fixed"},
   "liquid_opening": {"kind": "dimensionless", "unit": "1", "value": 0.5, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "start value; bound to LV", "role": "fixed"},
   "dp_nominal": {"kind": "pressure", "unit": "Pa", "value": 500000.0, "dimension": [-1, 1, -2, 0, 0, 0, 0], "meaning": "pressure drop at capacity", "role": "fixed"}}},
  {"id": "lic", "model": {"id": "std.pid.dynamic", "version": "1.0.0", "artifact_ref": null}, "semantic_role": "controller", "policy": {"fidelity": "nominal", "validity": "declared"}, "parameters": {
   "action": "direct",
   "law": "pi",
   "sp": {"kind": "dimensionless", "unit": "1", "value": 0.5, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "level setpoint", "role": "fixed"},
   "gain": {"kind": "dimensionless", "unit": "1", "value": 2.0, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "span form", "role": "fixed"},
   "tau_i": {"kind": "time", "unit": "s", "value": 200.0, "dimension": [0, 0, 1, 0, 0, 0, 0], "meaning": "integral time", "role": "fixed"},
   "pv_span": {"kind": "dimensionless", "unit": "1", "value": 1.0, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "transmitter span", "role": "fixed"},
   "out_bias": {"kind": "dimensionless", "unit": "1", "value": 0.5, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "output at e = r = 0", "role": "fixed"},
   "out_min": {"kind": "dimensionless", "unit": "1", "value": 0.0, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "closed", "role": "fixed"},
   "out_max": {"kind": "dimensionless", "unit": "1", "value": 1.0, "dimension": [0, 0, 0, 0, 0, 0, 0], "meaning": "open", "role": "fixed"}}},
  {"id": "sv", "model": {"id": "std.sink", "version": "1.0.0", "artifact_ref": null}, "semantic_role": "product_sink", "parameters": {}, "policy": {"fidelity": "nominal", "validity": "declared"}},
  {"id": "sl", "model": {"id": "std.sink", "version": "1.0.0", "artifact_ref": null}, "semantic_role": "product_sink", "parameters": {}, "policy": {"fidelity": "nominal", "validity": "declared"}}],
 "connections": [
  {"id": "I", "kind": "material", "from": {"instance": "feed", "port": "outlet"}, "to": {"instance": "drum", "port": "inlet"}, "definition": "water"},
  {"id": "V", "kind": "material", "from": {"instance": "drum", "port": "vapor"}, "to": {"instance": "sv", "port": "inlet"}, "definition": "water"},
  {"id": "L", "kind": "material", "from": {"instance": "drum", "port": "liquid"}, "to": {"instance": "sl", "port": "inlet"}, "definition": "water"},
  {"id": "LT", "kind": "signal", "from": {"probe": {"variable": "drum~x[level]"}}, "to": {"instance": "lic", "port": "pv"}, "definition": "signal-v1", "quantity_kind": "dimensionless"},
  {"id": "LV", "kind": "signal", "from": {"instance": "lic", "port": "out"}, "to": {"instance": "drum", "parameter": "liquid_opening"}, "definition": "signal-v1", "quantity_kind": "dimensionless"}],
 "specifications": [
  {"id": "n_feed", "target": {"variable": "I@mixed~n[H2O]"}, "kind": "molar_flow", "unit": "mol/s", "value": 100.0, "tolerance": {"absolute": 1e-09}, "role": "fixed", "provenance": "F7-refresh example"},
  {"id": "q_drum", "target": {"variable": "drum~Q[duty]"}, "kind": "heat_rate", "unit": "W", "value": 1700000.0, "tolerance": {"absolute": 1e-09}, "role": "fixed", "provenance": "F7-refresh example"},
  {"id": "p_vap", "target": {"variable": "V~P"}, "kind": "pressure", "unit": "Pa", "value": 500000.0, "tolerance": {"absolute": 1e-09}, "role": "fixed", "provenance": "F7-refresh example"},
  {"id": "p_liq", "target": {"variable": "L~P"}, "kind": "pressure", "unit": "Pa", "value": 500000.0, "tolerance": {"absolute": 1e-09}, "role": "fixed", "provenance": "F7-refresh example"}],
 "sections": {},
 "provenance": {"actor": "user", "operation": "create", "timestamp": "2026-12-22T00:00:00Z"}
}
```

Scenario (14 lines, 0.4 kB):

```json
{
 "scenario_format": "openflowsheet-dynamic-scenario-v1",
 "revision": "<content_hash of the revision>",
 "t0": 0.0,
 "t_end": 1800.0,
 "record": {"interval_s": 10.0},
 "initial_condition": {"kind": "steady_at_t0"},
 "inputs": [
  {"target": {"specification": "n_feed"}, "trajectory": {"kind": "piecewise_constant", "times": [60.0], "values": [100.0, 120.0]}}],
 "events": [],
 "quasi_steady": [],
 "variants": {},
 "variant_parameters": {}
}
```

Checked: the revision passes `process-revision-v2.schema.json` once `volume` and `time` are quantity kinds, and today fails
in exactly those two places. The rows above have a perfect matching, for the algebraic block and for the whole steady F,
with both phases, liquid only, vapour only, and with the controller saturated, at C = 1 and C = 3 (18 x 18 and 24 x 24
algebraic). **Solved** (`F7-rulings.md` 3.3, own script, IAPWS-95 from CoolProp): start at 9.971 bar with the liquid valve at 0.505; after
the step the level stays in 0.486 to 0.544, and the drum settles at 9.811 bar, valve 0.706. It has no phase, regime or reversal event, so
TX-9B stays the acceptance case. *Not* checked: structure does not show the missing level control: without
`lic` the matching is still perfect, so A-6's rcond1 test has to find it (WO3's acceptance).

**The same pieces, other cases.**

| Case | Change to the example |
| --- | --- |
| Heated drum | without `lic`, `LT`, `LV`; a time input on `q_drum`; start `specified` with `fills: [{instance: drum, cv: cv, T, P, composition}]`, since a level nobody controls has no steady state |
| Draining vessel | `liquid_outlet: pump` (constant flow), a feed of zero amounts, `fills`; the run ends typed at the drain event (A-5) |
| Two tanks | a second drum whose `inlet` is the first one's `liquid`, with `inlet_pressure: vessel`; its P is then the first one's back pressure |
| A steady `std.flash` flowsheet studied in time | the revision unchanged; the scenario has `variants: {drum: std.flash.dynamic}` and `variant_parameters: {drum: {volume: .., shape: .., ..}}`; `pressure_drop` is reported `variant_parameter_unused` |

**Refusals.**

| Document | Refusal |
| --- | --- |
| This revision submitted as a steady `simulation` | `mode_unsupported(steady, drum)`, before anything is compiled |
| `volume` missing; a parameter the unit does not declare; `shape: horizontal` | `parameter_missing`, `parameter_unknown(drum, <name>)`, `parameter_quantity_invalid` |
| `volume` in a unit that is not one of `volume`'s | `schema_invalid`, as for any quantity |
| A probe of `x[level]` on a unit without it | `specification_target_unknown` |
| A time input on `liquid_opening`, which `LV` already binds | `parameter_binding_conflict` |
| A breakpoint at t0 or at or after t_end | `time_input_at_start(<target>)`; `schema_invalid` at the end |
| `steady_at_t0` without `lic` | `initial_state_undetermined(drum#cv~N[H2O])` |
| `fills` of a pure component at saturation | `fill_undetermined(drum)` |
| During the run: P below a back pressure; the drum emptied; a sliding phase | the run ends `outlet_flow_reversal`, `holdup_dormancy_unsupported`, `event_chattering`, trajectory kept |

**TX's cases.** Against the registered cases (`docs/derivations/TX-registration.md`), two forms are needed: a flowsheet with a scenario (this
section), and a `DynamicSpec` written directly in a test (rows as expressions, map, events, inputs), run by the harness.

| Draft case | Stated as | Uses |
| --- | --- | --- |
| TX-1 heated tank, inflow step; TX-3 dimer loop; TX-6 Robertson | `DynamicSpec` | constant input with one breakpoint; consistent start; record-only events |
| TX-2 two tanks, PI, inflow ramp | `DynamicSpec` (its F12 = k (m1 - m2) is no law of this section) | `piecewise_linear`, `steady_at_t0`, `state_rate` |
| TX-4 drum heated and cooled | this drum, `vapor_outlet: valve_void`, `liquid_outlet: valve`, capacity 20 mol/s at 1e5 Pa, if its synthetic method is a property method; else `DynamicSpec` | phase events both ways |
| TX-9B the same with a level loop | the same with `lic`; these rows on its data reproduce it to E = 1.8e-11 | phase and controller events |
| TX-5 evacuate | `DynamicSpec` up to empty; the refill is X26's (U-1) | drain event |
| TX-7B, TX-7S saturating loop | `DynamicSpec` | §3.3; the frozen integral is a counterexample there |
| TX-8 co-simulated jacket | a restarting time event per exchange, action `set`; TX supplies the value | event loop unchanged |

## 4. Work orders (`wp/F7`; base: `main` after F6 merges)

Sizes are engineer context. Lane A is 1, 2, 3, 4, 5, 6a, 6b; lane B is 7a, 7b, 8. Every order also runs F0, the surface
suites, `codehealth diff` (no unexplained rise) and whole-tree ruff, and **re-takes in its own commit every pin it moves**:
WO1, WO2 and WO4 move `compiler_sha256` (`tests/f6/test_structure_v2.py:312`), WO1 and WO7a the registry digest, WO7a and
WO7b the served surface.

| # | Work order | Files | Acceptance (numbers) | Lane, size |
| --- | --- | --- | --- | --- |
| S0 | Rulings SQ-F7-3, -4, -6 (§6) | `docs/derivations/F7-rulings.md` | each ruled, one falsifier run each; SQ-F7-4 amends Q5.R9's last sentence | `specifier`, 80k; before WO4, 5 |
| 1 | **Kinds, metadata, map type** | below | below | Opus, 100k |
| 2 | **Dynamic contributions in the compiler** | `units_v2/{types,manifest,compile,binding}.py`, new `units_v2/holdups.py`, `compile/{spec,structure_v2}.py`, manifest-v2 schema; probe tank in `tests/f7/probes.py` | E-F7-1; E-F7-2 (0 differing bits on shared rows); E-F7-3; M's entries exactly 1.0 on the map, 0 elsewhere; `std.pid`, `std.flash` declarations byte-equal; A-1's steady comparison 10/10; a non-empty `transfers` or `zero_holdup_form` refused `construct_unavailable(.., X26)` | Opus, 140k |
| 3 | **Operators, index, rank** | new `dynamic/{operators,index}.py` | E-F7-4 (Q5.A13 (a) to (f)); held solve leaves every differential column bit-equal; step Jacobian against central differences <= 1e-6 relative at order 1 and 3; the example of §3.7 without its controller gives `initial_state_undetermined` naming `drum#cv~N[H2O]` | Opus, 110k |
| 4 | **Openings at an event, anchors, watch functions** | `phase/contract.py` (`opening`), `material/model.py` (`open_at`, `anchor`, phase volumes by slot), `units_v2/controller.py` (`unclamped`), new `dynamic/watch.py` | first, the table of §3.2 "What a point does at a boundary" as tests at C = 1 and C = 3; a seeded opening at 1e-9 solves the next step from 1e-3 s on; tracking present after a removal; the change of a value at fixed inputs by anchoring logged, at most 1e-10 relative; steady suites with equal Newton and flash counts | Opus, 140k; needs S0 |
| 5 | **Scenario, events, inputs, programs** | new `dynamic/{spec,events,inputs,functional}.py`; `dynamic-scenario`, `functional-program` schemas; policy `F7-dynamic-v1`; binder: dynamic units named directly, `variant_parameters`, `fills` | the example of §3.7 binds; one fixture per refusal of §3.7; E-F7-11, E-F7-13; twin residual at t0 bit-equal to the pinned backend's; recompiles 0 over 5 segments; missing floor gives `event_floor_unregistered` | Opus, 140k; needs S0 |
| 6a | **Step loop, locator, ledger; closed forms** | new `dynamic/{stepper,ledger}.py`; ledger schema; probes: linear tank, the drained vessel, Q1.A13 | E-F7-14; drain event at t_d = 100 s to 1e-9 relative and the run ended typed; ledger closure <= 1e-12 of the throughput at order 1, 2 and 3 and at corrector tolerance 1e-6; mutation: `h F` booking at order 2 gives >= 1e-5; two-sided events <= 12 solves from `armed`, one-sided <= 12; FR-7 of `F7-rulings.md`; global error falls by 1.8 to 2.2 per halving at order 1 | Opus, 130k |
| 6b | **The separating drum and the level loop** | `tests/f7/probes.py`: `std.flash.dynamic`, `std.pid.dynamic` with §3.7's manifests | liquid appears and leaves on the drum of §3.2's prototype, cubic method: 2 events, no `event_chattering`, |g| at each event within its band, closure as 6a; the example of §3.7 for 1 800 s: level back at 0.5 within 1e-3, controller saturations entered and left once each; event instants against IDAS (§5) falling at first order over 3 halvings of h; the slide guard fires on a phase drained faster than it forms | Opus, 150k |
| 6d | **Repairs of the loop** (`F7-rulings-R3.md` sections 1, 3 to 6) | `dynamic/{inputs,regroup,corrector,search,stepper}.py` | that file, section 10 | Opus, 200k |
| 6e | **The route writes the drum's rows; optional `tau_t`; the event value's kind** (sections 2, 7) | new `application/v2_separation.py`, `application/v2_dynamic.py`, `units_v2/manifest.py`, manifest-v2 schema, `tests/f7/drum_*.py` | that file, section 10 | Opus, 250k; after 6d |
| 7a | **Run-kind and route registries, schemas** | registry payloads and seeds, `job`, `validation-report` schemas, catalogue | 8 kinds listed; `transient` stays `declared`; each declared kind refused `run_kind_unavailable` | Sonnet, 110k; may run beside 6d |
| 7b | **`submit_run`, operation `run`, resume member** | new `runs/{registry,submit}.py`, `application/{operations,job_requests}.py`, `jobs/{model,runner}.py`, Amendment 11 of ADR 0019 | E-F7-8 (10/10 revisions equal `r0_sha256`, `state_sha256`, certificate bytes); stored `optimize` requests keep their SHA | Opus, 180k; after 6e (surface pins). E-F7-8 needs nothing else |
| 8 | **Trajectory, checkpoint, resume** | new `dynamic/{trajectory,checkpoint}.py`, schemas, `optimize` resume in `jobs/runner.py` | E-F7-9, E-F7-10; resumed trajectory chunks byte-equal to the uninterrupted run's from 3 checkpoints (one the first after a phase event), at order 1 and with the test-only order 2; `optimize` killed after 2 of 4 starts recomputes 2; a path outside the project refused | Opus, 130k; transient part after WO6a |
| 9 | **Close-out** | evidence manifest and its harvest rows, support matrix, docs; a check that no pin is stale | every E-F7 met, moved to X26 (E-F7-5 (a), (c), E-F7-6) or recorded as a miss; CI four legs; F0 on `main` | Sonnet, 80k |

One `reviewer` pass after WO8. Then TX, which moves the two probe units to `std/`, writes `bdf.variable` and makes `transient`
available.

### F7-WO1, ready to run

*Start condition:* F6 merged into `main`. It needs no ruling and no other work order. Branch `wp/F7`.

1. `compiled.py`: `RowAccumulation` gains `"state_rate"`. Add frozen `DifferentialPair(row: str, column: str, kind:
   Literal["holdup", "rate_state"], holdup_kind: str | None)`; `holdup_kind` is not `None` iff `kind == "holdup"`. Add to
   `CompiledProblemMetadata`, last, `differential_map: tuple[DifferentialPair, ...] | None = None`; comment: `None` means
   steady, a recorded exception to the no-default rule. An empty tuple is refused `differential_map_invalid(empty)`.
2. `serialize.py`: `metadata_to_document` writes `differential_map` only when not `None`; `metadata_from_document` reads it
   with `None` when absent; the metadata cross-field check refuses `differential_map_invalid(<reason>)` for `unknown_row`,
   `unknown_column`, `repeated_row`, `repeated_column`, `order` (not in `equation_ids` order) and `accumulation` (a `holdup`
   pair on a row that is not `holdup_balance`, a `rate_state` pair on one that is not `state_rate`).
3. `schemas/compiled-problem-metadata.schema.json`: the enum value and the optional closed member.
4. Registry kind `holdup_kind` (23rd): the enum in `schemas/extension-descriptor.schema.json`, `PAYLOAD_DEFS`, payload
   `{material: bool, quantity_kind, dimension, datum: "convention" | "unit_local"}`, five built-in seeds emitted by
   `scripts/registry_builtin.py`: `amount`, `attribute`, `internal_energy` (material, `convention`), `wall_energy`,
   `angular_momentum` (not material; `unit_local` for the wall). An extension descriptor of this kind is refused
   `holdup_kind_builtin_only(<id>)`. `SEEDED_HOLDUP_KINDS` stays as the default context; a test asserts it equals the
   registered set.
5. `numerics/ptc.py`: `PTC_ROW_SIGN["state_rate"] = +1` (as `algebraic`) and a test that such a row gets no mass entry.
6. U1/U1b (ADR 0008 A1.1): v1 assertions verbatim; a v2 branch asserting every `holdup_balance` row names a registered kind.
7. Quantity kinds `volume` (m3), `time` (s), `amount` (mol), `energy` (J), each without a lower bound: the enum in
   `schemas/quantity.schema.json`, the table `schemas/units.json`, `KINDS` in `openflowsheet.units`. `area` is not added.
8. Catalogue entries for the codes of items 1, 2 and 4.

*Not in WO1:* the compiler, `dynamic/`, any unit.
*Acceptance:* E-F7-7. All v1 corpus metadata documents byte-identical (print n, 0 differing). On 10 v2-compiled cases
(all of them if fewer; print n) the structure documents are equal after removing the `compiler` source and every
`state_sha256` is equal. Round trip of a
document with a map, one invalid fixture per reason in item 2. `scripts/registry_builtin.py --check`, F0 `--check` and the
surface suites pass. The compiler self-hash moves with `compiled.py` (it is in `COMPILER_MODULES`), so
`tests/f6/test_structure_v2.py:312` is re-taken in the same commit, and the registry digest move is registered there too
(`without_<pkg>` pattern). A quantity of each new kind round-trips; the revision of note §3.7 passes the document schema.
*Stop:* any `state_sha256` or certificate verdict that moves.

## 5. Integrator: buy or build

**Recommendation: build the step loop, buy nothing, use the IDAS already installed as the oracle.**

- *Why build.* I1 makes the DAE semi-explicit with a sparse, already-compiled Jacobian, so a BDF step is one Newton solve
  with SuperLU. What makes the package hard (events against the phase contract, prescribed openings, exact zeros, ledger,
  bit-equal resume, `forced_replay`) has to sit inside the loop, and every wrapper hides that.
- *Oracle.* `casadi==3.8.0` (a base dependency, LGPL-3.0-or-later) bundles SUNDIALS (BSD-3-Clause) with the `idas` plugin.
  Measured here: it loads, and it solves a semi-explicit index-1 DAE whose algebraic row is a Python callback, the form of
  the property blocks, with errors 1.6e-10 (t = 1) and 4.9e-11 (t = 10) at reltol 1e-10, 603 steps, 0.013 s.
  `docs/p03-binary-audit.md` lists `casadi-sundials` among the bundled licences but records the plugin as not probed.
  CasADi takes `ode` and `alg` separately, which I1 gives directly. Compare segment by segment between events, on
  `V2Problem`'s residual wrapped in a callback; results go into a committed fixture. IDAS is never used by a run.
- *Not available:* scipy 1.15.3 has no mass-matrix or DAE solver. scikit-sundae, scikits.odes, assimulo, diffrax and
  petsc4py are not installed. If the CasADi route fails on some case, scikit-sundae 1.2.0 (BSD-3-Clause, on PyPI) is the
  fallback, in a scratch environment that only makes fixtures.
- *Compiled code:* none in F7. Measure in WO6b first: property points and SuperLU are expected to dominate, and both are
  already outside Python's loop overhead. TX decides from the profile.
- *Method source for TX (fast lane):* the published DASSL/IDA fixed-leading-coefficient BDF; no derivation is needed.

## 6. Questions, risks, defaults

| Id | Question | Needs | Default (work proceeds on it) |
| --- | --- | --- | --- |
| **U-1** | Move dormancy (an emptied vessel that stays in the run, refill) and the wall and rotor holdups from F7 to X26, their first user | **the user** (scope) | Yes. F7 locates the drain event and ends the run there, typed. The review recommends it. It halves TX's draft case "evacuate, then refill": the part up to empty in 0.8, the refill with X26 |
| **U-2** | Does resume of `optimization` jobs stay in F7? | **the user** (scope) | Yes. ADR 0078's signed card put job resume here, and it does not depend on the integrator |
| **U-3** | Must a plain `simulation` job resume mid-solve in 0.8? (Q-1 of the first version) A steady solve is short, and a warm start (ADR 0070) already restarts one | **the user** (scope) | No; refused `checkpoint_unsupported(simulation)`. The envelope admits it later without a format change |
| **U-4** | Public names `std.flash.dynamic`, `std.pid.dynamic` (rule: `<steady id>.dynamic`) | **the user** (names) | As written; nothing public carries them before TX |
| U-5 | The vented tank (an enthalpy holdup, ADR 0066 risk 2) before X25; the owner of run kind `study` (risk 3) | **the user** (scope) | Refused; declared and refused, as the ADR has them |
| SQ-F7-3 | The new-born watch function (§3.2) extends Q1.R10 | **ruled** | `docs/derivations/F7-rulings.md` R2 |
| SQ-F7-4 | PI anti-windup (§3.3) | **ruled**; the user signs it on the card (default 7) | `F7-rulings.md` R1 |
| SQ-F7-6 | The drum's rows and valve laws (§3.7) | **ruled**: three laws, linear, no regularisation; reverse flow ends the run | `F7-rulings.md` R3 |
| Q-4 | theta = 100 s (§3.5) | fact, WO6b | 100 s; change if rcond1 at another theta is 100 times better |
| Q-5 | What certifies a trajectory (`certificate_class: trajectory` is named, never defined) | `specifier`, before TX | TX: the algebraic block at t0, after each event and at t_end; ledger closure; corrector residuals per step. After an appearance, the old set at t* and the new set at the first accepted step. It states what it does not claim: a bound on the global time error. F7 emits no certificate |
| Q-6 | Cost of the full stability test per accepted step on untracked slots (163 ms against 8 ms per evaluation, review) | fact, WO6b logs calls per step | test every accepted step; tracking after a removal (§3.2) removes the commonest case |
| Q-7 | Checkpoint cadence 100 | fact, WO8 logs the time share | 100; raise if above 5 % of run time |
| Q-8 (**closed**, R-1262) | The numbers of §3.2's locator (c_loc 1e-10, leaving fraction 1e-10, seed 1e-9, guard 5 in 3, 12 trials before bisection) | fact, WO6b on the drum | as written; they sit in `F7-dynamic-v1`, not in code |

**Largest risks.** (1) WO4 edits the material model that every compiled steady solve uses; the steady path is one new argument
with today's default, and equal flash and Newton counts are its test. (2) §3.7's rows have been solved by a script of the design lane, not by the compiler.
(3) `v2_compiled_run.py` has 2760 lines; TX should start by moving `V2Problem` to its own module, a pure move. (4) R2 finds an
event only if its function is past its band at the end of a step that it began above or in its band; `F7-rulings.md` Q-S0-1 leaves a search inside steps to TX.

A defect of the built F6, for its own ticket: an instance parameter its manifest does not declare is accepted and ignored on a
steady run, while `model_version` moves (`_admitted`, `application/v2_compiled_run.py:443`). Default: refuse it
`parameter_unknown`, as A-3b does from the start.

## 7. Edits other documents need (the orchestrator applies them at acceptance)

*Applied 2026-12-24 (card `ofs-08-f7-adr-0066` A, signed 2026-12-24T14:27:40Z), except the comment in `application/jobs/model.py`, which goes with F7-WO1 or later code.*

`target-architecture.md`: 2.5 item 2 (two classes of discrete coordinate), §9.6 (anti-windup), §3 F7 (step loop in `src`,
job resume). ADR 0065: D1 (dynamic members), D2 (`{holdup: cv}`), D7 (zero-holdup forms are X26's). ADR 0001 D1.3 and
`docs/interfaces-frozen.md` §3 (four quantity kinds). `foundation-rulings.md`: Q5.R9 (a phrase and its last sentence), two clauses of Q1.R10, Q1.A13 (e) (texts: `F7-rulings.md` section 4), O-17 (two
values of c_loc). ADR 0067's build-order table: 0.8. The roadmap: X26 gains dormancy, wall and rotor holdups. The comment at
`application/jobs/model.py:26`. `decision-register.md`: one entry per subsection of §3.

## 8. Changes after review (2026-12-22, D08-F7-R2)

| Finding | Closed by |
| --- | --- |
| M1 a phase of zero amount | §3.2 "What a point does at a boundary", "At the event"; §0. New in this version: tracking is restarted from the phase that left, no flash needed; points are anchored at accepted states |
| M2 one-sided locator | §3.2 "Location": stop at a fraction of 1e-10, margin 1 %, c_loc 1e-10. New: a root past the step end means an ordinary step, no event |
| M3 root on the interpolant | §3.2: every trial is a solved step, so every watch function is read at a consistent state; A-10 |
| M4 ledger of order 1 | A-8; §3.6 |
| M5 no document for the level loop | A-3b; §3.7 with the complete example; WO1 (kinds), WO5, WO6b; SQ-F7-6 |
| Question 2 | §3.6: order 1 is a harness; what is fixed and what is open for order 1 to 5; `transient` declared until TX |
| S1 pins | A-1; §4, first paragraph; WO1 |
| S2 sliding | §3.2, the slide guard |
| S3 checkpoint | §3.4: chunk closed, first accepted step whose re-opening agrees, history rows with all columns |
| S4 PI | §3.3; SQ-F7-4 |
| S5 event at t0 | A-4 |
| S6 ledger and corrector tolerance | A-8: the holdup from its own row |
| Work orders | WO6 split; WO4 starts from the boundary table; S0 has SQ-F7-6; SQ-F7-5 left with dormancy |
| Questions 1 and 2 of the review | U-1 and U-2, both recommendations taken as defaults |

**After the check of the rulings (2026-12-24, LINE08-D08-F7-FIX;** `docs/reviews/F7-rulings-check.md`, closed finding by finding in `F7-rulings.md` section 8**).** Changed here: A-10 and A-11 (where Q1.R10
is amended, and Q1.A13 (e)); §3.2 (an event from the band is where the function leaves it, the bound on a location, refused trials, a refused new set, the slide guard, the memory of a crossing); §3.3 point 1; §3.4 (`events`); §3.7 (assigned
zeros, the conditions of the slide and of the level loop); WO6a; Q-8 and risk 4 in §6; §7. The outlet laws, the controller law, the order-1 step loop and every other clause of Amendment 1 are unchanged.
