# LINE07-W3-D5-1: the conversion state follows the trial map; a restart's open refusal is typed (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 130k context: read narrow (`grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head 76137479. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. Do not touch
`.claude/worktrees/x08` (another engineer works there).

## Task

Work order **W3-D5-1** exactly as ruled in wp/X08's `docs/F6_DECISIONS.md` `## D5`; read it from your worktree with
`git show wp/X08:docs/F6_DECISIONS.md | sed -n 4139,4172p` (items 2 and 3, the rulings and the §15.4 sentence) and
`| sed -n 4173,4182p` (the W3-D5-1 row: scope (i), (ii), the rulings §15.4 sentence, tests (a), (b), acceptance
(1)-(3)). Defaults taken: Q-D5-5 zero first, then map; Q-D5-6 the `_OpenRefusedError` subclass. Background: W3 review
S1 (`/home/eajfpeters/Code/OpenFlowsheet/docs/reviews/W3-review.md` lines 30-37) and finding W3-RV-1-F1
(`docs/LINE07_DECISIONS.md` on main, entry LINE07-W3-RV-1-judged).

Facts: wp/W3 at 76137479 has D4-1 (trial map, c07d54be) and D4-2 merged; the orchestrator's merged-head run at
c07d54be: tests/w3 + x08 + f5 + f6 + test_k03_newton 1127 passed 16 xfailed 0 failed, coverage 132/50/82, F0 PASS.
mypy on wp/W3 has 31 errors (base; your count must not rise). Q-D5-7: the empty `/tmp/.git` D5 saw is gone; if
`test_t07_w7a_harness.py` errors, report it as environment only if the message names `/tmp/.git`, do not remove it.

## Acceptance (the orchestrator judges on these alone)

The row's (1)-(3) verbatim: both tests pass and the three mutations fail as stated (recorded, reverted); tests/w3,
f5, f6, x08 and the surface suites (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`)
0 failed, with counts; HR rows φ 0.1, 0.01, 0.001 render and x SHA unchanged against 76137479; `coverage_matrix
--check` 132/50/82 clean; F0 PASS (`scripts/corpus_identity.py --check`); ruff clean, mypy count ≤ 31. No VERIFIED
byte moves; no re-pin. Commits prefix `W3-D5-1:`, named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-D5-1` at the end of
`docs/W3_DECISIONS.md`.

## Out of scope

D5 item 1 (X08-CID-3), the 31 mypy errors, the U-2 card.

## Report (200-300 words)

Items (1)-(3) PASS/MISS with numbers; commits; decisions; findings.
