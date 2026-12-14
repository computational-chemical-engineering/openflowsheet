# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-14)

- 0.6.0 released. SM merged and pushed 2026-12-04. main local is ahead of origin/main by docs and log commits only.
  Register next free: R-1087 (main R-1084, wp/X08 R-1085 and R-1086 (X08-CID-3), wp/W3 R-1083).
- v17-c3 done: G17 MET (27/30).
- **W2 (X08, decanter)** on wp/X08 (worktree x08): complete except the overshoot fix. X08-CID-3 (K03 §5.3 (d), D5 item
  1) running. Reviewer pass done (`docs/reviews/X08-review.md`). Manifest `tested` names 95dcdb7d: refresh at the
  candidate head before the merge card (triage 3.2c).
- **W3 (Seider VCM, row-5 panel)** on wp/W3 (worktree w3) head 76137479: D4-1 trial path merged (c07d54be, merged head
  green), D4-2 PASS, reviewer pass done (M1 closed by W3-RV-1). W3-D5-1 (S1, W3-RV-1-F1) running. 31 mypy errors.
- **Codex review 2026-12-12** triaged (`docs/reviews/EXT-codex-2026-12-12-triage.md`): V-1 spec tolerance not
  verified, V-2 replay ignores the outcome, V-3 surplus phase-report entries, all reproduced at X08 7f85dae9, all
  0.7 blockers (the user), none in v0.6.0. VR-0 ruling brief `docs/briefs/LINE07-VR-0.md` (specifier) waits for a
  free slot.
- Running (2026-12-13): X08-CID-3 (opus-engineer, x08, brief `docs/briefs/LINE07-X08-CID-3.md`) and VR-0 (specifier,
  main checkout, brief `docs/briefs/LINE07-VR-0.md`; commits `docs/derivations/VR-verification-repairs.md` on main:
  stage named paths only while it runs). W3-D5-1 PASS (wp/W3 0f52eaac). Detached scratch worktree
  `.claude/worktrees/cdx-x08` (7f85dae9, the review's probe; remove it once VR-0 has reported).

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

**PAUSE in force (card `ofs-line07-perf-gate` VERIFIED A): no new feature work order starts until PERF passes.**
X08 merged and pushed (main b0ededd3, 2026-12-13; card executed). Main's CI at 41d03d73 GREEN on all legs (run 49098793416). Codex inbox watcher: `hubmsg wait --name OpenFlowsheet-TR09` in the
background (restart after a reset).

Running (2026-12-15 ~01:00Z): **two agents**. PERF-5b (opus-engineer, wp/PERF, brief `docs/briefs/LINE07-PERF-5b.md`:
the reviewer's fix round, findings `docs/PERF-review.md` 4fd99318; IAPWS-only cache, DECISION PERF-5b-1) and K0d2
(done: wp/K0 f9d1396e pushed; CI 49346250271 running; then the inventory refresh and K0e). Codex PERF-R-RES pending, incl.
the user's question (2026-12-14): llvm-mingw instead of MSVC for Windows native (probe WO + Desk card after codex's
read). After K0d2: push wp/K0 (CI must judge), then K0e. After PERF-5b: PERF-6 (timing, quiet host). **P1 code complete on wp/PERF (da91c0f7)**: PERF-2 to 2g, 3, 4, 5a, 5 met
(PERF-5: FB-04 IAPWS calls 260 to 129, warm about 945 to 885 ms, no digest moved; codex PERF-5-RES pending; stop
PERF-5-3 fix accepted). VR merged locally 9df14399, push stopped; card `ofs-line07-vr-push` open on the Desk. Next: one reviewer pass on wp/PERF (P1), then PERF-6 (Sonnet, P1 timing rerun on a quiet host, after K0d's check; card notes: PERF-4 fresh-process 1 to 1 vs in-process 3 to 1). wp/K0 CI 49241525454 at 4efce718 FAILED: ruff E501
(K0d fixes) and the AVX-512 Ubuntu default-dispatch differential (LINE07-K0-CI2; codex: unresolved, a one-ulp input
flip; next K0e, a CI diagnostic, after K0d; Q4 = the reviewed AVX2 default fingerprint only) and K0d
(opus-engineer, worktree k0, brief `docs/briefs/LINE07-K0d.md`; commits up to 4a090b46; its full `scripts/check.sh`
runs as `k0d-check`, PID in `~/.cache/line07/k0d-check.pid`, log `~/.cache/line07/k0d-check.log`; the agent resumes on
its notice). **PERF-2b acceptance met** (orchestrator ran the resume steps, wp/PERF 6c093f2b: 22/22 rows reconstructed,
362 leaves, controls 5/5, without_PERF2 = 1b705c14, 22 tests passed; regen worktrees removed). Codex PERF-2b-RES (10:59Z): identity accepted on this
pack; one judge defect to fix before the manifest (PERF-2d). **Gate P0 met** (LINE07-P0-passed). **wp/K0 CI** at 4efce718 (watch task bkcov2d22): when it ends, read the
ARM NaN split and the Ubuntu fingerprint (Q4: nominate the exact default-dispatch seed fingerprint only). After K0d:
judge, push wp/K0, CI, refresh the inventory from CI artifacts (command in K0_DECISIONS K0d), then the
**conditional** ADR 0079 acceptance card via hub (K0 evidence, codex K0-RES Q1-Q3, Q4, R-1087 with the GCC and
Windows rulings, package `openflowsheet-native`, opt-in install; no distribution clearance). After PERF-2d: PERF-3/PERF-4 (disjoint files, may run in parallel), PERF-5, PERF-6, P2-0a. Long jobs go through
`.claude/skills/line07/run.sh` (registered with jobwatch; no quiet windows on TR09).
**wp/VR green** (CI 49165151416 at e841c340); manifest `tested` 4a2b8d6b (local); card `ofs-line07-vr-merge` with the
user (A: merge 4a2b8d6b, F0, harvest and F1 tests, registry check, push main, delete worktree; B hold). On hub's
doorbell: verify, then act on VERIFIED only.

1. VR: VR-4 done; wp/VR pushed at 2a7a8f70, CI watched (log `~/.cache/line07/wp-VR-ci.log`); when green: manifest
   `tested` WITH its harvest rows updated in the same commit, merge card (Desk); then push wp/VR, CI on all legs (watch q_decanter, note §9 Q3),
   merge card (Desk).
2. **P2 design (the user 2026-12-13: proceed with the design):** brief `docs/briefs/LINE07-PERF-P2D.md` (architect,
   note `docs/derivations/PERF-P2-design.md` plus a proposed ADR). Launch it at the first free agent slot (VR-3 or
   PERF-1 reporting; launched 2026-12-13 in VR-3's slot). Pilot and profile are in (wp/PERF 8e405f27 profile-run2; pilot cd256614): F5 cold 395 s, PR
   53 %, flash search 46.5 %; **F5 c2 7909 s** (1 % spec change, 20x base): a finding for the design and the card.
   PERF-1 reports: judge on its acceptance. Then the timing baseline via `.claude/skills/line07/run.sh
   perf-p0-timing ...` (command in `docs/PERF_DECISIONS.md`) on a quiet host (no VR suites running). Then PERF-2
   (P1-1, P1-2, P1-5) and, beside it, the P2 design pass (architect) on P0's profile with compiled kernels in scope
   (the user 2026-12-13; DECISION LINE07-PERF-compiled; codex's PERF-REV-2 answer folded in; an ADR before any build
   change). Questions for the user: the decanter budget (aspiration 2 s) and M2 (OQ-4); both go on the budget
   card (Decision Desk; the user 2026-12-13: every decision via the Desk, never in chat).
3. **W3**: one WO merging main into wp/W3 (conflicts in `verify/phase_check.py`, registry re-pin, 31 mypy errors,
   the joint D5 (d) x trial-map control, triage 3.2b); the U-2 card; WO6; close-out (triage 2.1c). Paused by the
   PERF gate unless it counts as merge work (ask the user at the budget card).
4. **1.0 contract revision**: deferred to 0.8 planning (DECISION LINE07-C10-feedback).
5. Then WT, the X items, REL070.

## Open peer requests (blocking reviews: ID, decision needed, reply-by; one follow-up, then the user)

- Closed: VR-MERGE-1 answered 02:13Z (`docs/reviews/VR-MERGE-1-codex.md`): no objection to A.
- Open card: `ofs-line07-vr-merge` (sent 02:3xZ): on VERIFIED A, run the action text in
  `docs/briefs/LINE07-VR-merge-card.md` verbatim, then write `executed`.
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
