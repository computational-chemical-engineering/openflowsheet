# LINE07-SL-21d: F8's slice manifest and SL-21's acceptance

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). Parent brief `docs/briefs/LINE07-SL-21.md` (environment, trailers, manifest keys, F8's limitations
lines, review field). No push, no LLM session or billed call. **Never use `git stash`.** Budget about 60k context.
Report 200 to 300 words.

## Position (`docs/LINE07_DECISIONS.md`, SL-21-R1 to R3)

wp/F8 is at de413f29 (worktree `.claude/worktrees/f8`, clean): the merge of wp/F6, which carries the F4, F5 and F6
manifests (`evidence/F{4,5,6}/<commit>/manifest.json`). Only F8's manifest is missing. F8's test runs at eca9f965 are
done; use these counts and do not rerun them (log `~/.cache/line07/sl21-f8.log`): test_v03_semantic_roles 32,
tests/f6 183, test_f8_* 341, test_f1_* 295, test_t07_* 2350 passed 28 skipped, test_t08_* 557 passed 24 skipped,
test_m07a_surface_chain 49, test_t05b_literal 13, test_v03_* 191, test_st_* 102 passed 3 skipped, test_sl19_slice_e2e
10, test_x06_* 95 passed 1 deselected, test_s05* 380 passed 1 skipped, slice_e2e SUMMARY PASS 8/8, F0 9/9, ruff and
format clean, mypy clean 426 files, msg_catalogue PASS 479. Facts for limitations: Amendment F8-1 is written and its
B1-B4 built (F8-1b, 55377758), not accepted by the user; F8 WO4 and WO6 slice parts are built at function level.

## Task

1. Write `evidence/F8/eca9f965.../manifest.json` (full 40-character sha of eca9f965; `commit` eca9f965), as the
   parent brief says, following the F6 manifest on this branch and the F8 precedent
   `evidence/F8/1867631335f9f13eb86ab24d1c9a460950c433a8/manifest.json`. Checks: ADR 0067 WO4 and WO6 exit ids met in
   the slice, plus the slice exit S-1 to S-8 (`docs/F8_DECISIONS.md` FR2). Limitations: each 0067 WO4/WO6 and
   Amendment F8-1 exit not built in the slice, one line each, plus the SL19-5 line from the parent brief. Every
   E-id of 0067 WO4, WO6 and Amendment F8-1 appears once in checks or limitations.
2. The same harvest edits as the other manifests: rows appended at the tail of `benchmarks/t08/support_envelope.yaml`,
   `scripts/t08_support_matrix.py --emit`, `HARVEST_SIZE` in `tests/test_m07a_harvest.py` set to the value the test
   measures (now (116, 1224, 172) before F8's), with one comment line like the F4/F5/F6 ones. Tooling: `mk.py`, `f6.py`
   in `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/398505f3-eaa9-4013-a317-51141be7b505/scratchpad`.
   Commit named paths, message "F8: evidence manifest at eca9f965 (status tested, slice scope), harvest rows,
   HARVEST_SIZE (SL-21)".

## Acceptance (judged on this alone)

At wp/F8's head: `tests/test_evidence_manifests.py tests/test_m07a_harvest.py tests/test_t08_w2_support_envelope.py`
0 failed; F0 (`scripts/corpus_identity.py --check`) PASS 9/9; `scripts/slice_e2e.py` SUMMARY PASS 8/8 through
`.claude/skills/line07/run.sh` (log `~/.cache/line07/sl21d-e2e.log`); no angle-bracket value and no `reviewed` in
any of the four manifests; f4, f5, f6, f8 clean.
