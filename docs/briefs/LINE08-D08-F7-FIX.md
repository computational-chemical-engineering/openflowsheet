# LINE08-D08-F7-FIX: the F7 rulings corrected after their derivation check

Design lane, `specifier`. Rules: `docs/LINE08_RULES.md` (and through it `docs/LINE07_RULES.md`; every script through `~/.cache/line07/light.sh`, one at a time). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08f7c`, branch `wp/D08-F7-CHECK`. Scratch in `~/.cache/line07/d08f7fix/`. Do not spawn sub-agents yourself. Budget 130k; at the cap commit what is complete.

**Task.** Correct `docs/derivations/F7-rulings.md` by the check `docs/reviews/F7-rulings-check.md`, and carry each change into `docs/design/F7-refresh.md` (the clauses of Amendment 1 and section 3.2 that repeat it) and the card text
`docs/briefs/F7-ADR-card.md`. The user signs that card, so nothing it covers may change afterwards.

**Settled, do not reopen:** R1's law and its default `tau_t = tau_i` (card default 7); the outlet laws of R3; first order as internal step loop. The orchestrator has confirmed W-a by hand.

**Must be closed (the check's findings, each with its counterexample as a registered case):**
1. T-1: the exception for the crossing that has just fired, in section 4's clause for Q1.R10.
2. W-a and W-b together: rule 3's test. The check's one-line repair (halve on until a trial is above delta or the length is at or below c_p) settles W-a but not W-b, where repeating the rule below a capped c_p still misplaces 712 of 4000.
   Settle one test with an end, a bound on the solves, and a stated class of functions for which it is right; outside the class say what happens. Prefer a simple rule with an honest limit over a complicated one. A function whose end value is within a few hundred delta may be
   declared outside the class if the consequence is stated.
3. W-c: a crossing that a group moves from in band to `below`.
4. W-d: the promise, with its condition on the opening of the step and "past its band".
5. W-e, W-f, W-g, W-h: tolerance sentence, `below` with memory for a crossing, the missing branches (refused trial at c_p, one-sided and yes/no functions, an end for the halving), the band against the corrector's tolerance. They were marked "may follow"; they are done now, since they are text of the same rules.
6. T-2, T-3, C1 to C4, C6, C7 (state the conditions; the parameters of the liquid case), FR-1 S3, FR-9, and the "9961 of the others" sentence. The card names the change to Q1.R10 beside those to 9.6 and Q5.R9.

If you find a finding wrong, say so with the number that shows it; do not adopt it.

**Generator.** `docs/derivations/scripts/f7_rulings.py` and its JSON follow the corrected rules: the eight registered functions keep their results; add the check's counterexamples (W-a both, W-b, W-c, W-d, W-e, W-f) as registered cases, and a random family with roots at h/2^k and end values
near delta. The mutation control: the old rule 3 fails the new cases. `--check` passes. No value of a case that is not concerned moves; list any that does.

**Acceptance.** `f7_rulings.py --check` and `tx_reference.py --check` pass; every finding of the check has one line in a new section 8 of the rulings (closed how, or rejected why); section 5's assertions updated (FR-7 names the new cases); no em dashes. Commits by named path with the trailers
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No push.
**Report (at most 250 words):** the test you settled on and its class, the failure counts before and after on the families, findings rejected, what the card now says differently, what is still open.
