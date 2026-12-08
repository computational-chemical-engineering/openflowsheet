# LINE07-X08-WO2d (W2): `within_tau_beta` (design round 3, item 2, part c2)

Build lane, `opus-engineer`; phase logic, so the X08 package `reviewer` pass covers it. **Do not spawn sub-agents
yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range.
Two parts with a commit point between them: if you reach about 110k after part A, commit, write where you stopped in
`docs/F6_DECISIONS.md` `## X08-WO2d`, and end; part B then runs from this brief as X08-WO2d-B. No push. Report 200-300
words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **43c557bb** (X08-WO2c2's
head; state `git log -1`). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. Scratch `~/.cache/line07/x08-wo2d-scratch/`. Nobody else works in the tree. Probes that need
another tree go in your own detached worktree under the scratch directory (remove it at the end).

## Binding (read these lines only)

- `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round3-rulings.md` lines 77-158 (item 2: ruling,
  argument, "The rule (c2)", the work order with files and acceptance c2-i to c2-iv). The ADR texts 64-c, 64-d there
  are for the ADR card, not for you; the docstrings named in the work order are yours.
- `/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/F6-X08-round4-rulings.md` §1 ruling 4 (lines 21-22): c2 is
  unchanged in rule and acceptance; its base is X08-WO2c2's head (43c557bb); c2-iv's bitwise reference is that head.

## Facts

- X08-WO2c2 (43c557bb) replaced the RR stop (round 4 §3); its battery: `GATE x08-wo2c2 registry=0 records=0 matrix=1
  zeroflow=0 ruff=0 format=0 docpages=0 pytest=0 slice=0 f0=0`; pytest 4964 passed, 28 skipped, 10 xfailed, 0 failed;
  slice 8/8; matrix 26/55 (`matrix=1` is the standing E-F6-4 miss); `registry_sha256` 04e2648c; `compiler_sha256`
  8a4deda5. Its log `## X08-WO2c2` in `docs/F6_DECISIONS.md` (worktree).
- The repro's construction is in `~/.cache/line07/x08-wo2-f2/repro.py`; the diagnosis `docs/design/X08-WO2-F2-diagnosis.md`
  on main (one screen) if needed. With c1 alone the repro is REFUSED (aqueous n_H 8.12e-17, the 200 K box end).
- Before/after harnesses: `~/.cache/line07/x08-wo2c2-scratch/` (and `x08-wo2c-scratch/`: `logs.sh`, `phasediff.py`,
  plugins, `align.py`, `certdiff.py`). Copy them; do not edit them in place; do not edit `src/` to capture. For c2-iv
  take the reference logs at 43c557bb.
- `phase/multiphase.py` and `phase/stability.py` are in `COMPILER_MODULES` (`compile/structure_v2.py:84`;
  `verify/phase_report.py` is not): `compiler_sha256` moves; register it in its own commit with cause.
- Strict xfails on `stream_point.H` (finding X08-WO2-F2): the X08 case and A21's `vapor`-dormant certificate pattern.
  c2 is the fix they wait for. If they now pass, convert them to passing tests in the tests commit and report each;
  if one still fails, keep it xfail and report the reason with numbers (not a STOP by itself).

## Rejected (do not reopen)

Exempting a staged slot from τ_β; widening τ_tm; an a-priori capacity bound; changing the bracket order or warm-starting
it; touching `test_set` or the `_spec_bracket` boundary tail; any change to τ_β, τ_tm or the RR (X08-WO2c2 is final).

## Task (commits `X08-WO2d: ...`)

**Part A.** 1. `stability.within_tau_beta`, `REASONS["stable"]` gains `"within_tau_beta"`, and the stage-wise loop rule
in `_tp` exactly as "The rule (c2)" bullets 1-2; the docstrings it names for these. 2. Tests in `tests/f5/` for c2-ii.
Commit. (Commit point.)

**Part B.** 3. Bracket closures (`_bracketed` in-set acceptance and union tail, `_spec_bracket` in-set acceptance) as
bullet 3; their docstrings. 4. Tests for c2-i and c2-iii; the strict-xfail conversions above. 5. c2-iv: after-logs at
your head against 43c557bb's reference. 6. `compiler_sha256` re-pin commit; log `## X08-WO2d`.

## Acceptance (judged on these alone)

c2-i to c2-iv as written (round 3 lines 134-145), with numbers quoted: c2-ii's tm_min against -8.20401129984443e+22
and the 3.5e-11/3.7e-11 edge pair as a fact; c2-iii every point's set, reason and T; c2-iv bitwise except points that
did not settle at the reference, with each changed point listed (case, point, before, after). Battery: copy
`~/.cache/line07/x08-wo2c2.sh` to `~/.cache/line07/x08-wo2d.sh` (GATE tag `x08-wo2d`, diff base 43c557bb, exclusions
`phase/multiphase.py`, `phase/stability.py`, `verify/phase_report.py`), run it through
`/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo2d <cmd>` in the background, wait for the
notice; report the GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count. Start it with >= 40k
context left. Remove `/tmp/slice-e2e-*` afterwards. A STOP named in c2-iv ends the order: commit what is complete,
list the points in the log, report.

## Report (200 to 300 words)

Commits; c2-i to c2-iv with numbers; xfail conversions; changed points (count, each listed in the log); DECISIONs;
tokens used.
