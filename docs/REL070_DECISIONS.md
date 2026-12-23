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
