# LINE07-F6GAP-FIX: B10 fix round, the manifest, B8 in full (opus-engineer)

Standing rules: `docs/LINE07_RULES.md` (read "Evidence manifest and the harvest", the code-health rule, the pre-push
lint rule). Outcome brief: `docs/briefs/CAP-PILOT-2.md` section 7 item 5 and the B8 row (line ~67). Do not spawn
sub-agents yourself. Do not push. No em dashes.

## Task

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/f6gap`, wp/F6GAP head 18596dd0 (clean). The B10 review
`docs/reviews/F6GAP-review.md` (18596dd0) approves with no must-fix and three should-fix items (its lines 53-68); the
orchestrator accepts all three for this round. In order:

1. **Should-fix 1 (docs):** in `docs/F6GAP_DECISIONS.md`, append (never edit old text) a line to the F6GAP-B9 record:
   the `material/model.py` rise (`_evaluate_two_phase` 2.0 -> 7.0, `_two_phase_outputs` 0 -> 3.0) goes to a named CH
   backlog item (the review's suggestion: a `_TwoPhase` field for the empty-family amounts, done at the next planned
   `COMPILER_SHA256_PIN` move); and name paydown (1)'s backlog id. Find the backlog file and its id format with
   `grep -rn "backlog" docs/LINE07_RULES.md docs/CH07_DECISIONS.md`; add both items there if they are absent.
2. **Should-fix 2 (test only):** `tests/f5/test_f6gap_gap1.py:185` (G1.3). Add one direct `solve_fixed_set` call with
   `active` reversed (LIQUID, VAPOR), asserting amounts and rows by family equal the canonical order's. It must fail if
   the split were positional `(beta n, n - beta n)`: show that once by a temporary local edit, revert it, and state it
   in the report.
3. **Should-fix 3 (docstring only):** `src/openflowsheet/verify/phase_check_saturated.py:67`, `_saturation_pair`: say
   that evaluating the family is the character check (rulings A4 section 12.4); no `vapour_like`/`liquid_like` read
   exists. `verify/` is outside `COMPILER_MODULES`: confirm no pin moves.
4. **Manifest:** `evidence/F6GAP/<commit>/manifest.json`, `status: tested`, at the commit carrying items 1-3. Precedent:
   `evidence/F6WO6/bc83ec7a.../manifest.json` and its commit 172adbce (harvest rows, `HARVEST_SIZE`,
   `docs/support-matrix.md`). Record B1-B9 with their numbers from `docs/CAP2_ACCEPTANCE.md` ("Re-measure at
   e23a708b"), B10 (review 18596dd0, approve, 0 must-fix), B11/B12 pending (CI not yet run). Never `reviewed`.
   Harvest rows in the same commit, per the RULES section.
5. **B8 in full at the final head:** (1) gensweep, every nonzero row matched against main 907ca69d's output in the
   same environment; (2) every moved pin and its consuming tests; (3) whole-tree `ruff check .`, `ruff format --check .`;
   (4) mypy; (5) the touched suites incl. `tests/f5/test_f6gap_gap1.py`, `tests/test_m07a_harvest.py`,
   `tests/test_t08_w2_support_envelope.py`, `tests/test_evidence_manifests.py`; (6) no backslashes in generated files;
   (7) the manifest validates. Plus F0 (`scripts/corpus_identity.py --check`) PASS M1-M9 unchanged. One job via
   `.claude/skills/line07/run.sh` (`LINE07_CORES` = workers, `run_in_background`, wait on the job end, never
   `pgrep`), log in `~/.cache/line07/`. Append the B8 result to `docs/CAP2_ACCEPTANCE.md` as "After the fix round at
   <SHA>".

A changed number in B1-B7a, or any pin move from items 1-3, is a STOP: record with numbers, end. Named paths only;
`.venv-testmap` for `-n 8`; thread pins 1 for replay/PERF. Context cap about 120k.

## Report (200-300 words)

Final SHA, each item's commit, the G1.3 positional-edit demonstration, manifest path, B8 (1)-(7) and F0 results,
DECISIONs, any STOP.
