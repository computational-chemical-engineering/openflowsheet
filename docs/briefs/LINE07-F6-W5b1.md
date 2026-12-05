# LINE07-F6-W5b1 (W2): the sheet method; F6S.A1 on `std.feed`; `std.valve`, `std.splitter` on `h_mass`

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
**Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` where you stopped,
end. Items are ordered by priority; drop from the end, never from the acceptance runs. No push. Report 200 to 300
words. Read narrowly (`grep -n`, `sed -n`); read by function. Do not read whole test files; read the one you copy.

F6-W5b (the rest of the `std.*` seed, ADR 0065 WO5) is split in six work orders (DECISION LINE07-W5b-split,
`docs/LINE07_DECISIONS.md` on main). This is the first. Established while splitting: the sheet's test-only method
`test.syn001-elemental` (sheet §2) does **not** exist as a method a run can use; there is only an anchor stub
`_sheet()` in `tests/f4/test_convention.py:720-727`; no F6S.A* test exists. `std.feed`, `std.sink`, `std.turbine`
exist (S2; `src/openflowsheet/std/`), with E-F6-9 run on them in F6-W4b3d. Not yours: mixer, heater (W5b-2), pump,
compressor (W5b-3), flash (W5b-4, -5), the coverage matrix and E-F6-13 (W5b-6), `std.pid` (F6-WO7), the parked
ESCALATION F6-W4b3c-Q1 and finding F6-W4b3c-F1.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (head ca59de2b). Run with
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. No other agent runs. Edits:
new `src/openflowsheet/std/valve.py`, `src/openflowsheet/std/splitter.py` (or one module for both: log the choice),
`std/__init__.py` only for a shared helper, `scripts/registry_builtin.py` (`STD_UNITS`, line ~831) and its `--write`
output, `scripts/zero_flow_coverage.py` (`SHEET_4_10` rows, cases), new `tests/f6/sheet_method.py`, new tests under
`tests/f6/`, the re-pin constants in `tests/test_f8_v2_route.py` (pattern `*_BEFORE_W4B3B`, line ~417).
`verify/`, `phase/contract.py`, `units_v2/` (framework), legacy `models/`, the v1 orchestrator and registered policies
are read only. If a framework change is needed, stop on that item and record it as a finding.

## What is binding (read these lines only)

- `docs/derivations/F6-std-seed.md`: §2 (34-53, the method), §3 (54-97, C1-C8 and tolerance classes R, P, S, B),
  §4.1 (102-113, F6S.A1), §4.4 (130-138, F6S.A3), §4.6 (156-165, F6S.A5), §4.10 (231-244).
- ADR 0065 D16 (`grep -n 'D16' docs/adr/0065-F6-unit-model-framework.md`), D8 (258-270), E-F6-9 (502-504).
- `docs/roadmap/foundation-rulings.md`: Q1.A9 (189-194), Q1.R4 (grep).
- Patterns to copy: `src/openflowsheet/std/feed.py` and `std/machines.py` (`Turbine`: declare, contribute, reseed,
  initialize, descriptor); `tests/f6/test_std_turbine.py` (G3 tests: rows at the closed form, solve to reference);
  a test-only method through a `NativeProvider`: `tests/f5/x08_methods.py`, `tests/f6/routed_support.py`.
- Legacy rows restated (C1): `src/openflowsheet/models/syn001/{valve,splitter}.py`,
  `src/openflowsheet/models/thermal/valve.py`.
- `docs/F6_DECISIONS.md` `## F6-W4b3d` (from line 1319): DECISIONs 1-4, E-F6-9 notes, the re-pin.

## Defaults (record each as DECISION F6-W5b1-n)

- (i) The sheet method: SYN-001 §1's potentials with §2's shifts, `split`, records A, B, C (M = 0.1 kg/mol), datum
  h = s = 0 at the ideal gas at (T°, P°), T° the double nearest 298.15 K. Test-only (under `tests/f6/`), no registry
  entry, no served digest. Before any unit test, prove it against §2's closed forms at three states (liquid, vapour,
  two-phase) and pure B boiling at exactly 360 K at P_r. If composing it through ADR 0063's route needs a production
  change, build it as a test-only `NativeProvider` + `MaterialModel` (as `x08_methods`) and log that reading.
- (ii) Valve: `VLV-h` copy row (C2), mole and `VLV-P` rows verbatim, no form, reactivation `copy_inlet`; P_spec ≤ P_I
  stays a verifier check (not a row).
- (iii) Splitter: `SPL-h:<j>` copy rows, split-fraction rows as the T-form unit (C1), no form, `copy_inlet`. Q1.A9 (a)
  on it as in F6-W4b3d's probe (fraction 0 -> 0.3 warm from the dormant root; assertion "ĥ bitwise the inlet's, count
  0" if the branch ĥ is never labelled).

## Task (one commit each, `F6-W5b1: ...`)

1. `tests/f6/sheet_method.py` and its closed-form check (default (i)).
2. F6S.A1 on `std.feed` with the sheet method: FEED-1, the h_mass variant, FEED-Z, the two mutations.
3. `std.valve` (default (ii)), registered; F6S.A5 (VLV-1, -2, -3; ĥ_O = ĥ_I bitwise in all three).
4. `std.splitter` (default (iii)), registered; F6S.A3 incl. Q1.A9 (a).
5. E-F6-9 for valve and splitter through `scripts/zero_flow_coverage.py`; the re-pin of the built-in registry (the
   LINE07-W4b3c-repin pattern: `registry_builtin.py --write`, the `*_BEFORE_*` constants, a new suffix `_BEFORE_W5B1`).

## Acceptance (judged on these alone)

- C1 (sheet method): the closed forms of §2 at the three states within 1e-12 relative in h and s; K_B(360 K, P_r) = 1
  within 1e-14; print the numbers.
- C2 (F6S.A1): FEED-1 ĥ = −298 149.999 999 999 96 J/kg (R and S as §3 defines them); h_mass variant the same state
  (B on ĥ); FEED-Z ĥ `+0.0`, T null, point `feed` count 0; both mutations fail (R), naming their row.
- C3 (F6S.A5): VLV-1 T_O = 300.08 K (P), VLV-2 T_O = 348.499 864 419 208 926 K and β = 0.042 984 057 662 572 83 (P),
  VLV-3 T_O = 420 K (P); ĥ_O bitwise ĥ_I in all three; S on each (VERIFIED). Print T, β, the residual decades.
- C4 (F6S.A3): every outlet ĥ bitwise the inlet's for flowing, dormant inlet and φ_j = 0 (B); Q1.A9 (a) 0 -> 0.3
  count 0, `same_root` as a cold start; report attempts.
- C5 (E-F6-9): the generator's case counts for valve and splitter, 0 failures; §4.10 rows reproduced (print them);
  one mutation (a wrong kind) names its failure. Feed, sink, turbine still pass.
- C6: `git diff ca59de2b -- src/openflowsheet/verify/ src/openflowsheet/phase/contract.py src/openflowsheet/units_v2/
  src/openflowsheet/models/` empty; `tests/f6/` passes (strict xfails named); the registry and FB-04 re-pin registered;
  `compiler_sha256` or a served digest move stated, and registered in the same WO if served
  (`tests/test_t08_w2_surface_digest.py` `without_<pkg>` pattern).
- C7: `ruff check .` and `ruff format --check .` clean (**before** the battery); then once, at the end, the battery
  through `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-w5b1 <cmd>` (copy
  `~/.cache/line07/x08-w4b3d.sh` to `x08-w5b1.sh`; read run.sh's usage line): `tests/f4 tests/f5 tests/f6
  tests/test_f1_*.py tests/test_f2_*.py tests/test_f3_*.py tests/test_f8_*.py`, the surface suites
  (`tests/test_t07_*.py tests/test_t08_w2_*.py tests/test_m07a_surface_chain.py`); `python scripts/slice_e2e.py`
  SUMMARY PASS 8/8; `scripts/registry_builtin.py`, `coverage_matrix.py`, `records_legacy_index.py --check`, the message
  catalogue's check and `scripts/doc_pages.py --check` clean; F0 `scripts/corpus_identity.py --check` PASS. **Wait
  for the summary line and report it** (about 55 min; start it in the background and wait for its notice).

## Report (200 to 300 words)

Commits; C1 to C6 with the numbers; C7's GATE line and counts; DECISIONs and findings; tokens used. Next work order
(not yours): F6-W5b2 (`std.mixer`, `std.heater`).
