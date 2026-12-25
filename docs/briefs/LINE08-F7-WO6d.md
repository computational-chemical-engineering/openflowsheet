# LINE08-F7-WO6d: five repairs of the step loop, as ruled in round 3

Build lane, `opus-engineer`. Worktree `.claude/worktrees/f7`, branch `wp/F7`. Rules: `docs/LINE08_RULES.md` sections on stops, git and runs. Do not spawn sub-agents, do not push. **Budget:** 200k tokens planned, 300k hard stop; at most 50k for reading before the first code. At the hard stop: commit what is complete, write where you stopped, end.

**Read.** `docs/design/F7-rulings-R3.md` sections 1, 3 to 6, 10 (row WO6d) and 12: it is the specification; `docs/F7_DECISIONS.md` parts F7-WO6c and F7-WO6b; `src/openflowsheet/dynamic/{inputs,regroup,corrector,search,stepper}.py`. The architect's trial code is in `~/.cache/line07/d08f7r3.UPSU` (sections 1, 5, 6) and `d08f7r3.UPSU.r4` (section 4): read it for orientation, write your own; it is not merged as it is.

**Work, in this order, one commit each** (section 5 before section 6: with 6 alone a run that passes today cycles):
1. Section 1, inputs near 0, and `GroupRecord.changes` without the set change of a point that is `opened_dormant`.
2. Section 5, no held solve for a group that holds only located appearances of phases. Mixed groups, breakpoints and declared events keep it.
3. Section 6, the halved iterate. **Ceiling of the orchestrator, on top of the ruling:** count the property evaluations of the two runs of `test_composed_events.py` before and after. With 8 halvings above 3 times today's: try 4. With 4 still above 3 times, or an event outside 1e-7 of the latent heat: leave this change out, write the band of 5.1e-6 with its numbers as a finding, and go on. An event 1e-4 s early is not worth a run that takes many times longer.
4. Section 4, the located reversal and one code for drift and jump.
5. R-1221 with the first distance alone (take the search out only if both flooding cases of WO6b pass and item 3 stayed in); the case drum, heater, sink that starts from no flow, as a test of what it does (a typed end is a result; an untyped error is a defect to repair); the counts of all events against 12 + ceil(log2(h / tau_loc)).

**Known, not a surprise.** The architect's trial of item 2 made `tests/f7/test_vessel_events.py` fail in four places; only the first was read (`attempts == 1`, now 0). Read all four: a changed count that follows from the ruling is updated with its reason, a changed instant, state or order is a finding, not a new expected value. Order 2 was never run with the trials: check the halving ratios of the existing order 1 and 2 tests after items 2 and 3.

**What must not move.** No steady result, document, digest, manifest or pin; no edit of `phase/contract.py`, `material/`, `compiled.py` or `registry/`. F7-WO7a runs beside you in another worktree on the registry and the schemas: do not touch those. The drum's reference values at 1800 s and the two instants of the step to 138 mol/s stay as registered.

**Acceptance.** The table of section 10, row WO6d, with item 3 as above. Each new test fails without its change (shown in a scratch copy). Then, after the last code commit, once, on a clean tree: the wide run of `docs/briefs/LINE08-F7-WO6b.md` under the tag `f7wo6d`, 0 failures, F0 PASS; `scripts/prepush.py --base 43116f197` (known: ledger rows, GC-19); ruff check, ruff format, mypy; `codehealth diff --base 43116f197 --head HEAD`: no rise, or the reason. New default tests under 3 minutes together on one core, longer ones with the slow marker.
**Runs.** `light.sh` for one core, `wide.sh` (3 cores) for the one wide run; own temporary folder; faults only in scratch copies; a process stopped only by its own id; no commits while tests run; read a background job's result file yourself. Threads at 1.

Register numbers R-1270 to R-1279; decisions and measurements in `docs/F7_DECISIONS.md`, part F7-WO6d. **Report (200 to 300 words):** per item the numbers, what you left out and why, open findings, what WO6e needs to know.
