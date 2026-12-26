# LINE08-TX-FIX: the review's findings written into the TX design and ADR 0083, and the user's card

Design lane, `architect`, a text round: no new design. Worktree `.claude/worktrees/d08tx`, branch `wp/D08-TX2` (head 9092c2f92). Do not spawn sub-agents, do not push. **Plan 100k tokens; at 160k commit and stop.** Rules: `docs/LINE08_RULES.md` in worktree d08f7c.

**Read** `docs/reviews/LINE08-TX-review.md` whole, then only the sections of `docs/design/TX-design.md` and `docs/adr/0083-TX-transient.md` that a finding names. **Ruled by the orchestrator: every finding M1 to M5 and S1 to S9 is accepted, with the reviewer's smallest change,** and with these choices:
- **M1:** a history row holds the time since the last restart; global t for inputs, stops and output. State what a restart at a large t does to the sum (rounding once per restart) and what the checkpoint stores. Keep a typed end for a length that is still too short, with its number.
- **M2:** WO1 gets section 2.5 at t_0 and at an input breakpoint, the loop's part of `stepper.py`, the running closure; so TX-1 stays in it. Give the new size; if above 280k, split it and say where.
- **M3:** the norm is the largest of the mean-square norms per unit instance; connections' columns belong to the unit they leave (say what holds for feeds). A problem without units is one block.
- **M4:** the certificate checks every accepted step's balance rows with coefficients of its own, 1e-9 of rule 3's bracket times a; without stored steps it says that this was not checked. Fix the exit tests: a trajectory made with a and w 1 % off must fail. Say what one evaluation per step costs beside the solve.
- **S1:** the band's number is a policy member, 1e-11 for rtol <= 1e-6; above that, the measured noise with a margin of 10, as a formula in rtol.
- **S2:** all three additions. **S3:** choose the gross the product already keeps unless it hides a defect that A7 sees; then say so.
- **S8:** split WO2 as proposed.
The review's note on k + 1 against k + 2 steps: keep ours, say so. Every other note: nothing to do.

**Then the card,** `docs/briefs/LINE08-TX-CARD.md` in this worktree, for the user, who builds process models and does not read ADRs: at most 60 lines. What it is; the ledger rule he signed and what replaces it (the sentence of the R2 round, checked against the text); what "verified" will and will not mean for a run in time; the unit with its own time integration (M5, a to c); the instant of an event (A3: the number in seconds); the default accuracy and what it means; what 0.8 leaves out (section 5 and default 5). One question with options A accept (recommended), B accept with changes written on the card, C do not accept; what happens without an answer; one exact action sentence per option, naming ADR 0083, the replaced sentences of ADR 0066 A-8, ADR 0008 D2.3 and the registration's TX-A3. Say "the user", no first names, no internal labels in the running text. No em dashes.

One commit for note, ADR and register rows, one for the card, prefixed `LINE08-TX-FIX`, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`, named paths. No runs are needed; if a number is missing, say so in the text instead of guessing.
**Report (20 lines):** per finding the line where it now stands, anything you could not write as ruled, the size of WO1 and the new table of work orders in one line each.
