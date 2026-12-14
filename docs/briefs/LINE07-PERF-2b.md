# LINE07-PERF-2b: the cross-revision reconstruction proof for P1's identity (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 150k context (PERF-2 used 371k: keep reads to `sed -n` ranges and `grep -n`; never read a bundle or a
samples file whole; parse them with short scripts that print counts). Report 200-300 words.

Authority: card `ofs-line07-perf-gate` VERIFIED A: "P1 exact reuse proved bit-identical". Reading recorded by the
orchestrator with codex (LINE07-PERF-2-RES): numerical identity with registered provenance moves, proved by
reconstruction, never by masking; the raw drift is disclosed on the budget card.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf`, branch `wp/PERF` (head 76920201). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `PERF-2b:`, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`.
DECISIONs in a new section `## PERF-2b` of `docs/PERF_DECISIONS.md`. Do not push. **No `src/` change: production
replay and manifest semantics stay as they are**; the proof lives in `benchmarks/perf/` and `tests/`. No timing-mode
run. The P0 re-measure is done (gate P0 met, wp/PERF 76920201); timing-run2 is one more P0 set for the strict judge.

## The finding (PERF-2, `docs/PERF_DECISIONS.md` "PERF-2 results", PERF-2-5)

`x`, checks and statuses are equal on every P0 row; certificate and structural digests differ on every v2-compiled
row (F1, F5, F5D, S1, X2). One F1 bundle diff: the certificate differs only in `model_version` (I4's move through
`compiler_sha256` d0028d83 -> 8746d30f); the registry snapshot in `registry_sha256` 1b705c14 -> 498ce425 (because
`cubic.pr-v1`'s `self_sha256` moved with the `cubic_pr.py` edit; re-pinned in b0445918); the run manifest and
`structural_sha256` move with those. Codex PERF-2-RES (`docs/derivations/PERF-2-RES-codex.md`, verbatim, binding):
count-run1 vs count-run3 match on 42 keys, 37 populated `x`/checks/status equal, 22 certificate and 20 structural
differences; `checks_sha256` covers only id/result/value; `run.py:1597 identity_across` compares `x` and
certificate only, not `structural_sha256`, row completeness or missing pairs; one F1 diff is insufficient.

## Task

1. **Keep the strict judges.** The raw same-build A/B (reuse off vs on) and the original P0 judge stay as they are
   and strict. Fix `identity_across` so it also compares `structural_sha256`, requires the complete expected set of
   fixture/kind pairs from `protocol.json`, equal statuses, refusals and outcomes, and the presence pattern of each
   digest (F5D has no bundle); missing pairs fail. Run it over the P0 sets plus count-run3 and record the strict
   result (it still fails on the 22/20 rows; that is the raw drift, kept).
2. **A separate cross-revision proof** (`benchmarks/perf/reconstruct.py` or similar, with `--check`):
   - Validate each original P0 bundle's integrity first (its own recorded hashes).
   - For each affected row, pin the exact path, object id, before and after values and cardinality of every
     differing leaf. Derive `model_version` independently for the old and the new compiler inputs (from the
     `COMPILER_MODULES` sources at 8e405f27 and at the head), not from the bundle.
   - On a copy, reverse only those validated leaves, recompute every dependent artifact, registry and manifest digest
     bottom up with the production functions, and require the **exact** P0 certificate and structural digests for
     every affected row. Only the existing non-structural exclusions apply. A missing preimage is regenerated at the
     pinned SHA (a detached worktree, removed after), never replaced by comparing masked hash strings.
   - Negative controls, each must fail the proof: an altered check tolerance, a different extension hash, an
     unregistered version string, a stale derived hash, a missing row.
3. **without_PERF2 for the registry** (I4's `without_<pkg>` pattern, as `tests/f1_schema_support.py:28`): restore
   only `cubic.pr-v1`'s `self_sha256` and reproduce the prior snapshot and registry pins (1b705c14). Note
   `manifest_v2.py:14,95`: `environment.registry` is excluded provenance, not itself R0; show the structural causality
   separately (which structural input the registry move reaches, if any).
4. Tests for 1-3 in `tests/test_perf2_reconstruct.py`; the manifest at your head per the harvest rule in
   `docs/LINE07_RULES.md` (status `implemented`).

## Rejected (do not reopen)

A mask in the judge; comparing hash strings with fields blanked; any `src/` change to replay or manifest semantics;
relaxing the strict judge; one bundle as evidence for all rows.

## Acceptance (judged on these alone)

Strict `identity_across` extended and its raw result recorded; the reconstruction reproduces the exact P0
certificate and structural digest on every affected row (F1 all kinds, F5 all kinds, F5D certificate, S1, X2) with
every reversed leaf listed; all five negative controls fail the proof; without_PERF2 reproduces 1b705c14; the new
tests pass; `tests/test_perf2_ab.py`, `tests/test_f1_builtin_identity.py`, `scripts/registry_builtin.py --check`,
the harvest tests pass; ruff, format and mypy clean on touched files.

Stops (report, do not choose): any affected row whose reconstruction does not reproduce the P0 digest exactly; a
differing leaf that is not `model_version`, `compiler_sha256`, the registry row or a digest derived only from them;
any `x`, checks or status difference.

## Report (200-300 words)

Commits; the strict judge's raw counts; per row the reversed leaves and the reproduced digests; the negative
controls; the without_PERF2 result and the structural causality; tests; the manifest path; anything for codex.
