# X09 decisions

Purpose: the DECISIONs of the X09 work orders on `wp/X09`, each isolated and reversible. Append-only.
Registration: `docs/derivations/X09-registration.md` (X09.A1-A17, X09.R1-R6; section 15 is the work-order table).

## X09-WO4 (reactor start design, `architect`, 2026-12-17)

Note: `docs/design/X09-reactor-start.md`. Probe evidence (28 single-point evaluations, script sha256
ab3a1686ff10d4c9…, argument lists, raw JSON, logs): `~/.cache/line07/x09-wo4-probes/`, jobs `x09-wo4-probe1` to
`-probe6` through `.claude/skills/line07/run.sh`.

- **X09-WO4-1** Start strategy: continuation in T_in from T_a = min(max(T_in, 653.15), 693.15) (S1 and S2 of v3 at the
  anchor inlet; adaptive steps of at most 20 K, each warm from the last), with one fixed-dt march at the request as the
  fallback for a refused step; profile `M01-S123C-v1`. Rejected: S1 with a larger count (1600 steps at 573.15 K end at
  ‖g‖ 1.67e-1 against 1.7e-1 at 400: the group solver's restore-best cycle, not slowness); the continuation without the
  fallback (refused at 593-613 K at all four probed W1 cold points); a cold march everywhere (125-135 s a point, and
  not v3 inside V5). Evidence: C + M `ok` at 4 of W1's 9 cold-face points (T_out 707-735 K), C `ok` at 2 of W2's 9 where
  S1 cycles at one of them; route differences ≤ 1.07e-7. Reversible by: a new profile id in a new variant (append-only).
- **X09-WO4-2** Runner placement: a new packaged script `adapters/pymrm/child_cont.py` that loads `child.py` by path
  under the hash literal 0d2c345f… (X02 note §5.6's pattern) and `CHILD_SCRIPTS = ("child.py", "child_cont.py")`, not an
  edit of `child.py`. Reason: v3's `runner_sha256` pins `child.py`; an edit supersedes v3 (handshake
  `environment_mismatch`), against registration §6 (4) and Q1's default (M05 and the loop stay on v3). This departs from
  §15 row 5's file column only. Alternative: edit `child.py` and supersede v3. Reversible by: moving the profile into
  `child.py` in a later variant, with v3 superseded on purpose.
- **X09-WO4-3** C steps use dt_init 1e-6 (S2's, the group's `DT_INIT_1D`). Alternative: 1e-2 (12-17 instead of 24-32
  pseudo-steps; 3-5 % of a point; same answers within 7.3e-8). Reversible by: a new profile id.
- **X09-WO4-4** C's step and count: max_step_K 20 (10 K steps cost the same per step and stop at the same T; 20 K
  halves their number), n = 0 if d == 0 else max(1, ceil((d − 1e-6)/20)); num_timesteps 100 per step (largest of 44
  accepted steps: 39). Alternative: S2's 400 (a refused step then costs about 80 s instead of 20 s). Reversible by: a
  new profile id.
- **X09-WO4-5** The fallback: one march per request, at the request's inlet, from the last accepted fields, fixed dt
  0.5, 4000 steps (accepted marches took 959-1577; dt 0.1 did not converge in 3000). Alternatives: a march at each
  refused step (up to four marches); a cold march at the request (faster, 1019 against 1260 steps at one point, but not
  connected to V5's state). Reversible by: a new profile id.
- **X09-WO4-6** v4's numbers: `timeout_s` = ceil10(max(120, 3 × slowest in-box `wall_s`, 1.5 × (6000 × largest measured
  s per pseudo-step + 2 × slowest certificate))) (M02 §14.5 D4's rule plus a worst-case-count term for its reason);
  `measured_path_independence_rel` = max(1.56e-8, DG1's largest difference). ADR 0070 D6's decade rule is not applied:
  v4 is not start-capable, and the probed route differences (up to 1.07e-7) are bounded by twice round 2's defect
  threshold, not by the start. Alternative: D4's rule alone. Reversible by: a new variant.
- **X09-WO4-7** WO5's run plan: each full run evaluates W1's 21, W2's 18 further and V5's 21 inlets (60); once, V5 under
  v3, and the 36 new inlets under v3 direct and under the cold-march evidence switch (`OFS_EVIDENCE_COLD_MARCH`); design
  gates DG0 (R3 bitwise), DG1 (route differences ≤ 1e-6), DG2 (no anchor refusal); a DG miss stops before registration
  and never changes §6's selection rule. Alternative: only the registered R1-R6 runs (start independence in the new
  region then unmeasured). Reversible by: dropping the single runs from `reactor_box.py`.

## X09-WO2 (the saturation route at C_active = 1 and `saturation_absent`, `opus-engineer`, 2026-12-17)

Registration §4, §15 row 2. Code: `phase/multiphase.py` (`_pure`, `_saturation`, `_one_phase`, `_pure_spec`,
`_pure_beta`; dispatch in `flash_face` for PH/PS and in `_spec_flash` for PBETA/TBETA); catalogue `saturation_absent`
(refusal) and `pure_saturation` (notice, the route's record); `tests/x09/test_x09_pure.py` (A1-A11, A17).

- **X09-WO2-1** PBETA and TBETA on a `single` face name β's phase by **character**: `phase="vapour_like"` (β the
  amount fraction on the largest root) or `"liquid_like"` (on the smallest; β_L = 1 − β_V). Reason: under `single`
  every slot is the one model `FLUID`, so ADR 0064 D1's "amount fraction of the slots of the phase model" is 1 for
  `phase="FLUID"` at every state and PBETA/TBETA cannot be posed; the registration's β (PH1 0.0488, PS2 0.178, SAT
  β ∈ {0, 1}) is the vapour fraction. The tokens are `FaceFlash.characters`' vocabulary; at T_sat the route checks
  that the smallest root is liquid-like and the largest vapour-like (`FlashError` otherwise). A character token
  where the route does not apply (C_active ≥ 2, a `split` face) is refused
  `construct_unavailable(flash_face:<form>:<token>, design-lane)`; before, such a token was a `FlashError` ("no spec
  of this face"), and `phase="FLUID"` keeps its old path. At β ∈ {0, 1} the bulk holds the feed on its root and the
  other root is `FaceFlash.incipient` (W the feed's composition), as the core's D1 form gives. Alternative: β of
  `FLUID.2` by label order, or overloading `phase="FLUID"`. Reversible by: the token check in `_spec_flash` and
  `_pure_beta`'s `vapour` line. For W3 (VCM.A6, finding F5): PBETA at C_active = 1 is this path (decision 4).
- **X09-WO2-2** §4's "when" read as: C_active = 1, no given opening, a face with `fluid_model == "single"` whose only
  phase model is the unconfined `FLUID`, holding the component, and stating `critical_constants` (Edmister's seed).
  A `split` face (VAPOR/LIQUID models, R = 1) keeps the core's bracket. Reason: §4 names "a liquid-like and a
  vapour-like root" of one face; the narrowest reading moves nothing on `split` faces. Alternative: a split-face
  saturation on the two models' ln φ. Reversible by: `_pure`.
- **X09-WO2-3** The saturation's safeguard: every evaluation narrows a bracket inside `t_box` (PBETA, PH, PS) or
  ln `p_box` (TBETA); with three roots by the sign of f, with one root by its character (liquid-like: the low-T,
  high-P side); a Newton step leaving the bracket bisects. `saturation_absent` is a bracket collapsed to 1e-12
  relative with no three-root point met (43 evaluations at SAT-X's P = 1.5e7 Pa, 41 at T = 420 K; A1 has no budget);
  a three-root point met but no convergence is a `FlashError`. PH/PS above P_c,EOS ("the single-root continuum"):
  the refusal is caught and one root is solved over the box from Edmister's T clipped to it (no registered state).
- **X09-WO2-4** The one-phase leg (`_one_phase`): Newton in T on y = h or s per mole on the smallest (liquid, T < T_s)
  or largest present (vapour, T > T_s) root, its first step taken from T_s's values (no extra evaluation), stopped
  at |ΔT| ≤ 1e-13 T (`methods.phase_model.one_phase_ph`'s rule) and returning T − ΔT. A lever β or 1 − β below τ_β
  takes the one-phase leg (the core's removal threshold). The route's residual is |ln φ^L − ln φ^V| at T_s for a
  two-phase answer and 0.0 for one phase (the core's ln-fugacity residual). `iterations` = saturation steps +
  one-phase steps; the record is `pure_saturation(<point>, <saturation steps | none>, <one-phase steps>)`.
- **X09-WO2-5** A10 counts every `evaluate` call reaching the face handed to `flash_face` (no `reusing_face`
  store: stricter than `native_flash`, which wraps one), closure and stability test included.
- **X09-WO2-6** Registered re-pins (pre-1.0 policy; every discrete result equal; F0 unchanged): (a)
  `COMPILER_SHA256_PIN` b85bace6 -> 93fb7943 (`phase/multiphase.py` is a `COMPILER_MODULES` file; ADR 0060 D3);
  (b) `tests/test_perf2_reconstruct.py` `X09_MOVED`: F1 cold/replay ad0e2180 -> 97ddf10f, F5D 5ee0b9cf -> 667c4287
  (`model_version` only: F1's bundle artifacts and F5D's certificate document diffed field by field against a
  00ee594c worktree, only `/model_version` differs; `x_sha256` c57f3626 / 89227638 unchanged); (c) Q4.A8's
  `HALF_MASSES` (0.009007634, 0.009007633999999999) -> (0.009007633999999997, 0.009007634000000004): pure W at β =
  0.5 now takes the lever (slot totals 0.4999999999999998 / 0.5000000000000002), labels, flags and characters
  unchanged, masses D2.1-equal; (d) the catalogue digest in the two `message_entry` schema fixtures
  (`scripts/t07_schema_fixtures.py --write`, as 18571326), docs-site pages by `scripts/doc_pages.py`.
- **X09-WO2-7 (STOP, to the design lane)** FL1's registered pure-W assertions conflict with §4. `tests/f5/
  test_fl1_early_union.py` FL1.A9 (θ 0.25, 0.5, 0.75), FL1.A10's pure half and FL1.A13 `pure_W` assert that a
  pure-W PH/PS on a `single` face is answered by the early union (`len(_accepted(...)) == 1`); X09 §4 and X09.A10
  require the saturation route (`pure_saturation`, no bracket) for exactly that class. Facts: the 5 tests pass at
  00ee594c and fail on the route only at the route-identity line; FL1's numeric checks (`_check_pure`: T within
  TAU_T, β within TAU_B) pass on the route; registration F6's premise ("bisects T about 43 times") predates FL1's
  early union, which already answers NH3 PH1 at the first bracket but at 282 face evaluations against the route's
  16 (PH3 1632 against 16; `test_x09_route_agrees_with_the_core_bracket`, T and β within 1e-10). Proposed
  resolution (not applied): the seam `multiphase._PURE_SATURATION` (default True, added in this WO, as
  `_EARLY_UNION`) is set False by monkeypatch in those three FL1 tests, so they keep judging the early union's
  mechanism on a pure feed, plus a note in FL1's registration that production C_active = 1 PH/PS on `single` faces
  is X09 §4's. Alternative: restrict §4 to faces FL1 does not register (no principled line). Needs: a design-lane
  ruling amending FL1.A9/A10/A13's route clause.
