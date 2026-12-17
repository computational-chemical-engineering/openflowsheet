# LINE07-F6-W5b1b (W2): `std.splitter` on `h_mass` (F6S.A3, Q1.A9 (a)); E-F6-9 for valve and splitter

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

F6-W5b1 (wp/X08 ba758753..9524c7b4) built the sheet method (`tests/f6/sheet_method.py`), F6S.A1 on `std.feed` and
`std.valve` (F6S.A5, registered, registry_sha256 57a2340a), and stopped at its cap before tasks 4 and 5. **Its
handoff is your spec**: `docs/F6_DECISIONS.md` `## F6-W5b1`, the paragraph "Handoff (next engineer)" (grep it), plus
DECISION F6-W5b1-3 (the valve's `_moles` hook for C = 3 tests). Known and **not yours**: finding F6-W5b1-F1 (the
`split` phase check at C > 1), F2 (`_phase_report` on a dormant point), F5 (the route's `_start`, its C > 1 refusal):
W5b-1c fixes them next. Like W5b-1's tests, assemble problem, solve and certificate by hand (`sheet_method.Sheet`,
`certified`) where the route refuses. Not yours either: mixer, heater (W5b-2), F3 (`mole[<c>]`, F5-WO2).

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head 9524c7b4). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. Edits: new
`src/openflowsheet/std/splitter.py`, `scripts/registry_builtin.py` (`STD_UNITS`) and its `--write` output,
`benchmarks/f6/coverage-matrix.json` through `scripts/coverage_matrix.py --write`, the pinned std unit sets
(`tests/f6/test_admission_sides.py`, `tests/f6/test_binding.py`: W5b1's first battery failed on these),
`scripts/zero_flow_coverage.py` (`SHEET_4_10`, `sheet_row`, cases), the re-pin constants in
`tests/test_f8_v2_route.py` (suffix `_BEFORE_W5B1B`), new tests under `tests/f6/`. `verify/`, `phase/contract.py`,
`units_v2/`, `application/`, legacy `models/` are read only.

## What is binding (read these lines only)

- `docs/derivations/F6-std-seed.md`: §3 (54-97), §4.4 (130-138), §4.10 (231-244).
- ADR 0065 D8 (`docs/adr/0065-F6-unit-model-framework.md` 258-270), E-F6-9 (502-504).
- `docs/roadmap/foundation-rulings.md` Q1.A9 (189-194).
- Patterns: `src/openflowsheet/std/valve.py` (W5b1), `tests/f6/test_std_valve.py`,
  `tests/f6/test_reactivation_probes.py` `test_q1_a9_a_*`, `tests/f6/test_zero_flow_coverage.py`.
- Legacy rows (C1): `src/openflowsheet/models/syn001/splitter.py`.

## Defaults (record each as DECISION F6-W5b1b-n)

- (i) As the handoff: J = 2 on one `outlet` port (multiplicity 2), parameter `split_fraction` r, `spl_n` per branch as
  the legacy rows, copy rows `spl_h[<j>]`, `spl_p[<j>]`, no form, `copy_inlet`.
- (ii) `sheet_row` renders `t_seed` `-` when every outlet kind is `copy_inlet` (the handoff's reading); feed, sink and
  turbine rows unchanged.

## Task (one commit each, `F6-W5b1b: ...`)

1. `std/splitter.py` (default (i)) and F6S.A3's rows at the closed form; registered (registry, coverage matrix, the
   pinned sets, the re-pin) in the same commit series.
2. F6S.A3 bitwise copies (flowing, dormant inlet, φ_j = 0) and Q1.A9 (a) on the splitter (0 -> 0.3 warm from the
   dormant root).
3. E-F6-9 for valve and splitter (default (ii)), with one wrong-kind mutation.

## Acceptance (judged on these alone)

- C1 (F6S.A3): every outlet ĥ bitwise the inlet's in the three cases (B); rows at the closed form (R); one flowing
  case VERIFIED at C = 1, or, at C = 3, UNVERIFIED only by F6-W5b1-F1 (say which).
- C2 (Q1.A9 (a)): `LABEL_INPUTS.count` 0 by call site; ĥ bitwise the inlet's; `same_root` as a cold start; attempts.
- C3 (E-F6-9): judged/infeasible counts (handoff expects valve 2/2, splitter 4/12), 0 failures; §4.10 rows printed
  for feed, sink, turbine, valve, splitter and matching; the mutation names its failure.
- C4: `git diff 9524c7b4 -- src/openflowsheet/verify/ src/openflowsheet/phase/contract.py src/openflowsheet/units_v2/
  src/openflowsheet/application/ src/openflowsheet/models/` empty; registry move stated and registered;
  `compiler_sha256` and served digests unmoved or registered.
- C5: `ruff check .` and `ruff format --check .` clean, then **`python scripts/coverage_matrix.py --check` and
  `pytest -q tests/f6` before the battery** (W5b1's first battery failed on these); then once the battery through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b1b2 <cmd>` (copy
  `~/.cache/line07/x08-w5b1.sh` or its latest variant; read run.sh's usage line): `tests/f4 tests/f5 tests/f6
  tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message
  catalogue's check, `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. Start it in
  the background, **wait for its notice and report the summary line**.

## Report (200 to 300 words)

Commits; C1 to C4 with the numbers; C5's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b1c (the run route at C > 1: F6-W5b1-F1, F2, F5).
