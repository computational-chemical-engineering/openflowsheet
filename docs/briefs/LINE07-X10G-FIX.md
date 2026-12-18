# LINE07-X10G-FIX: fix round after the X10G review (S1, S2, S3, N5)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules:
`/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md` (read "Pre-1.0 policy", "Code health", "Admission is
public", "Before any push"). No push. **Never use `git stash`.** Budget about 120k context. Commit named paths only,
trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and `Claude-Session:
https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 150 to 250 words. Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and `OMP_NUM_THREADS=1
MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Another engineer runs a 12-core job on wp/X09: keep your own
runs serial.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x10g`, branch `wp/X10G`, head **e594304b**. The
review: `docs/reviews/X10G-review.md` (S1 :41, S2 :50, S3 :56, N5 :91). Read those items first.

## Task (orchestrator's rulings in brackets)

1. **S1** `max_components` validated: a method payload's `max_components`, when present, must be an `int` (not
   `bool`) >= 1. [Validate at registration, where a descriptor's payload is checked
   (`registry/descriptor.py` or `discovery.py`), with the refusal that path already uses for an invalid payload; no
   new catalogue code. **STOP** if no such typed path exists and a new code would be needed.] Tests: `"1"`, `0`,
   `True` and `1.0` each refused at registration with that code; `1` and absent accepted; `admit` unchanged for valid
   payloads.
2. **S2** the ordering test must be able to fail: use a pair where both step 0a and step 0b would refuse (a method
   with `liquid_excludes` and `max_components: 1`, a test double if no built-in has both) and assert 0a's code wins.
   Show it fails with 0a and 0b swapped (then restore).
3. **S3** [docstring correction; classes unchanged]: `scripts/coverage_matrix.py:50-51` states what C8 checks
   (`built_as` names a counterpart row, not that the counterpart is built).
4. **N5** the `ZeroDivisionError` at `scripts/coverage_matrix.py:877` is caught and reported as a C11 failure on that
   row, with a test.
5. **Re-pin** (ruling X10G-WO3-S1-R2 again): step 1 edits a `COMPILER_MODULES` file, so `compiler_sha256` and what
   carries it move. First prove against e594304b, in a detached worktree you remove afterwards, that x, state values
   (hex), check values, reasons, outcomes and (id, result) are bitwise equal for F5 cold, c1, c2 (direct route) and
   PERF `fresh` (F1 cold, F1 replay, F4 cold, F5D cold), and FB-04 x and r0; then re-take in one commit naming each
   old -> new digest with cause "X10G-FIX S1, <file>". Form: commit 1928bbf9 (`git show 1928bbf9`). **STOP** if any
   numeric field, reason or outcome differs, or a digest moves for another cause.
6. DECISION X10G-FIX-<n> entries in `docs/X10G_DECISIONS.md`; the manifest is not rewritten (the orchestrator
   refreshes it at the merge if needed).

## Acceptance (judged on this alone)

The new tests pass and S2's test is shown to fail when the steps are swapped; `coverage_matrix.py --check` clean,
50/3/13/44/22, table bytes unchanged (no admitted-triple change); `tests/f6`, `tests/test_perf2_reconstruct.py`,
`tests/test_f8_v2_route.py`, `tests/test_f1_builtin_identity.py` 0 failures; `scripts/registry_builtin.py --check`
clean; F0 PASS; the LINE07 surface suites; ruff and mypy on touched files; codehealth diff line (no rise beyond 12.0
without a logged reason). Report the head SHA, counts and the moved digests.
