# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-12-22, about 08:00Z; clock `date -u`)

Ledger (`python3 scripts/wo_ledger.py --check`; the SessionStart hook prints it and flags this line when stale):
`WO-LEDGER 0.7: wo 206 (merged 176, judged-pass 12, running 1, briefed 0, open 10, moved 4, dropped 0, judged-miss 3); exits 47 (met 29, partly 12, open 6, moved 0); line items 8 (met 6, open 2); problems 0`

- **The ledger is the work list.** `docs/LINE07_WORKORDERS.yaml` holds every WO, exit and line item; `--next` gives
  the open WOs in order. This file only adds what the ledger cannot hold. Every WO event updates its row in the same
  commit (skill "Ledger discipline"); the pre-commit hook refuses a bookkeeping commit while `--check` reports problems.
- 0.6.0 released. **wp/X17 merged** 6378b1d0 (CI2 green, F0 PASS on main); main pushed 67271cfb (its push run is the
  fresh main run for LINE07-MAIN-CI-X11; the X11 2 s test may fail on a leg until X11-T1 lands). Register next free:
  **R-1129** (X17 proposes R-1100..R-1104; R-1124, R-1125 F6WO6).
- **L07-SPEC1 judged PASS, on main** (`docs/derivations/L07-SPEC1-rulings.md`, aafa3ba0): S1 sign by end (feeds
  F6-WO7c S1.1-S1.12), GAP-4 reading (feeds F6-WO9), preview freeze as "registered" (rows 2 at F4-WO4d, 7 at F6-WO8),
  turbine L07-3 met (test at RC head), X11 budget (new row X11-T1, Sonnet), F6-WO3-3 (new row F6-WO3b).
  **Card `ofs-line07-spec1` filed by hub (open)**, text `docs/briefs/L07-SPEC1-card.md`; A recommended. On VERIFIED:
  apply the ADR text (rulings §1.9, §3.5, §6.4 per the signed option) in one docs commit, write `executed`.
  B: L07-7 moves to 0.8. C: also no F6-WO3b (row dropped by card).
- **F6 line** (stacked, LINE07-F6-STACK): wp/F6-WO3 396ac540 (WO3 PASS) -> wp/F6-WO7 (worktree f6wo7): F6-WO7s PASS
  97c38e33; F6-WO7b **split** after two capped engineers (cc8fda3c, 61d70ae6): F6-WO7b1 PASS 5df1a8fa (`std.pid`
  registered, `controller_regime` coordinate, `compiler_sha256` b417e4ec); **F6-WO7b2 running** (contract coordinate,
  regime row swap, port-ended `~s` start, paydown of `binding.py` 8 -> <=4.0 and `compile.py` 101.6 -> <=99.5); then
  row F6-WO7b (steps 5-8: verifier `verify/v2_controller.py`, Sheet-harness E-F6-14/Q5.A11 cases, F6-WO7s-F1 heater
  start, dormant pv; plan in `docs/F6_DECISIONS.md` F6-WO7b section, "Next (resume here)"), F6-WO7c, F6-WO3b, F6-WO8,
  F6-WO9. Owed at F6's ADR acceptance card: D2 `from_port` parameter kind (F6-WO7b-2), `coverage.feed` optional
  (F6-WO7b-5).
- **F4 line:** wp/F4-WO4b 5a3f07aa (F4-WO4e PASS: `v2_compiled_run.py` 45.6 < main 49.4; worktree f4wo4b). Next:
  F4-WO6 (Sonnet close-out: manifest, harvest rows, FINDING F4-WO4d-F1 untyped ValueError in `composed.pr-c1-v1`, F2
  `validate` for native ids, `boundary.py` paydown, 8 drifted doc anchors into `v2_compiled_run.py`), then the F4
  reviewer. F6 and F4 both moved `compiler_sha256` from 4884c0fb (F6 now b417e4ec, F4 ca840fff): the second package to
  merge re-pins once with both causes.
- **F5 line:** wp/F5-W3 2b63a50c (F5-W5 PASS: D6 `confined_exclusive` at the solver, E-F5-9 O-2 and O-8; worktree
  f5w3). Next: **F5-W5b** (Opus: verifier reads the declaration, warm-start guard), F5-WO6 (close-out), F5 reviewer
  (Risk 1 finding of F5-W3; X21 question: water-led feed opening under the declaration).
- **Opus 5.6 switch at the next reset (the user, 2026-12-22 ~08:05Z, chat).** At the reset after F6-WO7b2 is judged:
  do NOT run `self_reset.py`; rewrite this file, commit, push-notify the user, and stop. The user switches the session
  (`/model`), then `/clear` and "Resume LINE07: invoke the line07 skill." First thing in the new session: check one
  agent's model (a small recon call; ask it to state its model id); if still 5.5, change `model: opus` in the five
  design/build agent files (`.claude/agents/` and `~/.claude/agents/`), log it in LINE07_DECISIONS, and update the commit
  trailer `Co-Authored-By` to the new model's name in the brief template. Agents pin `model: opus` (claude-opus-5-5).
- Worktrees: f6wo7, f4wo4b, f5w3, k0, k1p (0.8), codex-review-20261212.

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

**Budget rule:** reset at each milestone and by ~150k context; at most 2 agents, both on the critical path. Engineers
ran 300k+ against a 150k budget this segment: briefs now say "hard budget" and name the narrow-read rule.

1. **Running:** F6-WO7b2 (opus-engineer, worktree f6wo7, brief `docs/briefs/LINE07-F6-WO7b2.md`, launched about
   07:00Z from 5df1a8fa). On its report: judge against the brief's acceptance, update its ledger row (and F6-WO7b's
   "Next (resume here)" pointer). If it capped: commit state is in the worktree, continue with a fresh engineer.
   Judged this segment: F4-WO4e PASS, F6-WO7b1 PASS, F5-W5 PASS; F6-WO7b split.
2. **Next slots, in order (two agents, critical path):** F6-WO7b (steps 5-8, after WO7b2), F5-W5b (Opus, brief owed;
   anchors in `docs/F5_DECISIONS.md` F5-W5-3 at :2052-2059 and the F5-W5 report in LINE07_DECISIONS), F4-WO6 (Sonnet),
   F6-WO7c, F5-WO6, F6-WO3b (if card A/B), F6-WO8, F6-WO9 (+GAP-3, GAP-4 per L07-SPEC1 §2), X11-T1 (rides with the next
   package merge). Every brief: hard budget, narrow reads, named checkpoints (engineers keep running 150k-250k).
3. Card `ofs-line07-spec1`: on hub's ring, verify (`decision_desk_verify.py D ofs-line07-spec1 --action "<exact
   text>"`), act, write `executed`.
4. REL070 when `--ready` = YES (rel050 order; presign card A, verify with `docs/briefs/REL070-presign-card.md` A).

Owed at REL070: `msg_catalogue.py freeze` + `check` at the RC head; X17 Q1 (NSRDS-NBS 10); wilson-ig-v2 hash
fff6d9ebaea2 -> 5d3b7b9d70d8 in the notes; ADR 0080 text for F6GAP A1 F4, A2 F7. At the close-outs: F8 manifest
E-F8-7 limitation out of date; E-F4-8 run-level clause unnamed in any manifest. Backlog (not critical path): CH docs
anchor sweep, LINE07-CH-BL-TWOPHASE, LINE07-CH-BL-SATBETA, CI1-4, CI1-5, F6GAP-6/-7, LINE07-TESTHEALTH-MPDPS, P6
smoke test. Push: `git -c credential.helper= -c credential.helper='!gh auth git-credential' push` (LINE07_RULES:97).
Every code brief names the code-health rule and the pre-push lint rule (whole-tree `ruff check .`, `ruff format
--check .`). Never tell an agent to wait on `pgrep -f`.

**Decisions only via the Desk** (the user 12-22): never end a turn waiting on the user without a card filed through
hub; an interruption stops that one action, not the independent work.

Cards waiting for the user: PrISMa WO4's Zenodo approval; code_health's card cce-antigaming-markers (theirs).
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
