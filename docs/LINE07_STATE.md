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

**Position 2026-12-14 23:20 CET (timing rerun PID 778913 started about 23:10). No agent of this session running.** Policy changed today (read first):
`docs/LINE07_RULES.md` bullets "bit equality of compiled kernels", "threads", "Pre-1.0 policy", "Standing merge
approval"; ADR 0080 Accepted (trimmed D11), its Amendment 1 on card **`ofs-line07-adr0080-am1` (open)**. Budget
tight until Thu 2026-12-17 13:00 CET (weekly 75 %): one or two agents, only the items below.

Running jobs (their notices reach the new context):
- **PERF-6**: timing-run3 PASS (d0f64eac). PERF-6b (Sonnet) STOPPED at step 3: F1:replay bundle digest None on replays
  2-5 (harness: `child_replay` took the only rerun dir). Fixed wp/PERF **600a4d34** (PERF-6b-a, option 1). Next, on a
  QUIET host (after POL-1 and RR1b end; no agent, no test job): `cd .claude/worktrees/perf && LINE07_EXPECT=1800
  .claude/skills/line07/run.sh perf-p1-f1replay env PATH=<venv>:$PATH PYTHONPATH=src:.:scripts:tests
  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python benchmarks/perf/run.py --mode timing --fixture F1
  --kinds replay --out evidence/PERF/600a4d34284789291dcef847ce65515e916ffb53/timing-run4-f1replay --tag p1-run4`;
  then the step-3 judges with run4 superseding run3's F1:replay, `benchmarks/perf/card.py` regenerated, manifest
  `tested` + harvest (PERF-6 brief step 6) by a fresh Sonnet. Gate P1 items 1, 3, 5, 6, 7 PASS (PERF_DECISIONS
  "PERF-6b"). Medians: F1 cold 2.183 -> 2.123 s, F1 warm 0.323 -> 0.252 s, F5 cold 398.1 -> 108.2 s, F5 c2 7887 ->
  1466 s.
- **POL package code complete**: POL-1, POL-1b, review, POL-fix PASS (wp/POL 428acc01). Next after wp/PERF lands:
  merge main into wp/POL, close-out (Sonnet: WP id `POL`, manifest `tested`, harvest, manifest tests), CI, merge.
- **RR package code complete**: RR1b PASS, review (e53dceab), RR-fix PASS (wp/RR f7952f53; F5 capped 903 -> 0 on both
  backends, state bitwise, 0 real refusals in f5/x08/f6). Next, after wp/PERF lands on main: merge main into wp/RR,
  RR close-out (Sonnet: WP id `RR` by ADR 0059 D3, manifest `tested`, harvest; brief to write), push, CI, merge; a
  quiet-host F5 timing for the record.
- **PERF**: wp/PERF **9ce3df9b pushed**, CI **49664049500** running (watch log `~/.cache/line07/perf-ci-49664049500.watch`;
  push via `git -c credential.helper='!gh auth git-credential' push`). Hold lifted (codex: F5D = VR's four added checks). Green on four
  legs: merge into main (merge commit citing the standing approval), F0 on main, then one commit correcting the
  `VR_MOVED` comment (DECISION LINE07-PERF-comment; F5D's checks are `specification.{n_I_W,n_I_H,q_decanter}` +
  `phase_admissibility.phase_report`), `tests/test_perf2_reconstruct.py` run, push main; then main into wp/RR and wp/POL and their close-outs.
  Red: read the failing job (`gh run view --log-failed`), fix on wp/PERF.
- **Remedies (the user: "start them now"):** FL1 = ADR 0064 Amendment 4 proposed (1227f2a1, R-1090); codex FL1-CHK:
  support with must-fixes (`docs/derivations/FL1-CHK-codex.md`); its derivation-checker running. VS1 = ADR 0081
  proposed (0ed92e6e, R-1089); its derivation-checker running; codex VS1-CHK sent (reply-by 12-16 18:00Z). Next: one
  fix round per derivation (specifier, fresh) folding in the checker's and codex's findings; then the acceptance card
  per ADR (with FL1's OQ-5 and VS1's open questions), then the build WOs (FL1-WO1/2, VS1's WOs; Opus).
- **Running:** FL1 and VS1 derivation-checkers; PERF CI 49664049500.
- Main CI 49390640800 (push of 05f59301): **green** (rc 0; release-only legs skipped).
- **K0 CI 49346250271** (wp/K0 f9d1396e): **green** (every leg that ran; release-only legs skipped). Licence refresh run
  by the orchestrator (artifacts `~/.cache/line07/k0/ci-49346250271/`, refreshed record
  `k0-native-licences.refreshed.json` there, NOT committed): `--check` pass, 1 pending (aarch64 glibc-crt outside its
  ruling's scope, K0-31); `--release` FAIL 4 (that gap + 3 held distributions, K0-30 intended). 5 tests in
  `tests/test_k0_native_licences.py` pin the old pending rows and fail with it: commit the record plus the test moves in
  K0e (after the budget reset).
- Codex inbox watcher `hubmsg wait --name OpenFlowsheet-TR09` (restart after a reset if not running: `pgrep -af hubmsg`).

- **F5 diagnosis (2026-12-15, the user: "first principles")**: `docs/derivations/F5-perf-hypotheses.md` (cost model,
  tests 1-2, H6 binary VLLE invariant at fixed P -> PH bisection to 1e-12 = 44 cold TP per drum flash; H7 saturated
  outlets re-flashed by the verifier, 33 TP each; per-evaluation 2.2 ms vs ~50 us) and codex
  `docs/derivations/F5-REV-1-codex.md` (independent, agrees; early union ablation 8.83 -> 1.44 s per drum flash).
  Remedies 1-3 there need design-lane ADRs (flash D1 amendment; verifier stream-point check; K1). Scratch worktree
  `.claude/worktrees/f5prof` (detached f7952f53; remove when done).

Then, in order:
1. **RR1** (opus-engineer, brief `docs/briefs/LINE07-RR1.md`, codex RR-1 ruling): launch when PERF-6 timing-run3
   ends (it runs F5 solves). The decanter's biggest lever: 98 % of F5's RR iterations are capped calls.
2. POL-1, the combined lean WO-POL-1 (opus-engineer, brief `docs/briefs/LINE07-POL-1.md`, wp/POL; Amendment 1's
   items in one separate commit). Launch with or after RR1, never during a timing run (F0 solves load the host).
3. PERF merge (standing approval: CI green on four legs at wp/PERF's head, F0 on main after) once PERF-6 passes.
4. After the reset: K0e (codex K0-CI2 AVX-512 diagnostic, stable-ABI requirement, licence fields), K0f (llvm-mingw
   probe), K1 proper (from pilot/K1P 8d15e63c: thin wrapper, wheels, qualification, F_B1 per codex RR-1 Q3), W3.

Done today: PERF-5c met; K1 pilot executed (per call 81x; F5 cold 166.7 s native vs 106.2 s Python, RR cap finding);
vr-push executed (main pushed 05f59301); cards pre10-policy, adr0080, k1-pilot executed.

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
