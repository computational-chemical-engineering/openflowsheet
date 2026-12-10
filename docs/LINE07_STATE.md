# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-05: SM merged and pushed 12-04; origin/main e9bf708f; main local ahead by docs commits)

- 0.6.0 released, line closed in LINE06. 0.7 work on worktrees f4, f5, f6, f8 (heads **wp/F4 f7b94617, wp/F5
  95b2de9c, wp/F6 647599a9, wp/F8 b1bc93d1 (pushed)**, each carrying its `tested` slice manifest; forward merges F4->F5->F6->F8
  done in SL-21, rulings SL-21-R1..R3) and v17c3 (wp/V17C3 d8bf1962). Only wp/F8 pushed (2026-12-03). main (local) is ahead of
  origin/main (0c9774ad and later, unpushed).
- main merged into wp/F8 at 6a0c587b. wp/F4, F5, F6 do not have main; at SM they merge into main first, then wp/F8.
- **Known defect on local main:** 3 tests in `tests/test_t07_v17_c3_harness.py` fail on main since 0c9774ad; fixed
  only on wp/F8 (57facc1a). Do not push main before the F8 merge brings it.
- **Known on wp/F6 alone:** `test_v03_semantic_roles::test_a31_a` fails; fixed on wp/F8 (340ad118, SL-20 ruling 1).
  Closed on main when wp/F8 merges after wp/F6 (one push at the end).
- **Slice complete; SX PASS 2026-12-03 at 0b70bfd2 (8/8, surface 2544 passed); line notes 9f74219c.** SL-18e (G11 miss) -> ruling SL-18-R2 (a3304391) -> SL-18f PASS; SL-19 harness
  `scripts/slice_e2e.py` + SL-19b PASS (water record packaged); SL-20 review `docs/reviews/F6F8-slice-review.md`
  (yes after must-fixes) -> FR1 (bc9cb3f8) + FR2 (eca9f965) PASS. At eca9f965: `SUMMARY slice_e2e PASS 8/8`, F0 9/9,
  battery 4566 passed 0 failed. FB-04 G17 strings: model_version FSR2-4dc08514026c@af8e16b7..., structural
  44c3dc5f, R0 71b6cdde, state b77e8241 (moves registered and decomposed; `docs/F8_DECISIONS.md` FR2).
- Register next free R-1083; surface links up to c_17 (no served digest moved in SL-18e..FR2).
- v17-c3: V0, V0r, V1 met; V2 G17 MET (27/30).
- Running (2026-12-10): **F5-WO2b-4b** (sonnet-implementer, brief `docs/briefs/LINE07-F5-WO2b-4b.md`, base 78c6ebe7, battery tag f5-wo2b4b, log `~/.cache/line07/f5-wo2b4b.log`; basis 360 K + entropy_flow request per rulings LINE07-F5-WO2b4-F1/-F2). On its report: judge C1-C3 (expect 50/55), log, then write WO2b-5 (Sonnet close-out: 5.6 de-admission, matrix table write, FINDINGS, `test_check_on_the_builtin_registry`, identity, G8 G9 F0; the pr-c1 liquid triples per card ofs-line07-prc1-liquid-2 once signed). F5-WO2b-4 judged (78c6ebe7; C2 43/55, two STOPs ruled). **Card ofs-line07-prc1-liquid-2** sent to hub 12-10 (options 2 de-admit (recommended), 3 pure-NH3 liquid; default until signed: named misses under F5-WO2). F5-WO2b-3b judged (c8c15719; LINE07-F5-WO2b3b-judged; grid falsifier no). Finding LINE07-F5-WO2b3b-F1 (coverage pre-check covers feed states only, not unit outlets) -> design batch with X08-R11-Q1. Before: **F5-WO2b-3a judged** (wp/X08 0482a069; LINE07-F5-WO2b3a-judged: C1-C3 PASS, C4 two stale tests). **Next action (after the reset): write and launch the 3b brief** (`docs/briefs/LINE07-F5-WO2b-3b.md`, opus-engineer, base 0482a069, template 3a's brief; battery copy `~/.cache/line07/f5-wo2b3a.sh`, tag f5-wo2b3b): the 17 composed rows run and logged (now 15 UNVERIFIED, 2 FAILED: wilson compressor `isen`, wilson heater `stream_point.O1`: diagnose), R6 decanter on wilson (miss = STOP), R9 wall time (<= 10x cubic.pr-v1), the part-c grid (24 points, falsifier a signature without VAPOR), re-target `test_more_than_one_component_is_refused`; `test_check_on_the_builtin_registry` stays failing until WO2b-5. Then WO2b-4, WO2b-5. Before: F5-WO2b-1 PASS (6ab05011; LINE07-F5-WO2b1-judged, rulings -G2, -R4). **F5-WO2b-2 PASS** (wp/X08 577b7944; LINE07-F5-WO2b2-judged, ruling LINE07-F5-WO2b2-tm; compiler_sha256 da69bdef, registry_sha256 90b72525; pytest 5018 passed). **Next action: write the F5-WO2b-3 brief** (`docs/briefs/LINE07-F5-WO2b-3.md`, opus-engineer, base 577b7944; template `docs/briefs/LINE07-F5-WO2b-2.md`): note 5.2 `provider_opening`, 5.3 last bullet (`flash()` :133 -> `delegated_flash`, `native_flash` protocol), 5.4 `MaterialModel` (`_flash` :582, `_face_provider` at :536, :629, :798, :919, :955), `compile/structure_v2.py` COMPILER_MODULES += delegated_face; acceptance G5, G6, the 17 cases run and logged (wilson 11; pr-c1 feed, heater, mixer, sink, splitter, valve), R4 test per ruling LINE07-F5-WO2b1-R4 (wilson PH with one z_c = 0 flashes finite; PS refused typed), R6 decanter-on-wilson measure (miss = STOP), R9 wall time per case (<= 10x cubic.pr-v1); battery copy `~/.cache/line07/f5-wo2b2.sh`, tag f5-wo2b3; matrix may now rise (expect composed rows to move from flash:multicomponent misses; G8's 50/53 only after WO2b-5). Then WO2b-4 (verifier, G7; WO2b-2 finding open_tracking), WO2b-5 Sonnet. Before: **F5-WO2a PASS** (wp/X08 652164de; LINE07-F5-WO2a-judged2; matrix 33/55; compiler_sha256 3b056009, registry_sha256 90b72525, FB-04 R0 91b5236f / model_version @5a8e91b5 / structural 9ef09791). Design note `docs/derivations/F5-WO2b-design.md` adopted (LINE07-F5-WO2b-adopt). **Next action: write the F5-WO2b-1 brief** (`docs/briefs/LINE07-F5-WO2b-1.md`, opus-engineer, base 652164de): `methods/delegated_face.py` per note section 5.1, `tests/f5/test_delegated_face.py`, acceptance G1, G2, G3 (note section 7) + battery (copy `~/.cache/line07/f5-wo2a.sh`, tag f5-wo2b1, diff base 652164de; expect matrix 33/55, matrix=1 standing). Then WO2b-2 (phase service, G4, G6), WO2b-3 (route, G5, G6, the 17 cases, plus the pr-c1 grid for part c: 24 points, falsifier = a signature without VAPOR), WO2b-4 (verifier, G7), WO2b-5 Sonnet (`requires vocab:s:1` on compressor/turbine, matrix, FINDINGS, identity; G8 50/53, G9, F0). If part c finds no liquid, card prc1-liquid returns with options 2, 3 (note section 6). Card texts for ADR 0065: D1 `carried` amendment (note section 4 Q5 (a)), R2 de-admission; ADR 0064: R8 sentence. Reviewer items: F5-WO2a-1..3. X08-WO4 STOP parked (Q0-Q3, LINE07-X08-WO4-park). R-1084 on main; next free R-1085. Perf finding LINE07-X08-WO3a-F1 for the reviewer. **NEXT after F5-WO2: F5-WO2 (owns 23 matrix misses + pr-c1 grid re-measure; before X08 close-out); close-out; X08 reviewer (round 3 OQ 1-3, round 4 OQ-R4-1..3, WO2c2 DECISIONs 1-4, WO2d DECISIONs 1-5 + C>=2 guard note, X08-R11b's out-of-list files, WO2 DECISIONs X08-WO2-1..3, X08-WO2b-1, LINE07-X08-R10-FB04).**

## Order and gates (pass criteria fixed before the run; the orchestrator judges each, a miss is recorded as a miss)

| # | Step | Who | Pass criterion |
| --- | --- | --- | --- |
| V0 | v17-c3 registration: tasks re-registered on the 0.6 surface, references, threshold, session count, model pin, preflight | specifier | one committed registration (T07 spec amendment) with numbered assertions; every 0.6 surface addition (roadmap 0.7 V17 bullet) either covered by a task or excluded with a reason; register entries |
| V0r | the registration reviewed for executability (fixtures exist, oracles computable) | reviewer | no open must-fix |
| V1 | the billed campaign at v0.6.0 | engineer (runs), the user (card: sessions, model, spend) | card VERIFIED before the first session; preflight all pass; records committed unedited with SHA256SUMS |
| V2 | G17 on v17-c3 | verdict | MET or NOT MET recorded; no carry |
| P4, P5, P6 | premise checks of ADR 0063, 0064, 0065 against main after 0.6 | orchestrator (recon for location) | a table in the log with 0 unresolved rows, or a STOP to the design lane |
| SL | slice work orders SL-01 to SL-21 (`docs/derivations/LINE07-slice.md` §4) | specifier SL-01; Sonnet SL-02, 19, 21; Opus the rest; reviewer SL-09, 16, 20 | each work order's acceptance as in §4; F0; surface suites; reviews with no open must-fix |
| SX | slice exit at `wp/F8`'s head | orchestrator | S-1 to S-8 PASS with §5's numbers |
| SM | slice milestone | the user (cards), orchestrator | ADR 0063/0064/0065 acceptance card VERIFIED; CI `success` on four legs at `wp/F8`'s head; merge card VERIFIED; `wp/F4`, `wp/F5`, `wp/F6`, `wp/F8` merged in that order; F0 PASS on `main` after each |
| W2 | decanter (§7) | specifier X08; Opus; reviewer per package at its end | the decanter `VERIFIED` and replayed from the wheel; E-F5-3, -4, -5, -10; E-F6-9, -10 |
| W3 | Seider VCM (§7) plus the row-5 hard-case panel | specifier (row 5, Seider); engineers | Table 2.7 within the registered tolerances; the panel's registered criteria |
| WT | tail (§7) | as each package | every remaining E-F4, E-F5, E-F6 exit; manifests `tested` in full |
| Xs | specifier passes for X09, X08, X17, X11 rest, PrISMa; then their WOs; X10 gaps; X01 | specifier, engineers | each item's registered exits; F0 |
| per pkg r, m | reviewer pass; ADR acceptance card; CI; merge card; merge; F0 on main | reviewer, the user | no open must-fix; card VERIFIED; CI `success` on all four legs; F0 PASS |
| R | REL070: line file 0.7 (specifier), K3, J, C, RC, verdict, ledger, H1, step 18, merge straight to main, dry run, dispatch | rel050 order | step 18 `v0.7.0 tag may be proposed: YES`; release run `success`; PyPI approved by the user |

Critical path (LINE07-slice §8): SL-02, 05, 07, 08 -> SL-10, 13 -> SL-15, 17 -> SL-18, 19 -> SX, SM -> W2 -> W3 ->
X10, X08 rest -> REL070. Lane B beside it. At most two agents. Reviewer passes: three at the slice (F4; F5; F6
with F8), one per package at its widening end.

## Next action (2026-12-06)

1. **W2 in progress (2026-12-05).** All W2 WOs on `wp/X08` in `.claude/worktrees/x08` (head aa86aa48, not pushed;
   battery 3935 passed 0 failed 0 xfailed, `~/.cache/line07/x08-w2a3.log`). Done and judged: X08 registration
   (c15a5a25; `docs/derivations/X08-decanter-registration.md`, its §12 = WO table), F4-WO5, F4-WO5b, F4-WO5c, F5-W1,
   F5-W2a, F5-W2a2 (flash wiring at any C, seam fixed), restart ruling (architect, `docs/F5_DECISIONS.md` section
   `## F5-W2a3 ruling (restart)`, 9bd65d5c), F5-W2a3 (R1 trial order, R2 settle, n = z; X08.A6 closed). Every step
   in `docs/LINE07_DECISIONS.md` (2026-12-04/05 entries). Orchestrator battery script (rewrite if the scratchpad is
   gone): registry/records/coverage `--check`, ruff, pytest on tests/f4 f5 f6, test_f1_*, test_f3_*, test_f8_*,
   test_t07_*, test_t08_w2_*, test_m07a_surface_chain.py, slice_e2e, F0; PATH main .venv, PYTHONPATH=src, cwd the
   worktree, through `.claude/skills/line07/run.sh`.
   F5-W2a4 PASS (f247c45d; Q4.A7-A9, A11; Q5.A10 (a) attempt half strict xfail = F5-W2a4-1) and F5-W2a5 PASS
   (de5a01f4; Q4.A10, confined `FLUID(water)` chain; battery 3954 passed 1 xfailed 0 failed, `~/.cache/line07/x08-w2a5.log`).
   F5-W2b PASS (ca2408bd; TV, PBETA, TBETA, X08.A10-A12, A13 solver half; battery 3962 passed 1 xfailed 0 failed,
   `~/.cache/line07/x08-w2b.log`; findings F5-W2b-F1, -F2 parked).
   Brief each W2 WO narrow: W2 agents ran 146-265k against 150k caps (W2b 172k).
   F5-W2c PASS (wp/X08 7e5b4f8c incl. the orchestrator's ruff fix of x08_reference.py; Q9 route now VERIFIED;
   X08.A13 verifier half moved to F5-W4 by DECISION F5-W2c-2; battery 3968 passed 2 xfailed 0 failed,
   `~/.cache/line07/x08-w2c.log`).
   F5-W2c2 PASS (wp/X08 5bdfa971; implicit_rows confined + TV/PBETA/TBETA, refusal owners; battery 3973 passed
   2 xfailed 0 failed, `~/.cache/line07/x08-w2c2.log`). Per-slot output names and F5-W2b-F1 in the parked batch.
   F5-W2d PASS (wp/X08 28e02927; pure-solid chain, Q8.A3; X08.A15 strict xfail on finding F5-W2d-F1, battery 3982 passed 3 xfailed 0 failed, `~/.cache/line07/x08-w2d.log`).
   F5-W2d2 PASS (wp/X08 3a3af463; Q8.A7 adsorbed slot at TP, dormancy, role conflict via `labels.confined_components`;
   kinetic heater strict xfail F5-W2d2-F2; battery 4559 passed 1 deselected 4 xfailed 0 failed, `~/.cache/line07/x08-w2d2.log`).
   **F5-W4 split (DECISION 12-05): W4a verifier at C > 1 + X08.A13 verifier half (brief
   `docs/briefs/LINE07-F5-W4a.md`, 1dd0511c), then W4b indicators at C > 1, Q5.A8, Q5.A9, E-F5-7.**
   F5-W4a PASS (wp/X08 fe5006be; C > 1 phase_check, X08.A13 verifier half; battery 4569 passed 3 xfailed 0 failed,
   `~/.cache/line07/x08-w4a.log`; C2's negative-amount mutation fails two rows: brief's criterion ill-posed, logged).
   F5-W4b PASS (wp/X08 504df764; tracked ι at C > 1, Q5.A9 (a)-(d), E-F5-7; battery 4578 passed 3 xfailed 0 failed,
   `~/.cache/line07/x08-w4b.log`). Q5.A8 at C > 1 not built (F5-W4b-F2): it joins F6-W4b's acceptance.
   **F6-W4b split in three (DECISION LINE07-W4b-split).** F6-W4b1 PASS (wp/X08 e9c1395f; zero-flow swap at attempt
   level, generator `scripts/zero_flow_coverage.py`; battery 4596 passed 3 xfailed 0 failed, slice 8/8 on rerun;
   `compiler_sha256` 045418ae). Findings routed (LINE07-W4b1-routing): F3 per-trial dormancy screen -> W4b2; F1 sheet
   C4 (dormant point not evaluated) + std.feed/turbine E-F6-9 -> W4b3; F2 -> design-lane batch.
   F6-W4b2 PASS on probes (wp/X08 776c1975, + 7552dc52 notices.md; router, `phase_routing` coordinate, screen;
   battery 4639 passed 1 failed fixed by re-pin, spot 333 passed). Compiled routing refused at C > 1 (no per-component
   phase amounts in point outputs): DECISION LINE07-W4b2b.
   F6-W4b2b judged (wp/X08 1383c9ca): C1, C3-C5 PASS, C2 + battery MISS (context cap); finding F6-W4b2b-F1 -> W5b.
   F6-W4b2c PASS (wp/X08 75bf3ef8; C2 MG-LL through compiled units; battery 4648 passed 3 xfailed 0 failed,
   `~/.cache/line07/x08-w4b2c.log`). **F6-W4b3 done (2026-12-05), wp/X08 head ca59de2b**: W4b3a PASS (C4 dormant points, no-read per opening, Q5.A8 at C > 1); W4b3b MISS -> architect ruling ef16d364 (`reopen` hook, R2, R3; `docs/F6_DECISIONS.md` `## F6-W4b3b ruling`); W4b3c (hook built; C1, C5 PASS) + orchestrator re-pin 5a990e1d (LINE07-W4b3c-repin); W4b3d PASS on C1-C4, C6, C7 (battery 4665 passed 7 xfailed 0 failed, `~/.cache/line07/x08-w4b3d.log`; T_seed fallback, E-F6-9 on std.feed/sink/turbine). **Parked for the X08 design-lane round (LINE07-W4b3c-park):** ESCALATION F6-W4b3c-Q1 (a warm start from a dormant root is singular: a spec-pinned inlet flows while the outlet amount lags at +0.0, empty ĥ column; blocks Q1.A9 (b) C3 and FB-04 C4) and finding F6-W4b3c-F1 (Q1.A9 (b) 1.3e7 floor: no store carries water's formation enthalpy); label-kept mutation `LINEAR_SOLVE_FAILED` not a domain refusal (strict xfail). The user may ask for an architect ruling now instead. **Q1.A9 (c) not done** (W4b3d C5): needs a v2 probe with a `phase_inactive` form and `phase_outlet` kind on h_mass; goes with W5b. **F6-W5b split in six (DECISION LINE07-W5b-split): W5b-1 sheet method + F6S.A1 + valve + splitter; W5b-2 mixer, heater; W5b-3 pump, compressor; W5b-4 flash; W5b-5 F6-W4b2b-F1 + Q1.A9 (c) + E-F6-7; W5b-6 E-F6-4, -13, full §4.10.** W5b-1 judged 2026-12-06 (wp/X08 9524c7b4): C1, C3, C6, C7 PASS; C2 partial (FEED-1 UNVERIFIED by finding F6-W5b1-F1); C4, C5 MISS (cap). Split amended. W5b-1b PASS (wp/X08 a5d7770e; splitter, E-F6-9 valve/splitter; finding F6-W5b1b-F1 copy-row ulp parked). W5b-1c judged (wp/X08 e37ffc18): C1, C3-C5 PASS, C2 MISS (dormant certificate row; ruling LINE07-W5b1c-F1). W5b-2 split (LINE07-W5b2-split): W5b-2 judged (wp/X08 8caaf801; mixer, heater duty PASS; C1 MISS: check (8) on declared rows, finding F6-W5b2-F1). W5b-2b judged (wp/X08 772b0de5): C1, C4-C6 PASS, C2/C3 quality mode MISS (finding F6-W5b2b-F1: no βP point, to W5b-4's design question); F2 route derived targets -> W5b-6; F4 pure-component phase check -> W5b-3 brief. CERT-1 judged (wp/X08 ac80496e): CF-1, CF-2, CF-4..CF-8 PASS; CF-3 MISS as written, amended (LINE07-CERT1-CF3, reviewer to read); battery rerun green (4757 passed). Parked: F6-CERT1-F2 (F6-compiled-v1 label tolerance), F6-W5b2b-F1 (βP point, with W5b-4), -F2 (route derived targets, W5b-6), -F3 (ulp, with F6-W5b1b-F1). Certificate ruling LINE07-F6-cert adopted (`docs/derivations/F6-certificate-forms-ruling.md`; CERT-1 forms next after W5b-2b, CERT-2 routing first in W5b-4; its §9 ADR 0065 D11 text rides on the ADR card) (run route at C > 1: F6-W5b1-F1 `split` phase check, F2, F5 `_start`; lift `_topology` C > 1 for unrouted units). W5b-3 PASS (wp/X08 2588d76a; pump both work models, compressor, F6S.A7-A9, A11, E-F6-9; battery 4784 passed 12 xfailed 0 failed, `~/.cache/line07/x08-w5b3.log`; F6-W5b3-F1 route text parameter -> W5b-6; F6-W5b3-5 `single` exemption -> design batch). **W5b-4 split (LINE07-W5b4-split; F6-W5b2b-F1 does not gate it, LINE07-W5b4-F1).** F6-W5b4a judged (wp/X08 4bbfca63; `std.flash` registered, C1 solve PASS, rest MISS at the cap; compiler_sha256 66c96a43; F6-W5b4a-1..3 for the reviewer). F6-W5b4a2 PASS (wp/X08 b7635ae6; W5b-4a C1-C8 met; battery 4798 passed 16 xfailed 0 failed, `~/.cache/line07/x08-w5b4a2.log`; compiler_sha256 51efffd4; F6-W5b4a2-2, -3 for the reviewer). CR gates amended (LINE07-W5b4b-gates: F6-W5b2b-F4 blocks pure-B VERIFIED; CR-1b at FLS-1 added). F6-W5b4b (CERT-2) PASS (wp/X08 e961d4d1; battery 4819 passed 14 xfailed 0 failed, `~/.cache/line07/x08-w5b4b.log`; E-F6-10 (e) fixed to PR-LL W/H by the orchestrator, LINE07-W5b4b-ho). **W5b-4 done.** **Before X08-WO2:** finding F6-W5b4b-F1 = F5-W2a2-3 (per-slot `<slot>.n`/`.h` of a `single` method's chain; material/, design-lane first) blocks `std.decanter` on PR through the route. F6-W5b5 judged (wp/X08 6dde4d56 incl. orchestrator DECISION LINE07-W5b5-Q2, phase_outlet seed over the phase's own amounts): Q1.A9 (c) count 0, SAME, bitwise; the (c) mutation's count/refusal strict xfail (F6-W5b5-F1, no downstream reader); E-F6-7 not met (F6-W4b3c-Q1, -F1, F6-W5b5-F1 to the design batch); battery 4821 passed 16 xfailed (`~/.cache/line07/x08-w5b5.log`), after Q2 f5/f6/f8 958p 15x, surface 2545p, F0 PASS. **F6-W5b6 split (LINE07-W5b6-split, amended LINE07-W5b6a-routing).** W5b-6a judged (a69c7e99; 11/50). W5b-6b judged (wp/X08 77c724e8): CYC fixed, E-F6-13 PASS, D2 registry rule (compiler_sha256 ff426b42); WM escalated (F6-W5b6b-Q1). **E-F6-4 case half 15/50**, 35 misses: F5-WO2 23, WM 4, POL 4, NL 2, F6-W5b4b-F1 1, F3 1. **W5b done (2026-12-07):** W5b-6c PASS (wp/X08 148aef39): E-F6-9 met (`zero_flow_coverage --check`, CI test), E-F6-13 met, E-F6-4 mutation half met, case half 15/50 (35 traced: F5-WO2 23, rest the batch). X08 design batch ruled (`docs/derivations/F6-X08-batch-rulings.md`; rulings 2-12 adopted LINE07-X08-adopt; ruling 1 adopted with A1-A4 after the check `docs/derivations/F6-X08-ruling1-check.md`, LINE07-X08-R1-adopt; A5 = X08-OQ10). X08-R3 judged (wp/X08 650e8ed5): C1-C4 PASS (POL 4/4 VERIFIED, **matrix 19/50**), C5 MISS (slice 7/8: S-8 dormant row now completes; DECISION LINE07-X08-R3-S8 moves it to a completion check, R1 step A). X08-R1 judged (wp/X08 c707c87b): C0-C5 PASS (slice 8/8, zero-flow judged 52 failed 0, FB-04 warm Q1.A9 (b) count 0, registry c6a17144), C6 MISS: 4 label-ulp tests = ESCALATION X08-R1-Q1, carried to R9 by DECISION LINE07-X08-R1-Q1 (ruling 11 covers it). X08-R9 PASS (wp/X08 3037e132; settle pass, X08-R1-Q1 closed; battery 4897 passed 12 xfailed 0 failed, slice 8/8, matrix 19/50, `~/.cache/line07/x08-r9.log`). X08-R2 PASS (wp/X08 aae728dd; Q1.A9 (b) on the `water_with_formation` store, ĥ_S1 -1.5858e7 J/kg, mutation EVALUATION_ERROR at the opening (DECISION X08-R2-1: ruling's form, no `out_of_domain` token); (c) counted xfail deleted; **E-F6-7 met, 21 tests**; battery 4903 passed 9 xfailed 0 failed, slice 8/8, matrix 19/50, `~/.cache/line07/x08-r2.log`). X08-R4 PASS (wp/X08 9b3fcd88; channel built, readers switched, 270/270 solves bitwise, compiler_sha256 f4e05107, matrix 19/50; E-F6-10 (e) route CONVERGED but FAILED on X08-R4-F1/F2 = **X08-R4-Q1, design lane, blocks X08-WO2 on PR**, DECISION LINE07-X08-R4-park). X08-R5 PASS (wp/X08 528ec6bb; choice parameter string, pump coverage `work_model`, matrix 20/50; finding X08-R5-F1 coolprop pump coverage p_spec 1e7 outside [100, 5e6] Pa -> design batch; STOP X08-R5-S1 resolved LINE07-X08-R5-S1). X08-R8 PASS (wp/X08 015276cd; ruling 9 dispatch; F6-W5b2b-F4 closed; battery 4922 passed 8 xfailed 0 failed, `~/.cache/line07/x08-r8.log`; X08-R8-1, -2 for the reviewer). X08-R7 judged C3b (ce13b94b, ESCALATION X08-R7-Q1). X08-R6 judged no-LIQUID (4b2a4b50). X08-R10 PASS (674961b9; FB-04 PR-water correction accepted, LINE07-X08-R10-FB04, for the reviewer); X08-R13 PASS (c1127618). X08-R12 PASS (a4593e89; matrix 22/50; compiler_sha256 8324c336, LINE07-X08-R12-judged). X08-R11 STOP at step 1 (pre-check found 11 violations, not 1): split, LINE07-X08-R11-split; ESCALATION X08-R11-Q1 (pressure difference vs absolute; ruling 2 infeasible against wilson-ig-v2's P domain) parked for the next design round, text 7-11 held off the ADR card. X08-R11a PASS (wp/X08 5ef1fc19; matrix 23/50; registry_sha256 fd675c6b; LINE07-X08-R11a-judged). Round 2 (R10-R13) done. **NEXT: write the X08-WO2 brief (`std.decanter`; X08 registration `docs/derivations/X08-decanter-registration.md` §12 WO table; check which parked findings still block it: F6-W5b4b-F1 = F5-W2a2-3 per-slot chain outputs (round 2 ruling 1 / X08-R10 may have closed it: grep `docs/F6_DECISIONS.md` on wp/X08), X08-R11-Q1 does not block), base 5ef1fc19, opus-engineer; then X08-WO3, WO4, close-out, reviewer.** Design batch now holds X08-R11-Q1 (pre-check: pressure difference vs absolute; ruling 2 infeasible vs wilson-ig-v2 P [3e4, 2e5]; WIP `~/.cache/line07/x08-r11-scratch/precheck-wip.patch`; text 7-11 held off the ADR card). Was: write and run X08-R11 (Sonnet; round 2 ruling 2 §2 lines 89-117: pump p_spec 2.0e6 Pa for every method, domain pre-check in `coverage_matrix --check`; matrix 23/50 expected); then X08-WO2.** Card ofs-line07-prc1-liquid VERIFIED A 2026-12-08: X08-R11b renames the pr-c1 liquid triples' finding to F5-WO2; F5-WO2's acceptance carries the grid re-measure at its merge (else the card returns with options 2, 3). (X08-R4-Q1, X08-R5-F1, X08-R7-Q1 were ruled in round 2, `docs/derivations/F6-X08-round2-rulings.md`.) (Old R7 brief notes: ruling 8 in `docs/derivations/F6-X08-batch-rulings.md` §8 lines 293-315, diagnosis first, reproducer at O1 ± k ulp; finding F6-W5b6a-F3 in wp/X08 `docs/F6_DECISIONS.md`; base 015276cd; copy `~/.cache/line07/x08-r8.sh` to x08-r7.sh), launch, judge; then R6; then R7, R6 one at a time; then one design round on X08-R4-Q1 + X08-R5-F1 (+ what R6-R8 raise) before X08-WO2; then one design round on X08-R4-Q1 (+ anything R5-R6 raise) before X08-WO2; card texts 7-1..7-9, 64-a, S-1..S-3 + §4.8 erratum + SL-18 §12.5.3/G11 erratum (LINE07-X08-R3-S8); F5-WO2 before the X08 close-out. User questions parked with defaults: note OQ5 (at the merge card), OQ6 (after R6).
   After W4b (done):    F6-W5b, X08-WO2 (`std.decanter`), X08-WO3 (case, replay), X08-WO4 (Codex R6 diagnostics, DECISION LINE07-CR-1),
   close-out, then the reviewer pass. X01's specifier pass takes Codex R3 (LINE07-CR-2).
   **Parked for the reviewer / design lane:** F6-W4b2-2, -4, -5; F6-W4b1-3, -5, -F2; registration findings F1-F10 (defaults accepted; F3 and F7 on the ADR
   card); F4-WO5-5 (difference-record bound 1e-8 set after measuring); Q-F5-W1-1, F5-W1-7; F5-W2a-2, -3; F5-W2a2-6
   (Q9.A4 record_sha256 reading); F5-W2a4-1 (root switch at an unchanged rendering); F5-W2a5-5 (Q4.A10 boundary vs τ_tm); F5-W2a3 settle-DomainError choice; F5-W2b-F1 (V, β spec names), F5-W2c2-2 (incipient β column), F5-W2c2-F1..F3 (refusals to design-lane), F5-W2d-F1 (Q8.A5: screen vs BOUND_BLOCKED, the bracket), F5-W2d2-F1..F3, F5-W4a-3 (no own search for `local`), F5-W4a-F1/F2, F5-W4b-2/-3/-5/-6 and F5-W4b-F1 (no controller step refinement), the W2d2 reviewer items (LINE07_DECISIONS 12-05), per-slot output names (F5-W2a2-3), F5-W2b-F2 (A12 342 s); R2 into ADR 0064 D4 at acceptance; F4-WO5c-3
   (narrowed by F5-W2a-6 to how the public route names water). W2 agents ran 146-265k tokens against 150k caps.
   Codex review files on main (12-05). R10 1.0 contract draft on
   main 1d9f0484 waits for the user's review (Q1-Q8).
2. **SM history** (done):
   - Card `ofs-line07-sm-merge` VERIFIED A 2026-12-04 07:45Z; F4, F5, F6, F8, V17C3 merged; main pushed (e9bf708f);
     `executed` written. Nothing waits for the user here.
3. After SM: F4 owns SL19-5 (project records validate on the public route, before REL070); carries F5-WO2 (F-8
   coupling, S2-4 `mole[<component>]` before 0.7.0), F6-WO5 (S15a-6), F6-WO7 (S2-3), S15a-5 line note (WT).
   Codex row 10 (card A, VERIFIED): specifier writes `docs/roadmap/1.0-contract-draft.md`; write `executed` after.
4. Backlog: wire `.claude/skills/line07/run.sh` through jobwatch (`jobrun --expect`, `jobwait`; hub 2026-12-05, README
   `~/session_communicator/shared/jobwatch/README.md`) at a milestone with no agent running; run.sh globs are exempt
   until then. slice_e2e subset SUMMARY wording (prints FAIL with exit 0, SL19-9); harvest test tracked files only;
   `test_m05_study_record` order dependence; F4-FR1-2 CoolProp molar-mass clause; row 5 panel, row 3 RC preflight,
   row 4 W27 v4 census registration. v17-c3 carry: T01/T03/T04 no judged certificate in three campaigns.

## Open decisions (defaults stand until the user says otherwise)

- 0.7 size: about 2.5 to 3 times 0.6 (below). Default: the roadmap's scope as recorded. Not yet asked as a card.
- v17-c3's model pin: v17-c2 used `claude-sonnet-5` (T07_DECISIONS 2026-09-28). The specifier proposes; the user
  signs it on the V1 card.

- Codex review triage: decided 2026-11-29 (LINE07_DECISIONS "the user adopts rows 1, 3, 4, 5"; rows 2, 6, 7 as
  planned; 8 when PTC is next touched; 9 the user at 0.8). Row 10 (1.0 contract draft): card `ofs-line07-codex-row10`
  signed A (adopt after SM) 2026-11-30; `executed` not yet written (after the specifier's draft, Next action 3).
- `wp/REL060-after` (0.7.0.dev0, re-takes, CHANGELOG date; head aaa83570) CI 46308637141 (watcher bv5vzsddr);
  reaches main with the V17C3 merge, one card naming both merges, one main push.

## Estimate (extrapolated, not measured)

ADR work orders: F4 6, F5 6, F6 9, F8 2 = 23; the seven X items need specifier passes and perhaps 15 to 20 work orders;
4 reviewer passes; v17-c3 (spec, review, 30 billed sessions, verdict; v17-c2 cost about 9.65 USD); REL070. LINE06 had
16 work orders (estimated 8 to 12M tokens). 0.7: about 40 to 45 work orders, 25 to 35M tokens.

## Anchors

ADR 0063 "## Work orders" (line 193), 0064 (line 139), 0065 (line 495), each with "## Exit tests"; ADR 0067 WO4, WO6;
roadmap "### 0.7"; T07 spec `docs/derivations/T07-v17-tasks-spec.md`; R-111 to R-116 in `docs/decision-register.md`;
v17-c2 facts `docs/T07_DECISIONS.md` (search "v17-c2 started").
