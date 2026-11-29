# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-11-29)

- Preparation only. 0.6.0's release is still in LINE06 (main's push run at a663d951, then dry run, dispatch, PyPI).
  No LINE07 branch or worktree exists. The 0.7 work starts from `main` after 0.6.0's tag and the 0.7.0.dev0 commit.
- P4, P5, P6 PASS (log 2026-11-29; open rows carried to F5-WO4, F6-WO4, F6-WO6). Briefs ready, not started:
  `docs/briefs/LINE07-F4-WO1.md`, `docs/briefs/LINE07-F6-WO1.md` (base commit FILL at start); waiting for the user's
  word; held until the Codex review is triaged (the user: use the review "as a step to improve the development").
- V0 PASS, V0r closed after fix round V0f: registration `docs/derivations/V17-c3-registration.md` on `wp/V17C3`
  (75864a47; 28 assertions; Q9 decided in the log).
- V17C3 WO-1 to WO-5 PASS on `wp/V17C3` (head 10be2438; log 2026-11-29). Running: V17C3-R build review (reviewer,
  brief `docs/briefs/LINE07-V17C3-R.md`). 0.6.0: tagged (a663d951), PyPI waits for the user (run 46274734253). External Codex project review requested
  via hub (brief `docs/briefs/EXT-codex-project-review.md`, worktree `.claude/worktrees/codex-review`).

## Order and gates (pass criteria fixed before the run; the orchestrator judges each, a miss is recorded as a miss)

| # | Step | Who | Pass criterion |
| --- | --- | --- | --- |
| V0 | v17-c3 registration: tasks re-registered on the 0.6 surface, references, threshold, session count, model pin, preflight | specifier | one committed registration (T07 spec amendment) with numbered assertions; every 0.6 surface addition (roadmap 0.7 V17 bullet) either covered by a task or excluded with a reason; register entries |
| V0r | the registration reviewed for executability (fixtures exist, oracles computable) | reviewer | no open must-fix |
| V1 | the billed campaign at v0.6.0 | engineer (runs), the user (card: sessions, model, spend) | card VERIFIED before the first session; preflight all pass; records committed unedited with SHA256SUMS |
| V2 | G17 on v17-c3 | verdict | MET or NOT MET recorded; no carry |
| P4, P5, P6 | premise checks of ADR 0063, 0064, 0065 against main after 0.6 | orchestrator (recon for location) | a table in the log with 0 unresolved rows, or a STOP to the design lane |
| F4 | wp/F4 WO1 to WO6 | Sonnet WO1, WO6; Opus WO2 to WO5 | E-F4-1 to E-F4-8; F0 PASS; surface suites; manifest `tested` |
| F6a | wp/F6 WO1 to WO3 (may start now: F1-WO2 and F2-WO3 are on main) | Opus, Sonnet fixtures | E-F6-2, E-F6-3, E-F6-12; F0; surface suites |
| F5 | wp/F5 WO1 to WO6 (after F4-WO4) | Opus; Sonnet close-out | E-F5-1 to E-F5-10, Q5.A1 to A10; F0; manifest `tested` |
| F6b | wp/F6 WO4 to WO9 (WO4 after F4-WO4 and F5-WO3) | Opus; Sonnet close-out | all E-F6, F6S.A1 to A11; F0; manifest `tested` |
| F8b | F8 WO4 (after F4-WO4), WO6 (after F6-WO4) | Opus | ADR 0067's exits for WO4, WO6; F0 |
| Xs | specifier passes for X09, X08, X17, X11 rest, PrISMa; then their WOs; X10 gaps; X01 | specifier, engineers | each item's registered exits; F0 |
| per pkg r, m | reviewer pass; ADR acceptance card; CI; merge card; merge; F0 on main | reviewer, the user | no open must-fix; card VERIFIED; CI `success` on all four legs; F0 PASS |
| R | REL070: line file 0.7 (specifier), K3, J, C, RC, verdict, ledger, H1, step 18, merge straight to main, dry run, dispatch | rel050 order | step 18 `v0.7.0 tag may be proposed: YES`; release run `success`; PyPI approved by the user |

Critical path: F4 WO1 to WO4 -> F5 WO1 to WO3 -> F6 WO4 to WO6 -> X10, X08 -> REL070. Parallel from the start: V0 and
F6a beside F4. At most two agents.

## Next action

1. On the user's word: worktrees `f4` (`wp/F4`) and `f6` (`wp/F6`) from main, fill the base commits, start F4-WO1
   (sonnet-implementer) and F6-WO1 (opus-engineer); at most two agents with V0.
2. `wp/V17C3` closed out (manifest `tested` at c691ae44); CI 46303371556 failed on Windows only (c3 stand-in; fixed c007f635);
   re-run 46319683375 (watcher balftxqkn; old watcher
   shell bzrkbu393). On green on all legs: DECISION-REQUESTs to hub, the merge card and the V1 spend card (33 sessions,
   `claude-sonnet-5`, about USD 12.5, cap USD 195). On a red leg: stop, read the failing job, brief a fix.
3. Cards for the user, later: ADR 0063/0064/0065 acceptance (before each merge); V1 billed campaign (after V0r).

## Open decisions (defaults stand until the user says otherwise)

- 0.7 size: about 2.5 to 3 times 0.6 (below). Default: the roadmap's scope as recorded. Not yet asked as a card.
- v17-c3's model pin: v17-c2 used `claude-sonnet-5` (T07_DECISIONS 2026-09-28). The specifier proposes; the user
  signs it on the V1 card.

- Codex review triage (`review/codex-2026-11` 1161c2e4, `docs/reviews/EXT-codex-project-review-triage.md`): asked
  the user which of rows 1 (vertical-slice order: turbine end to end first), 3 (RC preflight, CI metrics, one gate
  rule), 4 (census each release), 5 (hard-case panel), 10 (1.0 contract) to adopt. Default: none; plan unchanged.
- `wp/REL060-after` (0.7.0.dev0, re-takes, CHANGELOG date; head aaa83570) CI 46308637141 (watcher bv5vzsddr);
  reaches main with the V17C3 merge, one card naming both merges, one main push.

## Estimate (extrapolated, not measured)

ADR work orders: F4 6, F5 6, F6 9, F8 2 = 23; the seven X items need specifier passes and perhaps 15 to 20 work orders;
4 reviewer passes; v17-c3 (spec, review, 30 billed sessions, verdict; v17-c2 cost about 9.65 USD); REL070. LINE06 had
16 work orders (estimated 8 to 12M tokens). 0.7: about 40 to 45 work orders, 25 to 35M tokens.

## Anchors

ADR 0063 "## Work orders" (line 193), 0064 (line 139), 0065 (line 495), each with "## Exit tests"; ADR 0067 WO4, WO6;
roadmap "### 0.7"; T07 spec `docs/derivations/T07-v17-tasks-spec.md`; R-111 to R-116 in `docs/decision-register.md`;
v17-c2 facts `docs/T07_DECISIONS.md` (search "v17-c2 started").
