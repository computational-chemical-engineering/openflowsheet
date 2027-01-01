# X27-REVIEW1: design review of WO1 and WO2 (`reviewer`)

Worktree `.claude/worktrees/x27`, branch `wp/X27`. Object: the code of WO1 and WO2 (`git log ce0c6c65d..HEAD`) against `docs/design/X27-external-models.md` and ADR 0084. Log: `docs/X27_DECISIONS.md`. Context 250k tokens, hard stop. You repair nothing. Do not spawn sub-agents yourself. Do not push.

Questions, in this order:
1. Does the unit block enter the rows, the Jacobian, the certificate and the replay as one function at one state? Is the sign rule for a connected duty (X27-WO2-3) right?
2. A row's tolerance and a block are in no identity document (X27-WO2-4). Is it enough that the unit's declaration must cover them, and what must WO5 then test?
3. A row tolerance per row: can it loosen a check of a unit that is not external? Is the verifier's number the solver's?
4. Does the loader refuse what the note's R1 to R8 say, and nothing that the note allows? Settle the two open points of WO1: two or more constant sets without a default, and one number or one per row for the three of section 5.2.
5. Refusal codes: `construct_unavailable(unit_block:...)` or a code of its own?
6. Which test would pass although the code is wrong?

Product: `docs/reviews/X27-review1.md`, at most 120 lines: must fix, should fix, and what you checked of about how much. Report 200 words.
