# LINE07-POLE0-CI1: make wp/E0 green in CI (F0 --diff tests off the reference platform, two local failures)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `/home/eajfpeters/Code/OpenFlowsheet/docs/LINE07_RULES.md`
(read it first). No push. **Never use `git stash`.** Budget about 150k context; at the cap commit what is complete,
write where you stopped in `docs/POL_DECISIONS.md`, and end. Commit named paths only, trailers `Co-Authored-By: Claude
Opus 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`. Report 200
to 300 words. Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts` and
`OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`; no `-n`. Long runs: log to a file, read the summary;
run each long suite in the foreground of one command with a timeout.

## Where and what happened

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/e0`, branch `wp/E0`, head **5bcb0a60** (POL merged
into E0 at bedf273d; DECISION LINE07-POLE0-one-branch). This is the first CI run that contains POL's `F0 --diff`
(ADR 0080 D4.5). CI run 49955846580 (push of 5bcb0a60): legs `check (ubuntu-24.04-arm)` and `default-install`
(ubuntu-latest, x86) both fail with the same 9 tests; the other check legs were still running at writing. Logs,
ANSI-stripped: `~/.cache/line07/pole0-job-153978689435.log` (arm) and `~/.cache/line07/pole0-job-153978689472.log`
(default-install); `grep -n "^.\{29\}E  \|FAILED"`.

Failing in CI, **passing on this workstation (ref-x86-64)**:
- `tests/test_f0_diff.py`: `test_no_fault_passes` (RE-PIN instead of PASS: M6 drift ratios about 1e-8 to 3e-8, e.g.
  `x/U-FLASH.Q` heat_rate), `test_a_flow_moved_to_a_ratio_of_0_01_is_a_re_pin`, `..._ratio_of_100_is_investigated`,
  `test_a_value_that_differs_between_the_two_runs_is_a_stop` (`ValueError: too many values to unpack (expected 1)`:
  more than one moved row), `test_one_flipped_check_result_is_a_stop` (`['M4','M5','M6'] == ['M5']`),
  `test_a_hash_moved_with_no_file_edited_is_a_stop` (`[('M4','k05/.../c1/feed.py')] == [('M9','src/.../c1/feed.py')]`).
- `tests/test_f0_diff_amendment1.py::test_a_sign_only_change_is_a_stop` (same ValueError).

Hypothesis (orchestrator, not proved): these tests run the seeded corpus and compare with values registered on the
reference platform; M4 and M6's run trails are judged on the reference platform only (`scripts/corpus_identity.py`
`REFERENCE_PLATFORM`, `reference_class()` at :1112; ci.yml X07a comment around :243), so off the reference platform
unseeded rows already move and every "exactly this one row moved" assertion breaks.

Failing **locally too** at 5bcb0a60 (`tests/test_f0_diff*.py tests/test_perf2_reconstruct.py
tests/test_x07a_git_show_separator.py`: 2 failed, 75 passed, 8 skipped):
- `tests/test_x07a_git_show_separator.py::test_git_show_of_a_rev_path_ends_with_a_separator`:
  `scripts/f0_anchors.py:426` runs `git show <rev>:<path>` without a final `--` (POL code; the X07a rule).
- `tests/test_perf2_reconstruct.py::test_without_perf2_reproduces_the_prior_registry_pin_and_p0_snapshot` (:227):
  `restored["registry_sha256"]` is `34a8c7cb...` where `PRIOR_REGISTRY_PIN` `1b705c14...` is expected. Likely cause:
  DECISION E0-3 (`docs/PERF_DECISIONS.md:1177`) edited `records/importers/legacy.py` (the legacy-yaml source's
  implementation module), which moves the built-in `registry_sha256` 7887fe75 -> 84ab0c02; the reconstruction already
  leaves STAB1's trial set out for the same kind of reason (test :222-224). Confirm the cause before fixing.

## Task

1. `scripts/f0_anchors.py:426`: add the `--` separator; the x07a test passes.
2. `test_perf2_reconstruct`: find why the restored registry is 34a8c7cb. If it is E0-3's `legacy.py` change, extend
   the reconstruction (or the test's exclusion set, whichever is the established pattern at :222-228) so PERF-2's
   own change is still what is isolated, and the three asserted pins (PRIOR, head, WITH_STAB1) all hold or are
   re-derived with the cause written next to them. Do not loosen the assertion. If the cause is something else,
   STOP and report.
3. `F0 --diff` tests off the reference platform: confirm the hypothesis from the CI logs and the code (which rows move
   unseeded on arm/x86 CI). If confirmed, the tests that measure the seeded corpus against reference-registered values
   run only where `corpus_identity.reference_class() == REFERENCE_PLATFORM` (skip elsewhere with a reason citing ADR
   0080 D4.5 and the X07a reference-only rule); tests that do not need a reference measurement keep running
   everywhere. Prefer a skip in the tests over a change to `f0_diff.judge`; if you find `judge` itself mis-classifies
   off-reference rows in a way the `--diff` tool would hit on a real CI run, STOP and report it (design lane).
   Check `.github/workflows/ci.yml`: does any CI step run `corpus_identity.py --diff`? If so, say what it would do
   off the reference platform.
4. Log DECISION POLE0-CI1-<n> entries in `docs/POL_DECISIONS.md` (what, why, alternative, reversible by).

## Acceptance (judged on this alone)

At the new head: `tests/test_f0_diff.py tests/test_f0_diff_amendment1.py tests/test_perf2_reconstruct.py
tests/test_x07a_git_show_separator.py` all pass locally; the same files with `reference_class` forced to a
non-reference value (monkeypatch or env, show the command) give 0 failures (the skips listed by name);
`python scripts/corpus_identity.py --check` PASS; `tests/test_f1_builtin_identity.py` and
`tests/test_e_f3_11*.py` no worse than at 5bcb0a60; ruff and mypy on touched files clean. Report the head SHA and
the counts.
