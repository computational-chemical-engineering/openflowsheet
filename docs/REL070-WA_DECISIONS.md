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
