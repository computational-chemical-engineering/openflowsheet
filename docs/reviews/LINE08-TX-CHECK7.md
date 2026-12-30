# LINE08-D08-TX-CHECK7: the screen of a held solve (TX-design 15.1, ADR 0064 Proposed Amendment 13)

Design lane, `derivation-checker`, 2026-12-27, at 11b1f0ce2. Tags: [D] derived from the code or a text, [M] measured, [E] estimate.
Scripts and logs: `~/.cache/line07/d08txc7/` on TR09.

**CONFIRMED UNDER ADDED ASSUMPTIONS: the rule holds with corrections.** The refusal, the restart, the counts and the stores are as claimed. "No digit moves" is true only where the kernel's flash would not have answered S. The note names one way in which it does; there is at least a second, measured here with the repository's own kernel: a new phase below tau_beta = 1e-12. It needs a dissolved trace with K above about 1e4. The text must name it. "No phase is missed that is found today" holds in every case.

## The claim, and what it needs

In a held solve, once the present line search has a refused trial whose signature is adjacent to the frozen set S, a later trial of it with iota < -tau (1e-8) is refused without the question and reports that earlier signature. Claimed: accepted iterates, restart state, its set, the counts of patience and of the cycle rule and the closure's verdict keep every bit, but where the kernel's search misses the W that the tracking holds.

It needs, one trial at a time:
- **(A)** at iota < -tau the question would not have answered S. Only the answer S lets a trial pass the screen (`_Run._screen_slot`: another set reports it, an error of the flash gives `out_of_domain`);
- **(B)** which refusal it is, and with which signature, is not read;
- **(C)** the question leaves nothing behind that a later number depends on.

(B) and (C) hold. (A) does not hold as written: the note names one way in which it fails, and there are three.

## Question 1: is iota < -tau a witness for the kernel's own flash? Not always

*Where it is one* [D]. For one phase at given (n, h, P) the frozen set has one T on its branch, since h rises with T at fixed P (c_p > 0). At given (n, u, v) likewise: u gives T on the branch (c_v > 0), then P. So a kernel that answers the same phase on the same branch does so at the trial's own T, where the test finds tm <= iota < -tau. That the specification is h and not T is by itself no gap.
At one component the kernel compares h with the saturated values and keeps every lever amount that is not 0.0 (64-b), so there is no gap either.

*Where it is not:*

1. **The window below tau_beta** [D, M: `fact1.log`]. ADR 0064 D1 (64-c, `within_tau_beta`): at C >= 2 a witness whose slot, staged and solved, holds less than tau_beta = 1e-12 of the matter is dropped, and the flash **answers S, with tm < -tau in its own report**. `multiphase._t_attempt`, `_t_union` and `_tp_stage` do it. Here the kernel finds W and still does not refuse S. So fact 1 of 15.1 ("the kernel and the closure both refuse S where ... tm(W) < -tau") is false for the kernel; it is true for the closure, whose `stability` has no such rule.
   Width: a new phase of amount beta changes iota by Q beta, Q = sum_i (w_i - x_i)^2 / x_i to leading order for ideal phases, plus a term of the enthalpy, about (Delta h)^2 / (c_p R T^2), which is of order 10. So the window is -Q tau_beta < iota < -tau, and it is not empty where Q > 1e4: a dissolved trace of a gas with K > 1e4 (Q is about K x K = K at the bubble point), or a trace of a heavy component in a vapour with K < 1e-4. N2 or H2 in water near 1 bar is there (K about 1e5 [E]). The synthetic fluid of the note's cases is not, so none of its runs could show it.
2. **A set of the same name at another T** [D, not run]. The answer is compared by its rendering (`kernel != slot.value`). With two liquids S = VAPOR+LIQUID names the vapour with either liquid. Near a heteroazeotrope the metastable vapour + liquid 2 below T3 and the stable vapour + liquid 1 above it can have the same z, P and h: with z a distance eps from y*, the enthalpy of the first lies about c_p eps / |dy/dT| below the vapour's, the top of the three-phase range eps (heat of condensation)/(y* - x_1) below it, and the first is the smaller. The kernel then answers S by name while iota of LIQUID.2 is far below -tau. No band of any width covers this one.
3. **A delegating method** [D, not run]. Its flash accepts the in-set solve "whatever its test reports" (`_t_attempt`: `report.witness is None or given`), so its answer rests on the provider's own tolerances and not on tau. I found no refusal of such a method in `application/v2_dynamic*.py` or `dynamic/`, which is not a proof that a run in time admits one.
4. The note's own exception, a search that misses W. The closure runs the same trials (`test_set`), so it misses W too: see question 5.

## Question 2: is a later signature of the line search never read? It is written, never read

[D] A trial's signature goes to four places.
- `WallObserver.candidates`: read by `select_restart` alone, which returns the **first** adjacent one. A later entry cannot be it. `iterations_with_wall` has the iteration already, so patience, `should_close` and `stalled_at_the_wall` are unchanged; the halving index counts every rejection of either kind.
- The `trial` event of the trace. It changes, but a held solve gives `Trace()` and drops it.
- `_Run.signatures` (a dictionary read by key) and `_Run.refused_at` (read at the bytes of the restart's opening, which asked).
- `_Run.flags`, in `ContractResult.flags`. `Regroup` reads `outcome`, `converged`, `x`, `signature` and `len(attempts)` of the result and nothing else; `_limitation` comes from the index at the end state.

So "no later signature is read" is right for the results. The trace and `flags` do differ, which matters if the keyword is ever set in a steady solve. The text should say it.

*Two points* [D]. The frozen signature is one tuple, "adjacent" is a statement about all of it, and `select_restart` returns one candidate. If point A changes at the first refused trial and point B alone at a later one, both are adjacent, the first is chosen, and B's set is found by the next attempt, as built. A slot that leaves at one point while one enters at another is adjacent too (each point one step). A form that flips (`_zero_flow_report`) is a candidate like another: the trial evaluates no point, under both rules.
The points behind the refused one must still be read, since `_Run.screen` reads all of them and their W moves; (b) says so.

## Question 3: a later answer that is not adjacent, or a flash that fails: no effect

[D] A set that is not adjacent: refused as built, a candidate that `select_restart` passes over. A `DomainError` or `StatePointRefusedError` of the flash: `out_of_domain`, reason `invalid_trial`, refused as built, no candidate. With the rule it is `phase_update_required` with the earlier signature. In both the step is halved once and the iteration is at the wall already. [M] 937 late answers that were not adjacent, and in another set of solves 5354 late flashes that failed, moved no state (below).

## Question 4: what not asking leaves out: nothing that is read

[D] `MaterialModel.discover` writes only `_native`, the store of one flash per point, by exact input, whose answer is the flash's own, and the counter `LABEL_INPUTS`. It does not touch `_signatures`, `_faces`, `_solved`, `_tracked` or `_cache`; the solves of the frozen set start from the opening and not from the last flash. The tracked W moves in `indicators`, which the rule still calls once for each trial and point.
This rests on ruling F5-W2a3 R2, that a flash is a function of its inputs alone; I did not test that again.
The second solve of `_held_solve` (after `BOUND_BLOCKED`) starts from the model as the first left it, W included: equal under both rules by the same count of reads.
Each line search has one Jacobian of its own before it (`newton._jacobian`, no reuse), so "a line search begins at each Jacobian and at the opening" is exact.

## Question 5: the exceptions, and the worst outcome

[D] Where the kernel would answer S at iota < -tau, the trial as built passes the screen and is accepted if Armijo's test holds; with the rule it is halved. From there on the iterates differ.
- *A root of S with iota >= -tau:* both can end there, in different last digits; or the second line search at the wall ends the attempt, the solve restarts in the candidate's set, does not hold there, and ends `ACTIVE_SET_CYCLING`. In a run that is `reinitialisation_failed` where the run as built went on.
- *A root of S inside the window of item 1:* as built the closure refuses it, the kernel names S again, and the solve ends `ACTIVE_SET_CYCLING`; with the rule it does not converge in S either.
- *A missed W:* as built the solve can close in S, which is not stable, since the closure misses W too; with the rule it goes to the candidate's set or fails.
- In no case is a state accepted that the closure as built refuses. "No phase is missed that is found today" holds for all of them.
[M] With a stand-in kernel that answers S for -1e-7 < iota (1500 solves): a trial differs in 212, the outcome or the final set in 6; 3 converge only as built, 2 only with the rule. For -1e-3 < iota: 226, 4, 3 and 0.

## The falsifiers

1. **Fact 1 at the flash** (`fact1.py`): the synthetic fluid with L_A changed at run time so that K_A has the value given; S = LIQUID with a trace of A, 300 K, 1 bar, h its own. PH and TP answer alike. V + L with its vapour fraction, or S:

   | iota | K_A = 1e3 | 1e4 | 3e4 | 1e5 |
   | --- | --- | --- | --- | --- |
   | -1.5e-8 | V + L, 1.7e-11 | V + L, 1.7e-12 | **S**, tm = -1.5e-8, `within_tau_beta` | **S**, the same |
   | -3e-8 | V + L, 3.5e-11 | V + L, 3.5e-12 | V + L, 1.2e-12 | **S**, tm = -3e-8 |
   | -1e-7 | V + L, 1.2e-10 | V + L, 1.2e-11 | V + L, 3.9e-12 | V + L, 1.2e-12 |

   The fractions are abs(iota)/Q with Q = 0.87 K_A, as derived under question 1.
2. **The contract with a stand-in kernel** (`toy.py`): 1 to 3 points, each LIQUID, VAPOR + LIQUID or VAPOR along its own direction, smooth random rows, roots at and near a wall, starts from 1e-6 to 10 away, iota that depends on the count of reads, both cycle rules. The rule was written anew from the text of 15.1, not taken from `variant.py`. 1500 solves for each kernel:

   | Kernel | Solves in which the rule acts | Questions, as built and rule | Trials whose state or reason differs | Outcome or set differs |
   | --- | --- | --- | --- | --- |
   | refuses S wherever iota < 0 | 562 | 41898, 33583 | 0 | 0 |
   | the same, and 30% of its flashes fail | 720 | 50220, 32546 | 646 solves: see below | 0 |
   | the same as the first, with a form that flips (1158 solves; 342 stopped on a gap of the stand-in) | 491 | 35201, 24760 | 0 | 0 |

   With failing flashes the reason of a trial changes from `invalid_trial` to `phase_update_required`, as question 3 says. My script counts states and reasons together there, so for that kernel I have the equal outcome and set, not a separate count of equal states.
   The script's stricter comparison of whole results reported differences (275 in the first row). In the first 60 seeds all 11 are one observation, `residual_norm`, that is nan in both runs, and nan is not equal to itself. A run with a comparison that is safe against nan (`job2.sh`) stood in the machine's queue for over 40 minutes and was withdrawn; the equality of the states rests on the hashes of the trials.
3. **A start far from the event** (`far.py`, with the note's `variant.py`): TX-9B at 1e-4, the held solve at the vapour's end, with the start of the drum's P moved by +-1e-3 and +-3e-2 of itself, or its h by +-1e-3 and +-2e-2, at d = 0 and -1e-5. In 8 of 16 the prescribed set does not open at that start (`EVALUATION_ERROR` before any trial, the same under both). In the other 8: outcome, set and bits equal, 5 flashes in place of 25. (The shift of `scan2.py` missed because it moved `L~h`, an outlet's column, and not `drum~x[p]` or `drum~x[h]`.)

## Corrections needed

1. **15.1, fact 1 and "Why no digit moves"; ADR 0064 Amendment 13, "An indicator below -tau_tm is a witness against the frozen set, so ..."**: false for the kernel as written. Minimal text: "The closure refuses S there. So does the kernel, but where its flash answers S all the same: its search misses W; the new phase would hold less than tau_beta (D1, `within_tau_beta`), which needs K above about 1e4 or below 1e-4; its answer is a set of the same name at another T; or it is a delegating method, whose answer does not rest on tau. There a trial is halved that was accepted, the digits after it can move, and a solve can end otherwise than as built. No state is accepted that the closure refuses."
2. **"No later signature is read"**: add "by the restart, the counts or the run in time; the trace's `trial` events and `ContractResult.flags` differ". Needed before the keyword is ever offered to a steady solve.
3. **TX-WO10, a test beside (4)**: a stub kernel that answers S at iota = -3e-8 after an adjacent candidate. It fixes the named behaviour (refused, no question) and shows as built the other one. "Bits equal" stays a test of the cases listed, not a property of the rule.
4. *Implementation:* no change is needed for safety. If the bits are wanted in the window of tau_beta too, the trial must ask while abs(iota) is below about 10 Q tau_beta; that costs questions only where Q > 1e3, and it does not cover the other two cases. Default: name it, leave the rule.

## Not checked

- Items 2 and 3 of question 1 are derived, not run: no two-liquid method and no delegating method was tried, and whether a run in time admits a delegating method is open.
- No run in time, and no held solve of a real flowsheet, was made with K above 1e4: the window is shown at the flash, and its effect on a solve with the stand-in kernel.
- Two real vessels at a wall in one line search: only on the stand-in problem. Points with a conserved basis (`phase/reactive.py`, which has a `within_tau_beta` of its own) and solids: not examined.
- That a flash is a function of its inputs alone (F5-W2a3 R2) is taken as settled. The note's table of times and bits was not run again.
