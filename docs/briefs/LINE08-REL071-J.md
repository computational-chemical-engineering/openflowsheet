# LINE08-REL071-J: the re-takes at K3 (J) and the journey at J (the proposed C) for 0.7.1

Build lane, `opus-engineer`. Do not spawn sub-agents, do not push, tag, publish, merge or run an RC job. **Budget:** 300k tokens planned, 350k hard stop. Rules: `docs/LINE07_RULES.md` on the branch.

**This is `docs/briefs/LINE06-J.md` (its Do, Stops, Report) as `docs/briefs/REL070-J.md` and `REL070-J2.md` changed it, with the values below.** All three are on the branch. Newest precedent: `docs/REL070_DECISIONS.md` "REL070-J2" (line 95). Read `docs/REL071_DECISIONS.md` first.

## Values
- Branch `wp/REL071`, commits in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel071` at 103a4d519e76406747c553304d6e459fdfd1e98e. **K3 = `ea2eab989b695a7b81a351503e7991c8261778cf`**; after it only documents, `scripts/wo_ledger.py` and its test changed (no D2.4 path).
- Run trees, new, clean, detached: `.claude/worktrees/rc-k3-071` at K3, `rc-j-071` at J, `rc-c-071` at C. `git status --porcelain --ignored` prints nothing before the first run in each; never install or build there. Remove the three at the end.
- Outputs under `~/.cache/line07/rel071-cut/` (same subfolders as `rel070-cut`). Copy the drivers of `~/.cache/line07/rel070-cut/bin/` there and retarget commits, trees and paths; read each before you run it; leave the originals.
- Old version `0.7.0`, host and platform: read them from the committed records.
- Journey compared with 0.7.0's record, `benchmarks/m07/journey/b5a778006de99ef00f1497a143574b3a4ef2355a/`.

## Established
- At K3 the five `test_m05_g10_replay` cases fail, and pass with only `__version__` set to 0.7.0. Nothing else fails that J has to cure. Against v0.7.0 `src/` has only the parameter-kind repair (three files) and the version, so **a moved number is a stop, not a re-baseline.**
- nlp environment: `OMP_NUM_THREADS=1` only, by `env -i`; do not export `OPENBLAS_NUM_THREADS` or `MKL_NUM_THREADS` there.
- REAL and the journey run 7 children: `LINE07_CORES=8` for each, one after the other.

## The machine window (hub, 2026-12-25): 8 cores from 11:35 to 14:30 local time
- REAL about 35 min, the journey about 80 min: start REAL as early as you can, right after the G10 and IDAES re-takes or beside them. Just before each of the two starts, `uptime` and `jobq` must show 8 cores free (budget 14; the other engineers of this line are held to 3). If they do not, or if the journey cannot start before 13:00, end your turn with a report instead of starting it.
- Each of the two runs **once**; any stop is reported, no second run. Uptime once a minute beside each run (`with_uptime3.sh`).
- Read a background job's result file yourself; do not end your turn while a job of yours is running unless its completion wakes you.

## Report (200 to 300 words)
J and C in full; the seven proof lines; the journey's T*, J*, R0 to R3 and wall; differing leaves against 0.7.0 by class; `check`, both replays, `journey_carry`; test counts; peak load; the time the last 8-core job ended; stops; what was not verified. Log in `docs/REL071_DECISIONS.md`, in its own commit after C. Register numbers R-1202 to R-1209.
