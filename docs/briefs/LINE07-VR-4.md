# LINE07-VR-4: the review's fix round on wp/VR, then main merged in and the manifest (opus-engineer)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Budget about 120k context: read by `sed -n` range and `grep -n`. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/vr`, branch `wp/VR` (head 962fdfa3). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts:tests OPENBLAS_NUM_THREADS=1
MKL_NUM_THREADS=1 OMP_NUM_THREADS=1`. Commit named paths only, prefix `VR-4:`, trailers
`Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. DECISIONs in a new section `## VR-4` of
`docs/VR_DECISIONS.md`. Do not push. Long runs through `.claude/skills/line07/run.sh <name> <command>`, one at a time
(PERF-1 measures in `.claude/worktrees/perf`; do not touch it).

## Task

Review `docs/reviews/VR-review.md` (on main; read it by `grep -n` and ranges):

1. **Finding 1 (fix before merge, test only).** `verify/specification_check.py:172`: the two dormancy rules (a
   verifier swap of the row; a dormant `#xp` point) are tested only together (SC-17 has both true); deleting either
   alone leaves every test green (the reviewer's mutants: 62 passed, 1 xfailed each). Add one pure-function assertion
   per branch (each true alone, the other false), and certify the C2 dormant mixer case at route level if it can be
   built without new product code. Prove each new test catches its mutant: delete each rule in a scratch copy and show
   the new test fails (record the two runs in the decisions section; restore the file).
2. **Later items, do now if each is one small commit with no identity effect:** deep-copy `specifications` at
   `application/v2_compiled_run.py:1392`; fix the test helper writing a derived `version: "1"` that the schema
   rejects. Leave the double dormancy computation (`v2_certificate.py:512`, `:830`) and the route-level derived test
   (waits for W3-WO13) as recorded follow-ups in the decisions section.
2b. **The SC-4 discriminator (codex VR-RES-1, verified by codex):** add one assertion that tells `Fraction(t)` from
   `D(t)` (DECISION VR-3-1): temperature in K, t = 1.1, absolute 0, relative 1e-9, scale omitted; expected tolerance
   `float.hex` `0x1.2e5d9e5c45271p-30` (`Fraction(t)`), against `0x1.2e5d9e5c45270p-30` under `D(t)`. Add the number
   to `scripts/vr_reference.py` so `--check` regenerates it.
3. **Merge `main` into `wp/VR`** (merge commit; main carries X08's harvest fix c422d2c7 and the LINE07 records). Resolve
   conflicts per hunk (`git merge-file`), never by a whole-file checkout (LINE07-X08-merged lesson). Then
   `tests/test_t08_w2_support_envelope.py` and `tests/test_m07a_harvest.py` must pass.
4. **Manifest** `evidence/VR/<head-sha>/manifest.json`, status `implemented` (the orchestrator sets `tested` after CI),
   listing the commands actually run and their results; `tests/test_evidence_manifests.py` passes.

## Acceptance

- The two new tests pass and each fails on its mutant (both runs recorded).
- After the merge: VR-1/VR-2/VR-3 test files, `tests/test_f8_v2_route.py`, the surface suites
  (`tests/test_t07_*.py`, `tests/test_t08_w2_*.py`, `tests/test_m07a_surface_chain.py`) with **no** failure;
  `scripts/coverage_matrix.py --check` (50 VERIFIED, bytes unchanged); `scripts/corpus_identity.py --check` PASS;
  `scripts/vr_reference.py --check` PASS; `tests/test_f1_builtin_identity.py` and `scripts/registry_builtin.py
  --check`; ruff, format, mypy clean on touched files.

Stops (report, do not choose): any digest or pin moves; F0 moves; a coverage row changes; a merge conflict in
`verify/` or `run/` that is not mechanical.

## Report (200-300 words)

Commits; the two mutant runs; the merge commit and conflicts; gate results; the manifest path.
