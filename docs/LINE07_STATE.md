# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-18, 21:00Z; see Next action for the current state, clock `date -u`)

- 0.6.0 released. main local ahead of origin/main (aab70a08) by docs/log commits only. Register next free: **R-1123** (R-1122 on wp/W3)
  (proposed on branches: X09 R-1092..R-1095 + R-1121, X10G R-1096..R-1099, X17 R-1100..R-1104, X11 R-1105..R-1110,
  PrISMa R-1111..R-1116, W3 R-1117..R-1120; R-1089..R-1091 on main).
- On main: v17-c3 (G17 MET), F4/F5/F6/F8 slice, X08, VR, PERF, STAB1F (RR, STAB1, FL1, VS1).
- **wp/E0 (POL + E0) merged into main 7a3d3afb and pushed (12-17 ~09:05Z)**; F0 PASS. main merged into wp/X11 e03fca43,
  wp/X17 ec3569d7, wp/PRISMA 8fca10ed. wp/W3: merge of main conflicts only in `tests/fixtures/registry/builtin-sha256.txt`
  (generated pin; W3's next WO merges main and regenerates it with `scripts/registry_builtin.py`). wp/X09, wp/X10G get
  main after their running WOs.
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
- Worktrees: w3, x09, x10g, x17, x11, prisma, k0, k1p (0.8), codex-review-20261212.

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
| CH07 | code-health paydown (card `ofs-line07-codehealth` A, VERIFIED 12-17): restructure multiphase.py, phase_check.py, v2_certificate.py, v2_compiled_run.py, material/model.py one at a time on `wp/CH07`, after wp/X09 and wp/W3 merge; one reviewer pass; before REL070 | architect (split plan, once), Opus per module, reviewer | each module bit-identical (F0 PASS, touched tests and surface suites unchanged); `codehealth diff --base main` debt over the five falls, no other file rises; reviewer no open must-fix; CI green; card `executed` written at the merge |
| R | REL070: line file 0.7 (specifier), K3, J, C, RC, verdict, ledger, H1, step 18, merge straight to main, dry run, dispatch | rel050 order | step 18 `v0.7.0 tag may be proposed: YES`; release run `success`; PyPI approved by the user |

Critical path (LINE07-slice §8): SL-02, 05, 07, 08 -> SL-10, 13 -> SL-15, 17 -> SL-18, 19 -> SX, SM -> W2 -> W3 ->
X10, X08 rest -> REL070. Lane B beside it. At most two agents. Reviewer passes: three at the slice (F4; F5; F6
with F8), one per package at its widening end.

## Next action (the only one)

**Budget rule (the user via hub, 12-17 23:00Z; memory reset-at-150k-strict):** reset at each milestone and by ~150k
context; launch only critical-path agents, one at a time unless two are both on the critical path.

Running at this write (12-18 23:20Z): **W3-S4-WO (opus-engineer, launched 23:20Z, brief docs/briefs/LINE07-W3-S4-WO.md, worktree w3).** If this context is lost: wait for it or check `git -C .claude/worktrees/w3 log` and `## W3-S4-WO` in docs/W3_DECISIONS.md. wp/W3 head c462a449 (W3-S4 ruling judged PASS, LINE07_DECISIONS). **First after the reset: launch W3-S4-WO** (opus-engineer, brief `docs/briefs/LINE07-W3-S4-WO.md`, 120k cap; ends with the Q7 probe). On its report: judge A1-A10 and the probe; then the A1-A17 brief (WO6 part 2: `tests/w3/test_seider_vcm.py`, VCM.A1-A17, the four outcomes, the negative control; registration §7, §8), split small (the last W3 engineers ran to 223k/268k). Card batch adds: K03 §5.3 (e) + register row (§22.3), Q-S2-2 (beta_12 is a bubble edge; no dew edge with C_active > 1 in the case), separator dormant ĥ_I vs W4-F3 +0.0, codehealth +4.0 v2_compiled_run.py.

**First after the reset: write and launch W3-WO6** (the case; opus-engineer; brief `docs/briefs/LINE07-W3-WO6.md`
from `docs/derivations/W3-seider-vcm-registration.md` row 6 (line ~406: `benchmarks/w3/{changeset.json, revision.json}`,
`tests/w3/test_seider_vcm.py` A1 to A17, the four outcomes) in the form of `docs/briefs/LINE07-W3-WO3b-3.md`;
wp/W3 head **d6738078**). Fold into it, as a separate first commit: FINDING W3-WO3b-F1 (`material/model.py:1418`
`KeyError 's'` at an X-form betaP point with tiny negative amounts -> a typed refusal) and W3-S3-F1 / Q-S3-3
(`material/model.py:913` untyped `DomainError ... unknown_property: ['v']` on wilson-ig-v2 TP; check `std.heater`'s
T mode), each with a test; COMPILER_SHA256_PIN re-taken by measurement (DECISION LINE07-W3-S3-WO-1 form). Name
Q-S2-2 (C_active > 1 dew edge in a flowsheet) as a fact WO6 measures. Then W3-WO7 (run, ledger), close-out
(manifest tested), merge main into wp/W3 (main now has PrISMa 624743ba; re-take the stale perf2 pin, Finding
W3-WO3b-F1 of the X-perf kind, and `builtin-sha256.txt` via `scripts/registry_builtin.py --write`), reviewer, card,
push, CI, merge.

Done today on W3 (all judged, LINE07_DECISIONS): W3-WO3b-3 (2cdd8a8c; row 5 PASS but STOP W3-WO3b-S2), W3-S3 ruling
PASS (1959da81, rulings §21: flash:PBETA already in ADR 0062 D2; four delegating separator rows `limitation`;
counts 54/5/19/52/26), W3-S3-WO PASS (a101e9fc step 1, c4f59f5e step 2, log d6738078; orchestrator reproduced
`coverage_matrix --check` clean 54 admitted / 54 VERIFIED, `registry_builtin --check` clean 97; registry_sha256
eb5b3805 -> e7f88dc5, COMPILER_SHA256_PIN 9facce4f -> f120257c re-measured per corrigendum LINE07-W3-S3-WO-1).
Earlier today: W3-S2 (§20), W3-WO3b-2, W3-WO3b steps 0/0b, WO3c, R5, F1, HR1, WO3a.

**W3 reviewer batch** (one pass before the merge): W3-S2-F1; DECISIONs W3-WO3b-1..-5, W3-WO3c-3, W3-S3-WO-2
(std/__init__.py debt +1.0), W3-HR1-WO-2; HR1-Q2 (21 G2 pairs in `_early_union`); WO3a-R A7 2.46e-7 at stream 7;
R-3, R-4, R-6 (codehealth +27.9); W3-WO2c-3, -5; admission verdict change on four triples (separator x coolprop,
iapws95, pr-c1, wilson). **W3 card batch** (one card, default U-2 (a)): §13.1, §14.3, §16.4 ADR 0081 sentence,
§17.5, §19.5, §20.6, §21.6 texts (ADR 0062 D2 sentence + errata ADR 0060 D4, Am. 9 row 5, Am. 8 / X10G §6);
Q-R5-1, Q-R5-2, Q-F1-1..3, Q-S1-1, Q-S1-5, Q-S2-1..3, Q-S3-1..3; R5 erratum line; ADR 0064 Am. 6 (card U-2);
X11-FD1 pending. Register: R-1122 used on wp/W3 (W3-S3-WO); next free **R-1123**.

**PrISMa DONE**: merged into main 624743ba, main pushed 0f1da2ed (12-18 20:20Z); F0 PASS; prisma worktree removed;
branch wp/PRISMA kept for WO4/A21 (waits for the user's Zenodo approval).

Order after W3: CH07 (card ofs-line07-codehealth A; executed at wp/CH07's merge; after W3 merges), X10G (WO3 Opus:
M4, M5 real tests; WO4 close-out, reviewer, CI, merge; ADR 0065 Am. 8 card), exit harvest, line items, REL070 (add
`msg_catalogue.py freeze` + `check` at the RC head; close X17 Q1 by reading NSRDS-NBS 10).

Every brief for code names the code-health rule and the pre-push lint rule (whole-tree `ruff check .` and
`ruff format --check .`, DECISION LINE07-PUSH-LINT-1; the orchestrator's own docs commits with .py files too).

Cards open at hub: none of LINE07's. Waiting for the user: PrISMa WO4's Zenodo approval. Parked to 0.8: K0e, K1, F5
start flash, batch interface, ADR 0080 D7.9 question.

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
