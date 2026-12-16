# LINE07-RR-close: merge main into wp/RR and close the RR package (manifest `tested`, harvest)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read it first; it binds you; note the "Evidence manifest
and the harvest" and "Fast lane" rules). No push. **Never use `git stash`.** Budget about 100k context. Commit named
paths only, trailers `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and
`Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200 to 300 words.
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/rr`, branch `wp/RR`, head f7952f53 (clean). wp/RR was
built on wp/PERF 65c67bcd; wp/PERF is now merged into `main` (the orchestrator launches you only after that merge).
Package log `docs/RR_DECISIONS.md` (append-only). Review `docs/reviews/RR-review.md` (1 must-fix, 4 should-fix; fixed in
21ce0d38, 03deadb1, f7952f53). Judged history on main: `grep -n 'RR' /home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_DECISIONS.md`
(the "RR-fix judged" and "RR1 judged" entries; never read it whole). Work-package id `RR` per ADR 0059 D3
(`docs/adr/0059-evidence-work-package-ids.md`). Manifest precedent (keys and shape): the PERF manifest on main
(`ls evidence/PERF/`), schema test `tests/test_evidence_manifests.py`.

## Task

1. **Merge main** into wp/RR (`git merge main`, merge commit). Conflicts expected only in evidence, harvest and
   support-matrix files (`benchmarks/t08/support_envelope.yaml`, `docs/support-matrix.md`, `tests/test_m07a_harvest.py`,
   `tests/test_evidence_manifests.py`, `schemas/evidence-manifest.schema.json`, ADR 0059). Resolve by keeping both
   sides' rows/entries and re-emitting generated files with their generators. **A conflict in `src/` or in a numeric
   pin is a STOP: abort the merge (`git merge --abort`) and report.**
2. **Manifest.** `evidence/RR/<FULLSHA>/manifest.json` at the merge head, keys as the precedent, `work_package: "RR"`,
   `status: "tested"` (never `reviewed`), `checks` from the RR1 and RR-fix proofs (F5 capped RR calls 903 -> 0; census
   2 swallowed refusals -> 0; flash records bitwise in 274 of 274 tests; F5 Python and native 2420 RR calls bitwise;
   F0 PASS), `review`: the RR-review findings and the fix commits. Commands: only the ones you actually run plus the
   cited proof commits.
3. **Harvest** in the same commit as the manifest (rule in LINE07_RULES): rows in `support_envelope.yaml`,
   `HARVEST_SIZE` with its comment, `docs/support-matrix.md` re-emitted.
4. Run: `tests/test_evidence_manifests.py tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py
   tests/f5/test_rr_stop.py tests/f5/test_rachford_rice.py tests/test_f1_builtin_identity.py`,
   `scripts/registry_builtin.py --check`, `scripts/corpus_identity.py --check` (F0), `scripts/doc_pages.py --check`.

## Acceptance (judged on this alone)

Merge commit with no `src/` conflict; manifest `tested` with the harvest in the same commit; every command in item 4
passes (state counts); F0 PASS. Report the merge head, the commits, the counts, and any STOP.
