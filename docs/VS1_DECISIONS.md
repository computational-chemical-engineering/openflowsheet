# VS1 decisions log (ADR 0081; append-only)

Package VS1 (ADR 0081, proposed; derivation `docs/derivations/VS1-certificate-checks.md`; reference
`docs/derivations/scripts/vs1_reference.py --check`). Build-lane entries (measured values of every exit assertion,
`compiler_sha256` moves under ADR 0080 D7.12, seam moves) are appended below by the work orders.

## 2026-12-16 LINE07-VS1-FIX (design lane, specifier): fix round of ADR 0081 and its derivation

Brief `docs/briefs/LINE07-VS1-FIX.md`. Inputs: `docs/reviews/VS1-derivation-check.md`, `docs/derivations/VS1-CHK-codex.md`,
VERIFY-1 (`docs/LINE07_DECISIONS.md`), STAB1 §10 and codex STAB1-CHK item 4, ADR 0064 Amendment 5 (cited, not edited).
Item list and where each landed: ADR 0081 "Fix round (2026-12-16)". No other ADR edited; `docs/F5_DECISIONS.md` not
touched.

**Measured.**
- Solved drum T at F5 cold, wp/RR f7952f53 (`.claude/worktrees/rr`, main's `.venv`, `PYTHONPATH=src:.`; a scratch probe
  importing `tests/x08/test_decanter.py`'s `public_case`, `_converged`, `_drum`; 1 passed in 42.64 s; not committed):
  `335.1677757530086` K, relative −2.98e-17 to `[vs1: drum.T3]` 335.16777575300861. Agrees with codex VS1-CHK item 3
  (335.16777575300864, the same double at 17 digits). The derivation's former 2.35e-7 K (bracket
  [335.16777551776613, 335.16777551794803]) was the parent re-flash's PH bisection bracket. Two sources.
- The parent's `StreamPoint` T at the same run: V and L `335.1677757530086` (the drum's bitwise), H `335.1677757530084`
  (2 ulps below), I `300.00000000000006`. Under D5 they become the claims' T bitwise (E-VS1-1.6; float moves under
  ADR 0080 D4).
- `vs1_reference.py --check` PASS (127 claims; was 83), byte for byte after a write, about 72 s; ruff check and format
  clean. Every earlier value unchanged except `starts` (drum 11 → 12, feed 8 → 9). New keys: `starts_audit`,
  `start_jobs`, `wrong_root`, `wh340`, `audit_scan`, `narrow_basin_double`, `streams.reflash_flip.{first_slot,
  dH_first_W, tau_E_over_dH_first, condensate_bound_*}`, `streams.saturation_edge`,
  `metastable.drum_LL.generator_start_scores`, `metastable.pr_tp_single_liquid.stationary_points`.
- Key reference numbers: δH₁ (one-to-two flip, L1 first) 7.945e-7 W (τ_E/δH₁ 4.42e4); condensate bound 1.094e-6 mol/s
  (35.3 × FLOW_TOLERANCE 3.1e-8); WH-340 witness tm* −0.04327449605093120696925637557983424203146, equal to STAB1's chain
  to 1e-30; WH-340 least grid tm −0.0423593579153 at u = −2.2 (23 grid witnesses); drum and feed least grid tm
  +2.2e-20, +1.5e-24 (no witness); MG LIQUID −0.0654828 at u = 1.8 (47), VAPOR +1.0212 (0); wrong root V 4.0947,
  L1 4.6103, L2 40.385; metastable drum exp(d) start −2.604443 against the stationary −2.605454 (every generator start a
  witness at its first evaluation); narrow-basin double σ = 0.3: 4 grid witnesses (least −0.313127), σ = 0.03: none,
  well −0.339 at both.

**Decisions** (each isolated in this commit's text; reversible by amending ADR 0081 again).
- DECISION VS1-FIX-1: D2 evaluates the point at the claim with no Newton step at x (one state). Alternative: the
  draft's fixed-set solve from the seed plus a drift bound (two states, a new tolerance). Reversible by: restoring the
  draft D2 with a drift row on `state_point`.
- DECISION VS1-FIX-2: an unbound claim fails `state_point.<p>` with `claim_unbound(<cause>)`, seven causes in a fixed
  order, and the point's rows are `unsupported(claim_unbound)`. Alternative: fail every row. Reversible by: a reason
  rename; no corpus result depends on it (a true capture always binds).
- DECISION VS1-FIX-3: a stream whose source point is not verified is `unsupported(stream_point_unsourced(<c>, <p>))`,
  never a pass and never a fall to (c); registered as E-VS1-12.7. Alternative: `fail` (the run is FAILED by the parent
  anyway; `unsupported` says the stream was not judged). Reversible by: one reason and result.
- DECISION VS1-FIX-4: the audit gains `audit.scan.<p>` on binary supports, 961 integer-defined logit points (STAB1 §8's
  base grid without its per-state windows), on every candidate model, least-Gibbs root under `single`. Alternative: no
  scan (the audit would add no generator-independent evidence). Reversible by: dropping one audit id (VS1-Q11, the
  user's preference; default yes, audit only).
- DECISION VS1-FIX-5: z-based starts in the audit only (`audit.stability`); VS1-Q7's default amended. Alternative: in
  default mode too (+3 jobs per point at π ≥ 2). Reversible by: moving three jobs into D4.1.
- DECISION VS1-FIX-6: an audit stream re-flash that differs only by sibling phases at T within the band is
  `unsupported(saturation_ambiguous(<c>))`, recorded, not a STOP. Alternative: `fail` (N3 would then STOP the line on a
  known ill-posedness). Reversible by: one result word.
- DECISION VS1-FIX-7: the verifier's evaluation cap is 60 face evaluations per job, a line-search point counting, so the
  1 500 budget is a hard bound (worst case 1 281). Alternative: iteration caps only (line search unbounded).
  Reversible by: the cap's definition in D4.1.
- DECISION VS1-FIX-8: the verifier's words `tpd_unconverged(<job>)` and `tpd_unanswered(<model>)` for 64-m's
  `trial_search_incomplete` and `trial_search_refused` (STAB1 §10: keep both words, add one for rule 4). Reversible by:
  renaming two reasons.
- DECISION VS1-FIX-9: the stream enthalpy row stays extensive (τ_E), with E-VS1-12.4 pinning the consequence.
  Alternative: a specific row (stricter than the energy-balance rows, ill-conditioned as ṁ → 0).
- DECISION VS1-FIX-10: E-VS1-6.5, 6.8 and 10.5 judge status on a test-only one-point v2 case on F5's method (feed
  (0.1, 99.9) mol/s W/H into one TP point at 338 or 340 K), built in WO-VS1-2; WO-VS1-1 asserts the rows alone.

**Not applied:** nothing of the brief. **Open for the user:** VS1-Q1, Q7 (default amended), Q11 (new); facts for the
build lane: Q2, Q3, Q4, Q6, Q8 (narrowed), Q9, Q12 (new); Q5 wording only; Q10 settled. Defaults in the derivation §10.

## 2026-12-16 LINE07-VS1-WO1 (build lane, opus-engineer): WO-VS1-1, the verifier's search

Brief `docs/briefs/LINE07-VS1-WO1.md`; worktree `.claude/worktrees/vs1`, branch `wp/VS1` from e94c384f. Code:
`src/openflowsheet/verify/tpd_search.py` (new; imports nothing of `openflowsheet.phase`),
`src/openflowsheet/verify/phase_check.py` (C > 1 `stability` row on the search; D4.2 in the C > 1 `signature` row);
tests `tests/f5/test_vs1_tpd_search.py` (17). Runs: main's `.venv`, `PYTHONPATH=src`, BLAS/OMP threads 1.

**Measured (verifier level; each against its band).**
- Drum claim `[vs1: drum]` (T3, PH, L1/V/L2 = FLUID/FLUID.2/FLUID.3): 12 jobs in `[vs1: start_jobs]` order without
  the z jobs, 0 merges, 12 minimisations (the minimiser wrapped), 80 face evaluations; every end `trivial`; the six
  rows pass, `stability` `local` with the limitation text, value `None` (no `stationary` end).
- E-VS1-6.2: −23.49021250117967 (reference −23.49021250117976; band 1e-3 rel), witness `near_pure[W]`, w_W 1.0
  (> 0.99); amounts, balance pass; equilibrium not applicable.
- E-VS1-6.3: −0.06773829364985079 (ref −0.06773829364985057), witness `wilson_vapour[LIQUID]` on LIQUID, w_A
  0.8639109569738121 (ref 0.86391096); no VAPOR witness record; VAPOR stationary tm* 0.6398417536272577 (ref 0.63984).
- E-VS1-6.4: PR TP flash at 300 K (FLUID + FLUID.2) passes (value `None`); MG TP flash (LIQUID + LIQUID.2) passes,
  value 0.657741173615502.
- E-VS1-6.5 (row only): −0.04327449605093159 (ref −0.04327449605093121), `ideal_vapour`, w_W 0.10070038264558627
  (ref 0.10070038); `ideal_vapour` dropped (seam `drop`): pass, value 0.5628275440033023 (v1 tm_min 0.5628275440033026).
- E-VS1-6.6 (`_Double`s of STAB1.A18 (b)): trivial, refused (near_pure[A], W (1, 1e-10), root 0), superseded, capped
  (ideal_vapour, W0, root 1; capped by the seam `limits` (0, 1, 60)): each `fail`, evaluation 0, `terminal` false,
  score −0.01 to 1e-14.
- E-VS1-6.7 (narrow-basin double): σ 0.3 and 0.03 pass `local` (every end trivial; Wilson skipped and recorded).
  Scan σ 0.3: fail, 4 grid witnesses, least −0.31312740289331376 at u 5.0 (ref −0.3131274028933137); σ 0.03: pass,
  0 witnesses, least 0.0.
- E-VS1-6.8 (row only; seam `limits` (5, 30, 1) on `ideal_vapour`): WH-338 `capped` after 1 evaluation, start tm*
  0.014486322101215476 (ref 0.0144863221012148), row `unsupported`, reason `tpd_unconverged(ideal_vapour): FLUID
  capped, gradient 0.03866157312384635 after 1 evaluations`, the rows graded UNVERIFIED. WH-340: `fail`, value
  −0.04247670478309051 against the start's −0.04247670478308973 (7.8e-16 ≤ 1e-10), the rows graded FAILED.
- E-VS1-8.1: f 3e-12 all rows pass, equilibrium 1.2387202374952722e-11 (ref 1.2384162857430694e-11, 2.5e-4 rel);
  f 3e-13 `signature` fails `claim_not_canonical(below_tau_beta)`, the others pass, equilibrium 1.241673430740775e-12
  (ref 1.2384162857326827e-12; 3.3e-15 absolute, the 53-bit floor `[vs1: drum.floor_53bit]` 6.2e-15). Band used 1e-2
  rel (the ADR says "about").
- E-VS1-8.2: L1 split: `signature` `claim_not_canonical(duplicate)`; equilibrium, balance, spec pass (spec target the
  face's Σ n h at the unsplit claim, tolerance τ_E).
- E-VS1-9.4: AST check, no `openflowsheet.phase` import. E-VS1-10.8: LIQUID least −0.06548279471780455 at u 1.8,
  47 witnesses (ref −0.06548279471780467, 47); VAPOR 0, least 1.021248474322583 (ref 1.0212484743225823).
- `vs1_reference.py --check` PASS (127 claims). F0 `--check` PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61,
  M6 85/85, M7 52/52, M8 105/105, M9 42/42. ruff check, ruff format, mypy clean on the touched files (mypy reports one
  pre-existing error in the imported `tests/f5/test_stab1_coverage.py:529`, `_SEAMS`, not touched).

**Decisions** (each a parameter or a few lines in `verify/tpd_search.py` / `phase_check.py`; reversible there).
- DECISION VS1-WO1-1: the minimiser's stages are 5 substitutions (ADR 0064 D2's, "the minimiser unchanged" of
  Amendment 5) and at most 30 Newton steps, inside D4.1's "at most 30 + 30" and its 60-evaluation cap, so a job the
  solver also runs follows the solver's trajectory until a cap. Alternative: up to 30 substitutions. Reversible by:
  `SUBSTITUTIONS`.
- DECISION VS1-WO1-2: D4.2 is applied in the C > 1 path only (E-VS1-8's); the C = 1 `signature` row is unchanged
  (a C = 1 two-slot point at quality 0 or 1 could hold a slot below τ_β; not measured). Alternative: the same three
  causes at C = 1 (duplicate by model and root). Reversible by: calling `_not_canonical` in `phase_check`'s C = 1 path.
- DECISION VS1-WO1-3: a fluid model whose declared support (Q4.R8) meets the point's in one component takes the
  scalar test as one job `pure_phase[<k>]` (no triviality, as the solver's `scalar_component` path), not the
  generators; found on pr-c1's LIQUID (NH3 only, `tests/f5/test_delegated_verifier.py`). Alternative: generators on
  that model (W outside its support). Reversible by: `_narrow`.
- DECISION VS1-WO1-4: a claimed amount below 0.0 (which `amounts` fails) starts its `as_is` and Wilson jobs at 0.0 in
  that component; tm* takes a zero W_i as its limit 0 (as `recheck_witness` does). Alternative: refuse the row.
  Reversible by: one `np.maximum`.
- DECISION VS1-WO1-5: the row's witness record goes into the reason text (`witness <job> on <model> (tm* = ...):
  evaluation <i>, W <W>, root <r>, terminal <bool>`); `CheckResult` has no structured slot for it. Alternative: a new
  field (schema change). Reversible by: the reason string.
- DECISION VS1-WO1-6: seams are keyword arguments of `tpd_search` (`drop`, `limits`, `bases`); a row-level seam is a
  monkeypatch of `phase_check.tpd_search` in the test. Alternative: a module-level seam in production code.
- `tests/f5` (serial, 27 min 17 s): 547 passed, 1 skipped, 13 xfailed, 2 failed: `test_native_method_flashes_bitwise_as_before`
  and `test_q5_a4_pr_lle_state`, both pins already moved on the branch by STAB1-WO1 (brief, "Facts established"; solver
  code, not touched here). No pin moved by this order; nothing re-pinned. `tests/f5/test_phase_check*.py`,
  `test_stability_cgt1.py` (but the STAB1 pin above), `test_delegated_verifier.py`, `test_within_tau_beta.py` pass.

**Open for the design lane** (defaults in force).
- VS1-WO1-Q1: the solver's `stable` with reason `within_tau_beta` (a witness below τ_β, LINE07-X08 round 3 ruling 2)
  meets a verifier search that can retain that witness and fail the row. D4.1 does not say. F0 M5 is unchanged
  (61/61), so no corpus point hits it today. Default: none (the row fails); alternative: the verifier stages the
  witness's slot and applies τ_β as the solver does.
- VS1-WO1-Q2: pure-solid candidates at C > 1 are not searched by the verifier (D4.1 reads "candidate fluid model";
  the solver runs the scalar test on them). Default: as D4.1 says; alternative: a `pure_phase` job per solid model,
  as DECISION VS1-WO1-3 does for narrow-support fluid models.

## 2026-12-16 LINE07-VS1-WO2 (build lane, opus-engineer): WO-VS1-2, certify checks the claim

Brief `docs/briefs/LINE07-VS1-WO2.md`. Commits 84eaf1f1 (material/model.py `open_claimed`, phase `claimed_face`,
`claimed_flash`), dd6a8a9e (verify/v2_certificate.py), then the tests and this entry. Tests
`tests/f5/test_vs1_certify_claim.py`; E-VS1-2.1 and the re-targeted seam in `tests/f6/test_fb04_verified.py`.

**Measured** (F5 = `tests/f6/test_std_decanter.py`'s case through `run_v2_compiled`, in process; host 16 cores,
load 0.9 to 1.4, thread pins 1; parent = bad82fdd in a detached worktree, same probe):

| Assertion | Parent | WO-VS1-2 | Band / note |
| --- | --- | --- | --- |
| E-VS1-1.1 F5 status, (id, result) | VERIFIED, 42 checks | VERIFIED, 42 equal; every check value bitwise equal too | exact |
| E-VS1-1.2 at the points: `_bracketed`, `_spec_bracket`, `_tp`, `native_flash`, `solve_set` | 2, 0, 14, 4, 0 | 0, 0, 0, 0, 0 | exact 0 (streams apart: 4, 0, 73, 4, 0, WO-VS1-3) |
| E-VS1-1.4 PR `CubicPR.evaluate` calls under `certify` | 6 741 (points 1 172) | 5 743 (points 174) | points ≤ 1 500; total waits for D5 |
| `certify` wall, median of 3 | 13.80 s (points 2.36 s) | 11.54 s (points 0.33 s) | streams 11.2 s both sides |
| F5 cold total (solve + certify, N = 1) | 15.17 s | 12.70 s | in-process route |
| E-VS1-1.7 drum stability | pass `local` | pass, reason = `LOCAL_LIMITATION` byte-identical | |
| E-VS1-1.9 drum claim T | | 335.16777575300864, +7.9e-17 relative to T₃ | ≤ 1e-12 |
| E-VS1-2.1 FB-04 status, (id, result) | VERIFIED, 39 | VERIFIED, 39 equal | exact |
| E-VS1-4 δ = +1e-4: equilibrium, spec | | −2.2080912e-5 (ref 2.2080912e-5), −1.3661804 W | ±1 % (magnitudes) |
| E-VS1-4 δ = −1e-4: equilibrium, spec | | 2.2080926e-5 (ref 2.2080926e-5), +1.3661804 W | ±1 %; balance, amounts bitwise as unperturbed |
| E-VS1-5 wrong lever: spec; balance | | −3.5130540 W; 1.4e-14 | ±1 % of 3.513054; FAILED |
| E-VS1-11.3 V on liquid root; L1 on vapour root | | 4.094732558127958; 4.610340729652806 | ±1 % of 4.094733, 4.610341 |
| E-VS1-11.5 assembly seam (spec half) | | CONVERGED, spec −3.5130540 W, FAILED | ±1 % of 3.513054 |
| `recomposed_floats` F5; FB-04 | 5; 11 | 480; 48 | D3 counts the phase models' floats (re-pin, ADR 0080 D4) |
| E-VS1-6.1 (a) LL drum (T within 1e-5 K of T_m) | | stability −2.6054536879508925, witness `as_is[FLUID]` w_W 0.30499059; equilibrium, balance, amounts, spec pass; FAILED | 1e-3 rel of −2.605454; w_W ±1e-3 |
| E-VS1-6.1 (b) generator jobs alone; (c) as-is alone | | −2.6054536879508925; −2.6054536879508925 (both fail) | (b) in [−2.6081, −2.6018] |
| E-VS1-6.5 status (one-point case, 340 K, single L1 claimed) | | fail −0.04327449605093148, w_W 0.100700383; FAILED | 1e-3 rel of −0.0432744961 |
| E-VS1-6.8 status: 338 K capped; 340 K capped | | `unsupported(tpd_unconverged(ideal_vapour) …)`, UNVERIFIED (no failed row); fail −0.0424767047830904, FAILED | 340 K: 1e-10 of −0.0424767048 |
| E-VS1-9.1 fresh caches at entry | | `_cache`, `_native`, `_faces`, `_solved` empty on every fresh composition | |
| E-VS1-9.2 solver exact cache poisoned after capture | | every check but `state_point.*` keeps (id, result, value bits) | exact |
| E-VS1-9.3 one ulp of ln φ on the solver face | | F5 `state_point.decanter#drum` fail 1.0; FB-04 `state_point.turbine#isen` fail; one ulp on the point evaluation: VERIFIED, (id, result) unchanged | ≥ 1 |
| E-VS1-11.1 (a) to (h) | | each `claim_unbound(<cause>)` as listed, six rows `unsupported(claim_unbound)`, FAILED | exact |
| E-VS1-11.2 WH-340 claim T 338 K | | `claim_unbound(T)`, stability `unsupported(claim_unbound)`, no search run | exact |
| E-VS1-11.4 one state | | 0 fixed-set solves; each claimed slot `evaluate_root` on a fresh face at the claim's (model, T, n, root); 1 fresh face evaluation per point | |

**Blocked here (later orders):** E-VS1-11.5's routing-swap half (`stream_point_inconsistent`, D5: WO-VS1-3); E-VS1-1.2
for the streams (the re-flash stays until WO-VS1-3); E-VS1-1.4's total ≤ 1 500 (5 743 today, 5 569 of them the
stream re-flash). E-VS1-1.8's "under 1 s" is met at the points (0.33 s), not with the streams.

**Provenance (ADR 0080 D7.12).** `compiler_sha256` 8f832b04acc7c9eaaa0412e47cc0f0ff987ea88cce8a5de9f4abba453e3e037b
(bad82fdd) → b0d3d4ed8bedad3a3e234cbb5c4995f91f05324d65adac7b8b0839404067be6f (84eaf1f1; edited
`material/model.py`, `phase/flash.py`, `phase/multiphase.py`, all in `COMPILER_MODULES`); every v2 `model_version`
moves with it. Pin `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` not re-taken (the branch's one
re-take does).

**Seams moved** (the mechanism they hooked is gone; recorded, not re-pinned): `tests/f6/test_fb04_verified.py`'s
`_OneUlp` to the solver face (E-VS1-9.3), its old form kept as the twin test; `tests/f6/test_std_feed.py`'s
`test_f6s_a1_two_phase_feed_phase_check[swap, drop]` shifted the `verify:` point's amounts, now the captured claim's
(same rows fail: swap equilibrium 0.04275, drop balance −0.001 and equilibrium); `tests/f6/test_std_machines.py`'s
`test_f6s_a11_the_counter_counts_a_flowing_inlet` asserted the `verify:` points were evaluated, now that none is.
**Pins moved, not re-pinned:** `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` (provenance above);
`tests/f6/test_fb04_verified.py::test_fb04_is_verified_with_every_d_s6_check_passing`'s `recomposed_floats == 11`
(now 48, D3; ADR 0080 D4 float move).

`tests/f5/test_delegated_verifier.py`'s heater tests spied the `verify:` points' requests (ruling LINE07-F5-WO2b4-F2),
now asserted empty; pr-c1's rows still all evaluated. `tests/f5/test_exact_reuse.py::
test_poison_the_solver_store_check_2_fails_and_the_verifier_starts_empty`: the one-ulp T poison of the solver's feed
face is now captured as the claim and refused by the binding: `state_point.feed#feed` still `fail` (id, result
unchanged), reason `claim_unbound(T)`, value `None` where the test asserts > 0 (E-VS1-9.3's seam class; not re-pinned).

**Suites** (serial, thread pins 1): `tests/f6` 529 passed, 5 failed: the compiler pin, FB-04's `recomposed_floats`,
and the three moved seams above (re-run green after the move). Surface (`tests/test_t07_*`, `tests/test_t08_w2_*`,
`tests/test_m07a_surface_chain.py`, `tests/f5`, `tests/x08`; 54 min 41 s): 3 212 passed, 7 failed: the four pins
already moved on the branch (`test_native_method_flashes_bitwise_as_before`, `test_q5_a4_pr_lle_state`, two Q4.A8 in
`test_fluid_labels.py`), the two delegated-verifier seams (re-run green after the move) and the poison test above.
F0 `--check` PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42 (no M2
corpus run moved). `vs1_reference.py --check` PASS (127 claims). ruff, ruff format, mypy (513 files) clean.

**Decisions** (each reversible in its own place):
- DECISION VS1-WO2-1: the claim's slot models come from a new `PointEvaluation.phase_models` channel (a face slot's
  model; a faceless point's family), P from x's inputs; a face slot's root is captured also under `split` (the root
  test runs under `single` only, as D1.1 says), a faceless slot's root is `None`. Alternative: read the solver's face
  slots directly. Reversible by: the channel.
- DECISION VS1-WO2-2: a faceless point (FB-04's C = 1 composed method) opens at the claim's signature with no flash;
  its evaluation stays the method's at that signature (T from x's h or s by `point_solve`; C = 1 π = 2 by
  `solve_fixed_set`), so D2's "no Newton step at x" holds on faces only; check (5) judges the claim's floats; D3
  compares `evaluate_phase` (h, s, lnphi over the support, with T, P, n derivatives) at each claimed phase.
  Alternative: a C = 1 evaluation at the claim's T (new `_evaluate` path). For the design lane: VS1-WO2-Q1.
- DECISION VS1-WO2-3: the claim-override seam is `certify(..., claim_override=)`: a callable on the captured claims,
  run after the capture and before any check (it also carries E-VS1-9.2's poison). Alternative: a module hook.
- DECISION VS1-WO2-4: E-VS1-11.5's seam: the drum point has no mixture enthalpy output (outputs T, `FLUID.h`,
  `FLUID.n`), so the seam offsets the solver's PH target assembly (`native_target`) by 100 τ_E during the solve only.
- DECISION VS1-WO2-5: D3 compares every field of `face.evaluate` at every root (`present` as 1.0/0.0) at
  x_j = n_j / Σ n_j; a refusal on one side counts 1. Cause 7 (`label`) is tested inside `open_claimed` (Q4.R3's
  `_closure` ordering needs the face's v), cause 6 evaluates the fresh face: "before any fresh evaluation" read as
  before any point evaluation.
- DECISION VS1-WO2-6: a routed point without a bound claim gets the routing reason `fresh routing refused: <p>:
  claim_unbound` (or `claim_absent`) with no `discover`; a point whose fresh evaluation is refused keeps today's
  `discover`. The six check (5) rows are each `unsupported(<reason>)`. The one-substream guard of the `verify:`
  points (`_substream`) goes with them.
- DECISION VS1-WO2-7: E-VS1-4, 5 and 11.5 compare |value| with the reference: the rows are signed (spec: target − Σ n h;
  equilibrium: the signed worst difference), the reference states magnitudes. E-VS1-6.1, 6.5 and 6.8 replace the
  claimed point's `phase_report` entry labels with the claim's (a claim comes with its report).

**Open for the design lane.** VS1-WO2-Q1: D2 on faceless points (DECISION VS1-WO2-2). Default: as built; no corpus
(id, result) moved.

## 2026-12-16 LINE07-VS1-WO3 (build lane, opus-engineer): WO-VS1-3, stream points from their claim source

Brief `docs/briefs/LINE07-VS1-WO3.md`. Commits 1348f11f (`verify/stream_point.py`, `verify/v2_certificate.py`: D5's
sources, parent rule, rows, `stream_sources`; the re-flash kept for (c)), f12940e8 (tests `tests/f5/test_vs1_streams.py`
and three seams), then this entry. No `material/` or `phase/` file is edited: `compiler_sha256` does not move.

**Measured** (F5 as WO-VS1-2's probe, in process, thread pins 1, host 16 cores):

| Assertion | WO-VS1-2 (aa89eb5b) | WO-VS1-3 | Band / note |
| --- | --- | --- | --- |
| E-VS1-1.1 F5 status, (id, result) | VERIFIED, 42 | VERIFIED, 42 equal to the parent | exact |
| E-VS1-1.4 PR `CubicPR.evaluate` under `certify` | 5 743 (streams 5 569) | 174 | ≤ 1 500 (parent bad82fdd: 6 741) |
| E-VS1-1.2 (streams) re-flash points opened under `certify` | 4 | 0 | WO-VS1-4 counts the wrapped functions |
| `certify` wall, median of 3 | 11.54 s | 0.3344 s (0.3409, 0.3335, 0.3344; load 0.48) | cost model: under 1 s |
| F5 cold, solve + certify, N = 1 | 12.70 s | 1.58 s (load 0.48) | in-process route |
| E-VS1-1.5 `stream_sources` | | I point; V, L, H routed; none rediscovered | exact |
| E-VS1-1.6 outlet T; rendering | H 2 ulps below the drum T; I 300.00000000000006 | V, L, H T bitwise the drum claim's 335.16777575300864; each ('FLUID',) as the parent; I 300.0 = the feed claim's, ('FLUID', 'FLUID.2') | registered float move (ADR 0080 D4) |
| E-VS1-3.1 least non-trivial tm* (V, L, H) | | −1.1e-16, +1.1e-15, −1.59e-14; each `pass` | ≥ −1e-12 |
| E-VS1-3.2 sibling ends | | V: near_pure[W], near_pure[H]; L: near_pure[W], ideal_vapour; H: near_pure[H], ideal_vapour | ≥ 1 |
| E-VS1-3.3 as-is at the drum claim | | as_is[FLUID], [FLUID.2], [FLUID.3] trivial | exact |
| E-VS1-7.1 x[V~h] + 2.4059125 J/kg | pass (re-flash) | fail `stream_point_inconsistent(V, h)`, 3.513054025519523 W; `dec_h_vapor` fail; FAILED | [3.477923, 3.548185] |
| E-VS1-7.2 + 0.00024059 J/kg | | pass, 3.513054e-4 W | |
| E-VS1-7.3 the parent's (c) re-flash at 7.1's state | | pass, T 335.1692203894051 ('FLUID',) | registered change, old pass → new fail |
| E-VS1-7.4 E-F6-22 (x[S2~h] = 5e7) | refused | `stream_point_refused(S2)`; S2 source `rediscovered` (the turbine has no outlet point on S2's amounts) | unchanged |
| E-VS1-12.1 L, H swapped | | each fail `stream_point_inconsistent(<c>, n)` (∓43.863432); FAILED | |
| E-VS1-12.2 drum without L2 | | balance fail −36.053216; H `unsupported(stream_point_unsourced(H, decanter#drum))`; FAILED | |
| E-VS1-12.3 E-VS1-6.1 (a)'s claim | | V, L, H each `unsupported(stream_point_unsourced(<c>, decanter#drum))`; FAILED | none passes |
| E-VS1-12.4 λ = 1e-9, Δĥ = 0.5 τ_E/(λ ṁ_V) | | pass, 0.017565270127597708 W (0.5 τ_E = 0.0175652701); λ = 1: fail (h) | |
| E-VS1-12.5 x[L~P] + 1000 Pa | | L rediscovered, `dec_p_light` fail 1000.0, FAILED | the ADR's x[V~P]: DECISION VS1-WO3-4 |
| E-VS1-12.6 port {L1, L2} | | pass 0.0, rendering ('FLUID', 'FLUID.2'); without L2's amounts fail (n) −36.053216 | |

**Decisions** (each reversible in its own place):
- DECISION VS1-WO3-1: the parent rule reads a `not_applicable` `phase_admissibility` row (a TP point's `spec`, a
  one-phase `equilibrium`) as not failing the parent; any other result than `pass` does. Alternative: D5's literal
  "every row `pass`", which makes every TP feed unsourced (F5's I `unsupported`, F5 UNVERIFIED), against E-VS1-1.1 and
  1.5. Reversible by: one line in `_Verifier.sourced`.
- DECISION VS1-WO3-2: the producer side is the unit whose `outlets` hold the connection (`UnitTerms`), its points those
  named `<instance>#…`; (a) is tried before (b), the first matching point in the evidence's order. "Method is the
  connection's" holds by construction in the v2 slice (`run_v2_compiled` puts every connection and point on the
  run's one substream) and is not tested apart. Alternative: carry each point's substream in `V2Evidence`.
  Reversible by: that field and one comparison.
- DECISION VS1-WO3-3: a verified parent whose routing is undetermined (R3's reason set) or whose evaluation has no
  per-slot enthalpy is `stream_point_unsourced` (never (c)); a source point with no claim (`claim_absent`) is
  `stream_point_refused` (D5's results). Alternative: fall to (c). Reversible by: `sourced`'s `verified`.
- DECISION VS1-WO3-4: E-VS1-12.5 as written (x[`V~P`] + 1000 Pa: V `rediscovered`) does not hold at F5: `V~P` is the
  drum point's own P input (`evidence.points`), so the mutation moves the source's P with it. Measured: V routed
  (fails `stream_point_inconsistent(V, n)`, 0.1105622: the claim re-solved at the new P), L and H rediscovered,
  `dec_p_vapor` fail 1000.0, FAILED. The assertion's intent (a P mismatch falls visibly to (c), the routed pressure
  residual fails, FAILED) is tested on x[`L~P`] + 1000 Pa; both cases are in the test. For the design lane: VS1-WO3-Q1.
- DECISION VS1-WO3-5: τ_E of a producer that is not a balanced unit (a feed: no inlets) is ADR 0063 D6's over its
  duties, works and every stream's ṁ, inlets first: `unit_tolerance`'s formula, bitwise the same on balanced units.
  Alternative: `unsupported` for every feed's stream. Reversible by: `_Verifier.producer_tolerance`.
- DECISION VS1-WO3-6: one check per connection (D8: no id added); its value is the deciding row's: the amounts row's
  signed worst n_c − Σ_j n_j,c on its failure, else the enthalpy row's signed ṁĥ − Σ_j n_j h_j (also on a pass), with
  that row's tolerance. T outside the method's domain fails `stream_point_refused(<c>)` (D5 names no reason; the
  module's "a refused derived state is outside the method's domain"); no τ_E is `unsupported("stream_point: no energy
  tolerance given …")`. The derived `StreamPoint` is emitted on a pass only, as the re-flash's was.
- DECISION VS1-WO3-7: `stream_sources` lists the flowing connections (a dormant one has no derived state) in the
  evidence's order; the kind stays `point` or `routed` when the parent is unverified or has no claim.
- DECISION VS1-WO3-8: a port's rendering is Q4.R3's on the subset without a face evaluation: `phase/order.py`'s
  `order` sorts per slot within each chain, so a subset keeps the source's order; labels are renumbered per chain and
  the chains put in D6's order. Alternative: `multiphase.claimed_face` on the subset (two face evaluations per slot).

**Registered classes, listed (E-VS1-2.2, 12.7; logged by a scratch plugin on `_Verifier.point_checks` over the suites
below).** E-VS1-12.7 (`stream_point_unsourced`), 40 certificates, all on mutated or test-only claims:
`tests/f5/test_vs1_certify_claim.py` (E-VS1-4 ±1e-4, 5, 6.1, 6.5, 6.8, 9.3, 11.1 ×8, 11.2, 11.3 ×2, 11.5),
`tests/f5/test_boundary_diagnostics.py` (`test_f_b1_…` and 13 `test_the_four_classes_…` carriers),
`tests/f5/test_exact_reuse.py::test_poison_…`, `tests/f6/test_std_feed.py` (`…negative_control…`, `…phase_check[drop,
swap]`), `tests/f6/test_v2_certificate_routing.py::test_r3_a_phase_the_fresh_signature_lacks…`, and this order's 12.2,
12.3. Only E-VS1-9.3's test asserted the rows; it now admits this class. E-VS1-7.3 (`inconsistent(<c>, h)`): only
this order's 7.1.

**STOP for the design lane (VS1-WO3-Q2): an unregistered class.** `tests/f6/test_v2_certificate_routing.py`
`test_cr3_exchanged_outlets…`, `test_cr4_n9_consistent_forgery…`, `test_cr5_n10_verifier_without_the_vapour_family…`
(each [B75], [FLS-1]) fail: the failing-id set gains `stream_point.V` and `stream_point.L`, each pass → fail
`stream_point_inconsistent(<c>, n)` (statuses already FAILED, every other id unchanged). This is E-VS1-12.1's behaviour
(swapped ports fail the amounts row), which D5 requires, but Migration impact registers only E-VS1-7.3's and 12.7's
classes, so by E-VS1-2.2 it is a STOP, not re-pinned. Proposed: register "(c) a routed connection whose amounts are
not its port's fails `stream_point_inconsistent(<c>, n)`" (E-VS1-12.1's class) and re-take the six sets.

**Seams moved** (recorded, not re-pinned): `tests/f6/test_x08_r7_saturated_point.py`'s spy takes the sources and passes
them through, and `_o1` registers the check's own point (O1, O2 are routed, so the verifier opens none); `TABLE`
unchanged and green (E-VS1-2.3). `tests/f5/test_vs1_certify_claim.py::test_e_vs1_9_3…` admits E-VS1-12.7's class.

**(c) elsewhere.** Many other flowsheets keep the re-flash (`rediscovered`): every std.heater, valve, machine, mixer,
splitter outlet and inlet in `tests/f6`, FB-04's S2, coverage O1/O2. Their producer points do not carry the
connection's amount variables (or P differs), so D5 (c) applies as written; E-VS1-1.4's saving is F5's.

**Suites** (thread pins 1, four in parallel, host load about 4): `tests/f6` 526 passed, 8 failed
(16 min 52 s): the compiler pin and FB-04's `recomposed_floats` (moved by WO-VS1-2) and the six above. `tests/f5` +
`tests/x08` 683 passed, 5 failed (23 min 11 s): the five already moved by WO-VS1-2 (`test_native_method_flashes_…`,
`test_q5_a4_pr_lle_state`, two Q4.A8, `test_poison_…`). `tests/test_t07_*` 2 351 passed (23 min 40 s);
`tests/test_t08_w2_*` + `tests/test_m07a_surface_chain.py` 194 passed. E-VS1-2.4: x08 A22, A23 pass. F0 `--check`
PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42.
`vs1_reference.py --check` PASS (127 claims). ruff, ruff format, mypy (513 files) clean.

**Open for the design lane.** VS1-WO3-Q1: E-VS1-12.5's mutation (DECISION VS1-WO3-4); default: test both, as built.
VS1-WO3-Q2: the STOP above; default: register E-VS1-12.1's class and re-take the six sets.

## 2026-12-16 LINE07-VS1-WO4 (build lane, opus-engineer): WO-VS1-4, the audit (D6)

Brief `docs/briefs/LINE07-VS1-WO4.md` (WO-VS1-4 without its manifest and harvest rows). Commits 34b7a767 (`verify/audit.py`
new: slot matching, `audit.rediscovery`, `audit.stream_point` and the saturation class; `verify/phase_check.py`
`audit_checks`: `audit.stability` with the z base, `audit.scan`; `verify/stream_point.py` `reflash` extracted;
`verify/v2_certificate.py` `certify(..., audit=True, rediscovered_override=...)`), 8f84df08 (tests
`tests/f5/test_vs1_audit.py`, `tests/f6/test_fb04_verified.py::test_e_vs1_10_2_fb04_audit`, the 10.8 row in
`tests/f5/test_vs1_tpd_search.py`; `scripts/vs1_counts.py`, the count harness and timing report;
`scripts/vs1_audit_preflight.py`), 32252126 and e47793ce (RC preflight entry, `release-procedure.md` §6.11; mypy), then
this entry. Default mode's code path is unchanged: the `stability` row's judgement (`_searched`) and the re-flash
(`reflash`) are extractions, and every default (id, result) is equal (E-VS1-10.3, the suites below).

**Measured** (F5 cold in process, thread pins 1, host 16 cores, load 0.8 unless stated):

| Assertion | Measured | Band / note |
| --- | --- | --- |
| E-VS1-1.2 (streams) over the whole of `certify` | `_bracketed`, `_spec_bracket`, `_tp`, `native_flash`, `solve_set`: 0, 0, 0, 0, 0 | exact 0 |
| E-VS1-1.3 jobs from the searches' job logs | drum 12, feed 9, each in `[vs1: start_jobs]` order without z; 0 merges; 21 minimisations | exact |
| E-VS1-1.4 PR `CubicPR.evaluate` under `certify` | 174 (WO-VS1-3 174; parent bad82fdd 6 741) | ≤ 1 500 |
| E-VS1-1.8 `certify` wall, median of 3 (`vs1_counts.py`) | 0.3359 s (0.3321, 0.3359, 0.3371; load 0.83) | WO-VS1-3 0.3344 s; under 1 s |
| E-VS1-10.1 F5 audit | VERIFIED; 10 audit rows pass; T relative: rediscovery drum 0.0, feed 0.0; stream I 1.89e-16, V 0.0, L 0.0, H 1.70e-16 | each ≤ 1e-9 |
| E-VS1-10.1 `audit.stability` jobs | drum 15, feed 12, `[vs1: start_jobs]` order with z | `[vs1: starts_audit]` 15, 12 |
| E-VS1-10.1 `audit.scan` least grid tm | drum −7.26e-16 at u 37.5, feed −2.49e-15 at u 37.0; 0 witnesses (reference +2.2e-20 at 40.5, +1.5e-24 at 49.5) | ≥ −τ_tm (1e-8); rounding level, so the u differs |
| E-VS1-10.2 FB-04 audit | VERIFIED; 3 rediscovery rows pass (T relative 0.0), `audit.stream_point.S1` pass (3.6e-16; S2 is source (c), no audit row); stability `not_applicable(C = 1)`, scan `not_applicable(scan_support_not_binary)` | |
| E-VS1-10.3 | 42 default (id, result) equal and first, 10 audit ids after; status VERIFIED both | exact |
| E-VS1-10.4 counters under the audit | `native_flash` 6, `_tp` 80, `_bracketed` 5; PR evaluate 6 441; 48 minimisations | > 0 |
| E-VS1-10.5 WH-340, `ideal_vapour` dropped (seam) | default `stability` pass 0.5628275440033026; `audit.stability` pass; `audit.scan` fail −0.04235935791533147 at u −2.2, 23 grid witnesses; FAILED. Rediscovery (reported): fail, the flash finds FLUID + FLUID.2 against the single-L1 claim | ref −0.04235935792 (1e-6 rel), u −2.2, 23 |
| E-VS1-10.6 | T × (1 + 1e-8): fail (9.9999999e-9); T × (1 + 1e-10): pass; labels permuted: pass | |
| E-VS1-10.7 x[`V~h`] − 2.2952803e-5 J/kg (ambiguous) | default pass (Ḣ −3.35e-5 W); audit **pass**, T −4.11e-11 relative, one slot | expected `unsupported(saturation_ambiguous(V))`: VS1-WO4-Q1 |
| E-VS1-10.7 − 5.4414253e-8 J/kg (clean) | default pass; audit pass, T −9.75e-14 relative | pass |
| E-VS1-10.7 + 2.2952803e-5 J/kg (superheat) | default pass; audit pass, T +4.11e-11 relative (ref 4.1e-11) | pass |
| The saturation class, constructed at the drum claim | V + L1, L2 at 1e-9 of their amounts: `unsupported(saturation_ambiguous(V))`; an extra slot 10 τ_comp off its sibling: fail; T + 1e-8 rel: fail | |
| E-VS1-10.8 through `audit.scan` (MG-300) | fail −0.06548279471780455 at u 1.8 on LIQUID, 47 grid witnesses | ref −0.06548279 (1e-6 rel), 47 |
| `audit=True` wall on F5 | 13.06 s (`vs1_counts.py`) | audit only |

**Decisions** (each reversible in its place):
- DECISION VS1-WO4-1: at C = 1 `audit.stability` is `not_applicable("C = 1")` (E-VS1-10.2 asks for `not_applicable`; D6
  names no reason). Alternative: the row absent. Reversible by: `phase_check.audit_checks`.
- DECISION VS1-WO4-2: a point without a bound claim has its three audit rows `unsupported` with the default rows'
  reason (`claim_unbound`, `claim_absent`; `no phase_report entry`); a connection whose parent is not verified has
  `audit.stream_point` `unsupported(stream_point_unsourced(<c>, <point>))`; a flash that refuses fails the row with its
  message. Reversible by: `_Verifier.audit`.
- DECISION VS1-WO4-3: the rediscovery and stream rows carry value (T − T_claim)/T_claim and tolerance 1e-9; a
  failure's reason names the first cause (slots, T, amounts). Slots are matched greedily, each found slot to the first
  unmatched claimed slot within τ_comp in model, root and composition (D4.2 makes the match unique on a canonical
  claim). Reversible by: `verify/audit.py`.
- DECISION VS1-WO4-4: `saturation_ambiguous` needs every derived slot matched, at least one extra re-flashed slot, each
  extra matching a sibling, and T in the band; a re-flash missing a derived slot fails. Reversible by: `stream_check`.
- DECISION VS1-WO4-5: the scan's plane is the `stability` row's reference phase; a scan with no answered grid point on
  any model is `unsupported`, never a pass (D4.1's rule for unanswered). Reversible by: `audit_checks`.
- DECISION VS1-WO4-6: the audit's claim at C > 1 is rebuilt by `phase_check._claimed` (a copy of `_many`'s
  preparation), so `_many` is not touched. Alternative: `_many` calls `_claimed` (one copy; changes default mode's
  code). Reversible by: that refactor.
- DECISION VS1-WO4-7: the audit registers its points by a fresh compile on its own composition and rediscovers each by
  `MaterialModel.open` (D1's unrestricted flash) and `evaluate`; the seam on the rediscovered states is `certify`'s
  keyword `rediscovered_override` (the claim seam's type).
- DECISION VS1-WO4-8: the RC preflight list is every run of `corpus_identity.run_corpus()` that issues a v2 certificate
  (`scripts/vs1_audit_preflight.py`, which captures `run_v2_compiled`'s `certify`). Measured: 62 runs, 0 v2
  certificates; the preflight passes on an empty list (23 s).

**Open for the design lane** (defaults in force).
- VS1-WO4-Q1 (rule 6, E-VS1-10.7 "measured outcomes that differ"): at x[`V~h`] − 10 δH* the re-flash opens V alone,
  T −4.11e-11 relative (inside the 1e-9 band), so the row passes; the reference's condensate slots (L1 42 τ_β n_V, L2
  10 τ_β n_V) are not found by the flash, whose stability test there sees tm of order (ΔT/T)(Δh/RT) ≈ 5e-10, below
  τ_tm. Not re-pinned: the case is `xfail(strict)` with this reason; the class itself is tested on a constructed
  re-flash. Default: keep the pass (a re-flash inside the band and on the derived slots is not a disagreement).
  Alternative: move the ambiguous case's δH so the condensate is above the flash's τ_tm, or drop the expectation.
- VS1-WO4-Q2: the corpus holds no v2-compiled run, so the RC preflight audits nothing today; the two CI tests (F5,
  FB-04) are the audit's only cases. Default: as built (the list grows when a v2 case enters the corpus).
  Alternative: register F5, FB-04 and the `tests/f6` std cases as preflight cases.

**Suites** (thread pins 1, nine jobs in parallel, `wp/STAB1` at 8f84df08 plus e47793ce's rename): `tests/f5` 653 passed,
5 failed, 14 xfailed (24 min 24 s): the five already moved by WO-VS1-2 (`test_native_method_flashes_…`,
`test_q5_a4_pr_lle_state`, two Q4.A8, `test_poison_…`); the new xfail is VS1-WO4-Q1's. `tests/f6` 527 passed, 8 failed
(16 min 48 s): WO-VS1-3's eight (the compiler pin, FB-04's `recomposed_floats`, the six VS1-WO3-Q2 routing sets).
`tests/x08` 42 passed. `tests/test_t07_*` 2 351 passed (23 min 38 s); `tests/test_t08_w2_*` +
`tests/test_m07a_surface_chain.py` 194 passed. No new move. F0 `--check` PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61,
M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42. `vs1_reference.py --check` PASS (127 claims). ruff check, ruff
format (1 615 files), mypy (514 files) clean tree-wide.

## 2026-12-16 LINE07-STAB1F (build lane, opus-engineer): the STAB1 review's VS1 items

Brief `docs/briefs/LINE07-STAB1F.md`, review `docs/reviews/STAB1-review.md`. Commits on `wp/STAB1F` from 4b97a0b4.

- **E-VS1-10.7 re-registered (should-fix 4; VS1-WO4-Q1 reversed), c9807ac9.** `vs1_reference.py` registers the
  condensate's tm at the V-alone state T' = T3 + dH/(n_V c_p,V), each liquid's composition on its liquid root against
  V's plane (an upper bound on the trial minimum). `ambiguous` (−10 δH*, dh −2.2953e-5 J/kg): ΔT/T −4.112e-11, tm L1
  −4.321e-10, L2 −6.500e-10, inside τ_tm, so the re-flash's V alone is right: expects and measures `pass`. New
  `condensing` (**−2500 δH***, dH −8.3788e-3 W < τ_E/4, dh −5.7382e-3 J/kg; slots 10 545 and 2 500 τ_β n_V): ΔT/T
  −1.028e-8, tm **L1 −1.0802e-7, L2 −1.6250e-7** (≤ −10 τ_tm): expects and measures `unsupported(saturation_ambiguous(V))`
  (T relative −1.7e-16; default `stream_point.V` pass, −8.3788e-3 W against τ_E 0.0351). The strict xfail is removed.
  Probe (same harness): −1000 δH* already `saturation_ambiguous(V)`; −10 δH* `pass`. 130 claims, `--check` PASS.
- **VS1-WO1-Q1 decided (the review), df54bd8b.** A retained verifier witness against the solver's `stable` with
  reason `within_tau_beta` gives `unsupported(within_tau_beta)` on the `stability` row, not `fail`, never a pass. The
  audit's `audit.stability` row reads no claim reason and still fails on such a witness (not changed; see STAB1F-Q2).
- **VS1-WO1-Q2 closed by should-fix 1, 2cd72c7c.** One scalar `pure_phase[<c>]` job per pure solid `SOLID(<c>[,<form>])`
  with c in the support (one evaluation at e_c, tm* = ln φ_c^S − d_c, as the solver's scalar test).
- **VS1-WO2-Q1 upheld with should-fix 2, 82227d26.** A faceless claim's T and slot amounts are compared bitwise with
  the fresh evaluation at its signature.
