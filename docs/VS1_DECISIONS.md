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
