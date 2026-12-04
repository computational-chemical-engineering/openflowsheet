# LINE07 SM-R1: ruling on the v17-c3 campaign records vs the literal guards and E-X06-7 (specifier)

Rules: `docs/LINE07_RULES.md` (read it; the "Stops" bullet applies). Do not spawn sub-agents yourself.
Repository: `/home/eajfpeters/Code/OpenFlowsheet`, branch `main` (local, unpushed). Read-only except the one
ruling file below; do not commit, do not edit tests.

## The question (one paragraph)

The SM milestone merged wp/F4, F5, F6, F8 and V17C3 into local main (card `ofs-line07-sm-merge`, signed). wp/V17C3's
head d8bf1962 commits the v17-c3 campaign records unedited (`benchmarks/t07/v17/runs/v17-c3/`, 35 entries, under
`runs/v17-c3.SHA256SUMS`; campaign of 2026-11-30 on the 0.6 surface). CI last judged wp/V17C3 before the records
(run 46319683375 at c007f635). With the records, the full local gate at main f9a5dfff fails 5 tests (log
`~/.cache/line07/sm/gate-f9a5dfff.log`; `GATE FAIL f9a5dfff: 5 failed, 22902 passed`). Each test can be made to pass
only by changing what it checks. LINE07_RULES lists "a test that can only pass by relaxing a check" as a stop, so the
design lane rules: for each test, is a change a legitimate restatement of the check's scope (which exact change), or a
relaxation (then what instead: e.g. the records do not belong where they are, or another remedy)?

## The five failures (facts measured at f9a5dfff)

1. `tests/test_t05b_literal.py::test_b06_no_registered_policy_names_v2` (:196-244): the `carrying` scan over
   `tests/fixtures` and `benchmarks` `*.json|*.yaml` for the v2 literal; exempt only F0's archived outputs
   (`tests/f0_support.py:42 is_archived_output`, pinned `N_ARCHIVED_OUTPUTS`). 30 extra items, first
   `benchmarks/t07/v17/runs/v17-c3/V17-T08-1/store-export.json`.
2. `tests/test_t06_f4_literals.py::test_wo1_no_committed_document_names_the_new_policy_value` (:112-124): same
   pattern, 30 extra items, same first path.
3. `tests/test_t06_w18_literal.py::test_w18_no_committed_fixture_names_the_new_value` (:62-73): same, 30 items.
4. `tests/test_x06_change_set_golden.py::test_every_recorded_request_normalizes_as_before` and
5. `::test_branch_head_and_an_absent_branch_give_the_same_bytes`: the golden
   `tests/fixtures/x06/change_set_golden.json` (written at aa5822ac, the commit before X06; module docstring :1-14;
   `docs/X06_DECISIONS.md` WO2-1 at :59) covers every `commit_change`/`preview_change` input in every committed
   `benchmarks/**/transcript.jsonl`. The c3 transcripts add 67 requests (first source
   `benchmarks/t07/v17/runs/v17-c3/V17-T01-1/transcript.jsonl:73`, a `phase_capability` edit); test 5 KeyErrors on it.

The v17-c1/c2 records (runs/v17-c1, v17-c2) trip none of these (0.5 surface; no such literals).

## Also to rule: the orchestrator's own change f9a5dfff

`tests/test_t07_v17_c3_harness.py::test_a_dry_run_writes_the_33_registered_prompts` asserted
`not (harness.RUNS_ROOT / C3).exists()` ("the real campaign is not blocked"); red once the records landed. f9a5dfff
replaced it by `assert not dry_run.resolve().is_relative_to(harness.RUNS_ROOT.resolve())` (V17C3_DECISIONS :92:
"--dry-run writes under <work>/dry-run/v17-c3/, never under the committed runs/"). Restatement or relaxation?

## Already considered (not ruled)

- Exempt `benchmarks/t07/v17/runs/v17-c3/` from the three literal scans, pinned by path set and count (30) or by
  membership in `runs/v17-c3.SHA256SUMS`, like F0's archived outputs.
- E-X06-7: either restrict the golden's sources to the records committed at aa5822ac (c3 postdates X06), or extend
  the golden by running aa5822ac's normalizer on the c3 requests in a worktree at aa5822ac (only if they validate
  there), or keep the full set and register the c3 rows from the current code (self-generated, not "as before").

## Output

Write `docs/reviews/SM-R1-v17c3-records-ruling.md`: per test (1-5 and f9a5dfff) one ruling (restatement with the exact
assertion change, or relaxation with the remedy), the reason in two to four sentences, and the acceptance check the
build lane runs. Then a report of at most 250 words. If a ruling needs the user (e.g. the records must move), say so.
