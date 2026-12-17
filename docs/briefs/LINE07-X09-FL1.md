# LINE07-X09-FL1: ruling on X09-WO2-7 (FL1's pure-W route clause against X09 §4)

Design lane, `specifier`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus
5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150
to 250 words. Python: `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. A short ruling, not a new registration: about 60-100k
context.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, head **706d2315**. The STOP:
`docs/X09_DECISIONS.md:92-104` (X09-WO2-7; read X09-WO2-1..6 above it too). FL1's registration:
`docs/derivations/FL1-ph-flash-set-change.md` (pure W at :249-280, :313-314; find FL1.A9, A10, A13's text with
`grep -n`), ADR 0064 Amendment 4 (FL1) by section. X09: `docs/derivations/X09-registration.md` §4, §8 (A10), §12 F6.
Tests: `tests/f5/test_fl1_early_union.py` (the 5 failing tests), `tests/x09/test_x09_pure.py`.

## Facts (engineer-measured, orchestrator reran `tests/x09`: 31 passed)

- X09-WO2 added the saturation route at C_active = 1 on `single` FLUID faces (`phase/multiphase.py`, seam
  `_PURE_SATURATION`, default True). FL1.A9 (θ 0.25, 0.5, 0.75), FL1.A10's pure half and FL1.A13 `pure_W` assert that
  a pure-W PH/PS is answered by FL1's early union; they now fail only at the route-identity line. FL1's numeric checks
  (`_check_pure`: T within TAU_T, β within TAU_B) pass on the new route.
- Cost from a cold start: route 13-17 face evaluations per state; the early-union path 282 (PH1), 60 (PH2), 1632 (PH3),
  74 (PS1), 291 (PS2). Both paths agree on T and β within 1e-10 (`test_x09_route_agrees_with_the_core_bracket`).
- X09 registration F6's premise ("bisects T about 43 times") predates FL1's early union.
- Engineer's proposal (not applied): those three FL1 tests set `_PURE_SATURATION` False by monkeypatch, so they keep
  judging the early union on a pure feed, plus a note in FL1's registration that production C_active = 1 PH/PS on
  `single` faces is X09 §4's. Alternative rejected by the engineer: restricting §4 to faces FL1 does not register.

## Task

Rule which registration governs a production C_active = 1 PH/PS on a `single` face, and what FL1.A9, A10 (pure half)
and A13 (`pure_W`, including its N_TP counts) assert from now on, so that no check is relaxed: either the engineer's
proposal (the FL1 assertions judge the early union's mechanism with the seam off, and a new assertion or X09.A10 covers
production), or another you can argue. Write it as DECISION X09-FL1-1 (with the rejected alternative, the reason) in
`docs/X09_DECISIONS.md`, the amended assertion text in FL1's registration (dated amendment note, the old text kept), and
say whether ADR 0064 needs an amendment (if it does, draft it as Proposed and give a card text with "the user" wording
and an action per option; if it does not, say why). Proposed register entries from **R-1121** on.

## Acceptance (judged on this alone)

The ruling, the amended assertion texts, the ADR yes/no with reason, and an exact instruction for the engineer (which
tests change, how, and what each then asserts). No production or test code edits by you.
