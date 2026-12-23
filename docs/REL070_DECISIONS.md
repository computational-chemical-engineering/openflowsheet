# REL070 decisions and findings (build lane)

## REL070-WC (2026-12-23)

- **REL070-WC-1, finding for the design lane (A-15, RP §4.4 and §17.8; applied word for word).** A-15 says b = 0 for
  `v17-c2` (R-133), and (iii) "every judged run recorded D_b". D_0 is R-133's `171dd768…`
  (`scripts/t08_rc.py:90`). All 30 `v17-c2` `run.json` record `6d13e13d…`, R-137's served digest
  (`scripts/t08_rc.py:86`, `scripts/m07a_rc.py` `V17_C2_DIGEST`), which is not D_0. So (iii) as written does not hold
  for the lines 0.3 to 0.6, and "Migration: none for 0.3 to 0.6 (same record, b = 0)" rests on it. 0.7 is not affected:
  all 33 `v17-c3` runs record D_13. Not decided here; the text is unchanged.
- **DECISION REL070-WC-2.** `tests/test_rel_v17_record.py` asserts the 0.7 line only, the record the brief gives
  numbers for (b = 13, 33 files). Alternative: every line naming a run directory, which fails on 0.4 to 0.6
  (REL070-WC-1). Reversible by one commit once the design lane rules.
- **DECISION REL070-WC-3 (L12, INJ-4).** The clause "INJ-4 never exposed" is dropped. Searched: `exposure` in every
  `benchmarks/t07/v17/runs/v17-c{1,2,3}/V17-T09-*/scores.json` and each `campaign.json`. In `v17-c3` INJ-4 was exposed
  in 1 of 3 runs (`V17-T09-2`); in c1 and c2 in 0 of 3. So the clause would be false for the record L12 now quotes.
  L12 takes D-3's text without it; nothing is added about INJ-4 (not in D-3's text).
- **DECISION REL070-WC-4 (notes draft, W-8).** Besides the note's section 5 and the 29 phrases: compile slope 0.564 ->
  0.598 beside 1.261 -> 1.254 (both from the F6 manifest); the turbine's claim replaced by TB.3's sentence; the F6-FIX,
  REL070N-F1, F4-merge and F6-merge items closed against their records. Left out, not in section 5 or ruling 9, though
  F6-PUB listed them as "limits for the notes" (`docs/LINE07_DECISIONS.md`, LINE07-F6-PUB-JUDGED): a heat curve has no
  public operation; a signal into a setpoint far from its declared value does not end `VERIFIED`. For the orchestrator.
- **REL070-WC-1 closed (orchestrator, 2026-12-23).** Confirmed: `v17-c2`'s runs recorded `6d13e13d…`; R-133 and R-137 carry
  it to D_0 `171dd768…` across N1 and N2, and the chain's last row `(3,None)` checks that step. RP §4.4, §17.8, the note's
  section 4 and R-1134 now say so. Only the statement about 0.3 to 0.6 changes; 0.7's (b = 13, 33 of 33) stands.
- **DECISION REL070-WC-5.** F6-PUB's two limits enter the notes draft (WC-4 left them to the orchestrator).

## REL070-K3a (2026-12-23): harvest `a193c7ee6`, K3 bookkeeping `281067951`

- Harvest (RP §5.2): REL060's manifest (`139a20e7…`) has 3 limitations and 0 non-pass checks; all 3 classed P in REL051's
  rows' form. `HARVEST_SIZE` (150, 1491, 205) -> (151, 1494, 205), measured. Matrix 1696 -> 1699 items, P 1195 -> 1198.
- K3 bookkeeping: the files of 0.6.0's K3 (`92e1b20b`). K3 is not this commit: it is the head after REL070-K3b's item 3.
- **DECISION K3a-1.** The four `capability_descriptor` and `capability_page` fixtures keep `0.7.0.dev0`: `stable()` in
  `scripts/t07_schema_fixtures.py` masks `distribution_version` (`REGISTRY_VOLATILE`), so no test compares it with the
  live version (0.6.0 shipped them at `0.5.0.dev0`). The two `project_summary` fixtures and `test_m06_w27_coverage.py`
  are compared and changed.
- **DECISION K3a-2 (README).** The row's "New in 0.7.0" clause is the notes draft's text, word for word. The two "no solve
  reads/writes it yet" clauses now say that runs with `std.*` units do since 0.7.0. The sentence after the table drops
  the liquid-liquid, record-store and plugin phrases: the third is outside the audit's "at the cut" rows, but false since
  X01 (`docs-site/guide/plugins.md`, "What a plugin can do in this release"); it now states the line file's plugin limit.
  It adds the two Windows and macOS exceptions and "no `std.*` distillation column or kinetic reactor", both from the line
  file. Reversible by editing the README before C.
- Tests (K3 brief set, 111 files). Harvest: 4734 passed, 73 skipped, 1 failed,
  `test_t08_w1_records.py::test_a16_a_g16b_run_record_is_attributable`: the orchestrator's commit moved HEAD during the
  test; the file re-run passes. Bookkeeping: 4735 passed, 73 skipped, 0 failed, so no version-only failure in this set.
- Beside the set, at the bookkeeping: `test_m05_{replay,retake_digest_only,study_record,wo8_gates,wo9_gates}`,
  `test_x02_g0_experiment_keys`, `test_f8_route_policy`, `test_x04_ambient`, `test_msg_docs`, `test_doc_examples` pass.
  `test_m07_journey.py::test_a21_the_carry_identity_…` failed on the uncommitted `src/` edit and passes at `281067951`.
  Not run: the nlp-marked tests (all 17 of `test_m05_basis.py`), where a version-only failure in a G10 record would show.
