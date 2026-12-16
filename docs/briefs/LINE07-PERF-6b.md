# LINE07-PERF-6b: finish PERF-6 (steps 2-6) at d0f64eac (sonnet-implementer)

Do `docs/briefs/LINE07-PERF-6.md` **steps 2 to 6** (read the whole brief once; it binds except where this file says
otherwise). Step 1 (the timing run) is done by the orchestrator. **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md`. Report 200-300 words.

## Changes to the brief

- **Head: wp/PERF d0f64eac** (not 65c67bcd). d0f64eac differs from 65c67bcd only in `benchmarks/perf/run.py`'s warm
  load-rerun (fresh project copy), its test and `docs/PERF_DECISIONS.md` (section "PERF-6: warm load-rerun on a fresh
  project", DECISION PERF-6-a). No P1 source moved. Run the count run at d0f64eac, out
  `evidence/PERF/d0f64eace9d7160bfb344379b51be60c82167e7e/count-run1`, through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh perf-p1-count ...` in the background; wait for
  its one notice.
- **Protocol digest 284cd816aaa5** (the brief's cd3391579666 is stale: the logged PERF-2e/2f amendments moved it).
- **The timing run is `evidence/PERF/d0f64eace9d7160bfb344379b51be60c82167e7e/timing-run3`**:
  `SUMMARY PERF-P0 sha=d0f64eace9d7 protocol=284cd816aaa5 sampled=14/16 skipped=S2:fixture_absent(E-F6-15) noisy=1
  partition=OK upper=OK setup_upper=0/64 identity=OK wall=14638`. Load average 2.76 (1-min) at the start (01:48 CET),
  1.41 at the end (05:55 CET); other sessions loaded the host (the card notes say so; the noisy samples are admitted
  as the protocol says). Use it wherever the brief says "the new timing-run1". The earlier runs
  `evidence/PERF/65c67bcd.../timing-run1` (load-flagged) and `timing-run2` (harness defect) are records, not inputs.
- **Card generator**: a draft is at `~/.cache/line07/perf6-card.py`; copy it to `benchmarks/perf/card.py`, fix it as
  needed, commit it. Numbers come from it, never typed.
- Scratch: `/tmp/claude-1000/-home-eajfpeters-Code-OpenFlowsheet/12d87324-fb3c-4a10-ad44-8481dc312f8f/scratchpad/perf6/`.
- Another agent (RR1) works in `.claude/worktrees/rr` at the same time. Do not touch it. Count mode is not timed, so
  its load does not matter to you.

## Acceptance

As the brief's, with d0f64eac, 284cd816aaa5 and timing-run3 put in: count-run1 complete, `PASS identity-baseline`;
step 3's two strict judges as stated; `card.md` generated with every §6 table; gate P1 items each with a number;
manifest `tested` with the harvest in the same commit; the harvest tests green. Stops as in the brief.
