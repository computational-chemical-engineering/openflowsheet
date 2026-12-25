# X13-REVIEW: independent review of the reactor units

Reviewer, 2026-12-25, brief `docs/briefs/LINE08-X13-REVIEW.md`, at c9e262625 (last code commit e150de867). Faults were put into a scratch clone only.
All runs are on TR09, one core. Cases are those of `tests/x13` unless stated.

## Must fix

**M1. An isothermal `std.pfr` can be VERIFIED at a temperature that is not its outlet's (V7, `verify/plug_flow_check.py:310`; `verify/v2_certificate.py:1734`).**
Nothing in the verifier ties T_R to the outlet. V7 marches at the T_R of the state; the row `iso` is judged by the fresh compile alone, which is the same unit code; the
energy balance closes because Q is free. *Input:* PF1 with N = 4, outlet T specified at 700 K, and `iso` reading the enthalpy flow of node 1 in place of the last node
(`std/pfr.py`, `_Rows.isothermal`). *Result:* CONVERGED, **VERIFIED**, no failing check, T of the outlet 700.0 K, T_R 589.947 K, CO2 0.2062 mol/s against 0.9502.
The row as built is right, so no result of today is wrong; but the certificate says something that nobody checked, and the check is what this package promises.
*Smallest fix:* where `one.temperature` is not `None`, one more row `isothermal.<unit>`: |H(ξ_N, T_R) − (Ḣ_I + Q)|, H from the check's own `_March.stage`, within the unit's
energy tolerance (`unit_tolerance`); with this fault as its test. *Tried* at N = 16: the difference is -5.8e-11 W for the right row and -7744.8 W for the fault, which without the row is VERIFIED too.

**M2. `std.pfr` with two reactions that use up the same component ends in an untyped `LinAlgError` (`application/v2_start_march.py:155-159`, `_at_rest`).**
The element's second start marches dξ/ds = V r(ξ), without the −ξ of a tank. Two reactions that stop together have a line of rest states, ∂r/∂ξ is singular there, its largest
eigenvalue is rounding of either sign, and `np.linalg.solve` raises. *Input:* PF6 (VERIFIED at N = 8) with its reaction declared twice at half k_ref: `LinAlgError: Singular
matrix` out of `run_v2_compiled`. At N = 32, where no second start is needed, it is VERIFIED at PF6's extent. Two parallel irreversible reactions do the same. Before ruling 7 this was the
typed `discretisation_unresolved`. The rulings say "two reactions in one `std.pfr`: not verified"; this is that gap.
*Smallest fix:* in `_at_rest`, no rest only where the growth is above 1e-9 of the largest entry of the slope, and Newton's step by least squares (`lstsq`, `rcond=1e-9`); and
`LinAlgError` in both `_newton`s of a plug flow (start and verifier) mapped to their typed failure. *Tried:* the split PF6 is then VERIFIED at N = 8 with PF6's extent 0.917492967, PF6 itself
keeps its state, and the irreversible pair is refused typed, as the single irreversible reaction is.

**M3. ADR 0065 note 14-1 states the opposite of the rule for ĥ and T, and less than the code does (text for the user's acceptance).**
"This holds for the label `zero` on `x` as for a label on `h` or `T`" is false. For a label on `h` or `T` the framework's rule C5 (ADR 0065 D7, `units_v2/forms.py` module text and
`label_rows`, `compile.py:1086-1088`) keeps the label and swaps the **specification's** row out. `docs/X13_DECISIONS.md`, X13-UNITS-VOID-LABEL, says so itself: "C5 alone would swap the
specification out". Only a label on an unindexed `x` variable is void (`without_void`). And "the next label of the form" is narrower than the code and Amendment 1-2, which pass the
row to the unit's next form as well. *Fix, text only:* "A label `zero` on an owned variable `x` that a specification fixes is void ... serves the unit's next label in declaration order,
also in its next form. A label on `h` or `T` follows C5 unchanged: there the specification's row leaves."

## Should fix

**S1. V3 has no test, and it is the only check that finds a species wrongly absent.** With one formable species (CO) taken out of the solver's S+, EQ3 converges to CO 0.0 and CH4 0.5726 (right: 0.4980);
the one failing check is `reaction_support.R`. With `missing` removed from that row (`verify/reaction_check.py`, `_reaction_checks`) `test_x13_verifier.py` (15) and `test_x13_units.py` (12) still pass, and
the name `reaction_support` occurs in no file of `tests/`. *Fix:* the fault above as a test, and one with a foreign species.
**S2. The cap of the step at half the growth time has no test.** With `step = min(step, 0.5 / growth)` removed (`v2_start_march.py`, `settled`) all 18 tests of `test_x13_second_start.py` pass. It matters: of 600 random
one-reaction tanks (Q2) 2 then end in `steps`. *Fix:* one such tank as a unit test of `settled`.
**S3. Amendment 1-2 gives a reason that does not carry the rule** ("because a specification is there in every pattern"); see Q3. *Fix, text:* say that it holds for `std.pfr` by its rows and that E-F6-9 must judge
every unit with a label on `x` in a specification set that fixes the variable.
**S4. X13-spec 2.5 says that a changed S+ is "reopened and the reopening recorded"; the record is not built** (`docs/X13_DECISIONS.md`, X13-WO3b-FIXED, says so). Build it or strike the words.

## Notes

- **N1.** `v2_compiled_run.py` asks `terms.model_id == CSTR` at three places (1635, 2065, the call of `repropagated`). A dynamic tank or X22 cannot have the second start without a change there; a manifest member or a method of the unit would do.
- **N2.** `PointRates` and `coefficients` (rates at a point with their slopes) are in `application/v2_start_march.py`; TX needs them below `application`. Their place is beside `std/rate_law.py`. The kernel `reaction/`, `units_v2/nodes.py` and the rate law are free of the units and can be used as they are.
- **N3.** `verify/rate_check.py` writes the rate twice, in `rate_at` (V7) and in `_judged` (V6): one place would do. The copies between solver and verifier (rate law, Radau matrix, K, S+) are meant and are apart; shared are the fresh face, `held_root` and `evaluate_state`, as elsewhere.
- **N4.** `material/model.py` grew from 2304 to 2704 lines against `main` (F7's part included), `v2_compiled_run.py` from 2716 to 2744. The first is due for a split before TX adds to it; not before this merge.
- **N5.** An irreversible tank at nearly full conversion (KC6's law without its reverse term, 500 K feed, V 1e6 to 1e12 m3) is right (CO falls as 1/V), UNVERIFIED for the relative number alone, and no notice says why.
- **N6.** Amendment 1-4 says "after a failed solve". It is after four outcomes (`v2_repropagation.RETRY`), not after `EVALUATION_ERROR` or a phase failure. One clause would say it.

## The questions

**Q1. A wrong state that is VERIFIED: one found (M1).** Own faults, on solver code, each in one process with the certificate:

| Fault | Result | Caught by |
| --- | --- | --- |
| `iso` reads the wrong node | **VERIFIED** | nothing (M1) |
| one species left out of S+ (EQ3) | FAILED | V3 only |
| `std.equilibrium_reactor` on the element basis (more reactions than declared) | FAILED | the point's binding (`state_point.R#rx`), check (3) |
| `node_h` at positions 1/3, 2/3, 1; duty -20 kW | FAILED | V7 |
| P 0.1 % off in the rates of `std.pfr` | FAILED | V7 |
| reverse orders 1 % off, `std.cstr` | FAILED | V6 `rate` |
| 0.1 % of the inlets' enthalpy lost, two feeds | FAILED | check (4) |
| no stability test in the kernel (VL1) | not converged | the outlet's own flash, before the verifier |

The last row means that I did not reach V4 with a state of mine; a wrong root and a local minimum of G were judged by reading (V4 runs F5's search over the amounts the reactions leave, at the claimed T), not by a run.

**Q2. The start rule is sound where it is claimed.** One reaction: `settled` on 600 random adiabatic tanks (reversible, exothermic, orders 1 to 3, no heat model of the program) ended at the first root of a dense scan in 600;
18 more at 1 - xi down to 1e-14 gave no false `exhausted`. Several reactions: nothing may be claimed but "a steady state on this path", and the texts claim no more. `exhausted`, `domain`, `steps` and `flowsheet` say what
happened on the path, and their texts are worded so; `flowsheet` is also given where the later start equals the first and no second solve is run, which is still true. The third start cannot change a run that converged: `repropagated` returns before it
unless the outcome is in `RETRY` and the second start gave nothing, it works on a freshly composed problem, and its result is used only if converged. The PFR's use of the march is M2.

**Q3. The freed-row rule is right for `std.pfr`, not in general.** With T_R fixed, `iso` holds the outlet's enthalpy h_O and `rx_energy` then holds Q: T_R, `iso`, h_O, `rx_energy`, Q is one chain, and the next label is on it. The code asks for nothing of the kind: it
passes the row to the next label in declaration order. With the pairs of `reactor_at_rest` in the other order (`iso` before `colloc`) the row would go to the label on xi, and `_owned_labels` raises an untyped `ValueError` (read, not run). It is safe today because only `std.pfr` has such a
label and the generator judges it with T_R fixed. Notes: 14-1 is M3. The exception of 14-2 meets its three conditions: (a) the unit's mole rows conserve mass, so a flowing inlet excludes an empty outlet; (b) with the inlet as trigger h_O would be left
undetermined, with the outlet the point reads a labelled h_O; (c) `test_note_14_2_a_run_presented_with_the_pattern_is_not_verified` (4 cases).

**Q4. Texts.** Of about 34 statements (Amendment 1-1 to 1-8 about 23, the notes about 11) I checked about 27 against code and rulings; the register's rows were not opened. Wrong: two, both in 14-1 (M3). Reason insufficient: one (S3). Imprecise: one (N6). The fifteen codes of 1-3 are all in the catalogue. Not decided: that the exit tests of
1-6 and 1-8 passed (taken from the closing run), 1-7's measure (read in the decisions log, not in the code), and "no result that converges now changes" (taken from the 17 and 14 unchanged cases and from the code path of Q2).

**Q5. Leave it off.** No code of it exists (searched `src/` for the name and for `rate_row`), so there is nothing to switch. It is certificate policy, its fact is missing (is a tank at a fold still flagged?), and the price of waiting is N5, which is a cautious status on a right state.

**Q6. Accept all three.** SHRINK: 1 - M >= 0.9 e^M0 (1 - M0) gives 1.4837 at M0 = 1/2 and rises, so M falls at every such step; the code (`descent.contracted`) is that formula, and no state is returned by it. SLACK: 1e-5 T serves the giving-up alone (`enthalpy.py:332`); acceptance is by K_p, the
stability test and the enthalpy at the T found, and V4 and V5 judge it again. The two controls: strict `xfail` with a reason is honest; the record already says that no test holds the width above 1e-9 T. Accept also, from their entries alone, WO3b-FIXED, UNOPENED, LAYER and WO3e-UNFORMED (F7's switch must keep refusing that column).

**Q7. Do the tests test?** Seven breaks, one at a time:

| Broken | Test | Result |
| --- | --- | --- |
| V7 without the order rule | A36 (A49 was not run) | fails |
| epsilon without 4/3 | A22 | fails |
| freed row not passed to the next form | A24 | fails |
| V6 indexes by the claimed root number | A47 | fails |
| third start with the tears as discarded | A50 | fails |
| step cap of the march | `test_x13_second_start.py` | **passes** (S2) |
| V3 without the missing species | `test_x13_verifier.py`, `test_x13_units.py` | **passes** (S1) |

**Q8.** N1 to N4. The layers are right: the kernel knows nothing of units; the four reactor checks import nothing of `reaction/`, `std/`, `units_v2/` or `application/`, only the material layer's evaluation and `held_root`.

## Not examined

The kernel line by line (`descent`, `enthalpy`, `slots`: read through the specification and three functions only); `material/opening.py`, `reacted.py` and the X13 part of `model.py`; `std/equilibrium_units.py`; the binder's refusals; the records and their vetting; the guide;
V4 on a wrong root by a run; two tanks in one recycle; machines other than TR09. Scripts and logs: `~/.cache/line07/x13rev.ukFL` (`faults.py`, `f3.py`, `f4.py`, `first.py`, `muts.sh`).

## Verdict

**The package may merge after M1 to M3.** M1 and M2 are about 15 lines each with one test; M3 is text and goes to the user corrected. S1 and S2 are two short tests and belong in the same order.
