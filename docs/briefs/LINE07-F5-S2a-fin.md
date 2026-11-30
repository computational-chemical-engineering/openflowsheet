# LINE07-F5-S2a-fin (SL-04, finish): register F5's served-digest move as chain link c_14 (R-1077)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). No push, merge, tag or dispatch, no LLM session or billed call. Budget about 100k context. Commit
named paths only, messages prefixed `F5-S2a`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f5`, branch `wp/F5`, HEAD 2f6651f7. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.` (add `:scripts` where a test needs it).

## Task (complete spec)

Read `docs/F5_DECISIONS.md` "Served MCP list (NOT yet registered ...)" and "Where F5-S2a stopped ... what is left"
(lines ~51-75): that list is the spec. The orchestrator's answer to its item 4: **R-1077** is F5-S2a's register
entry (ADR 0064 D3's surface move; register numbers are allocated by the orchestrator). Do items 1 to 3 following
the existing F8 link c_13 exactly (`scripts/m07a_rc.py` `strip_f8` and its `Link("c_13", ...)`, docstring at
`:557`; `tests/test_t08_w2_surface_digest.py` `F8_SERVED_SHA256` and its decomposition test;
`tests/test_m07a_surface_chain.py` the c_13 tests), and add the register entry `## R-1077` to
`docs/decision-register.md` in the form of R-1076 (naming ADR 0064 D3, F5-S2a, D_14 = `845c352e...` and D_13 =
`de241b22...`, and the two tools moved). Log the commit in `docs/F5_DECISIONS.md`. Do not change any digest value,
strip function semantics or a control's expected failure beyond what c_14's insertion requires.

## Acceptance (judged on this alone)

1. Surface suites `tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`: 0 failed
   (counts printed; at 05ea769f they were 2385 passed, 22 failed, all this move).
2. `tests/f5`, the schema and registry tests, `tests/test_t05b_literal.py` pass.
3. F0 `scripts/corpus_identity.py --check` PASS (nine checks); ruff, ruff format --check, mypy clean on touched files.
4. Tree clean.

## Stops

As the rules; plus: a control whose expected first failure must change in a way the c_13 pattern does not cover;
any digest other than D_14 and D_13 appearing.
