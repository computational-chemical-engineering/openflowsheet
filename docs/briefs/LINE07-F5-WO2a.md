# LINE07-F5-WO2a (F5-WO2, part 1; rewritten 2026-12-09 after its step-0 STOP): the carried index, std units at C > 1, the S2-4 row ids

Build lane, `opus-engineer` (identity, compiled rows, a frozen-interface field by design note). **Do not spawn
sub-agents yourself.** Rules: `docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by
line range, never whole files. No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **8ef29c1c** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2a-scratch/` (the first attempt's step 0 and its prototype `proto7.py` are there). Log: continue
the section `## F5-WO2a` in the worktree's `docs/F5_DECISIONS.md`.

## Authority

The design note on main `docs/derivations/F5-WO2b-design.md` (cdb08818), adopted (DECISION LINE07-F5-WO2b-adopt):
**section 4 "Q5 (a)", "Q5 (b)", "Q5 identity"** (lines 92-115) and **section 6's F5-WO2a paragraph** (lines 179-192)
are this order's spec; read them first. The first attempt's STOP and step 0 are logged in `## F5-WO2a` (8ef29c1c).
This is the native route only (`run_v2_compiled` -> `phase/contract.py`); the legacy region route is out of scope.

## Facts

- Step 0 holds (first attempt): on cubic.pr-v1, std.mixer's inlet `into.amounts` is C = 3 and the case reaches the
  solve. Prototype with patched ids: all seven cubic.pr-v1 triples (compressor, heater, mixer, pump, splitter,
  turbine, valve) VERIFIED in 1 attempt, worst residual mch_energy -1.46e-11.
- `BoundConnection` / `UnitBinding`: `units_v2/types.py:70-95`. Rows checked against the declaration:
  `units_v2/compile.py:636-641`; re-declaration at compile.py:680 and `units_v2/binding.py:323` (`()` at :316).
  `_topology`: `application/v2_compiled_run.py:335-402` (`BoundConnection` built near :380; the `except ValueError`
  multicomponent branch at :386-400; the routing check :395-398 stays).
- The F-8 coupling (worktree `docs/F5_DECISIONS.md` line 345): the guard and the units' length checks go in one
  commit. Pin `tests/test_f8_fr1.py:325-346` is replaced (old brief's step 3, below).
- Ids: `mole[<c>]` for mixer, heater, valve and `Machine` (turbine, compressor, pump), at every C; splitter
  `spl_n[<j>,<c>]` at every C (the note's Q5 (b), which reverses the splitter clause of LINE07-F5-WO2-rows). std/,
  units_v2/ are not in the v0.6.0 tag: F0 must hold.

## Task (commits `F5-WO2a: ...`)

1. **Carried index** (note §6 step 1, one commit): `BoundConnection.carried: tuple[str, ...]` (required, no default);
   filled in `_topology` from `_carried(layout)` in that order, each entry the slot's index as `VariableId` renders it
   inside the brackets; `()` at `binding.py:316` and for energy/signal connections; the 9 test construction sites the
   note lists. Duplicate entries on one connection: `_topology` refuses that unit
   `construct_unavailable(carried_index:<connection>, design-lane)` (catalogue stub entry if MSG-G3 asks, as
   LINE07-X08-WO3a3-cat did). No unit reads it yet. *Check:* matrix table byte-identical; no row id moved; only
   `compiler_sha256` and what derives from it moved, registered old -> new.
2. **Rows and guard** (note §6 step 2, one commit): rows from the unit's material outlet port's first connection's
   `carried` (splitter: its inlet's); `contribute` builds one row per carried amount in that order; the length checks
   and `_topology`'s `except ValueError` branch go; the routing check and its refusal stay. Update the comment at
   v2_compiled_run.py:336-340.
3. **Tests:** replace `test_f8_the_c_gt_1_guard_stays_while_the_turbine_refuses_more_amounts` by a test that the FB-04
   document made multicomponent (its `_multicomponent` helper) on the public route is no longer refused by
   `_topology`; assert what it does now, typed, and name it. Update `tests/test_f8_v2_public.py:303`,
   `tests/f6/test_route_c3.py:344-352`, `tests/f5/test_flash_c1.py:317-318` and any test whose pinned id or digest
   moved, only where the premise changed; log each with its reason.
4. **Identity** (note "Q5 identity"): every moved digest registered old -> new in the log (FB-04 `structural_sha256`
   and `model_version`, the slice's G17 strings in `docs/F8_DECISIONS.md` FR2 and `scripts/slice_e2e.py`'s pins,
   `compiler_sha256` 276e03ae, `registry_sha256` 04e2648c, surface digests by the `without_<pkg>` pattern in
   `tests/test_t08_w2_surface_digest.py`). **No float moves**: compare the coverage matrix table's numeric fields and
   the slice's S-1..S-8 values before and after (say how). A moved float is a STOP.
5. **Matrix:** regenerate `benchmarks/f6/coverage-matrix.json` (and `zero_flow_coverage` outputs if their bytes move);
   update `tests/f6/test_coverage_ci.py` FINDINGS' comment (cubic.pr-v1 gone; F5-WO2 still owns the composed ones).

Edit only `units_v2/types.py`, `units_v2/binding.py`, `std/{mixer,heater,valve,splitter,machines}.py`,
`application/v2_compiled_run.py`, `messages/catalogue/refusals.yaml` (stub only), the tests and benchmarks named or
whose pins moved, the log. An edit in `phase/`, `methods/`, `verify/`, `orchestrator/` is a STOP.

## Acceptance (judged on these alone)

- **C0.** Step 1's check (matrix table byte-identical after step 1 alone; only compiler-derived digests moved).
- **C1.** `coverage_matrix --check` lists exactly 22 misses (19 composed `flash:multicomponent` + 3 pr-c1 `liquid`);
  cubic.pr-v1's seven VERIFIED, **matrix 33/55**; every case VERIFIED at the base still VERIFIED.
- **C2.** The composed triples' refusal stays `construct_unavailable(flash:multicomponent, F5-WO2)`, now from
  `phase/flash.py:134` (name the site per triple class in the log).
- **C3.** Step 4: every moved digest registered; no float moved (method stated); F0 PASS.
- **C4.** Battery: copy `~/.cache/line07/x08-wo3a3b.sh` to `~/.cache/line07/f5-wo2a.sh` (GATE tag `f5-wo2a`, diff base
  8ef29c1c, src exclusions the files above), through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2a <cmd>` in the background, wait for the
  notice: GATE `matrix=1` standing, all else 0; pytest 0 failed; slice 8/8 with its registered new strings.
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; C0-C4 with numbers (matrix count, moved digests old -> new, battery counts); STOPs and DECISIONs; tokens used.
