# LINE07-F4-WO4a (SL-08): MaterialModel, the point solve, scales (split of ADR 0063 WO4)

Build lane, `opus-engineer` (numerics: the per-point solve and its Jacobian). **Do not spawn sub-agents yourself.**
Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch, no LLM session or billed
call. Budget about 150k context: at the cap commit what is complete, log where you stopped in `docs/F4_DECISIONS.md`,
and end. Commit named paths only, messages prefixed `F4-WO4a`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4`, branch `wp/F4`, HEAD 55c7a595 (F4-WO1, WO2, WO3
PASS; read `docs/F4_DECISIONS.md` first, F4-WO1-1 to F4-WO3-8; `registry_sha256` c4588881...). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## Specification

- `docs/derivations/LINE07-slice.md`: §4 row SL-08 and its detail bullet (lines ~176-179): `material/model.py`
  (`MaterialModel.state_point`, one CasADi callback per composed method, block-diagonal Jacobian, the exact per-point
  cache of ADR 0063 D7), `material/point_solve.py` (decision D-S3: single-phase points have one solver),
  `material/scales.py` (D6), the `solve-policy` members `scales["specific_enthalpy"]` and `energy_check`,
  `entries_read`. The `phases` argument is given explicitly (one phase); discovery arrives with SL-10. **Not here:**
  `material/boundary.py` (F4-WO4b, later). Read §3 D-S3 and §2 invariants.
- ADR `docs/adr/0063-F4-property-methods.md` D6 (:121), D7 (:131), Exit tests E-F4-4 (Q1.A1, A2; O-1 measured:
  report the achieved PH residual) and E-F4-5 (S7: Δf h° + 1e6 J/mol on a non-reacting component leaves every scale,
  step bound and verdict unchanged). Q1 assertions verbatim: `docs/roadmap/foundation-rulings.md`.
- The FB-04 registration (`wp/F5` 3d4196d2, `docs/derivations/FB04-registration.md`, its open question O4): F4's O-1
  report should measure the solve floor; include the FB-04 inlet state (623.15 K, 3.0 MPa, water) among O-1's points.
  Use l01's H2O for composed IAPWS-95 (the s05 record question is open for the F4 review; do not resolve it).
- I8: a new schema value or built-in descriptor registers its registry and digest moves in this WO (old and new
  hashes in `docs/F4_DECISIONS.md`); a served-digest move takes register number and chain link id from the
  orchestrator: **stop and ask** before adding a chain link. An F0 move is a stop.

## Acceptance (judged on this alone)

1. `tests/f4/test_material_model.py`, `test_scales.py`, `test_entries_read.py` pass: Q1.A2; E-F4-5's scales and step
   bounds unchanged under the +1e6 J/mol shift (bitwise); `entries_read` equals the records read at the state.
2. O-1: the achieved PH residual at each measured point logged in `docs/F4_DECISIONS.md` (max, and at FB-04's inlet).
3. A derivative check of `state_point` (the Jacobian against a central difference, relative 1e-6 or the measured
   floor, stated) on one point per composed method.
4. F0 PASS (nine checks); `test_m2_bitwise` 606 floats; surface suites, `tests/f4`, F1/F2/F3 tests pass; registry
   and digest moves registered; ruff, ruff format --check and mypy clean on touched files.

## Stops

As the rules; plus: an F0 move; a served-digest move (ask first); a Q1 assertion not met as written (report the
number; do not loosen it); a need for `material/boundary.py` or for phase discovery.

## Report

Commits; per acceptance item the line with numbers; O-1's residuals; registry/digest moves; F0; DECISIONs; what is left.
