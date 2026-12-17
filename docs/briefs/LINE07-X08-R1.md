# LINE07-X08-R1 (W2): form triggers on the labelled connection's own port; riders by reading-point dormancy (ruling 1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R1` where you
stopped, end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to
300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

Ruling 1 of the X08 design batch is adopted with the checker's amendments A1-A4 (DECISION LINE07-X08-R1-adopt):
ESCALATION F6-W4b3c-Q1's singular warm start is a coverage gap (sheet §4.10 triggers the mixer, heater and machine
forms on the inlet; ĥ_O loses rank when the outlet's own flow is zero). The work order is the note's, as amended.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 650e8ed5, the X08-R3 result; `git
log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`.
No other agent runs. Edits: `std/{machines,heater,mixer}.py` (trigger only), `units_v2/reactivation.py`,
`scripts/zero_flow_coverage.py`, the registry fixture and digests the trigger moves, tests. Read only: `verify/`,
`phase/`, `material/`, `methods/`, `models/`, `application/`, the ADRs and the sheet (the orchestrator applies their
texts).

## What is binding (read these lines only)

- `docs/derivations/F6-X08-batch-rulings.md` (on main) §1, lines 14-107: the ruling, X08-R1 steps 0-4 (55-72) and
  acceptance (73-80), edits 7-1 to 7-3 and S-1, S-2 (83-106).
- `docs/derivations/F6-X08-ruling1-check.md` (on main): amendments A1-A3 (82-95) **replace** the note's text where
  they apply: step 0 also runs the hand-built cases; the heater's X-form (T) mode names `htr_energy`; check 1′ and
  "labelled iff dormant" apply only to connections whose producer declares a form on a one-connection port (a
  `copy_inlet` outlet and an `h_mass` feed keep their own regular row). A4 is a note, A5 is not this order's.
- The W4b3b ruling in `docs/F6_DECISIONS.md` on wp/X08 (`## F6-W4b3b ruling`, G3, G6).

## Facts established (the checker's measurements, falsifiers F1-F3 in the check file 59-81)

Scripts copied to `~/.cache/line07/r1-falsifier/` (`r1_falsifier.py a|b`, `r1_fb04_warm.py`, `r1_fb04_warm_spy.py`,
`r1_fb04_mirror.py`; logs `r1_mode_a.log`, `r1_mode_b.log`). At 77c724e8 + W5b-6c's generator: mode (a) today's
triggers: 156 judged, 34 failing = 19 rank failures (`mch_energy` turbine/compressor/both pumps; `htr_energy` duty
and T; `mix_energy` at [outlet], [I1,outlet], [I2,outlet]), all at "an inlet flowing, outlet dormant", plus 15
check-1′ failures at the mirror; feed, sink, valve, splitter, flash 0. Mode (b) outlet triggers: 0 failing. FB-04
warm 0 → 1: (a) `LINEAR_SOLVE_FAILED` iteration 0; (b) trigger only: CONVERGED in 2 attempts, final = cold, max rel
Δx 5.55e-17, label-input count 6, all `turbine#isen` on x[isen_s] (step 3 removes these). FB-04 1 → 0: both land
bitwise on the cold n = 0 root, (b) one more attempt.

## Task (one commit per step, `X08-R1: ...`)

Step A (DECISION LINE07-X08-R3-S8 in `docs/LINE07_DECISIONS.md` on main; mechanical, do it first): in
`scripts/slice_e2e.py` remove the `"dormant turbine inlet"` row from `S8_ROWS` (four rows remain, same order as
`tests/test_f8_v2_public.py::S8_PATHS`) and add to `check_s8` a completion check of `_dormant`'s variant: committed,
`solve` under `default` gives exactly one job, `job_status` `completed`, `solve_path` `v2_compiled`, no
`internal_error`; record it in the S-8 outcome as its own row. Update the S-8/§12.5.3 comments and docstrings that say
"five rows" (`scripts/slice_e2e.py`, `tests/test_sl19_slice_e2e.py`, where `assert len(ours) == 5` becomes 4).
Check: `pytest tests/test_sl19_slice_e2e.py tests/test_f8_v2_public.py` pass; `python scripts/slice_e2e.py` S-8 PASS
(or leave it to the battery, which must show slice 8/8). No other edit in this commit.

Step 0 (A1): rerun `r1_falsifier.py a` against the current head (copy it into `tests/f6/` or `scripts/` only if you
make it a committed check; say which); the failure set must equal the facts above. **A different set stops the
order** (record it, end). Then steps 1-4 of the note as amended (A2, A3 for check 1′). Then the acceptance runs.

## Acceptance (judged on these alone; the note's 73-80 as amended)

- C1 step 0's set equals the checker's (19 + 15, the units named; 0 elsewhere).
- C2 `zero_flow_coverage --check` PASS at **every** pattern x specification set (checks 1, 1′ scoped by A3, 2, 4;
  check 3 where the mole rows hold); the sheet table matches S-1; the probe units keep today's rules.
- C3 Q1.A9 (b) on FB-04's store: `LABEL_INPUTS.count == 0` in total and per site (screen, opening, reopen, residual,
  closure); final signature = cold, max |Δx|/max(1,|x|) ≤ 1e-9; attempts reported (2 expected); G6 (rider release
  disabled) gives count ≥ 1 naming `turbine#isen`; `test_c3_warm_root_same_as_cold` un-xfailed; C2 test rewritten to G3.
- C4 a before/after solve log over `tests/f5 tests/f6` (outcome, attempts, sha256 of x) with every move registered
  with its cause; Q1.A9 (a), (c) and `test_fb04_verified` bitwise; FB-04's warm case (W4b3's C4) re-run, outcome stated.
- C5 `compiler_sha256` and `registry_sha256` moves registered in the same commits; read-only diff empty; F0 PASS;
  surface suites pass.
- C0 step A: slice 8/8 in the battery; `test_sl19_slice_e2e.py` passes with four rows.
- C6 `ruff check .`, `ruff format --check .` clean; then once at the end: copy `~/.cache/line07/x08-r3.sh` to
  `~/.cache/line07/x08-r1.sh` (GATE tag `x08-r1`, diff base your start head, read-only list as above) and run it
  through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r1 <cmd>` in the background; wait for
  its notice; report the GATE line, pytest counts, slice SUMMARY, the matrix count. Start it with at least 40k context left.

## Report (200 to 300 words)

Commits; C1-C6 with numbers; DECISIONs and findings; tokens used. Next (not yours): X08-R2 (Q1.A9 (b) on a Δf h°
water record; (c)'s counted row retired).
