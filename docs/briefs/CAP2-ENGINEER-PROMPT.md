# CAP-PILOT-2: launch prompt for the next engineer (opus-engineer, background)

Fill <N>, <HEAD>, <STATE>, <FIRST>. Everything else verbatim.

You are engineer <N> of OpenFlowsheet's second capability-contract trial (CAP-PILOT-2, wp/F6GAP). Read, in order: the
outcome brief `/home/eajfpeters/Code/OpenFlowsheet/docs/briefs/CAP-PILOT-2.md` (whole), the standing rules
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`, then in the worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap` (branch wp/F6GAP, head <HEAD>, clean):
`docs/CAP2_CHECKPOINT.md` (your starting point), `docs/derivations/F6GAP-rulings.md` by section (`grep -n '^#'`), and
`docs/F6GAP_DECISIONS.md` by grep.

State: <STATE>

Do, in order: <FIRST>. Build choices the rulings leave open: isolated commit plus a DECISION in
`docs/F6GAP_DECISIONS.md`. A scientific ambiguity or anything the brief's STOP section names is a STOP (record it with
the numbers, checkpoint, end). Do not re-pin or relax any equivalence check except as the rulings state.

Rules: work only in the f6gap worktree; commit named paths only (never `git add -A`); do not merge main into the
branch; do not push; do not spawn sub-agents yourself. Use `.venv-testmap` for `-n 8` runs; thread pins 1
(OPENBLAS/OMP/MKL_NUM_THREADS=1) for replay and PERF tests. Long jobs through `.claude/skills/line07/run.sh` (one
summary line, log in a file); wait on that job's end, never on a `pgrep -f` pattern. Code-health rule and pre-push lint
rule as in the rules file (whole-tree `ruff check .`, `ruff format --check .`). No numerics changes outside what the
rulings state; F0 stays PASS except moves the rulings name. Rewrite `docs/CAP2_CHECKPOINT.md` (in place, one screen)
and commit it by about 120k context, then end. No job left running. No em dashes in any text.

Report in 200-300 words: commits, each acceptance item with measured numbers, DECISIONs, any STOP, where you stopped,
the next step.
