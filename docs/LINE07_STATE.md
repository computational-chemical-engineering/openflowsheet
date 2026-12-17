# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-16, about 22:55 CET)

- 0.6.0 released. main local is ahead of origin/main (05f59301) by docs and log commits only. Register next free:
  R-1091 (R-1087 on wp/K0; R-1089 ADR 0081, R-1090 ADR 0064 Am. 4, both proposed, on main).
- ADR 0080 Accepted with Amendment 1 (card ofs-line07-adr0080-am1 executed 2026-12-15).
- **wp/PERF** (P1 exact reuse) complete: head **e5f80c5f pushed** (CI 49664049500 and 49675451620 red: Windows import of
  `resource`, mypy/ruff on card.py; fixed, DECISION PERF-win-1), CI **49729481628** running (watch shell, log
  `~/.cache/line07/perf-ci-49729481628.watch`). Manifest `tested` at 600a4d34; main merged in (efaa2a48); certificate
  move = VR's added checks (F1 two, F5D four) + PERF's model_version (LINE07_DECISIONS "PERF-M", codex FL1-CHK follow-up).
- **wp/RR** (Rachford-Rice stop rule, π > S) code complete at f7952f53 (review and fix round done): F5 capped 903 -> 0.
- **wp/POL** (F0 `--diff`, ADR 0080 D4) code complete at 428acc01 (review and fix round done).
- **F5 diagnosis** (the user: first principles): `docs/derivations/F5-perf-hypotheses.md` (cost model, tests 1-2, H6
  corrected by FL1, H7), codex `docs/derivations/F5-REV-1-codex.md`.
- **Remedies, designed** (the user: "start them now"): FL1 = ADR 0064 Amendment 4 proposed (1227f2a1); VS1 = ADR 0081
  proposed (0ed92e6e). Checks all in: FL1 `docs/reviews/FL1-derivation-check.md` + codex `docs/derivations/FL1-CHK-codex.md`;
  VS1 `docs/reviews/VS1-derivation-check.md` + codex `docs/derivations/VS1-CHK-codex.md`.
- **STAB-1 CONFIRMED (two sources; `docs/derivations/STAB-1-codex.md`); VERIFY-1 not live on the shipped certify
  path (LINE07_DECISIONS 2026-12-16), a VS1 requirement.** STAB1 done: ADR 0064 Amendment 5 proposed (6e1fe2bd, R-1091,
  `docs/derivations/STAB1-trial-coverage.md`, generator 100 claims PASS). Both checks in and judged (LINE07_DECISIONS
  "STAB1-CHK judged", DECISION LINE07-STAB1-skip). STAB1-FIX done and judged (c002e5ac; 111 claims; skip rule S +1 490
  evaluations, +10.2 %). FL1-FIX and VS1-FIX done; all three accepted 2026-12-16 (cards A). Open for the user: STAB1-Q4..Q6 (defaults §12). Original note: STAB-1 (the shipped stability trial set
  misses the vapour root: z = (0.1, 99.9), 340 K, 1 atm certifies single liquid; truth L1 + V at 339.99806 K; FL1
  check claim 3) and VERIFY-1 (the phase check does not bind a claimed point's T, P to x; codex VS1-CHK item 1, shown on
  `_judge`). Codex STAB-1 sent (reply-by 2026-12-16T18:00Z).
- Worktrees: rr (wp/RR), pol (wp/POL), k0 (wp/K0 f9d1396e), k1p (pilot/K1P), w3 (wp/W3),
  stab1 (wp/STAB1), stab1f (wp/STAB1F), e0 (wp/E0), codex-review-20261212, f5prof (detached f7952f53, scratch: remove when no longer needed).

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

STAB1-WO1, FL1-WO1, WO-VS1-1 judged PASS (wp/STAB1 bad82fdd, wp/VS1 merged in). VS1-WO2, VS1-WO3 judged PASS (2e7fc8a8; F5 certify 0.334 s;
F5 cold whole process 3.58 s: numerics 0.6 s, fixed cold start 2.9 s). VS1-WO4 judged (30947e11; E-VS1-10.7 ambiguous case a recorded
miss, xfail strict). STAB1 close-out judged (61db6b48; RR merged in and re-taken;
F5 cold median 3.45 s; A12 cost-band STOP open). Review in (no must-fix; `docs/reviews/STAB1-review.md`). STAB1F (should-fixes) judged
PASS at wp/STAB1F dafaaa97. **CI 49822754424 RED (18:30Z); fixes b64edc5a (STAB1F-CI-1), c0c8bbaa (STAB1F-msg). CI 49874039742 RED (21:50Z; one fixture with the old catalogue sha256 on every leg); fix 275547e6 (STAB1F-CI-2) pushed, CI 49913709946 running (watch log `~/.cache/line07/stab1f-ci-49913709946.watch`; on green: the merge below).** **E0 (cold start) judged PASS at wp/E0 8d41ab21 (F5 cold 3.56 -> 2.54 s, F1 2.11 -> 1.07 s); review 0 must-fix, fix round done at ec107bab. Waits for wp/STAB1F to land: then one close-out for POL and E0 on wp/E0 (brief `docs/briefs/LINE07-POLE0-close.md`, Sonnet; DECISION LINE07-POLE0-one-branch), push, CI, merge. wp/STAB1F pushed, CI 49822754424** (started 14:41Z; codehealth red, informational) (watch log
`~/.cache/line07/stab1f-ci-49822754424.watch`; wp/STAB1's CI cancelled, DECISION LINE07-STAB1F-merge). On green (all
four check legs + default-install; codehealth is informational): merge wp/STAB1F into main (standing approval; it
carries RR, STAB1, FL1, VS1), F0 on main, push main, remove worktrees stab1, stab1f, rr; then LINE07-POLE0-close, CI, merge (then remove pol, e0). Then no further F5 speed WO in 0.7 (DECISION LINE07-F5-speed-stop: F5 cold 2.54 s accepted; drum start flash 1.03 s parked for the next design pass); earlier note: (import 0.84, start 1.03, store 0.81 s of
F5's 3.45 s) as the next speed item; STAB1F-Q1/Q2 to the next design pass.

1. **wp/PERF merged** (749f67ef, pushed a420b5e4). RR closed (manifest `tested`) and lands via wp/STAB1.
2. **Fast lane (card `ofs-line07-fastlane` A, 08:41Z; rule in LINE07_RULES).** One combined branch wp/STAB1 for
   STAB1 + FL1 + VS1 (ADR 0064 Am. 5, Am. 4, ADR 0081, all Accepted 12-16): STAB1-WO1 (running) -> FL1 WO (Opus, from
   Am. 4 + an open-source oracle fixture, default `thermo`) -> VS1 WO (Opus, from ADR 0081) -> merge main (after RR
   lands) -> one registered re-take (pins, census, F0) -> one reviewer -> one CI run -> merge. No further design rounds.
3. **wp/PERF head e5f80c5f pushed; CI 49729481628 running** (watch log `~/.cache/line07/perf-ci-49729481628.watch`).
   Fixes since 7147af24: changelog ids, `taskset`/CoolProp skips (d9952e27), exact pins judged on the OpenBLAS kernel
   `x86_64/Haswell` only (e5f80c5f, DECISION PERF-pins-1; cause: CI runners differ in kernel, SkylakeX vs Haswell).
   Green on all four legs -> item 1's merge procedure (the `VR_MOVED` comment commit included). Design-lane findings
   REPLAY-KERNEL-1 and DRUM-KERNEL-1 (LINE07_DECISIONS) wait for the next design pass.
4. After wp/PERF lands: merge main into wp/RR and wp/POL; their close-outs (Sonnet: WP ids `RR`, `POL` per ADR 0059
   D3, manifests `tested`, harvest, and `tests/test_evidence_manifests.py`), CI, merges.
5. Later: K0e (licence record staged at `~/.cache/line07/k0/ci-49346250271/`, 5 tests to move), K1 proper, W3.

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
