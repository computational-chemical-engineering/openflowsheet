# X13 second derivation check (derivation-checker, 2026-12-24)

Object: `docs/derivations/X13-spec.md` at 06cd405d (unchanged at the branch head 8652bd61), claims 1 to 7 of `docs/briefs/LINE07-D08-X13-CHECK2.md`. Own binary64 solver written from the text of 2.2 to 2.5
(`core.py`), in `~/.cache/line07/d08x13c2/` with scripts `t0` to `t19` and a log of the same name each (not kept in the repository). Only the JSON's component records are
shared. It reproduces ST1, ST4, EQ5, EQ3, VL1, VL2 and VL3 to 11 digits or more, traces included (`t0`). The spec's kernel was run only as the object under test, except for
its mpmath equation of state in 5(d). Tags: [d] derived, [m] measured here, [e] estimate.

| Claim | Verdict | Blocks |
| --- | --- | --- |
| 1. Substitution step, spacer (2.4) | the step and its theorem **HOLD WITH CONDITIONS**; the algorithm built on them is **FALSE** as a solver where a slot must vanish | WO2 |
| 2. Inner solve (2.4) | **HOLDS WITH CONDITIONS**: a sign case in the step length, a stated limit, no underflow | WO2 (one line each) |
| 3. What the limit is (2.4, 2.6) | stationary, and a local minimum: **HOLDS WITH CONDITIONS**; with the slot limit E it is **FALSE** at E = 1 | WO2, WO3 |
| 4. Condition bound (2.2) | **HOLDS** as stated (ideal matrix; one phase for the bordered system) | none |
| 5. Largest entropy, monotone H_eq, regularity (2.5) | the three theorems **HOLD WITH CONDITIONS**; "a bracket closed at 1e-12 T is a jump" is **FALSE** | WO3 |
| 6. Three-grid estimate (3.3) | the inequality **HOLDS WITH CONDITIONS**; as a check it passes with an error of 0.79: **FALSE** as a safeguard | WO6 |
| 7. The six findings | 1, 4, 5 closed; 2, 3, 6 closed as reported, each with a new gap below | |

WO1 and WO5 are not blocked. WO4 is blocked only through WO2 and WO3.

## 1. Substitution step

*Descent [d].* With G/RT = g + f, ∇f = ln φ − ln N_p − 1 (Gibbs-Duhem). The minimiser of g + linearised f is n̄ = Π(n e^(−μ̄)), and the model's gap is the Bregman distance D of g: (2.1) holds.
The slope of G along n̄ − n is −[D(n, n̄) + D(n̄, n)] ≤ −D. This needs only that f is differentiable. **Concavity of f is not needed for descent**, only for ω = 1.
- *Where ω = 1 fails.* It needs f(n̄) below its tangent. True for ideal phases. On PR with k_ij = 0: 400 of 400 random points, and all 671 substitution steps of 300 solves [m, `t6`, `t3`].
  With k(NH3,H2O) = −0.25 the fall is less than D at 19 of 400 points and the full step is refused at 1; at k = −1 at 70 and 8. In a solve: N2 1, H2 3, H2O 3.3, 311 K, 244 bar, ω = ½ [m, `t8`].
  **No registered case reaches the halving**, so A1 to A9, A26 and A27 cannot see an error in it.
- *"One substitution step puts each trace at its equilibrium"* holds only for ω = 1; for ω < 1 a trace in excess falls by the factor 1 − ω [d].
- *Root switch.* The text excludes it and the critical point; it need not [d]. The least root is the global minimum over V of F(n, V), smooth in n at fixed V with bounded second
  derivatives on the feasible set, so f(n + ωd) ≤ F(n + ωd, V*(n)) ≤ f(n) + ω∇f·d + Cω²|d|² uniformly, on either branch. A limit is stationary for one of its least roots.
  At a switch (N2 .01, H2 .03, NH3 1.5, H2O 1.5; 350 K, 6.375 bar) G falls by at least 1.0 ωD from both branches [m, `t8`].
- *Spacer.* The argument gives stationarity for accumulation points **of the iterates at which a substitution step is taken**, not of all iterates as the text's "the convergence theorem then holds"
  says. If (2.2) is regular and every K_p positive definite at that point, Newton's steps tend to 0 there and all accumulation points agree; if not, nothing is claimed [d]. The book was not consulted.

**The algorithm fails where a slot must vanish.** The theorem assumes N_p bounded away from 0; the algorithm opens slots at compositions that are not yet equilibrium, so it must also close them.
[d] Near the one-phase solution the slot shrinks by the factor 1 − tm* per substitution step (tm* > 0 its tangent-plane distance), while Newton asks for s_p < −1 and is refused by
max|Δn/n| ≤ 1 every time. From O(1) to τ_β = 1e-12 this takes 27.6/tm* steps, more than 400 for tm* < 0.067: a band along every phase boundary.
[m, `t11`, `t14`] **The spec's kernel** on N2 1, H2 3, H2O 0.2 to 4 (300 to 450 K, 3 to 500 bar, k_ij = 0): 15 of 150 end in `steps`; my solver fails on 17.
Example: N2 1, H2 3, H2O 2.6, 334 K, 21 bar. The answer is one phase, found in 3 steps from the larger slot alone, tm* = 9.2e-4; the slot would need 3e4 steps; Newton asks s_p = −5.2.
At 377 K, 53 bar, H2O 2.4: measured rate 0.05059 per step, −ln(1 − tm*) = 0.05059. The failure is typed, not silent. VL2's sweep of X13-Q5 has no second condensable and did not show it.
*Minimal correction:* s_p ≤ −1 from Newton removes the slot, and step 5 decides.

**The stop 1e-12 is below the floor of some two-phase states.** Kernel: 3 of 450 syngas, ammonia and reforming feeds end in `newton`, with max|Δn/n| wandering between 1e-12 and 3e-11
(CO 1, H2O 1.8, 422 K, 17 bar; N2 1, H2 2.8, Ar 0.5, 378 K, 119 bar) [m, `t14`, `t17`]. Rounding of μ̄ times the conditioning of the split [e]. The state is converged; the rule types it as a failure.

## 2. Inner solve

*Lemma [d].* The identity for ψ(v + ωδ) − ψ(v) holds; (e^τ − 1 − τ)/τ² ≤ e − 2 = 0.7183 on (0, 1]. Least decrease per term over 3000 draws in 50 digits: 0.28319 ωNt² (claimed 0.28) [m, `t1`].
Convergence from any a > 0 follows, since ψ is coercive (b = Bn̂, n̂ > 0).
- **Sign case.** "ω = min(1, 1/max_i t_i)" is negative when every t_i < 0, which is the case whenever all amounts are too large. Amounts (1, 3, .5, .5) for the feed (1, 3, 0, 0): t = −0.375 to −0.125 and
  ω = −8. The kernel has it right (`w = 1/top if top > 1 else 1`), the normative text not. *Correction:* ω = 1/max(1, max_i t_i).
- **Steps are linear in the distance**: about one e-fold per step in either direction. From the normative start: 108 (ST4), 311 (CH4 + 2 O2, 200 K), at most 903 from a spread start; octane 1, O2 4, H2O 8
  at 300 K: 2193, and there **the kernel fails with `balance`** (its limit is 2000) [m, `t2`, `t3`, `t5`; octane data approximate]. The text gives no limit; it needs one that scales with the distance.
- *Element at 1e-20:* no loss. Largest row residual 9.5e-15 of its own N_e, and no more steps than with the element at 1 (spreads of 1 to 300 e-folds) [m, `t1`].
- *Underflow:* with an element at 1e-200 and a spread of 300 e-folds all its species underflow and S is singular (0/0; my solver ran on NaN to its limit). Condition [d]: some species of each element ≥ 1e-308 during the solve.

## 3. What the limit is

*[d]* Stationary (section 1). K_p has the eigenvalue 1 on √n_p and otherwise the signs of H_p, so if every K_p is positive definite the limit is a local minimum at its number of phases; if one is not, moving matter
between two halves of that phase is feasible for every B and lowers G, so "nothing is lost" holds. The phase test adds the global statement: G(n') − G(n) = Σ_p n'_p·(μ̄(n'_p) − Bᵀλ) ≥ 0 for all feasible
n' iff no composition has tm < 0. It is as good as its search: against 20 random and all binary starts, F5's starts missed no witness in 219 results (3 to 7 species, 200 to 450 K, 1 to 1000 bar) [m, `t7`].

**Wrong stationary point at E = 1.** 2.6 allows E phases at (T, P), so for an isomerisation a witness may not open a slot; steps 2 and 5 say it does. Both readings fail. The vapour-like and the
liquid-like reaction equilibrium are two local minima of one phase.
- *Slot limit kept (the kernel):* n-pentane 1 = neopentane, 350 K, 6.293 bar. The kernel **returns without notice** x_neo = 0.88686, G/RT = −93.17626; its own `tm_min` there gives −0.0154, and from
  that witness it reaches x_neo = 0.81661, G/RT = −93.19156. n-butane = isobutane, 300 K, 3.506 bar: 0.87405 against 0.83500 [m, `t5`]. The band is 1.5 % wide in P (own data, rounded).
- *Slot opened:* (2.2) is singular for any two slots at E = 1, and the slot vanishes at the rate of section 1: `steps` in every case tried [m, `t4`].
- *Correction:* the slot limit bounds the result, not the search: a witness at the limit replaces the phase (E = 1) or a slot. The certificate's V4 would catch the state.

**The reference does not do step 5 for two phases.** `equilibrium` ends without a stability test once two slots are open. 17 of 114 two-phase results have a witness from F5's own starts, for example
tm −0.574 at 271.7 K, 96.3 bar (Ar .34, NH3 .47, H2O .08, CO2 .06, CH4 .04, CO .01), returned without notice [m, `t7`, `t13`]. X13-Q5 says "typed non-convergence"; that is false for the prototype.

## 4. Condition bound

*[d]* (a) is the greedy property: column i depends only on pivots before it. (b) S = I + KKᵀ, |K_ei| ≤ |B_ei| √10 with the slack. The Schur bound uses n_e ≤ n_tot and w = Σ w_e B_e with w_e the weight of the basis species: correct.
*Falsifier [m, `t1`]:* 4000 patterns of 2 to 9 species with traces down to 1e-150, half of them with the slack used to its limit: pivot rule violated 0 times, cond(S) at most 1.000 of the bound, Schur
complement never below its bound, bordered matrix at most 365. *Scope, as the text says:* ideal matrix, with a further factor cond(K_p) for a real phase; for two phases at (T, P) with all elements but one
at trace level the two border columns are parallel to the order of the traces (at (h, P) the enthalpies separate them) [d].

## 5. Specified enthalpy

- (a) *Largest entropy: holds [d].* Conditions: C_p > 0 along the path at fixed n, and G least **globally**. A root switch on the path helps: at T_s, S − H/T* jumps by ΔS(1 − T_s/T*), of the sign of the smooth part.
  Conversely a state of largest entropy has G least at its own T, so 2.1's "equivalently" holds. 180 random states of equal enthalpy, one and two phases, three feeds: none above S* (largest −2.2e-5 J/(s K)) [m, `t9`; its printed count of 150 per feed is a stale label, 60 were run].
- (b) *H_eq monotone: holds [d]*, over a phase appearing and for `cubic`, because the infimum runs over all splits and roots. Increments ≥ 153 J/s over 141 temperatures for three feeds, each crossing a
  boundary (one point lost to my solver's typed `newton` exit) [m, `t9`]. It needs the global states: with section 3's defect the kernel puts the pentane jump at 349.825 K instead of 350.879 K, **1.05 K off, without notice** [m, `t9` D].
- (c) *Regularity of (2.4): holds [d]*, by the same quadratic form; the condition does not depend on the datum. Reactive test at π = E + 1 (pentanes, x_neo 0.8144 and 0.8850): dT/dP from (2.4) 7.447376e-5, from
  the shift of the transition 7.447377e-5 K/Pa. HJ1: TΔv/Δh = 3.2293467e-5, as registered [m, `t15`]. HJ1 has no reaction; a reactive E + 1 case is missing from section 6.
- (d) **False jump.** With a trace inert H_eq is continuous but rises within the bracket's 1e-12 T. The lever rule then mixes a liquid and a vapour that are not in equilibrium for the trace. The kernel, NH3 1 with Ar 1e-12,
  10 bar, vapour 0.25: Ar in the liquid 7.5e-13, exact 2.443e-14, **31 times too large**; at Ar 1e-13 the same [m, `t19`]. At Ar 1e-4, 1e-6, 1e-8 and 1e-10 the kernel ends in `newton` or `steps` (section 1).
  *Correction:* the union of slots is a start; the state is the solution of the (h, P) system with (2.4)'s matrix, which is regular there.

## 6. Three-grid estimate

*[d]* |ξ_N − ξ_4N| ≥ e_N − e_4N, so ε ≥ e_N if e_4N ≤ e_N/4: holds, per extent. The text says that this is an estimate; the question is how it fails.
**Unsafe case.** An implicit element that contains the ignition point has no unignited solution and ignites early. If the true ignition lies just beyond the outlet, all three grids ignite in the last element
and agree at equilibrium. Reversible shift (3.1), adiabatic, ideal gas, 1 bar, CO 1, H2O 3 from 500 K, E_a 300 kJ/mol, V 1 m³, k(500 K) = 0.13375 mol/(m³ s) (0.993 of ignition), N = 4 [m, `t16`, `t18`]:
ξ_4, ξ_8, ξ_16 = 0.93237250, 0.93237248, 0.93237244; **ε = 7.3e-8, the check passes; the exact outlet is 0.138514 (quadrature; 800 elements agree), error 0.79**. All amounts are positive and nothing is refused.
The march took the least solution of each element. Silent passes: 5 of 11 values of k at N = 4, 9 of 11 at N = 1, for E_a 250 and 300 kJ/mol. At KC3's 120 kJ/mol none passes, but ε is down to 0.087 of the error.
Without a plateau: irreversible first order, E/RT₀ 15, N = 2: ε 1.08e-6, error 8.41e-6 [m, `t10`]. So "the three-grid form never does" holds for its 62 cases only.
The sign is there and is discarded: the overshoot in the last element grows with N, so the raw order is **−0.97** in all three silent cases tested; "clipped to [1, 5]" hides it. *Correction:* fail the check when the unclipped p̂ < 1.

## 7. The six findings of the first check

| Finding | In the text | State |
| --- | --- | --- |
| 1. Basis | 2.2, ST1 to ST10, TR1, TR2, A26; EQ6's example | closed |
| 2. Line search | 2.4 | the two defects closed (iterates feasible; ascent excluded); new: vanishing slot, E = 1, stop below the floor |
| 3. (h, P), π = E + 1 | 2.1, 2.5, 2.6, V4, HJ1 | closed; new: false jump |
| 4. C1, C2, zero columns | 2.3, 2.5, A11, A16 | closed |
| 5. Loss claims | 2.7, 2.8, A1 | closed |
| 6. Reverse rate, order, estimate | 3.1, 3.3, V6, KC5, PF4, A22, A30 | closed; the estimate is honest in the text, not safe as a check. KC5's 0.245857247108 confirmed (PR; the first check's 0.245794 is the ideal gas) |

## What must change

**Before WO2:** (1) a rule that removes a vanishing slot; (2) what a witness does at the slot limit, E = 1 included, and the stability test on every result; (3) ω = 1/max(1, max t) and a limit for the inner solve; (4) a stop
that respects the floor. Register: the ammonia and water case at 334 K, an isomer pair, one case with ω < 1. **Before WO3:** (5) the jump test with a trace inert, by a final solve of the (h, P) system; an isomer
pair in the jump. **Before WO6:** (6) the unclipped order.

## Coverage

About 47 of about 62 checkable statements of 2.2, 2.4, 2.5, 3.3 and 13 were checked. **Not decided:** "G never rises between openings, so no phase set recurs" (a removal can raise G; the limit of 8 openings covers it).
**Not checked:** the generator's own counts (23 cases from all starts, 120 random systems, 62 ignitions), the condition numbers 1.0 to 3.1 and 2e44, two-inlet cases ST5 to ST10, TR1 and TR2, VL3's ascent point, AD1's
numbers (the first check has them), PF4, three phases beyond detection, behaviour at a critical point, sections 3.1, 3.2, 4, 5 and 8, and the cited papers and books, none of which was opened. The isomer and octane data are
rounded values of mine: they show the mechanism, not the substances.
