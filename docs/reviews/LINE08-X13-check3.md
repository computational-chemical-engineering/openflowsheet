# LINE08-X13-check3: the jump rule of V7 (X13-rulings 16)

D08-X13-CHECK3, design lane, `derivation-checker`, 2026-12-28, at 91bff57a3. Own scheme, own rule and own reference (`~/.cache/line07/x13chk3/own.py`:
constant heat capacity, ideal gas; SciPy Radau or LSODA; logs beside it). The prototype was used only for the numbers marked P. Tags: D derived, M measured, E estimate.

**Verdict: the rule does not close V7. One wrong outlet passes the whole rule (claim 5). V7 passes it today too, so W10 makes nothing worse: it may be built,
with the words below changed and X13-V7-BALANCE opened.**

| Claim | Verdict | W10 |
| --- | --- | --- |
| 1. Item 1 | HOLDS as algebra; its gap is real | words |
| 2. Item 3 | HOLDS: 3.8e-5, not 3.7e-5 | words |
| 3. Item 3 to item 4 | FALSE with depletion as a proof; no wrong side found in whole marches | words |
| 4. The floor | HOLDS at 1e-11 and above; FALSE below 1e-12 | words |
| 5. No wrong outlet passes | **FALSE: a cooled reactor at its heat balance** | words, an open item, a test that pins it |
| 6. No right reactor refused | none found, at low power: NOT ESTABLISHED beyond ruling 16's controls | none |
| 7. `_shifted` | HOLDS WITH CONDITIONS; "1e-6 or less" is false for orders between 1 and 2 | words |

## Claim 5: X13-V7-BALANCE
*Derivation (D).* A duty Q < 0 can take away just the heat that the reaction makes. With u the scaled temperature above that balance, du/dz = λ(e^u − 1), λ = β E ΔT_ad/(R T²), β the
extent made per reactor length. The balance is unstable: the reactor ignites or is quenched within about ln(1/|u₀|)/λ. The scheme multiplies u per element by
R(w) = (1 + 2w/5 + w²/20)/(1 − 3w/5 + 3w²/20 − w³/60), w = λh. Above its pole at 3.64 R is negative, and above w ≈ 12 |R| < 1. So a long element *damps* the departure, and one with w of 4 to 12
turns its sign. The extent is β z plus a part of size β u/λ, so the misfit is about |u₀|/w (E): the straight part hides the departure. No element jumps, and by item 5 nothing is added.

*Measured, on the verifier's own march and the prototype's rule (P; `benchmarks/x13/jump_rule_check.py`).* Methanation, irreversible, order 1 in CO (partial pressure), 300 kJ/mol; CO 1, H2 4 mol/s; 500 K, 1 bar, 1 m³:

| N | k_ref, 500 K | Duty, W | Outlet that passes | ε / limit | Order | Jump | The reactor (LSODA) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 1.5 | −64123.462 | 0.300127 | 0.599 | 1.70 | none | ignites, 100 K hotter at z = 0.146 |
| 2 | 2.5 | −106872.44 | 0.500506 | 0.480 | 1.28 | none | ignites, at z = 0.088 |
| 2 | 2.5 | −106904.59 | 0.500658 | 0.290 | 2.47 | none | quenched, 60 K colder at z = 0.162 (Radau the same) |

4 of the 10 duties tried there pass; the largest misfit is 7.7e-5. In the own model 15 of 135 pass (`a4.log`), in a window of the duty 1e-3 (N = 1) to 3.5e-3 (N = 2) wide. The added march is no cure: marched from the inlet with steps of
at most 1/(4N) it takes the wrong side of the balance too, at 120 kJ/mol for N = 1, at 200 for N = 1 and 2, and at 300 for N up to 8 (λ = 124, `scans2.py_stall.log`). At N = 4 to 16 and λ of 50 or less it was right in every case tried.
*Limits of the finding.* Through the service this reactor was not reached: at N = 1 (five duties) the run fails; read for one of them: EVALUATION_ERROR, the solver's own start is outside the method's 200 to 1000 K. A diluted feed that stays inside that range (ΔT_ad 500 K) gave no wrong pass in 48.
An exothermic with an endothermic reaction, adiabatic, has the same balance: 0 of 50 pass V7 (`balance2`). That a user meets it is not shown; that the certificate cannot see it is.

## Claims 1 to 3
- *Claim 2 (M).* 19 values of p, w by 0.0025 to 0.85 and coarser to 1e5: the largest shift is 3.78e-5 (p = 1, w = 0.7475, m = 0.00997), 3.8e-5 at m = 0.01 (E). No accepted step has w above 0.75. Ten other starts: no other solution with m ≤ 0.01.
- *Claims 1 and 3 (M).* du/dt = (1 − u/B) e^u. The third derivative changes its sign in the ignition, so m passes through 0 there and says nothing. B = 7, from u = −0.04, w = 0.9744: m = 0.0096, stages at −0.01, 0.36 and 0.99 of B:
  one stage in between, a wrong end. The reactor needs 1.084 times the step to get there, 0.080 of its whole ignition length (to 0.99 B). B = 10, from u = 2.5, w = 0.932: m = 0.0074, 1.124 times. Item 3's bounds (w < 0.8, 3.7e-5 h) are false for these rates.
- *Whole marches (M).* 193 800 (B 3 to 20, with and without an equilibrium, N 1 to 32, lengths 0.8 to 4.2 of the ignition): 0 on the wrong side by more than 3.7e-5. The largest misplacement is 9.3e-5 of the length (B = 15, N = 8), a tenth of 1/1024.
  Such steps are rare because Newton's steps from x mostly fail there (9 of 12 values of w near 0.93 give none or a jump). That is luck of the iteration, not a bound.

## Claims 4, 6 and 7
- *Claim 4 (M).* Isothermal autocatalysis against its closed form, 90 marches of the rule for each trace: 1e-10 and 1e-11: 0 on the wrong side, shift at most 1.4e-5. 1e-12: 1; 1e-13: 13; 1e-14: 24; 1e-16: 24. The assumption "a trace of at least 1e-11" is necessary.
  Through the whole rule none of 500 such reactors passes wrongly, but in the 180 counted only 11 pass V7 at all. A large smooth change that carries a hidden misplacement *of the same reaction* is claim 5.
- *Three reactions (M):* 120 marches of the rule, shift, methanation of CO and of CO2, slow rates over nine decades, N 1 to 8: 0 wrong, largest error 2.9e-5 mol/s. Through the whole rule: 120, of which 8 pass V7; 0 wrong.
- *Claim 6 (M):* no right outlet was refused, but few of these reactors both pass V7 and jump.
- *Claim 7.* The residual is untouched, so every end is a solution of the same equations (D). 108 first elements with an ignition, both slopes: 0 other solutions; in 4 only one of the two converges, which gives `unsupported`, not a wrong verdict (M).
  For an order a between 1 and 2 the slope at the raised feed differs from the one at 0 by about a (2.5e-7)^(a−1) of k: 7.5e-4 for a = 1.5, 0.24 for a = 1.1 (D). Only the path moves.

## What must change
1. Item 3: "3.8e-5" for "3.7e-5", and add: "It does not hold once the reactant runs out or an equilibrium is near: there m passes through 0, and a step with m ≤ 0.01 can be wrong by 0.08 of the ignition length (B = 7)."
2. Item 4: for "So for item 3's rates no false ignition passes" read "For a rate of item 3's form up to the outlet, without a duty, no false ignition passes. Through an ignition with depletion this is measured, not proved: at most 9.3e-5 of the length in 193 800 marches."
3. Item 5: add "A march without a jump is not thereby right: X13-V7-BALANCE."
4. X13-spec 3.3, "What the check still cannot see", add: "(e) a cooled reactor, or one with an endothermic reaction beside an exothermic one, that stands near the unstable balance of its heat: every grid can stay on the balance, without a jump, while the reactor ignites or is quenched (X13-V7-BALANCE); (f) an autocatalyst fed below 1e-11 of the largest feed." L-X13-4 gets (e) in the user's words.
5. Second question: "by 1e-6 or less" holds for orders of 1 and of 2 or more only.
6. W10: a strict `xfail` on the first row of the table, so that the gap stays visible. The sign of the fault is computable: h times the largest positive growth rate of an element above 3.64. Whether to test it is the design lane's to rule.

**Not checked.** The service beyond five duties at N = 1; the balance with two reactions beyond 50 cases; reversible methanation at the balance; non-ideal methods; `--check` and the 528 marches (as told); the 16 controls; the texts of the two reasons.
