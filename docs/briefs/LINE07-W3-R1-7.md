# LINE07-W3-R1-7: PR entropy face column at an exact zero (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 160-266k: read narrow, `grep -n` and `sed -n` ranges). At the cap commit
what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, base f29a339e (W3-R1-1 landed: `_flash_start` derived-target drum start; finding W3-R1-1-F1 one-phase flash at the x0 drum state, not yours). W3-R1-3b runs beside you in `.claude/worktrees/w3-r13` on wp/W3-R1-3 and also edits `methods/cubic_pr.py` (a `branch` field on `PhaseModelValues`, `held_root`): keep your change to the entropy column at lines 362-366 and do not refactor elsewhere in that file, so the later merge stays clean. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs
through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

The design is ruled: `docs/derivations/W3-round1-rulings.md` (wp/W3 219796f3; DECISION LINE07-W3-R1-adopt). Your
work order is its §9 row **W3-R1-7**: scope, files and acceptance numbers exactly as written there. Read §0, the item
section §6 (item 7), and §9-§10 (gates G5, G6). Probe scripts the architect ran (diagnostics, not evidence):
`~/.cache/line07/w3r1-probes/`, logs `~/.cache/line07/w3r1-p{1,1b,2,3}.log`.

## Acceptance (the orchestrator judges on these alone)

- C1 §9 row W3-R1-7's acceptance, each number measured and reported.
- C2 §9's common clause: surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`), `tests/f5`, `tests/f6`, `tests/x08`, `tests/w3`: 0 failed; strict xfails that
  start passing are unmarked, the rest re-pointed. `scripts/corpus_identity.py --check` PASS (F0).
  `scripts/coverage_matrix.py --check` PASS (VERIFIED count >= 50).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-7:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions `W3-R1-7-<n>`, findings
  `W3-R1-7-F<n>` in `docs/W3_DECISIONS.md` (append a `## W3-R1-7` section).

Stops: a VERIFIED byte moves (report the run and the value, never re-pin); any F0 move; a loosened tolerance; a
re-registered class or start to fit a run.

## Report (200-300 words)

C1-C3 with the numbers; commit shas; decisions; findings; stops.
