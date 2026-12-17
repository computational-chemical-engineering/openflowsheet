# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-17, about 05:15Z)

- 0.6.0 released. main local ahead of origin/main (aab70a08) by docs/log commits only. Register next free: **R-1117**
  (proposed on branches: X09 R-1092..R-1095, X10G R-1096..R-1099, X17 R-1100..R-1104, X11 R-1105..R-1110, PrISMa
  R-1111..R-1116; R-1089..R-1091 on main).
- **Scope: card `ofs-line07-scope` VERIFIED B** (executed): 0.7.0 keeps X09, X10 gaps, X17, X11 rest, PrISMa. All five
  specifier passes are now done.
- On main: v17-c3 (G17 MET), F4/F5/F6/F8 slice, X08, VR, PERF, STAB1F (RR, STAB1, FL1, VS1).
- **wp/E0 (POL + E0 close-out)** judged PASS at 5bcb0a60, pushed; **CI 49955846580 running** (watch shell started
  before the 02:50Z reset, log `~/.cache/line07/pole0-ci-49955846580.watch`; its completion notice prints `SUMMARY pole0
  ci ... rc=`; if no notice, `gh run view 49955846580 --json status,conclusion`, at most every 300 s). On green (four
  check legs + default-install + identity; codehealth informational): `git merge --no-ff wp/E0` on main citing the
  standing approval, F0 + pre-push checks (the harvest test fails in the main checkout on the known ignored artifact:
  run it in a clean detached worktree), push main, remove worktrees e0, pol. Then merge main into the X branches before
  their Opus WOs (E0 moves src).
- **wp/W3 at 10fc6c3b**: merge of main finished (W3-MM2 PASS with STOP; ruling W3-A2-1, ADR 0064 Am. 6 Proposed; A2
  assertions applied 4f10d6e7, tests/f5/test_stab1_coverage.py 57 passed). All suites green at cf0cdd6e except A2 (now
  fixed). Collected card text `docs/derivations/W3-U2-card-text.md` now carries Am. 6 and X11-FD1. Remaining W3 work:
  see W3 registration WO table (reactor, separator, case vs Table 2.7, close-out) plus X11-FD1 (profile w3
  `ideal_gas_cp` origin {computed} -> {measured}, five record SHAs re-pinned), then card U-2.
- X branches (each on its own worktree, none merged):
  - **wp/X09** 83227926: registration + X09-WO1 PASS (tests/x09 5 passed). Next WO2 (Opus + reviewer, phase logic) and
    WO4 (architect, reactor start design) in parallel; WO3 after WO2; WO5 after WO4 (workstation reactor env).
  - **wp/X10G** 887b40b8 (4 WOs; card `ofs-line07-adr0065-am8` open). **wp/X17** 692663e2 (5 WOs; card
    `ofs-line07-x17-adr` open).
  - **wp/X11** 639427ba: registration PASS (§12 WOs: WO1 Opus fit core + reviewer, WO2 Sonnet transports, WO3 Sonnet flag,
    WO4 FD1 if W3 merges first, WO5 close-out); card `ofs-line07-x11-adr` filed (A/B/C, rec A).
  - **wp/PRISMA** ab9ae46e: registration PASS, Zenodo extract MISS (needs the user's download approval; WO4); WOs §11:
    WO1 Opus isotherm model, WO2 Opus PH flash (+ reviewer), WO3 Sonnet records, WO5 docs; card
    `ofs-line07-prisma-adr` requested at hub (A/B/C, rec A).
- Worktrees: e0, pol, w3, w3-mainref (stale, remove), x09, x10g, x17, x11, prisma, k0, k1p (0.8), codex-review-20261212.

## Wall clock per package (fast-lane card item 3; dates UTC)

| Package | Started | Code complete | On main | Note |
| --- | --- | --- | --- | --- |
| PERF (P0, P1) | 12-13 | 12-15 | 12-16 09:40Z (749f67ef) | F5 cold 398 -> 108 s; CI 4 h 50 min |
| RR | 12-14 | 12-15 (f7952f53); closed 12-16 09:55Z | CI 49799895636 from 12:45Z (first run red: RR-pins-1) | 903 capped RR calls -> 0 |
| POL | 12-14 | 12-15 (428acc01) | after PERF, close-out, CI | F0 `--diff` |
| E0 (cold start) | 12-16 14:50Z | 12-16 15:58Z (8d41ab21); review + fixes ec107bab | | F5 cold 3.56 -> 2.54 s |
| STAB1+FL1+VS1 | design 12-15, code 12-16 08:00Z | STAB1-WO1 12-16 08:20Z (79 min); FL1-WO1 09:15Z (43 min); VS1-WO1 09:53Z (41 min) | | combined branch wp/STAB1; VS1-WO2 11:30Z (about 1 h 30 min); VS1-WO3 12:02Z (37 min); VS1-WO4 from 12:10Z |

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
| VR | V-1 to V-3 repairs (Codex 12-12; 0.7 blockers, the user): VR-0 ruling, ADR card, VR-1..3 on `wp/VR` after X08 merges, reviewer, CI | specifier, Opus, reviewer, the user | VR-0 tests met; the review's three controls fail before and pass after; F0 PASS and matrix VERIFIED rows judged, never re-pinned; card VERIFIED |
| PERF | performance first (the user via codex): P0 baseline, P1 exact reuse bit-identical, budgets signed, P2 PH/PR (design lane), P3 codex rerun | architect, Opus, reviewer, codex, the user | gate per the user's PERF card; P1 F0/matrix/pins bitwise; budgets met in P3 with every scientific check unchanged |
| R | REL070: line file 0.7 (specifier), K3, J, C, RC, verdict, ledger, H1, step 18, merge straight to main, dry run, dispatch | rel050 order | step 18 `v0.7.0 tag may be proposed: YES`; release run `success`; PyPI approved by the user |

Critical path (LINE07-slice §8): SL-02, 05, 07, 08 -> SL-10, 13 -> SL-15, 17 -> SL-18, 19 -> SX, SM -> W2 -> W3 ->
X10, X08 rest -> REL070. Lane B beside it. At most two agents. Reviewer passes: three at the slice (F4; F5; F6
with F8), one per package at its widening end.

## Next action (the only one)

At most 2 agents. No agent of this session is running at the reset.

1. **When POLE0's CI ends:** the merge in Position (no agent needed), then merge main into wp/X09, wp/X11, wp/PRISMA,
   wp/X10G, wp/X17, wp/W3 (each a merge commit; run the branch's own tests; a conflict in src goes to an engineer).
2. **Slot 1: X09-WO2** (opus-engineer; registration §15 row 2: `phase/multiphase.py` saturation route at C_active = 1,
   `saturation_absent`, `tests/x09/test_x09_pure.py`, A1-A11, A17, A10 <= 20). Write `docs/briefs/LINE07-X09-WO2.md`
   (pattern `docs/briefs/LINE07-W3-MM2.md`).
3. **Slot 2: X09-WO4** (architect, reactor start design, `docs/design/X09-reactor-start.md`), or X11-WO1 (Opus) if the
   x11 card is signed A first. Cards signed later unlock: X10G WO3 (am8), X17 WO2-4 (x17-adr), X11 and PrISMa WOs
   (works on A's WOs may start before signing: none of the options changes them).
4. W3's remaining WOs and X11-FD1 interleaved; then per-branch reviewer, close-out, CI, merge.
5. Exit harvest (F4/F5/F6 exits at main's head), line items (turbine record, std.* equivalence F6-WO6, v2 schema
   preview freeze), then REL070.

Cards open at hub: `ofs-line07-adr0065-am8`, `ofs-line07-x17-adr`, `ofs-line07-x11-adr`, `ofs-line07-prisma-adr`
(requested 05:10Z) (verify with decision_desk_verify.py before acting; write `executed`). Waiting for the user: PrISMa
WO4's Zenodo download approval. Parked to 0.8: K0e, K1, F5 start flash, batch interface, ADR 0080 D7.9 question.

## Open peer requests (blocking reviews: ID, decision needed, reply-by; one follow-up, then the user)

- Closed: VR-MERGE-1 answered 02:13Z (`docs/reviews/VR-MERGE-1-codex.md`): no objection to A.
- Closed: `ofs-line07-vr-merge` executed (wp/VR merged 9df14399, main pushed 05f59301).
- Open card: `ofs-line07-adr0080-am1` (status open at 23:15 CET 12-14).
- Closed: K0-CI1 answered 00:30Z (`docs/derivations/K0-CI1-codex.md`): K0c supported and extended (items 5-7);
  Q4: nominate the exact Ubuntu fingerprint on the card; K1 brief owes a NaN-bits digest test.
- Closed: VR-CI1 answered 21:17Z (`docs/reviews/VR-CI1-codex.md`): fix accepted, comment fixed e841c340, no blocker.
- Closed: PERF-1-RES answered 16:11Z (`docs/derivations/PERF-1-RES-codex.md`): P2-0a after PERF-2; capture c2 inputs
  now; S1 is PERF-3; F6 timing defect is a separate small WO.
- Closed: PERF-P2D-2 answered 15:34Z (`docs/derivations/PERF-P2D-2-codex.md`): blocks resolved; K0 card may go.
- Closed: K0-RES answered 18:26Z (`docs/derivations/K0-RES-codex.md`): pre-CI fixes -> K0b.
- Closed: VR-RES-1 answered 15:21Z (`docs/reviews/VR-RES-1-codex.md`): V-1..V-3 closed; q_decanter rule for CI there.
- Closed: PERF-P2D-1 answered 15:06Z (`docs/derivations/PERF-P2D-1-codex.md`): two BLOCKs; amendment brief
  `docs/briefs/LINE07-PERF-P2D-A.md` (architect, next free slot) before the budget card.
- Closed: PERF-P0-1 answered 13:35Z (`docs/derivations/PERF-P0-1-codex.md`, input to the P2 brief).
- Closed: PEC-1 (Peclet wheels) answered 2026-12-13: flow only, four platforms, import smoke test only.
- Closed: PERF-REV-3 (Cython vs nanobind) answered 2026-12-13: C++/nanobind first after a packaging trial,
  Cython fallback; `docs/derivations/PERF-REV-2-codex.md`.
- Closed: PERF-REV-2 (compiled kernels) answered 2026-12-13, `docs/derivations/PERF-REV-2-codex.md`.
- Closed: PERF-REV-1 (PERF-plan §3, P1-5) answered 09:23Z, adopted as PERF-plan §0.1.

## Open decisions (defaults stand until the user says otherwise)

- 0.7 size: about 2.5 to 3 times 0.6 (below). Default: the roadmap's scope as recorded. Not yet asked as a card.
- Codex review 2026-11-29: rows decided 2026-11-29 (LINE07_DECISIONS). Row 10 (1.0 contract draft on main 1d9f0484)
  waits for the user's review (Q1-Q8); card `ofs-line07-codex-row10` `executed` not yet written.
- Codex review 2026-12-12: triage §3 decisions (VR after X08; 1.0 census at 0.8 planning; manifest guard as a test).

## Estimate (extrapolated, not measured)

ADR work orders: F4 6, F5 6, F6 9, F8 2 = 23; the seven X items need specifier passes and perhaps 15 to 20 work orders;
4 reviewer passes; v17-c3 (spec, review, 30 billed sessions, verdict; v17-c2 cost about 9.65 USD); REL070. LINE06 had
16 work orders (estimated 8 to 12M tokens). 0.7: about 40 to 45 work orders, 25 to 35M tokens.

## Anchors

ADR 0063 "## Work orders" (line 193), 0064 (line 139), 0065 (line 495), each with "## Exit tests"; ADR 0067 WO4, WO6;
roadmap "### 0.7"; T07 spec `docs/derivations/T07-v17-tasks-spec.md`; R-111 to R-116 in `docs/decision-register.md`;
v17-c2 facts `docs/T07_DECISIONS.md` (search "v17-c2 started").
