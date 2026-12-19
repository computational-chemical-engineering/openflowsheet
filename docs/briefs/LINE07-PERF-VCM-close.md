# LINE07-PERF-VCM-close: manifest `tested` and harvest for wp/PERF-VCM

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; "Evidence manifest and the harvest" binds
you). No push. **Never use `git stash`.** Budget 80k context: at 60k commit what is complete, write where you stopped
under `## PERF-VCM-CLOSE` in `docs/PERF-VCM_DECISIONS.md`, end. Commit named paths only, trailers
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`. Never read whole logs or whole source files (`grep -n`,
`sed -n`, `tail`). Report 150-250 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/perf-vcm`, branch `wp/PERF-VCM`, head **0eed0773**
(clean). Build log `docs/PERF-VCM_DECISIONS.md` there (FINDING PERF-VCM-1; DECISIONs PERF-VCM-2, -3, -4, -CH-1,
-PIN-1, -RV-S1, -RV-D1, -RV-N2; the engineer's acceptance numbers). Work order: `docs/briefs/LINE07-PERF-VCM-a.md`
("## Acceptance" items 1-6). Judgment: main's `docs/LINE07_DECISIONS.md`, entry "LINE07-PERF-VCM-a judged".
Review: main's `docs/reviews/PERF-VCM-review.md` (sound, no must-fix). Manifest precedent (keys and shape):
`evidence/E0/c39f3d9743ea1ef66af1a122b177bbd33a6c03ac/manifest.json` and its rows in
`benchmarks/t08/support_envelope.yaml` (grep `evidence/E0/`); schema test `tests/test_evidence_manifests.py`.

## Facts already established (cite, do not re-run)

- CubicPR.evaluate on `scripts/w3/q7_probe.py` 16 986 -> 9 847; distinct keys 9 573 both; wall median of 3, pins 1,
  24.5 -> 16.1 s.
- F0 at 952a563e (orchestrator re-run): `F0 PASS: M1 50/50, M2 61/61, M3 61/61, M4 61/61, M5 61/61, M6 85/85,
  M7 52/52, M8 105/105, M9 42/42`. `coverage_matrix --check` clean, no re-pin.
- Re-pins under PERF-plan I4/I7 (PERF-VCM-PIN-1, reviewer ruled inside I4): compiler_sha256 ea1fbb08 -> 31cdf471;
  PERF certificate F1 0a70a0b3 -> 6476a265, F5D d1e9a415 -> fa29486b; PR_DISTINCT 415 -> 333.

## Task

1. Run at the head, quote each summary line: `python -m pytest -q -p no:cacheprovider tests/w3/test_perf_vcm_store.py
   tests/w3/test_w3_start_typed.py tests/test_perf2_ab.py tests/test_perf2_reconstruct.py tests/f6/test_structure_v2.py`;
   `ruff check .`; `ruff format --check .`. Any failure: stop and report it; do not fix.
2. Manifest `evidence/PERF-VCM/<0eed0773 full sha>/manifest.json`, keys exactly as the precedent,
   `work_package: "PERF-VCM"`, `status: "tested"` (never `reviewed`), case_hash = sha256 of
   `docs/briefs/LINE07-PERF-VCM-a.md` as committed on main (say so in `case_id`), hashes computed as the precedent
   does. `commands`: step 1's runs plus the cited facts (marked "cited, not re-run here"). `checks`: one per
   acceptance item 1-6 of the work order (`PERF-VCM.A1`..`A6`), each `pass` with its evidence; A2 states the I4
   re-pin and the reviewer's ruling. `limitations`, one line each: the codehealth +0.10 (PERF-VCM-CH-1, to CH07);
   the unbounded store within a run (PERF-VCM-RV-D1, 5 394 entries, about 31 MB); the new-z edge bracket left
   (2 653 evaluations, design lane, parked to 0.8); the stale comment N2 (with the next compiler edit). `review`
   as the precedent, with a note that the reviewer pass is `docs/reviews/PERF-VCM-review.md`.
3. Harvest in the same commit as the manifest (RULES): rows in `benchmarks/t08/support_envelope.yaml`,
   `HARVEST_SIZE` in `tests/test_m07a_harvest.py` with its comment line, re-emit `docs/support-matrix.md`; then
   `tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py tests/test_evidence_manifests.py` pass. Quote
   old and new HARVEST_SIZE.

## Acceptance (judged on this alone)

One commit with the manifest, the harvest rows, HARVEST_SIZE and the support matrix; the three harvest tests and
step 1's runs 0 failed (summary lines quoted); `git status` clean in the worktree; no `reviewed` anywhere.
