# LINE07-PERF-6c: close PERF-6 (judges with the F1:replay re-measure, card, manifest) (sonnet-implementer)

Build lane, `sonnet-implementer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` ("Evidence
manifest and the harvest", "Runs"). Base briefs `docs/briefs/LINE07-PERF-6.md` (steps 3 to 6) and
`docs/briefs/LINE07-PERF-6b.md` bind except where this file says otherwise. Worktree `.claude/worktrees/perf`, branch
`wp/PERF`, head 600a4d34. Read `docs/PERF_DECISIONS.md` sections "PERF-6b" and "PERF-6b ruled" first (`grep -n`).
Never run a bare `git stash`. Do not push. Budget about 100k context. Report 200-300 words.

## Facts

- PERF-6b (b799ca41) did the count run, the card generator `benchmarks/perf/card.py` and the gate P1 items 1, 3, 5,
  6, 7 (all PASS); it stopped at step 3 on F1:replay only (bundle digest None on replays 2-5, a harness defect).
- Fixed at 600a4d34 (PERF-6b-a). Re-measure done by the orchestrator: `evidence/PERF/600a4d34284789291dcef847ce65515e916ffb53/timing-run4-f1replay`,
  `SUMMARY PERF-P0 sha=600a4d342847 protocol=284cd816aaa5 sampled=1/1 skipped=- noisy=0 partition=OK upper=OK
  setup_upper=0/2 identity=OK wall=30`; F1:replay n 5, one x (c57f362647…), one certificate (61e46128a2…), one bundle
  digest (ea1ace6540…) on every replay; load 2.46 before, 1.43 after (samples load-flagged and admitted as the protocol
  says).
- timing-run3 (d0f64eac) stays the timing run for every other row. `src/` is identical at d0f64eac and 600a4d34
  (check with `git diff --stat d0f64eac 600a4d34 -- src`).

## Task

1. Step 3's two strict judges again with timing-run4's F1:replay superseding timing-run3's (by the judge's own
   arguments if it takes several sample files; if it cannot supersede a row, judge timing-run4's F1:replay alone
   against count-run3's and P0's F1:replay and say so). Allowed tokens as in PERF-6 step 3.
2. Teach `card.py` the supersession (a named override of F1:replay by timing-run4, as P0's timing-run2 superseded
   rows) and regenerate `card.md`; the notes name the supersession and the host load.
3. Gate P1 item 2 with the judge lines; items 1, 3, 5, 6, 7 cite PERF-6b's numbers.
4. Step 6: the P1 manifest `status: tested` (actual commands, the gate lines) with the harvest step in the same commit,
   then `tests/test_t08_w2_support_envelope.py tests/test_m07a_harvest.py`.

## Acceptance

Both strict judges pass with only the allowed tokens; `card.md` regenerated with the supersession; gate P1 items 1-7
each PASS with a number; manifest `tested` with the harvest in the same commit; the harvest tests green. Stop (report,
do not choose) on any other token, digest move or test failure.
