# LINE07-PERF-M: make wp/PERF's merge head green before CI (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` ("Evidence manifest
and the harvest", "Before any push", the pre-1.0 policy bullets). Worktree `.claude/worktrees/perf`, branch `wp/PERF`,
head **efaa2a48** (the merge of main into wp/PERF; DECISION LINE07-PERF-mergemain). Budget **about 100k context**;
read by `grep -n`/`sed -n`; never a log whole. Never run a bare `git stash`. Do not push. Report 200-300 words.

## Facts (orchestrator's local check at efaa2a48, log `~/.cache/line07/perf-merge-check.log`)

`registry_builtin.py --check` rc 0; F0 PASS (M1 50/50 ... M9 42/42); 3562 passed, 47 skipped, **7 failed**:

- `tests/test_evidence_manifests.py::test_manifest_has_no_angle_bracket_placeholders` on
  `evidence/PERF/30f20a135f5e/manifest.json` (11 matches: `<scratch>`, `<t>`, ...) and
  `evidence/PERF/600a4d34284789291dcef847ce65515e916ffb53/manifest.json` (8: `<count-run1 samples>`,
  `<count-run3 samples>`, ...). The same test exists unchanged on wp/PERF 1701d8f0: these are pre-existing, not merge
  damage.
- `test_manifest_path_matches_contents` on `evidence/PERF/{30f20a135f5e,3e5620f198fc,938e29e0b9d8}/manifest.json`:
  the directory is a 12-hex prefix, the manifest records the full commit; the test wants them equal. Pre-existing too.
- `tests/test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes` (:350, expected
  61e46128a25e... got 7a977fd3fcc9...) and `::test_a_new_sample_set_meets_the_presence_rules` (:395, judge now reports
  `differing=F1:cold,F1:replay,F5D:cold`). These are new with the merge: main's VR package (V-1 to V-3, merged into
  main 9df14399) changed the verifier and certificate content.

## Task

1. **Placeholders:** replace each angle-bracket shorthand in those manifests' `commands[].cmd` with the actual paths
   or values that were used (from the package's decisions log and the evidence directories); never invent a command
   that was not run. If an actual value cannot be recovered, rewrite the field as prose without angle brackets and say
   so in a `limitations` entry.
2. **Paths:** `git mv` the three 12-hex manifest directories to the full commit (the samples alongside go with them),
   and update every reference that a test, a generator or `benchmarks/t08/support_envelope.yaml` reads
   (`grep -rn` for the three prefixes; `tests/test_perf5b_identity_baseline.py` uses count-run3 as its baseline). Do
   not edit historical docs, briefs or decision logs. Regenerate `docs/support-matrix.md`
   (`scripts/t08_support_matrix.py --emit`, then `--check`); HARVEST_SIZE must stay (128, 1332, 191) unless a test
   measures otherwise (say why).
3. **The certificate move:** show that it is VR's and nothing else's. Compute the same F1 (and F5D) certificate digest
   on `main` (a detached scratch worktree at main's head, removed after) and on efaa2a48: equal means the move is VR's
   verifier change, and the PERF pins are re-taken from the merged tree in one commit with a DECISION naming VR's
   commits (ADR 0080 D4.7: the hand-written report in `docs/PERF_DECISIONS.md`; `x` must still be equal everywhere).
   Not equal is a **STOP**: report the two digests and do not re-pin.

## Acceptance (judged on this alone)

The 7 tests pass; `tests/test_evidence_manifests.py tests/test_m07a_harvest.py tests/test_t08_w2_support_envelope.py
tests/test_perf*.py` green; `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py --check` pass; F0
PASS; item 3's two digests reported, with main's equal to the merged tree's.
