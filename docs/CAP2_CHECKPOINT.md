# CAP-PILOT-2 checkpoint (engineer 10, 2026-12-21)

Brief `docs/briefs/CAP-PILOT-2.md` (main repo), rules `docs/LINE07_RULES.md`, ruling
`docs/derivations/F6GAP-rulings.md` (§2 GAP-1, §3 GAP-2, A4 §12, A5 §13), decisions `docs/F6GAP_DECISIONS.md`,
**acceptance record `docs/CAP2_ACCEPTANCE.md` (B1-B9 filled at candidate 08851961; re-measured at the merge
candidate e23a708b)**. No STOP open.

## Done (engineer 10)
- **466b5eb4** A5 built: G1.7 against D4 at r 2e-3, xfail gone (DECISION F6GAP-S6-A5; worst 4.679e-9, mutation
  min 3.657e-2, 30 ids = a724106c's, 55 pairs pass). S6 closed.
- **6b7b70a7** paydown (2): `verify/phase_check_saturated.py` (the 4 functions plus `_edge`, `TAU_TM`, `CATEGORY`;
  AST-equal; DECISION F6GAP-B9-P2). F0 PASS, reference PASS, `phase_check.py` nloc 986, `large_file` cleared.
- **74eba913** SC20 count 54 -> 56 (G1.11 consumer missed at 4fca68a0; DECISION F6GAP-10).
- **31f1cadf** B9 re-run logged (MEASURED F6GAP-B9-2): DIFF FAIL 160.30 -> 179.90, all rises accepted (LINE07-F6GAP-B9).
- **08851961** x10g reference and 4 capability fixtures regenerated for the flash:PBETA and matrix moves
  (DECISION F6GAP-11, flagged: found by B8 at 31f1cadf). **Candidate SHA 08851961.**
- Full measurement at 08851961: B1 102 passed; B2 39 passed, G2.9 GP-M1 S2 C2H5OH 0x0.0p+0; B3 7/9, B4 3/4,
  record 65fedc99 unchanged, 9 digests equal; F0 PASS M1-M9; suites 5202 passed 0 failed, x08/x09 160 passed;
  ruff, format, mypy clean; gensweep 37 nonzero all standing (same rows on main 25b46005).

## Done (engineer LINE07-F6GAP-MERGE, 2026-12-21)
- **e23a708b** merge of `main` 907ca69d (CH07 merge 7754d2e3): ADR 0059 F6GAP's Amendment 9 kept, CH07's renumbered 10
  with a merge note; schema `...|F6WO6|F6GAP|CH07)$`; test alternatives in that order (DECISION F6GAP-MERGE-1).
- Re-measure at e23a708b (job `f6gap-merge-m`, 09:45Z to 11:13Z): B1 102 passed; B2 39 passed, G2.9 probe identical;
  B3-B6 record 65fedc99 unchanged, 7 of 9 and 3 of 4; F0 PASS M1-M9 unchanged; suites 5208 passed 0 failed (+6
  CH07 tests), x08/x09 160, CH07-touched suites 952 passed; ruff, format, mypy clean; gensweep 37 nonzero, all
  standing on main 907ca69d; B9 vs main 160.30 -> 179.90 (identical to F6GAP-B9's), vs ba10a9ae DIFF PASS 459.10 ->
  253.70. **Candidate SHA now e23a708b.** Not pushed.

## Next (the orchestrator)
1. Judge B1-B9 on 08851961 (B8 (7) pending: the F6GAP manifest follows the judgment, brief §7 item 5).
2. Read DECISIONs F6GAP-B9-P2 (constants moved with the functions), F6GAP-10, F6GAP-11 (consumers regenerated).
3. Then `reviewer` (the merge resolution is part of its diff), the fix round, manifest plus harvest rows; the merge with
   CH07 is done (e23a708b).

No job running. Scratch in `~/.cache/line07/f6gap-e10/` (cand.sh, cand-b/, cand/gensweep-main.tsv, probe/g2_9.py); the
temporary detached main tree is removed.
