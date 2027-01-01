# POST080: three rulings after the verdicts of 0.8.0 (F-2, F-4, F-7)

**Authority.** Design lane (`specifier`), brief `docs/briefs/POST080-RULE.md`, on fb2aa630f, 2027-01-01. Findings: `docs/reviews/REL080-verdicts.md`, F-2, F-4, F-7.
**Status: Accepted** (card `ofs-09-release-rules`, A, verified 2027-01-01). Entered: R-1466 and §17.12 of the release procedure (A-19); R-1467 and §14.8 of the M02 note ((f)). Assertion A4 is removed. The text below is as proposed.
**Scope.** The two time bounds G3 (c) and (f) of `docs/design/M02-pymrm-adapter.md` §10.1, the place and record of F7's four long tests, and CI at K3. The gate rule of `CLAUDE.md` does not change.

| Ruling | In one line | The user must accept |
| --- | --- | --- |
| 1, F-2 | (c) returns to 2.5 s, measured from the TERM itself. (f) becomes 2.5 s from the moment the child sets its deadline; its start-up time is recorded, not judged | (f) only: a registered criterion changes |
| 2, F-4 | One long test joins the default suite; three run on CI's Linux x86-64 leg; a line item at C holds their record | no: an added condition in the line file, which is the design lane's (RP §13) |
| 3, F-7 | One green push run at K3, beside the local full gate, before J | yes: RP gains amendment A-19 |

## 1. F-2: the kill chain's two bounds

**What the code waits.** The launcher sends SIGTERM, waits `KILL_GRACE_S` = 2.0 s, sends SIGKILL (`child_process.py`, `terminate`). In (f) the child's timer is `deadline_s` 1 s + margin 1 s = 2.0 s from
the moment it is set (`synthetic_child.py`, `main`). So both expectations are 2.0 s by arithmetic on registered constants; no measured number is an expectation here. Windows has no TERM and no grace (ADR 0033 Amendment 1).

| Bound | Fault it sees | Fault it lets pass |
| --- | --- | --- |
| (c) 3.5 s, today off Windows | a second grace (4.0 s) | up to 1.5 s added between the TERM and the reap |
| (c) 2.5 s, registered | also a grace of 3.0 s, or any 0.5 s added | less than 0.5 s added |
| (f) 7.0 s from the spawn, today | an end between 7 and 30 s | a deadline or margin counted two to five times |
| (f) 3.0 s from the spawn, registered | a deadline or margin counted twice (3.0 s + start) | nothing of 1 s or more; but a start of 1 s fails it with a sound kill chain |

An unread margin needs neither bound of (f): the child would end at 31 s, the launcher's own `timeout_s` of 30 s comes first, and the status is then `timed_out`, not `protocol_error` with exit 71. The 30 s in the test's comment is
that launcher limit. So 7.0 s proves almost nothing that the status does not.

**Measured** (seconds; workstation: a scratch copy of the child that writes when it sets its timer, 3 and 4 runs; runners: the kill-chain records of reactor runs 52212487652, 52304169727 and 52908924634, nine per platform):

| Quantity | Workstation, quiet | On one core with three busy processes | Linux arm64 | macOS arm64 | Windows |
| --- | --- | --- | --- | --- | --- |
| TERM to reap | 2.002 | 2.001 to 2.016 | not separated | not separated | no TERM |
| timeout to reap (holds one poll, up to 0.2) | 2.005 to 2.006 | 2.016 to 2.070 | 2.002 to 2.015 | 2.010 to 2.241 | 0.012 to 0.124 |
| (f) deadline set to exit | 2.000 | 2.020 to 2.024 | not separated | not separated | not separated |
| (f) spawn to deadline set (start-up) | 0.036 to 0.037 | 0.301 to 0.311 | not separated | not separated | not separated |
| (f) spawn to reap | 2.065 to 2.066 | 2.341 to 2.387 | 2.033 to 2.044 | 2.092 to 2.215 | 2.060 to 2.081 |

Under load the start-up grows eightfold and the kill chain by at most 0.024 s. The one miss of (c) or (f) that I found (`docs/**/*.md`, searched for `g3c`, `g3f`, `kill_chain`) is (f) at 3.65 s in a local gate at load 73 to 77 on 48 cores; alone it passed
(`docs/MSG_DECISIONS.md:612-616`). The 3.5 s of (c) was a precaution, and an hour later X07B-20-5 took the start-up out of (c) anyway, by 5.0 s before the TERM.

**Ruling.** (c) is **restored**: its registered text stands, and the test measures it from the TERM and not from the timeout. (f) is **amended**: the part that the kill chain controls gets a bound that sees the same faults with 0.5 s to spare on either side,
and the start-up of the host leaves the criterion. Rejected: keeping 3.5 and 7.0 s (see the table); restoring (f) as it was (it judges the host, and has failed for that); a second try after a miss (it hides one).

**Assertions** (`tests/test_m02_kill_chain.py`). `_Clock` is `time.monotonic` that keeps its reads, given to `launch(clock=...)`. The launcher reads it at the spawn (`reads[0]`), once per poll, and after the reap (`reads[-1]`); the last
read before the TERM is the one that found the timeout passed (`reads[-2]`). A later read added between TERM and reap would make A1's time too short, so A1 fails and does not pass silently.

- **A1, (c), Linux and macOS.** Status `timed_out`, ended by SIGKILL, and `2.0 <= reads[-1] - reads[-2] <= 2.5`. `timeout_s` stays 5.0.
- **A2, (c), Windows.** Status `timed_out`, exit 137, and `0 <= reads[-1] - reads[-2] <= 1.5` (today 2.0, which a grace of 2.0 s would exceed by milliseconds only).
- **A3, (f), every platform.** Status `protocol_error`, exit 71, `self_deadline` in the message, and `1.95 <= marker["monotonic"] - marker["armed"] <= 2.5`. `armed` is a new member of `exit-<code>.json`: the child's monotonic clock read directly before
  `deadline.start()`, null if the child left earlier. Only the synthetic child changes, not `src/`.
- **A4, (f), Linux, until the user has accepted the amendment.** `result.wall_s <= 3.0`, the registered criterion. It is one separate commit away from removal.
- **A5, the record.** Before any bound is asserted, `record_property` writes `g3c_term_to_reap_s`, `g3f_armed_to_exit_s`, `g3f_spawn_to_armed_s` (`armed - reads[0]`) and `g3f_spawn_to_exit_s` (`wall_s`). A verdict on W21 (c) quotes them from step 12's committed
  `m02-tests.junit.xml`; a missing property is `insufficient evidence`, not a pass.
- **K1, control that must fail, Linux and macOS.** The launch of A1 with `Limits(5.0, kill_grace_s=3.0)`: the comparison of A1 raises (`pytest.raises(AssertionError)` around the same function), while the time is under 3.5. Measured 3.002, and 3.015 on the loaded core.
- **K2, control that must fail, every platform.** The launch of A3 with the margin variable `"2"`: the comparison of A3 raises. Measured 3.000 and 3.024.

**Why 0.5 s.** It is twenty times the largest excess of a separated time (0.024 s) and half of the smallest fault worth seeing (one deadline, one margin or one second of grace: 1.0 s). The lower 1.95 of A3 leaves three ticks of a 15.6 ms
timer and is far above a dropped margin (1.0 s). macOS has no separated measurement; its worst time with the poll, 2.241 s, already keeps 0.26 s. A miss there is a finding for the design lane, never a wider bound.
The controls cost about 11 s per leg, 3 s on Windows.

**Amendment to the note** (append to `docs/design/M02-pymrm-adapter.md` as §14.8; in §10.1 the sentence of (f) is replaced, and (c) stays):

> ### 14.8 G3 (c) and (f): what the time is measured from (POST080, F-2 of 0.8.0)
> (c) stands. "After the TERM" is from the launcher's last clock read before the signal to the read after the reap; at most 2.5 s on Linux and macOS. On Windows, which has no TERM and no grace, the child is gone at most 1.5 s after the timeout is found.
> (f) reads: "Self-deadline: `deadline_s` = 1 and the child's margin set to 1 s through a test-hook environment variable (production margin 30 s), lifeline held: exit 71 between 1.95 and 2.5 s after the child has set its deadline. The time from the spawn to that
> moment is recorded and not judged." Replaced: "exit 71 ≤ 3 s after spawn". Why: that time held the start-up of the host, which is not the kill chain's; the new bound still sees a deadline or margin counted twice or dropped (K1 and K2 of
> `docs/derivations/POST080-rulings.md`). Affected: G3 and W21 (c). Migration: none; no source, schema or record changes, and verdicts up to 0.8.0 stand on the old text. No longer shown: that a child sets its deadline within a second of its spawn.

**Card, for (f):** "Accept that M02's gate G3 (f) asks the child to end itself at most 2.5 s after it has set its own deadline, in place of 3 s after it was started; the start-up time is recorded and no longer judged."

## 2. F-4: the four long drum tests

**Measured** at fb2aa630f, whose `src/`, `schemas/` and `benchmarks/` equal C's, one core of the workstation: 4 of 4 pass; settling 24.0 s, the two convergence cases 70.9 and 74.0 s, the liquid drained faster than it forms 3.5 s. This is a check for this ruling, not a record. The two default convergence cases took 1.11 and 1.18
times the workstation's time on CI's x86-64 runner (junit of 2026-12-28), so the three long ones cost about 3.3 min there. That leg ended 39 min before the last job of the run at C, and 11 min before it in the red run before: the run gets no longer.

**Ruling.** They run in CI, on one leg, at every push, and the release job re-runs nothing: step 1 already judges that run, and RP §6.7 already has the item that reads named cases from its junit. So the 8 local cores are not touched.
- **B1.** `test_a_liquid_drained_faster_than_it_forms_ends_the_run` loses `@long_run` and runs on every leg: at 3.5 s the mark's own reason ("more than a minute on one core") does not hold. If a leg disagrees, that is a finding, not a skip.
- **B2.** In `ci.yml`, job `check`, step "Run checks", the block `if [ "${{ matrix.runner }}" = "ubuntu-latest" ]` gains `export OPENFLOWSHEET_F7_LONG=1`, and a test asserts that it is in this block and nowhere else in the file.
- **B3.** `release/lines/0.9.json` gains the `rc_items` entry below (`rc_items` is in `changed`). Its record is `step17/F7-LONG/`, with the counts and the junit's SHA-256. The item fails on a skipped, missing or failed case, so a lost variable cannot read as a pass.
- **K3, control that must fail.** `junit_matches` on a junit where the three are skipped names all three as bad. Run on the x86-64 junit of 2026-12-28: 1 and 2 names matched, 1 and 2 bad; on today's run with the variable: the same names, 0 bad.

```json
{"id": "F7-LONG", "where": "local:project", "script": "scripts/release_rc.py", "assertion": "F7's long drum runs at C: the settling on the steady state and the convergence over three halvings at orders 1 and 2 passed, none skipped, on the Linux x86-64 check leg of the push run step 1 judged (docs/derivations/POST080-rulings.md, section 2)",
 "command": ["python", "scripts/release_rc.py", "junit-cases", "--commit", "$C", "--rc", "$RC_OUT", "--id", "F7-LONG", "--legs", "x86_64",
  "--case", "tests/f7/test_drum_level.py::test_the_example_settles_on_its_steady_state=1", "--case", "tests/f7/test_drum_level.py::test_the_convergence_over_three_halvings=2"]}
```

**Rejected:** all four legs (the order of a method is no platform property, and the two-step-size cases run on every leg); a local RC step (it takes cores, and its first failure would come at C); both. No amendment of RP is needed.

## 3. F-7: one CI run at K3

**Measured** (GitHub's record of the runs; `docs/REL080_DECISIONS.md`). No push run exists at 0.8.0's K3. The first candidate was pushed at 14:12:54Z and its run went red in two jobs, Windows part 1 after 2 h 26 min and `default-install` after 3 h 17 min;
the candidate that passed was pushed at 17:55:43Z. So the loss was 3 h 43 min and one full run (the second of the three candidates was never pushed). A green run takes 3 h 12 min and 14.6 runner hours; the local full suite at K3 took 3 h 19 min.

**Ruling.** Yes, and beside the local full gate that `CLAUDE.md` already asks at K3. The two take the same time, so the run costs runner hours and almost no calendar time, and J's two hours on the workstation start on a tree that every leg has judged. Rejected: a run after the gate (3 h
more per release); J beside the run (a repair in `src/` then throws J away); a run before K3 in its place (it does not judge the version commit).

**Amendment to the release procedure** (append to `docs/derivations/release-procedure.md` §17; (P7) also enters §5.3):

> ### 17.12 Amendment A-19 (POST080; F-7 of 0.8.0)
> - **A-19 (§5.3, §12).** §5.3 gains: "(P7) Before the first re-take of §7.1 starts, one push run of `ci.yml` at K3 has concluded `success`, in every job that a push starts. K3 is pushed as the head of a branch ref, as §6.2 pushes C, when the local full gate at K3 starts; the
>   two run side by side. If a job is red: (i) where the runner ended it without a verdict of a test or a step, it runs again, and the build log names the attempt and the reason; (ii) where the repair changes no D2.4 path, it is committed after K3 and K3 stands, once the repaired tests pass on
>   the platform or in the environment in which they failed; a second full run at K3 is not asked; (iii) where the repair changes a D2.4 path, there is a new K3, with its own local gate and its own run. The build log records the run id, the conclusion, the time to the first failure
>   and the runner time." §12 gains: "- (P7) does not hold. The cut stops before J."
>
>   *What it does not replace:* step 1, the push run at C (§6.2), which alone is the record; the local full gate and F0 at K3; the RC jobs, `environments` among them, which a push does not start. No result at K3 is cited as one at C.
>   *Control:* `gh run list --workflow ci.yml --commit <K3, 40 digits> --event push --json databaseId,conclusion` lists a `success`; for 0.8.0's K3 `614eecf6f` it prints `[]`.
>   *Unchanged:* K3, J, C and what may lie between them; the gate rule of `CLAUDE.md`. Migration: none for 0.8 and older lines. Affected: no assertion number.

**Card:** "Accept amendment A-19 of the release procedure: one run of CI at the cut commit K3, beside the local full gate, must be green before the records of the candidate are made." Until it is signed nothing forbids such a run, and 0.9 should make it.

## 4. What this does not establish
- That the **real** reactor child ends itself on time. G3 (f) judges the synthetic child's timer. In `tests/`, `SELF_DEADLINE` and `DEADLINE_MARGIN` occur for the real child only in a comparison of literals (`test_m02_pymrm_child.py:176-185`); I found no timed run of it. A gap for 0.9's reactor work, not for this ruling.
- That G3's other bounds are free of the host's load: (e) missed once under load, 2.015 s against 2.0 (`docs/MSG_DECISIONS.md:261-262`). They are outside this brief.
- Anything about a host whose child needs more than 5 s to ignore SIGTERM: (c) then ends by signal 15 and fails on the signal, not on the time. The slowest start measured here is 0.31 s.
- That a drum converges at the registered order on another platform than Linux x86-64 over three halvings, or that a green K3 makes C green.

## 5. Open, with defaults
- **Needs the user's preference:** the two cards. Default until they are signed: A4 stays in the test, and the run at K3 is made without being a precondition.
- **Needs a fact:** the separated times on macOS, Windows and both Linux runners. The first CI run with A5 gives them. Default: the bounds above.
