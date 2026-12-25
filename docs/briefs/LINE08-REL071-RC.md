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
