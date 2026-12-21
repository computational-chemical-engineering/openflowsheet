# W3 review 2 (design lane, `reviewer`): wp/W3 at 484c0374, the work after e17c49e4

Brief: `docs/briefs/LINE07-W3-reviewer.md` (9dd5ec7a). Authority: `docs/derivations/W3-round1-rulings.md` §16 to §22,
`W3-seider-vcm-registration.md`, ADR 0065 Amendment 9, ADR 0059 Amendment 7. Code read only, in the w3 worktree (read
only). The one command run was `codehealth diff --base a4c82ef6 --head 484c0374`. Every other number is quoted from the
build log (`docs/W3_DECISIONS.md`) or the orchestrator's judged entries.

## Verdict

**Merge-ready after one must-fix (M1), which needs a decision.** No finding moves a released number. M1 is a
contradiction between code and an Accepted ADR text. The code's behaviour is the safer one, so the fix is most likely
one sentence on the W3 card plus one test. Preconditions that are not findings: the W3 card batch must be signed
(K03 §5.3 (e) R-1123 and ADR 0064 Amendment 6 are Proposed; the manifest's own limitation row says so), and CI must be
green on all four legs at the head.

## Must-fix

- **M1 (needs a decision): a check (7) miss grades FAILED, while ADR 0065 Amendment 9-5 (Accepted) says UNVERIFIED.**
  `_Verifier.outlet_checks` (`verify/v2_certificate.py:1500`, called at `:1597`) writes
  `bounds_and_domain.<unit>.outlet_amounts` as an `evaluated` row. `verify/verdict.py:233` grades a `fail` in a
  FAILING category as **FAILED**, and on a CONVERGED run sets `false_success_detected`. ADR 0065 lines 887-889 say "A
  miss grades the run UNVERIFIED; it is not a refusal." DECISION W3-WO2c-3 flagged this and left it open. No test pins
  the run-level grade on a check (7) miss: `tests/w3/test_w3s1_certificate.py` asserts only the row (`fail`,
  100.79830444444444) and the pass case at `:270`. Scenario: a reacting run that converges to a negative outlet amount
  is labelled a detected false success, which contradicts the registered text. **I would keep FAILED.** A negative
  amount at a claimed solution shows that the state is invalid, which is what FAILED means; UNVERIFIED would mean the
  check could not be done. The turbine's `bounds_and_domain` rows already set the precedent. Minimal correction: add an
  erratum to 9-5 in the W3 card batch ("a miss is a `fail` in `bounds_and_domain` and grades FAILED, as every check of
  that category") and add one test that grades a forced check (7) miss and asserts FAILED. The other way: put the row in
  a non-failing category, a design-lane change to `verdict.py`.

## Should-fix

- **S1: Q-S2-2's premise is asserted but not checked by a test.** "No dew edge with C_active > 1 in the case" is
  measured only by `scripts/w3/q7_probe.py:203,227` (the scratch probe). `tests/w3/test_seider_vcm.py` never pins
  which βP points exist. The dew-edge extra-slot test at C_active > 1 is covered at unit level (stream 7:
  `test_w3s1_beta_point.py` A1, `test_w3s2_claimed_edge.py`), but nothing fails if a later registration or route change
  puts such an edge in the flowsheet. Minimal correction: one assertion in the case test that the run's βP points are
  exactly beta_11 (β* 1, C_active 1), beta_12 (0, 2), beta_14 (1, 1) and beta_15 (0, 1).
- **S2: code health has no paydown item for `phase/contract.py` (+28.5).** Over main the debt rises 1830.30 ->
  1934.20 (+103.9; measured: `v2_compiled_run.py` +35.0, `contract.py` +28.5, `multiphase.py` +18.1 and a new
  `huge_file` at 2023 NLOC, `material/model.py` +10.9, `phase_check.py` +7.1, the rest +7.3 less −9.0 in
  `structure_v2.py` and `binding.py`). CH07 (`docs/LINE07_STATE.md:55`) restructures five modules. `contract.py` is not
  one of them, and W3_DECISIONS logs no DECISION for its rise. W3-WO3b-2's paydown names `application/v2_start.py`,
  which does not exist (codehealth's doc warning on W3_DECISIONS.md:1905). Correction: add `contract.py` to CH07's
  list, or log a DECISION naming its paydown, and point WO3b-2's paydown at CH07's `v2_compiled_run.py` item. Nothing
  here is structural enough to block the merge (item 6).

## Rulings

1. **Phase logic and Jacobian consistency: sound.**
   - **βP edge.** `_edge_solve` (`material/model.py:1802`) serves only β = β_b, bitwise. Values and rows come from one
     solve. `_incipient_rows` (`:1829`) adds the one-sided β column with `_pooled`'s algebra at n_k = 0 (`FLUID.n` += s
     n ΣW; intensive += s n ΣW (o_inc − o_b)/n_b). That is right for every `PHASE_OUTPUTS` entry, all of them molar.
     The z and P columns carry the incipient through `implicit_rows`.
   - **Pinned components.** With (e), row r makes d_β exactly 0, so the β column never affects a Newton step. It matters
     only to check (8) and to `specification.<S>`'s r/J, where the one-sided column is the right divisor.
     `_pinned_step` and `_pinned_components` (`numerics/newton.py:1053`, `:1080`) implement §22.2 exactly: the unscaled
     J that was just factored, `solve_linear` an LU with no fallback, duplicates summed, stored zeros excluded. The
     refinement step goes through the same loop. S4-a′ keeps every other problem bitwise. PTC or Anderson never pin, so
     an edge reached there refuses typed (`SetChangedError`): a lost attempt, never a false success.
   - **Claimed opening.** `_claimed_incipient` (`phase/flash.py:409`) derives W from the claim. Its root is keyed on β*.
     A wrong stationary point fails `saturation`, a trivial one is refused. Rows match the solver's: bitwise at
     C_active = 1, relative 4.4e-13 at stream 7.
   - **Logged readings.** W3-WO3a-R-3 (Σ n_b, 1 ulp from Σ z): accept. Forcing n_b = z would move FaceFlash numbers for
     nothing. A7's 2.46e-7 is within 1e-6 under Richardson central differences through a re-opened bracket. A wrong
     incipient row shows at about 1e-1 (A8), so the bound discriminates. W3-S2-F1 is an equivalent mutant at stream 12
     (root 2 already separates the phases); no new assertion is needed.
   - **Q-S2-2:** see S1.
2. **Certificate and verifier: sound apart from M1.** HR1-WO's `held_root` and `on_branches` read the method's declared
   branch, not the solver's answer, so the verifier stays independent. The β spec row (`v2_certificate.py:1172`, β* n
   − Σ counted n_p against 3.1e-8 mol/s) and the `saturation` rows fail on the registered ±1e-6 K perturbations. The
   residual catches ±1e-7 K. HR1-Q2: the 21 cross-branch G2 pairs (`phase/multiphase.py:2377`) pair by stored integer.
   The early union is speculative and gated by A1 to A5, so a mis-pairing can lose an early union but cannot be accepted
   wrongly. Note for after the merge: pair on `read_branch`. The separator's dormant ĥ_I start is the label row's own
   root. W4-F3's +0.0 would leave a residual. Keep it as built. W3-WO2c-5's 3.87 W is the probe valve's isenthalpic ĥ
   across a mass-defective reaction, not `std.conversion_reactor`'s (its `rx_energy` is on Ḣ = ṁ ĥ).
3. **New units: sound.**
   - **`std.conversion_reactor`.** Rows `rx_extent`, `mole[c]`, `rx_p` and `rx_energy` match Am. 9 row 4.
   - **`std.component_separator`.** Its 2C + 3 rows and two dormant forms match row 5.
   - **Delegating rows and the token.** The four delegating rows are `limitation` under `flash:PBETA`, asserted both
     ways (W3S3.A4).
   - **Q-S3-2 (default accept), note.** The token is required unconditionally, so the separator's T mode is refused
     at admission on those four methods. That is coarse but conservative.
   - **Q-S3-3.** Now typed (W3-WO6 step 0).
   - **W3-WO3b-1 to -5 and W3-S3-WO-2.** Accepted.
4. **Merges of main: sound.** Read against both diffs: MM5-1 union of imports (`held_root` is main's path when `branch`
   is None); MM5-2 and MM5-3 disjoint hunks, with main's adsorbed guard kept and PBETA/TBETA outside it. The evidence
   that main's numbers did not move: F0 PASS; the PERF pilot's `x_sha256`, checks, outcomes and Newton counters equal
   42/42 and 37/37; only the certificate and structural digests moved, through the compiler hash. MM5-5's
   `provides_moved_by` follows the reconstruction tool's own idiom and asserts each move is load-bearing. MM5-7 adds
   only to `__all__`. Note: it widens `units_v2/binding.py`'s existing lazy import from `application` (CH07).
5. **Verification: sound apart from S1.** VCM (a) uses independent references (mpmath at 50 digits, no
   `openflowsheet` import; `docs/derivations/scripts/w3_vcm_reference.py`). A13 is graded against Table 2.7 within
   §6 (b), with the out-of-tolerance cells predicted before the run. A17 is a real negative control: a second solve,
   graded `failed` on A1 with a 67.2 mol/s miss. A18 is two-way exact replay. Every strict xfail names a finding; none
   hides a pass at the head. The re-pins are each traced: COMPILER_SHA256_PIN's chain to ea1fbb08 and
   `registry_sha256` e7f88dc5 per LINE07-W3-S3-WO-1, then 49f75a6e at MM5-4.
6. **Code health: no blocker.** The rises are function growth and new helpers in modules CH07 restructures; the
   exception is `contract.py` (S2). `multiphase.py`'s new `huge_file` is CH07's first module.

## Notes

- **Performance (PERF-VCM, out of scope).** The solver opens a C_active > 1 edge by a 43-flash bracket in 5.7 to 6.6 s.
  The verifier's completion takes 0.019 s. Together the two edges are most of VCM's 14 s solve.
- **Message catalogue.** `vanishing_slot` is still a stub entry (`complete: false`).

## What this review did not establish

I ran no test and reproduced no number. I did not read `registry/builtin/std.json`, the legacy records and importers,
`units_v2/compile.py` or `manifest.py` (Amendment 9-1 to 9-4 grammar), `v2_instances.py`, `phase/stability.py` or
`trials.py`, the HR and PB panels, or the exhaustiveness of the separator's claim S3. Rounds R1 to D4-1 are covered by
review 1. No human numerical or process-modelling sign-off is implied.

## W3-RV3 addendum

Design lane, `reviewer`, 2026-12-19. Diff `a6155610..4c79b60e -- src tests` on wp/W3 (worktree `.claude/worktrees/w3`,
read only), against DECISIONs W3-RV3-1, -2 and FINDING W3-RV2-F1. Line numbers are at 4c79b60e.

**Verdict: sound. No must-fix.** Two should-fix items, neither blocking the merge (each would cost a CI run on the
pushed head; both can ride with the next W3 commit or go to CH07).

1. **Fail-closed: sound.** The guard (`v2_certificate.py:579-584`) only adds a `fail` row in `residual`, a failing
   category; `grade` returns FAILED before any other word (`verify/verdict.py:261`), so no run can reach VERIFIED,
   RELAXED or UNVERIFIED through it. Its reach is exactly "never opened": a claim is `None` iff the amounts are dormant
   (`v2_certificate.py:413`), and `MaterialModel.evaluate` at dormant inputs raises only for a candidates point with no
   signature (`material/model.py:616`); an opened point returns the dormant evaluation at `:618` before any method
   evaluation, so a real refusal at an opened point cannot be swallowed here. The `except` names
   `StatePointRefusedError`, which `evaluate` never raises: harmless. Run side: `StatePointRefusedError` is not a
   `DomainError` (`material/model.py:211`), so `_own_start` (`v2_compiled_run.py:1463`) leaves the typed refusal as it
   was; `_start` has one caller (`:2122`), so `except _StartFailedError` (`:2129`) cannot catch a later solve error.
2. **0.0 fill: sound.** It reaches no certified number: the certificate is FAILED and `_phase_report` is `None` for a
   non-converged result. It does reach the `solution_state` artifact, the bundle and the certificate's
   `target_state_sha256` as the run's stopped x, deterministically (`states` insertion order, `variable_ids` order), so
   replay identity holds. Note: per slot nothing tells an unreached 0.0 from a computed one, and warm-start admission A1
   takes a `solution_state` of any certificate status (`application/admission.py` ~270), so a later job may seed from
   it; that is the standing `contract.solve`'s EVALUATION_ERROR x0 already has (a guess, never a result). No action.
3. **Paths that succeed today: unchanged.** `_own_start` returns the start's value untouched; `_filled`
   (`v2_compiled_run.py:1435`) is `_start`'s old tail on the same dict, `problem.topology` being the `topology`
   `_start` bound at its head; `solver_values` returns the same `.values` on success. Consistent with the measured F0,
   w3+f6 972p and surface 2565p.
   - **Should-fix S1 (record and pin the public end).** On the job route this failure was already typed at a6155610:
     `_refused_typed`'s `DomainError` branch (`application/revision_run.py:1084`) rendered it as job `unsupported` with
     the full text (no `#` in `reactor_start:S3`, so no point detail). Now the job completes EVALUATION_ERROR, FAILED,
     with a bundle. That is W3-RV3-1's intent (it rejects job `unsupported` under W3-R1-2) and `_STARTS` is new in W3
     (absent on main and v0.6.0), so no released behaviour moves; but the log's "untyped" before holds only at
     `run_v2_compiled`, and the new test calls `run_v2_compiled` directly. Minimal: one public-route assertion in the
     pattern of `tests/test_f8_fr1.py::test_f4_b_a_turbine_point_that_never_opens_writes_its_bundle` (outcome,
     status, bundle written) and one line in `docs/W3_DECISIONS.md` naming the before as job `unsupported`.
   - **Should-fix S2 (code health, DECISION W3-RV3-2).** The +3.5 in `_Verifier.compiled_checks` is not forced: in
     `capture`'s dormant branch (`v2_certificate.py:413`) a solver refusal could be recorded as `claims[point] =
     str(error)`, and the existing `isinstance(claim, str)` branch (`:545`) writes the identical `claim_absent(...)`
     row with no new branch in the loop (on success paths the extra `evaluate` returns at `model.py:618`, before the
     cache). It adds unsupported phase-admissibility and audit rows for those points, on runs already FAILED. Do it
     under CH07, or amend W3-RV3-2's cause line ("must sit in that loop") to say it was a choice.

Not examined: the bodies of `_reactor_start`, `_heater_start`, `_separator_start` and `_TearSeeding`; `contract.solve`'s
first-opening path; the text of W3-R1-2. No test run; CI on 4c79b60e not seen. `reviewed` is not set by this review.
