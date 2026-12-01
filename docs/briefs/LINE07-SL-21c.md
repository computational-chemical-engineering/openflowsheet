# LINE07-SL-21c: continue SL-21 after rulings SL-21-R1 and SL-21-R2

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first;
it binds you). This brief replaces `docs/briefs/LINE07-SL-21b.md` in the points below and keeps everything else in
it (read it, and its parent `docs/briefs/LINE07-SL-21.md`, for environment, trailers, manifest content, the facts and
counts already established, the tooling in the scratchpad). No push, no LLM session or billed call. **Never use
`git stash`.** Budget about 80k context. Report 200 to 300 words.

## What changed (ruling SL-21-R2, `docs/LINE07_DECISIONS.md`)

The merges conflict only in two derived files, `src/openflowsheet/registry/builtin/tables.sha256` and
`tests/fixtures/registry/builtin-sha256.txt`. Resolve them exactly as follows, never by picking a side by hand. Any
other conflicted file: `git merge --abort`, stop, report.

1. f5 (at bc6bbfc5): `git merge --no-ff wp/F4 -m "F5: merge wp/F4 (SL-21 manifests)"`. On the two digest conflicts:
   `git checkout --ours` both, then `python scripts/registry_builtin.py --write`, then `--check` (must print
   `clean`). Expected: `tables.sha256` has methods `96dbe86e...` and phase `c06d442b...`; registry_sha256
   `c1f31f2c...`. `git status` must show no other file changed by `--write`. Commit the merge. `git log --oneline
   bc6bbfc5..HEAD^2` is exactly cf1adbfb, cc827962, f7b94617. Then rerun `tests/f5` (log `sl21c-f5-merge.log`) and
   F0 (`scripts/corpus_identity.py --check`, log `sl21c-f5-f0.log`) at the merge: 0 failed, 9/9. Then F5's manifest
   (`commit` bc6bbfc5; limitations line "wp/F4 merged after the tested commit (SL-21-R1, R2); tests/f5 rerun at the
   merge: N passed; F0 9/9", N the real count), committed.
2. f6: `git merge --no-ff wp/F5 -m "F6: merge wp/F5 (SL-21 manifests)"`. On the two digest conflicts: `git checkout
   --ours` both (wp/F6's), `registry_builtin.py --check` clean, and `git diff ab11af66 -- src scripts tests/fixtures`
   must be empty. Commit the merge. `git diff --stat ab11af66 HEAD` may list only `evidence/`,
   `benchmarks/t08/support_envelope.yaml`, `docs/support-matrix.md`, `tests/test_m07a_harvest.py`, `docs/F4_DECISIONS.md`
   and other `docs/` files of cc827962. Then F6's manifest (`commit` ab11af66), committed.
3. f8: `git merge --no-ff wp/F6 -m "F8: merge wp/F6 (SL-21 manifests)"`, the same rule against eca9f965 (keep wp/F8's
   digests, `--check` clean, `git diff eca9f965 -- src scripts tests/fixtures` empty). Commit. Then F8's manifest
   (`commit` eca9f965), committed.

The shared tails (`support_envelope.yaml`, `docs/support-matrix.md`, `HARVEST_SIZE`) should merge cleanly in this
order; if they conflict, stop and report.

## Acceptance (judged on this alone)

At wp/F8's head: `tests/test_evidence_manifests.py tests/test_m07a_harvest.py tests/test_t08_w2_support_envelope.py`
0 failed; `scripts/registry_builtin.py --check` clean; F0 PASS 9/9; `scripts/slice_e2e.py` SUMMARY PASS 8/8 (through
`.claude/skills/line07/run.sh`). Four manifests present on wp/F8, none with an angle-bracket value, none `reviewed`.
f4, f5, f6, f8 clean. Report the merge commits, the manifest commits, the counts and their logs.
