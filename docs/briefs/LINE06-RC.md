# LINE06-RC: the RC job at C, the RC records, the lapse report (0.6.0)

Build lane, opus-engineer. **Do not spawn sub-agents yourself.** Rules: `docs/LINE06_RULES.md` (read it first; it
binds you). No tag, release, publish, push or merge; no `workflow_dispatch` (the orchestrator has dispatched it).
Budget about 150k context: if you near it, commit what is complete, log where you stopped, and end. Commit named paths
only, messages prefixed `REL060`, trailers on every commit:
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report at most 20 lines.

## Facts

- Line `0.6`, package `REL060`, gate set `v0.6-gate-v1` (`release/lines/0.6.json`): claimed V11-V20, W21-W26, X31;
  W27 not claimed; `rc_steps` 1-17; RC record `docs/REL060-rc-record.md`; verdict document absent (it comes after you).
  `rc_items`: E01-A48, S07-F8, MR12-coolprop, MR12-lca, E01-G5-lca, E01-G6-nlp, WHEEL-DATA, WHEEL-F1-F3, PTC-R1 (as
  0.5) and the two new ones **WHEEL-F2** (`wheel_data_check.py --commit $C --f2`) and **F2-THREE-OS**
  (`release_rc.py junit-cases ... --id F2-THREE-OS`, four CI legs; pins 56 and 1, `docs/REL060_DECISIONS.md` line ~40).
  Their runner support is new (LINE06-R-TO, R-WV, R-FIX; `docs/REL060_DECISIONS.md`); they have not run in an RC job
  before. A failure of either is a stop like any other.
- **C = `c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f`** (the journey record), pushed as branch `rc/c9380ca`.
  **K3 = `92e1b20b43a011b5961b135d2b7c1ebfc80fd5d0`**, **J = `2eef9bafe986d10f21e4da61fb3ba266c4c614a0`**.
- CI at C: push run `46178787013` (RP §6.2, step 1); `release_rc` dispatch `46178795650` (RP §6.10). Wait for both
  with one blocking loop that polls **at most every 300 s** (shared GitHub API quota; never `gh run watch` at its
  default interval). Expect about 2.5 h.
- Commits go in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060` (branch `wp/REL060`,
  HEAD 02239230 = C plus a docs-only log). You may commit there only under `evidence/REL060/`, `release/rc-trees/`
  and `docs/`, and you run no tests there. The orchestrator runs the local full gate at C in a separate detached
  worktree (`rel060-gate`); do not touch it.
- **The RC checkout is its own worktree**: `git worktree add --detach
  /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rc-c-060 c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f`;
  `git status --porcelain --ignored` must print nothing before the first step (log that check). Never install, build
  or `pip install -e` inside it. Copy the records out of it into `rel060` for the commits.
- Authority: RP `docs/derivations/release-procedure.md` §6 (steps, §6.9 records), §8.5 (lapse report), §9.2 steps
  1-2, §12 (stops); read by section (`grep -n '^#'`). Runner notes: `docs/RP_DECISIONS.md` C-9...C-17 and its
  `## 0.4.0 cut` section. Precedent: 0.5.0's brief `.git/codehealth/briefs/REL050-RC.md` and its log
  (`docs/REL050_DECISIONS.md`, grep "the RC job at C"), 0.5.1's RC' (`docs/REL051_DECISIONS.md`), the records
  `docs/REL051-rc-record.md` and `evidence/REL051/ee934680*/`.
- Host SMM-TR09 (`ref-x86-64`, kernel 6.12.86+deb13-amd64; if `uname -r` differs, stop and report). 16 cores shared
  with other sessions and the gate: **this job uses at most 8 threads**; `uptime` before each heavy start; if a step
  spawns a pool, check its worker count first; if it would exceed 8 and has no knob, stop and report. One `local`
  invocation at a time (use `--steps` subsets as needed).

## Inputs (repo root `R=/home/eajfpeters/Code/OpenFlowsheet`)

- `--nlp-prefix $R/.venv-nlp`, `--nlp-cache $R/.reference-downloads/m03-ipopt`.
- `--journey 2eef9bafe986d10f21e4da61fb3ba266c4c614a0`.
- `--w27-artifacts ~/.cache/openflowsheet/w27/artifacts` (tarball SHA-256 `6d42c02f...4526`, checked 2026-11-28
  by the orchestrator; verify and log it).
- `--rc <rc-c-060>/evidence/REL060/c9380cacf9e44f5ccb97688d7bd3a3d24473dd0f/artifacts/rc` (git-ignored).
- `--work ~/.cache/line06/rel060-cut/rc/` (not tmpfs). `--ci-run 46178795650` where the runner wants the dispatch.
- Environments as J used them (`docs/REL060_DECISIONS.md`, J entry; scripts in `~/.cache/line06/rel060-cut/bin/`):
  IDAES `$R/.venv-idaes`; reactor `~/.cache/openflowsheet/external/pymrm-6089593-032a050c6cf3` (verify only).
- Watch at step 15 (0.5.0's J DECISION): `m07_journey.py run` with nlp-test-tools on PYTHONPATH fails
  `reactor_environment_unavailable`; J showed `replay` at C passes with both PYTHONPATH forms. If step 15 meets the
  failure, it is a stop: record it, do not change the line.

## Do

1. `scripts/release_rc.py local --line 0.6 ...` at C, every local step and local item of the line. Run it detached,
   full log to a file, PID recorded, one completion notice; read logs only by grep/tail.
2. After both CI runs complete: `ci` (fetch the dispatch's artifacts into `<rc>/ci/`), then `items` as the runner
   requires (F2-THREE-OS reads the four legs' junit from CI).
3. RP §9.2 step 1: `records` (`--to evidence/REL060/<C>/rc`, `--cited`, `--rc-record docs/REL060-rc-record.md`,
   `--package REL060`); write the RC record (one row per step plus one per item, §6.9; the status words of 0.5.1's
   record); `scripts/release_gate.py --line 0.6 --rc <C> --write-tree-record`; commit the records, named paths only;
   gzip any record over 1 MB (§6.9).
4. RP §9.2 step 2: `scripts/release_gate.py --line 0.6 --rc <C> --lapses`; commit
   `evidence/REL060/<C>/acceptance-lapses.txt`.
5. Log in `docs/REL060_DECISIONS.md` (one dated entry `## 2026-11-28: the RC job at C`): steps, exits, check counts,
   first error lines, the records' SHA-256, peak load. Before each commit `git diff --name-only <C> HEAD` must show no
   D2.4 path (`src/ schemas/ benchmarks/ requirements*.lock pyproject.toml MANIFEST.in README.md LICENSE NOTICE`).

## Stops (RP §12; report, do not choose)

Any step or item fails (record it as it is; never re-run to pass); step 11, 14 or 15 fails with `host_platform` !=
`record_platform`; anything would need a D2.4 change, or a test or tool edit; the load rule cannot be kept; a kernel
change. Expected lapses (message 1, not stops): V17 carry and V14 (b) (`docs/briefs/LINE06-line-0.6.md` and the line
note); report every lapsed line verbatim anyway.

Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116). Remove `rc-c-060` and the runner's
worktrees when done (after the records are copied); keep `~/.cache/line06/rel060-cut/`.

## Report (at most 20 lines)

Per step: pass or fail and its check count; the items (WHEEL-F2 and F2-THREE-OS first). The CI push run's and the
dispatch's conclusions. The commit shas. The lapse report: counts of stands, lapsed, unsupported, and every lapsed or
unsupported line verbatim. Peak load. Any stop.
