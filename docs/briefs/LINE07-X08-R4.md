# LINE07-X08-R4 (W2): per-slot molar enthalpy channel; routed reads by slot (ruling 5, F6-W5b4b-F1)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-R4` where you
stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head aae728dd, the X08-R2
result; `git log -1` and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH
PYTHONPATH=src:.:scripts`. No other agent runs. Edits allowed in `src/openflowsheet/material/model.py`,
`src/openflowsheet/application/v2_compiled_run.py`, `src/openflowsheet/units_v2/reactivation.py`,
`src/openflowsheet/units_v2/compile.py` (only if a reader there needs it), and tests under `tests/f5/`, `tests/f6/`.
Any other `src/` edit is a STOP (report it). Do not edit ADRs or `docs/derivations/`. Scratch under
`~/.cache/line07/x08-r4-scratch/` (not `/tmp`).

## What is binding (read these lines only)

- `docs/derivations/F6-X08-batch-rulings.md` on main (`/home/eajfpeters/Code/OpenFlowsheet/docs/derivations/`)
  §5, lines 190-222. The text 7-5 is the orchestrator's.
- `docs/F6_DECISIONS.md` on wp/X08: DECISION F6-W4b2b-2 near line 912 (the `phase_amounts` channel, its steps),
  finding F6-W5b4b-F1 near line 1930, the matrix row near 2161 (`std.flash` pr: `KeyError: 'FLUID.2.n'`).

## Facts established

- `src/openflowsheet/material/model.py:244-258`: `PointEvaluation.amounts`, `roots`, `phase_amounts`,
  `phase_amount_rows` (`repr=False, compare=False`). `phase_amounts` is filled at three sites: line 681
  (`_evaluate_open`, composed π = 1 path), 759 (`_evaluate_two_phase`, C = 1), 809-862 (`_evaluate_face`). Add
  `phase_enthalpies` (per slot in signature order, molar h_p, J/mol, the quantity `<label>.h` carries) and
  `phase_enthalpy_rows` (dh_p/d(inputs), `phase_amount_rows`' layout) at the same three sites, from the same arrays
  the named outputs are built from.
- Readers by name to switch to slot index (ruling 5): `application/v2_compiled_run.py:727` (`V2Problem._routed`,
  the `fls_h` rows: `names.index(f"{phase}.n")`, `.h`), `:947` (`_flash_start`, fsum n h over slots), `:1029` (routed
  port flow fsum n h), `units_v2/reactivation.py:295` (`phase_outlet` seed). `reactivation.py:338` and
  `v2_compiled_run.py:715`, `:1025` already read `phase_amounts` by slot. `units_v2/compile.py:365` selects candidates
  by `f"{slot}.n" in symbols.outputs`: check whether a `single` chain needs it; change it only if the route requires,
  and log why either way.
- `tests/f6/test_v2_certificate_routing.py:491-503`: strict xfail `test_e_f6_10_e_through_the_route` (raises
  KeyError 'FLUID.2.n' in `_flash_start`); target of (iii). The hand-assembled sibling at :506 stays.
- `material/model.py` is in `COMPILER_MODULES`: `compiler_sha256` moves (accepted on this branch, LINE07-W5b6a-Q2
  (a)); register the move in its own commit with the cause. v1 never reads these fields, so F0 must not move.
- Amount rows at the E-F6-10 (e) PR state measured 1.76e-8 worst relative vs central differences (F6-W4b2b-2 steps
  1e-6 mol/s, 1e-3 K, 1 Pa).
- X08-R2 battery at aae728dd: 4903 passed, 9 xfailed, 0 failed; slice 8/8; matrix 19/50; F0 PASS.

## Rejected (do not reopen)

Per-slot output names (`FLUID.2.n`, `FLUID.2.h`): changes `PHASE_OUTPUTS` and the compiled interface, leaves two read
mechanisms (ruling 5's argument).

## Task (one commit per step, `X08-R4: ...`)

0. Before any edit: a before-log of every solve in `tests/f5 tests/f6` (x, outcome, iterations; hash or repr) to
   `~/.cache/line07/x08-r4-scratch/before.txt`, by whatever harness you choose (a pytest plugin or conftest hook in
   scratch, not committed). The after-log uses the same harness.
1. The channel: fields + fill at the three sites. Test (i): on every named-output path (iapws95 TP and PH two-phase,
   coolprop-heos, the sheet method at C = 3, cubic PR face), `phase_enthalpies[k]` and its row are bitwise
   `<label_k>.h` and its derivative row, for every slot whose label exists as an output.
2. Test (ii): at the E-F6-10 (e) PR two-liquid state (X08-pr-synthetic-v1, W/H/HO), `phase_enthalpy_rows` against
   central differences with the steps above: worst relative difference ≤ 1e-6 (quote it).
3. Switch the readers to slot index. Un-xfail `test_e_f6_10_e_through_the_route`: `std.flash` on the two-liquid PR
   drum through the route `VERIFIED`, or a named miss beyond the channel (then keep a strict xfail citing the new
   finding, not F6-W5b4b-F1).
4. `compiler_sha256` move registered (own commit); after-log vs before-log: every solve bitwise (diff empty).
5. Log `## X08-R4` in `docs/F6_DECISIONS.md`: numbers, DECISIONs, the matrix row's new status.

## Acceptance (judged on these alone)

- C1 (i) bitwise on all five named-output paths.
- C2 (ii) worst relative ≤ 1e-6, measured value quoted.
- C3 (iii) the route test un-xfailed and `VERIFIED`, or a named miss beyond the channel.
- C4 (iv) before/after solve logs over `tests/f5 tests/f6` identical; F0 PASS (`python scripts/corpus_identity.py
  --check`); `compiler_sha256` move registered with its cause; no other digest moves unless registered with cause;
  ruff check and format clean.
- C5 the battery once at the end: copy `~/.cache/line07/x08-r2.sh` to `~/.cache/line07/x08-r4.sh` (GATE tag
  `x08-r4`, diff base aae728dd, drop the read-only src check or restrict it to files outside the allowed list), run it
  through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-r4 <cmd>` in the background, wait for
  its notice; report the GATE line, pytest counts (expected 0 failed; xfailed down by 1 if C3 holds), slice SUMMARY
  (8/8), matrix count (expected 20/50 if the flash pr row clears). Start it with at least 40k context left.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; DECISIONs, escalations and findings; tokens used.
