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

**Position (2026-12-15 ~02:00Z; no agent of this session running).**

- **wp/PERF (worktree perf, head 3eab503b, local): P1 code complete and reviewed.** PERF-2 to 2g, 3, 4, 5a, 5, the
  reviewer pass PERF-R (`docs/PERF-review.md`, must-fix 1, should-fix 4) and its fix round PERF-5b all met (LINE07
  decisions log has each judgment). Cache on `composed.iapws95-v1` only (PERF-5b-1); judge baseline mode
  `run.py --identity HEAD --identity-baseline BASE --mode count` (PERF-5b-3). compiler_sha256 8746d30f1b83 unchanged.
  Codex PERF-5b-RES pending (question PERF-5b-4: should a comment-only edit in a COMPILER_MODULES file move every
  certificate; a fast gate pinning compiler_sha256?): ANSWERED 17:38Z (`docs/derivations/PERF-5b-RES-codex.md`):
  8b false PASS on skip flags; keep D3; add a digest pin. PERF-5c MET (wp/PERF 65c67bcd, the P1 head). **PERF-6 STOPPED** (host load; see LINE07_DECISIONS 2026-12-14):
  rerun overnight by the orchestrator after the K1 pilot's timings (`run.sh perf-p1-timing`, out
  `evidence/PERF/65c67bcdbfbbe1be23e5756082264500748e469c/timing-run2`, move the failed timing-run1 aside first);
  protocol 284cd816aaa5. **PERF-6 timing rerun RUNNING** (job `perf-p1-timing2`, started 23:40 CET by the orchestrator, out
  `.../timing-run2`, log `~/.cache/line07/perf-p1-timing2.log`; keep the host quiet, no agent with local runs until it
  ends; then a fresh Sonnet for count run, judges, card (`~/.cache/line07/perf6-card.py`), manifest). **K1 pilot
  DONE** (pilot/K1P 8d15e63c, card executed): per call 81x, F5 cold slower (RR cap, finding K1P-F1); codex RR-1
  (`docs/derivations/RR-1-question.md`) asked, reply-by 12-15 12:00Z; then an RR stop-test WO. **main pushed** 05f59301 (vr-push executed);
  main CI 49390640682 and 49390640800 running. Was: **PERF-6 running** (sonnet-implementer, perf
  worktree, brief `docs/briefs/LINE07-PERF-6.md`, started 2026-12-14 ~19:20 local; hours: timing then count run via
  run.sh `perf-p1-timing`). Keep the host quiet: no second agent, no local tests until its timing run ends. Was: **PERF-6** (sonnet-implementer, brief to write:
  `docs/derivations/PERF-plan.md` §8 row PERF-6 and §9 gate P1: rerun the frozen protocol in timing mode at the P1
  head on a quiet host, same protocol digest; the §6 tables in `evidence/PERF/<sha12>/card.md`; the P1 manifest with
  the harvest step; card notes: PERF-4 fresh-process replay fill 1 to 1 vs in-process 3 to 1 (codex PERF-4-RES);
  F5 count-mode cold after P1 was 109.9 s, P0 timing median 398.1 s). Then the PERF merge card via hub.
- **wp/K0 (worktree k0, head f9d1396e, pushed):** K0d and K0d2 met (licences `--check` pass with 4 rows pending a
  refresh, `--release` FAIL by design). **CI 49346250271 running**, watched by background shell `b75s46x4v` (`gh run
  watch --interval 300`; log `~/.cache/line07/k0-ci-49346250271.watch`; after a reset its notice still arrives).
  When it ends: refresh the 4 pending inventory rows from its artifacts (commands in wp/K0 `docs/K0_DECISIONS.md`
  :236-245), then **K0e** (opus-engineer, brief to write): codex K0-CI2's AVX-512 diagnostic (save the failing arrays,
  replay on the same runner and wheel with AVX-512 on and off, first divergent intermediate) **plus** codex
  PERF-R-RES B's stable-ABI requirement (`native/CMakeLists.txt` makes `Development.SABIModule` optional; nanobind
  3.1.0 cmake :463-467 drops STABLE_ABI silently: require it, Py_LIMITED_API, Windows PE imports `python3.dll`, the
  same wheel on 3.12 and 3.13+) **plus** CI reading METADATA/PKG-INFO licence fields from built artifacts. Then
  **K0f**: the isolated llvm-mingw UCRT x64 probe beside MSVC (the user's question; codex PERF-R-RES B lists the
  requirements; verbatim `docs/derivations/PERF-R-RES-codex.md`); a Desk card only if a switch is proposed. Then the
  conditional ADR 0079 acceptance card.
- **Budget tight (hub 2026-12-14):** weekly 75 %, reset Thu 2026-12-17 13:00 CET; other coding sessions paused, this
  one exempt. Until then: PERF-6, the K1 pilot and (if ADR 0080 accepted) WO-POL-1 only; one agent at a time where
  possible; K0e and W3 wait.
- **Pre-1.0 policy** signed (card `ofs-line07-pre10-policy` A, executed): rules bullets in `docs/LINE07_RULES.md`;
  standing merge approval in force. ADR 0080 drafted (d611b805); acceptance card `ofs-line07-adr0080` open (rec A:
  trimmed D11, lean WO-POL-1 next); codex ADR0080-REV requested (non-blocking).
- **K1 pilot card `ofs-line07-k1-pilot` signed A, VERIFIED** (19:20:31Z, tolerance not bitwise): launch
  `docs/briefs/LINE07-K1P.md` (opus-engineer) when PERF-6's timing run ends (after the vr-push checks); write
  `executed` when the pilot reports.
- **VR:** merged into local main 9df14399 (card `ofs-line07-vr-merge` executed, STOPPED before push: harvest a50 fails
  in the main checkout on a git-ignored local file; clean-worktree checks pass). Card **`ofs-line07-vr-push` signed A and VERIFIED**
  (19:08:44Z): execute A verbatim (card text) as soon as PERF-6's timing run ends (DECISION LINE07-VRPUSH-defer),
  then write `executed` on the card.
  Follow-up WO (small, branch): `scripts/t08_support_matrix.py:291 _manifests` skips git-ignored paths, with a test.
- main is about 90 commits ahead of origin (the VR merge plus docs-only LINE07 logs), all local.
- Briefs give each agent its own scratch subdirectory (a K0d/PERF scratch collision happened once).

Long jobs go through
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
