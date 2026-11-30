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
| SL | slice work orders SL-01 to SL-21 (`docs/derivations/LINE07-slice.md` §4) | specifier SL-01; Sonnet SL-02, 19, 21; Opus the rest; reviewer SL-09, 16, 20 | each work order's acceptance as in §4; F0; surface suites; reviews with no open must-fix |
| SX | slice exit at `wp/F8`'s head | orchestrator | S-1 to S-8 PASS with §5's numbers |
| SM | slice milestone | the user (cards), orchestrator | ADR 0063/0064/0065 acceptance card VERIFIED; CI `success` on four legs at `wp/F8`'s head; merge card VERIFIED; `wp/F4`, `wp/F5`, `wp/F6`, `wp/F8` merged in that order; F0 PASS on `main` after each |
| W2 | decanter (§7) | specifier X08; Opus; reviewer per package at its end | the decanter `VERIFIED` and replayed from the wheel; E-F5-3, -4, -5, -10; E-F6-9, -10 |
| W3 | Seider VCM (§7) plus the row-5 hard-case panel | specifier (row 5, Seider); engineers | Table 2.7 within the registered tolerances; the panel's registered criteria |
| WT | tail (§7) | as each package | every remaining E-F4, E-F5, E-F6 exit; manifests `tested` in full |
| Xs | specifier passes for X09, X08, X17, X11 rest, PrISMa; then their WOs; X10 gaps; X01 | specifier, engineers | each item's registered exits; F0 |
| per pkg r, m | reviewer pass; ADR acceptance card; CI; merge card; merge; F0 on main | reviewer, the user | no open must-fix; card VERIFIED; CI `success` on all four legs; F0 PASS |
| R | REL070: line file 0.7 (specifier), K3, J, C, RC, verdict, ledger, H1, step 18, merge straight to main, dry run, dispatch | rel050 order | step 18 `v0.7.0 tag may be proposed: YES`; release run `success`; PyPI approved by the user |

Critical path (LINE07-slice §8): SL-02, 05, 07, 08 -> SL-10, 13 -> SL-15, 17 -> SL-18, 19 -> SX, SM -> W2 -> W3 ->
X10, X08 rest -> REL070. Lane B beside it. At most two agents. Reviewer passes: three at the slice (F4; F5; F6
with F8), one per package at its widening end.

## Next action (2026-11-30, SL-12 and SL-17 running)

1. Slice (`docs/derivations/LINE07-slice.md` §4). PASS: SL-01..08, 10, 11, 13, 14, 15a, 15; reviews SL-09 (F4,
   closed by F4-FR1) and SL-16 (F5, closed by F5-FR1). wp/F6 merged wp/F5 through FR1 (a43486b1; F0 9/9, surface
   2395, pkg 1448 + S2-6 fix 4f68117e). **Running (2 agents):** SL-12 F8-WO4 (opus-engineer, worktree
   `.claude/worktrees/f8`, new branch `wp/F8` from wp/F4 c4b42cb6, brief `docs/briefs/LINE07-F8-WO4.md`); SL-17
   F6-S3 (opus-engineer, worktree f6 from 4f68117e, brief `docs/briefs/LINE07-F6-S3.md`, R2 first). If the session
   resets with them running: their reports arrive as notifications; judge each on its brief's acceptance; check
   `git status` in its worktree.
   **Then:** (c) the Amendment 10 `check_admission` sides form as c_16 / R-1079 (ruling in LINE07_DECISIONS
   "wp/F6 merges wp/F5 (73538cb8)"), before SL-18; (d) wp/F8 merges wp/F6 after SL-17 (D-S7); SL-18 E2E public route
   (registers std descriptors, S2-1; registered v2 policy via `V2_SOURCES` pattern, S2-6), SL-19, SL-20 F6+F8
   review (open points: S15a-4..6, S2-3, S2-4, WO2-1..4, WO1 fixture `prop:h_mass`), SL-21 close-out, SX, SM.
   Every F work order's test set includes `tests/test_t05b_literal.py` (S2-6).
   Allocated: R-1077 c_14, R-1078 c_15 (wp/F5), R-1079 c_16 (reserved, Amendment 10), next free R-1080.
2. Merge card `ofs-line07-merge-v17c3-rel060after` EXECUTED (origin/main 78da88da). Main push-run CI 46374249922
   (watcher shell bt5p4z40p; if lost: `gh run view 46374249922 --json status,conclusion`). On green: add the line
   `V17C3 P4 MET: ...` to `docs/V17C3_DECISIONS.md` (rule at its line ~93).
3. **Campaign card `ofs-line07-v17c3-campaign` VERIFIED, P1 attested, BLOCKED on the user**: the token is at
   `~/.config/procsim/v17-token` (T07_DECISIONS:999-1002) and the user's rule forbids touching `~/.config/procsim/`.
   Asked the user: (1) they run the commands, (2) another token path, (3) a one-time exception. Commands at
   `docs/V17C3_DECISIONS.md` lines ~111-143; run from a clean detached worktree at C (a main commit holding the P1
   and P4 lines). Write `executed` only after the campaign ran.
4. Backlog: harvest test should scan tracked files only (it picks up the ignored OpenIDAES-450 extraction);
   `test_m05_study_record` order dependence; F4-FR1-2 CoolProp molar-mass clause at F4 widening; row 5 panel, row 3
   RC preflight, row 4 W27 v4 census registration.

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
