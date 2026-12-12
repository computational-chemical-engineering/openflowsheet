# LINE07-W3-D3-1b: the set-solve start covers z's support (Opus)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (read narrow: `grep -n`, `sed -n`). At the cap commit what is complete, write where you
stopped in `docs/W3_DECISIONS.md`, end. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3-d31b`, branch `wp/W3-D3-1b`, head 35122fac (wp/W3:
W3-D2-1, R1-5b, R1-8 and rulings §14). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.`. Do not push. Long runs through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh`,
logs under `~/.cache/line07/`. W3-R1-4 (continued) works beside you on `wp/W3-R1-4` in `.claude/worktrees/w3-r14`
(`phase/contract.py`, `tests/f5/test_boundary_diagnostics.py`); X08 work is in `.claude/worktrees/x08`: touch neither.
Only one other agent's job runs at a time; a `pgrep -f pytest` wait loop would match theirs: wait on your own PID.

## Task

Rulings `docs/derivations/W3-round1-rulings.md` §14.1 (the F1 design, D3-1: the set solve starts from ln 0 for a
component z holds and no slot does, which gives NaN and then a mislabelled `root_absent`) and §14.5's row
**W3-D3-1b**, whose scope, files and acceptance numbers are binding: `phase/multiphase.py` (`_newton`'s start at about
line 603, `solve_set` at 490, docstring), a new unit test in `tests/w3/test_w3_flash_totality.py`. The seed must leave
every call that returns today bitwise unchanged (the §12.1 identity standard). Add a temporary counter of seed
firings over tests/f5, tests/x08, tests/w3 (D3-Q1, §14.7), report the count, then remove it.

## Facts established

- The architect's probes: `~/.cache/line07/w3d3/f1_feed_trace.py`, `f1_raw.py` and logs. `f1_raw.log` shows
  `root_absent: FLUID root 0 is absent at T = 279.15 K, P = 2634450.0 Pa` at `F9#feed` with R1-4's raw blocked
  direction (decision W3-R1-4-2 sets it to zero on Z* instead). `f1_raw.py` needs R1-4's code (wp/W3-R1-4, d607dc2e)
  to run the PB-B hint part; for that acceptance item, apply your one-file change on a scratch copy of wp/W3-R1-4
  (`git worktree add --detach ~/.cache/line07/w3d31b-r14 wp/W3-R1-4` and copy `phase/multiphase.py` in; never commit
  there) and remove that worktree after.
- Baseline at wp/W3 494b857a (35122fac is docs only): tests/w3 92 passed, 14 xfailed; tests/x08 18; tests/f5 371
  passed, 13 xfailed; tests/f6 555 passed, 2 skipped, 2 xfailed; tests/f4 148; surface 2546 passed, 28 skipped; F0 PASS
  (M1-M9); coverage 132 triples, 50 VERIFIED, 82 refused.

## Acceptance (the orchestrator judges on these alone)

The row's acceptance with each number: the unit `solve_set` call returns one FLUID slot, root 0, n_j = z_j within
1e-15 rel (Cl2 within 1e-30 abs), and raises `FlashError` `root_absent` at the base (logged); PB-B hint with R1-4's code
and the raw direction not `unsupported`, CONVERGED VERIFIED, variables equal to decision -2's run within 1e-9 rel,
Cl2 ≤ 1e-15 abs (else report the outcome and first raise: the unit test decides the row); the seed-firing count
(D3-Q1); suites at the base counts (each move named); F0 PASS with M1-M9 identical; matrix 132/50. `ruff check`,
`ruff format --check` and `mypy` on touched files: no new errors. Commits prefix `W3-D3-1b:`, named paths, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log `## W3-D3-1b` at the end of
`docs/W3_DECISIONS.md`.

**Stops:** any call that returns today changes a bit; a VERIFIED byte of F0 or the matrix moves; a loosened tolerance
or removed case.

## Report (200-300 words)

Each acceptance item PASS/MISS with its number, the seed count, commits, decisions, findings.
