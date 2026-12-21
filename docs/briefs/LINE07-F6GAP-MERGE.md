# LINE07-F6GAP-MERGE: final `git merge main` into wp/F6GAP and the re-measure (opus-engineer)

Standing rules: `docs/LINE07_RULES.md`. Outcome brief: `docs/briefs/CAP-PILOT-2.md` (section 3 line ~40: "After the
final `git merge main` (CH07 landed), every affected row is re-measured on the actual candidate and any conflict
resolution is reviewed as part of the diff"). Do not spawn sub-agents yourself. Do not push.

## Task

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, wp/F6GAP head 9175f733 (clean; B1-B9 judged
MET at candidate 08851961 by the orchestrator, LINE07_DECISIONS 2026-12-21). Merge `main` (includes CH07 merge
7754d2e3) into wp/F6GAP. A trial merge by the orchestrator conflicted in three files, aborted:
- `docs/adr/0059-evidence-work-package-ids.md`: both sides added "## Amendment 9" (F6GAP's of 2026-12-20 for `F6WO6`
  recorded and `F6GAP`; CH07's of 2026-12-21 for `CH07`). Keep both; F6GAP's (earlier date) stays 9, CH07's becomes
  Amendment 10; fix every reference to "ADR 0059 Am9" that means CH07's (grep both sides: docs, schema description,
  tests, CH07 manifest text only if it is not frozen evidence; frozen manifest text is never edited, log the stale
  reference instead).
- `schemas/evidence-manifest.schema.json`: work_package pattern ends `...|F6WO6|F6GAP)$` vs `...|F6WO6|CH07)$`;
  resolve to `...|F6WO6|F6GAP|CH07)$` (or the order the test and any schema-id pin require; find the pin with grep
  for the schema's id/sha, e.g. 23c4b14a, and move it only as the merge forces, logged as a DECISION).
- `tests/test_evidence_manifests.py`: keep both `F6GAP_ALTERNATIVE` and `CH07_ALTERNATIVE`, in the schema's order.
Then the new candidate (the merge commit) is re-measured: every B row that the merge can affect, at least B1, B2 (the
GAP-1/GAP-2 tests), B3-B6 (`f6_equivalence.py --write`, `f6_parity.py --write`/`--check`, `--summary`; step 1 7 of 9,
step 2 3 of 4 and record hash 65fedc99 expected unchanged), B7a F0 PASS M1-M9, B8 (1)-(6) in full (gensweep vs main,
the touched suites, ruff/format/mypy, harvest tests `tests/test_m07a_harvest.py` and
`tests/test_t08_w2_support_envelope.py`), B9 `codehealth diff --base ba10a9ae --head <merge>` (CH07 moved
phase_check.py and multiphase.py: report the line, each rise against the accepted F6GAP-B9 reasons). Update
`docs/CAP2_ACCEPTANCE.md` with a "Re-measure at <merge SHA>" section (deltas from 08851961, never folded in) and the
checkpoint. A changed number in B1-B7a is a STOP (record with numbers, end).

Rules: the f6gap worktree only; named paths; no push; `.venv-testmap` for `-n 8`; thread pins 1 for replay/PERF;
long jobs via `.claude/skills/line07/run.sh` (LINE07_CORES = workers, run_in_background, wait on the job end);
whole-tree ruff before the last commit; code-health rule. Context cap about 120k: checkpoint and end by then. No em
dashes.

## Report (200-300 words)

Merge SHA, each conflict's resolution, each re-measured row with its number vs 08851961, DECISIONs, any STOP.
