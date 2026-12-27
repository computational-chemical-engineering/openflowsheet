# LINE08-D08-TX-CHECK6: the scale in the band of an event (D08-TX-R5)

Design lane, `derivation-checker`. Read-only on the worktree `.claude/worktrees/tx` (another agent builds there: run nothing that writes in it; your scripts and output go to a folder of your own, `mktemp -d -p ~/.cache/line07`). Do not spawn sub-agents, do not commit, do not push. **Budget: 80k tokens planned, 130k hard stop.** Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**The claim.** `docs/design/TX-design.md` 2.6 at commit 8ee76ecd5, "The scale in the band (R5 ...)" to "What stays undecided", and A1-2 in `docs/adr/0083-TX-transient.md`. For an event function g whose derivatives c_j by the algebraic columns are constants of the problem, the band is delta(x) = 10 phi(x), phi = max(floor of the kind, event_noise S_g(x)), S_g(x) = max(s_g, sum_j |c_j| (|x_j| + s_j)); every other function keeps S_g = s_g.
Re-derive on your own, and hunt for a counterexample to each:
1. |g|/S_g is the smallest change of the columns, each as a part of its |x_j| + s_j, that brings g to 0. When is it, given the outer `max` with s_g and a g that also reads differential columns or a constant?
2. g + delta has a root where g has one, and no other: along a trajectory x(t), at the kinks of |x_j| and of `max`, for P1 - P2 with both large, and for a sum whose terms cancel. Does the *order* of two events near each other stay right?
3. The memory without a stored band (`rearm` = band at the state read + the value counted there; `past`, `stepped`, `grouped` compare a value with the band of the same state): can a function rest near zero while its columns move, so that the moving band itself counts an event, or loses one? Falling and rising.
4. The class "linear", read from the sparsity and the dependency pattern of the Jacobian's twin: is it exactly the functions for which 1 and 2 hold? Look for a function let in wrongly (max, abs, if_else, a branch with a constant derivative on each side, a structural zero) and one kept out for nothing.
5. The statement on accuracy in A1-2 and in the guide's words: does it follow from 1 to 4 and from the noise measured, with the exception it names?

**Not in question:** the number `event_noise` (its failure at rtol 3e-5 is known), the iteration that TX-WO2d adds, and the choice to leave other functions with the signed band.
**Falsifier.** Name the cheapest one and run it: a script of your own on synthetic trajectories, not the program's code; then, only by reading, whether section 2.6's rule for the memory is what your script used. At most 2 processes, through `~/.cache/line07/light.sh`.

**Outcome.** A note `check6.md` in your folder, at most 80 lines: per claim HOLDS, HOLDS WITH A CONDITION (stated) or FAILS (with the counterexample's numbers), and what the text of A1-2 must change. The orchestrator commits it.
**Report (at most 200 words):** the five verdicts; the falsifier's result; the path of the note; not decided.
