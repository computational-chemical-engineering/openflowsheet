# LINE07-F4-FR1: fix round after the F4 slice review (F-1, F-2 must-fix; F-3, F-4 should-fix; rulings 1 and 2)

Build lane, `opus-engineer` (numerics: the point solve; identity: water admission). **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` (read it first; it binds you). No push, merge, tag or dispatch, no LLM
session or billed call. **Never use `git stash`.** Budget about 150k context: at the cap commit what is complete, log
where you stopped in `docs/F4_DECISIONS.md`, and end. Commit named paths only, messages prefixed `F4-FR1`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f4`, branch `wp/F4`, HEAD 3d415c2f. The review is
`docs/reviews/F4-slice-review.md` (read it whole; it is the spec of this round). Build log `docs/F4_DECISIONS.md`.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Another agent works in the
f5 worktree (it merged wp/F4 at 1e1242a2): do not touch it.

## Task

1. **F-1 (must-fix)** `material/point_solve.py:100-118`: at a collapsed bracket (midpoint rounds to an end), return
   the bracket end with the smaller |r| and report converged by the registered criterion; extend O-1 and Q1.A2's
   tests to n in {1, 7, 100} mol/s, including (300 K, 1 atm, LIQUID) on l01 and FB-04's inlet at n = 100. Log the
   achieved residuals for every point (as O-1 did).
2. **F-2 (must-fix) and ruling 2**: amend ADR 0063 D2's iapws95 rule (`docs/adr/0063-F4-property-methods.md:52`) with
   the review's clause text: water identified by InChIKey or, failing that, CAS; the record's `molar_mass` must equal
   `iapws95.M` exactly; record it as an amendment section of ADR 0063 (it is Proposed; the amendment is shown on its
   acceptance card), then change `methods/compose.py:316-320` and `material/model.py:284-289` to match. Tests: s05's
   water is admitted and its inlet h matches FB-04's reference (`git show wp/F5:benchmarks/f5/fb04/reference.json`)
   within FB-04's 1e-5 J/kg at n = 100 (the review measured 1.16e-10); l01's water (M 0.01801528) is refused with a
   catalogued code; move the F4 tests that used l01 for composed IAPWS-95 to s05.
3. **Ruling 1**: amend ADR 0063 M2 (i) with the review's clause text (adopting D2's values for `state_definition`,
   `phases`, `flashes`).
4. **F-3 (should-fix)**: production code applies the shift through the one implementation (`shift_flow` /
   `shift_derivatives`), keeping Q2.A7's +0.0; the Q2.A1 and A7 tests then exercise the production path.
5. **F-4 (should-fix)**: the Jacobian check covers PH, PS and the molar and extensive kinds, with an error scale that
   excludes the elemental shift (state the scale).
F-5 is for SL-11 (no action here); notes F-6 to F-9: log each as acknowledged.

## Acceptance (judged on this alone)

1. The new n in {1, 7, 100} tests pass, including the two review failures; O-1 residuals logged.
2. s05 admitted and FB-04's inlet h within 1e-5 J/kg (number printed); l01 water refused with its code.
3. ADR 0063 amendment text for D2 and M2 (i) committed in one isolated commit.
4. F-3 and F-4 done; `tests/f4` pass; `test_m2_bitwise` 606 floats and the 13959-float point check unchanged.
5. F0 PASS (nine checks); surface suites pass; any registry or catalogue move registered (I8; a served-digest move:
   stop and ask); ruff, ruff format --check and mypy clean on touched files. Tree clean.

## Stops

As the rules; plus: an F0 move; a served-digest move; a legacy value changing; a must-fix the code cannot meet.
