# F5 review (reviewer, LINE07-F5-REVIEW), 2026-12-22

Design lane, `reviewer`. Branch `wp/F5-W3` at 69df42bc, range `9dd7cbc5..69df42bc` (15 commits). Brief
`docs/briefs/LINE07-F5-REVIEW.md`. Taken as established and not re-run: `tests/f5 f6 w3 x08` at 1e44280c (1902
passed, 0 failed, F0 PASS). Own runs: probes 1 to 6 in `~/.cache/line07/f5review/` on the fixtures of
`tests/f5/x08_methods.py` and small wrappers of them, one core. Not a sign-off.

## Verdict

**Merge: yes, after must-fixes M-1 to M-3.** All three concern the verifier on faces no registered method has; no
released number can move. They are must-fix because each makes the verifier pass a state that ADR 0064 D2 or D6
fails, and passing is what the declaration's first user (X21) will rely on. Paths without a declaration and without a
confined fluid model are unchanged, by reading and by F0. E-F5-2 stays `fail` and does not block.

## Must fix

**M-1. C = 1 with three active slots: `unsupported` became a wrong pass** (`verify/phase_check.py:460`
`_one_equality_row`; opened to confined slots by DECISION F5-W5b-1, `phase_check_reads.py:105`). The row compares
phases only when `len(labels) == 2`; at three it returns `not_applicable(ONE_PHASE)`, and `stability` tests inactive
candidates only. Default `ConfinedWaterMethod`, pure water, 380 K, 1e5 Pa, claim `exact`, {FLUID 0.4, FLUID.2 0.3,
FLUID(water) 0.3}: six rows `pass` / `not_applicable`, none fails, although FLUID(water) is 0.249 in ln f above FLUID.
The two-slot control {FLUID, FLUID(water)} fails `equilibrium` at 0.24934667125269883. Before F5-W5b the claim was
`unsupported` (`_fluid` gave `None`). Three FLUID slots pass the same way, which is older. The solver cannot produce
this (slot limit); a claimed state (ADR 0081) can.
*Fix:* compare every active phase with the first, the worst value in the row. *Test:* the claim above fails.

**M-2. The declaration still opens a hole for a second confined model** (`verify/confined_exclusive.py:62`
`confined`; DECISION F5-W5b-3 is right but incomplete). It returns the *declared* components' confined models only.
The declaration also turns the claim from `exact` into `local`, so the closed forms that tested every inactive model
no longer run. Face with FLUID, FLUID(water) and FLUID(N2) (f = 0.5e5 Pa), {FLUID} at (0.1, 0.9), T_d + 5 K:

| face | claim | verifier `stability` | solver's own test |
| --- | --- | --- | --- |
| default | `exact` | fail, witness FLUID(N2) | fail, tm -0.588 |
| `[water]` declared | `local` | **pass**, audit pass, scan pass | fail, tm -0.588 |
| default | `local` | **pass** (open point (a)) | fail, tm -0.588 |

ADR 0064 D2 gives every one-component confined candidate the scalar test; the solver does that
(`phase/stability.py` `scalar_component`), the verifier does not.
*Fix:* `confined` returns every fluid model whose declared support is one component, declared or not. This closes open
point (a) as well. Checked by monkeypatch: both `pass` rows above fail at -0.5877866649021191. *Tests:* those two
rows; `test_the_search_omits_and_records`' default job list gains `pure_phase[water]`.

**M-3. One error twice: "unconfined" is misread on a method with a sorbent** (`phase/exclusion.py:39` `unconfined`,
`verify/confined_exclusive.py:42` `_unconfined`). Both read "unconfined" as "holds every component of the face". A
sorbent (Q8.R7) is outside every fluid model, so on such a face (`methods/isotherm.py:398` builds `supports` exactly
so) no model is unconfined and D6 is off in the solver and the verifier alike, while both still print
`confined_exclusion(water)`. Components (water, N2, sorbent), sorbent 0.0, water declared:
- {FLUID} at (0.6, 0.4, 0), 400 K: the solver opens it (`local`, limitation stated) and the verifier passes it; D6
  forbids it.
- {FLUID(water)} at pure water, 380 K: the verifier fails it on FLUID; E-F5-8 (b) requires a pass. The solver opens
  {FLUID}.

`multiphase._check_heads` already states the right rule ("the support counts against the components no adsorbed model
confines").
*Fix:* unconfined = a fluid model that holds every component some fluid model of the face holds; written separately in
each module. Checked by monkeypatch: all four outcomes become D6's. *Test:* the two states above, solver and
verifier. This moves `compiler_sha256` once more; re-pin in the same commit.

## Should fix, or an entry condition for X21

- **S-1. D6 forbids water-led vapour.** D6 as written bars any unconfined slot led by the declared component, whatever
  its root, though the confined model that replaces it is a liquid. So a declaring method certifies liquid water at
  380 K, 1e5 Pa, above the fixture's boiling point (E-F5-8 (b) itself; the excluded FLUID root has tm*
  -0.24934667125269883), and refuses the gas (0.6, 0.4) at 400 K. The code follows D6; D6 is what X21 must not
  inherit unread. Recommended: the exclusion covers `liquid_like` roots only (Q4.R6's character). That also gives
  most water-led feeds their opening (F5-W5-3). ADR text below.
- **S-2. A declared component without a confined model is accepted.** MG with MA declared and no confined MA model,
  {LIQUID} at (0.2, 0.8), 300 K: default fails, tm* -0.0358; declared passes in solver, verifier, audit and scan.
  Nothing represents the MA-rich phase, so this is outside D6 ("two representations"). X21's descriptor schema must
  refuse it; three MG tests rely on it today.
- **S-3. No start at the exclusion's edge.** Q5.R3 counts any W as a witness and D6 bars only W led by k, so the part
  of a k-rich basin just outside the bar still counts; no job starts there, and iterates find it by luck. MG plus a
  confined pure MA liquid (its own tm > 0), MA declared, 300 K:

  | z_MA | `stability` row | audit scan (least at w_MA 0.475) | solver flash |
  | --- | --- | --- | --- |
  | 0.25 | fail, -0.00538 | fail, -0.00388 | {LIQUID} |
  | 0.28 | fail, -0.00751 | fail, -0.00604 | {LIQUID} |
  | 0.29 | **pass** | fail, -0.00624 | {LIQUID} |
  | 0.295 | **pass** | fail, -0.00627 | {LIQUID} |

  The `local` claim covers the pass, so not a must-fix. But the certificate and its audit disagree at 0.29, and the
  solver's own result is failed by the verifier at 0.25 and 0.28. X21 adds a start at the tie w_k = max other, in both.
- **S-4. The manifest** is re-taken at the fixed head (E-F5-8 and the runs name a superseded commit). E-F5-2's value
  should then say "all 7 disappearance restarts" (ruling 1), and E-F5-3 and -5 should cite where the move is decided
  (ruling 7).

## Notes

- `AdsorbedMethod` does not forward `confined_exclusive` from the fluid face it wraps: a declaration there is lost
  silently. For X21, with the descriptor field.
- `_closure` refuses at any TP sub-flash, so a PH bracket whose trial T meets a forbidden slot refuses the whole
  flash. Typed and safe; for X21.
- `_least_trial` recovers the model by `startswith("root[")`; at C = 1 on a `split` face a NaN trial first in model
  order hides later ones (pure N2 beside LIQUID(water): `pass`, value nan). The second is older; use a NaN skip.
- The manifest's `commands[].cmd` are descriptions with counts, not commands that can be run.
- Codehealth, `--base 9dd7cbc5`: PASS, 10 touched files, debt 338.20 -> 316.30.

## Rulings

1. **E-F5-2: accept as `fail`; F5 may merge and be accepted.** The seven are not random: a per-opening count over the
   corpus gives 100 openings at attempt 0 (0 differ), 5 appearance restarts (0 differ) and 7 disappearance restarts
   (**7 differ, all there are**). Of the 100, 15 are the tear path, where the seam reads the core's own traversal, so
   they agree by construction. T03 §4.6 fixes the regime by the cause (the slot's flow is blocked at its bound) and
   not by a flash. `phase/contract.py` `blocked` does not flash the pinned iterate either: it asks the kernel at the
   full step with the outlet at zero (`vanishing_slot`). So E-F5-2's clause "openings from the TP flash" does not
   describe either controller at these restarts. This shows no wrong legacy decision and no defect in v3, and it does
   not show that v3 would decide as T05b there. Keep the strict xfails; do not re-score the test.
2. **F5-W5b-1: accept with M-1.** No registered method reaches it (no `FLUID(` in `methods/` or `registry/`; the only
   delegated support is `LIQUID: (NH3)`). At C > 1 the rows hold: N2 in FLUID(water) fails `amounts` (0.01) and
   `equilibrium`; a NaN enthalpy fails `spec`.
3. **F5-W5b-3: accept, extend by M-2.** Holes found: M-2, M-3, S-1, S-2, S-3.
4. **Independence: separate code, one shared misreading (M-3).** Otherwise equal: 12000 random and near-tie inputs, 0
   differences; 20000 pairs one ulp off a tie, solver's amounts against the verifier's normalised, 0 differences;
   trace water (1e-14) agrees; an unknown name is refused by one and failed by the other; two declared components
   refuse every binary feed and the verifier fails the same states.
5. **F5-W5b-4, -5 and F5-W5-3: accept as refusals until X21.** Typed, no wrong result, and without a declaration each
   helper returns its input unchanged. S-1 is the proposed answer to what such a feed should open.
6. **Open point (a): not needed as a limitation.** M-2's fix removes it; strike the manifest's limitation.
7. **Manifest: each check says what its source says** (X08, STAB1, W3, PrISMa and slice manifests compared; artifact
   hashes match). E-F5-5's miss is a recorded decision: ADR 0064 Amendment 3 note 4, accepted by the user, as a 0.7
   limitation. Its move to 0.8, and all of E-F5-3's (F5-W2a4-1), rest on `X08-review.md` section 6 alone; neither the
   ADR nor `roadmap.md` 0.8 names them. The text below closes that; add both to the roadmap's 0.8.
8. **Tests.** They pass with M-1 to M-3 present. The omission's mutation shows only that the job returns, not a
   changed verdict (the log says so). `_rows` sets the claim level by hand: no test takes a declaring method from
   solve to certificate, which cannot be done before X21's field. The rest bites. The `phase_check.py` change is
   mostly moves into `phase_check_reads.py`; no complexity to remove.

## ADR 0064 text owed (a new amendment, for the acceptance card)

- **10-1 (E-F5-2, Risk 1).** "E-F5-2 is not met and stays recorded so: 75 of 82 two-candidate points agree. The seven
  others are all the corpus's restarts after `phase_disappeared`, where the opening follows from the cause (T03 §4.6;
  under v3, `vanishing_slot`) and not from the provider's TP flash. D3's dispatch stays: v1-path runs keep the T05b
  controller. Decision equivalence of the generalised controller at disappearance restarts is not claimed."
- **10-2 (E-F5-3, E-F5-5).** "Not met in 0.7 and moved to 0.8: Q5.A10 (a)'s attempt-level record (F5-W2a4-1); Q8.A7's
  kinetic heater (F5-W2d2-F2); Q8.A5's salt disappearance (F5-W2d-F1)."
- **10-3 (D6).** "The unconfined model is the fluid model that holds every component some fluid model of the method
  holds (a sorbent does not count). `confined_exclusive` may name only a component that has a one-component confined
  fluid model. Solver and verifier test every one-component confined model, declared or not. A feed or converged set
  D6 leaves without an admissible slot is refused `construct_unavailable`. Before a registered method declares it, X21
  decides (i) whether the exclusion covers `liquid_like` roots only: as written it also bars vapour led by the
  component and passes its liquid above the boiling point; (ii) a trial start at the exclusion's edge."

## Not established

- Whether v3 run in full on the seven cases reaches T05b's results (the seam checks openings, it does not run them).
- D6 on a real equation of state, at PH, PS or βP with an active confined slot, or with derivatives; every probe is
  TP on a synthetic face. The wrappers in probes 1, 2 and 5 are mine, not registered fixtures.
- O-8's timings, the digest re-pins and the harvest rows were read, not re-run. No CI run has judged the branch.
