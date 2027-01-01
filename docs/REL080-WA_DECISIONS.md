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
- X13-Q9 (checked before item 2): the user has not answered it; its default is no (`docs/LINE08_DECISIONS.md`, 2026-12-25 06:58Z). It does not
  stop item 2: neither `benchmarks/x13/components.yaml` nor `examples/reactor-records.json` is shipped. `[tool.setuptools.package-data]`
  names neither, packages are found under `src` only, `MANIFEST.in` includes nothing, and `scripts/t08_dist.py` (`classify_sdist`,
  `classify_wheel`) fails a build with any member outside the package, the licences and the metadata. Measured in item 3's build, below.
- DECISION (item 2): `source.version` of `user.x13` keeps the SHA-256 of `components.yaml`: equal in all but the source's name. The member
  `legacy` is left out, because the registration refuses it. Alternative: a version of its own. Reversible by: the file.
- DECISION (item 2): no generator script; `tests/x13/test_x13_examples.py` holds the file to the shipped test records, and the README's lines are
  what the test runs for each of the four examples. Alternative: a script with `--check`. Reversible by: adding it.
- DECISION (item 3): the item's checks and probe are in a file of their own, `scripts/wheel_l08.py`; `scripts/wheel_data_check.py --l08` is
  the command (as `release/lines/0.8.json` has it). `wheel_data_check.py` has 1640 lines and four items. The probe appends `scripts/` to the END of
  its path, for the shared helpers; `openflowsheet` still comes from the environment, which WL-2 checks. Alternative: in the old file.
  Reversible by: moving it.
- DECISION (item 3): one project per reactor, each with its own registration: both change sets state `expected_revision` null, so the second is
  refused in a project that has a head. WL-5's digests are compared per project. Alternative: a changed `expected_revision`.
- DECISION (item 3): the last three controls are the whole installed probe again, not an edit of its document, so "exactly" is measured over every
  finding. The first is an edit of a copy.
- X13-Q9, measured: the wheel (852 members) and the sdist (933) that item 3 built at `33849494b` hold no member with `x13`, `examples` or
  `reactor-records` in its name (before a fixup of `wheel_l08.py`'s `git show` arguments and of item 1's condition).
- Item 1, corrected after the wide run: the check first held for every run kind whose problem form is `dynamic` and refused the probe kind of
  `tests/test_f7_run_job.py` and `tests/test_f7_resume_job.py` (21 failures), whose own route reads version 1. It now holds for `transient` alone.
- **STOP (item 2, for the design lane or the user): `tests/test_t08_w2_inventory.py::test_a32_v2_records_pass_the_v2_clause` FAILS.** T08.A32 asks
  of every committed real v2 record that its SHA is a vetted file's in the legacy index, or that each of its sources is `permitted` in the
  packaged rights register. The nine records of `examples/reactor-records.json` equal vetted ones but for the source, so their SHAs differ,
  and `user.x13` has no row. NOT resolved here: each way out is a rights assessment or a wider rights check.
  (a) A row for `user.x13` in `src/openflowsheet/records/rights-register.json`, on the basis of `legacy.x13`'s row (`permitted`, cite NASA TM-4513).
  It is package data, and an installed package then tells a user who registers the file that its rights are permitted.
  (b) A clause in the test: a record that equals a vetted one in all but the source's name and `legacy` passes. The altered copy that F3
  review 2 S8 refuses stays refused. No product change.
  Proposed: (b), because the values are the vetted ones and the shipped register then says nothing on a user's source. The branch does not go green
  before one is chosen.
- **DECISION (the orchestrator, 2026-12-31, on the STOP above; the package's `reviewer` confirms or reverts it): way (b), exactly.** T08.A32's v2 clause
  also passes a component that equals a component of a vetted file in every member but the name of its one source, which must be `user.*`, and `legacy`.
  The comparison is of the SHA-256 of the two contents with the source under one fixed name; the vetted side is read from the vetted files and only for
  record SHAs that the committed index lists, so the record itself decides nothing. Controls, each refused: a changed value, note or origin, a second
  source, a source that is not `user.*`; F3 review 2 S8's altered copy stays refused. Rejected: (a), because the packaged register would call a
  user's own source permitted; no file, because then an installed package has no records for the four examples (F-2). What it does not
  settle: X13-Q9, the shipping of these data in a wheel, which stays no. Reversible by: the one commit.
