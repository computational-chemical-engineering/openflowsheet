# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-17, about 07:00Z, clock `date -u`)

- 0.6.0 released. main local ahead of origin/main (aab70a08) by docs/log commits only. Register next free: **R-1122**
  (proposed on branches: X09 R-1092..R-1095 + R-1121, X10G R-1096..R-1099, X17 R-1100..R-1104, X11 R-1105..R-1110,
  PrISMa R-1111..R-1116, W3 R-1117..R-1120; R-1089..R-1091 on main).
- On main: v17-c3 (G17 MET), F4/F5/F6/F8 slice, X08, VR, PERF, STAB1F (RR, STAB1, FL1, VS1).
- **wp/E0 (POL + E0) at 575d709b, pushed; CI 49981808796 running** (watch shell: completion notice prints `SUMMARY
  pole0 ci 49981808796 ...`; log `~/.cache/line07/pole0-ci-49981808796.watch`; if no notice, `gh run view 49981808796
  --json status,conclusion` at most every 300 s). Earlier runs red on 9 (+1 Windows CRLF) tests, all fixed
  (POLE0-CI1-1..4 in docs/POL_DECISIONS.md). On green: `git merge --no-ff wp/E0` on main citing the standing approval,
  F0 + pre-push checks (harvest test in a clean detached worktree), push main (`git -c credential.helper= -c
  credential.helper='!gh auth git-credential' push`), remove worktrees e0, pol, w3-mainref. Then merge main into the X
  branches and wp/W3 (E0 touches only records/importers/legacy.py, records/stack.py, run/compare.py,
  studies/surrogate/conformal.py; low conflict risk).
- **wp/X09** c91a576c (X09-WO3 judged: Part 1 PASS, Part 2 PASS except A13 as registered MISS, strict xfail
  X09-WO3-1; fix brief LINE07-X09-WO3b): WO1, WO4 (design `docs/design/X09-reactor-start.md`, profile M01-S123C-v1, runner
  child_cont.py), WO2 (saturation route, tests/x09 31 passed) PASS; ruling X09-FL1 (ADR 0064 **Amendment 7** Proposed,
  renumbered from 6 because wp/W3 holds Am. 6). **X09-WO3 running** (Part 1 FL1 test split per X09-FL1-WO; Part 2
  route cases A12-A16; brief docs/briefs/LINE07-X09-WO3.md). Then WO5 (reactor box runs, Opus, workstation, about
  60-70 min of runs), close-out, reviewer (incl. X09-WO2-1 beta naming), card x09-fl1, CI, merge.
- **wp/X10G** 8cf4a24a: WO1 PASS (classes 50/3/13/44/22), WO2 PASS (tests/f6/test_coverage_ci.py 13 passed, 2 strict
  xfail M4/M5 "X10G-WO3": `max_components` absent from src). Next: the am8 ADR write (below), then X10G-WO3 (Opus;
  must turn M4, M5 into real tests), WO4 close-out, reviewer, CI, merge.
- **wp/W3** c53ed777: W3-WO2 STOPPED (574df78b); ruling W3-S1 = ADR 0065 **Amendment 9** Proposed (reactions by
  reference; new WOs WO2a, WO2c, WO3a, WO2b, WO3b in ADR 0065 Am. 9 "Work orders"); card w3-s1 filed. Before signing
  only **W3-WO3a** (βP state point; edits material/model.py, phase/multiphase implicit_rows) may start, and it waits
  for X09-WO2's code to reach main or at least to be merged into wp/W3 (same file; DECISION LINE07-W3-order).
  W3 also holds ADR 0064 Am. 6 (W3-A2) for card U-2; X11-FD1 pending.
- **wp/X17** 692663e2 (card x17-adr open), **wp/X11** 639427ba (card x11-adr open; WO1 Opus may start: no option
  changes it), **wp/PRISMA** ab9ae46e (card prisma-adr open; Zenodo download waits for the user).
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

At most 2 agents. Running at this write: no agent. CI 49981808796 (wp/E0) watched by a background shell from the previous segment;
its notice prints `SUMMARY pole0 ci 49981808796 ...`.

1. Judge each report on its brief's acceptance alone; log in LINE07_DECISIONS.
2. When CI 49981808796 is green: the E0 merge in Position, then main into the branches.
3. Next slots, in order: **X09-WO3b** (`docs/briefs/LINE07-X09-WO3b.md`: std.flash T-spec KeyError at
   v2_compiled_run.py:577; X09.A13 as registered is a MISS until it passes), **X09-WO5** (`docs/briefs/LINE07-X09-WO5.md`;
   after WO3b, same tree), X10G-WO3 (after the am8 ADR write), X11-WO1, W3-WO3a after X09's route is on wp/W3. Cards
   signed later unlock: X10G-WO3 (am8), W3-WO2a/2c (w3-s1), X17 WO2-4, X11/PrISMa WOs, X09 merge (x09-fl1).
4. Then per-branch reviewer, close-out, CI, merge; exit harvest; line items; REL070.


**Cards VERIFIED by the orchestrator, action not yet taken (do these first after the reset, once each, then write
`executed: {at, by, result}` on each card; card JSON and keys in `~/.cache/line07/desk/`):**
- `ofs-line07-adr0065-am8` A (signed 07:31:53Z): write ADR 0065 Amendment 8 into `docs/adr/0065-*.md` on wp/X10G as
  Accepted, text from `docs/derivations/X10G-registration.md` §9 (wait until X10G-WO2 has reported and its tree is
  clean). Unlocks X10G-WO3 (step 0b, `min_components`, bases `units`) and WO4; wp/X10G merges after reviewer + CI.
- `ofs-line07-x11-adr` A (signed 07:32:03Z): write ADR 0061 Amendment 1 and ADR 0019 Amendment 19 into the ADR files
  on wp/X11 as Accepted, text from `docs/derivations/X11-registration.md` §10.1 (:364) and §10.2 (:388), scope A.
  Unlocks X11-WO1 (Opus fit core + reviewer) and the rest of §12's WOs.
- `ofs-line07-prisma-adr` A (signed 07:32:37Z): write the PrISMa amendments to ADR 0061, 0062, 0063, 0064 as on
  wp/PRISMA at ab9ae46e into the ADR files as Accepted, scope A (texts in `docs/derivations/PrISMa-*registration*.md`,
  §11 WOs). Note ADR 0064: wp/W3 holds Am. 6, wp/X09 Am. 7: number PrISMa's after those (check wp/PRISMA's draft
  numbers against both before writing). Unlocks PrISMa WO1 (Opus isotherm), WO2 (Opus PH flash + reviewer), WO3,
  WO5; WO4 still waits for the user's Zenodo download approval.
- `ofs-line07-w3-s1` A (signed 07:33:23Z): on wp/W3 set ADR 0065 Amendment 9 (line ~795) to Accepted and R-1117..R-1120
  to accepted. Note ADR 0065 Am. 8 lands from wp/X10G: both branches touch ADR 0065 (merge conflict to resolve at
  merge). Unlocks W3-WO2a (grammar, Opus) and then WO2c; WO2b/WO3b after X10G-WO3 on main (and X09-WO2 for WO3b).
- `ofs-line07-x17-adr` A (signed 07:33:35Z): write X17's A1 (ADR 0062 D1), A2 (ADR 0063), A3 (ADR 0068 with its ADR
  0019 amendment) from `docs/derivations/X17-registration.md` §11 on wp/X17 (692663e2) into the ADRs as Accepted.
  ADR 0019: wp/X11 writes Amendment 19 there; number X17's after it. Unlocks X17-WO1..WO5.
- `ofs-line07-x09-fl1` A (signed 07:33:40Z): on wp/X09 set ADR 0064 Amendment 7 to Accepted, R-1121 to accepted, and
  add the pointer lines under FL1.A9, A10 and A13 in Amendment 4 (text in the amendment, "amended by Amendment 7, 64-q;
  FL1 §8"). wp/X09 then merges after WO3b, WO5, close-out, reviewer and green CI.

Cards open at hub: none of tonight's (all six signed A, actions above) (verify with decision_desk_verify.py before acting; write `executed`).
Waiting for the user: PrISMa WO4's Zenodo download approval. Parked to 0.8: K0e, K1, F5 start flash, batch interface,
ADR 0080 D7.9 question.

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
