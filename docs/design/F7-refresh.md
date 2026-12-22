# F7 refresh: ADR 0066 against what 0.7 built, the amendment text, the forced decisions and the work orders

**Status:** design note, 2026-12-22 (LINE07-D08-F7, design lane `architect`). Not an ADR: §2 is the text to put into ADR
0066 before its acceptance card. **Code read:** `wp/F6-WO7` at ab7760b0f (F4, F5 and the F6 base are on `main`; the F6
head is not). All `file:line` anchors are at that commit, under `src/openflowsheet/` unless a path is given.
**Reader:** an engineer who has seen neither the brief nor the conversation. ADR 0066 stays the authority for everything
this note does not name.

## 0. Problem, scope, invariants

**Problem.** ADR 0066 (F7: dynamic problems, run kinds, job resume) was written on 2026-11-05, before F4 (property
methods), F5 (phase-attempt contract) and F6 (`units_v2`, `std.*`) existed. 0.8 opens with F7, and TX (the transient
package) builds on it. This note says which premises fell, gives the replacement text, takes the decisions the code now
forces, and orders the work.

**In scope:** the problem layer for dynamics, the step loop at fixed order 1, events, re-initialisation, ledger, run kinds,
`submit_run`, trajectory and checkpoint artifacts, job resume. **Out of scope (TX):** BDF orders 2 to 5 and step-size
control, the dynamic `std.*` variants, co-simulation, `forced_replay`, the public `transient` route, dead time.

**Invariants no work order may break.**

- I1. `G(x, x') = F(x) - M x'`, M a constant 0/1 selection, one row and one column per differential state. Balance rows are
  written inflow minus outflow (ADR 0008 D3.3), so `x'_c = F_r(x)` for each pair (r, c). The dynamic problem is therefore a
  *semi-explicit* DAE: `x_d' = F_D(x)`, `0 = F_A(x)`.
- I2. A steady run takes no new code path: no wrapper, no changed default, no extra evaluation.
- I3. Same inputs, build and platform give the same bits (ADR 0080 D2). A resumed run gives the bytes of the uninterrupted
  run.
- I4. No state point is evaluated for a label or for an empty holdup.
- I5. Time never enters `EvaluationContext`, a unit or a property call.

**Established / assumed.** Established by reading the code: every row of §1. Established by a run (one core, scripts in
`~/.cache/line07/d08f7/`): the PI result in §3.3 and the IDAS result in §5. Taken from module docstrings and *not* run:
that a two-phase point evaluated at its frozen set beyond disappearance returns negative amounts (`phase/contract.py`
"Screen"), and that a one-phase point may instead be refused there. F7-WO4 tests both first.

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
| 24 | D8 `transfers`, D13 trajectory, D15 ledger | Nothing built. D15 asks for `net_inflow` and `sources` apart, but a compiled row gives only their sum | S, E (A-8) |

## 2. Amendment text (to insert in ADR 0066 as "Amendment 1")

> **Amendment 1 (Proposed 2026-12-22): ADR 0066 on F4, F5, F6 and F8 as built.** Read "0.7" as "0.8" throughout. Design
> note: `docs/design/F7-refresh.md`.
>
> **A-1. Identity (header, D4, Migration proof, D17, E-F7-12).** v1 problems: every metadata document, structure document
> v1 and `model_version` is byte-identical, `differential_map` absent. v2-compiled steady problems: the structure document
> v2 is identical except its `compiler` source, whose self-hash covers modules F7 edits; the move is one registered re-pin
> under ADR 0080 D4 at F7's merge, with every state, certificate verdict and discrete result equal. "Frozen" reads as ADR
> 0080 has it until the 0.9 rehearsal.
>
> **A-2. The function an integrator uses (D1, D4, D6).** For a v2-compiled problem, F at an opening is the residual of
> `phase.contract.CompiledProblem` (declared rows with the opening's label, regime and routed rows in place), and the
> Jacobian and pattern are its. Three square operators over that one object, with the same rows, columns and column scales:
> *steady*, the object itself; *held*, each differential row r replaced by `x_c - x*_c`; *step*, each differential row
> replaced by `F_r(x) - (a x_c + psi_r)`, where `x'_c = a x_c + psi_r`. The steady solve and every (re-)initialisation run
> the attempt contract; the step corrector does not.
>
> **A-3. Holdups in the compiler (D2, D4, ADR 0065 D1, D2).** A dynamic unit is a separate manifest (`variant_of`, `modes:
> ["dynamic"]`) whose holdups are owned variables `~N[..]`, `~A[..]`, `~U`, `~K[..]`, `~r[..]`. Mode is per instance.
> `state_points[].amounts` gains `{holdup: <cv>}`: the volume's `~N` columns in carried order; extensive outputs of such a
> point are contents (J, m3), not flows. `ContributionV2` gains `differential_pairs`, `discrete_states`, `event_functionals`,
> `transfers`, `zero_holdup_forms`, all default `()`. D4's `holdup_column_missing` rule is replaced: D5's binder
> takes the dynamic variant of every instance that has one, unless the scenario names it in `quasi_steady`; every instance
> that stays steady, named or without a variant, is reported (`quasi_steady_unit(<instance>)`, notice).
>
> **A-4. Discrete coordinates, time inputs, programs (D5, D9).** Two classes. *Assigned* states (a mode, a valve, a recipe
> segment) are integers changed only by event actions; they are the F1 coordinate `discrete_state`, adjacency declared by
> the owner. *Implied* coordinates are F5's and F6's (`phase_set`, `zero_flow_form`, `phase_routing`,
> `controller_regime`): the contract decides them at an opening, and between openings each is held and watched by a
> *generated event* `implied:<coordinate>:<subject>`, assignment `{from, to}` in the coordinate's rendering. Both classes
> are R0. Note §3.2 fixes location and opening. A dynamic problem is evaluated by the parametric twin; a time input
> writes the twin's parameter vector (block inputs are variables only, so no property block changes). An event function is
> an expression document or a built-in program.
>
> **A-5. Dormancy (D6; ADR 0065 D7).** The coordinate is the existing `zero_flow_form`, trigger `{holdup: <cv>}`. A
> zero-holdup form swaps algebraic rows only (`manifest_invalid` otherwise; the fixture `drum-holdup-dynamic.json` is
> corrected). Its labels may also have `field: "P"`, label `zero`: an evacuated volume is at vacuum. While dormant the
> differential rows stay and their residual is exactly `+0.0`.
>
> **A-6. Index and start (D5, D7).** The matching uses the opening's pattern. `steady_at_t0` whose F has no perfect matching,
> or rcond1 below tau_idx, is refused `initial_state_undetermined(<columns>)` (a level nobody controls), never regularised.
>
> **A-7. Run kinds (D10, D11).** `job_operation: "solve" | "optimize" | "run"`. `simulation` routes: `steady-eo`,
> `steady-legacy`, `steady-coupled`, `steady-compiled` (solve path `v2_compiled`). `optimization`: implemented,
> `job_operation: optimize`; `submit_run(optimization)` creates the job `submit_job` creates.
>
> **A-8. Ledger (D15).** For row r of column c per accepted step, the total booked is `h F_r(x_new)`. `net_inflow` is the
> signed sum of the volume's connection amounts (for the energy holdup, of `m h`), read from the layout; `sources` is the
> total minus `net_inflow`. Closure does not depend on the split.
>
> **A-9. Checkpoints and resume (D14; ADR 0078 Q1).** Note §3.4: a checkpoint holds canonical inputs, never caches; the
> running job re-opens at each checkpoint, so a resumed run and an uninterrupted one agree bitwise. F7 builds resume for
> `transient` (internal until TX) and `optimization`. `resume_from` on `simulation` is refused
> `checkpoint_unsupported(simulation)`.
>
> **A-10. The step loop (D16).** The test-only integrator is replaced by `src/openflowsheet/dynamic/stepper.py`, BDF at
> fixed order 1, not reachable from any public route. TX extends it to orders 1 to 5 with error control.
>
> **A-11. PI controllers (D2 (b)).** Note §3.3 (after the ruling SQ-F7-4). §9.6 of the target architecture ("integration
> frozen while saturated") is replaced by back-calculation with tracking time tau_i.
>
> **A-12. New codes:** `quasi_steady_unit` (notice), `initial_state_undetermined`,
> `event_location_failed`, `checkpoint_unsupported`, `holdup_kind_builtin_only`. Withdrawn: `holdup_column_missing`.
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
revision's enthalpy convention, so no second datum exists. The mode loop, the declaration check, raw-read recording and
the zero-flow labels are reused.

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
| **A. One signature per step; a change of any implied coordinate is a located event; the contract runs only at (re-)initialisations** | **Chosen.** R0 event order, a smooth F inside a step (so BDF orders above 1 are valid for TX), no restart loop per step |
| B. Each step is solved by the contract, which may change the set inside the step | Rejected as the rule: simple and conservative, but no event instant, a step solution that jumps with the set (outlets switch at `phase_routing`), and history across a kink |
| C. Smoothed switching | Rejected: changes the model and removes the certificate's meaning |

**Inside a step** the corrector evaluates the step operator at the held opening. The screen is off.

**After the corrector converges**, evaluate the watch functions at the new state. Any violation means the step holds an
event, unless its root lies past the step end.

| Coordinate | Function g (admissible: g >= 0) | Location |
| --- | --- | --- |
| `phase_set`, slot leaves | the slot's total amount | two-sided if evaluable past zero, else one-sided |
| `phase_set`, slot appears | the tracked indicator iota_p (F5) | same |
| `phase_set`, slot `indicator_untracked` | the stability test's yes/no answer at the accepted state | bisection |
| `phase_routing` | equality of the recomputed and the held assignment | bisection |
| `controller_regime` | §3.3's unclamped output against the limit | two-sided |
| held mass (`empty`, D5) | sum of M_c N_c | one-sided (a negative holdup is an invalid trial) |

*Two-sided:* Illinois on the linear interpolant of the step, to tau_loc = 1e-14 (|t| + |h|) (Q1.R10). *One-sided:* all trials
start from the same accepted state. With valid trial steps h1 < h0 and `g > 0` at both, the estimate is
`hs = h0 - g0 (h0 - h1)/(g0 - g1)`; try `hs - tau_loc/2`; an invalid trial is replaced by its midpoint with the best valid
one; stop when `hs - h_best <= tau_loc`; the event is at `t + h_best`. Cap 60 trials, then `event_location_failed(<event>)`.
*Bisection:* between the last admissible and the first inadmissible step, to tau_loc. A corrector refused by a point
(`DomainError`, `SetChangedError`) with no sign change found is bisected on "evaluable"; its event asks the kernel.

**At the event** (one group, Q1.R10): apply the actions, then solve the *held* operator with `phase.contract.solve` at a
**prescribed signature**. New argument `opening: Mapping[(coordinate, subject), value] | None = None`; `None` is today's
code path, statement for statement. For `phase_set` a new `MaterialModel.open_at(point, inputs, signature)`:

1. *Slot leaves:* build a `ClaimedState` (ADR 0081) from the last evaluation without that slot, and use `open_claimed`.
2. *Slot appears:* the same with the incipient phase added at amount 0 and the indicator's trial composition.
3. If the claim is refused, run the unrestricted flash. If it returns the pre-event set, keep the prescribed set only when
   |g| is within the floor band; else the run ends `event_chattering(<event>)`.

`used` and `visited` (cycle detection) belong to one `contract.solve` call, so a set may recur later in a run.

**A new-born watch function.** After a group, functions appear that had no value before it (iota of the slot that left).
Q1.R10 defines only "exactly zero is masked" and "crossed relative to its pre-group value". *Default until SQ-F7-3 is
ruled:* a new-born function counts as admissible. Within 10 D2.2 floors of zero it is masked until it leaves the band; if
it leaves on the inadmissible side it fires there. Outside the band and inadmissible at t*, the kernel is asked and its set
is a further group at t*.

**What it can break.** The contract is shared with every compiled steady solve, so the edit is one argument and one branch
at `_open`. **Steady bit-identity:** `opening=None` everywhere; F0, the compiled pins and `tests/f5`, `tests/f6` contract
suites unchanged, with equal Newton and flash call counts.

### 3.3 The integral state of a PI controller

Today `std.pid` has structural `law: p | pi`, a dimensionless unused `gain`, limits and `action` (sigma = +1 reverse, -1
direct). The dynamic variant (built by TX, tested as a probe in F7) keeps every parameter and adds `tau_i` (s, > 0),
`pv_span` (pv's kind, > 0) and `out_bias` (out's kind). Signed gain `K = sigma * gain * (out_max - out_min) / pv_span`
(the span form: `gain` stays dimensionless, as F6 declared it; `gain > 0`).

- State `~r[integral]`, kind pv x time, a `state_rate` column. It is not conserved and never in the ledger.
- Unclamped output `u = out_bias + K (e + r / tau_i)`, `e = sp - pv`.
- Regime `tracking`: rows `r' = sp - pv` and `out - u = 0`.
- Regime `saturated_*`, with u_lim the limit: rows `r' = (u_lim - out_bias)/K - r/tau_i` and `out - u_lim = 0`.
- `law: p` has no state: `out - out_bias - K e = 0`, clamped the same way.

**Why back-calculation and not a frozen integral.** The saturated rate is `e + (u_lim - u)/K` with u inserted.

1. At `u = u_lim` both regimes give `r' = e`, so u' is continuous and a crossing persists. With a frozen integral u' jumps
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

*Rejected:* the velocity form (needs pv'); `out` itself as the state (loses the proportional part); one regime with a
smooth clamp. *Can break:* nothing steady; `std.pid`'s manifest is untouched. This is controller semantics, so SQ-F7-4 has a
`specifier` confirm it; the default is as written.

### 3.4 What a checkpoint holds

| Option | Verdict |
| --- | --- |
| A. Serialise the solver's state (point faces, tracked trial phases, warm starts, LU factors) | Rejected: private Python objects, large, tied to the build, no canonical form |
| **B. Canonical inputs only; the running job re-opens at every checkpoint** | **Chosen** |
| C. Canonical inputs, resumed run equal only to a tolerance | Rejected: loses the one cheap falsifier of resume |

**Why B works.** `MaterialModel.open` is documented as a cold flash and clears the point's caches (`material/model.py:692`,
`:726`), so its result is a function of its inputs; WO8's byte comparison is the test of that. If the running job calls it at the checkpoint state and drops its LU factors, both
continuations start from the same state. *Write rule:* save the openings (`openings`), re-open every point; if a signature
differs from the held one (a state near a boundary), `restore_openings`, write nothing and try after the next accepted step.
*Cadence* is a run input (`checkpoint_every`: accepted steps, default 100) recorded in the run documents, because
re-opening moves the last digits of what follows. A checkpoint is also written after every event group.

**`transient` body** (preview): `t`, `x`; step size, order, the last k differential columns; the full rendered signature and
assigned states; masked event ids; ledger partials; accepted-step and event counters; the index of each time input's
segment. Float vectors are `ieee754-be-v1`, base64 in the JSON. No scenario: the envelope pins it by SHA.
**`optimization` body:** `{completed: [{start, bundle_sha256}], next_start}`; completed starts are reused after their
bundles' hashes are checked. **`simulation`:** none (§6 Q-1).

**Resume** is a new job (J6). `resume_from` names a `run_checkpoint` artifact *of the same project*; its path is resolved
through the store and contained in the project root (ADR 0020 D7). Any differing envelope field refuses
`checkpoint_incompatible(<field>)`, `compiler` self-hash included. *Can break:* the `optimize` request gains one nullable
member, absent from the canonical bytes when null, so stored requests and idempotency keys do not move.

### 3.5 Scales of the holdup columns

Kinds `amount`, `energy`, `volume` and the rate-state kinds need nominals, tolerances and D2.2 floors. **Decision:** a
separate policy document `F7-dynamic-v1`: `F6_COMPILED_V1`'s entries unchanged, plus `amount` = molar_flow nominal x theta,
`energy` = heat_rate nominal x theta, with one registered `theta = 100 s`; `volume` = 1 m3; a rate state = its kind's nominal
x theta. *Rejected:* scales from the initial state (identity would depend on it); adding kinds to `F6_COMPILED_V1` (its
hash is in steady runs). theta is a fact to check: WO6 logs rcond1 of the scaled algebraic block at theta = 1, 100, 1e4 s.

### 3.6 One step loop

**Decision:** write the loop once, in `src/openflowsheet/dynamic/stepper.py`, at fixed order 1. Order selection and the
error test are one function (`next_step`) that TX replaces. *Why:* events, held solves, ledger and checkpoints are the hard
part and are order-free; the Q1.A11 to A13 probes have solutions linear in t, which BDF1 integrates to roundoff, so they
test this logic without truncation error. *Risk:* it could be mistaken for a transient capability; `transient` stays
`declared` and is refused `run_kind_unavailable`.

*Corrector:* start from the last state (differential columns extrapolated); Newton with a fresh Jacobian and SuperLU (ADR
0004 options); stop when `max|dx/s| <= 1e-13 (1 + max|x/s|)`, or when the scaled residual is <= 1e-12 and dx no longer
falls; cap 10, then halve h. TX adds Jacobian reuse.

## 4. Work orders (`wp/F7`; base: `main` after F6 merges)

Sizes are engineer context. Lanes A (1, 2, 3, 4, 5, 6) and B (1, 7, 8) can run in parallel after WO1. Every order also runs
F0, the surface suites, `codehealth diff` (no unexplained rise) and whole-tree ruff.

| # | Work order | Files | Acceptance (numbers) | Lane, size |
| --- | --- | --- | --- | --- |
| S0 | Rulings SQ-F7-3, -4, -5 (§6) | `docs/derivations/F7-rulings.md` | each ruled, one falsifier run each | `specifier`, 100k; before WO4 |
| 1 | **Kinds, metadata, map type** | below | below | Opus, 90k |
| 2 | **Dynamic contributions in the compiler** | `units_v2/{types,manifest,compile,binding}.py`, new `units_v2/holdups.py`, `compile/{spec,structure_v2}.py`, manifest-v2 schema, fixture correction; probe tank in `tests/f7/probes.py` | E-F7-1; E-F7-2 (0 differing bits on shared rows); E-F7-3; M's entries exactly 1.0 on the map, 0 elsewhere; `std.pid`, `std.flash` declarations byte-equal; A-1's steady comparison 10/10 | Opus, 140k |
| 3 | **Operators, index, rank** | new `dynamic/{operators,index}.py` | E-F7-4 (Q5.A13 (a) to (f)); held solve leaves every differential column bit-equal; step Jacobian against complex-step or central differences <= 1e-6 relative; uncontrolled level gives `initial_state_undetermined` naming the holdup column | Opus, 110k |
| 4 | **Prescribed openings and watch functions** | `phase/contract.py`, `material/model.py` (`open_at`), `units_v2/controller.py` (`unclamped`), new `dynamic/watch.py` | first: the two assumptions of §0 tested at C = 1 and C = 3; opening at a saved signature reproduces the residual bitwise at 20 states; both sides of a bubble and a dew point open at the prescribed set; steady suites with equal Newton and flash counts | Opus, 140k; needs S0 |
| 5 | **Scenario, events, inputs, programs** | new `dynamic/{spec,events,inputs,functional}.py`; `dynamic-scenario`, `functional-program` schemas; policy `F7-dynamic-v1` | E-F7-11, E-F7-13; twin residual at t0 bit-equal to the pinned backend's; recompiles 0 over 5 segments; missing floor gives `event_floor_unregistered` | Opus, 130k |
| 6 | **Step loop, ledger, probes** | new `dynamic/{stepper,ledger}.py`; ledger schema; probes: vessel, wall, rotor, two-phase drum, PI loop | E-F7-5: t_d = 100 s to 1e-9, defect <= 1e-8 kg, T = 420.0 K to 1e-10; E-F7-6; E-F7-14; ledger closure <= 1e-12 x n_steps scaled; PI entering and leaving saturation: 2 switches; phase-event instant against IDAS (§5) falling at first order over 3 halvings of h | Opus, 150k (split at the drum if the cap nears) |
| 7a | **Run-kind and route registries, schemas** | registry payloads and seeds, `job`, `validation-report` schemas, catalogue | 8 kinds listed; each declared kind refused typed | Sonnet, 90k |
| 7b | **`submit_run`, operation `run`, resume member** | new `runs/{registry,submit}.py`, `application/{operations,job_requests}.py`, `jobs/{model,runner}.py`, Amendment 11 of ADR 0019 | E-F7-8 (10/10 revisions equal `r0_sha256`, `state_sha256`, certificate bytes); stored `optimize` requests keep their SHA | Opus, 130k |
| 8 | **Trajectory, checkpoint, resume** | new `dynamic/{trajectory,checkpoint}.py`, schemas, `optimize` resume in `jobs/runner.py` | E-F7-9, E-F7-10; resumed trajectory chunks byte-equal to the uninterrupted run's from 3 checkpoints (one just after an event); `optimize` killed after 2 of 4 starts recomputes 2; a path outside the project refused | Opus, 130k; transient part after WO6 |
| 9 | **Close-out** | evidence manifest and its harvest rows, the one registered re-pin, support matrix, docs | every E-F7 met or recorded as a miss; CI four legs; F0 on `main` | Sonnet, 80k |

One `reviewer` pass after WO8. Then TX.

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
7. Catalogue entries for the two codes.

*Not in WO1:* the compiler, `dynamic/`, any unit.
*Acceptance:* E-F7-7. All v1 corpus metadata documents byte-identical (print n, 0 differing). On 10 v2-compiled cases
(all of them if fewer; print n) the structure documents are equal after removing the `compiler` source and every
`state_sha256` is equal. Round trip of a
document with a map, one invalid fixture per reason in item 2. `scripts/registry_builtin.py --check`, F0 `--check` and the
surface suites pass; the registry digest move is registered in the same commit (`without_<pkg>` pattern).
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
- *Compiled code:* none in F7. Measure in WO6 first: property points and SuperLU are expected to dominate, and both are
  already outside Python's loop overhead. TX decides from the profile.
- *Method source for TX (fast lane):* the published DASSL/IDA fixed-leading-coefficient BDF; no derivation is needed.

## 6. Questions, risks, defaults

| Id | Question | Needs | Default (work proceeds on it) |
| --- | --- | --- | --- |
| **Q-1** | Must a plain `simulation` job resume mid-solve in 0.8? ADR 0078 plans it on D14; this note builds `transient` and `optimization` only. Reason: a steady solve is short, and a warm start (ADR 0070) already restarts one from a solved state | **the user** (scope) | No; refused `checkpoint_unsupported(simulation)`. The envelope admits it later without a format change |
| Q-2 | The vented tank (an enthalpy holdup, ADR 0066 risk 2) before X25 | **the user** (scope) | Refused, as the ADR has it |
| Q-3 | Who owns run kind `study` (ADR 0066 risk 3) | **the user** (scope) | Declared and refused |
| SQ-F7-3 | The new-born watch function (§3.2) extends Q1.R10 | `specifier` | §3.2's text |
| SQ-F7-4 | PI anti-windup, and that Q5.R9's rest points are kept (§3.3) | `specifier` | §3.3's text |
| SQ-F7-5 | The value of P while a rigid volume is empty: `+0.0`, or the last pressure | `specifier` | `+0.0` |
| Q-4 | theta = 100 s (§3.5) | fact, WO6 | 100 s; change if rcond1 at another theta is 100 times better |
| Q-5 | What certifies a trajectory (`certificate_class: trajectory` is named, never defined) | `specifier`, before TX | TX: certify the algebraic block at t0, after each event and at t_end; ledger closure; corrector residuals recorded per step. F7 emits no certificate |
| Q-6 | Cost of the full stability test per accepted step on untracked slots | fact, WO6 logs calls per step | test every accepted step |
| Q-7 | Checkpoint cadence 100 | fact, WO8 logs the time share | 100; raise if above 5 % of run time |

**Largest risks.** (1) WO4: `open_claimed` was built for the verifier; a phase of zero amount may be refused there. The
fallback is rule 3 of §3.2, and WO4 tests this before anything is built on it. (2) `v2_compiled_run.py` has 2760 lines; TX
should start by moving `V2Problem` to its own module, a pure move.

## 7. Edits other documents need (the orchestrator applies them at acceptance)

`target-architecture.md`: 2.5 item 2 (two classes of discrete coordinate), §9.6 (anti-windup), §3 F7 (step loop in `src`,
job resume). ADR 0065: D1 (dynamic members), D2 (`{holdup: cv}`, forms swap algebraic rows only), D7 (label field `P`). ADR
0067's build-order table: 0.8. The comment at `application/jobs/model.py:26`. `decision-register.md`: one entry per
subsection of §3.
