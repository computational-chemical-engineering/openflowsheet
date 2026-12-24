# F6-REVIEW: independent review of F6's second half (`wp/F6-WO7`, 4b87cf7c)

Design lane, `reviewer`, 2026-12-22. Object: `git diff 6f732a43..4b87cf7c -- src` (54 files). Brief: `docs/briefs/LINE07-F6-REVIEW.md`.
Authority: ADR 0065; `docs/derivations/L07-SPEC1-rulings.md`; Q5.R9, Q5.R10, Q5.A11, Q5.A12. Not a sign-off; `reviewed` is not set.
Probes: `~/.cache/line07/f6review/p1.py` to `p11.py` with their logs (one core, thread pins 1). "Fault" below means planted in the
compiler, so present in the run and in the verifier's fresh compile alike. No fault below exists in the code at 4b87cf7c.

## Verdict

**Merge: yes, after three must-fixes (M1 to M3).** Every probed run without a fault that ended `VERIFIED` has the right state, with
one exception at trace flow (M1 b). What is wrong is the verifier's reach: three statements of a revision are still certified on the compiler's word, and a fault
in each gives a wrong answer that is `VERIFIED`. All three fixes are in `verify/` and need no compiler edit.

## Must fix

**M1. A `{derived}` specification is judged on the compiler's own X; the r/J remainder has no bound.**
`verify/specification_check.py:201-217`, `verify/v2_signal.py:83-88` (DECISION F6-WO7e-3).

(a) *Wrong stream.* `specification.<S>` reads `x[<S>~x[X]] - t - r/J`. Both x[X] and r come from the compiled `<S>#xform`, so nothing says X
belongs to the stream the revision names. Fault: `_derived` lowers `T_out` (S6) on S8 and `T_8` (S8) on S6. Result: `CONVERGED`,
**`VERIFIED`**, T(S6) = 443.15 K where 515.15 K is specified, T(S8) = 515.15 K where 443.15 K is specified. No row fails. This is FINDING
F6-WO7c-F1's hole, closed by F6-WO7e for probes only. It predates this diff (VR-3), but every T-mode heater and flash rests on it.

(b) *Remainder.* |r| is bounded by the row's tolerance (1e-6 W); r/J is not, and J scales with the flow.

| case (`_pid_loop`, sp 530 K, out_max 14.1 MW x k, feeds x k) | C1~s - T(S6) | `signal.C1` | status |
| --- | --- | --- | --- |
| k = 1e-4, no fault | -7.7e-11 K | -7.7e-14 | VERIFIED |
| k = 1e-4, X-form row x 1e-3 | **-2.0e-4 K** | -7.7e-11, pass | **VERIFIED** |
| k = 1e-7 (EDC 3.4e-5 mol/s), **no fault** | **-2.0e-4 K** | -7.7e-11, pass | **VERIFIED** |
| k = 1e-8, X-form row x 1e-3 | -0.32 K | -2.0e-4, fail | FAILED |

So it is reachable, also without a fault: the row certifies a signal to 1e-9 K that is 2e-4 K off. At the registered flows it is not: a
scale of 1e-3 to 1e-5 leaves 0 K error and `VERIFIED`; 1e-6 and below is `UNVERIFIED`. Here the correction's second-order term catches
larger errors (last row); with a constant c_p that term is zero and nothing would (derived, not run).

*Smallest correction.* (i) Take r/J out only when |r/J| <= `KIND_TOLERANCE["temperature"]` (1e-6 K; a stated 1e-6 for `vapor_fraction`).
Above it the probe's row keeps the raw difference and fails. In `specification_check` it must fail outright, because the uncorrected
x[X] - t is 0 there. (ii) The bound does not close (a). `specification_check` also needs the verifier's own X of the named stream: for T,
check (6)'s `StreamPoint.temperature` (no new flash); for `vapor_fraction` and routed outlets, `v2_signal._derived` or the drum's point.
Fail when |x[X] - r/J - own X| exceeds the same bound. A passing row keeps its value and tolerance, so no certificate digest should move.
Tests: the swapped-stream fault, and the k = 1e-7 case (no longer `VERIFIED`).

**M2. A `tracking` controller's equation is never read by the verifier.** `verify/v2_controller.py:102-109, 186-213`. `condition(tracking)`
tests only out in [out_min, out_max]; e = 0 rests on the fresh compile's `<pid>.pid`. Fault: the row is `sp + 5 - pv`. S6 ends at 520.15 K
against sp = 515.15 K, **`VERIFIED`**. The same inside a template on a heat connection (`U/Q1` set by `U/P-1`): U/O1 = 325 K for sp = 320 K,
**`VERIFIED`**. DECISION F6-WO7b-13 calls the two readings independent; that holds for the saturated claims only. *Correction:* under
`tracking`, `_check` also fails when |signed_error| > tau_pv (`Loop.signed_error` is already computed). Test: this fault.

**M3. What a parameter sink does inside the unit is not read.** `units_v2/signals.py` `sunk`; `v2_certificate.py` `UnitTerms.parameter`
(read for `p_spec` and `eta` bounds only). Fault: the sunk parameter is read as half its signal. `C3~s` = 1756300 Pa into
`E-101.pressure_drop`, applied drop 878150 Pa, **`VERIFIED`**. *Correction:* for a run with a parameter sink, the verifier compiles once
more with those signals' sinks removed and each sunk parameter pinned at x[`<c>~s`]; every unit row must equal the first fresh compile's at
`x` within its tolerance (a row `sink.<c>`). That path uses no `sunk`. No run without a parameter sink changes.

## Should fix (0.7 if cheap; else a stated limit and a 0.8 item)

- **S1. Two loops that interact can miss their solution.** `phase/contract.py:745-771`. `visited` is kept per controller, so one that must
  return to `tracking` after another moved is refused it. Q5.R9's "three attempts suffice" is an argument for one loop. Simulation with
  the real `controller.transition` (pv = Gq, G = [[1, +-c], [+-c, 1]], 20000 draws each): 438, 1223 and 2133 draws at c = 0.2, 0.5, 0.8 end
  `ACTIVE_SET_CYCLING` although a rest point exists. Resetting the other loops' `visited` on each move, and ending on a repeated joint regime:
  0 misses, at most 5 attempts. Not shown on the full route. Failure is typed, never `VERIFIED`.
- **S2. A saturated loop whose state lies across a phase or root boundary from sp fails.** E-101, sp 560 K: out_max 1, 5, 7 MW `VERIFIED`;
  9, 12, 14.0, 14.2 MW FAILED. sp 300 K: out_min 2, 7 MW `VERIFIED`; 8.5, 13.9, 14.3 MW FAILED. The unexplained 535.156 K is most likely the
  temperature where the cubic's liquid root vanishes: runs from 536, 545 and 560 K all stop at 535.155 to 535.156 K, H(T) of the heater
  is smooth there, and Peng-Robinson for pure EDC at S6's 2.63 MPa has three roots only between about 475 and 535 K. Newton stalls at the
  wall. Proposal: a restart by `controller_regime_changed` opens from the route's start with `out` at the limit, not from the tracking state.
- **S3. An untyped error after admission says `compiled`.** Two material streams on `E-101.inlet`: `v2_admission` gives `compiled`, the run
  raises `ValueError: too many values to unpack`. Older than this diff, but templates give a new way in (an exposed port already joined
  inside). `units_v2/binding.py:443` `_multiplicity_refusals` covers energy ports only; extend it to every port of multiplicity 1.
- **S4. A dormant probe without a controller** (F6-WO7s-F2) ends LINEAR_SOLVE_FAILED. `v2_controllers.py:264` `dormant_reads` already has the
  refusal; it collects `pv` reads only. Collect every derived probe.
- **S5. `LinAlgError`** (F6-WO7e-F1): not reproduced here. `phase/stability.py:262` is an unguarded `eigh`, a candidate. An untyped exception
  from a run breaks the typed-refusal rule; map it to the point's refusal.

## Rulings

1. **Wrong answer `VERIFIED`:** yes, by M1 to M3. Faults caught, by the committed tests and the record (not re-planted here): energy sign,
   probe target, saturated row, regime claim, specification sink. A dropped template override is not caught (ruling 2).
2. **Independence.** `v2_energy` takes the connections as written and `x`: independent. `v2_signal`: independent but for r/J (M1).
   `v2_controller`: M2. `v2_heat`: Q from `x`, T from check (6) and the bound claims, intervals from the manifest through the route's
   `heat_intervals`, which nothing else checks; accept. All four, and every other check, read the **flattened** document. **Nobody checks the
   flattening:** with `_Flattener.override` dropped, feed T stays 340 K for an authored 360 K, `VERIFIED`. Accept for 0.7 as a manifest
   limitation, since the flat-twin tests and the engineer's 56-case sweep cover the present code. 0.8: a second reading in `verify/`, and the
   flattened document's sha256 in the certificate.
3. **Controllers.** Accept F6-WO7b-1 (closure at tolerance), -10, -11, -12, -14, -15, and -9 for one loop. F6-WO7b-13: M2.
   **Q-F6-WO7b-E:** the contract should re-test the rows after `settle` and not report CONVERGED when one is out of tolerance (out_min
   8.5 MW: CONVERGED with `C1#xform` at -5.97e6 W). That changes numerics; the verifier fails it closed, so 0.8 with a stated limit. A sink
   into a dormant stream's T specification: `VERIFIED`, the specification asleep. A loop that drives heat into a dormant receiver:
   SPECIFICATION_CONFLICT, typed.
4. **Dormancy.** F2: S4. F1's beta = 1 start: 0.8, stated limit (it ends FAILED). F1's `LinAlgError`: S5. Energy connections: accept.
5. **Templates.** Accept F6-WO8-1 to -4. A replay without the template is `inspected` with `rerun_unsupported(template_unavailable)`: honest,
   acceptable for 0.7; embed templates in 0.8. **Slot 7 is ready to be registered as D13** (FR.3: E-F6-11 met; the E-F6-15 column was built
   from the shape unchanged), with the text below.
6. **Expressions.** Accept, F6-WO3b-2 included. Nothing in `src/` outside the package imports it: no use is admitted.
7. **`transversal.py`.** Correct by reading: levels rise strictly along a path, and `untried` bounds a phase by O(n + nnz). 4000 random
   rectangular patterns against `maximum_bipartite_matching`: 0 differences, 2286 deficient. The guard's test and message are unchanged.
8. **Other decisions:** I accept all listed. F6-WO7d-8 is sound: the registered hash is kept and the four removed lines are each asserted.
   The runs near 535.156 K: S2.
9. **Exits.** On the tests present and the 5990-pass run (not re-run by me): -2, -3, -4, -7 to -14, -16, -17, -18, -20 to -22 have evidence;
   -14 for one loop. **-15 is a miss.** -1 and -19 are F6-WO9a's; -5 and -6 are judged under L07-SPEC1 section 2, not here. Manifest
   limitations: E-F6-15's miss with its numbers and N = 100; the 1e4-variable probe not buildable; the flattening not verified; replay needs
   the local template; S1, S2 and Q-F6-WO7b-E; S3 to S5 if left open; `heat_direction` has no row for the component separator or `work-v1`.
10. **Tests.** The regime tests alter claims and the closure, never the tracking row, so they pass with M2's fault. The parameter-sink test
    checks one state and no fault. No test plants a fault in a derived specification's stream. Complexity: the `Q`/`W` slot map is written
    three times (`v2_signal._SLOTS`, `v2_energy._FIELDS`, `specification_check._subject`); note only. Code health 6f732a43 to 4b87cf7c: debt
    584.00 to 558.90; the 9 failures shown are `repo-layers` lines, of the kind DECISION F6-MM-2 explains.

## ADR text owed (one amendment of ADR 0065)

- **D2, parameters and signal ports:** "`quantity_kind` may be `from_port` on a signal port, a parameter or a row of a unit without a
  material port: the kind and dimension are the connection's, bound at compile."
- **D2, `coverage`:** "`feed` is required of a unit with a material port and absent otherwise; such a unit is crossed with `mat-v1` only and
  its admitted triples carry `no_material_case` (D16)."
- **D2, validation:** "`out_min > out_max` is `parameter_quantity_invalid(<instance>, out_min)`. A second connection on a port of multiplicity
  1 is `port_multiplicity_unsupported(<c>, <port>)`." (Energy ports today; every port with S3.)
- **D4, D10, ADR 0062 D9:** L07-SPEC1 section 1.9 as written.
- **D10, probes:** the sentence of section F6-WO7e, with "less the X-form row's remainder at first order" followed by "when that remainder is
  at most 1e-6 K (1e-6 for a vapour fraction); a larger one fails the row. A `{derived}` specification is compared with the verifier's own
  value of the stream in the same way."
- **D10, sinks:** "For a parameter sink, a required row `sink.<c>` compares the unit's rows with those of a compile that pins the parameter at
  x[`<c>~s`]."
- **D10, controller:** "Integral action is the structural choice `law: pi`; `law: p` is `mode_unsupported(steady, proportional_only)`. Q5.R9's
  inequalities are read at the certificate tolerance of the signal each bounds. The verifier's row
  `phase_admissibility.<pid>.controller_regime` judges the claimed regime's equation and inequality from `x`. A `pv` on a derived quantity of a
  dormant stream is `inactive_phase_read`. Q5.R9's attempt count holds for one loop." (With S1: "a move of one controller clears the
  others' visited regimes; a repeated joint regime ends the search".) Q5.R9 needs the same note.
- **D11:** "`port` names an energy port. A connection with an end that declares no interval, and a `work-v1` connection, have no row.
  `zero_flow` is read before |Q| <= tau_Q. Curves exist for a `VERIFIED` run only."
- **D12 and the catalogue:** L07-SPEC1 section 6.4 as written; "names are bound by the use".
- **D13:** "`model.id` of a template instance is `template`. A template's convention, component set, thermal coordinate, phase-order keys and
  default method equal the outer revision's; its definitions and reaction sets are a subset, by id and body; else
  `construct_unavailable(template_<member>:<instance>)`. Depth above 8 is `construct_unavailable(template_depth:<instance>)`; a parameter not
  exposed is `parameter_unsupported`. `sources` holds one row per template instance. A flattened revision never lowers to v1. The
  certificate judges the flattened revision. A bundle embeds no template: a replay without it is `inspected`."
- **D19 (and ADR 0062 D13):** L07-SPEC1 section 3.5, templates in the registered list.
- **New codes and ids:** `expression_kind_mismatch`, `controller_regime_changed`, `controller_regime_open`, `controller_regime_unknown`,
  `controller_tolerance_missing`; check ids `signal`, `sink`, `controller_regime`.

## Not established

- The wide suite, F0 and the generators were not run. Exits are read from the tests present and the record.
- Read in part or not at all: `heat_curve`, `v2_start_order.py`, `reactivation.py`, most of `binding.py`, the pins and their count proofs.
- My planted by-port `sigma` did not take effect (wrong patch point); that fault rests on the committed tests.
- S1 is a simulation of the contract's rule. S2's cause is inferred from a pure-EDC cubic, not from the solver's trace.
- No probe ran on `cubic` or IAPWS methods beyond the heater case's own, nor with more than one template level.
