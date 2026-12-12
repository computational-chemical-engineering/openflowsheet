# LINE07-W3-R1-6b: the class map and cells after rulings §14.2 (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read narrow (`grep -n`, `sed -n`). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r16`, branch `wp/W3-R1-6` (recreated), head
a933896a (wp/W3 with W3-R1-4 continued merged). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.`. Do not push. Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`,
logs under `~/.cache/line07/` (name yours `r16b-*`). W3-D3-1b (opus-engineer) works beside you in
`.claude/worktrees/w3-d31b` (`phase/multiphase.py`, `tests/w3/test_w3_flash_totality.py`): touch neither. To wait for
your own job, wait on its PID (`run.sh` writes `~/.cache/line07/<name>.pid`), never on `pgrep -f pytest` (it matches
other agents' runs).

## Task

Rulings `docs/derivations/W3-round1-rulings.md` §14.2 (D3-2: "the closure answered" is the stability report's
**reason**, not `tm_min`; lines 663-714) and §14.5 row **W3-R1-6 (revised)** (line 785), whose scope, files and
acceptance numbers are binding: `tests/f5/test_boundary_diagnostics.py` (`classify` with the ANSWERED rule; `Cell`
kinds incl. `none`/`untracked`; `run` for the near cells with δ = 1e-6 K as a named constant; item tests; module
docstring) and `tests/w3/test_row5_pb.py` (unmark R5.A6, drop `F4`). Comment the rule "rulings §5, §14.2 (W3-R1-6)".

Start from the earlier attempt `~/.cache/line07/r16-uncommitted.diff` (made at a4360060), replacing its
`tm_min is not None` predicate by the reason rule. It **does not apply cleanly** here: `tests/w3/test_row5_pb.py`
changed since (W3-R1-4 dropped `F3` and unmarked R5.A3, R5.A10[PB-B hint]), and `tests/f5/test_boundary_diagnostics.py`
gained W3-R1-4's tests (item (r) for `vanishing_slot`, the F-B1 tests). Try `git apply --3way`; otherwise port the
hunks by hand. Keep every W3-R1-4 change.

## Facts established

- Architect's probes: `~/.cache/line07/w3d3/d32_near.py`, `d32_pbd.py` and logs (near-cell tm_min, PB-D hint closure
  reasons). D3-Q4's counter is `d32_pbd.py`'s wrapper of `multiphase.tangent_plane`.
- Baseline at a933896a (W3-R1-4 continued's run): tests/f5 373 passed, 13 xfailed; tests/w3 94 passed, 12 xfailed;
  tests/x08 18; tests/f6 555 passed, 2 skipped, 2 xfailed; surface 2546 passed, 28 skipped; F0 PASS; coverage 50.

## Acceptance (the orchestrator judges on these alone)

- C1 the row's numbers: the four near cells `ambiguous`, drum tm_min within 1e-3 rel of 2.9537e-8, 2.7949e-8,
  4.3766e-8, 3.9413e-8 (else report); the four `untracked` cells `none` (tm_min 0.05768, 0.05466, 0.15871, 0.14423);
  tests/f5 20 more passing ids (393 passed), 0 failed, 13 xfailed; PB-A, PB-B prop `none`; PB-C `ambiguous`; PB-D
  hint `none` (R5.A6 passes, unmarked, `F4` dropped); PB-B hint `zero_flow`. Print each class in the report.
- C2 D3-Q4's count over tests/f5, tests/x08, tests/w3 (C > 1 `pass` with 0 answered trials and no solid): recorded.
  `tests/w3` and `tests/x08`: 0 failed, counts against the baseline. No `src/` change (if you need one: stop).
- C3 `ruff check`/`ruff format --check` clean on touched Python. Commits prefix `W3-R1-6:`, named paths, trailers
  `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-R1-6` at the end of
  `docs/W3_DECISIONS.md` (decisions, findings, numbers, D3-Q4 count).

**Stops:** any other `classify` move (report the case, old and new class); D3-Q4 count > 0 (record it, stop: design
ruling); a loosened tolerance or removed case.

## Report (200-300 words)

C1-C3 with numbers and each class, the D3-Q4 count, commits, decisions, findings.
