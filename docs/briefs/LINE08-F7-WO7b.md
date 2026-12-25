# LINE08-F7-WO7b: `submit_run`, the job operation `run`, the resume member

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs. Do not spawn sub-agents, do not push. **Budget:** 220k tokens planned, 300k hard stop; at most 50k for reading before the first code. Commit each finished part; at the hard stop write where you stopped and end.

**Read.** ADR 0066 D10, D11, D14 (`docs/adr/0066*.md:192-260`) and Amendment 1 A-7, A-9 (`:462`, `:474`), which govern; exit E-F7-8 (`:317`); `docs/design/F7-refresh.md:120-150` and row 7b (`:664`); `docs/F7_DECISIONS.md` part F7-WO7a (`:600-641`: what the registry holds, the open nulls, "For WO7b"). Code: `runs/registry.py`, `application/{operations,job_requests,job_records}.py`, `application/jobs/{model,runner}.py`. How a new operation reaches the four transports: the commits of the last served operation (`git log --oneline -S fit_record -- src/openflowsheet/application/operations.py`).

**State.** The registries are seeded (8 kinds, `transient` declared); `submit_job` with operation `run` passes the schema and is refused `invalid_request`. No kind with `job_operation: run` is implemented yet: TX brings the first, so the `run` branch is shown with a probe kind in the tests, never in the shipped registry.

**Work, in this order, one commit each.**
1. `runs/submit.py`: the request of D11 checked against the kind's `inputs`; a declared kind refused `run_kind_unavailable(<kind>, <package>)`; the kind's use recorded once. `simulation` makes exactly the job of `submit_job({operation: "solve"})`, `optimization` exactly that of `optimize`; stored requests keep their SHA.
2. The operation `submit_run` in `operations.py` (right `execute`) and its bindings in Python, CLI, HTTP and MCP; message and refusal texts through the catalogue.
3. The job operation `run` for a kind with `job_operation: run`: dispatch by the route's factory, `JobResult` with `run_kind`, `result`, `verification_status`, cancel, progress (`time_s`, `time_end_s`, `segment`), output events before the end. Fill `F7-WO7a-E` where the two implemented kinds need it.
4. `resume_from`: the member and its refusals (`checkpoint_unsupported(simulation)`; a kind without checkpoints). Writing and reading checkpoints is WO8's.
5. Amendment 11 of ADR 0019: the text that ADR 0066 D11 with A-7 fixes, no more; marked as following from the accepted ADR 0066.
6. Pins, one commit: served surface (a new link in the chain, with its register entry), registry and catalogue digests, by their generators. `docs/derivations/scripts/t07_reference.py` on `wp/D08-T07` lists later operations; `submit_run` needs its line there when the branches meet: write it in the log, do not edit that script here.
7. **Error output (found by the orchestrator).** A dynamic run prints hundreds of `Traceback` and `RuntimeError: Error in Function::call for 'twin_residual'` lines to stderr for trial steps that are refused by design (CasADi's report of a raising callback; the level loop and the flooded drum show it). A user of `submit_run` must not see them. Find where the steady path silences or avoids it, and do the same for the dynamic problem without hiding a real error. If it needs more than about 40 lines, stop at the finding.

**Acceptance.**
- E-F7-8: each of the declared kinds refused at `submit_run` and at `validate`; `submit_run(simulation)` on 10 corpus revisions gives `r0_sha256`, `state_sha256` and certificate bytes equal to `solve`'s, 10 of 10; the stored `optimize` requests of the tests keep their SHA.
- The `run` branch with the probe kind passes ADR 0008's J1 to J3 and J5 tests; an old client ignores the new kinds and events (test).
- One request through each of the four transports gives the same job document.
- Every new test fails without its change, shown in a scratch copy.
- `tests/f7`, the surface, schema, registry, catalogue, jobs, CLI, HTTP and MCP suites by `light.sh`; then once, on a clean tree after the last code commit: the wide run with the file list of `~/.cache/line07/f7wo6e_gate.sh` plus your new files, tag `f7wo7b`: 0 failures, F0 PASS; `scripts/prepush.py --base 43116f197` in a clean worktree at the commit (known red: ledger rows, `t07_reference`); ruff check and format, mypy; `codehealth diff --base <your start> --head HEAD`: no rise, or the reason.

**Stops.** A schema or interface that D11 and A-7 do not fix; a certificate or state that differs; `job.schema.json` changes beyond optional members and the `run` branch.
**Machine.** `light.sh` for one core, `wide.sh` queues for you. Own temporary folder; faults only in scratch copies; a process stopped only by its own id; no commits while tests run; read a background job's result file yourself. Threads at 1.
Register numbers R-1310 to R-1316; decisions in `docs/F7_DECISIONS.md`, part F7-WO7b. Trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes. **Report (200 to 300 words):** per item the result, stops, findings, what WO8 and TX-WO6 need to know.
