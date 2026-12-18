# LINE07-X09-WO6: X09 close-out (X09 registration §15 row 6) and the ledger (§11)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first, especially "Evidence manifest and the
harvest" and "Before any push"). No push. **Never use `git stash`.** Budget about 100k context. Commit named paths
only, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/PRISMA).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x09`, branch `wp/X09`, head **e6778f68**. Judged
PASS: X09-WO1, WO2, WO3 + WO3b, WO4 (design), WO5 (box none), WO7 (round-2 trigger; W1 selected, v4 registered); see
`docs/LINE07_DECISIONS.md` X09 entries and `docs/X09_DECISIONS.md`. Card `ofs-line07-x09-n7` (A) executed.
Registration `docs/derivations/X09-registration.md` §11 (ledger), §14 (what this does not establish), §15.

## Task

1. The §11 ledger `evidence/X09/<head commit>/ledger.jsonl`: one row per group (thermo, route, reactor) and run in the
   §11 form, from the committed records (`benchmarks/x09/*.json`, `reactor-box.json`, WO3's route records); reactor
   rows `selected_box: "W1"`. Values from the records only; nothing re-run.
2. `evidence/X09/<head commit>/manifest.json`, status `tested` (never `reviewed`), in the form of the X11 and X17
   manifests on their branches: exit ids that passed, the commands actually run with summary lines (from the WO
   reports logged in `docs/LINE07_DECISIONS.md` and `docs/X09_DECISIONS.md`), the WO list with SHAs, the moved pins with
   causes, and what is not established: no reviewer pass; X09-WO7-6 (v4 `timeout_s` 7560 by §5.3's formula vs the
   note's 2000-3000 s; a reviewer ruling); X09-WO2-1 (beta naming; reviewer); the code-health rise (multiphase.py
   +47.0, v2_compiled_run.py +0.1; CH07); §14's list. No angle-bracket values.
3. Same commit: harvest rows in `benchmarks/t08/support_envelope.yaml`, `HARVEST_SIZE` in `tests/test_m07a_harvest.py`
   with its comment line (lines <= 100 characters), `docs/support-matrix.md` re-emitted
   (`scripts/t08_support_matrix.py --emit`, then `--check`).
4. CHANGELOG "Unreleased": the wider reactor box (W1: T_in 573.15-773.15 K) and the PR liquid regime / pure-ammonia
   items X09 delivered (from the registration's scope). DECISION X09-WO6-<n> entries.

## Acceptance (judged on this alone)

`tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py tests/test_evidence_manifests.py` pass after the
manifest exists (counts); `tests/x09` pass; F0 (`python scripts/corpus_identity.py --check`) PASS;
`scripts/registry_builtin.py --check` and `tests/test_f1_builtin_identity.py` pass; generator `--check`s for re-emitted
files; whole-tree `ruff check .` and `ruff format --check .` clean. Report the head SHA and counts.
