# LINE07-D08-S0: F7's three open rulings (SQ-F7-3, -4, -6) and TX's cases brought in line

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (cores: every script through `~/.cache/line07/light.sh`). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08f7`, branch `wp/D08-F7` (at main 0ad38481 or later). No change under `src/`; scratch in `~/.cache/line07/d08s0/`; environment `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`; the built F6: worktree f6wo7, read-only.

**Read:** `docs/design/F7-refresh.md` sections 3.2, 3.3, 3.7, 6 (its SQ table) and 8; `docs/derivations/TX-registration.md` (cases, TXR-F1, TXR-F2, O-TX1); `foundation-rulings.md` Q5.R9, Q1.R10, Q1.A10 to A13; `docs/reviews/F7-refresh-review.md` for M5.

**Rule each, with the state equations, one falsifier run, and numbered assertions:**
1. **SQ-F7-4, the controller law.** Decided by the orchestrator, for the user's signature on ADR 0066's card: **back-calculation**, since two agents found on their own that the frozen integral can have no admissible regime on the way back (TX-7S; TX-9 at tau_i = 100 s) or chatters (116 to 4246 switches). You fix
   its exact form (tracking time and its default, both limits, setpoint step, reverse action, `law: p`), show that a regime exists at every state (existence and uniqueness, or the counterexample), that its steady limit is F6's three regimes, and the consistent start in saturation. Write the amended last sentence of Q5.R9.
2. **SQ-F7-3, a watch function that starts at an event** (its value is zero at the start of a segment): the rule, direction, tolerance, and what happens at a grazing contact and at two events in one step.
3. **SQ-F7-6, the drum's valve and outlet laws, and the level:** the smallest set that carries TX-4, TX-5's drain and TX-9: equations, regularisation at zero flow and at zero pressure difference, the level from volume and shape, sign conventions. **Solve the example of section 3.7** once with a script of your own (it has
   never been solved), and compare with TX-9.
4. **TX-registration.md brought in line:** back-calculation is the primary law (TX-7B, TX-9B), the frozen rule stays as a documented counterexample; TX-5's refill moves to X26 with its reason, the drain stays. The generator's `--check` passes; no reference value changes silently.

**Deliverable:** `docs/derivations/F7-rulings.md`, the edited TX registration, small edits of `F7-refresh.md` and `docs/briefs/F7-ADR-card.md` where they now say "open"; committed on the branch (named paths; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). No push. No em dashes. Budget 150k. **Report (at most 250 words):** each ruling in two sentences with its falsifier's number; the solved example against TX-9; what the card must change; what is still open.
