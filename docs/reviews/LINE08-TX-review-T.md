# TX-REVIEW-T: design review of three tool texts (`get_trajectory`, `submit_run`, `get_artifact`)

Design lane, `reviewer`, 2026-12-29. Head 41a76f556. Brief `docs/briefs/LINE08-TX-REVIEW-T.md`. Scripts, logs, project: `~/.cache/line07/txrevt/` (`client.py` is the MCP client; `q2` the client's path, `q1`, `q3`, `q4`, `q5` the tries). Every number is from a call over MCP stdio at this head unless it says "read".

## Verdicts

| Text | Design lane | Must change before the user signs |
| --- | --- | --- |
| `get_trajectory.md` | **approve with changes** | T-1, T-2, T-3: two statements are false for documents that the served schema allows, one invites a wrong conclusion |
| `TX-WO17-submit_run.md` | **approve with changes** | T-1 (second half), T-5 |
| `TX-WO17-get_artifact.md` | **approve** | none; T-4 is one sentence more, recommended |

The code does what was specified. The faults are in the words, and in one sentence of Amendment 5. With the words below the entry in `REVIEW.json` may be `reviewed` for the exact new text; for the present ones it is `changes_requested`.

## Question 3: what would mislead (most severe first), with the words

**T-1, must fix. A run that stopped early looks finished.** The example with `max_steps` 30 stops at 93.56 s of 600 s. `get_job`: `completed`; `get_job_result`: `VERIFIED`, `error` null, no member `end`; `get_trajectory`: `"complete": true`. Only `span[1]`, and `end` in the file `result.json` (`time_step_refused`, `step_limit`), show it. The text ties `complete` to running and cancelled jobs only and calls `span[1]` "the end"; `submit_run` says `"end" in the result`, and the answer of `get_job_result` has no `end`: it is in the artifact that its `result` names.

**T-2, must fix. "A restart (an input step, an event) has two rows at one t."** Not for an event with `actions: []`, which the schema calls "recorded only". The example with its event so changed: the event is at 156.411479 s in `result.json`; `t_from` = `t_to` = that time gives no row, and the nearest rows are at 147.85 and 160.07 s. The build log says this (`TX_DECISIONS.md`, TX-WO17), and the guide has it right ("an event that changes something"); the tool's text has not.

**T-3, must fix. "Every number is a stored row, never interpolated."** With `"record": {"interval_s": 50}` the stored rows between two steps come from the integrator's polynomial (`dynamic/record.py`, read), such as the one at 400 s. A restart then has one row, not two: at 60 s and 156.41 s only the row of order 0. The run is `UNVERIFIED`. The highest level is that of the recorded rows, 0.538139 at 400 s against 0.538187 at 409.9 s with `every_step`.

T-1 to T-3 in `get_trajectory`, 1499 characters (paragraphs 1 to 5; the last two stay as they are):

```text
Read a run in time (a "transient" job): its quantities against time, in SI. Returns {"job_id", "complete", "span", "variables", "fields", "rows", "summary", "thinned", "returned", "stored", "next_cursor"}.

With job_id alone it lists the variables (id, kind, unit; in pages), no rows. Then send "variables", 1 to 100 ids: a row is [t, order, a value per variable], as "fields" says; t in s. A restart (an input step, an event with actions) has two rows at one t: before it, and after it with order 0. An event without actions has none; its t: run_result. With "record" an interval, rows between steps are interpolated and a restart can lack its first row.

"t_from" and "t_to" (included) choose the rows, maybe none; the last state: both span[1]. "summary": first, last, least and greatest value, with t, over all stored rows chosen, also when thinned.

More than "max_rows" (2 to 2000, default 200), or than fit in 64 KiB, are thinned; first, last, extremes, restarts stay; "thinned" counts those lost; null: no row left out. "every": true pages through all ("cursor": the "next_cursor").

An unfinished job gives what is written ("complete" false). A run can stop before t_end and be "complete": see span[1]. Refusals: not_ready (no row yet), not_found (no trajectory), invalid_request (names the nearest ids).
```

**T-1 in `submit_run`,** for "Read values against time ... stopped early.": `Values: get_trajectory. A run that stopped before t_end is "completed" too: "end" in its run_result (get_artifact) says why.`

**T-5, should fix, `submit_run`.** `resume_from` takes the whole entry of the job's `outputs` (kind, id, hash, size, name). With `{"artifact_id"}`, the form the text has just taught for the scenario, the refusal says only "is not valid under any of the given schemas". And a checkpoint that does not fit is not refused: a job is made and fails. For the `resume_from` sentence: `resume_from: a "run_checkpoint" output, whole; same documents, options, policy, program version, else the job fails.` With both changes the text has 1500 characters, the limit.

**T-4, recommended, `get_artifact`.** `get_job_result` sends the reader to `get_artifact` for "the run's files"; a `trajectory_chunk` comes back as garbled text without an error (the trial's C-1). After "transient-result.": `A trajectory_chunk is binary: use get_trajectory.` (1444 characters).

## Question 1: the statements

| Text | Statements, about | Tried by a call | Wrong | Not decided |
| --- | --- | --- | --- | --- |
| `get_trajectory` | 30 | 27 | 2 (T-2, T-3) | the default of 200 rows and the right `read` were read in the code, not tried |
| `submit_run` | 30 | 21 | none; 2 loose (T-1, T-5) | "simulation" and "optimization" as `submit_job`'s; policy and program version at a resume; the right `execute` |
| `get_artifact` | 20 | 10, both of the new paragraph | none | the older, signed half (bundle members, `/variables/<id>`, replay modes) |

Held, among others: `span[1]` finds the last row also at 93.55574108370885 s; 21 columns by 605 rows give 182 thinned rows at the 64 KiB limit, and 605 in four pages, each once; with `max_rows` 2 and 3 `thinned` counts 4 and 3 extremes and 2 restarts; a running, a cancelled and a timed-out job have `complete` false; a resumed job has all 89 rows from t = 0; `/examples/0` runs, and at the default depth it is elided; the four options of the text are accepted; five schemas are served.

Smaller, no change asked: a row cursor sent with `job_id` alone pages the list of variables, without an error. The page of that list is `max_rows` long, which only the docstring says. A wrong option (`{"rtol": "x"}`) makes a job; a wrong scenario does not. `dynamic-scenario` refers to `quantity` (the values of `variant_parameters`) and `transient-result` to `balance-ledger`; neither is served. Serving both is additive.

## Question 2: over MCP (stdio), from the served list alone: PASS

38 tools. The example has the `content_sha256` of `list_revisions`; submitted with it, `not_ready` while queued, then `VERIFIED`, 89 rows, 21 variables. At 600 s: level 0.531614, pressure 996,351.0 Pa. Extremes: level 0.538187 at 409.90 s; pressure 985,000.0 Pa at 156.41 s (the event) and 997,057.9 Pa at 0.42 s. `every` with 10 rows a page: 10 rows, then the next 10, without a summary. Refused: `drum~level` (`invalid_request`, names `drum~x[level]`, `drum~x[p]`, `drum~x[h]`); a transient job that failed before its first step (`not_found`; a steady job was not tried); `t_to` before `t_from` (`invalid_request` at `/t_to`). The served `submit_run` and `get_artifact` had their old texts, as they must before the card, so the path to the schema was taken from the proposed text. Each server ended with its client; none is left (checked by process list).

## Question 4: Amendment 5

It says what was built, but for three sentences.
1. *E-2, Rows* (**must fix, with T-3**): "Nothing is interpolated". Write: "The operation makes no row; a time between two rows has none. With `record` as an interval, stored rows between two steps come from the integrator's polynomial, and the row before a restart is there only where a recorded time or a checkpoint falls on it. An event without actions has no row."
2. *E-2, `complete`* (**must fix, with T-1**): said for unfinished jobs only. Write: "`complete` is true when the job wrote every row it made, also where the run ended before `t_end`."
3. *E-3* (should fix; read, not run): "No stored artifact has such an id". A revision may be named `schema` (`job.schema.json#/$defs/id`), and its replacement report is then stored as `schema:model_replacement:<instance>` (`revision_service.py:534`), which `get_artifact` refuses as "no such schema". Smallest correction: look in the store first for a `schema:` id that is not one of the five.

**Would 0.9 have to break it?** I see no need, once 1 and 2 are in: as they stand, both are promises that 0.9 would have to take back. `fields` names the columns, the cursor is opaque, the ids are those that a scenario's programs use, and display units, a list of restarts or derived quantities are additions. `transient` is listed as `core`, so D17's "preview" does not cover this operation. **Needs a decision, small:** `rows` holds numbers only, so a quantity without a meaning (the enthalpy of a stream without flow) is its stored number, where `get_stream_table` gives null for a value that cannot be given (its text). I would say so in the amendment and keep numbers; a null later would be a break. I did not try such a stream.

The same words stand in the guide (`docs-site/guide/runs-in-time.md:63`, and `:92` for an interval), `contract.py`, `local.py`, `interfaces-frozen.md:155`, the title of R-1458 and the card; they change with it.

## Question 5: the debt

**Accept.** The scan counts seven parameters, 2.0 points in the protocol and 2.0 in the facade: exactly what `get_stream_table` has in the same two files. The service below takes one `TrajectoryQuery` and has no debt. Each parameter is a member of the request on every surface; joining `t_from` and `t_to` would lower the number and make Python differ from HTTP and MCP. Record it with that reason.

## Not examined

HTTP and the command line by a call; the web pages; the tests beyond a reading of `test_tools_only.py`; a damaged chunk; a job whose worker died; a co-simulated run; the characters of the whole served list.
