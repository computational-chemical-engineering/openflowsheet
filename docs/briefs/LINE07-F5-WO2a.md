# LINE07-F5-WO2a (F5-WO2, part 1 of 3): std units at C > 1, the F-8 guard, the S2-4 row id

Build lane, `opus-engineer` (identity and compiled rows). **Do not spawn sub-agents yourself.** Rules:
`docs/LINE07_RULES.md` on main (read it first). **Hard budget 150k context**: read by line range, never whole files.
No push. Report 200-300 words.

## Where

Worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/x08`, branch `wp/X08`, base **75908f5d** (clean).
`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.:scripts`. Scratch
`~/.cache/line07/f5-wo2a-scratch/`. Log: a new section `## F5-WO2a` in the worktree's `docs/F5_DECISIONS.md`.

## Why (F5-WO2 split, DECISION LINE07-F5-WO2-split)

F5-WO2 (ADR 0064 `## Work orders` row 2) owns all 29 admitted-but-not-VERIFIED coverage cases (`coverage_matrix
--check`: 26/55 VERIFIED). 26 are refused `construct_unavailable(flash:multicomponent, F5-WO2)`, 3 are pr-c1's missing
`liquid` state. This part takes the std units; part b (delegating composed methods wilson-ig-v2 and pr-c1 at C > 1) and
part c (pr-c1 liquid grid) follow from separate briefs. This is the **native route only**: `run_v2_compiled` ->
`phase/contract.py` solve; the legacy region route (`orchestrator/`, `RegionAttempt`, `kernel.py`) is out of scope.

## Facts (recon at 75908f5d; check each anchor before relying on it)

- `application/v2_compiled_run.py:335-402` `_topology`: `multicomponent` (:341) is true when any connection carries
  more than one amount; a unit whose `contribute` raises `ValueError` while `multicomponent`, or whose routing differs
  from its declaration's (:395-398), is skipped and the refusal appended (:399-400). This fires before any solve.
- The `ValueError` sites: `std/mixer.py:133-136`, `std/heater.py:162-165`, `std/valve.py:121-124`,
  `std/splitter.py:148-151`, `std/machines.py:342-345` (`Machine.contribute`; Turbine :425, Compressor :433, Pump :441
  inherit). Each `_moles` returns `("mole",)` (mixer :101-103, heater :134-136, valve :94-96, machines :291-293);
  splitter's returns `spl_n[{j}]` (:100-102).
- `phase/flash.py:131-134`: a `NativeProvider` goes to `native_flash` (:170); any other provider with more than one
  component at z > 0 raises the same refusal. So cubic.pr-v1 (native, `methods/cubic_pr.py`) reaches the C > 1
  flash once the units build; composed.wilson-ig-v2 and composed.pr-c1-v1 (`methods/compose.py:131`
  `ComposedProvider`) will then refuse at `flash.py:134` with the same code. That is expected here (part b).
- cubic.pr-v1's misses (refused at `_topology`): std.compressor, heater, mixer, pump, splitter, turbine, valve (7).
  Its feed, sink, flash, decanter already pass. Bases: `benchmarks/f6/coverage-bases.yaml:81` (liquid T 350, P 1e5,
  z [0.001, 0.5, 0.499]).
- **Coupling (SL-20 F-8; worktree `docs/F5_DECISIONS.md` `## Carry for F5-WO2`, line 345):** lift the `_topology`
  `ValueError` path and the units' `ValueError` together, or neither; lifting the guard alone turns the typed refusal
  into `internal_error`. Pin: `tests/test_f8_fr1.py:325-346`; its first assertion fails once the turbine builds
  C > 1, and you replace the test (below).
- **Row id (SL-20 ruling 6, S2-4):** `std.turbine`'s amount rows take D4's index rendering `mole[<component>]` at
  every C, C = 1 included (today `mole`), before 0.7.0. std/ is not in the v0.6.0 tag, so no released byte moves.
- **DECISION LINE07-F5-WO2-rows (orchestrator):** the same rendering for every std unit whose amount rows are
  `mole` (mixer, heater, valve, and `Machine`: turbine, compressor, pump), at every C: ruling 6's reason (D4's index
  rendering) holds for each, and `Machine` shares one helper. The splitter's `spl_n[{j}]` stays. Alternative: turbine
  family only. Reversible by reverting the row commit. The component ids come from the carried amounts of the
  connection layout (`_carried`), in their declared order; no new ordering rule.

## Task (commits `F5-WO2a: ...`, one per step)

0. Premise: on cubic.pr-v1, build std.mixer's coverage case (`scripts/coverage_matrix.py:307` `run_case`) with the
   `ValueError` check removed in scratch only, and confirm `into.amounts` has length C = 3 and the case reaches the
   solve. If not, STOP and report what the layout carries.
1. Rows: `_moles` returns `mole[<component>]` per carried amount for the units above; the length check goes (each
   unit builds one `mole[...]` row per carried amount). Splitter: build C > 1 with its existing ids.
2. `_topology`: the `except ValueError` multicomponent branch goes, together with step 1 (one commit with step 1).
   Keep the routing check (:395-398) and its refusal: a routed unit whose point does not serve its ports at C > 1
   stays refused typed. Update the comment at :336-340.
3. Replace `test_f8_the_c_gt_1_guard_stays_while_the_turbine_refuses_more_amounts` by a test that the FB-04 document
   made multicomponent (its `_multicomponent` helper) on the public route no longer raises `RunUnsupportedError` from
   `_topology` (it may still refuse at the solve for a non-native method: assert what it does, typed, and name it).
   Update `tests/test_f8_v2_public.py:303`, `tests/f6/test_route_c3.py:344-352`, `tests/f5/test_flash_c1.py:317-318`
   only where their premise changed; log each with its reason.
4. Identity: every digest the row rename moves (FB-04's `structural_sha256` and `model_version`, the slice's G17
   strings in `docs/F8_DECISIONS.md` FR2, `compiler_sha256` 276e03ae, `registry_sha256` 04e2648c, the coverage matrix
   table, surface digests) is registered in the same work order, old -> new, in the log; the `without_<pkg>` pattern
   in `tests/test_t08_w2_surface_digest.py` for a served digest. Numbers other than ids and their hashes must not
   move: the slice's S-1..S-8 values and every VERIFIED case's floats stay bitwise (compare the matrix table before
   and after on its numeric fields). A moved float is a STOP.
5. Regenerate `benchmarks/f6/coverage-matrix.json` (`coverage_matrix.py`'s write mode) and `zero_flow_coverage`'s
   outputs if their bytes move; the cubic.pr-v1 seven triples are expected VERIFIED. Update
   `tests/f6/test_coverage_ci.py` FINDINGS' comment (cubic.pr-v1 no longer listed; F5-WO2 still owns the composed
   ones).

Edit only `std/{mixer,heater,valve,splitter,machines}.py`, `application/v2_compiled_run.py`, the tests named above
and any test whose pinned id or digest moved, the benchmarks above, the log. An edit in `phase/`, `methods/`,
`verify/` or `orchestrator/` is a STOP.

## Acceptance (judged on these alone)

- **C1.** `coverage_matrix --check` lists exactly the 22 composed misses (19 `flash:multicomponent` + 3 pr-c1
  `liquid`): the seven cubic.pr-v1 triples VERIFIED, **matrix 33/55**; every case VERIFIED at the base still VERIFIED.
- **C2.** The composed triples' refusal stays `construct_unavailable(flash:multicomponent, F5-WO2)`, now from
  `flash.py:134` (name the site per triple class in the log).
- **C3.** Step 4: every moved digest registered old -> new; no float moved (say how compared); F0 PASS.
- **C4.** Battery: copy `~/.cache/line07/x08-wo3a3b.sh` to `~/.cache/line07/f5-wo2a.sh` (GATE tag `f5-wo2a`, diff
  base 75908f5d, src exclusions the files above), run through
  `/home/eajfpeters/Code/OpenFlowsheet/.claude/skills/line07/run.sh f5-wo2a <cmd>` in the background and wait for the
  notice: GATE `matrix=1` standing (composed misses), all else 0; pytest 0 failed; slice 8/8 (with its registered new
  strings).
- A miss is a STOP: commit what is complete, log where you stopped, report.

## Report (200 to 300 words)

Commits; step 0's finding; C1-C4 with numbers (matrix count, the moved digests old -> new, battery counts); STOPs and
DECISIONs; tokens used.
