# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-11-30, night)

- 0.6.0 released, line closed in LINE06. 0.7 work on worktrees f4, f5, f6, f8 (heads wp/F4 cc827962, wp/F5 bc6bbfc5,
  wp/F6 ab11af66, wp/F8 57facc1a) and v17c3 (wp/V17C3 d8bf1962). Nothing pushed today. main (local) is ahead of
  origin/main (0c9774ad and later, unpushed).
- **main merged into wp/F8 at 6a0c587b** (v17-c3 build, REL060-after; LINE07_DECISIONS 2026-11-30). wp/F4, F5, F6 do
  not have main; at SM they merge into main first, then wp/F8 (which carries main).
- **Known defect on local main:** 3 tests in `tests/test_t07_v17_c3_harness.py` fail on main since 0c9774ad (P1
  attested); fixed only on wp/F8 57facc1a (F8-1c-2). Do not push main alone before that fix reaches it (cherry-pick
  57facc1a's test change, or push with the F8 merge).
- Slice: SL-01..17, 15a, F6-A10, SL-18a2, SL-18c, **SL-18d PASS** (re-judged after F8-1, F8-1b, F8-1c: battery
  3734 passed 0 failed, F0 9/9, ruff clean; log `~/.cache/line07/sl18d-rejudge.log`). SL-18b 3 of 5 (stops ruled by
  SL-18-R). Next SL-18e, SL-19.
- Amendment F8-1 (T07 spec line 2274, `t07_reference_f8.json` 2e1dccec, GC-20 11/11, R-1082): G16-b reads f8's
  document. Register next free R-1083. Surface links up to c_17 (D_17 46ab5311).
- v17-c3: V0, V0r, V1 met; V2 G17 MET (27/30).
- SL-18e NOT MET on G11 only (wp/F8 b1d4a2e4; LINE07_DECISIONS 2026-11-30). Ruling SL-18-R2 a3304391; SL-18f PASS 44c622a1; SL-19 + SL-19b PASS at 1e34b7b1 (slice_e2e 8/8).
  SL-20 review 0d16b5c0: yes after must-fixes. FR1 PASS (bc9cb3f8) except F-3, moved to FR2.
  **Running:** `opus-engineer` on `docs/briefs/LINE07-F6F8-FR2.md` (F-3 patch at `~/.cache/line07/fr1-f3.patch`).
  A31 fixed on wp/F8 only; wp/F6 still fails it until wp/F6 takes F8's fix or merges in order (F6 before F8 at SM). If this session dies, check
  `git -C .claude/worktrees/f8 log` and `docs/F8_DECISIONS.md` for its commits before relaunching.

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

## Next action (2026-11-30, after SL-18d PASS)

1. **Judge FR2** (new G17 strings, each move decomposed), then SL-21 (manifest limitation SL19-5), SX; review
   (reviewer, wp/F6 and wp/F8), SL-21, SX; merge card adds route-ruling §12.9's items with HEAD 57facc1a stated in the launch prompt (the
   brief leaves the head to the launch). Before launch, add to the brief's acceptance: (i) the F8-1-2 exit: a project
   policy with the v2 kinds removed that meets `route_admits` ends on `v2_compiled` in a named refusal or a failure
   naming the kind, never `internal_error` (`docs/F8_DECISIONS.md` line 986); (ii) `tests/test_t07_v17_reference.py`
   and `tests/test_t07_v17_c3_harness.py` in the test set; (iii) a served-digest move is c_18 with R-1083. Then
   SL-19 with the note's corrected S-2/S-4/S-6 text (`docs/design/LINE07-SL18-route-ruling.md` §8.3 "SL-19 delta"),
   SL-20 review, SL-21, SX, SM. Every F work order's test set includes `tests/test_t05b_literal.py`; pytest-xdist is
   not installed (no `-n`). A merge of main into a branch: run the full touched battery (t07, t08), not two files.
   For the merge card (slice Q8 and note §11): names `v2_compiled`, `F6-compiled-v1`, foundation `unassigned`;
   F8-1 Q1 (rename before merge = erratum and re-emit; after = new amendment); F8-SL18d-7 / F8-1-2 (a project copy of
   `F6-compiled-v1` is not registrable in 0.7; widening is an ADR 0078 amendment in 0.8).
2. **v17-c3 done: V1 met, V2 G17 MET** (27/30, zero terms 0 established in both groups; verdict d8bf1962 on
   wp/V17C3). wp/V17C3 heads 844df74e..d8bf1962 (records, erratum 2, verdict) reach main with the next merge card.
   Carry to the next campaign's registration: T01/T03/T04 have no judged certificate in three campaigns.
3. Codex row 10 adopted (card A, VERIFIED): after SM, one specifier pass writes `docs/roadmap/1.0-contract-draft.md`;
   the user reviews it. Write the card's `executed` when the draft is committed.
4. Backlog: harvest test should scan tracked files only; `test_m05_study_record` order dependence; F4-FR1-2
   CoolProp molar-mass clause at F4 widening; row 5 panel, row 3 RC preflight, row 4 W27 v4 census registration.

## Open decisions (defaults stand until the user says otherwise)

- 0.7 size: about 2.5 to 3 times 0.6 (below). Default: the roadmap's scope as recorded. Not yet asked as a card.
- v17-c3's model pin: v17-c2 used `claude-sonnet-5` (T07_DECISIONS 2026-09-28). The specifier proposes; the user
  signs it on the V1 card.

- Codex review triage: decided 2026-11-29 (LINE07_DECISIONS "the user adopts rows 1, 3, 4, 5"; rows 2, 6, 7 as
  planned; 8 when PTC is next touched; 9 the user at 0.8). Row 10 (1.0 contract draft) was never answered: sent to
  hub 2026-11-30 as card `ofs-line07-codex-row10` (A adopt after SM, B defer to 0.8, C reject). Default B.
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
