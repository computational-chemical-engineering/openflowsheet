# LINE07-SL-21b: continue SL-21 after ruling SL-21-R1 (F5, F6, F8 manifests and the forward merges)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). The parent brief `docs/briefs/LINE07-SL-21.md` holds every instruction not changed here (environment,
trailers, manifest keys and content, limitations lines, review field); read it. No push, no LLM session or billed
call. **Never use `git stash`.** Budget about 80k context. Report 200 to 300 words.

## Facts established (do not redo)

- F4 is done: manifest committed on wp/F4 as f7b94617. Every manifest commit also edits the tail of
  `benchmarks/t08/support_envelope.yaml`, regenerates `docs/support-matrix.md` (`scripts/t08_support_matrix.py
  --emit`) and bumps `HARVEST_SIZE` in `tests/test_m07a_harvest.py`, as F4's f7b94617 and the F8 precedent d618cc1d
  did. Tooling the previous agent wrote: `mk.py` (manifest, harvest rows with `check_id` for non-pass checks,
  HARVEST_SIZE bump from a JSON spec) and its F4 input `f4.json`/`f4.py`, in
  `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/398505f3-eaa9-4013-a317-51141be7b505/scratchpad`; run with
  the venv python. Read `git show f7b94617 --stat` for the pattern.
- Test runs already made at the current heads; use these counts, do not rerun them: F5 bc6bbfc5 `tests/f5` 74
  passed, F0 9/9 (`~/.cache/line07/sl21-f5.log`, `sl21-f5-f0-detail.log`). F6 ab11af66 `tests/f6` 183 passed, F0 9/9
  (`sl21-f6.log`, `sl21-f6-f0-detail.log`). F8 eca9f965 (`sl21-f8.log`): test_v03_semantic_roles 32, tests/f6 183,
  test_f8_* 341, test_f1_* 295, test_t07_* 2350 passed 28 skipped, test_t08_* 557 passed 24 skipped,
  test_m07a_surface_chain 49, test_t05b_literal 13, test_v03_* 191, test_st_* 102 passed 3 skipped,
  test_sl19_slice_e2e 10, test_x06_* 95 passed 1 deselected, test_s05* 380 passed 1 skipped, slice_e2e SUMMARY PASS
  8/8, F0 9/9, ruff and format clean, mypy clean 426 files, msg_catalogue PASS 479.
- Ruling SL-21-R1 (`docs/LINE07_DECISIONS.md`): the F4->F5 merge may carry cf1adbfb (F4-WO2-6a, already an ancestor
  of wp/F6 and wp/F8). The parent brief's "only manifest commits and cc827962" is replaced by the checks below.

## Task, in this order (worktrees under `.claude/worktrees/`)

1. f5: `git merge --no-ff wp/F4 -m "F5: merge wp/F4 (SL-21 manifests)"`. Check `git log --oneline bc6bbfc5..HEAD^2`
   is exactly cf1adbfb, cc827962, f7b94617. Rerun `tests/f5` at the merge (log `sl21b-f5-merge.log`): 0 failed.
   Then write and commit F5's manifest (`commit`: bc6bbfc5; add one `limitations` line: "wp/F4 merged after the
   tested commit (SL-21-R1); tests/f5 rerun at the merge: <count> passed"), with the yaml/matrix/HARVEST_SIZE edits.
2. f6: `git merge --no-ff wp/F5 -m "F6: merge wp/F5 (SL-21 manifests)"`. The merge must bring no file outside
   `evidence/`, `benchmarks/t08/support_envelope.yaml`, `docs/support-matrix.md`, `tests/test_m07a_harvest.py`, and
   cc827962's docs files (check with `git diff --stat ab11af66 HEAD`). Then F6's manifest (`commit`: ab11af66),
   committed.
3. f8: `git merge --no-ff wp/F6 -m "F8: merge wp/F6 (SL-21 manifests)"`, same file check against eca9f965. Then F8's
   manifest (`commit`: eca9f965), committed.
A conflict or any file outside those sets: stop and report; do not resolve it by choosing.

## Acceptance (judged on this alone)

At wp/F8's head: `tests/test_evidence_manifests.py tests/test_m07a_harvest.py tests/test_t08_w2_support_envelope.py`
0 failed; F0 (`scripts/corpus_identity.py --check`) PASS 9/9; `scripts/slice_e2e.py` SUMMARY PASS 8/8 (through
`.claude/skills/line07/run.sh`). Four manifests present on wp/F8, none with an angle-bracket value, none `reviewed`.
The four trees clean. Report the merge commits, manifest commits and the logs.
