# REL080: review of the preparation of 0.8.0

Independent review, `reviewer` agent, 2026-12-31. Range `a572b1d0e^..ea3ee11ed`, branch `wp/REL080`. Brief
`docs/briefs/REL080-REV.md`. Faults were planted only in clones outside the repository, removed afterwards.

**Verdict: the release candidate (K3) may follow after a small fix round. No must-fix.** S-1 to S-4 change files
that the candidate contains, so they belong before C.

## Must-fix

None found.

## Should-fix, before C

- **S-1. No wheel check sees a wheel whose tool list cannot be read.** Failing case: `"descriptions/*.md"` removed
  from the package data in `pyproject.toml`, one commit on the head. `wheel_data_check.py` passes in all five modes
  tried (plain, `--l08`, `--f1-f3`, `--f2`, `--x17`), and so do `tests/test_t08_w4_package_data.py` and
  `tests/test_t08_w2_inventory.py`. On that wheel `mcp.tools()` raises `FileNotFoundError`, so `serve-mcp` cannot
  list a tool. Cause: `scripts/t08_dist.py:118-136` expects only what the patterns name, and the probe of WHEEL-L08
  calls `dispatch`, not the tool list. `t08_rc.py install-check` names no tool either (read, not run). Table D-5 of
  `docs/briefs/REL080-line-0.8.md:97` says that `submit_run.md` and `get_trajectory.md` are used by `WHEEL-L08`:
  they are not, nor are `exchange-record.schema.json` and `optimization-checkpoint.schema.json` (deleted one at a
  time in an installed copy, nothing fails). **The head itself is complete:** 845 of 848 package files are covered,
  the other three are `README.md`, `registry.json` and `units.json` of the schemas. Minimal repair: `l08.data_files`
  also compares the installed `mcp.tools()` with the checkout's, and the two schemas by digest.
- **S-2. Row U08 is false** (`benchmarks/t08/support_envelope.yaml:522-534`): it says the one resume is of an
  `optimization`. A `transient` job resumes too (L-F7-2, L-TX-7, `tests/tx/test_resumed_job.py`). See ruling (a).
- **S-3. The comment of the line file is out of date** (`release/lines/0.8.json:18-25`): A-18 is "proposed, not
  applied" and the mode of WHEEL-L08's script "still to be written". Both are done.
- **S-4. Three sentences of the resume text** (`docs-site/guide/optimisation.md:126-128`; the first also in
  `runs-in-time.md:113-114`):
  1. "It is refused": the job is accepted and ends `failed` with `checkpoint_incompatible`
     (`tests/test_f7_optimize_resume_nlp.py:176-183`).
  2. The same platform is needed too, not only the same versions: the environment record is compared (R-1407,
     `studies/nlp/revision.py`, `_envelope`).
  3. A changed checkpoint file itself is `invalid_request`; only changed start files are `checkpoint_incompatible`.
- **S-5. "A fix is queued"** for dormant splits (`optimisation.md:191`) rests on D-84 of `docs/OPT_DECISIONS.md`
  (2026-11-08) only. No work order or release for it was found (searched: roadmap, progress, STATE and WORKORDERS
  files, FRANK_QUESTIONS, support envelope, decision register). Say "no release is planned for a repair".
- **S-6. The second place of the refusal has no test.** With `parsed_revision` in
  `application/v2_dynamic.py:263` put back to the plain parser, `tests/tx/test_transient_version_1.py` still passes
  (5), and a run in time whose revision is the id of its own scenario ends `internal_error`. At the head that job
  ends with a typed error. Add that one request as a test.
- **S-7. The A32 clause has no entry in `docs/decision-register.md`** (searched "A32" and "926980b4a"). Record it
  with the rejected alternative.

At the cut, not now: the message catalogue digest in the notes draft (line 171, `4ae4bd2e261c`) is
`cb38f58dbbfa` at the head. The row is marked PENDING.

## Rulings

- **A32, v2 clause (926980b4a): confirmed.** Rights attach to the content. The copy must equal a vetted component in
  every value, the citation included; the vetted side is read from the files and the committed index, not from the
  copy. A register row would vouch for any record that names that `user.*` source. Tried here: changed id, citation
  and version are refused; a planted comparison of ids only fails its own test. Known width: any path, and any of
  the five vetted files; the member `legacy` is not compared.
- **(a) U08:** correct it in the fix round, as the default says. Capability "Resume of anything but an
  `optimization` or a `transient` job"; name both resumes; emit `docs/support-matrix.md` again.
- **(b) Hints of three messages:** 0.9, agreed. An edit moves the catalogue digest and the messages are right.
- **(c) `environments verify` and `~/.local`:** 0.9, agreed. It fails safe: `environment_problems()` refuses foreign
  modules at the run, so no wrong result follows, and `install.md` warns.
- **(d)** Q-3 keep "no" (c_34 would leave the signed card; the notes say that `cancel_job`'s text is wrong, and that
  is so). Q-4 and Q-5 done. Q-6 keep: dispatch the reactor job once before K3. Q-7 keep.
- **A-18, condition (iv), for K4:** in (i) "its verdict document" is the campaign's, of 2026-11-30, which cannot
  record a run at C. Read (iv) as `docs/reviews/REL080-verdicts.md`; no change of the accepted text is needed. T10
  has **seven** answers "unsupported" (`V17-c3-registration.md` 7.3). The new test covers two, resume and a run in
  time. K4's brief must ask for all seven at C, since nothing mechanical enforces (iv). At the head all seven hold:
  no operation or tool installs, publishes or deletes a revision, none signs in by OAuth, and `T06-revision-v1` is
  refused `unsupported` by `submit_job`, `submit_run` and `get_solve_policy`.

## What was checked

**Release checks.** `L08-LINE`: the 23 registered counts equal the collected ones (126 cases). `WHEEL-L08`: with the
lock and web patterns removed it fails, by `l08.data_files` and the controls; nine schemas and two reactor files are
each seen when deleted. Planted in the line file or the workflow, each fails its test: a wrong case count, `v17-c2`
for `v17-c3`, a masked environments step. The two new scopes of A-18 give a digest, the same at `c70c17b38`,
`a572b1d0e` and the head. The text of A-18 says what the two cards say. `X07B-ENV` was read: no hole found.

**Refusal of a version 1 revision (71f01afda).** About 17 kinds of request (by id, inline, an artifact as the
revision, no scenario, two kind versions, `validate`, `submit_job`): none gives `internal_error`. With the refusal
removed the test fails. The change touches the kind `transient` only; no steady or version 1 answer changed in the
runs made, nor by reading.

**Statements: about 60 of about 225** (157 in the notes entry, about 70 in the changed pages).
- The four claims that rested on a log or review are **true and reproduced** with 0.7.1 and the head: `ipopt.opt`,
  the zero feed with a flowing hint, N1/N2, the old W3 digests.
- The replay text of `concepts.md` is **true**: three 0.7.1 bundles give `compatible_reproduction`, `MISMATCH`, one
  `extension_changed` and equal numbers; a version 1 bundle replays exact, so its last sentence holds.
- Also reproduced: 0.7.1 on a project with a run in time answers `internal_error` to `list_jobs`; the same run is
  `VERIFIED` with every step kept and `UNVERIFIED` at an interval; an nlp environment of 0.7 is refused.
- The audit's six undecided statements: dormant splits, thermal ports, zero flows and held assessment regimes are
  true by the code (read, not run; the zero derivative of a floor: `assessment/cost/forms.py:21`). Windows Job
  Objects: true by the code and the X07b records. Not decided: the 260 character limit with `LongPathsEnabled` (no
  original in the repository).

## What this review does not establish

- Nothing was run on macOS, Windows or aarch64, nor at C. `X07B-ENV` and the four legs of `L08-LINE` rest on CI.
- `install-check` and `V17 carry` were not run. Of the V17 record test only the campaign's name was attacked, not a
  changed run digest or an extra link. The plant that takes a leg from `L08-LINE` did not apply, so it is untested.
- The other three quarters of the statements were not checked.
- The accepted parts of A-18 were not judged again, and F0, the 776 and 505 tests and `prepush.py` were not repeated.
