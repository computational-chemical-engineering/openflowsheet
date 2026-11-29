# LINE07-V17C3-R: one reviewer pass on wp/V17C3 (WO-1 to WO-5) before the merge and the spend card

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Review
only: write one review file and commit it; no other edit; no LLM session, canary, campaign session or billed call; no
push. Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116). Budget about 200k context.
Report at most 25 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 10be2438 (from main
11da877b; `git log --oneline 11da877b..HEAD`). Specification: `docs/derivations/V17-c3-registration.md` (75864a47;
review `docs/reviews/V17-c3-registration-review.md`). Build log with every number: `docs/V17C3_DECISIONS.md`.
Orchestrator's judgments: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md` (entries 2026-11-29 V0 to
WO-5). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`.

## The question

Does `wp/V17C3` implement the registration faithfully, so that a billed campaign run with it gives a result G17 can be
judged on, and can it merge into `main` without harming anything else? Judge in particular:

1. **The design-lane readings the build lane took** (each must be ruled: adopt into the registration as an erratum,
   or change the code):
   a. FX-14 read as "no *registered* solve policy" (WO-3; bundle members of kind `solve_policy` exist in T03, T07,
      T08, T09 fixtures);
   b. CAN-c1 (e) and A23: an outside tool_use counts as a deferral step unless the client refused it ("No such tool
      available"), because v17-c2 V17-T01-1 holds such a refused `Write` (WO-5, `c3_checks._deferral`);
   c. the scorer's double-match resolution by session task (WO-2);
   d. `mcp-http` in-process through `ASGITransport` rather than a socket; transport `mcp` renamed `mcp-stdio` (WO-4).
2. **Release machinery touched by this branch**: `scripts/m07a_rc.py:653`, `scripts/t08_rc.py:1462` now take the
   G16-b count from the reference document (40 under rrc/c2, 55 under c3), and `CARRIED_SURFACE_REFERENCE_PATH` points
   at the c3 document. What does that change for the 0.7.0 RC (step 8), and is it safe for released records?
3. **Measurement validity**: A15 (60 old runs re-score byte-identical), A12 (T01-T10 fixture digests equal to c2's),
   A23 (tool loading), A21 (refusal before any run directory), A28 (product bytes equal to the v0.6.0 tag's; the tag
   now exists, `v0.6.0^{}` = a663d951). Spot-run what you doubt.
4. Anything that would make a spent campaign uninterpretable, or a test that passes without testing.

## Deliverable

`docs/reviews/V17C3-build-review.md`: findings F-n, each must-fix / should-fix / note, with `file:line` and the fix;
the rulings on 1a to 1d; a closing line "ready to merge and to ask the user for the campaign: yes / yes after
must-fixes / no". Commit only that file on `wp/V17C3`, message `V17C3: build review (reviewer)`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report (at most 25 lines)

Must-fix list; rulings 1a to 1d; the release-machinery judgment; should-fix count; the closing line; the commit sha.
