# LINE07-E0: cold start (PERF P2-e: E0-0 measurement, then E0)

Lane: build (Opus). Worktree `.claude/worktrees/e0`, branch `wp/E0` from wp/STAB1F dafaaa97 (it merges after
wp/STAB1F lands on main; do not merge main in yourself). Decisions: append to `docs/PERF_DECISIONS.md` under a
heading "E0". Rules: `docs/LINE07_RULES.md` (read it first; the pre-1.0 policy, the speed rule and the run rule apply).
Do not spawn sub-agents yourself. Do not push.

## Task

F5's cold process takes 3.45 s (median, wp/STAB1 close-out), of which about 0.6 s is numerics and about 2.9 s is fixed
cold-start cost: import 0.844 s, `start` 1.026 s, store 0.814 s, registry 0.078 s (orchestrator measurement, PERF
runner `--mode timing --fixture F5 --kinds cold` at 2e7fc8a8; LINE07_DECISIONS line ~3849). Cut that fixed cost
without moving any number or digest. The design is settled in `docs/derivations/PERF-P2-design.md` §10.3 (lines
530-537) and the work-order row E0/J0 (lines 500-502): do not reopen it.

1. **E0-0 (measure first, no code).** `python -X importtime` table for the package import the F5 cold process does
   (top 25 cumulative); what `start` (1.026 s) consists of (find the boundary in `benchmarks/perf/run.py`, split it);
   the store open split (read and hash, YAML parse, object build; records loaded vs records F5 and F1 read); libyaml
   parse time of the same store by a probe script. Commit the tables to `evidence/PERF/<sha12>/E0-0.md` and write the
   thresholds for step 3 into the decisions file **before** any code (the design's scenario: F5 cold 1.2-2.0 s, F1 cold
   0.65-0.9 s; set your thresholds from the measurement, say which).
2. **E0 (implement §10.3).** libyaml loader where `yaml.safe_load` / `SafeLoader` parse store records (note
   `records/normalize.py:107` uses a unique-key `SafeLoader` subclass: the C-loader equivalent must keep the
   duplicate-key refusal, with a test); lazy store by digest (`records/store.py:179` `RecordStore`): at open read and
   hash every record's raw bytes (integrity eager), parse on first read, a mismatching record still fails at open;
   deferred heavy imports (jsonschema, yaml, schema compilation, optional solver stacks) to first use, decided by the
   importtime table. Whatever `start` turns out to be, cut it if it is fixed cost of the same kind; if it needs a
   design choice beyond §10.3, log a DECISION (isolated, revertible commit) and continue, or STOP if it would change
   numerics, identity or a frozen interface.
3. **Acceptance (judged on these alone).**
   - A. Every store record's canonical bytes equal before/after (a test that loads the whole store both ways).
   - B. Duplicate-key refusal and integrity-failure-at-open still hold (tests).
   - C. F0 PASS (`scripts/corpus_identity.py --check`); `tests/test_k05_replay.py` and the replay/VR suites green with
     `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`; the surface suites `tests/f5`, `tests/x08`,
     `tests/f6` unchanged per test against dafaaa97 (pass/xfail counts).
   - D. F5 cold and F1 cold, N = 3 medians through the PERF runner, against the thresholds written in step 1; report
     import, start, store, registry split before and after. A miss is reported as a miss.
   - E. `ruff` and `mypy` clean on touched files.

Runs: through `.claude/skills/line07/run.sh <name> <command>` (one summary line, log in `~/.cache/line07/`), started
in the background; no `nohup`. Context cap about 150k: commit what is complete, write where you stopped, end.

## Report (200-300 words)

The E0-0 table's top lines, the thresholds and where they came from, the commits, A-E each PASS/MISS with the
numbers, DECISIONs logged, anything left over.
