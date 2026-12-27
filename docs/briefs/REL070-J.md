# REL070-J: the re-takes at K3 (J) and the journey at J (the proposed C) for 0.7.0

`opus-engineer`. Do not spawn sub-agents yourself. Budget about 130k context; at the cap commit what is proved, log where
you stopped, end. Rules: `docs/LINE07_RULES.md` (read it first). No tag, release, publish, push or merge; no RC job (a
later work order). Commit named paths only, messages prefixed `REL070`, trailers as the dispatch message gives them.

**This work order is `docs/briefs/LINE06-J.md` (read it whole: Do, Stops, Report) with the values below.** Newest
precedent: 0.6.0's J' `412dd30b` and C' `139a20e7`, log `docs/REL060_DECISIONS.md` "2026-11-29: J' and C'". Authority: RP
`docs/derivations/release-procedure.md` §4.5, §5.1, §7.1 third bullet, §12.

## Values for 0.7.0

- Branch `wp/REL070`, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6run`; **K3 =
  `0aa42e0229e06759ad13f6439724f7432b43ccdf`**; the head is K3 plus docs-only commits (the dispatch message names it).
- Run trees, new, clean, `--detach`: `.claude/worktrees/rc-k3-070` at K3, `rc-j-070` at J, `rc-c-070` at C.
  `git status --porcelain --ignored` prints nothing before the first run in each; log that. Never install or build there.
- Outputs under `~/.cache/line07/rel070-cut/` (`bin`, `logs`, `g10`, `real`, `idaes`, `journey`).
- Drivers: copy `~/.cache/line06/rel060-cut2/bin/` there and retarget commits, trees and paths. Leave the originals.
  Read each before running it.
- Read old version, host and platform from the committed records at K3; do not assume. Measured 2026-12-23: the five G10
  records were re-taken after the 0.6.0 tag (`d1bae546a`) at `0.7.0.dev0`; machine `SMM-TR09`; kernel `6.12.86+deb13-amd64`
  now, as at 0.6.0. Pass the G10 proofs `--old-version` as read.
- The nlp environment: only `OMP_NUM_THREADS=1`. Do not export `OPENBLAS_NUM_THREADS` or `MKL_NUM_THREADS` there (a
  K3b finding: a fixture records them as unset). The IDAES job sets all three, as its driver does.
- Compare the journey with 0.6.0's record, `benchmarks/m07/journey/412dd30b41bcacb1b90b7fa7294b32cff0347d2f/`: 71 of
  10794 leaves differed between the last two releases, all in allowed classes, every number bitwise.

## Facts established

- K3b (`docs/REL070_DECISIONS.md`): at K3 the only failures are the five `test_m05_g10_replay` cases, and with
  `__version__` alone set back to `0.7.0.dev0` they pass. So J is expected to cure all five.
- Since 0.6.0's C' (`139a20e7`), under `benchmarks/{m01,m05,m07}`, `scripts/m01_idaes*`, `scripts/m05*` and `scripts/m07*`
  only the five G10 records and `scripts/m07a_rc.py` changed. The re-take, proof and journey tools are 0.6.0's.
- `src/` changed widely in 0.7 (F4, F5, F6, the PERF and code-health work). F0 is PASS at K3, but F0 does not run REAL or
  the journey. So this run is the first evidence that their numbers did not move: **a moved number is a stop, not a
  re-baseline**.
- 0.6.0's times: G10 4 to 7 s each, IDAES 8 s, REAL 2011 s, journey 4562 s, at a load of 0.5 to 4. The host now has
  a load of 10 to 14 on 16 cores from other jobs, which you must not touch. Record the load at each start. If a wall
  budget of the registration ends a run, or a decision differs, report it with the load; do not raise a budget.

## Order

Re-takes, proofs, J, tests at J (also step 14's line, `nlp_check_j.sh`: exit 0 expected), journey, record commit (the
proposed C), checks at C, log. Long runs in the background, each with one completion notice; no polling, no `pgrep -f`.
No commit in a tree while a run uses it. The log goes into `docs/REL070_DECISIONS.md` in its own commit after C, which
touches no D2.4 path. Remove your three run trees at the end; keep the outputs.

## Report (200 to 300 words)

J and C in full; the seven proof lines; the journey's T*, J*, R0 to R3 and wall; differing leaves against 0.6.0's record by
class; `check`, both replays, `journey_carry`; step 14's line at J; test counts; peak load; any stop; what was not verified.
