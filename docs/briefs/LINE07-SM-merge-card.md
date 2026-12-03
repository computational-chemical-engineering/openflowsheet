# LINE07 SM: merge card draft (send to hub as DECISION-REQUEST when CI is green on four legs)

Card id proposal: `ofs-line07-sm-merge`. Send only after run 47226279885 (ci, wp/F8 b1bc93d1) reports `success` on
check ubuntu-latest, ubuntu-24.04-arm, macos-latest, windows-latest (plus default-install, identity). codehealth is
informational. Fill in the run id and leg results before sending.

## Facts for the card

- Heads: wp/F4 f7b94617, wp/F5 95b2de9c, wp/F6 647599a9, wp/F8 b1bc93d1 (contains F4, F5, F6 by forward merges SL-21
  and main by 6a0c587b), wp/V17C3 d8bf1962 (4 commits, additive: 276 files under benchmarks/t07 records, evidence/V17C3,
  one derivation erratum, one review, V17C3_DECISIONS; G17 MET 27/30).
- wp/REL060-after (aaa83570) is already an ancestor of main: no merge needed (state file listed it; corrected here).
- Local main is 64 commits ahead of origin/main; main has 3 failing tests in `tests/test_t07_v17_c3_harness.py`
  fixed on wp/F8 (57facc1a). Hence one push at the end, after the F8 merge.
- ADRs 0063, 0064, 0065 Accepted as amended on wp/F8 (card executed 2026-12-03).
- Local `GATE PASS b1bc93d1: 22907 passed, 107 skipped, 226 deselected, 3 xfailed`; F0 9/9; slice_e2e PASS 8/8.

## Notes the user signs with option A

1. **F-5 / CI1-2: the wheel ships `benchmarks/s05/components.yaml`** (hand-written IAPWS-95 water record: CAS
   7732-18-5, formula, molar mass 0.018015268 kg/mol = IAPWS R6-95 `M`). NOTICE's IAPWS block attributes the
   coefficients file `iapws95_coefficients.json`; it does not name `components.yaml`. Signing A ships the record as is.
2. Names that reach main: `v2_compiled`, `F6-compiled-v1`; foundation owner `unassigned` for the v2 stream table
   (typed `construct_unavailable(stream_table:openflowsheet-bundle-v2, unassigned)` in 0.7; a real one is an ADR 0068
   amendment, default 0.8; R2-1).
3. F8-1 not accepted, Q1 open (F8 manifest limitation); F8-SL18d-7's refusal stands for 0.7 (ruling F8-1-2).
4. SL19-5: a project-registered record does not validate on the public route (S-6 erratum; F4 owns it before REL070).
5. S-8 restated by erratum (§12.9: `std.turbine` on `nTP-v1`; dormant inlet), a design-lane restatement with reason.
6. CI1-3: the wheel F2 refusal string is now `construct_unavailable(specification_target:legacy, F6-WO6)`; the 0.6
   line file's WV-5/WV-6 (b) text is stale, for REL070's line file.
7. CI1-1: import cycles material<->methods, material<->phase, registry<->methods/units_v2 (codehealth, informational),
   open for the design lane at the F packages' widening review.

## Action texts (verbatim)

A: "Merge wp/F4 at f7b94617, wp/F5 at 95b2de9c, wp/F6 at 647599a9, wp/F8 at b1bc93d1 and wp/V17C3 at d8bf1962 into main, in that order, each with a merge commit; run F0 (scripts/corpus_identity.py --check) on main after each merge and stop at the first failure; push main once, after the last merge, only if every F0 passed. This includes shipping benchmarks/s05/components.yaml (IAPWS-95 water record) in the wheel and the seven notes on the card."

B: "Do not merge now; first add benchmarks/s05/components.yaml to NOTICE's IAPWS block on wp/F8, run CI on the new head, then file a new merge card; nothing is pushed to main."

C: "Do not merge now; nothing is pushed."

Orchestrator recommends A: the record is the IAPWS molar mass and public identifiers only, and NOTICE already
attributes IAPWS for the s05 data; B costs one more 3 h CI round for a NOTICE line, which can go in a docs commit
after the merge instead.
