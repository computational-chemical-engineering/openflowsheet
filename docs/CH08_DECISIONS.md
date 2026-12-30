# CH08 decisions (append-only)

Package: CH08, the 0.8 code-health paydown (above 9.0, not gamed; the user, 2026-12-21). Brief and plan:
`docs/briefs/LINE08-CH08-A.md`. Format: DECISION id: question -> choice. Alternative. Reversible by.

## CH08-A: `units_v2/reactivation.py`, `units_v2/compile.py`, `revision_v2/validate.py`

Base e0a4d7f7f, last code commit 3d2d4a738. Structure only.

### What moved where

- **`reactivate`** (cognitive 104 -> 2). The loop is the class `_Passes`, one opening's working state (`pending`, `freeing`,
  `done`, `freed`, `refusals`), whose methods are the steps the module docstring names: `run` (the passes), `_visit` (a unit in a
  pass), `_release` (its riders), `_reseed` (a target). `_Target` is a labelled outlet variable with its unit, port and layout.
  `_seed` (22 -> 7) has one function per D8 kind that evaluates something: `_feed_spec_seed`, `_phase_outlet_seed`,
  `_unit_code_seed`. `_admissible` judges the values written, so a release and a re-seed share it.
- **`compile_units`** (70 -> 27; 177 -> 89 lines). Its stages: `_BoundUnit` / `_bound_unit` (a unit declared, contributing, its
  points registered), `_Lowering` (what a derived specification is lowered against; it was an untyped 6-tuple), `_Stated` /
  `_stated` (what the revision states beside its units: specifications, probes, their derived rows), `_Reading` (the ids a builder
  reads when its raw reads are recorded; it was three parameters of four functions), `_label_rows`, `_unit_rows`, `_sources`.
  `_derived_rows` returns its refusals; it appended them to a parameter.
- **`validate.py`**. A rule yields its findings and the checker collects them in the former order: `reaction_rules`,
  `solid_role_conflicts`, `substream_component_errors`, `_grid_errors`, `attribute_rules`, `attribute_placement`, `mass_notices`,
  `definition_differences`. What must report and also answer keeps the `port` form: `port_rules`, `connection_kind`, `object_rules`,
  `probe_rules`, `parameter_sink`, `specification_sink`. `state_refusals` (62 -> 20) reads as its three rules (`_on_zero_parent`,
  the negative groups, `_electroneutral`). `_stoichiometries` replaces two copies of one comprehension.

| File | Debt | Health | Cognitive, sum | Worst function left |
| --- | --- | --- | --- | --- |
| `reactivation.py` | 116.1 -> 3.0 | 5.8 -> 9.6 | 199 -> 131 | three at 1.0 (parameters, one condition) |
| `compile.py` | 83.7 -> 23.9 | 5.4 -> 8.1 | 266 -> 243 | `compile_units` 19.9 |
| `validate.py` | 144.0 -> 13.0 | 5.3 -> 8.8 | 376 -> 313 | `attribute_rules` 7.0, `state_refusals` 6.0 |

Total 343.8 -> 39.9; repository health 8.94 -> 8.98; brain functions 3 -> 1 (the one left is in `phase/fixed_set.py`).

### Decisions

- **DECISION CH08-A-1**: cut `compile_units` further? -> no. Its 11 public keyword parameters are 6.0 of the 19.9; the rest is the
  list of the stages and the assembly of the result, read once from top to bottom. Alternative: a builder class for the spec, one
  user. `compile.py` therefore lands at 8.1 and `validate.py` at 8.8, below the 9.0 of the rules.
- **DECISION CH08-A-2**: `attribute_rules` keeps its loop: `seen` and `partitioned` run over the attributes, and a helper would
  have to write the caller's set. Alternative: two loops, which changes the order the findings are collected in.
- **DECISION CH08-A-3**: private names that tests use stay, with their arguments: `_lowered_probes` (`tests/w3/test_w3_signals.py`
  plants a fault through it), `_seed`, `_Opening`, `_reads_flowing` (`tests/f6/test_reactivation.py`), `_checked`
  (`tests/f6/test_adapter_v1.py`). The first battery found `_lowered_probes` missing (3 reds); db7d1e626 restored it and the
  whole battery ran again.
- Order of evaluation in `compile_units`: the calls to the material model keep their order (recorded). What moved behind the last
  unit's binding is pure: the column list, the kinds, the parameters.
- Left alone at 1.0 each: `_Opening.detached`, `_t_seed`, `_spec_input`, `_bind_point`, `_routed_input`, `_routed_inputs`.

### Evidence (`~/.cache/line07/ch08a/`: `plug/rec.py` records, `cmp.py` compares, `replay.py` replays)

- **Calls**, base against db7d1e626, 227 test files (all of f6, f7, tx, and the files that reach a validator): `compile_units`
  3342 of 3342 equal (50 raised), `reactivate` 887 of 887 (1 raised), `riders` 9834 of 9834, `validate` 2109 of 2109,
  `state_refusals` 6 of 6. A record holds the inputs, every output field, the closures of the row builders, the refusals and the
  sequence of calls to the material model with their arguments, floats by bits. `compiler_sha256` is masked in the structure
  document, and `model_version` is checked to be that document's digest. 6 more calls each side sit under test ids that hold a
  memory address; paired without it they are equal. 11 calls have no base record: `test_v03_semantic_roles.py` needs git, which the
  base copy has not.
- **After 3d2d4a738** (`reactivation.py` only) the 136 items that reach `reactivate` or `riders`, F0 with them, ran again: 0 red;
  887 of 887, 9834 of 9834 equal to the base.
- **Validators**: the 11,095 cases of the replay (every distinct input the tests gave the two validators, and seeded mutants of
  each document and state) give equal findings, sorted and as collected; every code the module can give occurs, and so do 66
  raised exceptions.
- **Run hashes**: 919 of 919 equal to the battery in `txend/out`, 920 of 920 to the base recorded here.
- **Planted changes**: one bit in a seed (15 of 35 `reactivate` calls in three files differ), framework rows before the unit's
  own (35 of 53 `compile_units` calls), a binding conflict counted from three (61 of 11,457 replayed cases).
- **F0** PASS at 3d2d4a738. The battery of 397 items at db7d1e626: two reds, below, and two files whose only tests need the nlp
  environment (exit 5, as at the base). `generator_checks` 36 PASS, 0 FAIL, 1 UNMET (`m06_w27_facts`: archive absent).
- **Reds, the pin only**: `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` and
  `tests/test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes`. With `compiler_sha256()` made to
  return the base's value (7b22066b) and nothing else changed, both pass. The head's value is ff4b3530; both wait for CH08's
  identity commit.
- **Time**, best of 10 or more, old and new alternating in one process: `compile_units` 7.61 -> 7.51 ms (7 points, 0.99);
  `reactivate` with a seed 5.65 -> 5.66 ms (1.00). **Miss, small**: an opening that seeds nothing takes 1 to 3 us more on 21 to 44 us
  (1.04 to 1.07, above 1.03): the cost of the run object. It was 1.22 before 3d2d4a738.
- Docs: `codehealth diff` lists 12 line anchors into the three files that drifted (rulings and design notes); not edited.

## CH08-B: `verify/tpd_search.py`, `phase/stability.py`, `phase/contract.py`

Base db7d1e626, code head 0fe013b58. Structure only. Scripts and logs: `~/.cache/line07/ch08b/`.

| File | Debt | Cognitive sum | File health |
| --- | --- | --- | --- |
| `verify/tpd_search.py` | 74.9 -> 6.0 | 205 -> 178 | 6.2 -> 9.1 |
| `phase/stability.py` | 46.3 -> 18.8 | 137 -> 132 | 7.4 -> 8.1 |
| `phase/contract.py` | 21.1 -> 4.0 | 305 -> 293 | 6.1 -> 8.9 |

`codehealth diff`: PASS, 142.3 -> 28.8, no other file rises. `codehealth scan`: 8.98 -> 9.01.

**What moved where.**
- `tpd_search.py`: `_plane` returns the named tuple `_Plane` (same four members, `scripts/stab1_census.py` unpacks it).
  `_Claim` is what every job and the judgment read. `_job` (21.9, a generator with closures over one-element lists) is
  `_JobRun`, one run of one job; `_ends` may start a job twice, so each start makes a new run. `_judge` (22.0) reads the
  claim, with `_unfinished` for the two incomplete ends. `scan` (14.0) has `_on_least_roots` and `_grid_tm`; `_jobs` has
  `_base_starts` and `_near_pure_starts`. `_minimise` is untouched (tests patch it by name). Nothing of `phase/` is imported.
- `stability.py`: `_least_inactive` is the scalar test's search; `_Tested` is what a claim reads; `_least_witness` is the one
  rule of v1 and v2; `_unfinished` is 64-m's incomplete and refused search; `_scalar_models` the choice of scalar tests.
- `contract.py`: `_first_opening`, `_next_opening` and `_Opened` around `solve`'s loop; `_Run._inadmissible` and
  `_closure_projection` (four users) in the closure; `_rejected_trial`; `_reopened_set` for a restart's point; `_Run.points`.

**DECISION CH08-B-1:** left as they are: `tangent_plane` (13.8: seven of it the public signature, the rest one sequence whose
trial seams would travel together through any helper), `stability` (one point over), `_together` and `_reopen` (two over),
the public parameter lists. Alternative: more helpers; they would only move lines.
**DECISION CH08-B-2:** the NaN values of a phase-rejected trial are made at that trial, no longer once per attempt; they are
never read. Reversible in `_rejected_trial`.

**Evidence.** Recorder `plug/recb.py`: per call the inputs, the output or exception, the ordered log of every call to the face,
method, model and problem with its arguments, and for `solve` its trace events. No member is masked: none holds a wall clock.
- Calls equal: `solve` 9457/9457, `stability` 11631/11631, `tangent_plane` 169597/169597, `tpd_search` 2072/2072, `scan`
  35/35 (354 files). `test_v03_semantic_roles.py` needs git, so its base ran again in an indexed tree (20 of these
  calls). Three `test_forced_replay.py` ids hold a memory address; paired without it, equal.
- Run hashes of `tests/tx` and `tests/f7`: 919/919 equal to `txend`, 920/920 to the base (the one more is a test newer than
  `txend`'s records); the same three address ids pair equal to the base.
- Plants: last instead of least witness in `tpd_search` 3 of 33 calls differ; `tm_min` as max 4 of 43 `tangent_plane`; one
  `nextafter` 16 of 113 `stability`; two swapped model calls in the closure 12 of 14 `solve`. A first plant in `scan` (a sum of
  two terms reversed) was equal by commutativity and was replaced; so no plant covers `scan`.
- F0 PASS. Generator checks 36 PASS, 1 UNMET (`m06_w27_facts`, needs the W27 archive). mypy (`src`, `benchmarks`), ruff clean.
- Test files at the head: 353 run, 349 exit 0. Red: `tests/f6/test_structure_v2.py::test_the_compiler_digest_is_pinned` and
  `tests/test_perf2_reconstruct.py::test_the_canonical_certificate_digest_is_the_bundles_bytes`, both red at order A's head
  too; with the pinned `compiler_sha256` put back both pass. `test_f7_optimize_resume_nlp.py` and `test_opt_job_nlp.py` exit
  5: every test deselected without the nlp environment. 121 files of the list made no recorded call at the base, read none of
  the three modules and are no surface suite: not run at the head.
- `compiler_sha256` 7b22066b (pinned), ff4b3530 (order A), caffdbd1 (now; only `stability.py` of the three is in
  `COMPILER_MODULES`). Pins not re-taken.
- Time, best of 10, alternating, one process, head/base: `stability` 1.001, `tpd_search` 0.999 and 1.000, flash `solve`
  0.9997; `tangent_plane` 0.997 to 1.020,
  `scan` 1.008. One `solve` in `test_contract_v2.py` read 0.73: that test patches `adjacent` in the head's module only.
- Docs anchors by line into `contract.py` (3) and `stability.py` (20) in `docs/derivations/` drifted; dated records, not edited.

## CH08-PIN: the one identity commit (A, B and F7-WO11 joined)

`compiler_sha256` 7b22066b -> ff4f09df. Of the 86 modules of the set three differ from TX's head: `units_v2/compile.py` (CH08-A,
F7-WO11), `units_v2/holdups.py` (F7-WO11), `phase/stability.py` (CH08-B). PERF-2's certificates follow through `model_version`: F1
c21e028c -> d4c328ca, F5D 0d3e0276 -> 11dc2c0e, F4 unmoved. With 7b22066b forced in an export of the joined tree
`tests/test_perf2_reconstruct.py` passes with the old pins (31 passed, 9 skipped), x_sha256 equal on all four.

**Taken again after the review (R1).** The review's repair changes `units_v2/compile.py`: `compiler_sha256` ff4f09df -> 70343f4a, so the
pins are 7b22066b -> 70343f4a, F1 c49f33c1, F5D 6a35a90b, F4 unmoved; the values of the paragraph above were never pushed.

Correction (review, N6): the former lowering was an unnamed 6-tuple with annotated members, not an untyped one.
