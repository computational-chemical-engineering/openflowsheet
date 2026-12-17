# STAB1 review: wp/STAB1 at 61db6b48 (STAB1 + FL1 + VS1, fast lane)

Design lane, `reviewer`, 2026-12-16. Brief `docs/briefs/LINE07-STAB1-review.md`. Read against ADR 0064
Amendments 4 and 5, ADR 0081 D1 to D8, by `git diff f713c95d..61db6b48` and line ranges. Nothing was run.

## Verdict

**No source must-fix.** I found no path on a registered method by which a wrong state certifies. D1.1's binding,
D2's opening at the claim, D4.1's search and D5's parent rule hold as written, with the exceptions below. They are
unregistered configurations or deviations that are bitwise invisible on a real run. CI 49812638058 can be the merge
run. The should-fix items can land after the merge as one small follow-up, each with its falsifier. A12 is re-argued
below: the 15 % band as written is missed and stays recorded as a miss. It is replaced by flow-invariant bounds, and
the measured values pass them.

## Should fix (most severe first)

1. **Pure solids at C > 1 are judged by no verifier check under a `local` claim.** `tpd_search._candidates`
   (`verify/tpd_search.py:261`) drops `SOLID*` and confined models. `_stability_many` runs the closed forms only when
   `exact` (`phase_check.py`, `for model, w in trials if exact`). The solver's final test does run the pure-solid
   scalar tests. So D7's "a start family that contains every job of the solver's final stability test" is false for
   a face with solid candidates. Failing case: a binary point whose claim omits a precipitating pure solid (tm < 0)
   passes `stability` as `local`. No registered method declares SOLID (`methods.json`: 0), so the gap is latent.
   Fix: add one scalar `pure_phase` job per pure-solid model whose component is in the support (one evaluation,
   as VS1-WO1-3 does for narrow-support fluids). Falsifier: an X08 test face with ice, a claim missing it, row `fail`.
2. **The faceless claim is judged on two states (D2's withdrawn defect).** `open_claimed`'s faceless branch
   (`material/model.py`, `signature, result = claim.signature, None`) re-solves at the claim's signature, so
   checks (1) and (8) and the D5 member enthalpies (`evaluation.phase_enthalpies`) read the re-solved state, while
   check (5) reads the claim's floats. On a real run the two are bitwise equal (the same function at the same
   inputs). Under a seam, or at a signature with two solutions, they are not. Fix: in `state_point`, for a faceless
   claim, compare the claim's T and slot amounts bitwise with the fresh evaluation's (`temperature`,
   `phase_amounts`). It costs nothing and restores "one state". VS1-WO2-Q1 is upheld with this fix.
3. **`open_claimed` skips sheet C3's degeneracy refusal** (`model.py:593`, `_degenerate`). An XP point of a pure fluid
   at exact saturation is refused by `open` in the solver. The verifier's re-open at x used to refuse it too. Now
   nothing does when the solver reached x without re-opening there. Fix: apply `point.degenerate` when support is 1
   and the claim's scalar `stability` value is exactly 0.0. Alternatively, show that `implicit_rows` at the claimed
   two-slot pure TP state already refuses. Falsifier: `test_std_heater_modes`' T_spec = T_sat case with the claim
   injected at x.
4. **E-VS1-10.7 (VS1-WO4-Q1): reverse the default.** The case is mis-built, not the code. A condensate at
   tm ≈ −5e-10 lies inside τ_tm, so a flash that does not see it is correct, and `pass` is right for that shift.
   Re-register it as two cases: the current shift expecting `pass`, and a shift that puts the condensate at
   tm ≤ −10 τ_tm expecting `unsupported(saturation_ambiguous)`. If the second case also passes, that is a real miss.
   A permanent strict xfail leaves the saturation class unexercised on a real re-flash.

## Notes

- A composed `single` (FLUID) method has no delegated face (`delegated_face` requires `split`), so D1.1 cause 6
  returns `root` on every point (`bind`, `face is None`). That is a false `claim_unbound`, safe but wrong. None is
  registered. Skip cause 6 for a faceless point.
- `_stability_many` rechecks a witness and runs the closed forms against `phases[0]`, while D4.1's search uses the
  first phase whose support holds the point's. These differ only with confined supports.
- A routed port with no members yields an empty source. Its rows then pass only for a stream below the molar-flow
  tolerance. Harmless, but worth an explicit `unsupported`.
- FL1 A1's spec row |ΔH|/(|H*|/Σz) scales with Σz, as the solve's own bound does (`multiphase.py:887`). It is
  stricter at large flows (rejection, so a bisection fallback) and looser at small ones. This is safe because the
  state is still the solve's.
- The PERF count pins (640/415) are discrete but path-dependent and carry no PINNED_ON guard. The guard was absent
  before as well. If the aarch64 or macOS leg moves them, guard them as for PERF-pins-1.

## Rulings

| Ruling | Verdict |
| --- | --- |
| STAB1-WO1-4 exact-float ties | Uphold: deterministic. The tie occurs only with S off (a seam), between ends at the same minimum. |
| a72e36bb unsupported reason to the report | Uphold: 64-m requires it. An unknown reason still raises in `PhaseStabilityEntry`, so nothing reads as stable by default. |
| FL1-WO1-4 absent-component solid uncovered | Uphold: conservative, and the fallback decides. Later, restrict A5 to models whose support meets z's. |
| VS1-WO1-Q1 witness beats `within_tau_beta` | Uphold "never pass". **Needs a decision** before a v2 X08-class case exists: I would make it `unsupported(within_tau_beta)`, or stage the slot and apply τ_β. `fail` asserts a refutation the witness does not give. |
| VS1-WO1-Q2 no search on pure solids at C > 1 | Uphold only while no registered method has a solid candidate. Should-fix 1 closes it. |
| VS1-WO2 poison `claim_unbound(T)` in E-VS1-9.3's class | Uphold: this is exactly D1.1's catch. |
| VS1-WO2-Q1 faceless from x at the claim's signature | Uphold with should-fix 2. |
| VS1-WO3-Q2 `stream_point.V/L` as an expected class | Uphold: injected defects, status already FAILED, D5 requires detection. |
| VS1-WO3-Q1 E-VS1-12.5 at x[L~P] + 1000 | Uphold: tests the bitwise-P fall to (c), which is the intent. |
| VS1-WO4-Q1 E-VS1-10.7 | Reverse the default: see should-fix 4. |
| VS1-WO4-Q2 F5 and FB-04 as RC preflight | Uphold. |
| STAB1-close-5 census witnesses at mutated states | Uphold: they are the wrong-claim tests' intended failures. |
| VS1-WO3-1 `not_applicable` parent rows | Uphold: the only ones are structural (`ONE_PHASE`, `TP_POINT`). |

## STOP STAB1-close-Q1 (A12): decided

**Why the prediction missed.** The +1 490 (+10.2 %) was measured on v1's flow: 560 test states, of which 216 run
job 2 at about 6.9 evaluations each. A12 counts on v2's own flow, which differs for two reasons.

- **Base e94c384f.** Job 2's new witnesses add 35 stage-wise tests (595 − 560), all without a v1 witness, so job 2
  runs at 251 = 216 + 35. The decomposition 251 × 6.9 + 35 × c1 = 2 574 gives c1 = 24.1 v1 evaluations per added
  test, against a mean of 26.1. The "about 10 per job-2 test" comes from dividing the whole delta, including the
  added tests' v1 jobs, by the job-2 count. To confirm, count the added tests' v1 evaluations in the census.
- **Head.** Job 2 costs 67 / 10 = 6.7 per run, exactly the derivation's +6 to +7. The excess is the share: 10 of 15
  tests run job 2 (67 %, against 39 % on v1's flow), because FL1 removed most bisection tests, which were the
  witness-holding, skipped ones. The ratio is 0.67 × 6.7 / 25.3 = 17.6 %.

The two 17.6 % figures coincide by accident; they have different mechanisms. A relative total on v2's own flow is
not a property of STAB1. It depends on the skip share and on the flow, and both FL1 and STAB1's own corrections move
them.

**The band that stands (A12', replacing A12; the 15 % on v2's flow is recorded as missed, not widened):**

- (i) S is applied: zero tests run job 2 after an earlier job retained a witness. This is discrete and catches
  "no skip" directly, which was the 15 % band's first purpose.
- (ii) Job 2's mean cost per run is ≤ 10 face evaluations, at the head and on the base. Measured 6.7 and about 6.9.
  It catches liquid-held twins (about +13 per test) and a runaway minimiser, the band's second purpose.
- (iii) Where the census can replay v1's test states with the v2 set swapped in: v2 − v1 ≤ 15 % on that fixed flow
  (prediction 10.2 %).
- (iv) On v2's own flow, the added tests and the total are reported as information, with no band. Added tests are
  the fix, each a witness v1 missed.

Absolute cost at the head is 67 evaluations on a 3.45 s cold run, so speed is not at stake. Assert (i) and (ii) in
the A12 test, record (iii) and (iv) in the manifest, and add one line to §12 Q8 of the derivation.

## Not examined

`verify/audit.py` (rediscovery and stream matching) beyond its call site; `tpd_search.scan`'s grid arithmetic; the
census script; the test bodies beyond the re-pinned hunks; `phase_check`'s C = 1 path; FL1's `solve_set` internals.
