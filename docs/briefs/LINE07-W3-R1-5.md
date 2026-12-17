# LINE07-W3-R1-5: the C > 1 near band contains zero (Sonnet)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read narrow (`grep -n`, `sed -n`). Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r15`, branch `wp/W3-R1-5`, base fe7695c1 (wp/W3
after R1-1, R1-3b, R1-7). W3-R1-2 runs beside you on wp/W3 in `.claude/worktrees/w3`; you do not touch that tree.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`.

## Task

The ruling is `docs/derivations/W3-round1-rulings.md` §4 (lines 108-119) and §9 row W3-R1-5 (line 216). Make it:

1. `src/openflowsheet/phase/stability.py:399`: replace
   `near = tm_min is not None and NEAR_BAND[0] <= abs(tm_min) <= NEAR_BAND[1]` by
   `near = tm_min is not None and abs(tm_min) <= NEAR_BAND[1]`.
2. Lines 146-147 (`#: Q5.R3: ...` and `NEAR_BAND`): keep the constant's name and value if any other module reads
   `NEAR_BAND[0]` (`grep -rn NEAR_BAND src tests`); otherwise replace it by a single upper edge
   `NEAR_EDGE: Final = 1e-7` and update every reader. Rewrite the comment to say why: tm_min's decision is its sign
   (threshold 0, τ_tm its tolerance), so the band contains 0 (rulings §4; ADR 0007 D2.4's upper edge 10 τ_tm).
   C = 1 (`stability.py:125`) is not touched.
3. `tests/w3/test_row5_pb.py`: R5.A4 (around line 510) is a strict xfail today; if it passes, unmark it (remove the
   reason at line 217 only if nothing else uses it). PB-A and PB-B prop keep `near_threshold` false (line 489-490).
4. Log `## W3-R1-5` in `docs/W3_DECISIONS.md` (append at the end): decisions `W3-R1-5-<n>`, findings `W3-R1-5-F<n>`,
   the gate numbers.

## Facts established

- The carrier exists: `stability.py:399` -> `TangentPlaneReport.near_threshold` -> `native_report`
  (`phase/flash.py:349-366`) -> `StabilityReport.near_threshold` -> the phase report and the certificate limitations.
- PB-C's drum tm_min is about 4.5e-11 (below the old lower edge 1e-9, so the flag is false today).
- Trivial minima are already excluded by composition (`stability.py:370`, `found` keeps only `reached is None`).
- Baseline at fe7695c1 (orchestrator, R1-7 and merge runs): surface suites 2546 passed, 28 skipped; `tests/f5` 371
  passed, 13 xfailed; `tests/f6` 555 passed, 2 skipped, 2 xfailed; `tests/x08` 18 passed; `tests/w3` 65 passed, 19
  xfailed (the merge rerun may differ by the R1-3b tests: take the counts from
  `~/.cache/line07/w3m-*.log` once they exist, else run the suites at fe7695c1 first); F0 PASS; coverage 50 VERIFIED.

## Acceptance (the orchestrator judges on these alone)

- C1 PB-C: `phase_report` `near_threshold` true at `D#drum` and the verdict carries `near_threshold` (or is not
  VERIFIED): R5.A4 passes, unmarked. PB-A, PB-B prop: false (their tests pass). Report PB-C's tm_min.
- C2 surface suites (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`),
  `tests/f5`, `tests/f6`, `tests/x08`, `tests/w3`: 0 failed; counts against the baseline, each difference named.
  `scripts/corpus_identity.py --check` PASS (F0). `scripts/coverage_matrix.py --check` PASS (VERIFIED >= 50).
- C3 `ruff check` and `ruff format --check` clean on touched Python. Commits prefix `W3-R1-5:`, named paths, trailers
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

**Stops** (commit nothing further, log, report): F0 fails or any test outside R5.A4 changes outcome because a
registered C > 1 run gains the flag (rulings U-1: report the run, its tm_min and the test; never re-pin). The phase
report's flag is true but the verdict neither carries it nor drops VERIFIED (carrier gap: report the path, Opus
item). A loosened tolerance or a removed case is never allowed.

## Report (200-300 words)

C1-C3 with numbers, the commit shas, decisions, findings, stops.
