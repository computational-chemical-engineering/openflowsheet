# REL080-WA decisions

- DECISION (item 1): where the refusal is made -> at admission (`ValidationService._run_admission`), so no job exists and `submit_job`'s
  operation `run` has it too. `v2_scenario.parsed_revision` is the one reading of the stored revision; the binder and `validate` with the
  task `transient` use it, so a revision that does not parse is a typed refusal there as well. Alternative: only a catch in the route, which
  leaves a failed job. Reversible by: the one commit.
- DECISION (item 1): which code -> `unsupported` with `detail.code` `mode_unsupported`, `mode` `dynamic`: what `validate` with the task
  `transient` already says of a version 1 revision. The message adds what to do. A document of neither version is `invalid_request`,
  `schema_invalid` at its member. No catalogue text, description or schema changes. Alternative: `schema_invalid` at `/schema_version`, which
  says "correct the member" and misleads. Reversible by: `_check_runs_in_time`.
- Item 1, V17-T10: both requests stay refused. The resume of `job-000001`: a solve writes no checkpoint and its kind takes none
  (`checkpoint_unsupported`), `solve` has no `resume_from` (`invalid_request`), and a run in time of its revision is refused as above. T10
  says "at time zero"; the test's step is at 1 s, because a step at t0 is refused for its own reason before the revision is read.
