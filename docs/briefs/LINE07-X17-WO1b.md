# LINE07-X17-WO1b: finish X17-WO1 after its identity STOP (rulings LINE07-X17-WO1-R1..R5)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Before any
push"). No push. **Never use `git stash`.** Budget about 150k context. Commit named paths only, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n` (another engineer runs on wp/X11).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x17`, branch `wp/X17`, head **ec3569d7**, with the
previous engineer's work **uncommitted** in the tree (`git status`): kinds in `schemas/units.json`,
`units/__init__.py`, `schemas/quantity.schema.json`; vocab-v2 in `methods/vocabulary.py`; edits to
`tests/f4/test_compose.py`, `tests/f4/test_vocabulary.py`; four rows in `records/rights-register.json`; new
`benchmarks/x17/x17-transport-v1.json`, `tests/x17/` (27 pass), `docs/X17_DECISIONS.md` (X17-WO1-1..5). Read
`docs/X17_DECISIONS.md` first, then `docs/briefs/LINE07-X17-WO1.md` (the original work order) and
`docs/derivations/X17-registration.md` §1 (decisions 2-4), §9 (Q1, Q4), §10 (E2, E3), §13. Do not discard that work.

## The STOP and what the previous engineer measured

- `VERSION` = vocab-v2 is written into the five built-in `methods.json` descriptors: `registry_builtin.py --check`
  fails (5 pointers), `tests/test_f1_builtin_identity.py` 3 failures (registry 84ab0c02... -> 88a980fc...);
  `methods/vocabulary.py` is in `COMPILER_MODULES`, so every v2 `model_version` moves. F0 unaffected.
- The rights rows break `tests/test_f3_lock_rights.py::test_d11_the_register_holds_one_seed_row_per_legacy_source_and_r880`
  (10 pinned, now 14).
- Surface suites: 63 failed + 42 errors (`test_m07a_surface_chain`, `test_t07_w5e_application_results`,
  `test_t08_w2_surface_digest`: served digest de241b22... -> 7c5cdcb6...; it still moves with `VERSION` reverted, so
  the new kinds or items move it). The 42 errors are all in `test_t07_v17_c3_harness`, not diagnosed.

## Rulings (orchestrator)

- **R1** Accept X17-WO1-1 (bounds), -2 (`benchmarks/x17/` path), -3 (`tests/x17/__init__.py`).
- **R2 (rights, X17-WO1-4)** Accept the four rows on the F3 ruling round 1 reading (published numerical constants
  quoted with their citations); set `decided_by` to "orchestrator ruling LINE07-X17-WO1-R2 (F3 ruling round 1 reading);
  design-lane rights check at the X17 reviewer pass". The D11 test is **extended, not relaxed**: the legacy seed rows
  and r880 stay asserted as they are; add an assertion naming the four X17 rows (ids, `permitted`) and the total.
- **R3 (identity, X17-WO1-5)** Registration Q4 foresees it ("a moved pin is registered (E3)"). Re-pin under the
  pre-1.0 policy, form of commit 1928bbf9 (`git show 1928bbf9`): first prove against ec3569d7, in a detached worktree
  you remove afterwards, that x, state values (hex), check values, reasons, outcomes and (id, result) are bitwise equal
  for F5 cold, c1, c2 (direct route) and PERF `fresh` (F1 cold, F1 replay, F4 cold, F5D cold), and FB-04 x and r0;
  then re-take the registry SHA (regenerate `tests/fixtures/registry/builtin-sha256.txt` and the descriptors with
  `scripts/registry_builtin.py`), `COMPILER_SHA256_PIN` and the certificate pins in one commit naming each old -> new
  digest with cause "X17-WO1 vocab-v2, <file>". **STOP** if any numeric field, reason or outcome differs.
- **R4 (served digest)** Registration decision 4 and E2 register X17's served-surface move by a `without_x17` chain
  link "as X04 did" (find X04's link and the chain in `tests/*_schema_support.py` and `test_m07a_surface_chain`).
  Move that link forward into this WO: `without_x17` removes the four kinds and the three vocab items and must restore
  the pre-X17 digest exactly; WO4 will extend it with the input property. Register the new served digest with cause.
  First find out what in the served surface reads the kinds (state it in a DECISION).
- **R5** Diagnose the 42 errors in `tests/test_t07_v17_c3_harness.py`: run it at ec3569d7 (clean detached worktree)
  and on the tree. Pre-existing on ec3569d7: record it (DECISION) and leave it. Caused by this work: fix the cause, or
  STOP if the fix would change numerics or a frozen interface.
- **Q1** stays open as a fact (the table was not readable): the registered values stand; record it as not established
  in a DECISION (the close-out manifest lists it). Do not search for it.

## Acceptance (judged on this alone)

The original X17-WO1 acceptance: tokens validate; every m01/l01 component record SHA unchanged (show the check);
`tests/x17` pass; F0 (`python scripts/corpus_identity.py --check`) PASS; `scripts/registry_builtin.py --check`
clean; `tests/test_f1_builtin_identity.py` and `tests/test_f3_lock_rights.py` pass; the LINE07 surface suites
(`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) pass, or the v17_c3 harness
errors shown pre-existing on ec3569d7; `tests/f4` 0 failures; ruff and mypy on touched files. Plus: the R3 proof
(bitwise, listed by case) and the moved digests old -> new with causes; `without_x17` restores the pre-X17 served
digest exactly. Code health: `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main
--head HEAD` summary line before the last commit; a rise needs a logged DECISION. DECISION X17-WO1-<n> entries
continue the numbering. Report the head SHA, counts and moved digests.
