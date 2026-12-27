# X07b ruling 1: what a run of NLP-INF and NLP-1 must show on another platform or processor
2026-12-26, design lane, order LINE08-X07B-R1. Register R-1375, R-1376. It answers X07B-4-1 and X07B-4-6 of `docs/X07b_DECISIONS.md` and replaces words in section 5 of `docs/design/X07b-environments.md`. It changes no spec, no ADR, no
program, no tolerance and no recorded file. **The rules were found by looking at the results they judge**; so each expectation below comes from a closed form or from the report itself, not from those results.

## 1. Facts
**The machines.** "Dispatch 1, 2" are CI runs 51970492717 and 51980807230; the last three columns are NLP-INF's starts 0, 1, 2 (Ipopt status : iterations).

| Machine | NLP-1: iterations, candidate | Start 0 | Start 1 | Start 2 |
| --- | --- | --- | --- | --- |
| Linux x86-64, the recording workstation; `OPENBLAS_CORETYPE` unset, `Haswell` or `Zen` | 21, 16, 17; start 0 | 2 : 181 | 2 : 239 | 2 : 104 |
| the same machine, `Nehalem` | same; start 0 | 2 : 164 | 2 : 195 | 2 : 100 |
| the same, `Sandybridge` | same; start 2 | 2 : 140 | 2 : 348 | 2 : 98 |
| the same, `Prescott` | same; start 2 | 2 : 164 | 2 : 307 | 2 : 110 |
| the same, `Core2` | same; start 2 | 2 : 145 | 2 : 337 | 2 : 99 |
| Linux aarch64, dispatches 1 and 2 | same; start 1 | 2 : 160 | 2 : 325 | 2 : **100 and 106** |
| macOS arm64, dispatches 1 and 2 | same; start 2 | 2 : 149 | 2 : 338 | 2 : 105 |
| Windows x86-64, dispatches 1 and 2 | same; start 1 | 2 : 145 | **-1 : 500** | 2 : 98 |

- NLP-1 is stable: on every machine 21, 16, 17 iterations, and start by start the V5 residuals agree with the recorded ones within 5.8e-13 (within 5e-14 without `Prescott`). NLP-INF is not: a last-digit change moves its path. **Two runners
  of one platform already differ** (aarch64, start 2), and Windows differs from Linux x86-64 with the same kernels (`Zen` for Ipopt's OpenBLAS, `Haswell` for SciPy's). Under today's comparison the four other kernels fail on 35 paths of
  NLP-INF, and three of them on NLP-1's candidate gradient, on Linux x86-64 itself.
- **Windows' start 1 (Ipopt's log).** It does not cycle between points: it creeps in place. It is in the restoration phase from iteration 320 to the end; from 430 to 500 every step is 1.03e-8 long in Ipopt's own measure (7e-7 in all), at
  the last barrier value 1e-11, with the violation at 1.52e-2 and the dual infeasibility between 1.03e-8 and 2.09e-6. No evaluation error. The violation is 1.5e6 times Ipopt's tolerance, so the point is not nearly feasible. Why Ipopt's own
  test did not end it there is not known. The remark of X07B-4-1 that it is no least-infeasible point is true of its decisions simulated again, not of Ipopt's own state.
- **The limit was not reproduced on Linux.** 32 solves from start 1 with `T_spec` moved by -6 to 25 units in the last place all end by the verdict, after 170 to 353 iterations. The last digit alone doubles the length of the path, but the
  ending at the limit is seen on Windows only, twice in the same way.
- **Closed forms.** With `F = (1, 1, 1)` the vapour's `S4.n.A` is that of one flash of the fresh feed at `T_f` (spec 4.3), so `g(T_f) = (S4.n.A(T_f) - 1.05)/3` does not depend on the split fraction `r`, and it increases in `T_f` (claim
  C12). Its largest value on the box is `g(366) = -0.061648418463561272798`, below zero: no decision is feasible, and at `T_f = 366` every `r` is equally infeasible. The objective `phi(r, T_f)` follows from the same flash. With the heater
  liquid, `Q_h = c_p [F (T_h - T_feed) + t (T_h - T_f)]`, `t = r L/(1 - r)`, so `dphi/dr = 200 Q_h c_p L (T_h - T_f)/((1 - r)^2 1e10)`, L being the flash's liquid. `benchmarks/syn001/oracle.py::recycle_oracle` gives all of these in binary64
  without OpenFlowsheet's code. Anchors in `benchmarks/m03/reference_values.json` (`nlp.NLP-1.starts[*].constraint_scaled`, minus 0.1): `g(360) = -0.115925571310171`, `g(357) = -0.153685214098403`, `g(365) = -0.069098162623968`.
- **Measured floors**, over all 51 starts of NLP-INF above, each at its own decisions: `recovery_A` against `g` 1.3e-15 absolute; the objective 3.7e-14 relative; the V5 residual against `|dphi/dr|` 4.4e-14 relative.

## 2. Ruling 1: the words of a report on an infeasible problem (R-1375)
- **Claims of the program, the same on every machine:** the report's status, that no start is verified, that there is no candidate and no local-stationarity claim, the outcome of every V check, the violated constraint, and that each start's
  words follow from its own numbers. **The path of a heuristic:** whether Ipopt ends a start by its infeasibility verdict (status 2) or at its iteration limit (status -1). Spec 8.5 calls that verdict "local and heuristic".
- **Rule.** A start of NLP-INF may end as (`INFEASIBLE_REPORTED`, 2) or as (`SOLVER_FAILED`, -1 with exactly `max_iter` iterations), and in no other way. The report's status stays `INFEASIBLE_REPORTED` on every machine, so at least one
  start must end by the verdict. That is stricter than A37, which stands unchanged. The exception holds for the two fixtures of NLP-INF by name (`nlp_inf_solved.json`, `nlp_inf_start_0.json`), because C14 proves NLP-INF infeasible without
  the program. It holds for no other problem, and for no start that either document calls verified.
- **Why a real fault does not pass.** A solver that cannot converge shows on the problems that have an answer: NLP-1, whose record stays compared word by word, and every benchmark, which G5 wants verified. A false claim of feasibility or of
  success is refused by B1, B2 and B7. A wrong simulation, constraint or gradient at an odd point is refused by B4 to B6, which are sharper than the comparison they replace: they hold for the point the start did reach.

## 3. Ruling 2: the decisions of such a start (R-1375)
**Rule.** The last iterate is judged at its own decisions, against the closed forms (B4 to B6). Compared with the record as before: every word, and for a start that ends by the verdict also `T_spec`, its active set and `recovery_A`, which
the problem determines there. **Left out by name, off the recorded class (section 5) only:**

| Left out, `starts[i]` of NLP-INF | What guards it now |
| --- | --- |
| `iterations`, `evaluations` (already so) | A40: within the limits, no evaluation error |
| `final_decisions.U-SPLIT.split_fraction` | inside its box (`outside_box` empty); its value enters B5 and B6 |
| `V6.objective`, `V5.stationarity_residual_inf` | B5, B6 |
| `ipopt_final.primal_infeasibility`, `.dual_infeasibility`, `.complementarity` | B7 for the first; finite numbers for the others |
| `V2.scaled_difference_inf`, `.worst_variable`; `V4.splits[*].margin` | B7; the outcomes and regimes stay compared |
| only for a start at the limit: `classification`, `ipopt_status`, `ipopt_message`, `reasons[i].code`, `.detail` | B2, B3 |
| only for a start at the limit: `final_decisions.U-FLASH.T_spec`, `V3.active_set`, `V6.constraint_values.recovery_A` | B4, B5 |

## 4. Ruling 3: NLP-1's candidate (R-1376)
- **Rule.** The proposal is right, with one correction. The candidate's `objective_gradient_scaled[0]` is the residual of the start it came from, not a property of the optimum (the closed form is 0). It is compared with the record only
  where both candidates are the same start, on every machine. Every other member of the candidate stays compared. The correction: the starts' own V5 residuals are today compared with the floor 1e-6 (`tau_kkt`), not 1e-11, so they do not
  replace what is left out. For verified starts of the M03 fixtures that floor becomes 1e-11 (`TAU_ABS`), the candidate's own. That narrows a band; the measured difference is at most 5.8e-13, 17 times less. Assertions B8 to B10.
- This is a comparator fix under X07a's P3b, so **row X07a-L13 is withdrawn** in the same commit, and aarch64 needs none.
- **A stable choice among tied starts is not made in 0.8.** "First in start order within 1e-9 relative of the least objective" would amend spec 8.5 and move the candidate of one of the 18 distinct reports that the tests make on Linux x86-64
  (OPT-A2b: start 1 to start 0; on Windows also OPT-C's). It changes no claim: tied starts are all verified and `distinct_local_solutions` counts them as one. Default: later, with the next change of the optimiser (X24).

## 5. Ruling 4: the processor (R-1375)
- **Rule.** What is compared depends on the machine that made the record, not on the platform's name. The **recorded class** is Linux x86-64 with every loaded OpenBLAS reporting the kernel `Haswell` or `Zen` (measured: bitwise equal reports
  but for wall times).
- On every machine: B1 to B10, and the comparison with the record less the paths of section 3. On the recorded class in addition the whole record, as today: nothing is left out there.
- A kernel that cannot be read, or another one, is not the recorded class. The test records which of the two comparisons it made (B11), so that a release run cannot pass on the weaker one unseen.
- X07B-4-7's exception (`q_f2.closest.start`) takes the same condition in place of "off Linux x86-64".
- **No platform-difference row (P3c) for a path that moves with the kernel.** Before such a row is made for a document of this environment, the document is made on Linux x86-64 with `OPENBLAS_CORETYPE` at `Nehalem` and `Sandybridge`; a path
  that moves there goes to P3b.

## 6. Assertions
| Id | Assertion | Number, and why it is there |
| --- | --- | --- |
| B1 | NLP-INF: `status` is `INFEASIBLE_REPORTED`, `candidate` null, `distinct_local_solutions` 0, `local_stationarity` false | exact |
| B2 | each start of NLP-INF is (`INFEASIBLE_REPORTED`, 2, fewer than 500 iterations) or (`SOLVER_FAILED`, -1, exactly 500) | exact |
| B3 | `reasons[i]` follows from start i: `code` its classification, `subject` `start i`, `detail` `Ipopt <name> (<number>); failing V checks: V2, V3, V5` | exact text |
| B4 | V3's active set holds exactly the bounds within 1e-6 (scaled) of the start's decisions, and `violated` is `[recovery_A]` | spec 8.5's 1e-6; `T_spec` ends at 366 or 4.2 K away |
| B5 | `recovery_A` = `g(T_spec)`; the objective = `phi(r, T_spec)` | 1e-8 absolute (V3's `tau_feas`, floor 1.3e-15; 1 mK at 366 K is 7.2e-6); 1e-9 relative (policy, floor 3.7e-14) |
| B6 | V5's residual = the closed `dphi/dr` | 1e-9 relative (policy, floor 4.4e-14) |
| B7 | `primal_infeasibility` > 1e-8, V2's difference > 1e-6, every V4 margin > 1e-3 | their own tolerances (smallest seen 1.5e-2 and 0.75); C10 |
| B8 | NLP-1's candidate has the decisions and checks of one verified start, the first of least objective in its own report | bitwise |
| B9 | the candidate's V5 residual is that start's (bitwise) and is `max abs(dphi - mu dg)` of its own gradients | 1e-11 (`TAU_ABS`; floor 0) |
| B10 | each verified start's V5 residual equals the record's of the same start | 1e-9 relative or 1e-11 (floor 5.8e-13) |
| B11 | the test's report names the comparison made, `recorded class` or `elsewhere`, and the kernels; `scripts/m03_nlp_check.sh` on the release machine fails unless it is `recorded class` | exact |

**Injected faults.** Each must be refused off the recorded class, on a report whose start 1 ended at the limit (Windows, dispatch 2). A prototype of B1 to B10 with today's comparator passed all 17 pairs of reports (dispatch 1: 3; dispatch
2: 3, and the 3 its tests emitted; the workstation: 7; the record) and refused all 32 variants of these (`~/.cache/line07/x07b-r1/judge.py`, its output beside it; it is no test of the repository):

| Fault | Refused by |
| --- | --- |
| a verified start of NLP-1 reported infeasible, or at the limit; NLP-1's status infeasible | the record, on every machine; A35 |
| NLP-INF: status verified; start 0 or 1 verified; a candidate; V3 passing | B1; B2; B1; B3 |
| a wrong active set at a verified start, the candidate's or another; `recovery_A` 2e-8 off at a verified start | the record, on every machine; B8 |
| `recovery_A` 2e-8 off at start 0 or start 1, or computed with 0.75; `T_spec` shown 1 mK off | B5 |
| `r` shown 1e-6 off; V5's residual 1e-6 relative off | B5; B6 |
| the limit at 499 iterations; endings (`SOLVER_FAILED`, -2), (`NOT_VERIFIED`, 0), (`INFEASIBLE_REPORTED`, -1); all three at the limit; a reason that contradicts its start | B2, B2, B2, B2; B1; B3 |
| the bound missing from the active set at 366, or present at 361.8; a violation of 1e-9 | B4; B7 |
| the candidate's gradient 2e-11 or 1e-8 off; a start's residual 2e-11 off; a candidate that is no start, or not of least objective | B9; B10; B8 |

## 7. Words changed, and words proposed
Section 5 of the design is changed with this ruling. ADR 0032 Amendment 2 is Proposed, not accepted; its (c) does not contradict this ruling, so it can stand. Proposed for its last bullet, before "Reproduction from run to run": "Nor, for a
problem without a feasible point, whether a start ends by Ipopt's infeasibility verdict or at its iteration limit. This holds between processors of one platform as between platforms." Its "measured on linux x86-64 only" becomes "measured on
all four platforms (four runs of NLP-1 each)". Default: both go in before the user is asked to accept the amendment.

## 8. Admission
- The numerical part of G5 rests on evidence in hand for all three platforms: with this rule the documents of dispatch 2 (`emitted/`) pass, and the other 47 tests of each leg passed there, the replays included. What is still needed, per
  platform: the work below, a green leg at the merge head (the design's admission rule), and G6: the inventory record, and on macOS and Windows also the card `ofs-08-casadi-runtime`.
- **To build:** (1) the comparison of sections 3 to 5 in `tests/m03_fixture_compare.py`, with the class read by `environments_child._openblas_kernels`; (2) B1 to B11 beside A37 and in the test of the fixtures, and the faults above in
  `tests/test_x07b_environments_leg.py`; (3) row X07a-L13 out of `tests/conftest.py`, and marked withdrawn in `docs/X07a_DECISIONS.md`. (4) Check: the nlp module passes on the workstation with `OPENBLAS_CORETYPE` unset, `Nehalem` and
  `Sandybridge`.

## 9. What this does not establish, and what is open
- That NLP-INF's report is right on other processors than those listed. AVX-512 kernels (`SkylakeX` and later) were not run: this workstation has none. A start that ends otherwise than B2 allows, a report whose three starts all reach the
  limit, or a start at a bound of `r` (B6 holds inside the box) is a stop. Nor that the recorded class gives the recorded digits with another C library.
- That Ipopt's infeasibility verdict is proof of infeasibility (C14 is, and it is not the program's), or anything about other infeasible problems: each needs its own proof and closed form before it may use section 2.
- **What would overturn it:** B2's second ending, if Windows' limit turns out to come from a fault of its MUMPS or its libraries. The sign would be a verified problem that changes there, or an evaluation error; none is seen.
- Open, *needs a fact:* why Ipopt's restoration test does not end Windows' start 1. Settled by the same start with a more detailed log (`file_print_level`) in a later dispatch. Default: not looked into; no claim depends on it.
- Open, *needs a preference:* the stable choice among tied starts (section 4). Default: not in 0.8.

## 10. Addition of 2026-12-26: the name of the least entry (order LINE08-X07B-R2, register R-1382)
It answers FINDING X07B-12-6 and replaces one point of section 5, "X07B-4-7's exception ... takes the same condition". It changes no tolerance, no recorded file and no program. **The rule was found by looking at the results it judges**, as before.
The scripts behind the numbers are in `~/.cache/line07/x07b-r2/`, none a test of the repository: `tab.py` and `tab2.py` (10.1), `judge.py` (the prototype and the faults, 10.3), `names.py` (the raw differences, 10.4), `rep.py` (the replay).

### 10.1 Facts
- `q_f2.closest` of `benchmarks/m03/nlp-measurements.json` is the least of 30 ratios (three starts, eleven quantities; `constraint_violation` is 0 and has no ratio); a tie goes to the first quantity name in the alphabet, then to the first start.
- **Ipopt's final primal infeasibility is a whole number of units of 2^-37 = 7.276e-12**, so its ratio 1e-8/value is roundoff. In the table "next" is the least ratio of the ten other quantities: always `stationarity_residual` of start 0.

| Report | Units, starts 0, 1, 2 | `closest`: ratio, start | Next |
| --- | --- | --- | --- |
| the record; the workstation, `OPENBLAS_CORETYPE` unset | 8, 16, 7 | 85.90, 1 | 698.488 |
| the same, `Nehalem` | 5, 10, 10 | 137.44, 1 (tied with 2) | 698.467 |
| the same, `Sandybridge` | 5, 7, 8 | 171.80, 2 | 698.489 |
| Linux aarch64, dispatch 2; 3 | 6, 12, 10; 6, 12, 11 | 114.53, 1 | 698.488 |
| macOS arm64, dispatches 2 and 3 | 3, 15, 4 | 91.63, 1 | 698.465 |
| Windows x86-64, dispatches 2 and 3 | 7, 12, 16 | 85.90, 2 | 698.467 |

- The old exception passed Windows only because its largest value is 16 units, as in the record. One unit more or less and that leg is red.
- **The quantity can move for the same reason.** One unit has the ratio 1374, two units 687. If no start ends above one unit, `closest` names `stationarity_residual`. Not seen: the largest of the three starts was 8 to 16 units.
- **Two gaps in today's comparison, on every machine.** (1) A `ratio` is only asked to be at least 10 or null; nothing ties it to its own `value`. A primal infeasibility of 2e-9 (ratio 5, inside the factor) that keeps its old ratio passes, and so can one of 5e-9 with
  the ratio null. (2) An `upper` value is compared with its own tolerance as the floor. That another quantity comes close is therefore seen only through `closest.quantity`, and only once it is closer than the roundoff of the day.

### 10.2 Ruling
**The engineer's proposal is accepted for the start and corrected in two points:** the quantity is not compared with the record elsewhere either, and each ratio is tied to its value (without that, "the first of the least ratio" proves nothing about the measurements).
- On every machine: B12 and B13, on the report as it came, before anything is taken out of it.
- On the recorded class: `closest.start` and `closest.quantity` are compared with the record, as today. Elsewhere both are left out, always; the condition "where the two ratios agree within 1e-9" goes.

**Nothing is lost.** Each number from which `closest` follows is still judged on every machine:

| Path in `q_f2` | Judged by |
| --- | --- |
| `starts[i].measured.<quantity>.value` | the record: `upper` at 1e-9 relative or its tolerance, `lower` at 1e-9 relative; through B12 at least 10 times inside its tolerance |
| `starts[i].measured.<quantity>.tolerance`, `.sense`; `margin_factor` | the record (1e-9 relative; exact); `tests/test_m03_nlp_isolation.py` holds the record's factor at 10 |
| `starts[i].measured.<quantity>.ratio`; `closest.ratio`, `.quantity`, `.start`; `within_margin_factor` | B12 |
| what the comparison of `quantity` also said: no other quantity has come closer | B13, which asks more: a ratio near 698, where today 86 to 172 is enough |

### 10.3 Assertions
| Id | Assertion | Number, and why it is there |
| --- | --- | --- |
| B12 | In Q-F2's report: every `ratio` is `tolerance/value` (`upper`), null exactly where the value is 0, or `value/tolerance` (`lower`). `closest` is the first of the least ratio in the order ratio, quantity name, start, over all starts and quantities with a ratio, and has that ratio, quantity and start. That ratio is at least the record's `margin_factor`. `within_margin_factor` is empty | bitwise: one IEEE division of two numbers that the report holds exactly (floor 0 in all ten reports); the factor 10 is spec 14's |
| B13 | Of the quantities other than `ipopt_primal_infeasibility`, the least ratio belongs to the same quantity and start as in the record: `stationarity_residual`, start 0 | exact name. Roundoff cannot decide it: the V5 residuals of starts 0 and 1 are 1.43166e-9 and 1.31606e-9. In all ten reports they are bit for bit those of NLP-1's fixture of the same run, where B10 holds each within 1e-11, so the ratios stay in 693.6 to 703.4 and above 754.1; `regime_margin_min`, next, is 816.05 within 1e-9. Measured movement of the first: 3.3e-5 relative |

The test computes B12's quotients and least entry itself, from the report's `value`, `tolerance` and `sense`; it does not call `scripts/m03_nlp_measurements.py`. B13 is the record against the report, a regression check and no closed form.

**Injected faults.** On the reports of `Nehalem`, `Sandybridge` and Windows (dispatch 2), `closest` made again from the faulty numbers where it says "consistent":

| Fault | Refused by | Today |
| --- | --- | --- |
| a wrong start; the second of two tied starts (`Nehalem`) | B12 | Windows: a wrong start passes |
| a wrong ratio: one bit; another entry's (698) | B12 | passes where the start agrees |
| a wrong quantity | B12 | refused |
| a ratio under the factor: start 1 at 2e-9, consistent | B12 | refused |
| the same value with its old ratio kept; 5e-9 with the ratio null; a ratio null with its value kept | B12 | the first passes on `Nehalem`; all three pass on Windows |
| complementarity 5e-10 (ratio 20), consistent | B13 | refused |
| complementarity 2e-11 (ratio 500), or dual infeasibility 5e-9 (ratio 200), consistent | B13 | passes where the start agrees |
| `within_margin_factor` not empty; a decision 1e-6 relative off; a start missing | B12; the record; the record | refused |
| on the recorded class: `Sandybridge`'s report, whose start is 2 | the record | refused |

**Must pass:** the record against itself on both comparisons; the nine reports of the table; and two made ones, every primal infeasibility at one unit and at 0, `closest` consistent (then `stationarity_residual`, start 0). Today's comparison refuses both. The prototype
refused every fault and passed every one of these.

### 10.4 The whole class: names given by a least or greatest value, or by an order
**Roundoff can decide them:**

| Member | Named by | Rule |
| --- | --- | --- |
| `q_f2.closest.start`, `.quantity` | least ratio | 10.2; B12, B13 |
| `candidate` of NLP-1 (which start it is) | least objective | section 4, as built: B8, B9; its gradient only between equal starts |
| `worst_variable` of V2, in every start and candidate | greatest difference | rule 2 of `tests/m03_fixture_compare.py`, as built: where the record's difference is inside its threshold 1e-6, the two must agree within that threshold and the name is only checked to be text. In NLP-INF (0.83 to 0.91 in the record) section 3 leaves it out elsewhere |
| `estimator_result.status`, `.message` of a fit | the first convergence test to fire | rule 4, as built: one of trf's convergence statuses |
| `at_bound`, `active_mask` of an undetermined parameter | where the path stopped | rule 5, as built |
| `nnz_l`, `nnz_u` of `linear_solves` | the greatest entry of a column is the pivot | rule 3, as built: compared for kind |

**The deciding numbers lie far apart; they stay compared exactly, and no rule is needed:**

| Member | Why it is safe |
| --- | --- |
| the sign of each row of `right_singular_vectors_scaled` and `null_directions_scaled` (its largest component is positive), and their order (by singular value) | the nearest pairs are 0.901 against 0.435 and 5557 against 2049 |
| `splits[].regime`, named with the margin `min(s1, s2)` | the smallest margin in a fixture is 1.3e-5 (`b1_forward_phase_boundary.json`) |
| `distinct_local_solutions`, counted in start order | the starts' split fractions differ by 1.1e-12; the bound is 1e-6 |
| `detail` in Q-F4, "first: ..." | first in time; its temperature is 0.60 K and 1.72 K above the injected limit. Its digits are compared as text with numbers in it |
| a report's `status`; the order of `reasons` and `refusals` | the order of words and codes, not of numbers; NLP-INF's words have B1 to B3 |

**What was searched.** (1) Every word, whole number and list of words in the 25 valid M03 fixtures and in the measurements. (2) Every `min`, `max`, `sorted`, `argmax`, `key=`, "first", "worst" and "closest" in `src/openflowsheet/studies/*.py`, `studies/nlp/*.py` and
`scripts/m03_nlp_measurements.py`. (3) The raw differences, before any rule, of 54 emitted documents (six of dispatch 2 and six of dispatch 3 per platform, six for each of three kernels) from the record, the solver's environment block left aside: the words that differ are `worst_variable`, `closest.start`, NLP-INF's words,
its counts, a state digest and the digits in Q-F4's `detail`, and no other. Not searched: `studies/trust_region` (it has a `worst_state_variable`) and the certificate's code, of which these documents hold only identifiers and outcomes.

**FINDING X07B-R2-1, outside these documents: the replay of an optimisation record compares V2's `worst_variable` exactly** (`studies/nlp/replay.py`, `verification_differences`; design OPT 4.9 step 3 gives floors to numbers only). In the committed record OPT-A2 that name is `S1.P` at
a difference of 1.46e-16. With `S5.N` at 2.9e-16 the function reports a difference, so the verdict would be a false mismatch on a sound record. The committed record replays to a match with `OPENBLAS_CORETYPE` unset, `Nehalem`, `Sandybridge` and `Prescott`, so no test
fails now. It is the program's behaviour, not a test's, so it needs its own order and an amendment of OPT 4.9: where both differences are at most `TAU_GROSS`, the name is checked for kind only.

### 10.5 To build
(1) B12 and B13 in `tests/m03_nlp_assertions.py`, called with the comparison by one function, as `fixture_problems` does for the fixtures; the nlp module's test of Q-F2 uses it. (2) `_leave_out_the_closest_start` takes out both names without a condition; it and the
header of `m03_fixture_compare` say so. (3) The faults and the reports that must pass, in `tests/test_x07b_environments_leg.py`, in place of `test_the_closest_start_is_left_out_only_where_the_smallest_margins_agree`. (4) Check: the nlp module passes with
`OPENBLAS_CORETYPE` unset (`recorded class`), `Nehalem` and `Sandybridge` (`elsewhere`).

### 10.6 What this does not establish, and what is open
- That the measurements are right: B12 ties `closest` to them and no more. Nor anything for a kernel that was not run (AVX-512; `Prescott` and `Core2` for Q-F2). A report that fails B13 there is a stop, not a reason to leave B13 out.
- That no other document of the repository has such a name: 10.4 says what was searched.
- Open, *needs a preference:* when X07B-R2-1 is mended. Default: in 0.8, as a small order of its own after X07B-13, because the aarch64 CI leg replays the committed record.

## 11. Addition of 2026-12-27: the estimate of the inverse's norm when two certificates are compared (order LINE08-X07B-R3, registers R-1393, R-1394)
It answers FINDINGS X07B-14-1 and X07B-14-2. **Authority:** this section rules what the comparison must ask; the text that makes it a rule is the amendment in 11.7, which is **Proposed** and changes nothing until the user signs it. ADR 0025 and ADR 0007 are not edited here.
**Scope:** comparisons under `T08-numerical-policy-v2`. `K04-numerical-policy-v1` stays frozen. **The rule was formed knowing the results it must judge.** Its one limit is a quotient of two registered numbers; it was not chosen from a result.
Scripts, none a test of the repository, in `~/.cache/line07/x07b-r3/`: `proto.py` (the rule as a patch of `run/compare.py`), `faults.py`, `kern.py`, `sing.py`, `noise.py`.

**Names.** On one regularity object: `N` = `one_norm`, `e` = `inverse_one_norm_estimate`, `r` = `rcond_1` = 1/(N e), `L` = `inverse_one_norm_threshold` = 1e-8/(n eps), `b` = `solution_error_bound_scaled` = e times the greatest scaled residual, n = `dimension`, eps = 2^-52.

### 11.1 Facts
| What | Number |
| --- | --- |
| OPT-A3's optimum, n = 18: e with `OPENBLAS_CORETYPE` unset; `Sandybridge` | 385348684086.948; 385348641695.8855: 1.10e-7 relative, 1e-9 allowed |
| the same two, r | 6.190009669e-13; 6.190010350e-13: 6.8e-20 apart, 1e-14 allowed |
| the same two, b | 2.10283552e-5; 2.10283529e-5: 2.3e-12 apart, 1e-8 allowed. The greatest scaled residual is 5.457e-17 on both |
| the same, L | 2.50e6, so e is 1.5e5 times over it |
| 1/(N e) against r in every committed object with the three members | 305 objects (85 in 72 files under `tests/fixtures`, 220 elsewhere): equal bit for bit, **no exception** |
| committed certificates with r under 1e-5 | two cases: `b1_forward_phase_boundary.json` (2.87e-7) and task V17-T08's first revision, in nine stores (2.71e-19, `RANK_DEFICIENT`) |
| V17-T08's revision solved again here under the five kernels of 11.5 | e = 5.926e17, r and b = 441.96 are bit for bit the same on all five and in the nine stores. **So no ordinary certificate was seen to fail**; only OPT-A3 |

- ADR 0007 D2.2 gives e the floor 1e-14, which means nothing for a number of 4e11; the policy's data give it 0. So e is compared at 1e-9 relative, whatever the matrix.
- ADR 0025 section 12 already says that 1e-9 relative is not established beyond a condition number of 1.6e4 (its kappa). OPT-A3's is 1.6e12.

### 11.2 Why the reciprocal is the number to compare
For a nonsingular A, 1/||A^-1|| is the distance to the nearest singular matrix, the least ||E|| for which A + E is singular (Gastinel and Kahan; any subordinate norm). A distance to a set moves by at most the step taken:

    | 1/||(A+E)^-1|| - 1/||A^-1|| | <= ||E||.

With ||E|| <= h ||A|| and h < 1, dividing by the norms (each moves by at most h ||A||) gives

    |r' - r| <= h (1 + r)/(1 - h),        |e' - e|/e' <= h/r.

So roundoff moves `r` by about h **whatever the matrix**, and moves `e` relatively by up to h/r, without bound as r goes to 0. One floor fits r; no tolerance fits e. The floor of `rcond_1`, 1e-14, is h = n eps at n = 47 (K04 7.2).
- The move of e reaches 1e-9 where r = 1e-14/1e-9 = **1e-5**. Above it, r's own tolerance is the relative 1e-9 and e can be held to the same. Below it, r's floor already grants e the relative move 1e-14/r. Today's text asks 1e-9 of the same number under another name.
- **Measured floor** (`noise.py`): OPT-A3's matrix with its slack raised to give a wanted r, every stored entry moved by at most one rounding, 200 draws each. The greatest move of r is 0.95e-17 to 1.3e-17 at every r, so e moves by about 1.1e-17/r:

| r | 6.2e-13 | 1e-10 | 1e-9 | 1e-8 | 1e-7 | 1e-6 | 1e-5 | 1e-4 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| greatest relative move of e | 1.8e-5 | 1.1e-7 | 9.5e-9 | 9.5e-10 | 1.3e-10 | 1.3e-11 | 9.5e-13 | 1.5e-13 |
| share of draws over 1e-9 | 0.70 | 0.79 | 0.74 | 0 | 0 | 0 | 0 | 0 |

- **The engineer's limit `tau_ill` = 1e-8 has no margin:** there the floor is 9.5e-10 and the tolerance 1e-9. At 1e-5 the margin is a factor 1000. **No sound record was seen to fail between 1e-8 and 1e-5**; the reason for 1e-5 is the margin, for greater matrices and for states a few roundings apart, and that it follows from the policy's own two numbers.
- `b` = e times a residual. Roundoff in a scaled residual is about n eps, so b moves by up to n eps e = 1e-8 e/L. Where e <= L that is inside b's floor of 1e-8: this is what the limit L is for (K04 7.4). Where e > L it is not.
  OPT-A3's b passes because the greatest residual, 5.457e-17, is the same number on the five kernels; one rounding there (1.1e-16) would move b by 4e-5. See 11.6.

Checked by hand: A = diag(1, d), E = diag(0, x): r = d, r' = d + x, so |r' - r| = x = ||E||, and e'/e = d/(d + x). With d = 6.19e-13 and x = 6.8e-20, e moves by 1.10e-7 relative, as measured.

### 11.3 Ruling 1: the rule (R-1393)
**The proposal is accepted in its principle and corrected in two points:** the limit is 1e-5 and not 1e-8; and the estimate is tied to its own document, not checked for kind, so that it is always judged.

It holds in **every comparison under v2**, not in the optimisation replay only. The cause is a nearly singular matrix and not an optimiser (11.2), though an optimum on a phase boundary is the only case seen; `resolve/` is an ordinary bundle, whose own replay must give the verdict that the record's replay gives it; and ADR 0007 D2.5 wants one policy.

For two regularity objects that both hold N, e and r as finite numbers above 0:
- E1. In each of the two documents, `e` agrees with 1/(N r) **of that same document**, within 1e-9 relative and with no absolute floor.
- E2. Where the greater of the two r is at least 1e-5, the two e agree within 1e-9 relative, as today. Otherwise the two e are not compared with each other.
- E3. `one_norm` and `rcond_1` are compared as today, on every matrix.
- E4. In every other case (`rcond_1` null, an estimate that is null, infinite or not a number, a member missing, an object with the estimate alone) nothing changes.

The limit is computed from the policy's data (`floors.rcond_1` over `relative`), never typed in.
**Trap for the builder:** `comparability_windows` in the policy's data must not be used for E2. A member named there as a window's sibling is compared for kind only (row 6), so `rcond_1` would lose its comparison.

### 11.4 What is lost
| What the estimate's comparison catches today | Under the rule |
| --- | --- |
| an estimate altered while `rcond_1` was not | **E1**, on every matrix |
| `rcond_1` altered alone | E1; today it passes on a nearly singular matrix, inside its floor |
| `one_norm` altered, alone or with the estimate so that `rcond_1` holds | E3 (`one_norm`); alone also E1 |
| both altered consistently, r at least 1e-5 | E2 and E3, as today |
| both altered consistently, r under 1e-5 | E3 as far as r moves by more than 1e-14. **Lost:** a consistent relative move of e between 1e-9 and 1e-14/r: at r = 2.87e-7 up to 3.5e-8; at OPT-A3 up to 1.6e-2; below r = 1e-14 any |
| the decision "e over L" (`ill_conditioned_reason`, `status`) | exact, as today |
| the bound b, altered in any way | as today; the rule does not touch it |

What is lost is a difference that r's own floor calls no difference. On the measured floor alone the limit could be lower and less would be lost; 11.2 says why it is not.

### 11.5 Assertions and falsifiers
| Id | Assertion | Tolerance, and why it is there |
| --- | --- | --- |
| R11-1 | E1 on each document | 1e-9 relative: the policy's own. Floor: three roundings, 3.3e-16; measured 0 in 305 objects for 1/(N e). The least error worth catching is what e's comparison catches today, 1e-9. `rcond_1`'s floor must not be used: at OPT-A3 it would allow 1.6e-2 |
| R11-2 | E2: at r = 1e-4, e and r moved consistently by 1e-6: refused. At r = 1e-6, e moved by 5e-9 and r consistently: accepted; by 2e-8: refused by `rcond_1` | the limit is 1e-14/1e-9 = 1e-5; the allowed move at 1e-6 is 1e-8, and the two cases lie a factor 2 to each side |
| R11-3 | at OPT-A3's certificate: e altered alone by 1e-6: refused, naming that document; `rcond_1` altered alone by 1e-6: refused, where today it passes | E1's 1e-9; both faults are 1000 times over it |
| R11-4 | both records of OPT-A3 replay to `MATCH` under every kernel | the two e are 1.10e-7 apart, r 6.8e-20 against 1e-14 |
| R11-5 | every comparison in the suite whose documents have r at least 1e-5 gives the verdict it gives today | exact: E2 is today's row there; E1 adds a check that every record passes |
| R11-6 | the policy's data hold the rule, and `scripts/t08_numerical_policy.py --check` refuses if its limit is not the quotient above | exact |

**The faults, by the prototype** (each pair in both orders; "today" is the comparator as it is):

| Fault | On OPT-A3 (r = 6.2e-13) | On `b1_forward_phase_boundary` (2.9e-7) | On SYN-001 nominal (1.2e-3) |
| --- | --- | --- | --- |
| the estimate alone, by 1e-6; by a factor 2 | refused | refused | refused |
| `rcond_1` alone, by 1e-6 | refused; **today it passes** | refused | refused |
| both consistently, by 1e-6 | **passes; today refused.** This is what is lost: roundoff's own kind of difference | refused | refused |
| both consistently, by 10 % | refused | refused | refused |
| `one_norm` alone; with the estimate, `rcond_1` kept; with `rcond_1`, the estimate kept | refused | refused | refused |
| the estimate a string, null, negative, infinite; `rcond_1` null; the status word | refused | refused | refused |

The sound pair (OPT-A3 unset and `Sandybridge`): one difference today, none by the rule.

**The kernels** (`Haswell`, `Nehalem`, `Prescott`, `Sandybridge` and unset, both records of OPT-A3): ten replays. Today 5 `MATCH` and 5 `MISMATCH` (three differences each, all from the estimate); by the rule **10 of 10 `MATCH`**.

### 11.6 Ruling 2: words that roundoff could give at such an optimum (X07B-14-2, R-1394)
**A named limitation, no rule now.** The words are the rank and what follows from it (`status`, `ill_conditioned_reason`) and the regime of a split with its signature. A sound record can fail on them only where
- the least singular value lies within a factor 10 of its tolerance, n eps times the greatest (`escalation.sigma_min` over `escalation.tolerance` between 0.1 and 10, ADR 0007 D2.4's band). In OPT-A3 the ratio is 230. The least singular value goes as the slack, so the band begins at a slack of about 1.1e-12, a scaled multiplier of about 9 against 0.374 now; or
- the split's margin is of the size of the difference between the two states, about 1e-16 scaled. In OPT-A3 the margin is 2.43e-11, about 1e5 times that. At a matrix of this size the rank goes long before the regime.

Why no rule: no such record is known, so a rule would be fitted to nothing; ADR 0007 D2.4 promises a regularity status only away from its threshold, so the promise is not broken; and the error can only be a false mismatch, never a false match. What a reader gets: `MISMATCH`, naming `escalation.rank` or `regime`, with both numbers of the ratio in the document.
**What reopens it:** the first sound record with that ratio under 10. The remedy is then D2.4's (reported as `verdict_changed_near_threshold`), by an amendment.

**FINDING X07B-R3-1, a second number of the same kind: the bound b.** Its floor of 1e-8 is enough where e <= L and not above. Where e > L, a sound record fails if the greatest scaled residual moves by more than 1e-8/e: in OPT-A3 by 2.6e-20, so by any change of its last bits. It was not seen: that residual is the same number on five kernels.
Not ruled, for the same reason as above: a rule would relax a comparison that no sound record has failed. *Needs a fact:* the replay of an OPT-A3 record between Linux x86-64 and aarch64, or on a processor with AVX-512. Default until then: a named limitation. If it fails, the floor to propose is 1e-8 times the greater of 1 and e/L, which is n eps e.

### 11.7 The amendment, as a proposal
To be appended to ADR 0025 when signed, with one line in ADR 0007 that points to it.

> **Amendment 1 (X07b, LINE08-X07B-R3): the inverse's norm on a nearly singular matrix**
>
> **Status: Proposed.** Not accepted by the user yet; nothing built on it merges into `main` before that. Derivation, falsifiers and what is lost: `docs/derivations/X07b-ruling-1.md`, section 11. Register R-1393, R-1394.
>
> **Reason and measurement.** Roundoff in a matrix moves the reciprocal condition number by at most about n eps, and the norm of the inverse relatively by that over the reciprocal, without bound. The recorded numbers come from an estimate and follow this only while the estimator takes the same path. A sound record of an optimum on a phase boundary (`rcond_1` 6.19e-13) differs by 1.1e-7 relative between two processor kernels of one platform, where 1e-9 is allowed, and replays to `MISMATCH`. A second case: at `rcond_1` 2.87e-7 the estimate differs by 2.28e-9 between macOS arm64 and Linux (`docs/X07a_DECISIONS.md`, row X07a-L3).
>
> **Row 13, `inverse_one_norm_estimate`.** Where both objects hold `one_norm`, the estimate and `rcond_1` as finite numbers above 0: each document's estimate agrees with the reciprocal of its own `one_norm` times `rcond_1` within the relative tolerance, without a floor; and the two estimates are compared with each other, as before, only where the greater `rcond_1` is at least the floor of `rcond_1` over the relative tolerance (1e-14/1e-9 = 1e-5). In every other case as before.
>
> **ADR 0007.** D2.2's floor of 1e-14 is that of `rcond_1`; for `one_norm` and the estimate the policy's data had none, and the text now says so. **D2.6 ("a policy change is a new `id`") is set aside this once:** the id stays `T08-numerical-policy-v2`. Between two records that the program wrote, the amendment can turn a `MISMATCH` into a `MATCH` and never the reverse, and no stored verdict changes. ADR 0025 Q1's default (a difference becomes an ADR, never a relaxed floor) is met by this text; Q1 itself stays open.
>
> **Limitation.** Where the least singular value lies within a factor 10 of its rank tolerance, or a split's margin is at roundoff, the rank, the regularity status or the regime of a sound record may differ between processors; and where the estimate is near or above `inverse_one_norm_threshold`, so may `solution_error_bound_scaled` (seen at 0.59 of the threshold, row X07a-L3, which stays a `MISMATCH`). The rule does not cover (a) an estimator that takes another path: 42 % apart on two processor kernels for a constructed matrix, not seen on a flowsheet's; (b) two states whose difference moves `rcond_1` by more than its tolerance; (c) a matrix singular to roundoff, where `rcond_1` may be null on one processor and a number on the other. The replay then reports `MISMATCH`.
>
> **Affected requirements.** D20, A08, as this ADR. **Migration:** no schema, no recorded id, no digest of a record. The policy's data file gains one key, so the inventory of packaged files is taken again. **Acceptance evidence:** R11-1 to R11-6, on the four legs of CI.

**Records that name v2** are compared by the amended rows from the build on. **Stored verdicts:** none changes. The one committed difference on the estimate is the platform row X07a-L3 (`docs/X07a_DECISIONS.md`, `tests/conftest.py`), which is no replay report; a stored report is never judged again.
**The cost of keeping the id:** a release before the amendment still says `MISMATCH` for a record like OPT-A3's, and a replay report has no member of its own for the build that made it, so only who ran it tells the two apart.

**Why not a new id, v3.** It is what D2.6 says by its letter. The id is part of what `structural_sha256` covers, so every new bundle's structural digest and the pins that hold it would move (ADR 0025, Correction, item 1); 301 tracked files name the id, 162 of them fixtures and benchmarks; the 0.8 rules forbid a moved steady digest; and every record made under v2 would keep the false mismatch.
**Why not the optimisation replay only.** 11.3. **Why not a looser tolerance on the estimate.** No number holds as r goes to 0; it would be fitted to 1.1e-7. **Why not `tau_ill` as the limit.** It is registered too and loses less, but it stands on the measured floor (11.2).

**The user's signature is needed,** by three texts: ADR 0007, "Changing this ADR" (a change to what replay reports needs a new ADR with its reason and measurement) and D2.6, which the amendment sets aside; ADR 0025, Q1's default ("a difference becomes a new ADR"); and `docs/LINE07_RULES.md`, "The user" ("every ADR acceptance"). ADR 0007's Amendment 3 was accepted in that way.

### 11.8 Cost, and whether 0.8.0 waits
| File | Change |
| --- | --- |
| `src/openflowsheet/run/compare.py` | the rule in `_key_rule`, about 25 lines; v1's path untouched |
| `scripts/t08_numerical_policy.py`, `benchmarks/t08/numerical_policy_v2.yaml` | one key with the rule; R11-6 |
| `tests/test_t08_adr0025.py` | R11-1 to R11-3, R11-5 and the faults of 11.5 |
| `tests/test_opt_replay_nlp.py` | R11-4: the record written with one kernel, replayed in a process with the other |
| `tests/conftest.py`, `docs/X07a_DECISIONS.md` row X07a-L3 | the estimate's path leaves the macOS row; the other four stay |
| ADR 0025, ADR 0007 | the text of 11.7; the pointer |

One engineer's order of ordinary size and one CI run, which wp/X07b needs in any case.
**Default, needs the user's preference:** build it on wp/X07b in 0.8, and put the amendment on the card that already must carry ADR 0032 Amendment 2, whose part (c) claims this very replay. So it adds no wait of its own. **0.8.0 does not wait for it alone:** if it is not signed when the release candidate is cut, the build stays off `main` and part (c) and the support envelope get the sentence
"the record of an optimum on a phase boundary may replay to `MISMATCH` on another processor of the same platform".

### 11.9 What this does not establish, and what is open
- That the estimator takes the same path on every processor (ADR 0025 Q1). 11.2 is about the norm; the estimate is a lower bound of it. A changed path moves r by a part of itself, so it passes only below r = 1e-14 or so and is refused above. Q1 keeps its default.
- That two sound states agree so well that r moves by less than 1e-14. That holds for the last bits of one solve, measured on five kernels of one machine; not for AVX-512, not between platforms.
- That a replay on macOS, Windows or aarch64 matches: not run. The floor of 11.2 is one matrix's, n = 18, and entrywise roundoff only.
- Anything about the correctness of a certificate. This is agreement of two computations.
- That b, the rank and the regime agree on a processor that was not run (11.6).

### 11.10 Corrections after the independent check (X07B-R3C, 2026-12-27)
`X07b-ruling-1-check.md` confirms the rule and the limit of 1e-5. 11.7 and 11.8 are corrected in place. Of the rest, the check's text replaces this section's:
- 11.2: the bounds hold for the norm, not for the estimate, whose path can jump. "No sound record was seen to fail between 1e-8 and 1e-5" is false: row X07a-L3, `rcond_1` 2.87e-7, 2.28e-9 apart. It supports 1e-5 and refutes 1e-8. The margin at 1e-5 is about 15 on that pair, not 1000.
- 11.2, 11.6 and FINDING X07B-R3-1: `b` was seen to fail, at e/L = 0.59 (5.51e-8 against 1.80e-8). It stays a named limitation.
- 11.4: the consistent move that is lost is up to 1e-14/(r - 1e-14) + 3e-9; below r = 1e-14, any raise.
- 11.5: the two records of OPT-A3 hold bit for bit one state, so no difference of states was tested.
- 11.3, E1, for the builder: refuse where `one_norm` times `rcond_1` is 0.
- ADR 0025 Q1: the estimator's path can differ between two kernels of one processor, for constructed matrices.
