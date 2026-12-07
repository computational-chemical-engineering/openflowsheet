# LINE07-X08-R6 (W2): a registered trace-light liquid for pr-c1 (ruling 7, finding F6-W5b6a-F2)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Hard budget 120k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R6`
where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (base **ce13b94b**; `git log -1`
and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other
agent runs. Edits allowed: `benchmarks/f6/coverage-bases.yaml`, `benchmarks/f6/coverage-matrix.json` (only through its
generator), `docs/F6_DECISIONS.md`, tests under `tests/f6/` whose expectation the new state changes. **Any `src/` or
`scripts/` edit is a STOP** (report it). Scratch scripts under `~/.cache/line07/x08-r6-scratch/` (not `/tmp`).

## What is binding

`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-batch-rulings.md` §7, lines 266-292 (read only these).

## Facts established

- `benchmarks/f6/coverage-bases.yaml:35-53` entry `composed.pr-c1-v1`, components in order H2, N2, NH3, Ar, CH4;
  `total_flow: 1.0`; states vapour, two_phase, supercritical; `omitted: liquid:` with a reason text (lines 50-53).
  Other entries show the form of a state line, e.g. line 63
  `liquid: {T: 320.0, P: 100000.0, z: [0.3, 0.3, 0.4], phase_set: [LIQUID]}`.
- `scripts/coverage_matrix.py:351` `measure(method, entry, name)` is the method's own TP flash on a bases state;
  `_bases_problems` (:481) re-measures every state under `--check` and compares to `phase_set`. Use `measure` (import
  it in a scratch script; resolve the method as `_bases_problems` does) with a temporary copy of the entry carrying a
  candidate `liquid` state. Do not write a new flash.
- Today: matrix 20/50 VERIFIED (`python scripts/coverage_matrix.py --check` exits 1 on the 30 honest misses; that is
  the baseline, not a failure of yours). The two NL triples (pr-c1 x `std.flash`, pr-c1 x `std.pump`) read
  `bases entry lacks state liquid`. With a liquid they are expected to fail on F5-WO2 (MC) instead; that is honest.

## Task

1. The grid, in this exact precedence order (stop at the first `[LIQUID]`, but measure and record the whole grid):
   z_light in {1e-5, 1e-6, 1e-7, 1e-8} (H2 = N2 = Ar = CH4 = z_light, NH3 = 1 - 4 z_light), largest z_light first;
   within it P in {5e6, 1e7, 3e7} Pa, lowest first; within it T in {240, 300, 350} K, lowest first. 36 points; for
   each record the measured phase set (or the exception text).
2. If a `[LIQUID]` exists: replace the `omitted: liquid` text by the first such state as a `liquid:` line (z written
   as the exact floats used, `repr`), regenerate the matrix with its generator, update the test expectations the new
   state changes (state each). If none: leave the YAML as is, extend the `omitted` reason with one clause naming the
   grid ("no LIQUID on the 36-point grid of LINE07-X08 ruling 7"), and stop there.
3. Log `## X08-R6` in `docs/F6_DECISIONS.md`: the 36-row grid table, the chosen state, the two NL triples' new matrix
   cells and reasons, the matrix count.

One commit per step, messages `X08-R6: ...`, named paths only.

## Acceptance (judged on these alone)

- C1 the 36-point grid in the log, in the precedence order, each row a measured phase set or an exception text.
- C2 either the first `[LIQUID]` registered as `liquid` (and `--check`'s bases section reports no problem for it), or
  no `[LIQUID]` and the omitted reason extended, YAML otherwise unchanged.
- C3 the two NL triples' new cells and reasons quoted; the matrix count (from 20/50); no other triple moved (state
  how you know: diff the matrix JSON before/after).
- C4 F0 PASS (`python scripts/corpus_identity.py --check`); ruff clean; `src/` and `scripts/` diff 0 lines vs
  ce13b94b; `python -m pytest -q -p no:cacheprovider tests/f6` once at the end, run in the background through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r6 <cmd>`, wait for its notice; report its
  summary line (0 failed).

## Report (200 to 300 words)

Commits; C1-C4 with numbers; the chosen state; anything surprising; tokens used.
