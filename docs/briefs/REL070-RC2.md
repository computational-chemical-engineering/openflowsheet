# REL070-RC2: the RC job at C2 (0.7.0): runs by the orchestrator, records by a fresh engineer

Same procedure as `docs/briefs/REL070-RC.md` with the values below. Card `ofs-line07-rel070-c2` A, VERIFIED 2026-12-24.
**DECISION:** the orchestrator starts the unchanged drivers itself, since all of them ran at the stopped C; an engineer is
used only for part 2. Alternative: one engineer for all of it (212k tokens at the stopped C). Reversible by: launching one.

## Values

- **C = `60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d`**, J = `b5a778006de99ef00f1497a143574b3a4ef2355a`,
  K3 = `0aa42e0229e06759ad13f6439724f7432b43ccdf`. Branch `rc/60a3cd7`.
- CI: push run `51469245905` (step 1), `release_rc` dispatch `51469244729` (`--ci-run`), both from 2026-12-24 00:03Z.
- Checkout `.claude/worktrees/rc-c2-070`; everything else under `~/.cache/line07/rel070-cut2/` (`bin/`, `logs/`, `rc/`,
  `tools/`): copies of rel070-cut's with only C, the run ids and the paths changed. rel070-cut stays as it is.

## Part 1, the orchestrator (no agent)

`bin/chain.sh`: preflight; A `2,6,7,8,9,11,13` (3 cores); B `12,10` (8); C `14,15,16` (8). It stops at the first failure.
From 01:41 CET `bin/chain_bc.sh` runs B and C instead: same drivers, submitted straight to the jobrun queue (see the log).
`bin/ci_wait.sh`: both CI runs. Then, with both green, `bin/rc_items.sh` (step1, ci, step 17 with the 18 items) through
`run.sh`, 3 cores. A failure anywhere is a stop and a new card; nothing is re-run to pass.
Expected check counts: those of the REL070-RC entry in `docs/REL070_DECISIONS.md`; step 17 18 of 18.

## Part 2, `opus-engineer`, fresh, only after part 1 passed

LINE06-RC.md "Do" 3 to 5 as REL070-RC.md changes them: `records`, the RC record `docs/REL070-rc-record.md` (tool
`tools/make_record.py.txt`, cited list `tools/cited.txt`), the tree record, the lapse report, the log entry
`## REL070-RC2`. **Take the lapse report after the records' commit**: before it the V17 row reads `unsupported`. Commit only
under `evidence/REL070/`, `release/rc-trees/`, `docs/` on `wp/REL070`. Do not edit `release/acceptances.md`. No push.

**Facts for part 2** (part 1 passed 2026-12-24; log `docs/LINE07_DECISIONS.md`, grep `REL070-RC2`). **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. You run no step, item or test again; a record that is missing or
does not agree is a stop: report it.
- Push run 51469245905 and dispatch 51469244729: `success`, attempt 1. Step 17: 18 of 18 `pass`, 03:32-03:42Z.
- Times and exits: `logs/rc-driver.txt`, `logs/rc-items-driver.txt`, `rc/summary.txt`; load `logs/uptime-rc-*.log`.
- Non-zero by design: `step14-nlp-collect-all` (2), `step16-dryrun` (1), as at the stopped C and in 0.6.0.
- The orchestrator compared the checks of steps 7 and 10 to 16 with the stopped C: 38 of 38 `pass`, same ids. **Still to
  compare by you:** steps 1 to 6, 8, 9 (step 8: chain result, `LINKS` 21, G16-b 55 of 55) and every item, against the
  REL070-RC entry and 0.6.0's (`docs/REL060_DECISIONS.md:192`).
- Stopped C's records are on `wp/REL070-c1` (d80d9f2f8, a5e6ed01d), for the form only: no value may come from there.
- Commit in worktree `f6run`, branch `wp/REL070`, where the orchestrator also commits (state, log, ledger).
  Before each commit: `git diff --name-only <C> HEAD` holds no D2.4 path. Trailers as in REL070-RC.md.
- Remove `rc-c2-070` and the runner's worktrees only after the records are copied and compared; keep `rel070-cut2/`.
- Budget about 130k context. Report at most 20 lines: per step and item the result and check count, the commit shas,
  each lapsed or unsupported line verbatim (expected: `V17 carry` and `V14 (b)` lapse, 5 stand, 0 unsupported), any stop.
