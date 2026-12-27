# LINE08-D08-F7-ABSENT: the derivative in the column of a component a volume does not hold yet

Design lane, `specifier`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs only. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Do not spawn sub-agents, do not push. No production code.

**Budget.** 250k tokens of context, of which at most 60k for reading before the first derivation. Read ranges, not whole files. At the cap commit what is complete, write where you stopped, and end.

**Question.** A volume holds N_c = +0.0 of a component, and a feed brings it in. What must the Jacobian's column of N_c contain, at a point whose phases are given by a flash, and how is it computed without moving one bit of a steady result?

**Facts.**
- FINDING F7-WO2b-1 (`docs/F7_DECISIONS.md` line 223): at N_c = +0.0 a point's `phase_amount_rows` are 0 for c. With one phase d n_c/d N_c is 1. So the entry of `volume_state` misses that component's volume: off by 0.079 and 0.25 of the row's largest entry (EDC and VC present, one
  and two phases), 0.11 and 0.73 (one component present). The residual is right, all other rows are right, and with the component at 1 % of the total the entry is right. Pinned in `tests/f7`, `test_the_column_of_an_absent_component`.
- Effect so far: 3 or 4 Newton iterations instead of 2 or 3, same result. Not measured: a step loop, where the column enters every step while the component comes in.
- The rows are those that steady points read. Steady problems have the same zero columns by a ruling: `docs/derivations/F6GAP-rulings.md` section 3 (GAP-2) calls them structurally absent, "not the derivative". P13 there: in a point that fixes the entropy the column grows without bound as the
  amount goes to 0. The one-sided derivative at (T, P) and in U, V may be finite: decide it, do not assume it.
- D7 and A-6 (`src/openflowsheet/dynamic/index.py`) read the pattern and the scaled Jacobian. A column that is zero for want of an entry may change a matching, rcond1 or a refusal.
- The steady results and their pins may not move (`docs/LINE08_RULES.md`, "Steady results never move").

**Rule on:**
1. The one-sided derivative d n_cp/d N_c, d T, d P, d V, d U at N_c = 0 for one and two phases, with the present components' phases fixed by the flash. State for which specifications it exists, and what is done where it does not (the entropy of mixing).
2. Where it is computed and who asks for it: for a dynamic problem only, or in general behind a switch that steady problems do not set. Name the file, the function and the record that carries it. A steady compiled problem stays byte-identical.
3. The bound at N_c >= 0: a Newton step that makes an entering component negative, and what an exact +0.0 means after a step (stays absent, or enters). Consistent with `held_start` and `exact_columns` in `src/openflowsheet/dynamic/operators.py`.
4. The effect on D7's matching and on A-6: may a structurally absent column make a volume with an absent component be refused or accepted wrongly? An explicit example, computed.
5. Traces: from which amount on the regular rows are right, measured from 1e-300 to 1e-2 of the total. No quantised state on an exact path.

**Output.** `docs/derivations/F7-absent.md` (short: at most 150 lines), numbered falsifiable assertions F7.AB1 onward with tolerances and controls, a script `docs/derivations/scripts/f7_absent.py` with `--check` that computes the reference values without the package's own derivative code (high precision or a
closed form, two species at least), registered in the check-command manifest if this branch has it, else noted. The work order that implements it, in ten lines, with the files it touches: say whether it fits into F7-WO5 or stands alone.

**Records.** `docs/F7_DECISIONS.md` and one register entry (the register's next free number is R-1149; name the rejected alternatives).

Environment: `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, `PYTHONPATH=src`, `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS` = 1; runs through `~/.cache/line07/light.sh`, each in about a minute where possible. Your temporary files go in a new folder of your own
(`mktemp -d -p ~/.cache/line07`), not in the shared scratchpad; delete only what is in it. Scripts use `set -euo pipefail`.
**Report (200 to 300 words):** the rulings, the assertions' numbers, what was not decided, the size of the implementing work.
