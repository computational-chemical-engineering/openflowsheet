# LINE07-W3-R1-4c: R1-4 continued after rulings §14.1 (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (read narrow: `grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-r14`, branch `wp/W3-R1-4`, head d607dc2e. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`. Do not push. Long runs through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`, logs under `~/.cache/line07/`. Other agents work
in `.claude/worktrees/x08` and (later) other W3 worktrees: touch none of them.

## Task

The ruling is `docs/derivations/W3-round1-rulings.md` §14 on **wp/W3** (commit 35122fac; read it with
`git show 35122fac:docs/derivations/W3-round1-rulings.md | sed -n '591,662p;776,800p'`): §14.1 (D3-1: the seven
flips are §8's moves; §9's stop now covers only flips outside §8's domain; items (b) v and r) and §14.5's row
**W3-R1-4 (continued)**, whose scope, files and acceptance numbers are binding. Your branch does not contain §14;
merge `wp/W3` into `wp/W3-R1-4` first (`git merge --no-ff wp/W3`; `docs/W3_DECISIONS.md` is append-only: on a
conflict keep both sections), then build the row. Your own earlier log is `## W3-R1-4` in `docs/W3_DECISIONS.md`
(decisions -1 to -3, F1, F2): append the STOP resolution, the re-pointed ids and the confirmations there.

## Facts established

- At d607dc2e (your run): w3 94p 12x, x08 18p, f5 364p 7 failed 13x, f6 555p 2s 2x, surface 2545p 28s plus the
  catalogue digest re-pin (63b27bef), F0 9/9, matrix 132/50. Orchestrator rerun: `test_row5_pb.py -k "a3 or a10"`
  9 passed.
- wp/W3 494b857a adds R1-8 (`application/v2_compiled_run.py` `_compile`, `tests/f6/test_modes_refused.py`,
  `tests/f4/test_q9_route.py`) and the §14 text; no overlap with your files is expected.
- The architect's probes: `~/.cache/line07/w3d3/d31_cells.py`, `d31_one.py` and their logs (diagnostics).
- W3-D3-1b (the set-solve seed for your F1) is a separate row on another branch; do not build it here.

## Acceptance (the orchestrator judges on these alone)

The row's acceptance, each number reported: F-B1 (CONVERGED, restart cause, `amount:drum#drum:FLUID.2`, closure tm_min
0.08329349063657743 within 1e-9 rel, class zero flow); the one-attempt variant; the three converted cells (items v, s,
r, n; vanished outlet exactly 0.0; tm_min within 1e-9 rel); PR-LB' bitwise unchanged (attempts [2, 2, 1]); PB-B hint
VERIFIED with `amount:D#drum:FLUID` on attempt 0; tests/f5 373p 0 failed 13x; w3 94/12; x08 18; f6 555/2/2 (and
tests/f4 148 after the merge); surface suites 0 failed; `msg_catalogue.py check` PASS; F0 PASS (M1-M9); matrix
132/50. `ruff check`/`ruff format --check` and `mypy` on touched files: no new errors. Commits prefix `W3-R1-4:`,
named paths, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.

**Stops:** a flip outside §8's domain; a VERIFIED byte of F0 or the matrix moves; a number off its stated tolerance
(report it, do not re-pin); a loosened tolerance or removed case.

## Report (200-300 words)

Each acceptance item PASS/MISS with its number, commits, decisions, findings.
