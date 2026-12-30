# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-30 13:26Z; clock `date -u`)

`WO-LEDGER 0.8: wo 189 (merged 102, judged-pass 59, running 0, briefed 0, open 3, moved 5, dropped 0, judged-miss 20); exits 14 (met 11, partly 2, open 0, moved 1); line items 6 (met 3, open 3); problems 0`

- 0.7.0 is released. On main: F7, X13, X07b with Windows (367deb77e), SCALE-B, CI-SPLIT, CI-SPLIT-2 (a99f55949) and X13-WO13 (d16e8beb6: V7 follows a jump), with these records. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1464.** Next evidence id needs an amendment of ADR 0059 D3 (the last is 12).
- Worktrees: d08f7c (records), **txfixc (wp/TX-FIX-C 3ea6d5d76 = TX's head, in CI)**, **ch08 (wp/CH08 940b6a9e6, waits for TX)**, ch08b and f7wo10 (joined in wp/CH08; delete when it lands), txend-run (detached at ba4822206, the battery's tree, may go), and joined ones to delete when TX lands: txwo4, txwo16, txwo17, txrevc1, txrevc2, txrevt, txfixd, txfixe, txfixf, txjoin-run, tx, txwo8, d08tx; cisplit2, x07bwin (merged); k0, k1p, codex-review-20261212.
- main's CI is green on every job at bdce5583a (run 52474742754). Longest: `default-install` 244 min; TX adds to it, its limit is the default 360 min: in two halves on TX's branch it took 97 min.

## Next action

**Limit (hub, 12-29 evening): at most two agents at a time, also at night, until Thu 12-31 13:00 CET.** Prefer scripts and Sonnet; a review only where a landing needs one. TX first. **No agent runs.** Hub (12-30 12:26 local): 84 % of the weekly budget used, up to two agents until Thursday 13:00, then the pace goes down.

1. **Done:** the battery of TX's head PASS, TX-WO18 PASS, the manifest `evidence/TX/5ab1979c9...` (`tested`), wp/CH08 judged, reviewed and repaired; its generator checks 32 of 32 PASS at 940b6a9e6.
2. **Both cards are signed, A, VERIFIED** (desk slug 4d3fbb3d-7930-4fe3-9bca-91b5fd11355b; the action text in `docs/briefs/LINE08-TX-MERGE-CARD.md`; `ofs-08-tx-amendment-2` is executed). Done for `ofs-08-tx-merge`: the move of five items to 0.9, the manifest (d7d21aea1).
3. **Now:** wp/TX-FIX-C is pushed at 3ea6d5d76; CI run **52750959399** (`bash ~/.cache/line07/watch_red.sh 52750959399 ~/.cache/line07/txci3`, the jobs in `txci3/now`; it runs as a background shell since 12:25Z and rings at the first red leg or at the end; start it again if it is gone; `codehealth` is red by the card). Pushed 12:25Z, expect the end at about 16:30Z (macOS 3 h 50 min). To look at first when the legs end: `test_held_screen` on Arm and macOS (the limit of 4 calls was not reached before) and the job `identity` (the comparison across platforms has not run yet on TX). The log of a job: `gh api --allow-escape-sequences repos/<repo>/actions/jobs/<id>/logs`. The commit repairs a manifest text and two test defects of the runs before it (log, 12-30). Tell hub when it is green or red; green on all legs: merge into main, with the records of this worktree on top, F0 on main, then push (point 4). At the end write `executed` with the hashes (f9c1b2a43, d7d21aea1, 7e34fa926, 466050a9b, 3ea6d5d76, the merge) by `db_write` with `ifVersion`, and one line to hub when main is pushed. A repair that changes a result goes back to the user. The release of 0.8.0 is not in the card.
4. (If a CI repair touches `src/` after e0a4d7f7f: run `test_opt_job_nlp` and `test_f7_optimize_resume_nlp` again on the final head with `scripts/m03_nlp_check.sh --no-inventory ~/.cache/line07/x07b3a/env ~/.cache/line07/x07b3a/cache -- <file>`, and say so in the card's `executed`; hub.) After the signature: push wp/TX-FIX-C (its branch name may become wp/TX), CI on all legs (`default-install` in two halves, limit 300 min, not run in CI yet), merge, F0 on main, push main, delete the joined worktrees; then the layer order of `std` and `units_v2` (directly above `revision_v2`; TX-REVIEW-C1) on main.
5. To rule by the design lane, not before the merge: S7 (a method that refuses gives the end `step_too_short`), FINDING TX-WO14-A.
   **CH08** (plan: `docs/briefs/LINE08-CH08-A.md`): all orders PASS, reviewed, repaired: wp/CH08 at 940b6a9e6, health 9.01, F0 PASS (`docs/reviews/CH08-review.md` there). Next, when TX is on main: merge main in, manifest `evidence/CH08/<commit>/`, the three manifest tests, push, one CI run, merge. The points for the release notes are in the log, 12-30.
6. **As the budget allows:** X13-WO1, the trial figures of X13-UNITS to hub. REL080: the message `messages/catalogue/records.yaml:412` promises other fits for 0.8, to be corrected; the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted. `.venv-nlp` of the root checkout is to be built again (a good one: `~/.cache/line07/x07b3a/env`, with `x07b3a/cache`); M03 N1 lapses at the next release candidate. D08-X13-R10 is open.

**Cards.** None waits. To ask with the next card: X11's fetchers, record ids and further fits, named by no list of 0.8, to 0.9 with X11-EST (FINDING LINE08-X11-REST). Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C, now in 0.9 (no hurry; the DECISION-REQUEST: the last digits that move, compiled code on four platforms); after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

**Machine.** The commit hook needs `.venv/bin` of the root checkout first on PATH. Agents run through `~/.cache/line07/light.sh`, wide runs through `wide.sh`.

## Gates (pass criteria fixed before the run; a miss is recorded as a miss)

| Gate | Pass criterion |
| --- | --- |
| D (design) | F7: done; X13-R3: done, S1 to S4 with 0 failures; ADR 0066 Accepted 12-24; X13: ADR 0082 Accepted 12-24 |
| INFRA-1 | full generator check under 30 min with the coverage of the old sweep; it finds F6GAP cand-1's known defect and passes on its fix |
| F7 | E-F7-1 to -14 met, or moved to X26 as Amendment 1 says; the numbers in F7-refresh section 4; F0 PASS |
| X13 | X13.A1 to A30 at their registered tolerances; F0 PASS |
| TX | TX-registration section 8; IDAS agreement on the registered set |
| CH08 | repository health above 9.0 at the release (v0.6.0 9.04, 0.7 about 8.8); no file worse without a logged reason |
| Per package | reviewer with no open must-fix; ADR card; CI green on four legs at the head; F0 on main |
| REL080 | the release procedure; step 18 YES; PyPI approved by the user |

## Open decisions (defaults stand until the user says otherwise)

- Order: INFRA-1, F7 and X13 side by side in two slots, TX after F7-WO5, X07b when a specification exists. Default: as the ledger's `order`.
- Outcome briefs: one trial on X13-WO4 to WO6 (signed); per-work-order briefs elsewhere.
- The 0.7 state file's "Open decisions" on 0.8 infrastructure and code health are the source for INFRA-1 and CH08.
