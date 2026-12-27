# LINE08-TX-WO2d: the band of an event, with the kept iteration

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, branch `wp/TX` (head 8ee76ecd5). Do not spawn sub-agents, do not push. **Budget: 130k tokens planned, 200k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**Authority.** `docs/design/TX-design.md`, section 9, row **WO2d** (its three commits, files, "Pass", "Must fail" and "No change" are this order's acceptance), and section 2.6 from "Band of an event that reads algebraic columns" to its end. Then `docs/TX_DECISIONS.md`, parts TX-WO2e and TX-WO2f.

**Added by the orchestrator: a fourth commit, the kept iteration.** TX-WO2e and TX-WO2f tried to replace S_g by a better solve; both missed their criterion, so S_g is built *together with* the kept iteration: where a declared event reads an algebraic column, each solve of the row corrector (`bdf.variable` only) gets one more update with the matrix it has, before `Solved` is made, and the further state is judged again (bounds, underflow, row test). So the state stored, booked and read is one and the same (TX-WO2e-6). The trial code is in `~/.cache/line07/txwo2e.hi7s` (scripts `t/`; "kept"). Not the new-matrix rule of TX-WO2f.
Commit order: (1), (2), (4), (3). The scale S_g comes last and alone, because an independent check of R5's rule runs after your launch and could stop that commit; (3) must revert without touching the others.

**What is known.** With the kept iteration the noise at rtol 3e-5 in the water vessel is 9.2e-11 of the size (2.1e-8 without it); S_g's band is 1e-10 of the size there, so it is just inside, by arithmetic and not by a run. The signed band gives one false event there even with the iteration. The cost of the iteration: +28 to +36 % evaluations, -2.4 to +1.4 % Jacobians, +5 to +24 % time in runs that declare such an event; runs without one keep their bits. `FunctionalProblem.gradients` raises `TwinEvaluationError` for sqrt(level) at level 0: commit (1) removes the need for that derivative.

**Acceptance, fixed now, beside the row's.**
- (a) The emulated pair of vessels: 0 events at all nine tolerances of TX-WO2e, **3e-5 among them**; the noise over phi at each is logged. A false event at 3e-5 is a miss, reported as such; do not widen the band for it.
- (b) R5's table and the 24 thresholds as the row says, with the iteration on.
- (c) Commits (1) and (2) bit-equal in `tests/tx` and `tests/f7`; after (4) every run without an event on an algebraic column bit-equal, and `bdf.fixed1` untouched throughout.
- (d) The cost of (4) and of (3), each against the head, on the seven cases of TX-WO2e-5.
- (e) *Measured, no criterion:* the last bubble of the boiling water collapses 2.5 ms later at rtol 1e-6 (7.47354 s) than at 1e-8 (TX-WO2c's part of `docs/TX_DECISIONS.md`). With all four commits: its time and the jump of P at 1e-5, 1e-6, 1e-7 and 1e-8, and whether the event is one whose function is linear. State what the difference comes from if the numbers show it; change nothing for it.
- `tests/tx`, `tests/f7`, the message and schema tests, the surface suites, ruff, mypy, `codehealth diff` against 8ee76ecd5 without an unexplained rise, and F0.
**Stop:** any moved bit where (c) forbids it; a need for another number in the policy than `event_noise` as registered.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh`; timings one process. DECISION, FINDING and MEASURED lines in `docs/TX_DECISIONS.md`, part TX-WO2d. Register numbers, if needed: R-1361, R-1362. The text of ADR 0083's Proposed Amendment 1 is not yours: list what it must say about the iteration. Commits prefixed `TX-WO2d (n)`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 250 words):** each acceptance item with its worst number; (e); the cost; what the amendment must say; not verified.
