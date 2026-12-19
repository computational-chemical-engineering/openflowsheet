# LINE07-W3-MM5: merge main (PrISMa) into wp/W3 with identity proof, and the two missing catalogue entries

Build lane, `opus-engineer` (phase logic, material model, compiler digest, PERF identity). **Do not spawn sub-agents
yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first). Worktree
`/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3`, branch `wp/W3`, head **d97e79da** (merge base with main:
19626c66). Merge `main` at **9d4c09d8** (wp/PRISMA merged at 624743ba since the base; after it only docs/log commits).
No push. **Never use `git stash`.** Commit named paths only (a merge commit, every resolved path staged by name),
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Log choices as `DECISION W3-MM5-n` under `## W3-MM5` in
`docs/W3_DECISIONS.md`. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`,
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; at most 3 parallel pytest processes; runs over a few
minutes through `.claude/skills/line07/run.sh` (a withdrawn job: `jobrun --cancel NAME REASON`, never `kill`). Budget
**150k context, strictly**: at 130k commit what is complete, write where you stopped under `## W3-MM5`, end. Do not read
solve traces, whole source files or whole logs (`grep -n`, `sed -n` ranges only).

**Part A: the merge.** `git merge-tree` reports 9 conflicted files: docs/decision-register.md,
**src/openflowsheet/material/model.py**, **src/openflowsheet/methods/native.py**,
**src/openflowsheet/phase/multiphase.py**, src/openflowsheet/registry/builtin/tables.sha256,
tests/f6/test_structure_v2.py, tests/fixtures/registry/builtin-sha256.txt, the two message fixtures under
tests/fixtures/schemas/application_results/message_entry/, tests/test_perf2_reconstruct.py. Since 19626c66: model.py
main +65/-8 (PrISMa: `_chained`, `_held_terms`, adsorbed face, `@_typed`), W3 +264/-25 (βP state point W3-WO3a, the two
typed refusals W3-WO6, W3 rulings §20); native.py main +121/-12 (PrISMa isotherm route), W3 +4/-3; multiphase.py main
+94/-30 (PrISMa: adsorbed slot in PH, public `carries`), W3 +249/-80 (claimed βP edges, rulings §12/§13.1/§16/§20,
W3-WO6b singular step). Precedents: `docs/LINE07_DECISIONS.md` "PRISMA-mergemain2 PASS" and "W3-mergemain" (grep
them; PrISMa's adsorbed path wraps the FLUID-only branches and never fires on them). Resolve so each side's behaviour
is kept exactly: read both diffs against 19626c66, take both, log every hunk where the two touch the same function as a
DECISION with the reason. If the sides cannot both hold (one changes a branch the other depends on, a different value or
order on a shared path), STOP and report the hunk: a design-lane question.

**Never hand-merge a generated or pinned value.** Text (register): union, main first, no duplicate R-numbers (grep;
W3 holds R-1117..R-1123, PrISMa R-1111..R-1116). Derived: catalogue sha256 in the two message fixtures from
`CATALOGUE.sha256()`; `docs-site/messages/*.md` regenerated if the catalogue moved; registry via
`scripts/registry_builtin.py --write` (tables.sha256, builtin-sha256.txt; `tests/test_f1_builtin_identity.py`);
coverage and support matrices re-emitted if they move (`coverage_matrix --check`). **HARVEST_SIZE**: base and W3
(136, 1371, 193), main (137, 1380, 194), so expected **(137, 1380, 194)**; explain any difference before pinning.

**Identity.** W3's `COMPILER_SHA256_PIN` 4c026e7a and main's 1a46d3ae (PRISMA-CI-2/3) both hash files edited on both
sides. Compute the merged compiler digest, then the PERF count pilot (`benchmarks.perf.run --mode count --pilot`,
thread pins 1, method of `docs/PRISMA_DECISIONS.md` "PRISMA-WO2 identity") against **main 9d4c09d8**: every x, value,
check, reason, outcome and Newton counter equal; only wall times, `structural_sha256` and `model_version` digests may
differ (`boundary_calls.store`, PRISMA-MM-F1, is reported, not a STOP). Re-pin once in `tests/test_perf2_reconstruct.py`
with the cause, both parents' chains kept (`PRISMA_MM2_MOVED`, `MERGE_W3_X09_MOVED`, `W3_*`), folded so each key
resolves to the merged value. A differing x, value, check, reason or outcome is a STOP. **The VCM case must be
unchanged**: `tests/w3/test_seider_vcm.py` passes with the in-process run VERIFIED, 1 attempt, 2 iterations, (a)
15/15, A13 0 rows (as at 1d2e380c; quote the solve wall).

**Part B: FINDING W3-WO7-F1** (after the merge commit, its own commit).
`tests/test_f1_operations.py::test_e_f1_10_every_registry_code_has_a_complete_entry_that_g2_finds` fails on wp/W3:
`msg_catalogue.scan_misses` finds `claimed_incipient` (`phase/flash.py` around :424-:452) and `claimed_rows` (:405) with
no catalogue entry. Add both entries in the form of their nearest neighbours (which file under
`src/openflowsheet/messages/catalogue/` they belong in follows from how flash.py raises them and from those
neighbours; meaning from the docstring at flash.py :381-384 and W3 rulings §20.2/§20.3 in
`docs/derivations/W3-seider-vcm-registration.md`); then re-derive every catalogue digest and generated page as in part
A. Wording only: no code change in `phase/`.

**Acceptance (judged on this alone):** merge commit with no conflict markers; **`tests/prisma` all pass with main
9d4c09d8's count** and **`tests/x09` with main's count** (run both on main's tree first: main checkout,
`PYTHONPATH=src:.:scripts`); `tests/w3` and `tests/f6` 0 failures (at d97e79da with f1 identity/legacy/registry_core:
1072 passed 2 xfailed; quote the new count and explain the delta); `tests/f5` 0 failures (689/1 skipped/13 xfailed at
d97e79da); **the whole `tests/test_f1_operations.py`** passes; surface suites (`tests/test_t07_*.py
tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`; serial, not xdist); `tests/test_m07a_harvest.py
tests/test_doc_pages.py tests/test_m02_schemas.py tests/test_perf2_reconstruct.py tests/test_f1_*.py tests/x11
tests/test_msg_*.py tests/test_sl19_slice_e2e.py tests/test_x04*.py`; `python scripts/corpus_identity.py --check` PASS;
`scripts/registry_builtin.py --check`, `coverage_matrix --check`, `doc_pages.py --check`, `msg_catalogue` check clean;
whole-tree `ruff check .` and `ruff format --check .` (DECISION LINE07-PUSH-LINT-1); mypy as CI runs it, 0 errors;
codehealth `/home/eajfpeters/Code/OpenFlowsheet/.venv-codehealth/bin/codehealth diff --base main --head HEAD` (code-health
rule: no touched file's debt rises from the merge resolution itself without a DECISION naming it; report model.py,
multiphase.py, native.py).

**Report (200-300 words):** merge SHA and part B's commit; the three code resolutions, hunk by hunk (one line each);
other conflicts; compiler digest old -> new with the pilot's field counts; MOVED values; HARVEST_SIZE; test counts
(prisma and x09 vs main's, w3+f6, f5, f1_operations, surface); VCM run numbers; F0; codehealth line; DECISIONs; anything
left for the Sonnet close-out (manifest at the head, ledger re-run).
