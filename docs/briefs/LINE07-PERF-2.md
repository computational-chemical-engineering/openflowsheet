# LINE07-PERF-2: the P0 partition amendment, the P2-0a capture, and P1-2, P1-1 + P1-5 (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context: read by `sed -n` range and `grep -n`, never whole files or logs. Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A (no feature work until PERF passes). Design:
`docs/derivations/PERF-plan.md` (architect, PERF-0) with codex's amendments §0.1, which win over later text.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head c705a882). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-2:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in a new section `## PERF-2` of `docs/PERF_DECISIONS.md`. Do not push. Another engineer (K0c) runs tests,
including a full `scripts/check.sh`, in `.claude/worktrees/k0` at the same time: do not touch it or its processes.
**No timing-mode evidence run in this WO** (the host is not quiet); count mode, smokes outside the evidence tree and
tests are fine. Long runs go through `.claude/skills/line07/run.sh <name> <cmd>` in the background.

## Read (by section only)

PERF-plan §0.1, §2 (I1-I8), §3.3 (boundaries), §5 P1-1 (:250), P1-2 (:284), P1-5 (:337), §8 PERF-2's row, §9 P1.
`docs/PERF_DECISIONS.md`: "PERF-1 results" and "P0 timing baseline (timing-run1) and gate P0" (the facts below).
`docs/derivations/PERF-1-RES-codex.md` (Task 1's source).

## Facts established (P0, wp/PERF c705a882; P0 SHA 8e405f27, code-equal except `benchmarks/perf/run.py`)

- Timing medians, s: F1 cold 2.183, replay 2.121; F3 cold 1.480, warm 0.559; F5 cold 398.08 (N 3 of 4 attempts,
  min 394.654), warm 393.01, c1
  537.68, c2 7 887.29. Identity over all P0 sets PASS (31 rows): F1 x c57f36264727 cert 5102c56239d2; F5 x
  e83e571c6401 cert f678f5f48957; F5D x e83e571c6401 cert 11543719d3cf.
- Counts (count-run1 = count-run2): F5 8 drum flashes at input digest 3d70215a6caeb150, one result digest
  ea8629f35e1aae77; per PH flash 14 937 PR calls, 5 628 distinct; c1 20 493 / 5 519; c2 289 449 / 5 383 with `_tp`
  44, `solve_set` 219, closures 40 unchanged. F5 peak RSS 156 MB (count mode).
- **Gate P0 (3) missed** (orchestrator): `other <= max(10 ms, 5 % of total)` fails on F1 replay (5/5 samples,
  other 0.153-0.178 s, 7.3-8.4 %; largest named boundaries import 0.83, store 0.80, registry 0.08) and on F3's
  warm-process rows warm, c1, c2 (6 of 15 admitted samples, 0.0276-0.0577 s, 5.0-10.2 %; other is glue plus
  0.36-0.40 ms in every F3 warm-process sample, and glue counts in other). Every other admitted row is within the
  bound.
- Codex PERF-1-RES: the 98.1 % repeats in c2 are a call share, not a time share; P2-0a's c2 comparison runs after
  PERF-2 against the kept 8e405f27 control; **base/c1/c2 initializer inputs and original outer results are
  preserved now**, before P1 code lands; never a full repeated c2 solve for diagnosis.

## Task

0. **Partition amendment (gate P0 (3); codex PERF-P0-2, logged in `docs/PERF_DECISIONS.md` "Corrections").** In
   F3's warm process other is `glue` plus 0.36-0.40 ms, so name the operations inside glue; in F1 replay find what
   is outside the named boundaries (profile-run2's pstats, a smoke outside the evidence tree, or reading the route).
   **Name measured operations, exclusive, residual counted once; do not just rename glue.** Scope new wrappers to
   these routes; if one changes a shared path, list every affected row (F3 cold, F4, ...) for re-measure. Amend
   `benchmarks/perf/protocol.json` as PERF-1-4 did (an `amendments` entry with its reason; old and new protocol
   digests recorded), and `run.py` only where a boundary needs it. Also add to the SUMMARY line and `summary.json`
   the upper-bound check `other <= max(10 ms, 5 % of total)` beside `other >= 0`, judged on admitted samples with
   setup samples (warm-up, discard) reported separately (X1 warm-discard has other 40-41 ms: report it, and include
   X1 warm in the repair if the protocol counts setup rows). One DECISION, one commit, no P1 code in it. Then a
   timing smoke of only those rows outside the evidence tree (state the load; not evidence). Write the exact
   re-measure command into the DECISION: timing mode at the amendment commit from a detached worktree, F1 `--kinds
   replay` and F3 `--kinds warm c1 c2` (whole warm process, discard and separators, all N), plus any affected row,
   new tag, into `evidence/PERF/<sha12 of the amendment commit>/`, with a per-row supersession record for the
   timing-run1 rows it replaces. **Do not run it**: the orchestrator runs it on a quiet host with no other job.
   This commit precedes every P1 commit.
1. **P2-0a capture (codex PERF-1-RES), before commit A.** Preserve, for F5 base, c1 and c2, the exact inputs of
   each drum `_flash` call (float64 bit patterns, the call's configuration identity) and its original outer result,
   so P2-0a can later replay a fresh isolated `_flash` with P1-2 off and on without a full c2 solve. Use existing
   artifacts if they hold the exact bits; otherwise a lightweight capture hook in `benchmarks/perf/` (no `src` edit)
   run in count mode from a **detached worktree at the amendment commit** (`git worktree add --detach`, removed
   after), so the code under capture is pre-P1 and your own edits do not reach it. c2's capture costs about one c2
   solve (about 2.2 h): run it once, in the background, never to diagnose. Store small files under
   `evidence/PERF/<sha12>/p2-0a-capture/` (large ones under `artifacts/`, hashed). Each captured result's digest must
   equal the count runs' digest for the same flash (base: ea8629f35e1aae77 on all 8 drum flashes). One DECISION.
2. **P1-2** (commit A): `phase/reuse.py`, the proxy in `native_flash`, `CubicPR` read-only arrays and
   `pure_evaluate`, exactly as PERF-plan §5 P1-2.
3. **P1-1 + P1-5** (commit B): the store in `_flash`, exactly as §5 P1-1 and P1-5.
4. **Tests** (commit C): A/B (reuse off vs on) bitwise, the falsifiers and the poison test of §5, exact hit counts.
   `compiler_sha256` old -> new recorded in the `## PERF-2` section (I4) with `test_fr2_f6_*` showing only the
   compiler row moved.

## Rejected (do not reopen)

Any tolerance or quantized key (I1); sharing a store across solver and verifier (I2); storing exceptions (I5); a
change to a judge, a check or a pin to make A/B agree; a full repeated c2 solve for diagnosis.

## Acceptance (judged on these alone)

PERF-plan §8 PERF-2's row: I3 battery green (F0 M1-M9 via `scripts/corpus_identity.py --check`; coverage
132/50/82; X08 pins; FB-04's G17 strings; `test_k03_newton` 767 passed bitwise; `tests/test_t07_*.py`,
`tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`); A/B bitwise on F1, F2, F5 and `tests/{f4,f5,f6,x08}`;
F5 counts: solver hits 4, M1 hits 1, M2 hits 0, PR calls per PH flash 5 628 (distinct; re-measured and recorded);
F5 peak RSS <= 156 + 64 MB; `run.py --identity` over a count run at your head plus the P0 sets: PASS, every
fixture's `x` and certificate digest equal to P0's. Task 0's commit and smoke; Task 1's capture with matching
digests. ruff, format and mypy clean on touched files. Manifest: `evidence/PERF/<sha12>/manifest.json` at your head
per the harvest rule in `docs/LINE07_RULES.md`, status `implemented`.

Stops (report, do not choose): any changed digit in an `x`, certificate or bundle structural digest; a served digest
moving other than `compiler_sha256`/`model_version`; a captured result digest that differs from the count runs';
P1-2's exact hit count not as §5 states.

## Report (200-300 words)

Commits; Task 0's new boundaries, the protocol digest and the re-measure command; Task 1's capture (files, digests,
run time); hit counts; `compiler_sha256` old -> new; the I3 counts; peak RSS; the manifest path; anything for codex.
