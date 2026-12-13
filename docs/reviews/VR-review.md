# VR (V-1, V-2, V-3): review (design lane, single pass)

Date 2026-12-13. Branch `wp/VR`, diff `b0ededd3..962fdfa3` (VR-1 `fa672935`, `6348203b`; VR-2 `b9ea5815`,
`1e8ab620`; VR-3 `2381e450`, `b26a1d83`, `962fdfa3`). Brief `docs/briefs/LINE07-VR-REV.md`. Ruling
`docs/derivations/VR-verification-repairs.md` §0-§10; decisions `docs/VR_DECISIONS.md`. Read: the whole `src` diff
(`run/replay_rules.py`, `run/replay.py`, `run/replay_v2.py`, `run/manifest.py`, `application/revision_replay.py`,
`application/v2_compiled_run.py`, `verify/v2_certificate.py`, `verify/specification_check.py`), the three new test
files, the changed tests and helpers, `scripts/vr_reference.py:26-130`, `units_v2/binding.py:221-262`,
`schemas/specification-v2.schema.json` (tolerance, target). Run: one mutation probe (below), on `git archive
962fdfa3` copies in the session scratchpad. Not rerun: the SC/RC/RP suites, F0, `coverage_matrix --check`,
`vr_reference --check`, the surface suites (the engineers' numbers are taken as measured).

## Verdict

**Merge after the fix round** (one test-only item, finding 1). The three defects are closed as the note rules,
and nothing is looser elsewhere: `residual.<S>#spec` is untouched, D2.4's allowance reaches the manifest's
`verification_status` only when the certificate's own drift rule fired, and the two re-pinned existing tests (`test_a14[c2]`, `test_e_f8_6_*`) gain an entry or
keep their exact expectation.

- **V-2 closed.** Every production rerun reaches a manifest comparison: v2 `_reproduce_v2` passes `fresh`, and
  `replay_v2._compared` adds `NO_MANIFEST` when none is handed; v1 `reproduce_bundle` (revision route) and
  `rerun_registered` (SYN-001 shape) both pass the rerun manifest. The only `Rerun(...)` constructions without one
  are `scripts/k05_*` and `scripts/f8_v1_replay_reports.py`, which §2.3 allows. `outcome` is never forgiven
  (`_is_verdict_only` only forgives `CONDITIONAL` members, and only with `solution-certificate.json` in
  `drifted`). The comparison runs by exclusion, so a new structural member is compared at runtime, and RP-11 asserts
  `set(v2.structural_document) == COMPARED | CONDITIONAL | EXCLUDED` with no `NON_STRUCTURAL` member classed.
  `reproducibility_class` depends on the method, not the platform (`revision_run.py:1012`), so a genuine compatible
  reproduction does not mismatch on it.
- **V-3 closed.** `_reconciled` counts `U` and `Z` on the loop's own point set and the loop's own `_dormant` test.
  An entry for a point whose verifier opening is refused counts as active, which matches the note's `A = P \ D`.
  It is not a false-`VERIFIED` path, because that point's own row is `unsupported`. With `phase_report is None`, no
  row is written. With tolerance 0, the near-threshold flag can never be set.
- **V-1 closed.** `applied_tolerance` is `float(Fraction)`, one correctly rounded division over exact rationals.
  `ConversionRow.a` is a `Fraction`, so `a·D(absolute)` never drops to binary64. SC-1's kW and degF rows and the
  degC row discriminate the naive chain and the offset, against an independent unit table in
  `scripts/vr_reference.py`. The derived correction reads the unopened `r` and `J`. That equals the opened system
  because a swapped `<S>#xform` makes the row `not_applicable`, and routing only replaces `route_*` rows and adds to
  `fls_h_*` rows. VR-3-2 (no rows without a fresh residual) and VR-3-3 (refusal before dormancy) can only produce
  `UNVERIFIED`, never a false `VERIFIED`. VR-3-6 is justified: SC-15 runs the 1e-12 revision through the route
  and shows `x`, the nominals, the row tolerances, `attempts` and every check equal, except
  `specification.n_feed.tolerance`. Re-certifying with edited declarations is therefore the verifier input the
  route would build. SC-18's measured 4.8e-15 K is 2000 times inside its 1e-11 K bound.
- **Identity.** The removal chain `FB04_R0_VR` -> `FB04_R0_VR2` -> `FB04_R0_F5WO2A` -> `FB04_R0_FR2` is executable in
  `test_fr2_f3_*` and SC-21. No `COMPILER_MODULES` file or `units/__init__.py` is edited.

## Findings

1. **Fix before merge (test only).** `src/openflowsheet/verify/specification_check.py:172`;
   `tests/f6/test_vr3_specification_check.py:481` (SC-17). The two dormancy branches of §4.2 / Amendment 5.4, (a)
   a verifier swap of `<S>#spec` or `<S>#xform` and (b) a dormant `<S>#xp`, are pinned only together. SC-17's T-mode
   heater has both true, and no certified case has a swapped variable-target `#spec` row (C5 on a mixer `h` pin,
   `test_zero_flow_swap.py:71`, is solved but never certified). **Measured:** with (a) deleted, and separately with
   (b) deleted, SC-5/6/7/17/18 and `test_v2_certificate_forms`, `test_std_heater_modes`, `test_zero_flow_swap`,
   `test_dormant_points`, `test_std_heater`, `test_std_mixer` all pass (62 passed, 1 xfailed, each mutant).
   Failure scenario if (a) regresses: a valid C5 revision (a spec pinning a dormant mixer's or heater's outlet
   `h`/`T` variable) grades `FAILED` on `specification.<S>`. Fix: two pure-function asserts in SC-17, a variable
   target with `swapped={"S#spec"}` and a derived target with only `asleep={"S#xp"}`, each expecting
   `not_applicable(ZERO_FLOW)`. Better still, also certify the C2 mixer case and expect `VERIFIED`.
2. **Later.** `src/openflowsheet/application/v2_compiled_run.py:1392`. `V2Evidence` is frozen, but `specifications`
   is the parsed document's own mutable list of dicts. Any later in-place edit of the document changes what a
   re-certify reads. Fix: hand `tuple(copy.deepcopy(...))` (no byte moves).
3. **Later.** `src/openflowsheet/verify/v2_certificate.py:512` against `:830`. Dormancy is now derived twice in one
   verifier (fresh `compiled.points` / `bound.amounts` for the specification rows; evidence `points` /
   `inputs()[:count]` for the reconciliation). The two agree by construction today. Fix: one `_asleep(points)` helper
   used by both.
4. **Later.** The derived path is reached only by hand-assembled sheets (M8). When W3-WO13 lands, add a route-level
   SC-18 twin (a derived T target through `run_v2_compiled`). Make `specification_rows` refuse
   (`specification_derived_unavailable`) if `<S>#xform` ever appears in the routed set, since reading the unopened
   matrix is equivalent only while it never does.
5. **Later.** `tests/f6/sheet_method.py:432` writes a derived target with `version: "1"`, which the schema's semver
   pattern rejects. It is harmless, because hand evidence is not validated, but the helper is not a valid revision.
   Fix: the registered version string.
6. **Note.** `specification_check.py:106` (VR-3-1, `Fraction(t)`). No test separates it from `D(t)` (SC-4's 298.15 gives
   2.9815e-10 both ways), and `vr_reference.py:65` mirrors the same choice. The note's `s = |t|` with `t` binary64
   reads as `Fraction(t)`, so I keep it. `tests/f8_bundle_v2_support.py:303`: the factory's rerun manifest takes
   `data_lock_sha256` from the archive's lock, so in tests built on `rerun_v2` that member compares equal by
   construction. Production computes its own.

## What the note got wrong

- §4.3, SC-18's bound: the second-order estimate (5e-16 K) assumes `(dc_p/dT)/c_p` of about 1e-3 per K. The two
  measured Jacobians (-3424.207765847702 and -3424.2077050667276 W/K over 1e-6 K) give `J'/J` of about -1.8e-2 per
  K, so about 9e-15 K, the order of the measured 4.8e-15 K. The "roundoff floor" of 4e-13 K is an upper estimate,
  not a floor (the measured value is 80 times below it). The 1e-11 K bound and the test stand.
- Nothing else. §2.2's partition, §3.2's sets and §4.2's arithmetic are what the code does.
  `docs/VR_DECISIONS.md` ## VR-3 lists the card's defaults as "Q1, Q2, Q5, Q7", but the card is Q1, Q2, Q4, Q7
  with Q5 the default (a log typo).

Open for the merge CI (not a finding): §9 Q3, X08's `q_decanter` at 4.29 ulps on the other three legs. A flagged or
failing leg is judged against X08's registration, not re-pinned.
