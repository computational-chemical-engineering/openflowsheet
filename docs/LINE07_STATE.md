# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-24, early morning; clock `date -u`)

Ledger (`python3 scripts/wo_ledger.py --check`; the SessionStart hook prints it and flags this line when stale):
`WO-LEDGER 0.7: wo 247 (merged 220, judged-pass 13, running 0, briefed 1, open 0, moved 5, dropped 0, judged-miss 8); exits 47 (met 44, partly 3, open 0, moved 0); line items 8 (met 8, open 0); problems 0`

- **The ledger is the work list** (`docs/LINE07_WORKORDERS.yaml`; `--next`). This file adds only what it cannot hold.
- **Pace:** the budget brake under Next action.
- 0.6.0 released. main is pushed at 4935f8ece. Register next free: **R-1137** (R-1136 is surface link c_19; on wp/REL070).
- **F5: MERGED** (2d509343, pushed; CI 51084207181 green at the branch head, F0 PASS on main), with X11-T1 (X11.4 met) and PRISMA-WO4.
  main's own CI run 51133378047 is **red by bookkeeping only** (ledger rows committed after the push); F4's push carries the fix. Look at its other legs once.
- **F4: MERGED** (c0941e82; CI 51183400551 green at c31ebd9f, F0 PASS on main); E-F4-1 to -8 met.
- **F6: MERGED** (52cd90cdc; CI 51290307404 green at 27f273dd9, F0 PASS on main); E-F6-1 to -22 met.
- `compiler_sha256` differs on each branch: each merge re-pins once with both causes (F5-MM's section is the model).
- Worktrees: f6run (= wp/REL070; rel070a and rel070b are merged and removed), k0, k1p, scaleb, d08x13 (0.8), codex-review-20261212. TR09 browser: read hub's `shared/tr09-browser/README.md`, ask hub, lock.

## Wall clock per package (fast-lane card item 3; dates UTC)

| Package | Started | Code complete | On main | Note |
| --- | --- | --- | --- | --- |
| PERF (P0, P1) | 12-13 | 12-15 | 12-16 09:40Z (749f67ef) | F5 cold 398 -> 108 s; CI 4 h 50 min |
| RR | 12-14 | 12-15 (f7952f53); closed 12-16 09:55Z | CI 49799895636 from 12:45Z (first run red: RR-pins-1) | 903 capped RR calls -> 0 |
| POL | 12-14 | 12-15 (428acc01) | after PERF, close-out, CI | F0 `--diff` |
| E0 (cold start) | 12-16 14:50Z | 12-16 15:58Z (8d41ab21); review + fixes ec107bab | | F5 cold 3.56 -> 2.54 s |
| STAB1+FL1+VS1 | design 12-15, code 12-16 08:00Z | STAB1-WO1 12-16 08:20Z (79 min); FL1-WO1 09:15Z (43 min); VS1-WO1 09:53Z (41 min) | | combined branch wp/STAB1; VS1-WO2 11:30Z (about 1 h 30 min); VS1-WO3 12:02Z (37 min); VS1-WO4 from 12:10Z |
| W3 (Seider VCM, row 5) | 12-11 (registration 330e1248) | 12-19 b1bcead6 (WO6/WO7 PASS 12-18; CI1 fixes 12-19) | 12-19 16:00Z (2ce21054) | CI 50489237428 about 3 h; one count re-pin |
| F6GAP (CAP-PILOT-2) | 12-21 01:33Z (design F6GAP-S 12-20 11:03Z) | 12-21 13:01Z (5cf48f1a) | 12-21 19:14Z (221aea96) | CI 2 runs, CI1 red 4 categories; report CAP-PILOT-2-report.md |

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

**Limits:** at most 3 agents (hub, 12-23), 0.7's work only until the budget resets (Thu 12-24 13:00 CET); about 7 cores; wide runs only through
`~/.cache/line07/wide.sh <tag> <paths>` from the worktree, in the background.

0. **REL070 is open** on branch `wp/REL070`, worktree `.claude/worktrees/f6run` (the old test-run worktree, reused). **This copy of the state file is newer than main's** until `wp/REL070` merges; main is 4935f8ece = origin/main.
   **Done on wp/REL070:** L1 (line file, note `docs/briefs/REL070-line-0.7.md`), WA, WA2, WB, WC, the review and its fix round, K3a (version 0.7.0, harvest). All judged and merged.
   **K3 = 0aa42e0229e06759ad13f6439724f7432b43ccdf, J = b5a778006de99ef00f1497a143574b3a4ef2355a, C = ce884f411a2f2347145b9b77e6a29fda9c25ecf2** (K3b, J2 judged PASS; the first J's stop is closed by card `ofs-line07-rel070-real-rerun` A, executed; the presign card stays in force).
   **C ce884f411 STOPPED** (two pinned digests contain the version); its records: branch `wp/REL070-c1`. **The candidate is now C2 = 60a3cd7a2c38dda6e1eac4b5b536e5802bdf6b3d** (tests only, R-1135; same K3 and J), card `ofs-line07-rel070-c2` A VERIFIED 12-24. The whole suite passes at C2 locally.
   **REL070-RC2: PASS, judged** (log `REL070-RC2-JUDGED`): all steps, both CI runs (51469245905, 51469244729) and 18 of 18 items at C2; records and lapse report committed (d65937ae6): only `V17 carry` and `V14 (b)` lapse.
   **NEXT ACTION (RP §9.2; presign card `docs/briefs/REL070-presign-card.md`):**
   1. DONE 12-24: `V17 carry` row (9e95085ff; card executed). DONE: verdict da78c0f02 `docs/reviews/REL070-verdicts.md`: 15 PASS, V14 (b) and X31 (c) FAIL as at 0.6.0, no new C.
   2. **Waiting: card `ofs-line07-rel070-dates`** (text `docs/briefs/REL070-dates-card.md`, sent to hub 12-24). Step 18 refuses `V17 carry` (dated 12-23, RP §8.4) and
      would refuse a V14 (b) row on the presign card (12-21, before `Judged`). Never re-date or relax. When signed: fetch the card and keys, verify with A's text, then in
      `release/acceptances.md` write the `V14 (b)` row (scope as now, fingerprint at C2 `fa39555e2ba1b1e55bf823c81a11a305d741c8525cfdf69ebbda40c60c0bbf83`) and the new answer cell of
      `V17 carry` (fingerprint 680bf0a9... unchanged), both with the signature's UTC date, old rows to History; `--lapses` must show seven `stands`; then `executed`.
   3. DONE: REL070-H part A (ledger b5acae78c, notes 5029808ae, five `PENDING(F1)`). **No agent and no job runs.** hub filed the dates card 05:10 CET, pushes the user about 07:00 CET and rings when it is signed.
   4. **Part B** (fresh engineer, after item 2; brief `docs/briefs/REL070-H.md`, its last section): fill `PENDING(F1)`, the released-codes sentence, H1 (manifest `tested`, alone), H2, step 18 at H2 must print `v0.7.0 tag may be proposed: YES`, H3.
   5. Merge to main, F0, push, main's push run green, dry run, verify the presign card, dispatch. PyPI is the user's. Both REAL attempts go in the release log (verdict F-7).
   6. Remove trees `rel070-gate`, `rel070-gate2`, `rc-c-070` and the old runner's (`rel070-cut/rc/{idaes,nlp}-wt`). `rc-c2-070` and its runner's trees are gone; `rel070-cut2/` stays.
   **Owed to hub:** one line when tag v0.7.0 exists or the release stops.
   At the cut: the notes show each new package's manifest visibly (RP §10).
0a. **main's CI is green** at 4935f8ece (run 51342252994, all four legs, default-install, identity). The dispatch of 0.7.0 needs the push run after the release merge green too.
0b. **F6 is merged** (52cd90cdc, F0 PASS on main, pushed); L07-6 and L07-7 met; `--ready` YES. `executed` on card `ofs-line07-f6-adr` is written. The 12 merged worktrees are removed (branches kept).
   In this worktree put `/home/eajfpeters/Code/OpenFlowsheet/.venv/bin` first on PATH (ledger, commit hook).
   Harvest tests fail in the main checkout only (LINE07-HARVEST-LOCAL): run them in a clean worktree.
0c. **Presign card** `ofs-line07-rel070-presign`: **A VERIFIED** 12-23 (log). Valid until **2026-12-28 23:35 CET**; all its conditions must hold, any miss is a stop and a card. Verify again before the merge to main and before the dispatch. PyPI stays the user's. Tell hub when the tag exists or the release stops.
0d. **Parked until the brake lifts:** D08-X13-CHECK2 (brief written; X13's WO2 and WO3 wait for it); a derivation check of `docs/derivations/F7-rulings.md`, then ADR 0066's card (`docs/briefs/F7-ADR-card.md`). SCALE-B is in 0.8 (wp/SCALE-B 5d01581e).
0e. **Done:** the trust wording (card `ofs-line07-review-wording-2` A) is on main, 23d31d379, and goes out with F6's push. LINE07-DOCFIX 2e72e014a is in wp/F6-INT; c0b35104d is dropped, so remove the docfix worktree with the others.
1. Judge each running agent on its brief: read the `src/` diff and the wide run's log; my own complete run at each package's
   merged head. Log, ledger row, commit. Next: items 0, 0f.
2. **Reset the context as soon as no agent runs** (it is far above 150k).
3. F4, F5 and F6 are all merged.
4. REL070 when `--ready` = YES (rel050 order; presign card A, verify with `docs/briefs/REL070-presign-card.md` A).
Briefs: hard budgets were passed by every engineer today (138k-229k of 90k-130k); keep splitting. Name `tests/f6` and
`test_perf2_reconstruct.py` in every code brief, and a temporary directory per work order.

Owed at REL070: the notes name the F6 amendments' limits (card `ofs-line07-f6-adr`: second start not recorded, 1.254 against 1.3, F6-SATB-4 and -5, no transport in a `std.*` stream table, no legacy family closed); E-F5-2 not met (75 of 82) and three F5 items moved to 0.8 (Q5.A10 (a)'s attempt record,
Q8.A7's kinetic heater, Q8.A5's salt disappearance; card `ofs-line07-f5-adr-am10` A), and that a run does not detect a property method whose own reference state is
wrong (F4R-4, check in 0.8; card `ofs-line07-f4-adr-review` A); F6's limits (E-F6-15's thin margin;
S2, Q-F6-WO7b-E, beta = 1 start, flattening not verified, replay needs the local template: `docs/reviews/F6-review.md` ruling 9); L12's agent numbers to `v17-c3`'s (audit D9); a trace-flow derived probe or T specification fails its check (F6-FIX M1); `msg_catalogue.py freeze` **after the release on main**, on v0.7.0's catalogue (DECISION H-A-F1: missed at K3); X17 Q1 (NSRDS-NBS 10); wilson-ig-v2 hash
fff6d9ebaea2 -> 5d3b7b9d70d8 in the notes; ADR 0080 text for F6GAP A1 F4, A2 F7. At the close-outs: F8 manifest
E-F8-7 limitation out of date; E-F4-8 run-level clause unnamed in any manifest. Backlog (not critical path): CH docs
anchor sweep, LINE07-CH-BL-TWOPHASE, LINE07-CH-BL-SATBETA, CI1-4, CI1-5, F6GAP-6/-7, LINE07-TESTHEALTH-MPDPS, P6
smoke test. Push: `git -c credential.helper= -c credential.helper='!gh auth git-credential' push` (LINE07_RULES:97).
Every code brief names the code-health rule and the pre-push lint rule (whole-tree `ruff check .`, `ruff format
--check .`). Never tell an agent to wait on `pgrep -f`.

**Decisions only via the Desk** (the user 12-22): never end a turn waiting on the user without a card filed through
hub; an interruption stops that one action, not the independent work.

Card `ofs-line07-prisma-zenodo` A VERIFIED (applied; `executed` at F5's merge). Waiting for the user: code_health's card cce-antigaming-markers (theirs).
Parked to 0.8: compiled PR, the new-z edge bracket, K0e, K1, F5 start flash, batch interface, ADR 0080 D7.9 question.

## Open peer requests (blocking reviews: ID, decision needed, reply-by; one follow-up, then the user)

- Closed: CAP-PILOT-RES-1 (codex 09:33Z, `docs/reviews/CAP-PILOT-RES-1-codex.md`; adopted 10:20Z: report corrected, run.sh guards c387790e). **Card `ofs-line07-cap-pilot-2` A VERIFIED 10:22Z** (rule in LINE07_RULES; start after CH07 MM merges and the GAP-1/GAP-2 rulings exist; the rulings go to a specifier when a slot is free; `executed` at the start) (text `docs/briefs/CAP-PILOT-2-card.md`; A: second trial on GAP-1/GAP-2 after CH07 MM and their rulings). Line backlog from RES-1 (not critical path): `w3_vcm_reference.py` to `mp.workdps` (bit-identical outputs; test-health item, LINE07-TESTHEALTH-MPDPS); P6 installed-package smoke test with explicit required collection before the next push of a branch with `scripts/` consumers; P2 acceptance-record format and judge, tested on the A2/A6/A7 calls, at the second trial's start.
- **Open: CAP-PILOT** (codex-OpenFlowsheet mail 21:08Z, hubmsg inbox `20261219T210811-codex-OpenFlowsheet-0a4c.md`;
  reply sent 21:10Z `20261219T211028-OpenFlowsheet-TR09-bf86.md`). Capability-contract procedure pilot. Owed by me: draft
  `docs/briefs/CAP-PILOT-claude.md` (Claude-side operating instructions, mapped onto the line07 skill); check X10G
  remainder touches none of CH07's five modules; then a Desk card via hub 'run X10G under the capability contract'.
  Live pilot only on a VERIFIED card (it changes LINE07 rules). Dry run on W3 with codex's trial tool
  (`.claude/worktrees/codex-review-20261212`), which I check against LINE07_DECISIONS (grep W3-).
  21:15Z: DECISION-REQUEST sent to hub for card `ofs-line07-cap-pilot-1` (A: one trial, single outcome brief, local
  preflight, named capability recorded first; excludes CH07 and releases. B: dry runs only). Act only on VERIFIED with
  the exact A text (in the hub message 21:15Z; hub files it). **Signed A 21:14Z, VERIFIED 21:25Z**; rule in LINE07_RULES.
  **Capability chosen: F6-WO6** (std.* equivalence, retirement rule, v1 adapter; ADR 0065 D17; E-F6-5, -6, -20, -21).
  Record and outcome brief `docs/briefs/CAP-PILOT-F6WO6.md`. **START it by its section 8 checklist right after
  CH07-M1 is launched** (slot 2; PC waits). Write `executed` on the card at the start.
  Next: choose the capability, commit its record, start, write `executed` on the card.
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

- 0.8 workflow (OFS-08-WORKFLOW with codex, closed 12-21 15:16Z): joint proposal in worktree review/codex-2026-12 at 20273031, `docs/reviews/OFS-08-workflow.md`; agreed points in LINE07_DECISIONS 15:20Z and 15:25Z. Targets only (1.5x elapsed, 2x throughput); input to 0.8 planning, no rule change.
  **Code health for 0.8 (the user 12-21 ~16:00Z, chat): keep it high, above 9.0 preferably, not gamed.** Measured (codehealth scan, python@0): v0.5.0 9.07, v0.6.0 9.04, main 1212fe75 8.82 (debt 2156 -> 3182, +1025; 833 of it in 15 files new in 0.7: units_v2/reactivation 5.8, units_v2/compile 4.8, phase/multiphase 6.0, verify/tpd_search 5.7, phase/trials 5.9, phase/stability 7.4, application/v2_compiled_run 5.2, ...), wp/F6GAP 53cfbf9b 8.81. Proposal given to the user (0.8 planning): new and rewritten files land at health >= 9.0 or with a reviewer-accepted reason; repo health never lower at a package's merge than at its start; a CH08 paydown (CH07 procedure, bit-identical) on the worst 0.7 files early in 0.8; the codehealth PostToolUse hook on for engineers (not enabled now); anti-gaming kept: `[diff] strict`, profile pinned, no scope change without a decision, reviewer reads relocations, F0 bitwise, report debt/kNLOC, functions with debt, brain and suppressions beside the score. CI job stays informational (a blocking ratchet invites gaming).
  Infrastructure agreed with the user 12-21 ~15:40Z (chat): first 0.8 work order (Opus + reviewer) = (1) reviewed check-command manifest and runner in `scripts/` (thread pins, cheapest-first, prerequisites separate, affected-only mode, coverage test, replay on F6GAP cand-1 and its fix; full set under 30 min), replacing the uncommitted `~/.cache/line07/gensweep.sh`; (2) path-portability pytest for generated files. Docs by the orchestrator: `line08` skill, state, rules, decisions; shared-ID reservation table; outcome-brief and engineer-prompt templates from CAP-PILOT-2. Optional: reviewer.md "attack a plausible wrong solution". Outcome briefs as the 0.8 default need a Desk card, filed at 0.8 planning after 0.7.0. Parallel sweep later, measured.
- Codex open source fund application submitted 2026-12-20 about 10:45Z (research repo 85e8bd2,
  `proposals/2026/openai-codex-open-source-fund/form-input.md` "After submission"): if granted, Codex develops 0.8-0.10
  with a month-1 pilot. No change to LINE07 until the user decides; relevant at 0.8 planning.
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
