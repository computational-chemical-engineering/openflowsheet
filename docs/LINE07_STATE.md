# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-20, 09:45Z; see Next action for the current state, clock `date -u`)

- 0.6.0 released. main local ahead of origin/main (aab70a08) by docs/log commits only. Register next free: **R-1126** (R-1124, R-1125 on wp/F6WO6) (R-1122, R-1123 on wp/W3)
  (proposed on branches: X09 R-1092..R-1095 + R-1121, X10G R-1096..R-1099, X17 R-1100..R-1104, X11 R-1105..R-1110,
  PrISMa R-1111..R-1116, W3 R-1117..R-1120; R-1089..R-1091 on main).
- On main: v17-c3 (G17 MET), F4/F5/F6/F8 slice, X08, VR, PERF, STAB1F (RR, STAB1, FL1, VS1).
- On main as well: W3 (2ce21054, 12-19), E0 (7a3d3afb), X10G (2dc25d27), X11 (ccaee322), X09 (19626c66), PrISMa (624743ba; WO4/A21 waits
  for the user's Zenodo approval). main last pushed 40a7c158 (12-19 20:15Z, PERF-VCM merge).
- **wp/X17** 59e389f7: manifest tested at 93f58df0 (X17-FIX2 PASS). Left: merge main into wp/X17 (c_18 -> c_19
  renumber), CI, merge.
- Worktrees: perf-vcm (wp/PERF-VCM, pushed 9abd491c), x17, k0, k1p (0.8), codex-2026-12.

## Wall clock per package (fast-lane card item 3; dates UTC)

| Package | Started | Code complete | On main | Note |
| --- | --- | --- | --- | --- |
| PERF (P0, P1) | 12-13 | 12-15 | 12-16 09:40Z (749f67ef) | F5 cold 398 -> 108 s; CI 4 h 50 min |
| RR | 12-14 | 12-15 (f7952f53); closed 12-16 09:55Z | CI 49799895636 from 12:45Z (first run red: RR-pins-1) | 903 capped RR calls -> 0 |
| POL | 12-14 | 12-15 (428acc01) | after PERF, close-out, CI | F0 `--diff` |
| E0 (cold start) | 12-16 14:50Z | 12-16 15:58Z (8d41ab21); review + fixes ec107bab | | F5 cold 3.56 -> 2.54 s |
| STAB1+FL1+VS1 | design 12-15, code 12-16 08:00Z | STAB1-WO1 12-16 08:20Z (79 min); FL1-WO1 09:15Z (43 min); VS1-WO1 09:53Z (41 min) | | combined branch wp/STAB1; VS1-WO2 11:30Z (about 1 h 30 min); VS1-WO3 12:02Z (37 min); VS1-WO4 from 12:10Z |
| W3 (Seider VCM, row 5) | 12-11 (registration 330e1248) | 12-19 b1bcead6 (WO6/WO7 PASS 12-18; CI1 fixes 12-19) | 12-19 16:00Z (2ce21054) | CI 50489237428 about 3 h; one count re-pin |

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

Position 2026-12-20 19:35Z. **No agent running.** Two background jobs (they survive a reset; their notices arrive):
- **`ch07-vr-g5w`** (`~/.cache/line07/ch07-vr-g5wait.sh`, log `~/.cache/line07/ch07-vr-g5w.log`): waits up to 3 h for
  1-min load < 1.5, then runs VR's G5 count pilot (`ch07-vr-g5q.sh`: perf count pilot at wp/CH07 6c1a114d into
  `~/.cache/line07/ch07/vr-counts-q`, `counts_equal.py mm-counts vr-counts-q`, unmoved). Pass = `PASS counts files=3
  samples=4` with flags []. Host load from other sessions was 2.7 (protocol threshold 2.0): three runs so far had
  `load` flags only, counts equal each time. If it ends `no quiet window`: rerun it later (night).
- **F6WO6 CI3** 50655184537 at 8960cc8f (watcher `~/.cache/line07/watch_run.sh`). On green four legs: merge commit into
  main (card `ofs-line07-f6wo6-merge` A: re-verify with `docs/briefs/F6WO6-merge-cards.md` text before acting), F0 on
  main, push main, `executed` on the card, delete the f6wo6 worktree, finalize `docs/briefs/CAP-PILOT-F6WO6-report.md`
  (CI row: 3 runs) and send it to the user via hub. Then start CAP-PILOT-2 (below). On red: read every failing leg.

**CH07-VR reported** (wp/CH07 6c1a114d, "## CH07-VR" in docs/CH07_DECISIONS.md): debt 294.8 -> 69.8 (contract 20.4
<= 32, v2_compiled_run 49.4 <= 85), G1 RULE-2, G3a 4628/0, G3b 309/0, G4 F0 PASS, G6 DIFF PASS, G7-G10 ok, bitwise
8534 calls 0 differ. **Judgment pending only G5.** G2: 2 failed, 25108 passed: `test_t07_conformance::
test_the_budget_of_the_scenario_runs` (alone serial 51.23/50.86 s base, 51.69/52.03 s head, +1.6 %, budget 120 s) and
`test_perf_runner::test_perf_boundaries_are_exclusive_and_nested_time_leaves_the_parent` (10 ms spin measured 39.4 ms
under 12 workers; passes alone at base and head; VR touches neither the timer nor the harness). **Orchestrator ruling
decided (write it in the VR judgment):** both are load-sensitive timing assertions; RULE CH07-PC-RULE-1 covers both
(CH07-VR-RULE-1: a wall-time interval assertion on code the WO does not touch counts as a wall-budget test). On G5
PASS: write "## CH07-VR judgment" (VR MET), log LINE07-CH07-VR-JUDGED, then the G-END-R reviewer brief (plan section
6 row G-END-R: one `reviewer` over `git diff <CH07 base>..wp/CH07` with `--color-moved=zebra`, the G1/G2 JSONs,
every DECISION CH07-*; weigh CH07-M2-NOTE-1 `# fmt: skip` and FINDING CH07-MM-IMPL), fix round, close, push wp/CH07,
CI, merge.
- **CAP-PILOT-2 ready to launch** (`docs/briefs/CAP-PILOT-2.md`, amended per codex R1, committed d0299124). wp/F6GAP
  holds 3b24444c (trial-1 record frozen) and 139e94c1 (id F6GAP, ADR 0059 Am9; hub told "no card needed": D3). Start
  by its section 11 checklist once F6WO6 is on main; it is critical path, so it takes the second agent slot beside
  CH07's reviewer.
- Brief lesson (FINDING LINE07-WAITLOOP): never tell an agent to wait on `pgrep -f <pattern>`; wait on the
  run.sh/jobwatch job end instead.

**CH07 quiet baselines DONE, recorded on wp/CH07 ee3976da** (01:25Z, at ff90566c; ch07-base worktree removed): G3a 4628 passed 0 failed (13 min);
G3b 309 passed 0 failed (4 min); full 25110 passed, 116 skipped, 18 xfailed, 0 failed (36 min). The chain's own
summary grep missed pytest -q's format; `quiet-done` rewritten by hand with these lines. 

**CH07 position:** WO-0 judged partly met, remedies applied (LINE07_DECISIONS 00:55Z; MASK, G3SPLIT, QUIET).
`.venv-codehealth` at 73465f0; main merged into wp/CH07 baf38471. Order after M1: PC (waits while the pilot holds
slot 2), M2, VC, MM, VR, reviewer, close (plan section 5). Every CH07 brief carries LINE07-CH-GAMING-1 (a') and (a'')
(see the M1 brief's wording) and the G3SPLIT commands.

**main:** 40a7c158 pushed, push CI 50534338188 GREEN all legs (PERF-VCM closed). Local docs commits after it, not
pushed (push only when CI must judge).

Order after CH07 and the pilot: wp/X17 (merge main, c_18 -> c_19 renumber, CI, merge), exit harvest, line items,
REL070 (add `msg_catalogue.py freeze` + `check` at the RC head; close X17 Q1 by reading NSRDS-NBS 10). Parked to
0.8: compiled PR, the new-z edge bracket, K0e, K1, F5 start flash, batch interface, ADR 0080 D7.9 question.

Every brief for code names the code-health rule and the pre-push lint rule (whole-tree `ruff check .` and
`ruff format --check .`, DECISION LINE07-PUSH-LINT-1).

Cards: `ofs-line07-cap-pilot-1` A VERIFIED, `executed` written 00:36Z. Waiting for the user: PrISMa WO4's
Zenodo approval; code_health's card cce-antigaming-markers (theirs).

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
