# LINE07-F6-W5b2 (W2): the dormant point's certificate row; `std.mixer`; `std.heater` (duty mode)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

W5b1, W5b1b, W5b1c (wp/X08 up to e37ffc18) built the sheet method (`tests/f6/sheet_method.py`), `std.valve`,
`std.splitter`, and the run route at C > 1 for unrouted units (`tests/f6/test_route_c3.py`: FEED-1 and VLV-2 VERIFIED
through `run_v2_compiled`). Two rulings from the orchestrator bind this order (`docs/LINE07_DECISIONS.md` on main):
**LINE07-W5b1c-F1** (the dormant point's `phase_admissibility` row, task 1) and **LINE07-W5b2-split** (`{derived}`
specifications and the heater's T and quality modes are W5b-2b, not yours; `{energy}` specification targets are
F6-WO7's). Not yours: copy-row ulp (finding F6-W5b1b-F1, parked), `mole[<c>]` (F3, F5-WO2), routed outlets (W5b-5).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head e37ffc18). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. Edits:
`verify/v2_certificate.py` (task 1 only), new `std/mixer.py`, `std/heater.py`, `scripts/registry_builtin.py`
(`STD_UNITS`) and `--write`, `benchmarks/f6/coverage-matrix.json` via `scripts/coverage_matrix.py --write`, the pinned
std unit sets (`tests/f6/test_admission_sides.py`, `tests/f6/test_binding.py`), `scripts/zero_flow_coverage.py`
(`SHEET_4_10`, cases), `application/v2_compiled_run.py` only for `_start` of the new units, tests under `tests/f6/`.
`verify/phase_check.py`, `phase/`, `units_v2/`, legacy `models/` read only.

## What is binding (read these lines only)

- `docs/derivations/F6-std-seed.md`: §3 (54-97), §4.3 (117-128, F6S.A2), §4.5 (139-155, F6S.A4), §4.10 (231-244).
- ADR 0065 D6 dormant points (`docs/adr/0065-F6-unit-model-framework.md` 230-233), D7 (235-256), D8 (258-270),
  E-F6-9 (502-504).
- `docs/F6_DECISIONS.md` `## F6-W5b1c` (from 1498): finding F1's proposal, DECISIONs -4, -6, -7.
- Patterns: `std/valve.py`, `std/splitter.py`, `std/machines.py` (`Turbine`: its `work` energy port and W variable,
  the `machine-dormant` form); `tests/f6/test_route_c3.py`, `tests/f6/test_std_splitter.py`.
- Legacy rows (C1): `src/openflowsheet/models/syn001/{mixer,heater}.py`, `src/openflowsheet/models/thermal/{mixer,
  heater}.py`.

## Defaults (record each as DECISION F6-W5b2-n)

- (i) Task 1 exactly as LINE07-W5b1c-F1: dormancy decided from the amounts the certificate reads from the state
  (bitwise `+0.0`), not from a flag the run passes.
- (ii) Mixer per §4.3: `MIX-energy` summed in connection order; form `mixer-dormant` (all inlets dormant); reactivation
  `unit_code` (one flowing inlet: bitwise copy; several: Σ ṁ_k ĥ_k / Σ ṁ_k in connection order).
- (iii) Heater per §4.5 in duty mode: `HTR-energy`, mole and pressure rows verbatim, form `heater-dormant`, the
  `zero_flow_conflict(HTR-energy)` closure at a dormant inlet with Q_spec ≠ 0, reactivation `unit_code` (ĥ_I + Q/ṁ_I).
  If a duty specification cannot reach the route (`{energy}` is F6-WO7's), assemble it in the test as W5b1 did
  (`sheet_method.Sheet`, `certified`) and log the route case as waiting for WO7.

## Task (one commit each, `F6-W5b2: ...`)

1. The dormant row (default (i)); un-xfail `test_f6s_a1_feed_z_certifies`; the 1e-300 negative control.
2. `std.mixer`, registered; F6S.A2 (MIX-1, MIX-Z, all inlets dormant, the permuted-index and mole-weighted mutations).
3. `std.heater` duty mode, registered; F6S.A4's HTR-Q (Q_spec = 23 237.850 393 069 45 W: T_O = 350 K, β as §4.5),
   HTR-L6000/L3000/L0, the dormant cases (ĥ_O bitwise ĥ_I) and the conflict, the dropped-latent mutation.
4. E-F6-9 for mixer and heater (duty mode) through `scripts/zero_flow_coverage.py`.

## Acceptance (judged on these alone)

- C1: FEED-Z VERIFIED, `phase_admissibility.feed#feed` `not_applicable` ZERO_FLOW, 0 evaluations; the 1e-300 control
  does not take the dormant path (name the row it gets).
- C2 (F6S.A2): MIX-1 T_O = 310 K and ĥ_O = −291 899.999 999 999 96 J/kg (R, S; P on T); MIX-Z ĥ_O within 1e-14
  relative of ĥ_1, T_O = 300 K; all dormant ĥ_O bitwise ĥ_1; both mutations fail (R), naming the row.
- C3 (F6S.A4 duty): HTR-Q T_O = 350 K, β = 0.101 368 723 426 727 76 (P, S); HTR-L6000/L3000/L0 T_O = 320/310/300 K;
  dormant ĥ_O bitwise ĥ_I; the conflict named; the dropped-latent mutation puts T_O ≈ 377.5 K. Say which cases ran
  through the route and which were hand-assembled.
- C4 (E-F6-9): counts for mixer and heater, 0 failures; §4.10 rows for all seven units printed and matching (the
  heater row's spec-swap part may wait for W5b-2b: say so); one mutation names its failure.
- C5: `git diff e37ffc18 -- src/openflowsheet/verify/phase_check.py src/openflowsheet/phase/ src/openflowsheet/units_v2/
  src/openflowsheet/models/` empty; the `verify/v2_certificate.py` diff is task 1 alone; registry move registered;
  `compiler_sha256` and served digests stated, moves registered (`tests/test_t08_w2_surface_digest.py` pattern).
- C6: `ruff check .`, `ruff format --check .`, `python scripts/coverage_matrix.py --check`, `pytest -q tests/f5
  tests/f6` clean first; then once the battery through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/
  run.sh x08-w5b2 <cmd>` (copy `~/.cache/line07/x08-w5b1c.sh`; read run.sh's usage line): `tests/f4 tests/f5 tests/f6
  tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message
  catalogue's check, `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. Start it in
  the background, **wait for its notice and report the summary line**.

## Report (200 to 300 words)

Commits; C1 to C5 with the numbers; C6's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b2b (X-form derived specifications; heater T and quality modes).
