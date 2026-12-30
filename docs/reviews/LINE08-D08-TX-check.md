# LINE08-D08-TX-CHECK: the changed holdup rule of ADR 0083 D3 / TX-design section 3

2026-12-25, `derivation-checker`, on wp/D08-TX2 at 31dde6ad7. Tags: [d] derived here, [m] measured here, [e] estimate.
Scripts and logs: `~/.cache/line07/txchk.BO26` (`gain.py`, `bdf.py`, `rob.py`, `where.py`, `start.py`, `c3.py`, `c3b.py`, `c24.py`, `c4.py`, `c4b.py`, `last.py`, `why*.py`; each `.log`).
`bdf.py` is an integrator of my own (own coefficients, control rewritten from TX-design 2.3 to 2.5, no code of the probe). It gives 429 and 865 steps on TX-6 at rtol 1e-6 and 1e-8, the probe 437 and 865 [m].

**Verdict: WRONG as written, in its reason and in its closure promise.** An amendment of A-8 is needed and the row test is the right core. Four sentences must change before the user signs.

| Claim | Verdict |
| --- | --- |
| 1 failure of the signed rule | holds for the holdup; **the stated reason (closure 0.13) fails** |
| 2 closure by the row test | holds per step; **"adds up to the row test" fails**: 1e-10 of gross is observed, not implied |
| 3 the switch 1e6 | holds for rtol >= 1e-6; **fails below**; the reason given for own values fails |
| 4 attainable | holds for balance rows written on columns; **fails** where the row calls a noisy kernel |
| 5 own row everywhere with row test | closes, not better anywhere; not recommended |

## 1. Failure of the signed rule

[d] Let x be the last iterate, x* the solution of the step, e = x - x*, rho_r = F_r(x) - a x_c - psi_r. To first order rho_r = sum_j (J_rj - a delta_cj) e_j, so own - x*_c = sum_j J_rj e_j / a, **column c itself included**.
With e_j = kappa rtol x_j the holdup is lost when `kappa rtol G_r/(a |x_c|) >= 1`; against the weight, when kappa rtol G_r/a >= w_c. The floor is kappa rtol = u.
[d] *Amplification.* On a linear row with an exact solve there is none: the error J_cc e/a moves the next solution by about c_1 e only. It grows from step to step when the contaminated value sets the next weight (w = rtol abs(x_c) + atol), which is the same condition. Otherwise it saturates at kappa w G_r/a and is seen by the error test as noise, so the step is cut.
[m] Linear chain A -> B -> C, analytic, k_1 = 1, k_2 = 1e6 to 1e11, rtol 1e-6, Newton matrix 3 % off: the signed rule is held at G_r/(a x_B) = 5e3 to 2e4 and does not end in 4000 steps; the row test alone takes 191 to 206 steps (`last.log`). On TX-6: 5705, 1732, 1447 steps at rtol 1e-4, 1e-6, 1e-8, against 227, 429, 865 (`rob.log`).

**The signed rule does not lose the closure.** [d] a own + psi_r - F_r(x) = 0, so x_c and the quadratures obey one recurrence, whatever e is; what remains is rounding times the gain of section 2. [m] Closure at the end of every completed run of the signed rule: at most 2.6e-13 in mine, 1.8e-15 in the probe.
**The 0.13 against "stopped".** I did not reproduce 1158 steps. The probe as it stands stops at t = 3.77e10 s after 2070 steps (corrector number 0.1, at most 6 or 10 iterations), as the orchestrator found, and completes in all other settings tried: 2518 steps with 4 iterations, 1603 to 1857 with a corrector number of 0.01 or less, closure 1.0e-15 to 1.8e-15.
So "whatever the corrector tolerance" (TX-design line 19) is wrong too. A closure of that size appears only when the fluxes are booked at the **changed** state instead of at the last iterate: 0.48 [m] (`why2.log`). The likely cause [e] is that an earlier probe did this.
With that booking the note's own rule misses the band as well: 2.3e-10 to 2.5e-10 at rtol 1e-6 [m]. The built `Ledger.booked` is safe: its `sources` are `rates` (last iterate) minus `net`.

Consequences in the documents: ADR 0083 line 26 and TX-design lines 19 and 225 ("0.13"); **E-TX-3 ("with the signed A-8 rule the test fails") is false on closure**. The signed rule fails on steps.

## 2. Closure

[d] For d = x_c - x_c(0) - q: a d_new + sum_j w_j d_j = -rho_r, since a + sum w = 0. So d_new = sum_j c_j d_j + delta, delta = -rho_r/a, c_j = -w_j/a, sum c_j = 1, abs(delta) <= 1e-13 (abs(x_c) + G_r/a). This is the recurrence of the BDF formula for y' = 0: **the bound is its zero-stability**, which no text mentions.

- *Constant step.* The gain of one defect is at most 1, 1.5, 1.89, 2.25, 2.61 at orders 1 to 5, with limit gamma_k <= 2.283 [m, d]. Closure <= 2.61e-13 sum_n (abs(x_c) + G_r/a). With defects of one sign, little throughput and gross = 2 abs(x_c) this passes 1e-10 after about 880 steps at order 5 [d]. `max_steps` is 100000.
- *Variable step.* Largest parasitic root over one period (`gain.log`) [m]:

| Pattern | k=2 | k=3 | k=4 | k=5 |
| --- | --- | --- | --- | --- |
| h doubled every step | 1.06 | 3.93 | 12.3 | 33.3 |
| ratios 2, 0.5 | 0.17 | 0.27 | 0.66 | **1.15** |
| ratios 0.25, 1, 2, 2 (mean 1), per step | | 0.83 | **1.21** | **1.58** |
| doubled, then 6 equal steps | 0.002 | 0.01 | 0.16 | 1.17 |

**Counterexample A (the statement).** Tank, x' = k - k x, x = 1, ratios 2 and 0.5 with orders 5 and 1 in turn. Every step passes the row test and x stays 1 within 2e-12 (200 steps) and 9e-11 (400), but the closure is 5.9e-8 and 0.20 of gross from roundoff alone, 1.8e-6 and 0.99 with the defects the test permits (`c24.log`) [m].
The error test cannot see it: x is damped by its row, the quadrature is not. The control of section 2.4 does not produce this schedule (order moves by one).
**Counterexample B (the design's own control).** TX-6 at rtol 1e-4, default start, the note's rule: closure of A is **3.4e-10 of gross at t = 0.005 s** (step 36), after a run of doublings at orders 3 and 4. At the end it is 2.5e-13, because gross has grown to thousands of mol, not because d fell (`where.log`) [m].
**Counterexample C (one start phase).** Orders 1 to 5 with h doubled each step has gain 6.7e3 for the first step's defect, 1.8e4 for the slope row's [m]. With defects of 1e-13, x = 1 and little throughput, the closure **at the end** is 1.2e-9 of gross at worst, 6.6e-10 in the median of 64 sign patterns (`last.log`) [m]. Every restart (breakpoint, exchange, event) adds one such phase.

In the other noise-free runs of the note's rule under the design's control (TX-6 and tanks, rtol 1e-3 to 1e-10, h_initial down to 1e-18 s) the worst was 5.4e-11, mostly below 1e-12 [m]: real defects are near u, not near 1e-13. So 1e-10 is a check of the run, and must stay one.
**Corrected sentence:** "The defects of the rows add up through the formula's own recurrence. The closure is therefore measured in every run and judged at 1e-10 of gross; the row test alone does not guarantee it."

## 3. The switch

[d] After the row test the own value differs from the corrector's by at most 1e-13 (1 + S) abs(x_c), S = G_r/(a abs(x_c)). At S = 1e6 that is **1e-7 relative**, and rounding alone gives u S = 1e-10. The predictor difference multiplies such noise by up to about 10 at order 5. The options allow rtol down to 1e-10. So 1e6 fits rtol >= 1e-6 and no lower.
[m] Chain, k_2 = 1e7, atol_B = rtol/k_2, steps with the switch at 1e6 against the row test alone (`c3.log`, `c24.log`):

| rtol | Newton matrix exact | 1e-3 off | 3e-2 off |
| --- | --- | --- | --- |
| 1e-6 | 200 / 200 | | 204 / 200 |
| 1e-8 | 360 / 360 | 576 / 360 | 776 / 360 |
| 1e-10 | 731 / 700 | 1404 / 700 | **no end in 20000, E = 109 rtol** / 700, 8.4 rtol |

A switch at 1e11 rtol gives 360 and 700 with a matrix 1e-3 off.
*Crossing.* The ledger closes as on either side: both values satisfy the row test [d], and runs that crossed closed alike [m]. The error estimate does see a jump, of the size above: harmless at rtol >= 1e-6 (0.015 w), 0.8 w at 1e-8.
*F7-absent section 3 rule 4.* The rule keeps it. An exact 0 stayed 0, and a trace washed out from 1e-6 to 1e-216 followed the exact recurrence (40 digits) within 9.1e-12 (`c3b.log`) [m].
**But the reason for own values is wrong.** The corrector's value with the row test does the same: equal errors at h/tau = 0.3 and 1, and at h/tau = 1e4 **1.9e-15 against 2.6e-11 for the own value** [m]. [d] In a washout row G_r is proportional to x_c, so the row test is itself a relative test of the trace.
The rejection "gives up the relative accuracy of traces" (ADR line 57, TX-design section 3) is not supported. What own values do give is a smaller defect (u instead of 1e-13) and tolerance of noise (section 4).

## 4. Reach

[m] Chain with k_2 = 1e3, each flux with a jitter that depends on the bits of x (`c4.log`): up to 1e-13 no effect; at 1e-12 852 steps and 342 refusals instead of 179 and 1; **at 1e-10 the first step is refused until its length collapses**. The signed rule runs the same case in 179 steps with closure 1.1e-13.
[d] The residual cannot fall below nu G_r/a. The test passes only when nu G_r/a <= 1e-13 abs(x_c), so at nu = 1e-10 steps longer than about 1e-3 holdup times are refused.
[d, m] **The drum of 0.8 is not hit** if its balance rows are written on columns (flow, m h), with the kernel in the algebraic rows: a linear row holds to rounding after a full Newton step, m h to delta m delta h. A model row with h(T) jittering by 1e-10 in its own algebraic row passes at 6.5e-14, then 2e-16; with the kernel called in the balance row it stays at 5e-12 to 3e-11 (`last.log`).
It will be hit by rates evaluated inside the balance row (X13, user units). I did not measure the noise of a real kernel.
**What the rule should be then (tried, not checked by a second party):** take the own value, *without* a row test, where it changes x_c by at most 0.01 rtol abs(x_c); elsewhere keep the corrector's value and require the row test. This replaces 1e6 by a test on the actual residual.
[m] TX-6: 227, 429, 863, 1774 steps at rtol 1e-4 to 1e-10; chain at 1e-10 with 3e-2: 700; noise 1e-10 with k_2 = 1e3: 190 steps, closure 1.1e-13. It still fails for a stiff **and** noisy row (k_2 = 1e6, 1e-10: step limit). There the limit 1e-13 must be raised to the kernel's declared noise, or the run must refuse with a reason that names the row, not `not_converged`.

## 5. Own row everywhere, with the row test

[m] TX-6: 231, 433, 915, 1962 steps against 227, 429, 865, 1773 for the note's rule; closure alike. My runs end at rtol 1e-4 where the probe's did not in 60 s. It has the failure of section 3 at every S, and that of section 4. The opposite alternative, **the corrector's value everywhere with the row test**, is as good as the note's rule in every noise-free run here (227, 429, 859, 1775) and simpler. With a jitter of 1e-12 its closure was 2.0e-9, the note's 3.6e-11: own values keep the defects smaller.

## The sentence for the user's card

> The rule you signed keeps the ledger closed, but for a substance that is present in a far smaller amount than flows through it in one step it spoils that amount, and the run crawls or stops. New rule: the amount is taken from its own balance row only where that changes it by much less than the accuracy asked; elsewhere the solver's value stands,
> and the step is accepted only when the balance row holds to 1e-13 of what is held plus what flows through. Both integrals are booked from that same evaluation of the row. The ledger's closure is then no longer exact by construction: every run measures it and is judged at 1e-10 of gross.

"Much less than the accuracy asked" is 1e6 at rtol >= 1e-6 as the note has it, and must be tied to rtol below that.

## Not checked

Real property kernels; algebraic columns in the integrator (mine is all-differential); events, exchanges and resume; TX-4, 5, 8, 9B; the product's code beyond `Ledger.booked` and `corrector.py:160-240`; orders and control rules of section 2 as such. That the drum's balance rows call no kernel is read from `ConnectionTerm` and not from every unit.
