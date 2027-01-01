# REL080-J: the re-takes at K3 (J) and the journey at J (the proposed C) for 0.8.0

`opus-engineer`. Do not spawn sub-agents, push, tag, publish, merge or run an RC job. Planned 200k tokens, hard stop 300k: at the stop, commit what is proved, log where you stopped, end. Rules: `docs/LINE08_RULES.md` and through it `docs/LINE07_RULES.md`. No em dashes.

**This is `docs/briefs/LINE06-J.md` (its Do, Stops, Report) as `REL070-J.md` and `LINE08-REL071-J.md` in `docs/briefs/` changed it, with the values below.** Newest precedent: `docs/REL071_DECISIONS.md` "REL071-J" (line 61). Read `docs/REL080_DECISIONS.md` first. Commit trailers: as the launch message gives them, not those of LINE06-J.

## Values
- Branch `wp/REL080`, commits in `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rel080`. **K3 = `614eecf6fb3da96cb621540f7c6e3b764af61797`**; after it only documents changed.
- Run trees, new, clean, detached: `.claude/worktrees/rc-k3-080` at K3, `rc-j-080` at J, `rc-c-080` at C. `git status --porcelain --ignored` prints nothing before the first run in each; never install or build there. Remove the three at the end.
- Outputs under `~/.cache/line07/rel080-cut/` (subfolders as `rel071-cut`). Copy the drivers of `~/.cache/line07/rel071-cut/bin/` there and retarget commits, trees, paths and versions; read each before you run it; leave the originals.
- Old version of the five G10 records: `0.8.0.dev0` (22 files, measured 2026-12-31). Read version, host and platform of REAL and IDAES from the committed records.
- Journey compared with 0.7.1's record, `benchmarks/m07/journey/905fdb06db1ed7da29df373cbb9966ac3cc93579/`.

## Established
- At K3 the five `test_m05_g10_replay` cases fail in the nlp tier and pass with only `__version__` set to `0.8.0.dev0`. The committed REAL record replays at K3 with 0 differences. F0 PASS. Both nlp inventories reproduce.
- **New against 0.7.1:** `.venv-nlp` was built again (`cyipopt==1.7.0`, the old one ends in `.before-0.8`), `trsp-inventory-x86_64.json` changed, `scripts/build-m03-ipopt-env.sh` is gone, and `src/` changed widely. A proof may therefore name environment leaves that differ; report which, and judge them against the committed inventory. **A moved number, a changed decision, or an environment difference that the inventory does not explain is a stop, not a re-baseline.** Where a driver or LINE06-J names an environment by an old path, take the path that `scripts/release_rc_local.py` uses at K3.
- nlp environment: `OMP_NUM_THREADS=1` only, by `env -i`; do not export `OPENBLAS_NUM_THREADS` or `MKL_NUM_THREADS` there.
- 0.7.1's times: REAL 2070 s, journey 4659 s; each uses 7 children, `LINE07_CORES=8`, `LINE07_EXPECT` 3000 and 7000, one after the other.

## Machine
Start REAL and the journey only when `jobq` shows 8 cores free of 14; wait in a background shell for it, at most 60 min, then report. Each runs **once**. Uptime once a minute beside each (`with_uptime3.sh`). Re-takes, proofs and tests that do not depend on each other run side by side. No polling; read a result file once, after its notice.

## Report (200 to 300 words)
J and C in full; the seven proof lines; the journey's T*, J*, R0 to R3 and wall; differing leaves against 0.7.1 by class; `check`, both replays, `journey_carry`; step 14's line at J; test counts; peak load; stops; what was not verified. Log in `docs/REL080_DECISIONS.md`, in its own commit after C.
