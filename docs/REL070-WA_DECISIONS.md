# REL070-WA build decisions (brief `docs/briefs/REL070-WA.md`; note `docs/briefs/REL070-line-0.7.md` section 9)

Append-only.

- **DECISION REL070-WA-1** *W-1: S-8's stream-table expectation moves with ADR 0068's amendment of 2026-12-23.* Before:
  `get_stream_table` of S-2's v2 job had to be refused `construct_unavailable(stream_table:openflowsheet-bundle-v2,
  unassigned)`. That refusal no longer exists: A1 to A4 serve the table and A5 refuses only `transport=True`. After
  (`scripts/slice_e2e.py`, `stream_table_problems`): the installed wheel serves the whole table (not truncated) under
  `st-phase-rule-v2` with `VERIFIED`; its rows are S1 and S2, each with a T and phases; the rows and the document
  `sha256` equal what the source checkout serves of the same job in the same project; `transport=True` is refused
  `unsupported`, `construct_unavailable(stream_table:transport, unassigned)`, `bundle_format`
  `openflowsheet-bundle-v2`, without a table. The four refusal rows, the dormant completion and the `internal_error`
  check are unchanged. JSON numbers are compared exactly: no tolerance. Alternative: compare the T column with FB-04's
  reference; not needed, S-2 judges the same state against it.
- **DECISION REL070-WA-3** *The clause `detail.foundation == "unassigned"` is dropped from the transport refusal.* The
  first full run (at dc0c5ab6e) ended `SUMMARY slice_e2e FAIL 7/8` on that clause alone. It was this work order's own
  addition, carried over from the retired table refusal, whose `detail` had the member; the transport refusal's `detail`
  has `bundle_format`, `explanation` and `job_id` only. A5, the note and the brief fix the code and the message, and the
  message, compared exactly, names `unassigned`. For the reviewer: whether the refusal should carry `detail.foundation`
  as the old one did is a product question, not decided here.
- **FINDING REL070-WA-2** *Q-3: `g8/SYN-001-T06-NET02` does not meet WX-4; W-6 is not built (the brief's stop).*
  Measured at ace13b2a1 through `get_stream_table(transport=True)`, v1 and v2 documents alike, CoolProp unimportable:
  8 stream phases, **0 numbers**. 2 VAPOR phases: `mu`, `lambda` and the three `D_ms` pairs refused
  `record_parameter_missing(A, critical_temperature)` by `transport.kinetic-gas-v1` (SYN-001's fictitious components
  carry no critical constants). 6 LIQUID phases: `mu`, `lambda` `dependency_missing(transport.coolprop-v1, coolprop)`,
  `D_ms` `property_not_provided(syn001, D_ms@LIQUID)`. So WX-5 holds and WX-4 fails; with CoolProp importable it is
  still 0 numbers (the liquid mixtures are refused `transport_mixture_unsupported`). `s11-gp/GP-C1`: 0 numbers too.
  For the design lane, measured the same way on package data only (`benchmarks/m01/components.yaml`):
  `m02/C1-FLASH-F1-M02-v1` as registered converges with 0 numbers (`transport_out_of_domain` in both VAPOR phases);
  the same document at 1.0e6 Pa with the flash at 240 K, which is `tests/x17/test_x17_exposure.py`'s `vapour_bundle`
  apart from the component order, converges with `mu`, `lambda` and 10 of 10 `D_ms` as numbers in S1 and S2, and a
  LIQUID phase S3 refused `dependency_missing` (`mu`, `lambda`) and `property_not_provided` (`D_ms`): it meets WX-4
  and WX-5. No choice is made here.
- **DECISION REL070-WA2-1** *W-6: `wheel_data_check.py --x17` is built as D-4 (amended) says.* Checks: `wheel.built`
  (WX-1), `x17.inputs`, `x17.probes` (WX-2), `x17.packaged_equal` (WX-3), `x17.packaged_numbers` (WX-4),
  `x17.packaged_refusals` (WX-5), `x17.unpackaged_refused` (WX-6), and `x17.control.*`, one per control. A control passes
  only when the set of failing findings, WX-2's clauses included, is exactly the set D-4 names.
- **DECISION REL070-WA2-2** *Additions beside the note's text; none replaces an assertion.* `x17.inputs`: state (a)
  differs from its registered document only in the component order and the specification values, which are D-4's, and
  (b) reads `benchmarks/syn001/components.yaml`. WX-4 and WX-5 also ask that the `D_ms` cells name each of the 10 pairs
  once. WX-6 also asks that the checkout's 18 LIQUID `D_ms` cells are `property_not_provided(syn001, D_ms@LIQUID)`.
- **DECISION REL070-WA2-3** *Control 1 deletes `x17-transport-v1.json` in the item's own venv, after the wheel's probe,
  probes again and writes the file back.* Without that, a second run into the same `--out` would find the wheel
  damaged, because pip does not reinstall a version it has. The path is looked up under `<work>/wheelvenv` only.
- **DECISION REL070-WA2-4** *Two helpers, `_installation` and `_committed_text`, are taken out of `--f1-f3` and `--f2`
  in a commit of their own (103ab4363), so that `--x17` does not repeat them.* Alternative: a third copy. Reversible by
  reverting that commit and writing the copies back into `--x17`.
- **DECISION REL070-FIX-1** *EQ-3 judges the four registered cases by two clauses beside `equivalent`, and names a hollow
  case apart from a lost or gained one* (review M1). `non_vacuous` and `control_fails` are read as the live run computes
  them; no tolerance or case changes. A fifth case that turns equivalent still fails, as before.
- **DECISION REL070-FIX-2** *`--rc DIR` writes `DIR/step17/VS1-AUDIT/vs1-audit.json`* (review S2), the item's own
  directory, as `junit-cases` does; the runner then lists the file under the item's `records`. `--json PATH` stays, and
  the two exclude each other. RP §6.11's command is not edited: it names `--json`, which still works for the early run.
- **DECISION REL070-FIX-3** *The items' texts say what the checks now ask* (`L07-EQUIV`, `VS1-AUDIT`, `L07-LINE`).
  Counts for the two template cases, read in the junit files of run 51290307404: 6 and 1 on each of the four legs, none
  skipped or failed.
- **DECISION REL070-FIX-4** *A-15 is corrected in place, not by a new amendment*: it is of today and in no release. "0.3
  to 0.6" stays in "Migration", which is about the record and not about the line file, and holds: 0.3.0 carried `v17-c2`
  (`docs/reviews/V03-verdicts.md`, row V17; RP §4.4 names no other record for it).
- **FINDING REL070-FIX-5** *One of STAB1's two recorded misses was settled after its manifest.* The review (S5) asks for
  both in the notes. `E-VS1-10.7-ambiguous` is `fail` in `evidence/STAB1/633ac45a...`, but c9807ac9 re-registered the case
  the same day: the expectation was wrong, the case now expects and measures `pass`, and a new `condensing` case gives
  `saturation_ambiguous(V)` (`docs/VS1_DECISIONS.md`). The draft states the miss and what followed. A12 stays a miss.
- **DECISION REL070-FIX-6** *The draft's "two heaters in series" becomes "one recorded test case with a 300 K feed".*
  F6-FIX-F2 and the F6 manifest say "the sheet [controller] case with a 300 K feed"; the finding's "in series" stands
  beside the start of the temperature probe, and neither says that this case is the two-heater one.
- **DECISION REL070-FIX-7** *The eight packages that the entry did not name (review S8) stand in a section of their own*,
  each with one line from its manifest and the visible path; of PERF's five manifests the one with status `tested`.
  Alternative: one table of all packages new since 0.6.0. The others are named in the entry's comments only, which the
  cut may want to make visible.
