# LINE07-X08-WO2-D (W2): diagnose finding X08-WO2-F2 (tm* -8.2e22 at a saturated aqueous outlet)

Build lane, `opus-engineer`, **diagnosis only: no commit to any branch, no edit under `src/` that you keep.** Do not
spawn sub-agents yourself. Rules: `docs/LINE07_RULES.md` on main. Hard budget 120k context. Report 200-300 words.

## Where

Make your own detached worktree: `git -C /home/eajfpeters/Code/OpenFlowsheet worktree add --detach
~/.cache/line07/x08-wo2-f2/tree 876a0877`. Work and write only there and in `~/.cache/line07/x08-wo2-f2/`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, cwd that tree. Another engineer
(X08-WO2b) works in `.claude/worktrees/x08`; do not touch it. Remove your worktree at the end
(`git worktree remove --force`), keeping your scripts and note in `~/.cache/line07/x08-wo2-f2/`.

## The finding (from `docs/F6_DECISIONS.md` `## X08-WO2`, line 2900 on, in the tree)

X08 registration §4's decanter case (`docs/derivations/X08-decanter-registration.md` §2-§4: components W, H,
`cubic.pr-v1` with the W-H k_ij set, records `benchmarks/x08/components.yaml`) converges (T_drum 335.1677757530086 K;
heavy outlet n = (36.05321583181188, 8.124624488318845e-17) mol/s, x_H 2.25e-18), but the verifier's fresh PH point on
the heavy outlet (`stream_point.H`) does not settle: the multiphase staging loop logs "stage: FLUID.16 from
near_pure[H] (tm* -8.20e22)" (`phase/multiphase.py:996`), merge/stage repeating. n_H = 1e-10 behaves the same
(β 4.95e-40 removed, re-staged); n_H = 0.0 exactly opens one FLUID at 335.168 K. Hypothesis (WO2's, untested): a
stability-scaling defect, tm* of order 1e22 for a phase on its own binodal.

## Task

1. Reproducer without the route: the outlet's PH point (amounts, ĥ, P from the converged case; get ĥ and P by running
   the case in your tree with the one-line dispatch fix `v2_compiled_run.py:1009` `== "std.flash"` ->
   `in ("std.flash", "std.decanter")`, uncommitted, or from `tests/f6/test_std_decanter.py`'s fixture) evaluated
   directly through the phase layer; a script `~/.cache/line07/x08-wo2-f2/repro.py` printing one line.
2. Locate where tm* -8.2e22 is formed (`phase/stability.py`, `phase/trials.py`, `phase/multiphase.py`): the formula,
   the operands' values at this state (ln x_H, ln φ, d_k), and why it is not O(1). Check whether tm* is computed in a
   form that divides by or multiplies with a trace amount, and whether the near-pure[H] trial converged.
3. Sweep n_H over 1e-18 ... 1e-6 mol/s at fixed n_W, T_drum, P: tm* of that trial and whether the point settles; give
   the threshold.
4. State the defect in one paragraph with the line, and propose the minimal fix with its argument (why the corrected
   tm* is the right quantity), the cheapest falsifier (a number the fix must produce), and whether the fix can move
   any existing solve (which paths reach that line). If the fix needs a tolerance or band, say so: that returns to the
   design lane. Do not implement it beyond a throwaway probe.

## Output

`~/.cache/line07/x08-wo2-f2/diagnosis.md` (one screen: reproducer command and output, the line, the operands, the
sweep table, the defect, the proposed fix, the falsifier, the blast radius). The orchestrator commits it.
