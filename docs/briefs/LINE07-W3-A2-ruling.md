# LINE07-W3-A2-ruling: W3-R1-5's near band against STAB1.A2 at the vanishing state (one design ruling)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. One question, one ruling.
Write the ruling and the amended text only; no production code, no test edits, no push. Budget about 60k context.
Report at most 20 lines. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head
bcfc91c0. Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Question

After main (STAB1, ADR 0064 Amendment 5) was merged into wp/W3, two registered rules disagree at one state. Which
text is amended, and to what?

## Facts (measured; finding W3-MM-F1, `docs/W3_DECISIONS.md:1088-1100`; reproduced by the orchestrator)

- Test `tests/f5/test_stab1_coverage.py::test_stab1_a2_stable_side_and_the_vanishing_state` passes on main 9561e431
  and fails on wp/W3 at its last line: `assert not found.near_threshold and abs(found.tm_min) < NEAR_BAND[0]`.
- State: `tangent_plane` with the method of WH-340, water/hexane, C = 2, z_W = 0.001, p of WH-340, T = the bubble
  temperature T_b = 338.48944836399 K (`docs/derivations/STAB1-trial-coverage.md`, "The vanishing state"), one active
  FLUID phase at z. Result `pass`; job 2 gives tm_min = -1.1102230246251565e-15 (reference -1.34202e-16); the
  preceding assertion |tm_min| <= 1e-12 passes.
- Code: `src/openflowsheet/phase/stability.py:433` `near = tm_min is not None and abs(tm_min) <= NEAR_BAND[1]`;
  `NEAR_BAND = (1e-9, 1e-7)` at :172 with the comment :168-171 ("tm_min's decision is its sign (threshold 0, τ_tm its
  tolerance), so the flag is |tm_min| <= NEAR_BAND[1] and the band contains 0 (rulings §4)"). Main's line equals the
  merge base's; W3 introduced the change.
- Rule 1, W3-R1-5 (`docs/derivations/W3-round1-rulings.md` §4 and §14.3 D3-3): near at C > 1 := |tm_min| <= 1e-7;
  the band contains 0 because tm_min's decision is its sign; "R1-5 stops on any such flip (U-1)". W3's
  `tests/w3/test_row5_hr.py` near-threshold clauses depend on it and pass.
- Rule 2, ADR 0064 Amendment 5, claim STAB1.A2 (`docs/adr/0064-F5-phase-equilibrium.md`, grep "A2" in Amendment 5;
  `docs/derivations/STAB1-trial-coverage.md` claim A2): at this state "`pass`; job 2 runs and sets tm_min,
  |tm_min| <= 1e-12 ...; not `near_threshold` (|tm_min| < 1e-9, Q5.R3's band)", written against the old band with a
  lower edge at 1e-9.
- Context: Q5.R3 / ADR 0007 D2.4 define the near-threshold band; at the bubble temperature the state lies on the
  phase boundary (an incipient phase with tm = 0 in exact arithmetic).

## What to decide

Which rule states the intended semantics of `near_threshold` at a state whose tm_min is zero to round-off; amend the
other (ADR 0064 Am. 5 A2 text, the STAB1 derivation's claim A2, or W3-R1-5's definition) with the exact replacement
text and the test assertion it implies, stated as text for the build lane to apply. Say whether any other registered
claim or pinned number moves (grep STAB1 claims and `tests/f5`, `tests/w3` for `near_threshold` and `NEAR_BAND[0]`).
Record DECISION W3-A2-1 in `docs/W3_DECISIONS.md` and, if ADR text changes, the amended ADR text as Proposed.

## Report (at most 20 lines)

Head SHA, the ruling in two lines with its argument, the exact assertion(s) to change (file, line, old, new), other
claims affected (or none, with the grep), and whether the change needs the user's card (an ADR amendment does).
