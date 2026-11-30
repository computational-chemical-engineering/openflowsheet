# LINE07 state: the 0.7 line (v17-c3, F4, F5, F6, F8 WO4/WO6, X items, then the 0.7.0 release)

Rewritten in place. History: `docs/LINE07_DECISIONS.md` (append-only, grep it). Rules: `docs/LINE07_RULES.md`.
Procedure: `.claude/skills/line07/SKILL.md`. Host SMM-TR09 (`ref-x86-64`); orchestrator session OpenFlowsheet-TR09.

## Objective

0.7.0 released with the roadmap's "### 0.7" scope. Line acceptance (roadmap; card `ofs-line06-adr-clause`): ADR 0063
(F4), 0064 (F5), 0065 (F6) Accepted; Seider's vinyl chloride process against its Table 2.7; the textbook turbine with
no declared phases; a VLLE decanter; a complete coverage matrix; `std.*` proved equivalent to the legacy units; the
preview parts of the v2 schema frozen. Plus G17 judged on `v17-c3` (no `v17-c2` carry, the user 2026-11-29).

## Position (2026-11-30)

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

## Next action (2026-11-30, after SL-18a)

1. Slice (`docs/derivations/LINE07-slice.md` §4). PASS: SL-01..08, 10..15, 15a, 17, F6-A10 (c_16, R-1079);
   reviews SL-09, SL-16 closed. SL-18 split (LINE07_DECISIONS 2026-11-30): SL-18a judged (acceptance 1 NOT MET,
   stop S18a-Q1 ruled: composed methods provide `conn:mat-v1`). No agent running. Heads: wp/F4 c4b42cb6, wp/F5
   bc6bbfc5, wp/F6 df6be293 (held local branch `wp/F6-sl18a-std` 10155a56), wp/F8 f95c7767. Served digest D_16
   046edf69 on wp/F6.
   **Next, in order:** (a) launch `opus-engineer` on `docs/briefs/LINE07-SL-18a2.md` (wp/F4 erratum, wp/F6 merges
   wp/F4, cherry-pick std.json, R-1080). (b) wp/F8 merges wp/F6 (D-S7; expect registry-table and `run/` conflicts;
   F0, surface, tests/f4 f5 f6, test_f8_*, t05b); fill the HEAD in `docs/briefs/LINE07-SL-18b.md`. (c) SL-18b on
   wp/F8 (route, bundle v2, replay, Q9.A4/A7, changeset hash). Then SL-19, SL-20 F6+F8 review (open points: S15a-4..6,
   S2-3, S2-4, S3-5..10, WO2-1..4, WO4-4, WO1 fixture `prop:h_mass`, A10-1, A10-3, S18a-Q1 ruling, S18a-8), SL-21,
   SX, SM. Every F work order's test set includes `tests/test_t05b_literal.py`.
   Allocated: R-1077 c_14, R-1078 c_15, R-1079 c_16, R-1080 F6-compiled-v1 (§6.6 row); next free R-1081.
2. **v17-c3, blocked on the user (token file).** The user gave a one-time exception to the `~/.config/procsim/` rule
   (2026-11-30), but the token does not exist on TR09 (it is on TRS2; copying is forbidden, R-116). Asked the user to
   create it with `claude setup-token` into `~/.config/procsim/v17-token` (mode 600) in their own terminal. Ready:
   client `V17_CLAUDE_BIN=$HOME/opt/v17-claude/node_modules/.bin/claude` (2.1.283) with `DISABLE_AUTOUPDATER=1`;
   C = a43821a9 on wp/V17C3; detached worktree `.claude/worktrees/v17c3-run` at C; preflight P1-P6, P8-P10 pass, P7
   waits for the three canary records. When the file exists: check mode/owner only (never read it), run CAN-c1,
   ii-e, ii-e-control (commands `docs/V17C3_DECISIONS.md` ~136-143, `--work` outside the repo), commit records on
   wp/V17C3, new C, preflight, then the campaign through `.claude/skills/line07/run.sh`. Card
   `ofs-line07-v17c3-campaign` `executed` only after it ran.
3. Card `ofs-line07-codex-row10` (Codex row 10, 1.0 contract draft) filed by hub; options A adopt after SM, B defer
   to 0.8 (default), C reject; hub recommends A. Act on VERIFIED only.
4. Backlog: harvest test should scan tracked files only; `test_m05_study_record` order dependence; F4-FR1-2
   CoolProp molar-mass clause at F4 widening; row 5 panel, row 3 RC preflight, row 4 W27 v4 census registration.

## Open decisions (defaults stand until the user says otherwise)

- 0.7 size: about 2.5 to 3 times 0.6 (below). Default: the roadmap's scope as recorded. Not yet asked as a card.
- v17-c3's model pin: v17-c2 used `claude-sonnet-5` (T07_DECISIONS 2026-09-28). The specifier proposes; the user
  signs it on the V1 card.

- Codex review triage: decided 2026-11-29 (LINE07_DECISIONS "the user adopts rows 1, 3, 4, 5"; rows 2, 6, 7 as
  planned; 8 when PTC is next touched; 9 the user at 0.8). Row 10 (1.0 contract draft) was never answered: sent to
  hub 2026-11-30 as card `ofs-line07-codex-row10` (A adopt after SM, B defer to 0.8, C reject). Default B.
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
