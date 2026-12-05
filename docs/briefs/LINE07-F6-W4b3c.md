# LINE07-F6-W4b3c (W2): the reactivation hook in the attempt loop (ruling R1 to R3, step 4); Q1.A9 (b) end to end

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context** (W2 agents ran 146-265k): at the cap commit what is complete, write in
`docs/F6_DECISIONS.md` where you stopped, end. Items are ordered by priority; drop from the end, never from the
acceptance runs. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function
(`grep -n '^def \|^    def '` gives the map). Do not read whole test files; read the one test you copy.

F6-W4b3b (wp/X08 4046e6bc, 4f47bc35) built D8's re-seed (`units_v2/reactivation.py`, four kinds, the counter
`material.model.LABEL_INPUTS`, `V2Problem.reactivate`, `std.turbine.reseed`) on the **start vector only**, and
stopped at escalation Q1: a stream that starts to flow at a restart opening inside the contract is never re-seeded.
The architect's ruling (ef16d364) puts the re-seed in the attempt loop. **This order builds the ruling's work orders
W1 and W2** (contract call sites, R2 screen, R3 forms at a restart, step 4; `V2Problem.reopen`) and proves them on
Q1.A9 (b), FB-04's warm start from a dormant root. Not yours (next order, W4b3d): Q1.A9 (a) and (c) (C1, C3 of the
W4b3b brief), C4's restart refusal, the T_seed fallback (finding F6-W4b3b-F2), E-F6-9 on `std.*` (C5).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head ef16d364, not pushed).
Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs.
Edits: `src/openflowsheet/phase/contract.py` (**only** what the ruling names: R1 call sites, R2, R3, step 4, the
protocol and module docstrings), `application/v2_compiled_run.py` (`V2Problem.reopen`), `units_v2/reactivation.py`,
`material/model.py` (only if `_Opening.point`'s flag needs it), tests under `tests/f6/` and `tests/f5/`, and the
registration of moved attempt counts in existing F6 form tests (ruling, open item 3). `verify/`, the v1 orchestrator
and every registered policy file are read only.

## What is binding (read these lines only)

- **The ruling: `docs/F6_DECISIONS.md` section `## F6-W4b3b ruling (reactivation at restart openings)` (1128-1225),
  in full.** It overrides the W4b3b brief where they differ.
- `docs/F6_DECISIONS.md` section `## F6-W4b3b` (1077-1125): what is built, the numbers, finding F3.
- ADR 0065 D8 (`docs/adr/0065-F6-unit-model-framework.md` 258-270); Q1.R6 and Q1.A9
  (`docs/roadmap/foundation-rulings.md` 52-58, 189-194).
- `docs/LINE07_DECISIONS.md`, last entry: DECISION LINE07-W4b3b-F3 (Q1.A9 (b)'s 1.3e7 J/kg floor is judged on an
  ELEMENTAL-ref-v1 store, `tests/f6/probe_units.material()`; FB-04's ideal-gas store is a second case without the floor).

## Code anchors

`phase/contract.py`: protocol 220-262, `select_restart` 201, `_open` 626, `_open_routing` 649, `_open_forms` 668,
`_reopen` 681, `solve` 694, the screen (grep `def screen`). `units_v2/reactivation.py` (`grep -n '^def '`).
`application/v2_compiled_run.py`: `V2Problem.reactivate`, `labelled`, `mark_labelled`, `open_forms` (grep). The
W4b3b tests: `tests/f6/test_reactivation.py` (C2 and C4 strict xfail naming Q1).

## Facts

- At 18ef493d: battery 4653 passed, 28 skipped, 1 deselected, 3 strict xfailed, 0 failed; slice 8/8; F0 PASS. At
  4f47bc35 (not battery-run): touched suites 116 passed, 2 xfailed; catalogue digest ec03a625 (re-pinned).
- W4b3b measured on FB-04 (300 K, 101 325 Pa, turbine to 75 kPa): the warm opening seeds S1 `feed_spec` only, ĥ =
  −2 435 326.640 292 369 8 J/kg; S2 not seeded; mutation (label kept) counter 6, `LINEAR_SOLVE_FAILED`.
- The ruling's lemma derived (not run) that the screen reads S2's label at a trial where a form flips (R2).

## Task (one commit each, `F6-W4b3c: ...`; DECISIONs F6-W4b3c-n in `docs/F6_DECISIONS.md`)

1. Ruling W1: `contract.py` R1 call sites (`_open` after points and forms, before routing; `_reopen` steps 1 to 5,
   returning `(signature, x)`, `solve` taking that `x`), R2, R3, step 4, docstrings. Called only when the problem has
   `zero_flow_form` coordinates.
2. Ruling W2: `V2Problem.reopen(x, present)` on the released criterion, per-seed unmarking, no `model.open` inside the
   contract, P1 checked over every `std.*` unit by a structural test (ruling open item 1's default for the turbine's
   `isen_s`).
3. Q1.A9 (b) end to end: un-xfail the C2 test; the ELEMENTAL-ref-v1 case and the FB-04 case.

## Acceptance (judged on these alone; G-numbers are the ruling's)

- C1 (G1 on (b)): `LABEL_INPUTS.count == 0` on Q1.A9 (b) in both stores, broken down by call site (screen, opening,
  reopen, residual, closure); report the breakdown.
- C2 (G3): on the ELEMENTAL-ref-v1 store, S1 bitwise its causal evaluation and |ĥ_S1| > 1.3e7 J/kg (report ĥ); S2 at
  its restart opening bitwise the turbine `reseed` value at that x (report both); on FB-04's store the same without
  the floor. Report the attempt count and each attempt's decision.
- C3 (G5 on (b)): the root `same_root` as a cold start.
- C4 (G6): hook disabled (mutation): count >= 1, naming its point. The Q1.A9 mutation control (label kept) re-measured
  after R2 on the ELEMENTAL store: "refused out of domain" met, or recorded as a miss with the code and that half kept
  strict-xfail for the specifier (ruling open item 4). Never relax it.
- C5 (G7): `x` returned unchanged (`is`) on a cold start and on every form-less problem; `tests/f5/` and
  `tests/f6/test_fb04_verified.py` bitwise; `git diff ef16d364 -- src/openflowsheet/verify/` empty; existing F6 form
  tests whose attempt counts move under R2 are registered (old and new count in one DECISION).
- C6: `ruff check .` and `ruff format --check .` clean (run them **before** the battery); then once, at the end, the
  battery through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w4b3c <cmd>` (read its usage
  line; copy `~/.cache/line07/x08-w4b3a.sh` to `x08-w4b3c.sh`): `tests/f4 tests/f5 tests/f6 tests/test_f1_*.py
  tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites (`tests/test_t07_*.py
  tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`) pass (the 3 strict xfails stay; W4b3b's C4 xfail may
  stay, naming W4b3d); `python scripts/slice_e2e.py` SUMMARY PASS 8/8; `scripts/registry_builtin.py`,
  `coverage_matrix.py`, `records_legacy_index.py --check`, the message catalogue's check and `scripts/doc_pages.py
  --check` clean; F0 `scripts/corpus_identity.py --check` PASS.

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6 battery counts; DECISIONs and findings; tokens used. Next work order (not
yours): F6-W4b3d (Q1.A9 (a), (c), C4's restart refusal, the T_seed fallback F6-W4b3b-F2, E-F6-9 on `std.*`).
