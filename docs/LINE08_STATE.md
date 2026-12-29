# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2026-12-29 23:30Z; clock `date -u`)

`WO-LEDGER 0.8: wo 184 (merged 102, judged-pass 52, running 0, briefed 0, open 10, moved 0, dropped 0, judged-miss 20); exits 14 (met 10, partly 3, open 0, moved 1); line items 6 (met 3, open 3); problems 0`

- 0.7.0 is released. On main: F7, X13, X07b with Windows (367deb77e), SCALE-B, CI-SPLIT, CI-SPLIT-2 (a99f55949) and X13-WO13 (d16e8beb6: V7 follows a jump), with these records. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1462 (R-1460 is TX-FIX-F's).** Next evidence id needs an amendment of ADR 0059 D3 (the last is 12).
- Worktrees: d08f7c (records), **txfixc (wp/TX-FIX-C 4efdcdd7f = TX's head: every TX work order and fix order joined)**, txend-run (detached at ba4822206, the battery), and joined ones to delete when TX lands: txwo4, txwo16, txwo17, txrevc1, txrevc2, txrevt, txfixd, txfixe, txfixf, txjoin-run, tx, txwo8, d08tx; cisplit2, x07bwin (merged); k0, k1p, codex-review-20261212.
- main's CI is green on every job at bdce5583a (run 52474742754). Longest: `default-install` 244 min; TX adds to it, its limit is the default 360 min: two halves at once by TX-WO9b item 4, before TX is pushed.

## Next action

**Limit (hub, 12-29 evening): at most two agents at a time, also at night, until Thu 12-31 13:00 CET.** Prefer scripts and Sonnet; a review only where a landing needs one. TX first. No agent runs now.

1. **Judge the battery of TX's head** (ba4822206; 4efdcdd7f adds one ADR text only). Runs detached since 12-29 23:28Z, about 2 h: PIDs in `~/.cache/line07/txend/pids`, started by `bat.sh list.txt`; done when `bat.out` has its last lines; results in `out/bat/sum` (exit code, item, tail), logs beside it. 320 items: tests that TX touches, `@f0`, `@gen` (against main), `@certs`, `@faults`. Expected not 0: `test_f7_optimize_resume_nlp`, `test_opt_job_nlp` (their tests are deselected without the nlp environment). `test_t08_w2_description_reviews` is green now. Hashes: `python3 ~/.cache/line07/txwo14/cmp.py ~/.cache/line07/txjoin/out/hash ~/.cache/line07/txend/out/hash`: only the vessel at rest may move.
2. **Before the push:** manifest `evidence/TX/<commit>/manifest.json` with `status: tested` (form: `evidence/F7`); `codehealth diff` against main (it fails by the import cycle rule; measured at 4efdcdd7f: 154.50 -> 157.30, eight imports against main's layer table); the exits table in `docs/TX_DECISIONS.md` (part TX-WO9b) brought up to C2's question 7.
3. **Two requests to hub together** (texts: `docs/briefs/LINE08-TX-A2-CARD.md`, ready; `LINE08-TX-MERGE-CARD.md`, a draft with <> to fill) (the user asked for nothing else; card wording: "the user", action text for every option):
   - ADR 0083 Amendment 2 as it stands at 4efdcdd7f: A2-1 to A2-4, text in `docs/adr/0083-TX-transient.md`.
   - The merge of TX into main (push the branch, CI, merge, F0, push main) with the health line; and **the scope of 0.8.0**: my recommendation, told to the user in chat on 12-29: release when TX is merged, F7-WO10 is done and code health is above 9.0; SCALE-C with X13-WO2c, X11-EST, F5-TAIL and F4R-4 may move to 0.9. F5-TAIL and F4R-4 are in 0.8 by the user's cards of 12-22, so moving them needs the card.
   Act only on VERIFIED (`decision_desk_verify.py`; script to copy: `~/.cache/line07/deskrun.py`; desk slug 4d3fbb3d-7930-4fe3-9bca-91b5fd11355b, tools `db_get`, `db_list` with `as_file`, `db_write` with `ifVersion`).
4. After the signature: push wp/TX-FIX-C (its branch name may become wp/TX), CI on all legs (`default-install` in two halves, limit 300 min, not run in CI yet), merge, F0 on main, push main, delete the joined worktrees; then the layer order of `std` and `units_v2` (directly above `revision_v2`; TX-REVIEW-C1) on main.
5. **TX-WO18 (the orchestrator itself, tests only; on wp/TX-FIX-C, not committed yet):** the tests of TX-REVIEW-C2 questions 6 and 7 and the exits at the head (`docs/TX_DECISIONS.md`, last part). TX-A17 and the 1.5 times the steps were done by TX-FIX-C. The run's log is `~/.cache/line07/wo18.log`. Green: commit on wp/TX-FIX-C, a ledger row `judged-pass`. To rule by the design lane, not before the merge: S7, FINDING TX-WO14-A.
6. **As the budget allows:** W3-VCKEY, X13-WO2c (with FINDING SCALE-B2-1), X13-WO1, the trial figures of X13-UNITS to hub, F7-WO10, F4R-4, F5-TAIL, X11-EST, CH08. REL080: the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted. `.venv-nlp` of the root checkout is to be built again; M03 N1 lapses at the next release candidate. D08-X13-R10 is open.

**Cards.** None waits for the user. Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C (hub waits for the DECISION-REQUEST: the last digits that move, compiled code on four platforms); what of the moved items stays in 0.8; after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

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
