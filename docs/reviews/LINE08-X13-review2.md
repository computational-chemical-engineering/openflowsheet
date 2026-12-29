# LINE08-X13-review2: the grid check of the plug-flow reactor (V7) with its jump rule, before the merge

LINE08-X13-REVIEW2, design lane, `reviewer`, 2026-12-29, at 54c7cd6ea; the diff from 5004e8157 under `src/`, with its two test files. Tags: M measured here, D derived, R read.
Most runs use the branch's own `_March` and `discretisation_check` on a cheap method (ideal gas, constant heat capacities, the records' formation data; about 50 times faster).
Runs on the registered method are marked *registered*. Kept: `benchmarks/x13/jump_rule_review2.py`. The other scripts and logs are in `~/.cache/line07/x13rev2/` and are not in the repository.

**Verdict: may merge after must-fix 1.** The rule does what ruling 16 with CHECK3's six changes says, and nothing was found that it refuses wrongly by its own measure. On 342 random reactors (the kinds `one`, `auto`, `parallel`, `consecutive`, `series`; adiabatic, cooled, isothermal) the base and the branch differ on 13: the base passes each, and each has an extent that is wrong, by 7e-6 to 2.5 mol/s.
SciPy's Radau, with its own steps, gives the distance that V7 names in the 6 of the 13 that were repeated with it. The other 152 that the base passes are right, and pass. But see finding 3: in all 13 the outlet stream itself is right.

## Findings

**1. MUST-FIX. `divided` can crash the check, or give up, on a right reactor, by rounding** (`verify/plug_flow_check.py:389`, `:385`, `:196`). M.
Shift and methanation from CO 1 and H2O 3 mol/s alone, 682.03 K, N = 8 (the fourth row of `SERIES` in the script): `ZeroDivisionError: float division by zero` leaves `discretisation_check`, which catches only `MarchError`.
The call in `verify/v2_certificate.py` has no handler beside it. The base gives `unsupported` for this reactor, so here the merge makes a user worse off.
- *Cause (a).* H2 and CH4 are 0 at the inlet, so the rate of methanation is 0 there. Newton's first move of its extent is 0 but for rounding (about 1e-17). Where it is negative, the amount of CH4 is negative at every step length and every halving, and `stage` refuses it. The step shrinks tenfold up to 18 times for nothing.
- *Cause (b).* When a step is accepted at last, `shrinks = h / before` holds all those rejections, and the next step is shortened by them again. h falls as 1e-20, 1e-36, ... to 0, and then 0 / 0. The guard `h < 2^-100` is read only after a rejected step.
- *How often.* 578 random series reactors whose first element jumps: 10 end as `the check's own march failed: no step is short enough`, 1 crashes. *Registered*, through the service, 497.30 K, N = 4: UNVERIFIED for that reason alone, on a converged run. The crash itself was seen on the cheap method only; 40 tries near it on the registered one gave none.
- So X13-V7-NO-INTERMEDIATE is not closed as R-1447 says: rounding still decides it for a reactor that is fast at its inlet.
- *Minimal correction:* `stage` reads an amount between -1e-15 of the largest feed and 0 as 0; and `shrinks` is at least 0.1, with the guard on h after every step. With the first alone all five cases of `SERIES` pass, at most 2e-9 of the limit from the claimed outlet. A state that is accepted today does not change; the 16 controls must show it. Test: `SERIES`.

**2. SHOULD-FIX (a later order). Rounding can refuse a right outlet (X13-V7-PLACE-ROUNDING: yes).** M. See question 2.

**3. SHOULD-FIX. The first reason and the action are not true for the 13 new refusals seen.** All 13 are two reactions with the same ν (the shift by two rate laws), and in 12 the jump is in element 1. There the split of the extents between the two is wrong, but their sum, and so every amount at the outlet, agrees with Radau to about 1e-6 mol/s in the 6 repeated.
V7 judges extents (spec 3.3), so it refuses, and says "ends 0.13 mol/s from the outlet" of an outlet stream that is right. Words: question 5; before 0.8.0. *Needs a decision, later:* whether V7 should judge the amounts ν ξ instead. I would keep the extents, which are served results too, and say "extent".

**4. SHOULD-FIX. Tests.** See question 6.

**5. NOTE. The order refuses right outlets without any rounding.** With an ignition inside, 15 of 130 right outlets were refused, nearly all for an order below 1 at an ε of 0.0016 to 0.97 of its limit (orders to -21.6: two grids ignite at the same node). The base does the same. The jump march knows the answer in each of them; see the proposal in question 2.

**6. NOTE. One more outlet that passes at 9.9 times the limit, without a jump** (N = 8): two reactions with the same ν, one reversible and one not, 689 K. They run against each other, with extents of 1257 mol/s for a feed of 4, and these hide a layer at the inlet. The amounts at the outlet are right to 1e-8, so no user sees it.

## The questions

**1. The code against ruling 16 and CHECK3: yes, but for finding 1.** R: 11 points of the rule (weights, 0.01, the floor, the start at the first jump, steps of at most 1/(4N), Newton from the step's beginning alone, one last step of 1/1024 made once, its failure, the distance with ε's limit, a failed row kept, the raised slope) and the six changes, all there.
One difference: ruling 16 also calls an element of the 4N march a jump where Newton's steps from its beginning do not converge; `outlet` (`:363`) reads the misfit alone. Spec 3.3 says the misfit alone too. No wrong outlet was traced to it.
- *`unsupported` when `MarchError` is raised:* the right outcome. The check could not judge, and FAILED would say that the outlet is wrong. "No step is short enough" tells a user nothing; say "a march in shorter steps found no solution from element 1 on".
- *Time:* it cannot run for very long by design, since below the floor of 1e-11 every step is accepted. M: at most 580 steps in 137 marches with a jump, about the time of the three marches before it. A 0.1 floor on `shrinks` keeps that.

**2. Yes, a right outlet can be refused by rounding; the base does it equally.** Two right outlets, with k_ref moved by j times 2.3e-16, j = -12 to 12 (shift and methanation, H2 0.05 and CH4 0.01 fed; `ROUNDING` in the script, whose method differs in its last digits, gives 24 and 1, and 2 and 23):

| N | E_a, kJ/mol | From the resolved outlet | V7 on the branch, 25 runs | On the base |
| --- | --- | --- | --- | --- |
| 32 | 177, 38.7 | 0.04 of the limit | 19 pass, 6 fail (order 0.649) | 19, 6 |
| 8 | 128, 35.7 | 0.15 of the limit | 2 pass, 23 fail (order -5.344) | 2, 23 |

*Why.* Where the ignition is mild, stages 2 and 3 of the igniting element differ by 1e-3 to 0.03 of its change, above `_HOT`, so stage 1 may stay cold. The outlets of the two solutions differ by far less than ε's limit, but the order is formed from just such differences.
*How likely.* Both solutions exist on some grid in most such reactors, but the verdict depended on the choice in 0 of 250 right outlets of random reactors with an ignition: below about 1.2 % (95 %). Near a case already close to order 1 it was 13 of 66. No wrong outlet was seen to pass by it.
*Proposal, not for this merge (needs a decision; I would take it):* where ε passes and an element jumps, the jump march alone decides, and the order is not asked. That ends findings 2 and 5 together. It passes outlets that V7 refuses today, so it needs a ruling and the scans of ruling 16 again. Moving `_HOT` does not help: the gaps have no empty range.
The rehearsal script was not used; the change of k_ref stands for it.

**3. V7 should not refuse by the growth number; it should use it to choose the steps.** M:
- 887 further reactors, N = 1, 2, 4 and 8, of which 643 cooled ones at 0.75 to 1.5 times the balancing duty: 297 pass V7. Of these 291 are right, with a largest growth per element of 1.3; the next is 0.9. One is wrong (finding 6), and 5 were not decided by a finer march. So between 1.3 and 59 there is nothing in these scans, and right reactors at N below 8 do not come near 3.64.
- One of the 5 is of the kind X13-V7-BALANCE: N = 2, 1.008 times the balancing duty, growth 67.6; the finer march leaves the balance and stops.
- *But a right reactor can have any growth:* a reaction at rest because its autocatalyst is absent (methanation of order 1 in CH4, none fed) beside a slow shift, N = 1: growth 13.3, outlet right to 4e-4 of the limit. A refusal at 3.64 would be false. (Today V7 is `unsupported` there, for cause (a) of finding 1; the growth was read with that repaired.)
- *A march whose steps have a growth of at most 0.5 is right at the balance.* Registered, the three cases of CHECK3: 100 K hotter at z = 0.146 and 0.087, 60 K colder at 0.163; LSODA has 0.146, 0.088 and 0.162. CHECK3's "no cure" is about steps of 1/(4N).

*The rule in words, for a later order:* where ε and the order pass and an element of any of the three grids that does not jump has a growth above 1, march from the inlet in steps that do not jump and whose growth is at most 0.5, and judge the outlet by ε's own limit.
*Its limit:* with a total growth above about 23 (a departure of 1e-16 reaches 1e-6) rounding decides which side the march takes. It then refuses, rightly: no real reactor stays there. It wrongly refuses nothing found here. It does not hold up this merge, and L-X13-4 covers the gap until then.

**4. `_shifted`: yes, within Newton's tolerance.** D: the residual does not use the raised feed. The stop reads the size of the move, which the slope sets, so a slope too large by a factor f stops early by f; the amounts, which stay positive, bound that by the 1e-7 of the feed where the raise is used.
M: three reactions in series, orders 0, 1, 1.1, 1.5, 2 and 3, partial pressure, concentration and fugacity, N = 2 and 16, rate constants over 13 decades, with the raise 1, 10 and 1000 times the built one. In the 138 of 288 cases where two or more raises give a march, the outlets differ by at most 1.5e-11 mol/s. In 138 none gives a march: a negative amount, some of them the scheme's own at N = 2, some cause (a); they were not separated.

**5. The words.**
- *Reason 1* (`:446`): the number is true for an extent, not for "the outlet" (finding 3); and in 12 of the 13 there is no ignition to place, but a fast reaction at the inlet beside another one. Say "a march in shorter steps gives an extent that differs by ... mol/s (limit ...): the elements place this jump wrongly, or make one that the reactor does not have".
- *Reason 2:* true where it was seen (A54). I looked for a false one, a reactor that ignites a little earlier with a fast tail, and found none in 180 runs; a better aimed search failed for my own reasons.
- *Action:* "the reaction ignites near the outlet or a slower one continues behind the ignition" is false for those 12, and for X13-V7-AUTOCATALYTIC, where the reactor does not ignite and more elements do help (registered: the extent is 0.93 at N = 4, 1.05e-3 at 8 and 9.25e-4 at 16; the reactor has 9.23e-4). It is also not said for reason 2, which does not contain "jumps". Proposed, for the last sentence:
  "If the reason says that the profile jumps, or that the reactor ignites at its outlet, look where. In the first element a fast reaction at the inlet competes with another one, or the elements are too long for a reaction that speeds itself up: use more elements or a lower feed temperature. Further on the reaction ignites: more elements may then not be enough (the largest number is 256), and a somewhat larger or smaller volume, or another feed temperature, moves the ignition."
- *L-X13-4:* true. "A small change of the duty shows it": the duty moved by 0.2 to 5 % either way, 20 runs, registered: the check fails in all 20, while the extent at the outlet moves by about 5 % at most. So say "with a small change of the duty the check fails".
- *`docs-site/guide/generic-units.md:61`*, for "and the check ... to 1e-6": "and the check `discretisation.<unit>` fails when the outlet is not resolved to 1e-6. Its reason gives a number of elements to try. Where the composition jumps within one element it gives the place of the jump and the distance from a finer calculation instead, because more elements may not help there."

**6. The tests.** The engineer's four controls stand (read, not repeated). A55's second reason is not too loose for the rule, which is judged on `PLACED` on both paths, but on that path nothing says that ε passed: add `found.row.value <= found.row.tolerance`.
Two more, on a copy of `src/`, with the file of the jump rule but A56:
- `_SMOOTH` 0.1 for 0.01: 10 of 15 fail. Good.
- **The distance allowed 1000 times ε's limit (`:442`): all 15 pass.** The refused cases are at 1142 times the limit or far more, the passed ones below 0.01. So a jump rule that lets an extent be wrong by 1e-3 of itself would go unseen. Add a case between 1 and 100 times the limit; `SERIES`-like reactors with two rate laws of one reaction give them (N = 2: 10 times; N = 8: 4 times).
No test reaches a `MarchError` or a very short step in `divided`; finding 1 is there.

## Statements checked
38 of about 60 in the originals and the texts a user reads: the 11 points and 6 changes of question 1; 14 sentences of the reasons, action, L-X13-3, L-X13-4 and guide; 7 numbers of part X13-WO20 (the growth table against its JSON, 2^-100, `_HOT`). Not true or not whole: 5 (question 5; "closed" for X13-V7-NO-INTERMEDIATE).
Not decided: "can fail with every number of elements" (L-X13-4; ruling 16's argument was read, not run at N = 256).

**Not checked.** Methods without a phase face; other platforms; the crash on the registered method; the two notices of X13-WO13 beyond reading them; F0, A53 to A59 and the 16 controls, as told; the times of the log; more than two reactions, but for question 4.
