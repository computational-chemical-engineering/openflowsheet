# LINE08 state: the 0.8 line (dynamics: F7, TX, X13, X07b, and the items moved from 0.7)

Rewritten in place, about one screen. History: `docs/LINE08_DECISIONS.md` (append-only). Rules: `docs/LINE08_RULES.md`.
Procedure: `.claude/skills/line08/SKILL.md`. Work list: `docs/LINE08_WORKORDERS.yaml`. Host SMM-TR09, session OpenFlowsheet-TR09.

## Objective

0.8.0 released with the roadmap's "### 0.8" scope. Line acceptance: ADR 0066 Accepted; a flash drum with a phase-change event
and a PI level loop; a co-simulated unit; a Gibbs reactor; the integrator agrees with IDAS on the registered set.

## Position (2027-01-01 08:36Z; clock `date -u`)

`WO-LEDGER 0.8: wo 201 (merged 161, judged-pass 12, running 0, briefed 1, open 2, moved 5, dropped 0, judged-miss 20); exits 14 (met 11, partly 2, open 0, moved 1); line items 6 (met 6, open 0); problems 0`

- 0.7.0 is released. **All packages of 0.8 are on main**: CH08 (merge 8b8d1ebde), TX (7c74220e9), F7, X13, X07b, SCALE-B, the CI splits and these records; the five items moved to 0.9 by card. Newer state, log and ledger, if any, are in worktree d08f7c (wp/D08-F7-CHECK).
- **Next free register number: R-1468** (R-1466 and R-1467 are on wp/POST080-BUILD). The last amendment of ADR 0059 (evidence ids) is 13 (`CH08`).
- Worktrees: d08f7c (records); rel080 (wp/REL080, clean); rc-c-080 and rel080-gate (at the stopped C), rc-c2-080 and rel080-gate2 (at C3); k0, k1p, codex-review-20261212.

## Next action

**Agents: two at a time (hub, 12-31 12:18 CET); until Mon 2027-01-04 01:00 CET usage counts half, so the large pieces of 0.8.0 come before it.** K3 = 614eecf6f PASS with one recorded miss (the budget test of `test_t07_conformance.py`; it must pass in CI's push run and in the full suite at C, else stop). J = f09ced914 PASS. **C = a354224b3 STOPPED** (push run red on Windows 1/2 and `default-install`: two faults in the setup of `tests/test_rel_wheel_l08.py`, not in the product); C2 = a977d5f2b was never pushed. **The candidate is C3 = 98d31112676514219dce7cabbb192b019e14a1b2** (wp/REL080; that one test file and one log more than C; same K3 and J; carry checked), **pushed as `rc/98d3111`**.
   - **Part 1 of `docs/briefs/REL080-RC.md` PASSED at C3** (21 of 21 items, both CI runs `success`, suite, T10, the budget test on all four legs). No job runs.
   - Part 2 PASSED (records, RC record, lapse report as predicted). **The four acceptance rows are written** (520883021 on wp/REL080, not pushed), `executed` is on both cards. Their date, 12-30, lies before the lapse report's, 12-31, so the gate refuses it: the user confirms them on the next card (log, FINDING of 12-31).
   - **REL080-VERDICT judged PASS** (19205e3a2): 15 PASS, V14 (b) and X31 (c) FAIL as at 0.7.1, no new C.
   - **REL080-H part A judged PASS** (ledger 5119eee6a, notes 75fdb6463 on wp/REL080, not pushed). No agent and no job runs.
   - **Card `ofs-08-080-release` A is VERIFIED** (signed 2026-12-31T23:53:04Z, valid to 2027-01-07 23:53Z; action text in `docs/briefs/REL080-RELEASE-CARD.md`). The five rows are written (f3c44f192), seven `stands`.
   - **v0.8.0 IS TAGGED** on fb2aa630f (pushed 2027-01-01 08:33Z). CI 53064461546 is `success` at attempt 2 (`identity`: 4 platforms), dry run 53064459813 `success`. **Release run 53113741597** dispatched from the tag; a background shell waits until it asks for the approval or ends.
   - **NEXT:** when the run is `waiting` at `pypi`: send hub the link (the user approves on GitHub, nobody else). Any failed job stops the release and goes to a card via hub. After the publication: the heading's date in `CHANGELOG.md`; the entry in `docs/REL080_DECISIONS.md` with CI attempt 1 named; merge wp/REL080 into main, F0 on main, push main (form: LINE07_RULES:103); `executed` texts to hub for `ofs-08-080-release`, and the new date for `ofs-08-rel080-v17-carry` and `ofs-08-rel080-standing`; wp/REL080 into d08f7c. Then: the job `reactor` at C; main into wp/POST080-BUILD, push, one CI run, merge.
   - **Handover (hub, 2027-01-01, on the word of the user to another session):** the development goes to session OpenFlowSheet after 0.8.0; `docs/HANDOVER_2027-01.md` (draft) says what this session still finishes. No new work package starts.
   - **Ledger:** 8 problems until wp/REL080 is on main (FINDING LEDGER-TAG-GAP: the rows and their merges); documents are committed with `--no-verify` until then, and the check must give 0 after it.
   - Trees at the stopped C (`rc-c-080`, `rel080-gate`) and `rel080-gate2` may go now; `rc-c2-080` stays until then.
   - Passed at the stopped C, for information only: preflight, part A, the full suite, T10, dispatch 52979522526.

   - **Side work, not for the candidate:** POST080-BUILD (worktree post080b) judged PASS; POST080-RULE judged PASS and merged into it; POST080-KILL judged PASS (not pushed: after the publication merge main in, then one CI run); card `ofs-09-release-rules` signed A, VERIFIED, done at f5714d0a9 (A4 removed; A-19, §14.8, R-1466, R-1467), never used again; merge after the publication.

1. **CI of `main`**: run 52832669879 (af57e4089, with CH08) is green on every leg (12-30 23:53Z). Nothing to repair.
2. Known: `test_m07a_harvest` a50 fails in the root checkout only (FINDING LINE08-HARVEST-ARCHIVE); run it in a worktree.
3. **Now REL080** (preparing). REL080-L1 is judged: `release/lines/0.8.json`, note `docs/briefs/REL080-line-0.8.md` (its section 7 is the work before K3). WA to WD are done and judged. REL080-REV and FIX are judged and merged. The reactor job, CI run 52908924634 on `main` af57e4089, is green on its three legs (05:45Z). K3, J and C are done; now the RC job at C. Cards `ofs-08-rel080-standing` A and `ofs-08-rel080-v17-carry` A (`docs/briefs/REL080-CARDS.md`) are VERIFIED: their four rows are written at the release candidate, **which must exist before 2027-01-06 22:00Z**; verify again then (`~/.cache/line07/desk_check.py`), and write `executed` only after the rows. **No new served-surface link (c_34) before the cut**: the card names 33, the last order of 0.8: `rel050` skill's order, LINE07's release entries as precedent. Before it: the message `messages/catalogue/records.yaml:412` promises other fits for 0.8, to be corrected; the line file needs an `rc_items` entry for job `environments`; the envelope must say that F7 Amendment 2 is Accepted; the points for the release notes from CH08 (log, 12-30 13:22Z). `.venv-nlp` of the root checkout is built again and verified (the old one and its cache end in `.before-0.8`; delete after the release); M03 N1 lapses at the next release candidate.
4. To rule by the design lane, as the budget allows: S7 (a method that refuses gives the end `step_too_short`), FINDING TX-WO14-A, D08-X13-R10. X13-WO1; the trial figures of X13-UNITS to hub.

**Cards.** `ofs-08-x11-rest` A is VERIFIED (12-30): roadmap, ADRs and registrations are written; the user texts are done (REL080-WB, 80339e91f); `executed` is on the card. **Nothing but the work before K3 holds the cut now**; the tag, dispatch and PyPI need their own card. Every request to land code carries the line "health: codehealth diff PASS|FAIL at <commit>; debt of the touched files <before> -> <after>", and one sentence why if the debt rises (hub, 12-28; `~/session_communicator/shared/procedures/decision-desk.md` v2). `ofs-08-c1-windows` is executed. To prepare: ADR 0079 for SCALE-C, now in 0.9 (no hurry; the DECISION-REQUEST: the last digits that move, compiled code on four platforms); after 0.8, re-check of old results and resume across versions (ORCH-VER-1), with the replay bundle.

**After 0.8.0:** first a short design note on a general interface for external detailed models, then a model specification with a test kit, on one Desk card with the plan of 0.9 (the user, 12-31; memory `general-external-model-interface`). Also: the card on the plan of 0.9 also proposes the agent campaign `v17-c4` (PROPOSAL V17-C4 in the log). The roadmap and the release order do not change until the user decides.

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
