# CH08 decisions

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
