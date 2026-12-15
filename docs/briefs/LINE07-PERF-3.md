# LINE07-PERF-3: P1-3, the verifier's energy bookkeeping once per certify call (sonnet-implementer)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 100k context: read by `sed -n` range and `grep -n`; never read a log, a sample file or a bundle whole.
Report 150-250 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A. Design: `docs/derivations/PERF-plan.md` §5 "P1-3" (:304-319) and §2
(invariants I1-I8); implement it **exactly** as written there.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 0bf21129, local). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-3:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in a new section `## PERF-3` of `docs/PERF_DECISIONS.md`. Do not push. Long runs (more than 10 min) through
`.claude/skills/line07/run.sh <name> <cmd>` in the background. No timing-mode run. Another engineer (K0d) works in
`.claude/worktrees/k0`: do not touch it.

## Facts

- `src/openflowsheet/verify/v2_certificate.py` at 0bf21129: `self.at` built once at :273 (never reassigned);
  `mass_flow` :291; `energy_units` :723 (rebuilds every unit's `UnitEnergy` and calls `mass_flow` per stream on each
  call); `energy_checks` :741; `unit_tolerance` :754 (calls `energy_units()` per instance, so U^2 work); `_masses` :878
  (scans `self.e.streams` per call, first match wins, `ValueError` if none).
- Measured (P0, count mode; `docs/PERF_DECISIONS.md:93`): S1 `_Verifier.mass_flow` calls 420, 1 640, 6 480, 19 740,
  40 200 for U = 10, 20, 40, 70, 100. Counters: `benchmarks/perf/run.py:403` (mass_flow, energy_units,
  unit_tolerance).
- `verify/` is **not** in `COMPILER_MODULES` (`compile/structure_v2.py:84`, 55 modules): this change must move no
  `x`, certificate, checks, structural or registry digest, and not `compiler_sha256`.

## Task

1. **Code (one commit).** In `_Verifier`, as §5 P1-3: build lazily on first use (a) the list `energy_units()` returns,
   the same list object for `energy_checks` and `unit_tolerance`; (b) a dict unit instance -> its `UnitEnergy`, used by
   `unit_tolerance` (same `None` returns as now); (c) a dict `tuple(stream.amounts) -> molar_masses` filled in
   `self.e.streams` order with `setdefault` (first match wins), used by `_masses`, which raises the same `ValueError`
   for a missing key. No invalidation (one certify call, one state). The cache holds only the verifier's own derived
   values (I2): nothing shared across `_Verifier` instances, no module-level state.
2. **Tests (one commit),** `tests/test_perf3_verifier_bookkeeping.py`: `self.at` and `self.e` unchanged after certify
   (compare a copy); `energy_units()` returns the identical object on the second call; `_masses` on a missing key
   raises `ValueError` with the same message; first-match-wins on two streams with equal amounts; and S1's linearity:
   count `mass_flow` calls on S1 at U = 10 and U = 100 (via the count mode of `benchmarks/perf/run.py` or a direct
   counter in the test) and assert calls(100) / calls(10) == 10.0 exactly.
3. **Proof (recorded in the DECISION section).** Check values bitwise equal before and after on F1, F5 and `tests/f6`:
   - F1 and F5: a count-mode run of `benchmarks/perf/run.py` on F1 (all kinds) and F5 cold at your head, outside the
     evidence tree (`--out` a scratch dir), judged with `run.py --identity` against count-run3
     (`evidence/PERF/3e5620f198fc/count-run3`): x, certificate, checks and structural digests equal on every pair
     (expect PASS on these rows; the protocol/presence rules of PERF-2e apply). F5 cold takes about 2 min in count
     mode; run it through run.sh.
   - `tests/f6`: `pytest tests/f6` green before (at 0bf21129) and after, and the check values of its certificates equal
     (if the suite has no digest assertion, state which test compares check values; do not add a tolerance).
   - S1 mass_flow calls at U = 10, 20, 40, 70, 100 in count mode, recorded (expect 10 x calls(10) / 10 scaling: linear).
   - Surface suites and F0: `scripts/corpus_identity.py --check` and the LINE07 surface set (as PERF-2e ran them; find
     the command in `docs/PERF_DECISIONS.md` "### PERF-2e") through run.sh.
   - ruff, format, mypy clean on touched files.

## Rejected (do not reopen)

A cache shared across verifier instances or with the solver (I2); any tolerance or quantized key (I1); a change to a
check, a judge or a pin.

## Acceptance

S1 calls(100)/calls(10) = 10.0; F1, F5 digests equal to count-run3's on every pair; `tests/f6` green with equal check
values; surface suites and F0 green; the new tests pass; lint clean.

Stops (report, do not choose): any digest moves; `compiler_sha256` moves; S1 not exactly linear; a test fails that
passed at 0bf21129.

## Report (150-250 words)

Commits; the S1 counts before and after; the identity result; the f6 result; surface and F0; anything for the reviewer.
No manifest in this WO (PERF-6 writes the P1 manifest).
