# LINE08-TX-PROF: where the time of a run in time goes

Build lane, `opus-engineer`, **read only**: no change to `src/`, no commit. Worktree `.claude/worktrees/txprof`, detached at 7d8f36d59 (TX-WO6 with its certificate). Do not spawn sub-agents. **Budget: 100k tokens planned, 150k hard stop.** Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, in worktree d08f7c.

**Why.** Speed is a goal of the user. A drum's run of 4000 s takes about 40 to 60 s of CPU, and its certificate another 37 to 40 % of that. Before anyone changes something we must know what the time is spent on and what each possible change is worth. Gate G5 of `docs/design/TX-design.md` section 10 asks for the same split.

**Measure** (CPU time, one thread, OPENBLAS, OMP and MKL threads 1; TX-4 and TX-9B at rtol 1e-6 and 1e-8 as `tests/tx/documents.py` builds them; a third with more components or units if one exists, else say that none does):
1. The run, split without overlap: opening; steps (property calls, assembly of residual and Jacobian, factorization and solve, stability tests, error test and control); location of events; regrouping; ledger; record and files. Counts beside the times: steps, solves, evaluations, Jacobians, factorizations, stability tests, property points, and time per accepted step.
2. The certificate, split the same way (openings by the flash, rows, stability, reading and binding).
3. What is work and what is Python around it: profile with a sampling or deterministic profiler and check its split against plain timers, since cProfile inflates small calls. State the overhead.
4. Work done twice: equal property points asked for again (count by exact key, as the exact cache would see them), Jacobians that could not have changed, stability tests at states where nothing is near a boundary, repeated openings.

**Then** a table of at most eight possible changes, each with: the share it can save (measured upper bound, by replacing the part with a recorded answer where that is cheap), whether results stay bit-equal, which accepted text it would touch, a size (S, M, L). Say which of them SCALE-B (`docs/design/D08-scale.md` WO-B, the trials of a stability test evaluated together; being finished now) and SCALE-C (WO-C, a compiled PR kernel) already bring, and what they are worth **here**, since those figures were taken on steady columns. Recommend an order, and where to stop. The design lane decides; you build nothing.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, one process, through `~/.cache/line07/light.sh` (never nested; the slots are shared with other agents and the machine is busy: CPU time, median of 3 for the totals). Scripts, logs and raw numbers in `~/.cache/line07/txprof/`.
**Deliver:** `~/.cache/line07/txprof/REPORT.md` (at most two pages, tables first; no em dashes), written so that it can go into `docs/reviews/` as it is.
**Report (at most 200 words):** the split of TX-9B's run in percent, the three changes worth most, what surprised you, what is not measured.
