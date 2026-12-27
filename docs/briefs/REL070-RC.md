# REL070-RC: the RC job at C, the RC records, the lapse report (0.7.0)

Build lane, `opus-engineer`, fresh. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (binding). This is
`docs/briefs/LINE06-RC.md` (read it whole; its Do, Stops and Report sections hold) with the values and changes below; read
LINE06 as LINE07, REL060 as REL070, line 0.6 as 0.7. No tag, release, publish, push, merge or workflow dispatch.
Budget about 130k context: near it, commit what is complete, log where you stopped, end. Trailers on every commit:
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`.

## Values

- **C = `ce884f411a2f2347145b9b77e6a29fda9c25ecf2`**, J = `b5a778006de99ef00f1497a143574b3a4ef2355a`,
  K3 = `0aa42e0229e06759ad13f6439724f7432b43ccdf`. C is frozen: a commit after it touches no D2.4 path.
- CI at C, both started 2026-12-23 19:29Z, still running at the launch: push run `51419310039`, `release_rc` dispatch
  `51419346366` (`--ci-run 51419346366`). The local steps do not wait for them; step 1, `ci` and step 17 do.
- Commit worktree: `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6run`, branch `wp/REL070`; commit only under
  `evidence/REL070/`, `release/rc-trees/` and `docs/`, and run no tests there. The orchestrator also commits there
  (state, log, ledger): stage named paths, never amend.
- RC checkout, new, detached at C: `.claude/worktrees/rc-c-070` (`git status --porcelain --ignored` 0 lines, logged).
- `--rc <rc-c-070>/evidence/REL070/<C>/artifacts/rc`, `--work ~/.cache/line07/rel070-cut/rc/`, logs
  `~/.cache/line07/rel070-cut/logs/rc-*`. Other inputs as in LINE06-RC.md; the W27 tarball hash was re-checked today
  (`6d42c02f...4526`).
- Line facts: `release/lines/0.7.json`, note `docs/briefs/REL070-line-0.7.md`; gate set `v0.7-gate-v1`; `rc_steps` 1 to
  17; **18 `rc_items`**: 0.6's eleven plus WHEEL-V2-TURBINE, WHEEL-V2-DECANTER, WHEEL-X17, L07-TURBINE, L07-LINE,
  L07-EQUIV, VS1-AUDIT. The seven new ones have not run in an RC job before. A failure of any is a stop like any other.
  RC record `docs/REL070-rc-record.md`.
- Drivers to retarget (copy them to `~/.cache/line07/rel070-cut/bin/`; do not edit the originals):
  `~/.cache/line06/rel060-cut2/bin/rc_local.sh` and `rc_items.sh`. Precedent result: `docs/REL060_DECISIONS.md:192`
  (0.6.0's passing RC job, with the check count of every step; its record tools are named there).

## Changes to the procedure

1. **Order.** First the preflight, RP §6.11, from `rc-c-070`:
   `PYTHONPATH=src python scripts/vs1_audit_preflight.py --json <work>/vs1-audit.json` (about 41 s). An audit row `fail`, or
   fewer than the two registered cases audited, is a STOP to the design lane before anything else. List each `unsupported`
   row in the log. Tell the result in the log entry; the item VS1-AUDIT is the run of record.
   Then local steps 2, 6, 7, 8, 9, 11, 13; then 12, 10; then 14, 15, 16. After both CI runs: `step1`, `ci`, `local --steps 17`.
2. **Jobs.** Every heavy start goes through `.claude/skills/line07/run.sh` (in `f6run`) in the background, started with
   `rc-c-070` as the current directory. `LINE07_CORES` is a **hard CPU quota**. J's first attempt failed because a job that
   runs 7 children was given 2. Declare 8 for the invocations with steps 12, 10 and 14, 15, 16. For the first invocation
   read the worker counts of its steps and declare that number. `LINE07_EXPECT` from 0.6.0's times (15 min, 68 min, 12 min),
   with a margin: jobwatch kills at 3x. One invocation at a time. **Before each 8-core start, `jobq` and `uptime` must show
   8 cores free**; else wait. The line's normal share is about 7 cores; the orchestrator has asked hub for 8 for this job:
   check with `jobq` that they are free rather than assume it. If they are not free within 60 min, report, do not start.
   Record `uptime` once a minute beside each run (`bin/with_uptime2.sh` in rel070-cut does it and waits for 8 idle cores).
3. **Do not export `OPENBLAS_NUM_THREADS` or `MKL_NUM_THREADS` into the nlp environment** (step 14, E01-G6-nlp):
   `test_m03_nlp_greybox` then fails (`docs/REL070_DECISIONS.md`, REL070-K3b). The registered line uses `env -i`; keep it.
4. **CI**: one blocking loop for both runs, one poll per 300 s at most. A leg that concludes red is a stop: record the
   failing test names, report at once, do not re-run it. The local steps already running may finish.
5. **Step 8** decides whether a signed card is applied. State in the log and the report: the chain result, that `LINKS` has
   21 links, and the count of the G16-b runs (55 of 55 expected on 0.7, RP §6.1 item 8). **Do not edit
   `release/acceptances.md`**: the replacement `V17 carry` row is the orchestrator's.
6. The cited-paths list of 0.6.0 (131 paths) lacks the records of the seven new items: add them, and the rows in the RC
   record. Remember RP §6.9: a record over 1 MB is gzipped.
7. Log entry in `docs/REL070_DECISIONS.md`: `## REL070-RC (<date>): the RC job at C`.

## Expected

At J the step-14 nlp line exited 0 (215 passed, both inventory checks), and at C journey `check` and `replay` passed. The
lapse report is predicted (note, section 10): `V17 carry` and `V14 (b)` lapse; `M02 N1`, `M03 N1`, the licences and
`X31 (c)` stand. **Any other lapsed or `unsupported` line: report it verbatim and first**, since a signed card allows only
the predicted ones. The report says for each step and item whether its result and check count equal 0.6.0's.

The orchestrator runs the local full gate at C in its own detached tree; do not touch it. Remove `rc-c-070` and the
runner's worktrees only after the records are copied and compared; keep `~/.cache/line07/rel070-cut/`.
