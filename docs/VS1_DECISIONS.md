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
