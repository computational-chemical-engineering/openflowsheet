# CMP-R12: independent review, with the verdict on its eight comparisons

**Lane:** design (`reviewer`), 2027-01-01. **Brief:** `docs/briefs/CMP-R12-REVIEW.md`. **Object:** `wp/CMP-R12` at ccd9285e7.
**Judged by:** `docs/derivations/CMP-R12-registration.md` (R) with its section 15. Nothing was repaired; no tool was run again.
τ is the registered tolerance. Mutants and scratch runs were made outside the worktree and are not in the repository.

## Verdict

**Sound. Eight pairs met, nine controls as registered, no must fix.** Five findings should be fixed; none can change a class today.

| Pair | Verdict | Largest \|ours - tool\| / τ, recomputed | What the difference is |
| --- | --- | --- | --- |
| R1-TH-C1-IDAES | **met** | 1.68e-7, Q_condenser | the two terms IDAES leaves out: R foretold -8.18e-9 W, found -8.31e-9 W |
| R1-TH-C1-TESPy | **met** | 9.51e-4, W_pump | CoolProp's inverse T(p, h) at the feed (question 4) |
| R1-FB-04-IDAES | **met** | 5.97e-8, T after the turbine | the same two terms: foretold 5.87e-12 K, found 5.85e-12 K |
| R1-FB-04-TESPy | **met** | 2.21e-7, T after the turbine | not traced |
| R2-EQ3-IDAES | **met** | 1.37e-6, n_H2 | not traced |
| R2-AD2-IDAES | **met** | 2.22e-6, n_H2 | not traced |
| R2-AD1-IDAES | **met** | 4.10e-6, T | not traced |
| R2-EQ4-IDAES | **met** | 3.41e-5, Q | IDAES's gas constant, 1.8e-11 lower: by hand 1.6e-11 mol/s less reaction, found 1.45e-11 |

"Met" means: agreement of two programs on a registered state within τ. It is not validation (R 12).

## 1. Order

- **No later line changes a rule.** `git diff 1d97aec07 ffb8dcda0` removes lines only in the docstring, a path constant, `rules()` and `main()`.
  By syntax tree every other function and constant, so `tool_class`, `our_class`, `rule_4`, `judge_pair`, `sizes_met`, `judge_control` and every limit, is that of the first commit, and the script at HEAD is that of ffb8dcda0. What came later is wiring: which records are the controls of a pair, and which sizes belong to which control. I read both; they are R 6's.
- **The order holds by file times too.** The tool scripts were last changed at 20:49:10 and committed at 20:49:16; the 17 tool files were written from 20:49:25 to 20:49:36; `ours.json` at 21:31:37, after the classifier's commit at 21:30:37.
- **Amendment 1 uses nothing that a comparison could have told.** Its inputs are rules 2c and 2d, |A - B| and the probes. It tightens five limits and re-reads one check, in a control that could not pass it. It also takes four quantities out of that control's judgement, which makes `DISAGREE` harder to reach, not easier. Old and new limits pass the same records. That nobody looked at a difference is the authors' word; the files cannot show it.
- **The engineer's reading of two records does not matter here.** The rules, limits and sizes were fixed in e60dd4986 and a8a46200e by another agent, and the classifier has no free number: its constants (0.1, 5 %, 0.1 τ, 10 entries) are R's. The one choice left open, where `NOT_COMPARABLE(control)` stands, did not occur.

## 2. Recomputed without the classifier

Own script, exact fractions of the printed decimals, from the tool records, `ours.json` and `r12_registration.json`. All 8 classes, 9 control classes and 17 largest differences equal `comparison.json`.

| Control | Class | Largest / τ | Registered sizes |
| --- | --- | --- | --- |
| C-PHI: EQ3, AD2, AD1, EQ4 | DISAGREE | 2443 n_H2; 1496 T; 324 T; 68 760 Q | all within 0.1 % |
| C-PUMP: TH-C1 | DISAGREE | 5.15 T after the pump; W_pump 3.84 | W_pump within 0.1 % |
| C-IF97 in TESPy: TH-C1, FB-04 | DISAGREE | 43.6 β; 16.8 W_turbine | all within 0.1 % |
| C-IF97 for IDAES, by substitution: TH-C1, FB-04 | DISAGREE | 38.2 β; 13.9 W_turbine | met by construction (S4) |

Also recomputed: both settings converged in all 15 records; fingerprints are the documented ones; settings and component records equal the registration's; every record carries the hash of today's `r12_inputs.json`; powers and duties equal n (h_out - h_in) of the raw streams within 1e-9 τ;
β and the efficiency equal the raw values; ours is within 4.1e-8 τ of the expectation. A new solve of our six cases gives `ours.json` bit for bit, all `CONVERGED` and `VERIFIED`.
`cmp_r12_reference.py --check` was run again: exit 0, 196 claims hold.

## 3. Independence

No pair is a copy of ourselves: no tool runs our code, and the scripts add only specifications (boiler T, saturated condensate), not model equations.

| Pairs | The agreement shows | It cannot show |
| --- | --- | --- |
| IDAES, TH-C1 and FB-04 | our IAPWS-95 code, unit equations and solve against another code of each; also our copy of the constants, because IDAES's file is another transcription (its n_39 ends in 743, ours in 734) | that IAPWS-95 is right; anything near the critical point |
| TESPy, TH-C1 | the unit equations, connections and solve; our property code against CoolProp's code | an error in the constants, which were transcribed from CoolProp |
| TESPy, FB-04 | one isentropic-efficiency equation and the two property codes. There is no cycle here (N2) | as above; it is the weakest pair of the eight |
| IDAES, EQ3, AD2, AD1, EQ4 | minimum of G by another formulation, Peng-Robinson fugacity and departure enthalpy, energy balance | any reaction datum, critical constant or c_p: IDAES takes our nine records. AD1 is nearly ideal (ln φ is worth 30 τ there, 2440 τ in EQ3) |

All eight satisfy the ruling's section 4: the program states its own equations and shares no property code. TESPy's pairs count by R 13 Q4, with the sentence beside the count; `1.0-census.md:27` has it.

## 4. W_pump of TESPy: cause found

TESPy takes the inlet entropy as s(h, p) (`tespy/tools/fluid_properties/wrappers/coolprop.py:179`, `isentropic`), for which CoolProp inverts h(T, p). At the feed the inverse is 9.53e-8 K low (the record shows T = 318.14999990 K), so s is 1.252e-6 J/(kg K) low and W_pump 9.57e-6 W low.
CoolProp called alone gives the record's W_pump to the last bit by s(h, p), and -4.5e-10 W from the expectation by s(T, p), which is the number R 11 had in mind. Q_boiler takes the same 9.57e-6 W. PROBE-W2's 8.6e-4 τ has the same cause (4.5e-7 K at 650 K).
**It cannot touch a class:** rule 2c refuses a given T that is off by 5e-6 K, and at that limit W_pump moves by 0.05 τ.

## 5. FB-04's route

Same flowsheet, same state. Both tests read `benchmarks/f5/fb04/revision.json` (623.15 K, 3e6 Pa, 7.5e4 Pa, η 0.85, 100 mol/s) and the same `reference.json`, whose W, T and β equal R's expectation. WO1's route solves a problem object built in the test and has no certificate; the one used is `run_v2_compiled`, which the application calls (`revision_run.py:985`). The change is right, and rule 3 needs it. Both test files pass.

## 6. Mutants

15 mutants, each against `tests/test_cmp_r12.py`; after each, `comparison.json` was written anew (for the missing β that fails), so that the byte comparison of CMP.A11 could not help. **9 caught, 6 survive.**

- **Caught:** rule 4 without abs; a temperature dropped from rule 4; C-IF97 for IDAES not judged; a power checked in kW; sign of W_turbine in a record; powers in kW in a record; β missing in a record; C-PHI-EQ3 holding the run of its pair; sign of W_pump in ours.
- **Survive:** (5) a failed control no longer reaches its pair; (6) every size counts as met; (7) rule 3 left out for controls; (11) a record of another case file and another setting; (12) IDAES's `B` a copy of `A`; (13) raw β changed while the compared β is not.
- I checked each survivor's condition on the committed records by hand (question 2): none hides an error now.

## 7. Census

Recounted from the rows without `case_census.py`: 59 distinct cases (20 on real components), 39 comparisons (8 on real components: 4 thermal and power, 4 reactors), 5 of 7 families, 4 implementations, 114 counted rows. All right by the definitions. The six cases have six different keys. EQ4's condition (R 8) was met in a42189eb9, before the tool run.
"2 of 5" is right: the other three compared families have synthetic pairs only, so **U5 is not met**, and the page says so.
**TH-C1 should be `independent`: yes** (S5). Its expectation is now a 40-digit evaluation that imports nothing from the package, the same kind as FB-04's, which is `independent`; and a case compared with TESPy should not rest on CoolProp's answer.

## Findings

**Must fix:** none.

**Should fix** (S1 to S3 are tests only; no rule, record or class changes)

- **S1. The controls' sizes and the wiring have no failing test** (`scripts/cmp_r12_comparison.py:406`, `:431`, `:509`; mutants 5, 6, 7). `tests/test_cmp_r12.py:467` asks only that `met` is true. Add: a control record moved by twice its allowed error gives `met: false`; `compared()` with a C-IF97 record of status 3 makes TESPy's pair `NOT_COMPARABLE(control)`; a control with ours unverified ends at rule 3.
- **S2. A stale record passes** (`:298`; mutant 11). Nothing reads `case_file_sha256` or `setting`. Add to CMP.A6: the hash is that of `r12_inputs.json`, and the settings are the registered ones. True today.
- **S3. A void floor is seen for TESPy only** (`:278`; mutant 12). R 5 says that IDAES's check is void when both settings end at the same bits; A1.2 names TESPy alone. The IDAES records are not void (largest |A - B| per record 4e-16 to 2e-9, never 0). Add that as a test.
- **S4. "All nine controls end `DISAGREE` with their registered sizes"** (`docs/CMP_R12_DECISIONS.md:19`; manifest line 60) says more than was shown. Seven ran in a tool. C-IF97 for IDAES puts the registered size into the place of ours, so its size is met whenever IDAES is at the expectation. It shows that τ resolves the two formulations, which is what R 6 wants, and no more. Say "seven in the tool, two by substitution".
- **S5. TH-C1's census row** (`benchmarks/case-census.yaml:139`): `expectation: independent`, with `source` at the registration in the place of `thermal_reference.yaml:730`. No count moves.

**Note**

- **N1.** β and the efficiency are not tied to the raw numbers (`tests/test_cmp_r12.py:104` returns None for them; mutant 13). Two lines there would do it.
- **N2.** "Its two pairs test the cycle" (`1.0-census.md:27`, manifest line 107, R line 70): FB-04 is one turbine. "The cycle and the turbine" is exact.
- **N3.** `docs/CMP_R12_DECISIONS.md:103` can now name the cause (question 4). R line 192, "foretold to 1e-8 W", holds for s(T, p) only.
- **N4.** The manifest lists CMP.A5 to A13. A1 to A3 are in its commands and A4 in the log; name them in the next manifest.
- **N5.** `benchmarks/case-census.yaml:9` still says that the ruling's defaults are not approved; they were, on 2027-01-01.

## 8. Claims

Apart from S4 and N2 no text claims more than the evidence: the manifest, the census page and R 12 each say that this is no validation, and name the shared water constants and the shared component records.
**Checked: about 90 of about 160 statements** in the decisions log, the manifest, the census page's part on this package, and R 3, 11, 12 and 15.

**Not checked:** the tools were not run again. Not examined: TESPy's lock and licences, IDAES's compiled property library (its parameter file ends the residual sum at term 54, as R says, and the match in the table supports it), the derivation of each limit's effect in `rule_limits`, the IAPWS release's numbers quoted in A1.1, and the full suite. I searched `docs/`, `benchmarks/`, `schemas/`, `scripts/` and `tests/` for texts on this package, not the site or the cards.
Undecided: whether anyone saw a difference before ffb8dcda0.
