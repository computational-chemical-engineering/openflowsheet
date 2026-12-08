# LINE07-X08-WO2 (W2): `std.decanter` (X08 registration §12 row 8)

Build lane, `opus-engineer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it
first). **Hard budget 150k context**: at the cap commit what is complete, write in `docs/F6_DECISIONS.md` `## X08-WO2`
where you stopped, end. No push. Report 200 to 300 words. Read narrowly (`grep -n`, `sed -n`); read by function.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08` (base **5ef1fc19**; `git log -1`
and state it). Run with `PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Edits
allowed: `src/openflowsheet/std/decanter.py` (new), `src/openflowsheet/std/__init__.py` (registration only), the
registry's built-in descriptors through `scripts/registry_builtin.py`, `benchmarks/f6/coverage-bases.yaml` only if
the decanter needs a state the bases lack (say why), `benchmarks/f6/coverage-matrix.json` (through its generator),
`scripts/zero_flow_coverage.py` (a decanter row table, see step 5), tests under `tests/`, served-digest registration
(`tests/test_t08_w2_surface_digest.py`, a new `tests/x08_schema_support.py`), `docs/F6_DECISIONS.md`. Any other `src/`
edit is a STOP (report it). Do not edit ADRs or `docs/derivations/`. Scratch under `~/.cache/line07/x08-wo2-scratch/`.

## What is binding (read these lines only)

- `docs/derivations/X08-decanter-registration.md` (in the worktree): §4 (lines 122-153: the unit, its rows, forms,
  reactivation, coverage row, the case), §5 tolerances (155-172), assertions X08.A20, A21 (235-241), §9 F3, F4, F9
  (lines 289-302), §12 (326-342).
- `docs/derivations/F6-std-seed.md` §4.7 (lines 166-189: the FLS rows, specifications, forms, reactivation the
  decanter restates verbatim with port set {vapor, light, heavy}) and §4.10 (231-245). Both files stay byte-unchanged.
- ADR 0065 E-F6-4 and E-F6-9 (`docs/adr/0065-F6-unit-model-framework.md` lines 495-505).

## Facts established

- The template is `src/openflowsheet/std/flash.py` (231 lines): `ROUTING` and `phase_routing` (~line 125), the
  `coverage` block (D16 generated case, ~133-150, DECISION F6-W5b6a-2), `class Flash` (157), `contribute` with
  `fls_energy`, `fls_h`, `fls_p` (178-200). `std.flash`'s manifest and file stay byte-unchanged (X08.A20).
- The per-slot blocker F6-W5b4b-F1 is closed: X08-R4 (per-slot channel) and X08-R10 (pooled family outputs,
  certificate by slot) made E-F6-10 (e) (PR-LL W/H through the route) CONVERGED and VERIFIED, and `std.flash` @
  `cubic.pr-v1` VERIFIED in the matrix (`docs/F6_DECISIONS.md` `## X08-R10`, line 2772 on).
- Matrix today 23/50 VERIFIED (X08-R11a); `coverage_matrix.py --check` exits 1 on the 27 honest misses (baseline,
  named in `tests/f6/test_coverage_ci.py` `FINDINGS`). `registry_sha256` fd675c6b (X08-R11a).
- `scripts/zero_flow_coverage.py`: `SHEET_4_10` (~line 85) holds the sheet's rows; `check` (647) fails a registered
  manifest with no row (673). The decanter's row is the registration's §4 table, not the sheet's (the sheet stays
  byte-unchanged), so it goes in a separate table in the generator that cites the registration.
- Registration finding F9: a new built-in unit moves served registry digests; register the move in this WO with the
  `without_<pkg>` pattern (`tests/test_t08_w2_surface_digest.py`, see how `without_f6` / `tests/f6_schema_support.py`
  do it).
- Open, default stands: batch rulings open question 8 (`docs/derivations/F6-X08-batch-rulings.md` on main, line 437):
  the generator's routing `infeasible` (a routed port flowing with no phase routed to it) is unjudged; "revisit with
  X08-WO2". Report what the decanter's patterns show; do not change the generator's judgement of it.

## Rejected (do not reopen)

Generalising `std.flash` into a decanter (A20: flash byte-unchanged); a density threshold for a lone liquid (F4: the
rule as written, a lone liquid leaves by `light`); editing the sheet; any tolerance or band in the certificate.

## Task (one commit per step, `X08-WO2: ...`)

1. `std/decanter.py`: ports `inlet` (many), `vapor`, `light`, `heavy`, `duty`; ΔP; owned ĥ_D; point `drum`;
   `phase_routing: [{point: drum, vapor: vapor, light_to_heavy: [light, heavy], solids: null}]`; rows DEC-energy,
   DEC-n:<port>:<c>, DEC-h:<port>, DEC-P:<port>, DEC-Pin:<k> as §4.7's FLS rows; duty and T specifications; forms
   `flash-dormant` and `flash-outlet-<port>` for the three ports; reactivation; `t_seed`; a `coverage` block like the
   flash's. Register in `std/__init__.py`.
2. Registry regenerated (`registry_builtin.py`), `registry_sha256` move and served-digest move registered with cause
   (`without_x08`).
3. Tests for X08.A20: the manifest validates (ADR 0065 D2); rows = §4.7's over {vapor, light, heavy};
   `git diff 5ef1fc19 -- docs/derivations/F6-std-seed.md src/openflowsheet/std/flash.py` empty.
4. A solve test on §4's case, assembled in the test (the change set and `revision.json` are X08-WO3's): CONVERGED,
   certificate VERIFIED, routing vapor = FLUID.2, light = FLUID, heavy = FLUID.3, drum T and the outlet amounts
   against §3/§4's registered values with §5's class-S tolerances. **Commit here (part a). If you are past 110k
   context, stop after the log entry and report; X08-WO2b takes steps 5-6.**
5. E-F6-9 / X08.A21: the generator's decanter row table (citing the registration §4), the three patterns X08.A21
   names (inlet dormant, every form, Q = 0 under a duty spec; `vapor` dormant at the feed's LL state with `vapor`'s ĥ
   bitwise its label; `heavy` dormant at a one-liquid state, the lone liquid by `light`), label-input counter 0;
   `zero_flow_coverage.py --check` passes.
6. Matrix regenerated: each new decanter triple VERIFIED or a typed miss named in `FINDINGS` (a new finding gets an id
   `X08-WO2-F<n>` and a one-line cause); E-F6-4's two mutation controls still fail the check. Log `## X08-WO2`.

## Acceptance (judged on these alone)

- C1 X08.A20 (step 3 tests pass; the two diffs empty, quoted).
- C2 step 4: CONVERGED, VERIFIED, routing as the table, drum T and the three ports' n_W, n_H within §5 (quote the
  worst relative error and T).
- C3 X08.A21: `zero_flow_coverage.py --check` exits 0 with the decanter row matched; the three patterns' results
  quoted; label-input counter 0.
- C4 matrix: new triples listed (VERIFIED / miss with finding); counts n/N quoted; `coverage_matrix.py --check`'s
  misses all named; the two E-F6-4 mutation controls fail as required.
- C5 `registry_sha256`, served digests and `compiler_sha256` (if moved) registered with cause; F0 PASS; ruff check and
  format clean; the battery once at the end: copy `~/.cache/line07/x08-r11a.sh` to `~/.cache/line07/x08-wo2.sh`
  (GATE tag `x08-wo2`, diff base 5ef1fc19, the allowed-files exclusion list set to `std/decanter.py`,
  `std/__init__.py` and `registry/builtin`), run it through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh x08-wo2 <cmd>` in the background, wait for its
  notice; report the GATE line, pytest counts (0 failed), slice SUMMARY (8/8), matrix count. Start it with at least
  40k context left. Remove `/tmp/slice-e2e-*` after the battery.

## Report (200 to 300 words)

Commits; C1-C5 with numbers; new matrix triples and findings; open question 8's observation; DECISIONs, escalations;
where you stopped if at the cap; tokens used.
