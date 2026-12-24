# LINE07-D08-F7-CHECK: derivation check of the F7 rulings (controller law, watch function, drum outlets)

Design lane, `derivation-checker`. Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (cores: every script through `~/.cache/line07/light.sh`). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/d08f7c`, branch `wp/D08-F7-CHECK`. Scratch in `~/.cache/line07/d08f7c/`. You did not write the text. Do not spawn sub-agents yourself.

**Why now:** ADR 0066's card is filed after this check, so that nothing the user signs changes afterwards. The rulings are unreviewed; their own generator (`f7_rulings.py`, 38 claims) has the same author.

**Read:** `docs/derivations/F7-rulings.md` (all). Originals behind it, by section: `docs/design/F7-refresh.md` 3.2, 3.3, 3.7 and 6; `docs/roadmap/foundation-rulings.md` Q1.R8, Q1.R10, Q1.R11, Q5.R9;
ADR 0007 D2.2; `docs/derivations/TX-registration.md` (TX-7, TX-9). Write your own code for what you test; do not reuse `docs/derivations/scripts/f7_rulings.py` or `tx_reference.py`.

**Claims to check, each re-derived and attacked with its cheapest falsifier:**
1. **1.2, pv fixed by the differential columns:** `out` and `dr/dt` single-valued and Lipschitz for both actions and every tau_t > 0; exactly one solution; no sliding; "du/dt is the same on both sides, so an output that crosses stays crossed".
2. **1.2, pv depends on out:** the fixed-point argument; uniqueness exactly under K dpv/dout > -1; whether the tie rule (held regime, then `tracking`, then the saturated one that closes) always returns a regime, also with several closing.
3. **1.3:** the rest points are Q5.R9's for every tau_t > 0, both actions; one rest point under negative feedback; the claim that the frozen integral makes every state beyond the limit a rest point.
4. **1.4 and 1.6:** the start rules; S1 to S8 by hand, signs of the `direct` rows and of the saturated rate included.
5. **2, rules 1 to 3:** find a function (condition or crossing) for which the rules fire falsely, miss an event whose function stays past zero to the end of the step, or do not end. Try: a function that falls, rises and
   falls inside the trial interval; noise of the size of the band; `h` close to the smallest step; two functions in one group; the exception for the crossing that has just fired; functions that read algebraic columns. Is the choice of c_p safe?
6. **3.1:** the outlet rows' rank at F_q = 0, at P = P_q, at u = 0 and with R_q empty; the reversal condition on F_q rather than P - P_q; "under a valve the content never reaches zero".
7. **3.2:** the sign of the new phase's growth in the table's four numbers (at least the liquid case, -1.84 against +0.660, with your own property calls), and the claim that a level loop with `out_min: 0` avoids the slide.
8. **4:** does each proposed text say what the ruling says, and does the sentence it replaces read as quoted in the original?

A statement about a source must be what that source says, not an abstract or a summary of it. "Not found" is not "absent": say what you searched. Say how many statements you checked, of about how many, and which you could not decide.

Verdict per claim: HOLDS, HOLDS WITH CONDITIONS (state them), or FALSE (counterexample with its number). Per finding: must-fix before the card, or may follow in the build of F7.
**Deliverable:** `docs/reviews/F7-rulings-check.md`, committed on the branch (named path; trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`). No push, no edit of the rulings. No em dashes. Budget 150k; at the cap commit what is complete and say where you stopped.
**Report (at most 250 words):** the verdicts, what must change before the card, what you did not check.
