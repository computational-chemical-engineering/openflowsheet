# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-30 16:46Z; clock `date -u`)

`WO-LEDGER 0.8: wo 189 (merged 154, judged-pass 7, running 0, briefed 0, open 3, moved 5, dropped 0, judged-miss 20); exits 14 (met 11, partly 2, open 0, moved 1); line items 6 (met 6, open 0); problems 0`

- 0.7.0 is released. **TX is on main** (merge 7c74220e9, pushed at ef4150e91), with F7, X13, X07b, SCALE-B, the CI splits and these records; the five items moved to 0.9 by card. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1464.** The last amendment of ADR 0059 (evidence ids) is 13 (`CH08`, on wp/CH08).
- Worktrees: d08f7c (records), **ch08 (wp/CH08 adf0d9e77, in CI)**; ch08b and f7wo10 (joined in wp/CH08; delete when it lands); k0, k1p, codex-review-20261212.

## Next action

**Limit (hub, 12-29 evening): at most two agents at a time until Thu 12-31 13:00 CET, then the pace goes down** (84 % of the weekly budget used on 12-30). Prefer scripts and Sonnet. **No agent runs.**

1. **Two CI runs, each with a watcher** (`bash ~/.cache/line07/watch_red.sh <run> ~/.cache/line07/<dir>`, a background shell of this session that rings at a red leg or at the end; the jobs in `<dir>/now`; start it again if it is gone):
   - `main` at ef4150e91: run **52789739492**, `maintx`, pushed 16:17Z. Red: repair on main (tests, pins, set-up); a repair that changes a result goes to the user. **Attempt 1: all legs green but Arm, whose runner was lost (no test result); attempt 2 (Arm only) started 12-30 19:50Z, `maintx2`.** A second loss on Arm is a finding (memory), not chance.
   - wp/CH08 at adf0d9e77: run **52794985318**, `ch08ci`, pushed 16:46Z; expect the end at about 20:45Z (macOS is the longest). `codehealth` must be green here.
2. **CH08 green on all legs:** merge into main (merge commit; the standing merge approval in LINE07_RULES; health line: `codehealth diff PASS at cf5efae1c; debt of the touched files 486.10 -> 68.70`), F0 on main (`run.sh`, about 1 min), then the records on top: merge main into wp/D08-F7-CHECK; ledger rows CH08, CH08-A, CH08-B, CH08-REVIEW, F7-WO10, F7-WO11, W3-VCKEY to `merged`, a `non_wo_merges` row for each sync merge that `--check` names and for the records merge. The hook refuses the rows until main holds the records merge: fast-forward main to the records branch first, then commit the rows, then fast-forward again. Pre-push checks, push main, tell hub, delete ch08, ch08b, f7wo10.
   Known: `test_m07a_harvest` a50 fails in the root checkout only (FINDING LINE08-HARVEST-ARCHIVE); run it in a worktree.
3. **Then REL080**, the last order of 0.8: `rel050` skill's order, LINE07's release entries as precedent. Before it: the user's word on FINDING LINE08-X11-REST; the message `messages/catalogue/records.yaml:412` promises other fits for 0.8, to be corrected; the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted; the points for the release notes from CH08 (log, 12-30 13:22Z). `.venv-nlp` of the root checkout is to be built again (a good one: `~/.cache/line07/x07b3a/env`, with `x07b3a/cache`); M03 N1 lapses at the next release candidate.
4. To rule by the design lane, as the budget allows: S7 (a method that refuses gives the end `step_too_short`), FINDING TX-WO14-A, D08-X13-R10. X13-WO1; the trial figures of X13-UNITS to hub.

**Cards.** `ofs-08-x11-rest` is on the desk as version 2 (hub, 12-30; `docs/briefs/LINE08-X11-REST-CARD.md`), not signed; the cut of 0.8.0 waits for it. When its answer is written into the roadmap: first check groups 4 and 5 against the code, so that nothing built is listed as missing; with A, groups 2 to 4 get no version number; C may also name items that may come after 0.8.0. REL080 also corrects `docs-site/guide/interfaces.md:126` and `README.md:31` (fetchers, and estimation too: Joback is in 0.9 by `ofs-08-tx-merge`). Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C, now in 0.9 (no hurry; the DECISION-REQUEST: the last digits that move, compiled code on four platforms); after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

**Asked by session `personal`, answered 12-30:** where OpenFlowsheet stands for a shift of focus to pymrm models in flowsheets and process analysis. The roadmap does not change until the user has decided; `personal` then asks to record it.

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
