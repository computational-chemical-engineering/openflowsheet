# LINE07-V0f: fix round on the v17-c3 registration (the V0r review's must-fixes and should-fixes)

Design lane, `specifier` (fresh; not the author). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` (read it first). Edit one file, `docs/derivations/V17-c3-registration.md`, and commit it; no
code, test, harness or record edit; no billed run, no LLM session, no push. Never read or touch `~/.config/procsim/`;
never copy the V17 login token (R-116). Budget about 120k context. Report at most 20 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 5913df36. The
registration (33e59e19) and the review `docs/reviews/V17-c3-registration-review.md` (5913df36). Read the review
whole; read the registration by section (`grep -n '^#'`).

## Do

1. **Must-fix F-1, F-2, F-3** exactly as the review states them (sections §4, §6, A21, A22, A23, WO-5, CAN-c1).
   F-1 adopts the review's T10 ruling with its counts (18 of 18 "unsupported" on items 4-6; item 7 failed in 5 of 6
   runs; item 7 and the footer byte-identical) and the item 5 vs 4'/7 reasoning; the verdict also reports T01-T09
   beside v17-c2's 24 of 27.
2. **Should-fix F-4, F-6, F-7** as the review states them.
3. **F-5, decided by the orchestrator** (`docs/LINE07_DECISIONS.md`, 2026-11-29 V0r entry): T11 stays in the zero
   terms; they are reported and gated at 0 over the 30 runs of T01-T10 and over T11's 3 runs separately.
4. **F-8, decided by the orchestrator:** the campaign runs at the v0.6.0 tag (created by the 0.6.0 release before any
   V1 session); §2 names the tag and, as its fallback, the commit the tag points at. Do not pin the merge commit.
5. **Notes F-9 to F-12:** apply F-9 (A8 wording), F-10 (a tie rule for Q3's fallback), F-11 (record what `explain`
   shows for T03's job), F-12 (correct the assertion count everywhere it is stated).
6. Add a short "## Review applied (V0r, 5913df36)" section at the end listing each F-n and where it was applied.

Commit only the registration, message `V17C3: registration fix round (V0r F-1 to F-12)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Stops

A must-fix that cannot be applied without a billed run or a new derivation; a fix that would ease a task (R-115).

## Report (at most 20 lines)

Each F-n: applied where (section), or why not; the new assertion count; the commit sha.
