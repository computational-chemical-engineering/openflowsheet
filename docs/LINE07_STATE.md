# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-20, 09:45Z; see Next action for the current state, clock `date -u`)

- 0.6.0 released. main local ahead of origin/main (aab70a08) by docs/log commits only. Register next free: **R-1129** (R-1127, R-1128 on wp/F6GAP; R-1126 check) (R-1124, R-1125 on wp/F6WO6) (R-1122, R-1123 on wp/W3)
  (proposed on branches: X09 R-1092..R-1095 + R-1121, X10G R-1096..R-1099, X17 R-1100..R-1104, X11 R-1105..R-1110,
  PrISMa R-1111..R-1116, W3 R-1117..R-1120; R-1089..R-1091 on main).
- On main: v17-c3 (G17 MET), F4/F5/F6/F8 slice, X08, VR, PERF, STAB1F (RR, STAB1, FL1, VS1).
- On main as well: CH07 (7754d2e3, 12-21, pushed), F6WO6 (1926d913, 12-20; E-F6-5/6 NOT MET), W3 (2ce21054, 12-19), E0 (7a3d3afb), X10G (2dc25d27), X11 (ccaee322), X09 (19626c66), PrISMa (624743ba; WO4/A21 waits
  for the user's Zenodo approval). main last pushed 7754d2e3 (12-21 08:35Z, CH07 merge).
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

Position 2026-12-21 ~13:10Z. F6GAP-MERGE MET (e23a708b); B10 MET (18596dd0); **fix round MET, final 5cf48f1a** (manifest tested at f40c695c; LINE07_DECISIONS 13:10Z). **wp/F6GAP pushed 5cf48f1a; CI run 50806480342 (ci) in progress (B11).** No agent running. A background watcher from the previous segment (`gh run watch 50806480342 --interval 300`) writes `~/.cache/line07/f6gap-ci-watch.log`, last line `F6GAP CI ... watch rc=<n>`; if its notice arrives, rc=0 means green. If no notice: `gh run view 50806480342 --json status,conclusion,jobs` (poll at most every 300 s). Backlog: drifted doc anchors after CH07 -> CH docs-only sweep; LINE07-CH-BL-TWOPHASE (material/model.py `_TwoPhase` field at the next COMPILER_SHA256_PIN move); LINE07-CH-BL-SATBETA (F6GAP paydown (1), flash route to its own module). CH07 merged (below).

**CAP-PILOT-2 / wp/F6GAP: B1-B9 MET at candidate 08851961** (orchestrator judgment, LINE07_DECISIONS 12:05Z); branch
head 9175f733 (`docs/CAP2_ACCEPTANCE.md`). The final `git merge main` was tried and aborted: conflicts in ADR 0059
(two "Amendment 9"), the manifest schema pattern, tests/test_evidence_manifests.py. **Next action: CI2 50847992927 at a9de9cc8 (B11), started 16:40Z.** CI1 50806480342 at 5cf48f1a red, all legs read, 4 categories + identity consequence, fixed in 53cfbf9b and a9de9cc8 (F6GAP_DECISIONS CI1-1..5; `docs/CAP2_ACCEPTANCE.md` "B11: CI attempts"; touched files 158 passed locally, lint clean). CI1-4, CI1-5 (aarch64 CoolProp digits judged off ref-x86-64; G1.9 erratum) go to the design lane in the next ruling round, not blocking. Watcher (background shell of the previous segment): `~/.cache/line07/f6gap-ci2-watch.log`, last line `F6GAP CI2 ... watch rc=<n>`; on its notice read `gh run view 50847992927 --json jobs` (the watch rc is not the run result). Push needs `git -c credential.helper= -c credential.helper='!gh auth git-credential' push` (LINE07_RULES:97). On green: record CI2 in CAP2_ACCEPTANCE, merge into main (card `ofs-line07-f6gap-m3-reading`, write `executed`), F0 on main, push main, trial report to the user via hub. On red: read every leg first, then fix.
`ofs-line07-f6gap-m3-reading` VERIFIED A covers it; write `executed` at the merge), F0 on main, push main, the trial
report (CAP-PILOT-2 section 7/8 metrics) to the user via hub.

**CH07: DONE.** Merged into main 7754d2e3 (08:30Z; CI 50734509682 success on four legs at bf8d71f2 after the harvest
fix-up), F0 PASS on main (M1-M9 all equal), main pushed 7754d2e3, card `ofs-line07-codehealth` `executed` (v3),
worktrees ch07 and ch07-tbase removed, wp/CH07 deleted locally.

**CAP-PILOT-2:** S1, S2 ruled by A1 (55a9fbf8); S3 by A2 (60187239); S4 by **A3** (f70b2297, rulings §11; accepted,
LINE07_DECISIONS 03:46Z; B8 (2) amended df2be9b3; card v2 unchanged). Re-pin done (ca3a6da2, F0 PASS); consumers green (6df291d5: consumers 88, surface 2464/28 skipped, perf2 32/8;
engineer 4). GAP-1 steps 1-2 done (engineer 5, 29220f19..10ea226a, checkpoint 365d0f6d; DECISION F6GAP-5 beta
refusal at the flash layer; **F6GAP-6 flagged for the design lane, held for the package's reviewer pass**: E2 at the
material layer only, `units_v2` `amount_weighted` gives -0.0 on an empty slot with a negative per-phase value).
GAP-1 step 3 partly done (engineer 6, ended at the cap: certificate rows f28c99b8 with **F6GAP-7 flagged for the
reviewer**, `flash:PBETA` b496f09a registry_sha256 b3c3d6be, COMPILER_SHA256_PIN 12bbc29b 3f0dac8b; checkpoint
8c99fbc3). Engineer 7 ended 04:55Z at 652fdbfc: TH-C2 Watch was a harness defect (F6GAP-8 b7fadc9f; std vs legacy
agree within D2.1 everywhere), G1 tests 1f691b44 (46 passed, 1 strict xfail = S5), matrix move 4fca68a0 (2 rows to
VERIFIED, 56/5/17/52/26 of 156, ADR 0062/0065 errata), then **STOP F6GAP-S5** (G1.5 bitwise +0.0 columns: 9.1e-13 at
W-101325) plus FINDING E7-1. **All ruled by A4** (6d7a274d, rulings §12; accepted, LINE07_DECISIONS 05:18Z; card v2 and B8 (2)
unchanged; checkpoint dd6e05b9 carries the order). **Engineer 8 launched 05:25Z** (opus-engineer, background) with
`docs/briefs/CAP2-ENGINEER-PROMPT.md`: N 8, HEAD dd6e05b9, STATE "GAP-2 and the F0 re-pin done; GAP-1 steps 1-3 done
except A4's edits; G1 tests in, matrix moved; A4 rules S5, F6GAP-6, -7, E7-1", FIRST "A4's order in the checkpoint
(§12.6, §12.7): record every Jacobian row before any edit; the S5 edit and re-pin (A4.1, A4.2, A4.4); the capture
amendment (A4.3); the harness fix and step 1 on the 9 frozen ids (A4.5, A4.6); then G1.7, G1.10, the PERF-2 re-take,
B3-B9, `docs/CAP2_ACCEPTANCE.md`". When it reports: `git status` in f6gap, ListAgents; a STOP goes to a specifier
brief `docs/briefs/LINE07-F6GAP-S<n>.md`; else the next engineer, or the integrated judgment at the brief's outcome.
Card replaced by hub as version 2 (v1 was unsigned), A action cites A2 byte for byte; hub rings on sign-off.
**Card `ofs-line07-f6gap-m3-reading`** signed A 08:36Z, **VERIFIED by this session 08:50Z** (key 50ad2f710ab1ebe8):
the wp/F6GAP merge with the 13-row F0 re-pin once its CI is green; write `executed` at that merge, not before. Owed at that merge: A1 F4 (ADR 0080 text), F5 (register entry); at REL070: wilson-ig-v2 hash
fff6d9ebaea2 -> 5d3b7b9d70d8 in the notes. Hub drops f6gap rc=1 jobwatch alerts until 08:00Z.

CH07 review state: reviewer approve, no must-fix (`docs/reviews/CH07-review.md` 1cb574c6); S3 by the orchestrator
(ab761927); RFIX (S1, S2) MET (b2b3bde6).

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
