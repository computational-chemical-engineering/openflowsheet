# Reviewer brief: W3 (Seider VCM + row-5 panel), the pass before the merge

Design lane, `reviewer`. **Do not spawn sub-agents yourself.** Rules: `docs/LINE07_RULES.md` (read it first).
Read narrow (`grep -n`, `sed -n`); about 200k context. Report at most 30 lines (200-300 words).

The first W3 review (`docs/reviews/W3-review.md`, 773aa1a5, at e17c49e4) covered rounds R1 to D4-1; its M1 was fixed
by W3-RV-1 (`docs/W3_DECISIONS.md` line 901) and S1, S2 closed (LINE07_DECISIONS on main, grep `W3-review-judged`,
`W3-RV-1-judged`, `W3-D4-2-judged`). **This pass covers what came after e17c49e4**: W3-RV-1, W3-D4-2, W3-D5-1, the
merges of main (MM to MM5), W3-A2, the reacting units (WO2a, WO2b, WO2c), HR1, the βP state point (WO3a-R, WO3c),
the separator and the heaters' T mode (WO3b, S2-WO, S3-WO), the case (WO6 to WO6d), the wheel (WO7), S4-WO, the close.

## What is under review

- `wp/W3` at **484c0374**, worktree `/home/eajfpeters/Code/OpenFlowsheet/.claude/worktrees/w3` (read-only for you).
  main a4c82ef6 is merged in (W3-MM5), so `git diff a4c82ef6 484c0374` is W3's whole contribution: `src/` 40 files,
  +4235 / −415 (largest: `application/v2_compiled_run.py` 834, `registry/builtin/std.json` 619,
  `verify/phase_check.py` 408, `phase/multiphase.py` 329, `std/conversion_reactor.py` 326 new,
  `std/component_separator.py` 296 new, `material/model.py` 288, `application/v2_instances.py` 228,
  `phase/contract.py` 210, `phase/flash.py` 147, `numerics/newton.py` 130, `verify/v2_certificate.py` 115).
- Manifest `evidence/W3/20dd603f58ee51ae7ac57d3a3d54d42ec74c4edb/manifest.json` (`tested`), ledger beside it.
- Authority: `docs/derivations/W3-round1-rulings.md` §16 (HR1, line 980), §17 (βP state point, 1205), §18 (R5, 1453),
  §19 (F1, 1621), §20 (S2, 1807), §21 (S3, 1980), §22 (S4, 2217); `W3-seider-vcm-registration.md` (the VCM
  assertions and Table 2.7 tolerances); ADR 0065 Amendment 9 (rows 1-5); ADR 0059 Amendment 7 (`W3` id). Build log
  `docs/W3_DECISIONS.md`; the index of every order with its judged entry and closing commit is its last section
  (`## W3-CLOSE`, line 2612). The orchestrator's judgements: `docs/LINE07_DECISIONS.md` on main, `grep -n "W3-"`.

## Measured (orchestrator's numbers, from the judged entries)

W3-MM5 at 484c0374's parent line: ruff check and format clean (1705 files); mypy 0 errors (527 files) after
W3-MM5-7; F0 PASS; `coverage_matrix --check` 54 admitted / 54 VERIFIED; `registry_builtin --check` clean 97;
VCM VERIFIED on the wheel, replay A18 identical (WO7); ledger at 20dd603f verified/identical; harvest
(138, 1393, 194). Code health `codehealth diff --base main`: 1830.30 -> 1934.20 (+103.9, all W3's own).

## Rule on each (one ruling per item: sound / must-fix / should-fix, with file:line)

1. **Phase logic and Jacobian consistency.** The βP state point (WO3a-R, §17; DECISIONs W3-WO3a-R-3, -4, -6 at
   lines 1701-1712; A7's worst re-opened difference 2.46e-7 at stream 7, line 1680), the claimed opening at a β edge
   (S2-WO, §20; W3-S2-F1 line 1957), the K03 §5.3 (e) pinned components (S4-WO, §22.7, lines 2325-2380; restated with
   the S4-a′ restriction, register R-1123). Do residual and Jacobian describe the same function at the same state on
   every path that pins, claims or re-opens a phase? Q-S2-2's premise: β₁₂ is a bubble edge and no dew edge with
   C_active > 1 occurs in the case; is that checked by a test or only asserted?
2. **The certificate and the verifier.** HR1-WO (verifier reads held roots on their branch, §16.6; W3-HR1-WO-2
   line 1571; HR1-Q2: 21 G2 pairs in `_early_union`, lines 1580-1592); WO3c's β rows (W3-WO3c-3, line 1743, 1772);
   the reacting units in the certificate (W3-WO2c-3, -5, lines 1354, 1368: does a check (7) miss grade UNVERIFIED as
   Am. 9-5 says?); the separator's dormant ĥ_I against W4-F3's +0.0. Is the verifier still independent of the
   solver on each new path?
3. **New units.** `std/conversion_reactor.py`, `std/component_separator.py` and the heaters' T mode against Am. 9
   rows 4, 5 and §21: the four delegating separator rows `limitation`; the admission verdict change on the four
   triples (separator x coolprop, iapws95, pr-c1, wilson; Q-S3-2 default accept, Q-S3-3 Wilson's untyped TP
   failure, line 2105); DECISIONs W3-WO3b-1..-5 (lines 1863-1953); W3-S3-WO-2 (`std/__init__.py` debt +1.0, 2135).
4. **Merges of main.** W3-MM5-1..-3 (conflict resolutions in `methods/native.py`, `material/model.py`,
   `phase/multiphase.py`, lines 2530-2549), W3-MM5-5 (`provides_moved_by` in the PERF-2 reconstruct, the stale
   proof, 2570), W3-MM5-7 (`v2_compiled_run.__all__` for mypy, 2588). Did any resolution change a number on main's
   side (F0 says no; read the resolutions)?
5. **The verification itself.** The case test (WO6c, WO6d: DECISIONs W3-WO6d-1..-4, lines 2434-2450; A13 against
   Table 2.7, A17's negative control) and the wheel (W3-WO7-1..-6, lines 2475-2501): do they test the registered
   criteria with independent expectations, or reproduce self-generated outputs? Name any strict xfail that hides a
   pass and any re-pin not traced to a ruling (COMPILER_SHA256_PIN f120257c and registry_sha256 e7f88dc5 per
   corrigendum LINE07-W3-S3-WO-1; W3-MM5-4).
6. **Code health.** +103.9 over main (W3-WO3a-R-6 +27.9; `v2_compiled_run.py` +4.0; the W3-CLOSE rows tagged
   "neighbourhood"). Is any of it a structural problem that must be fixed before merge, rather than CH07's paydown
   after it (CH07 restructures multiphase.py, phase_check.py, v2_certificate.py, v2_compiled_run.py,
   material/model.py once W3 is on main)?

## Deliverable

`docs/reviews/W3-review-2.md`: verdict (merge-ready yes / yes after must-fixes / no), must-fix, should-fix, one
ruling per item above, what the review did not establish. Commit it on **main** (`/home/eajfpeters/Code/OpenFlowsheet`,
docs-only, named path, message `docs: W3 review 2`, trailers `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`
and `Claude-Session: https://claude.ai/code/session_015Acof1nLKMy3Lsg6MpcJUZ`). Do not edit wp/W3. Never set
`reviewed`. Targeted runs only (`PATH=/home/eajfpeters/Code/OpenFlowsheet/.venv/bin:$PATH PYTHONPATH=src:.`,
`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1`, cwd the w3 worktree, no commits there).

## Out of scope

Rounds R1 to D4-1 already reviewed (unless a later order changed them), the card texts, PERF-VCM, CH07, X10G, style.
