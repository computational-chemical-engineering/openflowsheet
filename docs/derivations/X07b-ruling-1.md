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
