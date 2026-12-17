# LINE07-PERF-0: the performance plan note (P0 protocol, P1 exact-reuse design) (architect)

Design lane, `architect`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md`. Budget about 150k
context: read by `sed -n` range, never whole files or logs. Writes no production code; probes and profiles under
`~/.cache/line07/perf/` are welcome. Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A (2026-12-13T00:15Z): "Pause new feature work orders until PERF
passes: P0 baseline with timing boundaries fixed before measuring; P1 exact reuse proved bit-identical; budgets from
the P0/P1 numbers signed by the user on a later card; P2 (waived if P1 already meets the budgets); and codex's
independent P3 rerun showing the budgets met with every scientific check unchanged. A miss returns to the user with
measured trade-offs. During the pause only X08's merge and the VR false-verification repairs continue."

## Where

Detached worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf0` at wp/X08 26932a44 (X08's head,
in CI now; PERF branches from main after X08 merges, and X08's code is where the cost sits). Probes run there:
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests`, one thread
(`OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`). No commits in perf0. Output: 
`docs/derivations/PERF-plan.md` on main (`/home/eajfpeters/Code/OpenFlowsheet`), committed alone (prefix `PERF-0:`,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`), stage that path only (the orchestrator
commits on main too). Do not push. Do not touch `.claude/worktrees/x08` or `.claude/worktrees/w3`.

## Facts established

- codex's draft plan: `~/.cache/line07/perf/codex-perf-plan-2026-12-13.md` (read it; it is the user's reviewer's
  proposal, adopt or amend with reasons).
- codex at 7f85dae9, one thread: X08 public decanter 446 s VERIFIED (local stability). The first two PH
  `_bracketed` calls 48.2 s each with matching visible inputs, call 1 from `application/v2_compiled_run.py`
  `_flash_start` (:1094 at 7f85dae9), call 2 from `phase/contract.py` `_open` (:780), both before verification; each
  45 TP, 222 `solve_set`, 40 τβ closures (about 33 s inclusive), 14 931 `CubicPR` evaluations all batch 1, 5 628
  distinct (phase, T, P, n) byte tuples. FB-04 compiled verified 0.94 s with a fresh legacy store, 0.17 s with the
  store reused (solve 41 ms, certify 101 ms).
- OQ-R5-1 (wp/X08 `docs/F6_DECISIONS.md` line 3267): one solve 390.9 s wall, profile `_bracketed` 504.8 s cum,
  `solve_set` 408.0 s, `_closure_within_tau_beta` 343.2 s, `cubic_pr.evaluate` 270.7 s over 127 012 calls.
- Codex review 2026-12-12 §1.4: verifier energy bookkeeping grows quadratically (call counts 200 -> 20 000 for 10 ->
  100 units). ADR 0065 E-F6-15 (line 524): column scaling, stages {10, 20, 40, 70, 100}, slope > 1.3 is an architect
  question; F6-WO8 owns it.
- The six fixtures agreed with codex for the 1.0 contract (`docs/roadmap/1.0-contract-revision-notes.md`,
  Performance): FB-04 turbine; `examples/rankine-cycle.changeset.json`; SYN-001-nominal and its registered hard
  start; the X08 decanter; C-MW through `benchmarks/opt/performance.py`; `benchmarks/m02/c1-loop-real.json` (qualified
  hosts, opt-in reactor env).

## Constraints (not yours to change)

Exact reuse only: a cache keys on exact canonical inputs, never quantized state (CLAUDE.md, scientific conduct);
explicit invalidation. Verifier independence is a test guard: no cache shared between solver and verifier. P1 is a
proved no-op: F0 M1-M9, coverage 132/50/82 rows, X08 pins, FB-04's G17 strings, `test_k03_newton` 767p bitwise; a
`compiler_sha256` / `model_version` move is registered (the `without_<pkg>` pattern); a changed digit is a STOP.
P2 changes the numerical path: not designed now beyond naming the candidates and what P0/P1 must measure to rule
on them. At most two agents; CI 2.5 h per push, so pushes at merges only.

## Task

Write `docs/derivations/PERF-plan.md`:
1. **P0 protocol**, fixed before any measurement. Fixtures (the six plus codex's X08 trace; SYN-001 hard start), host
   fingerprint, thread pins, timing boundaries per fixture (process start, import, store load, compile, solve,
   certify, bundle), cold / repeat / changed-spec runs, repeats and the statistic (median and range), success and
   failure kept separate, failure latency, timings without instrumentation and profiling runs separately, work counts
   by caller (PH and TP calls, `solve_set`, closures, property calls by batch size, Newton steps, linear solves). A
   runner script spec (one summary line, raw samples archived under `evidence/PERF/`).
2. **P1 exact-reuse design**, starting with the duplicate PH search (call 1 vs call 2): prove whether their full
   contexts are equal (not only visible inputs), the key (every input the result depends on, by exact bytes), the
   scope (one model and run), invalidation, where it lives (solver side only), and the bit-identity proof plan. Then
   the other duplicates the trace shows (store reload across solves; verifier bookkeeping as §1.4), each with the
   same four items. A short probe to measure the duplicate fraction is welcome.
3. **Budget card form**: which numbers P0/P1 produce for the user's budget card (per fixture, cold and warm, solve
   vs verify), without proposing figures yet.
4. **P2 candidates** (PH continuation with the bracket as fallback; scalar PR cost; batching) and what P0/P1 must
   measure for a design ruling on each.
5. **Work orders** PERF-1 (P0 runner and baseline, Sonnet or Opus), PERF-2.. (P1 items, Opus), each with acceptance
   numbers, and the gates P0, P1, P3 (codex's independent rerun) with pass criteria.
6. Open questions, each with a default.

## Report (200-300 words)

The protocol in brief, the P1 items with their expected savings (measured or estimated, say which), the WOs and
gates, and anything the user's budget card must decide.
