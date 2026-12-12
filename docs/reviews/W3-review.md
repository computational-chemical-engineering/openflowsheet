# W3 review (design lane, `reviewer`): wp/W3 at e17c49e4 and wp/W3-D4-1 at 54b6cfce

Brief: `docs/briefs/LINE07-W3-reviewer.md`. Authority: `docs/derivations/W3-round1-rulings.md` §8-§10, §13-§15.
Code read only; no test was run by the reviewer. Numbers quoted are the build log's (`docs/W3_DECISIONS.md`).

## Verdict

**wp/W3: merge-ready after one must-fix (M1).** **wp/W3-D4-1: merge-ready (under card A or C) after S1 is ruled
and S2 is done.** No finding moves a released number; M1 and S2 touch no VERIFIED path.

## Must-fix

- **M1 (D2-Q5: yes, something certifies through the reopened points).** `contract._restart_opening`
  (`phase/contract.py:951-974`) returns terminal `CHECKPOINT_INCOMPATIBLE` after `_reopen` (`:917-948`) has already
  run `model.open` on the changed points before the raise (`material/model.py:539-569` mutates `_signatures`,
  `_faces`, `_tracked`, caches), and possibly `_reseed`/`_open_routing` on the problem. Then: (a) `certify` runs for
  every outcome (`v2_compiled_run.py:1625`); its check (2) evaluates every point through `solver_model` at
  `result.x` and compares `solver_model.signature(point)` (`verify/v2_certificate.py:321-325`). That call sits
  **outside** the `try` at `:311-319`, so a reopened point that refuses at the old attempt's `x` raises an untyped
  `DomainError` out of the run, which is the escape W3-R1-2 closed. (b) `solution-state.json`'s `state_points` render
  `model.signature(pid)` (`v2_compiled_run.py:1638`): the reopened set beside an `x` of the frozen set. (c) The
  `observations` loop (`contract.py:480-483`) can add `amount:` keys read through the reopened routing after a
  `vanishing_slot` conversion. Reachable: HR φ 0.01 on wp/W3 without D4-1 is this path (reopen refuses D#drum), so
  under card B a registered run's artifacts carry it. Minimal correction (the §13.7 default): snapshot the model's
  per-point opening state (and the problem's `labelled`/routing/forms) before `_reopen` and restore it on the
  `DomainError` branch; one test: a forced reopen refusal leaves `model.signature` of every point at its frozen value.

## Should-fix

- **S1 (needs a decision, design lane; R1-4 x D4-1 composition).** `_Run.blocked` builds `x̂ = result.x + d`
  (`contract.py:714`) on the linear path. On a cyclic problem with D4-1 the line search walks the enthalpy-flow
  path, so x̂ carries exactly the invented ĥ of §15.2 (HR φ 0.01: ĥ_D −2.99977e6 against −302886 on the path) and
  the kernel check at P (`:726`) flashes there. Failure mode: the conversion is refused (`None`, the old terminal
  block) or accepts a set read at an invented state; no false success, a lost or wasted attempt. Latent: no
  registered case reaches it (HR's φ 0.001 blocker `h5@mixed~n[EDC]` is not a slot amount, and HR now converges).
  I would rule: when the problem has a `trial_map`, x̂ := `trial_map(x, d, 1.0, x + d, ())` before L's outlet is
  zeroed (one sentence in §15.4, one line in `blocked`).
- **S2 (G-D4b's "only" is not pinned).** `test_d4_2_phi_0001_is_unverified_by_conditioning_only`
  (wp/W3-D4-1 `tests/w3/test_row5_hr.py`) asserts UNVERIFIED and exactly one `rank_limitation`, but not that
  nothing else could make it UNVERIFIED (an `unsupported_check` limitation would pass it). Add: every other
  limitation's kind is `near_threshold` (the log has five).
- **S3 (card B only).** On wp/W3, `test_r5_a12_closed_form` is one strict xfail over all three φ, so A12 [0.1] is
  never asserted (a hidden pass). Moot under A or C (D4-1 removes the xfail); under B parametrize A12 by φ.

## Rulings per item

1. **Phase logic.** R1-4 `blocked`: **sound**; steps 1-4 of §8 as written (single (P, L), kernel agreement at x,
   outlet-only zeroing with the port check, bound check, family multiset), the restart goes through the unchanged
   gate and `_reopen`, so residual and Jacobian of the next attempt are the reopened set's at its own opening.
   `NewtonResult.blocked_direction` is `repr=False, compare=False` and Z*-zeroed by `_blocked_direction`
   (`newton.py:1070-1087`), as W3-R1-4-2 states. D3-1b seed (`multiphase.py` `_newton`): **sound**; when nothing is
   bare `u` is the same `np.log` of the same values, −0.0 is bare exactly where the old code took −inf, and the
   seed changes only the start, so every evaluating path (residual and Jacobian alike) sees the same function.
   D4-1 trial map: **sound against §15.4**; the map acts after `_trial_point` at the one trial site
   (`newton.py:800-805`), `_accept` keeps the mapped point (`:905`), rejected trials, wall candidates and digests
   carry it, and the carriers' tangent at α = 0 is d, so Armijo keeps its meaning. Caveats: S1; and a **note**: the
   path is continuous at α = 0 only where `x` already satisfies the copy pairs (at an opening that violates one,
   the target jumps to its source at every α; a full Newton step fixes linear copy rows anyway).
2. **The certificate.** R1-5b/R1-5c: **sound**. `_near` is applied at C = 1 and C > 1
   (`verify/phase_check.py:355, 581`), `grade` reads `margin` first (`verify/verdict.py:240-249`), and the entry
   names the claim's tm_min and τ_tm as §14.3 rules. Local `TAU_TM`: **sound** as an independence guard; the
   verifier has owned this constant for its own witness rule since before W3 (`phase_check.py:129-130`, used at
   `:704`), and the margin reuses the verifier's own threshold. Drift is unpinned: **note**, add one test
   asserting `verify.phase_check.TAU_TM == phase.stability.TAU_TM` (a test may import both).
3. **Build decisions.** W3-R1-4-4: **sound** (the hook reads under the frozen set; `decide` carries it).
   `amount:` from the blocked hook (adc14b64): **sound**; its only residue is M1 (c). W3-R1-8-1: **sound**
   (a certificate-time fresh compile cannot refuse what the first compile admitted, same inputs). R1-5b-F1:
   **sound**, closed by R1-5c. R1-5b-F2: **sound** (a flag read from the claim only adds a caution). W3-D3-1b-F1:
   **sound**; zeroing Z* is the exact step, so R1-4-2 stays. D4-1-1 (`getattr`): **sound**. D4-1-2 (no carrier
   for an uncarried or shared point ĥ): **sound**, falls back to the linear trial. D4-1-3 (`fsum`): **sound**, it
   is §15.4's "as `_mass`". D4-1-4: **sound** apart from S2.
4. **D2-Q5.** Yes: see M1.
5. **Verification.** PB and HR assert against the panel generator's 50-digit references and the A12 closed form,
   with A17's negative control graded failed: these are independent expectations. R1-4's converted cells pin
   structure (one phase on the one-phase side, vanished outlet exactly 0.0, closure stable) plus probe numbers
   (regression only). Strict xfail hiding a pass: S3. Re-pins: each is traced in its commit to a decision or a
   ruling (catalogue digests c18d8250, 50470552, 63b27bef; the seven f5 ids to §14.1; R1-8's two tests to §7).
   **Note:** C10's `result.x` is bitwise equal with and without the map (D4-1 log), which suggests the map never
   moves a C10 trial; G-D4c then holds vacuously, and HR is the only case that exercises the path.

## Notes (no action required)

- The D4-1 map amplifies Ḣ-errors by ṁ0/ṁ_t on a carrier the step shrinks (dm < 0), the mirror of the overshoot
  it removes for growth; halving bounds it (factor 2 at α = 1/2). Every measured case grows the recycle. A
  falsifier for 0.8: a cyclic start that over-estimates the recycle (D4-Q6 class).
- wp/W3-D4-1 is based on 1f44bd6d, not e17c49e4; its merge into wp/W3 conflicts in `docs/W3_DECISIONS.md` only
  (both sections kept). The merged head (D4-1 with R1-5c) has not been tested: run tests/w3 there.
- `test_d4_1_verified_in_one_attempt` asserts wall ≤ 60 s (30.5 s locally at φ 0.01) on every CI leg.

## Not established by this review

No run by the reviewer; every number is the build log's. Not read: the 63-file src diff outside the items above
(std units, registry, records, `reactivation.py`, `cubic_pr.py`, `v2_certificate.py` beyond check (2),
`material/model.py` beyond `open`), the F6/X08 content that rides on wp/W3, W3-R1-1/-3/-7 code paths, mypy.
Whether HR φ 0.01's reopen left a point reopened before the raise (M1 is a code-read fact, not a measured one).
Whether the D3-1b seed fires in tests/f6 (the counter covered f5, x08, w3; F0 and f6 counts are unchanged).
