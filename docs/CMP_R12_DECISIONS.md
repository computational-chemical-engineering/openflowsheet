# CMP-R12 decisions and state

Authority: `docs/derivations/CMP-R12-registration.md` (R). Work orders: `docs/briefs/CMP-R12-WO1.md`, `-AM1.md`, `-WO2.md`. Branch `wp/CMP-R12`.

## Position (2027-01-01)

| Part | State | Commit |
| --- | --- | --- |
| A, EQ4 as a unit | done | `a42189eb9` |
| B, TESPy's environment | done | `d92623414` |
| C, tool scripts and rules 0 to 2d, run on the probes | done | `d6527752d` |
| C, the tool-only run on the registered states | done | `4402c07e3` |
| Amendment 1 of R (Q-1, the void floor, five limits) | done, before any comparison | `a8a46200e` |
| D, the classifier at Amendment 1 and its tests | done, before any value of ours | `1d97aec07` |
| D, our values and `comparison.json` | done | `ffb8dcda0` |
| D, the census | done | `552a3cde0` |
| The evidence id and the manifest | done, the commit after this one | |

**All eight pairs end `AGREE`; all nine controls end `DISAGREE` with their registered sizes, seven in the tool, two by substitution.** Q-1 is closed by A1.1.
C-IF97 for IDAES puts the registered size into the place of ours, so its size is met whenever IDAES is at the expectation: it shows that τ resolves the two formulations (R 6), and no more.

**Next action.** Reviewed (`docs/reviews/CMP-R12-review.md`, 162f88a8b: 8 of 8 met, no must fix; repairs f6b76864a, bcfa6c84c, 19f87e31b). CI on all legs, then the merge.

## Part A

- The test passes with R 8's bounds and fails with Q displaced by 5e-3 W. Census: 59 distinct cases (20 on real components), 10 unsure; before 58, 19 and 11.
  The pinned count of the family "reactors" in `tests/test_case_census.py` goes from 12 to 13 for this one row, and `docs/roadmap/1.0-census.md` follows.

## Part B

- Two builds from nothing give `pip freeze` sha256 `715a8e9a9a7211533502bfdeec9d38e5d1775b8d363cb32ef1bacf5fe6ab4b05`. 25 distributions, all wheels; `iapws` is not among them.
- `uv` is no longer at `~/.local/bin/uv`. The lock was compiled with a `uv` 0.13.5 that another program had installed on the host; nothing was installed for it.
- `.gitignore` already has `.venv-*/`, which covers `.venv-tespy`; no line was added.

## Part C

**The probes (CMP.A3), largest distance to the closed form in tolerances, both settings.** IDAES: water 1.4e-7, reactors 2.5e-5, C-PUMP 0.0135, C-PHI 2.3e-5. TESPy: W1 6.9e-4, W2 8.6e-4. The limit is 0.1.

**The registered states.** Every run converged at its first start: IDAES with 0 degrees of freedom and "Optimal Solution Found", TESPy with `status` 0. Fingerprints are the documented ones.

| Record | Rules 0 to 2d | Largest \|A - B\| in τ |
| --- | --- | --- |
| IDAES TH-C1 | pass | 6.1e-8 |
| IDAES FB-04 | pass | 6.3e-10 |
| IDAES EQ3 | pass | 1.5e-8 |
| IDAES AD2 | pass | 2.2e-9 |
| IDAES AD1 | pass | 1.3e-9 |
| IDAES EQ4 | pass | 1.1e-10 |
| IDAES C-PUMP-TH-C1 | pass | 2.2e-10 |
| IDAES C-PHI-EQ3, AD2, AD1, EQ4 | pass | 2.1e-9, 4.6e-10, 3.4e-10, 3.5e-9 |
| TESPy TH-C1 | pass | 0 |
| TESPy FB-04 | pass | 0 |
| TESPy C-IF97-TH-C1 | **2c: given T off by 1.3e-2 K (feed) and 2.5e-4 K (boiler outlet); limit 2e-5 K** | 0 |
| TESPy C-IF97-FB-04 | **2c: given T off by 3.3e-4 K (inlet); limit 2e-5 K** | 0 |

Reproduce: `python scripts/cmp_r12_comparison.py --rules`. No τ needs an amendment for the floor.

- **TESPy's zero floor is not void.** `B` starts from a normalised residual of 0.23 (TH-C1) and 0.014 (FB-04), goes on for 10 iterations, and ends at the same bits as `A`; `residual_history` is in the records.
  After TESPy's presolve the turbine is one linear equation in h_out and the cycle two equations, so R 5's estimate of up to 0.1 τ in W_pump is not met here. (R 13 Q1.)
- **R 13 Q3:** the IF97 back end returns every property that the network asks for; both controls end with status 0.
- The records keep two numbers that R does not ask for, in TESPy's only: `h_at_given_T` (the tool's own h(p, T) at each given T) and `residual_history`.
  The reactors' inlet entropy is left out: an absent species has no ln x there, and no rule needs it.
- The brief asks for degrees of freedom; for TESPy this is the number of variables minus equations left after its presolve.

## Part D

Records: `evidence/CMP-R12/ours.json`, `evidence/CMP-R12/comparison.json`. Reproduce: `python scripts/cmp_r12_comparison.py --check` (from the records), `--ours` (a live solve), `--rules` (rules 0 to 2d).

**Ours (rule 3).** `CONVERGED` and `VERIFIED` in all six cases. Largest distance to the expectation in τ: TH-C1 4.1e-8, FB-04 1.1e-9, EQ3 2.6e-9, AD2 1.3e-9, AD1 2.4e-10, EQ4 7.7e-9 (limit 0.1).

| Pair | Class | Largest \|Δ\| in τ | Quantity |
| --- | --- | --- | --- |
| R1-TH-C1-IDAES | AGREE | 1.7e-7 | Q_condenser |
| R1-TH-C1-TESPy | AGREE | 9.5e-4 | W_pump |
| R1-FB-04-IDAES | AGREE | 6.0e-8 | T after the turbine |
| R1-FB-04-TESPy | AGREE | 2.2e-7 | T after the turbine |
| R2-EQ3-IDAES | AGREE | 1.4e-6 | n_H2 |
| R2-AD2-IDAES | AGREE | 2.2e-6 | n_H2 |
| R2-AD1-IDAES | AGREE | 4.1e-6 | T |
| R2-EQ4-IDAES | AGREE | 3.4e-5 | Q |

TESPy's water is CoolProp's, whose constants we share (R 13 Q4).

| Control | Class | Largest judged \|Δ\| in τ | Quantity |
| --- | --- | --- | --- |
| C-IF97, TESPy, TH-C1 and FB-04 | DISAGREE | 43.6 and 16.8 | β; W_turbine |
| C-IF97, IDAES, TH-C1 and FB-04 | DISAGREE | 38.2 and 13.9 | β; W_turbine |
| C-PUMP, IDAES, TH-C1 | DISAGREE | 5.15 (W_pump 3.84) | T after the pump |
| C-PHI, IDAES, EQ3, AD2, AD1, EQ4 | DISAGREE | 2440, 1500, 324, 68 800 | n_H2, T, T, Q |

Every registered size is met within 5 % or 0.1 τ; the farthest is C-PUMP's W_pump, -0.03871 W against -0.03869 W.

**Floors (A1.2), largest over the pairs, in τ.** IDAES: \|A - B\| 6.1e-8, probes 2.5e-5. TESPy: \|A - B\| 0, probes 8.6e-4.

**Choices of the engineer**, each revertible alone:

- FB-04 is solved as `tests/f6/test_fb04_verified.py` does, not as `tests/f6/test_std_turbine.py`, which the work order names: that route has no certificate, and rule 3 asks for one.
- The solver of our values is a file of its own, `scripts/cmp_r12_ours.py`, because it needs the tests' support modules and the classifier does not.
- `NOT_COMPARABLE(control)` is decided after rules 0 to 2d of the pair and before rule 3, from rules 0 to 2d of the control. R gives no place for it. It did not occur.
- The sizes of CMP.A9 are checked for every quantity in the JSON, not only for those that section 6 lists.

**For the verdict.**

- R 11 says that TESPy's answer on TH-C1 can be foretold to 1e-8 W. It is off by 9.6e-6 W in W_pump and in Q_boiler, 5e-8 K after the pump. That is 9.5e-4 τ, the size of its distance on the probes (6.9e-4 τ after the pump).
  The review found the cause (`docs/reviews/CMP-R12-review.md`, section 4): TESPy takes the inlet entropy as s(h, p), for which CoolProp inverts h(T, p), 9.53e-8 K low at the feed. By s(T, p) CoolProp alone is -4.5e-10 W from the expectation. It cannot touch a class.
- C-PUMP's largest difference is in T after the pump, for which R gives no size.
- Exposure: the engineer of part D read two tool records in full (IDAES AD2, TESPy C-IF97-FB-04) and R's expectations before the classifier was committed. The rules and limits are R's, and no difference was computed before `ffb8dcda0`.

**Census.** 39 comparisons, 8 of them on real components (before 31 and 0); thermal and power 0 to 4, reactors 0 to 4; 5 of 7 families compared (before 3); 4 implementations (before 3). Cases stay 59.
U5 of the ruling, a comparison on real components in each of five families, is at 2 of 5. TH-C1's row keeps `expectation: reference_tool`; R's finding F5 would allow `independent`, which is the design lane's to say.

## Q-1, for the design lane (closed by Amendment 1, A1.1)

- **What happens.** TESPy turns a given T into h(p, T) and solves for h. In the record T is T(p, h), and CoolProp's IF97 back end takes that from another equation than h(p, T).
  In all four runs the record's h at each given T equals the tool's own h(p, T_given) bit for bit (difference 0.0 J/kg). So the specification is met in the control's own model, but not as rule 2c reads it back.
- **Consequence as R stands.** R 6: a control that is `NOT_COMPARABLE` makes that tool's pairs on the same case `NOT_COMPARABLE(control)`. Both TESPy pairs fall, though both pass rules 0 to 2d themselves. The six IDAES pairs are not affected: their C-IF97 is by substitution.
- **Options.** (a) For C-IF97 in TESPy, rule 2c checks a given T as |h - h(p, T_given)| with the back end's own h(p, T), as R 7 already does for h_s ("In C-IF97 h_s is the back end's own h(p, s)") and as its words "each against its own model" suggest.
  The number is in the records, so no new run is needed; the design lane sets the limit. (b) C-IF97 is judged for TESPy by substitution, which is the default of R 13 Q3 for a control that does not run. (c) R stands and the two TESPy pairs are `NOT_COMPARABLE(control)`.
- **The engineer would take (a)**, because the control then still runs in the tool. Nothing was changed: rule 2c is coded as registered.

## FIX1, the review's findings (`docs/reviews/CMP-R12-review.md`)

S1 to S3 and N1 are tests in `tests/test_cmp_r12.py`; no rule, limit, tool record or class changed, and `comparison.json` keeps its bytes. Each mutant of the review's section 6 was applied by hand to a scratch copy:

| Mutant | Test that fails | Result |
| --- | --- | --- |
| 5, a failed control no longer reaches its pair | `test_a10_a_failed_control_record_reaches_its_pair_in_the_comparison` | caught |
| 6, every size counts as met | `test_a9_a_size_that_is_off_by_twice_its_allowed_error_is_not_met` (all 9 controls) | caught |
| 7, rule 3 left out for controls | `test_a10_a_control_needs_our_own_verifier_too` | caught |
| 11, a record of another case file and another setting | `test_a6_every_registered_record_is_of_this_case_file_and_settings` (also with either alone) | caught |
| 12, IDAES's `B` a copy of `A` | `test_a6_no_floor_of_idaes_is_void` | caught |
| 13, raw β changed, compared β not | `test_the_compared_quantities_are_those_of_the_checked_streams` | caught |
