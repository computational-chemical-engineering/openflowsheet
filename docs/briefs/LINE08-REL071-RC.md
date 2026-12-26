# REL071-RC: the RC job at C (0.7.1): runs by the orchestrator, records by a fresh engineer

Procedure: `docs/briefs/REL070-RC2.md` on `docs/briefs/REL070-RC.md` (both on `wp/REL071`), with the values below; read
REL070 as REL071. Card `ofs-08-patch-071` A covers it ("up to the release candidate and its checks"). No tag, release, publish,
merge or push by an agent.

## Values

- **C = `2944a87e01bf57dda23bac44a46f7e89058be474`**, J = `905fdb06db1ed7da29df373cbb9966ac3cc93579`,
  K3 = `ea2eab989b695a7b81a351503e7991c8261778cf`. Branch `rc/2944a87` (C pushed alone, RP 6.2).
- CI at C, 2026-12-25 12:49Z: push run `51787632555` (step 1), `release_rc` dispatch `51787649989` (`--ci-run`).
- Checkout `.claude/worktrees/rc-c-071` (0 lines with `--ignored` when added); all else under `~/.cache/line07/rel071-rc/`: copies of
  rel070-cut2's drivers with only C, J, run ids, paths and package name changed.

## Part 1, the orchestrator (no agent)

`bin/chain_a.sh`: preflight and A `2,6,7,8,9,11,13` (3 cores), started 12:50Z beside CI. `bin/chain_bc.sh`: B `12,10`, C
`14,15,16` (8 cores), **only in a window hub gives**, asked for when CI is green. `bin/ci_wait.sh`: both CI runs. Then
`bin/rc_items.sh` (step1, ci, step 17 with the 18 items, 3 cores). A failure anywhere is a stop; nothing is re-run to pass.
Expected check counts: the REL070-RC2 entry of `docs/REL070_DECISIONS.md`; step 17 18 of 18.

## Part 2, `sonnet-implementer`, fresh, only after part 1 passed

As part 2 of REL070-RC2.md, in worktree `rel071`, branch `wp/REL071`: records, `docs/REL071-rc-record.md`, the tree record, the
lapse report after the records' commit, the log entry `## REL071-RC` in `docs/REL071_DECISIONS.md`. Commit only under
`evidence/REL071/`, `release/rc-trees/`, `docs/`. Do not edit `release/acceptances.md`. Expected lapse: `V14 (b)`. The orchestrator expects
`V17 carry` to stand, because the surface at K3 equals v0.7.0's; report verbatim whatever the tool says. The records and tests that fail are
reported, never repaired. Do not spawn sub-agents yourself. Facts of part 1 are added here before the launch.

**Facts for part 2** (part 1 passed 2026-12-25, 20:23 local; added by the orchestrator). Rules: `docs/LINE08_RULES.md`. You run no step, item or test again; a record that is missing or does not agree is a stop: report it.
- Everything lies under `~/.cache/line07/rel071-rc/{bin,logs,rc,tools}` and `.claude/worktrees/rc-c-071/evidence/REL071/<C>/artifacts/rc`.
- Push run 51787632555 and dispatch 51787649989: `success`. In the push run the informational job `codehealth` is red (the workflow lets it fail); name it in the RC record with its reason, not as a pass. It never blocks a release.
- Preflight PASS (12:50Z); A `2,6,7,8,9,11,13` 12:51-13:10Z; B `12,10` 17:45-18:54Z; C `14,15,16` 18:56-19:09Z; step 1 and `ci` 19:11-19:12Z; D `17` 19:12-19:23Z; every invocation exit 0. Porcelain lines at the end 0. Times: `logs/rc-driver.txt`, `logs/rc-items-driver.txt`, `rc/summary.txt`; load `logs/uptime-rc-*.log`.
- Non-zero by design, as at 0.7.0: `step14-nlp-collect-all` (2; 215 collected, 12 errors), `step16-dryrun` (1; `iapws95-v1`, W27-R63).
- The orchestrator read the checks of steps 11 to 16: 25 of 25 `pass`. **Still to compare by you:** every step and every item with the entry `## REL070-RC2` of `docs/REL070_DECISIONS.md` by check id and result; say each difference. The full record count of certificates and tests may differ by the two kind commits; give the cause.
- `ci/job-logs/identity.log` may be missing from the fetched set, as at 0.7.0: fetch it as that entry says (a download, not a run).
- The records of 0.7.0 give the form only: no value may come from there. 0.7.0's record tool and cited list are in `rel071-rc/tools/` or `rel070-cut2/tools/`.
- Commit in worktree `rel071`, branch `wp/REL071` (head 64d4cff58), named paths only, after `git diff --name-only <C> HEAD` holds no D2.4 path. Take the lapse report after the records' commit. No push. `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH, also for `git commit`.
- Copy `artifacts/rc` into the `rel071` worktree and compare (`diff -rq`); leave `rc-c-071` standing, the orchestrator removes it.
- **Budget 150k tokens, hard stop 200k.** Report at most 20 lines: per step and item result and count, commits, each lapsed or unsupported line verbatim, any stop.
