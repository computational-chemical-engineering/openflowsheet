# LINE08-TX-WO7: checkpoints, resume, decision records and `forced_replay` of a run in time

Build lane, `opus-engineer`. Worktree `.claude/worktrees/tx`, new branch `wp/TX-WO7` from the head of `wp/TX-WO6` (the certificate of TX-WO6A is in it). Do not spawn sub-agents, do not push. **Budget: 270k tokens planned, 340k hard stop** (then commit what is complete, write where you stopped, end; `forced_replay`, items 4 and 5, is the part to hand on). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1417, R-1418.

**Why it matters.** Under error control a checkpoint is refused by name today (`checkpoint_incompatible(integrator)`, TX-MRG item 3), so a long run that is interrupted starts again. This order ends that.

**Authority.** `docs/design/TX-design.md` section 7 ("Checkpoint", "Cold restart", "Decision records and `forced_replay`", "What TX needs from F7"), 2.5 (*Resume (WO7)*: a checkpoint due between a group and the first accepted step is written after that step), section 9's row WO7 with its controls, gate G4; TX-A12 and TX-A13 in `docs/derivations/TX-registration.md`; ADR 0067 D8 and ADR 0066 D14; `docs/TX_DECISIONS.md`: TX-MRG items 2, 3 and FINDING TX-MRG-B, TX-FIX-B-5, and "For TX-WO7" in TX-WO6.

**Build.**
0. A gap that the orchestrator read in TX-WO6A's certificate, first and alone in its commit. `verify/trajectory_checks.py`, `_start_step`: a start step longer than half of the next row's s fails `start_steps`. Section 7, item 2 says "unless an event ends that step", and the recorder stores the start row for every step longer than delta. So a sound run whose first step is ended by an event or a breakpoint between delta and 2 delta would be `FAILED`. Show it by a test (a stored run built for it will do), then make the exception as the section has it and no wider; the test of a start step that is too long without an event must still fail.
1. The control's memory in the checkpoint's `integrator`, by the names of section 7 (`ints`: order, steps_at_this_order_and_h, starting, accepted; `floats`: h_next), `t_r`, up to 7 rows `{s, x, X, q}` with the slope row. If a state that decides a digit has no member there, that is a finding: show it by a run whose resume differs, propose the member, and go on.
2. `resume` under error control. A resumed run does not refine its start again (TX-FIX-B-5).
3. The route: `files.checkpoints` to the loop, `resume_from`, the result's `checkpoints`; `_Follow`'s own closing of chunks goes; the refusal in `_options` goes. An interrupted job (cancel, C-16: a chunk before the last) leaves a checkpoint from which a new job goes on. The certificate of a resumed run: TX-design does not say whether it covers the rows before the checkpoint. Take the reading in which nothing is called checked that this job did not read, say it in a limitation if one is needed, and log it as an isolated choice.
4. `dynamic/decisions.py`: the records `step`, `step_rejected`, `event`, `segment`, `reinit`, as ADR 0067 D8 has them.
5. `forced_replay` with `ImposedControl`, through the replay modules; the start step in an imposed run (not verified so far, TX_DECISIONS) is measured first.
6. The settings of a run as one object, if it takes the arguments of `stepper.run` and `_Loop` below the limit without a changed bit (FINDING TX-MRG-B).

**Acceptance, fixed now.**
- **A12, bitwise, one build, one platform:** at rtol 1e-6, TX-4 and TX-9B (direct and through `submit_run` in the worker process) and the cubic drum with an event on the pressure armed, each resumed from the places of A12 that it has (inside a tracking segment; inside TX-4's 0.05 s layer; inside TX-9B's first saturated segment; the fourth, a TX-8 exchange, is TX-WO8b's): every later row, event, count, ledger entry and the end equal the unbroken run's, bit for bit.
- The controls of row WO7: one history row dropped, X replaced by x, a counter changed, `starting` changed: each changes a digit. A checkpoint due at an appearance is written one accepted step later. A record with one step altered gives `forced_replay_divergence`.
- A replay of TX-4 and TX-9B from their own records gives their rows bit for bit.
- A checkpoint of another revision, scenario, options, policy or data lock gives `checkpoint_incompatible` with what differs. TX-A13 is reported as not applicable.
- Runs without a checkpoint keep every bit: a hash per run of `tests/f7` and `tests/tx` before and after.
- The kind stays `declared`. Surface pins do not move but with a reason and through the chain in `m07a_rc.py`.
- `tests/f7`, `tests/tx`, the run-kind and replay suites, the changed files once in `~/.cache/line07/default-venv`; ruff; mypy; `generator_checks.py --affected <base>`; F0; `codehealth diff` against the base with no new failure (the existing layer edges are D08-TX-R8's, which runs beside you: do not move modules). A miss is reported as a miss.

**Stop:** an accepted text contradicts another or the code; a frozen interface would have to change. Then the smallest case, both texts, your proposal; the independent rest first.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts:tests:tests/f7:tests/tx`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh` (never nested; the slots are shared). Logs by `grep` and `tail`; scripts and logs in `~/.cache/line07/txwo7/`.
**Log:** part TX-WO7 in `docs/TX_DECISIONS.md`, committed before the last long run. Commits by named path, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes. The ledger hook refuses for merges of other branches only: then `--no-verify`, with the reason in the log.
**Report (at most 220 words):** per item done or not; the acceptance with numbers; the cost of a checkpoint in time and bytes; what TX-WO8b must know; findings; head; not verified.
