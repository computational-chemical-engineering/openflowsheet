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

## X09-FL1 (design-lane ruling on X09-WO2-7, `specifier`, 2026-12-17)

Brief `docs/briefs/LINE07-X09-FL1.md`. Text: ADR 0064 Amendment 7 (Proposed, 64-o to 64-q); FL1 §8 (amended FL1.A9,
A10, A13, old text kept); X09 registration §12 (F6 note, F8). Measurements: `docs/derivations/scripts/x09_fl1_probe.py`
at 706d2315 (`claims OK`; route-off digest 0df553c6fda34d01… equal on a 00ee594c tree).

- **X09-FL1-1** *Which registration governs a production C_active = 1 PH/PS on a `single` face:* X09 §4, the
  saturation route, adopted into ADR 0064 D1 by Amendment 7 (64-o). FL1 (64-i) governs every flash that reaches
  `_bracketed`: at C_active = 1 those are flashes outside 64-o's class, and in tests the route off
  (`multiphase._PURE_SATURATION` False, 64-p). *What FL1.A9, A10's pure half and A13's `pure_W` assert from now on:*
  each in two parts. (a) The early union with the route off is the accepted text unchanged: acceptance record,
  (γ) of EU off, and for A13 N_TP = 2 + k = 4 at k = 2, [200, 400] K, ≤ 8. (b) Production at the defaults: the same
  values against `fl1_reference.json` (2 slots, T within τ_T of `pure_W.T_sat`, β_V within 1e-8 of θ); a
  `pure_saturation(` record and no `early union` or `set change at` record; within (γ) of (a) with every discrete
  field equal; for A13 (b) also ≤ 20 face evaluations (measured 16). No check is relaxed. (a) judges the same
  computation as before, bit for bit (equal digests). (b) adds a production check on a second component that X09
  did not have.
  - Reason: on FL1's pure-W states the route is 15 to 80 times cheaper than the early union, and the answers agree:
    |ΔT|/T ≤ 4.6e-16 and |Δβ_V| ≤ 6.7e-16, every discrete field equal. G2's one-root key is still live code and
    keeps its only registered state through (a). Dropping the record line alone would turn (γ) of EU off into the
    route against itself, which the probe measures as bitwise equal: a tautology.
  - Rejected:
    - restricting §4 to faces FL1 does not register: the line would run by record set;
    - FL1 asserting the route only: G2's C = 1 state would be lost;
    - the early union as the production path (card option B): 246 to 1 297 face evaluations on pure W against 16,
      over X09.A10's 20;
    - a face hiding `critical_constants` in place of the switch: it would tie FL1 to 64-o's "when".
  - **ADR: yes.** FL1.A9, A10 and A13 are text of Amendment 4's E-F5-11, which is Accepted (card
    `ofs-line07-fl1-accept`). D1's non-TP rule has no C_active = 1 exception. X09 §0 says it amends nothing, and that
    statement fails at both. `wp/X09` merges only after Amendment 7 is Accepted. The engineer's test edit below
    proceeds now on the recommended option, as one isolated commit.
  - Reversible by: reverting that commit and recording Amendment 7 as Rejected (option B).
  - Register: R-1121 (proposed).
- **Engineer instruction (X09-FL1-WO, Sonnet; one commit; file `tests/f5/test_fl1_early_union.py` only).**
  1. Module docstring: after the *EU off* sentence add "*Route off* is the private switch
     `multiphase._PURE_SATURATION` (ADR 0064 Amendment 7, 64-p; FL1 §8): FL1.A9 (a), A10 (a) and A13 (a) run with it
     False."
  2. `_flash(which, n, form, value, eu, v1=False, route=True)`: save, set and restore `mp._PURE_SATURATION` exactly
     as `mp._EARLY_UNION` is. `route` is part of the cache key.
  3. New helper `_on_route(found)`. It asserts that some record starts with `pure_saturation(`, that no record
     starts with `EARLY`, and that no record contains `set change at`.
  4. `test_fl1_a9_pure_w(theta)`:
     - (a) `on = _flash("W", (100.0,), "PH", h, True, route=False)` and `off` the same with `eu=False`. Assert
       `_check_pure(on, theta)`, `len(_accepted(on)) == 1` and `_gamma(on, off)`.
     - (b) `prod = _flash("W", (100.0,), "PH", h, True)`. Assert `_check_pure(prod, theta)`, `_on_route(prod)` and
       `_gamma(prod, on)`.
  5. `test_fl1_a10_ps`: the drum lines are unchanged. For pure W with `s = _pure_target(0.5, "s")`:
     - (a) `mech = _flash("W", (100.0,), "PS", s, True, route=False)`. Assert `_check_pure(mech, 0.5)` and
       `len(_accepted(mech)) == 1`.
     - (b) `prod = _flash("W", (100.0,), "PS", s, True)`. Assert `_check_pure(prod, 0.5)`, `_on_route(prod)` and
       `_gamma(prod, mech)`.
  6. `_cost(monkeypatch, which, n, h, eu, route=True)`:
     - add `patch.setattr(mp, "_PURE_SATURATION", route)`;
     - pass the face wrapped in a counter of `evaluate` calls (the `Counting` pattern of `tests/x09/test_x09_pure.py`,
       written in this file) and return its count as `counts["evaluations"]`.

     In `test_fl1_a13_cost`, call both `_cost`s with `route=(case != "pure_W")`. Every assertion is unchanged, so
     the pure-W case is (a).
  7. New `test_fl1_a13_b_pure_w_on_the_route(monkeypatch)`:
     - `found, counts = _cost(monkeypatch, "W", (100.0,), _pure_target(0.5), True)` (the route on);
     - assert `_check_pure(found, 0.5)`, `_on_route(found)` and `counts["evaluations"] <= 20`;
     - print `counts` against (a)'s: `_cost(..., True, route=False)`.

     Expected at 706d2315: 16 evaluations, 0 `tp`, 0 `solve_set` and 1 `tangent_plane`, against 685, 4, 10 and 7.
  8. Acceptance:
     - `pytest tests/f5/test_fl1_early_union.py tests/x09 -q`: the 5 failing tests pass; the new A13 (b) test
       passes; every other test passes unchanged (`tests/x09` 31 passed);
     - the LINE07 surface suites and F0 `--check`;
     - `python docs/derivations/scripts/x09_fl1_probe.py` prints `claims OK`;
     - two mutations, run once and not committed, each caught:
       - (m1) route forced off in the (b) calls: A9 (b) ×3, A10 (b) and A13 (b) fail at `_on_route` or the count;
       - (m2) route left on in the (a) calls: A9 (a) ×3, A10 (a) and A13 `pure_W` fail at the acceptance-record line.

     Log the counts and both mutation results here as X09-FL1-WO-1.
- **Card (proposed; for hub, id suggestion `ofs-line07-x09-fl1`).**
  - Question: "Pure-component PH/PS flash (one component in the feed): which path answers in production? ADR 0064
    Amendment 7."
  - Context: "X09 added a saturation route for a one-component feed: 13 to 17 property evaluations per state. FL1's
    accepted exit test asserts the early union for pure water on the same kind of face: 246 to 1 297 evaluations,
    the same answers to 7e-16. Both cannot hold, so accepted ADR text must change."
  - **A (recommended):** "Accept ADR 0064 Amendment 7. A one-component PH, PS, PBETA or TBETA flash on a single-fluid
    face takes the saturation route. FL1's pure-water checks keep testing the early union with the route switched
    off, and production checks on the route are added at the same states. No check is relaxed." Action: "Set ADR
    0064 Amendment 7 to Accepted and R-1121 to accepted. Add the pointer lines under FL1.A9, A10 and A13 in
    Amendment 4. wp/X09 then merges under the standing merge approval once CI is green on all four legs."
  - **B:** "Reject Amendment 7. The early union stays the production path for one-component PH and PS. The
    saturation route is kept for PBETA, TBETA and the refusal above the critical point." Action: "Record ADR 0064
    Amendment 7 as Rejected. The design lane amends X09 §4 and X09.A10 (PH/PS budget: measured 60 to 1 632
    evaluations, over 20). The engineer restricts `_pure`'s dispatch to PBETA and TBETA. FL1's tests stay as
    accepted."
- **X09-FL1-R (orchestrator, 2026-12-17)** Renumbered: the X09-FL1 ruling's ADR 0064 amendment is **Amendment 7**, not 6.
  wp/W3 already holds ADR 0064 Amendment 6 (Proposed 2026-12-17, LINE07-W3-A2, the near band at C > 1). Text, decision
  ids (64-o to 64-q) and R-1121 unchanged; only the number moved, in the ADR, this file, the register, FL1 §8 and X09 §12.

## X09-FL1-WO and X09-WO3 (FL1 test split; route cases, `opus-engineer`, 2026-12-17)

Brief `docs/briefs/LINE07-X09-WO3.md`. Commits: 2b8f323f (FL1 split), eefe0d5e (conftest clash), 41755673 (route cases).

- **X09-FL1-WO-1** Steps 1-7 applied to `tests/f5/test_fl1_early_union.py` alone (plus `_cost`'s signature typed:
  mypy on the file 15 -> 14 errors, all pre-existing; tests are outside CI's mypy `files`). Counts (A13 (b), pure W,
  θ 0.5): route on {evaluations 16, tp 0, solve_set 0, tangent_plane 1} against (a) route off {685, 4, 10, 7}, as the
  instruction expected. `pytest tests/f5/test_fl1_early_union.py tests/x09`: 90 passed (59 + 31) at 2b8f323f's tree;
  `x09_fl1_probe.py`: `claims OK`, route-off digest 0df553c6fda34d01…; F0 PASS. Mutations (run once, not committed):
  (m1) route forced off in the (b) calls: 5 failed (A9 (b) ×3, A10 (b) at `_on_route`; A13 (b) at `_on_route`), the
  3 A13 cost cases pass; (m2) route left on in the (a) calls: 5 failed (A9 (a) ×3 at `assert len(_accepted(on)) ==
  1`, A10 (a) at `len(_accepted(mech)) == 1`, A13 `pure_W` at `(record,) = _accepted(new)`). Both caught.
- **X09-WO3-1** *The separator's route closure.* §8 A13 registers `std.flash` with a T specification 253.15 K, ΔP 0.
  On the public route a `{derived: T, version: 1.0.0, stream: V}` target passes binding (`units_v2/binding.py`) and
  the validator (READY), then the run raises `KeyError('t_flash~x[T]')` in `V2Problem.__init__`
  (`application/v2_compiled_run.py:577`, `topology.kinds` has no kind for a derived specification's X input): an
  untyped crash, not a typed refusal. Choice: `benchmarks/x09/separator.json` closes the drum by Q = 0 with the feed
  at 253.15 K, 1e7 Pa, ΔP 0; an adiabatic flash at the feed's own P is the feed's equilibrium state, so the drum is
  the registered state (route T 253.14999999999998 K, worst of the 11 cells 1.1e-16). The registered T
  specification is kept as `test_x09_a13_separator_route_t_specification`, a strict xfail naming the KeyError: it
  turns red when the route runs the case. No src change. Alternative: fix the route (a kind for `<S>~x[X]` in the
  topology, then whatever the run needs after it): route code with a design-lane review, outside this WO.
  Reversible by: replacing the duty row with `separator_t_specification()`'s row and dropping the xfail.
  **Finding for the caller:** the KeyError is a route defect (a derived T target on any routed outlet of the public
  route crashes instead of refusing `construct_unavailable(...)`), not an X09 matter.
- **X09-WO3-2** *The conftest clash.* `tests/x09/conftest.py` was imported as top-level `conftest`; root tests that
  `from conftest import REPO_ROOT, load_json` (e.g. `tests/test_t07_adr0008_jobs.py`) then failed at collection when
  run in one pytest call with `tests/x09` (either order). Fix: an empty `tests/x09/__init__.py` (the conftest becomes
  `x09.conftest`); no other file changes. Alternative: move the fixtures to a support module (two test files edit
  their imports, F811 on fixture parameters). Reversible by: deleting the file.
- **X09-WO3-3** *Pattern followed.* X08's decanter case (`tests/x08/test_decanter.py`: change-set generator, `api
  commit_change` and `api solve` in an empty project, a spy on `run_v2_compiled`, the spied run asserted equal to
  the bundle's state); the `std.flash` instance and sinks as E-F6-10 (e) (`tests/f6/test_v2_certificate_routing.py`
  `_pr_revision`). No `revision.json` per case (the brief names the change sets only); the files test asserts each
  file equals its generator and validates READY with the revision's content hash. Regenerate:
  `python tests/x09/test_x09_route.py --write`. The flash's `semantic_role` is `flash` (`std.flash`'s manifest).
- **X09-WO3-4** *A14 and A16 inside the module.* A14 (b): the separator change set with `composed.pr-c1-v1` validates
  INVALID with `construct_unavailable(property_methods, F4); liquid_components_excluded(std.flash,
  composed.pr-c1-v1)`. A14 (c): `tests/test_m02_wo8_g7.py` and `tests/test_m02_wo8_verifier.py` run unchanged in a
  subprocess (68 passed). A16: `scripts/corpus_identity.py --check` in a subprocess (about 40 s). A15's miss fails
  the test with "X09.A15 outcome mismatch" in the message (never hidden; the §11 ledger is WO6's).
- **X09-WO3-5** *Measured* (route, from the bundle; T from the run's certified stream points): letdown V 0.04879736058981768
  mol/s (|d| 3.9e-16), L 0.9512026394101823, T 240.08817569046343 K (rel 2.4e-16), 1.8 s; valve T 255.02737042756573 K
  (rel 1.1e-15), 0.2 s; compressor T 456.01437159427 K (rel 0), 0.4 s; separator worst cell y_H2 1.1e-16, 3.1 s; each
  CONVERGED, VERIFIED. A15 (b) PR − HEOS: T_sat +0.254, +0.082, −0.268 K (band 1 K); P_sat −0.99 %, −0.23 %, +0.64 %
  (2 %); Δh_vap +2.17 %, +3.75 %, +3.08 % (5 %): no miss. No F0 or working pin moved.
- **X09-WO3-6** *Acceptance at 41755673* (thread pins 1, no `-n`): one pytest call `tests/x09 tests/test_t07_*.py
  tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py tests/test_f1_builtin_identity.py`: 2595 passed, 28
  skipped, 1 xfailed (X09-WO3-1's pin) in 27.6 min, collection clean (X09-WO3-2); `tests/x09` alone: 44 passed, 1
  xfailed (31 + 13); `tests/f5`: 667 passed, 1 skipped, 13 xfailed (0 failed; 5 at 706d2315); `tests/f6`: 588
  passed, 1 xfailed; `scripts/registry_builtin.py --check` clean (registry_sha256 7887fe75…); F0 PASS (M1 50/50, M2
  61/61, M3-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42). ruff and ruff format clean on the touched files;
  mypy clean on `tests/x09/test_x09_route.py`.
- **X09-WO3b-1** *The cause, and main.* The route never ran a `{derived}` target: F2 refused them when the route was
  built (finding F6-W5b2b-F2), so every derived-specification test (`std.heater` T mode, `std.flash` T spec) is
  hand-assembled through `tests/f6/sheet_method.py`, which supplies three things the route lacked. Once F2 validates
  the target READY the route fails in turn at each: (a) `_topology` builds `kinds` from the connections' slots and
  the units' owned variables, never the compiler's `<S>~x[X]` (`KeyError('t_flash~x[T]')`, `V2Problem.__init__`);
  (b) the evidence's point specs read only declarations' `state_points` (`_declared_spec`), not the compiler's XP
  point (`KeyError('t_flash#xp')`); (c) `_start` leaves `<S>~x[X]` at 0.0, so the XP point opens at T = 0 K
  (`EVALUATION_ERROR`, `root_absent ... T = 0.0 K`). `std.heater`'s T mode does not avoid it: it has never run on the
  route. **main is affected**: the separator T case run on main's head 8ce8859f (tests/x09 copied into a temporary
  detached worktree) raises `KeyError('t_flash~x[T]')`; `v2_compiled_run.py`, `units_v2/` are identical on main and
  wp/X09. Fix (`application/v2_compiled_run.py`, what the harness does by hand): (a) `kinds.update(_derived_kinds(
  specifications))`, the kind `SpecificationRow.kind` that `units_v2.binding` fixes and `units_v2.compile` uses (X's
  kind, sheet C3; no new kind or nominal); (b) `_declared_spec` returns `compiled.derived[pid]` for an XP point.
  Inert for a revision without a derived target (no kind added, `compiled.derived` empty).
- **X09-WO3b-2** *The X input's start* (isolated commit). `_start` seeds `<S>~x[X]` at its specification's value
  (`_derived_values`),
  as `sheet_method`'s `run_t` does by hand; the pin row `<S>#spec` holds it there. Alternative: the XP point's own
  closed seed (none exists). Reversible by: reverting that commit (the case then fails at the opening).
- **X09-WO3b-3** *Tests.* The strict xfail is gone: `test_x09_a13_separator_route_t_specification` runs the
  registered case (T 253.15 K on `V`, ΔP 0, duty free) on the public route and asserts β_V, x, y (11 cells, 1e-8),
  every x_i > 0, both outlets' T (REL), VERIFIED; `test_x09_wo3b_route_derived_x_input_has_its_kind` is the
  regression for the KeyError class (every problem variable has a topology kind, `t_flash~x[T]` `temperature`, its
  column nominal the policy's, its solved value the specified one); both share one module-scoped solve. The
  committed `separator.json` (Q = 0 closure, X09-WO3-1) stays as a second case (no file regenerated).
- **X09-WO3b-4** *Code health* (standing rule, main 2d01a5ba). `codehealth diff --base e8cde605 --head HEAD` (this
  WO alone): `v2_compiled_run.py` 191.9 -> 192.0. The first form (filtered comprehensions inline, an `or` at the call)
  rose 5.1 (`_topology` +2.1, `_start` +2.0, `run_v2_compiled` +1.0); helpers `_derived_kinds`, `_derived_values`
  (debt 0) and the XP lookup inside `_declared_spec` (debt 0) took it back. The +0.1 left is forced: `_topology`'s
  one added statement (nloc 96 -> 97); folding it into the `return` exceeds the line limit and the formatter splits
  it into more lines. Against `main` (merge-base aab70a08): v2_compiled_run.py 191.9 -> 192.0, multiphase.py 517.8
  -> 564.8 (earlier WOs').
- **X09-WO3b-5** *Acceptance* (thread pins 1, no `-n`; at f4531d00, before the debt-only commit): `tests/x09` 46
  passed (was 44 + 1 xfailed); `tests/f6` 588 passed, 1 xfailed; `tests/f5` 667 passed, 1 skipped, 13 xfailed;
  surface (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 2545 passed, 28 skipped;
  F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; no move). A13 T specification: CONVERGED,
  VERIFIED, 3.6 to 5.6 s, worst of 11 cells y_H2 1.1e-16. ruff, ruff format, mypy clean on the touched files. After
  the debt-only commit (8c2de29e): `tests/x09` plus `tests/f6` `test_std_flash`, `test_std_heater_modes`,
  `test_vr3_specification_check`, `test_route_c3`, `test_v2_certificate_routing`, `test_specifications` 135 passed,
  1 xfailed; F0 PASS (same counts); `scripts/registry_builtin.py --check` clean.

## X09-WO5 (reactor box runs, `opus-engineer`, 2026-12-17)

- **X09-WO5-1** *Result: the selected box is `none`.* Record `benchmarks/x09/reactor-box.json` (d244fe4e), job
  `x09-wo5-box2` (`~/.cache/line07/x09-wo5-box2.log`), 12 workers, 2231 s elapsed for everything (run 1 7738
  worker-s, run 2 7730 worker-s, slowest point 380 s; v3 boundary 1975, v3 direct 2980, cold march 5246 worker-s).
  R1: W1 19/21 ok in each run, W2 20/21 in each run. The three refusals are all stage `certificate` at the hot side,
  identical in both runs: W1-10 corner (773.15 K, 9 MPa, H2/N2 3.5, y_inert 0.035), W1-20 T face (773.15 K) and W2-14
  corner (733.15 K, 11 MPa, 3.5, 0.035); C accepted every step there (25-32 pseudo-steps), S3 converged in 9 steps,
  the S3 defect was 9.27e-8 to 9.60e-8 (just under round 2's 1e-7 trigger, so no round 2), and the group's KPI-drift
  certificate then measured 1.075e-3 to 1.128e-3 (fails; it passes at 9.93e-4, a V5 corner's value under v3 and v4
  alike). At the same three inlets v3-direct (S1 cold) and the cold march pass (drift 1.79e-4 at W2-14 under v3).
  The cold face, the case the design targeted, passed: all 9 W1 points at 573.15 K are `ok` via C + M (M at 9
  inlets, largest 1625 of 4000 steps; C largest 39 of 100). Every other acceptance number holds: R2 116 ok entries,
  defect <= 2.11e-8, Ar/CH4 <= 6.12e-8; R3 21/21 (max 0.0); DG0 21/21 bitwise; R4 61/61 bitwise; R6 no violation;
  DG1 1.21e-7 over 36 inlets (each with >= 2 accepted routes); DG2 none. No v4 is registered.
- **X09-WO5-2** *Escalation (design lane), not a choice.* The refusal is not a bug of the runner (it does what §5.2
  says) and not route dependence of the answer (DG1 holds where v4 answers): it is the certificate's margin. Every
  `ok` point sits at drift <= 9.93e-4 against a threshold near 1e-3, and a C-warm start at the hot face lands
  inside S3's tolerance at a state whose drift is 7.5-13 % over it. The WO4 probe at the W2-14 corner (an inlet 2^-40
  away, the probe harness with the same calls) passed at drift 2.78e-5; the num_timesteps 100 of C is not the cause
  (a probe with and without it: identical steps and drift). Options for the design lane: S1 on the hot side (rejected
  in §4 for simplicity; it passes at all three), a round-2 trigger after C, or the selection reported as `none` and
  N7 to the user (registration §6). **Default taken:** none of these; the record stands as `none`.
- **X09-WO5-3** *`child_cont.py` stays in the package for now* (§6 says a `none` result removes it and its
  `CHILD_SCRIPTS` entry, the X02 WO-6 precedent). Kept until the design lane rules on X09-WO5-2, since every option
  but the last keeps the file. Alternative: remove it now. Reversible by one commit (delete the file, the entry and
  the parametrized test cases; T9 then pins the record to the file's hash in git history).
- **X09-WO5-4** *Inlet count 61, not 60.* W1's centre is at the flow midpoint (1.25 F_nom), not at V5's B3-centre
  (F_nom); only W1's two flow edges coincide with B3-centre-x0.5/x2. Distinct inlets 21 + 21 + 21 - 2 = 61, 36 outside
  V5 (as stated). §6's "W2's 18 not shared with W1" miscounts; nothing depends on it.
- **X09-WO5-5** *Harness fix* (first run `x09-wo5-box`, record kept at `~/.cache/line07/x09-wo5-reactor-box-first.json`):
  M05's two V5 points are at N_tubes 1000; the first run built them at 1 tube, so they ended `out_of_domain`
  (F_ret_in) unexecuted (R3, DG0 19/21, R6 6). Fixed in reactor_box.py, whole job rerun; every other entry of the two
  jobs is identical in outcome, stage and `tube_outlet` (bitwise), and the three certificate refusals repeat.
- **X09-WO5-6** *Tests.* T1-T5 and T7 (`tests/x09/test_x09_child_cont.py`, `tests/test_m02_pymrm_child.py`
  parametrized over both scripts, allowlist entry naming both), T9 (`tests/x09/test_x09_reactor_box_record.py`; its
  §5.3 timeout case skips with no v4). T6 and T8 need a registered v4: drafted (`test_x09_v4_variant.py`, the G6 (b)
  change with CURRENT_IDS (v3, v4)) and not committed.
- **X09-WO5-7** *Ledger.* No `evidence/X09/<commit>/ledger.jsonl` row: the §11 ledger is WO6's (X09-WO3 above), and
  "box not selected" is not one of §9's four outcomes. The numbers are in the record and here.
- **X09-WO5-8** *Code health.* `codehealth diff --base main --head HEAD`: `child_cont.py` 0.0 -> 4.0 (new file; all
  from parameter counts: `_window` 1.0, forced by the base's signature; `_anchor` 1.0, `_continue` 2.0). Not paid down
  now: any edit to `child_cont.py` changes its runner hash and voids the 37-minute record. Paydown item: fold
  `stages`/`record` into `diagnostics` and the compositions into one argument at the next change of the runner
  (which needs new runs anyway). backends.py unchanged in debt; the branch's multiphase.py +47.0 and
  v2_compiled_run.py +0.1 are earlier WOs'.
- **X09-WO5-9** *Acceptance* (thread pins 1, no `-n`, at d244fe4e): `tests/x09` 79 passed, 1 skipped (T9's v4
  timeout case); touched suites (`test_m02_variants`, `test_m02_pymrm_child`, `test_m02_wo12b_v3`,
  `test_m02_experiments`, `test_x02_wo4_external`, `test_t07_global_state`, `test_f1_builtin_identity`) 213 passed;
  surface (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) 2545 passed, 28 skipped;
  F0 PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; nothing moved);
  `scripts/registry_builtin.py --check` clean; ruff, ruff format, mypy clean on the touched files.

## X09-WO7 (Amendment R1: round-2 trigger after C, box rerun; `opus-engineer`, 2026-12-17)

- **X09-WO7-1** *Paydown of X09-WO5-8, structure only* (9fe0fb3c). `_anchor` takes the two compositions as one
  argument and the diagnostics for the stages; `_continue` reads the path, the continuation record and the stages from
  the diagnostics; `_march` takes the diagnostics. Calls, arguments and insertion order unchanged. `child_cont.py` debt
  4.0 -> 1.0 (the 1.0 left is `_window`'s six parameters, the base's signature). Proof: T1-T5 unchanged and passing;
  a probe at 9fe0fb3c (job `x09-wo7-paydown-probe`) reran run1 i01 (C + M), run1 i12 (hot C), run1 i39 (V5, n = 0) and
  cold_march i22 bitwise equal to WO5's record (4/4; outcome, stage, stages, continuation, certificate without wall
  time, tube_outlet, defect_round1, element_defect_rel); DG3 then covers every untriggered entry (WO7-4).
- **X09-WO7-2** *The trigger* (adc78ce2). `PROFILE_C` id `M01-S123C-v2` plus `round2_after_C` (§8.3's text).
  `_polish` calls `_round2_after_certificate` when `after_s3` returns `certificate` and `_round2_after_c` holds (path
  not empty, `stages.S3.round2` None): the tail of `after_s3` verbatim on the same object, with
  `record["trigger"] = "certificate"` and `certificate_round1` = the summary `after_s3` left in
  `diagnostics.certificate`. DECISION: v3's own round 2 records carry no `trigger` key (`child.py` untouched);
  `reactor_box.py` reads its absence as `defect`. T2 pins the member; five new T4 stub cases (trigger on the same
  model, cert₂ refused -> `certificate`, round 2 unconverged -> `S3`, no path or cold march -> no round 2, base round 2
  then cert₂ refused -> no second round 2). A refused certificate still reads the outlet, as the base does.
- **X09-WO7-3** *Record* (15b790e6, 7c920099). WO5's record copied unchanged to `benchmarks/x09/reactor-box-wo5.json`
  (its sha256 in the new record's `hashes.wo5_record`). Entries gain `round2_trigger` and `certificate_round1`;
  the summary gains DG3 and DG4; T9 judges both from the record, the fired outlets against §8.1's probe T_out.
- **X09-WO7-4** *Result: the selected box is W1.* Job `x09-wo7-box` (`~/.cache/line07/x09-wo7-box.log`), 12
  workers, 2230 s elapsed (run 1 7914, run 2 7962, v3 boundary 1971, v3 direct 3008, cold march 5190 worker-s).
  R1 W1 21/21 and W2 21/21 in each run; R2 122 ok entries, defect <= 2.11e-8, Ar/CH4 <= 6.12e-8; R3 21/21 (max 0.0);
  DG0 21/21 bitwise; R4 61/61; R6 none; DG1 1.21e-7 over 36 inlets; DG2 none. DG3: the trigger fired exactly at
  i10, i20, i35 (WO5's three refusals, both runs); 209 entries (93 single-run, both runs at the 58 other inlets)
  bitwise WO5's. DG4: cert₁ 1.128e-3 / 1.099e-3 / 1.075e-3 -> one round-2 step -> cert₂ 2.23e-8 / 7.93e-8 / 5.06e-8;
  outlet vs v3-direct 4.72e-8 / 6.29e-8 / 1.61e-8, vs cold march 2.84e-8 / 2.80e-8 / 1.61e-8; T_out bitwise the
  probe's (795.6860266427276, 794.4600668233126, 783.2220804146035) in both runs. Margins: C 39 of 100, M 1625 of
  4000 (as WO5). Slowest point 372 s.
- **X09-WO7-5** *v4 registered* (fda0cc79) by `reactor_box.py --register`: hard_domain T_K [573.15, 773.15],
  runner `child_cont.py` 15fb96f5…, profile `M01-S123C-v2`, `measured_path_independence_rel` 1.22e-7, document
  sha256 075ff608…6ad9 (registry row added; nothing else moved). T5, T6, T8 (`tests/x09/test_x09_v4_variant.py`, WO5's
  draft with the v2 id) and `test_m02_variants` G6 (b) with CURRENT_IDS (v3, v4).
- **X09-WO7-6** *Finding for the reviewer: `timeout_s` 7560, not §5.3's expected 2000-3000 s.* §5.3's formula as
  written: max(120, 3 × 372.2, 1.5 × (6000 × 0.8188 + 2 × 61.84)) = 7554.5 -> 7560. The rate term is the largest
  seconds per pseudo-step of any stage, 0.819 s (run2 i08, a stage of one pseudo-step, a round 2 whose wall time
  includes its setup); the median over entries is 0.262 s/step, which would give about 2500 s. WO5's record has the same
  maximum (0.859 s), so it is the formula's reading, not WO7's change. Default taken: the formula as written (a longer
  timeout never turns a refusal into a transient failure). Alternative: a rate over stages of more than one
  pseudo-step. Reversible without runs: the timeout is computed from the record; re-register v4 before the merge.
- **X09-WO7-7** *Ledger and WO5-3.* No ledger row (as X09-WO5-7). `child_cont.py` and its `CHILD_SCRIPTS` entry stay:
  a box was selected, so X09-WO5-3's hold resolves to keep.
- **X09-WO7-8** *Acceptance* (thread pins 1, at fda0cc79): `tests/x09` 95 passed; touched suites
  (`test_m02_variants`, `test_m02_pymrm_child`, `test_m02_wo12b_v3`, `test_m02_experiments`, `test_x02_wo4_external`,
  `test_t07_global_state`) 207 passed; `test_f1_builtin_identity` 6 passed; `registry_builtin.py --check` clean; F0
  PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42; nothing moved); surface 2545 passed, 28
  skipped; whole-tree `ruff check .` and `ruff format --check .` clean; mypy clean on the touched files. Codehealth
  `diff --base main`: `child_cont.py` 0.0 -> 1.0 (was 4.0 at WO5); the branch FAIL line (711.50 -> 759.60) is
  `multiphase.py` +47.0 and `v2_compiled_run.py` +0.1, earlier WOs' (X09-WO5-8). No push.

## X09-WO6 (close-out: ledger, manifest, harvest, CHANGELOG; `sonnet-implementer`, 2026-12-17)

- **X09-WO6-1** *Ledger values.* `evidence/X09/e6778f689f142a854dfb229dad9eb3f0eacb661f/ledger.jsonl`, three rows, outcome `verified` (§9: all (a)
  and A15 pass), `a_failed` and `b_mismatch` empty, reactor `selected_box` "W1", the other two "none" (the field is the
  reactor group's result). Evaluations: thermo `{A10_min_per_state 13, A10_max_per_state 17, A10_budget 20}` (the
  logs record the range, not a per-state table; nothing re-run to get one); route `{A13b_separator_core 16}`; reactor
  `{W1 21, W2 21, inlets 61, runs 2}`. `wall_s`: reactor 2230.456 (the record's `elapsed_s`), route 5.5 (the sum of
  X09-WO3-5's four route timings, 1.8 + 0.2 + 0.4 + 3.1), thermo `null` (no record holds one; a number would be
  invented). Alternative: re-time the thermo group (about a minute). Reversible by: rewriting that row.
- **X09-WO6-2** *Manifest form.* As X11's: `tested`, review `pending`; `case_hash` is the sha256 of
  `benchmarks/x09/reference.json`, `environment_lock_hash` that of `requirements.lock` (ead4edf1, as X11); commands are
  the WO reports' summaries (cited, not re-run), each tagged with its commit. The directory commit is the head before
  this commit (e6778f68), as X11's manifest names the code head. 8 limitations, all harvest class P, 0 non-pass checks.
- **X09-WO6-3** *Harvest.* 8 rows appended at the end of `harvest:`; `HARVEST_SIZE` (132, 1346, 193) -> (133, 1354, 193)
  on this branch's base (E0 merged); the merge into main adds whatever main's own rows add, as X11's did.
- **X09-WO6-4** *CHANGELOG.* One "X09" subsection under Unreleased: pure ammonia, the derived-T route fix (main is
  affected until the merge), the wider box. No v0.7 heading was added.
- **X09-WO6-5** *Acceptance* (thread pins 1, no `-n`, on the close-out tree over e6778f68): `tests/test_t08_w2_support_envelope.py
  tests/test_m07a_harvest.py tests/test_evidence_manifests.py` 861 passed, 19 skipped; `tests/x09` 95 passed; F0 PASS
  (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin.py --check` clean and
  `test_f1_builtin_identity` 6 passed; `t08_support_matrix.py --check` 0 problems, `doc_pages.py --check` and
  `records_legacy_index.py --check` clean; whole-tree `ruff check .` and `ruff format --check .` clean (1641 files).
  Code health: no `src/` file touched by this WO; the branch's rise stands as X09-WO7-8 (CH07).

## X09-FIX (the review's fix round: M1, S1, S2, Q2, Q4, N1-N5; `opus-engineer`, 2026-12-18)

Brief `docs/briefs/LINE07-X09-FIX.md`, review `docs/reviews/X09-review.md`, from 9ffba832. Commits: 0125fce7 (S2
split), 028a2851 (M1, N1), 1ccb0bb0 (S1), 5fd68f99 (Q2, N2, N4, N5), 74ec881e (re-pin).

- **X09-FIX-0** *Premise check.* The review's M1 prescription does not contradict §4 or 64-o. §4 and 64-o refuse
  `saturation_absent` only where no three-root interval exists (P ≥ P_c,EOS, T ≥ T_c,EOS). A saturation below or above
  the box exists and is not refused that way. PH and PS outside the dome take "a one-phase solve in T outside the
  dome" (64-o), on the root stable over the box. PBETA and TBETA get the core's out-of-box error, which `_spec_bracket`
  already gives when the route is off. No STOP.
- **X09-FIX-1** *M1.* `_saturation` records which bracket end an evaluation moved. `_unsaturated` classifies a
  collapse. At a box end that no evaluation moved, with the fixed variable below the record's P_c (T_c for TBETA),
  the result is `_Beyond(above, message)`. `_pure_spec` then takes `_one_phase` over the box on the largest root
  (T_s below) or the smallest (T_s above). `_pure_beta` raises `FlashError(message)`, whose message starts with the
  core's "the spec is outside the box". A collapse inside the box without a three-root point stays
  `saturation_absent`, and one with a three-root point stays "no convergence". New `tests/x09/test_x09_out_of_box.py`:
  copied onto 9ffba832, 18 of its 20 tests fail (M1 14, N1 1600 K, S1 3 on the budget; the supercritical control and N1 140 K pass). All 20 pass
  at the head. Route on/off on the five-component face (T in K, character, evaluations; |ΔT|/T):

  | Case | route (head) | core (route off) | ΔT/T |
  | --- | --- | --- | --- |
  | CH4 PH 1e5 Pa | 300.0, vapour, 13 | 300.0, vapour, 138 | 0 |
  | CH4 PH 5e5 Pa | 300.0, vapour, 14 | 299.99999999999994, vapour, 138 | 1.9e-16 |
  | CH4 PH 1e6 Pa | 300.0, vapour, 14 | 300.0000000000001, vapour, 137 | 3.8e-16 |
  | CH4 PS 2e6 -> 5e5 Pa | 212.19966933476033, vapour, 15 | 212.19966933476033, vapour, 164 | 0 |
  | NH3 PH 10 Pa | 300.0, vapour, 16 | 300.0000000000038, vapour, 65 | 1.3e-14 |

  All of these are within (γ) (`test_fl1_early_union._gamma`), with every discrete field equal. N2 PBETA 1e6 Pa, CH4
  PBETA 5e5 Pa and NH3 TBETA 170 K end in "the spec is outside the box" at β = 0, 0.5 and 1. CH4 PBETA 6e6 Pa stays
  `saturation_absent`.
- **X09-FIX-2** *The out-of-box leg's start and record.* The leg starts where the existing absent fallback starts
  (Edmister's T clamped into the box). Its record is `pure_saturation(<point>, none, <one-phase steps>)`, and
  `iterations` counts the one-phase steps only, as the fallback does. So the N2, Ar and H2 PH answers that took the
  fallback before are bitwise unchanged. Alternative: count the saturation's evaluations in `iterations`. That would
  move those fields. Reversible by editing `_pure_spec`'s non-saturation branch.
- **X09-FIX-3** *S1, and how the margin is read.* `_sat_start` (with `_SAT_MARGIN` = 1e-2) uses P/P_c(record), or
  T/T_c for TBETA:
  - above 1 + 1e-2: `saturation_absent` with no evaluation;
  - within ±1e-2: an out-of-box Edmister seed starts at the middle, as before (the bisection stays);
  - below 1 − 1e-2: an out-of-box seed starts at the box end it lies beyond, so one evaluation classifies M1's case.

  DECISION: the review's "inside that margin" is read as two-sided, so the box-end start is not used within 1 % below
  P_c, where the character test is least reliable. Alternative: one-sided (box-end start up to P_c). Reversible by
  one comparison in `_sat_start`. Answers over a 22-case scratch dump (NH3 registered-like PH/PS/PBETA/TBETA states,
  the fallback cases and the absent refusals) are bitwise those of 9ffba832; only the evaluation counts move. Before ->
  after: N2 PH 1e6 Pa 53 -> 14, Ar PH 4e6 Pa 54 -> 15, NH3 PH 1.5e7 Pa 57 -> 14, Ar 4.6e6 55 -> 16, CH4 PH 6e6
  58 -> 14, H2 PH 1e6 53 -> 14. Absent PBETA/TBETA (NH3 1.5e7 Pa, NH3 420 K, N2 4e6 Pa) 40 to 43 -> 0. In-box states are
  unchanged (13 to 18). Pinned by `test_x09_s1_no_saturation_exits_early` (≤ 20).
- **X09-FIX-4** *S2 and code health.* `_saturation` is split into `_sat_start`, `_three_root_step`, `_one_root_below`
  and `_unsaturated` (the S2 commit by itself is bitwise inert over the dump). `codehealth diff --base main --head HEAD`
  at 5fd68f99 gives `DIFF FAIL ... 4 touched files, debt 711.50 -> 737.60`, against 711.50 -> 759.60 at 9ffba832.
  `multiphase.py` goes 517.8 -> 542.8 (564.8 at 9ffba832), `v2_compiled_run.py` 191.9 -> 192.0, `child_cont.py` 0.0 ->
  1.0. DECISION (rise kept, rule LINE07-CH-1): `multiphase.py` +25.0 over main. Of that, +22.0 is the parameter
  counts of the route's helpers, which take the face, feed, component, form and box (`_pure_spec` 7.0, `_pure_beta`
  5.0, `_one_phase` 3.0, `_unsaturated` 3.0, `_three_root_step` 2.0, `_saturation` 2.0), and +3.0 is `_spec_flash`'s
  cognitive debt from the route's dispatch. A context object for (face, z, k) would cut about 7. That is a signature
  change across six functions, with no numerics in it, and it goes to CH07 as paydown.
- **X09-FIX-5** *Q2, Q4.* Q2: the `flash_face` docstring now states the character tokens and their refusal elsewhere;
  nothing else changed. Q4: `timeout_s` 7560 is kept. For the next variant, take the rate term over stages of at least
  10 pseudo-steps. The 0.819 s rate comes from a one-step round 2 whose time includes setup, and with that rule the
  timeout would be about 2500 s.
- **X09-FIX-6** *Re-pin (one registered re-take, 74ec881e).* `COMPILER_SHA256_PIN` 93fb7943 -> 0c8e9186.
  `tests/test_perf2_reconstruct.py` `X09_MOVED`: F1 cold/replay 97ddf10f -> 8e3d6af0, F5D 667c4287 -> 0a68b70d. PERF
  count samples were run at 9ffba832 and at 5fd68f99 and diffed field by field: the F1 bundle artifacts and the F5D
  certificate document differ in `/model_version` only, plus F5D's `structure` compiler source digest. `x_sha256`
  c57f3626 and 89227638 are unchanged.
- **X09-FIX-7** *Notes.*
  - N1: a test showed a wrong result. NH3 PH at 1e5 Pa with a vapour target at 1600 K answered T = 1600 K, outside
    the box, while the core refuses. `_one_phase` now clamps its start into its bracket, and the case is a
    `FlashError` on both paths. The root index taken at `t` for `t − δ` is kept; no test shows a root count changing
    within 1e-13 T.
  - N2: `tests/x09/test_x09_route.py` spies `multiphase._pure_spec` in the public solve, and A12 asserts
    `pure_saturation(` records for the letdown, valve and compressor.
  - N3: no change. No state is registered there, and no test shows a wrong result. The ±1 % margin keeps the bisection
    near P_c.
  - N4: `adapters/experiments/backends.py:89` is a comment. No digest covers that file (it is not in
    `COMPILER_MODULES`, and the variants' `runner_sha256` hashes the child scripts), so it is changed to
    `M01-S123C-v2`.
  - N5: X09-WO6-1's ledger path is written out in full. `docs/design/X09-reactor-start.md:292` resolves after the
    merge, as the review says.
- **X09-FIX-8** *Acceptance* (at 74ec881e, thread pins 1, through `.claude/skills/line07/run.sh`; log
  `~/.cache/line07/x09fix-accept.log`): `tests/x09` 115 passed (95 + 20 new); `tests/f5` 667 passed, 1 skipped, 13
  xfailed; `tests/f6` 588 passed, 1 xfailed; surface suites 2545 passed, 28 skipped; `test_f1_builtin_identity`,
  `test_doc_pages`, `test_m02_schemas`, `test_m04_study_job` and `test_perf2_reconstruct` 74 passed, 8 skipped; F0
  PASS (M1 50/50, M2-M5 61/61, M6 85/85, M7 52/52, M8 105/105, M9 42/42); `registry_builtin.py --check` clean;
  whole-tree `ruff check .` and `ruff format --check .` clean (1642 files); `x09_fl1_probe.py` `claims OK`. No served
  digest or F0 row moved. Admission: no `coverage.feed` or capability input was edited.

## X09-MM (merge of main at ccaee322 into wp/X09 by regeneration, `opus-engineer`, 2026-12-18)

- **X09-MM-1** *Compiler digest and PERF pins.* `compiler_sha256()` 23b7d596 (main) / 0c8e9186 (wp/X09) ->
  **6fb51d62** (`tests/f6/test_structure_v2.py`; the merged tree differs from main among `COMPILER_MODULES` only in
  X09's `phase/multiphase.py`). Both parents' history kept in the pin comment. Proof: PERF count pilot
  (`benchmarks.perf.run --mode count --pilot`, thread pins 1) at a detached ccaee322 and at the merged tree, 43
  samples each: 1936 equal sample leaves; `x_sha256`, `checks_sha256`, outcome, verification status, refusal code,
  Newton and boundary counters equal in 43 of 43; the count files equal leaf by leaf except `wall_s` and the flash
  `caller` line numbers (`v2_compiled_run.py` 814->828, 1109->1124, 1173->1188: X09's edits shift lines). Over the 600
  JSON artifacts of the two work trees, 325407 leaves equal; differing only timings, paths, `caller`,
  `/model_version` (44, `FSR2-4dc08514026c@314ef961... -> @81f933e8...`), `structural_sha256` (42) and the digests
  that carry them (certificate, canonical and bundle certificate, run-manifest and optimization-manifest hashes). No
  x, value, check, reason or outcome differs. `--compare-counts`: differing host.json (pinned core 2 vs 5, my choice)
  and summary.json (git sha, digests, timings) only. New table `MERGE_X09_MOVED` (F1 cold/replay f346e153 (main) /
  8e3d6af0 (X09) -> 134716c1, F5D 19b2d87d / 0a68b70d -> 74063f7b), first in the chain; `X09_MOVED` folded into the
  chain after `X10G_MOVED`. F4 (legacy) de76bd51 unmoved; x_sha256 F1 c57f3626, F5D 89227638 unchanged.
- **X09-MM-2** *Unions* (main's text first, X09's appended): CHANGELOG Unreleased, decision register (R-1089..R-1091,
  R-1096..R-1099, R-1105..R-1110 then R-1092..R-1095, R-1121; no number twice), `refusals.yaml`
  (`too_few_components` then `saturation_absent`), `support_envelope.yaml` rows.
- **X09-MM-3** *Regenerated.* Message-fixture catalogue sha256 = `CATALOGUE.sha256()` of the merged catalogue,
  a900a7ff (two fixtures); `HARVEST_SIZE` base (132, 1346, 193) + main (2, 10) + X09 (2, 15) = (136, 1371, 193),
  confirmed by the harvest test; `docs/support-matrix.md` re-emitted (`t08_support_matrix.py --emit`, 1564 items, 89
  manifests; `--check` 0 problems); `registry_builtin.py --check` clean without regeneration (registry_sha256
  eec7b884, unchanged from main); `doc_pages.py --check` up to date.
- **X09-MM-4** *Acceptance* (merged tree, thread pins 1, `.claude/skills/line07/run.sh`, logs
  `~/.cache/line07/x09mm-*.log`): `tests/f6` + `tests/x09` + `tests/x11` 834 passed, 1 xfailed (x09 115, x11 86, f6
  634 collected); `tests/f5` 667 passed, 1 skipped, 13 xfailed; surface suites 2554 passed, 28 skipped; harvest,
  doc_pages, m02 schemas, m04 study job, f1 identity, msg tests 233 passed, 3 xfailed; `test_perf2_reconstruct` 32
  passed, 8 skipped (the pinned-digest test ran and passed on x86_64/Haswell); F0 PASS (M1 50/50, M2-M5 61/61, M6
  85/85, M7 52/52, M8 105/105, M9 42/42); whole-tree `ruff check .` and `ruff format --check .` clean (1651 files);
  no conflict marker (`git grep -n '^<<<<<<<'` empty).
- **X09-MM-5** *Code health.* `codehealth diff --base main --head HEAD` at ca196c2e: `DIFF FAIL ... 4 touched files,
  debt 711.50 -> 737.60, 1 failure(s)`, the same line and the same files as wp/X09 before the merge (`--base df7879d6
  --head 8f0f01e6`: 711.50 -> 737.60; `multiphase.py` 517.8 -> 542.8, `v2_compiled_run.py` 191.9 -> 192.0,
  `child_cont.py` 0.0 -> 1.0). The merge adds no debt over main; the rise is X09's own, logged as X09-FIX-4 (rule
  LINE07-CH-1). Seen from wp/X09 (`--base 8f0f01e6`), main brings 52.00 -> 58.00 over 12 files (X11's
  `contract.py`, `local.py`, `records_service.py` +2.0 each), which is main's, not this merge's.
