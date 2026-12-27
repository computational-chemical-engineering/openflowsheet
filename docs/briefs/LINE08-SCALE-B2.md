# LINE08-SCALE-B2: the lockstep trials on today's main, measured and ready to merge

Build lane, `opus-engineer`. Worktree `.claude/worktrees/scaleb`, branch `wp/SCALE-B` (5d01581e4, coded on 12-22, never judged; 1140 commits behind main). Do not spawn sub-agents, do not push. **Budget: 220k tokens planned, 300k hard stop** (then commit what is complete, write where you stopped, end). Read by `grep` and ranges. Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`, newest text in worktree d08f7c. Registers: R-1422, R-1423.

**Why it matters.** Speed is a goal of the user. 84 to 90 % of a column's run is the stability test, one property point at a time. Evaluated together, the trials of one test take the N = 10 column from about 73 to 24 s of CPU, and no bit of a result moves.

**Authority.** `docs/design/D08-scale.md` sections 3, 4, 5.2 and 6 (WO-B); it wins over this brief. `docs/PERF_DECISIONS.md` on the branch, part SCALE-B: decisions 1 to 5, what was measured, what is open. The first brief, `docs/briefs/LINE07-SCALE-B.md`, for its acceptance.

**Build.**
1. Merge `main` (0066c7f9a) into the branch. One file conflicts, `phase/trials.py`; the harder part is what merges without a conflict and changed its meaning: F5's omitted and exclusive slots (`phase/exclusion.py`, the job filter of `trials.py`), `_least_trial` and a NaN trial, the verifier's one-component models (`verify/tpd_search.py`), X13's fixed sets and Wilson K, F7's dynamic problems (`compiled_problem.py`, `phase/entering.py`), the new methods and `delegated_face.py`. For each say in the log whether the lockstep driver reaches it and which test shows it.
2. B1 to B5 at the merged head, against **main 0066c7f9a as the parent**. The scripts of 12-22 are in `~/.cache/line07/scaleb/` (`full.sh`, `narrow.sh`, `dump.py`, `cmp.py`); the prototype's in `~/.cache/line07/d08scale/` (read only). Commit the comparison script if a later release needs it, else leave it there.
3. The pins once, with the forced-digest proof (`compiler_sha256` and what derives from it), through `m07a_rc.py`'s chain if it is one.

**Acceptance, fixed now.**
- **B1** at least 2000 points, C = 2 and 10, batches 2, 5, 7, 13, 14, 64, every field bitwise equal; as a test that runs on all four CI legs (Windows and macOS decide there: write it so that a leg where batch and single differ names the field and the point). If a leg fails later, `batch_exact` is false there and results stay the same: say where that switch would be.
- **B2** N = 10, 20, 40: x bitwise as main's, and against `x_sha256` of `series.json` (where main itself has moved since, say by which commit). VCM: x, the ordered trial reports and the certificate bitwise as main's but for the provenance hashes.
- **B3** lockstep against job by job: a witness, a refused job, job 2 skipped, an omitted and an excluded slot (F5): equal `TrialRun`.
- **B4** N = 10 with certificate: at most 5300 calls of the PR model (12-22: 4721).
- **B5** N = 10, CPU time, median of 3, parent and head in turn: per iteration at most 0.35 of the parent; start, solve and certificate at most 0.36.
- Bitwise also: the VLLE decanter, FB-04, every coverage-matrix case, one F7 or X13 case that solves at a fixed set. One small case at most 5 % slower.
- F0; the changed files and their neighbours; the changed test files once in `~/.cache/line07/default-venv`; ruff; mypy; `generator_checks.py --affected 0066c7f9a`; `codehealth diff` against main without a new failure. A wide run once at the final head: `LINE07_EXPECT=14400 bash ~/.cache/line07/wide.sh scaleb2 tests` from a detached worktree; do not wait for it: name its log and end, the orchestrator reads it.
- A miss is reported as a miss.

**Stop:** a bit of a result moves and the cause is not a provenance hash; or a declared method's batch differs from its single call here.

**Runs.** `.venv/bin` of the root checkout first on PATH, `PYTHONPATH=src:.:scripts`, OPENBLAS, OMP and MKL threads 1, at most 2 processes, each through `~/.cache/line07/light.sh` (never nested; the slots are shared with other agents, so gather small runs into one). Timings in CPU time. Logs by `grep` and `tail`; new files in `~/.cache/line07/scaleb2/`.
**Log:** part SCALE-B2 in `docs/PERF_DECISIONS.md`, committed before the last long run. Commits by named path, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 220 words):** B1 to B5 with numbers, met or missed; the timing table; what the merge changed in meaning; pins; findings; head; not verified.
