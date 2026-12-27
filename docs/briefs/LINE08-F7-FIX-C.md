# LINE08-F7-FIX-C: the findings of F7-REVIEW-B on the run in time

Build lane, `opus-engineer`. New worktree `.claude/worktrees/f7fixc`, branch `wp/F7-FIXC` from `wp/F7` (at or after 0a7d58cd8). Do not spawn sub-agents, do not push. **Budget: 110k tokens planned, 170k hard stop** (then commit what is complete, write where you stopped, end). Rules: `docs/LINE08_RULES.md` and, through it, `docs/LINE07_RULES.md`.

**The authority** is `docs/reviews/LINE08-F7-review-B.md`, read whole: each finding has its input, its cause and its fix. Its probe scripts are in `~/.cache/line07/f7revb.WWOy/` (copy, do not change). One commit per item, each with the reviewer's case as its test, which must fail before the fix. In this order:
1. **B1** (must-fix): `state.write_inputs(state.t)` first in `_written`; y(2) = 2.21 with the second event present.
2. **4(b)** (must-fix; it closes F7-FIX-B-5): the review's text, "at the end of a held solve, and of a specified start, each column that a specification fixes at exactly 0 now is +0.0, then `zeros_passed`". `zero.py`: 8 of 8 feeds run.
3. **B5**: `beyond` first whenever it is set.
4. **B3**: the index guard after each `_held_solve`; the notice `dae_index_near_singular` in the `GroupRecord` and the result; a deficient block ends `dae_index_unsupported` at that event. Give its cost in time on the drum.
5. **B4**: a firing counts for the slide guard only if the accepted time since the last one is also below 10 tau_ev or `slide_steps` times the smallest length. The on/off cycle runs at h = 5 s; a real slide (the drum of F7-WO6b's test) still ends typed.
6. **B2**: an outlet that asks for inward flow is judged against 1e-6 of its own largest accepted flow in the run, with a floor of 1e-12 of the column's scale. All of the review's s = 1 to 1e-8 end `outlet_flow_reversal(drum, vapor)` near 15.8 s. If rounding at a stopped outlet passes that floor in any existing test, stop this item, keep the present rule and log the number.
7. **B8**: `sources` of an `amount` balance judged against 0 in the run, for a unit that declares no reaction or transfer; the limit is the closure's. The schema's text says that `closure` is an identity.
8. **B6**: the same call as in `regroup.py:290`.
9. Tests without code: `constants_sha256` per segment of a constant trajectory with one `model_version` and one compile; the drained vessel without its volume watch ends `time_step_refused(below_bound)` at 100 s; the note at `_misindexed` (4(a)). The exit table of F7-WO9 follows: E-F7-5's label clause goes with A-5. Integer states stay as they are: the orchestrator asks the user.
10. The three faults of question 5 that were not run (`all.sh`): say which are noticed; a fault that no test notices gets a test.
B7 needs nothing.

**Unchanged, and proved:** runs of `tests/f7` that no item touches keep their bits (the comparison of F7-FIX-B; say how many and name those that move, by item). F0 untouched. A moved pin is re-taken by its generator in its own commit with the cause.
**Acceptance:** `tests/f7` whole, `tests/test_f7_*.py`, the message and schema tests you touch, ruff, mypy, `codehealth diff` without an unexplained rise, `python scripts/corpus_identity.py --check` PASS. No wide run and no prepush: the orchestrator does them. Run independent test files side by side, at most 4 processes, OPENBLAS, OMP and MKL threads 1, `PYTHONPATH=src`, `.venv/bin` of the root checkout first on PATH.
DECISION, FINDING and MEASURED lines in `docs/F7_DECISIONS.md`, part F7-FIX-C. Register, if needed: R-1351, R-1352. Commits prefixed `F7-FIX-C`, named paths, trailers `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`, `Claude-Session: https://claude.ai/code/session_015Acof1CdXtu1XwtjMLQPyz`. No em dashes.
**Report (at most 250 words):** per item done or not, with its number; runs that moved; B3's cost; the three faults; not verified.
