# LINE06-J: the re-takes at K3 (J) and the journey at J (the proposed C) for 0.6.0

Do not spawn sub-agents yourself. Budget about 150k context: if you near it, commit what is proved, log where you
stopped, and end. Rules: `docs/LINE06_RULES.md` (read it first; it binds you). No tag, release, publish, push or merge;
no RC job (a later work order). Commit named paths only, messages prefixed `REL060`, trailers on every commit:
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Return about 30 lines.

## Where

Branch `wp/REL060`, **K3 = `92e1b20b43a011b5961b135d2b7c1ebfc80fd5d0`**; wp/REL060 HEAD f1d3e40f (K3 plus one
docs-only log commit, not a D2.4 path). Commits in the worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel060`.
Run tree: a **new** `git worktree add --detach /home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rc-k3-060 92e1b20b43a011b5961b135d2b7c1ebfc80fd5d0`,
in which `git status --porcelain --ignored` prints nothing before the first re-take (RP §7.1); record that check in
the log. Outputs outside the repository under `~/.cache/line06/rel060-cut/`. **Never install, build or `pip install -e`
inside the run tree.** Host SMM-TR09 (`ref-x86-64`, kernel 6.12.86+deb13-amd64 at 2026-11-28: if `uname -r` differs
when you start, stop and report). `uptime` before each heavy start; the re-takes are single-threaded and may run in
parallel.

Environments (repo root `R=/home/eajfpeters/Code/OpenFlowsheet`; `docs/NEW_HOST_SETUP.md` §2-§3): nlp `$R/.venv-nlp`
(`env -i HOME=$HOME PATH=... LANG=C.UTF-8`, `OMP_NUM_THREADS=1`, `PYOMO_CONFIG_DIR=$R/.venv-nlp/share/pyomo`,
`PYTHONNOUSERSITE=1`, cwd = the run tree); IDAES `$R/.venv-idaes` as `scripts/release_rc.py`'s step 11 uses it;
reactor `~/.cache/openflowsheet/external/pymrm-6089593-032a050c6cf3` (verify only; do not rebuild).
PYTHONPATH: `src` for the journey (0.5.0's DECISION, `docs/REL050_DECISIONS.md` J entry: with nlp-test-tools ahead,
pytest 8.3.5 shadows the reactor env's 9.1.1 and `env.verify` refuses); `src:$R/.reference-downloads/m03-ipopt/nlp-test-tools`
where a re-take recipe needs the tools.

Authority: RP `docs/derivations/release-procedure.md` §7.1 third bullet, §4.5, §5.1, §12, §17.6 (A-13: `--old-host`).
Precedent, the newest first: 0.5.1's J' `6cf18bb1` and C' `ee934680` (log `docs/REL051_DECISIONS.md` "J' and C'"),
0.5.0's J `3caa928c` and C `0a800e69` (log `docs/REL050_DECISIONS.md`, grep "J result"), and the 0.5 brief
`.git/codehealth/briefs/REL050-J.md` (the long form of this one: the exact proof commands). Follow 0.5.1's recipe.

## Facts already established

- K3 report: no test failed at K3; the G10 records (22 files under `benchmarks/m05/records`) still carry `0.6.0.dev0`;
  read the old version and host from the committed records and sidecars, do not assume them.
- 0.5.1's proofs (same host): five G10 PASS platform=0 other=0 environment=equal host=0; REAL PASS version=0
  platform=0 other=0 environment=equal host=0 (2022 s, DECISION_STABLE, T* 653.1500351610193); IDAES PASS
  byte-identical. Journey 4567 s, refined, T* 653.1500351610193; 71 of 10794 leaves differed from 0.5.0's, all allowed
  classes, every number bitwise.
- F2, F8 and X06 merged since 0.5.1. They are not expected to move any journey number (F2 lowers v2 to the same
  solve; F8's v2 bundle is not written by a solve). A moved number is therefore a stop, not a re-baseline.

## Do

1. **Re-takes at K3, each proved before it replaces anything** (0.5.1's set): (a) the five in-process G10 records
   (TR-E2, TR-E2-FAR, TR-E2-FD, LOOP-R, LOOP-S) by the `run_case` + `write_files` recipe, proved with
   `scripts/m05_retake_diff.py --digest-only --old-version <v> --old-host <h>`: `PASS` x5 with `platform=0`, `other=0`;
   (b) M05 REAL `scripts/m05_wo9_real.py --retake-into <dir>` (nlp env, ~35 min), proved with `m05_retake_diff.py
   --digest-only ... --old-platform <p> --old-host <h>`: `PASS` with `version=0`, `other=0`, environment `equal` or
   `host`; (c) M01 IDAES `benchmarks/m01/idaes_conformance.py`, proved with `scripts/m01_idaes_retake_diff.py`.
2. **Commit J** in the rel060 worktree: only the proved files over the committed ones. Message
   `REL060 (J): records re-taken at K3 on the RC host (RP §7.1, R-458, R-1008, A-13)`, every proof's summary line in
   the body. Then at J: `-m nlp tests/test_m05_g10_replay.py` (nlp env), `m05_wo9_real.py --replay` (REPLAY PASS),
   `tests/test_m05_*retake*.py tests/test_m01_idaes_retake_diff.py tests/test_m07_journey_record.py`.
3. **Journey at J** (RP §4.5): a new clean detached worktree at J (same check), nlp env, PYTHONPATH=src,
   `--m05-record benchmarks/m05/records/trust-region-study-real.json`, registration budgets unchanged, artifacts under
   `~/.cache/line06/rel060-cut/journey/`. Commit the record under `benchmarks/m07/journey/<J>/` (message
   `REL060: the journey record at <J> (RP §4.5)`). At that commit in a clean worktree: `check` ACCEPT; `replay` bitwise
   with PYTHONPATH=src and with src:<nlp-test-tools> (step 15's line); compare with 0.5.1's record
   (`benchmarks/m07/journey/6cf18bb1*/`) and list the differing leaves by class; `v0_2_gate.journey_carry(<J>, <journey
   commit>)` carried; `tests/test_m07_journey_record.py`; `git diff --name-only <K3> <C>`.
4. The journey-record commit is the proposed **C**. Log everything in `docs/REL060_DECISIONS.md` (one dated entry) in
   its own commit after C, touching no D2.4 path.

## Stops (RP §12; report, do not choose)

A proof not `PASS` (nothing committed; the cut stops before J); a journey number moving beyond walls, digests,
`commit`, R3's `m05_record`, platform and host strings; `check` not ACCEPT; a replay not bitwise; anything that would
need a test or tool edited; a kernel change.

Never read or touch `~/.config/procsim/`; never copy the V17 login token (R-116). Remove the run worktrees when you
finish; keep `~/.cache/line06/rel060-cut/`.

## Report (about 30 lines)

J's and C's shas in full; the proof lines; the journey's T*, J, R0-R3 and wall; differing leaves against 0.5.1's
record by class; check and both replays; test counts; peak load; any stop.
