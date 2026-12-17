# LINE07-X08-WO3a3 (W2): the job's route re-bind carries the record stack (X08-WO3a2's STOP at c)

Build lane, `sonnet-implementer` (plumbing from a complete spec). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` on main (read it first). **Hard budget 100k context**: read by line range. No push. Report
200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **a19903e2** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/x08-wo3a3-scratch/`. The premise script: `~/.cache/line07/x08-wo3a2-scratch/premise2.py` (copy it; it
commits the X08 case through the CLI and solves it on the checkout and on the wheel; read its header for how to run).

## The gap (measured by X08-WO3a2, log worktree `docs/F6_DECISIONS.md` `## X08-WO3a2`)

The X08 case now commits READY_FOR_SIMULATION, but the solve job fails `revision_unsupported`
`unsupported(not_v2_compiled)` after 1-2 s: at execution the job re-binds its route through
`revision_run.bind_route` (`src/openflowsheet/application/jobs/runner.py:656`), which calls `_compiled(document)`
(`src/openflowsheet/application/revision_run.py:306-310`) **without** the record stack, so F2 again does not know W, H,
HO. Route selection already passes it (`runner.py:738-740`, `records=self.context.record_stack()`), per design round 5
§3.5 (`docs/derivations/F6-X08-round5-rulings.md` on main, lines 56-81). `_compiled` already takes `records`
(`revision_run.py:270`).

## Task (commits `X08-WO3a3: ...`)

1. `bind_route(..., records: StoreStack | None = None)` passes `records` to `_compiled`; docstring one sentence (design
   round 5 ruling 1). `runner.py:656` passes `records=self.context.record_stack()`. `revision_routes.py:43-51`
   (`bind`) gains the same optional keyword and passes it on; any caller of `.bind(` that has the project's context
   passes it (grep; list each in the log).
2. `revision_replay.py:444` (`_rerun_inputs`): first establish whether a bundle with solve path `v2_compiled` can reach
   it (v2-format bundles go to `_reproduce_v2` at :255-256, which reads `served_stack`). If it can, pass
   `served_stack(directory, local)` as `_reproduce_v2` does (:339-367); if it cannot, change nothing there and log the
   reason with `file:line`.
3. Tests in `tests/f6/test_record_admission.py`: `bind_route("v2_compiled", <X08 case document>, records=<the project's
   stack as the existing tests build it>)` is a `Route`; without `records` it is `Unbound("unsupported",
   "not_v2_compiled")`.
4. Log `## X08-WO3a3` in the worktree's `docs/F6_DECISIONS.md`.

Edit only `application/revision_run.py`, `application/jobs/runner.py`, `application/revision_routes.py`, (2) if needed
`application/revision_replay.py`, the test file and the log. An edit anywhere else, or in a file `compiler_sha256`
hashes (`compile/structure_v2.py:84` `COMPILER_MODULES`), is a STOP.

## Acceptance (judged on these alone)

- **a.** Step 3's tests pass; `tests/f6/test_record_admission.py` all pass.
- **b.** The premise run on the checkout **and** the wheel: commit READY, solve CONVERGED and VERIFIED (only
  `phase_admissibility.feed#feed.spec` `not_applicable`); wall time of each solve (about 390 s expected; no bound).
  Run it in the background through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo3a3-premise
  <cmd>` and wait for the notice.
- **c.** `compiler_sha256` 276e03ae unmoved; F0 PASS.
- **d.** Battery: copy `~/.cache/line07/x08-wo3a2.sh` to `~/.cache/line07/x08-wo3a3.sh` (GATE tag `x08-wo3a3`, diff base
  a19903e2, src exclusions the files above; `registry_sha256` is an attribute, not a call), through
  `.claude/skills/line07/run.sh x08-wo3a3 <cmd>` in the background, wait for the notice: GATE `matrix=1` standing, all
  else 0; pytest 0 failed; slice 8/8; matrix 26/55. b and d may run at the same time.
- A miss is a STOP: commit what is complete, log it, report.

## Report (200 to 300 words)

Commits; a-d with numbers (both solves' status and wall time); what step 2 found; STOPs; tokens used.
