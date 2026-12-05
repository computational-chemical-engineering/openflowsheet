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
- No agent, job or background shell running at this reset (2026-12-05, after F5-W2d).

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

## Next action (2026-12-05)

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
   **NEXT ACTION: write `docs/briefs/LINE07-F5-W2d2.md`** (Q8.A7 adsorption: `SOLID.<isotherm>` model with confined sorbent, dormancy (no stability decision), `solid_role_conflict` (revision_v2/validate.py:260-322), kinetic heater; rest of X08.A14; refusal `phase_model:<model>` in phase/labels.py now names F5-W2d2) and launch `opus-engineer` on wp/X08 (head 28e02927). Template: `docs/briefs/LINE07-F5-W2d.md`. W2d ran 192k: brief narrower still. Then F5-W4 etc. (below). (Q8: solid and sorbent chains; X08.A14, A15; the
   `phase_model:<solid>` refusal at `phase/labels.py` now names F5-W2d) and launch `opus-engineer` on wp/X08 (head
   5bdfa971). Brief narrow: W2 agents ran 146-265k (W2c2 197k). Previous note on the W2c scope: Scope:
   `implicit_rows` for TV/PBETA/TBETA and confined slots (refusals naming F5-W2c in `phase/multiphase.py` about
   lines 634-646, 979, 1022, 1079; `F5-W2b` refusals left in `phase/labels.py:79,99`, `phase/flash.py:192`, decide
   whose each is), per-slot output names, F5-W2b-F1 only if spec names are free. Then F5-W2d (Q8; X08.A14, A15).
   F5-W4 now also carries X08.A13's verifier half (Q1.A7 on MG-NP).
   Original W2c scope (now split, LINE07_DECISIONS 2026-12-05): Scope:
   X08.A13 verifier half (Q1.A7: no `temperature_degenerate`, the verifier's independent PH split), `phase_check` at
   FLUID so the Q9 native verdict leaves UNVERIFIED, per-slot output names, `implicit_rows` for confined slots and for
   TV/PBETA/TBETA (F5-W2b refusals name F5-W2c), and F5-W2b-F1 only if the spec names are free (else leave to F5-W4).
   This touches `src/openflowsheet/verify/` (first W2 WO that does): C3 then is the five fixtures' flash results
   unchanged plus the existing verify tests green. Then F5-W2d (Q8: solid and sorbent chains; X08.A14, A15).
   After W2d: F5-W4, F6-W4b,
   F6-W5b, X08-WO2 (`std.decanter`), X08-WO3 (case, replay), close-out, then the reviewer pass.
   **Parked for the reviewer / design lane:** registration findings F1-F10 (defaults accepted; F3 and F7 on the ADR
   card); F4-WO5-5 (difference-record bound 1e-8 set after measuring); Q-F5-W1-1, F5-W1-7; F5-W2a-2, -3; F5-W2a2-6
   (Q9.A4 record_sha256 reading); F5-W2a4-1 (root switch at an unchanged rendering); F5-W2a5-5 (Q4.A10 boundary vs τ_tm); F5-W2a3 settle-DomainError choice; F5-W2b-F1 (V, β spec names), F5-W2c2-2 (incipient β column), F5-W2c2-F1..F3 (refusals to design-lane), F5-W2d-F1 (Q8.A5: screen vs BOUND_BLOCKED, the bracket), per-slot output names (F5-W2a2-3), F5-W2b-F2 (A12 342 s); R2 into ADR 0064 D4 at acceptance; F4-WO5c-3
   (narrowed by F5-W2a-6 to how the public route names water). W2 agents ran 146-265k tokens against 150k caps.
   Worktree `codex-review` kept (its two review files are not on main; asked the user). R10 1.0 contract draft on
   main 1d9f0484 waits for the user's review (Q1-Q8).
2. **SM history** (done):
   - **CI 47226279885 green on four legs (03:25). Card `ofs-line07-sm-merge` SENT to hub 2026-12-04**; wait for
     VERIFIED (draft `docs/briefs/LINE07-SM-merge-card.md`).
     Hub notes: after the push write `executed` on this card AND on `ofs-line07-merge-v17c3-rel060after` (A, 11-30;
     its V17C3 part c007f635 superseded by d8bf1962). The NOTICE line for components.yaml after the merge is a
     separate main push and needs its own card (or ride with the next main push that has one). wp/REL060-after is already
     on main (no merge). Merge card: names `v2_compiled`, `F6-compiled-v1`, foundation `unassigned` (route note §11, R2 §12.9: stream
     table v2 owner, R2-1); F8-1 Q1; F8-SL18d-7; **F-5: the user's ship sign-off for `benchmarks/s05/components.yaml`
     in the wheel (IAPWS attribution in NOTICE)**; wp/V17C3 and wp/REL060-after merges; order F4, F5, F6, F8, F0 after
     each, one push.
3. After SM: F4 owns SL19-5 (project records validate on the public route, before REL070); carries F5-WO2 (F-8
   coupling, S2-4 `mole[<component>]` before 0.7.0), F6-WO5 (S15a-6), F6-WO7 (S2-3), S15a-5 line note (WT).
   Codex row 10 (card A, VERIFIED): specifier writes `docs/roadmap/1.0-contract-draft.md`; write `executed` after.
4. Backlog: slice_e2e subset SUMMARY wording (prints FAIL with exit 0, SL19-9); harvest test tracked files only;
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
