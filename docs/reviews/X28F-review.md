# X28F review (design lane, `reviewer`, once for the package)

Brief `docs/briefs/X28F-REVIEW.md`; diff `da083b80b..401984afc` on `wp/X28F`; 2027-01-02. I changed no code. [M] = measured by me on the built code, [R] = by
reading, [E] = the engineer's evidence, read and not repeated. "Base" is da083b80b: for these runs it behaves as 0.8.0.

**Verdict: merge after the named repairs M1 and M2, both text only** (one small work order). The rule of Revision 3 is right and the code is the rule. I found no
run that converges today and moves, and no wrong result that is `VERIFIED` by one of the new starts in the order in which a user gets them, in about 1000 flowsheets
of my own. S1 is the one change of the code that I advise. It is not a condition.

## 1. Findings

**Must fix**

- **M1. The changelog breaks the site** (`CHANGELOG.md:47`). The job Site at the head of the branch failed (run 53267943224): *"changelog.md contains a link
  'docs-site/guide/limitations.md#...', but the target is not found"*, *"Aborted with 1 warnings in strict mode"*. The last three Site runs of `main` passed. Correction: the link's
  target becomes `https://computational-chemical-engineering.github.io/openflowsheet/guide/limitations/#known-limitations-worth-knowing-first` (the heading exists,
  `limitations.md:50`). It is the only link that the build objects to. The job must pass before the merge.
- **M2. The sizes of the known limitation are too small** (`docs-site/guide/limitations.md:64-66`, `CHANGELOG.md:45`, `docs/design/X28F-bound.md:248`). The text says at most
  6.6e-8 mol/s (purge 1/1000), 7.4e-7 (1/10 000) and "at most 8 % of the trace itself". `VERIFIED` runs, identical on the base and on the branch, CO 1 mol/s and the trace
  H2O fed to a `std.cstr` of 0.9 m3 at 500 K and 1 bar whose outlet returns, against a hand balance [M]:

  | Purge | H2O fed, mol/s | Result, mol/s | By hand | Error |
  | --- | --- | --- | --- | --- |
  | 1/1000 | 2.62e-10 | 2.6186e-7 | 9.756e-8 | 1.64e-7, +168 % |
  | 1/10 000 | 3.52e-10 | 3.5171e-6 | 9.569e-7 | 2.56e-6, +268 % |
  | 1/10 000 | 1.30e-11 | 1.3008e-7 | 4.423e-9 | 1.26e-7, 29 times the true flow |

  In each row the result is the feed divided by the purge: the reactor converts nothing, and its rate row passes because the whole feed is below 1e-9 mol/s. So 1e-9/purge is the right estimate,
  and the sizes are only those of a sample (the second check's had larger feeds). Correction, both public texts: "In the cases measured, a
  `std.cstr` with its outlet returned, the error was at most 1.7e-7 mol/s with a purge of 1/1000 and 2.6e-6 mol/s with a purge of 1/10 000; an estimate of its limit is
  1e-9 mol/s divided by the purge. Where less than about 1e-9 mol/s of the component is fed, the result can be many times the true flow (29 times in one case)." The 8 % goes. The
  number of wrong cases that the advice mended becomes 57 (37 and my 20). In the note's row: "at most 8 % of itself in the check's sample, +2841 % in the review's".

**Should fix**

- **S1. The last start still accepts wrong states that the rule could refuse: judge every state that passes 5.2 in it** (`newton.py:572`; K03 5.3 (g)) **[needs a decision; I would do
  it, before or after the merge]**. (g) looks only after a hold or a refusal. A full step that lands within the row tolerance, after other steps, is not judged, and the design leaves that as
  "today's fault". But nobody has the last start today, so there is no run to keep unmoved. [M], 2000 draws each of four rate forms, wrong = off by more than 2 tau from the root:

  | | Blocked, then converged | Wrong, not judged | Wrong, judged | With every state judged: converged / wrong |
  | --- | --- | --- | --- | --- |
  | self-accelerating | 542, 484 | 13 | 1 | 484 / 1 |
  | square | 888, 888 | 28 | 0 | 888 / 0 |
  | root law | 1028, 1028 | 19 | 2 | 1028 / 2 |
  | inhibited | 971, 971 | 26 | 0 | 971 / 0 |

  On the public route, 70 trace tanks with the last start alone: 1 of 25 that it solved was off by 1.93e-7 mol/s and `VERIFIED`; with every state judged 0 of 25, one iteration more, none
  lost. Correction: the condition becomes `if self.hold_tolerance is None or not np.all(np.abs(array) <= self.tolerance): return None`, and `after_held` and `refused` go. That is
  less code, and it closes the gap of S2. Of the tests only `test_control_a_refused_states_successor_not_judged` then fails, a control of the words that go.
- **S2. The judgement does not pass from one attempt to the next** [R]. `after_held` and `refused` belong to one attempt. A refused state from which no step is accepted ends `BOUND_BLOCKED`; if
  the controller then opens another attempt there, 5.2 closes it at iteration 0 without (g). The note names this and keeps it (section 11, "fact: a case"). My harness looked for it in every run: 0 hits.
- **S3. Nothing tests which tolerances the v2 route hands over** (section 7, survivor 1). K03 5.3 (g) judges every variable that has one; with flows only, all tests pass. Correction: assert the keys and values of
  `V2Problem.hold_blocked` in the last start for a sheet with a pressure and a heat rate among its variables, and None outside it.
- **S4. Exact counts in the controls** (`tests/test_x28f_hold_blocked.py:432`, `:450`: `== 22`, `== 320`) depend on the last bits of `exp` and `log`, and CI runs on four platforms. A control needs `> 0`.
  CI of the head (run 53267943226) was still running when I wrote this, so "CI green on all four legs" is open; where it is green on all legs, this is a note.

**Notes**

- **N1. A sentence of the design is false** (`X28F-bound.md:104`): for a blocker that asks for less than 0, *"no state inside the bounds is nearer"*. Where the rate is self-accelerating the row's
  slope has the other sign. [M]: 0 accepted, the only root in the bounds 4.7e-3 mol/s, at a wish of -4.2e-11; the same with 3.1e-2. No tolerance on d sees it, so the rule cannot be blamed.
  Say instead: "true where the row's slope has the sign of a loss; for a self-accelerating rate the state is within the row tolerance and the root can be elsewhere".
- **N2. F3 is not gated, and the proof in section 6 does not name it** (`phase/contract.py:616`). It acts in every solve. In the base a `DomainError` in the closure of the second start of a tank was dropped
  without its attempts; now its failed result is merged. A tank that converges by its third start after that keeps its state and certificate but reports other attempts [R]. I built no such case. Name it.
- **N3.** `last_start_used` says *"did not succeed from any of its usual starts"* (`notices.md:566`). After a refused first solve only the first was tried. "From its usual start or starts" is true for both.
- **N4.** "Nothing in the result or its certificate shows it": all 8 wrong traces of one sample carried `near_threshold` on a residual of the reactor, but so did 32 of the 64 right ones. It is no sign to rely on; the sentence may stay.
- **N5.** Two states by the last start alone have a self-accelerating tank *not ignited*, with 1e-12 mol/s H2 fed and an extent of -1e-12, `VERIFIED`. They are roots within the row tolerance, the notice
  `steady_state_not_unique_checked` is there, and in the natural order the earlier starts find the ignited state.

## 2. Question 1: the rule

Right. |e_j| <= 2 tau_j holds where a root in the bounds is near and J is regular, which is the check's derivation; I followed it and agree. It ends: each accepted step lowers the merit, and the iteration, stagnation and
attempt limits stay [R]; no loop in 40 000 core draws. Against Revision 2: judging the state after a refused one only adds refusals, so Revision 3 accepts nothing that Revision 2 refused [R]. A right state
refused for ever would need rounding of d above tau: 60 loops with purges of 1e-2 to 1e-7: one refused state, at 1e-6, and that run went on and converged. The sign limit tm < -1e-12 is above the rounding of the flash in my duties
(smallest used: 1.0e-9).

## 3. Question 2: the code

The code is the rule in every point I compared [R]: the blockers' entries set to 0 before the second `_bound_aware` and in the record (`newton.py:584-637`), the judgement with the state's own Jacobian, the refusal's memory, the merit test
unchanged, `_first_solve` only for `reactivation_seed_unavailable` alone, `_held_set_stands` with its three conditions, `within` cleared per call. `released_set` is the old function moved, same body (compared by `diff`).

## 4. Question 3: nothing moves

Gates [R]: `hold_blocked` is None unless `last_start` (`v2_compiled_run.py:1153-1160`), and then `_judged_step` returns at once and `held` is empty; `phase_routing` reads the open assignment only in the last start (`:1376`); the third and the
last start run only after all earlier ones failed; `start_notices` only for these; F4 and F5 only where today ends in a refusal or an exception. F3: N2. [M]: 20 ledger files of my choice; one is new, so 19 compared on both trees:
419 runs, **349 converge today, 0 moved**; 70 fail today, all with the same end. [E]: 953 runs, 801 converged, 0 moved; F0 PASS.

## 5. Question 4: can a wrong result end `VERIFIED`

My flowsheets against a closed form, a hand balance or the unit on its feed alone [M]. "By the new starts" counts the last start, and the third where the sheet has no tank:

| Family | Sheets | Converged by the new starts | Wrong there |
| --- | --- | --- | --- |
| Conversion reactor in a loop, closed form | 220 | 26 by the last, 8 by the third, `VERIFIED` | 0 |
| Drum in a loop, each phase returned | 110; 60 again, last start alone | 33 by the third; 15 by the last alone | 0 |
| Drum duties 3e-9 to 1e-6 mol/s above the boiling point (9 feeds) | 71 | 24 by the last, `UNVERIFIED` | 0: within 5e-11 mol/s of the line through the other duties |
| Self-accelerating tank, two orders of the units | 124 | 2 by the last | 0 |
| Trace in a loop: plug flow, conversion | 140 | not counted | 0 |
| Trace in a loop: tank | 380 | none by the last in the natural order | 20, all by the third start that 0.8.0 has too (M2) |

One drum (feed 5e-6 from pure, 0.1 % purged) took 515 s on the base to end `STAGNATION`; the two more solves of a failed run can take as long again. The changelog says so.

## 6. Question 5: the limitation for a user

True but for M2, and readable without the repository: a chemical engineer learns when it happens, how large, and what to do. The advice held: all my 20 wrong cases were right (within 1e-8 mol/s) after the second solve, which took one iteration.
The energy row (1e-6 W) forces that iteration. I found no second result that was unchanged and wrong, so no false trust; I have no proof that none exists. "Reacts" is the right condition as far as I tested; a trace that does not react I did not finish.

## 7. Questions 6 and 7: mutants and tests

Killed [M]: tolerance times 2; every state after the first hold judged; the last start after the latest outcome in place of the first; `within` not cleared; the report with its own tm; the third start keeps the hint; the last start after any refusal.
Survived: **(1)** the v2 route hands over the tolerances of flows only (`v2_compiled_run.py:1160`; 136 tests passed): S3; **(2)** the record of a held step keeps the held entries (`newton.py`, `step_scaled[[*released, *held]]`;
132 passed): only the recorded step is wrong, one assertion on its norm is enough; **(3)** a refused state whose step is blocked is accepted (`newton.py:580`; 132 passed): this did not act in any run I have: of 4766 judged
states 683 were refused and none of them was blocked, because all blockers are held at once. No test needed.

Tests that pin the implementation: the exact counts (S4); the exact step lengths and `factorizations == iterations + 1` in `tests/test_x28f_hold_blocked.py`; patches of `_within_hold_tolerance`, `_jacobian`, `_rejection`, `_held`;
`tests/f6/test_held_set_routing.py`, which writes the rule a second time; iterations `[2, 0, 0]` and tm to 1e-12 in `tests/f6/test_cold_recycle.py`. The physical tests (steep reactants, random steps, duties, mass balances) pin behaviour.

## 8. The card

| Condition | My word |
| --- | --- |
| (a) independent review, Revision 3 included | met by this review |
| (b) all runs that converge today compared on the real code, 0 moved | met: 801 [E], at 92550eb71, before `main` was merged; the change's own lines are the same after it (I compared the two diffs). 349 repeated by me at the head, 0 moved |
| (c) 3 reactant cases and 400 random steps solved | met (25 tests passed, run by me) |
| (d) the 3 duties give a result | met (34 tests passed, run by me); the third converged before too |
| (e) public known limitation that names 0.8.0 | not met until M1 and M2: the text is there and names 0.8.0, the sizes are wrong and the page does not build |

## 9. What I checked and what not

About 50 of about 65 statements of the changelog section, the limitation, the two notices and sections 4 to 7 of the note, each against the code or a run. Not decided: the sizes in the note's tables that I did not repeat, and the run times. Not examined:
F0 and the wide run (read only), the dynamic route beyond its call sites, bundles and replay beyond the tests, units other than reactors and drums in the new starts. "Not found" here means not found in the searches named above.
