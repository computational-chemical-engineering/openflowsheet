# LINE07-X08-WO2c (W2): the Rachford-Rice repair (design round 3, item 1, part c1)

Build lane, `opus-engineer`; phase logic, so the X08 package `reviewer` pass covers it. **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range. At
the cap commit what is complete, write where you stopped in `docs/F6_DECISIONS.md` `## X08-WO2c`, end. No push. Report
200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **f3de015f** (state
`git log -1`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo2c-scratch/`. Nobody else works in the tree.

## Binding (read these lines only)

`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round3-rulings.md` lines 1-75 (item 1: the ruling, the
argument, the work order "X08-WO2c part c1" with its files and acceptance c1-i to c1-iv) and §5 open questions 5 and 7
(lines 226-231). Background, if needed: the diagnosis `docs/design/X08-WO2-F2-diagnosis.md` on main (one screen); its
probes and the repro are in `~/.cache/line07/x08-wo2-f2/` (`repro.py`, `probe/`; the probe's patched RR is a starting
point, not binding: the stop is 4 eps, not 1e-16).

## Facts

- `_rachford_rice` is `src/openflowsheet/phase/multiphase.py:323-367` at the base; lstsq at :344, the move stop at :365.
- `multiphase.py` is in `COMPILER_MODULES`: `compiler_sha256` moves; register it in its own commit with cause (the
  X08-R10 / R12 pattern, `docs/F6_DECISIONS.md`).
- Base battery (X08-WO2b, f3de015f): `GATE x08-wo2b ... matrix=1 ... pytest=0 slice=0 f0=0`, pytest 4940 passed,
  28 skipped, 9 xfailed, 0 failed; matrix 26/55 VERIFIED; slice 8/8. `matrix=1` is the standing E-F6-4 miss.
- The X08 case and A21's `vapor`-dormant pattern stay strict xfails on `stream_point.H` (X08-WO2-F2) after c1: c1
  alone leaves the repro at n_H 8.12e-17 REFUSED (expected; c2 is X08-WO2d). Do not convert them.
- Solve/certificate before-after harnesses to reuse: `~/.cache/line07/x08-r10-scratch/` (`logs.sh`, plugins
  `x08r4_solvelog`, `x08r10_certdump`, `align.py`, `certdiff.py`). Copy them; do not edit `src/` to capture.

## Rejected (do not reopen)

The `within_tau_beta` closure (c2, next order); any change to the bracket order; a 1e-16 stop; any tolerance in the
certificate.

## Task (one commit per step, `X08-WO2c: ...`)

0. Before-logs (solves, certificates) over `tests/f5 tests/f6 tests/test_t03_phase*` at the base.
1. (i) Jacobi scaling and (ii) the per-slot relative stop at 4 eps, exactly as lines 49-51; the F-R3-1 docstring
   correction (π > S claim).
2. Tests: c1-i (operand falsifier, 50-digit reference computed in the test or as literals with their provenance) and
   c1-iii (TP/PH table) in `tests/f5/`.
3. c1-ii shadow comparison (probe, not committed): counts, bitwise count, max iteration count (open question 7: above
   100 is a finding), any π > S call (open question 5).
4. After-logs and diff per c1-iv; every moved solve recorded with case, point and both numbers.
5. `compiler_sha256` re-pin commit; log `## X08-WO2c`.

## Acceptance (judged on these alone)

c1-i, c1-ii, c1-iii, c1-iv as written in the ruling (lines 52-72), with the numbers quoted. c1-iv's battery: copy
`~/.cache/line07/x08-wo2b.sh` to `~/.cache/line07/x08-wo2c.sh` (GATE tag `x08-wo2c`, diff base f3de015f, exclusions
`phase/multiphase.py`), run it through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo2c
<cmd>` in the background, wait for the notice; report the GATE line, pytest counts (0 failed), slice SUMMARY (8/8),
matrix count. Start it with >= 40k context left. Remove `/tmp/slice-e2e-*` afterwards. A STOP named in c1-ii or c1-iv
ends the order: commit what is complete and report.

## Report (200 to 300 words)

Commits; c1-i to c1-iv with numbers; moved solves (count, worst); open questions 5 and 7's observations; DECISIONs;
tokens used.
