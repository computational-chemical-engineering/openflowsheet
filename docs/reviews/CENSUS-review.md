# CENSUS: independent review of the ruling and the rows

**Lane:** design (`reviewer`), 2027-01-01. **Brief:** `docs/briefs/CENSUS-REVIEW.md`. **Object:** `wp/CENSUS` at ae5af2848
(content 8e1016034). Nothing was repaired. The runs below are scratch runs on x86-64; they are not in the repository.

## Verdict

**Not ready as it stands; the repairs are small.** The agreements are real, and the column comparisons do carry over to a
user's route: I ran it. But no committed test shows that, and the check accepts comparisons that the rule refuses.

| | Census | Signed today, on committed evidence | Signed after M1 to M3 |
| --- | --- | --- | --- |
| Distinct cases | 60 | 58 by the ruling's own words | 58, or 59 if D1 is decided as I would |
| Comparisons | 31 | **12** recorded from a revision, one family | **31**, three families |

C08 and C09 stay not met under every reading.

## Question 1: the routes
**The 17 column comparisons (7 cases, 17 RC states).** By the ruling's own words they do not count yet: a case is "solved by a
route that a user has" (ruling:39), and `scripts/s03_references_ours.py:219` calls `solve_column`. Of the SYN-001 columns,
committed tests solve only M1 to M4 and J1 to J8 through the application (`tests/test_s11_column_application.py:86`), against
their own registered roots. RC1 to RC7 equal M1 to M4, J1, J8 and J3 in every input except the pressures: 1 bar everywhere,
not 1.00 + 0.01(j - 1) bar. No committed test solves an RC state from a revision. (The draft's section 3 asks no route; the
condition is the ruling's, U1. Without it all 31 count.)

**What I ran.** For each RC state: `column_revision(column_spec(case))`, committed to a `LocalApplication`, solved under
`T06-revision-v2`, read back from the bundle. 17 of 17 `CONVERGED` and `VERIFIED`; **all 443 registered quantities
bit-identical to `ours-RC*.json`**; all 40 (state, tool) pairs recorded `AGREE` are again within the registered tolerance,
with the recorded worst ratios (26 s in all). The reason: the unit's `evaluate` calls `solve_column`, and the flowsheet solve
starts at its root (`column_unit.py:853`, `:782`).

**The other 14** are all T06 fixtures. None is from S09 or S10: the S10 flashes are property states and are not counted.

| Our number | Recorded route | Through the application (my run) |
| --- | --- | --- |
| REF-01, 03 to 07 (12 pairs) | revision (`scripts/t06_references_ours.py`) | bit-identical, `VERIFIED` |
| REF-08 (2 pairs, the only recycle) | **tear**, policy `SYN-001-K03` | that policy is refused ("registered but not offered"); the default policy gives the same 12 quantities within 4.0e-10 of tolerance, and both tools still agree (4.0e-6, 3.0e-4) |

## Must fix
- **M1. For 19 of the 31 pairs the user's route is not shown:** the 17 RC pairs and the 2 of REF-08. *Repair:* one test
  that solves the 17 RC states and SYN-001-nominal through `LocalApplication` and compares with the committed `ours-*.json`
  (RC exactly or at the registered tolerance; REF-08 at tolerance, its duties are named `heater.Q` and `flash.Q` there).
  Then the RC rows become `counted`, `route: revision`. No tool runs again and no tolerance changes.
- **M2. `scripts/case_census.py:128`: `pairs()` takes comparisons from any row that shares a counted key**, also from an
  `unsure` row with `route: kernel` or from an `excluded` row. CR-4 is therefore not enforced for comparisons: with 17 kernel
  pairs, `--check` passes and prints 31/25, and with REF-04 set to `excluded` it still does (tried). *Repair:* take pairs from
  counted rows only, with a control. `REF-08` (`case-census.yaml:102`) says `route: revision`, its record says
  `"path": "tear"`; nothing checks the field.
- **M3. Two counted rows do not meet the ruling's definition.**
  - `STA-05` (`case-census.yaml:56`): an exchanger with nothing on one side and a duty of 0 W. Its solution is outlet =
    inlet on both sides, Q = 0 (my run). No property, equilibrium or rate relation is used, which is why REF-02 left. -1.
  - `C-MW` and `C-EW` (`:132`, `:133`) are kept apart only by the labels "C-MW end specifications" and "C-EW end
    specifications". Both fix reflux ratio and bottoms rate, on one three-component record set, with the third component at
    exact zero. The ruling says that zero flows are values (ruling:39), so by its words they are one case. -1, or D1.

## Should fix
- **S1 (question 4). The public page (`1.0-census.md:8` to `:18`) says 31 and leaves out what a reader needs to weigh it.**
  (a) All 31 are on one synthetic ideal three-component fluid, and every one with two phases is at 1 bar, because the tools
  lack the Poynting term (T06 spec 9.3). (b) The shared data, whose disclosure the draft requires, are not named. (c) Of the
  21 column pairs 4 are `NOT_COMPARABLE` (RC3 and RC7 with DWSIM, RC4 with DWSIM and IDAES); there is no genuine `DISAGREE`.
  (d) The two recycle pairs rest on a loop that reduces to one flash (ruling:34 says so, the page does not). (e) TH-C2's
  expectation uses the same CoolProp equation of state as the library; ruling:50 asks that this be disclosed.
- **S2. The census cannot hold a disagreement.** `case_census.py:62` rejects every verdict but `AGREE`. C09 requires that
  each genuine `DISAGREE` is listed. Let the rows carry the other verdicts and print them.
- **S3. TX-4 and TX-9B (`:155`, `:160`), the whole dynamics family, run on `tx.synthetic-drum`**, which exists only in
  `tests/tx/synthetic_method.py` and is put in by replacing the private `_process_registry` (`:246`). A plug-in may supply a
  method, so a public way probably exists, but no evidence uses it. Ship it as an example plug-in and run one case through
  it, or say it on the page. I count the two with that disclosure; without it, two fewer.
- **S4. Wrong fields; no count moves, but the key decides distinctness.** OPT-A1 (`:148`) is one PH heater, not
  "pump-heater-valve-phflash"; OPT-A1, A2 and A2b end at 330 K, liquid (bubble point 347.4 K), not "two-phase"; A2b has a TP
  heater. EQ8 (`:259`) is `std.equilibrium_reactor`. "x13" is a package, not a property method. UL-C2, UL-C3 and NET-08 are
  "analytic" here; the registry says "oracle: null" and names a generator.
- **S5. ruling:71 and the draft's "shares no property-method implementation".** The tools do not only "take our constants as
  user data": the vapour-pressure law was written by this project in IDAES (`idaes_representability.py:19`) and BioSTEAM
  (`s09_biosteam_syn001.py`, `add_method`), and for 9 of its 14 column states the harness assembled the IDAES column from
  IDAES's stage units (level L3). They still count: the flash, balance and stage equations are the tools'. Say it.
- **S6.** Page lines 48 to 49: M and J differ from RC1 to RC7 in the pressures only, not in "feed and values".
- **S7.** `tests/test_case_census.py:33` pins no count: a lost row or a changed key passes. Pin cases and pairs per family.

## Question 2: the definitions

Sound: IDAS out, property states out, the six TX row problems out, seven closed families. Nothing is too strict. Too lenient:

- **D1, needs a decision: what is the component system?** "Zero flows are values" merges methanol-water with ethanol-water, and
  it also turns plan row 7 from 4 cases and 4 pairs into 1 and 1, and row 8 from 4 pairs into 2. An expert reader sees
  separate systems. I would say: real mixtures are told apart by the components that flow; the synthetic A, B, C is one system
  whichever of its letters flow. That gives 59 and keeps rows 7 and 8. Now C-EW is read one way and STA-02 the other, unsaid.
- **OPT-A1 is an optimum in name only:** one decision, fixed by its bound (Q that heats the feed to 330 K). Ask for at least one
  free direction at the optimum, as OPT-A2 has. -1 if adopted. NLP-1 has one too and `optimize_revision` exists: run it there.
- **Single units on constant data** (REF-01, 06, 07: 6 pairs) satisfy the words, hardly the public claim. Keep U5's floor.

## Question 3: the sample
Seed 20270101, `random.sample` of 20 of the 98 counted rows: TH-C1, THM-04, VL1, J5, KC2, X13-RC1, SYN-001-nominal, THM-02, NET-11,
EQ3, A02-355-dew-guess-377, THM-08, J4, M4, OPT-A2b, J2, STA-02, UL-C3, A02-360-iteration-capped, NET-08.
Right where it decides the count in 20 of 20; a wrong field in 4 (OPT-A2b, KC2, UL-C3, NET-08: S4). Every generator I
opened imports nothing from the package. Route: 19 re-solved from a revision here (committed tests or my runs); worst error
5.5e-3 of the allowance where I compared. OPT-A2b was only read: its tests need the `nlp` environment.

## Question 5: the plan (the sums are right as sums)
- **Row 1:** 1e-6 relative on the pump power (72.49 W beside a 54 752 W boiler) asks 1.3e-9 of the duty. Use S03's form, an
  absolute part plus 1e-6 of the value. TESPy's water is CoolProp's, as is TH-C1's reference: not a second source.
- **Row 3:** twice the largest *property* difference on the path does not bound the difference of *P(t)*, which integrates it.
  Compute the trajectory with both water formulations outside the package, and take the tolerance from that.
- **Row 6:** PF2 and KC7 are reversible, and X13 (spec:454) then requires `driving: fugacity`. The ruling cites only IDAES's
  partial-pressure form. By Peng-Robinson ln phi of steam at 1 bar is about 5e-4 to 2e-3 (my estimate), 50 times the 1e-5
  tolerance or more: a registered `DISAGREE`. Use irreversible laws or an ideal-gas method. 2 of 4 pairs are at risk.
- **Row 7:** S10's states already have IDAES numbers. Register new ones, or the run is not blind.
- **Row 12 is not independent as written:** "IDAES with Ipopt", and our optimiser is Ipopt too (`studies/nlp`). The draft says
  "shares no code". Use another optimiser on the IDAES side, or count it under "same solver, other equations".
- **Rows 4, 5, 10:** in S10 DWSIM was `NOT_COMPARABLE` at all 12 two-phase states (`S10-reference-verdicts.md`, item 6); the
  ruling does not say so. The looser tolerance may cure it; do not book those pairs before the tool-only run.

## What was checked

About 26 of about 70 statements on sources in the ruling and the page, against the originals: all held but S5 and S6 and the
omissions above. All comparison entries of counted and RC rows are `AGREE` in their JSON records. Not examined: the tools' web
documentation (section 6, [a] to [j]), the 165 excluded and 36 refusal rows beyond those named, S-VCM's result, X08, FB-04,
the tools' own runs, aarch64. Undecided: whether IDAES offers a fugacity form, and whether a plug-in can carry TX-4 in time.
