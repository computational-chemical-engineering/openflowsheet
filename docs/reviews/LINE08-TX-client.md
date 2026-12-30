# A client with the served tools only runs a flowsheet in time (TX-design 14.4), 2026-12-29

**Set-up.** TX's head f83c1f9ba; the project holds `examples/level-loop-revision.json` as `level-drum-r1`. One fresh agent (Sonnet, 111,484 tokens, 8 min) with the MCP tools of `serve-http` and nothing else: no repository, no documentation. Its files, scripts and jobs: `~/.cache/line07/txclient/{desk,plant}`. The numbers below marked (o) were read again by the orchestrator from the stored chunks.

**Tasks.** (1) 30 min from the steady state, feed +20 % at 60 s: level and pressure at the end, highest level, verified or not. (2) The same with the level setpoint 0.5 to 0.6 at 600 s. (3) The same as (1) with an event at level 0.55.

**Outcome.** All three run and `VERIFIED`. (1) 0.49340, 981.28 kPa (o), highest 0.54358 at 453.3 s (o; the client: 0.54359 at about 450 s). (2) 0.60660, 980.73 kPa (o). (3) No event: the level stays below 0.55 (o); a trial at 0.54 fires at 336.33 s (the client's).

**The default of 14.4 does not hold.** A scenario with an input can be written from the refusals with some guesses; an event took about ten wrong tries and guessing, and the results could not be read.

| # | What | Evidence |
| --- | --- | --- |
| C-1 | **No tool returns a value of the trajectory.** `get_artifact` on a `trajectory_chunk` decodes the bytes as text: a list of garbled strings. `trajectory/manifest.json` has `variable_ids_sha256` and `variable_count`, not the names. `TrajectoryReader.column` exists in the library and no operation uses it. The guide says only that the trajectory "is in the job's other files". The client got its numbers from base64 in checkpoints of extra runs with a breakpoint every 5 s and named the columns by their size. | `src/openflowsheet/dynamic/trajectory.py:157`, job-000004 (o) |
| C-2 | `get_stream_table` of the job is refused, "wrote no replay_bundle": no state at the end in any other form either. | the client |
| C-3 | The schema of a scenario is nowhere in the tools; `document_kind` of the kind `transient` in `list_capabilities` is null. | `registry/builtin/runs.json` (o) |
| C-4 | A wrong part inside a `oneOf` answers "is not valid under any of the given schemas" and nothing else: `target`, and the body of an expression (about ten tries for `{"v"}`, `{"c"}`, `{"op", "args"}`). | the client |
| C-5 | `piecewise_constant` with as many values as times: the job is accepted and then fails `schema_invalid` at `/values`, without the rule (one value more than times). | the client |
| C-6 | A member that is missing is named one per refusal: five rounds for an event, more for a program. The value of `program_format` is told only after a wrong one; `zzz` as a program gives `functional_program_invalid`, and only `explain` names the member `programs`. | the client |
| C-7 | `commit_change` answers a flowsheet with dynamic units with `SCHEMA-01` FAIL, `mode_unsupported(steady, drum)`. True for a steady solve; nothing there says that `submit_run` runs it. | (o) |

**What cost most, in its words:** the scenario's schema with an example of an expression; a tool that returns named values of the trajectory as numbers.
