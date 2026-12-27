# F7: the derivative in the column of a component that a volume does not hold yet

**Status:** ruled 2026-12-25, design lane (`specifier`), work order LINE08-D08-F7-ABSENT. Checked independently on 2026-12-25 (LINE08-D08-F7-CHECK3): sections 1 and 4 confirmed, four sentences corrected (section 10).
**Authority:** settles FINDING F7-WO2b-1 (`docs/F7_DECISIONS.md`) and says what an exact `+0.0` means in a dynamic run. It binds F7-WO2c (section 7), WO5, WO6a and WO6b.
**Consistent with:** ADR 0066 with Amendment 1 (D7, A-6); `F6GAP-rulings.md` section 3, which stays the rule for steady problems, unchanged; ADR 0001 D1.5; K03 section 5.3. No frozen interface changes.
**Values:** `docs/derivations/scripts/f7_absent.py` -> `f7_absent.json` (29 claims; refuses to emit when one fails; `--check` compares bytes; about 35 s; no OpenFlowsheet code). The JSON is the expectation, the numbers below are rounded. "Measured" marks a number from the package or from a scratch prototype of section 2 in it; it is not an expectation unless an assertion says so.

## 1. R1: the derivative exists, except where the entropy is fixed

A point holds amounts N_j > 0 of the present components in phases p with totals n_p, at (T, P). Component c has N_c = 0. The phase set is the opening's and is strictly stable, and **some active phase holds c** (its model admits c). Then a trace of c opens no phase: the tangent plane distance of a trial phase tends to the present components' own, which is positive, or to plus infinity (-ln x_c) if it holds a finite fraction of c. If no active phase holds c, any trace opens one (section 10), and there is no column: the last row of section 2's table.

**The entering amount.** ln phi_c is finite at n_c = 0. Equal fugacity n_cp phi_cp / n_p in all phases gives, with W_p = n_p / phi_cp (phi_cp at n_c = 0, W_p = 0 in a phase whose model does not hold c):

    d n_cp / d N_c = s_p = W_p / sum_q W_q ,      sum_p s_p = 1 ,   s_1 = 1 with one phase

The shares do not depend on the specification: every other change of the state multiplies n_cp = 0.
**The present components.** Take the system of `implicit_rows` at the state: unknowns u = (ln n_jp of the present j, then the free one of T and P), matrix J_u. The column of c has the right-hand side g_c, and du/dN_c = -J_u^-1 g_c, with

| Row | Entry of g_c |
| --- | --- |
| equilibrium of j between p and r | (d ln phi_jp/d n_c - 1/n_p) s_p - (d ln phi_jr/d n_c - 1/n_r) s_r |
| balance of j | 0 |
| specification sum_p n_p y_p = Y, y = h or v | sum_p (y_p + n_p d y_p/d n_c) s_p - dY/dN_c |

J_u is the matrix already factorised for the present components: one more right-hand side, no property call. Then dn_jp = n_jp du_jp, and dV, dU, dH follow by the chain rule with s_p in the place of dn_cp. With both T and P unknown (U and V fixed) the same g_c stands in the bordered system; a unit reaches it through its own columns (h, P) and closures, so nothing extra is computed for it.

| Fixed | One phase | Two phases | Where not |
| --- | --- | --- | --- |
| T, P | exists | exists | the matrix is singular: as many phases as present components plus one (A4), or an azeotrope of two phases |
| P, H (`PH`); U, V; T, V | exists | exists | |
| P, S (`PS`) | **does not exist** | **does not exist** | dT/dN_c = R (dT/dS) ln N_c + const, minus infinity |

At fixed (P, S) the logarithm is the entropy of mixing. For one present component in two phases (A4) dT/dS = 0, so dT/dN_c is finite (-14.1724 K/mol for VC); the split between the phases still diverges, and the column stays "no". Quotients (T(N_c) - T(0))/N_c at N_c = 1e-6, 1e-12 and 1e-24 mol are -142, -265 and -509 K/mol in A1 and -36.7, -58.8 and -103 in A2.

**Registered states** (Peng-Robinson, five components of `cubic.pr-v1`), each with every absent component listed in the JSON. A1 vapour, EDC 2 and VC 3 mol, 430 K, 5 bar: one phase. A2 the same at 390 K, 12 bar: two phases, so shares and re-equilibration show. A3 liquid EDC at 350 K, 5 bar: the sign of dT is the other one. A4 boiling EDC at 430 K, 2 mol liquid and 3 mol vapour: one present component in two phases, no column at
(T, P).

| State, entering, fixed | dT, K/mol | dP, Pa/mol | dV, m3/mol | dU, J/mol | s_liquid | dn_EDC, dn_VC in the liquid |
| --- | --- | --- | --- | --- | --- | --- |
| A1, HCl, (P,H) | -9.64703 | 0 | 6.32895e-3 | -3164.48 | | |
| A1, HCl, (U,V) | 0.202879 | 100971 | 0 | 0 | | |
| A2, HCl, (T,P) | 0 | 0 | 5.62036e-3 | 24008.5 | 0.0973668 | -0.489914, -0.948068 |
| A2, HCl, (P,H) | -15.1604 | 0 | 2.84356e-3 | -3412.27 | 0.0973668 | -0.0682460, -0.247594 |
| A2, HCl, (U,V) | 1.19307 | 464396 | 0 | 0 | 0.0973668 | -0.0388765, -0.0389835 |
| A3, VC, (P,H) | 24.6286 | 0 | 8.34002e-5 | -41.7001 | | |
| A4, VC, (U,V) | -1.25743 | 174142 | 0 | 0 | 0.0940765 | 0.0747505, none |

Two routes agree to better than 1e-20 in every entry: the formulas above, and a full re-solve of the flash at N_c = 1e-22 of the total. **Today** `implicit_rows` has 0 for all s_p and leaves out g_c except -dY/dN_c. So more is missing than FINDING F7-WO2b-1 says: with H fixed dT/dN_c is 0 instead of -15 K/mol, and the shift of the present components between the phases is 0 as well.

## 2. R2: where it is computed, and who asks

- **Function:** `implicit_rows` (`src/openflowsheet/phase/multiphase.py`) gets the keyword `entering: bool = False`. True adds g_c and s_p for each component at zero amount. False runs today's operations and no others.
- **Switch:** the attribute `MaterialModel.entering` (`src/openflowsheet/material/model.py`), `False` by default, copied by `detached()`. `compile_units` (`units_v2/compile.py`) sets it before it binds the first point when any unit's binding has mode `dynamic`. So it holds for **every** point of a dynamic problem, not only for contents: the component goes on into the outlet, and the next unit's point reads it at +0.0 too.
- **Who reads it:** `_evaluate_face` only. A steady problem never sets it, so its residual, Jacobian and Newton path keep their bits. Its `compiler_sha256` moves because the files are compiler modules; pins that carry it are re-taken in their own commit, as the rules allow.
- **Record:** the values are in the existing members (`phase_amount_rows`, `phase_enthalpy_rows`, `phase_volume_rows`, `jacobian`). A new member `PointEvaluation.no_derivative: tuple[int, ...] = ()`, out of the repr and the comparison, has the input positions whose column is **not** the derivative. It is filled only with the switch on. The run's opening record lists (point, component) from it. Empty means: every column is the
  derivative.

| Case, switch on | Column of c | `no_derivative` |
| --- | --- | --- |
| `TP`, `PH` with a face | section 1 | no |
| `PS` | n_cp = s_p N_c; T and the present components do not move (+0.0) | yes |
| an output `s` or `entropy_flow` at any specification | the chain without the term of s in n_c | yes |
| two phases of one present component without a face solution (`_evaluate_two_phase`), beta points, a point with an adsorbed slot, a component no active phase holds | +0.0, as today | yes |

For `PS` the residual is exact and the column finite, and it keeps the balance sum_p n_cp = N_c. From the next iterate on c is present and the regular rows, which are right there, take over.

**A trap: the delegated face.** `DelegatedFace.call` always asks for `s`, is refused `derivative_singular` at a zero amount, and then fills the n-derivatives of h and ln phi with +0.0 as well (measured on `wilson-ig-v2`: dh/dn of an absent component 0.0; asked without `s` the delegate answers -7448.236 J/mol2, a difference gives -7448.236). With those zeros g_c is wrong and finite. So with the switch on the face takes the zero
components' columns of every item but `s` from a call without `s`. With the switch off its calls do not change.

**Rejected.** (a) The right column in every problem: the entries of steady Jacobians change, so may pivots, rcond1 and pinned bits. (b) Only in `volume_state` or only at holdup points: T, h and the outlets stay wrong. (c) Rows at a small substitute amount, 1e-300 of the total: the value is right (section 5) but it is a quantised state on an exact path, costs a property call and diverges at `PS`. (d) Leaving it, as Newton
converges anyway: section 4.

**What it brings in a step** (measured, prototype, `ProbeTank`, one implicit Euler step of 0.1 and 1 s, a new component at 0.1 %, 10 % and 50 % of the feed, three tanks): in all 18 cases 1 or 2 iterations less (3 to 5 instead of 4 to 7), and the same solution to 5e-14. Only the first step after the feed begins has the column. The speed is a small gain; the reason to do it is section 4.

## 3. R3: the bound N_c >= 0 and the meaning of +0.0

The step row at N_c = 0 is F_c(0) = n_in,c + production - psi_c, and at order 1 psi_c = -N_old/h.

1. **Order 1 cannot make a component negative.** F_c(0) is a sum of terms >= 0, and the outflow at N_c = 0 is 0. With d_c >= 0 the outflow's share of N_c per second, N_c = F_c(0)/(1/h + d_c) >= 0, and it is 0 only if N_old = 0 and nothing entered (n_out,c = d_c N_c). Two things break this: a model that consumes at a finite rate what is not there, and production that grows with N_c (autocatalysis c + A -> 2c with h k N_A > 1: from 0.2 mol with h k N_A = 4 the root is -0.0667 mol). Such a root is a refused step like that of rule 2, repeated with a smaller h; at the smallest step the run ends typed.
2. **Higher orders can.** From 1 and 0.2 mol at h = 4 tau, BDF2 gives -0.0182 mol and order 1 gives 0.04. A solution below zero is a refused step, repeated at order 1. It is never clipped: clipping creates matter.
3. **During the iteration** the bound-aware step stays as it is (K03 5.3): a component that would cross lands on +0.0. There the column is section 1's, and the next step can leave the bound.
4. **An accepted +0.0 means: absent, and nothing came in.** The row tolerance must not decide this. A solve that ends with N_c = +0.0 and the step row of c not exactly 0.0 is not accepted: one more full Newton step is taken, whatever the tolerance says. Measured on `ProbeTank` with 1e-12 mol/s of c in the feed: every row is within its tolerance at the old state, so a test of the rows alone accepts N_c = +0.0; one Newton step
   gives 9.7e-13 mol. With no inflow the row is exactly 0.0 and N_c keeps its bits.
5. **Held solves.** `held_start` and `exact_columns` do not change: a held N_c = +0.0 has the direction +0.0, so its column multiplies nothing. A component enters by a step or by an event that sets a positive amount.
6. **Washout.** At order 1 N_c falls by 1 + h/tau per step and never reaches 0, but it leaves the normal doubles after 7433, 1023 and 296 steps at h/tau = 0.1, 1 and 10 (from 1 mol). Below that the regular rows fail: 1/N_c overflows (measured: not finite at 4e-309 and 1e-310 mol; at 5e-324 mol in two phases finite with sum_p s_p = 0). So after an accepted step an amount below 2.2250738585072014e-308 mol, the smallest normal
   double, is assigned +0.0 and recorded (`amount_underflow`, component and time). A trial that evaluates there is refused. This is the end of the number format, not a threshold on traces; at the smallest normal double itself all rows are right.

## 4. R4: D7 and A-6

**D7's matching does not change.** The pattern is the declared one, full over a point's inputs; it holds N_c's entries whatever their value (`MethodBlock.jacobian_pattern`, `V2Problem.pattern`).

**The rank does.** The rows of an absent c (its balances and its outlet rows) have entries only in columns of absent components: every other entry carries the factor n_c = 0. So, when the inflow of c does not depend on the state (a steady start with c absent everywhere: zero), the Jacobian is block triangular and singular exactly if the block J_cc of the absent components, or that of the present ones, is singular. Wrong entries of T, h and v in the column lie off the diagonal and change rcond1 but never the rank. Wrong
amount rows change J_cc:

- **Refused wrongly.** A drum of fixed volume at A2, absent HCl, vapour out through a valve (0.6 mol/s) and liquid by its head (0.4 mol/s); each outlet row reads its phase's composition. J_cc = -sum_p F_p s_p/n_p = -0.229802 1/s, rcond1 = 0.0572: regular, N_c = 0 is the only steady value. With today's rows J_cc = 0, and A-6 refuses `initial_state_undetermined(N_HCl)`. `IndexGuard`'s estimate on this matrix: 0.0572, and exactly
  singular. `ProbeTank` escapes only because its outlet reads N_c/sum N directly; `std.flash.dynamic` will not.
- **Accepted wrongly.** Two flash outlets in the algebraic block, the liquid recycled in full. J_cc = [[1, -1], [-s_L, 1]], determinant 1 - s_L. For a component that only the liquid takes (s_L = 1) it is singular: any circulating amount is a solution. Today's rows give s_L = 0 and rcond1 = 0.25, so no `dae_index_near_singular`. For HCl of A2 the two are 0.226 and 0.25.

A rank answer at a state whose `no_derivative` is not empty is reported with that list; the refusal stands.

## 5. R5: traces

The regular rows need no change and no threshold. The derivative at N_c = x N differs from the one at +0.0 by less than 20 x relative (dV in A1 and A2, x = 1e-2 to 1e-8; at 1e-2 by over 1e-3). Measured in the package (dV and dT, A1 and A2, `TP` and `PH`): at x = 1e-16, 1e-30, 1e-100, 1e-200, 1e-300 and 1e-306 the regular rows equal the entering column to 1.4e-14, at 1e-12 to 4.1e-12, at 1e-8 to 4.1e-8, at 1e-2 to 3.8e-2, which
is the derivative's own change. So the predicate is `n_c == 0.0` after signed-zero normalisation, as in F6GAP 3.1, and the column is continuous there.

## 6. Assertions

"JSON" is `f7_absent.json`. An implementation that cannot do a case reports it in `no_derivative`; an empty list with a wrong column is a failure.

| Id | Assertion | Tolerance | Floor below, error above, control |
| --- | --- | --- | --- |
| **F7.AB1** | `implicit_rows(entering=True)` at A1 to A4 for TP, PH (H fixed: `d_target` = (0, 1)) and TV: dT, dP, every dn_ip in each absent column equal the JSON | 1e-8, relative to the entry or to 1e-6 of T, P, 1 mol/mol | measured 2.0e-10. Dropping -1/n_p, d ln phi/dn_c, d h/dn_c or phi in s_p moves A2 (PH) by 0.29, 7e-3, 8e-3 and 0.40. Today's rows: off by 1 |
| **F7.AB2** | The Jacobian of `ProbeTank` against one-sided differences, **every** column, all six cases; replaces `test_the_column_of_an_absent_component` | 1e-5 of the row's largest entry | measured 7.0e-7 (the differences); today 0.079 to 0.73 |
| **F7.AB3** | With no dynamic unit no call has `entering=True` and `no_derivative` is `()`; F0 and all steady pins hold, `compiler_sha256` carriers excepted. Control: forcing the switch on a steady point with an absent component changes its Jacobian | exact | |
| **F7.AB4** | On `wilson-ig-v2` with one absent component, switch on: d h/d n_c and d ln phi_j/d n_c of the face equal a one-sided difference of the values at 1e-7 of the total; switch off: 0.0 | 1e-5 relative | measured 2.1e-7; today 1 |
| **F7.AB5** | `PS` at A2, HCl: n_cp column = the JSON's shares, all else in the column +0.0 and finite; `no_derivative` names c. At A1 with an output `s`: also named. `TP`, `PH` without entropy: `()` | 1e-8; lists exact | a column that claims to be the derivative |
| **F7.AB6** | Every row "yes" of section 2's table gives a nonempty `no_derivative` | exact | silence |
| **F7.AB7** | `IndexGuard`'s estimate of the JSON's scaled drum matrix is 0.0571996; with entry (HCl, N_HCl) = 0 it is `None`. The loop of section 4: `None` and 0.25 | 1e-6 relative | today's rows exchange the verdicts |
| **F7.AB8** | A drum whose outlets read phase amounts (WO6b's probe), a component absent from feed and contents: `check_steady_start` accepts. Control: switch off, `initial_state_undetermined` naming that N_c | exact code | |
| **F7.AB9** | `check_structure` gives the same partition with the switch on and off | exact | |
| **F7.AB10** | Regular rows at x = 1e-300, 1e-100, 1e-30 and 1e-16 equal the entering column (A1, A2; TP, PH); at 1e-2, 1e-4, 1e-6, 1e-8 they equal the JSON's `traces` | 1e-10; 1e-8 relative | measured 1.4e-14 and 2.8e-10; at x = 1e-2 the entering column is off by 1.9e-3 to 3.8e-2 |
| **F7.AB11** | 100 steps without inflow: N_c and its outlet amounts are bitwise +0.0. With 1e-12 mol/s of c in the feed: N_c > 0 after the first step, ledger closed to 1e-12 of that inflow over the step | exact; 1e-12 | measured 2e-16; without rule 4 N_c stays +0.0 |
| **F7.AB12** | A washout at h = 10 tau from 1 mol runs 400 steps: N_c > 0 for the first 290, +0.0 at the end, one `amount_underflow`, no non-finite Jacobian. Rows at 2.2250738585072014e-308 mol: finite, shares sum to 1 | exact; 1e-12 | the JSON's 296 steps; without rule 6 the rows are not finite |
| **F7.AB13** | An order-2 step from 1 and 0.2 mol at h = 4 tau is refused and repeated at order 1: 0.04 mol | 1e-9 relative | clipping gives 0 |
| **F7.AB14** | `f7_absent.py --check` passes | bytes, one platform | |

AB1 to AB7, AB9, AB10 and AB14 judge F7-WO2c; AB11 and AB12 WO6a; AB8 WO6b; AB13 the first loop of order 2 (test-only in F7, else TX). This branch has no check-command manifest (INFRA-1 has it): `f7_absent.py --check` is to be registered there when the two meet.

## 7. The work order: F7-WO2c, alone, before F7-WO5

It does not fit into WO5: that is schemas and binding (140k), this is numerics with the steady gate, and WO5's calls of `check_steady_start` need it.

1. `phase/multiphase.py`: `entering` in `implicit_rows`; g_c and s_p in a helper beside `_implicit_spec`; s_p into `FaceRows.amounts`. Off: the same operations as today.
2. `material/model.py`: `MaterialModel.entering`, copied by `detached()`; passed by `_evaluate_face` through `_face_solved`; `PointEvaluation.no_derivative` for the table of section 2.
3. `methods/delegated_face.py`: with the switch on, the zero components' columns of every item but `s` from a call without `s`.
4. `units_v2/compile.py`: `compile_units` sets the switch. Not `compiled.py` or `registry/descriptor.py`: they move the methods' `implementation_sha256` (STOP F7-WO1-A); check that no touched file is in such a set.
5. Tests: new `tests/f7/test_entering.py` (AB1, AB3 to AB7, AB9, AB10), `tests/f7/test_probe_tank.py` (AB2), the script's `--check` (AB14). Gate: `tests/f7`, `tests/f5`, `tests/f6`, F0; pins that carry `compiler_sha256` in their own commit. Confirm that no Jacobian reads `EquilibriumResult`'s rows (`phase/flash.py`, unchanged).
6. Rules 2, 4 and 6 of section 3 go into WO6a's brief (`dynamic/stepper.py`), AB8 into WO6b's. Size: Opus, about 80 lines of source and 250 of tests, 120k tokens (an estimate); `reviewer` with the F7 review.

## 8. Open questions

- **Q-AB-1, needs a fact** (a dynamic case with such a stream point and more than 2 extra iterations): is the column of a pure component boiling in two phases on a delegated method, which has no face solution, worth building? Default: no, it is reported in `no_derivative`.
- **Q-AB-2, build lane:** is the event of rule 6 a message code or a trajectory field? Default: a field of the step record.

## 9. What this document does not establish

- The states are synthetic; agreement with them verifies derivatives, not the property method. One equation of state, k_ij = 0. The checker did not check the term dY/dN_c (Y was held), section 2's statements on the code, section 5, or the tolerances of section 6.
- Not derived: beta points, adsorbed slots, solids, a phase set on its boundary at N_c = 0. Not measured: the T column of a delegated method's point with one present component in one phase (`_evaluate`); WO2c tests it.
- The iteration counts are measured on one tank with a prototype. No drum with phase outlets was compiled; section 4's two examples are small matrices built from the reference states.
- Section 3's sign argument holds at order 1 for outflow that does not fall when N_c rises. It is no proof for arbitrary reaction kinetics, and none that the corrector converges.

## 10. After the independent check (LINE08-D08-F7-CHECK3, corrections written by the orchestrator)

| Sentence | Verdict | Correction |
| --- | --- | --- |
| shares and g_c for (T, P), (P, H), (U, V), (T, V) | confirmed: all 38 columns of A1 to A4 within 3.9e-12, on the checker's own model within 2.7e-21 | azeotrope added to "where not" |
| no derivative at (P, S) | confirmed for A1, A2 | A4's finite dT/dN_c named; the split diverges |
| "a trace of c opens no phase" | wrong if no active phase holds c: `composed.pr-c1-v1`, liquid NH3, 300 K, 30 bar, N2 entering opens a vapour of 1.69593 N_c at every N_c from 1e-3 to 1e-12 mol; at 1e-15 and below the flash ends in `FlashError` | premise added; the case has no column (section 2's table) |
| section 4, rank | confirmed at a steady start | the premise on the inflow added |
| "order 1 cannot make a component negative" | too broad: autocatalysis | rule 1 |

**Q-AB-3 (open, for WO6a):** rule 6 refuses a trial that evaluates below the smallest normal double and also assigns +0.0 to an accepted amount there. Which comes first at the step that crosses? Default: a trial whose amount is below it is evaluated at +0.0, and accepted there with the event `amount_underflow` when what is lost, N_old, is itself below 1e3 times the smallest normal double.
This is the only case in which rule 4 does not hold. **Q-AB-4 (open, for WO6a):** the step in which a component enters a volume whose phases do not hold it: the opening must change before the step (an event), since the contents' point has no state with N_c > 0 there.
