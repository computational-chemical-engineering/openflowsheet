# LINE07-X10G-WO2: coverage CI tests and C15 (X10G registration §13 row 2)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Commit named paths only, trailers `Co-Authored-By: Claude Opus 5.5
<noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ` (the session's
model line as given). Report 150 to 250 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a
file, read the summary; run each long suite in the foreground of one command with a timeout.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g`, branch `wp/X10G`, head **eb33711e** (X10G-WO1:
classifier, table v3, limitations file; judged PASS, `--check` exit 0, classes 50/3/13/44/22).

## Task (spec: `docs/derivations/X10G-registration.md` §6 C13-C15 at :226-228, mutation controls M1-M6 at :232-238)

Write the tests in `tests/f6/test_coverage_ci.py` (the file exists; extend it, keep its existing tests):
1. **C13:** pin the base class counts 50/3/13/44/22 (from the table / `--check` summary).
2. **C14:** the 50 rows of `docs/derivations/scripts/x10g_reference.json` with `class: built`, `projected: false` are
   `built` in the committed table, all 50 by triple.
3. **C15:** `std.pump` with `work_model: incompressible` on `composed.wilson-ig-v2` is refused with code
   `construct_unavailable` and `params.construct == "property:v:composed.wilson-ig-v2"`; a VERIFIED or untyped outcome
   fails the test. Find how existing tests pose a single std unit on a method (grep `tests/f6` for `std.pump`).
4. **M1-M6:** each mutation makes the check fail, naming the row or entry, as §6 states. The WO1 engineer's working
   scripts are at `~/.cache/line07/x10g_mutations.py` (M1-M3) and `~/.cache/line07/x10g_m6.py` (M6: `Registry.build`
   rejects `selectable: true` on `wilson-ig-v1` with `extension_invalid`, so M6 swaps that one descriptor on a
   registry view after the build). Turn them into tests with monkeypatch / tmp copies, never editing committed tables.
   M4 (`max_components` deleted from `composed.iapws95-v1`, C10) and M5 (§6 :235-236) may need X10G-WO3's step 0b /
   `min_components` mechanics, which are not built yet: if a mutation cannot be expressed on this head, do not invent
   the mechanics; write it as `pytest.mark.xfail(strict=True, reason="X10G-WO3: <what is missing>")` and say so in the
   report.

## Acceptance (judged on this alone)

`pytest tests/f6/test_coverage_ci.py` passes (C13, C14, C15 and every runnable M by name; any strict xfail named with
its reason); `tests/f6` 0 new failures against eb33711e (588 passed, 1 xfailed there); `python scripts/coverage_matrix.py
--check` exit 0; F0 `python scripts/corpus_identity.py --check` PASS; the LINE07 surface suites; ruff clean on the test
file. DECISION X10G-WO2-<n> entries in `docs/X10G_DECISIONS.md`. Report the head SHA and the counts.
