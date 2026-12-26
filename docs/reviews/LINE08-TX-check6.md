# D08-TX-CHECK6: the scale in the band of a linear event (TX-design 2.6 and ADR 0083 A1-2 at 8ee76ecd5)

**Verdict: CONFIRMED UNDER ADDED ASSUMPTIONS for the rule; two sentences of the text are WRONG as written** ("g + delta has a root where g has one, and no other"; A1-2's limits on where rounding can count an event).

| Claim | Verdict |
| --- | --- |
| 1. abs(g)/S_g is the smallest change | HOLDS WITH A CONDITION: the sum T is at least s_g; differential columns, parameters and time are exact |
| 2. A root of g + delta where g has one, and no other | HOLDS for one algebraic column and a constant; **FAILS** along a trajectory for two columns, or one column against a moving set-point. The order of near events can turn over |
| 3. The memory without a stored band | HOLDS WITH A CONDITION: at most one count at rest, and only if the function opened in its band |
| 4. The class "linear" from the pattern | HOLDS WITH A CONDITION: only for the expression grammar. Lets in functions with jumps; keeps out some for nothing |
| 5. The accuracy in A1-2 and in the guide | **FAILS as worded**: it does not follow for linear events at 3e-5, nor in a cold full vessel at the default rtol, nor "1e-10 of the size" for most kinds |

Notation: w_j = abs(x_j) + s_j, T = sum abs(c_j) w_j, e = 10 event_noise, S_g = max(s_g, T), delta = 10 max(floor, event_noise S_g). Numbers: bar, s = 1 bar, rtol 1e-4 (e = 6e-10) unless said. All runs are on synthetic trajectories, not on the program.

## 1. Smallest change
*Derived.* At fixed y, p, t, g is affine in the columns. abs(g) = abs(sum c_j dx_j) <= eps T for abs(dx_j) <= eps w_j, and dx_j = -sign(g c_j) eps w_j reaches it. So the smallest change is abs(g)/T, exactly. *Measured:* linear programme against abs(g)/T, 2000 draws: 1e-13.
- **Where T < s_g** (small coefficients) abs(g)/S_g is smaller than that change, by T/s_g. 1e-6 (P - 24.5 bar) as a pressure, which is a row of the table: a change of 3.9e-5 of P reads as 1e-9, and its band is 6e-4 bar of P = 2.4e-5 of its size, not 6e-10. No false event comes of it; the band is only wider.
- **Differential columns are taken as exact.** With one, T still bounds it near g = 0. With k (n1 - n2) + P - a, or P - f(n) with a steep f, their noise is in no term of S_g. The noise table has algebraic columns only. Not decided how large it is (estimate: the 1e-11 of the ledger test times k n/P).

## 2. Roots of g + delta
*Derived.* d(g + delta)/dx_j = c_j (1 +- e) on each side of every kink (of abs(x_j), of max with s_g, of max with the floor), so g + delta is strictly monotone in **each column**. For one algebraic column and a constant this gives one root, moved by delta. *Measured:* exact rationals, kinks in the grid, 0 of 5000 not monotone.
Along a trajectory d(g + delta)/dt = sum c_j (1 +- e) x_j' + .., and the terms of g' can cancel while those of delta' do not: the sign differs from that of g' wherever abs(g') < e sum abs(c_j x_j'). Counterexamples, g = P1 - P2, both between 160 and 91 bar (delta = 1.93e-7 and 1.10e-7):

| g | roots of g | of g + delta | falling events, moving band | with a constant band 6e-10 |
| --- | --- | --- | --- | --- |
| a. rests at -1.5e-7, P falls | 0 | 1 | **1** | 0 |
| b. **rises** -1.8e-7 to -1.2e-7, P falls | 0 | 1 | **1, falling** | 0 |
| d. +3e-7 to -1.5e-7, then rests; P rises | 1 | 2 | 1, at 0.447 (zero at 0.300) | 1, at 0.300 |
| e. falls slowly, P up and down 5 times | 1 | 3 | 1, at 0.717 (zero at 0.3125) | 1, at 0.3125 |
| f. passes +-1.5e-7 ten times, P = 160 | 10 | 0 | **0** | 5 |

*What is true (derived, and see 3):* wherever g + delta < 0, g is below 0 by more than its accuracy; a root without a zero of g lies where abs(g)/S_g <= e. That is enough for soundness, and it is weaker than the sentence in 2.6.
**Order.** From `armed` an event is at the zero of g, from `in_band` it is late by delta/abs(dg/dt), and delta now differs between functions. A = P1 - P2 (zero at 0.49999999 s), B = P1 - 100 bar (zero at 0.5 s), 1 bar/s:
- a step that ends 1.05e-7 s after B: moving band **B, then A** (0.500000000, 0.500000111); constant band A, then B. With steps of 0.3 both are right.
- both opened in their bands, A due at 0 and B at 1e-8 s: moving **B 7.1e-8, A 1.2e-7**; constant band right.
The order is certain only if the zeros are more than the larger delta/abs(dg/dt) apart: 1.2e-7 s at 1 bar/s, 1.2e-3 s at 1e-4 bar/s. This is within the accuracy (separation 1e-8 bar, measured noise 5.3e-9), but no text says it. The signed band has the same window, 200 times narrower here.

## 3. The memory
*Derived,* for **any** positive band delta(x) and a noise of at most delta: an event needs v < -delta(x), arming needs v > delta(x) + counted value. So every event after the first, and a first one from `armed`, has a true change of sign behind it. A first one from a function that opened in its band need not: then abs(g) <= 1.1 delta at the opening. At rest at most one event, none if g = 0.
*Measured,* 40000 random functions of 1 to 4 columns (columns pass 0, noise at most event_noise S_g):

| | events | most in a run | events against the rule above | missed though deeper than 1.1 delta on both sides | first event without a zero of g |
| --- | --- | --- | --- | --- | --- |
| g moves | 73995 | 8 | 0 | 0 | 3698 |
| g at rest | 4564 | 1 | 0 | 0 | 4564 (all) |
| g at rest, noise 30 times event_noise | 231024 | 17 | 222424 | 0 | 19606 |

So the moving band can count one event of a function at rest (a), and it loses every crossing not deeper than delta(x) (f); rising is the mirror image. The last line is the failure at 3e-5: it is not mended by any scale.
**The notice misses cases.** 2.6 gives it for "memory `in_band`"; A1-2 says "whose function ends the run inside its band". In d the event has fired, P rises, and the function ends inside its band with memory `below`: no notice by 2.6, one by A1-2. The same where it opened below its band and the band grew over it. The two texts must say the same; and crossings lost before the end (f, then g leaves the band) have no notice under either.
*Bit for bit with a constant band:* holds (derived): stored band + max(0, v) and the sum made at the reading are the same operation; `past`, `stepped`, `grouped` and the location take the same operands.
*By reading:* the rule in my script is that of 2.6 and of `location.py` with the band as argument (thresholds, counted value, level 0 or delta at the trial). Not in it: jumps of the columns in a group, further groups, refused trials.

## 4. The class (CasADi's own patterns, MX and SX alike; `cls.py`)
- **Let in wrongly:** P1 - 3 - (P2 > 25), P1 - 3 - sign(P2 - 25), P1 - 3 - floor(P2), fmod(P1, 7) - 3, sign(P1 - 24.5). Their derivatives are structural constants (0 or 1), yet g jumps: at P2 = 25 a change of 1e-15 flips g while abs(g)/S_g is large, so 1 fails. max, abs and if_else are kept out in every form tried, also with equal derivatives on both sides.
- The grammar (add, mul, sub, div, pow, neg, exp, log, sqrt) cannot write these; a unit's own `event_functionals` are Python and can. No unit has one at 8ee76ecd5. So the rule is right today and wrong as a definition.
- **Kept out for nothing** (1 holds, derived): abs(P1 - P2) - a with a > 0, the larger of two pressures with equal nominals less a, n level - a and q P - a at each state, exp(log P) - a. Harmless: they keep the signed band. P1 L/P1 - 1 is let in, since CasADi cancels it.

## 5. The accuracy
*Derived:* if every algebraic column is known to event_noise w_j, then g is known to event_noise T, and 3 applies. So the statement stands or falls with the noise. From 2.6's own numbers:
- **Linear, 3e-5:** noise 2.1e-8 of the size, band 1e-10: 210 times over, one false linear event in 2.6's table. A1-2 gives the warning to "every other event" only.
- **Linear, default rtol 1e-6, vessel full of cold liquid (1.2 bar, 300 K):** noise 1.5e-10, band 1e-10; at 1e-8 1.8e-10. Named in 2.6 and in section 11, not in A1-2 nor in the guide's words. For any other function there it is 3.3 times the signed band, below 10 bar and below 1e-5: outside the region A1-2 names.
- **"Above about 10 bar"** follows from 1e-4 alone (6e-10/5.3e-11 - 1 = 10.3 bar). At 1e-3 it is 5 bar (1.0e-8), at 3e-5 no pressure is low enough if the noise scales (estimate).
- **"1e-10 of the quantity's size"** is right only where event_noise S_g is above the kind's floor: pressure, temperature, enthalpy, duty. Floor/scale is 3.3e-10 for a molar flow and 1e-10 for amount, energy and volume: 1 mol/s is resolved to 1e-8 mol/s, 2.5e-9 of its size, 25 times the promise. Only the pure number is named. For P1 - P2 "the quantity" is the sum of both sizes, not the difference.

## What A1-2 must change
1. After "at which the function is read": "The columns of the holdups count as exact." And define the class by the function, not its derivative: "an event that is a sum of constants times algebraic columns, plus a part that reads none of them".
2. "Such an event can be counted on rounding .." -> "An event of either kind can be counted on rounding, without a message: at an rtol between those measured (seen at 3e-5), and in a vessel full of cold liquid near 1 bar at every rtol. Any other event also above about 5 to 10 bar at rtol of 1e-5 and more."
3. Add: "A crossing not deeper than the band is not counted. A function that starts inside its band can be counted once without passing zero. The order of two events is known to the time their functions need to cross their bands."
4. The notice: one criterion, "is inside its band at the last state, whether or not it has fired" or "has the memory `in_band`", in both texts.
In 2.6, "So g + delta has a root where g has one, and no other" -> the sentence "What is true" of section 2 above. In the guide: "1e-10 of the sizes of all quantities it reads, or the floor of its kind if that is larger".

Files here: `fals.py`/`.log`, `mono.py`/`.log`, `cls.py`/`.log`, `kinds.py` (floors; takes a source tree). In `fals.log`, "not strictly monotone in 334 of 20000" is rounding between nearly equal grid points; `mono.py` repeats it in exact rationals.
Not checked: the noise numbers themselves, the drum tables, R4's log case, resume, the row corrector, any run of the program.
