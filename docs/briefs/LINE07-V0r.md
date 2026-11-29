# LINE07-V0r: review the v17-c3 registration before the build lane and the user's spend card

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first). Review
only: write one review file and commit it; no edit to the registration, code, tests, harness or records; no billed
run, no LLM session, no push. Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116).
Budget about 150k context. Report at most 25 lines.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/v17c3`, branch `wp/V17C3`, HEAD 33e59e19. The
document: `docs/derivations/V17-c3-registration.md` (7966 words; read by section, `grep -n '^#'`). Its authority:
`docs/derivations/T07-v17-tasks-spec.md` (by section; Amendment R6, ruling rounds 3 and 5), register R-111 to R-116
(`docs/decision-register.md`, search "## R-11"), `docs/reviews/T07-verdicts.md`. Harness
`benchmarks/t07/v17/{harness,fixtures,reference,scorer,preflight,export}.py`; records `benchmarks/t07/v17/runs/`.

## The question

Is the registration sound and executable, so that its five work orders can be built and the user can sign the
billed campaign (33 sessions, `claude-sonnet-5`, about USD 12.5, cap USD 195) on it? Judge in particular:

1. **R-115 "none eases a task".** T10 is re-registered (its rows 4-6 are false on the 0.6 surface) and marked "not
   comparable" with v17-c2, yet it counts in G17's 24-of-30. Is that consistent with R-115 and plan V17, or does T10
   need a difficulty argument, a separate report, or a different gate? Give a ruling the registration can adopt.
2. **Comparability of T01-T09** ("byte-identical prompt, fixture recipe, oracle" on a surface of 35 tools against
   v17-c2's 17): does a larger tool list change what the tasks measure in a way the registration should state?
3. **T11** (supplementary, against T06 grid row 80): oracle computable, no new derivation needed, effects predicate
   (the 8 writes the T07 spec misses) complete for the 0.6 surface (`tests/test_t08_w2_surface_digest.py:207`,
   `F8_SERVED_SHA256 = de241b22…`).
4. **Executability**: each of the 25 assertions V17C3.A* testable by the named work order; preconditions (§11)
   checkable before the first session; the open questions' defaults (§14) safe.
5. Anything that would make a campaign result uninterpretable after the money is spent.

## Deliverable

`docs/reviews/V17-c3-registration-review.md`: findings F-n, each must-fix / should-fix / note, with the section of the
registration and the fix in one or two sentences; a ruling on question 1; a closing line "ready for the build lane:
yes / yes after must-fixes / no". Commit only that file on `wp/V17C3`, message `V17C3: registration review
(reviewer)`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

## Report (at most 25 lines)

Must-fix list; the T10 ruling; should-fix count; the closing line; the commit sha.
