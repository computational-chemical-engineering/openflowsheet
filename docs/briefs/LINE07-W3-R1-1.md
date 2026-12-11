# LINE07-W3-R1-1: the derived-target drum starts at its target (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (W3 agents have run 160-266k: read narrow, `grep -n` and `sed -n` ranges). At the cap commit
what is complete, write where you stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, base 219796f3. W3-R1-3 runs beside you in its own worktree (`phase/multiphase.py`); you do not touch it. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs
through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

The design is ruled: `docs/derivations/W3-round1-rulings.md` (wp/W3 219796f3; DECISION LINE07-W3-R1-adopt). Your
work order is its §9 row **W3-R1-1**: scope, files and acceptance numbers exactly as written there. Read §0, the item
sections §1 (item 1) and §8 (R1-1's design), and §9-§10 (gates G1, G2's φ = 0.1 half, G5). Probe scripts the architect ran (diagnostics, not evidence):
`~/.cache/line07/w3r1-probes/`, logs `~/.cache/line07/w3r1-p{1,1b,2,3}.log`.

φ = 0.01 and 0.001 are expected to end `unsupported` from material DomainErrors at trials after your fix (that
is W3-R1-2, next): report what they give, keep their assertions strict xfails re-pointed at W3-R1-2.

## Acceptance (the orchestrator judges on these alone)

- C1 §9 row W3-R1-1's acceptance, each number measured and reported.
- C2 §9's common clause: surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`,
  `tests/test_m07a_surface_chain.py`), `tests/f5`, `tests/f6`, `tests/x08`, `tests/w3`: 0 failed; strict xfails that
  start passing are unmarked, the rest re-pointed. `scripts/corpus_identity.py --check` PASS (F0).
  `scripts/coverage_matrix.py --check` PASS (VERIFIED count >= 50).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-1:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Decisions `W3-R1-1-<n>`, findings
  `W3-R1-1-F<n>` in `docs/W3_DECISIONS.md` (append a `## W3-R1-1` section).

Stops: a VERIFIED byte moves (report the run and the value, never re-pin); any F0 move; a loosened tolerance; a
re-registered class or start to fit a run. A change to `tests/f6/test_route_derived.py` C1's bitwise result.

## Report (200-300 words)

C1-C3 with the numbers; commit shas; decisions; findings; stops.
