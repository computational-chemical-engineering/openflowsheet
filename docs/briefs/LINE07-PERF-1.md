# LINE07-PERF-1: the P0 protocol, the runner, the pilot, and the count and profile baselines (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range and `grep -n`, never whole files or logs. Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A (2026-12-13): no feature work until PERF passes; P0 measures
before any P1 code. Design: `docs/derivations/PERF-plan.md` (architect, PERF-0) with codex's review amendments
§0.1 A1-A5, which win over any later text they contradict.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf` on branch `wp/PERF` (from `main` b0ededd3,
X08 merged). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-1:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log DECISIONs in a new section
`## PERF-1` of `docs/PERF_DECISIONS.md` (create it). Do not push. Do not touch other worktrees. Another engineer
(VR-1) runs tests in `.claude/worktrees/vr` at the same time; do not touch it and do not stop its processes.

## Read (by section only)

PERF-plan §0.1 (A1-A5), §2 (invariants), §3.1-§3.6 (the protocol), §4 (pilot facts: the numbers your count run
must reproduce), §8 (PERF-1's row), §9 "P0" (the gate), §10 (open questions with defaults; OQ-1, OQ-2 answered by
A2). Do not read §5-§7 beyond what a protocol field needs.

## Task

1. **`benchmarks/perf/protocol.json`, committed alone before any sample** (gate P0 (1)). It fixes: the fixtures
   F1-F7, S1, S2, X1, X2 of §3.1 as amended (F5 per A1: `benchmarks/x08/changeset.json` through the public route as
   `tests/x08/test_decanter.py:185` `public_case` runs it, the revision id and record hashes recorded; the direct
   `run_v2_compiled` counts row separate, with equal input digests shown before it is used; X2 per A2 with its
   public route confirmed or the row labelled solver-only); kinds per fixture; c1 and c2 per A3 (specification id,
   unit, input bits before and after, expected outcome, for each fixture that has a changed kind); the boundary
   functions per route (§3.3; for the legacy route and F2's route name the analogous functions under the same
   partition rule); the N rule and the rerun rule per A4 (which sample is rerun, once, decided before sampling);
   the host pins of §3.2 with `time.perf_counter_ns` everywhere (A4). Add a small test that proves A3's one-ulp
   change survives serialization and unit conversion for each c1.
2. **`benchmarks/perf/run.py`** as §3.6: one pinned child per process sample (`taskset -c 2`), `samples.jsonl`,
   `summary.json`, `host.json`, `counts/<fixture>.json`, pstats under `evidence/PERF/<sha12>/artifacts/`, the one
   SUMMARY line exactly as §3.6. Unexpected outcomes are kept and flagged (A3), never dropped or replaced.
   Environment probes for nlp (F6) and reactor (F7): record `skipped: environment_unavailable(<env>)` with the
   probe output when absent (OQ-10).
3. **Pilot** (one sample per fixture and kind, archived, not in the statistic) and from it **N per row**, written
   into `protocol.json`'s frozen N table in one commit before any counted sample (A4).
4. **Count mode and profile mode baselines** at the P0 SHA (the head after steps 1-3). Two count runs must give
   identical counts (gate P0 (6)); F5's count table must reproduce §4 (8 drum flashes at one input digest; 14 937
   PR calls, 5 628 distinct, per PH flash) or name the commit after 26932a44 that changed it (gate P0 (7)).
   Identity across modes (gate P0 (5)): equal `x` and certificate digests, equal to the existing pins.
   For the compiled-kernel assessment (the user, 2026-12-13: parts of the solver may be compiled to cut overhead),
   profile mode also writes `profile/<fixture>.json` per F1-F5: the top 40 functions by self time (tottime, calls,
   per-call µs, module), and the self-time share of four groups: Peng-Robinson evaluation (`methods/cubic_pr.py`
   and the dual arithmetic it calls), the flash search (`phase/*.py`), the Newton and linear algebra
   (`numerics/*.py`, numpy/scipy), and everything else. No code change for this; it is a report of the profile.
5. **Do not run the timing-mode baseline.** The orchestrator runs it through the blind runner when the host is
   quiet (§3.2 forbids concurrent jobs during timing). Leave a one-line command for it in `PERF_DECISIONS.md`,
   using `.claude/skills/line07/run.sh perf-p0-timing <runner command>`, and make sure the runner's timing mode is
   tested on F1 with N = 1 (a smoke sample, not counted).
6. `evidence/PERF/<sha12>/manifest.json` for what ran (status `implemented` until the timing baseline exists; never
   angle-bracket placeholder values), checked by `tests/test_evidence_manifests.py`.

Start long runs in the background through `.claude/skills/line07/run.sh <name> <command>` (one summary line, log in
`~/.cache/line07/<name>.log`). The F5 decanter takes about 400 s per solve; a count-mode set over F5's kinds is
about an hour. Compute is free; do not shorten a run to save time.

## Facts established

- Pilot of PERF-0 at 26932a44 (§4): decanter 402.2 s plain, x digest `e83e571c6401`, certificate document digest
  `11543719d3cf`; 8 drum PH flashes at input digest `3d70215a6caeb150`; per PH flash 14 937 PR calls, 5 628 distinct.
- Codex measured 445.98 s for one public decanter solve at 7f85dae9 (its route is A1's).
- Host TR09: 16 cores, x86-64; load average about 1 at launch.

## Rejected (do not reopen)

- F5 from `tests/f6/test_record_admission.py` `case_revision()` as the timed row (A1: a different generator).
- X2 as "FB-04 with a specification x 10" (A2).
- Scaling budgets by the PR speed index; dropping or replacing a failed sample (A3, A4).
- Any P1 code, cache or reuse in this WO (P0 measures the code as it is).

## Acceptance (judged by the orchestrator on these alone)

1. `git log` shows `protocol.json` committed before the first sample file; every sample line carries its digest.
2. Every fixture in `protocol.json` is piloted or skipped with a recorded reason; F1-F5 piloted on TR09.
3. Count mode: two runs identical; F5 reproduces §4 or the difference is attributed to a named commit.
4. Identity across pilot, count and profile: equal `x` and certificate digests per fixture, equal to existing pins.
5. Partition check in the pilot: `other >= 0` in every sample (gate P0 (3); the 10 ms / 5 % bound is judged on the
   timing baseline).
6. The new tests pass (`tests/test_perf_*.py`); `tests/test_evidence_manifests.py` passes; ruff, format, mypy clean
   on touched files; `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check` pass;
   `scripts/corpus_identity.py --check` PASS (PERF-1 changes no product code; F0 must not move).

Stops (report, do not choose): a fixture's outcome or verification status differs from its expected one; counts
differ between two count runs; instrumentation changes an `x` or certificate digest; a needed boundary function
does not exist on main; product code would need an edit to be measured.

## Report (200-300 words)

Commits (protocol commit first); per fixture: pilot total, N chosen, outcome; F5 count table vs §4; identity
result; skipped rows with reasons; the timing-baseline command; DECISIONs taken; anything for the orchestrator.
