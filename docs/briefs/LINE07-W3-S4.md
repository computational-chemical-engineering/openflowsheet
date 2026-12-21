# LINE07-W3-S4: ruling, the βP edge's exactness under a rounding-level Newton step (FINDING W3-WO6b-F1)

Design lane, `specifier` (phase logic and the Newton core's treatment of pinned inputs; a ruling with a work order).
**Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first).
Write no production code. Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head
**a9708a3f** (or later docs-only). Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. No push. **Never use `git stash`.** Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`, `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes; long runs through `.claude/skills/line07/run.sh`. Budget
about 120k context: at 100k commit what is complete, write where you stopped, end.

**The question.** The Seider VCM case (W3 registration `docs/derivations/W3-seider-vcm-registration.md` §2, §8) now
starts correctly but cannot take a single Newton step: every line-search trial is refused at a βP edge point. Rule how
the solve treats a βP point's X input `<S>~x[beta]` whose value is pinned by its own spec row, so that the case can be
solved, without moving any registered number, digest or outcome of an existing case.

**Facts (measured by W3-WO6b, `docs/W3_DECISIONS.md` "## W3-WO6b", FINDING W3-WO6b-F1 ~line 2275; probe
`scripts/w3/q7_probe.py`, output `~/.cache/line07/w3-q7-probe-wo6b-2.{json,log}`):**
- The start is right (W3-cycle-start §6 P1 PASS, orchestrator checked: 54/54 exact-zero cells, fractions within 1.1e-16,
  totals within 2.2e-16 of 1.2x, 14/14 point signatures equal).
- The solve: LINE_SEARCH_FAILED "no trial accepted in 21 steps", 1 attempt, 0 iterations; solve 19.8 s.
  All 21 trials `invalid_trial` (`numerics/anderson.py:511-523`), none Armijo. α = 1, 0.5: `beta_11#xp: beta
  0.9999999999999999 leaves the opened edge 1.0`; α = 0.25 to 9.5e-7: `beta_12#xp: beta -1.95e-19·(α/0.25) leaves the
  opened edge 0.0`. The Newton step's component on the X input is rounding (|dβ| about 1e-16 and 7.8e-19) where its spec
  row has residual exactly 0 and the exact step is 0.
- `_edge_solve` (`src/openflowsheet/material/model.py:1746-1770`, W3 rulings §17.4 items 3, 4) raises `SetChangedError`
  unless `target == edge` bitwise. Q-R5-2 ("x[β] bitwise β* at every evaluate") held on the unit cases (T-100, T-101
  alone) and fails in this 16-stream system's LU.
- C_active at the βP points 11, 12, 14, 15 = 1, 2, 1, 1; stream 7 is T-specified, so this case has no C_active > 1 dew
  edge (Q-S2-2, W3 rulings ~line 1975, stays open; say whether a variant is needed or the default stands).
- Not reachable by W3-cycle-start §6's two alternatives (a nested-EO tear, or a globalization change): neither gives a
  trial the edge accepts.

**Options the engineer named (judge them; you may rule another):** (a) the step of a spec-pinned X input whose row holds
exactly is snapped to exactly −r/J (0 here), or the Newton core holds such an input fixed; (b) `_edge_solve` accepts β
within a rounding band of the edge and evaluates at the edge; (c) the edge's X input leaves the unknowns (structural).
Engineer's default: (a), "changes no converged number". Weigh: residual/Jacobian consistency (CLAUDE.md: the same function
at the same state), replay identity, where the rule lives (Newton core in `numerics/` vs the material layer), which
existing cases could move bitwise under each, and whether the rule generalizes to any unit-row pinned input.

**Read only:** W3 rulings `docs/derivations/W3-round1-rulings.md` §17.4 (line 1294) and §18 (Q-R5-2) by section;
`model.py:1746-1770`; the Newton step and line search (`numerics/newton.py:294` `solve_newton`, `numerics/anderson.py`
around :500); the W3-WO6b log entry. The cheapest falsifier for your ruling is one probe run with a throwaway patch in a
scratch copy (never committed): say what it measured.

**Output:** W3 rulings §22 (a new section of `docs/derivations/W3-round1-rulings.md`): the ruling with reasons, the rejected
options with the reason, the identity statement (what may move, measured or argued), whether an ADR amendment is needed
(name it, do not write it; it joins the W3 card batch), and a work order W3-S4-WO (files, numbered assertions with numbers,
identity gates: F0, `coverage_matrix --check`, `start_digests`, the suites at a9708a3f's counts: f5 689/1s/13x, f6+w3+f1
1043/2x, x09+x08 160, surface 2555/28s), then the probe rerun as its last step. Log `DECISION W3-S4-n` in
`docs/W3_DECISIONS.md`. One commit. **Report (200-300 words):** the ruling, the falsifier's number, identity, ADR need, the
WO in one paragraph, Q-S2-2.
