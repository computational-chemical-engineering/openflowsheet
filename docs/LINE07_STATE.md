# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-13)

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

**PAUSE in force (card `ofs-line07-perf-gate` VERIFIED A, 2026-12-13): no new feature work order starts until
PERF passes (P0, P1 bit-identical, budgets signed on a later card, P2 unless waived, codex's P3 rerun).** Only
X08's merge and VR-1..3 continue. Card `ofs-line07-vr-amendments` VERIFIED A (defaults Q1, Q2, Q4, Q7): VR on wp/VR
after X08 merges, `executed` at VR-1's launch. Running: Windows rerun of CI 49044228072 (attempt 2, job 150929800038; background watcher, log
`~/.cache/line07/x08-ci4b-watch.log`; Windows job started 04:24Z, expect about 08:30Z). Codex inbox watcher:
`hubmsg wait --name OpenFlowsheet-TR09` in the background (restart after a reset). PERF-0 done (plan `docs/derivations/PERF-plan.md`; codex's amendments in as §0.1 A1-A5,
2026-12-13). No agent running.

1. **X08 merge (LINE07-X08-CI4):** attempt 1 green on ubuntu, arm, macOS (k+4 passed), default-install; Windows
   lost its runner, rerun as attempt 2. When it ends: Windows green -> `python ~/.cache/line07/x08_manifest.py "windows-latest
   attempt 2 <totals>"` in the x08 worktree, `tests/test_evidence_manifests.py`, commit the manifest alone on wp/X08 (no push), fill MANIFEST_SHA
   and the Windows totals in `docs/briefs/LINE07-X08-merge-card.md`, DECISION-REQUEST to hub. Windows red -> read
   its check.sh steps; a test failure goes to a fix WO, a second runner loss to the user. On VERIFIED A: merge with
   the two conflict resolutions on the card, F0 + `tests/test_sl19_slice_e2e.py` on main, push main, delete the
   x08 worktree and perf0.
2. **After the X08 merge, two slots:** `wp/VR` from main (worktree `.claude/worktrees/vr`), VR-1 (opus-engineer; brief `docs/briefs/LINE07-VR-1.md` written,
   from the VR note §7; write `executed` on `ofs-line07-vr-amendments` at launch),
   then VR-2, VR-3; reviewer; CI; merge card; milestone mail to codex. In parallel `wp/PERF` from main, PERF-1
   (PERF-plan §8) with codex's amendments (PERF-plan §0.1 A1-A5, in).
3. **W3** (W3-D5-1 PASS, head 0f52eaac). After X08 is on main: one WO merging main into wp/W3 (conflicts in
   `verify/phase_check.py`, registry re-pin, the 31 mypy errors, the joint D5 (d) x trial-map control, triage 3.2b);
   the U-2 card (text `docs/derivations/W3-U2-card-text.md` on wp/W3); WO6; W3 close-out with slice §7 vs gate table
   reconciled (triage 2.1c).
4. **1.0 contract revision** (the user's Q1-Q8 feedback via codex, LINE07-C10-feedback): one specifier pass in a free
   slot off the critical path (revised `docs/roadmap/1.0-contract-draft.md`, ADR and roadmap amendment text; Q5's
   fourth study as a separate option with cost; never the ammonia manuscript). Agreed points: `docs/roadmap/1.0-contract-revision-notes.md`
   (mail to codex via hub, milestones only: VR ready, draft before the card). Census, performance and gap assessment,
   and the 0.8-1.0 priorities first in 0.8; then one Desk card (A with the fourth study, B without, C hold).
5. Then the tail (WT), the X items, REL070 (line file carries the per-exit table, triage 2.1d; the four W3 outcomes
   and the `local` qualifier, 2.1a-b; the 3.3 manifest guard in the RC preflight).

Older positions and next-action blocks: `docs/LINE07_STATE_history.md`.

## Open peer requests (blocking reviews: ID, decision needed, reply-by; one follow-up, then the user)

None open. PERF-REV-1 (codex, PERF-plan §3 and P1-5) answered 2026-12-13 09:23Z, adopted as PERF-plan §0.1.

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
