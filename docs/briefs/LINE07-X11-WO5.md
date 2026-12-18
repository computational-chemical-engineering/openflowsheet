# LINE07-X11-WO5: X11 close-out (X11 registration §12 row 5)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Evidence manifest and the
harvest" and "Before any push"). No push. **Never use `git stash`.** Budget about 80k context. Commit named paths
only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X17).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x11`, branch `wp/X11`, head **0ecfa3e4**. Judged:
X11-WO1 PASS (972bc0fd), X11-WO2 (478a1e7a, two held reds below), X11-WO3 PASS (0ecfa3e4); see
`docs/LINE07_DECISIONS.md` entries "X11-WO1 judged PASS", "X11-WO2 judged", "X11-WO3 reported" and
`docs/X11_DECISIONS.md`. X11-WO4 is not run (W3 is not merged; registration §12 row 4). Registration
`docs/derivations/X11-registration.md` §7 (assertions), §11 (what this does not establish), §12.

**Two known reds (merge conditions, not yours):** `tests/test_t07_v17_c3.py::test_a8_effect_classes_hold_every_write_operation_and_its_right`
and `tests/test_t08_w2_description_reviews.py::test_every_description_is_reviewed_by_both_lanes`. Every other surface
test passed at 0ecfa3e4 (orchestrator, 2801 passed).

## Task

1. `evidence/X11/<head commit>/manifest.json`, status `tested` (never `reviewed`), in the form of
   `evidence/X10G/*/manifest.json` on main or `evidence/E0/*/manifest.json`: exit ids (the X11 assertions of §7 that
   passed: F1-F7, R1-R6, E1-E6), the commands actually run with their summary lines, the WO list (WO1, WO2, WO3) with
   SHAs from `git log`, the moved pins (catalogue sha256 twice, served digest and D_18, search_records snapshot, with
   causes from `docs/X11_DECISIONS.md`), and what is not established: no reviewer pass yet; the two held reds and why;
   E4's released-codes half (X11-WO3-4); WO4 not run; §11's list. No angle-bracket values.
2. In the same commit, the harvest step of LINE07_RULES: rows in `benchmarks/t08/support_envelope.yaml`,
   `HARVEST_SIZE` in `tests/test_m07a_harvest.py` with its comment line (keep lines <= 100 characters),
   `docs/support-matrix.md` re-emitted.
3. README and CHANGELOG "current restrictions": fit available (ideal-gas c_p correlation); estimation and fetchers in
   0.8 (registration §1.1).
4. DECISION X11-WO5-<n> entries in `docs/X11_DECISIONS.md`.

## Acceptance (judged on this alone)

`tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py tests/test_evidence_manifests.py` pass after the
manifest exists (counts); `tests/x11` pass; F0 `python scripts/corpus_identity.py --check` PASS;
`scripts/registry_builtin.py --check` and `tests/test_f1_builtin_identity.py` pass; generator `--check`s for the files
you re-emit pass; whole-tree `ruff check .` and `ruff format --check .` clean. Report the head SHA and counts.
